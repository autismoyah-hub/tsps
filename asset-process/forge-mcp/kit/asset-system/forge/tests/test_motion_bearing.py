from pathlib import Path
import json
import tempfile
import unittest

import numpy as np

from asset_forge.motion_score import score_motion, seat_turn, perform


class TestBearing(unittest.TestCase):
    def setUp(self):
        self.joints = dict(root=dict(parent=None, origin=[0,0,0]),
                           load=dict(parent="root", origin=[1,2,3]),
                           rim=dict(parent="load", origin=[1,3,3]))
        self.edit = dict(role="death", joint="load", start=2, offset=[1,0,-2])
        self.clip = dict(cycles=6, turn=dict(
            root=[[0,0,0,0],[5,30,0,0]],
            load=[[0,0,0,0],[2,0,0,20],[4,0,0,90],[5,0,0,90]]))

    def test_point_under_moving_parent(self):
        new = seat_turn(self.joints, self.clip, self.edit)
        a, b = [perform(self.joints, "death", c)[0] for c in (self.clip, new)]
        np.testing.assert_array_equal(a[:3], b[:3])
        np.testing.assert_array_equal(a[:,:,:,:3], b[:,:,:,:3])
        np.testing.assert_allclose(b[:,1,:,3]-a[:,1,:,3], b[:,2,:,3]-a[:,2,:,3], atol=1e-10)
        x = b[:,1,:,:3] @ self.edit["offset"] + b[:,1,:,3]
        local = np.einsum("tji,tj->ti",b[:,0,:,:3],x-b[:,0,:,3])
        np.testing.assert_allclose(local[3:], [local[2]]*3)
        self.assertNotIn("move", self.clip)

    def test_refuse(self):
        for fields in [dict(role="idle"),dict(start=True),dict(start=5),dict(start=-1),
                       dict(offset=[1,2]),dict(offset=[0,0,1]),dict(offset=[False,1,2]),
                       dict(offset=[float("nan"),2,3]),dict(joint="root"),dict(extra=1)]:
            with self.assertRaises(ValueError):
                seat_turn(self.joints, self.clip, dict(self.edit, **fields))
        for fields in [dict(move={"load":[]}),dict(waves=[dict(chain=["root","load"])]),
                       dict(follow=[dict(joint="load")])]:
            with self.assertRaises(ValueError):
                seat_turn(self.joints, dict(self.clip, **fields), self.edit)

    def test_score_replay_and_guards(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            rig, score = d/"rig", d/"score"
            rig.write_text(json.dumps(dict(joints=self.joints)))
            score.write_text(json.dumps(dict(idle=dict(cycles=4),walk=dict(cycles=4),
                                             attack=dict(cycles=4),death=self.clip)))
            for arg in [dict(blend={}),dict(travel_speed=1),dict(clearance={})]:
                with self.assertRaises(ValueError):
                    score_motion(rig,score,d/"bad",bearing=self.edit,**arg)
            result = score_motion(rig,score,d/"take",bearing=self.edit)
            self.assertLess(result["bearing_drift_after"],1e-8)
            self.assertGreater(result["bearing_drift_before"],0.5)
            self.assertEqual((d/"take/source-score.json").read_bytes(),score.read_bytes())
            again = score_motion(rig,d/"take/score.json",d/"replay")
            self.assertEqual(result["poses_sha256"],again["poses_sha256"])
