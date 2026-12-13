import unittest

import numpy as np
from asset_forge.motion_visibility import _mask,_markers,_square_width
from asset_forge.osrs_codec import encode_model,decode_model


class VisibilityTests(unittest.TestCase):
    def test_thin_scattered_and_solid(self):
        blank = np.zeros((8, 12, 3), np.uint8)
        def width(rgb):
            return _square_width(_mask(rgb, blank)[0])
        self.assertEqual(width(blank), 0)
        stripe = blank.copy()
        stripe[1, :9] = 9
        block = blank.copy()
        block[-3:, -3:] = 9
        self.assertEqual(width(stripe), 1)
        self.assertEqual(width(block), 3)
        block[-2, -2] = 0
        self.assertEqual(width(block), 1)
        block[:2, :2] = 9
        self.assertEqual(width(block), 2)
        self.assertEqual(width(blank+1), 8)

    def test_empty_and_clipped(self):
        rgb=np.full((3,5,3),100,np.uint8)
        mask,area=_mask(rgb,rgb)
        self.assertEqual(area,dict(pixels=0,box=None))
        a=rgb.copy()
        a[1,3:5]=70
        mask,area=_mask(a,rgb)
        self.assertEqual(area,dict(pixels=2,box=[3,1,5,2]))
        self.assertEqual(mask.getbbox(),(3,1,5,2))

    def test_face_isolation(self):
        model=dict(vertices=[[0,0,0],[28,0,0],[0,28,0],[0,0,-31]],
                   faces=[[0,1,2],[1,3,2],[0,3,1],[2,3,0]],colors=[612,712,813,914],
                   bone_weights=[[(0,255)],[(0,255)],[(1,255)],[(1,255)]])
        raw=encode_model(model)
        parts={"centre":dict(first_face=0,face_count=2),"end":dict(first_face=2,face_count=2)}
        a,b=[decode_model(m)for m in _markers(raw,parts,["end"],{914})]
        self.assertEqual(a["colors"][:3],model["colors"][:3])
        self.assertNotEqual(a["colors"][3],b["colors"][3])
        for key in ("vertices","faces","bone_weights"):
            self.assertEqual(a[key],decode_model(raw)[key])
        with self.assertRaises(ValueError):
            list(_markers(raw,parts,["end"],{612}))
        with self.assertRaises(ValueError):
            list(_markers(raw,parts,["missing"]))
