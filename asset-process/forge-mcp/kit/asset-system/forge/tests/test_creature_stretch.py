"""Verify local surface measurements separately from artistic evaluation."""
import unittest

import numpy as np

from asset_forge.creature_edit import _region_faces, _stretch


class SurfaceStretch(unittest.TestCase):
    def setUp(self):
        # Include a large planar face and a sliver from a second region.
        self.ref = np.array([[[0, 0, 0], [20, 0, 0], [8, 20, 0]],
                             [[0, 0, 0], [1, 0, 0], [0, 1, 0]]], dtype=float)
        self.source = (13, ["socket", "tip"], self.ref)

    def compare(self, new, edit=("socket", "tip")):
        return _stretch(self.source, (*self.source[:2], new), list(edit))

    def test_rotation_and_translation_are_rigid(self):
        turn = self.ref[:, :, [2, 0, 1]] + [23, -5, 17]
        self.assertEqual(self.compare(turn)["peak_abs_log"], 0)

    def test_compression_and_expansion_are_symmetric(self):
        for ratio in (.5, 2):
            measured = self.compare(self.ref*ratio)
            self.assertAlmostEqual(measured["median_abs_log"], np.log(2))
            self.assertAlmostEqual(measured["p95_abs_log"], np.log(2))
            self.assertAlmostEqual(measured["peak_abs_log"], np.log(2))

    def test_weighting_does_not_hide_worst_face(self):
        new = self.ref.copy()
        new[1] *= [3, .25, 1]
        measured = self.compare(new)
        self.assertEqual(measured["p95_abs_log"], 0)
        self.assertAlmostEqual(measured["peak_abs_log"], np.log(4))
        face = measured["worst"]
        self.assertEqual((face["region"], face["face_index"]), ("tip", 14))
        self.assertAlmostEqual(face["short_ratio"], .25)
        self.assertAlmostEqual(face["long_ratio"], 3)
        self.assertEqual(self.compare(new, ["socket"])["peak_abs_log"], 0)

    def test_shear_independent_of_triangle_corner_order(self):
        shear = self.ref @ np.array([[1., 1., 0.], [0., 1., 0.], [0., 0., 1.]])
        for i in range(3):
            a, b = (np.roll(v, i, axis=1) for v in (self.ref, shear))
            measure = _stretch((3, ["a", "b"], a), (3, ["a", "b"], b), ["a"])
            self.assertAlmostEqual(measure["worst"]["long_ratio"], (1+np.sqrt(5))/2)

    def test_both_mirrored_sides_use_final_author_coordinates(self):
        model = dict(vertices=[[1,-3,2], [2,-4,0], [9,-2,2]], faces=[[0,1,2], [2,1,0]])
        row = dict(first_face=0, face_count=2, mirrored=True, regions=["cheek"])
        start, names, xyz = _region_faces(model, row)
        self.assertEqual((start, names), (0, ["cheek", "cheek"]))
        np.testing.assert_array_equal(xyz[0], [[1,2,3], [2,0,4], [9,2,2]])
        np.testing.assert_array_equal(xyz[1], xyz[0,::-1])
        with self.assertRaisesRegex(ValueError, "count"):
            _region_faces(model, dict(row, mirrored=False))

    def test_bad_inputs_fail_before_suggesting_a_face(self):
        with self.assertRaisesRegex(ValueError, "correspondence"):
            _stretch(self.source, (14, self.source[1], self.ref), ["tip"])
        with self.assertRaisesRegex(ValueError, "No faces"):
            self.compare(self.ref, ["missing"])
        with self.assertRaisesRegex(ValueError, "collapsed"):
            self.compare(self.ref * [1,0,1])
        with self.assertRaisesRegex(ValueError, "collapsed"):
            _stretch((13, self.source[1], self.ref * 0), self.source, ["tip"])
