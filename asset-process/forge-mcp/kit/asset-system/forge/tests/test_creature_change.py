from copy import deepcopy
import unittest

from PIL import Image
from asset_forge.creature_change import (_change, _aligned, inspect_creature_read,
                                         transitions, challenge_views)


class FitChanges(unittest.TestCase):
    def test_same_net_moves_between_disjoint_sites(self):
        def stripe(values):
            im = Image.new("RGB", (6, 1))
            im.putdata([(x, x, x) for x in values])
            return im
        bg, player = stripe([0]*6), stripe([3,3,3,3,3,0])
        old = [stripe([1,2,1,3,1,0]),stripe([1,3,1,3,3,0])]
        new = [stripe([1,2,1,1,1,0]),stripe([3,2,1,1,3,0])]
        r = transitions([bg, player, *old], *new)
        self.assertEqual(r["lost"], dict(pixels=1, xy=[1,0], box=[1,0,2,1]))
        self.assertEqual(r["regained"]["xy"], [0,0])
        self.assertEqual((r["still_hidden"],r["disputed"]), (1,1))
        back = transitions([bg, player, *new], *old)
        self.assertEqual(r["regained"], back["lost"])
        self.assertEqual(r["lost"], back["regained"])
        with self.assertRaises(ValueError):
            transitions([bg,player,*old],bg,player.convert("L"))

    def test_separate_and_saturated_are_distinct(self):
        def view(name,h,v,drift=0):
            return dict(view=name,total=100,visible=v,hidden=h,ambiguous=100-v-h,
                        overlap=h,relation="covered" if h else "separate",outside_changes=drift)
        pool = [view("blocked",100,0),view("tied",87,9),view("drift",90,10,2),view("free",0,100)]
        r = challenge_views(pool)
        self.assertIsNone(r["risk"])
        self.assertEqual(r["recovery"], "blocked")
        self.assertEqual(r["low_room"], ["blocked","tied"])
        self.assertEqual(r["drift"], ["drift"])
        pool.extend([view("A",90,10),view("B",90,10),view("C",88,12)])
        self.assertEqual(challenge_views(pool)["risk"],"A")
        self.assertEqual(challenge_views(pool[::-1])["risk"],"A")

    def test_zero_room_and_unknowns(self):
        a = dict(total=50, hidden=50, ambiguous=0, outside_changes=0, relation="covered", npc_edges=[])
        b = dict(a, hidden=45, ambiguous=3)
        self.assertEqual(_change(a,b)["additional_possible"], 0)
        self.assertEqual(_change(a,b)["delta_bounds"], [-5,-2])
        self.assertEqual(_change(b,a)["state"], "more_hidden")
        self.assertEqual(_change(a,b)["state"], "less_hidden")
        self.assertEqual(_change(a,a)["state"], "unchanged")
        self.assertEqual(_change(b,b)["state"], "uncertain")
        self.assertEqual(_change(b,dict(a, outside_changes=1))["state"], "scene_changed")
        self.assertIsNone(_change(dict(b, outside_changes=1),a)["delta_bounds"])
        with self.assertRaises(ValueError):
            _change(a,dict(b,total=49))

    def test_alignment_uses_actual_layers(self):
        a = dict(renderer_mode="native",lens=820,npc_fit="wide",viewport=[1256,708],distance=1210,
                 elevation=1206,target_up=50,tick=1,size_tiles=1,npc_scale=128,ambient=0,contrast=0,
                 views={"south":dict(anchor=[0,0],tile=[0,1],yaw=1,sha256=dict(empty="a",player="p",npc="1"))})
        b = deepcopy(a)
        b["views"]["south"]["sha256"]["npc"] = "2"
        _aligned(a,b)
        for field in ("empty", "player"):
            c = deepcopy(b)
            c["views"]["south"]["sha256"][field] = "different"
            with self.assertRaises(ValueError):
                _aligned(a,c)
        for k, v in [("npc_scale",96), ("lens",1085), ("ambient",True), ("size_tiles",2), ("views",{})]:
            with self.assertRaises(ValueError):
                _aligned(a,dict(b, **{k:v}))
        with self.assertRaises(ValueError):
            inspect_creature_read(compare_fit={})
