"""Counterexamples for actor contact and positive controls."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from asset_forge.creature_contact import _side, _summary, compare_layers, inspect_creature_contact


def scene(*items):
    image = Image.new("RGB", (9, 8))
    for k in items:
        for x in {"player": (2, 3), "npc": (3, 4, 5), "near": (6, 7),
                  "ear": (5,), "edge": (0,), "drift": (1,)}[k]:
            image.putpixel((x, 4), (0, 170, 0) if k in ("player", "near") else (80, 0, 0))
    return image


def compare(*items):
    return compare_layers(scene(), scene("npc"), scene("near"), scene("near", "npc"),
                          scene("player"), scene(*items))


class Contact(unittest.TestCase):
    def test_each_actor(self):
        for actors, status in [(("player",), "npc_missing_at_contact"),
                               (("npc",), "player_missing_at_contact"),
                               (("npc", "player"), "both_contribute"),
                               (("player", "npc"), "both_contribute"),
                               (("player", "ear"), "review_views"),
                               ((), "review_views")]:
            views = {yaw: compare(*actors) for yaw in ["2", "512", "1024"]}
            self.assertEqual(_summary(views)[0], status)
        self.assertEqual(compare("player", "npc")["contact"]["confirmed_player_cover"], 1)
        self.assertEqual(compare("npc", "player")["contact"]["confirmed_player_cover"], 0)

    def test_failed_adjacent(self):
        c = compare_layers(scene(), scene("npc"), scene("near"), scene("near"),
                           scene("player"), scene("player"))
        self.assertEqual(c["state"], "control_failed")

    def test_contained_control(self):
        args = (scene(), scene("ear"), scene("npc"), scene("npc"), scene("player"), scene("player"))
        self.assertEqual(compare_layers(*args)["state"], "control_failed")
        west = scene("near")
        ok = compare_layers(*args, west=west, west_both=scene("ear", "near"))
        self.assertEqual(ok["control"], "west")
        self.assertEqual(ok["adjacent"]["state"], "unresolved")
        self.assertEqual(ok["state"], "no_npc_difference")
        failed = compare_layers(*args, west=west, west_both=west)
        self.assertEqual(failed["state"], "control_failed")
        with self.assertRaises(ValueError):
            compare_layers(*args, west=west)
        with self.assertRaises(ValueError):
            compare_layers(*args[:3], scene("npc","drift"), *args[4:], west=west, west_both=west)

    def test_partial_angles(self):
        views = {"2": compare("player"), "512": compare("player")}
        self.assertEqual(_summary(views)[0], "review_views")
        views["1024"] = compare("player", "npc")
        self.assertEqual(_summary(views)[0], "review_views")

    def test_scene_checks(self):
        self.assertEqual(compare("player", "drift")["state"], "check_scene")
        for a, b in [("player", "edge"), ("edge", "npc")]:
            self.assertEqual(_side(scene(), scene(a), scene(b), scene(a))["state"], "check_scene")
        self.assertEqual(_side(scene(), scene("player"), scene("player"), scene("player"))["state"],
                         "unresolved")
        with self.assertRaises(ValueError):
            _side(scene(), scene(), scene("npc"), scene("npc"))

    def test_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "fresh"
            for opts in [{}, {"peer_npc_id": -2}, {"peer_npc_id": True}, {"export": {}},
                         {"peer_npc_id": 2, "export": {}}]:
                with self.assertRaises(ValueError):
                    inspect_creature_contact(path, **opts)
            with self.assertRaises(ValueError):
                inspect_creature_contact(folder, peer_npc_id=1)
            with patch("asset_forge.creature_contact.paths.get_arena_view_exe", return_value=None):
                d = inspect_creature_contact(path, peer_npc_id=1)
                self.assertEqual(d["status"], "unavailable")
                self.assertFalse(d["client_verified"])
            self.assertFalse(path.exists())
