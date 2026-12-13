import unittest
import numpy as np
from asset_forge.creature_cover import decode_paint


class PaintTests(unittest.TestCase):
    def test_exact_and_impossible(self):
        labels = np.arange(1024, dtype=np.uint16)
        original = np.broadcast_to([2, 17, 33], (1024, 3)).copy()
        alternate = original + 4
        planes = [np.where((labels[:, None] & (1 << i)) != 0, alternate, original) for i in range(10)]
        actual = decode_paint(original, alternate, planes, 1000)
        self.assertTrue(np.array_equal(actual, np.where(labels > 1000, 0, labels)))

    def test_ties_and_drift(self):
        source = np.zeros((5, 3), np.uint8)
        alt = np.full((5, 3), 11, np.uint8)
        alt[0] = 0
        first = alt.copy()
        first[1, 0] += 1
        first[2] = 0
        second = alt.copy()
        second[3] = 0
        self.assertEqual(decode_paint(source, alt, [first, second], 3).tolist(), [0, 0, 2, 1, 3])
        with self.assertRaises(ValueError):
            decode_paint(source, alt, [first], 3)


    def test_region_probe_and_mirror(self):
        from asset_forge.npc_fit import _probe
        from asset_forge.osrs_codec import encode_model, decode_model
        from pathlib import Path
        import tempfile, hashlib, json
        mesh = dict(vertices=[[0,0,0], [0,4,5], [1,2,3], [1,0,0], [0,2,3]],
                    faces=[[0,1,2], [1,2,3], [2,4,0], [2,4,1], [3,4,2]], colors=[425]*5)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"probe.bin"
            p.write_bytes(encode_model(mesh))
            meta = dict(model_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
                        parts=dict(trunk=dict(first_face=0, face_count=4, mirrored=True, regions=["toe","hip"]),
                                   toe=dict(first_face=4, face_count=1)))
            p.with_suffix(".surfaces.json").write_text(json.dumps(meta))
            for within, expected in [("trunk", [0,2]), (None, [4])]:
                raw, detail = _probe(p, ["toe"], within=within)
                self.assertEqual(detail["face_count"], len(expected))
                got = decode_model(raw)
                self.assertEqual([i for i,c in enumerate(got["colors"]) if c != 425], expected)
            with self.assertRaises(ValueError):
                _probe(p, ["trunk"], within="trunk")
