import unittest

from asset_forge.creature_challenge import _angles, _room, challenge_creature_view


class Challenge(unittest.TestCase):
    def test_picks_using_baseline_only(self):
        self.assertEqual(_angles(2), [2,192,320])
        self.assertEqual(_angles(1792), [1792,1984,64])
        self.assertTrue(_room(dict(outside_changes=0,visible=10,total=100)))
        self.assertFalse(_room(dict(outside_changes=0,visible=9,total=100)))
        self.assertFalse(_room(dict(outside_changes=1,visible=100,total=100)))

    def test_settings(self):
        args = dict(original=["a"],revision=["b"],view="north-2",size_tiles=3,out_dir="sample")
        for k,v in [("view","north-0"),("revision",[]),("original","a"),("npc_scale",True),
                    ("size_tiles",7),("contrast",128),("ambient",-129)]:
            with self.assertRaises(ValueError):
                challenge_creature_view(**dict(args,**{k:v}))
