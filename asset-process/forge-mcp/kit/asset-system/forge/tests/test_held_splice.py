from pathlib import Path
import copy
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from asset_forge.held_sculpt import _reshape, resolve


class TestSplice(unittest.TestCase):
    def test_camera_sheet(self):
        from asset_forge.held_slot import _camera_sheet
        from PIL import Image
        from tempfile import TemporaryDirectory
        import numpy as np
        samples = [np.full((32,36,3), i*45, dtype=np.uint8) for i in range(5)]
        states = [{"state":"inside"} for _ in samples]
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"trial.png"
            _camera_sheet(path, samples, states)
            with Image.open(path) as im:
                self.assertTrue(np.array_equal(im.crop((8,196,44,228)),samples[4]))
            with self.assertRaises(FileExistsError):
                _camera_sheet(path,samples,states)
            with self.assertRaises(ValueError):
                _camera_sheet(path.with_suffix(".txt"),samples,states)

    def test_game_finish(self):
        import numpy as np
        from asset_forge.held_slot import _finish
        rgb = np.zeros((32,36,3), dtype=np.uint8)
        rgba = np.zeros((32,36,4), dtype=np.uint8)
        self.assertEqual(_finish(rgb,rgba)["state"],"unknown")
        rgb[27:29,6:8] = 1
        rgb[29:31,8] = 60
        rgba[26:32,5:10,3] = 255
        status = _finish(rgb,rgba)
        self.assertEqual(status["state"], "touch")
        self.assertEqual(status["margins_lrtb"], [5,26,26,0])
        self.assertEqual(status["bare_4"], [4,2])
        self.assertEqual(status["bare_8"], [6])
        self.assertEqual(status["outlined_8"], [30])
        rgba[-1,:,:] = 0
        self.assertEqual(_finish(rgb,rgba)["state"], "clear")
        rgba[27,6,3] = 0
        self.assertEqual(_finish(rgb,rgba)["state"], "unknown")

    def test_cue_masks(self):
        import numpy as np
        from asset_forge.held_visibility import cue_image, INK
        masks = np.eye(3, dtype=bool).reshape(3,1,3)
        whole = np.ones((1,3), dtype=bool)
        image = cue_image(masks, whole)
        self.assertEqual([image.getpixel((i,0)) for i in range(3)], list(INK))
        with self.assertRaises(ValueError):
            cue_image([masks[0],masks[0]],whole)
        with self.assertRaises(ValueError):
            cue_image(masks,masks[0])

    def test_attachments_require_named_motion(self):
        from asset_forge.held_focus import _validate
        cfg = dict(part="body", companions=["tip"], stance="s", motion_checks=[dict(pose="run",frame=1,yaw=20)])
        def call(d):
            _validate(dict(focus_study=d), ["body","tip","cap","tail"], ["s"])
        call(cfg)
        for names in ([],["body"],["x"],["tip","tip"],["tip","cap","tail"],"tip"):
            with self.assertRaises(ValueError):
                call(dict(cfg, companions=names))
        cfg.pop("motion_checks")
        with self.assertRaises(ValueError):
            call(cfg)

    def test_hidden_attachment(self):
        from asset_forge.held_visibility import compare
        a = dict(lab_sha256="1"*64, companions=["trim"], views=[
            dict(pose="walk", sequence=3, frame=1, yaw=y, fit=f, edge=False, pixels=7,
                 wearer_pixels=80, covered_pixels=12, item_pixels=27, detail_on_wearer=0,
                 companions={"trim":4}, solo_sha256="2"*64)
            for f in ["male","female"] for y in [300,1324]])
        b = copy.deepcopy(a)
        b["views"][0]["companions"]["trim"] = 0
        self.assertEqual(compare(a,b)[0]["flags"],["lost trim"])
        for bad in (-1,21,True):
            b["views"][0]["companions"]["trim"] = bad
            with self.assertRaises(ValueError):
                compare(a,b)
        with self.assertRaises(ValueError):
            compare(a,dict(a,companions=["tip"]))

    def test_plain_loft_locations(self):
        from asset_forge.held_folds import _stations
        region = dict(loft=[[None]*4 for _ in range(3)], tips=[[0]*3,[1]*3])
        part = dict(mirrored=True,face_count=48)
        self.assertEqual(_stations(region,part,[1,13,16,23,25]),[[0,1],[1,2],[0],[2],[0,1]])
        self.assertIsNone(_stations(dict(region,sockets=[{}]),part,[1]))
        self.assertIsNone(_stations(dict(region,tips=[{},{}]),part,[1]))

    def test_lost_faces_have_no_locations(self):
        from asset_forge.held_folds import exported_folds
        from unittest.mock import patch
        with patch("asset_forge.held_folds.decode_model",return_value={"faces":[]}), \
                patch("asset_forge.held_folds.Path.read_bytes",return_value=b""):
            out = exported_folds({"ground":{"path":"fake"}},{"fold":{"face_count":12}},[])
        self.assertEqual(out["forms"]["ground"]["status"],"face_loss")

    def setUp(self):
        self.parts = [
            dict(name="edge", paint=["a","b","c"],profile=5,
                 rail=[[i*10,0,0,3,4,0] for i in range(4)],axis=[0,1,0]),
            dict(name="drop",paint="a",sweep=[[15,1,0,4,4],[15,1,7,2,2]],sides=5),
            dict(name="centre",paint="c",sweep=[[8,8,0,4,4],[8,8,24,2,2]],sides=6)]
        self.op = dict(name="edge",span=[1,2],replace=[
            [10,0,0,3,4,0],[15,8,0,3,3,15],[20,0,0,3,4,0]],
            bands=["a","c"],carry=[["drop",1.5,2]])

    def test_insert_with_attachment(self):
        old = copy.deepcopy(self.parts)
        out = _reshape(self.parts,[self.op])
        self.assertEqual(out[1]["sweep"],[[15,9,0,4,4],[15,9,7,2,2]])
        self.assertEqual(out[0]["paint"],["a","a","c","c"])
        self.assertEqual(out[2],old[2])
        self.assertEqual(old,self.parts)
        doc = resolve(dict(parts=self.parts),dict(shape=[self.op]))
        self.assertEqual(len(doc["parts"][0]["loft"]),5)

    def test_remove_and_relink(self):
        out = _reshape(self.parts,[dict(name="drop",span=[0,1],
            replace=[[0,0,0,4,4],[2,3,2,3,3],[4,4,5,0,0]],bands=["a","b"]),
            dict(name="edge",span=[1,3],replace=[self.parts[0]["rail"][i] for i in (1,3)],bands=["c"]),
            dict(name="drop",links=[["edge",2],None,None])])
        self.assertEqual(out[1]["sweep"][0][:3],[30,0,0])
        self.assertEqual(out[0]["paint"],["a","c"])

    def test_errors_do_not_partial_edit(self):
        old = copy.deepcopy(self.parts)
        for override in (dict(name="missing"),dict(span=[1,4]),dict(span=[1,True]),
                         dict(replace=[[0]*6]*2),dict(bands=[]),dict(replace=[[1]*5,[2]*5]),
                         dict(carry=[["edge",0,0]]),dict(carry=[["drop",0,0],["drop",1,1]]),
                         dict(carry=[["drop",0,5]]),dict(carry=[["drop",0,-1]]),
                         dict(replace=[[1]*6,[float("nan")]*6])):
            with self.assertRaises(ValueError):
                _reshape(self.parts,[dict(self.op,**override)])
            self.assertEqual(self.parts,old)


if __name__ == "__main__":
    unittest.main()
