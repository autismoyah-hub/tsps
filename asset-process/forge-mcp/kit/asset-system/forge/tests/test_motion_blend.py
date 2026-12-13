import unittest
import numpy as np
from asset_forge.motion_score import _curve, blend_turns


class BlendTests(unittest.TestCase):
    def setUp(self):
        self.source = dict(cycles=10, turn=dict(tip=[[0,0,0,0],[4,5,9,0],[10,0,0,0]]))
        self.edit = dict(role="walk", window=[2,4,5,8], turn=dict(tip=[[0,0,0,0],[5,0,20,0],[10,0,0,0]]))

    def test_protection(self):
        out = blend_turns(self.source, "walk", self.edit)
        new, old, proposal = (_curve(x["turn"]["tip"],10,True) for x in (out,self.source,self.edit))
        np.testing.assert_array_equal(old[[0,1,2,8,9]], new[[0,1,2,8,9]])
        np.testing.assert_allclose(proposal[4:6],new[4:6])
        np.testing.assert_allclose(new[3],.5*(old[3]+proposal[3]))
        self.assertEqual(len(self.source["turn"]["tip"]),3)

    def test_guards(self):
        for patch in (dict(window=[0,1,2,10]), dict(window=[1,5,4,7]), dict(turn={}),
                      dict(turn=dict(tip=[[0,0,0,0],[5,0,-180,0],[10,0,0,0]]))):
            with self.assertRaises(ValueError):
                blend_turns(self.source, "walk", dict(self.edit, **patch))
        with self.assertRaises(ValueError):
            blend_turns(dict(self.source,follow=[dict(driver="tip")]), "walk", self.edit)
