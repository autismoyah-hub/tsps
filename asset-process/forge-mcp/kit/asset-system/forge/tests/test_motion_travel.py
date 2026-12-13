import unittest
import numpy as np

from asset_forge.motion_curves import _handle_bound
from asset_forge.motion_score import retime_travel,perform


class TravelTests(unittest.TestCase):
    def setUp(self):
        self.walk=dict(cycles=24,speed=4,feet=dict(toe=dict(start=16,stance=12,lift=8)),
                       move=dict(body=[[0,0,0,0],[12.,0,0,2],[24,0,0,0]]))
        self.joints=dict(body=dict(parent=None,origin=[0,0,68]),
                         hip=dict(parent='body',origin=[0,0,65]),
                         knee=dict(parent='hip',origin=[0,46,32]),
                         toe=dict(parent='knee',origin=[0,0,7]))

    def test_stride_and_wrap(self):
        for speed in (2,4,8):
            walk=retime_travel(self.walk,speed)
            n=walk["cycles"]
            self.assertEqual(n*speed,96)
            poses,contacts=perform(self.joints,"walk",walk)
            a,b=contacts["toe"]
            self.assertGreater(b,n)
            planted=poses[np.arange(a,b+1)%n,3,:,3]
            np.testing.assert_allclose(np.diff(planted,axis=0),np.tile([0,speed,0],(b-a,1)),atol=1e-8)
        self.assertEqual(self.walk["cycles"],24)
        self.assertEqual(self.walk["feet"]["toe"]["start"],16)

    def test_no_retiming_ambiguous_tracks(self):
        for patch in (dict(waves=[{}]),dict(feet={"toe":"lock"}),dict(speed=-4),
                      dict(move=dict(body=[[0,0,0,0],[1,0,0,2],[24,0,0,0]]))):
            with self.assertRaises(ValueError):
                retime_travel(self.walk|patch,8)

    def test_handle_hulls(self):
        coeff=np.random.default_rng(102).normal(size=(2,50,3))
        t=np.linspace(0,1,1025)
        basis=np.column_stack([t*(1-t)**2,-(1-t)*t*t])
        size=np.linalg.norm(np.einsum("pi,ijk->pjk",basis,coeff),axis=2).max(axis=0)
        bound=_handle_bound(coeff)
        self.assertTrue(np.all(bound>=size-1.e-12))
        self.assertTrue(np.all(bound<1.04*size))
