import unittest
import numpy as np
from asset_forge.motion_roll import roll_fall


class RollTests(unittest.TestCase):
    def setUp(self):
        self.world = np.tile(np.eye(3,4),(32,1,1,1))
        self.pts = np.tile([[-5.,0.,0.],[5.,0.,0.],[-5.,0.,20.],[5.,0.,20.]],(32,1,1))
        self.spec = dict(keys=[[3,0],[28,94]],support=["rim"])
        self.ids = np.array([0,0,1,1])

    def test_contact_transfer(self):
        before = self.pts.copy()
        report = roll_fall(self.world,self.pts,self.spec,self.ids,["foot","rim"])
        np.testing.assert_allclose(self.pts[:4],before[:4])
        np.testing.assert_allclose(self.pts[:,:,2].min(1),0,atol=1.e-7)
        np.testing.assert_allclose(self.pts[4:24,1,0],5)
        np.testing.assert_allclose(self.pts, before @ self.world[:,0,:,:3].transpose(0,2,1) + self.world[:,0,None,:,3])
        self.assertEqual(report["bearings"][-1],"rim")

    def test_unintended_support(self):
        self.spec["support"]=["foot"]
        with self.assertRaisesRegex(ValueError,"finishes on rim"):
            roll_fall(self.world,self.pts,self.spec,self.ids,["foot","rim"])

    def test_excessive_speed(self):
        self.spec["keys"][-1]=[8,112]
        with self.assertRaisesRegex(ValueError,"more cycles"):
            roll_fall(self.world,self.pts,self.spec,self.ids,["foot","rim"])
