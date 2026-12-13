import unittest
import numpy as np

from asset_forge.boss_surfaces import _bad_seams, _compile


class SeamReport(unittest.TestCase):
    def test_duplicate_sweeps_locate_both_halves(self):
        def part(name):
            return dict(name=name,mirror=True,sides=4,paint="s",
                        sweep=[[20,0,0,4,4],[20,0,10,4,4]])
        spec = dict(palette={"s":[1,1,43]},parts=[part("one"),part("two")])
        with self.assertRaises(ValueError) as exc:
            _compile(spec,1,200)
        msg = str(exc.exception)
        self.assertIn("one, two",msg)
        self.assertIn("incident faces",msg)
        self.assertIn("author coordinates",msg)
        spec["parts"].pop()
        self.assertTrue(_compile(spec,1,200)[0]["faces"])

    def test_reflection_and_repeated_winding(self):
        v = np.array([[10,0,3],[11,0,3]])
        tags = dict(palm={"face_count":2,"mirrored":True})
        self.assertFalse(_bad_seams(v,np.array([[1,0],[0,1]]),tags,2))
        msg = _bad_seams(v,np.array([[1,0],[1,0]]),tags,2)
        self.assertIn("palm (reflected)",msg)
        self.assertIn("same winding",msg)
        self.assertIn("[10, 0, 3]",msg)
