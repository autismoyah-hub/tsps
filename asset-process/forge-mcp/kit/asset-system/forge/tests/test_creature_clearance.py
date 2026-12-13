import unittest

import numpy as np

from asset_forge.creature_clearance import _choose, _sections, balance_creature_opening


class Apertures(unittest.TestCase):
    def setUp(self):
        self.lips = np.array([[[-5,0,0], [5,0,0], [0,1,0]],
                              [[-5,8,10], [5,8,10], [0,9,10]]],float)

    def test_sections_and_maximin(self):
        before = _sections(self.lips, 1, [-2,0,2], 0, 10, 256)
        shift, result = _choose(before, 256, 12)
        self.assertEqual(shift,-8)
        self.assertGreater(result.min(),before.min())
        self.assertEqual(_choose(before,256,3)[0],-3)
        adjusted = self.lips.copy()
        adjusted[1,:,1] += shift
        measured = _sections(adjusted, 1, [-2,0,2], 0, 10, 256)
        self.assertTrue(np.allclose(result,measured))
        self.assertEqual(_choose(measured,256,9)[0],0)
        side = _sections(adjusted[:,:,[1,0,2]], 0, [-2,0,2], 0, 10, 256)
        self.assertTrue(np.allclose(result,side))

    def test_solid_wall_cannot_be_an_opening(self):
        bridge = [[[-5,0,0],[5,0,0],[0,8,10]]]
        with self.assertRaises(ValueError):
            _sections(np.vstack([self.lips,bridge]),1,[0],0,10,256)
        with self.assertRaises(ValueError):
            _sections(self.lips,1,[50],0,10,256)

    def test_no_unbounded_edits(self):
        args = dict(boss_spec="",model_bin="",new_spec="",part="rim",depth="y",
                    sections=[0],lock=0,free=10,pitch=256,max_shift=9)
        for k,v in [("pitch",0),("max_shift",513),("sections",[0,0]),("sections",[True]),
                    ("sections",[]),("lock",10),("depth","z")]:
            with self.assertRaises(ValueError):
                balance_creature_opening(**dict(args,**{k:v}))
