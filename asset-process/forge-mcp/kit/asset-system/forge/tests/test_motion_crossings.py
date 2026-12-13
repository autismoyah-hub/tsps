import unittest
import numpy as np
from asset_forge.motion_crossings import _hits, measure, _choose, _closed, _inside


class CrossingTest(unittest.TestCase):
    def setUp(self):
        self.a=np.array([[0,1,2]])
        self.b=np.array([[3,4,5]])
        self.points=np.array([[0.,0,0],[4,0,0],[0,4,0],
                              [1,1,-3],[1,1,2],[5,3,1]])

    def test_transverse_and_winding(self):
        for a,b in [(self.a,self.b),(self.b,self.a),(self.a[:,::-1],self.b[:,::-1])]:
            x=self.points.copy()
            y=x.copy()
            y[3:,0]+=10
            hits,face=_hits(np.array([x,y]),a,b)
            self.assertEqual(hits,[1,0])
            self.assertEqual(face,[[0,0],None])

    def test_tangent_coplanar_and_parallel(self):
        x=self.points.copy()
        x[3,2]=0
        y=x.copy()
        y[3:,2]=0
        z=y.copy()
        z[3:,2]=1
        self.assertEqual(_hits(np.array([x,y,z]),self.a,self.b)[0],[0,0,0])

    def test_preserve_requested_gain_when_safe(self):
        g=[1,0,0]
        gain,attempts=_choose(g,[[0,1,0]],lambda v:None)
        self.assertEqual(gain,g)
        self.assertEqual(len(attempts),1)

    def test_enclosed_vertex_and_boundary(self):
        shell=np.array([[0,1,2],[0,3,1],[1,3,2],[2,3,0]])
        v=np.array([[0.,0,0],[4,0,0],[0,4,0],[0,0,4],[1,1,1],
                    [3,3,3],[1,1,2],[1,0,1],[0,0,0]])
        self.assertTrue(_closed(shell))
        self.assertFalse(_closed(shell[1:]))
        self.assertFalse(_closed(np.vstack((shell,shell[:1]))))
        self.assertEqual(_inside(v,np.arange(4,9),shell),4)
        self.assertEqual(_inside(v,np.arange(4,9),shell[:,::-1]),4)
        self.assertIsNone(_inside(v,np.arange(5,9),shell))
        flipped=shell.copy()
        flipped[1]=shell[1,::-1]
        self.assertFalse(_closed(flipped))

    def test_guard_order_and_exhaustion(self):
        def inspect(g):
            return dict(cycle=3) if g[0]>.5 else None
        gain,attempts=_choose([1,0,0],[[.7,0,0],[.4,0,0],[0,0,0]],inspect)
        self.assertEqual(gain,[.4,0,0])
        self.assertEqual(len(attempts),3)
        with self.assertRaisesRegex(ValueError,"Every proposed gain"):
            _choose([1,0,0],[[.7,0,0]],inspect)
        with self.assertRaisesRegex(ValueError,"finite"):
            _choose([0,0,0],[[float("inf"),0,0]],inspect)

    def test_tracks_independent_and_incremental(self):
        x=self.points.copy()
        y=x.copy()
        y[3:,2]+=10
        jobs=[(["first","second"],(2,self.a),(7,self.b))]
        result=[]
        measure(result,jobs,np.array([0.,.5]),np.array([x,y]),np.array([y,y]))
        measure(result,jobs,np.array([1.]),x[None],x[None])
        self.assertEqual(result[0]["native"],[1,0,1])
        self.assertEqual(result[0]["sampled"],[0,0,1])
        self.assertEqual(result[0]["sampled_peak"],dict(cycle=1.,pairs=1,example_faces=[2,7]))
