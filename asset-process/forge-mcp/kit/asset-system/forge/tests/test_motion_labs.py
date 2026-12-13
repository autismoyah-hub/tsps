"""Motion capability must come from decoded samples on each fit."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image
from asset_forge import motion_labs as labs


class MotionLabTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.primary = Path(tmp.name)/"still viewer"
        self.alternate = Path(tmp.name)/"pose viewer"
        self.primary.write_bytes(b"viewer")
        self.alternate.write_bytes(b"poses")
        self.env = patch.dict(os.environ, OSRS_FORGE_STRICT_ISOLATION="1",
                              OSRS_W1B_LAB_EXE=str(self.primary), OSRS_W1B_TRACK_LABS=str(self.alternate))
        self.env.start()
        self.addCleanup(self.env.stop)
        cap = patch("asset_forge.armour_seams._capture")
        self.capture = cap.start()
        self.addCleanup(cap.stop)
        self.entries = ["one", "two"]

    def shot(self, value=1, *, frame=0, face=None):
        pixels = Image.new("RGB", (120,150))
        pixels.putpixel((34,38), (value,0,0))
        v = np.array([[0,0,0],[1,0,0],[1,1,0]], float)
        f = np.array([[0,1,2]] if face is None else face)
        return [(frame,None,v,f)], pixels

    def test_discovery_never_executes_a_lab(self):
        data = labs.capabilities()
        self.assertEqual(data["status"], "untested")
        self.assertEqual(data["entries"], ["primary", "alternate-1"])
        self.capture.assert_not_called()

    def test_trusted_primary_stays_primary(self):
        self.capture.side_effect = [self.shot(), self.shot()]
        path, record = labs.require("cache", self.entries, 808)
        self.assertEqual(path, self.primary.resolve())
        self.assertEqual(len(record["attempts"]), 1)
        self.assertEqual(self.capture.call_count, 2)
        self.primary.write_bytes(b"replacement")
        with self.assertRaisesRegex(RuntimeError, "changed"):
            labs.check_identity(path, record)

    def test_matching_both_and_no_env_change(self):
        self.capture.side_effect = [RuntimeError("no poses"), self.shot(10), self.shot(10),
                                    self.shot(11), self.shot(11)]
        path, record = labs.require("cache", self.entries, 808)
        self.assertEqual(path, self.alternate.resolve())
        self.assertEqual(record["source"],"alternate-1")
        self.assertEqual(record["attempts"][0]["issue"], "RuntimeError")
        self.assertEqual(set(record["attempts"][1]["matched_actor_pixels"]), {"male_fit","female_fit"})
        self.assertEqual(os.environ["OSRS_W1B_LAB_EXE"], str(self.primary))
        self.assertEqual([c.kwargs["track"] for c in self.capture.call_args_list],
                         [True, True, False, True, False])

    def test_one_changed_pixel_on_second_fit_blocks_comparison(self):
        self.capture.side_effect = [self.shot(), RuntimeError(), self.shot(), self.shot(), self.shot(4), self.shot()]
        path, record = labs.select("cache", self.entries, 808)
        self.assertIsNone(path)
        self.assertEqual(record["issue"], "RuntimeError")
        self.assertEqual(record["attempts"][1]["issue"], "different_actor_pixels")
        self.assertEqual(record["fits"], ["male_fit"])

    def test_wrong_frame_or_faces_never_count(self):
        self.capture.side_effect = [self.shot(frame=1), self.shot(face=[[0,1,4]])]
        with self.assertRaisesRegex(RuntimeError, "OSRS_W1B_TRACK_LABS"):
            labs.require("cache", self.entries, 808)

    def test_relative_duplicate_and_missing(self):
        duplicate = self.primary.with_name("another path")
        duplicate.write_bytes(self.primary.read_bytes())
        os.environ["OSRS_W1B_TRACK_LABS"] = os.pathsep.join(["./relative",str(duplicate),str(duplicate)+"x"])
        self.capture.side_effect = RuntimeError()
        path, record = labs.select("cache", self.entries, 808)
        self.assertIsNone(path)
        self.assertEqual([item["issue"] for item in record["attempts"]],
                         ["RuntimeError", "absolute_path_required", "duplicate_binary","FileNotFoundError"])
        self.assertEqual(self.capture.call_count,1)

    def test_missing_primary_cannot_be_bypassed(self):
        self.primary.unlink()
        path, record = labs.select("cache", self.entries, 808)
        self.assertIsNone(path)
        self.assertEqual(record["issue"], "missing_primary")
        self.capture.assert_not_called()

    def test_empty_actor_is_never_a_sample(self):
        os.environ["OSRS_W1B_TRACK_LABS"] = ""
        self.capture.return_value = self.shot(0)
        path, record = labs.select("cache", self.entries, 808)
        self.assertIsNone(path)
        self.assertEqual(record["issue"], "ValueError")

    def test_no_candidates_in_isolation(self):
        os.environ["OSRS_W1B_LAB_EXE"] = os.environ["OSRS_W1B_TRACK_LABS"] = ""
        self.assertEqual(labs.select("cache", self.entries, 808)[1]["status"],"unconfigured")
        self.capture.assert_not_called()
