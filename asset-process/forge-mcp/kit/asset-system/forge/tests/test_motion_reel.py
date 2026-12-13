import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image, features
from asset_forge.motion_reel import make_reel, _sha


def create(dir,n,red):
    dir.mkdir()
    frames={}
    for t in range(n-1):
        p=dir/f"idle-{t:03d}.png"
        Image.new("RGB",(6,4),(red,int(t>1)*100,t//3)).save(p)
        frames[t]=dict(file=p.name,role="idle",cycle=t,sha256=_sha(p.read_bytes()))
    payload=dict(renderer="native_rev239_arena_view",width=6,height=4,yaw=256,
                 scene=["camera 0 0","player 1 1"],clips=dict(idle=[1,n]),frames=frames)
    (dir/"study.json").write_text(json.dumps(payload))
    return dir


@unittest.skipUnless(features.check("webp"),"WebP not installed")
class ReelTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.a=create(self.root/"a",8,220)
        self.b=create(self.root/"b",6,60)

    def test_repeat_and_reverse(self):
        r=make_reel(self.a,self.root/"pair",self.b,reverse=True)
        self.assertEqual(r["cycles"],8)
        self.assertTrue(r["cautions"])
        with Image.open(r["media"]) as im:
            self.assertEqual(im.size,(12,4))
            self.assertEqual(im.getpixel((2,2))[0],60)
            self.assertEqual(im.getpixel((8,2))[0],220)
        self.assertEqual(json.loads(Path(r["receipt"]).read_bytes())["roles"][0]["durations"],[6,8])

    def test_single_merged_holds(self):
        r=make_reel(self.a,self.root/"single")
        self.assertEqual(r["cycles"],8)
        self.assertFalse(r["cautions"])

    def test_tamper_no_partial_result(self):
        (self.a/"idle-003.png").write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError,"hash"):
            make_reel(self.a,self.root/"single")
        self.assertFalse((self.root/"single").exists())

    def test_rejects_missing_end(self):
        p=self.a/"study.json"
        d=json.loads(p.read_bytes())
        del d["frames"]["6"]
        p.write_text(json.dumps(d))
        with self.assertRaisesRegex(ValueError,"include_last"):
            make_reel(self.a,self.root/"single")
