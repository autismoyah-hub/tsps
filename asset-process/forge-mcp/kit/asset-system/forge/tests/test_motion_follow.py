import unittest
import numpy as np
from asset_forge.motion_score import _follow, perform


class FollowTest(unittest.TestCase):
    def setUp(self):
        self.turn = dict(a=[[0,0,0,0],[1,0,20,0],[40,0,20,0],[48,0,0,0]])
        self.row = dict(driver="a",joint="b",axis="y",gain=[1,0,-.5],period=16,damping=.45)

    def test_step_response(self):
        r = _follow([self.row],self.turn,["a","b"],49,False)["b"]
        t = np.arange(31)
        w = 2*np.pi/16
        d = .45*w
        b = np.sqrt(w*w-d*d)
        expected = 20*(1-np.exp(-d*t)*(np.cos(b*t)+(d/b)*np.sin(b*t)))
        np.testing.assert_allclose(r[1:32,0],expected,atol=1e-11)
        np.testing.assert_allclose(r[:,2],-.5*r[:,0])
        np.testing.assert_allclose(r[[0,-1]],0,atol=1e-12)

    def test_loop_periodic_even_with_slow_response(self):
        self.row.update(period=190,damping=.15)
        motif = [[0,0,0,0],[8,0,15,0],[16,0,0,0],[24,0,-15,0]]
        def repeat(n):
            return dict(a=[[t+32*i,x,y,z] for i in range(n) for t,x,y,z in motif]+[[32*n,0,0,0]])
        one = _follow([self.row],repeat(1),["a","b"],32,True)["b"]
        many = _follow([self.row],repeat(9),["a","b"],288,True)["b"]
        np.testing.assert_allclose(many,np.tile(one,(9,1)),atol=1e-11)
        self.assertGreater(np.ptp(one[:,0]),.1)

    def test_nonzero_terminal_angle_and_composition(self):
        self.turn["a"][-1][2]=4
        skeleton=dict(a=dict(parent=None,origin=[0,0,0]),b=dict(parent="a",origin=[1,0,0]))
        src=dict(cycles=49,turn=self.turn)
        x,_=perform(skeleton,"attack",src)
        y,_=perform(skeleton,"attack",dict(**src,follow=[self.row]))
        np.testing.assert_array_equal(x[:,0],y[:,0])
        np.testing.assert_array_equal(x[:,1,:,3],y[:,1,:,3])
        np.testing.assert_allclose(y[-1,0,:,:3].T@y[-1,1,:,:3][:,0],
                                   [np.cos(np.deg2rad(2)),-np.sin(np.deg2rad(2)),0],atol=1e-12)

    def test_refuses_ambiguous_receivers_and_overdrive(self):
        for bad in (dict(gain=[5,0,0]),dict(period=3),dict(damping=0),dict(axis="Y"),
                    dict(joint="a"),dict(driver="missing"),dict(period=float("nan")),
                    dict(gain=[4,0,0],damping=.15),dict(unknown=1)):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                _follow([dict(self.row,**bad)],self.turn,["a","b"],49,False)
        with self.assertRaises(ValueError):
            _follow([self.row,self.row],self.turn,["a","b"],49,False)
        with self.assertRaisesRegex(ValueError,"level foot"):
            perform(dict(a=dict(origin=[0,0,0],parent=None),b=dict(origin=[0,0,0],parent="a")),
                    "attack",dict(cycles=49,turn=self.turn,follow=[self.row],feet=dict(b="lock")))
