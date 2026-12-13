import copy
import unittest

from asset_forge.creature_rest import _adjust, _compare


class RestTests(unittest.TestCase):
    def test_interior_change_on_one_mirrored_half(self):
        from asset_forge.surface_contacts import inspect_contacts, compare_joins
        shell = dict(vertices=[[0,0,0],[6,0,0],[0,6,0],[1,1,-2],[2,2,2],[2,1,1]],
                     faces=[[0,1,2],[3,4,5],[3,4,5]])
        tags = {"seat":dict(first_face=0, face_count=1, mirrored=False),
                "arms":dict(first_face=1, face_count=2, mirrored=True)}
        joins = {}
        self.assertEqual(inspect_contacts(shell,tags,join_map=joins), inspect_contacts(shell,tags))
        key = (("seat",False),("arms",True))
        self.assertIn(key,joins)
        revised = dict(joins)
        revised.pop(key)
        report = compare_joins(joins,revised)
        self.assertEqual(len(report["lost"]),1)
        self.assertTrue(report["lost"][0]["parts"][1]["reflected"])
        self.assertEqual(report["gained"],[])
        self.assertEqual(len(compare_joins(revised,joins)["gained"]),1)

    def test_same_plane_returns_to_anchor_not_a_second_rescale(self):
        spec = {}
        def make(value):
            return dict(reach=dict(limits=dict(max_x=value)))
        rule = dict(limit="max_x", lock=2, to=18)
        _adjust(spec, make(12), rule, False)
        _adjust(spec, make(18), dict(rule, to=24), False)
        self.assertEqual(spec["reshape_side"], {"limit":"max_x","lock":2,"from":12,"to":24})
        for bad in [dict(rule, lock=3), dict(rule, to=True), dict(rule, to=24)]:
            with self.assertRaises(ValueError):
                _adjust(spec, make(24), bad, False)
        _adjust(spec, make(24), dict(rule, to=12), False)
        self.assertEqual(spec, {})

    def test_one_foot_is_not_a_root_error(self):
        for empty in [{}, {"stance":{"promises":{"sole":{"error":7}}}}]:
            with self.assertRaises(ValueError):
                _adjust({}, empty, None, True)
        spec = dict(root_offset=[2,3,18])
        before = dict(stance=dict(candidate_root_delta=[0,0,-8]))
        _adjust(spec, before, None, True)
        self.assertEqual(spec["root_offset"], [2,3,10])
        with self.assertRaises(ValueError):
            _adjust(spec, before, {}, True)

    def test_local_and_global_protection(self):
        m = dict(vertices=[[1,-2,3],[4,-5,6],[7,-8,0]], faces=[[0,1,2]], colors=[9])
        tags = {"skin":{"first_face":0, "face_count":1}}
        op = dict(side=dict(limit="min_y", lock=2, to=-5))
        q = copy.deepcopy(m)
        q["vertices"][2][2] = -5
        self.assertEqual(_compare(m, q, tags, op), {"skin":1})
        for j, i in ((0,2),(2,0),(2,1)):
            bad = copy.deepcopy(q)
            bad["vertices"][j][i] += 1
            with self.assertRaises(ValueError):
                _compare(m, bad, tags, op)
        with self.assertRaises(ValueError):
            _compare(m, q, tags, dict(delta=[0,-5,0]))
        with self.assertRaises(ValueError):
            _compare(m, dict(q, colors=[8]), tags, op)
