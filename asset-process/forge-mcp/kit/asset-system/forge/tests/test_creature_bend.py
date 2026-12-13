"""Synthetic checks of the artist-space edit before grid rounding."""
from copy import deepcopy
import unittest

import numpy as np

from asset_forge.creature_skin import sculpt


def fixture():
    return dict(
        rings=[[[x, y, z] for x, y in ((-10, -10), (10, -10), (10, 10), (-10, 10))]
               for z in (0, 20)],
        start=[0, 0, -1], end=[0, 0, 21], paint="a", start_role="a", end_role="a",
        branches=[{"name": "ear", "from": [["trunk", 0, 0]],
                   "steps": [dict(move=[0, -10, 0], scale=.8, paint="a"),
                             dict(move=[0, -15, 0], scale=.5, paint="b")],
                   "tip": [0, -42, 10], "finish": "b"}])


def pose(s, angle=90, **options):
    return sculpt(dict(s, pose=[dict({"region": "ear", "axis": [1, 0, 0],
                                      "bend_degrees": angle}, **options)]))


class BranchArcTests(unittest.TestCase):
    def test_lengths_paint_and_root(self):
        s = fixture()
        original = deepcopy(s)
        v, f, r, tags = sculpt(s)
        w, g, roles, labels = pose(s)
        self.assertEqual(s, original)
        np.testing.assert_array_equal(f, g)
        self.assertEqual((r, tags), (roles, labels))
        np.testing.assert_array_equal(v[:10], w[:10])
        np.testing.assert_array_equal(v, pose(s, 0)[0])
        for start in (10, 14):
            def distances(p):
                ring = p[start:start+4]
                return np.linalg.norm(ring[:, None] - ring[None, :], axis=2)
            np.testing.assert_allclose(distances(v), distances(w))
        centres = [[0, -10, 10], w[10:14].mean(0), w[14:18].mean(0), w[18]]
        segments = np.diff(centres, axis=0)
        np.testing.assert_allclose(np.linalg.norm(segments, axis=1), [10, 15, 7])
        # The three midpoints are at distances 5, 17.5 and 28.5 along the branch.
        direction = np.arctan2(-segments[:, 2], -segments[:, 1])
        np.testing.assert_allclose(direction, np.array([5, 17.5, 28.5]) * np.pi / 64)

    def test_nested_socket_travels_with_parent(self):
        s = fixture()
        s["branches"].append({"name": "inset", "from": [["ear", 1, 0]],
                              "steps": [dict(move=[0, 0, -2], scale=.5, paint="b")],
                              "tip": [0, -27, 0], "finish": "a"})
        v, w = sculpt(s)[0], pose(s)[0]
        self.assertGreater(np.linalg.norm(w[-1] - v[-1]), 1)
        def offset(p):
            return p[19:] - p[[10, 11, 14, 15]].mean(axis=0)
        # The rigid inset rotates by the average of its two socket station angles.
        a = 17.5 * np.pi / 64
        c, t = np.cos(a), np.sin(a)
        np.testing.assert_allclose(offset(w), offset(v) @ [[1, 0, 0], [0, c, t], [0, -t, c]],
                                   atol=1e-12)

    def test_rigid_transform_follows_bend(self):
        s = fixture()
        w = pose(s, -50)[0]
        composite = pose(s, -50, degrees=180, pivot=[0, 0, 0], move=[1, 2, 3])[0]
        np.testing.assert_allclose(composite[10:], w[10:] * [1, -1, -1] + [1, 2, 3], atol=1e-12)

    def test_tunnel_at_either_end(self):
        s = fixture()
        b = s["branches"][0]
        b.pop("tip")
        b["through"] = [["trunk", 0, 2]]
        with self.assertRaisesRegex(ValueError, "tunnel"):
            pose(s)
        s = fixture()
        s["branches"].append({"name": "loop", "from": [["trunk", 0, 2]],
                              "through": [["ear", 1, 0]], "finish": "a"})
        with self.assertRaisesRegex(ValueError, "exit"):
            pose(s)

    def test_invalid_angle_axis_and_station(self):
        s = fixture()
        for a in (True, "90", float("nan"), float("inf"), -181, 180.01):
            with self.subTest(a=a), self.assertRaisesRegex(ValueError, "bend_degrees"):
                pose(s, a)
        with self.assertRaisesRegex(ValueError, "axis"):
            pose(s, axis=[0, 0, 0])
        s["branches"][0]["steps"][1]["move"] = [0, 0, 0]
        with self.assertRaisesRegex(ValueError, "centres"):
            pose(s)


if __name__ == "__main__":
    unittest.main()
