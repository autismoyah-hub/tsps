import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from asset_forge.held_sculpt import resolve, preserve_sections, sculpt

def sample():
    return dict(palette={"cloth":[8,5,45],"rim":[9,5,78]},parts=[
        dict(name="fold",rail=[[0,0,40,5,4,0],[9,2,53,11,4,25],[16,3,67,4,3,55]],
             profile=5,paint=["cloth","rim"])])

class TestSculpt(unittest.TestCase):
    def test_probe_does_not_confuse_images_with_geometry(self):
        from asset_forge.held_refs import _probe_tracking
        from unittest.mock import patch
        import numpy as np
        from PIL import Image
        env = patch.dict("os.environ", OSRS_W1B_TRACK_LABS="")
        env.start()
        self.addCleanup(env.stop)
        actor = Image.new("RGB", (120, 150))
        actor.putpixel((60, 75), (120, 130, 140))
        handles={"male_fit":"a.bin","female_fit":"b.bin"}
        with patch("asset_forge.paths.get_w1b_lab_exe",return_value=None):
            self.assertEqual(_probe_tracking("cache",handles,1)["status"],"unconfigured")
        okay = ([(0,None,np.zeros((3,3)),np.array([[0,1,2]]))],actor)
        invalid = ([(0,None,np.zeros((3,3)),np.array([[0,1,4]]))],actor)
        with patch("asset_forge.paths.get_w1b_lab_exe",return_value=Path(__file__)), patch(
                "asset_forge.armour_seams._capture") as capture:
            capture.side_effect=[okay,RuntimeError("no pose"),invalid,okay,okay]
            r=_probe_tracking("cache",handles,1)
            self.assertEqual((r["status"],r["fits"]),("unverified",["male_fit"]))
            self.assertEqual(_probe_tracking("cache",handles,1)["status"],"unverified")
            r=_probe_tracking("cache",handles,1)
            self.assertEqual((r["status"],r["fits"]),("sampled",list(handles)))

    def test_bad_links_never_become_attached(self):
        from asset_forge.held_sculpt import _reshape
        for ref in ([],["fold"],["fold","1"],["fold",False],["fold",float("nan")]):
            parts=sample()["parts"]
            parts.append(dict(name="silk",sweep=[[0,0,0,2,2],[0,0,5,2,2]]))
            with self.assertRaises(ValueError):
                _reshape(parts,[dict(name="silk",links=[None,ref])])

    def test_relation(self):
        from asset_forge.held_motion import span_gap, relation_frames, summarize_pairs
        import numpy as np
        a = np.array([[0.,0.],[2.,0.],[1.,2.]])
        self.assertAlmostEqual(span_gap(a,a+[5,0]),3)
        self.assertLessEqual(span_gap(a,a),0)
        pts = np.column_stack((np.vstack((a,a+[5,0])),np.zeros(6)))
        pairs = [["a","b"]]
        samples = relation_frames(pts,{"a":[0,1,2],"b":[3,4,5]},pairs,3)
        row = summarize_pairs(samples,pairs)[0]
        self.assertEqual(row["sampled"],8)
        self.assertEqual(row["tightest"]["frame"],3)

    def test_shape_chain(self):
        from asset_forge.held_sculpt import _reshape
        parts = sample()["parts"]
        parts.append(dict(name="thread", sweep=[[0,0,1,2,2],[0,0,6,2,2]]))
        ops = [dict(names=["fold"], guides=[[40,0,0,0,0],[53,9,2,17,6]]),
               dict(name="thread", links=[None,["fold",.5]])]
        result = _reshape(parts,ops)
        self.assertEqual(result[1]["sweep"][1],[8.5,3,46.5,2,2])
        self.assertEqual(result[0]["rail"][-1][:3],[24,7,67])
        self.assertEqual(parts[1]["sweep"][1],[0,0,6,2,2])

    def test_shape_bounds(self):
        from asset_forge.held_sculpt import _reshape
        for op in [dict(names=["fold"],guides=[[0]*5]*2),
                   dict(name="fold",links=[None,["missing",0],None]),
                   dict(name="fold",links=[None,["fold",0],None]),
                   dict(names=["fold"],axis=[1,0,0],knots=[[0]*4,[1,0,float("inf"),0]])]:
            with self.assertRaises(ValueError):
                _reshape(sample()["parts"],[op])

    def test_shape_fold(self):
        from asset_forge.held_sculpt import _reshape
        parts = [dict(name="wing",rim=[[0,1,0],[1,2,1],[2,3,4]],peaks=[[1,0,1],[1,4,1]])]
        op = dict(names=["wing"],axis=[2,0,0],knots=[[0,0,0,0],[2,0,8,0]])
        p = _reshape(parts,[op])[0]
        self.assertEqual(p["rim"][0],parts[0]["rim"][0])
        self.assertEqual(p["peaks"],[[1,4,1],[1,8,1]])

    def test_seam_diagnosis(self):
        from asset_forge.boss_surfaces import _compile
        doc = sample()
        doc["parts"].append(dict(doc["parts"][0],name="duplicate"))
        with self.assertRaisesRegex(ValueError,"duplicate.*fold"):
            _compile(resolve(doc),1,1000)

    def test_reference_selection(self):
        from asset_forge.held_refs import _select
        items = {i:dict(id=i, name="ribbon", model=i//2) for i in range(12)}
        selected = _select(items, 0, 'ribbon', [5,4,0])
        self.assertEqual([p["id"] for p in selected], [0,5,4,2])
        self.assertEqual(len(_select(items, 0, 'ribbon', list(range(1,8)))),8)

    def test_invalid_reference_never_silently_substituted(self):
        from asset_forge.held_refs import _select
        for ids in ([False], [0,0], [-1], [7], list(range(8)), "0"):
            with self.assertRaises(ValueError):
                _select({0:dict(id=0,model=0,name="fit")},0,"fit",ids)

    def test_edit(self):
        a = sample()
        b = resolve(a, dict(names=["fold"],axis=[0,0,1],pivot=[0,0,40],degrees=90))
        self.assertAlmostEqual(b["parts"][0]["tips"][1][1],16)
        self.assertEqual(a,sample())
        with self.assertRaises(ValueError):
            resolve(a,dict(names=["absent"],axis=[0,0,1],pivot=[0,0,40],degrees=90))

    def test_input(self):
        for patch in (dict(axis=[0,0,0]),dict(profile=2),dict(rail=[[0]*6]*2),dict(typo=7)):
            a=sample()
            a["parts"][0].update(patch)
            with self.assertRaises(ValueError):
                resolve(a)

    def test_quiet(self):
        a=sample()
        b,_,_,log=preserve_sections(a,{},1,1000)
        self.assertEqual(log["changes"],[])
        self.assertEqual(resolve(a),b)

    def test_fault(self):
        a=sample()
        a["parts"][0]["rail"]=[[0,0,0,4,4,0],[0,0,12,4,1,0]]
        a["parts"][0].update(profile=4,paint="cloth")
        a["ground_scale"]=.44
        _,_,_,log=preserve_sections(a,{},1,1000)
        self.assertTrue(log["initial"])
        self.assertFalse(log["remaining"])

    def test_write(self):
        with tempfile.TemporaryDirectory(prefix="held study ") as tmp:
            source=Path(tmp)/"start.json"
            output=Path(tmp)/"resolved.json"
            source.write_text(json.dumps(sample()))
            self.assertEqual(sculpt(source,output)["faces"],30)
            with self.assertRaises(FileExistsError):
                sculpt(source,output)

    def test_matched(self):
        from asset_forge.held_compare import compare_focus
        with tempfile.TemporaryDirectory() as d:
            a,b = Path(d)/"a.json",Path(d)/"b.json"
            rows = [dict(fit=f,pose=p,yaw=y,sequence=2,frame=1,pixels=18,edge=False,box_xyxy=[3,2,7,8])
                    for f in ["male","female"] for p in ["stand","cast"] for y in [300,812,1324,1836]]
            report = dict(forms={},diagnostic_only=False,reference_sha256="x",fit_sha256s=["m","f"],
                          rev_era="rev239_osrs",focus_study=dict(views=rows,stance="shadow",part="bell",
                          scope="native_repaint_diagnostic_only"))
            rows[0]["pixels"]=0
            a.write_text(json.dumps(report))
            self.assertIn("Keep the source",compare_focus(a,a)["next"])
            rows[-1]["pixels"]=0
            b.write_text(json.dumps(report))
            lost = compare_focus(a,b)["events"][-1]
            self.assertEqual((lost["fit"],lost["yaw"],lost["status"]),("female",1836,"lost"))
            rows[-1]["edge"]=True
            b.write_text(json.dumps(report))
            self.assertEqual(compare_focus(a,b)["usable_pairs"],15)
            report["focus_study"]["pitch"]=195
            b.write_text(json.dumps(report))
            with self.assertRaises(ValueError):
                compare_focus(a,b)
            report["focus_study"]["pitch"]=105
            rows.pop()
            b.write_text(json.dumps(report))
            with self.assertRaises(ValueError):
                compare_focus(a,b)

    def test_study_angles(self):
        from asset_forge.held_focus import _validate
        cfg=dict(part="bloom",stance="shadow",pitch=195,start_yaw=2000)
        _validate(dict(focus_study=cfg),["bloom"],["shadow"])
        for bad in [dict(pitch=384),dict(pitch=True),dict(start_yaw=2048),dict(start_yaw=-1)]:
            with self.assertRaises(ValueError):
                _validate(dict(focus_study=dict(cfg,**bad)),["bloom"],["shadow"])

    def test_unposed(self):
        from asset_forge.held_motion import _face_map
        import numpy as np
        v = np.array([[0,0,0],[1,2,3],[2,3,4],[1,1,4]])
        f = np.array([[1,2,3],[2,1,0]])
        model = dict(vertices=v,faces=[[0,1,2]])
        self.assertEqual(_face_map(model,v,f).tolist(),[-1,0])
        with self.assertRaises(ValueError):
            _face_map(model,v,np.vstack((f,f)))

    def test_gap(self):
        from asset_forge.held_sculpt import separation
        from asset_forge.boss_surfaces import _compile
        a=sample()
        duplicate=sample()["parts"][0]
        duplicate["name"]="free"
        for row in duplicate["rail"]:
            row[1]+=100
        a["parts"].append(duplicate)
        boxes=separation(*_compile(resolve(a),1,1000))
        self.assertEqual(len(boxes),2)
        self.assertGreater(boxes[0]["gap_at_least"],70)

    def test_refs(self):
        from asset_forge.held_refs import references, _directions
        from unittest.mock import patch
        self.assertIn("flower",_directions("garden dance")[0])
        with self.assertRaises(ValueError):
            references("garden dance","peers",rev_era="242")
        with patch("asset_forge.paths.get_rev239_cache_dir",return_value=None):
            with self.assertRaises(FileNotFoundError):
                references("garden dance","peers")

    def test_native_crop(self):
        import numpy as np
        from asset_forge.held_slot import _diagnose, _definition
        image=np.zeros((64,72,3),dtype=np.uint8)
        image[21:30,9:25]=90
        crop=image[16:48,16:52].copy()
        result=_diagnose(crop,image)
        self.assertEqual(result["edges"]["left"],63)
        self.assertEqual(result["outside_pixels"],63)
        crop[0,0]=1
        self.assertEqual(_diagnose(crop,image)["state"],"unknown")
        c=dict(xan2d=512,yan2d=0,zan2d=0,zoom2d=2711,ambient=40,contrast=15,
               offsetX2d=-1,offsetY2d=0)
        z=int.from_bytes(_definition(c,72)[4:6],"big")
        self.assertEqual(z*32//72,c["zoom2d"])
        with self.assertRaises(ValueError):
            _definition(dict(c,zoom2d=35000),72)

    def test_slot_repair(self):
        from unittest.mock import patch
        from asset_forge.held_slot import inspect_slot
        c=dict(offsetX2d=21,offsetY2d=6)
        saved=c.copy()
        trial=dict(offsetX2d=2,offsetY2d=4)
        def view(state):
            return dict(state=state,trial_camera=trial,visible_pixels=8,bounds_xyxy=[3,3,28,28])
        def render(_,cams):
            return dict(ground_sha256="fixed",views=[
                view("inside" if not any(cam.values()) else "clipped") for cam in cams])
        with patch("asset_forge.held_slot._render_slot",side_effect=render):
            chosen=inspect_slot("test",[c],True)["repair"]
            self.assertEqual(chosen["camera"],dict(offsetX2d=0,offsetY2d=0))
            self.assertEqual(len(chosen["trials"]),5)
            self.assertEqual(c,saved)
            with self.assertRaises(ValueError):
                inspect_slot("test",[c,c],True)
        for state,expect in (("inside","no_measured_loss"),("unknown","unknown")):
            with patch("asset_forge.held_slot._render_slot",return_value=dict(views=[view(state)])) as r:
                self.assertEqual(inspect_slot("test",[c],True)["repair"],dict(status=expect))
                r.assert_called_once()
        with patch("asset_forge.held_slot._render_slot",side_effect=[
                dict(ground_sha256="a",views=[view("clipped")]),dict(ground_sha256="b")]):
            with self.assertRaises(ValueError):
                inspect_slot("test",[c],True)

    def test_window(self):
        from asset_forge.boss_surfaces import _compile
        from asset_forge.surface_contacts import inspect_contacts
        def ring(y,r):
            return [[r*x,y,r*z] for x,z in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        s=sample()
        rings=[ring(-3,9),ring(-3,4),ring(3,4),ring(3,9)]
        s["parts"]=[dict(name="frame",window=rings,paint=["cloth","rim","cloth","rim"])]
        m,parts=_compile(s,1,1000)
        self.assertEqual(len(m["faces"]),32)
        self.assertEqual(inspect_contacts(m,parts)["self_pairs"],0)
        self.assertEqual(len(m["vertices"])-len(m["faces"])//2,0)
        rings[-1]=rings[0]
        with self.assertRaises(ValueError):
            _compile(s,1,1000)

    def test_stdio(self):
        with tempfile.TemporaryDirectory(prefix="order with spaces ") as tmp:
            src=Path(tmp)/"a.json"
            dst=Path(tmp)/"b.json"
            src.write_text(json.dumps(sample()))
            calls=[("initialize",dict(protocolVersion="2024-11-05",clientInfo=dict(name="probe",version="1"),capabilities={})),("tools/list",{}),("tools/call",dict(name="sculpt_held_art",arguments=dict(source=str(src),destination=str(dst))))]
            request="".join(json.dumps(dict(jsonrpc="2.0",id=i+1,method=m,params=p))+"\n" for i,(m,p) in enumerate(calls))
            proc=subprocess.run([sys.executable,"-I","-B",str(ROOT/"mcp/server.py")],input=request,text=True,capture_output=True,cwd=tmp,check=True,timeout=180)
            results=[json.loads(line)["result"] for line in proc.stdout.splitlines()]
            for name in ("sculpt_held_art","compare_held_focus","trace_held_motion","find_held_references","inspect_held_slot"):
                self.assertIn(name,[t["name"] for t in results[1]["tools"]])
            self.assertFalse(results[-1].get("isError"),results[-1])
            self.assertTrue(dst.is_file())

if __name__=="__main__":
    unittest.main()
