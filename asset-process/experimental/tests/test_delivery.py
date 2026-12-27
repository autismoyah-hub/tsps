"""Check a clean handoff, file boundaries and recovery from failed work."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import trimesh as tr
from PIL import Image, features

HERE = Path(__file__).resolve().parents[1]
KIT = HERE.parent / "kit"
sys.path[:0] = [str(HERE), str(KIT)]
import run
from example.build import build
from osrskit import config
from osrskit.asset import FAILED
from study import files
from study.drawing import board
from study.source import inspect, original, reference


class Delivery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="new maker ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "body"
        self.folder.mkdir()
        self.scratch = self.root / "scratch"
        self.cache = self.root / "dummy-cache"
        self.cache.mkdir()
        env = patch.dict(os.environ, {"OSRSKIT_CACHE239": str(self.cache),
                                      "OSRSKIT_SCRATCH": str(self.scratch)})
        env.start()
        config.path.cache_clear()
        self.addCleanup(config.path.cache_clear)
        self.addCleanup(env.stop)

    def test_example_in_an_unrelated_working_folder(self):
        cmd = [sys.executable, "-I", str(HERE / "run.py")]
        dest = self.root / "dry run"
        result = subprocess.run(cmd + ["demo", dest.name], cwd=self.root, capture_output=True,
                                text=True, errors="replace", timeout=180)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(".study-", result.stdout)
        self.assertFalse(self.scratch.exists())
        self.assertFalse(any(self.cache.iterdir()))
        self.assertEqual({f.name for f in (dest/"maker").iterdir()}, {"sheet.png","above.png","BRIEF.md"})
        self.assertEqual(sorted(p.name for p in (dest/"selector").iterdir()), ["01.glb","02.glb","choices.png"])
        self.assertTrue((dest/"fit.png").is_file())
        report = json.loads((dest/"checks.json").read_text(encoding="utf8"))
        self.assertEqual((report["height"], report["triangles"], report["issues"]), (230, 1810, []))
        # Prove the copied builder stands alone with only the kit.
        shutil.copyfile(dest/"worked"/"build.py", self.folder/"build.py")
        subprocess.run([sys.executable, "-I", str(KIT/"osrs.py"), "run", "build.py"], cwd=self.folder,
                       check=True, timeout=60)
        for name in ("asset.json", "model.bin"):
            self.assertEqual((self.folder/name).read_bytes(), (dest/"worked"/name).read_bytes())
        # A swapped or one-sided breast marking can leave every outline unchanged.
        body, _ = reference(self.folder)
        im = board(body, [(0, 0), (180, 0)], 200, 300)
        pixels = np.asarray(im, dtype=int)
        for x in (82, 118):
            front = pixels[190, x]
            back = pixels[135, x+200]  # Above the dark tail.
            self.assertGreater(front[0], front[2]+30)
            self.assertGreater(back[2], back[0]+30)

    def test_contract_mismatch_stale_build_and_broken_input(self):
        build(self.folder)
        report = inspect(self.folder, height=250, size=3)
        self.assertEqual(len(report["issues"]), 2)
        with redirect_stdout(StringIO()):
            self.assertEqual(run.main(["sheet", "inspect", str(self.folder), "--high", "250"]), 1)
        (self.folder/FAILED).write_text("failed")
        for action in (inspect, reference):
            with self.assertRaisesRegex(ValueError, "failed"):
                action(self.folder)
        (self.folder/FAILED).unlink()
        (self.folder/"model.bin").write_bytes(b"broken")
        with self.assertRaisesRegex(ValueError, "game model"):
            inspect(self.folder)

    def test_do_not_follow_external_model_paths(self):
        outside = self.root / "outside.bin"
        outside.write_bytes(b"unchanged")
        for value in ["../outside.bin", str(outside), "1234", "script.py"]:
            (self.folder/"asset.json").write_text(json.dumps({"models": [value]}))
            with self.assertRaises(ValueError):
                original(self.folder)
        self.assertEqual(outside.read_bytes(), b"unchanged")

    def test_no_partial_packet_or_overwrite_on_failure(self):
        target = self.root / "study"
        with self.assertRaisesRegex(RuntimeError, "lost"):
            with files.packet(target) as draft:
                (draft/"sheet.png").write_bytes(b"partial")
                raise RuntimeError("lost")
        self.assertFalse(target.exists())
        self.assertEqual(list(self.root.glob(".study-*")), [])
        with self.assertRaises(FileExistsError):
            with files.packet(target) as draft:
                target.mkdir()
                (target/"friend.txt").write_text("in use")
        self.assertEqual((target/"friend.txt").read_text(), "in use")
        self.assertEqual(list(self.root.glob(".study-*")), [])
        with self.assertRaisesRegex(ValueError, "read-only"):
            files.fresh(HERE/"invalid-output.png")

    def test_private_scratch_lifetime_and_low_space(self):
        (self.cache/"main_file_cache.dat2").write_bytes(b"original")
        keep = self.scratch/"overlays"/"other"
        keep.mkdir(parents=True)
        (keep/"done").write_bytes(b"unrelated")
        before = config.path("scratch")
        with patch("study.reviewer.shutil.disk_usage") as disk:
            disk.return_value.free = 29 << 30
            with self.assertRaisesRegex(ValueError, "free"):
                with files.native_scratch():
                    self.fail("rendered on a low volume")
            disk.return_value.free = 40 << 30
            for fail in (False, True):
                try:
                    with files.native_scratch():
                        work = config.path("scratch")
                        self.assertEqual(work.parent, self.scratch.resolve())
                        self.assertNotEqual(work, before)
                        (work/"cache-copy").write_text("tiny")
                        if fail:
                            raise RuntimeError("renderer interrupted")
                except RuntimeError as exc:
                    self.assertTrue(fail)
                    self.assertIn("interrupted", str(exc))
                self.assertFalse(work.exists())
                self.assertEqual(config.path("scratch"), before)
                self.assertEqual(os.environ["OSRSKIT_SCRATCH"], str(before))
        self.assertEqual((keep/"done").read_bytes(), b"unrelated")
        self.assertEqual((self.cache/"main_file_cache.dat2").read_bytes(), b"original")

    def test_reject_ambiguous_or_unreadable_files(self):
        for name, source, message in [
                ("external", {"images": [{"uri": "../some.png"}]}, "Embed"),
                ("posed", {"skins": [{}]}, "static"),
                ("compressed", {"extensionsRequired": ["other"]}, "uncompressed"),
                ("transform", {"materials": [{"pbrMetallicRoughness": {
                    "baseColorTexture": {"texCoord": 1}}}]}, "UV set"),
                ("wrong-wrap", {"samplers": [{"wrapS": 33071}]}, "wrapping")]:
            data = json.dumps(source).encode()
            data += b" " * (-len(data) % 4)
            path = self.root / (name+".glb")
            path.write_bytes(struct.pack("<4sIII4s",b"glTF",2,20+len(data),len(data),b"JSON")+data)
            with self.assertRaisesRegex(ValueError, message):
                reference(path, 230)
        with self.assertRaisesRegex(ValueError, "binary glTF"):
            path.write_bytes(b"broken")
            reference(path, 230)
        with redirect_stderr(StringIO()):
            for bad in (["--size","0"], ["--high","nan"], ["--sheet-only","--full"], ["--siz","3"]):
                with self.assertRaises(SystemExit):
                    run.main(["sheet", "brief", "dummy", "out", *bad])

    def test_transformed_materials_do_not_merge_or_reverse(self):
        scene = tr.Scene()
        for sign, colour in ((-1, [255, 0, 0, 255]), (1, [0, 0, 255, 255])):
            model = tr.creation.box()
            mat = tr.visual.material.PBRMaterial(baseColorFactor=colour)
            model.visual = tr.visual.texture.TextureVisuals(material=mat)
            matrix = np.eye(4)
            matrix[0, 0], matrix[0, 3] = sign, sign
            scene.add_geometry(model, transform=matrix)
        source = self.root / "pair.glb"
        source.write_bytes(scene.export(file_type="glb"))
        body, _ = reference(source, 100)
        im = board(body, [(0, 0), (180, 0)], 300, 120)
        for x, channel in [(55, 2), (245, 0), (355, 0), (545, 2)]:
            rgb = im.getpixel((x, 60))
            self.assertGreater(rgb[channel], 180)
            self.assertEqual(rgb[2-channel], 0)

    @unittest.skipUnless(features.check("webp"), "Pillow lacks WebP")
    def test_self_contained_webp_texture(self):
        model = tr.creation.box()
        mat = tr.visual.material.PBRMaterial(baseColorTexture=Image.new("RGB",(8,8),(34,201,87)))
        model.visual = tr.visual.texture.TextureVisuals(uv=np.full((8, 2), .5), material=mat)
        file = self.root / "painted.glb"
        file.write_bytes(tr.exchange.gltf.export_glb(model, extension_webp=True))
        body, _ = reference(file, 100)
        self.assertGreater(board(body, [(0,0)], 80, 80).getpixel((40,40))[1], 160)


if __name__ == "__main__":
    unittest.main()
