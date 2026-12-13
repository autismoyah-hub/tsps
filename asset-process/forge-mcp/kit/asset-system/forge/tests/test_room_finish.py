"""Exercises for original walkable surfaces. Uses only synthetic inputs."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from asset_forge.room_compose import _layout, compose_room
from asset_forge.room_finish import courses, finish


def paving(count=4):
    return dict(along="x", bed=2, rise=1, inset=8, rows=[
        dict(name="lip", width=48, count=count, tones=["clay"], rim="dark"),
        dict(name="lane", width=80, count=count, tones=["stone", "chalk"], rim="stone")])


def example():
    src = dict(format="walk-1", reference_png="ref.png",
               palette=dict(clay=[5, 6, 51], dark=[2, 1, 22], stone=[2, 1, 51], chalk=[2, 1, 78]),
               ground=[[-5, -5, 5, 5]], eyes=dict(view=[0, -1050, 900]),
               walks={"cross": {"from": [0, 1], "to": [0, -2]}})
    src["modules"] = dict(
        quay=dict(solid=False, size=[2, 1], courses=paving(),
                  join=dict(edge="lip", to="deck", like="lane")),
        deck=dict(solid=False, size=[1, 1], courses=paving(2)))
    src["groups"] = dict(land=[dict(piece="quay", at=[0, 0, 0])],
                         water=[dict(piece="deck", at=[0, -1, 0])])
    return src


def split(src):
    notes = []
    _, _, groups, pieces = _layout(src, notes)
    return {p["key"]: p for p in pieces}, groups, notes


class Joins(unittest.TestCase):
    def test_rotate_about_occupied_box(self):
        for r, where in enumerate([(0, -1), (-1, 1), (1, 1), (1, 0)]):
            with self.subTest(r=r):
                src = example()
                src["groups"]["land"][0]["at"][2] = r
                src["groups"]["water"][0]["at"] = [*where, 0]
                before = deepcopy(src)
                pieces, _, notes = split(src)
                self.assertEqual(src, before)
                self.assertEqual(notes[0]["stones"], ["lip0", "lip1"])
                self.assertEqual(notes[0]["tiles"], [where])
                parts = pieces["quay"]["parts"]
                self.assertEqual([p["paint"][0] for p in parts[:4]], ["stone", "chalk", "clay", "clay"])
                self.assertEqual(parts[1]["paint"][2:], ["stone"] * 8)
                del src["modules"]["quay"]["join"]
                original = split(src)[0]["quay"]["parts"]
                for a, b in zip(parts, original):
                    self.assertEqual(dict(a, paint=b["paint"]), b)

    def test_vertical_high_edge_and_rotated_target(self):
        src = example()
        q = src["modules"]["quay"]
        q["size"] = [1, 2]
        q["courses"]["along"] = "y"
        q["join"].update(edge="lane", like="lip")
        src["modules"]["deck"].update(size=[2, 1], courses=paving())
        src["groups"]["water"][0]["at"] = [1, 0, 1]
        notes = split(src)[2]
        self.assertEqual(notes[0]["tiles"], [(1, 0), (1, 1)])
        self.assertEqual(notes[0]["stones"], ["lane0", "lane1", "lane2", "lane3"])

    def test_reuse_patterns_and_respect_field_exclusions(self):
        src = example()
        src["groups"]["land"][0].update(count=4, step=[2, 0])
        src["groups"]["water"][0].update(count=2, step=[2, 0])
        src["groups"]["end"] = [dict(piece="deck", at=[7, -1, 0])]
        src["fields"] = {"sand": {"rects": [[0, 0, 7, 0]], "except": ["quay"], "paint": "stone"}}
        pieces, groups, notes = split(src)
        self.assertEqual(set(pieces), {"quay", "quay_join1", "quay_join2", "deck"})
        self.assertEqual(pieces["quay"]["at"], [[4, 0, 0]])
        self.assertEqual(pieces["quay_join1"]["at"], [[0, 0, 0], [2, 0, 0]])
        self.assertEqual(groups["quay_join1", 1], "land")
        self.assertEqual([r["index"] for r in notes], [0, 1, 3])
        self.assertEqual(notes[-1]["stones"], ["lip2", "lip3"])
        self.assertEqual(split(src), (pieces, groups, notes))

    def test_quantize_uneven_tiles_and_match_split_edges(self):
        src = example()
        rows = src["modules"]["quay"]["courses"]["rows"]
        for row in rows:
            row["count"] = 3
        pieces, _, notes = split(src)
        self.assertEqual(notes[0]["stones"], ["lip0", "lip1"])  # 85..170 midpoint below 128
        rows[0]["count"] = 2
        parts = split(src)[0]["quay"]["parts"]
        self.assertGreater(len(parts[0]["facets"]), 10)
        self.assertEqual(parts[0]["paint"], ["stone"] * len(parts[0]["facets"]))

    def test_no_adjacency_or_overlap(self):
        for xy in [[-1, -1], [0, -2], [1, 0], [0, 1]]:
            src = example()
            src["groups"]["water"][0]["at"] = [*xy, 0]
            with self.subTest(xy=xy), self.assertRaises(ValueError):
                split(src)

    def test_forbid_ambiguous_and_unchanged_joins(self):
        for case in ("solid", "inlay", "same", "sparse", "target", "collision", "unchanged"):
            src = example()
            q = src["modules"]["quay"]
            lip, lane = q["courses"]["rows"]
            src["groups"]["land"][0].update(count=2, step=[2, 0])
            if case == "solid":
                src["modules"]["deck"].update(solid=True, parts=[])
                del src["modules"]["deck"]["courses"]
            elif case == "inlay":
                lip.update(inlay=dict(tone="stone", every=1, offset=0))
            elif case == "same":
                q["join"]["like"] = "lip"
            elif case == "sparse":
                lip["count"] = lane["count"] = 1
                lane["tones"] = ["stone"]
            elif case == "target":
                src["walks"]["cross"]["touch"] = ["quay", 1]
            elif case == "collision":
                src["modules"]["Quay_join1"] = src["modules"]["deck"]
                src["groups"]["water"].append(dict(piece="Quay_join1", at=[4, 4, 0]))
            else:
                lip.update(tones=lane["tones"], rim=lane["rim"])
            with self.subTest(case=case), self.assertRaises(ValueError):
                split(src)


class SurfaceTests(unittest.TestCase):
    def test_inlay_replaces_cap_without_extra_area_or_depth(self):
        spec = paving()
        plain = courses(spec, [2, 1])
        spec["rows"][1].update(inlay=dict(tone="dark", every=2, offset=1))
        parts = courses(spec, [2, 1])
        for i, (a, b) in enumerate(zip(plain, parts)):
            if i not in [5, 7]:
                self.assertEqual(a, b)
                continue
            self.assertEqual(len(b["facets"]), len(a["facets"]) + 8)
            self.assertEqual(b["paint"][8:10], ["dark"] * 2)
            area = 0
            for tri in b["facets"][:10]:
                (x, y, z), (u, v, w), (s, t, h) = [b["points"][j] for j in tri]
                self.assertEqual((z, w, h), (3, 3, 3))
                twice = (u-x)*(t-y)-(v-y)*(s-x)
                self.assertGreater(twice, 0)
                area += twice
            self.assertEqual(area, 2 * (64-16) * (80-16))

    def test_unsupported_inlays(self):
        for step, offset, size in ((2, 2, [2, 1]), (5, 1, [2, 1]), (1, 0, [4, 1])):
            spec = paving()
            spec["rows"][0].update(inlay=dict(tone="dark", every=step, offset=offset))
            with self.assertRaises(ValueError):
                courses(spec, size)

    def test_strip_and_shorter_diagonal(self):
        panel = dict(name="flat", flat=False, paint="stone", facets=[[0, 1, 2], [0, 2, 3]],
                     points=[[-40, 0, 3], [-30, -5, 3], [40, 0, 3], [30, 5, 3]])
        out = finish(dict(panel, surface_edit={"diagonal": True}))
        self.assertEqual(out["facets"], [[0, 1, 3], [1, 2, 3]])
        panel["points"] = [[0, 0, 2], [16, 0, 2], [16, 64, 2], [0, 64, 2]]
        out = finish(dict(panel, surface_edit={"bands": 4}))
        self.assertEqual(len(out["facets"]), 8)
        with self.assertRaises(ValueError):
            finish(dict(panel, surface_edit={"diagonal": True}))


class Builds(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        Image.new("RGB", (12, 12), "gray").save(self.root / "ref.png")

    def build(self, src, name, **opts):
        source = self.root / "example.json"
        source.write_text(json.dumps(src))
        return compose_room(source, self.root / name, **opts)

    def test_move_recomputes_without_extra_scenery(self):
        src = example()
        a = self.build(src, "here")
        b = compose_room(a["source"], self.root / "next", moves={"water": [1, 0]})
        self.assertEqual(a["first_join"]["stones"], ["lip0", "lip1"])
        self.assertEqual(b["first_join"]["stones"], ["lip2", "lip3"])
        self.assertEqual(a["walks"], b["walks"])
        self.assertEqual(a["edge_contacts"], 0)
        self.assertEqual(a["ground_layers"]["walked_tiles"], 0)
        self.assertEqual(json.loads(Path(b["source"]).read_bytes())["modules"], src["modules"])
        with self.assertRaises(ValueError):
            compose_room(a["source"], self.root / "bad", moves={"water": [-1, 0]})
        self.assertFalse((self.root / "bad").exists())

    def test_missing_rails_only_affect_their_own_edges(self):
        src = example()
        span = dict(name="span", form="boardwalk", width=1, offsets=[0, 0], boards=4,
                    post="stone", rail="clay", paint="clay", fasteners=4)
        src.update(ground=[[-1, 0, 1, 0]], walks={"cross": {"from": [-1, 0], "to": [1, 0]}},
                   groups=dict(test=[dict(piece="deck", at=[0, 0, 0])]),
                   modules=dict(deck=dict(size=[1, 2], solid=False, parts=[span])))
        for rails, expected in (("both", 2), ("left", 1), ("right", 1), ("none", 0)):
            span["rails"] = rails
            ans = self.build(src, rails)
            self.assertEqual(ans["floor_contacts"], 0)
            self.assertEqual(ans["edge_contacts"], expected)
            nav = json.loads((self.root / rails / "routes.json").read_bytes())
            self.assertEqual(nav["crossings"]["inspected"], 2)
            if expected:
                self.assertTrue(ans["first_edge_contact"]["parts"])
        span["fasteners"] = 5
        with self.assertRaises(ValueError):
            self.build(src, "spacing")