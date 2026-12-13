import unittest
from asset_forge.motion_trace import compare


class Trace(unittest.TestCase):
    def read(self, events):
        rows = []
        for t, idx in events:
            a = dict(id=42, seq=7, frame=idx)
            if idx == "walk":
                a.update(seq=-1, movement=4, step=0)
            rows.append(dict(ms=t, alive=[] if idx is None else [a, a] if idx == "two" else [a]))
        tracks = {7:("attack", [(0,20),(20,40),(40,100)]), 4:("walk", [(0,40)])}
        return compare(rows, 42, tracks, ["walk","attack","walk"])

    def test_edge(self):
        r = self.read([(0,0),(19,0),(20,1),(40,2),(99,2)])["runs"][0]
        self.assertTrue(r["nominal_possible"])
        self.assertEqual(r["keys"], 3)
        self.assertFalse(self.read([(0,0),(20,0)])["runs"][0]["nominal_possible"])

    def test_order(self):
        r = self.read([(0,"walk"),(10,0),(40,2),(65,"walk")])
        self.assertEqual(r["missing_suffix"], [])
        self.assertTrue(r["runs"][1]["last_key_seen"])
        self.assertEqual(r["runs"][1]["keys"], 2)
        self.assertEqual(self.read([(0,1),(12,"walk")])["missing_suffix"], ["attack","walk"])

    def test_separation(self):
        r = self.read([(0,2),(1,0),(2,None),(3,2),(4,"two"),(5,-1)])
        self.assertEqual([v["edge"] for v in r["runs"]], ["start","reversal_or_restart","gap"])
        self.assertEqual(r["issues"], dict(absent=1, ambiguous=1, invalid_index=1))
        self.assertEqual(self.read([])["observations"], 0)
        for t in [float("nan"), -1, True]:
            with self.assertRaises(ValueError):
                self.read([(0,0),(t,1)])


class TerminalObservation(unittest.TestCase):
    def read(self, keys, times=None):
        from asset_forge.motion_trace import _terminal_read
        if times is None:
            times = [20*i for i in range(len(keys))]
        rows = []
        for key, t in zip(keys, times):
            subject = dict(id=42, seq=8 if key == "idle" else 7, frame=key)
            actors = [] if key is None else [subject, subject] if key == "two" else [subject]
            rows.append(dict(ms=t, alive=actors))
        tracks = {7: ("death", [(0, 20), (20, 40), (40, 60), (60, 200)])}
        plan = dict(sequence=7, release_ms=120, padded_end_ms=200, final_key=3, settled_key=2)
        return _terminal_read(rows, 42, tracks, plan)

    def test_revisited_pose_is_not_continuous(self):
        from asset_forge.motion_trace import _settled_key
        self.assertEqual(_settled_key(b"aaaaaabbbbbbaaaaaaaaaaaa", 1), 2)
        self.assertEqual(_settled_key(b"aaaaaabbbbbb", 1), 1)
        self.assertEqual(_settled_key(b"aaaaaaaaaaaa", 1), 0)

    def test_distinguish_key_pose_and_padding(self):
        out = self.read([0, 1, 2, 3, 3, 3, None, None])
        key, pose = out["final_key_hold"], out["identical_pose_hold"]
        self.assertEqual((key["planned_ms"], key["bounds_ms"]), (60, [40, 80]))
        self.assertEqual((pose["planned_ms"], pose["bounds_ms"]), (80, [60, 100]))
        self.assertEqual(pose["status"], "compatible")
        self.assertEqual(out["absence_samples"], 2)
        self.assertEqual(out["padded_end_ms"], 200)

    def test_partial_and_discontinuous(self):
        for keys, reason in (([], "unobserved"), ([0, "two", None], "ambiguous_actor"),
                             ([0, 4, None], "invalid_key"), ([0, 3, 1, None], "interruption_or_restart"),
                             ([0, None, 3, None], "interruption_or_restart"), ([0, 3], "capture_ended"),
                             ([0, 3, "idle"], "actor_or_action_changed"),
                             ([0, 3, None, "idle"], "return_after_absence")):
            self.assertEqual(self.read(keys)["status"], reason)
        self.assertEqual(self.read([3, 3, None])["final_key_hold"]["status"], "no_preceding_key")
        self.assertEqual(self.read([0, 2, None])["final_key_hold"]["status"], "not_sampled")
        self.assertEqual(self.read([0, 2, None])["identical_pose_hold"]["status"], "shorter")
        self.assertEqual(self.read([0, 3, None], [1, 1, 11])["final_key_hold"]["status"],
                         "unresolved_clock")

    def test_bounds_and_missing_observations(self):
        rows = [0, 3, 3, None]
        for times, expected, gap in (([0, 10, 20, 30], "shorter", 30),
                                     ([0, 20, 110, 120], "longer", 30),
                                     ([0, 300, 310, 900], "compatible", 0)):
            result = self.read(rows, times)["final_key_hold"]
            self.assertEqual((result["status"], result["minimum_difference_ms"]), (expected, gap))


class TerminalPackage(unittest.TestCase):
    def test_checked_sparse_stream(self):
        import base64
        import hashlib
        import zlib
        from asset_forge.motion_package import _host_motion
        from asset_forge.motion_trace import _terminal_plan
        from asset_forge.native_motion import _fnv

        raw = b"aaaaaabbbbbbbbbbbb"
        data = zlib.compress(raw)
        row = dict(part=0, total=1, id=7, modelId=23, loop=False, vertexCount=1,
                   hash=_fnv(data), frameLengths=[3, 5, 1], data=base64.b64encode(data).decode())
        sampled = dict(keys=[0, 3, 8], raw_sha256=hashlib.sha256(raw).hexdigest(), chunks=1)
        clip = dict(sequence=7, cycles=9, sampled=sampled)
        source = dict(model_id=23, clips=dict(death=clip), rig=dict(verts=1))
        end = _host_motion([row], clip)
        tracks = {7: ("death", [(0, 60), (60, 160), (160, 1380)])}
        plan = _terminal_plan(end, source, [row], tracks)
        self.assertEqual((plan["release_ms"], plan["padded_end_ms"]), (600, 1380))
        self.assertEqual((plan["final_key"], plan["settled_key"]), (2, 1))
        for replaced in (dict(removal_ticks=3), dict(removal_ticks=True),
                         dict(client_cycles=68), dict(authored_cycles=8)):
            with self.assertRaises(ValueError):
                _terminal_plan(dict(end, **replaced), source, [row], tracks)
        for replaced in (dict(modelId=24), dict(frameLengths=[3, 5, 60]), dict(hash="wrong")):
            with self.assertRaises(ValueError):
                _terminal_plan(end, source, [dict(row, **replaced)], tracks)
        sampled["raw_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "digest"):
            _terminal_plan(end, source, [row], tracks)
