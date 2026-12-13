import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from PIL import Image, PngImagePlugin

from asset_forge.first_look import prepare_first_look, audit_first_look

def digest(raw):
    return hashlib.sha256(raw).hexdigest()


class FirstLookTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.room = self.root / "trial"
        self.plan = self.root / "plan.json"
        self.cases = []
        for i, family in enumerate(("Market", "market", "Canal")):
            self.cases.append(dict(id=f"c{i}", family=family, domain_id="object_furniture",
                                   identity="vendor's stall", detail="fabric stripes",
                                   condition="approach", file=f"subject{i}.png"))
            self.picture(i)

    def picture(self, i, *, color=None, size=(36, 32)):
        meta = PngImagePlugin.PngInfo()
        meta.add_text("Comment", "confidential title")
        row = self.cases[i]
        path = self.root/row["file"]
        Image.new("RGBA", size, color or (10+i,55,76,255)).save(path, pnginfo=meta)
        row["sha256"] = digest(path.read_bytes())

    def begin(self, count=5):
        self.plan.write_text(json.dumps(dict(readers=count,cases=self.cases)), encoding="utf8")
        self.record = prepare_first_look(self.plan, self.room)
        self.key = Path(self.record["key_file"])
        self.slots = json.loads(self.key.read_bytes())["assignments"]
        a = self.slots[0]
        self.observation = dict(id=a["id"],sha256=a["sha256"],text="A striped bus.")
        self.note = dict(id=a["id"],text_sha256=digest(self.observation["text"].encode()),
                         identity="different",identity_quote="bus",detail="clear",detail_quote="striped")

    def audit(self, reads=None, codes=None, stale=False):
        r,c = self.root/"reads.json", self.root/"codes.json"
        r.write_bytes(json.dumps([self.observation] if reads is None else reads).encode())
        h = digest(r.read_bytes())
        lock = self.record["key_sha256"]
        c.write_bytes(json.dumps(dict(key_sha256=lock,reads_sha256=h,
                                     codes=[self.note] if codes is None else codes)).encode())
        if stale:
            r.write_bytes(r.read_bytes()+b" ")
        return audit_first_look(self.key,lock,r,h,c)

    def test_balanced_rooms_preserve_pixels_and_drop_identity(self):
        self.begin()
        self.assertEqual(self.record["assignments"], 10)
        for i in range(5):
            slots = [s for s in self.slots if s["room"]==f"room-{i+1}"]
            self.assertEqual(len(slots),2)
            self.assertEqual(sum(s["case"]=="c2" for s in slots),1)
        self.assertIn(sum(s["case"]=="c0" for s in self.slots), [2,3])
        for row in self.slots:
            self.assertRegex(row["id"],"^[0-9a-f]{32}$")
            file = self.room/row["room"]/(row["id"]+".png")
            with Image.open(file) as frame:
                self.assertEqual(frame.info,{})
                self.assertEqual(frame.size,(36,32))
                self.assertEqual(frame.getpixel((0,0)),(10+int(row["case"][1]),55,76))
        with self.assertRaises(FileExistsError):
            self.begin()

    def test_seen_detail_cannot_substitute_for_subject(self):
        self.begin()
        result = self.audit()
        cases = result["by_case"]
        counts = cases[self.slots[0]["case"]]
        self.assertEqual(counts["identity"]["different"],1)
        self.assertEqual(counts["detail_without_clear_identity"],[self.slots[0]["id"]])
        self.assertEqual(sum(row["identity"]["missing"] for row in cases.values()),9)
        self.assertEqual(self.audit(codes=[])["rows"][0]["identity"],"uncoded")

    def test_missing_blank_and_invented_quote(self):
        self.begin()
        self.assertEqual(self.audit(reads=[],codes=[])["observations"],0)
        with self.assertRaises(ValueError):
            self.audit(codes=[dict(self.note,detail_quote="flag")])
        with self.assertRaises(ValueError):
            self.audit(reads=[dict(self.observation,text=" ")])

    def test_reject_duplicate_or_swapped_read(self):
        self.begin()
        with self.assertRaises(ValueError):
            self.audit([self.observation,self.observation])
        with self.assertRaises(ValueError):
            self.audit([dict(self.observation,sha256="0"*64)])
        with self.assertRaises(ValueError):
            self.audit(codes=[dict(self.note,text_sha256="a"*64)])
        with self.assertRaises(ValueError):
            self.audit(stale=True)

    def test_reject_room_and_key_changes(self):
        self.begin()
        self.key.write_bytes(self.key.read_bytes()+b" ")
        with self.assertRaises(ValueError):
            self.audit()

    def test_stray_file_or_changed_picture(self):
        self.begin()
        extra = self.room / "room-1" / "labels.txt"
        extra.touch()
        with self.assertRaises(ValueError):
            self.audit()
        extra.unlink()
        next(extra.parent.glob("*.png")).write_bytes(b"replaced")
        with self.assertRaises(ValueError):
            self.audit()

    def test_cannot_repeat_a_family_or_reuse_source(self):
        with self.assertRaises(ValueError):
            self.begin(1)
        self.picture(2,color=(10,55,76,255))
        with self.assertRaises(ValueError):
            self.begin()
        self.assertFalse(self.room.exists())

    def test_reject_unmatched_pixels(self):
        self.picture(0,size=(40,32))
        with self.assertRaises(ValueError):
            self.begin()
        self.picture(0,color=(10,55,76,110))
        with self.assertRaises(ValueError):
            self.begin()
        self.picture(0)
        self.cases[0]["sha256"]="1"*64
        with self.assertRaises(ValueError):
            self.begin()


if __name__ == "__main__":
    unittest.main()
