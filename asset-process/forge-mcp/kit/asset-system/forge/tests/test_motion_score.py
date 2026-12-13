import unittest

import numpy as np

from asset_forge.motion_score import _curve, _rotate, perform, stride
from asset_forge.native_motion import _angles


def yxz(x,y,z):
    return (_rotate([[0,y,0]]) @ _rotate([[x,0,0]]) @ _rotate([[0,0,z]]))[0]


class PerformanceTests(unittest.TestCase):
    def test_pole_both_directions_and_twist(self):
        for sign in (-1,1):
            data = np.array([yxz(sign*x,34,19) for x in range(82,101)])
            angles = np.rad2deg(_angles(data))
            self.assertLess(np.max(abs(np.diff(angles,axis=0))),1.01)
            np.testing.assert_allclose([yxz(*q) for q in angles],data,atol=1e-10)

    def test_branch_jump_between_keys(self):
        data = np.array([yxz(x,0,0) for x in [-89.9,-90.2]])
        mid = np.rad2deg(_angles(data)).mean(axis=0)
        np.testing.assert_allclose(yxz(*mid),yxz(-90.05,0,0),atol=1e-9)

    def test_curve_no_overshoot(self):
        keys=[[0,0,1,2],[4,12,2,6],[10,13,1,5],[18,0,1,2]]
        out=_curve(keys,18,True)
        self.assertTrue(np.all(out.max(0)==[13,2,6]))
        self.assertTrue(np.all(out.min(0)==[0,1,2]))
        with self.assertRaises(ValueError):
            _curve(keys,19,True)

    def test_wrapped_stride(self):
        v=stride(32,24,17,4,20,9)
        ticks=np.arange(24,42)
        np.testing.assert_allclose(np.diff(v[ticks%32],axis=0),[[0,4,0]]*17)
        self.assertGreater(v[:,2].max(),19)
        with self.assertRaises(ValueError):
            stride(32,0,32,4,20)

    def test_world_hierarchy_and_lock(self):
        joints=dict(root=dict(parent=None,origin=[0,0,70]),
                    hip=dict(parent="root",origin=[15,0,70]),
                    knee=dict(parent="hip",origin=[15,28,40]),
                    foot=dict(parent="knee",origin=[15,0,10]))
        spec=dict(cycles=21,feet=dict(foot="lock"),
                  turn=dict(root=[[0,0,0,0],[10,0,0,12],[20,0,0,0]]))
        w,contacts=perform(joints,'attack',spec)
        np.testing.assert_allclose(w[:,3,:,3],[[15,0,10]]*21)
        self.assertEqual(contacts["foot"],[0,20])
        for j in (2,3):
            lengths=np.linalg.norm(w[:,j,:,3]-w[:,j-1,:,3],axis=1)
            np.testing.assert_allclose(lengths,lengths[0])
        spec["move"]={"root":[[0,0,0,0],[20,0,0,130]]}
        with self.assertRaisesRegex(ValueError,"reach"):
            perform(joints,'attack',spec)

if __name__=='__main__':
    unittest.main()
