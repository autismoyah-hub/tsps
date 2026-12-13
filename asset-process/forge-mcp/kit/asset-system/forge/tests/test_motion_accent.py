import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from asset_forge.motion_score import _smooth_response, accent_action, perform, score_motion


class TestAccent(unittest.TestCase):
    def setUp(self):
        self.rig = dict(joints=dict(root=dict(parent=None, origin=[0,0,0]),
                                    neck=dict(parent="root", origin=[0,1,2]),
                                    ear=dict(parent="neck", origin=[1,1,3])))
        self.clip = dict(cycles=11, move=dict(neck=[[0,0,0,0],[10,0,4,0]]),
                         turn=dict(root=[[0,0,0,0],[10,0,0,30]],
                                   neck=[[0,0,0,0],[5,40,0,0],[10,20,0,0]]))
        self.edit = dict(role="attack", keep=[5], pivots=dict(neck=[0,0,-2]),
                         beats=[dict(window=[1,3,3,5], turn=dict(neck=[0,22,0], ear=[0,-14,0])),
                                dict(window=[5,7,8,10], turn=dict(ear=[12,0,0])),
                                dict(window=[6,7,7,8], turn=dict(ear=[-2,0,0]))])

    def test_moving_pivot_and_overlap(self):
        clips = dict(attack=self.clip)
        summary = accent_action(self.rig, clips, self.edit)
        a, b = [perform(self.rig["joints"], "attack", c)[0] for c in (self.clip, clips["attack"])]
        fixed = [0,1,5,10]
        np.testing.assert_array_equal(a[fixed], b[fixed])
        self.assertEqual(summary["protected_score_poses"], len(fixed))
        for x in (a,b):
            pt = x[:,1,:,3] + x[:,1,:,:3] @ [0,0,-2]
            if x is a:
                baseline = pt
            else:
                np.testing.assert_allclose(pt, baseline, atol=1e-10)
        self.assertEqual(clips["attack"]["turn"]["ear"][7], [7,10,0,0])
        self.assertNotIn("ear", self.clip["turn"])

    def test_conflicts(self):
        for fields in [dict(role="walk"), dict(keep=[3]), dict(keep=[True]), dict(beats=[]),
                       dict(pivots=dict(ear=[0,0,float("nan")])), dict(pivots=dict(root=[0,0,1])),
                       dict(beats=[dict(window=[0,2,2,4], turn=dict(root=[1,0,0]))]),
                       dict(beats=[dict(window=[0,2,2,4], turn=dict(ear=[60,0,0]))]*2),
                       dict(beats=[dict(window=[0,3,2,4], turn=dict(ear=[12,0,0]))])]:
            with self.assertRaises(ValueError):
                accent_action(self.rig, dict(attack=self.clip), dict(self.edit, **fields))
        rig = dict(self.rig, motion_edit=dict(attack={"beats":[]}))
        with self.assertRaises(ValueError):
            accent_action(rig, dict(attack=self.clip), self.edit)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            rig, src = p/"rig", p/"src"
            rig.write_text(json.dumps(self.rig))
            src.write_text(json.dumps(dict(attack=self.clip, death=self.clip,
                                          idle=dict(cycles=5), walk=dict(cycles=5))))
            with self.assertRaises(ValueError):
                score_motion(rig, src, p/"bad", accent=self.edit, bearing={})
            self.assertFalse((p/"bad").exists())
            result = score_motion(rig, src, p/"out", accent=self.edit)
            self.assertEqual(json.loads((p/"out/accent.json").read_bytes()), self.edit)
            self.assertEqual((p/"out/source-score.json").read_bytes(), src.read_bytes())
            replay = score_motion(rig, p/"out/score.json", p/"again")
            self.assertEqual(result["poses_sha256"], replay["poses_sha256"])

    def test_two_signed_responses_and_delay(self):
        clip = dict(cycles=11, turn={"neck": [[0,0,0,0],[2,-10,0,0],[4,0,0,0],
                                             [6,20,0,0],[8,0,0,0],[10,0,0,0]]})
        clips = dict(attack=clip)
        beats = [dict(window=[0,1,9,10], turn=dict(ear=[0,dy,0]),
                      drive=dict(joint="neck", axis="x", rest=0, full=a, lag=1))
                 for a,dy in [(-10,24),(20,-12)]]
        accent_action(self.rig, clips, dict(role="attack", beats=beats))
        result = clips["attack"]["turn"]
        self.assertEqual(result["neck"], clip["turn"]["neck"])
        # The zero crossing has Hermite slope 20/3. Its neighbours see
        # signed drive magnitudes 2/3 and 7/12 before easing.
        np.testing.assert_allclose([row[2] for row in result["ear"]],
                                   [0,0,12,24,160/9,0,-539/72,-12,-6,0,0])
        beats[0]["drive"]["smooth"] = 3
        smoothed = dict(attack=clip)
        accent_action(self.rig, smoothed, dict(role="attack", beats=beats))
        self.assertAlmostEqual(smoothed["attack"]["turn"]["ear"][4][2], (12+24+160/9)/3)
        self.assertNotIn("ear", clip["turn"])

    def test_filter_centres_odd_and_even_spans(self):
        pulse = np.zeros(11)
        pulse[5] = 1
        for width in range(1, 11):
            wave = _smooth_response(pulse, width, "centered")
            np.testing.assert_allclose(wave, wave[::-1])
            self.assertAlmostEqual(wave.sum(), 1)
            self.assertAlmostEqual(wave @ np.arange(11), 5)
        np.testing.assert_allclose(_smooth_response(pulse, 4, "centered")[3:8],
                                   [.125, .25, .25, .25, .125])
        np.testing.assert_allclose(_smooth_response(np.arange(6.), 2, "centered"),
                                   [.25, 1, 2, 3, 4, 4.75])
        for width in range(1, 12):
            old = np.convolve(np.pad(pulse, (width-1, 0), mode="edge"),
                              np.ones(width)/width, mode="valid")
            np.testing.assert_array_equal(old, _smooth_response(pulse, width, "trailing"))

    def test_windowed_peaks_and_lag(self):
        clip = dict(cycles=11, turn={"neck":[[0,0,0,0],[5,15,0,0],[10,0,0,0]]})
        drive = dict(joint="neck", axis="x", rest=0, full=15, lag=0, smooth=4)
        def check(fields, window=(0,1,9,10)):
            beat = dict(window=list(window), turn=dict(ear=[0,10,0]), drive=dict(drive, **fields))
            resp = accent_action(self.rig, dict(attack=clip), dict(role="attack", beats=[beat]))
            return resp["responses"][0]
        lagged = check({})
        self.assertEqual(lagged["source"]["cycle"], 5)
        self.assertEqual(lagged["response"]["cycle"], 6)
        centered = check(dict(alignment="centered"))
        self.assertEqual(centered["shift_cycles"], 0)
        self.assertEqual(centered["response"]["draw"], 4)
        self.assertEqual(check(dict(alignment="centered", lag=2))["shift_cycles"], 2)
        self.assertEqual(check(dict(alignment="centered", lag=1, smooth=1))["shift_cycles"], 1)
        with self.assertRaises(ValueError):
            check(dict(alignment="both"))

    def test_unwitnessed_source(self):
        clip = dict(cycles=11, turn={"neck":[[0,0,0,0],[2,30,0,0],[4,0,0,0],[10,0,0,0]]})
        beat = dict(window=[4,6,6,8], turn=dict(ear=[0,12,0]),
                    drive=dict(joint="neck", axis="x", rest=0, full=30, lag=4))
        summary = accent_action(self.rig, dict(attack=clip), dict(role="attack", beats=[beat]))
        row = summary["responses"][0]
        self.assertIsNone(row["source"])
        self.assertIsNone(row["shift_cycles"])
        self.assertEqual(row["response"]["cycle"], 6)

    def test_drive_failures(self):
        drive = dict(joint="neck", axis="x", rest=0, full=40, lag=1)
        beat = dict(window=[0,1,9,10], turn=dict(ear=[0,20,0]), drive=drive)
        for bad in [dict(axis="xy"), dict(full=0), dict(rest=float("nan")), dict(full=-1),
                    dict(lag=11), dict(lag=False), dict(smooth=0), dict(smooth=1.5),
                    dict(joint="ear"), dict(extra=True)]:
            with self.assertRaises(ValueError):
                accent_action(self.rig, dict(attack=self.clip), dict(role="attack",
                              beats=[dict(beat, drive=dict(drive, **bad))]))
        with self.assertRaisesRegex(ValueError, "driver"):
            accent_action(self.rig, dict(attack=self.clip),
                          dict(role="attack", beats=[beat, self.edit["beats"][0]]))
        with self.assertRaisesRegex(ValueError, "Protected"):
            accent_action(self.rig, dict(attack=self.clip), dict(role="attack", beats=[beat], keep=[6]))
