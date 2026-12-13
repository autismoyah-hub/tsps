"""Native widget pack invariants for both TSPS and the local replay."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image
from asset_forge.interface_pack import compile_interface


class NativeWidgetTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        Image.new('RGBA', (10, 8), 'red').save(self.root / 'a.png')
        self.src = self.root / 'source.json'
        self.dest = self.root / 'package'
        self.nodes = [
            dict(key="a", kind="layer", box=[1, 1, 10, 8]),
            dict(key="a2", parent="a", kind="sprite", sprite=31300, box=[0, 0, 10, 8], op="Go"),
            dict(key="b", kind="text", text="Exit", box=[11, 1, 20, 8], op="Exit"),
        ]
        self.spec = dict(name="sheet", width=40, height=20, group=31010, reference_png="a.png",
                         sprites=[dict(id=31300, path="a.png")], nodes=self.nodes)

    def run_build(self):
        self.src.write_text(json.dumps(self.spec))
        return compile_interface(self.src, self.dest)

    def test_repeat(self):
        info = self.run_build()
        self.assertEqual((info["widget_count"], info["action_count"]), (4, 2))
        for key, h in info["files"].items():
            self.assertEqual(hashlib.sha256((self.dest / key).read_bytes()).hexdigest(), h)
        doc = json.loads((self.dest / "plugins/interface/sheet.widgets.json").read_bytes())
        self.assertEqual(doc["nodes"][2]["parent"], 1)
        self.assertTrue(info["requires_host_logic"])
        with self.assertRaises(FileExistsError):
            self.run_build()
        self.dest = self.root / 'repeat'
        self.assertEqual(info["files"], self.run_build()["files"])

    def test_action_geometry(self):
        for box in [[10, 1, 20, 8], [11, 1, 30, 8], [True, 0, 1, 1], [1, 1, 0, 8]]:
            self.nodes[-1]["box"] = box
            with self.assertRaises(ValueError):
                self.run_build()
            self.assertFalse(self.dest.exists())

    def test_invalid_bindings(self):
        for key, val in [('key','a'), ('key','bad;'), ('parent','b'), ('op',' '),
                         ('sprite',31001), ('box',[0,0,9,8]), ('hidden',1)]:
            self.nodes[1][key] = val
            with self.assertRaises(ValueError):
                self.run_build()
            self.nodes[1] = dict(key="a2", parent="a", kind="sprite", sprite=31300, box=[0,0,10,8], op="Go")

    def test_invisible_art_and_missing_reference(self):
        Image.new("RGBA", (10,8)).save(self.root / 'a.png')
        with self.assertRaises(ValueError):
            self.run_build()
        self.spec["reference_png"] = 'absent.png'
        with self.assertRaises(FileNotFoundError):
            self.run_build()

    def test_widget_hover(self):
        self.nodes[-1].update(hover_text="Leave", hover_colour=0xffffff)
        self.run_build()
        doc = json.loads((self.dest / "plugins/interface/sheet.widgets.json").read_bytes())
        self.assertEqual(doc["nodes"][-1]["text2"], "Leave")
        self.assertEqual(doc["nodes"][-1]["mouseOverColor"], 0xffffff)
        self.dest = self.root / 'repeat'
        self.nodes[-1]["hover_text"] = " "
        with self.assertRaises(ValueError):
            self.run_build()
        self.nodes[1]["hover_colour"] = 1
        self.nodes[-1]["hover_text"] = "Leave"
        with self.assertRaises(ValueError):
            self.run_build()

    def test_transient_windows_handle(self):
        from unittest.mock import patch
        move = Path.rename
        calls = []

        def delayed(path, dest):
            calls.append(dest)
            if len(calls) == 1:
                failure = PermissionError("busy")
                failure.winerror = 32
                raise failure
            return move(path, dest)

        with patch.object(Path, 'rename', delayed):
            self.run_build()
        self.assertEqual(calls, [self.dest, self.dest])
