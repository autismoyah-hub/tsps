import unittest

import numpy as np

from asset_forge.motion_curves import channels, between, guard_floor
from asset_forge.motion_score import _waves
from asset_forge.native_motion import _animation, _seat_fall, _blend_skin, _touch_floor


class ConstraintTests(unittest.TestCase):
    def test_wave_phase(self):
        w=dict(chain=["hub","a","b"],delay=2,gain=.5,keys=[[0,0,0,0],[4,0,8,0],[8,0,0,0]])
        arcs=_waves([w],w["chain"],[-1,0,1],8,True)
        self.assertEqual(arcs["b"][0,1],2)
        self.assertEqual(arcs["a"][6,1],4)
        with self.assertRaisesRegex(ValueError,"settled"):
            _waves([w],w["chain"],[-1,0,1],9,False)

    def test_landing_bearer(self):
        r=dict(joints={"wing":{},"keel":{}},landing=dict(begin=1,contact=3,support=["keel"]))
        world=np.zeros((6,2,3,4))
        xyz=np.ones((6,2,3))*20
        xyz[:,1,2]=10
        _seat_fall(world,xyz,r,np.arange(2),{})
        self.assertTrue(np.allclose(xyz[3:,1,2],0))
        self.assertEqual(xyz[2,1,2],5)
        xyz[3,0,2]=-1
        with self.assertRaisesRegex(ValueError,"wing"):
            _seat_fall(world,xyz,r,np.arange(2),{})

    def test_weight_band(self):
        m=dict(vertices=[[-10,0,0],[0,0,0],[10,0,0]],faces=[[0,1,2]],
               bone_weights=[[(0,255)] for _ in range(3)])
        manifest=dict(parts=dict(sail=dict(first_face=0,face_count=1)))
        rig=dict(joints=dict(root={},tip={}),flex=dict(sail=dict(child="tip",axis=[1,0,0],radius=9)))
        _blend_skin(m,manifest,rig,[-1,0],np.zeros((2,3)),np.zeros(3,int))
        self.assertEqual(m["bone_weights"],[[(0,255)],[(0,127),(1,128)],[(1,255)]])
        rig["flex"]["sail"]["axis"]=[0,0,0]
        with self.assertRaisesRegex(ValueError,"axis"):
            _blend_skin(m,manifest,rig,[-1,0],np.zeros((2,3)),np.zeros(3,int))

    def test_dense_guard(self):
        world=np.zeros((4,1,3,4))
        world[:,:,:,:3]=np.eye(3)
        world[:,0,2,3]=[1,0,0,1]
        raw,_,_=_animation(world,np.array([-1]),7,42,"attack")
        def skin(k):
            return -k[:,:,3:6]
        fixed,receipt=guard_floor(raw,[-1],4,False,skin)
        a=channels(raw,1,4,False)
        b=channels(fixed,1,4,False)
        self.assertEqual(receipt["changed"],1)
        self.assertTrue(np.array_equal(a["value"],b["value"]))
        self.assertLess(between(a,.5)[1,0,4],0)
        self.assertGreater(between(b,.5)[1,0,4],0)
        with self.assertRaises(ValueError):
            channels(raw[:-1],1,4,False)

    def test_contact_keeps_other_branch(self):
        rig=dict(joints={"root":{},"neck":{},"sole":{}},touch=dict(surface="lip",
            hinge="neck",window=[0,2,3,5],degrees=50))
        w=np.zeros((6,3,3,4))
        w[...,:3]=np.eye(3)
        w[:,1,2,3]=5
        old=w.copy()
        local=np.array([[0,-10,0],[1,-10,0],[-1,-10,1]])
        _touch_floor(w,dict(faces=[[0,1,2]]),dict(parts=dict(lip=dict(first_face=0,face_count=1))),
            rig,[-1,0,0],np.ones(3,int),local,None,{})
        np.testing.assert_allclose(w[:,[0,2]],old[:,[0,2]])
        np.testing.assert_allclose(w[[0,5]],old[[0,5]])
        np.testing.assert_allclose(w[2:4,1,2,:3]@local[0]+5,0,atol=1e-8)
