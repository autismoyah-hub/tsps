import unittest
import json
import tempfile
from pathlib import Path
from PIL import Image
from asset_forge.creature_edit import pose_creature_region
from asset_forge.creature_read import gaps, player_relation
from asset_forge.prompts import build_prompt
import numpy as np


class ReadTests(unittest.TestCase):
    def test_panels_ignore_holes_and_retain_ties(self):
        bg = Image.new("RGB",(10,10))
        npc = bg.copy()
        npc.paste((90,20,20),(1,1,9,9))
        npc.paste((0,0,0),(3,3,7,7))
        player = bg.copy()
        player.paste((90,20,20),(0,0,2,2))
        both = npc.copy()
        both.paste((90,20,20),(0,0,2,2))
        boxes = {"gap":[3,3,7,7],"tip":[0,0,3,3]}
        stats = player_relation(bg, player, npc, both, boxes)
        self.assertEqual(stats["panel_risks"]["gap"], dict(npc=0,player=0,uncertain=0))
        self.assertEqual(stats["panel_risks"]["tip"], dict(npc=3,player=3,uncertain=1))
        for bad in ([1,2,2,11],[0,1,0,2],[False,0,1,1]):
            with self.assertRaises(ValueError):
                player_relation(bg,player,npc,both,{"bad":bad})

    def test_player_tangent_and_cover(self):
        background = Image.new("RGB", (12, 24))
        p = background.copy()
        p.paste((12, 42, 8), (2, 8, 6, 18))
        def compose(x, foreground=True, same=False):
            n = background.copy()
            n.paste((12, 42, 8) if same else (42, 8, 12), (x, 10, x+3, 14))
            b = p.copy()
            b.paste(n.crop((x, 10, x+3, 14)), (x, 10))
            if not foreground:
                b.paste(p.crop((2, 8, 6, 18)), (2, 8))
            return player_relation(background, p, n, b)
        self.assertEqual(compose(7)["relation"], "separate")
        self.assertEqual(compose(6)["relation"], "touching")
        self.assertEqual(compose(4, False)["relation"], "player_in_front")
        self.assertEqual(compose(4, same=True)["relation"], "ambiguous")
        cover = compose(4)
        self.assertEqual(cover["relation"], "covered")
        self.assertEqual(cover["hidden"], 8)
        self.assertIn(cover["covered_xy"][0], [4, 5])
        self.assertIn(cover["covered_xy"][1], range(10, 14))

    def test_reversible_pose_and_protection(self):
        guide = Path(__file__).resolve().parents[1] / "playbooks/boss_hd_static.md"
        spec = json.loads(guide.read_text(encoding="utf-8").split("## Branching skins")[1].split("```json")[1].split("```")[0])
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)/"base.json"
            dst = source.with_name("new.json")
            source.write_text(json.dumps(spec), encoding="utf-8")
            original = source.read_bytes()
            Image.new("RGB", (8, 8)).save(source.with_name("concept.png"))
            args = (source, dst, "head", {"region":"eye", "move":[1,0,0]})
            with self.assertRaisesRegex(ValueError, "protected"):
                pose_creature_region(*args, protect=["eye"])
            self.assertFalse(dst.exists())
            result = pose_creature_region(*args, protect=["trunk"])
            self.assertEqual(result["changed"], ["eye"])
            self.assertEqual(result["surface_stretch"]["worst"]["region"], "eye")
            self.assertGreater(result["surface_stretch"]["peak_abs_log"], 0)
            self.assertEqual(source.read_bytes(), original)
            self.assertTrue(dst.is_file())
            with self.assertRaisesRegex(ValueError, "fresh"):
                pose_creature_region(*args)

    def test_aperture_and_closure(self):
        m = np.zeros((21, 30), bool)
        m[3:16, 6:22] = True
        m[6:12, 10:18] = False
        read = gaps(m, [13, 8])
        self.assertEqual(read["target"]["area"], 48)
        self.assertEqual(read["status"], "enclosed_candidate")
        m[6:12, 10:18] = True
        self.assertEqual(gaps(m, [13, 8])["status"], "surface_at_target")
        m[6:12, 10] = False
        self.assertEqual(gaps(m, [10, 8])["status"], "uncertain_sliver")
        m[3:6, 10] = False
        self.assertEqual(gaps(m, [10, 8])["status"], "open_to_exterior")

    def test_ambiguous(self):
        with self.assertRaises(ValueError):
            gaps(np.zeros((2, 2), bool))
        with self.assertRaises(ValueError):
            gaps(np.ones((2, 2), bool), [1, -1])

    def test_quiet_role_and_legacy(self):
        args = dict(domain_id="boss_hd_static", asset_name="Fixture", mode="hero_concept",
                    body_plan="A quiet animal.", scale_tiles="1x1", theme_world="estuary")
        old = build_prompt(**args)
        new = build_prompt(**args, creature_role="ambient")
        self.assertNotIn("creature_role", old["boss_plan"]["inputs"])
        self.assertIn("low-threat", new["prompt"])
        self.assertNotIn("endgame", new["prompt"])
        self.assertNotIn("triangles", new["prompt"])
        for response in (old, new):
            self.assertEqual(build_prompt(**response["boss_plan"]["inputs"])["boss_plan"], response["boss_plan"])
