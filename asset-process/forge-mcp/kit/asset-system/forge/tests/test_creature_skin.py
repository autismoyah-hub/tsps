"""Offline synthetic topology fixtures, no cache or art required."""
import unittest

import numpy as np

from asset_forge.boss_focus import _labels, _variants
from asset_forge.boss_surfaces import _compile, _surface
from asset_forge.osrs_codec import decode_model, encode_model
from asset_forge.surface_contacts import inspect_contacts


def fixture(*branches, mirror=False, pose=()):
    skin = dict(rings=[[[x, y, z] for x, y in ((10, -10), (30, -10), (30, 10), (10, 10))]
                       for z in (0, 10, 30, 40)],
                start=[20, 0, -3], end=[20, 0, 43],
                paint="a", start_role="a", end_role="a", branches=list(branches), pose=pose)
    return _compile(dict(palette={"a": [1, 1, 44], "b": [1, 2, 20]},
                         parts=[dict(name="sample", skin=skin, mirror=mirror)]), 1, 1024)


def socket():
    return {"name": "rim", "from": [["trunk", 1, 0]],
            "steps": [dict(move=[0, -5, 0], scale=.8, paint="a"),
                      dict(move=[0, 3, 0], scale=.7, paint="b")],
            "tip": [20, -11, 20], "finish": "b"}


class SkinTests(unittest.TestCase):
    def test_lean_keeps_pivot_and_shades(self):
        part = dict(sweep=[[0,0,0,10,10],[0,0,20,10,10]], paint="a", sides=6)
        a, faces, roles = _surface(part, 1)
        b, tilted, paint = _surface(dict(part, lean=[.5,-1,0]), 1)
        np.testing.assert_array_equal(faces, tilted)
        self.assertEqual(roles, paint)
        np.testing.assert_array_equal(a[a[:,2] == 0], b[a[:,2] == 0])
        np.testing.assert_array_equal(b[a[:,2] == 20], a[a[:,2] == 20]+[10,-20,0])
        with self.assertRaisesRegex(ValueError, "lean"):
            _surface(dict(part, lean=[1,2]), 1)

    def test_pin_lower_and_shift_upper(self):
        part = dict(sweep=[[0,0,z,10,10] for z in (0,10,20,30,40)], paint="a", sides=6)
        a, faces, roles = _surface(part, 1)
        edit = dict(lock=10, free=30, dx=-6, dy=4)
        b, tilted, paint = _surface(dict(part, bend_above=edit), 1)
        np.testing.assert_array_equal(faces, tilted)
        self.assertEqual(roles, paint)
        for z, dx, dy in [(0,0,0),(10,0,0),(20,-3,2),(30,-6,4),(40,-6,4)]:
            mask = a[:,2] == z
            self.assertTrue(mask.any())
            np.testing.assert_array_equal(b[mask], a[mask]+[dx,dy,0])
        with self.assertRaisesRegex(ValueError, "bend_above"):
            _surface(dict(part, bend_above=dict(edit, free=10)), 1)

    def test_recess_and_nested_branch(self):
        branch = {"name": "bud", "from": [["rim", 0, 1]],
                  "steps": [dict(move=[4, 0, 0], scale=.7, paint="a")],
                  "tip": [37, -13, 20], "finish": "a"}
        model, tags = fixture(socket(), branch)
        self.assertEqual(set(tags["sample"]["regions"]), {"rim", "bud", "trunk"})
        decoded = decode_model(encode_model(model))
        for key in ("faces", "vertices", "colors"):
            np.testing.assert_array_equal(model[key], decoded[key])
        self.assertEqual(inspect_contacts(decoded, tags)["self_pairs"], 0)

    def test_through_hole(self):
        # Opposing faces occupy the full width of this box. Inset to leave jambs.
        tunnel = {"name": "slot", "from": [["trunk", 1, 0]],
                  "steps": [dict(move=[0, 1, 0], scale=.6, paint="a"),
                            dict(move=[0, 18, 0], paint="b")],
                  "through": [["trunk", 1, 2]], "align": 1, "finish": "a"}
        model, tags = fixture(tunnel)
        self.assertEqual(inspect_contacts(model, tags)["self_pairs"], 0)
        self.assertEqual(2*len(model["vertices"]), len(model["faces"]))

    def test_digest_preserves_unedited_faces(self):
        original = socket()
        _, a = fixture(original)
        original["tip"][1] += 2
        _, b = fixture(original)
        x, y = (t["sample"]["region_sha256"] for t in (a, b))
        self.assertEqual(x["trunk"], y["trunk"])
        self.assertNotEqual(x["rim"], y["rim"])

    def test_reflected_focus_and_weld_guard(self):
        m, tags = fixture(socket(), mirror=True)
        ids, names, selected = _labels(tags, len(m["faces"]), "sample", "reflection", "rim")
        self.assertEqual(len(selected), 1)
        self.assertEqual(int(np.isin(ids, selected).sum()), 20)
        self.assertEqual(names[selected[0]]["half"], "reflection")
        with self.assertRaisesRegex(ValueError, "welded"):
            _variants(encode_model(m), m, ids, names, selected, [2, 0, 0])

    def test_missing_or_duplicated_cells(self):
        for selection in ([["trunk", 1, 4]], [["trunk", 0, 0]]*2,
                          [["trunk", 0, 0], ["trunk", 2, 2]]):
            with self.subTest(selection=selection), self.assertRaises(ValueError):
                fixture({**socket(), "from": selection})

    def test_collapsed_after_snap(self):
        b = socket()
        b["steps"][0] = dict(move=[0, -.1, 0], paint="a")
        with self.assertRaisesRegex(ValueError, "collapsed"):
            fixture(b)

    def test_pose_preserves_border_and_replays(self):
        base, a = fixture(socket())
        turn = dict(region="rim", axis=[0, 1, 0], degrees=15)
        posed, b = fixture(socket(), pose=[turn])
        self.assertNotEqual(base, posed)
        self.assertEqual(a["sample"]["region_sha256"]["trunk"], b["sample"]["region_sha256"]["trunk"])
        back, _ = fixture(socket(), pose=[turn, dict(turn, degrees=-15)])
        self.assertEqual(base, back)
        with self.assertRaisesRegex(ValueError, "nonzero"):
            fixture(socket(), pose=[dict(turn, axis=[0, 0, 0])])

    def test_refuse_negative_scale(self):
        with self.assertRaisesRegex(ValueError, "positive scale"):
            fixture({**socket(), "steps": [dict(move=[0, 1, 0], scale=-1, paint="a")]})
