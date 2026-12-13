"""Exercise the shipped guide, pack identity, safe edits and cue visibility offline."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from PIL.PngImagePlugin import PngInfo

from asset_forge.interface_ink import inspect_ink
from asset_forge.interface_layout import arrange
from asset_forge.interface_pack import compile_interface
from asset_forge.interface_revision import revise_interface


class StoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        guide = Path(__file__).resolve().parents[1] / "playbooks/ui_interface.md"
        example = guide.read_text("utf8").split("```json", 1)[1].split("```", 1)[0]
        self.data = json.loads(example)
        Image.new("RGB", (160, 96), "#fde6ad").save(self.root / "concept.png")
        self.source = self.root / "spec.json"
        self.pack = self.root / "pack"
        self.request = self.root / "edit.json"
        self.write_spec()

    def write_spec(self):
        self.source.write_text(json.dumps(self.data), encoding="utf8")

    def test_guide_yields_reproducible_host_files(self):
        result = compile_interface(self.source, self.pack)
        self.assertEqual(result["states"], 2)
        report = json.loads(Path(result["report_path"]).read_bytes())
        self.assertIn("plugins/interface/beacon.plugin.js", report["files"])
        self.assertFalse(report["requires_host_logic"])
        for name, digest in report["files"].items():
            self.assertEqual(hashlib.sha256((self.pack/name).read_bytes()).hexdigest(), digest)
        with self.assertRaises((FileExistsError, ValueError)):
            compile_interface(self.source, self.pack)

    def test_unreachable_and_stale_panels_cannot_ship(self):
        self.data["story"]["dark"]["on"]["toggle"] = "dark"
        self.write_spec()
        with self.assertRaisesRegex(ValueError, "Unreachable"):
            compile_interface(self.source, self.pack)
        self.assertFalse(self.pack.exists())
        del self.data["story"]["dark"]["on"]["toggle"]
        self.write_spec()
        with self.assertRaisesRegex(ValueError, "transition mismatch"):
            compile_interface(self.source, self.pack)

    def test_revision_and_undo_restore_host_payload(self):
        compile_interface(self.source, self.pack)
        before = json.loads((self.pack/"interface.json").read_bytes())
        edit = dict(kind="box", control="toggle", value=[15, 44, 132, 36])
        req = dict(edits=[edit], compare_report="pack/interface.json",
                   protect=[k for k in before["files"] if k.endswith(".png")])
        self.request.write_text(json.dumps(req))
        changed = revise_interface(self.source, self.request, self.root/"changed")
        back = revise_interface(changed["spec_file"], changed["undo"], self.root/"restored")
        self.assertEqual(before["files"], json.loads(Path(back["report"]).read_bytes())["files"])
        self.assertEqual(self.data, json.loads(self.source.read_bytes()))
        self.assertNotEqual(before["files"], json.loads(Path(changed["report"]).read_bytes())["files"])

    def test_failed_protection_never_publishes(self):
        compile_interface(self.source, self.pack)
        edit = dict(kind="box", control="toggle", value=[15, 44, 132, 36])
        req = dict(edits=[edit], compare_report="pack/interface.json",
                   protect=["plugins/interface/beacon.widgets.json"])
        self.request.write_text(json.dumps(req))
        destination = self.root/"changed"
        with self.assertRaisesRegex(ValueError, "Protected"):
            revise_interface(self.source, self.request, destination)
        self.assertFalse(destination.exists())

    def test_odd_width_and_repeated_slot(self):
        parts = [dict(slot="a"), dict(slot="b", weight=2), dict(slot="c", px=8)]
        tree = dict(axis="x", gap=1, parts=parts)
        self.assertEqual(arrange(tree, [3, 2, 41, 10]),
                         dict(a=[3, 2, 10, 10], b=[14, 2, 21, 10], c=[36, 2, 8, 10]))
        parts[1]["slot"] = "a"
        with self.assertRaisesRegex(ValueError, "Repeated slot"):
            arrange(tree, [3, 2, 41, 10])

    def test_ink_loss_and_mismatched_state(self):
        def fixture(name, role, intent, value):
            tag = PngInfo()
            tag.add_text("forge_ui_intent", intent)
            tag.add_text("forge_ui_role", role)
            path = self.root / (name + ".png")
            Image.new("L", (8, 6), value).save(path, pnginfo=tag)
            return path
        ref = fixture("text", "reference", "on", 230)
        base = fixture("base", "underpaint", "on", 15)
        mask = fixture("mask", "mask", "on", 3)
        missing = fixture("missing", "reference", "on", 15)
        other = fixture("other", "reference", "off", 15)
        self.assertEqual(inspect_ink(ref, base, mask, ref)["status"], "stable")
        result = inspect_ink(ref, base, mask, missing)
        self.assertEqual(result["status"], "loss")
        self.assertEqual(result["fields"][0]["field"], 3)
        self.assertEqual(inspect_ink(ref, base, mask, other)["fields"], [])
        self.assertEqual(inspect_ink(ref, base, mask, other)["status"], "unknown")

    def test_tiny_controls_require_exact_neighbourhood_and_matching_state(self):
        def layer(name, role, values, tagged=True):
            tag = PngInfo()
            if tagged:
                tag.add_text("forge_ui_intent", "kiln")
                tag.add_text("forge_ui_role", role)
            path = self.root / (name + ".png")
            Image.frombytes("L", (8, 1), bytes(values)).save(path, pnginfo=tag)
            return path
        line = [0] + [200]*6 + [0]
        ref = layer("minus", "reference", line)
        base = layer("base", "underpaint", [0]*8)
        mask = layer("mask", "mask", [0]+[3]*6+[0])
        def result(image):
            return inspect_ink(ref, base, mask, image)["status"]
        self.assertEqual(result(ref), "stable")
        self.assertEqual(result(layer("blank", "reference", [0]*8)), "loss")
        self.assertEqual(result(layer("shift", "reference", line[1:]+[0])), "unknown")
        self.assertEqual(result(layer("part", "reference", [0]+[200]*4+[0]*3)), "unknown")
        self.assertEqual(result(layer("raw", "reference", line, False)), "unknown")
