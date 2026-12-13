"""Synthetic drawing, event and action checks. No real font groups or screenshots."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, ImageChops

from asset_forge.interface_ink import inspect_ink
from asset_forge.interface_layout import arrange
from asset_forge.interface_pack import compile_interface
from asset_forge.interface_playback import inspect_playback
from asset_forge.interface_preview import preview_interface
from asset_forge.interface_revision import revise_interface
from asset_forge.interface_story import paint


def save(path, value):
    path.write_text(json.dumps(value), encoding="utf8")


def read(path):
    return json.loads(path.read_bytes())


class CueTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src, self.pack = self.root/"source.json", self.root/"kit"
        self.cache, self.trace = self.root/"cache.json", self.root/"trace.json"
        save(self.cache, dict(revision=242, root="."))
        Image.new("RGB", (64, 36), "white").save(self.root/"concept.png")
        self.spec = dict(
            name="tide", group=31000, revision=242, width=64, height=36,
            reference_png="concept.png",
            art=dict(
                board=dict(size=[64,36], layers=dict(base=[["rectangle","#281a14",0,0,63,35]])),
                turn=dict(size=[14,14], layers=dict(mark=[["north","#edc381",7,7,6]]))),
            story=dict(watch=dict(on=dict(close="@close"), after=[400,"wait"]),
                       wait=dict(on=dict(close="@close",again="watch"))),
            nodes=[dict(kind="sprite", key="back", art="board", box=[0,0,64,36]),
                   dict(kind="control", key="mark", box=[1,2,14,14],
                        faces=dict(watch=dict(art="turn"),wait=None)),
                   dict(kind="control", key="close", box=[38,0,26,16],
                        faces={"*":dict(text="X",op="Close")}),
                   dict(kind="control", key="again", box=[5,18,50,16], faces={
                       "watch":None, "wait":dict(text="Go  on", op="Try")})])
        glyph = (0,0,Image.new("L",(4,7),255))
        font = patch("asset_forge.interface_preview._font",
                     return_value=(bytes([5])*256, [glyph]*256, 0, 7, "synthetic"))
        font.start()
        self.addCleanup(font.stop)

    def build(self):
        save(self.src, self.spec)
        compile_interface(self.src, self.pack)
        self.report = read(self.pack/"interface.json")
        self.widgets = read(self.pack/"plugins/interface/tide.widgets.json")
        self.request = dict(layout="fixed", route=["watch","wait","watch"], frames=[],
                            manifest_sha256=sha256((self.pack/"interface.json").read_bytes()).hexdigest())
        self.base = preview_interface(self.pack, self.cache, self.root/"base", "watch")
        with Image.open(self.base["reference"]) as image:
            self.frame = image.convert("RGB")

    def sample(self, at, picture=None):
        # Use the emitted initial flags independently of the playback visibility calculation.
        shown = [i for i,n in enumerate(self.widgets["nodes"]) if not n.get("hidden")]
        state = dict(root=548, owner=35913769, visible=shown)
        p = self.root/f"{at}.png"
        (picture or self.frame).save(p)
        row = dict(t=at, file=p.name, a=state.copy(), b=state.copy(), ev=["watch"], end=["watch"])
        self.request["frames"].append(row)
        return row

    def check(self):
        save(self.trace, self.request)
        return inspect_playback(self.pack, self.cache, self.trace)

    def test_omitted_sprite_before_first_exact(self):
        self.build()
        lost = self.frame.copy()
        lost.paste("#281a14", (1,2,15,16))
        self.sample(7, lost)
        self.sample(70)
        evidence = self.check()
        self.assertEqual(evidence["visits"][0]["observed_lag_ms"], 63)
        self.assertEqual(evidence["test_preload"], ["turn"])
        self.assertEqual(evidence["missing_visits"], [1,2])
        ink = inspect_ink(self.base["reference"], self.base["underpaint"],
                          self.base["mask"], self.root/"7.png")
        self.assertEqual(ink["status"], "stable")
        self.assertFalse(ink["panel"]["exact"])
        self.assertGreater(ink["panel"]["changed_pixels"], 16)

    def test_preload_generated_plate(self):
        self.spec["nodes"][-1]["faces"]["wait"].update(plate="quiet", sprite=31099)
        self.spec["prime_art"] = ["turn", "plate:again"]
        self.build()
        self.assertEqual(self.report["generated_plates"], [31099])
        self.assertEqual(self.widgets["nodes"][2]["spriteId"], 31099)
        self.assertEqual(self.widgets["nodes"][3]["key"], "back")

    def test_two_missing_sprites_need_a_joint_reproduction(self):
        self.spec["art"]["echo"] = dict(size=[12,12], layers=dict(mark=[["plus","#ee9933",6,6,5]]))
        self.spec["nodes"].append(dict(kind="control", key="echo", box=[18,2,12,12],
                                      faces=dict(watch=dict(art="echo"),wait=None)))
        self.build()
        lost = self.frame.copy()
        lost.paste("#281a14", (1,2,30,16))
        self.sample(1, lost)
        self.sample(2)
        evidence = self.check()
        self.assertEqual(evidence["test_preload"], ["echo", "turn"])
        issue = evidence["visits"][0]["first_pixel_difference"]
        self.assertEqual(issue["pair_matches"], [["turn", "echo"]])
        lost.putpixel((2,35), (40,26,21))
        lost.save(self.root/"1.png")
        self.assertEqual(self.check()["test_preload"], [])

    def test_stale_actions_crossed_events_and_no_pixel_tolerance(self):
        self.build()
        stale = self.sample(4)
        for key in ("a","b"):
            stale[key]["visible"] = stale[key]["visible"][:-1]
        changed = self.frame.copy()
        changed.putpixel((2,35),(40,26,21))
        self.sample(11,changed)
        self.sample(16)["b"]["root"] = 161
        for at in (20,21):
            self.sample(at)["end"] = ["watch","wait"]
        evidence = self.check()
        self.assertEqual(evidence["samples"], dict(boundary=3, wrong_widgets=1, wrong_pixels=1))
        self.assertEqual(evidence["missing_visits"], [0,1,2])
        self.assertEqual(evidence["test_preload"], [])
        self.sample(22)
        with self.assertRaisesRegex(ValueError, "prefixes"):
            self.check()

    def test_trace_identity_order_and_preview_rejection(self):
        self.build()
        first = self.sample(3)
        self.request["manifest_sha256"] = "stale"
        with self.assertRaisesRegex(ValueError, "widget pack"):
            self.check()
        self.request["manifest_sha256"] = sha256((self.pack/"interface.json").read_bytes()).hexdigest()
        first["file"] = "base/reference.png"
        with self.assertRaisesRegex(ValueError, "tagged"):
            self.check()
        first["file"] = "3.png"
        self.request["frames"].append(dict(first,t=7))
        with self.assertRaisesRegex(ValueError, "distinct"):
            self.check()
        self.request["frames"] = []
        self.request["route"] = ["watch","watch"]
        with self.assertRaisesRegex(ValueError, "transition"):
            self.check()

    def test_tempo_and_preload_undo(self):
        self.build()
        timer = self.report["timeline"][0]
        self.assertIn("mark",timer["cues"])
        self.assertEqual(set(timer["next_active"]), {"again","close"})
        req = self.root/"changes.json"
        save(req, dict(edits=[dict(kind="tempo", before={"watch":400}, value={"watch":640}),
                               dict(kind="prime_art", before=[], value=["turn"])]))
        edit = revise_interface(self.src, req, self.root/"edit")
        self.assertEqual(read(Path(edit["report"]))["timeline"][0]["duration_ms"],640)
        after = preview_interface(self.root/"edit/pack", self.cache, self.root/"post", "watch")
        with Image.open(after["reference"]) as panel:
            self.assertIsNone(ImageChops.difference(self.frame,panel).getbbox())
        restored = revise_interface(edit["spec_file"], edit["undo"], self.root/"back")
        self.assertEqual(self.report["files"],read(Path(restored["report"]))["files"])
        self.assertNotIn("prime_art",read(Path(restored["spec_file"])))

    def test_reject_transparent_cover_and_stale_tempo(self):
        self.spec["prime_art"] = ["turn"]
        self.spec["art"]["board"]["layers"]["base"][0][2]=1
        save(self.src,self.spec)
        with self.assertRaisesRegex(ValueError,"opaque"):
            compile_interface(self.src,self.pack)
        req=self.root/"edits.json"
        for before,after in [(401,200),(400,True),(400,99),(400,60001)]:
            save(req,dict(edits=[dict(kind="tempo",before={"watch":before},value={"watch":after})]))
            with self.assertRaisesRegex(ValueError,"tempo|timer"):
                revise_interface(self.src,req,self.root/"bad")
        self.assertFalse(self.pack.exists())

    def test_control_spacing_preserves_original_intent(self):
        self.build()
        out = preview_interface(self.pack, self.cache, self.root/"second", "wait")
        self.assertEqual(out["spacing"][0]["rendered"], "Go on")
        self.assertEqual(out["spacing"][0]["source"], "Go  on")
        self.assertEqual(self.base["spacing"], [])

    def test_compass_places_nonoverlapping_actions(self):
        slots = dict(center="dial",north="a",east="b",south="c",west="d")
        shape = dict(axis="compass",diameter=154,button=[46,26],gap=4,slots=slots)
        boxes = arrange(shape, [0,30,320,222])
        self.assertEqual(boxes["dial"],[83,64,154,154])
        self.assertEqual(boxes["a"],[137,34,46,26])
        self.assertEqual(boxes["b"],[241,128,46,26])
        with self.assertRaisesRegex(ValueError,"fit"):
            arrange(shape,[0,0,320,180])
        slots["east"]="d"
        with self.assertRaisesRegex(ValueError,"distinct"):
            arrange(shape,[0,30,320,222])

    def test_frozen_widget_ids_do_not_justify_substituting_a_different_paint_pass(self):
        self.build()
        self.sample(3)
        original = (self.pack/"plugins/interface/tide.widgets.json").read_bytes()
        sprite = next((self.pack/"data/sprites").glob("*.png"))
        sprite.write_bytes(b"changed")
        self.assertEqual(original, (self.pack/"plugins/interface/tide.widgets.json").read_bytes())
        with self.assertRaisesRegex(ValueError, "payload changed"):
            self.check()

    def test_wildcard_shares_only_the_plate(self):
        close = self.spec["nodes"][2]
        close["box"] = [30, 0, 34, 16]
        close["faces"]["*"].update(plate="quiet",sprite=37700)
        self.build()
        self.assertEqual(self.report["sprites"].count(37700), 1)
        a,b = (self.widgets["controls"]["close"][m] for m in ("watch","wait"))
        self.assertEqual(a["show"][0], b["show"][0])
        self.assertNotEqual(a["action"], b["action"])
        self.assertNotIn(a["action"], b["show"])
        self.sample(100)
        self.assertEqual(self.check()["samples"], {"exact":1})

    def test_wildcard_rejects_different_style_or_owner(self):
        close = self.spec["nodes"][2]
        close["box"] = [30,0,34,16]
        face = close["faces"]["*"]
        face.update(plate="quiet",sprite=37700)
        close["faces"]["wait"] = dict(face,plate="primary")
        save(self.src,self.spec)
        with self.assertRaisesRegex(ValueError, "unique generated"):
            compile_interface(self.src,self.pack)
        del close["faces"]["wait"]
        other = self.spec["nodes"][3]
        other["box"] = [30,18,34,16]
        other["faces"]["wait"] = dict(face)
        save(self.src,self.spec)
        with self.assertRaisesRegex(ValueError, "unique generated"):
            compile_interface(self.src,self.pack)

    def test_marks_fit_and_remain_distinct(self):
        drawings = set()
        for symbol in ["north","south","west","east","plus","minus"]:
            layer = [[symbol,"#bb8844",8,8,8]]
            drawings.add(paint(dict(size=[17,17],layers={"icon":layer}),{},str)[0])
            with self.assertRaises(ValueError):
                paint(dict(size=[16,16],layers={"icon":layer}),{},str)
        self.assertEqual(len(drawings),6)
