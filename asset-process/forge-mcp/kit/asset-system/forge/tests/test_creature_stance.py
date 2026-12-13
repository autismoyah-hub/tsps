"""Synthetic soles, including an intentionally airborne control."""
import unittest
import numpy as np
from asset_forge.boss_surfaces import _compile, _surface
from asset_forge.osrs_codec import decode_model, encode_model
from asset_forge.creature_read import support_read


def stem():
    return dict(name="feet", mirror=True, sides=6, paint="dark",
                sweep=[[40,0,7,12,9], [40,0,20,10,9], [39,0,34,12,8]])


def build(part):
    mesh, parts = _compile(dict(palette={"dark":[1,2,30]}, parts=[part]), 1, 256)
    return decode_model(encode_model(mesh)), parts


class StanceTests(unittest.TestCase):
    def test_lost_below_plane_and_recovery(self):
        spec = dict(palette={"dark":[1,2,30]}, parts=[stem()])
        first, _ = _compile(spec, 1, 256)
        expected = -max(p[1] for p in first["vertices"])
        fallen, spans = _compile(dict(spec, root_offset=[0,0,-80]), 1, 256)
        r = support_read(fallen, spans, {"feet": expected})
        self.assertLess(r["highest_z"], 0)
        self.assertEqual(r["candidate_root_delta"], [0,0,80])
        self.assertNotIn("candidate_root_delta", support_read(first, spans, {"feet": expected}))
        for bad in ([0,0], [1,2,True], [0,0,4095]):
            with self.assertRaisesRegex(ValueError, "root_offset"):
                _compile(dict(spec, root_offset=bad), 1, 256)

    def test_inconsistent_feet_leave_origin_alone(self):
        part = stem()
        model, spans = _compile(dict(palette={"dark":[1,2,30]}, parts=[
            part, dict(part, name="other", sweep=[[80,3,4,8,5],[80,3,18,5,4]])]), 1, 256)
        heights = {k:support_read(model,spans,{k:0})["promises"][k]["z"] for k in spans}
        heights["other"] += 4
        self.assertNotIn("candidate_root_delta", support_read(model, spans, heights))

    def test_leg_and_pivot(self):
        part = stem()
        m, p = build(part)
        before = support_read(m, p)
        self.assertEqual(before["promises"], {})
        height = before["lowest_z"]
        self.assertGreater(height, 0)
        self.assertEqual(support_read(m, p, {"feet":0})["promises"]["feet"]["status"], "above")
        self.assertEqual(support_read(m, p, {"feet":height})["promises"]["feet"]["status"], "at_target")
        changed = dict(part, plant={"lock_above":20, "z":0})
        a, f, _ = _surface(part, 1)
        b, g, _ = _surface(changed, 1)
        np.testing.assert_array_equal(f, g)
        np.testing.assert_array_equal(a[a[:,2]>=20], b[a[:,2]>=20])
        m, p = build(changed)
        self.assertEqual(support_read(m, p)["lowest_z"], 0)
        self.assertEqual(support_read(m, p, {"feet":7})["promises"]["feet"]["status"], "below")

    def test_bad_constraints(self):
        m, p = build(stem())
        for flag in [{"feet":True}, {"missing":0}]:
            with self.assertRaises(ValueError):
                support_read(m, p, flag)
        with self.assertRaises(ValueError):
            support_read(m, dict(p, other=p["feet"]))
        for target, lock in [(20,20), (0,6), (0,200), (0,True)]:
            with self.assertRaises(ValueError):
                build(dict(stem(), plant={"lock_above":lock, "z":target}))

    def test_stagger_mirror_keeps_hip_and_ground(self):
        part = stem()
        a, _ = build(part)
        rule = dict(free_below=12, lock_above=24, forward=5)
        b, _ = build(dict(part, stride=rule))
        self.assertEqual({tuple(p) for p in a["vertices"] if p[1] <= -24},
                         {tuple(p) for p in b["vertices"] if p[1] <= -24})
        self.assertEqual({(x,y,z-5 if x>0 else z+5) for x,y,z in a["vertices"] if y>=-12},
                         {tuple(p) for p in b["vertices"] if p[1]>=-12})
        self.assertEqual(a["colors"], b["colors"])
        self.assertEqual(sorted(p[1] for p in a["vertices"]), sorted(p[1] for p in b["vertices"]))
        with self.assertRaisesRegex(ValueError, "stride"):
            build(dict(part, mirror=False, stride=rule))
        with self.assertRaisesRegex(ValueError, "stride"):
            build(dict(part, stride=dict(rule, lock_above=5)))
