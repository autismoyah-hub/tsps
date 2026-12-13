import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from PIL import Image

from asset_forge.interface_pack import compile_interface


class ControlTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "pack"
        Image.new("RGB", (100, 28), "red").save(self.root / "concept.png")
        (self.root / "metrics").write_bytes(bytes([6])*256 + bytes([12]))
        self.faces = {
            "draft": dict(sprite=31500, plate="quiet", text="Check", op="Check"),
            "ready": dict(sprite=31501, plate="primary", text="Seal", op="Seal", hover_text="Seal now"),
            "done": dict(sprite=31502, plate="inset", text="Sealed"),
            "away": None,
        }
        self.nodes = [
            dict(kind="layer", key="rail", box=[10, 10, 100, 28]),
            dict(kind="control", key="stamp", parent="rail", box=[0, 0, 100, 28], faces=self.faces),
            dict(kind="text", key="exit", text="X", op="Close", box=[110, 10, 20, 28]),
        ]
        self.spec = dict(name="letter", group=30890, width=130, height=40,
                         reference_png="concept.png", modes=list(self.faces),
                         nodes=self.nodes, font_metrics={"496": "metrics"})

    def build(self):
        src = self.root / "spec.json"
        src.write_text(json.dumps(self.spec), encoding="utf8")
        return compile_interface(src, self.out)

    def reject(self, match):
        with self.assertRaisesRegex(ValueError, match):
            self.build()
        self.assertFalse(self.out.exists())

    def test_geometry_and_initial_state(self):
        result = self.build()
        self.assertEqual(result["action_count"], 3)
        self.assertEqual(result["control_plan"]["label_widths"][2]["advance_px"], 48)
        data = json.loads((self.out / "plugins/interface/letter.widgets.json").read_bytes())
        by_key = {n["key"]: n for n in data["nodes"]}
        self.assertFalse(by_key["stamp_draft_label"]["isHidden"])
        self.assertTrue(by_key["stamp_ready_plate"]["cachedHidden"])
        self.assertEqual(by_key["stamp_ready_label"]["text2"], "Seal now")
        self.assertNotIn("flags", by_key["stamp_done_label"])
        for sid in result["sprites"]:
            with Image.open(self.out / f"data/sprites/{sid}-letter.png") as im:
                self.assertEqual(im.size, (100, 28))
                self.assertEqual(im.getpixel((0, 0))[3], 0)
        self.out = self.root / "repeat"
        self.assertEqual(result["files"], self.build()["files"])

    def test_unmeasured_and_custom(self):
        del self.spec["font_metrics"]
        del self.faces["draft"]["plate"]
        self.spec["sprites"] = [dict(id=31500, path="concept.png")]
        self.assertIsNone(self.build()["control_plan"]["label_widths"][0]["advance_px"])

    def test_hover_overflow(self):
        self.faces["ready"]["hover_text"] = "x"*14
        self.reject("stamp/ready hover_text: 84px exceeds 80px")

    def test_invalid_metrics(self):
        (self.root / "metrics").write_bytes(b"bad")
        self.reject("257-byte")

    def test_overlap_in_nested_space(self):
        self.nodes[-1]["box"][0] -= 1
        self.reject("Overlapping")

    def test_legacy(self):
        del self.spec["modes"], self.spec["font_metrics"], self.nodes[1]
        self.assertNotIn("control_plan", self.build())

    def test_missing_mode(self):
        del self.faces["done"]
        self.reject("one face")

    def test_hidden_parent(self):
        self.nodes[0]["hidden"] = True
        self.reject("parents must be visible")

    def test_dead_primary(self):
        del self.faces["ready"]["op"]
        self.reject("inset")

    def test_duplicate_sprite(self):
        self.faces["ready"]["sprite"] = 31500
        self.reject("unique generated")

    def test_invisible_hover(self):
        self.faces["draft"]["hover_colour"] = 0xffcf61
        self.reject("hover a visible change")

    @unittest.skipUnless(shutil.which("node"), "requires Node for emitted host module")
    def test_host_replay(self):
        self.build()
        folder = self.out / "plugins/interface"
        (folder / "widgetGroup.js").write_text("module.exports={};")
        subprocess.run(["node", "-e", """
const a=require('node:assert/strict'), m=require('./letter.widgets.cjs');
const player={getInterfaceId:()=>m.group}, visible=new Set();
const sender={sendInterfaceDisplayState(id,hide){
  if(hide)visible.delete(id); else visible.add(id);
  a.ok(m.controlIds.filter(k=>visible.has(k)).length<=1);
}};
const [check,seal]=m.controlIds;
a.notEqual(check,seal);
for(const mode of ['draft','ready','done','away','done','draft']) {
  m.presentMode(sender,mode);
  a.equal(visible.size,mode==='away'?0:2);
  for(const id of [check,seal,m.uid('exit'),-1]){
    const enabled=(id===check&&mode==='draft')||(id===seal&&mode==='ready');
    a.equal(m.controlAction(player,mode,id),enabled?'stamp':null);
    a.equal(visible.has(id),enabled);
  }
}
a.throws(()=>m.presentMode(sender,'unknown'),RangeError);
a.equal(m.controlAction({getInterfaceId:()=>-1},'ready',seal),null);
"""], cwd=folder, check=True, timeout=15)


if __name__ == "__main__":
    unittest.main()
