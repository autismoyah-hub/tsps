import unittest
import numpy as np
from asset_forge.boss_surfaces import _compile
from asset_forge.creature_read import reach_read
from asset_forge.osrs_codec import encode_model, decode_model


class ReachTests(unittest.TestCase):
    def test_scope_preserves_other_tip_and_shared_points(self):
        from asset_forge.boss_surfaces import _reach
        tags = {"a":{"first_face":0,"face_count":1},"b":{"first_face":1,"face_count":1}}
        v = [[0,0,0],[4,0,0],[5,2,0],[2,1,1],[4,1,1],[3,2,2]]
        f = [[0,1,2],[3,4,5]]
        rule = {"limit":"max_x","lock":2,"from":5,"to":8,"parts":["a"]}
        changed = np.asarray(_reach(v,f,tags,rule))
        self.assertEqual(changed[2,0],8)
        np.testing.assert_array_equal(changed[3:],v[3:])
        for parts in (["b"], [], ["missing"], ["a","a"], "a"):
            with self.assertRaises(ValueError):
                _reach(v,f,tags,dict(rule,parts=parts))
        with self.assertRaisesRegex(ValueError,"protected part"):
            _reach(v,f,tags,dict(rule,to=3))
        v[4] = v[1]
        with self.assertRaisesRegex(ValueError,"shared point"):
            _reach(v,f,tags,rule)

    def test_signed_limit_and_unused_points(self):
        mesh = dict(vertices=[[1,-4,2],[-8,6,4],[2,-9,1],[998,0,0]],faces=[[0,1,2]])
        data = reach_read(mesh,{"min_x":-5,"max_y":8,"min_z":-6})
        self.assertEqual(data["limits"]["max_x"],2)
        self.assertEqual(data["misses"]["min_x"]["correction"],3)
        self.assertEqual(data["misses"]["max_y"]["tip"],[-8,4,-6])
        self.assertNotIn("min_z",data["misses"])
        for invalid in [{"bad":0},{"max_y":False},{"max_y":-1,"min_y":0}]:
            with self.assertRaises(ValueError):
                reach_read(mesh,invalid)

    def test_welded_side_preserves_other_half_and_paint(self):
        spec = dict(parts=[dict(name="paired",mirror=True,sides=6,paint="shade",
                    sweep=[[40,0,7,12,9],[40,0,20,10,9],[39,0,34,12,8]])],palette={"shade":[5,2,45]})
        def build(**kw):
            model, _ = _compile(dict(spec,**kw),1,256)
            return decode_model(encode_model(model))
        previous = build()
        limits = reach_read(previous)["limits"]
        for k,amount in (("min_x",-7),("max_x",11)):
            rule = {"limit":k,"lock":0,"from":limits[k],"to":limits[k]+amount}
            edited = build(reshape_side=rule)
            self.assertEqual(reach_read(edited)["limits"],dict(limits,**{k:limits[k]+amount}))
            self.assertEqual(previous["colors"],edited["colors"])
            a,b=[np.asarray(m["vertices"])[m["faces"]] for m in [previous,edited]]
            locked=a[:,:,0]*amount<0
            np.testing.assert_array_equal(a[locked],b[locked])
            with self.assertRaises(ValueError):
                build(reshape_side=dict(rule,to=0))
            with self.assertRaises(ValueError):
                build(reshape_side=dict(rule,**{"from":rule["from"]+1}))
