import unittest
import numpy as np
from asset_forge.motion_fit import _interface
from asset_forge.motion_stage import stage_motion


class HingeTests(unittest.TestCase):
    def test_join_two_rings(self):
        ring=np.array([[5,1,0],[5,-1,0],[5,0,-1],[5,0,1]],float)
        a=np.vstack([ring,ring-10])
        b=np.vstack([ring,ring+15])
        q,n=_interface(a,b)
        np.testing.assert_allclose(q,[5,0,0])
        self.assertEqual(n["pairs"],4)
        self.assertEqual(n["inspect"],[])

    def test_sparse(self):
        p=np.array([[0.,1.,0.]])
        q,n=_interface(p,p+10)
        self.assertIn("sparse",n["inspect"])
        self.assertIn("separated",n["inspect"])

    def test_revision(self):
        with self.assertRaisesRegex(ValueError,"239"):
            stage_motion("absent","absent",1,1,1,242)
