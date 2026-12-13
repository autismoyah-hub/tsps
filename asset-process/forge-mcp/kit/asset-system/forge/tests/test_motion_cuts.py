import unittest
import numpy as np
from asset_forge.motion_score import _waves
from asset_forge.motion_cuts import cuts


class CutTests(unittest.TestCase):
    def test_cut_duration(self):
        s = np.array([[[0,0,0],[0,0,0]],[[0,1,0],[0,5,0]],[[0,0,0],[0,1,0]]])
        data=cuts({"idle":(s,[1,3,1]),"attack":(s[:1],[2]),"death":(s,[1,1,1])},[0,1],["hub","tip"])
        self.assertEqual(data["idle->attack"]["window"],[1,3])
        self.assertEqual(data["idle->attack"]["joint"],"tip")
        self.assertEqual(data["idle->attack"]["median"],5.)
        self.assertEqual(data["idle->attack"]["last"],1.)
        self.assertNotIn("death->idle",data)

    def test_loop_join_restores_entry(self):
        args=(["hub","tip"],[-1,0],12,True)
        wave=dict(chain=args[0],delay=3,gain=1,keys=[[0,0,0,0],[6,0,45,0],[12,0,0,0]])
        raw=_waves([wave],*args)["tip"]
        self.assertGreater(raw[0,1],1)
        wave["join"]=3
        fixed=_waves([wave],*args)["tip"]
        self.assertEqual(fixed[0,1],0)
        self.assertTrue(np.array_equal(raw[3:10],fixed[3:10]))
        with self.assertRaisesRegex(ValueError,"join"):
            _waves([wave],args[0],args[1],13,False)
