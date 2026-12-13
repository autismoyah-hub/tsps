import unittest
import numpy as np
from asset_forge.motion_gap import restore


class MarkerTests(unittest.TestCase):
    def test_turn(self):
        shape=np.array([[0,9,0],[2,4,3],[5,0,4],[3,0,0],[0,0,3],[0,1,4]],float)
        x=[]
        for a in np.linspace(-1,1,31):
            c,s=np.cos(a),np.sin(a)
            x.append((shape@np.array([[c,0,s],[0,1,0],[-s,0,c]]))+[0,3*c,0])
        track=np.array(x).tolist()
        for f in track[10:18]:f[1]=None
        y=restore(track,1,[10,18])
        self.assertNotEqual(y["choice"],0)
        np.testing.assert_allclose(y["track"],x,atol=1.e-8)
        self.assertIsNone(track[11][1])

    def test_duplicate_and_broken_observations(self):
        track=[[[1,2,3]]*4 for _ in range(14)]
        for f in track[4:9]:f[2]=None
        self.assertEqual(restore(track,2,[4,9])["choice"],0)
        track[0][0]=None
        with self.assertRaises(ValueError):
            restore(track,2,[4,9])
