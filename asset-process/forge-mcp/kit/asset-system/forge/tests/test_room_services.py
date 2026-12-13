"""A walkable exhibit must retain the right action at its intended stop."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest
from unittest.mock import patch

from PIL import Image

from asset_forge import room_study
from asset_forge.room_compose import compose_room
from asset_forge.room_stage import prepare_room_study
from asset_forge.room_package import bind_room
from asset_forge.room_walk import verify_room_walk
from asset_forge.tsps_packager import package_for_tsps


class ServiceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.order = self.root / "order"
        self.pack = self.root / "pack"
        Image.new("RGB", (8,8)).save(self.root/"ref.png")
        self.src = dict(format="walk-1", reference_png="ref.png", palette=dict(wood=[5,4,43]),
                        ground=[[-4,-4,4,4]], eyes=dict(left=[-1110,0,1240]),
                        modules=dict(desk=dict(solid=True, size=[2,1], parts=[
                            dict(form="timber",name="leg",paint="wood",rows=[[0,0,0,70,70],[0,0,120,52,52]])])),
                        groups=dict(counter=[dict(piece="desk",at=[2,0,1])]),
                        walks={"visit":{"from":[0,-3],"to":[1,1],"touch":["desk",0],"bind":{"to":"counter"}}},
                        actions=dict(desk=dict(walk="visit",verb="Read",message="The ferry is here.")))

    def compose(self, **kw):
        file = self.root/"draft.json"
        file.write_text(json.dumps(self.src))
        return compose_room(file, self.order, **kw)

    def stage(self, **kw):
        return prepare_room_study(self.order, [5000,5000], {"id":1,"size":1}, "visit", stop=-1, **kw)

    def test_isolated_install(self):
        script = Path(__file__).resolve().parents[1]/"room_replay.py"
        (self.root/"asset_forge.py").write_text("raise RuntimeError('wrong import')")
        run = subprocess.run([sys.executable,"-I","-B",str(script)], cwd=self.root, text=True,
                             capture_output=True, timeout=120)
        self.assertEqual(run.returncode,0,run.stderr)
        self.assertIn("Offline stdio replay verified",run.stdout)

    def test_move_preserves_rotated_contact(self):
        result = self.compose(moves=dict(counter=[0,1]))
        self.assertTrue(result["service_points"]["desk"]["adjacent"])
        self.assertEqual(self.stage(proof=True)["stop"], [1,2])

    def test_wrong_route_target_or_text(self):
        for bad in (dict(walk="return"), dict(message="<tag>"), dict(verb="Two words")):
            with self.subTest(change=bad):
                original = deepcopy(self.src)
                self.src["actions"]["desk"].update(bad)
                with self.assertRaises(ValueError):
                    self.compose()
                self.assertFalse(self.order.exists())
                self.src = original
        self.src["actions"]["book"] = self.src["actions"].pop("desk")
        with self.assertRaisesRegex(ValueError, "touch"):
            self.compose()

    def test_lost_contact_is_editable_but_no_proof(self):
        self.src["walks"]["visit"].pop("bind")
        result = self.compose(moves={"counter":[1,0]})
        self.assertFalse(result["service_points"]["desk"]["adjacent"])
        self.assertTrue(self.stage()["ok"])
        with self.assertRaisesRegex(ValueError, "Repair walk"):
            self.stage(proof=True)

    def test_terrain_under_paving_and_a_real_cut(self):
        self.src["fields"] = dict(turf=dict(rects=[[-4,-4,4,4]],height=-6,paint="wood"),
                                  path=dict(rects=[[-1,-3,0,-2]],height=2,paint="wood"))
        result = self.compose()
        self.assertGreater(result["ground_layers"]["walked_tiles"], 0)
        rows = json.loads((self.order/"routes.json").read_bytes())["clearance"]["ground_layers"]
        self.assertEqual({item["z"][0] for item in rows["tiles"]["0,-3"]}, {-6,2})
        self.src["fields"]["turf"]["holes"] = [[-1,-3,0,-2]]
        self.order = self.root/"cut"
        fixed = self.compose()
        self.assertEqual(result["walks"],fixed["walks"])
        self.assertEqual(fixed["ground_layers"]["walked_tiles"],0)

    def test_legacy_room(self):
        self.src.pop("actions")
        self.compose()
        self.assertNotIn("service_points", self.stage(proof=True))

    def capture_study(self):
        self.compose()
        viewer = self.root/"test.bin"
        viewer.write_bytes(b"viewer")
        def capture(arena, cache, lines, folder, count):
            for j in range(3):
                yield Image.new("RGB",(512,334),(j, int(any(l.startswith("npc ") for l in lines)),
                                                    int(any(l.startswith("player ") for l in lines))))
        with (patch.object(room_study.paths,"get_arena_view_exe",return_value=viewer),
              patch.object(room_study.paths,"get_rev239_cache_dir",return_value=self.root),
              patch.object(room_study,"_capture",side_effect=capture)):
            data = self.stage(proof=True, capture=self.root/"native")
        return data

    def test_unbound_options_offer_existing_visits_without_assuming_intent(self):
        self.src.pop("actions")
        self.src["walks"]["other"] = deepcopy(self.src["walks"]["visit"])
        data = self.capture_study()
        args = data["room_kit"] | dict(loc_start=61000, vacant_region=773,
                                       actions={"desk": {"verb": "Read", "message": "Board here."}})
        package_for_tsps(domain_id="room_lair_hd", asset_name="Test", out_dir=self.pack,
                         model_bins=data["models"], room_kit=args, scale_tiles="room_chunk",
                         creativity=8)
        checked = verify_room_walk(self.order, self.pack)
        self.assertFalse(checked["actions_bound"])
        self.assertFalse(checked["service_points"])
        self.assertIn("touch", checked["action_check"])
        self.assertCountEqual(checked["unbound_actions"]["desk"]["candidate_walks"], ["other", "visit"])
        self.assertEqual(checked["unbound_actions"]["desk"]["message"], "Board here.")

    def test_option_reaches_package_and_replay(self):
        data = self.capture_study()
        args = data["room_kit"] | dict(loc_start=61000,vacant_region=773)
        self.assertEqual(args["actions"], {"desk":{"verb":"Read","message":"The ferry is here."}})
        profile = json.loads((self.order/"kit/build.json").read_bytes())["profile"]
        for change in (dict(actions={}), dict(actions=dict(desk=dict(verb="Read",message="Gone"))),
                       dict(walkable_rects=[[-4,-4,4,3]])):
            with self.assertRaisesRegex(ValueError, "Actions changed|action routes"):
                bind_room(data["models"], args | change, profile)
        package_for_tsps(domain_id="room_lair_hd", asset_name="Test", out_dir=self.pack,
                         model_bins=data["models"], room_kit=args, scale_tiles="room_chunk",
                         creativity=8)
        checked = verify_room_walk(self.order, self.pack)
        self.assertTrue(checked["actions_bound"])
        self.assertEqual(checked["unbound_actions"], {})
        self.assertEqual(checked["service_points"]["desk"]["stop"], [1,1])
        manifest = self.pack/"tsps-manifest.json"
        raw = json.loads(manifest.read_bytes())
        raw["native_study"]["actions"]["desk"]["message"] = "Wrong trip"
        manifest.write_text(json.dumps(raw))
        with self.assertRaisesRegex(ValueError, "authored actions"):
            verify_room_walk(self.order, self.pack)
