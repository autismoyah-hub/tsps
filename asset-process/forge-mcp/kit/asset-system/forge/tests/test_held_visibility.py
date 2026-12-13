"""Negative controls for the native paired-view motion diagnostic."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from asset_forge.held_visibility import capture, compare, coverage, requested
from asset_forge.held_compare import compare_focus


def sample():
    return dict(lab_sha256="1"*64, views=[
        dict(pose="run", sequence=1707, frame=3, yaw=yaw, fit=fit, edge=False,
             pixels=7, wearer_pixels=80, covered_pixels=12, item_pixels=27,
             detail_on_wearer=0, solo_sha256="2"*64)
        for yaw in [1679, 655] for fit in ["male", "female"]])


class TestVisibility(unittest.TestCase):
    def test_cameras(self):
        row = dict(pose="run", frame=3, yaw=1679)
        self.assertEqual(requested({}), [])
        self.assertEqual(requested(dict(motion_checks=[row])), [row])
        for invalid in ([], [row, dict(row, yaw=655)], [dict(row, frame=True)],
                        [dict(row, yaw=2048)], [dict(row, frame=-1)], [dict(row, pose="idle")],
                        [dict(row, seq=9)], [dict(row, frame=i) for i in range(9)]):
            with self.subTest(checks=invalid), self.assertRaises(ValueError):
                requested(dict(motion_checks=invalid))

    def test_sequence_end(self):
        cfg = dict(motion_checks=[dict(pose="run", frame=3, yaw=1679)])
        with patch("asset_forge.held_visibility.subprocess.run") as cmd:
            cmd.return_value.stdout, cmd.return_value.stderr = b"frames=3", b""
            with self.assertRaisesRegex(ValueError, "outside sequence"):
                capture(None, None, None, "lab", "cache", dict(seqs=(1,2,3,4)), cfg, None, None, None, None)

    def test_masks(self):
        solo = Image.new("RGB", (3, 2), (76, 82, 87))
        solo.putpixel((1, 1), (0, 0, 0))
        solo.putpixel((2, 1), (0, 0, 0))
        detail = np.array([[0, 0, 0], [0, 1, 0]], bool)
        whole = np.array([[0, 1, 0], [0, 1, 0]], bool)
        row, proof = coverage(solo, detail, whole)
        self.assertEqual([row[k] for k in ("wearer_pixels", "covered_pixels", "item_pixels", "detail_on_wearer")],
                         [2, 1, 2, 1])
        self.assertEqual(proof.getpixel((1, 1)), (255, 174, 57))
        with self.assertRaises(ValueError):
            coverage(solo, whole, detail)
        with self.assertRaises(ValueError):
            coverage(solo, detail[:1], whole)

    def test_changed(self):
        a, b = sample(), sample()
        b["views"][0].update(pixels=0, covered_pixels=13)
        b["views"][1].update(pixels=0, covered_pixels=13, edge=True)
        b["views"][2].update(pixels=6)
        a["views"][3]["pixels"] = b["views"][3]["pixels"] = 0
        b["views"].reverse()
        self.assertEqual([r["flags"] for r in compare(a, b)],
                         [["lost", "more_wearer_covered"], ["clipped"], ["fewer_detail_pixels"], ["still_hidden"]])

    def test_mismatch(self):
        a = sample()
        self.assertIsNone(compare(None, None))
        for b in [None, dict(a, lab_sha256="3"*64), dict(a, views=a["views"][:3]),
                  dict(a, views=a["views"]*2)]:
            with self.assertRaises(ValueError):
                compare(a, b)
        for change in [dict(covered_pixels=81), dict(pixels=28), dict(detail_on_wearer=8),
                       dict(fit="unknown"), dict(solo_sha256="3"*64), dict(yaw=300), dict(frame=4), dict(frame=False), dict(yaw=[]),
                       dict(covered_pixels=None), dict(solo_sha256=None)]:
            b = copy.deepcopy(a)
            b["views"][0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                compare(a, b)

    def test_static_agreement_does_not_hide_motion_regression(self):
        views = [dict(fit=f, pose=p, sequence=1, frame=0, yaw=y, edge=False, pixels=2)
                 for f in ("male", "female") for p in ("stand", "cast") for y in (300, 812, 1324, 1836)]
        report = dict(forms={}, diagnostic_only=False, reference_sha256="x", fit_sha256s=["m","f"],
                      rev_era="rev239_osrs", focus_study=dict(views=views, stance="shadow", part="bell",
                      scope="native_repaint_diagnostic_only", motion=sample()))
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d)/"original", Path(d)/"trial"
            a.write_text(json.dumps(report))
            report["focus_study"]["motion"]["views"][0]["pixels"] = 0
            b.write_text(json.dumps(report))
            result = compare_focus(a, b)
            self.assertEqual(result["motion"][0]["flags"], ["lost"])
            self.assertIn("Reject a lost cue", result["next"])
