import itertools
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from PIL import Image

from asset_forge.motion_beats import beat_offsets, locate, plan_exposures, review_beats, select
from asset_forge.motion_output import publish
from asset_forge.motion_promises import check_promises
from asset_forge.motion_study import render_motion
from asset_forge.motion_visibility import check_visibility


class Beats(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.dest = self.root/"out"

    def capture(self, name, yaw, beats=None, companion=True, samples=9):
        def render(command, cwd, **kwargs):
            scene = (cwd/"scene.txt").read_text().splitlines()
            for tick in scene[-1].split()[1].split(","):
                Image.new("RGB", (256, 167), (int(tick), yaw//10, 119)).save(cwd/f"frame-{int(tick):04d}.bmp")
            return SimpleNamespace(returncode=0, stderr=b"", stdout=b"")
        out = self.root/name
        with patch("asset_forge.motion_study.get_arena_view_exe", return_value=self.root/"arena"), \
             patch("asset_forge.motion_study.subprocess.run", side_effect=render):
            render_motion(self.root, 300, 2, {"idle":[55,12],"attack":[56,68]}, out,
                          yaw=yaw, focal=128, samples=samples, stride=1, beats=beats, companion=companion)
        return out

    @patch("asset_forge.motion_output.time.sleep")
    def test_rename_conflicts(self, delay):
        source = self.root/"staging"
        source.mkdir()
        (source/"ready").write_text("one")
        lock = PermissionError("in use")
        lock.winerror = 5
        share = PermissionError("sharing violation")
        share.winerror = 32
        rename = source.rename
        with patch.object(Path, "rename") as op:
            def interrupted(path):
                if op.call_count <= 2:
                    raise (lock if op.call_count == 1 else share)
                return rename(path)
            op.side_effect = interrupted
            publish(source,self.dest)
        self.assertEqual(delay.call_count,2)
        self.assertEqual((self.dest/"ready").read_text(),"one")
        with self.assertRaises(FileExistsError):
            publish(source,self.dest)

    @patch("asset_forge.motion_output.time.sleep")
    def test_persistent_lock_and_competing_destination(self, delay):
        source = self.root/"stage"
        source.mkdir()
        lock = PermissionError("still in use")
        lock.winerror = 5
        with patch.object(Path, "rename", side_effect=lock) as op:
            with self.assertRaises(PermissionError):
                publish(source,self.dest)
            self.assertEqual(op.call_count,6)
        self.assertEqual(delay.call_count,5)
        delay.reset_mock()
        with patch.object(Path, "rename", side_effect=PermissionError("no access")) as op:
            with self.assertRaises(PermissionError):
                publish(source,self.dest)
            self.assertEqual(op.call_count,1)
        def competing(path):
            path.mkdir()
            raise lock
        with patch.object(Path, "rename", side_effect=competing) as op:
            with self.assertRaises(PermissionError):
                publish(source,self.dest)
            self.assertEqual(op.call_count,1)
        delay.assert_not_called()
        self.assertTrue(source.is_dir())

    def test_minimum_disturbance(self):
        grid = [0, 3, 5, 8, 10]
        for keep in itertools.combinations(range(1, 10), 2):
            candidates = itertools.combinations(sorted(set(grid).union(keep)), len(grid))
            choices = (s for s in candidates if {0, 10, *keep}.issubset(s))
            want = min(choices, key=lambda seq: (sum(a != b for a,b in zip(seq,grid)),
                                                 sum(abs(a-b) for a,b in zip(seq,grid)), seq))
            self.assertEqual(select(grid, keep), list(want))
        for keep in ([2,3,4,6], [11]):
            with self.assertRaises(ValueError):
                select(grid, keep)

    def test_draw_limits(self):
        self.assertEqual(beat_offsets([66,0],68), [0,66])
        for offsets in ([67],[-1],[],[True],[0,0],list(range(65)),[1.5],"1"):
            with self.assertRaises(ValueError):
                beat_offsets(offsets,68)
        for t in (0,1,135,136):
            self.assertEqual(locate(t,68)["status"], "unavailable")
            self.assertEqual(locate(t,68)["offsets"], [])
        self.assertEqual(locate(82,68), dict(sample=82, ms=820, offsets=[40], status="exact"))
        self.assertEqual(locate(83,68), dict(sample=83, ms=830, offsets=[40,41], status="bracket"))
        self.assertEqual(locate(133,68)["offsets"], [65,66])
        self.assertEqual(locate(134,68)["offsets"], [66])

    def test_capture_preserves_original_clock(self):
        plain = self.capture("plain",233)
        added = self.capture("extra",233,{"attack":[40]})
        a, b = [json.loads((p/"study.json").read_bytes()) for p in (plain,added)]
        self.assertNotIn("beats",a)
        self.assertEqual(b["beats"], {"attack":[40]})
        self.assertEqual(b["frames"].pop("52")["cycle"],40)
        self.assertEqual(a["frames"],b["frames"])

    def test_capture_roles(self):
        with self.assertRaises(ValueError):
            self.capture("bad",233,{"walk":[0]})
        with self.assertRaisesRegex(ValueError,"selected role"):
            check_visibility(None,None,[],None,300,300,300,239,"idle",beats={"walk":[0]})

    def test_retry_is_self_contained(self):
        a,b = self.capture("a",233), self.capture("b",1257)
        r = review_beats(a,b,"attack",[40],self.dest)
        self.assertFalse(r["ok"])
        self.assertFalse(self.dest.exists())
        self.assertEqual(r["missing"],{"attack":[40]})
        a,b = self.capture("c",233,r["beats"],samples=2),self.capture("d",1257,r["beats"],samples=2)
        r = review_beats(a,b,"attack",[40],self.dest)
        self.assertTrue(r["ok"])
        self.assertEqual(r["moved"],[6])
        self.assertEqual(len(r["sheets"]),4)
        with self.assertRaises(FileExistsError):
            review_beats(a,b,"attack",[40],self.dest)

    def test_protect_contact_and_reach(self):
        a,b = self.capture("a",233,samples=0),self.capture("b",1257,samples=0)
        panels = [["idle",4]] + [["attack",i] for i in (0,11,22,32,43,54,66)] + [["idle",1]]
        r = review_beats(a,b,"attack",[40],self.dest,panels)
        self.assertEqual(r["moved"],[6])
        data = json.loads(Path(r["report"]).read_bytes())
        self.assertEqual(data["omitted_draws"],60)
        self.assertEqual(r["changes"],[dict(panel=6,before=43,after=40,shift_ms=-60)])
        self.assertEqual(r["max_gap_ms"],{"original":240,"focused":280})
        for view in data["views"]:
            self.assertEqual(view["changed_pixels_in_panels"],[6])
            self.assertEqual(view["beats"]["panels"][5]["scene_tick"],52)
            with Image.open(self.dest/view["beats"]["file"]) as board:
                self.assertEqual(board.getpixel((512,167)),(52,view["yaw"]//10,119))
        both = review_beats(a,b,"attack",[40,43],self.root/"pair",panels)
        self.assertEqual(both["moved"],[5])
        self.assertEqual(both["focused"][3:5],[40,43])

    def test_invalid_panels(self):
        a,b = self.capture("a",233),self.capture("b",1257)
        grid = [["attack",i] for i in range(9)]
        for panels in (grid[:-1], grid[::-1], grid[:5]+[["idle",0]]+grid[6:],
                       [["idle",2],["idle",1]]+grid[2:],grid[:-1]+[["attack",67]]):
            with self.assertRaises(ValueError):
                review_beats(a,b,"attack",[3],self.dest,panels)
        self.assertFalse(self.dest.exists())

    def test_mismatched_views(self):
        a = self.capture("a",233)
        for b in (self.capture("b",1256),self.capture("c",1257,companion=False)):
            with self.assertRaisesRegex(ValueError,"opposite yaw"):
                review_beats(a,b,"attack",[40],self.dest)
        b = self.capture("d",1257)
        file = b/"study.json"
        before = file.read_text()
        for old,new in (("npc 300","npc 301"),("seq=56@12","seq=56@11"),("render 0,","render 2,")):
            file.write_text(before.replace(old,new))
            with self.assertRaises(ValueError):
                review_beats(a,b,"attack",[40],self.dest)

    def test_tamper_in_last_view(self):
        a,b = self.capture("a",233,{"attack":[40]}),self.capture("b",1257,{"attack":[40]})
        (b/"attack-040.png").write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError,"hash"):
            review_beats(a,b,"attack",[40],self.dest)
        self.assertFalse(self.dest.exists())

    def promises(self, track, step=10, stream="native", extra=None):
        case = self.root/"case.json"
        case.write_text(json.dumps({"sample_ms":step, "clips":{"attack":{"cycles":4,
                        "probes":{stream:{"tip":[[0,z,0] for z in track]}}}}}))
        req = self.root/"promise.json"
        row = dict(probe="tip",kind="cue",window=[0,len(track)-1],axis=1,direction=1,target=4,tolerance=1)
        req.write_text(json.dumps([row | (extra or {})]))
        path = self.root/f"check-{len(list(self.root.iterdir()))}.json"
        info = check_promises(case,req,path,"attack",stream)
        return info,json.loads(path.read_bytes())["reports"][0]

    def test_measured_event_has_priority_over_target(self):
        info,row = self.promises([0,0,0,1,0,0,0])
        self.assertEqual(row["capture"]["status"],"bracket")
        self.assertEqual(info["beats"],{"attack":[0,1]})
        info,row = self.promises([0,0,2,2,2,0,0],extra=dict(kind="entrance",level=1,dwell=2))
        self.assertEqual(info["beats"],{"attack":[0]})
        self.assertEqual(row["outcome"],"broken")
        self.assertEqual(row["sample"],2)

    def test_no_invented_exposures(self):
        trace = [0,0,0,0,1,0,0]
        for info,row in (self.promises(trace,step=20),self.promises(trace,stream="sampled"),
                         self.promises(trace[:-1]),self.promises([0]*7),
                         self.promises(trace,extra=dict(kind="entrance",level=2,dwell=2))):
            self.assertNotIn("beats",info)
            self.assertNotIn("capture",row)
        info,row = self.promises([3,1,0,0,0,0,0])
        self.assertEqual(row["capture"]["status"],"unavailable")
        self.assertNotIn("beats",info)

    def test_fitted_grid_matches_exhaustive_reconstruction(self):
        import numpy as np
        rng = np.random.default_rng(733)
        for n in (10,13,15):
            xyz = rng.integers(-10,11,(2*n+1,2,3))
            track = {"toe":xyz[:,0].tolist(),"eye":xyz[:,1].tolist()}
            plan = plan_exposures(track,{"toe":33,"eye":92},n+1,[2,3])
            def rms(seq):
                cols = xyz[2:].reshape(2*n-1,6).T
                at = np.array(seq)*2
                fit = np.array([np.interp(range(2*n-1),at,c[at]) for c in cols])
                return np.sqrt(np.mean(np.sum((cols-fit)**2,axis=0))/2)
            allowed = (s for s in itertools.combinations(range(n),9) if {0,2,3,n-1}.issubset(s))
            self.assertAlmostEqual(plan["fitted"]["rms"],min(map(rms,allowed)))
            for key in ("uniform","minimal_change","fitted"):
                self.assertAlmostEqual(plan[key]["rms"],rms(plan[key]["offsets"]))
            self.assertTrue({0,2,3,n-1}.issubset(plan["keep"]))

    def test_fitting_reports_a_missed_recoil(self):
        track = [[0,0,0] for i in range(161)]
        track[52][2] = 140
        track[62][2] = -110
        result = plan_exposures({"p":track},{"p":0},81,[25])
        self.assertGreater(result["minimal_change"]["rms"],result["fitted"]["rms"])
        self.assertTrue({25,30}.issubset(result["keep"]))
        with self.assertRaises(ValueError):
            plan_exposures({"p":track,"q":track},{"p":0,"q":0},81,[25])
        with self.assertRaises(ValueError):
            plan_exposures({"p":track},{"p":0},81,list(range(1,9)))

    def test_duration_limit_and_forced_gap(self):
        track = {"p":[[k,k%3,0] for k in range(161)]}
        r = plan_exposures(track,{"p":1},81,[25],240)
        self.assertLessEqual(r["fitted"]["max_gap_ms"],240)
        for gap in (200,241,True,0):
            with self.assertRaises(ValueError):
                plan_exposures(track,{"p":1},81,[25],gap)

    def test_fitting_is_opt_in(self):
        src = self.root/"audit.json"
        req = self.root/"req.json"
        data = dict(clips=dict(attack=dict(cycles=21,probes=dict(native=dict(
                    tip=[[0,int(i==22),0] for i in range(41)])))),
                    sample_ms=10,vertices={"tip":1})
        req.write_text(json.dumps([dict(kind="cue",probe="tip",window=[0,40],axis=1,
                                        direction=1,target=22,tolerance=2)]))
        src.write_text(json.dumps(data))
        r = check_promises(src,req,self.root/"cues.json","attack")
        self.assertEqual(r["beats"]["attack"],[10])
        fit = check_promises(src,req,self.root/"plan.json","attack",plan_beats=True)
        self.assertEqual(fit["plan"]["required"],[10])
        self.assertEqual(fit["beats"]["attack"],fit["plan"]["keep"])
        self.assertEqual(len(fit["plan"]["keep"]),9)
        self.assertIn(10,fit["plan"]["keep"])
        data["sample_ms"]=20
        src.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            check_promises(src,req,self.root/"invalid.json","attack",plan_beats=True)
        self.assertFalse((self.root/"invalid.json").exists())
