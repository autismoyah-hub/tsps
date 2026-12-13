import tempfile
import unittest
from asset_forge.registry import inspect_domain, verify_domain_lock
from asset_forge.workflow import create_workflow
from asset_forge.linter import lint_workflow


class CreatureWorkflowTests(unittest.TestCase):
    def test_low_creatures_are_supported_on_the_native_route(self):
        domain = inspect_domain("boss_hd_static")
        self.assertNotIn("compact_squat_quadruped_turtle_lizard", domain["forbidden_patterns"])
        self.assertIn("compact_squat_quadruped_turtle_lizard", domain["legacy_forbidden_patterns"])
        self.assertIn("missing_player_fit", domain["forbidden_patterns"])
        self.assertIn("collapsed_integer_faces", domain["forbidden_patterns"])

    def test_mcp_defaults_to_the_short_card(self):
        from pathlib import Path
        import runpy
        tools = runpy.run_path(str(Path(__file__).resolve().parents[1] / "mcp/server.py"))
        call = tools["dispatch_tool"]
        name = "get_agent_bootstrap"
        schema = next(t["inputSchema"] for t in tools["TOOLS"] if t["name"] == name)
        self.assertIs(schema["properties"]["compact"]["default"], True)
        listing = call(name, {})
        self.assertEqual(listing, call(name, {"compact": True}))
        for d in listing["domains"]:
            args = {"domain_id": d}
            card = call(name, args)
            self.assertEqual(card, call(name, dict(args, compact=True)))
            self.assertLessEqual(len(str(card["card"]).split()), 350)
            self.assertNotIn("non_negotiable_rules", card)

    def test_contract_and_native_path(self):
        check = verify_domain_lock()
        self.assertTrue(check["ok"], check)
        with tempfile.TemporaryDirectory() as work:
            wf = create_workflow("boss_hd_static", "A low marsh creature", workspace_dir=work, scale_tiles="1x1")
            self.assertEqual(wf["config"]["generator"], "native_creature_skin")
            self.assertFalse(wf["config"]["has_clean_apose_concept"])
            self.assertFalse(any(n["kind"] == "sculpt_3d" for n in wf["nodes"]))
            self.assertIn("trace_creature_cover", [t for n in wf["nodes"] for t in n["params"]["tools"]])
            package = next(n for n in wf["nodes"] if n["stage"] == "package_for_tsps")
            self.assertEqual(package["params"]["tools"],
                             ["package_for_tsps", "verify_creature_export", "inspect_creature_contact"])
            result = lint_workflow(wf)
            self.assertTrue(result["ok"], result["errors"])
            wf["nodes"] = [n for n in wf["nodes"] if n["stage"] != "native_creature_build"]
            self.assertIn("missing-required-stage", [e["rule"] for e in lint_workflow(wf)["errors"]])

    def test_legacy_stages_preserved(self):
        domain = inspect_domain("boss_hd_static")
        with tempfile.TemporaryDirectory() as work:
            wf = create_workflow("boss_hd_static", "Legacy", workspace_dir=work,
                                 generator="trellis2_underlay_authored_planar")
            self.assertEqual([n["stage"] for n in wf["nodes"]], domain["legacy_required_stages"])
            self.assertNotIn("missing-required-stage", [e["rule"] for e in lint_workflow(wf)["errors"]])
            wf["config"]["has_clean_apose_concept"] = False
            self.assertIn("missing-apose-trellis2", [e["rule"] for e in lint_workflow(wf)["errors"]])
