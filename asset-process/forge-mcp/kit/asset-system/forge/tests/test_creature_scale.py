from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import json
from PIL import Image
from asset_forge.creature_scale import scout_creature_scale
from asset_forge.osrs_codec import encode_model


class ScaleTests(unittest.TestCase):
    def test_bounded_and_missing(self):
        for invalid in ([128, True], [128,128], [128], [8,10,12,16]):
            with self.assertRaises(ValueError):
                scout_creature_scale("absent", 1, invalid, "unused")
        with patch("asset_forge.creature_scale.paths.get_arena_view_exe", return_value=None):
            result = scout_creature_scale("absent", 1, [64, 128], "unused")
            self.assertIn("OSRS_ARENA_VIEW", result["missing"])

    def test_shots_and_receipt(self):
        from asset_forge.creature_scale import native, paths
        def shot(exe, cache, lines, directory, tick):
            frame = Image.new("RGB", (32, 32))
            if any(q.startswith("player") for q in lines):
                frame.paste((11,24,18), (10,10,18,24))
            for q in lines:
                if q.startswith("npc"):
                    left = 18 if q.split()[1]=="19880" else 14
                    frame.paste((51,40,5), (left,8,24,18))
            return frame
        with tempfile.TemporaryDirectory() as td, patch.object(native, "_arena_shot", side_effect=shot) as camera, \
                patch.object(native, "_run_cmd"), patch.object(paths, "get_arena_view_exe",return_value="arena"), \
                patch.object(paths, "get_rev239_cache_dir",return_value="cache"), patch.object(paths, "get_fxpack_py",return_value="pack"):
            model=Path(td)/"body.bin"
            model.write_bytes(encode_model(dict(vertices=[[0,0,0],[0,4,5],[1,2,3]],faces=[[0,1,2]],colors=[42])))
            out=Path(td)/"output"
            result=scout_creature_scale(model, 3, [64, 128], out)
            self.assertEqual(camera.call_count,24)
            self.assertEqual([v["relation"] for v in result["trials"]], ["touching","covered"])
            record=json.loads(Path(result["receipt"]).read_bytes())
            self.assertEqual(len(record["sha256"]),24)
            self.assertEqual(len(record["trials"]["128"]),4)
            with self.assertRaises(FileExistsError):
                scout_creature_scale(model, 3, [64, 128], out)
