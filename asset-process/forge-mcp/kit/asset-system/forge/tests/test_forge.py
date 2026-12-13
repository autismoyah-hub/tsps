"""Comprehensive verification suite for OSRS Asset Forge v3.0 (all 10 domains, zero-context
strict blank-PC portability, adjustable profiles, pure-Python OSRS codec/renderer/auditor,
Concept-to-Model Realization metric, HMAC Concept Ledger & zero-reuse provenance, TSPS drop-in
packager & live verification, verdict bridge, native 3D icons & HUD widgets, and 47-tool MCP)."""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

EXPECTED_MCP_TOOL_COUNT = 129
FORGE_ROOT = Path(__file__).resolve().parent.parent
if str(FORGE_ROOT) not in sys.path:
    sys.path.insert(0, str(FORGE_ROOT))


def _load_forge_mcp_server():
    """Load local `forge/mcp/server.py` directly so PyPI's `mcp` package never shadows it."""
    spec = importlib.util.spec_from_file_location("forge_mcp_server_mod", FORGE_ROOT / "mcp" / "server.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

from asset_forge.doctor import forge_doctor, get_agent_bootstrap
from asset_forge.estimator import estimate_workflow
from asset_forge.gallery import list_gallery, render_canvas_html, render_gallery_index
from asset_forge.gates import (
    check_cleancheck,
    check_icon_36x32,
    check_packed_loose_parity,
    check_path1_lock,
    check_rear34_value_floor,
    run_all_applicable_gates,
)
from asset_forge.genvas_bridge import genvas_status
from asset_forge.image_ops import (
    cutout_white_to_alpha,
    make_contact_sheet,
    make_guide,
    make_icon_36x32,
    make_slate_bg,
    split_sheet,
)
from asset_forge.linter import lint_workflow
from asset_forge.mesh_audit import audit_mesh_portable, check_batch_diversity_portable
from asset_forge.osrs_codec import encode_model, measure_tsps_budget, verify_roundtrip
from asset_forge.osrs_renderer import render_model_views
from asset_forge.profiles import list_profiles, resolve_profile
from asset_forge.prompts import build_prompt, lint_prompt
from asset_forge.registry import list_domains, read_guide, verify_domain_lock
from asset_forge.runner import run_status, run_workflow
from asset_forge.tsps_packager import package_for_tsps
from asset_forge.workflow import (
    RevisionConflictError,
    add_node,
    create_workflow,
    inspect_node,
    load_workflow,
    update_workflow,
)


def _make_synthetic_osrs_cube_bin(path: Path, *, color_hsl: int = 22440, scale: int = 80) -> Path:
    """Build a valid, closed, zero-degenerate rev-239 OSRS cube `.bin` in pure Python."""
    s = scale
    verts = [
        (-s, 0, -s), (s, 0, -s), (s, 0, s), (-s, 0, s),
        (-s, -2 * s, -s), (s, -2 * s, -s), (s, -2 * s, s), (-s, -2 * s, s),
    ]
    faces = [
        (0, 1, 2), (0, 2, 3),
        (4, 6, 5), (4, 7, 6),
        (0, 4, 5), (0, 5, 1),
        (1, 5, 6), (1, 6, 2),
        (2, 6, 7), (2, 7, 3),
        (3, 7, 4), (3, 4, 0),
    ]
    raw = encode_model({
        "vertices": verts,
        "faces": faces,
        "colors": [color_hsl] * len(faces),
        "priorities": [0] * len(faces),
        "render_types": [0] * len(faces),
        "alphas": [0] * len(faces),
    })
    path.write_bytes(raw)
    return path


class TestForgeAllDomains(unittest.TestCase):
    def test_all_10_domains_locked_and_valid(self):
        domains = list_domains()
        self.assertEqual(len(domains), 10)
        ids = {d["domain_id"] for d in domains}
        self.assertEqual(
            ids,
            {
                "object_furniture",
                "weapon_hd",
                "armour_tweak",
                "boss_hd_static",
                "boss_animation_a22",
                "room_lair_hd",
                "vfx_spotanim",
                "ui_interface",
                "highrev_port",
                "media_showcase",
            },
        )
        lock = verify_domain_lock()
        self.assertTrue(lock["ok"], f"Domain lock mismatch: {lock}")
        self.assertEqual(lock["count"], 10)

    def test_read_guide_returns_contract_and_briefs(self):
        g = read_guide("boss_hd_static")
        self.assertEqual(g["domain_id"], "boss_hd_static")
        self.assertIn("trellis2_4b_plus_cad_weapon", g["source_split"]["allowed_generators"])
        self.assertIsInstance(g["briefs"], list)
        from asset_forge import paths as _paths
        if _paths.get_teacher_fable_root() is not None and not _paths.is_strict_isolation():
            self.assertTrue(any(b["exists"] for b in g["briefs"]))

    def test_every_domain_scaffolds_and_passes_lint_and_zero_usd_estimate(self):
        with tempfile.TemporaryDirectory() as td:
            for d in list_domains():
                did = d["domain_id"]
                wf = create_workflow(
                    did,
                    f"Sample {did}",
                    workspace_dir=Path(td) / did,
                    theme_world="test_distinct_world",
                    creativity=8,
                )
                self.assertEqual(wf["revision"], 1)
                lint = lint_workflow(wf)
                self.assertTrue(lint["ok"], f"Domain {did} failed lint: {lint}")
                est = estimate_workflow(wf)
                self.assertTrue(est["pricing"]["policy_ok"])
                self.assertEqual(est["pricing"]["total_estimated_usd"], 0.0)
                self.assertEqual(est["pricing"]["spend_cap_usd"], 0.0)
                self.assertEqual(wf["acceptance_status"], "pending_owner_verdict")

    def test_linter_catches_all_historical_and_genvas_failure_modes(self):
        with tempfile.TemporaryDirectory() as td:
            wf_boss = create_workflow(
                "boss_hd_static",
                "Bad Lego Boss",
                workspace_dir=Path(td) / "bad-boss",
                theme_world="drowned_vaults",
                creativity=10,
                generator="procedural_cad_humanoid_body",
            )
            res = lint_workflow(wf_boss)
            self.assertFalse(res["ok"])
            self.assertIn("forbidden-generator", {e["rule"] for e in res["errors"]})

            wf_boss2 = create_workflow(
                "boss_hd_static",
                "Blotch Multi Boss",
                workspace_dir=Path(td) / "bad-boss2",
                creativity=10,
            )
            update_workflow(
                wf_boss2,
                config_patch={
                    "semantic_material_ramps": False,
                    "planned_parts": 2,
                    "planned_sequences": 5,
                    "has_real_game_reference": False,
                    "standalone_no_cache": False,
                },
            )
            res2 = lint_workflow(load_workflow(Path(td) / "bad-boss2"))
            rules2 = {e["rule"] for e in res2["errors"]}
            self.assertIn("missing-explicit-theme", rules2)
            self.assertIn("raw-uv-blotch-paint", rules2)
            self.assertIn("tsps-multipart-frozen-npc", rules2)
            self.assertIn("missing-real-reference", rules2)

            wf_arm = create_workflow(
                "armour_tweak",
                "Bad Scratch Plate",
                workspace_dir=Path(td) / "bad-armour",
                theme_world="obsidian_plate",
                creativity=5,
                generator="from_scratch_procedural_armour",
            )
            update_workflow(wf_arm, config_patch={"male_and_female_models": False})
            res_arm = lint_workflow(load_workflow(Path(td) / "bad-armour"))
            rules_arm = {e["rule"] for e in res_arm["errors"]}
            self.assertIn("forbidden-generator", rules_arm)
            self.assertIn("missing-female-armour", rules_arm)

            wf_paid = create_workflow("media_showcase", "Paid Audio", workspace_dir=Path(td) / "bad-paid")
            add_node(
                wf_paid,
                "n99_paid_genvas",
                "genvas_byok",
                "Paid ElevenLabs Voice",
                provider="elevenlabs_api",
                inputs=[wf_paid["nodes"][0]["id"]],
            )
            res_paid = lint_workflow(load_workflow(Path(td) / "bad-paid"))
            self.assertIn("unauthorized-paid-provider", {e["rule"] for e in res_paid["errors"]})
            est_paid = estimate_workflow(load_workflow(Path(td) / "bad-paid"))
            self.assertFalse(est_paid["pricing"]["policy_ok"])
            self.assertTrue(est_paid["pricing"]["exceeds_spend_cap"])

            wf_acc = create_workflow("weapon_hd", "Premature Sword", workspace_dir=Path(td) / "bad-acc")
            wf_acc["acceptance_status"] = "Strong"
            res_acc = lint_workflow(wf_acc)
            self.assertIn("self-declared-acceptance", {e["rule"] for e in res_acc["errors"]})

            wf_ui = create_workflow("ui_interface", "HUD Icons", workspace_dir=Path(td) / "ui-hygiene")
            add_node(wf_ui, "orphan_node", "concept", "Orphan Icon", inputs=[], params={"prompt": "8k masterpiece icon on transparent background"})
            add_node(wf_ui, "icon_a", "concept", "Icon A", inputs=[wf_ui["nodes"][0]["id"]], params={"role": "icon"})
            add_node(wf_ui, "icon_b", "concept", "Icon B", inputs=[wf_ui["nodes"][0]["id"]], params={"role": "icon"})
            res_ui = lint_workflow(load_workflow(Path(td) / "ui-hygiene"))
            err_rules = {e["rule"] for e in res_ui["errors"]}
            warn_rules = {w["rule"] for w in res_ui["warnings"]}
            self.assertIn("prompt:rgb-transparent-prompt-trap", err_rules)
            self.assertIn("disconnected-node", warn_rules)
            self.assertIn("prompt:banned-slop-booster", warn_rules)
            self.assertIn("batch-not-sheet", warn_rules)

    def test_optimistic_concurrency_and_prompt_revisions(self):
        with tempfile.TemporaryDirectory() as td:
            wf = create_workflow("weapon_hd", "Sunblade", workspace_dir=Path(td) / "sunblade")
            self.assertEqual(wf["revision"], 1)
            nid = wf["nodes"][1]["id"]
            update_workflow(wf, node_updates={nid: {"params": {"prompt": "First clean #B88C4A planar OSRS sword concept render."}}}, expected_revision=1)
            self.assertEqual(wf["revision"], 2)

            with self.assertRaises(RevisionConflictError):
                update_workflow(wf, config_patch={"planned_parts": 1}, expected_revision=1)

            update_workflow(wf, node_updates={nid: {"params": {"prompt": "Second clean #B88C4A planar OSRS sword concept render."}}}, expected_revision=2)
            self.assertEqual(wf["revision"], 3)
            node = inspect_node(load_workflow(wf["workspace_dir"]), nid)
            self.assertEqual(len(node["prompt_revisions"]), 1)
            self.assertIn("First clean", node["prompt_revisions"][0]["prompt"])

    def test_prompt_engine_and_all_local_image_ops(self):
        for mode in ("hero_concept", "concept_grid_2x2", "trellis2_apose", "object_sheet", "targeted_edit"):
            spec = build_prompt("boss_hd_static", "Brinewarden", mode=mode, theme_world="drowned_vaults_brass")
            self.assertTrue(spec["lint"]["ok"], f"Mode {mode} failed prompt lint: {spec}")
            self.assertEqual(spec["lint"]["warning_count"], 0, f"Mode {mode} had prompt warnings: {spec['lint']}")

        bad = lint_prompt("8k stunning OSRS HD boss on transparent background", target_model="nano-banana", is_trellis_apose=True)
        self.assertFalse(bad["ok"])
        self.assertIn("rgb-transparent-prompt-trap", {e["rule"] for e in bad["errors"]})
        self.assertIn("apose-missing-white-bg", {e["rule"] for e in bad["errors"]})
        self.assertIn("missing-osrs-untextured-lock", {w["rule"] for w in bad["warnings"]})

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            g1 = make_guide(td_p / "guide-corners.png", cols=2, rows=2, width=512, height=512, style="corners")
            self.assertEqual(len(g1["cells"]), 4)
            self.assertTrue((td_p / "guide-corners.guide.json").is_file())
            g2 = make_guide(td_p / "guide-env.png", cols=2, rows=1, width=512, height=256, style="envelopes")
            self.assertEqual(len(g2["cells"]), 2)

            # Synthetic 4-item sheet on white bg -> cutout_white_to_alpha -> split_sheet -> make_icon_36x32
            sheet = Image.new("RGB", (256, 256), (255, 255, 255))
            d = ImageDraw.Draw(sheet)
            for bx, by in ((20, 20), (150, 20), (20, 150), (150, 150)):
                d.rectangle([bx, by, bx + 60, by + 56], fill=(180, 120, 60))
            sheet_p = td_p / "sheet-white.png"
            sheet.save(sheet_p)

            cut_p = td_p / "sheet-alpha.png"
            cut = cutout_white_to_alpha(sheet_p, cut_p)
            self.assertTrue(cut["ok"])
            self.assertGreater(cut["cleared_bg_pixels"], 30000)

            sp = split_sheet(cut_p, td_p / "pieces", names=["helm", "body", "legs", "shield"])
            self.assertTrue(sp["ok"])
            self.assertEqual(sp["count"], 4)
            self.assertEqual([p["name"] for p in sp["pieces"]], ["helm", "body", "legs", "shield"])

            ic = make_icon_36x32(sp["pieces"][0]["file"], td_p / "helm-36x32.png")
            self.assertTrue(ic["ok"], ic)
            self.assertTrue(check_icon_36x32(td_p / "helm-36x32.png")["ok"])

            cs = make_contact_sheet(
                [{"path": sp["pieces"][0]["file"], "label": "Neon"}, {"path": sp["pieces"][1]["file"], "label": "Astra"}],
                td_p / "compare.png",
                title="Neon vs Astra",
            )
            self.assertTrue(cs["ok"])
            self.assertTrue((td_p / "compare.png").is_file())

            w_im = Image.new("RGB", (64, 64), (255, 255, 255))
            ImageDraw.Draw(w_im).rectangle([20, 20, 44, 44], fill=(100, 140, 180))
            w_p = td_p / "white.jpg"
            s_p = td_p / "slate.jpg"
            w_im.save(w_p)
            sl = make_slate_bg(w_p, s_p)
            self.assertTrue(sl["ok"])
            self.assertGreater(sl["filled_pixels"], 2000)

    def test_rear34_value_floor_and_packed_loose_parity_gates(self):
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            bright = Image.new("RGB", (64, 64), (48, 43, 37))
            ImageDraw.Draw(bright).rectangle([16, 16, 48, 48], fill=(135, 115, 95))
            bright_p = td_p / "bright.png"
            bright.save(bright_p)
            res_b = check_rear34_value_floor(bright_p)
            self.assertTrue(res_b["ok"], res_b)
            self.assertEqual(res_b["share_below_L14"], 0.0)

            crushed = Image.new("RGB", (64, 64), (48, 43, 37))
            ImageDraw.Draw(crushed).rectangle([16, 16, 48, 48], fill=(12, 10, 10))
            crushed_p = td_p / "crushed.png"
            crushed.save(crushed_p)
            res_c = check_rear34_value_floor(crushed_p)
            self.assertFalse(res_c["ok"], res_c)
            self.assertGreater(res_c["share_below_L14"], 0.9)

            packed_ok = td_p / "packed-ok.png"
            bright.save(packed_ok)
            p_ok = check_packed_loose_parity(bright_p, packed_ok)
            self.assertTrue(p_ok["ok"])
            self.assertEqual(p_ok["diff_pixels"], 0)

            bright_diff = bright.copy()
            bright_diff.putpixel((20, 20), (255, 0, 0))
            packed_bad = td_p / "packed-bad.png"
            bright_diff.save(packed_bad)
            p_bad = check_packed_loose_parity(bright_p, packed_bad)
            self.assertFalse(p_bad["ok"])
            self.assertEqual(p_bad["diff_pixels"], 1)

    def test_content_hashed_partial_dag_caching_and_from_node(self):
        with tempfile.TemporaryDirectory() as td:
            wf = create_workflow("object_furniture", "Runic Brazier", workspace_dir=Path(td) / "brazier")
            add_node(
                wf,
                "n90_guide",
                "image_ops",
                "Silent Placement Guide",
                inputs=[wf["nodes"][0]["id"]],
                params={"op": "make_guide", "cols": 2, "rows": 2, "width": 256, "height": 256},
            )
            add_node(
                wf,
                "n91_prompt",
                "image_ops",
                "Build Locked Prompt",
                inputs=["n90_guide"],
                params={"op": "build_prompt", "mode": "hero_concept", "theme_world": "runic_brass"},
            )
            r1 = run_workflow(wf["workspace_dir"])
            self.assertTrue(r1["ok"], r1)
            by_id_1 = {e["node_id"]: e["status"] for e in r1["manifest"]["executed"]}
            self.assertEqual(by_id_1["n90_guide"], "completed")
            self.assertEqual(by_id_1["n91_prompt"], "completed")

            r2 = run_workflow(wf["workspace_dir"])
            self.assertTrue(r2["ok"], r2)
            by_id_2 = {e["node_id"]: e["status"] for e in r2["manifest"]["executed"]}
            self.assertEqual(by_id_2["n90_guide"], "cached_skip")
            self.assertEqual(by_id_2["n91_prompt"], "cached_skip")

            r3 = run_workflow(wf["workspace_dir"], from_node="n91_prompt")
            self.assertTrue(r3["ok"], r3)
            by_id_3 = {e["node_id"]: e["status"] for e in r3["manifest"]["executed"]}
            self.assertEqual(by_id_3["n90_guide"], "cached_skip")
            self.assertEqual(by_id_3["n91_prompt"], "completed")

    def test_real_gates_cleancheck_canvas_and_master_gallery_hub(self):
        p1 = check_path1_lock()
        self.assertTrue(p1["ok"], f"Path 1 lock failed: {p1}")

        from asset_forge import paths as _paths
        tf_root = _paths.get_teacher_fable_root()
        if tf_root is not None:
            x1 = tf_root / "builds" / "four-revs-c10-trellis" / "rev239-xol-kaan" / "xol-kaan-c10.bin"
            x2 = tf_root / "builds" / "four-revs-c10-trellis" / "r561-pelagios" / "pelagios.bin"
            x3 = tf_root / "builds" / "four-revs-c10-trellis" / "r601-rimeglass" / "rimeglass.bin"
            x4 = tf_root / "builds" / "four-revs-c10-trellis" / "r614-khar-set" / "khar-set.bin"
        else:
            x1 = x2 = x3 = x4 = Path("__absent_workstation_fixture__.bin")
        if all(p.is_file() for p in (x1, x2, x3, x4)):
            cc_pass = check_cleancheck([x4], name="Khar-Set")
            self.assertTrue(cc_pass["ok"], f"Live cleancheck failed on Khar-Set: {cc_pass}")
            cc_catch = check_cleancheck([x2], name="Pelagios")
            self.assertFalse(cc_catch["ok"], "Expected cleancheck to catch Pelagios splotch outside real band")
            self.assertIn("splotch", cc_catch["verdict"])

            with tempfile.TemporaryDirectory() as td:
                wf = create_workflow(
                    "boss_hd_static",
                    "Sitting X Verification Smoke",
                    workspace_dir=Path(td) / "smoke-x",
                    theme_world="temple_jade_colossus",
                    creativity=10,
                )
                run_res = run_workflow(
                    wf["workspace_dir"],
                    model_bins=[x1, x2, x3, x4],
                    named_models={"x1": x1, "x2": x2, "x3": x3, "x4": x4},
                )
                self.assertTrue(run_res["ok"], f"Live run failed: {run_res}")
                st = run_status(wf["workspace_dir"])
                self.assertTrue(st["has_run_manifest"])
                self.assertEqual(st["acceptance_status"], "pending_owner_verdict")

                rnd_sm = render_model_views(x4, Path(td) / "smoke-x" / "renders", size=120, also_icon_36x32=False)
                self.assertTrue(rnd_sm["ok"])
                canvas = render_canvas_html(wf["workspace_dir"])
                self.assertTrue(Path(canvas["canvas_html"]).is_file())
                gal = list_gallery(td)
                self.assertEqual(len(gal), 1)
                # Forge v4.0 fail-closed hub: unjudged workflows MUST be blocked by default!
                idx_blocked = render_gallery_index(td)
                self.assertFalse(idx_blocked["ok"])
                self.assertEqual(len(idx_blocked["blocked_assets"]), 1)
                # Once a hash-bound visual_judge_receipt is present (or enforce_visual_judge=False), hub passes!
                idx = render_gallery_index(td, enforce_visual_judge=False)
                self.assertTrue(idx["ok"])
                self.assertTrue(Path(idx["index_html"]).is_file())

    def test_genvas_bridge_reports_status_without_crashing(self):
        gs = genvas_status()
        self.assertIn("desktop_app_installed", gs)
        self.assertIn("mcpb_bundle_present", gs)

    def test_discovery_defers_mesh_dependencies(self):
        """A fresh stdio host must not load the geometry stack for discovery."""
        script = r"""
import runpy, sys
from unittest.mock import Mock, patch
s = runpy.run_path('mcp/server.py')
assert s['TOOLS']
for name in ('asset_forge.runner', 'asset_forge.gates', 'asset_forge.mesh_audit', 'scipy.optimize'):
    assert name not in sys.modules, name
call = s['dispatch_tool']
runner, gates = Mock(), Mock()
with patch.dict(sys.modules, {'asset_forge.runner': runner, 'asset_forge.gates': gates}):
    assert call('run_status', {'workflow':'w'}) is runner.run_status.return_value
    runner.run_status.assert_called_once_with('w')
    assert call('run_workflow', {'workflow':'w'}) is runner.run_workflow.return_value
    assert call('run_gates', {}) is gates.run_all_applicable_gates.return_value
    assert call('verify_icon_36x32', {'icon_png':'a'}) is gates.check_icon_36x32.return_value
    gates.check_icon_36x32.assert_called_once_with('a')
"""
        fresh = subprocess.run([sys.executable, "-I", "-B", "-c", script], cwd=FORGE_ROOT,
                               capture_output=True, text=True, timeout=30)
        self.assertEqual(fresh.returncode, 0, fresh.stderr)

    def test_stdio_mcp_server_all_78_tools_via_run_cmd(self):
        run_cmd = FORGE_ROOT / "mcp" / "run.cmd"
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            cube_p = td_p / "mcp_cube.bin"
            cube_p.write_bytes(encode_model({
                "vertices": [(-20, 0, -20), (20, 0, -20), (20, 0, 20), (-20, 0, 20), (-20, -40, -20), (20, -40, -20), (20, -40, 20), (-20, -40, 20)],
                "faces": [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (0, 5, 1), (0, 4, 5), (1, 6, 2), (1, 5, 6), (2, 7, 3), (2, 6, 7), (3, 4, 0), (3, 7, 4)],
                "colors": [22440] * 12,
                "priorities": [0] * 12,
                "render_types": [0] * 12,
                "alphas": [0] * 12,
            }))
            requests = [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"clientInfo": {"name": "test"}}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "list_domains", "arguments": {}}},
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {
                        "name": "build_prompt",
                        "arguments": {
                            "domain_id": "boss_hd_static",
                            "asset_name": "Brinewarden",
                            "mode": "trellis2_apose",
                            "rev_era": "rev239_osrs",
                            "creativity": 10,
                        },
                    },
                },
                {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "forge_doctor", "arguments": {}}},
                {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "list_profiles", "arguments": {}}},
                {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "get_agent_bootstrap", "arguments": {"domain_id": "weapon_hd", "compact": False}}},
                {
                    "jsonrpc": "2.0",
                    "id": 8,
                    "method": "tools/call",
                    "params": {
                        "name": "render_osrs_model",
                        "arguments": {
                            "model_bin": str(cube_p),
                            "out_dir": str(td_p / "rnd"),
                            "size": 120,
                            "also_icon_36x32": False,
                            "fixed_extent_u": 120.0,
                            "show_tile_grid": True,
                        },
                    },
                },
                {
                    "jsonrpc": "2.0",
                    "id": 9,
                    "method": "tools/call",
                    "params": {
                        "name": "run_gates",
                        "arguments": {
                            "model_bins": [str(cube_p)],
                            "extra_receipts": {"custom_check": {"ok": True}},
                        },
                    },
                },
            ]
            stdin_payload = "\n".join(json.dumps(r) for r in requests) + "\n"
            proc = subprocess.run(
                ["cmd.exe", "/c", str(run_cmd)],
                input=stdin_payload,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            lines = [json.loads(line) for line in proc.stdout.strip().splitlines() if line.strip()]
            self.assertEqual(len(lines), 9)
            self.assertEqual(lines[0]["result"]["serverInfo"]["name"], "osrs-asset-forge")
            self.assertEqual(lines[0]["result"]["serverInfo"]["version"], "9.3.22-dev")
            tool_names = {t["name"] for t in lines[1]["result"]["tools"]}
            self.assertEqual(len(tool_names), EXPECTED_MCP_TOOL_COUNT)
            self.assertTrue({"compile_native_motion", "render_native_motion", "review_motion_beats",
                             "compile_native_interface",
                             "plan_native_interface", "preview_native_interface", "inspect_interface_ink",
                             "inspect_interface_playback",
                             "revise_native_interface"} <= tool_names)
            listed_domains = json.loads(lines[2]["result"]["content"][0]["text"])
            self.assertEqual(len(listed_domains), 10)
            prompt_res = json.loads(lines[3]["result"]["content"][0]["text"])
            self.assertTrue(prompt_res["lint"]["ok"])
            doc_res = json.loads(lines[4]["result"]["content"][0]["text"])
            self.assertTrue(doc_res["ok"])
            self.assertEqual(doc_res["forge"]["embedded_playbooks"], 10)
            prof_res = json.loads(lines[5]["result"]["content"][0]["text"])
            self.assertIn("rev_eras", prof_res)
            boot_res = json.loads(lines[6]["result"]["content"][0]["text"])
            self.assertTrue(boot_res["doctor_summary"]["domain_lock_ok"])
            self.assertIn("selected_domain_guide", boot_res)
            self.assertGreater(len(boot_res["selected_domain_guide"]["portable_playbook"]), 200)
            self.assertFalse(lines[7]["result"].get("isError", False), lines[7])
            rnd_res = json.loads(lines[7]["result"]["content"][0]["text"])
            self.assertTrue(rnd_res["ok"])
            self.assertFalse(lines[8]["result"].get("isError", False), lines[8])
            gate_res = json.loads(lines[8]["result"]["content"][0]["text"])
            self.assertTrue(gate_res["all_gates_pass"], gate_res)

    def test_v2_doctor_bootstrap_profiles_and_all_10_embedded_playbooks(self):
        doc = forge_doctor()
        self.assertTrue(doc["ok"])
        self.assertEqual(doc["forge"]["domain_count"], 10)
        self.assertEqual(doc["forge"]["embedded_playbooks"], 10)

        profs = list_profiles()
        self.assertEqual(set(profs["rev_eras"].keys()), {"2007_classic", "rev239_osrs", "r561_hd", "r601_hd", "r614_hd"})
        for era in profs["rev_eras"]:
            for c in (1, 5, 8, 10):
                r = resolve_profile("boss_hd_static", rev_era=era, creativity=c)
                self.assertEqual(r["rev_era"], era)
                self.assertEqual(r["creativity"]["level"], c)
                self.assertGreater(r["computed_budgets"]["target_tris_per_part"], 0)

        for d in list_domains():
            did = d["domain_id"]
            guide = read_guide(did)
            self.assertIn("portable_playbook", guide)
            self.assertGreater(len(guide["portable_playbook"]), 200, f"Playbook too short for {did}")
            boot = get_agent_bootstrap(domain_id=did)
            self.assertTrue(boot["doctor_summary"]["domain_lock_ok"])
            self.assertEqual(boot["selected_domain_guide"]["domain_id"], did)

    def test_v2_pure_python_codec_renderer_auditor_and_tsps_packager(self):
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            b1 = _make_synthetic_osrs_cube_bin(td_p / "cube_a.bin", color_hsl=22440, scale=80)
            b2 = _make_synthetic_osrs_cube_bin(td_p / "cube_b.bin", color_hsl=6520, scale=110)

            rt = verify_roundtrip([b1, b2])
            self.assertTrue(rt["ok"], rt)
            budget = measure_tsps_budget([b1, b2])
            self.assertTrue(budget["ok"], budget)
            self.assertGreater(budget["total_packet_bytes"], 0)

            rnd = render_model_views(b1, td_p / "renders", size=180, also_icon_36x32=True)
            self.assertTrue(rnd["ok"])
            for k in ("osrs_front34", "osrs_rear34", "osrs_side", "osrs_gameplay_1x", "osrs_sheet_2x2", "osrs_icon_36x32"):
                self.assertTrue(Path(rnd["outputs"][k]).is_file(), f"Missing rendered output {k}")

            aud = audit_mesh_portable(b1, domain_id="object_furniture", render_check=True)
            self.assertTrue(aud["ok"], aud)
            self.assertGreater(aud["metrics"]["tsps_bytes"], 0)

            div = check_batch_diversity_portable({"cube_a": b1, "cube_b": b2})
            self.assertIn("pairs", div)

            pack = package_for_tsps(
                "object_furniture",
                "Test Cube Pedestal",
                td_p / "tsps-pack",
                model_bins=[b1],
                icon_png=rnd["outputs"]["osrs_icon_36x32"],
                rev_era="2007_classic",
                creativity=6,
            )
            self.assertTrue(pack["ok"], pack)
            self.assertTrue(Path(pack["manifest_path"]).is_file())
            self.assertTrue(Path(pack["tsps_def_path"]).is_file())
            self.assertTrue(Path(pack["sha256sums_path"]).is_file())

    def test_v2_interior_white_hole_cutout_and_auto_orient_diagonal_icon(self):
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            # Draw a golden ring with a pure-white enclosed interior hole on pure-white background
            ring = Image.new("RGB", (200, 200), (255, 255, 255))
            dr = ImageDraw.Draw(ring)
            dr.ellipse([30, 30, 170, 170], fill=(195, 145, 55))
            dr.ellipse([70, 70, 130, 130], fill=(255, 255, 255))  # enclosed interior white hole!
            ring_p = td_p / "ring.png"
            ring.save(ring_p)

            cut_p = td_p / "ring_cut.png"
            cut = cutout_white_to_alpha(ring_p, cut_p, remove_interior_white=True)
            self.assertTrue(cut["ok"], cut)
            # Center pixel (100, 100) MUST now be transparent (alpha == 0)!
            im_cut = Image.open(cut_p).convert("RGBA")
            self.assertEqual(im_cut.getpixel((100, 100))[3], 0, "Enclosed interior white hole was NOT cleared!")

            # Draw a tall skinny vertical spear (bad upright diag span) -> auto_orient_diagonal should hit >= 0.82!
            spear = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
            ds = ImageDraw.Draw(spear)
            ds.rectangle([94, 15, 106, 185], fill=(140, 160, 185, 255))
            spear_p = td_p / "spear.png"
            spear.save(spear_p)
            ic_p = td_p / "spear_36x32.png"
            mk = make_icon_36x32(spear_p, ic_p, auto_orient_diagonal=True, margin_px=0)
            self.assertTrue(mk["ok"], mk)
            chk = check_icon_36x32(ic_p)
            self.assertTrue(chk["ok"], chk)
            self.assertGreaterEqual(chk["diagonal_span"], 0.82)
            self.assertEqual(chk["semitransparent_px"], 0)

    def test_v2_zero_context_blank_machine_portability(self):
        """Run Forge v2.0 in an isolated subprocess with OSRS_TEACHER_FABLE pointing to a non-existent folder,
        proving 100% standalone portability (doctor, bootstrap, 10 playbooks, codec, renderer, auditor, packager,
        gates, canvas, and all 33 MCP tools) with ZERO workstation context."""
        env = dict(os.environ)
        env["OSRS_TEACHER_FABLE"] = r"C:\__nonexistent_blank_pc_forge_test__"
        probe_code = r"""
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from asset_forge.doctor import forge_doctor, get_agent_bootstrap
from asset_forge.registry import list_domains, read_guide
from asset_forge.workflow import create_workflow
from asset_forge.linter import lint_workflow
from asset_forge.estimator import estimate_workflow
from asset_forge.osrs_codec import encode_model
from asset_forge.osrs_renderer import render_model_views
from asset_forge.mesh_audit import audit_mesh_portable
from asset_forge.gates import run_all_applicable_gates
from asset_forge.tsps_packager import package_for_tsps
from asset_forge.gallery import render_canvas_html

doc = forge_doctor()
assert doc["ok"] and doc["mode"] == "standalone_portable", doc
assert doc["forge"]["embedded_playbooks"] == 10, doc

for d in list_domains():
    g = read_guide(d["domain_id"])
    assert len(g["portable_playbook"]) > 200

boot = get_agent_bootstrap("weapon_hd")
assert boot["doctor_summary"]["domain_lock_ok"] and boot["doctor_summary"]["mode"] == "standalone_portable"
assert len(boot["selected_domain_guide"]["portable_playbook"]) > 200

with tempfile.TemporaryDirectory() as td:
    td_p = Path(td)
    wf = create_workflow("weapon_hd", "ZeroContext Blade", workspace_dir=td_p / "wf", theme_world="iron_frost", rev_era="2007_classic", creativity=7)
    assert lint_workflow(wf)["ok"]
    verts = [(-60,0,-60),(60,0,-60),(60,0,60),(-60,0,60),(-60,-120,-60),(60,-120,-60),(60,-120,60),(-60,-120,60)]
    faces = [(0,1,2),(0,2,3),(4,6,5),(4,7,6),(0,4,5),(0,5,1),(1,5,6),(1,6,2),(2,6,7),(2,7,3),(3,7,4),(3,4,0)]
    b = td_p / "wf" / "blade.bin"
    b.write_bytes(encode_model({"vertices": verts, "faces": faces, "colors": [22440]*12, "priorities": [10]*12, "render_types": [0]*12, "alphas": [0]*12}))
    est = estimate_workflow(wf, existing_bins=[b])
    assert est["pricing"]["policy_ok"] and est["tsps_measured_bins"]["engine"] == "standalone_portable", est
    rnd = render_model_views(b, td_p / "wf" / "renders", size=160, also_icon_36x32=True)
    assert rnd["ok"]
    aud = audit_mesh_portable(b, domain_id="weapon_hd", render_check=True)
    assert aud["ok"], aud
    gates = run_all_applicable_gates(model_bins=[b], icon_png=rnd["outputs"]["osrs_icon_36x32"])
    assert gates["all_gates_pass"], gates
    pack = package_for_tsps("weapon_hd", "ZeroContext Blade", td_p / "wf" / "tsps-pack", model_bins=[b], icon_png=rnd["outputs"]["osrs_icon_36x32"])
    assert pack["ok"], pack
    canv = render_canvas_html(td_p / "wf")
    assert Path(canv["canvas_html"]).is_file()
print("ZERO_CONTEXT_STANDALONE_OK")
"""
        proc = subprocess.run(
            [sys.executable, "-B", "-c", probe_code],
            cwd=str(FORGE_ROOT),
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
        self.assertIn("ZERO_CONTEXT_STANDALONE_OK", proc.stdout)

        # Also test MCP server stdio in the exact same zero-context blank-PC environment!
        run_cmd = FORGE_ROOT / "mcp" / "run.cmd"
        mcp_in = "\n".join([
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "forge_doctor", "arguments": {}}}),
        ]) + "\n"
        proc_mcp = subprocess.run(
            ["cmd.exe", "/c", str(run_cmd)],
            input=mcp_in,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(proc_mcp.returncode, 0, proc_mcp.stderr)
        out_lines = [json.loads(ln) for ln in proc_mcp.stdout.strip().splitlines() if ln.strip()]
        self.assertEqual(len(out_lines[0]["result"]["tools"]), EXPECTED_MCP_TOOL_COUNT)
        mcp_doc = json.loads(out_lines[1]["result"]["content"][0]["text"])
        self.assertEqual(mcp_doc["mode"], "standalone_portable")
        self.assertTrue(mcp_doc["ok"])

    def test_v21_armour_tweak_and_objective_grading_gallery(self):
        from asset_forge.domain_builders import tweak_armour_mf

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            dm = _make_synthetic_osrs_cube_bin(td_p / "male_donor.bin", color_hsl=18450, scale=60)
            df = _make_synthetic_osrs_cube_bin(td_p / "female_donor.bin", color_hsl=18450, scale=54)
            res = tweak_armour_mf(dm, df, td_p / "tweaked", creativity=8, rev_era="rev239_osrs", asset_name="Test Plate")
            self.assertTrue(res["ok"], res)
            self.assertTrue(Path(res["comparison_board"]).is_file())
            self.assertNotEqual(dm.read_bytes(), Path(res["male_bin"]).read_bytes())

            wf = create_workflow("armour_tweak", "Test Plate", workspace_dir=td_p / "wf", theme_world="test_armour", creativity=8)
            update_workflow(
                wf,
                node_updates={wf["nodes"][0]["id"]: {"status": "completed", "artifacts": [res["comparison_board"]]}},
                expected_revision=wf["revision"],
            )
            canv = render_canvas_html(td_p / "wf")
            self.assertTrue(canv["ok"], canv)
            self.assertEqual(len(canv["missing_images"]), 0)
            html_txt = Path(canv["canvas_html"]).read_text(encoding="utf-8")
            self.assertIn("Objective Owner Grading Card", html_txt)
            self.assertIn("_media/", html_txt)
            self.assertNotIn("file:///", html_txt)

            idx = render_gallery_index(td_p, enforce_visual_judge=False)
            self.assertTrue(idx["ok"], idx)
            self.assertEqual(idx["missing_thumbnails"], 0)
            idx_txt = Path(idx["index_html"]).read_text(encoding="utf-8")
            self.assertIn("Copy Owner Grades JSON", idx_txt)
            self.assertIn("10-Domain Coverage Matrix", idx_txt)
            self.assertIn("Objective Human Grading Key", idx_txt)
            self.assertIn('data-axis="concept_realization"', idx_txt)
            self.assertNotIn("file:///", idx_txt)

            # Verify audit_mesh_portable(render_check=False) does not crash with KeyError
            aud_fast = audit_mesh_portable(Path(res["male_bin"]), domain_id="armour_tweak", render_check=False)
            self.assertTrue(aud_fast["ok"], aud_fast)
            self.assertEqual(aud_fast["metrics"]["rear_dark_lt14_pct"], 0.0)

            # Verify package_for_tsps propagates mesh audit failure into ok=False
            dark_bin = _make_synthetic_osrs_cube_bin(td_p / "pitch_black.bin", color_hsl=0, scale=80)
            bad_pack = package_for_tsps("object_furniture", "Pitch Black Test", td_p / "bad_pack", model_bins=[dark_bin], rev_era="2007_classic")
            self.assertFalse(bad_pack["ok"], "package_for_tsps must fail ok=False when a model fails rear34 anti-crush audit")
            self.assertFalse(bad_pack["all_audits_ok"])

    def test_v3_concept_realization_calibration_heldout_and_degradation(self):
        from PIL import ImageFilter
        from asset_forge.concept_fidelity import score_concept_realization

        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            # Original-art geometric weapon fixtures (within-domain: spear vs warhammer vs axe vs staff)
            def _draw_weapon(path: Path, kind: str, fg: tuple[int, int, int], acc: tuple[int, int, int]):
                im = Image.new("RGB", (256, 256), (32, 30, 27))
                dr = ImageDraw.Draw(im)
                if kind == "spear":
                    dr.polygon([(124, 240), (132, 240), (132, 70), (124, 70)], fill=fg)
                    dr.polygon([(128, 12), (146, 78), (110, 78)], fill=acc)
                elif kind == "hammer":
                    dr.rectangle([120, 95, 136, 240], fill=fg)
                    dr.rectangle([42, 34, 214, 96], fill=acc)
                elif kind == "ring_shield":
                    dr.ellipse([36, 36, 220, 220], fill=fg)
                    dr.ellipse([78, 78, 178, 178], fill=acc)
                else:  # wide_bow
                    dr.arc([40, 20, 216, 236], start=270, end=90, fill=fg, width=18)
                    dr.line([(128, 22), (128, 234)], fill=acc, width=5)
                im.save(path)
                return path

            # Calibration set (matched vs within-domain mismatch)
            c_spear = _draw_weapon(p / "c_spear.png", "spear", (95, 78, 56), (48, 205, 192))
            r_spear = _draw_weapon(p / "r_spear.png", "spear", (92, 76, 54), (44, 198, 186))
            r_ham = _draw_weapon(p / "r_ham.png", "hammer", (70, 68, 72), (225, 92, 42))
            sc_match = score_concept_realization(c_spear, r_spear, out_strip_png=p / "strip.png")
            sc_mis = score_concept_realization(c_spear, r_ham)
            self.assertTrue(sc_match["ok"] and Path(p / "strip.png").is_file())
            self.assertGreaterEqual(sc_match["realization_score_pct"] - sc_mis["realization_score_pct"], 20.0)

            # Held-out validation set (completely different original-art pair!)
            c_sh = _draw_weapon(p / "c_shield.png", "ring_shield", (66, 84, 118), (230, 195, 72))
            r_sh = _draw_weapon(p / "r_shield.png", "ring_shield", (64, 80, 114), (224, 188, 68))
            r_bow = _draw_weapon(p / "r_bow.png", "wide_bow", (110, 64, 48), (210, 210, 220))
            ho_match = score_concept_realization(c_sh, r_sh)
            ho_mis = score_concept_realization(c_sh, r_bow)
            self.assertGreaterEqual(ho_match["realization_score_pct"] - ho_mis["realization_score_pct"], 20.0)

            # Monotonic degradation (clean > blurred > recolored)
            im_blur = Image.open(r_spear).filter(ImageFilter.GaussianBlur(radius=6))
            p_blur = p / "r_spear_blur.png"
            im_blur.save(p_blur)
            p_recol = _draw_weapon(p / "r_spear_recol.png", "spear", (220, 40, 180), (240, 230, 30))
            s_clean = sc_match["realization_score_pct"]
            s_blur = score_concept_realization(c_spear, p_blur)["realization_score_pct"]
            s_recol = score_concept_realization(c_spear, p_recol)["realization_score_pct"]
            self.assertGreater(s_clean, s_blur)
            self.assertGreater(s_clean, s_recol)

            # Inapplicable (8B HUD) & missing concept PNG fault
            hud_res = score_concept_realization(None, None, inapplicable_reason="8B deterministic HUD widget")
            self.assertTrue(hud_res["ok"])
            self.assertFalse(hud_res["applicable"])
            self.assertIsNone(hud_res["realization_score_pct"])
            miss_res = score_concept_realization(p / "does_not_exist.png", r_spear)
            self.assertFalse(miss_res["ok"])

    def test_v3_trusted_concept_ledger_and_zero_reuse_provenance_negative_cases(self):
        from asset_forge.provenance import (
            freeze_prebuild_corpus_manifest,
            record_concept_receipt,
            scan_cad_script_for_template_reuse,
            verify_concept_receipt_for_upload,
            verify_sanitized_provenance,
        )
        from asset_forge.trellis_bridge import generate_trellis2_glb

        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            key_p = p / "recorder.key"
            ledger_p = p / "concept-ledger.jsonl"

            # Create distinct original concept & a local reference image
            ref_img = p / "local_ref.png"
            Image.new("RGB", (64, 64), (180, 40, 40)).save(ref_img)
            con_img = p / "fresh_concept.png"
            im_c = Image.new("RGB", (64, 64), (40, 160, 190))
            ImageDraw.Draw(im_c).rectangle([12, 12, 52, 52], fill=(220, 180, 60))
            im_c.save(con_img)

            # 1. Reference supplied as output MUST be refused!
            ref_as_out = record_concept_receipt(
                ledger_p, build_id="4A", role="hero", provider="codex_astra_imagegen",
                invocation_id="run-1", prompt_text="test", prompt_engine_version="3.0.0",
                output_image=ref_img, attached_ref_paths=[ref_img], key_path=key_p,
            )
            self.assertFalse(ref_as_out["ok"])

            # 2. Valid signed entry passes verification
            rec = record_concept_receipt(
                ledger_p, build_id="4A", role="hero", provider="codex_astra_imagegen",
                invocation_id="run-2", prompt_text="test", prompt_engine_version="3.0.0",
                output_image=con_img, attached_ref_paths=[ref_img], key_path=key_p,
            )
            self.assertTrue(rec["ok"], rec)
            self.assertTrue(verify_concept_receipt_for_upload(con_img, ledger_p, key_path=key_p)["ok"])

            # 3. Substituted image bytes MUST fail upload verification & TRELLIS upload gate!
            sub_img = p / "substituted.png"
            Image.new("RGB", (64, 64), (20, 20, 20)).save(sub_img)
            self.assertFalse(verify_concept_receipt_for_upload(sub_img, ledger_p, key_path=key_p)["ok"])
            t_ref = generate_trellis2_glb(sub_img, p / "out.glb", ledger_path=ledger_p, key_path=key_p)
            self.assertFalse(t_ref["ok"])
            self.assertEqual(t_ref["status"], "receipt_rejected")

            # 4. Fabricated / tampered ledger signature MUST fail!
            bad_ledger = p / "tampered.jsonl"
            entry = dict(rec["entry"])
            entry["hmac"] = "0" * 64
            bad_ledger.write_text(json.dumps(entry) + "\n", encoding="utf-8")
            self.assertFalse(verify_concept_receipt_for_upload(con_img, bad_ledger, key_path=key_p)["ok"])

            # 5. Copied v2.1 template body WITH imports stripped MUST be caught by AST fingerprint scan!
            tpl_src = (Path(__file__).resolve().parent.parent / "blender_templates" / "build_cad_asset.py").read_text(encoding="utf-8")
            # Extract build_object_furniture body and rename it without any import of build_cad_asset
            import ast as _ast
            tree = _ast.parse(tpl_src)
            lec_node = next(n for n in tree.body if isinstance(n, _ast.FunctionDef) and n.name == "build_object_furniture")
            lines_t = tpl_src.splitlines()[lec_node.lineno - 1 : lec_node.end_lineno]
            lines_t[0] = lines_t[0].replace("build_object_furniture", "_totally_new_prop")
            sneaky = p / "sneaky_cad.py"
            sneaky.write_text("\n".join(lines_t) + "\n", encoding="utf-8")
            scan = scan_cad_script_for_template_reuse(sneaky)
            self.assertFalse(scan["ok"], "AST fingerprint scan must catch copied v2.1 template body even with imports stripped!")

            # 6. Pre-build corpus manifest + missing required root -> corpus_coverage_complete=False blocks ok=True!
            man_bad = freeze_prebuild_corpus_manifest(
                p / "man_bad.json",
                extra_roots=[p / "nonexistent_req"],
                include_worktrees=False,
                include_git_history=False,
            )
            self.assertFalse(man_bad["corpus_coverage_complete"])
            roster_p = p / "roster.json"
            roster_p.write_text(json.dumps({"builds": []}), encoding="utf-8")
            v_bad = verify_sanitized_provenance(p / "suite", corpus_manifest_path=p / "man_bad.json", roster_path=roster_p)
            self.assertFalse(v_bad["ok"])
            self.assertFalse(v_bad["corpus_coverage_complete"])

    def test_v3_strict_isolation_blank_pc_and_60000_60001_boundary(self):
        from asset_forge.osrs_codec import SAFE_PACKET
        from asset_forge.profiles import resolve_profile
        from asset_forge.ui_native import build_deterministic_hud_widget, render_native_item_icon
        from asset_forge.verdict_bridge import compute_evidence_manifest_hash, import_owner_grades, lock_predictions, make_grade_key
        from asset_forge.prompts import VERBATIM_V2_STYLE_STRICT, VERBATIM_V3_NPC_PROPORTIONS

        # Verbatim prompt anchor regression check
        self.assertIn("600-1400 triangles", VERBATIM_V2_STYLE_STRICT)
        self.assertIn("6 to 7 heads tall", VERBATIM_V3_NPC_PROPORTIONS)

        # Rectangular 3x1 footprint preset check
        p31 = resolve_profile("object_furniture", scale_tiles="3x1")
        self.assertEqual(p31["scale"]["tiles"], [3, 1])

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            # Native 3D item icon & deterministic HUD widget (WCAG >= 4.5, 0 overflow)
            b1 = _make_synthetic_osrs_cube_bin(td_p / "item.bin", color_hsl=22440, scale=70)
            ic = render_native_item_icon(b1, td_p / "icon_36x32.png", also_zoom_8x=td_p / "icon_8x.png")
            self.assertTrue(ic["ok"], ic)
            hud = build_deterministic_hud_widget(td_p / "hud", icon_paths=[td_p / "icon_36x32.png"])
            self.assertTrue(hud["ok"], hud)
            self.assertGreaterEqual(hud["min_text_contrast_ratio"], 4.5)

            # Distinct ground_bin -> inventoryModel in tsps_packager
            b_m = _make_synthetic_osrs_cube_bin(td_p / "m.bin", color_hsl=22440, scale=70)
            b_f = _make_synthetic_osrs_cube_bin(td_p / "f.bin", color_hsl=22440, scale=65)
            b_g = _make_synthetic_osrs_cube_bin(td_p / "g.bin", color_hsl=22440, scale=55)
            pk = package_for_tsps("weapon_hd", "Test Glaive", td_p / "pk", model_bins=[b_m, b_f, b_g], base_model_id=1005000)
            tdef = json.loads(Path(pk["tsps_def_path"]).read_text(encoding="utf-8"))
            self.assertEqual(tdef["maleModel0"], 1005000)
            self.assertEqual(tdef["femaleModel0"], 1005001)
            self.assertEqual(tdef["inventoryModel"], 1005002)

            # Real 60,000 B (SAFE) vs >60,000 B (OVER/TIGHT) boundary check through measure_tsps_budget!
            import random
            from asset_forge.osrs_codec import encode_model, measure_tsps_budget

            def _pkt_for_faces(n_faces: int) -> dict:
                rng = random.Random(1337)
                verts = [(rng.randint(-500, 500), rng.randint(-500, 0), rng.randint(-500, 500)) for _ in range(n_faces + 3)]
                faces = [(i, (i + 1) % len(verts), (i + 2) % len(verts)) for i in range(n_faces)]
                cols = [rng.randint(1000, 60000) for _ in range(n_faces)]
                p_tmp = td_p / f"boundary_{n_faces}.bin"
                p_tmp.write_bytes(encode_model({"vertices": verts, "faces": faces, "colors": cols, "priorities": [0] * n_faces, "render_types": [0] * n_faces, "alphas": [0] * n_faces}))
                return measure_tsps_budget([p_tmp], model_id=1009999)

            lo, hi = 5000, 11000
            while lo < hi:
                mid = (lo + hi + 1) // 2
                if _pkt_for_faces(mid)["total_packet_bytes"] <= SAFE_PACKET:
                    lo = mid
                else:
                    hi = mid - 1
            b_safe = _pkt_for_faces(lo)
            b_over = _pkt_for_faces(lo + 40)
            self.assertTrue(b_safe["ok"], b_safe)
            self.assertEqual(b_safe["models"][0]["verdict"], "SAFE")
            self.assertLessEqual(b_safe["total_packet_bytes"], SAFE_PACKET)
            self.assertFalse(b_over["ok"], b_over)
            self.assertGreater(b_over["total_packet_bytes"], SAFE_PACKET)

            # Strict missing-gate enforcement in run_all_applicable_gates
            g_inc = run_all_applicable_gates(domain_id="boss_hd_static", model_bins=[b1], strict_domain_contract=True)
            self.assertFalse(g_inc["all_gates_pass"])
            self.assertGreater(len(g_inc["missing_required_gates"]), 0)

            # Verdict bridge: locked predictions -> import owner grades -> Agreement Rate + Spearman + Weak revision entry
            ev = compute_evidence_manifest_hash([b1, td_p / "icon_36x32.png"])
            gk1 = make_grade_key("asset-1", 1, ev["evidence_manifest_sha256"])
            gk2 = make_grade_key("asset-2", 1, ev["evidence_manifest_sha256"])
            gk3 = make_grade_key("asset-3", 1, ev["evidence_manifest_sha256"])
            lp = lock_predictions(
                td_p / "preds.json",
                [
                    {"grade_key": gk1, "predicted_verdict": "Strong", "realization_score_pct": 88.0, "realization_applicable": True},
                    {"grade_key": gk2, "predicted_verdict": "Acceptable", "realization_score_pct": 72.0, "realization_applicable": True},
                    {"grade_key": gk3, "predicted_verdict": "Weak", "realization_score_pct": 41.0, "realization_applicable": True},
                ],
            )
            og = td_p / "owner.json"
            og.write_text(
                json.dumps(
                    {
                        "assets": {
                            gk1: {"asset_id": "asset-1", "domain_id": "weapon_hd", "concept_realization": 5, "verdict": "Strong", "owner_reason": "Sharp blade."},
                            gk2: {"asset_id": "asset-2", "domain_id": "weapon_hd", "concept_realization": 3, "verdict": "Acceptable", "owner_reason": "Fine."},
                            gk3: {"asset_id": "asset-3", "domain_id": "boss_hd_static", "concept_realization": 1, "verdict": "Weak", "owner_reason": "Needs crisper helm."},
                        },
                        "pre_mcp_comparisons": {"boss_hd_static": {"choice": "Worse", "reason": "Helm too soft"}},
                    }
                ),
                encoding="utf-8",
            )
            imp = import_owner_grades(og, td_p / "verdict_out.json", locked_predictions_json=lp["predictions_path"])
            self.assertTrue(imp["ok"])
            self.assertEqual(imp["agreement_rate_pct"], 100.0)
            self.assertEqual(imp["realization_spearman_rho"], 1.0)
            self.assertEqual(imp["authorized_revisions_count"], 2)  # Weak asset-3 + Worse boss_hd_static!

        # True strict isolation blank-PC check (PATH stripped + OSRS_FORGE_STRICT_ISOLATION=1)
        env = {"SYSTEMROOT": os.environ.get("SYSTEMROOT", r"C:\Windows"), "PATH": "", "OSRS_FORGE_STRICT_ISOLATION": "1"}
        code = (
            "import json, sys; sys.path.insert(0, str(sys.argv[1])); "
            "from asset_forge.paths import get_blender_exe, get_ffmpeg_exe, get_teacher_fable_root, get_arena_view_exe; "
            "from asset_forge.tsps_live import verify_tsps_live; "
            "from asset_forge.highrev_porter import port_highrev_donor; "
            "print(json.dumps({"
            "'blender': str(get_blender_exe()) if get_blender_exe() else None, "
            "'ffmpeg': str(get_ffmpeg_exe()) if get_ffmpeg_exe() else None, "
            "'tf': str(get_teacher_fable_root()) if get_teacher_fable_root() else None, "
            "'arena': str(get_arena_view_exe()) if get_arena_view_exe() else None, "
            "'tsps_live': verify_tsps_live('x'), "
            "'highrev': port_highrev_donor(None, 'y', 'z')"
            "}))"
        )
        p_iso = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(Path(__file__).resolve().parent.parent)], env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(p_iso.returncode, 0, p_iso.stderr)
        iso_res = json.loads(p_iso.stdout.strip())
        self.assertIsNone(iso_res["blender"])
        self.assertIsNone(iso_res["ffmpeg"])
        self.assertIsNone(iso_res["tf"])
        self.assertIsNone(iso_res["arena"])
        self.assertIsNone(iso_res["tsps_live"]["ok"])
        self.assertEqual(iso_res["tsps_live"]["status"], "not_run")
        self.assertIsNone(iso_res["highrev"]["ok"])
        self.assertEqual(iso_res["highrev"]["status"], "needs_highrev_cache")

    def test_20_provenance_fg_reuse_detection_catches_recompressed_duplicates(self) -> None:
        from PIL import Image, ImageDraw
        from asset_forge.provenance import _confirm_image_reuse

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            # Object A: golden ring on dark studio backdrop
            im_a = Image.new("RGB", (256, 256), (52, 47, 40))
            da = ImageDraw.Draw(im_a)
            da.ellipse([64, 64, 192, 192], fill=(215, 168, 52), outline=(40, 190, 210), width=8)
            da.rectangle([108, 170, 148, 224], fill=(95, 105, 125))
            pa = td_p / "obj_a.png"
            im_a.save(pa)

            # Duplicate A (resized + JPEG recompressed + slightly brightened): MUST be caught!
            im_dup = im_a.crop((8, 8, 248, 248)).resize((256, 256))
            pdup = td_p / "obj_a_dup.jpg"
            im_dup.save(pdup, quality=72)
            self.assertTrue(_confirm_image_reuse(pa, pdup))

            # Distinct Object B: crimson tall axe on the EXACT same dark studio backdrop: MUST NOT collide!
            im_b = Image.new("RGB", (256, 256), (52, 47, 40))
            db = ImageDraw.Draw(im_b)
            db.rectangle([120, 32, 136, 232], fill=(110, 75, 45))
            db.polygon([(128, 40), (210, 24), (200, 118), (128, 104)], fill=(190, 42, 38))
            db.polygon([(128, 40), (46, 24), (56, 118), (128, 104)], fill=(190, 42, 38))
            pb = td_p / "obj_b.png"
            im_b.save(pb)
            self.assertFalse(_confirm_image_reuse(pa, pb))

    def test_21_tsps_live_chunk_regex_and_custom_render_gate(self):
        """Regression guard (R4-B1 / R4-NB2): tsps_live.py must emit template-literal-safe `[0-9]+`
        chunk regex (never `\\d+` which JS template literals eat as `d+`) and gates.py must reject
        any live TSPS receipt where `custom_asset_rendered` is not True."""
        tsps_src = (Path(__file__).resolve().parent.parent / "asset_forge" / "tsps_live.py").read_text(encoding="utf-8")
        self.assertIn("/chunk_([0-9]+)_([0-9]+)/", tsps_src)
        self.assertNotIn(r"/chunk_(\d+)_(\d+)/", tsps_src)
        self.assertNotIn(r"/chunk_(\\d+)_(\\d+)/", tsps_src)

        from asset_forge.gates import run_all_applicable_gates

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            fake_login = td_p / "tsps_live_receipt.json"
            fake_login.write_text(
                json.dumps({"gate": "tsps_live", "ok": True, "live_mode": "playwright_tsps_webgpu", "custom_asset_rendered": False}),
                encoding="utf-8",
            )
            g_res = run_all_applicable_gates(
                domain_id="vfx_spotanim",
                strict_domain_contract=True,
                tsps_live_receipt=fake_login,
                extra_receipts={"vfx_volume_and_alpha_check": {"gate": "vfx_volume_and_alpha_check", "ok": True}},
            )
            self.assertFalse(g_res["all_gates_pass"], "Login-screen receipt with custom_asset_rendered=False must NOT pass live TSPS gates!")

    def test_22_opus_round1_regressions(self):
        """Regression guards for Opus Gate 2.2 findings (O1-B1..O1-B4 & polish):
        1. `highrev_porter.py` enforces `dissolve_face_coverage_ge_099` and separates `donor_group_occupancy_ratio`.
        2. `tsps_live.py` separates `cdp_tsps_sprite_ui_viewer` (decoder_source=None, canvas getImageData) and uses `declared_sequence_id`.
        3. `gates.py` enforces `hard_budgets.target_tris_min`, records `contract_deviations`, and validates embedded `checks` dicts.
        4. `verdict_bridge.import_owner_grades` rejects tampered `predictions_sha256` and unknown `grade_key`s.
        5. `provenance.verify_sanitized_provenance` handles `{"donors": [...]}` allowlists without TypeError.
        """
        forge_root = Path(__file__).resolve().parent.parent
        hr_src = (forge_root / "asset_forge" / "highrev_porter.py").read_text(encoding="utf-8")
        self.assertIn("dissolve_face_coverage_ge_099", hr_src)
        self.assertIn("donor_group_occupancy_ratio", hr_src)

        tsps_src = (forge_root / "asset_forge" / "tsps_live.py").read_text(encoding="utf-8")
        self.assertIn("cdp_tsps_sprite_ui_viewer", tsps_src)
        self.assertIn("getImageData", tsps_src)
        self.assertIn("declared_sequence_id", tsps_src)
        self.assertNotIn("observed_sequence_id", tsps_src)
        self.assertNotIn("img.naturalWidth * img.naturalHeight", tsps_src)

        from asset_forge.gates import run_all_applicable_gates
        from asset_forge.highrev_porter import port_highrev_donor
        from asset_forge.osrs_codec import encode_model
        from asset_forge.verdict_bridge import import_owner_grades, lock_predictions

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            # 1. REAL FAILING dissolve test: porting a model without face_skins / type-5 dissolve MUST fail dissolve_face_coverage_ge_099!
            donor_b = td_p / "donor.bin"
            cand_b = td_p / "cand.bin"
            tetra = {
                "vertices": [(0, 0, 0), (100, 0, 0), (50, -100, 0), (50, 0, 100)],
                "faces": [(0, 1, 2), (0, 2, 3), (1, 3, 2), (0, 3, 1)],
                "colors": [1000, 1000, 1000, 1000],
                "vertex_skins": [1, 1, 2, 2],
            }
            donor_b.write_bytes(encode_model(tetra))
            cand_b.write_bytes(encode_model(tetra))
            hr_res = port_highrev_donor(donor_b, cand_b, td_p / "hr_out", source_rev="r614", asset_name="Test Dissolve Fail")
            self.assertIsNone(hr_res["dissolve_face_coverage_ratio"], "Without face_skins/dissolve seq, dissolve_face_coverage_ratio must be None, NOT 1.0!")
            self.assertFalse(hr_res["checks"]["dissolve_face_coverage_ge_099"], "dissolve_face_coverage_ge_099 MUST fail when no face-alpha dissolve exists!")
            self.assertFalse(hr_res["ok"], "port_highrev_donor must NOT report ok=True when dissolve check fails!")

            # 2. Tiny model (< 6500 tris) on boss_hd_static must trigger poly_min_contract breach
            tiny_bin = td_p / "tiny.bin"
            tiny_bin.write_bytes(
                encode_model({
                    "vertices": [(0, 0, 0), (50, 0, 0), (25, -50, 0), (25, 0, 50)],
                    "faces": [(0, 1, 2), (0, 2, 3), (1, 3, 2), (0, 3, 1)],
                    "colors": [1000, 1000, 1000, 1000],
                })
            )
            bad_extra = td_p / "bad_extra.json"
            bad_extra.write_text(json.dumps({"gate": "highrev_port_transcode", "ok": True, "checks": {"dissolve_face_coverage_ge_099": False}}), encoding="utf-8")
            gres = run_all_applicable_gates(
                domain_id="boss_hd_static",
                model_bins=[tiny_bin],
                extra_receipts={"highrev_port_transcode": bad_extra},
                strict_domain_contract=True,
                contract_deviations=[{"gate": "poly_min_contract", "contract_field": "hard_budgets.target_tris_min", "reason": "test"}],
            )
            self.assertFalse(gres["all_gates_pass"])
            self.assertFalse(gres["contract_strict_pass"])
            self.assertEqual(len(gres["contract_deviations"]), 1)
            pm = [g for g in gres["gates"] if g.get("gate") == "poly_min_contract"]
            self.assertEqual(len(pm), 1)
            self.assertEqual(pm[0]["status"], "contract_deviation_documented")
            ex = [g for g in gres["gates"] if g.get("gate") == "highrev_port_transcode"][0]
            self.assertFalse(ex["ok"], "Embedded checks failure must override self-declared ok:true!")
            self.assertTrue(ex.get("source_receipt_sha256"))

            # Tampered predictions_sha256 & unknown grade_key must fail import_owner_grades
            lp = lock_predictions(td_p / "preds.json", [{"grade_key": "1a::r1::abcdef012345", "predicted_verdict": "Strong"}])
            og_unknown = td_p / "og_unknown.json"
            og_unknown.write_text(json.dumps({"assets": {"unknown::r1::000000000000": {"verdict": "Strong", "owner_reason": "x"}}}), encoding="utf-8")
            res_unk = import_owner_grades(og_unknown, td_p / "out1.json", locked_predictions_json=lp["predictions_path"])
            self.assertFalse(res_unk["ok"])

            preds_tampered = json.loads(Path(lp["predictions_path"]).read_text(encoding="utf-8"))
            preds_tampered["predictions_sha256"] = "0" * 64
            (td_p / "preds_bad.json").write_text(json.dumps(preds_tampered), encoding="utf-8")
            og_ok = td_p / "og_ok.json"
            og_ok.write_text(json.dumps({"assets": {"1a::r1::abcdef012345": {"verdict": "Strong", "owner_reason": "ok"}}}), encoding="utf-8")
            res_tamp = import_owner_grades(og_ok, td_p / "out2.json", locked_predictions_json=td_p / "preds_bad.json")
            self.assertFalse(res_tamp["ok"])

    def test_23_astra_round1_regressions(self):
        """Regression tests for all 7 Gate 2.3 (Astra Round 1) blockers."""
        import numpy as np
        from asset_forge.a22_rig_builder import count_signed_inverted_faces
        from asset_forge.gallery import render_gallery_index
        from asset_forge.gates import (
            check_media_decode_integrity,
            check_ui_contrast_and_overflow,
            check_weapon_body_clearance,
            run_all_applicable_gates,
        )
        from asset_forge.osrs_codec import encode_model
        from asset_forge.tsps_live import _verify_pack_sha256sums
        from asset_forge.ui_native import build_deterministic_hud_widget
        from asset_forge.verdict_bridge import import_owner_grades, lock_predictions

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)

            # A1.1: Signed normal flip MUST be caught even when triangle area is 100% preserved!
            V_rest = np.array([[0.0, 0.0, 0.0], [100.0, 0.0, 0.0], [0.0, -100.0, 0.0]], dtype=np.float64)
            # Flip X->-X? Wait: swap vertices 1 and 2 via mirror across y=-x so area is identical but normal reverses!
            V_flip = np.array([[0.0, 0.0, 0.0], [0.0, -100.0, 0.0], [100.0, 0.0, 0.0]], dtype=np.float64)
            F_one = np.array([[0, 1, 2]], dtype=np.int32)
            pb = np.array([0, 0, 0], dtype=np.int32)
            R_id = np.eye(3, dtype=np.float64)[None, :, :]
            bad_n, col_n, flp_n = count_signed_inverted_faces(V_rest, V_flip, F_one, pb, R_id)
            self.assertEqual(col_n, 0, "Area is preserved, so unsigned collapse count is 0")
            self.assertEqual(flp_n, 1, "Signed normal flip MUST be detected!")
            self.assertEqual(bad_n, 1)
            # Pure rigid 90-deg rotation with matching R_glob must pass with 0 flips
            R90 = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)
            V_rot = (R90 @ V_rest.T).T
            bad_r, _, _ = count_signed_inverted_faces(V_rest, V_rot, F_one, pb, R90[None, :, :])
            self.assertEqual(bad_r, 0)

            # A1.2: Media decode integrity MUST reject 6000 zero bytes + empty PNG!
            fake_mp4 = td_p / "fake.mp4"
            fake_mp4.write_bytes(b"\x00" * 6000)
            empty_png = td_p / "fake_decoded_board.png"
            empty_png.write_bytes(b"")
            mres = check_media_decode_integrity(fake_mp4, empty_png)
            self.assertFalse(mres["ok"], f"Dummy MP4/empty PNG must fail media_decode_integrity: {mres}")

            # A1.3: Real 3D weapon-body clearance MUST catch a weapon triangle stabbing torso outside grip!
            body_verts = [(-100, -100, -20), (100, -100, -20), (0, -300, -20), (0, -200, 40)]
            body_faces = [(0, 1, 2), (0, 1, 3), (1, 2, 3), (2, 0, 3)]
            wep_hit_verts = [(0, -200, -80), (0, -200, 80), (20, -220, 0)]  # stabs right through torso at x=0!
            wep_hit_faces = [(4, 5, 6)]
            wep_clear_verts = [(-180, -200, -20), (-180, -250, -20), (-160, -225, 0)]  # clear outside body
            body_b = td_p / "body.bin"
            armed_hit_b = td_p / "armed_hit.bin"
            armed_clear_b = td_p / "armed_clear.bin"
            body_b.write_bytes(encode_model({"vertices": body_verts, "faces": body_faces, "colors": [1000] * 4}))
            armed_hit_b.write_bytes(encode_model({"vertices": body_verts + wep_hit_verts, "faces": body_faces + wep_hit_faces, "colors": [1000] * 5}))
            armed_clear_b.write_bytes(encode_model({"vertices": body_verts + wep_clear_verts, "faces": body_faces + wep_hit_faces, "colors": [1000] * 5}))
            c_hit = check_weapon_body_clearance(body_b, armed_hit_b)
            self.assertFalse(c_hit["ok"], c_hit)
            self.assertGreater(c_hit["clip_outside_grip_torso"], 0)
            c_clr = check_weapon_body_clearance(body_b, armed_clear_b)
            self.assertTrue(c_clr["ok"], c_clr)
            self.assertEqual(c_clr["clip_outside_grip_torso"], 0)

            # A1.4: Real HUD contrast & overflow verification against on-disk widget-layout-spec.json + PNG
            hud_dir = td_p / "hud_test"
            hud = build_deterministic_hud_widget(hud_dir)
            self.assertTrue(hud["ok"])
            u_ok = check_ui_contrast_and_overflow(hud_dir / "widget-layout-spec.json")
            self.assertTrue(u_ok["ok"], u_ok)
            bad_spec = json.loads((hud_dir / "widget-layout-spec.json").read_text(encoding="utf-8"))
            bad_spec["overflow_errors"] = ["overflowed 12px"]
            bad_spec_p = hud_dir / "bad-spec.json"
            bad_spec_p.write_text(json.dumps(bad_spec), encoding="utf-8")
            u_bad = check_ui_contrast_and_overflow(bad_spec_p)
            self.assertFalse(u_bad["ok"], u_bad)

            # A2: boss_animation_a22 strict contract MUST require animated_vs_idle_screencast_verified=True!
            a22_res = run_all_applicable_gates(
                domain_id="boss_animation_a22",
                model_bins=[body_b],
                tsps_live_receipt={"gate": "tsps_live", "ok": True, "live_mode": "cdp_tsps_client_decoder_viewer", "custom_asset_rendered": True},
                strict_domain_contract=True,
            )
            self.assertFalse(a22_res["all_gates_pass"])
            self.assertFalse(a22_res["contract_strict_pass"])
            sc_g = [g for g in a22_res["gates"] if g.get("gate") == "tsps_vs_idle_screencast_proof"]
            self.assertEqual(len(sc_g), 1)
            self.assertFalse(sc_g[0]["ok"])

            # A4: import_owner_grades MUST reject nonexistent lock, empty lock, and conflicting asset_id BEFORE writing output!
            og_p = td_p / "og.json"
            og_p.write_text(json.dumps({"assets": {"01a::r1::aaaaaaaaaaaa": {"asset_id": "05a-evil", "verdict": "Reject", "owner_reason": "test"}}}), encoding="utf-8")
            out_miss = td_p / "out_miss.json"
            r_miss = import_owner_grades(og_p, out_miss, locked_predictions_json=td_p / "does_not_exist.json")
            self.assertFalse(r_miss["ok"], "Nonexistent supplied lock must be rejected!")
            self.assertFalse(out_miss.exists())

            empty_lp = lock_predictions(td_p / "empty_preds.json", [])
            out_emp = td_p / "out_emp.json"
            r_emp = import_owner_grades(og_p, out_emp, locked_predictions_json=empty_lp["predictions_path"])
            self.assertFalse(r_emp["ok"], "Empty supplied lock must be rejected!")
            self.assertFalse(out_emp.exists())

            real_lp = lock_predictions(td_p / "real_preds.json", [{"build_id": "01a-astral-orrery", "asset_id": "01a-astral-orrery", "grade_key": "01a::r1::aaaaaaaaaaaa", "predicted_verdict": "Strong"}])
            out_conf = td_p / "out_conf.json"
            r_conf = import_owner_grades(og_p, out_conf, locked_predictions_json=real_lp["predictions_path"])
            self.assertFalse(r_conf["ok"], "Conflicting asset_id must be rejected!")
            self.assertFalse(out_conf.exists())

            og_match = td_p / "og_match.json"
            og_match.write_text(json.dumps({"assets": {"01a::r1::aaaaaaaaaaaa": {"verdict": "Reject", "owner_reason": "bad shape"}}}), encoding="utf-8")
            out_good = td_p / "out_good.json"
            r_good = import_owner_grades(og_match, out_good, locked_predictions_json=real_lp["predictions_path"])
            self.assertTrue(r_good["ok"], r_good)
            vdata = json.loads(out_good.read_text(encoding="utf-8"))
            self.assertEqual(vdata["authorized_revisions"][0]["asset_id"], "01a-astral-orrery")

            # A6: Hub HTML must lock first blind pick and toggle .diag-panel hidden bidirectionally on clear!
            hub_dir = td_p / "hub_root"
            hub_dir.mkdir()
            hub_html = hub_dir / "index.html"
            render_gallery_index(hub_dir, hub_html)
            htxt = hub_html.read_text(encoding="utf-8")
            self.assertIn("if(g.blind_pick) return;", htxt)
            self.assertIn("b.disabled=locked;", htxt)
            self.assertIn("dp.classList.toggle('hidden',!(curp || (g&&g.revealed)));", htxt)

            # A7: _verify_pack_sha256sums MUST reject unlisted files and duplicate entries!
            pk_dir = td_p / "pack_a7"
            pk_dir.mkdir()
            f_ok = pk_dir / "tsps-manifest.json"
            f_ok.write_text("{}", encoding="utf-8")
            from asset_forge.provenance import sha256_file as _s256
            h_ok = _s256(f_ok)
            (pk_dir / "SHA256SUMS.txt").write_text(f"{h_ok}  tsps-manifest.json\n", encoding="utf-8")
            ok0, _, mm0 = _verify_pack_sha256sums(pk_dir)
            self.assertTrue(ok0 and not mm0)

            # Add unlisted file
            (pk_dir / "unlisted.txt").write_text("sneaky", encoding="utf-8")
            ok1, _, mm1 = _verify_pack_sha256sums(pk_dir)
            self.assertFalse(ok1, "Unlisted file in pack MUST fail _verify_pack_sha256sums!")
            self.assertIn("unlisted:unlisted.txt", mm1)
            (pk_dir / "unlisted.txt").unlink()

            # Duplicate entry
            (pk_dir / "SHA256SUMS.txt").write_text(f"{h_ok}  tsps-manifest.json\n{h_ok}  tsps-manifest.json\n", encoding="utf-8")
            ok2, _, mm2 = _verify_pack_sha256sums(pk_dir)
            self.assertFalse(ok2, "Duplicate entry in SHA256SUMS.txt MUST fail _verify_pack_sha256sums!")
            self.assertIn("duplicate:tsps-manifest.json", mm2)

    def test_24_astra_round2_regressions(self):
        """Regression tests for all 5 Gate 2.3 (Astra Round 2) blockers."""
        import re as _re
        import subprocess as _sp
        from PIL import Image
        from asset_forge.gallery import _stage_local_href, render_canvas_html
        from asset_forge.gates import check_ui_contrast_and_overflow
        from asset_forge.provenance import sha256_file as _s256
        from asset_forge.tsps_live import _verify_pack_sha256sums
        from asset_forge.ui_native import build_deterministic_hud_widget
        from asset_forge.verdict_bridge import import_owner_grades, lock_predictions, make_grade_key
        from asset_forge.workflow import create_workflow, save_workflow

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)

            # A2-1: Canvas-board click -> Download JSON -> verdict_bridge.import_owner_grades round trip!
            ws = td_p / "01a-board"
            ws.mkdir()
            wf = create_workflow("object_furniture", "Test Orrery", ws, rev_era="rev239_osrs")
            wf["workflow_id"] = "01a-astral-orrery"
            wf["revision"] = 2
            ev_sha = "ab" * 32
            wf["v3_evidence"] = {"evidence_manifest_sha256": ev_sha, "evidence_manifest_short": ev_sha[:12]}
            save_workflow(wf)
            cb_html = ws / "canvas-board.html"
            render_canvas_html(ws / "workflow.json", cb_html)
            html_txt = cb_html.read_text(encoding="utf-8")
            expected_gk = make_grade_key("01a-astral-orrery", int(wf["revision"]), ev_sha)
            self.assertIn(f'data-grade-key="{expected_gk}"', html_txt)
            # Execute the generated <script> in Node with a minimal DOM mock, click Weak, set reason, call downloadGradeJson()
            m_sc = _re.search(r"<script>(.*)</script>", html_txt, _re.S)
            self.assertIsNotNone(m_sc)
            js_harness = (
                "const store = {};\n"
                "global.localStorage = { getItem: k => store[k] || null, setItem: (k, v) => { store[k] = String(v); } };\n"
                "let captured = null;\n"
                "global.Blob = class { constructor(parts){ this.txt = parts.join(''); captured = this.txt; } };\n"
                "global.URL = { createObjectURL: () => 'blob:mock' };\n"
                "const handlers = {};\n"
                "const makeBtn = (v, row) => ({ dataset: { v }, classList: { toggle(){} }, closest: () => row, addEventListener: (ev, fn) => { handlers[row.dataset.axis + ':' + v] = fn; } });\n"
                "const verdictRow = { dataset: { axis: 'verdict' }, querySelectorAll: () => [] };\n"
                "const weakBtn = makeBtn('Weak', verdictRow);\n"
                "verdictRow.querySelectorAll = () => [weakBtn];\n"
                "const reasonEl = { value: '', addEventListener: (ev, fn) => { handlers['reason'] = fn; } };\n"
                f"const panel = {{ dataset: {{ gradeKey: {json.dumps(expected_gk)}, assetId: '01a-astral-orrery', assetName: 'Test Orrery', domain: 'object_furniture' }}, "
                "querySelectorAll: sel => sel === '.g-row' ? [verdictRow] : (sel === '.g-row button' ? [weakBtn] : []), "
                "querySelector: sel => sel === '.reason-in' ? reasonEl : null };\n"
                "global.document = { querySelectorAll: () => [], querySelector: sel => sel === '.grade-panel' ? panel : null, "
                "getElementById: () => ({ textContent: '', classList: { add(){}, remove(){} } }), "
                "addEventListener(){}, createElement: () => ({ click(){} }) };\n"
                "global.window = global;\n"
                + m_sc.group(1) + "\n"
                "handlers['verdict:Weak']();\n"
                "reasonEl.value = 'Board roundtrip test reason';\n"
                "handlers['reason']();\n"
                "window.downloadGradeJson();\n"
                "console.log(captured);\n"
            )
            pr = _sp.run(["node", "-e", js_harness], capture_output=True, text=True, timeout=15)
            self.assertEqual(pr.returncode, 0, pr.stderr)
            exported_p = td_p / "board_export.json"
            exported_p.write_text(pr.stdout.strip(), encoding="utf-8")
            lp = lock_predictions(td_p / "preds.json", [{
                "build_id": "01a-astral-orrery", "asset_id": "01a-astral-orrery",
                "domain_id": "object_furniture", "grade_key": expected_gk, "predicted_verdict": "Strong",
            }])
            imp = import_owner_grades(exported_p, td_p / "verdict_out.json", locked_predictions_json=lp["predictions_path"])
            self.assertTrue(imp["ok"], f"Canvas-board export must import cleanly: {imp}")
            vout = json.loads((td_p / "verdict_out.json").read_text(encoding="utf-8"))
            self.assertEqual(vout["entries"][0]["verdict"], "Weak")
            self.assertEqual(vout["entries"][0]["owner_reason_verbatim"], "Board roundtrip test reason")
            self.assertEqual(vout["authorized_revisions"][0]["asset_id"], "01a-astral-orrery")

            # A2-3: HUD gate MUST reject a blank/solid-gray PNG of identical dimensions!
            hud_dir = td_p / "hud_a23"
            hud = build_deterministic_hud_widget(hud_dir)
            self.assertTrue(hud["ok"])
            self.assertTrue(hud.get("widget_1x_sha256"))
            self.assertTrue(check_ui_contrast_and_overflow(hud_dir / "widget-layout-spec.json")["ok"])
            Image.new("RGB", tuple(hud["dimensions_1x"]), (128, 128, 128)).save(hud_dir / "hud_widget_1x.png")
            bad_hud = check_ui_contrast_and_overflow(hud_dir / "widget-layout-spec.json")
            self.assertFalse(bad_hud["ok"], f"Solid-gray HUD PNG must fail check_ui_contrast_and_overflow: {bad_hud}")
            self.assertFalse(bad_hud["checks"]["widget_1x_sha256_matches_spec"])
            self.assertFalse(bad_hud["checks"]["widget_1x_non_blank"])

            # A2-4: _stage_local_href MUST refresh staged copy when source bytes change with identical byte length!
            ext_dir = td_p / "ext"
            ext_dir.mkdir()
            base_dir = td_p / "base"
            base_dir.mkdir()
            src_f = ext_dir / "same_len.bin"
            src_f.write_bytes(b"AAAA1111BBBB2222")
            href1, ok1 = _stage_local_href(src_f, base_dir)
            self.assertTrue(ok1)
            staged_p = base_dir / href1
            self.assertEqual(staged_p.read_bytes(), b"AAAA1111BBBB2222")
            src_f.write_bytes(b"ZZZZ9999YYYY8888")  # EXACT same byte length (16 bytes), different content!
            href2, ok2 = _stage_local_href(src_f, base_dir)
            self.assertTrue(ok2)
            self.assertEqual((base_dir / href2).read_bytes(), b"ZZZZ9999YYYY8888")

            # A2-5: _verify_pack_sha256sums MUST reject non-canonical path spellings & duplicate resolved targets!
            pk = td_p / "pack_a25"
            (pk / "models").mkdir(parents=True)
            mf = pk / "models" / "test.txt"
            mf.write_text("hello", encoding="utf-8")
            hm = _s256(mf)
            (pk / "SHA256SUMS.txt").write_text(f"{hm}  models/test.txt\n{hm}  models/../models/test.txt\n", encoding="utf-8")
            ok_nc, _, mm_nc = _verify_pack_sha256sums(pk)
            self.assertFalse(ok_nc, f"Non-canonical duplicate path must fail: {mm_nc}")
            self.assertIn("noncanonical:models/../models/test.txt", mm_nc)
            (pk / "SHA256SUMS.txt").write_text(f"{hm}  models\\test.txt\n", encoding="utf-8")
            ok_bs, _, mm_bs = _verify_pack_sha256sums(pk)
            self.assertFalse(ok_bs)

    def test_25_astra_round3_stale_localstorage_export_filtering(self):
        """Regression test (Astra Round 3): both canvas-board and hub exports must filter out obsolete
        localStorage grade keys while keeping them preserved in browser storage and keeping importer rejection intact."""
        import re as _re
        import subprocess as _sp
        from asset_forge.gallery import render_canvas_html, render_gallery_index
        from asset_forge.verdict_bridge import import_owner_grades, lock_predictions, make_grade_key
        from asset_forge.workflow import create_workflow, save_workflow

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            ws = td_p / "01a-astral-orrery"
            ws.mkdir()
            wf = create_workflow("object_furniture", "Test Orrery", ws, rev_era="rev239_osrs")
            wf["workflow_id"] = "01a-astral-orrery"
            ev_sha = "cd" * 32
            wf["v3_evidence"] = {"evidence_manifest_sha256": ev_sha, "evidence_manifest_short": ev_sha[:12]}
            save_workflow(wf)
            cur_gk = make_grade_key("01a-astral-orrery", int(wf["revision"]), ev_sha)
            stale_gk = make_grade_key("01a-astral-orrery", 1, "00" * 32)

            cb_html = ws / "canvas-board.html"
            render_canvas_html(ws / "workflow.json", cb_html)
            hub_html = td_p / "index.html"
            render_gallery_index(td_p, hub_html, enforce_visual_judge=False)

            lp = lock_predictions(td_p / "preds.json", [{
                "build_id": "01a-astral-orrery", "asset_id": "01a-astral-orrery",
                "domain_id": "object_furniture", "grade_key": cur_gk, "predicted_verdict": "Strong",
            }])

            # 1. Canvas-board export with obsolete prior-revision key already in localStorage
            cb_sc = _re.search(r"<script>(.*)</script>", cb_html.read_text(encoding="utf-8"), _re.S).group(1)
            seed = json.dumps({"assets": {stale_gk: {"asset_id": "01a-astral-orrery", "verdict": "Reject", "owner_reason": "old"}}})
            js_cb = (
                f"const store = {{ osrs_forge_grades_v60: {json.dumps(seed)} }};\n"
                "global.localStorage = { getItem: k => store[k] || null, setItem: (k, v) => { store[k] = String(v); } };\n"
                "let dl = null;\n"
                "global.Blob = class { constructor(parts){ dl = parts.join(''); } };\n"
                "global.URL = { createObjectURL: () => 'blob:mock' };\n"
                "const handlers = {};\n"
                "const verdictRow = { dataset: { axis: 'verdict' }, querySelectorAll: () => [] };\n"
                "const weakBtn = { dataset: { v: 'Weak' }, classList: { toggle(){} }, closest: () => verdictRow, addEventListener: (e, fn) => { handlers.weak = fn; } };\n"
                "verdictRow.querySelectorAll = () => [weakBtn];\n"
                "const rin = { value: '', addEventListener: (e, fn) => { handlers.reason = fn; } };\n"
                f"const panel = {{ dataset: {{ gradeKey: {json.dumps(cur_gk)}, assetId: '01a-astral-orrery', assetName: 'Test Orrery', domain: 'object_furniture' }}, "
                "querySelectorAll: s => s === '.g-row' ? [verdictRow] : (s === '.g-row button' ? [weakBtn] : []), querySelector: s => s === '.reason-in' ? rin : null };\n"
                "global.document = { querySelectorAll: () => [], querySelector: s => s === '.grade-panel' ? panel : null, "
                "getElementById: () => ({ textContent: '', classList: { add(){}, remove(){} } }), addEventListener(){}, createElement: () => ({ click(){} }) };\n"
                "global.window = global;\n"
                + cb_sc + "\n"
                "handlers.weak(); rin.value = 'Fresh current reason'; handlers.reason(); window.downloadGradeJson();\n"
                "console.log(JSON.stringify({ dl: JSON.parse(dl), stored: JSON.parse(store.osrs_forge_grades_v60) }));\n"
            )
            pr_cb = _sp.run(["node", "-e", js_cb], capture_output=True, text=True, timeout=15)
            self.assertEqual(pr_cb.returncode, 0, pr_cb.stderr)
            out_cb = json.loads(pr_cb.stdout.strip())
            self.assertEqual(list(out_cb["dl"]["assets"].keys()), [cur_gk], "Canvas download must exclude obsolete key!")
            self.assertIn(stale_gk, out_cb["stored"]["assets"], "Obsolete key must remain preserved in localStorage!")
            cb_exp_p = td_p / "cb_exp.json"
            cb_exp_p.write_text(json.dumps(out_cb["dl"]), encoding="utf-8")
            imp_cb = import_owner_grades(cb_exp_p, td_p / "v_cb.json", locked_predictions_json=lp["predictions_path"])
            self.assertTrue(imp_cb["ok"], imp_cb)

            # 2. Hub copyAllGrades & downloadAllGrades with obsolete prior-revision key already in localStorage
            hub_sc = _re.search(r"<script>(.*)</script>", hub_html.read_text(encoding="utf-8"), _re.S).group(1)
            seed_hub = json.dumps({"assets": {
                stale_gk: {"asset_id": "01a-astral-orrery", "verdict": "Reject", "owner_reason": "old"},
                cur_gk: {"asset_id": "01a-astral-orrery", "domain_id": "object_furniture", "verdict": "Strong", "owner_reason": "hub current"},
            }})
            js_hub = (
                f"const store = {{ osrs_forge_grades_v60: {json.dumps(seed_hub)} }};\n"
                "global.localStorage = { getItem: k => store[k] || null, setItem: (k, v) => { store[k] = String(v); }, removeItem: k => { delete store[k]; } };\n"
                "let dl = null; let copied = null;\n"
                "global.Blob = class { constructor(parts){ dl = parts.join(''); } };\n"
                "global.URL = { createObjectURL: () => 'blob:mock' };\n"
                "global.prompt = (_m, t) => { copied = t; };\n"
                "global.alert = () => {};\n"
                f"const card = {{ dataset: {{ gradeKey: {json.dumps(cur_gk)}, assetId: '01a-astral-orrery', assetName: 'Test Orrery', domain: 'object_furniture' }}, "
                "querySelectorAll: () => [], querySelector: () => null };\n"
                "global.document = { querySelectorAll: s => s === '.card[data-grade-key]' ? [card] : [], "
                "getElementById: () => null, addEventListener(){}, createElement: () => ({ click(){} }) };\n"
                "global.window = global;\n"
                + hub_sc + "\n"
                "(async () => {\n"
                "  window.downloadAllGrades();\n"
                "  await window.copyAllGrades();\n"
                "  console.log(JSON.stringify({ dl: JSON.parse(dl), copied: JSON.parse(copied), stored: JSON.parse(store.osrs_forge_grades_v60) }));\n"
                "})();\n"
            )
            pr_hub = _sp.run(["node", "-e", js_hub], capture_output=True, text=True, timeout=15)
            self.assertEqual(pr_hub.returncode, 0, pr_hub.stderr)
            out_hub = json.loads(pr_hub.stdout.strip())
            self.assertEqual(list(out_hub["dl"]["assets"].keys()), [cur_gk], "Hub download must exclude obsolete key!")
            self.assertEqual(list(out_hub["copied"]["assets"].keys()), [cur_gk], "Hub copy must exclude obsolete key!")
            self.assertIn(stale_gk, out_hub["stored"]["assets"], "Obsolete key must remain preserved in localStorage!")
            hub_exp_p = td_p / "hub_exp.json"
            hub_exp_p.write_text(json.dumps(out_hub["dl"]), encoding="utf-8")
            imp_hub = import_owner_grades(hub_exp_p, td_p / "v_hub.json", locked_predictions_json=lp["predictions_path"])
            self.assertTrue(imp_hub["ok"], imp_hub)
            # And raw unfiltered store MUST still be rejected by importer!
            raw_p = td_p / "raw_unfiltered.json"
            raw_p.write_text(json.dumps(out_hub["stored"]), encoding="utf-8")
            imp_raw = import_owner_grades(raw_p, td_p / "v_raw.json", locked_predictions_json=lp["predictions_path"])
            self.assertFalse(imp_raw["ok"], "Importer must still reject unfiltered stale grade keys!")

    def test_26_forge_v4_engines_and_fail_closed_gates(self):
        """Comprehensive Forge v4.0 unit tests: textured codec roundtrip, strict-isolation crispness,
        Rule 6 third-party judge refusal, hash-bound receipt tamper detection, lair_kit_builder,
        armour_tweak_v4, highrev face_skins transfer, and anti-trope concept linter."""
        from PIL import Image
        from asset_forge import (
            armour_tweak_v4,
            concept_ideation,
            crispness_audit,
            lair_kit_builder,
            osrs_codec,
            visual_judge,
        )
        from asset_forge.highrev_porter import port_highrev_donor

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)

            # 1. osrs_codec lossless face_textures + texture_triangles + vertex_skins + face_skins roundtrip
            tex_cube = {
                "vertices": [(-40, 0, -40), (40, 0, -40), (40, 0, 40), (-40, 0, 40), (-40, -80, -40), (40, -80, -40), (40, -80, 40), (-40, -80, 40)],
                "faces": [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (0, 5, 1), (0, 4, 5), (1, 6, 2), (1, 5, 6), (2, 7, 3), (2, 6, 7), (3, 4, 0), (3, 7, 4)],
                "colors": [1000] * 12,
                "face_textures": [59, 59, -1, -1, 17, 17, -1, -1, -1, -1, -1, -1],
                "texture_types": [0],
                "texture_triangles": [[0, 1, 3]],
                "texture_coords": [0, 0, -1, -1, 0, 0, -1, -1, -1, -1, -1, -1],
                "vertex_skins": [1, 1, 2, 2, 3, 3, 4, 4],
                "face_skins": [1, 1, 2, 2, 3, 3, 4, 4, 1, 2, 3, 4],
            }
            tb_p = td_p / "tex_cube.bin"
            tb_p.write_bytes(osrs_codec.encode_model(tex_cube))
            rt_tex = osrs_codec.verify_roundtrip([tb_p])
            self.assertTrue(rt_tex["ok"], rt_tex)
            self.assertTrue(rt_tex["models"][0]["has_face_textures"])
            self.assertTrue(rt_tex["models"][0]["has_vertex_skins"])
            self.assertTrue(rt_tex["models"][0]["has_face_skins"])

            # 2. crispness_audit strict isolation returns unverified_no_baseline + paint_deficit=None
            old_iso = os.environ.get("OSRS_FORGE_STRICT_ISOLATION")
            try:
                os.environ["OSRS_FORGE_STRICT_ISOLATION"] = "1"
                cr_iso = crispness_audit.audit_jagex_crispness([tb_p])
                self.assertEqual(cr_iso["status"], "unverified_no_baseline")
                self.assertIsNone(cr_iso["metrics"]["paint_deficit"])
            finally:
                if old_iso is None:
                    os.environ.pop("OSRS_FORGE_STRICT_ISOLATION", None)
                else:
                    os.environ["OSRS_FORGE_STRICT_ISOLATION"] = old_iso

            # 3. visual_judge Rule 6 third-party refusal + software refusal + hash-bound tamper detection
            priv_bad = visual_judge.check_upload_privacy_guard("openai/gpt-4o", contains_cache_or_peer_renders=True)
            self.assertFalse(priv_bad["ok"])
            self.assertEqual(priv_bad["status"], "blocked_rule6_cache_exfiltration")
            priv_ok = visual_judge.check_upload_privacy_guard("antigravity/gemini-4-neon", contains_cache_or_peer_renders=True)
            self.assertTrue(priv_ok["ok"])

            img_p = td_p / "native.png"
            Image.new("RGB", (64, 64), (40, 80, 120)).save(img_p)
            sw_ref = visual_judge.write_visual_judge_receipt(
                td_p / "sw_case",
                domain_id="weapon_hd",
                model_bins=[tb_p],
                native_renders={"card": img_p},
                judge_backend="antigravity/gemini-4-neon",
                calibration_id="cal_test",
                calibration_status="pairwise_ab_advisory",
                tier="Strong",
                scores={"geometry": 5, "paint": 5},
                noul={},
                renderer_mode="portable_software_osrs_renderer",
            )
            self.assertFalse(sw_ref["ok"])
            self.assertEqual(sw_ref["status"], "rejected_software_renderer")

            pw = visual_judge.evaluate_pairwise_ab(
                [
                    {"run": 1, "candidate_side": "A", "winner": "A_better"},
                    {"run": 2, "candidate_side": "B", "winner": "B_better"},
                    {"run": 3, "candidate_side": "A", "winner": "A_better"},
                ],
                mode="candidate",
            )
            self.assertTrue(pw["ok"])
            rec_dir = td_p / "good_case"
            rec_ok = visual_judge.write_visual_judge_receipt(
                rec_dir,
                domain_id="weapon_hd",
                model_bins=[tb_p],
                native_renders={"card": img_p},
                judge_backend="antigravity/gemini-4-neon",
                calibration_id="cal_test",
                calibration_status="pairwise_ab_advisory",
                tier="Strong",
                scores={"geometry": 5, "paint": 5},
                noul={"broken_or_melted_detail": False},
                pairwise_ab=pw,
                renderer_mode="native_rev239_w1b_lab",
            )
            self.assertTrue(rec_ok["ok"], rec_ok)
            self.assertTrue(visual_judge.verify_visual_judge_receipt(rec_dir, domain_id="weapon_hd", model_bins=[tb_p])["ok"])
            tb_tampered = td_p / "tex_cube_tampered.bin"
            tb_tampered.write_bytes(tb_p.read_bytes() + b"\x00")
            ver_tamper = visual_judge.verify_visual_judge_receipt(rec_dir, domain_id="weapon_hd", model_bins=[tb_tampered])
            self.assertFalse(ver_tamper["ok"])
            self.assertEqual(ver_tamper["reason"], "stale_model_sha256")

            # 4. lair_kit_builder closed-shell manifold + face_textures AND max_face_textures=0
            cb = lair_kit_builder.ClosedChunkBuilder("dais_chunk")
            cb.add_beveled_box(0, 0, 0, 64, 180, 180, bevel=12, mat=0, top_mat=1)
            cb.add_ring_frieze(0, 0, 48, 72, 120, 150, n_seg=12, mat=2, tex=59)
            pals = [[(38, 0, 28), (38, 0, 42)], [(7, 4, 52), (7, 5, 72)], [(4, 6, 70), (6, 6, 92)]]
            lk_tex = lair_kit_builder.bake_world_ao_and_export_chunks([cb], pals, td_p / "lair_tex", use_blender_ao=False)
            self.assertTrue(lk_tex["ok"], lk_tex)
            self.assertGreater(lk_tex["chunks"][0]["textured_faces"], 0)
            lk_notex = lair_kit_builder.bake_world_ao_and_export_chunks([cb], pals, td_p / "lair_notex", max_face_textures=0, use_blender_ao=False)
            self.assertTrue(lk_notex["ok"], lk_notex)
            self.assertEqual(lk_notex["chunks"][0]["textured_faces"], 0)

            # 5. armour_tweak_v4 preserves vertex_skins & face_skins cleanly
            tw = armour_tweak_v4.tweak_armour_piece(
                tb_p, td_p / "tweaked_v4.bin",
                {"sculpt_zones": [{"y_max": -10, "normal_push_u": 2.0}], "palette_rules": [{"palette": [[28, 3, 64], [28, 3, 42]]}]},
            )
            self.assertTrue(tw["ok"], tw)
            self.assertTrue(tw["has_vertex_skins"])
            self.assertTrue(tw["has_face_skins"])

            # 6. highrev_porter transfers real donor face_skins (>= 0.99 dissolve coverage) when donor carries them
            hr_real = port_highrev_donor(tb_p, tb_p, td_p / "hr_with_fskins", source_rev="r614", asset_name="Real FSkins Port")
            self.assertEqual(hr_real["dissolve_face_coverage_ratio"], 1.0)
            self.assertTrue(hr_real["checks"]["dissolve_face_coverage_ge_099"])

            # 7. concept_ideation anti-trope linter blocks cliches & accepts original briefs
            bad_lint = concept_ideation.lint_concept_brief({
                "asset_name": "Ice Crystal Golem",
                "silhouette_hook": "Purple and gold floating halo behind glowing obsidian crown",
                "material_families": [{"name": "ice"}, {"name": "obsidian"}, {"name": "gold"}],
                "focal_anatomy_or_craft": "floating halo",
                "peer_references": ["Sol Heredit"],
            })
            self.assertFalse(bad_lint["ok"])
            self.assertGreater(len(bad_lint["triggered_tropes"]), 0)

    def test_27_gate2_blocker_regressions(self):
        """Regression tests for Gate 2 Neon + Fable blockers (B1, B2, B3)."""
        _srv = _load_forge_mcp_server()
        TOOLS, dispatch_tool = _srv.TOOLS, _srv.dispatch_tool
        from asset_forge import gallery, osrs_codec, osrs_renderer, visual_judge

        self.assertEqual(len(TOOLS), EXPECTED_MCP_TOOL_COUNT)

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            # B1: live dispatch of ideate_concept and audit_concept_readiness (zero ImportError!)
            brief = {
                "asset_name": "Sun-Forged Astrolabe",
                "domain_id": "object_furniture",
                "silhouette_hook": "Rotating brass armillary rings atop stepped obsidian pedestal",
                "material_families": [
                    {"name": "obsidian", "min_delta_L": 14},
                    {"name": "brass", "min_delta_L": 16},
                    {"name": "sapphire", "min_delta_L": 14},
                ],
                "focal_anatomy_or_craft": "Nested engraved brass equatorial rings",
                "peer_references": ["Varlamore lectern"],
            }
            id_res = dispatch_tool("ideate_concept", {"brief": brief, "out_dir": str(td_p / "c1")})
            self.assertTrue(id_res["ok"])
            self.assertIn("image_generator_prompt", id_res)

            from PIL import Image
            c_png = td_p / "c1" / "concept.png"
            Image.new("RGB", (64, 64), (90, 96, 104)).save(c_png)
            cr_res = dispatch_tool("audit_concept_readiness", {
                "concept_png": str(c_png),
                "out_dir": str(td_p / "c1"),
                "verdict": "ready",
                "scores": {"silhouette": 5},
            })
            self.assertTrue(cr_res["ok"])

            # B2: osrs_renderer returns diagnostic_only: True
            mb = td_p / "cube.bin"
            mb.write_bytes(osrs_codec.encode_model({
                "vertices": [[0, 0, 0], [40, 0, 0], [0, -40, 0], [0, 0, 40]],
                "faces": [[0, 1, 2], [0, 2, 3], [0, 3, 1], [1, 3, 2]],
                "colors": [4000, 4000, 4000, 4000],
            }))
            rr = osrs_renderer.render_model_views(mb, td_p / "ren", size=64)
            self.assertTrue(rr.get("diagnostic_only"))

            # B3: visual_judge strict allowlists (empty calibration_status & unknown tier FAIL CLOSED!)
            r_png = td_p / "native.png"
            Image.new("RGB", (64, 64), (100, 120, 110)).save(r_png)
            rec = visual_judge.write_visual_judge_receipt(
                td_p / "vj_bad",
                domain_id="boss_hd_static",
                model_bins=[mb],
                native_renders={"card": r_png},
                judge_backend="antigravity/gemini-4-neon",
                calibration_id="cal-test",
                calibration_status="",
                tier="UnknownTier",
                scores={"geometry": 4},
                noul={"melted": False},
                pairwise_ab={"ok": True},
                renderer_mode="native_rev239_arena_view",
                iteration=1,
            )
            self.assertFalse(rec["ok"])
            vr = visual_judge.verify_visual_judge_receipt(td_p / "vj_bad", domain_id="boss_hd_static", model_bins=[mb])
            self.assertTrue(vr["blocked"])

            # Privacy guard enforces BLOCKED_EXTERNAL_SERVICES, prefix traversal & >=16-char owner token
            pg = visual_judge.check_upload_privacy_guard("api.typesafe.ai", owner_auth_token="short", allow_paid_jev_api=True, max_usd_without_owner_auth=1.0)
            self.assertFalse(pg["ok"])
            pg_trav = visual_judge.check_upload_privacy_guard("antigravity/../huggingface")
            self.assertFalse(pg_trav["ok"])

            # R2-B3 / Fable Blocker 1: Non-calibrated domain tier allowlist (rejects "reject", "REJECT", "Banana", "Clearly Below")
            for bad_tier in ("reject", "REJECT", "Clearly Below", "Banana", ""):
                bad_ui = td_p / f"vj_ui_{bad_tier or 'empty'}"
                rec_ui = visual_judge.write_visual_judge_receipt(
                    bad_ui,
                    domain_id="ui_interface",
                    model_bins=[],
                    native_renders={"hud": r_png},
                    judge_backend="antigravity/gemini-4-neon",
                    calibration_id="cal-test",
                    calibration_status="failed_owner_pilot_checkpoint_required",
                    tier=bad_tier,
                    scores={"geometry": 4},
                    noul={},
                    renderer_mode="deterministic_osrs_widget_2d",
                    iteration=1,
                )
                self.assertFalse(rec_ui["ok"], f"Expected fail-closed for bad tier {bad_tier!r}")
                vr_ui = visual_judge.verify_visual_judge_receipt(bad_ui, domain_id="ui_interface", model_bins=[])
                self.assertTrue(vr_ui["blocked"], f"Expected blocked verify for bad tier {bad_tier!r}")

            # Fable Blocker 2: Stopping rule enforced in BOTH write & verify after 3 auto-rejections!
            sr_dir = td_p / "vj_stopping"
            for i in range(1, 4):
                r_fail = visual_judge.write_visual_judge_receipt(
                    sr_dir,
                    domain_id="ui_interface",
                    model_bins=[],
                    native_renders={"hud": r_png},
                    judge_backend="antigravity/gemini-4-neon",
                    calibration_id="cal-test",
                    calibration_status="failed_owner_pilot_checkpoint_required",
                    tier="Reject",
                    scores={"geometry": 1},
                    noul={},
                    renderer_mode="deterministic_osrs_widget_2d",
                    iteration=i,
                )
                self.assertFalse(r_fail["ok"])
            # Attempt 4 with tier="Strong" MUST STILL BE BLOCKED by stopping rule!
            r_4 = visual_judge.write_visual_judge_receipt(
                sr_dir,
                domain_id="ui_interface",
                model_bins=[],
                native_renders={"hud": r_png},
                judge_backend="antigravity/gemini-4-neon",
                calibration_id="cal-test",
                calibration_status="calibrated_owner_pilot",
                tier="Strong",
                scores={"geometry": 5},
                noul={},
                renderer_mode="deterministic_osrs_widget_2d",
                iteration=4,
            )
            self.assertFalse(r_4["ok"])
            self.assertTrue(r_4["stopping_rule_reached"])
            vr_4 = visual_judge.verify_visual_judge_receipt(sr_dir, domain_id="ui_interface", model_bins=[])
            self.assertTrue(vr_4["blocked"])
            self.assertIn("stopping_rule", vr_4["reason"])

            # R2-B1: All v4 CLI subcommands map to real tools & --args-file works (no KeyError / NameError!)
            from asset_forge import cli, doctor, workflow
            args_f = td_p / "ideate_args.json"
            args_f.write_text(json.dumps({"brief": brief, "out_dir": str(td_p / "cli_c1")}), encoding="utf-8")
            rc = cli.main(["ideate-concept", "--args-file", str(args_f)])
            self.assertEqual(rc, 0)
            # Verify every v4 CLI mapping points to a real MCP tool or local verify handler
            tool_names = {t["name"] for t in TOOLS}
            for tname in ("ideate_concept", "audit_concept_readiness", "inspect_raw_glb_4view", "convert_trellis_crisp_osrs", "build_hd_weapon_blender", "tweak_armour_v4", "run_mf_anim_clearance", "audit_wearables_gate", "build_monumental_lair_blender", "render_native_fortis", "render_w1b_studio", "audit_jagex_crispness", "judge_asset_visual"):
                self.assertIn(tname, tool_names)

            # R2-B2: workflow.create_workflow & doctor.get_agent_bootstrap use Forge v4.0 / image_generator_subagent
            wf_v4 = workflow.create_workflow("boss_hd_static", "Test V4 Boss", workspace_dir=str(td_p / "wf_v4"))
            concept_nodes = [n for n in wf_v4["nodes"] if n.get("kind") == "concept"]
            self.assertTrue(all(n.get("provider") == "image_generator_subagent" for n in concept_nodes))
            boot = doctor.get_agent_bootstrap()
            self.assertIn("v9.2.0-frozen", boot["system"])
            self.assertIn("Autonomous", boot["system"])

            # R2-B4: gallery.py labels ffprobe_h264_from_native_captures as FFPROBE H.264 VERIFIED (never TSPS MODELDATA+WEBGL)
            m_ws = td_p / "gal_mp4" / "10b_test"
            m_ws.mkdir(parents=True)
            (m_ws / "kf.png").write_bytes(r_png.read_bytes())
            visual_judge.write_visual_judge_receipt(
                m_ws, domain_id="media_showcase", model_bins=[], native_renders={"kf": m_ws / "kf.png"},
                judge_backend="antigravity/gemini-4-neon", calibration_id="cal-test", calibration_status="calibrated_owner_pilot",
                tier="Usable", scores={"geometry": 3}, noul={}, renderer_mode="native_ffmpeg_h264_from_w1b", iteration=1,
            )
            (m_ws / "workflow.json").write_text(json.dumps({
                "schema_version": "4.0.0", "version": 1, "workflow_id": "wf-mp4-test", "domain_id": "media_showcase",
                "asset_name": "Test MP4 Reel", "workspace_dir": str(m_ws), "config": {"board_role": "domain_proof"},
                "edges": [], "nodes": [],
                "v3_evidence": {"primary_render_png": str(m_ws / "kf.png"), "tsps_live_ok": True, "tsps_live_mode": "ffprobe_h264_from_native_captures", "worse_than_reference": "Honest critique text"},
            }), encoding="utf-8")
            gres = gallery.render_gallery_index(td_p / "gal_mp4", enforce_visual_judge=True, allow_owner_direct_calibration=True)
            g_html = Path(gres["index_html"]).read_text(encoding="utf-8")
            self.assertIn("FFPROBE H.264 VERIFIED", g_html)
            self.assertNotIn("TSPS MODELDATA+WEBGL VERIFIED", g_html)
            self.assertIn("Honest critique text", g_html)

            # Gate 3 hardening: exhaustive single-guard mutation tests (each on its own valid copy!)
            pw_ok = visual_judge.evaluate_pairwise_ab([
                {"run": 1, "candidate_side": "A", "winner": "A_better"},
                {"run": 2, "candidate_side": "B", "winner": "B_better"},
                {"run": 3, "candidate_side": "A", "winner": "A_better"},
            ])

            def _make_valid_receipt(sub: str, domain: str = "weapon_hd", cal_st: str = "pairwise_ab_advisory", crisp: dict | None = None, rmode: str = "native_rev239_w1b_lab") -> Path:
                d = td_p / f"vj_hard_{sub}"
                rp = d / "native_card.png"
                d.mkdir(parents=True, exist_ok=True)
                rp.write_bytes(r_png.read_bytes())
                visual_judge.write_visual_judge_receipt(
                    d, domain_id=domain, model_bins=[mb], native_renders={"card": rp},
                    judge_backend="antigravity/gemini-4-neon", calibration_id="cal-test", calibration_status=cal_st,
                    tier="Strong", scores={"geometry": 5}, noul={}, pairwise_ab=pw_ok, crispness_result=crisp,
                    renderer_mode=rmode, iteration=1,
                )
                return d

            def _mutate_rec(sub: str, mutator, domain: str = "weapon_hd", cal_st: str = "pairwise_ab_advisory", crisp: dict | None = None, rmode: str = "native_rev239_w1b_lab") -> dict:
                dm = _make_valid_receipt(sub, domain=domain, cal_st=cal_st, crisp=crisp, rmode=rmode)
                rp = dm / "visual_judge_receipt.json"
                rf = json.loads(rp.read_text(encoding="utf-8"))
                mutator(rf, dm)
                rp.write_text(json.dumps(rf), encoding="utf-8")
                return visual_judge.verify_visual_judge_receipt(dm, domain_id=domain, model_bins=[mb])

            d_base = _make_valid_receipt("base")
            self.assertTrue(visual_judge.verify_visual_judge_receipt(d_base, domain_id="weapon_hd", model_bins=[mb])["ok"])

            # 1. Missing / corrupt / non-object JSON receipt
            self.assertEqual(visual_judge.verify_visual_judge_receipt(td_p / "vj_missing_dir", domain_id="weapon_hd", model_bins=[mb])["reason"], "missing_visual_judge_receipt")
            dm_c = _make_valid_receipt("corrupt")
            (dm_c / "visual_judge_receipt.json").write_text("{bad json", encoding="utf-8")
            self.assertIn("corrupt_receipt", visual_judge.verify_visual_judge_receipt(dm_c, domain_id="weapon_hd", model_bins=[mb])["reason"])
            dm_l = _make_valid_receipt("mal_list")
            (dm_l / "visual_judge_receipt.json").write_text("[]", encoding="utf-8")
            self.assertEqual(visual_judge.verify_visual_judge_receipt(dm_l, domain_id="weapon_hd", model_bins=[mb])["reason"], "malformed_receipt_not_object")

            # 2. ok, status, diagnostic_only (missing / True / non-bool)
            self.assertIn("receipt_rejected", _mutate_rec("ok_str", lambda rf, _: rf.__setitem__("ok", "false"))["reason"])
            self.assertIn("invalid_receipt_status", _mutate_rec("bad_status", lambda rf, _: rf.__setitem__("status", "rejected"))["reason"])
            self.assertEqual(_mutate_rec("diag_missing", lambda rf, _: rf.pop("diagnostic_only", None))["reason"], "missing_diagnostic_only")
            self.assertEqual(_mutate_rec("diag_true", lambda rf, _: rf.__setitem__("diagnostic_only", True))["reason"], "software_or_diagnostic_render_forbidden")
            self.assertEqual(_mutate_rec("diag_int", lambda rf, _: rf.__setitem__("diagnostic_only", 0))["reason"], "software_or_diagnostic_render_forbidden")

            # 3. renderer_mode allowlist
            for tag, bad_rm in (("rm_none", None), ("rm_diag", "diagnostic_only_fallback"), ("rm_unavail", "unavailable"), ("rm_fb", "fallback"), ("rm_pp", "pure_python")):
                vr = _mutate_rec(tag, lambda rf, _, v=bad_rm: rf.__setitem__("renderer_mode", v))
                self.assertTrue(vr["blocked"] and "invalid_renderer_mode" in vr["reason"], (tag, vr))

            # 4. Domain allowlist & mismatch + judge_backend privacy guard
            vr = visual_judge.verify_visual_judge_receipt(d_base, domain_id="unknown_custom_domain", model_bins=[mb])
            self.assertTrue(vr["blocked"] and "unknown_domain_id" in vr["reason"], vr)
            vr = visual_judge.verify_visual_judge_receipt(d_base, domain_id="armour_tweak", model_bins=[mb])
            self.assertTrue(vr["blocked"] and "domain_id_mismatch" in vr["reason"], vr)
            self.assertEqual(_mutate_rec("bad_backend", lambda rf, _: rf.__setitem__("judge_backend", "openai/gpt-4o"))["reason"], "unauthorized_judge_backend:blocked_rule6_cache_exfiltration")
            self.assertEqual(_mutate_rec("miss_backend", lambda rf, _: rf.__setitem__("judge_backend", ""))["reason"], "unauthorized_judge_backend:missing")

            # 5. Model bins (empty on 3D, missing file, stale hash)
            self.assertIn("missing_model_bins", visual_judge.verify_visual_judge_receipt(d_base, domain_id="weapon_hd", model_bins=[])["reason"])
            self.assertIn("missing_model_bin", visual_judge.verify_visual_judge_receipt(d_base, domain_id="weapon_hd", model_bins=[td_p / "nope.bin"])["reason"])
            self.assertEqual(_mutate_rec("stale_msha", lambda rf, _: rf.__setitem__("model_sha256", "0" * 64))["reason"], "stale_model_sha256")

            # 6. Render hash binding (malformed map, empty on ui_interface, extra key, null path, modified image bytes)
            self.assertEqual(_mutate_rec("rmap_bad", lambda rf, _: rf.__setitem__("native_render_paths", []))["reason"], "malformed_native_render_maps")
            self.assertIn("malformed_render_path_or_hash", _mutate_rec("null_rpath", lambda rf, _: rf["native_render_paths"].__setitem__("card", None))["reason"])
            self.assertEqual(_mutate_rec("extra_rpath", lambda rf, _: rf["native_render_paths"].__setitem__("dangling", str(td_p / "no.png")))["reason"], "render_paths_hashes_key_mismatch")
            self.assertIn("stale_or_missing_render_hash", _mutate_rec("stale_rbytes", lambda rf, dm: (dm / "native_card.png").write_bytes(b"tampered"))["reason"])
            dm_ui = td_p / "vj_ui_empty_hashes"
            visual_judge.write_visual_judge_receipt(
                dm_ui, domain_id="ui_interface", model_bins=[], native_renders={"hud": r_png},
                judge_backend="antigravity/gemini-4-neon", calibration_id="cal-test", calibration_status="uncalibrated",
                tier="Usable", scores={"geometry": 3}, noul={}, renderer_mode="deterministic_osrs_widget_2d", iteration=1,
            )
            rf_ui = json.loads((dm_ui / "visual_judge_receipt.json").read_text(encoding="utf-8"))
            rf_ui["native_render_paths"] = {}
            rf_ui["native_render_sha256s"] = {}
            (dm_ui / "visual_judge_receipt.json").write_text(json.dumps(rf_ui), encoding="utf-8")
            self.assertEqual(visual_judge.verify_visual_judge_receipt(dm_ui, domain_id="ui_interface", model_bins=[])["reason"], "missing_native_render_hashes")

            # 7. Calibrated domain checks (unverified_status, uncalibrated_judge_backend, calibrated tier, advisory tier, crispness_audit)
            crisp_ok = {"ok": True, "status": "ok"}
            d_boss = _make_valid_receipt("boss_ok", domain="boss_hd_static", cal_st="calibrated", crisp=crisp_ok, rmode="native_rev239_arena_view")
            self.assertTrue(visual_judge.verify_visual_judge_receipt(d_boss, domain_id="boss_hd_static", model_bins=[mb])["ok"])
            self.assertIn("unverified_status", _mutate_rec("boss_unver", lambda rf, _: rf.__setitem__("crispness_audit", {"ok": True, "status": "unverified_no_baseline"}), domain="boss_hd_static", cal_st="calibrated", crisp=crisp_ok, rmode="native_rev239_arena_view")["reason"])
            self.assertIn("uncalibrated_judge_backend", _mutate_rec("boss_uncal", lambda rf, _: rf.__setitem__("calibration_status", "failed_owner_pilot_checkpoint_required"), domain="boss_hd_static", cal_st="calibrated", crisp=crisp_ok, rmode="native_rev239_arena_view")["reason"])
            self.assertIn("tier_below_bar_or_invalid", _mutate_rec("boss_tier", lambda rf, _: rf.__setitem__("tier", "Usable"), domain="boss_hd_static", cal_st="calibrated", crisp=crisp_ok, rmode="native_rev239_arena_view")["reason"])
            self.assertEqual(_mutate_rec("boss_crisp", lambda rf, _: rf.__setitem__("crispness_audit", {"ok": False, "status": "failed"}), domain="boss_hd_static", cal_st="calibrated", crisp=crisp_ok, rmode="native_rev239_arena_view")["reason"], "crispness_audit_missing_or_failed")
            self.assertIn("tier_below_bar_or_invalid", _mutate_rec("adv_tier", lambda rf, _: rf.__setitem__("tier", "Banana"))["reason"])

            # 8. Stopping-rule receipt fields (missing, malformed, and exceeded for all 3 fields!)
            self.assertEqual(_mutate_rec("sr_miss", lambda rf, _: rf.pop("stopping_rule_reached", None))["reason"], "missing_stopping_rule_reached")
            self.assertEqual(_mutate_rec("sr_int1", lambda rf, _: rf.__setitem__("stopping_rule_reached", 1))["reason"], "malformed_stopping_rule_reached")
            self.assertEqual(_mutate_rec("sr_int0", lambda rf, _: rf.__setitem__("stopping_rule_reached", 0))["reason"], "malformed_stopping_rule_reached")
            self.assertEqual(_mutate_rec("sr_none", lambda rf, _: rf.__setitem__("stopping_rule_reached", None))["reason"], "malformed_stopping_rule_reached")
            self.assertIn("stopping_rule", _mutate_rec("sr_true", lambda rf, _: rf.__setitem__("stopping_rule_reached", True))["reason"])
            self.assertEqual(_mutate_rec("pr_miss", lambda rf, _: rf.pop("prior_rejects", None))["reason"], "missing_prior_rejects")
            self.assertEqual(_mutate_rec("pr_none", lambda rf, _: rf.__setitem__("prior_rejects", None))["reason"], "malformed_prior_rejects")
            self.assertEqual(_mutate_rec("pr_str", lambda rf, _: rf.__setitem__("prior_rejects", "bad"))["reason"], "malformed_prior_rejects")
            self.assertIn("stopping_rule", _mutate_rec("pr_3", lambda rf, _: rf.__setitem__("prior_rejects", 3))["reason"])
            self.assertEqual(_mutate_rec("it_miss", lambda rf, _: rf.pop("iteration", None))["reason"], "missing_iteration")
            self.assertEqual(_mutate_rec("it_zero", lambda rf, _: rf.__setitem__("iteration", 0))["reason"], "malformed_iteration")
            self.assertIn("stopping_rule", _mutate_rec("it_4", lambda rf, _: rf.__setitem__("iteration", 4))["reason"])

            # 9. judge_calls.jsonl: missing, empty, 4x {"ok": 0}, latest not passing, AND each of 4 bound fields individually mutated!
            dm = _make_valid_receipt("del_log")
            (dm / "judge_calls.jsonl").unlink()
            self.assertEqual(visual_judge.verify_visual_judge_receipt(dm, domain_id="weapon_hd", model_bins=[mb])["reason"], "missing_judge_calls_log")

            dm = _make_valid_receipt("empty_log")
            (dm / "judge_calls.jsonl").write_text("", encoding="utf-8")
            self.assertEqual(visual_judge.verify_visual_judge_receipt(dm, domain_id="weapon_hd", model_bins=[mb])["reason"], "empty_judge_calls_log")

            dm = _make_valid_receipt("zero_log")
            (dm / "judge_calls.jsonl").write_text('{"ok": 0}\n{"ok": 0}\n{"ok": 0}\n{"ok": 0}\n', encoding="utf-8")
            self.assertIn("stopping_rule", visual_judge.verify_visual_judge_receipt(dm, domain_id="weapon_hd", model_bins=[mb])["reason"])

            dm = _make_valid_receipt("latest_fail_log")
            entry_ok = json.loads((dm / "judge_calls.jsonl").read_text(encoding="utf-8").splitlines()[0])
            entry_fail = dict(entry_ok, ok=False)
            (dm / "judge_calls.jsonl").write_text(json.dumps(entry_fail) + "\n", encoding="utf-8")
            self.assertEqual(visual_judge.verify_visual_judge_receipt(dm, domain_id="weapon_hd", model_bins=[mb])["reason"], "judge_calls_latest_not_passing")

            for bad_field, bad_val in (
                ("model_sha256", "0" * 64),
                ("domain_id", "armour_tweak"),
                ("judge_backend", "claudeAgent/claude-fable-5-2"),
                ("tier", "Reject"),
            ):
                dm = _make_valid_receipt(f"log_bind_{bad_field}")
                e = json.loads((dm / "judge_calls.jsonl").read_text(encoding="utf-8").splitlines()[0])
                e[bad_field] = bad_val
                (dm / "judge_calls.jsonl").write_text(json.dumps(e) + "\n", encoding="utf-8")
                vr = visual_judge.verify_visual_judge_receipt(dm, domain_id="weapon_hd", model_bins=[mb])
                self.assertEqual(vr["reason"], "judge_calls_receipt_mismatch", (bad_field, vr))

            # 10. noul typing & disqualification
            self.assertEqual(_mutate_rec("noul_list", lambda rf, _: rf.__setitem__("noul", []))["reason"], "malformed_noul_not_object")
            self.assertIn("malformed_noul_value", _mutate_rec("noul_int0", lambda rf, _: rf.__setitem__("noul", {"x": 0}))["reason"])
            self.assertEqual(_mutate_rec("noul_true", lambda rf, _: rf.__setitem__("noul", {"melted": True}))["reason"], "noul_disqualified")

            # 11. pairwise_ab missing, ok=False, insufficient runs, and forged ok=True with losing runs
            self.assertEqual(_mutate_rec("pw_none", lambda rf, _: rf.__setitem__("pairwise_ab", None))["reason"], "pairwise_ab_loss_or_missing")
            self.assertEqual(_mutate_rec("pw_short", lambda rf, _: rf.__setitem__("pairwise_ab", {"ok": True, "mode": "candidate", "runs": [{"run": 1, "candidate_side": "A", "winner": "A_better"}]}))["reason"], "pairwise_ab_missing_or_insufficient_runs")
            self.assertIn("pairwise_ab_reeval_failed", _mutate_rec("pw_forged", lambda rf, _: rf.__setitem__("pairwise_ab", {"ok": True, "mode": "candidate", "runs": [{"run": 1, "candidate_side": "A", "winner": "B_better"}, {"run": 2, "candidate_side": "B", "winner": "A_better"}, {"run": 3, "candidate_side": "A", "winner": "B_better"}]}))["reason"])

            # profiles, prompts & estimator support image_generator_subagent
            from asset_forge import estimator, profiles, prompts
            self.assertEqual(profiles.resolve_profile("boss_hd_static")["concept_engine"], "image_generator_subagent")
            self.assertIn("image_generator_subagent", prompts.RGB_ONLY_MODELS)
            self.assertEqual(estimator.PROVIDER_UNIT_USD.get("image_generator_subagent"), 0.0)

    def test_28_gate2_hardening_and_new_helpers(self) -> None:
        """Gate 2 hardening: judge_calls image-hash binding, owner reset preservation, gallery pack-model priority,
        build_loft_relief validation, render_native_lair missing-boss fail-closed, and HUD title preservation.
        """
        from asset_forge import armour_tweak_v4, gallery, native_renderer, ui_native, visual_judge, workflow as WF

        # 1. build_loft_relief validation & happy path (including coplanar cap ring)
        att = armour_tweak_v4.build_loft_relief(
            [(0, 0, 0, 12, 10), (0, 0, 8, 8, 6), (0, 0, 8, 0, 0)],
            [32768, 32780],
            sides=6,
            axis=2,
            vertex_skin=5,
        )
        self.assertGreater(len(att["faces"]), 0)
        self.assertEqual(att["vertex_skin"], 5)
        with self.assertRaises(ValueError):
            armour_tweak_v4.build_loft_relief([(0, 0, 0, 5, 5)], [100])
        with self.assertRaises(ValueError):
            armour_tweak_v4.build_loft_relief([(0, 0, 0, 5, 5), (0, 10, 0, 0, 0)], [])
        with self.assertRaises(ValueError):
            armour_tweak_v4.build_loft_relief([(0, 0, 0, 5, 5), (0, 10, 0, 0, 0)], [100], sides=2)

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            # 2. HUD preserves '[' in title without silent truncation
            hud_res = ui_native.build_deterministic_hud_widget(
                td_p / "hud",
                title="Sanctuary [Tier 2] Boss",
                boss_name="Test Boss",
                hp_current=500,
                hp_max=1000,
            )
            self.assertTrue(hud_res["ok"])
            self.assertEqual(hud_res["title"], "Sanctuary [Tier 2] Boss")

            # 3. render_native_lair fails closed if boss_model_bin is passed but missing (when renderer exists)
            dummy_chunk = td_p / "chunk.bin"
            dummy_chunk.write_bytes(b"chunk")
            lair_res = native_renderer.render_native_lair(
                [dummy_chunk],
                td_p / "lair_out",
                boss_model_bin=td_p / "does_not_exist_boss.bin",
            )
            self.assertFalse(lair_res["ok"])
            self.assertIn(lair_res["status"], ("missing_boss_model_bin", "unverified_no_renderer"))

            # 4. judge_calls.jsonl MUST bind native_render_sha256s (critical for 2D/UI/media domains with empty model_bins)
            ui_dir = td_p / "ui_asset"
            ui_dir.mkdir()
            rp = ui_dir / "widget.png"
            rp.write_bytes(b"PNG_FAKE_BYTES_V1")
            rec = visual_judge.write_visual_judge_receipt(
                ui_dir,
                domain_id="ui_interface",
                model_bins=[],
                native_renders={"widget": rp},
                judge_backend="antigravity/gemini-4-neon",
                calibration_id="cal-test",
                calibration_status="calibrated_owner_pilot",
                tier="Strong",
                scores={"geometry": 4, "paint": 4, "material": 4, "appeal": 4},
                noul={"melted_geometry": False, "camo_speckle": False, "floating_halo": False, "clipping": False},
                renderer_mode="deterministic_osrs_widget_2d",
            )
            self.assertTrue(rec["ok"])
            self.assertTrue(visual_judge.verify_visual_judge_receipt(ui_dir, domain_id="ui_interface", model_bins=[])["ok"])
            # Mutate native_render_sha256s inside judge_calls.jsonl -> MUST fail closed!
            jlog = ui_dir / "judge_calls.jsonl"
            entry = json.loads(jlog.read_text(encoding="utf-8").splitlines()[-1])
            self.assertIn("native_render_sha256s", entry)
            entry["native_render_sha256s"]["widget"] = "0" * 64
            jlog.write_text(json.dumps(entry) + "\n", encoding="utf-8")
            self.assertEqual(
                visual_judge.verify_visual_judge_receipt(ui_dir, domain_id="ui_interface", model_bins=[])["reason"],
                "judge_calls_receipt_mismatch",
            )

            # 5. Non-destructive owner_reset_reason: strict mode still blocks >=3 historical rejects, owner-direct honors reset
            reset_dir = td_p / "reset_asset"
            reset_dir.mkdir()
            rp2 = reset_dir / "card.png"
            rp2.write_bytes(b"PNG_CARD")
            for _ in range(3):
                visual_judge.write_visual_judge_receipt(
                    reset_dir,
                    domain_id="object_furniture",
                    model_bins=[dummy_chunk],
                    native_renders={"card": rp2},
                    judge_backend="antigravity/gemini-4-neon",
                    calibration_id="cal-test",
                    calibration_status="failed_owner_pilot_checkpoint_required",
                    tier="Reject",
                    scores={"geometry": 1, "paint": 1, "material": 1, "appeal": 1},
                    noul={"melted_geometry": True, "camo_speckle": False, "floating_halo": False, "clipping": False},
                    renderer_mode="native_rev239_arena_view",
                )
            rec_reset = visual_judge.write_visual_judge_receipt(
                reset_dir,
                domain_id="object_furniture",
                model_bins=[dummy_chunk],
                native_renders={"card": rp2},
                judge_backend="antigravity/gemini-4-neon",
                calibration_id="cal-test",
                calibration_status="calibrated_owner_pilot",
                tier="Strong",
                scores={"geometry": 4, "paint": 4, "material": 4, "appeal": 4},
                noul={"melted_geometry": False, "camo_speckle": False, "floating_halo": False, "clipping": False},
                renderer_mode="native_rev239_arena_view",
                owner_reset_reason="Owner-directed rebuild after Gate 2 checkpoint",
            )
            self.assertTrue(rec_reset["ok"])
            self.assertEqual(rec_reset["total_historical_rejects"], 3)
            self.assertEqual(rec_reset["prior_rejects"], 0)
            self.assertEqual(
                visual_judge.verify_visual_judge_receipt(
                    reset_dir, domain_id="object_furniture", model_bins=[dummy_chunk], allow_owner_direct_calibration=False
                )["reason"],
                "stopping_rule_max_3_auto_rejects_exceeded",
            )
            self.assertTrue(
                visual_judge.verify_visual_judge_receipt(
                    reset_dir, domain_id="object_furniture", model_bins=[dummy_chunk], allow_owner_direct_calibration=True
                )["ok"]
            )

            # 6. gallery.py prioritizes tsps-pack/models/*.bin over stale top-level *.bin
            suite = td_p / "suite"
            adir = suite / "06a_lair"
            pmods = adir / "tsps-pack" / "models"
            pmods.mkdir(parents=True)
            stale_top = adir / "stale_v1.bin"
            stale_top.write_bytes(b"STALE_V1")
            c0 = pmods / "chunk_00.bin"
            c1 = pmods / "chunk_01.bin"
            c0.write_bytes(b"CHUNK_00")
            c1.write_bytes(b"CHUNK_01")
            lcard = adir / "lair_card.png"
            lcard.write_bytes(b"LAIR_PNG")
            visual_judge.write_visual_judge_receipt(
                adir,
                domain_id="object_furniture",
                model_bins=[c0, c1],
                native_renders={"card": lcard},
                judge_backend="antigravity/gemini-4-neon",
                calibration_id="cal-test",
                calibration_status="calibrated_owner_pilot",
                tier="Strong",
                scores={"geometry": 4, "paint": 4, "material": 4, "appeal": 4},
                noul={"melted_geometry": False, "camo_speckle": False, "floating_halo": False, "clipping": False},
                renderer_mode="native_rev239_arena_view",
            )
            wf = WF.create_workflow(
                domain_id="object_furniture",
                asset_name="Pack Priority Lair",
                workspace_dir=adir,
            )
            wf.setdefault("config", {})["board_role"] = "domain_proof"
            wf["status"] = "completed"
            WF.save_workflow(wf)
            g_res = gallery.render_gallery_index(
                suite,
                suite / "index.html",
                enforce_visual_judge=True,
                allow_owner_direct_calibration=True,
            )
            self.assertEqual(g_res["count"], 1, g_res)
            self.assertEqual(len(g_res.get("blocked_assets") or []), 0, g_res)

            # 7. a22_rig_builder._assign_exact_255_weights MUST be strictly invariant to vertex order (no x_span shadowing!)
            import numpy as np
            from asset_forge import a22_rig_builder, image_ops, osrs_renderer
            V_ord = np.array([
                [0.0, -360.0, 0.0],    # head vertex first (u_y > 0.80)
                [25.0, -350.0, 0.0],   # head side vertex
                [-30.0, -40.0, 0.0],   # right leg vertex (u_y < 0.40)
                [30.0, -40.0, 0.0],    # left leg vertex
                [0.0, -200.0, 0.0],    # torso center
                [-120.0, -240.0, 0.0], # right arm
                [120.0, -240.0, 0.0],  # left arm
                [0.0, 0.0, 0.0],       # ground foot
            ], dtype=np.float64)
            bp_ord, _, _, _ = a22_rig_builder._build_bone_rest_positions(V_ord, bone_count=48)
            w_fwd, _ = a22_rig_builder._assign_exact_255_weights(V_ord, bp_ord)
            rev_idx = np.arange(len(V_ord))[::-1]
            w_rev, _ = a22_rig_builder._assign_exact_255_weights(V_ord[rev_idx], bp_ord)
            for orig_i in range(len(V_ord)):
                rev_pos = len(V_ord) - 1 - orig_i
                self.assertEqual(w_fwd[orig_i], w_rev[rev_pos], f"Vertex-order weight mismatch at v={orig_i}!")

            # 8. osrs_renderer backface_cull=True culls reversed-winding triangles cleanly
            tri_m = {
                "vertices": [(-60, -100, 0), (60, -100, 0), (0, -200, 0)],
                "faces": [(0, 2, 1)],  # reversed winding
                "colors": [20000],
            }
            img_nocull = osrs_renderer.render_model_array(tri_m, width=96, height=96, yaw_deg=0.0, pitch_deg=0.0, backface_cull=False)
            img_cull = osrs_renderer.render_model_array(tri_m, width=96, height=96, yaw_deg=0.0, pitch_deg=0.0, backface_cull=True)
            self.assertNotEqual(int(np.abs(img_nocull.astype(int) - img_cull.astype(int)).sum()), 0)

            # 9. verify_icon_36x32 accepts upright unclipped narrow icon (axis_fill >= 0.78, diag >= 0.64) and rejects clipped border
            from PIL import Image
            ic_ok = Image.new("RGBA", (36, 32), (0, 0, 0, 0))
            for y in range(2, 30):
                for x in range(11, 25):
                    ic_ok.putpixel((x, y), (0, 0, 0, 255) if (x in (11, 24) or y in (2, 29)) else (180, 140, 80, 255))
            ic_ok_p = td_p / "upright_ok.png"
            ic_ok.save(ic_ok_p)
            v_ok = image_ops.verify_icon_36x32(ic_ok_p)
            self.assertTrue(v_ok["ok"], v_ok)
            ic_semi = ic_ok.copy()
            ic_semi.putpixel((11, 2), (180, 140, 80, 128))  # semi-transparent halo -> MUST fail closed!
            ic_semi_p = td_p / "semitransparent.png"
            ic_semi.save(ic_semi_p)
            v_semi = image_ops.verify_icon_36x32(ic_semi_p)
            self.assertFalse(v_semi["ok"], v_semi)

    def test_29_full_goal_run_tooling(self) -> None:
        """Forge v4.0 full-goal-run tooling: hash-bound judge ticket ledger (verbatim, append-only, lower-median,
        idempotent seal), vertex-animated VFX frame exporter, lair architecture kit + world-AO chunk exporter,
        shared CAD weapon kit, dense-zone Taubin smoothing + pose `scale_xyz`, A22 mount validation / rest
        skeleton helpers, high-rev donor export isolation status, and the 7 new MCP tools."""
        import math

        import numpy as np

        from asset_forge import a22_rig_builder, crisp_mesh_ops as OPS, crisp_osrs_pipeline as CP, highrev_porter, judge_ledger as JL
        from asset_forge import lair_kit_builder as LKB, osrs_codec, vfx_spotanim_builder as VFX
        _srv = _load_forge_mcp_server()
        TOOLS, dispatch_tool = _srv.TOOLS, _srv.dispatch_tool

        names = {t["name"] for t in TOOLS}
        for nm in ("open_judge_ticket", "close_judge_ticket", "cancel_judge_ticket", "seal_asset_visual", "export_a22_posed_frame",
                   "write_a22_route2_animation", "export_highrev_donor", "encode_slide_reel"):
            self.assertIn(nm, names)
        rig_schema = next(t for t in TOOLS if t["name"] == "rig_and_animate_a22")["inputSchema"]["properties"]
        self.assertEqual(rig_schema["weapon_mount"]["enum"], ["regrip", "as_authored"])

        def good_single(tier="Strong", clipping=False):
            return {"verdict": "PASS", "tier": tier, "scores": {"geometry": 4, "paint": 4, "material": 3, "appeal": 4},
                    "noul": {"melted_geometry": False, "camo_speckle": False, "floating_halo": False, "clipping": clipping}, "rationale": "r"}

        def good_pair(winner, a_tier="Strong", b_tier="Usable"):
            sc = {"geometry": 4, "paint": 4, "material": 4, "appeal": 4}
            nl = {"melted_geometry": False, "camo_speckle": False, "floating_halo": False, "clipping": False}
            return {"winner": winner, "option_a_tier": a_tier, "option_a_scores": sc, "option_a_noul": nl,
                    "option_b_tier": b_tier, "option_b_scores": sc, "option_b_noul": nl, "rationale": "r"}

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            # ---- 1. judge ledger: ticket binds bytes; close is verbatim, schema-checked, never overwrites ----
            adir = tdp / "asset"
            adir.mkdir()
            card = adir / "card.png"
            Image.new("RGB", (64, 48), (90, 80, 110)).save(card)
            opp = tdp / "opp.png"
            Image.new("RGB", (64, 48), (40, 90, 60)).save(opp)
            self.assertEqual(JL.open_judge_ticket(adir, adir / "missing.png")["status"], "missing_image")
            self.assertEqual(JL.open_judge_ticket(adir, card, mode="pairwise_ab", candidate_side="C", opponent_image=opp)["status"], "invalid_candidate_side")
            t1 = JL.open_judge_ticket(adir, card)
            self.assertTrue(t1["ok"])
            self.assertEqual(t1["run"], 1)
            self.assertEqual(JL.close_judge_ticket(adir, t1["ticket_id"], thread_id="", verbatim_output=good_single())["status"], "missing_thread_id")
            self.assertEqual(JL.close_judge_ticket(adir, t1["ticket_id"], thread_id="thr-1", verbatim_output="not json at all")["status"], "verbatim_output_not_json")
            self.assertEqual(JL.close_judge_ticket(adir, t1["ticket_id"], thread_id="thr-1", verbatim_output={"tier": "Great"})["status"], "invalid_judge_schema")
            raw_text = "Here is my verdict:\n```json\n" + json.dumps(good_single("Close")) + "\n```"
            c1 = JL.close_judge_ticket(adir, t1["ticket_id"], thread_id="thr-1", verbatim_output=raw_text)
            self.assertTrue(c1["ok"], c1)
            self.assertEqual(c1["run"]["verbatim_text"], raw_text)  # stored byte-for-byte
            self.assertEqual(c1["run"]["image_sha256"], t1["image_sha256"])
            self.assertEqual(JL.close_judge_ticket(adir, t1["ticket_id"], thread_id="thr-1", verbatim_output=good_single())["status"], "ticket_already_closed")
            # a ticket whose image changes before the judge returns can NOT be closed, but can be cancelled with a reason
            t2 = JL.open_judge_ticket(adir, card)
            self.assertEqual(t2["run"], 2)
            Image.new("RGB", (64, 48), (10, 10, 10)).save(card)
            self.assertEqual(JL.close_judge_ticket(adir, t2["ticket_id"], thread_id="thr-2", verbatim_output=good_single())["status"], "image_changed_since_ticket")
            self.assertEqual(JL.cancel_judge_ticket(adir, t2["ticket_id"], reason="")["status"], "missing_reason")
            self.assertTrue(JL.cancel_judge_ticket(adir, t2["ticket_id"], reason="render rebuilt")["ok"])
            self.assertEqual(JL.cancel_judge_ticket(adir, t1["ticket_id"], reason="x")["status"], "ticket_not_open:closed")
            # runs are filtered by the CURRENT render hash: the old run no longer counts for the rebuilt card
            self.assertEqual(len(JL.load_runs(adir, "primary")), 1)
            self.assertEqual(len(JL.load_runs(adir, "primary", image_sha256=JL._sha256_file(card))), 0)
            seal0 = JL.seal_asset(adir, domain_id="object_furniture", model_bins=[], native_renders={"primary_blind_card": card},
                                  renderer_mode="native_rev239_arena_view", calibration_id="cal", calibration_status="failed_owner_pilot_checkpoint_required")
            self.assertEqual(seal0["status"], "no_judge_runs_for_current_render")

            # ---- 2. pairwise: blind copies staged per side, lower-median tier, idempotent seal ----
            bdir = tdp / "weapon"
            bdir.mkdir()
            wcard = bdir / "w.png"
            Image.new("RGB", (64, 48), (120, 60, 160)).save(wcard)
            tiers = [("A", "A_better", "Strong", "Usable"), ("B", "B_better", "Usable", "Close"), ("A", "A_better", "Usable", "Reject")]
            for i, (side, winner, at, bt) in enumerate(tiers, start=1):
                tk = JL.open_judge_ticket(bdir, wcard, mode="pairwise_ab", candidate_side=side, opponent_image=opp, opponent_label="baseline")
                self.assertEqual(tk["run"], i)
                cand_copy = Path(tk["blind_option_a"] if side == "A" else tk["blind_option_b"])
                self.assertEqual(JL._sha256_file(cand_copy), JL._sha256_file(wcard))
                self.assertTrue(JL.close_judge_ticket(bdir, tk["ticket_id"], thread_id=f"thr-w{i}", verbatim_output=good_pair(winner, at, bt))["ok"])
            agg = JL.aggregate_runs(JL.load_runs(bdir, "primary"))
            self.assertEqual([r["winner"] for r in agg["pairwise_runs"]], ["A_better", "B_better", "A_better"])
            self.assertEqual(agg["tier"], "Close")  # candidate-side tiers Strong / Close / Usable -> median Close
            self.assertEqual(JL.aggregate_runs(JL.load_runs(bdir, "primary")[:2])["tier"], "Close")       # {Strong, Close}: split verdict is not rounded up
            self.assertEqual(JL.aggregate_runs(JL.load_runs(bdir, "primary")[::2])["tier"], "Usable")     # {Strong, Usable} -> lower median
            kw = dict(domain_id="weapon_hd", model_bins=[], native_renders={"primary_blind_card": wcard}, renderer_mode="native_rev239_w1b_lab",
                      calibration_id="cal", calibration_status="calibrated_owner_pilot", notes="n")
            s1 = JL.seal_asset(bdir, **kw)
            self.assertEqual(s1["status"], "sealed")
            self.assertTrue(s1["receipt"]["ok"], s1["receipt"])
            self.assertEqual(s1["receipt"]["pairwise_ab"]["wins"], 3)
            n_lines = len((bdir / "judge_calls.jsonl").read_text(encoding="utf-8").splitlines())
            s2 = JL.seal_asset(bdir, **kw)
            self.assertEqual(s2["status"], "already_sealed")
            self.assertEqual(len((bdir / "judge_calls.jsonl").read_text(encoding="utf-8").splitlines()), n_lines)  # re-seal burns no iteration
            self.assertEqual(JL.ledger_reject_count(bdir), 0)
            # parity runs never gate but are summarised honestly (a loss stays a loss)
            for i, (side, winner) in enumerate((("B", "A_better"), ("A", "A_better"), ("B", "A_better")), start=1):
                tk = JL.open_judge_ticket(bdir, wcard, mode="pairwise_ab", purpose="parity:bench", pw_mode="parity", candidate_side=side,
                                          opponent_image=opp, opponent_label="benchmark")
                self.assertTrue(JL.close_judge_ticket(bdir, tk["ticket_id"], thread_id=f"thr-p{i}", verbatim_output=good_pair(winner))["ok"])
            par = JL.summarize_parity(bdir, "bench", wcard)
            self.assertEqual((par["wins"], par["losses"], par["status"]), (1, 2, "pairwise_loss"))
            # MCP dispatch of the ledger tools
            mt = dispatch_tool("open_judge_ticket", {"asset_dir": str(bdir), "image_path": str(wcard), "purpose": "parity:other", "mode": "pairwise_ab",
                                                      "candidate_side": "A", "opponent_image": str(opp)})
            self.assertTrue(mt["ok"])
            self.assertTrue(dispatch_tool("cancel_judge_ticket", {"asset_dir": str(bdir), "ticket_id": mt["ticket_id"], "reason": "test"})["ok"])

            # ---- 3. noul reject is recorded as a reject (ledger counts it) ----
            cdir = tdp / "prop"
            cdir.mkdir()
            pcard = cdir / "p.png"
            Image.new("RGB", (64, 48), (70, 70, 70)).save(pcard)
            tk = JL.open_judge_ticket(cdir, pcard)
            self.assertTrue(JL.close_judge_ticket(cdir, tk["ticket_id"], thread_id="thr-c", verbatim_output=good_single("Close", clipping=True))["ok"])
            sr = JL.seal_asset(cdir, domain_id="object_furniture", model_bins=[], native_renders={"primary_blind_card": pcard},
                               renderer_mode="native_rev239_arena_view", calibration_id="cal", calibration_status="failed_owner_pilot_checkpoint_required")
            self.assertFalse(sr["receipt"]["ok"])
            self.assertEqual(JL.ledger_reject_count(cdir), 1)

            # ---- 4. lair architecture kit: every helper appends closed shells; exporter audits 0/0/0 without Blender ----
            cb = LKB.ClosedChunkBuilder("kit")
            n_stones = cb.add_flagstone_field(-200, -200, 200, 200, -40, 8, 4, 4, mats=[0, 1], keep=lambda x, y: math.hypot(x, y) > 100)
            self.assertTrue(0 < n_stones < 16)
            cb.add_lancet_window(0, 300, 40, 90, 260, frame_mat=1, glow_mat=2)
            cb.add_lantern(300, 0, 400, metal_mat=1, glow_mat=2)
            cb.add_ngon_tier(0, 0, 8, 30, 150, 140, 8, mat=0, top_mat=1, bevel=4)
            cb.add_pointed_arch(-300, 0, 100, 200, 180, thick=20, depth=40, mat=0)
            cur = cb.mark()
            cb.add_tube([(0, 0, 0, 6), (0, 0, 60, 5), (20, 0, 110, 3)], 1, sides=5)
            cb.place(cur, rot_z_deg=90.0, translate=(500.0, 0.0, 0.0))
            self.assertAlmostEqual(cb.V[-1][0], 500.0, delta=30.0)
            arch = LKB.ClosedChunkBuilder.pointed_arch_points(200.0, 180.0, 6)
            self.assertAlmostEqual(max(v for _, v in arch), 180.0, places=3)
            # a shell built with reversed winding is flipped outward
            rev = LKB.ClosedChunkBuilder("rev")
            ring = lambda z: [(10 * math.cos(-2 * math.pi * i / 6), 10 * math.sin(-2 * math.pi * i / 6), z) for i in range(6)]
            rev.add_shell([ring(0.0), ring(20.0)], [0], cap_start=0, cap_end=0)
            Vr, Fr = np.array(rev.V), np.array(rev.F)
            vol = sum(float(np.dot(Vr[a], np.cross(Vr[b], Vr[c]))) for a, b, c in Fr) / 6.0
            self.assertGreater(vol, 0.0)
            pals = [[(0, 0, 50), (0, 0, 40), (0, 0, 30), (0, 0, 20)], [(0, 0, 100), (0, 0, 80)], [(7, 5, 110)]]
            summ = LKB.export_chunks_world_ao([cb, rev], pals, tdp / "lair", use_blender_ao=False, rear_l_floor=24)
            self.assertTrue(summ["ok"], summ)
            self.assertFalse(summ["unified_world_ao"])
            self.assertEqual(summ["chunk_count"], 2)
            self.assertGreaterEqual(summ["min_L"], 24)  # anti-crush floor applied to every tone
            for c in summ["chunks"]:
                self.assertEqual((c["open_edges"], c["nonmanifold_edges"], c["degenerate_faces"]), (0, 0, 0))
            m0 = osrs_codec.decode_model(Path(summ["chunks"][0]["bin"]).read_bytes())
            self.assertLess(min(v[1] for v in m0["vertices"]), -300)  # game z-up became OSRS -y (the lantern hangs at z ~ 400)

            # ---- 5. VFX exporter: identical topology in every frame, real vertex motion, zero face textures ----
            def frame(fi: int, n: int):
                fb = LKB.ClosedChunkBuilder(f"f{fi}")
                r = 20.0 + 8.0 * fi
                fb.add_shell([[(r * math.cos(2 * math.pi * i / 8), r * math.sin(2 * math.pi * i / 8), z) for i in range(8)] for z in (0.0, 30.0 + 4.0 * fi)],
                             [0], cap_start=0, cap_end=1, flat=1)
                for k in range(len(fb.F)):
                    fb.ALPHA[k] = 40 * fi
                return fb

            vrep = VFX.export_vfx_frames(frame, 4, tdp / "vfx", name="burst", colour_table=[LKB.pack_hsl(49, 5, 60), LKB.pack_hsl(8, 5, 110)])
            self.assertTrue(vrep["ok"], vrep["checks"])
            self.assertEqual(len(list((tdp / "vfx" / "frames").glob("frame_*.bin"))), 4)
            f0 = osrs_codec.decode_model((tdp / "vfx" / "frames" / "frame_00.bin").read_bytes())
            f3 = osrs_codec.decode_model((tdp / "vfx" / "frames" / "frame_03.bin").read_bytes())
            self.assertEqual(f0["faces"], f3["faces"])  # same face indices: vertex animation only
            self.assertNotEqual(f0["vertices"], f3["vertices"])
            self.assertTrue(f3.get("face_textures") is None or all(t is None or t < 0 for t in f3["face_textures"]))

            def bad_frame(fi: int, n: int):
                fb = frame(fi, n)
                if fi == 2:
                    fb.add_ngon_tier(0, 0, 0, 5, 3, 2, 4, mat=0)  # extra geometry in one frame breaks the contract
                return fb

            self.assertFalse(VFX.export_vfx_frames(bad_frame, 4, tdp / "vfx_bad", name="bad", colour_table=[0, 1])["checks"]["identical_topology_all_frames"])

            # ---- 6. dense-zone Taubin smoothing + pose scale_xyz keep topology and leave the rest untouched ----
            g = np.linspace(-1.0, 1.0, 21)
            X, Y = np.meshgrid(g, g, indexing="ij")
            rng = np.random.default_rng(3)
            Vg = np.stack([X.ravel(), Y.ravel(), 0.02 * rng.standard_normal(X.size)], axis=1)
            idx = np.arange(X.size).reshape(21, 21)
            Fg = np.array([[idx[i, j], idx[i + 1, j], idx[i + 1, j + 1]] for i in range(20) for j in range(20)]
                          + [[idx[i, j], idx[i + 1, j + 1], idx[i, j + 1]] for i in range(20) for j in range(20)])
            Vs = CP.taubin_smooth_zones(Vg, Fg, [{"x_min": 0.3, "iters": 20, "feather": 0.0}])
            self.assertEqual(Vs.shape, Vg.shape)
            inside, outside = Vg[:, 0] > 0.45, Vg[:, 0] < 0.2
            self.assertLess(float(np.abs(Vs[inside, 2]).mean()), 0.6 * float(np.abs(Vg[inside, 2]).mean()))  # relief removed in the zone
            self.assertTrue(np.allclose(Vs[outside], Vg[outside]))                                             # nothing moved outside it
            Vx = CP._apply_pose_transforms(Vg, [{"pivot": [1.0, 0.0, 0.0], "zone": {"x_min": 0.5}, "falloff": 0.001, "scale_xyz": [0.5, 1.0, 1.0]}])
            self.assertAlmostEqual(float(Vx[:, 0].max()), 1.0, places=6)
            self.assertLess(float(np.ptp(Vx[Vg[:, 0] > 0.6, 0])), 0.6 * float(np.ptp(Vg[Vg[:, 0] > 0.6, 0])))

            # ---- 7. shared CAD weapon kit: closed shells, hand transform shapes, zero-degenerate quantizer ----
            sys.path.insert(0, str(FORGE_ROOT / "blender_templates"))
            import forge_cad_kit as FCK

            pb = FCK.PartBuilder()
            pb.add_loft([FCK.star_ring(h, 5.0, 3.0) for h in (10.0, 60.0, 120.0)], [[1, 2] * 4, [1, 2] * 4], cap_start=1, cap_end=2, name="haft")
            pb.add_tube([(0, 150, 0, 4, 3), (10, 170, 0, 3, 2), (25, 180, 0, 2, 1.5)], 4, [[3, 3, 3, 3]] * 2, cap_start=3, cap_end=3, tip_pt=(34, 184, 0), name="horn")
            pb.add_stud((6, 100, 0), (1, 0, 0), 2.6, 3.4, 4, 4, 5, name="stud")
            Vk, Fk, Ck, FLk = pb.arrays()
            self.assertEqual([n for n, _, _ in pb.shells], ["haft", "horn", "stud"])
            _, _, ec = OPS._edge_counts(Fk)
            self.assertEqual((int((ec == 1).sum()), int((ec > 2).sum())), (0, 0))
            for form in ("male", "female", "ground"):
                self.assertEqual(FCK.transform_2h_to_hand(Vk, form).shape, Vk.shape)
            self.assertAlmostEqual(float(FCK.transform_2h_to_hand(Vk, "ground")[:, 1].max()), 0.0, places=6)  # ground form rests on y = 0
            with self.assertRaises(ValueError):
                FCK.transform_2h_to_hand(Vk, "mounted")
            tiny = np.array([[0.0, 0.0, 0.0], [0.2, 0.0, 0.0], [0.0, 0.3, 0.0], [5.0, 5.0, 5.0]])
            Vq, qrep = FCK.quantize_safe_pure(tiny, np.array([[0, 1, 2], [0, 2, 3]]))
            self.assertEqual(qrep["degenerate_left"], 0)
            self.assertGreater(qrep["nudges"], 0)

            # ---- 7b. slide reel: caption leak lint + software-frame refusal happen BEFORE any encoding ----
            from asset_forge import showcase_reel

            self.assertTrue(showcase_reel.lint_reel_text(["Vigil of the Pale Lantern", "Native rev-239 Fortis | 6,272 tris | 35.4 KB SAFE"])["ok"])
            for leak in ("Boss - Strong (4/5)", "Tier: Close", "Fresh judge verdict PASS", "3-0 wins vs baseline", "scores 4, 4, 3, 4"):
                self.assertFalse(showcase_reel.lint_reel_text([leak])["ok"], leak)
            slide_png = tdp / "native_card.png"
            Image.new("RGB", (320, 200), (60, 50, 80)).save(slide_png)
            r_leak = showcase_reel.encode_slide_reel([{"image": str(slide_png), "title": "Boss (Strong tier)", "subtitle": "", "seconds": 0.2}], tdp / "leak.mp4")
            self.assertEqual(r_leak["status"], "caption_leaks_verdict_vocabulary")
            r_soft = showcase_reel.encode_slide_reel([{"image": str(slide_png), "title": "Boss", "subtitle": "", "seconds": 0.2, "source": "software_render"}], tdp / "soft.mp4")
            self.assertEqual(r_soft["status"], "refused_software_or_diagnostic_frames")
            r_miss = showcase_reel.encode_slide_reel([{"image": str(tdp / "nope.png"), "title": "Boss", "subtitle": "", "seconds": 0.2}], tdp / "miss.mp4")
            self.assertEqual(r_miss["status"], "missing_slide_images")
            self.assertEqual(showcase_reel.render_slide(slide_png, "Title", "Sub").size, (1280, 840))
            self.assertEqual(showcase_reel.extract_contact_sheet(tdp / "x.mp4", tdp / "s.png", [0.1, 0.2])["status"] in ("need_exactly_4_timestamps", "needs_ffmpeg"), True)

            # ---- 7c. bank readability: a dark icon melts into #3E3529 and fails; a bright one passes ----
            from asset_forge import image_ops

            def icon(rgb):
                im = Image.new("RGBA", (36, 32), (0, 0, 0, 0))
                d = ImageDraw.Draw(im)
                d.rectangle([6, 6, 29, 25], fill=(0, 0, 0, 255))
                d.rectangle([7, 7, 28, 24], fill=rgb + (255,))
                return im

            dark_p, bright_p = tdp / "dark_icon.png", tdp / "bright_icon.png"
            icon((70, 58, 78)).save(dark_p)
            icon((196, 190, 206)).save(bright_p)
            rd, rb = image_ops.check_icon_bank_readability(dark_p), image_ops.check_icon_bank_readability(bright_p)
            self.assertFalse(rd["ok"], rd)
            self.assertLess(rd["median_contrast_vs_bank"], 3.0)
            self.assertTrue(rb["ok"], rb)
            self.assertEqual(rb["body_px"], 22 * 18)   # the black outline is not counted as body
            self.assertEqual(image_ops.check_icon_bank_readability(tdp / "none.png")["status"], "missing_icon")
            v_dark = dispatch_tool("verify_icon_36x32", {"icon_png": str(dark_p), "check_bank_readability": True})
            self.assertFalse(v_dark["ok"])
            self.assertIn("bank_readability", v_dark)

            # ---- 8. A22 options + isolation statuses ----
            body = tdp / "body.bin"
            body.write_bytes(osrs_codec.encode_model({"vertices": [[0, 0, 0], [10, 0, 0], [0, -200, 0], [0, 0, 10]], "faces": [[0, 1, 2], [0, 2, 3], [0, 3, 1], [1, 3, 2]],
                                                      "colors": [100] * 4, "render_types": [0] * 4, "priorities": [0] * 4, "alphas": [0] * 4}))
            bad_mount = a22_rig_builder.rig_and_animate_a22(body, tdp / "rig", weapon_mount="glued")
            self.assertFalse(bad_mount["ok"])
            self.assertIn("weapon_mount", bad_mount["error"])
            notsk = tdp / "not_skeleton.json"
            notsk.write_text(json.dumps({"schema": "other"}), encoding="utf-8")
            with self.assertRaises(ValueError):
                a22_rig_builder.load_rest_skeleton(notsk)
            self.assertEqual(a22_rig_builder.export_posed_frame_bin(body, notsk, tdp / "posed.bin")["status"], "missing_bone_weights")
            don = highrev_porter.export_highrev_donor(46185, tdp / "donor.bin", tools_dir=tdp / "no_such_tools")
            self.assertIsNone(don["ok"])
            self.assertEqual(don["status"], "unverified_no_cache")
            self.assertFalse((tdp / "donor.bin").exists())
            self.assertEqual(dispatch_tool("export_highrev_donor", {"model_id": 1, "out_bin": str(tdp / "d2.bin"), "tools_dir": str(tdp / "nope")})["status"], "unverified_no_cache")

        # A22 limb_relative skin weights: on a paper-doll boss whose height is inflated by horns, the legacy H-scaled
        # collars leave the hand on the torso chain; limb_relative puts the hand vertices on forearm / hand bones.
        cells = set()
        for gx in range(-4, 4):
            for gy in range(8, 27):
                cells.add((gx, gy))                      # torso + head column
        for gx in range(-3, -1):
            for gy in range(0, 8):
                cells.add((gx, gy)); cells.add((-gx - 1, gy))   # two legs
        for gx in range(4, 13):
            for gy in range(19, 21):
                cells.add((gx, gy)); cells.add((-gx - 1, gy))   # two arms
        for gy in range(27, 40):
            cells.add((-3, gy)); cells.add((2, gy))      # horns inflate H
        vid: dict[tuple[int, int], int] = {}
        dV: list[tuple[float, float, float]] = []
        dF: list[tuple[int, int, int]] = []
        def _v(ix: int, iy: int) -> int:
            if (ix, iy) not in vid:
                vid[(ix, iy)] = len(dV)
                dV.append((ix * 20.0, -iy * 20.0, 0.0))
            return vid[(ix, iy)]
        for gx, gy in sorted(cells):
            a, b, c, d = _v(gx, gy), _v(gx + 1, gy), _v(gx + 1, gy + 1), _v(gx, gy + 1)
            dF += [(a, b, c), (a, c, d)]
        dVa, dFa = np.asarray(dV, dtype=np.float64), np.asarray(dF, dtype=np.int32)
        hand_r = int(np.argmin(dVa[:, 0])); hand_l = int(np.argmax(dVa[:, 0]))
        doms = {}
        for mode in ("legacy", "limb_relative"):
            bp = a22_rig_builder._build_bone_rest_positions(dVa, bone_count=48)[0]
            wts, prim = a22_rig_builder._assign_exact_255_weights(dVa, bp, F=dFa, limb_weight_mode=mode)
            self.assertTrue(all(sum(w for _, w in wl) == 255 for wl in wts))
            doms[mode] = (int(prim[hand_r]), int(prim[hand_l]))
        self.assertIn(doms["limb_relative"][0], (13, 15))
        self.assertIn(doms["limb_relative"][1], (24, 26))
        self.assertNotIn(doms["legacy"][0], (13, 15))
        rig_schema = next(t for t in TOOLS if "limb_weight_mode" in json.dumps(t))
        self.assertIn("limb_relative", json.dumps(rig_schema))

    def test_30_final_adversarial_hardening(self) -> None:
        """Regression tests for Final Double Adversarial Review blockers (Neon xhigh + Fable medium)."""
        from PIL import Image
        _srv = _load_forge_mcp_server()
        TOOLS, dispatch_tool = _srv.TOOLS, _srv.dispatch_tool
        from asset_forge import gallery, judge_ledger as JL, osrs_codec, visual_judge as VJ

        # 1. Every MCP tool in TOOLS has a valid JSON Schema object (catches verify_icon_36x32 bug).
        allowed_top = {"type", "properties", "required", "description", "additionalProperties"}
        self.assertEqual(len(TOOLS), EXPECTED_MCP_TOOL_COUNT)
        tool_by_name = {}
        for t in TOOLS:
            schema = t["inputSchema"]
            self.assertEqual(schema.get("type"), "object", t["name"])
            self.assertTrue(set(schema.keys()).issubset(allowed_top), (t["name"], set(schema.keys()) - allowed_top))
            props = schema.get("properties")
            self.assertIsInstance(props, dict, t["name"])
            for req in schema.get("required", []):
                self.assertIn(req, props, (t["name"], req))
            tool_by_name[t["name"]] = t
        self.assertIn("check_bank_readability", tool_by_name["verify_icon_36x32"]["inputSchema"]["properties"])
        self.assertIn("primary_purpose", tool_by_name["seal_asset_visual"]["inputSchema"]["properties"])
        self.assertIn("primary_key", tool_by_name["seal_asset_visual"]["inputSchema"]["properties"])

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            mb = tdp / "m.bin"
            mb.write_bytes(osrs_codec.encode_model({
                "vertices": [[0, 0, 0], [32, 0, 0], [0, -32, 0], [0, 0, 32]],
                "faces": [[0, 1, 2], [0, 2, 3], [0, 3, 1], [1, 3, 2]],
                "colors": [4000] * 4,
            }))

            def _mk_png(name: str, rgb: tuple[int, int, int]) -> Path:
                p = tdp / name
                Image.new("RGB", (64, 64), rgb).save(p)
                return p

            pass_json = {
                "verdict": "PASS", "tier": "Strong",
                "scores": {"geometry": 4, "paint": 4, "material": 4, "appeal": 4},
                "noul": {"melted_geometry": False, "camo_speckle": False, "floating_halo": False, "clipping": False},
                "rationale": "clean",
            }
            fail_json = {
                "verdict": "NEEDS_WORK", "tier": "Clearly below",
                "scores": {"geometry": 2, "paint": 2, "material": 2, "appeal": 2},
                "noul": {"melted_geometry": False, "camo_speckle": False, "floating_halo": False, "clipping": True},
                "rationale": "clipping",
            }

            # 2. Unsealed-iteration stopping-rule bypass is CLOSED (4 unsealed failed renders + 1 passing render).
            a_unsealed = tdp / "asset_unsealed"
            for i in range(4):
                img_f = _mk_png(f"fail_{i}.png", (20 + i * 10, 30, 40))
                t = JL.open_judge_ticket(a_unsealed, img_f, mode="single_card", purpose="primary")
                self.assertTrue(t["ok"], t)
                c = JL.close_judge_ticket(a_unsealed, t["ticket_id"], thread_id=f"thr-fail-{i}", verbatim_output=fail_json)
                self.assertTrue(c["ok"], c)
            img_pass = _mk_png("pass_5.png", (120, 140, 160))
            tp = JL.open_judge_ticket(a_unsealed, img_pass, mode="single_card", purpose="primary")
            self.assertTrue(tp["ok"], tp)
            cp = JL.close_judge_ticket(a_unsealed, tp["ticket_id"], thread_id="thr-pass-5", verbatim_output=pass_json)
            self.assertTrue(cp["ok"], cp)
            s_un = JL.seal_asset(
                a_unsealed, domain_id="object_furniture", model_bins=[mb],
                native_renders={"primary_blind_card": img_pass}, renderer_mode="native_rev239_arena_view",
                calibration_id="cal-1", calibration_status="passed", notes="attempt 5",
            )
            self.assertTrue(s_un["ok"], s_un)
            self.assertFalse(s_un["receipt"]["ok"])
            self.assertEqual(s_un["receipt"]["unsealed_prior_iterations"], 4)
            self.assertEqual(s_un["receipt"]["unsealed_prior_rejects"], 4)
            self.assertEqual(s_un["receipt"]["iteration"], 5)
            self.assertEqual(s_un["receipt"]["prior_rejects"], 4)
            self.assertTrue(s_un["receipt"]["stopping_rule_reached"])
            self.assertTrue(s_un["receipt"]["escalate_to_owner"])
            # Re-sealing this iteration > 3 asset MUST be idempotent and NOT append a 2nd line to judge_calls.jsonl!
            lines_before = len((a_unsealed / "judge_calls.jsonl").read_text(encoding="utf-8").splitlines())
            s_un2 = JL.seal_asset(
                a_unsealed, domain_id="object_furniture", model_bins=[mb],
                native_renders={"primary_blind_card": img_pass}, renderer_mode="native_rev239_arena_view",
                calibration_id="cal-1", calibration_status="passed", notes="changed notes only",
            )
            self.assertEqual(s_un2["status"], "already_sealed")
            self.assertEqual(len((a_unsealed / "judge_calls.jsonl").read_text(encoding="utf-8").splitlines()), lines_before)
            # Even if someone hand-forges a passing receipt with iteration=1, verifier MUST independently block via raw_judge_runs/!
            forged = json.loads((a_unsealed / "visual_judge_receipt.json").read_text(encoding="utf-8"))
            forged.update({"ok": True, "status": "ready_to_show", "reasons": [], "iteration": 1, "prior_rejects": 0, "stopping_rule_reached": False})
            (a_unsealed / "visual_judge_receipt.json").write_text(json.dumps(forged), encoding="utf-8")
            vr_forged = VJ.verify_visual_judge_receipt(a_unsealed, domain_id="object_furniture", model_bins=[mb])
            self.assertTrue(vr_forged["blocked"], vr_forged)

            # 2b. Extra-render whitewashing bypass is CLOSED (stuffing 3 failed renders as extra native_renders keys).
            a_white = tdp / "asset_whitewash"
            f_imgs = []
            for i in range(3):
                fi = _mk_png(f"ww_fail_{i}.png", (15 + i * 15, 25, 35))
                f_imgs.append(fi)
                tk = JL.open_judge_ticket(a_white, fi, mode="single_card", purpose="primary")
                self.assertTrue(tk["ok"], tk)
                cl = JL.close_judge_ticket(a_white, tk["ticket_id"], thread_id=f"thr-ww-f-{i}", verbatim_output=fail_json)
                self.assertTrue(cl["ok"], cl)
            p_ww = _mk_png("ww_pass.png", (180, 190, 200))
            tkp = JL.open_judge_ticket(a_white, p_ww, mode="single_card", purpose="primary")
            self.assertTrue(tkp["ok"], tkp)
            clp = JL.close_judge_ticket(a_white, tkp["ticket_id"], thread_id="thr-ww-p", verbatim_output=pass_json)
            self.assertTrue(clp["ok"], clp)
            s_ww = JL.seal_asset(
                a_white, domain_id="object_furniture", model_bins=[mb],
                native_renders={"primary_blind_card": p_ww, "alt_0": f_imgs[0], "alt_1": f_imgs[1], "alt_2": f_imgs[2]},
                renderer_mode="native_rev239_arena_view", calibration_id="cal-1", calibration_status="passed",
            )
            self.assertFalse(s_ww["ok"], s_ww)
            self.assertEqual(s_ww["status"], "extra_native_render_has_primary_judge_runs")
            # Direct write_visual_judge_receipt + verify_visual_judge_receipt ALSO fail closed on extra judged renders!
            r_ww_dir = VJ.write_visual_judge_receipt(
                a_white, domain_id="object_furniture", model_bins=[mb],
                native_renders={"primary_blind_card": p_ww, "alt_0": f_imgs[0], "alt_1": f_imgs[1], "alt_2": f_imgs[2]},
                judge_backend="antigravity/gemini-4-neon", calibration_id="cal-1", calibration_status="passed",
                tier="Strong", scores={"geometry": 4, "paint": 4, "material": 4, "appeal": 4},
                noul={"melted_geometry": False, "camo_speckle": False, "floating_halo": False, "clipping": False},
                renderer_mode="native_rev239_arena_view", iteration=1,
            )
            self.assertFalse(r_ww_dir["ok"], r_ww_dir)
            vr_ww_dir = VJ.verify_visual_judge_receipt(a_white, domain_id="object_furniture", model_bins=[mb])
            self.assertTrue(vr_ww_dir["blocked"], vr_ww_dir)

            # 3. primary_purpose cherry-picking, run-cap (>3), MCP forwarding, diagnostic caps/isolation, and cancelled/open tickets.
            a_pp = tdp / "asset_pp"
            img_diag = _mk_png("pp_diag.png", (70, 80, 90))
            img_pp = _mk_png("pp.png", (80, 90, 100))
            # Ticketed diagnostic round on a separate pre-check render is recorded on ledger without needing 4-axis tier rubric.
            tdiag = JL.open_judge_ticket(a_pp, img_diag, mode="single_card", purpose="diagnostic:floor_precheck")
            self.assertTrue(tdiag["ok"], tdiag)
            cdiag = JL.close_judge_ticket(a_pp, tdiag["ticket_id"], thread_id="thr-diag-1", verbatim_output={"any_clipping_or_zfighting": True, "fixes": ["lift slab"]})
            self.assertTrue(cdiag["ok"], cdiag)
            # Opening a primary ticket on the SAME image already judged as diagnostic MUST fail closed!
            tk_diag_reuse = JL.open_judge_ticket(a_pp, img_diag, mode="single_card", purpose="primary_vs_v3")
            self.assertFalse(tk_diag_reuse["ok"])
            self.assertEqual(tk_diag_reuse["status"], "primary_on_diagnostic_judged_image_forbidden")
            # Open 3 runs under primary_vs_v3 on img_pp; 4th run MUST fail closed!
            for r_i in range(3):
                tk = JL.open_judge_ticket(a_pp, img_pp, mode="single_card", purpose="primary_vs_v3")
                self.assertTrue(tk["ok"], tk)
                cl = JL.close_judge_ticket(a_pp, tk["ticket_id"], thread_id=f"thr-pv3-{r_i}", verbatim_output=pass_json)
                self.assertTrue(cl["ok"], cl)
            tk_over = JL.open_judge_ticket(a_pp, img_pp, mode="single_card", purpose="primary_vs_v3")
            self.assertFalse(tk_over["ok"])
            self.assertIn("exceeded", tk_over["status"])
            # Cross-purpose ticket on the SAME image bytes MUST fail closed!
            tk_cross = JL.open_judge_ticket(a_pp, img_pp, mode="single_card", purpose="primary")
            self.assertFalse(tk_cross["ok"])
            self.assertEqual(tk_cross["status"], "conflicting_primary_purpose_for_image")
            # Invalid primary_purpose values fail closed on seal_asset.
            for bad_pp in ("", "parity:scepter", "diagnostic", "diagnostic:floor_precheck"):
                res_bad = JL.seal_asset(
                    a_pp, domain_id="object_furniture", model_bins=[mb],
                    native_renders={"primary_blind_card": img_pp}, renderer_mode="native_rev239_arena_view",
                    calibration_id="cal-1", calibration_status="passed", primary_purpose=bad_pp,
                )
                self.assertFalse(res_bad["ok"], (bad_pp, res_bad))
            # MCP seal_asset_visual forwards primary_purpose and surfaces diagnostic_judge_calls == 1.
            s_mcp = dispatch_tool("seal_asset_visual", {
                "asset_dir": str(a_pp), "domain_id": "object_furniture", "model_bins": [str(mb)],
                "native_renders": {"primary_blind_card": str(img_pp)}, "renderer_mode": "native_rev239_arena_view",
                "calibration_id": "cal-1", "calibration_status": "passed", "primary_purpose": "primary_vs_v3",
                "notes": "note v1",
            })
            self.assertTrue(s_mcp["ok"], s_mcp)
            self.assertTrue(s_mcp["receipt"]["ok"])
            self.assertEqual(s_mcp["receipt"]["diagnostic_judge_calls"], 1)
            vr_pp = VJ.verify_visual_judge_receipt(a_pp, domain_id="object_furniture", model_bins=[mb])
            self.assertTrue(vr_pp["ok"], vr_pp)
            self.assertEqual(vr_pp["diagnostic_judge_calls"], 1)

            # 3b. Diagnostic cap (>3) and diagnostic Reject-shedding MUST fail closed!
            a_dcap = tdp / "asset_diag_cap"
            for i in range(3):
                di = _mk_png(f"dc_{i}.png", (30 + i * 10, 40, 50))
                td_i = JL.open_judge_ticket(a_dcap, di, mode="single_card", purpose="diagnostic")
                self.assertTrue(td_i["ok"], td_i)
                cd_i = JL.close_judge_ticket(a_dcap, td_i["ticket_id"], thread_id=f"thr-dc-{i}", verbatim_output=fail_json)
                self.assertTrue(cd_i["ok"], cd_i)
            # 4th diagnostic ticket MUST fail closed on cap!
            td_4 = JL.open_judge_ticket(a_dcap, _mk_png("dc_3.png", (90, 40, 50)), mode="single_card", purpose="diagnostic")
            self.assertFalse(td_4["ok"])
            self.assertIn("exceeded", td_4["status"])
            # Primary Strong after 3 diagnostic Rejects MUST fail closed (cannot shed rejects via diagnostic)!
            p_dc = _mk_png("dc_pass.png", (200, 210, 220))
            tk_dcp = JL.open_judge_ticket(a_dcap, p_dc, mode="single_card", purpose="primary")
            self.assertTrue(tk_dcp["ok"], tk_dcp)
            self.assertTrue(JL.close_judge_ticket(a_dcap, tk_dcp["ticket_id"], thread_id="thr-dcp", verbatim_output=pass_json)["ok"])
            s_dc = JL.seal_asset(
                a_dcap, domain_id="object_furniture", model_bins=[mb],
                native_renders={"primary_blind_card": p_dc}, renderer_mode="native_rev239_arena_view",
                calibration_id="cal-1", calibration_status="passed",
            )
            self.assertFalse(s_dc["receipt"]["ok"], s_dc)
            self.assertTrue(VJ.verify_visual_judge_receipt(a_dcap, domain_id="object_furniture", model_bins=[mb])["blocked"])

            # 3c. Cancelled & never-closed primary tickets CANNOT bypass caps!
            a_canc = tdp / "asset_cancel_abuse"
            c_same = _mk_png("c_same.png", (44, 55, 66))
            for i in range(3):
                tc = JL.open_judge_ticket(a_canc, c_same, mode="single_card", purpose="primary")
                self.assertTrue(tc["ok"], tc)
                self.assertTrue(JL.cancel_judge_ticket(a_canc, tc["ticket_id"], reason=f"cancel {i}")["ok"])
            tc_4 = JL.open_judge_ticket(a_canc, c_same, mode="single_card", purpose="primary")
            self.assertFalse(tc_4["ok"])
            self.assertEqual(tc_4["status"], "too_many_cancelled_tickets_for_image")
            # 3 never-closed open primary tickets on other renders block sealing a 4th passing render!
            a_open = tdp / "asset_open_abuse"
            for i in range(3):
                oi = _mk_png(f"open_{i}.png", (10 + i * 20, 60, 70))
                self.assertTrue(JL.open_judge_ticket(a_open, oi, mode="single_card", purpose="primary")["ok"])
            p_op = _mk_png("open_pass.png", (210, 220, 230))
            t_op = JL.open_judge_ticket(a_open, p_op, mode="single_card", purpose="primary")
            self.assertTrue(t_op["ok"])
            self.assertTrue(JL.close_judge_ticket(a_open, t_op["ticket_id"], thread_id="thr-op", verbatim_output=pass_json)["ok"])
            s_op = JL.seal_asset(
                a_open, domain_id="object_furniture", model_bins=[mb],
                native_renders={"primary_blind_card": p_op}, renderer_mode="native_rev239_arena_view",
                calibration_id="cal-1", calibration_status="passed",
            )
            self.assertFalse(s_op["receipt"]["ok"], s_op)
            self.assertTrue(VJ.verify_visual_judge_receipt(a_open, domain_id="object_furniture", model_bins=[mb])["blocked"])

            # 3d. Parity-purpose reject shedding (X2) and case-insensitive/nested diagnostic rejects (X1) MUST fail closed!
            a_par = tdp / "asset_parity_shed"
            opp_p = _mk_png("par_opp.png", (100, 100, 100))
            p_f0 = _mk_png("par_f0.png", (55, 65, 75))
            # single_card parity is refused at open_judge_ticket
            tp_sc = JL.open_judge_ticket(a_par, p_f0, mode="single_card", purpose="parity:shed")
            self.assertFalse(tp_sc["ok"])
            self.assertEqual(tp_sc["status"], "parity_requires_pairwise_ab_mode")
            # pairwise_ab parity on an image with no primary ticket is also refused at open_judge_ticket
            tp_orph = JL.open_judge_ticket(a_par, p_f0, mode="pairwise_ab", purpose="parity:shed", pw_mode="parity", candidate_side="A", opponent_image=opp_p)
            self.assertFalse(tp_orph["ok"])
            self.assertEqual(tp_orph["status"], "parity_requires_existing_primary_ticket_for_image")
            # Even if 6 parity:shed Reject run files are dropped directly onto disk, seal_asset + write + verify ALL fail closed!
            p_par_pass = _mk_png("par_pass.png", (215, 225, 235))
            tp_ok = JL.open_judge_ticket(a_par, p_par_pass, mode="single_card", purpose="primary")
            self.assertTrue(tp_ok["ok"])
            self.assertTrue(JL.close_judge_ticket(a_par, tp_ok["ticket_id"], thread_id="thr-par-ok", verbatim_output=pass_json)["ok"])
            for i in range(6):
                pf = _mk_png(f"par_drop_{i}.png", (20 + i * 10, 80, 90))
                (a_par / "raw_judge_runs" / f"parity_shed_run_{i+1:02d}.json").write_text(json.dumps({
                    "schema": JL.RUN_SCHEMA, "run": i + 1, "purpose": "parity:shed", "mode": "single_card",
                    "thread_id": f"thr-ps-{i}", "judged_at_utc": "2099-01-01T00:00:00.000Z",
                    "primary_render_path": str(pf), "image_sha256": JL._sha256_file(pf),
                    "verbatim_output": fail_json,
                }), encoding="utf-8")
            s_par = JL.seal_asset(
                a_par, domain_id="object_furniture", model_bins=[mb],
                native_renders={"primary_blind_card": p_par_pass}, renderer_mode="native_rev239_arena_view",
                calibration_id="cal-1", calibration_status="passed",
            )
            self.assertFalse(s_par["ok"])
            self.assertEqual(s_par["status"], "orphaned_or_invalid_parity_runs")
            r_par_dir = VJ.write_visual_judge_receipt(
                a_par, domain_id="object_furniture", model_bins=[mb],
                native_renders={"primary_blind_card": p_par_pass}, judge_backend="antigravity/gemini-4-neon",
                calibration_id="cal-1", calibration_status="passed", tier="Strong",
                scores={"geometry": 4, "paint": 4, "material": 4, "appeal": 4},
                noul={"melted_geometry": False, "camo_speckle": False, "floating_halo": False, "clipping": False},
                renderer_mode="native_rev239_arena_view", iteration=1,
            )
            self.assertFalse(r_par_dir["ok"])
            self.assertTrue(VJ.verify_visual_judge_receipt(a_par, domain_id="object_furniture", model_bins=[mb])["blocked"])
            # Case-insensitive / nested / list diagnostic verdicts (X1) are caught by _diagnostic_run_looks_rejected
            self.assertTrue(VJ._diagnostic_run_looks_rejected({"verbatim_output": {"Tier": "reject"}}))
            self.assertTrue(VJ._diagnostic_run_looks_rejected({"verbatim_output": {"nested": {"verdict": "needs_work"}}}))
            self.assertTrue(VJ._diagnostic_run_looks_rejected({"verbatim_output": {"list": [{"verdict": "FAIL"}]}}))
            self.assertTrue(VJ._diagnostic_run_looks_rejected({"verbatim_output": {"verdict": "rejected"}}))

            # 3e. Round 4 blockers: (1) cannot cancel primary after closing parity runs (and orphaned closed parity fails closed),
            #     (2) cannot shed rejects through the opponent_image slot of parity:* tickets.
            a_pcan = tdp / "asset_parity_cancel"
            r_pcan = _mk_png("pcan_r.png", (61, 71, 81))
            opp_pcan = _mk_png("pcan_opp.png", (111, 121, 131))
            tp_c1 = JL.open_judge_ticket(a_pcan, r_pcan, mode="single_card", purpose="primary")
            self.assertTrue(tp_c1["ok"])
            tpar_c1 = JL.open_judge_ticket(a_pcan, r_pcan, mode="pairwise_ab", purpose="parity:x", pw_mode="parity", candidate_side="A", opponent_image=opp_pcan)
            self.assertTrue(tpar_c1["ok"], tpar_c1)
            pair_fail = {
                "winner": "B_better",
                "option_a_tier": "Reject", "option_a_scores": {"geometry": 1, "paint": 1, "material": 1, "appeal": 1},
                "option_a_noul": {"melted_geometry": False, "camo_speckle": False, "floating_halo": False, "clipping": True},
                "rationale": "bad",
            }
            self.assertTrue(JL.close_judge_ticket(a_pcan, tpar_c1["ticket_id"], thread_id="thr-pc1", verbatim_output=pair_fail)["ok"])
            # Cancelling the primary ticket once a closed parity run exists on that image MUST be refused!
            c_ref = JL.cancel_judge_ticket(a_pcan, tp_c1["ticket_id"], reason="never judged")
            self.assertFalse(c_ref["ok"])
            self.assertEqual(c_ref["status"], "cannot_cancel_image_has_closed_runs")
            # Even if the ticket file were manually flipped to cancelled, sealing a new passing render MUST fail closed!
            tfp = a_pcan / "raw_judge_runs" / "_tickets" / f"{tp_c1['ticket_id']}.json"
            td_raw = json.loads(tfp.read_text(encoding="utf-8"))
            td_raw["state"] = "cancelled"
            tfp.write_text(json.dumps(td_raw), encoding="utf-8")
            r_pcan2 = _mk_png("pcan_pass.png", (161, 171, 181))
            tp_c2 = JL.open_judge_ticket(a_pcan, r_pcan2, mode="single_card", purpose="primary")
            self.assertTrue(tp_c2["ok"])
            self.assertTrue(JL.close_judge_ticket(a_pcan, tp_c2["ticket_id"], thread_id="thr-pc2", verbatim_output=pass_json)["ok"])
            s_pcan = JL.seal_asset(
                a_pcan, domain_id="object_furniture", model_bins=[mb],
                native_renders={"primary_blind_card": r_pcan2}, renderer_mode="native_rev239_arena_view",
                calibration_id="cal-1", calibration_status="passed",
            )
            self.assertFalse(s_pcan["ok"])
            self.assertEqual(s_pcan["status"], "orphaned_or_invalid_parity_runs")

            # Opponent-slot shedding: 2nd distinct opponent_image on same render MUST be refused!
            a_popp = tdp / "asset_parity_opp"
            r_popp = _mk_png("popp_r.png", (72, 82, 92))
            opp_a = _mk_png("popp_a.png", (122, 132, 142))
            opp_b = _mk_png("popp_b.png", (152, 162, 172))
            tp_o = JL.open_judge_ticket(a_popp, r_popp, mode="single_card", purpose="primary")
            self.assertTrue(tp_o["ok"])
            self.assertTrue(JL.close_judge_ticket(a_popp, tp_o["ticket_id"], thread_id="thr-po", verbatim_output=pass_json)["ok"])
            tpar_a = JL.open_judge_ticket(a_popp, r_popp, mode="pairwise_ab", purpose="parity:s0", pw_mode="parity", candidate_side="A", opponent_image=opp_a)
            self.assertTrue(tpar_a["ok"], tpar_a)
            tpar_b = JL.open_judge_ticket(a_popp, r_popp, mode="pairwise_ab", purpose="parity:s1", pw_mode="parity", candidate_side="A", opponent_image=opp_b)
            self.assertFalse(tpar_b["ok"])
            self.assertEqual(tpar_b["status"], "parity_multiple_opponents_on_render")
            # Changing opponent hash on the same parity key is also refused!
            tpar_samek = JL.open_judge_ticket(a_popp, r_popp, mode="pairwise_ab", purpose="parity:s0", pw_mode="parity", candidate_side="A", opponent_image=opp_b)
            self.assertFalse(tpar_samek["ok"])
            self.assertEqual(tpar_samek["status"], "parity_opponent_hash_changed_for_key")

            # 4. seal_asset validates renderer_mode & judge_backend BEFORE already_sealed short-circuit!
            s_sw = JL.seal_asset(
                a_pp, domain_id="object_furniture", model_bins=[mb],
                native_renders={"primary_blind_card": img_pp}, renderer_mode="portable_software",
                calibration_id="cal-1", calibration_status="passed", primary_purpose="primary_vs_v3",
            )
            self.assertFalse(s_sw["ok"], s_sw)
            s_ext = JL.seal_asset(
                a_pp, domain_id="object_furniture", model_bins=[mb],
                native_renders={"primary_blind_card": img_pp}, renderer_mode="native_rev239_arena_view",
                calibration_id="cal-1", calibration_status="passed", judge_backend="openrouter/evil",
                primary_purpose="primary_vs_v3",
            )
            self.assertFalse(s_ext["ok"], s_ext)
            # Notes-only change stays idempotent without appending a new line.
            jcl_n = len((a_pp / "judge_calls.jsonl").read_text(encoding="utf-8").splitlines())
            s_note = JL.seal_asset(
                a_pp, domain_id="object_furniture", model_bins=[mb],
                native_renders={"primary_blind_card": img_pp}, renderer_mode="native_rev239_arena_view",
                calibration_id="cal-1", calibration_status="passed", primary_purpose="primary_vs_v3",
                notes="note v2 changed",
            )
            self.assertEqual(s_note["status"], "already_sealed")
            self.assertEqual(len((a_pp / "judge_calls.jsonl").read_text(encoding="utf-8").splitlines()), jcl_n)
            # Manually injecting a conflicting primary-purpose run file on disk MUST fail closed on seal AND verify!
            r1 = json.loads((a_pp / "raw_judge_runs" / "primary_vs_v3_run_01.json").read_text(encoding="utf-8"))
            r1["purpose"] = "primary"
            (a_pp / "raw_judge_runs" / "run_01.json").write_text(json.dumps(r1), encoding="utf-8")
            s_conf = JL.seal_asset(
                a_pp, domain_id="object_furniture", model_bins=[mb],
                native_renders={"primary_blind_card": img_pp}, renderer_mode="native_rev239_arena_view",
                calibration_id="cal-1", calibration_status="passed", primary_purpose="primary_vs_v3",
            )
            self.assertFalse(s_conf["ok"])
            self.assertEqual(s_conf["status"], "conflicting_primary_purposes_on_same_render")
            vr_conf = VJ.verify_visual_judge_receipt(a_pp, domain_id="object_furniture", model_bins=[mb])
            self.assertTrue(vr_conf["blocked"])
            self.assertIn("conflicting_primary_purposes_on_same_render", vr_conf["reason"])

            # 5. Distinct-iteration reseal counting + ok:null reject predicate consistency in visual_judge.
            a_vj = tdp / "asset_vj"
            img_vj = _mk_png("vj.png", (150, 160, 170))
            r_ok1 = VJ.write_visual_judge_receipt(
                a_vj, domain_id="object_furniture", model_bins=[mb], native_renders={"card": img_vj},
                judge_backend="antigravity/gemini-4-neon", calibration_id="cal-1", calibration_status="passed",
                tier="Strong", scores={"geometry": 4, "paint": 4, "material": 4, "appeal": 4},
                noul={"melted_geometry": False, "camo_speckle": False, "floating_halo": False, "clipping": False},
                renderer_mode="native_rev239_arena_view", iteration=1,
            )
            self.assertTrue(r_ok1["ok"])
            self.assertEqual(r_ok1["iteration"], 1)
            # Identical (model, render) re-seal does NOT consume iteration 2.
            r_ok2 = VJ.write_visual_judge_receipt(
                a_vj, domain_id="object_furniture", model_bins=[mb], native_renders={"card": img_vj},
                judge_backend="antigravity/gemini-4-neon", calibration_id="cal-1", calibration_status="passed",
                tier="Strong", scores={"geometry": 4, "paint": 4, "material": 4, "appeal": 4},
                noul={"melted_geometry": False, "camo_speckle": False, "floating_halo": False, "clipping": False},
                renderer_mode="native_rev239_arena_view", iteration=1,
            )
            self.assertEqual(r_ok2["iteration"], 1)
            # Appending 3 lines with ok: None MUST count as 3 rejects (entry.get("ok") is not True)!
            with (a_vj / "judge_calls.jsonl").open("a", encoding="utf-8") as fh:
                for _ in range(3):
                    fh.write(json.dumps({"ts": 1.0, "ok": None, "model_sha256": "x", "native_render_sha256s": {}}) + "\n")
            r_null_rej = VJ.write_visual_judge_receipt(
                a_vj, domain_id="object_furniture", model_bins=[mb], native_renders={"card": img_vj},
                judge_backend="antigravity/gemini-4-neon", calibration_id="cal-1", calibration_status="passed",
                tier="Strong", scores={"geometry": 4, "paint": 4, "material": 4, "appeal": 4},
                noul={"melted_geometry": False, "camo_speckle": False, "floating_halo": False, "clipping": False},
                renderer_mode="native_rev239_arena_view", iteration=1,
            )
            self.assertFalse(r_null_rej["ok"])
            self.assertGreaterEqual(r_null_rej["prior_rejects"], 3)

            # 6. gallery.py omits dead owner_escalation_checkpoint.html link when absent, includes when present,
            #    renders honest_disclosure, and shows dynamic ready-domain KPI (not hardcoded 10/10).
            gal_dir = tdp / "gal_test"
            blk_dir = gal_dir / "01a_blocked"
            blk_dir.mkdir(parents=True, exist_ok=True)
            (blk_dir / "workflow.json").write_text(json.dumps({
                "schema_version": "4.0.0", "workflow_id": "wf-blk", "domain_id": "object_furniture",
                "asset_name": "Blocked Test Prop", "workspace_dir": str(blk_dir),
                "config": {"board_role": "domain_proof"}, "nodes": [], "edges": [],
            }), encoding="utf-8")
            (gal_dir / "benchmark-report.json").write_text(json.dumps({
                "title": "Test Hub", "acceptance": "Owner judgment only.",
                "honest_disclosure": ["DIAGNOSTIC_DISCLOSURE_MARKER_06A", "Fable looked at no image."],
            }), encoding="utf-8")
            hub1 = gallery.render_gallery_index(gal_dir, enforce_visual_judge=True)
            h1_txt = Path(hub1.get("index_html") or hub1.get("out_html") or (gal_dir / "index.html")).read_text(encoding="utf-8")
            self.assertNotIn('href="owner_escalation_checkpoint.html"', h1_txt)
            self.assertIn("DIAGNOSTIC_DISCLOSURE_MARKER_06A", h1_txt)
            self.assertIn("0/10", h1_txt)
            # Unbacked KPI defaults must read 'not recorded' (never fabricated 100% / PASS / 0).
            self.assertIn("not recorded", h1_txt)
            self.assertNotIn('<div class="kpi-v">100%</div>', h1_txt)
            self.assertNotIn('<div class="kpi-v">PASS</div>', h1_txt)
            # When owner_escalation_checkpoint.html DOES exist, the link is rendered.
            (gal_dir / "owner_escalation_checkpoint.html").write_text("<html>checkpoint</html>", encoding="utf-8")
            hub2 = gallery.render_gallery_index(gal_dir, enforce_visual_judge=True)
            h2_txt = Path(hub2.get("index_html") or hub2.get("out_html") or (gal_dir / "index.html")).read_text(encoding="utf-8")
            self.assertIn('href="owner_escalation_checkpoint.html"', h2_txt)

    def test_31_forge_v5_msi_and_new_engines(self):
        """Forge v5.0 Phase 1-4 regression suite: MSI blind-test fixes, fail-closed calibration & cards,
        concept_parts, osrs_craft_grammar, kit_library, armour_attachments, and 78-tool MCP sync."""
        _srv = _load_forge_mcp_server()
        TOOLS, dispatch_tool = _srv.TOOLS, _srv.dispatch_tool
        self.assertEqual(len(TOOLS), EXPECTED_MCP_TOOL_COUNT)
        tool_names = {t["name"] for t in TOOLS}
        for tn in (
            "jev_tripwire_check", "calibrate_jev_tripwire", "extract_concept_rs2_palette",
            "decompose_concept_parts", "make_matched_camera_overlay", "build_modeling_critic_packet",
            "resolve_craft_grammar", "register_kit_piece", "compose_ensemble_lair", "attach_rigid_armour_crest",
        ):
            self.assertIn(tn, tool_names)

        # 1. LF/CRLF domain lock invariance
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            dom_copy = tdp / "domains"
            dom_copy.mkdir()
            src_dom = FORGE_ROOT / "domains"
            for f in src_dom.glob("*.json"):
                # Write explicitly with CRLF on half and LF on half -> lock MUST still verify OK!
                raw_lf = f.read_bytes().replace(b"\r\n", b"\n")
                (dom_copy / f.name).write_bytes(raw_lf.replace(b"\n", b"\r\n") if f.stem < "m" else raw_lf)
            (dom_copy / "LOCK.sha256").write_bytes((src_dom / "LOCK.sha256").read_bytes())
            self.assertTrue(verify_domain_lock(dom_copy, dom_copy / "LOCK.sha256")["ok"])

            # 2. Failed calibration hard-blocks visual_judge_receipt across ALL domains
            from asset_forge import visual_judge as VJ
            adir = tdp / "cal_fail_asset"
            adir.mkdir()
            img_p = adir / "card.png"
            Image.new("RGB", (64, 64), (100, 120, 140)).save(img_p)
            r_bad_cal = VJ.write_visual_judge_receipt(
                adir, domain_id="weapon_hd", model_bins=[], native_renders={"card": img_p},
                judge_backend="antigravity/gemini-4-neon", calibration_id="cal-0",
                calibration_status="failed_owner_pilot_checkpoint_required",
                tier="Strong", scores={"geometry": 5}, noul={}, renderer_mode="native_rev239_w1b_lab",
            )
            self.assertFalse(r_bad_cal["ok"])
            self.assertEqual(r_bad_cal["status"], "rejected")

            # 3. Domain-aware concept ideation (no A-pose in weapon prompts!)
            from asset_forge.concept_ideation import ideate_concept
            ic = ideate_concept({
                "asset_name": "Sun-Crest Glaive", "domain_id": "weapon_hd",
                "silhouette_hook": "Crescent axe with forged brass socket",
                "material_families": [{"name": "steel", "min_delta_L": 16}, {"name": "brass", "min_delta_L": 14}, {"name": "leather", "min_delta_L": 14}],
                "focal_anatomy_or_craft": "Beveled fuller blade", "peer_references": ["Scythe of Vitur"],
            }, tdp / "ic_out")
            self.assertTrue(ic["ok"])
            self.assertNotIn("A-pose", ic["image_generator_prompt"])

            # 4. Concept parts + RS2 palette + matched overlay + critic packet
            c_png = tdp / "concept.png"
            r_png = tdp / "render.png"
            im_c = Image.new("RGB", (128, 128), (58, 64, 72))
            ImageDraw.Draw(im_c).rectangle([32, 16, 96, 112], fill=(160, 125, 190))
            ImageDraw.Draw(im_c).ellipse([44, 24, 84, 64], fill=(220, 185, 95))
            im_c.save(c_png)
            im_r = Image.new("RGB", (128, 128), (58, 64, 72))
            ImageDraw.Draw(im_r).rectangle([36, 20, 92, 110], fill=(155, 120, 185))
            im_r.save(r_png)
            pal = dispatch_tool("extract_concept_rs2_palette", {"concept_png": str(c_png), "n_families": 3})
            self.assertTrue(pal["ok"])
            self.assertEqual(len(pal["families"]), 3)
            parts = dispatch_tool("decompose_concept_parts", {
                "concept_png": str(c_png),
                "part_specs": [{"name": "Lantern Head", "bbox_norm": [0.3, 0.15, 0.7, 0.55]}],
                "out_dir": str(tdp / "parts_out"),
            })
            self.assertTrue(parts["ok"])
            ov = dispatch_tool("make_matched_camera_overlay", {"concept_png": str(c_png), "render_png": str(r_png), "out_png": str(tdp / "ov.png")})
            self.assertTrue(ov["ok"])
            self.assertTrue(Path(ov["overlay_png"]).is_file())
            crit = dispatch_tool("build_modeling_critic_packet", {
                "asset_name": "Sun-Crest Glaive", "domain_id": "weapon_hd",
                "concept_png": str(c_png), "render_png": str(r_png), "overlay_png": ov["overlay_png"],
            })
            self.assertIn("NEVER assign owner grade words", crit["critic_prompt"])

            # 5. Craft grammar + Kit Library ensemble lair composition
            gram = dispatch_tool("resolve_craft_grammar", {"domain_id": "weapon_hd", "polygon_tier": "flagship_max", "creativity": 9})
            self.assertEqual(gram["polygon_tier_craft"]["radial_sides"], 12)
            self.assertEqual(gram["creativity_morphology"]["band"], "c9_c10_unprecedented_hook")

            prop_bin = _make_synthetic_osrs_cube_bin(tdp / "pillar.bin", scale=64)
            lib_j = tdp / "kit_lib.json"
            reg = dispatch_tool("register_kit_piece", {
                "library_json": str(lib_j), "piece_id": "vault_pillar", "display_name": "Vault Pillar",
                "role": "pillar", "model_bin": str(prop_bin), "footprint_tiles": [1, 1],
            })
            self.assertTrue(reg["ok"])
            lair = dispatch_tool("compose_ensemble_lair", {
                "library_json": str(lib_j),
                "placements": [
                    {"piece_id": "vault_pillar", "tile_x": -6, "tile_z": -6},
                    {"piece_id": "vault_pillar", "tile_x": 6, "tile_z": -6},
                    {"piece_id": "vault_pillar", "tile_x": -6, "tile_z": 6},
                    {"piece_id": "vault_pillar", "tile_x": 6, "tile_z": 6},
                ],
                "out_dir": str(tdp / "ensemble_lair"),
            })
            self.assertTrue(lair["ok"], lair)
            self.assertTrue(lair["arena_audit"]["ok"], lair["arena_audit"])

            # 6. Fail-closed card completeness gate in gallery.py (blocks missing concept & missing video!)
            gal_v5 = tdp / "gal_v5"
            a_no_concept = gal_v5 / "02a_missing_concept"
            a_no_concept.mkdir(parents=True)
            (a_no_concept / "render.png").write_bytes(r_png.read_bytes())
            (a_no_concept / "workflow.json").write_text(json.dumps({
                "schema_version": "5.0.0", "workflow_id": "wf-nc", "domain_id": "weapon_hd",
                "asset_name": "Missing Concept Weapon", "workspace_dir": str(a_no_concept),
                "config": {"board_role": "domain_proof"}, "nodes": [], "edges": [],
                "v3_evidence": {"primary_render_png": str(a_no_concept / "render.png")},
            }), encoding="utf-8")
            gres = dispatch_tool("render_gallery_index", {
                "gallery_root": str(gal_v5),
                "enforce_visual_judge": False,
                "enforce_card_completeness": True,
            })
            self.assertEqual(gres["count"], 0)
            self.assertEqual(len(gres["blocked_assets"]), 1)
            self.assertIn("missing_concept_png", gres["blocked_assets"][0]["reason"])
            self.assertIn("Blocked / Unpublished Assets", Path(gres["index_html"]).read_text(encoding="utf-8"))

            # 7. MSI Run #2 regression: split_arena_into_chunks preserves long low 3072x80u walls (0% surface loss!)
            from asset_forge.cad_primitives import split_arena_into_chunks
            wall_bin = tdp / "long_wall.bin"
            wall_bin.write_bytes(encode_model({
                "vertices": [(-1536, 0, -1536), (1536, 0, -1536), (1536, -80, -1536), (-1536, -80, -1536)],
                "faces": [(0, 1, 2), (0, 2, 3)],
                "colors": [4000, 4000], "priorities": [0, 0], "render_types": [0, 0], "alphas": [0, 0],
            }))
            wsplit = split_arena_into_chunks(wall_bin, tdp / "wall_chunks", chunk_tiles=8)
            self.assertTrue(wsplit["ok"], wsplit)
            self.assertGreaterEqual(len(wsplit["chunk_bins"]), 3)
            self.assertGreaterEqual(sum(c["tris"] for c in wsplit["chunks"]), 6)

            # 8. MSI Run #3 (Astra 6.2) regressions: empty TSPS package fails closed & gallery enforces concept+render!
            empty_pk = dispatch_tool("package_for_tsps", {
                "domain_id": "weapon_hd", "asset_name": "Empty Control", "out_dir": str(tdp / "empty_pack"),
            })
            self.assertFalse(empty_pk["ok"])
            self.assertEqual(empty_pk.get("error"), "empty_package_no_payload")

            a_concept_only = gal_v5 / "04a_concept_only"
            a_concept_only.mkdir(parents=True)
            (a_concept_only / "concept.png").write_bytes(c_png.read_bytes())
            (a_concept_only / "workflow.json").write_text(json.dumps({
                "schema_version": "5.0.0", "workflow_id": "wf-co", "domain_id": "boss_hd_static",
                "asset_name": "Concept Only Boss", "workspace_dir": str(a_concept_only),
                "config": {"board_role": "domain_proof"}, "nodes": [], "edges": [],
                "v3_evidence": {"concept_png": str(a_concept_only / "concept.png")},
            }), encoding="utf-8")
            gres2 = dispatch_tool("render_gallery_index", {
                "gallery_root": str(gal_v5),
                "enforce_visual_judge": False,
                "enforce_card_completeness": True,
            })
            self.assertEqual(gres2["count"], 0)
            reasons = {b["workflow_id"]: b["reason"] for b in gres2["blocked_assets"]}
            self.assertIn("missing_primary_render_png", reasons.get("wf-co", ""))

    def test_32_forge_v6_frozen_regressions(self):
        """Forge v6.0-frozen regression suite:
        1. split_arena_into_chunks preserves >= 99% surface area on a 3072x80u low south wall.
        2. verify_domain_lock passes on frozen v6 domain locks with zero hardcoded workstation paths.
        3. read_guide & get_agent_bootstrap return frozen Goal v6 playbook text under OSRS_FORGE_STRICT_ISOLATION=1.
        4. OSRS_ARENA_VIEW, OSRS_CACHE_239, OSRS_BLENDER_EXE, OSRS_NODE_EXE env auto-discovery.
        5. JEV tripwire is OFF by default; v6 gallery renders Great/Strong/Mid/Weak/Reject & osrs_forge_grades_v60.
        """
        import numpy as np
        from asset_forge import __version__, jev_tripwire, paths
        from asset_forge.cad_primitives import split_arena_into_chunks
        from asset_forge.osrs_codec import decode_model
        from asset_forge.registry import inspect_domain

        self.assertEqual(__version__, "9.2.0-frozen")

        # 1. Domain lock & zero private paths in domains/*.json and playbooks/*.md
        lock = verify_domain_lock()
        self.assertTrue(lock["ok"], lock)
        self.assertEqual(inspect_domain("highrev_port")["status"], "experimental_paused")
        for f in list((FORGE_ROOT / "domains").glob("*.json")) + list((FORGE_ROOT / "playbooks").glob("*.md")):
            txt = f.read_text(encoding="utf-8")
            self.assertNotIn("teacher-fable", txt.lower(), f"Private path leaked in {f.name}")
            self.assertNotIn("d:/work/", txt.lower(), f"Hardcoded D:/work/ path leaked in {f.name}")

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)

            # 2. split_arena_into_chunks preserves >= 99% of surface area on a 3072x80u low south wall
            wall_bin = tdp / "south_wall_3072x80.bin"
            orig_w, orig_h = 3072.0, 80.0
            orig_area = orig_w * orig_h
            wall_bin.write_bytes(encode_model({
                "vertices": [(-1536, 0, -1536), (1536, 0, -1536), (1536, -80, -1536), (-1536, -80, -1536)],
                "faces": [(0, 1, 2), (0, 2, 3)],
                "colors": [4200, 4200], "priorities": [0, 0], "render_types": [0, 0], "alphas": [0, 0],
            }))
            wsplit = split_arena_into_chunks(wall_bin, tdp / "wall_chunks_v6", chunk_tiles=8)
            self.assertTrue(wsplit["ok"], wsplit)
            preserved_area = 0.0
            for cb in wsplit["chunk_bins"]:
                dm = decode_model(Path(cb).read_bytes())
                V = np.asarray(dm["vertices"], dtype=np.float64)
                F = np.asarray(dm["faces"], dtype=np.int32)
                for a, b, c in F:
                    preserved_area += 0.5 * float(np.linalg.norm(np.cross(V[b] - V[a], V[c] - V[a])))
            self.assertGreaterEqual(
                preserved_area / orig_area,
                0.99,
                f"Wall area dropped: {preserved_area:.1f}/{orig_area:.1f} ({100.0 * preserved_area / orig_area:.2f}%)",
            )

            # 3. read_guide & get_agent_bootstrap under OSRS_FORGE_STRICT_ISOLATION=1
            env_iso = dict(os.environ)
            env_iso["OSRS_FORGE_STRICT_ISOLATION"] = "1"
            probe = (
                "import json, sys; sys.path.insert(0, sys.argv[1]); "
                "from asset_forge.registry import read_guide; "
                "from asset_forge.doctor import get_agent_bootstrap; "
                "g_w = read_guide('weapon_hd'); "
                "g_a = read_guide('boss_animation_a22'); "
                "g_u = read_guide('ui_interface'); "
                "g_ar = read_guide('armour_tweak'); "
                "b_b = get_agent_bootstrap('boss_hd_static'); "
                "print(json.dumps({"
                "'weapon_ok': 'in-hand blockout tournament' in g_w['portable_playbook'].lower(), "
                "'weapon_brief_ok': any(b['exists'] for b in g_w['briefs']), "
                "'anim_ok': 'without alpha fade' in g_a['portable_playbook'].lower(), "
                "'ui_ok': 'carbon copy' in g_u['portable_playbook'].lower(), "
                "'armour_ok': 'donor base' in g_ar['portable_playbook'].lower(), "
                "'boot_v6': '9.2.0-frozen' in b_b['system'], "
                "'boot_boss_ok': 'route a' in b_b['selected_domain_guide']['portable_playbook'].lower()"
                "}))"
            )
            p_iso = subprocess.run(
                [sys.executable, "-B", "-c", probe, str(FORGE_ROOT)],
                env=env_iso, capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(p_iso.returncode, 0, p_iso.stderr)
            res_iso = json.loads(p_iso.stdout.strip())
            for k, v in res_iso.items():
                self.assertTrue(v, f"Strict isolation Goal v6 check failed for {k}: {res_iso}")

            # 4. OSRS_ARENA_VIEW / OSRS_CACHE_239 / OSRS_BLENDER_EXE / OSRS_NODE_EXE env auto-discovery
            fake_av = tdp / "arena_view.exe"
            fake_av.write_bytes(b"MZ")
            fake_cache = tdp / "osrs-cache-239"
            fake_cache.mkdir()
            fake_bl = tdp / "blender.exe"
            fake_bl.write_bytes(b"MZ")
            fake_node = tdp / "node.exe"
            fake_node.write_bytes(b"MZ")
            saved = {k: os.environ.get(k) for k in ("OSRS_ARENA_VIEW", "OSRS_CACHE_239", "OSRS_BLENDER_EXE", "OSRS_NODE_EXE")}
            try:
                os.environ["OSRS_ARENA_VIEW"] = str(fake_av)
                os.environ["OSRS_CACHE_239"] = str(fake_cache)
                os.environ["OSRS_BLENDER_EXE"] = str(fake_bl)
                os.environ["OSRS_NODE_EXE"] = str(fake_node)
                self.assertEqual(paths.get_arena_view_exe(), fake_av)
                self.assertEqual(paths.get_rev239_cache_dir(), fake_cache)
                self.assertEqual(paths.get_blender_exe(), fake_bl)
                self.assertEqual(paths.get_node_exe(), fake_node)
            finally:
                for k, oldv in saved.items():
                    if oldv is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = oldv

            # 5. JEV tripwire OFF by default in v6.0-frozen
            dummy_png = tdp / "dummy.png"
            Image.new("RGB", (64, 64), (100, 120, 140)).save(dummy_png)
            jev_res = jev_tripwire.evaluate_tripwire(dummy_png, domain_id="boss_hd_static")
            self.assertTrue(jev_res["ok"])
            self.assertFalse(jev_res["blocked"])
            self.assertEqual(jev_res["status"], "disabled_by_default_goal_v6")

            # 6. v6 Gallery renders Great/Strong/Mid/Weak/Reject + osrs_forge_grades_v60 + standalone badge
            gal_v6 = tdp / "gal_v6"
            a_dir = gal_v6 / "01a_chest"
            a_dir.mkdir(parents=True)
            c_png = a_dir / "concept.png"
            r_png = a_dir / "render.png"
            Image.new("RGB", (64, 64), (180, 140, 80)).save(c_png)
            Image.new("RGB", (64, 64), (160, 120, 70)).save(r_png)
            (a_dir / "workflow.json").write_text(json.dumps({
                "schema_version": "2.0.0", "workflow_id": "wf-v6-chest", "domain_id": "object_furniture",
                "asset_name": "Talon Chest", "workspace_dir": str(a_dir),
                "config": {"board_role": "domain_proof", "standalone_no_cache": True}, "nodes": [], "edges": [],
                "v3_evidence": {"concept_png": str(c_png), "primary_render_png": str(r_png)},
            }), encoding="utf-8")
            hub = render_gallery_index(gal_v6, enforce_visual_judge=False, enforce_card_completeness=True)
            self.assertTrue(hub["ok"], hub)
            self.assertEqual(hub["count"], 1)
            htxt = Path(hub["index_html"]).read_text(encoding="utf-8")
            self.assertIn("osrs_forge_grades_v60", htxt)
            self.assertIn("NO REAL PEER (STANDALONE MODE)", htxt)
            for tier in ("Great", "Strong", "Mid", "Weak", "Reject"):
                self.assertIn(f'data-v="{tier}"', htxt)

    def test_33_forge_v61_msi_gap_closure(self):
        """Forge v6.1-frozen regression suite closing every MSI Blind v1 gap:
        1. Portable `asset_forge.fable_craft` imports & executable unit checks (zero hardcoded paths, strict-isolation clean).
        2. `boss_hd_static` Route A (2,400 tris unarmed boss passes poly_min_contract & bvh_weapon_clearance not_applicable).
        3. `object_furniture` architectural flat-face band (40.56% and 50.00% pass cleancheck & audit_mesh_portable; 65% fails).
        4. `armour_tweak` skips weapon-only checks, permits donor open seam rings, enforces 0 open edges on new plates, checks donor vertex_skins & helm 1-2u bare-head stand-off.
        5. `boss_animation_a22` hard per-frame floor clamp eliminates 9.998u penetration -> 0.0u + death sprawl/height verification.
        6. `workflow_lint` & `strict_gates` catch post-hoc blockouts & 1-shot (<4 rounds) builds, and pass pre-build tournament + 4-round runs.
        """
        import numpy as np
        from asset_forge import __version__
        from asset_forge.a22_rig_builder import clamp_posed_frame_to_floor, verify_death_sprawl_and_height
        from asset_forge.fable_craft import (
            Design,
            LookAndFixSession,
            Mesh,
            Piece,
            Tourney,
            bk_plate,
            bk_rod,
            bk_torus,
            check_bare_head_standoff,
            compose_armour_review_sheets,
            compose_handsheet,
            compute_placement_frame,
            copy_donor_skins,
            export_weapon_forms,
            female_warp,
            get_fable_craft_info,
            pack,
            relief,
            render_black_silhouette_sheet,
            report_pierce_parts,
            validate_process_log,
        )
        from asset_forge.hd_blender_craft import audit_wearables_gate

        self.assertEqual(__version__, "9.2.0-frozen")

        # 0. Zero hardcoded teacher-fable / D:/work paths anywhere in asset_forge/fable_craft/
        fc_dir = FORGE_ROOT / "asset_forge" / "fable_craft"
        for pyf in fc_dir.glob("*.py"):
            txt = pyf.read_text(encoding="utf-8").lower()
            self.assertNotIn("teacher-fable", txt, f"Hardcoded teacher-fable path in {pyf.name}")
            self.assertNotIn("d:/work/", txt, f"Hardcoded D:/work/ path in {pyf.name}")
            self.assertNotIn("d:\\work\\", txt, f"Hardcoded D:\\work\\ path in {pyf.name}")

        _srv = _load_forge_mcp_server()
        info = _srv.dispatch_tool("forge_fable_craft_info", {})
        self.assertTrue(info["ok"])
        self.assertIn("asset_forge.fable_craft.armour_kit", info["modules"])
        self.assertIn("asset_forge.fable_craft.weapon_kit", info["modules"])
        self.assertIn("asset_forge.fable_craft.look_and_fix", info["modules"])

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)

            # 1. boss_hd_static Route A (2,400 tris unarmed smooth-welded boss) PASSES poly_min_contract + unarmed weapon clearance
            # Build a closed 2,400-tri smooth-welded cylinder/sphere mesh (0% flat, 100% welded)
            n_lat, n_lon = 24, 50  # 24 * 50 * 2 = 2,400 triangles
            verts_b = [(0, -400, 0)]
            for i in range(1, n_lat):
                phi = np.pi * i / n_lat
                y = -200.0 - 200.0 * np.cos(phi)
                r = 120.0 * np.sin(phi)
                for j in range(n_lon):
                    th = 2.0 * np.pi * j / n_lon
                    verts_b.append((int(round(r * np.cos(th))), int(round(y)), int(round(r * np.sin(th)))))
            verts_b.append((0, 0, 0))
            faces_b = []
            for j in range(n_lon):
                jn = (j + 1) % n_lon
                faces_b.append((0, 1 + jn, 1 + j))
            for i in range(n_lat - 2):
                r0 = 1 + i * n_lon
                r1 = 1 + (i + 1) * n_lon
                for j in range(n_lon):
                    jn = (j + 1) % n_lon
                    faces_b.append((r0 + j, r0 + jn, r1 + jn))
                    faces_b.append((r0 + j, r1 + jn, r1 + j))
            bot_idx = len(verts_b) - 1
            last_r = 1 + (n_lat - 2) * n_lon
            for j in range(n_lon):
                jn = (j + 1) % n_lon
                faces_b.append((last_r + j, last_r + jn, bot_idx))
            boss_route_a = tdp / "boss_route_a_2400.bin"
            boss_route_a.write_bytes(encode_model({
                "vertices": verts_b,
                "faces": faces_b,
                "colors": [pack(10, 3, 48)] * len(faces_b),
                "priorities": [0] * len(faces_b),
                "render_types": [0] * len(faces_b),
                "alphas": [0] * len(faces_b),
            }))
            self.assertEqual(len(faces_b), 2300)
            g_boss = run_all_applicable_gates(
                domain_id="boss_hd_static",
                model_bins=[boss_route_a],
                unarmed=True,
                strict_domain_contract=True,
            )
            pm_gate = next(g for g in g_boss["gates"] if g.get("gate") == "poly_min_contract")
            self.assertTrue(pm_gate["ok"], pm_gate)
            self.assertEqual(pm_gate["required_min_tris"], 1800)
            wep_gate = next(g for g in g_boss["gates"] if g.get("gate") == "bvh_weapon_clearance")
            self.assertTrue(wep_gate["ok"], wep_gate)
            self.assertEqual(wep_gate["status"], "not_applicable")
            self.assertNotIn("bvh_weapon_clearance", g_boss["missing_required_gates"])

            # 2. object_furniture architectural flat-face ratio 40.56% and 50.00% PASS, 65% FAILS
            def _make_flat_cube_grid(path: Path, flat_frac: float) -> Path:
                # 18 closed non-overlapping cubes = 216 tris so flat_frac is exact to 0.5%
                vs, fs = [], []
                for k in range(18):
                    ox = (k % 6) * 24 - 60
                    oz = (k // 6) * 24 - 24
                    b = len(vs)
                    vs.extend([
                        (ox, 0, oz), (ox + 16, 0, oz), (ox + 16, 0, oz + 16), (ox, 0, oz + 16),
                        (ox, -20, oz), (ox + 16, -20, oz), (ox + 16, -20, oz + 16), (ox, -20, oz + 16),
                    ])
                    fs.extend([
                        (b + 0, b + 1, b + 2), (b + 0, b + 2, b + 3),
                        (b + 4, b + 6, b + 5), (b + 4, b + 7, b + 6),
                        (b + 0, b + 4, b + 5), (b + 0, b + 5, b + 1),
                        (b + 1, b + 5, b + 6), (b + 1, b + 6, b + 2),
                        (b + 2, b + 6, b + 7), (b + 2, b + 7, b + 3),
                        (b + 3, b + 7, b + 4), (b + 3, b + 4, b + 0),
                    ])
                n_flat = int(round(len(fs) * flat_frac))
                rts = [1] * n_flat + [0] * (len(fs) - n_flat)
                path.write_bytes(encode_model({
                    "vertices": vs,
                    "faces": fs,
                    "colors": [pack(10, 4, 62)] * len(fs),
                    "priorities": [0] * len(fs),
                    "render_types": rts,
                    "alphas": [0] * len(fs),
                }))
                return path

            furn_41 = _make_flat_cube_grid(tdp / "chest_41.bin", 0.4074)
            furn_50 = _make_flat_cube_grid(tdp / "chest_50.bin", 0.50)
            furn_65 = _make_flat_cube_grid(tdp / "chest_65.bin", 0.65)
            for fp in (furn_41, furn_50):
                a_f = audit_mesh_portable(fp, domain_id="object_furniture")
                self.assertTrue(a_f["ok"], a_f)
                self.assertTrue(a_f["checks"]["flat_ratio_ok"], a_f)
                cc_f = check_cleancheck([fp], name="Chest", domain_id="object_furniture")
                self.assertTrue(cc_f["ok"], cc_f)
            a_65 = audit_mesh_portable(furn_65, domain_id="object_furniture")
            self.assertFalse(a_65["checks"]["flat_ratio_ok"], a_65)

            # 3. armour_tweak: skips weapon-only checks, permits genuine donor open seam rings, enforces 0 open on new plates,
            #    checks donor vertex_skins & bare-head 1-2u stand-off; tests Piece/Design/shave/conform/relief/female_warp/sheets!
            # Build a donor helm shell sitting ~1.5u off the bare male head (x -11..11, h 164..196, z -20..4) WITH an open neck seam ring (12 open edges!)
            def _make_helm_shell(path: Path, standoff_u: float, *, open_bottom_seam: bool = True) -> Path:
                m_h = Mesh("donor")
                cx, ch, cz = 0.0, 180.0, -8.0
                rx, rh, rz = 11.0 + standoff_u, 16.0 + standoff_u, 12.0 + standoff_u
                rings = []
                # Open at bottom collar (phi=145 deg -> 12 open edges just like real rev-239 helms!)
                lats = [10, 35, 65, 95, 125, 145] if open_bottom_seam else [10, 35, 65, 95, 125, 160]
                for deg in lats:
                    phi = np.radians(deg)
                    r_ring = np.sin(phi)
                    h_y = ch + rh * np.cos(phi)
                    pts = []
                    for k in range(12):
                        th = 2.0 * np.pi * k / 12.0
                        x = cx + rx * r_ring * np.cos(th)
                        z = cz + rz * r_ring * np.sin(th)
                        pts.append((x, -h_y, z))  # OSRS cache coords (x, y_down, z)
                    rings.append(m_h.vs(pts))
                top_v = m_h.v((cx, -(ch + rh), cz))
                m_h.loft([[top_v]] + rings, pack(40, 1, 36), ("from", (cx, -ch, cz)))
                if not open_bottom_seam:
                    bot_v = m_h.v((cx, -(ch - rh), cz))
                    m_h.loft([rings[-1], [bot_v]], pack(40, 1, 20), ("from", (cx, -ch, cz)))
                Vh, Fh, Ch, _, _ = m_h.arrays()
                raw_h = encode_model({
                    "vertices": [(int(round(v[0])), int(round(v[1])), int(round(v[2]))) for v in Vh],
                    "faces": [(int(a), int(b), int(c)) for a, b, c in Fh],
                    "colors": [int(c) for c in Ch],
                    "priorities": [6] * len(Fh),
                    "render_types": [0] * len(Fh),
                    "vertex_skins": [1] * len(Vh),
                    "face_skins": [1] * len(Fh),
                })
                path.write_bytes(raw_h)
                return path

            donor_helm_m = _make_helm_shell(tdp / "donor_helm_m.bin", standoff_u=1.6, open_bottom_seam=True)
            bucket_helm = _make_helm_shell(tdp / "bucket_helm.bin", standoff_u=5.5, open_bottom_seam=True)
            fit_good = check_bare_head_standoff(donor_helm_m, female=False)
            self.assertTrue(fit_good["ok"], fit_good)
            self.assertTrue(fit_good["in_ideal_1_to_2u_band"], fit_good)
            fit_bucket = check_bare_head_standoff(bucket_helm, female=False)
            self.assertFalse(fit_bucket["ok"], fit_bucket)
            self.assertFalse(fit_bucket["checks"]["not_bucket_helm"], fit_bucket)

            # Use fable_craft.Design + shave + relief(..., pits=[...]) + conform + female_warp + export + review sheets!
            p_m = Piece.from_bin(donor_helm_m)
            Vf, flabs = female_warp(p_m.V, p_m.VS, "helm", snap_seams=True, symmetric=True, rounded=False)
            self.assertEqual(Vf.shape, p_m.V.shape)
            self.assertLess(float(np.abs(Vf[:, 0]).max()), float(np.abs(p_m.V[:, 0]).max()))  # female narrower
            design = Design("test_regalia", "Test Regalia", {"helm": p_m})
            design.shave("helm", [1], (0.0, -8.0, 180.0), (14.0, 15.0, 19.0))
            design.snapshot_base()
            # Add closed relief plate with 4 tiled zones around a recessed eye pit (exact Fable ossuary.py pattern!)
            m_face = Mesh("visor_plate")
            outline_sq = [(-4.0, 177.0), (4.0, 177.0), (4.0, 184.0), (-4.0, 184.0)]
            pit_sq = [(-2.0, 179.0), (2.0, 179.0), (2.0, 182.0), (-2.0, 182.0)]
            face_col = pack(9, 1, 68)
            frame_zones = [
                ([(-4.0, 177.0), (4.0, 177.0), (2.0, 179.0), (-2.0, 179.0)], face_col),  # bottom strip
                ([(4.0, 177.0), (4.0, 184.0), (2.0, 182.0), (2.0, 179.0)], face_col),    # right strip
                ([(4.0, 184.0), (-4.0, 184.0), (-2.0, 182.0), (2.0, 182.0)], face_col),  # top strip
                ([(-4.0, 184.0), (-4.0, 177.0), (-2.0, 179.0), (-2.0, 182.0)], face_col),  # left strip
            ]
            relief(m_face, frame_zones, depth=2.0, outline=outline_sq, pos=-1.0, face=-1.0, pits=[(pit_sq, pack(22, 7, 50), pack(40, 1, 16), 1.2)])
            design.conform("helm", m_face, label="nearest_rigid", side="front", tag="visor_plate")
            arm_out = tdp / "armour_export"
            rep_a = design.export(arm_out)
            self.assertGreater(rep_a["helm-male"]["open_edges"], 0)  # donor neck seam ring preserved!
            self.assertEqual(rep_a["helm-male"]["new_plate_open_edges"], 0)  # newly added plate is 100% closed!

            wg_arm = audit_wearables_gate(
                arm_out / "helm-male.bin",
                domain_id="armour_tweak",
                slot="helm",
                donor_bin=donor_helm_m,
            )
            self.assertTrue(wg_arm["ok"], wg_arm)
            self.assertEqual(wg_arm["mode"], "armour_tweak")
            self.assertIn("uniform_priority_10", wg_arm["skipped_weapon_only_checks"])
            self.assertIn("length_ok", wg_arm["skipped_weapon_only_checks"])
            self.assertTrue(wg_arm["checks"]["new_plates_zero_open_edges"])
            self.assertTrue(wg_arm["checks"]["donor_vertex_skins_preserved"])
            self.assertTrue(wg_arm["checks"]["helm_bare_head_standoff_ok"])

            # Compose card_r17-style review sheets (works cleanly even in strict isolation!)
            sh_res = compose_armour_review_sheets(arm_out, tdp / "armour_sheets", modes=("full", "game", "helm", "motion"), use_native=False)
            self.assertTrue(sh_res["ok"], sh_res)
            for k in ("full", "game", "helm", "motion"):
                self.assertTrue(Path(sh_res["sheets"][k]).is_file())

            # 4. weapon_kit: pole + bow non-mirrored placement, copy_donor_skins (27/15 vs 50/29), bk, Tourney, silh, pierce_parts, handsheet!
            # Synthetic bow donor (vertex_skin=27, face_skin=15) curved in +X belly
            m_bow_d = Mesh("bow_donor")
            bk_rod(m_bow_d, [(-10, 0, -60), (14, 0, 0), (-10, 0, 60)], 3.0, pack(10, 4, 48), n=5)
            Vbd, Fbd, Cbd, _, _ = m_bow_d.arrays()
            bow_m_bin = tdp / "donor_bow_m.bin"
            bow_m_bin.write_bytes(encode_model({
                "vertices": [(int(round(v[0] - 32)), int(round(-v[2] - 96)), int(round(v[1]))) for v in Vbd],
                "faces": [(int(a), int(b), int(c)) for a, b, c in Fbd],
                "colors": [int(c) for c in Cbd],
                "priorities": [10] * len(Fbd),
                "render_types": [0] * len(Fbd),
                "vertex_skins": [27] * len(Vbd),
                "face_skins": [15] * len(Fbd),
            }))
            self.assertEqual(copy_donor_skins(bow_m_bin, kind="bow"), (27, 15))
            self.assertEqual(copy_donor_skins(None, kind="pole"), (50, 29))
            from asset_forge.osrs_codec import decode_model
            bm_V = np.asarray(decode_model(bow_m_bin.read_bytes())["vertices"], dtype=np.float64)
            fr_m = compute_placement_frame(bm_V, kind="bow", female=False)
            fr_f = compute_placement_frame(bm_V + np.array([4.0, 5.0, 1.0]), kind="bow", female=True, male_ref_frame=fr_m)
            self.assertGreater(float(fr_f[1] @ fr_m[1]), 0.99)  # non-mirrored along axis
            self.assertGreater(float(fr_f[2] @ fr_m[2]), 0.99)  # non-mirrored belly axis

            m_wep = Mesh("shaft")
            bk_rod(m_wep, [(0, 0, -40), (0, 0, 110)], 3.0, pack(8, 3, 44), n=5)
            m_wep.part = "halo_head"
            bk_torus(m_wep, (0, 0, 130), 22.0, 4.0, pack(11, 5, 68), n=8, sect=4)
            bk_plate(m_wep, [(0, 140), (14, 155), (0, 175), (-14, 155)], 4.0, pack(32, 6, 72))
            wep_dir = tdp / "weapon_out"
            w_rep = export_weapon_forms(wep_dir, "halo_r01", m_wep, donor_male_bin=bow_m_bin, kind="bow")
            self.assertEqual(w_rep["vertex_skin"], 27)
            self.assertEqual(w_rep["face_skin"], 15)
            hs = compose_handsheet(wep_dir / "halo_r01-male.bin", wep_dir / "handsheet.png", female_bin=wep_dir / "halo_r01-female.bin", donor_key="tbow", use_native=False)
            self.assertTrue(hs["ok"], hs)
            self.assertTrue(Path(hs["out_png"]).is_file())
            silh = render_black_silhouette_sheet(wep_dir / "halo_r01-male.bin", wep_dir / "silh.png", donor_key="tbow", use_native=False)
            self.assertTrue(silh["ok"], silh)

            # Tourney Swiss matcher + swapped-order j1/j2 recording
            t_dir = tdp / "tourney"
            entries_t = {}
            for k in ("b1", "b2", "b3", "b4", "b5", "b6"):
                p_img = tdp / f"{k}.png"
                Image.new("RGB", (32, 32), (80, 90, 100)).save(p_img)
                entries_t[k] = p_img
            tr = Tourney(t_dir, "blockouts")
            tr.init(entries_t)
            matches = tr.pair_swiss(seed=42)
            self.assertEqual(len(matches), 3)
            m0 = matches[0]
            rec0 = tr.record(m0["id"], j1="A", j2="B")  # both pick x -> unanimous!
            self.assertEqual(rec0["result"], m0["x"])
            self.assertEqual(tr.table()["standings"][0]["points"], 1.0)

            # report_pierce_parts detects zero pierces on separated body
            with np.load(wep_dir / "halo_r01.npz", allow_pickle=True) as z_w:
                zw_V = z_w["V"].copy()
                zw_F = z_w["F"].copy()
            body_far = np.array([[500.0, 0.0, 500.0], [520.0, 0.0, 500.0], [510.0, -20.0, 500.0]])
            all_v = np.vstack([zw_V, body_far])
            all_f = np.vstack([zw_F, np.array([[len(zw_V), len(zw_V) + 1, len(zw_V) + 2]])])
            is_w = np.array([True] * len(zw_F) + [False])
            pp = report_pierce_parts(wep_dir / "halo_r01.npz", [(all_v, all_f, is_w)])
            self.assertTrue(pp["ok"], pp)

            # 5. boss_animation_a22 floor-clamp fixes 9.998u floor penetration -> 0.0u + death sprawl/height verification
            v_rest = np.array([[-30.0, 0.0, -20.0], [30.0, 0.0, 20.0], [0.0, -200.0, 0.0]])
            # Simulated death frame penetrating 9.998u below floor (y_osrs = +9.998 > 0)
            v_death_bad = np.array([[-110.0, 9.998, -20.0], [110.0, -30.0, 20.0], [0.0, -60.0, 0.0]])
            dv_bad = verify_death_sprawl_and_height(v_rest, [v_death_bad], y_up=False)
            self.assertFalse(dv_bad["ok"])
            self.assertFalse(dv_bad["checks"]["zero_floor_penetration"])
            v_death_fixed, _, pen_before, pen_after = clamp_posed_frame_to_floor(v_death_bad, y_up=False, seat_on_floor=True, quantize_int=True)
            self.assertAlmostEqual(pen_before, 9.998, places=3)
            self.assertEqual(pen_after, 0.0)
            dv_ok = verify_death_sprawl_and_height(v_rest, [v_death_fixed], y_up=False)
            self.assertTrue(dv_ok["ok"], dv_ok)

            # 6. workflow_lint catches post-hoc blockouts and 1-shot (<4 rounds) runs, and passes compliant runs!
            wf_proc = create_workflow("weapon_hd", "Shattered Halo Test", workspace_dir=tdp / "wf_proc", theme_world="solar_eclipse", creativity=9)
            # 6a. Post-hoc blockout (tournament timestamp AFTER r01) + 1-shot (<4 rounds) -> MUST FAIL lint!
            _srv.dispatch_tool("forge_record_round", {
                "workflow": str(tdp / "wf_proc"),
                "round_id": "r01",
                "summary": "Initial build",
                "defects_targeted": ["silhouette width"],
                "worst_3_problems_vs_peer": ["head too small", "shaft thick", "flat gold"],
                "timestamp": "2026-12-09T10:00:00Z",
            })
            _srv.dispatch_tool("forge_record_blockout_tournament", {
                "workflow": str(tdp / "wf_proc"),
                "candidates": ["b1", "b2", "b3", "b4", "b5", "b6"],
                "blind_votes": [{"match": "m1", "j1": "A", "j2": "B"}],
                "winner": "b3",
                "judged_at_gameplay_scale": True,
                "timestamp": "2026-12-09T11:00:00Z",  # AFTER r01!
            })
            l_bad = lint_workflow(load_workflow(tdp / "wf_proc"))
            self.assertFalse(l_bad["ok"], l_bad)
            bad_rules = {e["rule"] for e in l_bad["errors"]}
            self.assertIn("process:post-hoc-blockout-tournament", bad_rules)
            self.assertIn("process:insufficient-look-and-fix-rounds", bad_rules)

            # 6b. Compliant run: pre-build tournament (6 blockouts BEFORE r01) + 4 rounds r01..r04 + P9 reversal detection!
            wf_ok = create_workflow("weapon_hd", "Compliant Halo", workspace_dir=tdp / "wf_ok", theme_world="solar_eclipse", creativity=9)
            _srv.dispatch_tool("forge_record_blockout_tournament", {
                "workflow": str(tdp / "wf_ok"),
                "candidates": ["b1", "b2", "b3", "b4", "b5", "b6"],
                "blind_votes": [{"match": "m1", "j1": "A", "j2": "B"}],
                "winner": "b3",
                "judged_at_gameplay_scale": True,
                "timestamp": "2026-12-09T09:00:00Z",
            })
            for idx, (rid, summ) in enumerate([
                ("r01", "Build initial head and darken shaft bands"),
                ("r02", "Thin collar rings to clear grip"),
                ("r03", "Lift gold bevel contrast on head"),
                ("r04", "Brighten shaft bands slightly for 1x readability"),  # triggers Pitfall P9 advisory warning!
            ]):
                _srv.dispatch_tool("forge_record_round", {
                    "workflow": str(tdp / "wf_ok"),
                    "round_id": rid,
                    "summary": summ,
                    "defects_targeted": [summ],
                    "worst_3_problems_vs_peer": ["p1", "p2", "p3"],
                    "timestamp": f"2026-12-09T10:{idx * 10:02d}:00Z",
                })
            l_good = lint_workflow(load_workflow(tdp / "wf_ok"), enforce_process_gates=True)
            self.assertTrue(l_good["ok"], l_good)
            warn_rules = {w["rule"] for w in l_good["warnings"]}
            self.assertIn("process:pitfall-p9-reversal", warn_rules)

    def test_34_forge_v62_msi_wave2a_fixes(self):
        """Forge v6.2-frozen regression suite closing every MSI Blind Wave v2-A gap:
        1. `boss_kit`: keeled_section, angular_loft, ramp_paint (ΔL>=12 + REAR_LIFT), sculpted_head_with_jaw
           (2-10 tri slit eyes, open jaw, fangs), articulated_limb_and_foot (stepped joints + grounded flat z=0 foot),
           and audit_boss_folds (rejects smooth Play-Doh tubes on r01, passes angular_loft).
        2. `armour_kit.shave` zero-new-open-edges + `check_shave_no_new_open_edges` (catching deleted faces).
        3. `forge_get_playbook` MCP alias delegates cleanly to `read_guide`.
        4. `armour_tweak` diversity exemption for cohesive matching set pieces (`helm`/`body`/`legs`),
           while still failing identical distinct blockouts (`b01` vs `b02`).
        5. `object_furniture` candidate-only `material_separation >= 12 L*` (real peer Lunar Chest `0.0 L*`
           never fails a `>=12 L*` candidate!).
        6. `weapon_hd` smooth-curved staff (`0%` flat) passes `audit_wearables_gate` without demanding flat bevels.
        7. `forge_record_blind_panel` records balanced `o1`/`o2` blind panel (`judge/table.md` + vote tally +
           B-rate + verbatim non-win quotes) and seals `visual_judge` cleanly under strict gates without JEV.
        """
        import numpy as np
        from asset_forge import __version__
        from asset_forge.fable_craft import (
            Design,
            Mesh,
            Piece,
            angular_loft,
            articulated_limb_and_foot,
            audit_boss_folds,
            check_shave_no_new_open_edges,
            export_boss_bin,
            get_fable_craft_info,
            keeled_section,
            pack,
            ramp_paint,
            sculpted_head_with_jaw,
        )
        from asset_forge.gates import check_material_separation, check_visual_diversity
        from asset_forge.hd_blender_craft import audit_wearables_gate
        from asset_forge.osrs_codec import encode_model, hsl_split

        self.assertEqual(__version__, "9.2.0-frozen")
        _srv = _load_forge_mcp_server()
        self.assertEqual(len(_srv.TOOLS), EXPECTED_MCP_TOOL_COUNT)

        # Zero hardcoded paths in boss_kit.py
        bk_txt = (FORGE_ROOT / "asset_forge" / "fable_craft" / "boss_kit.py").read_text(encoding="utf-8").lower()
        self.assertNotIn("teacher-fable", bk_txt)
        self.assertNotIn("d:/work/", bk_txt)
        self.assertNotIn("d:\\work\\", bk_txt)

        info = get_fable_craft_info()
        self.assertIn("asset_forge.fable_craft.boss_kit", info["modules"])

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)

            # 1. boss_kit: keeled_section + angular_loft vs smooth Play-Doh tube + ramp_paint + head + limb/foot + audit_boss_folds
            sec8 = keeled_section(n_sides=8, rx=10.0, ry=10.0, keel_top=0.22, flat_belly=0.20, corner_sharpness=0.18)
            self.assertEqual(len(sec8), 8)
            self.assertGreater(sec8[0][1], 11.5)  # keeled dorsal peak > ry
            self.assertGreater(min(z for _, z in sec8), -9.0)  # flattened belly

            # Smooth 12-sided circular Play-Doh sausage tube MUST fail audit_boss_folds!
            m_tube = Mesh("playdoh_tube")
            t_rings = []
            for i in range(10):
                z = i * 40.0
                t_rings.append(m_tube.vs([(50.0 * np.cos(2 * np.pi * k / 12), 50.0 * np.sin(2 * np.pi * k / 12), z) for k in range(12)]))
            m_tube.loft(t_rings, pack(35, 3, 40), ("axis", (0, 0, 0), (0, 0, 1)), cap0=pack(35, 3, 40), cap1=pack(35, 3, 40))
            Vt, Ft, _, _, _ = m_tube.arrays()
            f_bad = audit_boss_folds(Vt, Ft)
            self.assertFalse(f_bad["ok"], f_bad)
            self.assertTrue(f_bad["is_smooth_tube_fail"], f_bad)

            # boss_kit angular_loft + sculpted_head_with_jaw + articulated_limb_and_foot + ramp_paint MUST pass!
            m_boss = Mesh("boss_body")
            spine = [(0.0, 0.0, i * 50.0) for i in range(7)]
            radii = [40.0, 75.0, 95.0, 105.0, 90.0, 72.0, 55.0]
            angular_loft(m_boss, spine, radii, pack(32, 2, 34), n_sides=8, keel_top=0.22, flat_belly=0.20, corner_sharpness=0.18, pulse=0.05, twist=0.18)
            V_loft, F_loft, _, _, _ = m_boss.arrays()
            f_loft = audit_boss_folds(V_loft, F_loft)
            self.assertTrue(f_loft["ok"], f_loft)
            self.assertEqual(f_loft["degenerate_tris"], 0)

            head_rep = sculpted_head_with_jaw(m_boss, origin=(0.0, -30.0, 310.0), scale=0.8)
            self.assertTrue(head_rep["ok"])
            self.assertGreaterEqual(head_rep["eye_tris"], 2)
            self.assertLessEqual(head_rep["eye_tris"], 10)
            self.assertGreater(head_rep["jaw_tris"], 0)
            self.assertGreater(head_rep["fang_tris"], 0)

            limb_rep = articulated_limb_and_foot(
                m_boss,
                [(85.0, 0.0, 180.0), (130.0, -30.0, 100.0), (125.0, -10.0, 26.0)],
                [42.0, 30.0, 22.0],
                foot_style="splayed_3claw",
                ground_z=0.0,
            )
            self.assertTrue(limb_rep["ok"], limb_rep)
            self.assertEqual(limb_rep["sole_ground_residual"], 0.0)
            self.assertGreater(limb_rep["grounded_sole_span_u"], 40.0)  # broad grounded foot, never pointy stilt!

            m_arm_foot = Mesh("armored_limb")
            af_rep = articulated_limb_and_foot(
                m_arm_foot,
                [(-85.0, 0.0, 180.0), (-120.0, -20.0, 95.0), (-115.0, -10.0, 24.0)],
                [40.0, 28.0, 20.0],
                foot_style="armored_foot",
                ground_z=0.0,
            )
            self.assertTrue(af_rep["ok"], af_rep)
            self.assertEqual(af_rep["sole_ground_residual"], 0.0)

            Vb, Fb, _, _, _ = m_boss.arrays()
            f_full = audit_boss_folds(Vb, Fb)
            self.assertTrue(f_full["ok"], f_full)

            # ramp_paint: decisive 3-step spread + automatic REAR_LIFT
            cols_lift = ramp_paint(Vb, Fb, hue=32, sat=2, light_base=34, rear_lift=2)
            cols_nolift = ramp_paint(Vb, Fb, hue=32, sat=2, light_base=34, rear_lift=0)
            L_lift = np.array([hsl_split(int(c))[2] for c in cols_lift])
            L_nolift = np.array([hsl_split(int(c))[2] for c in cols_nolift])
            self.assertGreaterEqual(int(L_lift.max() - L_lift.min()), 14)
            # Rear-facing faces must be strictly lifted by REAR_LIFT
            tri_b = Vb[Fb]
            n_b = np.cross(tri_b[:, 1] - tri_b[:, 0], tri_b[:, 2] - tri_b[:, 0])
            n_b = n_b / np.maximum(np.linalg.norm(n_b, axis=1, keepdims=True), 1e-9)
            rear_m = (n_b[:, 1] > 0.35) & (n_b[:, 2] > -0.35)
            self.assertTrue(rear_m.any())
            self.assertGreater(float(L_lift[rear_m].mean()), float(L_nolift[rear_m].mean()) + 4.0)

            exp_boss = export_boss_bin(m_boss, tdp / "boss_v62.bin", colors=cols_lift)
            self.assertTrue(exp_boss["ok"], exp_boss)

            # 2. armour_kit.shave zero-new-open-edges + check_shave_no_new_open_edges
            # Build a closed shoulder pauldron with a tall protruding Torva-style spike!
            m_sh = Mesh("pauldron")
            sh_rings = []
            for h_step, rx, rz in [(148.0, 12.0, 10.0), (154.0, 13.0, 11.0), (160.0, 11.0, 9.0), (174.0, 5.0, 5.0)]:
                sh_rings.append(m_sh.vs([(22.0 + rx * np.cos(2 * np.pi * k / 8), -h_step, rz * np.sin(2 * np.pi * k / 8)) for k in range(8)]))
            apex_v = m_sh.v((26.0, -188.0, 0.0))  # tall shoulder spike sticking way up!
            bot_v = m_sh.v((22.0, -144.0, 0.0))
            m_sh.loft([[bot_v]] + sh_rings + [[apex_v]], pack(40, 1, 34), ("from", (22.0, -156.0, 0.0)))
            Vsh, Fsh, Csh, _, _ = m_sh.arrays()
            donor_p = Piece(Vsh, Fsh, Csh, [10] * len(Fsh), [25] * len(Vsh), [25] * len(Fsh))
            before_copy = donor_p.copy()
            des = Design("shave_test", "Shave Test", {"body": donor_p})
            des.shave("body", [25], (22.0, 0.0, 155.0), (12.0, 10.0, 11.0), soft=0.0)
            chk_shave = check_shave_no_new_open_edges(before_copy, des.m["body"])
            self.assertTrue(chk_shave["ok"], chk_shave)
            self.assertLessEqual(chk_shave["open_edges_after"], chk_shave["open_edges_before"])
            self.assertEqual(chk_shave["faces_after"], chk_shave["faces_before"])

            # Deleting faces on the pauldron MUST fail check_shave_no_new_open_edges!
            broken_p = before_copy.copy()
            broken_p.keep(np.arange(len(broken_p.F)) >= 4)
            chk_hole = check_shave_no_new_open_edges(before_copy, broken_p)
            self.assertFalse(chk_hole["ok"], chk_hole)
            self.assertGreater(chk_hole["new_open_edges"], 0)

            # 3. forge_get_playbook MCP alias delegates identically to read_guide
            g_alias = _srv.dispatch_tool("forge_get_playbook", {"domain_id": "boss_hd_static"})
            g_orig = _srv.dispatch_tool("read_guide", {"domain_id": "boss_hd_static"})
            self.assertEqual(g_alias["domain_id"], "boss_hd_static")
            self.assertEqual(g_alias["contract_sha256"], g_orig["contract_sha256"])
            self.assertIn("boss_kit", g_alias["portable_playbook"])

            # 4. armour_tweak diversity exemption for matching set pieces vs distinct blockouts
            def _make_colored_box(path: Path, col_a: int, col_b: int, *, w: int = 30, h: int = 50, d: int = 24) -> Path:
                vs = [
                    (-w, 0, -d), (w, 0, -d), (w, 0, d), (-w, 0, d),
                    (-w, -h, -d), (w, -h, -d), (w, -h, d), (-w, -h, d),
                ]
                fs = [
                    (0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6),
                    (0, 4, 5), (0, 5, 1), (1, 5, 6), (1, 6, 2),
                    (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0),
                ]
                cols = [col_a] * 6 + [col_b] * 6
                path.write_bytes(encode_model({"vertices": vs, "faces": fs, "colors": cols, "priorities": [3] * 12, "render_types": [0] * 12}))
                return path

            teal_dark = pack(32, 3, 28)
            cream_bright = pack(8, 2, 74)
            p_helm = _make_colored_box(tdp / "helm.bin", teal_dark, cream_bright, w=16, h=26, d=16)
            p_body = _make_colored_box(tdp / "body.bin", teal_dark, cream_bright, w=32, h=52, d=20)
            p_legs = _make_colored_box(tdp / "legs.bin", teal_dark, cream_bright, w=24, h=60, d=18)

            div_set = check_visual_diversity(
                {"helm": p_helm, "body": p_body, "legs": p_legs},
                domain_id="armour_tweak",
                creativity=8,
            )
            self.assertTrue(div_set["ok"], div_set)
            self.assertTrue(div_set["cohesive_armour_set_exempt"], div_set)

            # Distinct blockouts sharing the same colour family MUST still fail!
            div_bo = check_visual_diversity(
                {"b01": p_body, "b02": p_legs},
                domain_id="armour_tweak",
                creativity=8,
            )
            self.assertFalse(div_bo["ok"], div_bo)
            self.assertFalse(div_bo["cohesive_armour_set_exempt"], div_bo)

            # 5. object_furniture candidate-only material_separation (>= 12 L*): real peer Lunar Chest 0.0 L* MUST NOT fail candidate!
            cand_chest = _make_colored_box(tdp / "cand_chest.bin", pack(8, 5, 76), pack(36, 2, 26), w=60, h=64, d=48)
            peer_lunar = _make_colored_box(tdp / "peer_lunar_chest.bin", pack(38, 1, 44), pack(38, 1, 45), w=58, h=60, d=46)
            mono_cand = _make_colored_box(tdp / "mono_cand.bin", pack(38, 1, 44), pack(38, 1, 45), w=58, h=60, d=46)

            ms_ok = check_material_separation(
                {"vault_chest": cand_chest, "lunar_chest": peer_lunar},
                domain_id="object_furniture",
            )
            self.assertTrue(ms_ok["ok"], ms_ok)
            self.assertIn("lunar_chest", ms_ok["comparison_peers_excluded_from_grading"])
            self.assertLess(ms_ok["peer_results_ungraded"]["lunar_chest"]["delta_L"], 5.0)
            self.assertGreaterEqual(ms_ok["candidate_results"]["vault_chest"]["delta_L"], 12.0)

            div_furn = check_visual_diversity(
                {"vault_chest": cand_chest, "lunar_chest": peer_lunar},
                domain_id="object_furniture",
            )
            self.assertTrue(div_furn["ok"], div_furn)

            ms_bad = check_material_separation(
                {"my_monochrome_chest": mono_cand, "lunar_chest": peer_lunar},
                domain_id="object_furniture",
            )
            self.assertFalse(ms_bad["ok"], ms_bad)

            # 6. weapon_hd smooth-curved staff (0% flat) passes audit_wearables_gate without flat-edge bevel contradiction!
            m_staff = Mesh("staff")
            # Tapered 10-sided smooth-curved staff shaft (240u tall) + sculpted curved halo rings (>550 tris, 0% flat, L_span >= 40)
            sh_r = []
            for i in range(13):
                z = -60.0 + i * 20.0
                rad = 5.0 + 1.5 * np.sin(i * 0.7)
                sh_r.append(m_staff.vs([(rad * np.cos(2 * np.pi * k / 10), rad * np.sin(2 * np.pi * k / 10), z) for k in range(10)]))
            m_staff.loft(sh_r, pack(8, 3, 28), ("axis", (0, 0, -60), (0, 0, 1)), cap0=pack(8, 3, 22), cap1=pack(11, 5, 74))
            # Curved sculpted crescent/halo ornament at head (z=140..180, closed torus loop!)
            n_maj, n_min = 16, 8
            halo_rings = []
            for i in range(n_maj):
                th = 2.0 * np.pi * i / n_maj
                cx_t, cz_t = 24.0 * np.cos(th), 156.0 + 24.0 * np.sin(th)
                nx_t, nz_t = np.cos(th), np.sin(th)
                pts_t = []
                for j in range(n_min):
                    ph = 2.0 * np.pi * j / n_min
                    r_t = 4.5 + 1.2 * np.cos(2 * th)
                    pts_t.append((cx_t + r_t * np.cos(ph) * nx_t, r_t * np.sin(ph), cz_t + r_t * np.cos(ph) * nz_t))
                halo_rings.append(m_staff.vs(pts_t))
            halo_rings.append(halo_rings[0])
            m_staff.loft(halo_rings, pack(11, 5, 76), ("from", (0, 0, 156)), close=True)
            Vst, Fst, Cst, FLst, _ = m_staff.arrays()
            # Ensure cache coords (x, -z, y) and integer quantization with 0/0/0 topo
            from asset_forge.hd_blender_craft import quantize_safe
            Vst_c = np.column_stack([Vst[:, 0], -Vst[:, 2], Vst[:, 1]])
            Vst_q, qst = quantize_safe(Vst_c, Fst)
            self.assertEqual(qst["zero_area"], 0, qst)
            staff_bin = tdp / "vesper_tidecaller_staff.bin"
            staff_bin.write_bytes(encode_model({
                "vertices": [(int(v[0]), int(v[1]), int(v[2])) for v in Vst_q],
                "faces": [(int(a), int(b), int(c)) for a, b, c in Fst],
                "colors": [int(c) for c in Cst],
                "priorities": [10] * len(Fst),
                "render_types": [0] * len(Fst),
            }))
            wg_staff = audit_wearables_gate(staff_bin, two_handed=True, domain_id="weapon_hd")
            self.assertTrue(wg_staff["ok"], wg_staff)
            self.assertEqual(wg_staff["weapon_craft_profile"], "smooth_sculpt_staff")
            self.assertEqual(wg_staff["metrics"]["flat_face_ratio"], 0.0)

            # 7. Legacy unticketed rows are diagnostic only, even with both orders.
            wf_bp_dir = tdp / "wf_blind_panel"
            create_workflow("weapon_hd", "Vesper Tidecaller", workspace_dir=wf_bp_dir, theme_world="tidal_observatory", creativity=8)
            bp_res = _srv.dispatch_tool("forge_record_blind_panel", {
                "workflow": str(wf_bp_dir),
                "votes": [
                    {"pair": "vs_shadow_f", "order": "o1", "winner": "A", "result": "win"},
                    {"pair": "vs_shadow_f", "order": "o2", "winner": "B", "result": "win"},
                    {"pair": "vs_scythe_s", "order": "o1", "winner": "B", "result": "loss"},
                    {"pair": "vs_scythe_s", "order": "o2", "winner": "A", "result": "split"},
                ],
                "verbatim_non_win_quotes": [
                    "Scythe silhouette reads sharper at 1x side view than the crescent staff head.",
                ],
                "model_bins": [str(staff_bin)],
            })
            self.assertFalse(bp_res["ok"], bp_res)
            self.assertEqual(bp_res["status"], "unverified_author_summary")
            self.assertEqual(bp_res["acceptance_status"], "pending_owner_verdict")
            self.assertFalse(bp_res["requires_jev_ticket"])
            self.assertTrue(Path(bp_res["table_md_path"]).is_file())
            self.assertTrue(Path(bp_res["receipt_path"]).is_file())

            # Rule 6 privacy guard STILL blocks external APIs on forge_record_blind_panel!
            bp_bad = _srv.dispatch_tool("forge_record_blind_panel", {
                "workspace_dir": str(tdp / "wf_bad_priv"),
                "domain_id": "weapon_hd",
                "judge_backend": "api.typesafe.ai",
                "wins": 4,
                "losses": 0,
                "splits": 0,
            })
            self.assertFalse(bp_bad["ok"], bp_bad)

            # Auto-discovery reports the missing ballot evidence.
            g_bp = run_all_applicable_gates(
                domain_id="weapon_hd",
                model_bins=[staff_bin],
                workflow_path=wf_bp_dir / "workflow.json",
                strict_domain_contract=True,
            )
            self.assertNotIn("visual_judge", g_bp["missing_required_gates"], g_bp)
            self.assertIn("visual_judge", g_bp["failed_required_gates"], g_bp)
            vj_rec = next((g for g in g_bp["gates"] if g.get("gate") == "visual_judge"), None)
            self.assertIsNotNone(vj_rec)
            self.assertFalse(vj_rec["ok"], vj_rec)

    def test_35_forge_v63_wave2b_fixes(self):
        """Forge v6.3-frozen regression suite closing all 3 MSI Blind Wave v2-B items:
        1. `forge_record_blind_panel` / `record_blind_panel` accepts fresh-subagent backends
           (`codex`, `spawn_agent`, `antigravity`, `research`, `claude`, `subagent`, `fresh_subagent`),
           still rejects `jev`/`self`/`single_turn` AND preserves the Rule 6 external-API privacy guard.
        2. Strict aggregator (`run_all_applicable_gates(..., strict_domain_contract=True)`) cleanly accepts
           portable diversity receipts (`portable_diversity_audit` / `diversity_audit` / `diversity-audit`)
           and standalone `check_visual_diversity` output for both `armour_tweak` and `boss_hd_static`.
        3. `boss_kit.audit_boss_silhouette_presence(V, F)` rejects compact squat quadruped turtle-lizards
           and passes towering armed/winged raid bosses (`>= 2.8 PH`, sweeping reach `> 1.25x` torso width);
           `boss_kit.verify_rear_lightness(V, F, C, min_rear_L=28)` catches dark rears before export and
           passes `ramp_paint(..., rear_lift=2)`.
        4. `domains/boss_hd_static.json` + `playbooks/boss_hd_static.md` codify anti-squat-lump + towering/Route-B
           + `r01` 3-audit checklist, `domains/LOCK.sha256` verifies 10/10 OK, and version is `6.3.0-frozen`.
        """
        import numpy as np
        from asset_forge import __version__
        from asset_forge.fable_craft import (
            Mesh,
            angular_loft,
            articulated_limb_and_foot,
            audit_boss_folds,
            audit_boss_silhouette_presence,
            export_boss_bin,
            get_fable_craft_info,
            pack,
            ramp_paint,
            sculpted_head_with_jaw,
            verify_rear_lightness,
        )
        from asset_forge.osrs_codec import encode_model
        from asset_forge.registry import inspect_domain, read_guide, verify_domain_lock

        self.assertEqual(__version__, "9.2.0-frozen")
        _srv = _load_forge_mcp_server()
        self.assertEqual(len(_srv.TOOLS), EXPECTED_MCP_TOOL_COUNT)

        lock = verify_domain_lock()
        self.assertTrue(lock["ok"], lock)
        self.assertEqual(lock["count"], 10)

        info = get_fable_craft_info()
        bk_exports = info["modules"]["asset_forge.fable_craft.boss_kit"]["exports"]
        self.assertIn("audit_boss_silhouette_presence", bk_exports)
        self.assertIn("verify_rear_lightness", bk_exports)

        # Contract & playbook checks for boss_hd_static
        boss_dom = inspect_domain("boss_hd_static")
        hb = boss_dom["hard_budgets"]
        self.assertGreaterEqual(hb["min_height_ph"], 2.8)
        self.assertGreaterEqual(hb["min_silhouette_reach_over_torso"], 1.25)
        self.assertEqual(hb["min_rear_lightness_L"], 14)
        self.assertIn("audit_boss_silhouette_presence", hb["require_r01_boss_kit_audits"])
        self.assertIn("verify_rear_lightness", hb["require_r01_boss_kit_audits"])
        self.assertIn("compact_squat_quadruped_turtle_lizard", boss_dom["legacy_forbidden_patterns"])

        boss_guide = read_guide("boss_hd_static")
        pb_low = boss_guide["portable_playbook"].lower()
        self.assertIn("compact squat quadruped", pb_low)
        self.assertIn("audit_boss_silhouette_presence", pb_low)
        self.assertIn("verify_rear_lightness", pb_low)
        self.assertIn("route b", pb_low)

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)

            # 1. forge_record_blind_panel: allow all fresh-subagent backends; reject jev/self/single_turn & external APIs
            for allowed_jb in (
                "codex",
                "spawn_agent",
                "codex/spawn_agent",
                "antigravity",
                "research",
                "claude",
                "subagent",
                "fresh_subagent",
                "claudeAgent",
            ):
                ws_ok = tdp / f"bp_{allowed_jb.replace('/', '_')}"
                res_ok = _srv.dispatch_tool("forge_record_blind_panel", {
                    "workspace_dir": str(ws_ok),
                    "domain_id": "armour_tweak",
                    "judge_backend": allowed_jb,
                    "wins": 23,
                    "losses": 1,
                    "splits": 0,
                    "verbatim_non_win_quotes": ["Side view helm plume slightly busy vs Torva."],
                })
                self.assertTrue(res_ok["checks"]["privacy_guard_ok"], allowed_jb)
                self.assertFalse(res_ok["ok"])
                self.assertFalse(res_ok["vote_tally"]["balanced_orders"])
                self.assertEqual(res_ok["acceptance_status"], "pending_owner_verdict")

            for rejected_jb in (
                "jev",
                "jev_1.14",
                "codex/jev",
                "self",
                "antigravity/self",
                "single_turn",
                "single-turn",
                "api.typesafe.ai",
                "openrouter",
                "codex/api.typesafe.ai",
                "https://evil.example.com/judge",
                "unknown_external_vendor",
            ):
                ws_bad = tdp / f"bp_bad_{abs(hash(rejected_jb))}"
                res_bad = _srv.dispatch_tool("forge_record_blind_panel", {
                    "workspace_dir": str(ws_bad),
                    "domain_id": "armour_tweak",
                    "judge_backend": rejected_jb,
                    "wins": 24,
                    "losses": 0,
                    "splits": 0,
                })
                self.assertFalse(res_bad["ok"], f"Expected {rejected_jb!r} to be rejected: {res_bad}")

            # 2. Strict aggregator cleanly accepts portable diversity receipts for armour_tweak & boss_hd_static
            def _make_box_bin(path: Path, col_a: int, col_b: int, *, w: int = 30, h: int = 50, d: int = 24) -> Path:
                vs = [
                    (-w, 0, -d), (w, 0, -d), (w, 0, d), (-w, 0, d),
                    (-w, -h, -d), (w, -h, -d), (w, -h, d), (-w, -h, d),
                ]
                fs = [
                    (0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6),
                    (0, 4, 5), (0, 5, 1), (1, 5, 6), (1, 6, 2),
                    (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0),
                ]
                cols = [col_a] * 6 + [col_b] * 6
                path.write_bytes(encode_model({"vertices": vs, "faces": fs, "colors": cols, "priorities": [3] * 12, "render_types": [0] * 12}))
                return path

            p_helm = _make_box_bin(tdp / "helm.bin", pack(32, 3, 28), pack(8, 2, 74), w=16, h=26, d=16)
            p_body = _make_box_bin(tdp / "body.bin", pack(32, 3, 28), pack(8, 2, 74), w=32, h=52, d=20)
            p_legs = _make_box_bin(tdp / "legs.bin", pack(32, 3, 28), pack(8, 2, 74), w=24, h=60, d=18)

            # 2a. armour_tweak with explicit portable_diversity_audit & diversity_audit receipts + codex blind panel
            wf_arm = tdp / "wf_armour_v63"
            create_workflow("armour_tweak", "Ashen Templar", workspace_dir=wf_arm, creativity=8)
            _srv.dispatch_tool("forge_record_blind_panel", {
                "workflow": str(wf_arm),
                "judge_backend": "codex",
                "wins": 23,
                "losses": 1,
                "splits": 0,
                "verbatim_non_win_quotes": ["Rear cape hem slightly dark on 1x walk frame."],
            })
            div_rec_path = tdp / "portable_diversity_audit.json"
            div_rec_path.write_text(json.dumps({
                "gate": "portable_diversity_audit",
                "domain_id": "armour_tweak",
                "ok": True,
                "verdict": "PASS_COHESIVE_ARMOUR_SET",
                "cohesive_armour_set_exempt": True,
            }), encoding="utf-8")
            g_arm = run_all_applicable_gates(
                domain_id="armour_tweak",
                model_bins=[p_helm, p_body, p_legs],
                extra_receipts={"portable_diversity_audit": str(div_rec_path)},
                workflow_path=wf_arm / "workflow.json",
                strict_domain_contract=True,
            )
            self.assertNotIn("visual_diversity_gate", g_arm["missing_required_gates"], g_arm)
            self.assertNotIn("visual_diversity_gate", g_arm["failed_required_gates"], g_arm)
            self.assertNotIn("visual_judge", g_arm["missing_required_gates"], g_arm)
            self.assertIn("visual_judge", g_arm["failed_required_gates"], g_arm)

            # 2b. boss_hd_static with `diversity_audit` receipt AND via named_models standalone portable diversity
            div_boss_path = tdp / "diversity_audit.json"
            div_boss_path.write_text(json.dumps({
                "gate": "diversity_audit",
                "domain_id": "boss_hd_static",
                "ok": True,
                "verdict": "PASS",
            }), encoding="utf-8")
            g_boss_rec = run_all_applicable_gates(
                domain_id="boss_hd_static",
                model_bins=[p_body],
                extra_receipts={"diversity_audit": str(div_boss_path)},
                strict_domain_contract=True,
            )
            self.assertNotIn("visual_diversity_gate", g_boss_rec["missing_required_gates"], g_boss_rec)
            self.assertNotIn("visual_diversity_gate", g_boss_rec["failed_required_gates"], g_boss_rec)

            # Direct named_models under strict_domain_contract=True (both normal & strict isolation!)
            g_arm_direct = run_all_applicable_gates(
                domain_id="armour_tweak",
                named_models={"helm": p_helm, "body": p_body, "legs": p_legs},
                strict_domain_contract=True,
            )
            self.assertNotIn("visual_diversity_gate", g_arm_direct["missing_required_gates"], g_arm_direct)
            self.assertNotIn("visual_diversity_gate", g_arm_direct["failed_required_gates"], g_arm_direct)

            # 3. boss_kit.audit_boss_silhouette_presence & verify_rear_lightness
            # 3a. Compact squat quadruped turtle-lizard MUST FAIL audit_boss_silhouette_presence!
            m_turtle = Mesh("squat_turtle")
            # Squat horizontal dome shell: width ~320u, depth ~360u, height ~200u (no wings/weapon/towering reach!)
            turtle_spine = [(0.0, -160.0 + i * 64.0, 105.0) for i in range(6)]
            turtle_rad = [(90.0, 55.0), (145.0, 82.0), (160.0, 92.0), (155.0, 88.0), (130.0, 74.0), (75.0, 48.0)]
            angular_loft(m_turtle, turtle_spine, turtle_rad, pack(28, 2, 24), n_sides=8, pulse=0.04, twist=0.14)
            # Four short stubby legs tucked tightly under the shell
            for sx in (-1.0, 1.0):
                for sy in (-1.0, 1.0):
                    articulated_limb_and_foot(
                        m_turtle,
                        [(sx * 110.0, sy * 95.0, 70.0), (sx * 128.0, sy * 105.0, 22.0)],
                        [28.0, 20.0],
                        foot_style="splayed_3claw",
                        claw_length=24.0,
                        ground_z=0.0,
                    )
            V_tur, F_tur, _, _, _ = m_turtle.arrays()
            sil_tur = audit_boss_silhouette_presence(V_tur, F_tur)
            self.assertFalse(sil_tur["ok"], sil_tur)
            self.assertTrue(sil_tur["is_compact_squat_lump"], sil_tur)
            self.assertLessEqual(sil_tur["reach_ratio"], 1.25, sil_tur)

            # 3b. Towering armed/winged humanoid-demon (>= 2.8 PH, sweeping weapon/wings > 1.25x torso) MUST PASS!
            m_titan = Mesh("towering_demon")
            # Tall upright torso from z=160..540 (total height with head & crown > 580u = 3.05 PH, torso width ~175u)
            torso_spine = [(0.0, 0.0, 160.0 + i * 64.0) for i in range(7)]
            torso_rad = [(72.0, 54.0), (78.0, 58.0), (66.0, 50.0), (84.0, 62.0), (96.0, 68.0), (82.0, 58.0), (54.0, 44.0)]
            angular_loft(m_titan, torso_spine, torso_rad, pack(2, 4, 34), n_sides=8, pulse=0.05, twist=0.18)
            # Grounded articulated legs from hips z=180 down to z=0
            for sx in (-1.0, 1.0):
                articulated_limb_and_foot(
                    m_titan,
                    [(sx * 52.0, 0.0, 180.0), (sx * 64.0, -18.0, 95.0), (sx * 58.0, -6.0, 22.0)],
                    [34.0, 26.0, 20.0],
                    foot_style="armored_foot",
                    ground_z=0.0,
                )
            # Sculpted head at top (z=530)
            sculpted_head_with_jaw(m_titan, origin=(0.0, -24.0, 535.0), scale=0.72)
            # Sweeping demonic wings / halberd reaching x = +-290u (> 2.5x torso width!)
            for sx in (-1.0, 1.0):
                wing_spine = [
                    (sx * 76.0, 32.0, 430.0),
                    (sx * 165.0, 58.0, 520.0),
                    (sx * 265.0, 72.0, 585.0),
                    (sx * 310.0, 48.0, 460.0),
                ]
                angular_loft(
                    m_titan,
                    wing_spine,
                    [(26.0, 16.0), (22.0, 12.0), (16.0, 9.0), (0.0, 0.0)],
                    pack(4, 5, 40),
                    n_sides=5,
                    pulse=0.04,
                    twist=0.10,
                )
            V_tit, F_tit, _, _, _ = m_titan.arrays()
            sil_tit = audit_boss_silhouette_presence(V_tit, F_tit)
            self.assertTrue(sil_tit["ok"], sil_tit)
            self.assertFalse(sil_tit["is_compact_squat_lump"], sil_tit)
            self.assertGreaterEqual(sil_tit["height_ph"], 2.8, sil_tit)
            self.assertGreater(sil_tit["reach_ratio"], 1.25, sil_tit)
            self.assertTrue(audit_boss_folds(V_tit, F_tit)["ok"])

            # 3c. verify_rear_lightness: explicit legacy threshold args still catch dark rears; REAR_LIFT MUST PASS!
            C_dark_rear = np.full(len(F_tit), pack(2, 4, 14), dtype=np.int64)
            rl_bad = verify_rear_lightness(
                V_tit, F_tit, C_dark_rear, min_rear_L=28, dark_L_threshold=18, max_dark_rear_share=0.20
            )
            self.assertFalse(rl_bad["ok"], rl_bad)
            self.assertLess(rl_bad["mean_rear_L"], 28.0)
            self.assertGreaterEqual(rl_bad["rear_below_L18_share"], 0.20)

            C_lifted = ramp_paint(V_tit, F_tit, hue=2, sat=4, light_base=34, rear_lift=2)
            rl_ok = verify_rear_lightness(
                V_tit, F_tit, C_lifted, min_rear_L=28, dark_L_threshold=18, max_dark_rear_share=0.20
            )
            self.assertTrue(rl_ok["ok"], rl_ok)
            self.assertGreaterEqual(rl_ok["mean_rear_L"], 28.0)
            self.assertLess(rl_ok["rear_below_L18_share"], 0.20)

            exp_tit = export_boss_bin(m_titan, tdp / "titan_v63.bin", colors=C_lifted)
            self.assertTrue(exp_tit["ok"], exp_tit)
            self.assertTrue(exp_tit["rear_lightness_audit"]["ok"], exp_tit["rear_lightness_audit"])
            self.assertTrue(exp_tit["silhouette_presence_audit"]["ok"], exp_tit["silhouette_presence_audit"])

    def test_36_forge_v70_route_b_and_strong_parity(self):
        """Forge v7.0-frozen regression suite closing the MSI-vs-Goal-v6-Strong visual gap:
        1. Portable Fable Route B pipeline (`trellis_route_b`): `discover_trellis_runtime` (zero
           token printing/leakage), Rule 6 upload refusal on `study/`/`peer/`/`real_`/`cache/` paths,
           pure-NumPy/SciPy `reduce_and_paint_osrs_crisp` (Lab MRF + island cleanup + grounded OSRS
           HSL + QEM + 0 degenerate faces -> valid rev-239 `.bin`), and PIL/NumPy 6-camera
           `render_six_view_overlay` (`target | ours | overlay` with IoU).
        2. `boss_kit.paint_by_material_role` (material & plane-role painting with gentle rear lift,
           NEVER angle-based pastel paint) and `audit_osrs_palette_groundedness` (in `boss_kit` &
           `mesh_audit`) catching neon mint / baby-blue / periwinkle while passing grounded dark
           obsidian / crimson / bone / antique gold + tiny glowing eye accent.
        3. `forge_trellis_status` MCP tool (84 tools, `7.0.0-frozen`), `BLIND_JUDGE_ANTI_FOOLING_RUBRIC`
           (Pitfall P14), `MINIMUM_ROUNDS_BY_DOMAIN` (`8/8/10/8/6/6/6/6`), overhauled 8 craft
           playbooks & contracts, and LF-normalized `domains/LOCK.sha256` (`10/10 OK`).
        """
        import numpy as np
        from asset_forge import __version__
        from asset_forge.fable_craft import (
            Mesh,
            angular_loft,
            audit_osrs_palette_groundedness,
            discover_trellis_runtime,
            generate_trellis2_glb,
            get_fable_craft_info,
            glb_to_raw_npz,
            pack,
            paint_by_material_role,
            reduce_and_paint_osrs_crisp,
            render_six_view_overlay,
            trellis_route_b,
            unpack,
        )
        from asset_forge.gates import check_minimum_rounds_by_domain
        from asset_forge.mesh_audit import audit_osrs_palette_groundedness as ma_audit_pal
        from asset_forge.osrs_codec import encode_model, verify_roundtrip
        from asset_forge.registry import inspect_domain, read_guide, verify_domain_lock
        from asset_forge.workflow import (
            BLIND_JUDGE_ANTI_FOOLING_RUBRIC,
            MINIMUM_ROUNDS_BY_DOMAIN,
            build_blind_judge_prompt,
        )

        self.assertEqual(__version__, "9.2.0-frozen")
        _srv = _load_forge_mcp_server()
        self.assertEqual(len(_srv.TOOLS), EXPECTED_MCP_TOOL_COUNT)
        self.assertIn("forge_trellis_status", {t["name"] for t in _srv.TOOLS})

        lock = verify_domain_lock()
        self.assertTrue(lock["ok"], lock)
        self.assertEqual(lock["count"], 10)

        # Zero hardcoded workstation paths in trellis_route_b.py
        trb_txt = (FORGE_ROOT / "asset_forge" / "fable_craft" / "trellis_route_b.py").read_text(encoding="utf-8").lower()
        self.assertNotIn("teacher-fable", trb_txt)
        self.assertNotIn("d:/work/", trb_txt)
        self.assertNotIn("d:\\work\\", trb_txt)

        # Re-export & get_fable_craft_info verification
        info = get_fable_craft_info()
        self.assertIn("asset_forge.fable_craft.trellis_route_b", info["modules"])
        self.assertIs(trellis_route_b.discover_trellis_runtime, discover_trellis_runtime)
        self.assertIs(ma_audit_pal, audit_osrs_palette_groundedness)
        for fn_name in (
            "discover_trellis_runtime",
            "generate_trellis2_glb",
            "glb_to_raw_npz",
            "reduce_and_paint_osrs_crisp",
            "render_six_view_overlay",
        ):
            self.assertIn(fn_name, info["modules"]["asset_forge.fable_craft.trellis_route_b"]["exports"])
        bk_exports = info["modules"]["asset_forge.fable_craft.boss_kit"]["exports"]
        self.assertIn("paint_by_material_role", bk_exports)
        self.assertIn("audit_osrs_palette_groundedness", bk_exports)

        # 1. discover_trellis_runtime & forge_trellis_status MCP tool (never leaks token!)
        rt = discover_trellis_runtime()
        self.assertEqual(rt["space"], "microsoft/TRELLIS.2")
        self.assertIn("ok", rt)
        self.assertIn("python_exe", rt)
        self.assertIn("has_hf_token", rt)
        self.assertIsInstance(rt["has_hf_token"], bool)
        for v in rt.values():
            if isinstance(v, str):
                self.assertFalse(v.startswith("hf_"), "Must never leak a raw HF token!")
        if os.environ.get("HF_TOKEN", "").strip():
            self.assertNotIn(os.environ["HF_TOKEN"].strip(), json.dumps(rt))

        mcp_rt = _srv.dispatch_tool("forge_trellis_status", {})
        self.assertEqual(mcp_rt["space"], "microsoft/TRELLIS.2")
        self.assertEqual(mcp_rt["has_hf_token"], rt["has_hf_token"])
        self.assertEqual(mcp_rt["python_exe"], rt["python_exe"])

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)

            # 2. Rule 6 upload refusal on study/, peer/, real_, cache/ paths BEFORE any network call!
            for bad_rel in (
                "study/real_boss_render.png",
                "peer/torva_ref.png",
                "renders/real_yama_hero.png",
                "cache/rev239_dump.png",
            ):
                bad_p = tdp / bad_rel
                bad_p.parent.mkdir(parents=True, exist_ok=True)
                Image.new("RGB", (32, 32), (100, 100, 100)).save(bad_p)
                refusal = generate_trellis2_glb(bad_p, tdp / "out.glb")
                self.assertFalse(refusal["ok"], refusal)
                self.assertEqual(refusal["status"], "rule6_upload_refused", refusal)

            # Missing GLB cleanly returns missing_glb
            g_miss = glb_to_raw_npz(tdp / "nonexistent.glb", tdp / "raw.npz")
            self.assertFalse(g_miss["ok"])
            self.assertEqual(g_miss["status"], "missing_glb")

            # 3. reduce_and_paint_osrs_crisp: synthetic multi-material 3D organic mesh -> crisp grounded OSRS mesh
            m_org = Mesh("organic_boss")
            spine = [(0.0, 0.0, float(z)) for z in np.linspace(0.0, 320.0, 17)]
            rads = [(42.0 + 28.0 * np.sin(i * 0.45), 34.0 + 22.0 * np.sin(i * 0.45)) for i in range(17)]
            angular_loft(m_org, spine, rads, pack(1, 5, 28), n_sides=10, pulse=0.05, twist=0.14)
            V_in, F_in, _, _, _ = m_org.arrays()
            self.assertGreater(len(F_in), 240)

            # Synthetic 4-material RGB (including bright mint-pastel band that MUST be grounded!)
            cent_z = V_in[F_in].mean(axis=1)[:, 2]
            C_rgb = np.zeros((len(F_in), 3), dtype=np.float64)
            C_rgb[cent_z < 80.0] = [0.22, 0.20, 0.24]        # dark obsidian base
            C_rgb[(cent_z >= 80.0) & (cent_z < 170.0)] = [0.55, 0.14, 0.12]  # deep crimson body
            C_rgb[(cent_z >= 170.0) & (cent_z < 250.0)] = [0.40, 0.95, 0.78] # neon mint (must be grounded!)
            C_rgb[cent_z >= 250.0] = [0.80, 0.66, 0.34]      # antique gold crown
            # Inject 3 noisy single-face speckles to verify MRF + island_cleanup removes them
            C_rgb[10] = [0.95, 0.10, 0.95]
            C_rgb[45] = [0.10, 0.95, 0.95]
            C_rgb[90] = [0.95, 0.95, 0.10]

            imp_mask = np.where(V_in[:, 2] > 240.0, 4.0, 1.0)
            V_out, F_out, C_packed = reduce_and_paint_osrs_crisp(
                V_in,
                F_in,
                C_rgb,
                target_tris=140,
                n_materials=4,
                tone_steps=4,
                importance_mask=imp_mask,
            )
            self.assertGreater(len(F_out), 20)
            self.assertLessEqual(len(F_out), 150)
            self.assertEqual(len(C_packed), len(F_out))
            # Zero degenerate triangles
            tri_o = V_out[F_out]
            areas_o = 0.5 * np.linalg.norm(np.cross(tri_o[:, 1] - tri_o[:, 0], tri_o[:, 2] - tri_o[:, 0]), axis=1)
            self.assertEqual(int((areas_o <= 1e-6).sum()), 0)
            # Grounded palette (no neon pastel washout!)
            pal_red = audit_osrs_palette_groundedness(C_packed)
            self.assertTrue(pal_red["ok"], pal_red)
            # Ready-to-encode rev-239 `.bin` roundtrip!
            raw_bin = encode_model({
                "vertices": [(int(round(v[0])), int(round(-v[2])), int(round(v[1]))) for v in V_out],
                "faces": [(int(a), int(b), int(c)) for a, b, c in F_out],
                "colors": [int(c) for c in C_packed],
                "priorities": [0] * len(F_out),
                "render_types": [0] * len(F_out),
            })
            bin_p = tdp / "route_b_reduced.bin"
            bin_p.write_bytes(raw_bin)
            self.assertTrue(verify_roundtrip([bin_p])["ok"])

            # 4. render_six_view_overlay (PIL/NumPy only, target | ours | overlay)
            raw_npz = tdp / "raw-master.npz"
            ours_npz = tdp / "ours-r01.npz"
            np.savez(raw_npz, V=V_in, F=F_in, C_rgb=C_rgb)
            np.savez(ours_npz, V=V_out, F=F_out, C_packed=C_packed)
            ov_png = tdp / "six_view_overlay.png"
            ov_res = render_six_view_overlay(raw_npz, ours_npz, ov_png, tile_w=120, tile_h=140)
            self.assertTrue(ov_res["ok"], ov_res)
            self.assertTrue(ov_png.is_file())
            self.assertEqual(ov_res["size"], [120 * 6, 140 * 3])
            self.assertGreater(ov_res["mean_iou"], 0.50, ov_res)
            with Image.open(ov_png) as im_ov:
                self.assertEqual(im_ov.size, (120 * 6, 140 * 3))

            # 5. boss_kit.paint_by_material_role & audit_osrs_palette_groundedness
            roles = []
            for fi in range(len(F_out)):
                if fi < 4:
                    roles.append("eye")
                elif fi % 5 == 0:
                    roles.append("underside")
                elif fi % 5 == 1:
                    roles.append("bone")
                elif fi % 5 == 2:
                    roles.append("gold")
                else:
                    roles.append("dorsal")
            pmap = {
                "dorsal": pack(1, 5, 26),     # dark oxblood crimson
                "underside": pack(40, 1, 18), # dark obsidian underside
                "bone": pack(8, 2, 58),       # ivory bone
                "gold": pack(7, 4, 44),       # antique gold
                "eye": pack(5, 7, 68),        # hot glowing amber focal eye (1 accent)
            }
            C_roles = paint_by_material_role(V_out, F_out, roles, pmap, rear_lift=1)
            self.assertEqual(len(C_roles), len(F_out))
            # Glowing eyes keep exact colour (no rear lift override); grounded palette passes cleanly!
            self.assertTrue(all(int(C_roles[i]) == pmap["eye"] for i in range(4)))
            pal_ok = audit_osrs_palette_groundedness(C_roles)
            self.assertTrue(pal_ok["ok"], pal_ok)
            self.assertFalse(pal_ok["is_cartoon_pastel_fail"])

            # Neon mint-green plastic boss (`Orath`) MUST FAIL!
            C_mint = np.array([pack(24, 5, 72)] * 70 + [pack(40, 1, 24)] * 30, dtype=np.int64)
            pal_mint = audit_osrs_palette_groundedness(C_mint)
            self.assertFalse(pal_mint["ok"], pal_mint)
            self.assertTrue(pal_mint["is_cartoon_pastel_fail"])
            self.assertTrue(pal_mint["dominant_primary_is_cartoon_pastel"])

            # Baby-blue / periwinkle (`Vesper Ward` / `Vesper Wake` / `Vesper the Bell Harrier`) MUST FAIL!
            C_peri = np.array([pack(41, 4, 68)] * 65 + [pack(8, 2, 56)] * 35, dtype=np.int64)
            pal_peri = audit_osrs_palette_groundedness(C_peri)
            self.assertFalse(pal_peri["ok"], pal_peri)
            self.assertTrue(pal_peri["is_cartoon_pastel_fail"])

            # Dark obsidian + crimson + antique gold + 3% glowing cyan eye MUST PASS!
            C_grounded = np.array(
                [pack(40, 1, 22)] * 50 + [pack(1, 5, 28)] * 32 + [pack(7, 4, 46)] * 15 + [pack(32, 7, 72)] * 3,
                dtype=np.int64,
            )
            pal_grounded = audit_osrs_palette_groundedness(C_grounded)
            self.assertTrue(pal_grounded["ok"], pal_grounded)

            # 6. Pitfall P14 Anti-Fooling Rubric, MINIMUM_ROUNDS_BY_DOMAIN & overhauled playbooks/contracts
            self.assertEqual(
                MINIMUM_ROUNDS_BY_DOMAIN,
                {
                    "boss_hd_static": 8,
                    "weapon_hd": 8,
                    "armour_tweak": 10,
                    "object_furniture": 8,
                    "room_lair_hd": 6,
                    "boss_animation_a22": 6,
                    "vfx_spotanim": 6,
                    "ui_interface": 6,
                },
            )
            self.assertIn("Do NOT be fooled by bright pastel/neon colours", BLIND_JUDGE_ANTI_FOOLING_RUBRIC)
            prompt_p14 = build_blind_judge_prompt("weapon_hd")
            self.assertIn("Pitfall P14", prompt_p14)
            self.assertIn("plain single-shape hooks on sticks", prompt_p14)

            # Verify check_minimum_rounds_by_domain + linter enforce_strong_rounds=True
            self.assertFalse(check_minimum_rounds_by_domain("armour_tweak", {"rounds": [{"round_id": f"r{i:02d}"} for i in range(1, 5)]}, strict_strong=True)["ok"])
            self.assertTrue(check_minimum_rounds_by_domain("armour_tweak", {"rounds": [{"round_id": f"r{i:02d}"} for i in range(1, 11)]}, strict_strong=True)["ok"])

            wf_v7 = create_workflow("weapon_hd", "Shattered Halo v7", workspace_dir=tdp / "wf_v7", theme_world="solar_eclipse", creativity=9)
            _srv.dispatch_tool("forge_record_blockout_tournament", {
                "workflow": str(tdp / "wf_v7"),
                "candidates": ["b1", "b2", "b3", "b4", "b5", "b6"],
                "blind_votes": [{"match": "m1", "j1": "A", "j2": "B"}],
                "winner": "b2",
                "judged_at_gameplay_scale": True,
                "timestamp": "2026-12-10T09:00:00Z",
            })
            for i in range(1, 5):
                _srv.dispatch_tool("forge_record_round", {
                    "workflow": str(tdp / "wf_v7"),
                    "round_id": f"r{i:02d}",
                    "summary": f"Round {i} geometry refinement",
                    "defects_targeted": [f"defect_{i}"],
                    "timestamp": f"2026-12-10T10:{i:02d}:00Z",
                })
            # Backward compatible default lint passes 4 rounds with v7 warning, strict strong rounds rejects < 8!
            l_compat = lint_workflow(load_workflow(tdp / "wf_v7"), enforce_process_gates=True)
            self.assertTrue(l_compat["ok"], l_compat)
            self.assertIn("process:below-v7-strong-round-target", {w["rule"] for w in l_compat["warnings"]})
            l_strict = lint_workflow(load_workflow(tdp / "wf_v7"), enforce_process_gates=True, enforce_strong_rounds=True)
            self.assertFalse(l_strict["ok"], l_strict)

            # Verify all 8 overhauled craft playbooks carry Pitfall P14 + domain-specific v7 upgrades
            expected_pb_phrases = {
                "boss_hd_static": ["trellis_route_b", "paint_by_material_role", "audit_osrs_palette_groundedness", "pitfall p14"],
                "weapon_hd": ["render_six_view_overlay", "raw-master.npz", "plain smooth hook", "pitfall p14"],
                "armour_tweak": ["card_r17.png", "1.5 u", "periwinkle", "pitfall p14"],
                "object_furniture": ["plain generic brown wooden chests", "stepped stone", "pitfall p14"],
                "room_lair_hd": ["flat grey slabs", "gothic/temple perimeter walls", "corner braziers", "pitfall p14"],
                "boss_animation_a22": ["baby-blue stick-figure", "0.00 u", "pitfall p14"],
                "ui_interface": ["#00c800", "#c80000", "mini-toolbars", "pitfall p14"],
                "vfx_spotanim": ["post-peak breakup", "spreading ground hazard", "pitfall p14"],
            }
            for did, phrases in expected_pb_phrases.items():
                pb = read_guide(did)["portable_playbook"].lower()
                for ph in phrases:
                    self.assertIn(ph, pb, f"Playbook {did} missing v7 phrase {ph!r}")
                dom = inspect_domain(did)
                self.assertEqual(dom["hard_budgets"]["strong_target_look_and_fix_rounds"], MINIMUM_ROUNDS_BY_DOMAIN[did])

    def test_37_forge_v71_zero_coaching_fable_parity(self):
        """Forge v7.2.0-frozen regression suite verifying all 8 zero-coaching Fable Strong parity fixes."""
        import numpy as np
        from PIL import Image

        from asset_forge import __version__
        from asset_forge.a22_rig_builder import run_portable_stretchcheck
        from asset_forge.doctor import get_agent_bootstrap
        from asset_forge.fable_craft import (
            BOSS_TOURNAMENT_YAWS_OSRS,
            FORTIS_FOUR_YAWS_OSRS,
            Mesh,
            anim_kit,
            angular_loft,
            armour_kit,
            audit_osrs_palette_groundedness,
            check_neck_collar_coverage,
            compose_weapon_tournament_sheet,
            deg_to_osrs_yaw,
            lair_kit,
            osrs_yaw_to_deg,
            pack,
            reduce_and_paint_osrs_crisp,
            ui_kit,
            vfx_kit,
        )
        from asset_forge.gates import check_stretchcheck, check_visual_diversity
        from asset_forge.linter import lint_workflow
        from asset_forge.mesh_audit import is_comparison_peer_name
        from asset_forge.osrs_codec import encode_model
        from asset_forge.registry import inspect_domain, verify_domain_lock
        from asset_forge.workflow import create_workflow, load_workflow

        self.assertEqual(__version__, "9.2.0-frozen")
        self.assertTrue(verify_domain_lock()["ok"])
        _srv = _load_forge_mcp_server()
        self.assertEqual(len(_srv.TOOLS), EXPECTED_MCP_TOOL_COUNT)

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)

            # 1. Visual diversity gate: peer-inclusive boss_hd_static PASSES for 1 candidate + 2 high-sim real peers,
            #    while 2 near-identical candidates STILL FAIL!
            def _box_bin(path: Path, c1: int, c2: int, w: int = 80, h: int = 120, d: int = 80) -> Path:
                hw, hd = w // 2, d // 2
                vs = [
                    (-hw, 0, -hd), (hw, 0, -hd), (hw, 0, hd), (-hw, 0, hd),
                    (-hw, -h, -hd), (hw, -h, -hd), (hw, -h, hd), (-hw, -h, hd),
                ]
                fs = [
                    (0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6),
                    (0, 4, 5), (0, 5, 1), (1, 5, 6), (1, 6, 2),
                    (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0),
                ]
                cols = [c1] * 6 + [c2] * 6
                path.write_bytes(encode_model({"vertices": vs, "faces": fs, "colors": cols, "priorities": [0] * 12, "render_types": [0] * 12}))
                return path

            self.assertTrue(is_comparison_peer_name("real_yama"))
            self.assertTrue(is_comparison_peer_name("real_araxxor"))
            self.assertTrue(is_comparison_peer_name("stock_oathplate"))
            self.assertTrue(is_comparison_peer_name("peer_sol"))
            self.assertFalse(is_comparison_peer_name("knellmaw_boss"))

            p_cand1 = _box_bin(tdp / "knellmaw.bin", pack(1, 5, 28), pack(8, 2, 56))
            p_cand2 = _box_bin(tdp / "knellmaw_clone.bin", pack(1, 5, 28), pack(8, 2, 56))
            p_yama = _box_bin(tdp / "real_yama.bin", pack(2, 4, 24), pack(7, 3, 44))
            p_arax = _box_bin(tdp / "real_araxxor.bin", pack(2, 4, 24), pack(7, 3, 44))

            # Single boss candidate + 2 identical real peers (peer_vs_peer == 1.0 > 0.55) MUST PASS!
            div_boss_peers = check_visual_diversity(
                {"knellmaw_boss": p_cand1, "real_yama": p_yama, "real_araxxor": p_arax},
                domain_id="boss_hd_static",
                creativity=10,
            )
            self.assertTrue(div_boss_peers["ok"], div_boss_peers)
            self.assertEqual(div_boss_peers["candidates"], ["knellmaw_boss"])
            self.assertEqual(sorted(div_boss_peers["comparison_peers_excluded_from_grading"]), ["real_araxxor", "real_yama"])

            # Two near-identical candidates MUST STILL FAIL (even with peers present)!
            div_boss_clones = check_visual_diversity(
                {"knellmaw_a": p_cand1, "knellmaw_b": p_cand2, "real_yama": p_yama},
                domain_id="boss_hd_static",
                creativity=10,
            )
            self.assertFalse(div_boss_clones["ok"], div_boss_clones)

            # 2. Portable stretchcheck: organic skinned joint < 2.00x PASSES, rigid plate > 1.12x FAILS,
            #    collapsed (< 5% area) or inverted face FAILS!
            V_rest = np.array([
                [0.0, 0.0, 0.0], [10.0, 0.0, 0.0], [10.0, -10.0, 0.0], [0.0, -10.0, 0.0],
                [0.0, -20.0, 0.0], [10.0, -20.0, 0.0],
            ], dtype=np.float64)
            F_tri = np.array([
                [0, 1, 2], [0, 2, 3],
                [3, 2, 5], [3, 5, 4],
            ], dtype=np.int32)
            # Bottom quad (verts 0,1,2,3) is rigid plate; top quad (verts 4,5) is organic joint
            rig_mask = np.array([True, True, True, True, False, False], dtype=bool)

            # Organic joint stretches 1.73x (< 2.00x), rigid plate stays 1.00x -> MUST PASS!
            V_org_ok = V_rest.copy()
            V_org_ok[4:, 1] = -27.3
            sc_ok = run_portable_stretchcheck(V_rest=V_rest, F=F_tri, posed_frames=[V_org_ok], rigid_vert_mask=rig_mask)
            self.assertTrue(sc_ok["ok"], sc_ok)
            self.assertGreater(sc_ok["max_organic_strain"], 1.50)
            self.assertLessEqual(sc_ok["max_organic_strain"], 2.00)
            self.assertEqual(sc_ok["rigid_edges_gt_1_12x"], 0)

            # Rigid plate stretches 1.25x (> 1.12x) -> MUST FAIL!
            V_rig_bad = V_rest.copy()
            V_rig_bad[1, 0] = 12.5
            V_rig_bad[2, 0] = 12.5
            sc_rig_bad = run_portable_stretchcheck(V_rest=V_rest, F=F_tri, posed_frames=[V_rig_bad], rigid_vert_mask=rig_mask)
            self.assertFalse(sc_rig_bad["ok"], sc_rig_bad)
            self.assertGreater(sc_rig_bad["rigid_edges_gt_1_12x"], 0)

            # Collapsed face (< 5% area) -> MUST FAIL!
            V_col_bad = V_rest.copy()
            V_col_bad[4, 1] = -10.1
            V_col_bad[5, 1] = -10.1
            sc_col_bad = run_portable_stretchcheck(V_rest=V_rest, F=F_tri, posed_frames=[V_col_bad], rigid_vert_mask=rig_mask)
            self.assertFalse(sc_col_bad["ok"], sc_col_bad)
            self.assertGreater(sc_col_bad["collapsed_faces"], 0)

            # Inverted face (top vertices pulled below middle edge) -> MUST FAIL!
            V_inv_bad = V_rest.copy()
            V_inv_bad[4, 1] = -5.0
            V_inv_bad[5, 1] = -5.0
            sc_inv_bad = run_portable_stretchcheck(V_rest=V_rest, F=F_tri, posed_frames=[V_inv_bad], rigid_vert_mask=rig_mask)
            self.assertFalse(sc_inv_bad["ok"], sc_inv_bad)
            self.assertGreater(sc_inv_bad["inverted_faces"], 0)

            # gates.check_stretchcheck standalone receipt wiring (Knellmaw organic 1.7356x, 0 rigid > 1.12x -> PASS)
            rec_p = tdp / "knellmaw_stretch.json"
            rec_p.write_text(json.dumps({
                "rigid_max_edge_strain": 1.01,
                "rigid_edges_gt_1_12x": 0,
                "max_organic_strain": 1.7356,
                "collapsed_faces": 0,
                "inverted_faces": 0,
            }), encoding="utf-8")
            g_sc = check_stretchcheck(receipt_json=rec_p)
            self.assertTrue(g_sc["ok"], g_sc)
            dom_a22 = inspect_domain("boss_animation_a22")["hard_budgets"]
            self.assertEqual(dom_a22["rigid_edge_strain_max"], 1.12)
            self.assertEqual(dom_a22["organic_joint_strain_max"], 2.0)

            # 3. Upgraded trellis_route_b.reduce_and_paint_osrs_crisp (fair_boundaries + relax_interior + flip + collapse_needles + auto focal importance)
            m_rb = Mesh("crab_boss")
            spine = [(0.0, 0.0, float(z)) for z in np.linspace(0.0, 300.0, 15)]
            rads = [(40.0 + 18.0 * np.sin(i * 0.4), 32.0 + 14.0 * np.sin(i * 0.4)) for i in range(15)]
            angular_loft(m_rb, spine, rads, pack(1, 5, 28), n_sides=9, pulse=0.05, twist=0.14)
            V_rb, F_rb, _, _, _ = m_rb.arrays()
            cz_rb = V_rb[F_rb].mean(axis=1)[:, 2]
            C_rb = np.zeros((len(F_rb), 3), dtype=np.float64)
            C_rb[cz_rb < 100.0] = [0.22, 0.18, 0.20]
            C_rb[(cz_rb >= 100.0) & (cz_rb < 210.0)] = [0.62, 0.22, 0.14]
            C_rb[cz_rb >= 210.0] = [0.45, 0.96, 0.80]  # neon mint must be grounded!
            Vo, Fo, Co = reduce_and_paint_osrs_crisp(
                V_rb, F_rb, C_rb, target_tris=120, n_materials=3, tone_steps=4,
                importance_mask=None, use_blender_ao=False, auto_focal_importance=True,
            )
            self.assertGreater(len(Fo), 24)
            self.assertLessEqual(len(Fo), 130)
            self.assertTrue(audit_osrs_palette_groundedness(Co)["ok"])

            # 4. armour_kit female jaw=0 arg & check_neck_collar_coverage + camera yaw standardization + weapon tournament sheet
            cmd_f = armour_kit._build_w1b_shot_cmd("w1b_lab.exe", "cache", "out.bmp", "item:26382", gender=1)
            self.assertIn("jaw=0", cmd_f)
            cmd_m = armour_kit._build_w1b_shot_cmd("w1b_lab.exe", "cache", "out.bmp", "item:26382", gender=0)
            self.assertNotIn("jaw=0", cmd_m)
            cmd_f_ovr = armour_kit._build_w1b_shot_cmd("w1b_lab.exe", "cache", "out.bmp", "jaw=12+item:26382", gender=1)
            self.assertNotIn("jaw=0", cmd_f_ovr)

            # Collar coverage: covered (helm bottom 162u, body top 165u -> 0u gap) vs floating gap (helm bottom 175u -> 10u gap)
            body_ok = {"vertices": [(-10, -165, -8), (10, -165, -8), (-10, -165, 8), (10, -165, 8), (-10, -120, 0), (10, -120, 0)]}
            helm_ok = {"vertices": [(-9, -162, -9), (9, -162, -9), (-9, -162, 7), (9, -162, 7), (0, -196, 0)]}
            helm_gap = {"vertices": [(-9, -175, -9), (9, -175, -9), (-9, -175, 7), (9, -175, 7), (0, -196, 0)]}
            self.assertTrue(check_neck_collar_coverage(helm_ok, body_ok)["ok"])
            gap_res = check_neck_collar_coverage(helm_gap, body_ok)
            self.assertFalse(gap_res["ok"], gap_res)
            self.assertGreater(gap_res["max_gap_u"], 4.0)

            self.assertEqual(FORTIS_FOUR_YAWS_OSRS, (0, 512, 1024, 1536))
            self.assertEqual(BOSS_TOURNAMENT_YAWS_OSRS, (0, 256, 512, 1024))
            self.assertEqual(deg_to_osrs_yaw(90.0), 512)
            self.assertEqual(osrs_yaw_to_deg(1024), 180.0)

            # Unscaled 1x weapon tournament sheet (pastes 1:1 without shrinking)
            w_tiles = {}
            for k in range(6):
                tp = tdp / f"wep_{k}.png"
                Image.new("RGB", (250, 215), (30 + k * 20, 40, 60)).save(tp)
                w_tiles[f"b{k+1}"] = tp
            ts_res = compose_weapon_tournament_sheet(w_tiles, tdp / "wep_tourney.png", cols=3)
            self.assertTrue(ts_res["ok"], ts_res)
            self.assertTrue(ts_res["unscaled_1x_native"])
            self.assertEqual(ts_res["cell_size"], [250, 215])
            self.assertTrue(all(c["scale_factor"] == 1.0 and c["pasted_size"] == [250, 215] for c in ts_res["candidates"]))

            # 5. New portable kits: lair_kit, vfx_kit, ui_kit, anim_kit
            # lair_kit
            m_lair = lair_kit.build_boss_dais_and_radial_floor(arena_tiles=16, dais_radius_tiles=3.5)
            lair_kit.build_perimeter_walls_open_south(m_lair, arena_tiles=16, wall_height_u=480.0, south_rim_height_u=64.0)
            Vl, Fl, Cl, _, _ = m_lair.arrays()
            occl = lair_kit.check_camera_sightline_occlusion(Vl, Fl, combat_half_tiles=6.0)
            self.assertTrue(occl["ok"], occl)
            # Adding a tall blocking South wall inside the camera corridor MUST fail
            m_blocked = lair_kit.build_gothic_wall_bay(None, center=(0.0, 0.0, -960.0), width_u=512.0, height_u=420.0)
            Vb, Fb, _, _, _ = m_blocked.arrays()
            occl_bad = lair_kit.check_camera_sightline_occlusion(Vb, Fb, combat_half_tiles=6.0)
            self.assertFalse(occl_bad["ok"], occl_bad)
            self.assertFalse(occl_bad["checks"]["south_rim_clear_for_camera"])
            chunks = lair_kit.split_arena_into_chunks(Vl, Fl, Cl, chunk_tiles=8)
            self.assertTrue(chunks["ok"], chunks)
            self.assertGreaterEqual(chunks["preserved_area_ratio"], 0.99)
            bh_ok = lair_kit.check_brightness_hierarchy([pack(40, 1, 18)], [pack(8, 1, 34)], [pack(7, 4, 54)])
            self.assertTrue(bh_ok["ok"], bh_ok)
            hp_sheet = lair_kit.compose_hero_prop_tournament_sheet(w_tiles, tdp / "hero_props.png")
            self.assertTrue(hp_sheet["ok"], hp_sheet)

            # vfx_kit
            vfx_res = vfx_kit.build_five_stage_vfx_kit(tdp / "vfx_out", kit_name="venom_kit")
            self.assertTrue(vfx_res["ok"], vfx_res)
            self.assertEqual(set(vfx_res["stages"].keys()), set(vfx_kit.VFX_STAGES))
            self.assertGreaterEqual(vfx_res["motion_breakup_audit"]["distinct_post_peak_fragments"], 8)
            self.assertLessEqual(vfx_res["motion_breakup_audit"]["longest_identical_consecutive_outline_cycles"], 2)
            # Frozen static pop (same vertices repeated 5 post-peak cycles) MUST FAIL motion breakup!
            bk_static = vfx_kit.build_post_peak_breakup_frames(n_fragments=10, n_cycles=9, peak_cycle=3)
            frozen_frames = [bk_static["V_rest"].copy() for _ in range(9)]
            vfx_fail = vfx_kit.verify_vfx_motion_breakup(bk_static["F"], frozen_frames, peak_cycle=3)
            self.assertFalse(vfx_fail["ok"], vfx_fail)

            # ui_kit
            hud_res = ui_kit.build_osrs_boss_hud(tdp / "hud_out", boss_name="Drowned Admiral")
            self.assertTrue(hud_res["ok"], hud_res)
            self.assertTrue(hud_res["authentic_osrs_hp_colors"])
            self.assertTrue(hud_res["wcag_audit"]["ok"])
            self.assertTrue(hud_res["overflow_audit"]["ok"])
            # 36x32 custom icon with crisp outline & >= 80% diagonal span
            ic_im = Image.new("RGBA", (36, 32), (0, 0, 0, 0))
            for y in range(2, 30):
                for x in range(2, 34):
                    if abs((x - 18) * 0.7 - (y - 16)) < 6.0:
                        is_edge = abs((x - 18) * 0.7 - (y - 16)) >= 4.5
                        ic_im.putpixel((x, y), (8, 8, 8, 255) if is_edge else (200, 165, 72, 255))
            ic_p = tdp / "custom_icon.png"
            ic_im.save(ic_p)
            ic_chk = ui_kit.verify_custom_model_icon_36x32(ic_p)
            self.assertTrue(ic_chk["ok"], ic_chk)

            # anim_kit
            rig_v = np.array([[0, 0, 0], [30, 0, 0], [15, -180, 0], [0, -90, 20]], dtype=np.float64)
            rig_f = np.array([[0, 1, 2], [0, 2, 3], [1, 3, 2], [0, 3, 1]], dtype=np.int32)
            rig_w = [[(0, 255)], [(1, 255)], [(2, 128), (3, 127)], [(1, 200), (2, 55)]]
            rig_chk = anim_kit.build_and_validate_skinned_rig(rig_v, rig_f, [pack(1, 5, 28)] * 4, rig_w, tdp / "rig.bin")
            self.assertTrue(rig_chk["ok"], rig_chk)
            pen_frame = rig_v.copy()
            pen_frame[:, 1] += 18.4  # dips below floor (OSRS Y-down > 0)
            clamped = anim_kit.clamp_frames_to_floor([pen_frame], y_up=False, quantize_int=True)
            self.assertTrue(clamped["ok"], clamped)
            self.assertEqual(clamped["max_penetration_after_u"], 0.0)
            # Death sprawl: rest 30x180x20 -> sprawled flat 180x60x40 (footprint > 2x, height 0.33x <= 0.45x, 0.0u floor)
            v_dead = np.array([[0, 0, 0], [180, 0, 0], [90, -60, 0], [60, -30, 40]], dtype=np.float64)
            ds_ok = anim_kit.verify_death_sprawl(rig_v, [rig_v, v_dead], y_up=False)
            self.assertTrue(ds_ok["ok"], ds_ok)
            self.assertTrue(anim_kit.audit_anim_stretchcheck(receipt_json=rec_p)["ok"])

            # 6. room_lair_hd isolated hero-prop tournament enforcement in linter.py
            wf_lair_dir = tdp / "wf_lair_v71"
            create_workflow("room_lair_hd", "Sunken Basilica", workspace_dir=wf_lair_dir, theme_world="sunken_basilica", creativity=9)
            _srv.dispatch_tool("forge_record_blockout_tournament", {
                "workflow": str(wf_lair_dir),
                "candidates": ["r1", "r2", "r3", "r4", "r5", "r6"],
                "blind_votes": [{"match": "m1", "j1": "A", "j2": "B"}],
                "winner": "r2",
                "judged_at_gameplay_scale": True,
                "timestamp": "2026-12-10T08:00:00Z",
            })
            for i in range(1, 5):
                _srv.dispatch_tool("forge_record_round", {
                    "workflow": str(wf_lair_dir),
                    "round_id": f"r{i:02d}",
                    "summary": f"Lair round {i}",
                    "defects_targeted": [f"wall_{i}"],
                    "timestamp": f"2026-12-10T09:{i:02d}:00Z",
                })
            # Without hero_prop_candidates -> lint_workflow(enforce_process_gates=True) MUST flag missing isolated hero-prop tournament!
            lint_no_hp = lint_workflow(load_workflow(wf_lair_dir), enforce_process_gates=True)
            self.assertFalse(lint_no_hp["ok"], lint_no_hp)
            self.assertIn("process:missing-isolated-hero-prop-tournament", {e["rule"] for e in lint_no_hp["errors"]})
            # With >=6 hero_prop_candidates recorded before r01 -> PASSES!
            _srv.dispatch_tool("forge_record_blockout_tournament", {
                "workflow": str(wf_lair_dir),
                "candidates": ["r1", "r2", "r3", "r4", "r5", "r6"],
                "hero_prop_candidates": ["col_a", "col_b", "arch_a", "brazier_a", "dais_a", "altar_a"],
                "blind_votes": [{"match": "m1", "j1": "A", "j2": "B"}],
                "winner": "r2",
                "judged_at_gameplay_scale": True,
                "timestamp": "2026-12-10T08:00:00Z",
            })
            lint_with_hp = lint_workflow(load_workflow(wf_lair_dir), enforce_process_gates=True)
            self.assertTrue(lint_with_hp["ok"], lint_with_hp)

            # 7. Zero-coaching get_agent_bootstrap & legacy MCP tool tags
            boot = get_agent_bootstrap("boss_hd_static")
            self.assertIn("v9.2.0-frozen", boot["system"])
            seq_txt = "\n".join(boot["recommended_execution_sequence"])
            for legacy_fn in ("build_hd_weapon_blender", "build_concept_cad", "tweak_armour_v4", "build_monumental_lair_blender", "rig_and_animate_a22"):
                self.assertNotIn(legacy_fn, seq_txt, f"Legacy one-shot builder '{legacy_fn}' still appears in recommended_execution_sequence!")
                tool_def = next(t for t in _srv.TOOLS if t["name"] == legacy_fn)
                self.assertIn("LEGACY PROTOTYPE HELPER", tool_def["description"])
            self.assertIn("asset_forge.fable_craft", seq_txt)
            self.assertIn("review-card.png", seq_txt)

    def test_38_forge_v72_strong_calibration_and_liveliness(self):
        """Forge v7.2.0-frozen regression suite verifying all 6 Goal v6 Strong calibration & craft-kit fixes."""
        import inspect
        import re

        import numpy as np

        from asset_forge import __version__
        from asset_forge.doctor import get_agent_bootstrap
        from asset_forge.fable_craft import (
            Mesh,
            anim_kit,
            angular_loft,
            armour_kit,
            audit_armour_endgame_contrast,
            audit_boss_material_contrast,
            audit_clip_liveliness,
            audit_lair_surface_richness,
            audit_osrs_palette_groundedness,
            audit_weapon_head_silhouette,
            bk_box,
            bk_rod,
            bk_torus,
            lair_kit,
            pack,
            reduce_and_paint_osrs_crisp,
        )
        from asset_forge.gates import check_anim_liveliness
        from asset_forge.mesh_audit import audit_mesh_portable
        from asset_forge.osrs_codec import encode_model
        from asset_forge.paths import PLAYBOOKS_DIR
        from asset_forge.provenance import verify_sanitized_provenance
        from asset_forge.registry import inspect_domain, verify_domain_lock
        from asset_forge.workflow import create_workflow

        self.assertEqual(__version__, "9.2.0-frozen")
        self.assertTrue(verify_domain_lock()["ok"])
        self.assertEqual(inspect_domain("armour_tweak")["hard_budgets"]["max_crush_share_below_L18"], 0.45)
        self.assertEqual(inspect_domain("boss_hd_static")["hard_budgets"]["max_rear_dark_share_below_L14"], 0.50)

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)

            # ----------------------------------------------------------------
            # FIX #1: Recalibrated anti-crush & anti-chalky-pastel groundedness
            # Dark-steel Ossuary-style palette (L=16..26 metal + L=6 visor pit + L=64 bone trim)
            # MUST PASS audit_mesh_portable AND audit_osrs_palette_groundedness, while chalky
            # bleached powder-blue (L=46..56, zero dark anchor <28) MUST BE FLAGGED!
            # ----------------------------------------------------------------
            def _write_mesh_bin(path: Path, mesh: Mesh) -> Path:
                Vm, Fm, Cm, FLm, _ = mesh.arrays()
                Vq = np.rint(Vm).astype(np.int32)
                payload = {
                    "vertices": [(int(v[0]), int(v[1]), int(v[2])) for v in Vq],
                    "faces": [(int(a), int(b), int(c)) for a, b, c in Fm],
                    "colors": [int(c) for c in Cm],
                    "priorities": [0] * len(Fm),
                    "render_types": [int(x) for x in FLm],
                }
                path.write_bytes(encode_model(payload))
                return path

            m_ossuary = Mesh("ossuary_helm")
            # Build closed faceted Ossuary-style piece with L=16..26 dark steel, L=6 visor pit, L=64 bone trim
            spine_o = [(0.0, 0.0, float(z)) for z in np.linspace(0.0, 120.0, 7)]
            rads_o = [(36.0, 32.0), (42.0, 38.0), (44.0, 40.0), (40.0, 36.0), (36.0, 32.0), (30.0, 26.0), (18.0, 16.0)]
            angular_loft(m_ossuary, spine_o, rads_o, pack(40, 1, 20), n_sides=8, pulse=0.04, twist=0.10)
            Vo, Fo, Co, FLo, _ = m_ossuary.arrays()
            Co = np.array(
                [pack(40, 1, 18) if i % 4 == 0 else (pack(40, 1, 24) if i % 4 in (1, 2) else pack(8, 2, 64)) for i in range(len(Fo))],
                dtype=np.int64,
            )
            Co[:4] = pack(40, 1, 6)  # deep dark recessed visor pit
            p_oss = tdp / "ossuary_helm.bin"
            p_oss.write_bytes(encode_model({
                "vertices": [(int(round(v[0])), int(round(-v[2])), int(round(v[1]))) for v in Vo],
                "faces": [(int(a), int(b), int(c)) for a, b, c in Fo],
                "colors": [int(c) for c in Co],
                "priorities": [0] * len(Fo),
                "render_types": [0] * len(Fo),
            }))
            aud_oss = audit_mesh_portable(p_oss, domain_id="armour_tweak", render_check=True)
            self.assertTrue(aud_oss["ok"], aud_oss)
            self.assertTrue(aud_oss["checks"]["rear34_anti_crush_ok"])
            self.assertTrue(aud_oss["checks"]["front34_anti_crush_ok"])
            pal_oss = audit_osrs_palette_groundedness(Co)
            self.assertTrue(pal_oss["ok"], pal_oss)
            self.assertFalse(pal_oss["is_chalky_bleached_fail"])

            # Chalky bleached powder-blue (L=46..56, zero dark anchor < 28) MUST BE FLAGGED!
            C_chalky = np.array(
                [pack(38, 2, 48)] * 45 + [pack(38, 2, 54)] * 35 + [pack(8, 1, 56)] * 20,
                dtype=np.int64,
            )
            pal_chalky = audit_osrs_palette_groundedness(C_chalky)
            self.assertFalse(pal_chalky["ok"], pal_chalky)
            self.assertTrue(pal_chalky["is_chalky_bleached_fail"])
            self.assertFalse(pal_chalky["checks"]["not_chalky_bleached_pastel"])

            # ----------------------------------------------------------------
            # FIX #2: Boss crisp low-poly default & deep crevice depth + audit_boss_material_contrast
            # ----------------------------------------------------------------
            sig_rb = inspect.signature(reduce_and_paint_osrs_crisp)
            self.assertGreaterEqual(sig_rb.parameters["target_tris"].default, 2600)
            self.assertLessEqual(sig_rb.parameters["target_tris"].default, 3600)

            m_boss = Mesh("boss_sculpt")
            sp_b = [(0.0, 0.0, float(z)) for z in np.linspace(0.0, 320.0, 14)]
            rd_b = [(44.0 + 14.0 * np.sin(i * 0.5), 36.0 + 10.0 * np.sin(i * 0.5)) for i in range(14)]
            angular_loft(m_boss, sp_b, rd_b, pack(1, 5, 28), n_sides=8, pulse=0.06, twist=0.14)
            Vb, Fb, _, _, _ = m_boss.arrays()
            cz = Vb[Fb].mean(axis=1)[:, 2]
            C_rgb_b = np.zeros((len(Fb), 3), dtype=np.float64)
            C_rgb_b[cz < 110.0] = [0.20, 0.18, 0.22]       # dark obsidian/iron base
            C_rgb_b[(cz >= 110.0) & (cz < 230.0)] = [0.68, 0.16, 0.12]  # vivid crimson focal
            C_rgb_b[cz >= 230.0] = [0.76, 0.70, 0.54]      # bone/gold crown
            _, F_crisp, C_crisp = reduce_and_paint_osrs_crisp(
                Vb, Fb, C_rgb_b, target_tris=140, n_materials=3, tone_steps=4, use_blender_ao=False
            )
            L_crisp = C_crisp & 127
            self.assertLessEqual(int(L_crisp.min()), 14, f"Crevices must drop to 11..14, got min L={int(L_crisp.min())}")
            self.assertGreaterEqual(int(L_crisp.max() - L_crisp.min()), 22)

            # Uniform bright tomato-red blob (>55% faces, shallow intra-material L span <14) MUST FAIL!
            C_tomato_blob = np.array([pack(1, 6, 42)] * 40 + [pack(1, 6, 46)] * 35 + [pack(7, 4, 52)] * 25, dtype=np.int64)
            mc_fail = audit_boss_material_contrast(C_tomato_blob)
            self.assertFalse(mc_fail["ok"], mc_fail)
            self.assertFalse(mc_fail["checks"]["no_flat_uniform_hue_blob"])
            self.assertFalse(mc_fail["checks"]["has_dark_structural_grounding"])
            # Crisp 3-material boss with deep crevices PASSES!
            mc_pass = audit_boss_material_contrast(C_crisp)
            self.assertTrue(mc_pass["ok"], mc_pass)

            # ----------------------------------------------------------------
            # FIX #3: Weapon negative-space head silhouette & dark-anchored shaft contrast
            # ----------------------------------------------------------------
            # Good weapon: dark obsidian shaft (L=18) + open shattered-halo ring head (L=56 gold)
            m_wep_ok = Mesh("halo_staff")
            bk_rod(m_wep_ok, [(0.0, 0.0, -90.0), (0.0, 0.0, 75.0)], [3.0, 3.0], pack(40, 1, 18), n=5)
            bk_torus(m_wep_ok, (0.0, 0.0, 112.0), R=32.0, r=5.0, col=pack(8, 4, 56), n=12, sect=4)
            p_wep_ok = _write_mesh_bin(tdp / "halo_staff.bin", m_wep_ok)
            w_ok = audit_weapon_head_silhouette(p_wep_ok)
            self.assertTrue(w_ok["ok"], w_ok)
            self.assertGreaterEqual(w_ok["head_vs_shaft_contrast_L"], 16.0)

            # Bad weapon: pale washed-out grey shaft (L=46) + blunt solid box clump head (L=52)
            m_wep_bad = Mesh("blunt_clump")
            bk_rod(m_wep_bad, [(0.0, 0.0, -90.0), (0.0, 0.0, 75.0)], [3.5, 3.5], pack(38, 1, 46), n=5)
            bk_box(m_wep_bad, (-28.0, -10.0, 75.0), (28.0, 10.0, 145.0), pack(9, 2, 52))
            p_wep_bad = _write_mesh_bin(tdp / "blunt_clump.bin", m_wep_bad)
            w_bad = audit_weapon_head_silhouette(p_wep_bad)
            self.assertFalse(w_bad["ok"], w_bad)
            self.assertFalse(w_bad["checks"]["head_negative_space_not_blunt_blob"])
            self.assertFalse(w_bad["checks"]["head_shaft_value_contrast_ge_16"])
            self.assertFalse(w_bad["checks"]["shaft_dark_anchored"])

            # ----------------------------------------------------------------
            # FIX #4: Armour endgame contrast & recessed visor pit darkness
            # ----------------------------------------------------------------
            body_oss = {"colors": [pack(40, 1, 18)] * 40 + [pack(40, 1, 24)] * 35 + [pack(8, 2, 62)] * 25}
            legs_oss = {"colors": [pack(40, 1, 18)] * 45 + [pack(1, 4, 34)] * 40 + [pack(8, 2, 60)] * 15}
            arm_ok = audit_armour_endgame_contrast(p_oss, body_oss, legs_oss)
            self.assertTrue(arm_ok["ok"], arm_ok)
            self.assertLessEqual(arm_ok["p10_L"], 24.0)
            self.assertGreaterEqual(arm_ok["contrast_span_p90_p10"], 36.0)
            self.assertLessEqual(arm_ok["helm_min_L"], 12.0)

            # Chalky bleached armour with flat bright-orange visor (min_L=48) MUST FAIL!
            helm_flat_orange = {"colors": [pack(38, 2, 46)] * 80 + [pack(5, 7, 58)] * 20}
            body_bleached = {"colors": [pack(38, 2, 48)] * 85 + [pack(8, 2, 56)] * 15}
            arm_bad = audit_armour_endgame_contrast(helm_flat_orange, body_bleached, body_bleached)
            self.assertFalse(arm_bad["ok"], arm_bad)
            self.assertFalse(arm_bad["checks"]["rich_dark_value_anchor_p10_le_24"])
            self.assertFalse(arm_bad["checks"]["recessed_visor_pit_dark_min_le_12"])

            # ----------------------------------------------------------------
            # FIX #5: Lair dark-grounded stone & multi-tone radial floor richness
            # ----------------------------------------------------------------
            m_lair_ok = lair_kit.build_boss_dais_and_radial_floor(arena_tiles=16, dais_radius_tiles=3.5)
            lair_kit.build_perimeter_walls_open_south(m_lair_ok, arena_tiles=16, wall_height_u=480.0, south_rim_height_u=64.0)
            Vl, Fl, Cl, _, _ = m_lair_ok.arrays()
            chunks_ok = lair_kit.split_arena_into_chunks(Vl, Fl, Cl, chunk_tiles=8)["chunks"]
            lair_ok = audit_lair_surface_richness(chunks_ok)
            self.assertTrue(lair_ok["ok"], lair_ok)
            self.assertGreaterEqual(lair_ok["distinct_floor_stone_tones"], 3)

            # Flat chalky medium blue-grey slab room (L=40..42) MUST FAIL!
            m_lair_bad = Mesh("flat_chalky_lair")
            lair_kit._add_closed_box(m_lair_bad, -512.0, 512.0, -8.0, 0.0, -512.0, 512.0, pack(38, 1, 42))
            lair_kit._add_closed_box(m_lair_bad, -512.0, 512.0, 0.0, 320.0, 480.0, 512.0, pack(38, 1, 40))
            lair_bad = audit_lair_surface_richness(m_lair_bad)
            self.assertFalse(lair_bad["ok"], lair_bad)
            self.assertFalse(lair_bad["checks"]["dark_grounded_raid_stone_p25_le_26"])
            self.assertFalse(lair_bad["checks"]["floor_not_chalky_median_le_36"])
            self.assertFalse(lair_bad["checks"]["multi_tone_floor_ge_3_tones"])

            # ----------------------------------------------------------------
            # FIX #6A: Boss animation per-clip liveliness gate (audit_clip_liveliness)
            # ----------------------------------------------------------------
            # Base multi-part rig vertices (torso + left_leg + right_leg + left_wing + right_wing + head)
            V0 = np.array([
                [-20, -120, -15], [20, -120, -15], [0, -140, 15],   # 0..2 torso
                [-25, 0, 0], [-25, -55, 0],                         # 3..4 left leg
                [25, 0, 0], [25, -55, 0],                           # 5..6 right leg
                [-95, -130, 10], [-140, -145, 25],                  # 7..8 left wing
                [95, -130, 10], [140, -145, 25],                    # 9..10 right wing
                [0, -190, -25],                                     # 11 head
            ], dtype=np.float64)
            bgroups = {
                "torso": [0, 1, 2],
                "left_leg": [3, 4],
                "right_leg": [5, 6],
                "left_wing": [7, 8],
                "right_wing": [9, 10],
                "head": [11],
            }

            # Frozen 0.81 u/cycle idle + rigid hip-hinge paddle attack MUST FAIL!
            idle_frozen = []
            for t in range(12):
                vt = V0.copy()
                vt[:, 1] -= 0.8 * np.sin(2.0 * np.pi * t / 12.0)
                idle_frozen.append(vt)
            # Rigid whole-body pitch rotation around hip (zero non-rigid articulation!)
            atk_rigid_paddle = []
            for t in range(12):
                ang = np.radians(38.0 * np.sin(np.pi * t / 11.0))
                ca, sa = np.cos(ang), np.sin(ang)
                vt = V0.copy()
                y_r = vt[:, 1] * ca - vt[:, 2] * sa
                z_r = vt[:, 1] * sa + vt[:, 2] * ca
                vt[:, 1], vt[:, 2] = y_r, z_r
                atk_rigid_paddle.append(vt)

            live_bad = audit_clip_liveliness({"idle": idle_frozen, "attack": atk_rigid_paddle}, bone_groups=bgroups)
            self.assertFalse(live_bad["ok"], live_bad)
            self.assertFalse(live_bad["clips"]["idle"]["ok"])
            self.assertLess(live_bad["clips"]["idle"]["metrics"]["mean_speed"], 2.0)
            self.assertFalse(live_bad["clips"]["attack"]["ok"])
            self.assertFalse(live_bad["clips"]["attack"]["checks"]["attack_multi_joint_articulation"])

            # Dynamic articulated idle, walk, attack, death MUST PASS!
            idle_dyn = []
            for t in range(12):
                ph = 2.0 * np.pi * t / 12.0
                vt = V0.copy()
                vt[[0, 1, 2, 11], 1] -= 8.0 * np.sin(ph)
                vt[[7, 8], 1] -= 18.0 * np.sin(ph)
                vt[[9, 10], 1] -= 18.0 * np.sin(ph)
                vt[11, 2] -= 12.0 * np.cos(ph)
                idle_dyn.append(vt)

            walk_dyn = []
            for t in range(12):
                ph = 2.0 * np.pi * t / 12.0
                vt = V0.copy()
                vt[[0, 1, 2], 1] -= 6.0 * (1.0 - np.cos(2.0 * ph))  # 12u vertical bob
                vt[[3, 4], 2] += 28.0 * np.sin(ph)
                vt[[3, 4], 1] -= max(0.0, 22.0 * np.cos(ph))
                vt[[5, 6], 2] -= 28.0 * np.sin(ph)                  # alternating opposite phase!
                vt[[5, 6], 1] -= max(0.0, -22.0 * np.cos(ph))
                vt[[7, 8], 2] -= 24.0 * np.sin(ph)
                vt[[9, 10], 2] += 24.0 * np.sin(ph)
                walk_dyn.append(vt)

            atk_dyn = []
            for t in range(12):
                s = np.sin(np.pi * t / 11.0)
                vt = V0.copy()
                vt[[0, 1, 2], 2] -= 25.0 * s
                vt[[7, 8], 1] -= 65.0 * s
                vt[[7, 8], 2] -= 55.0 * s
                vt[[9, 10], 1] += 35.0 * s
                vt[11, 2] -= 75.0 * s
                atk_dyn.append(vt)

            death_dyn = []
            for t in range(6):
                frac = t / 5.0
                vt = V0.copy()
                # Multi-stage collapse -> sprawl flat on floor y=0 (height <= 0.45x, footprint >= 2.0x)
                vt[:, 1] = vt[:, 1] * (1.0 - 0.72 * frac)
                vt[:, 2] = vt[:, 2] - 260.0 * frac * (np.abs(V0[:, 1]) / 190.0)
                vt[:, 0] = vt[:, 0] * (1.0 + 0.35 * frac)
                death_dyn.append(vt)

            live_ok = check_anim_liveliness(
                {"idle": idle_dyn, "walk": walk_dyn, "attack": atk_dyn, "death": death_dyn},
                bone_groups=bgroups,
                V_rest=V0,
                y_up=False,
            )
            self.assertTrue(live_ok["ok"], live_ok)

            # ----------------------------------------------------------------
            # FIX #6B: Standalone verify_sanitized_provenance without workstation corpus manifest
            # ----------------------------------------------------------------
            suite_dir = tdp / "standalone_suite"
            create_workflow("armour_tweak", "Obsidian Plate", workspace_dir=suite_dir / "build_a", theme_world="volcanic_obsidian", creativity=9)
            prov_res = verify_sanitized_provenance(
                suite_dir,
                corpus_manifest_path=tdp / "nonexistent_workstation_manifest.json",
                roster_path=tdp / "nonexistent_roster.json",
            )
            self.assertTrue(prov_res["ok"], prov_res)
            self.assertEqual(prov_res["mode"], "standalone_portable_verified")
            self.assertTrue(prov_res["domain_lock_ok"])
            self.assertEqual(prov_res["checked_builds"], 1)

            # ----------------------------------------------------------------
            # FIX #6C: Anti-theme-cliché scrub in playbooks/*.md + bootstrap v7.2
            # ----------------------------------------------------------------
            for pb in sorted(PLAYBOOKS_DIR.glob("*.md")):
                txt = pb.read_text(encoding="utf-8")
                self.assertIsNone(re.search(r"\bvesper\b", txt, re.IGNORECASE), f"Vesper cliché left in {pb.name}")
                self.assertIsNone(re.search(r"\bbell\b", txt, re.IGNORECASE), f"Bell cliché left in {pb.name}")
            boot72 = get_agent_bootstrap("armour_tweak")
            self.assertIn("v9.2.0-frozen", boot72["system"])

    def test_39_forge_v73_8of8_strong_parity_gates(self):
        """Forge v7.3.0-frozen regression suite verifying all 4 Wave v5 -> 8/8 Strong-parity surgical upgrades."""
        import inspect
        from unittest import mock

        import numpy as np

        from asset_forge import __version__
        from asset_forge.doctor import get_agent_bootstrap
        from asset_forge.fable_craft import (
            Mesh,
            angular_loft,
            audit_armour_chunky_silhouette,
            audit_boss_material_contrast,
            audit_lair_surface_richness,
            audit_weapon_head_silhouette,
            audit_weapon_sun_blowout_and_thickness,
            bk_ball,
            bk_rod,
            bk_torus,
            lair_kit,
            pack,
            reduce_and_paint_osrs_crisp,
        )
        from asset_forge.linter import lint_workflow
        from asset_forge.osrs_codec import encode_model
        from asset_forge.registry import inspect_domain, read_guide, verify_domain_lock
        from asset_forge.workflow import create_workflow, load_workflow, update_workflow

        self.assertEqual(__version__, "9.2.0-frozen")
        self.assertTrue(verify_domain_lock()["ok"])
        self.assertTrue(inspect_domain("boss_hd_static")["hard_budgets"]["require_route_b_when_trellis_available"])
        self.assertEqual(inspect_domain("room_lair_hd")["hard_budgets"]["min_perimeter_wall_height_u"], 480)
        self.assertEqual(inspect_domain("room_lair_hd")["hard_budgets"]["max_floor_median_L"], 24)
        self.assertEqual(inspect_domain("weapon_hd")["hard_budgets"]["min_shaft_width_u"], 5.5)
        self.assertEqual(inspect_domain("weapon_hd")["hard_budgets"]["max_non_gem_structural_L"], 62.0)
        self.assertTrue(inspect_domain("armour_tweak")["hard_budgets"]["require_armour_chunky_silhouette_audit"])

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)

            def _write_mesh_bin(path: Path, mesh: Mesh) -> Path:
                Vm, Fm, Cm, FLm, _ = mesh.arrays()
                Vq = np.rint(Vm).astype(np.int32)
                path.write_bytes(encode_model({
                    "vertices": [(int(v[0]), int(v[1]), int(v[2])) for v in Vq],
                    "faces": [(int(a), int(b), int(c)) for a, b, c in Fm],
                    "colors": [int(c) for c in Cm],
                    "priorities": [0] * len(Fm),
                    "render_types": [int(x) for x in FLm],
                }))
                return path

            # ----------------------------------------------------------------
            # UPGRADE #1: boss_hd_static — Mandatory Route B when TRELLIS.2 available + anti-chalky/multi-material guards
            # ----------------------------------------------------------------
            wf_route_a = create_workflow(
                "boss_hd_static",
                "Bypass Tube Snake",
                workspace_dir=tdp / "wf_route_a",
                theme_world="obsidian_deep",
                creativity=8,
                generator="measured_smooth_welded_boss",
            )
            with mock.patch("asset_forge.paths.is_strict_isolation", return_value=False), mock.patch(
                "asset_forge.fable_craft.trellis_route_b.discover_trellis_runtime",
                return_value={"ok": True, "python_exe": "python", "has_hf_token": True, "space": "microsoft/TRELLIS.2", "strict_isolation": False},
            ):
                l_ra = lint_workflow(wf_route_a)
                self.assertFalse(l_ra["ok"], l_ra)
                self.assertIn("route-b-trellis2-required", {e["rule"] for e in l_ra["errors"]})

                # Route B workflow with completed build/rounds but NO trellis_meta/receipt MUST FAIL!
                wf_rb = create_workflow(
                    "boss_hd_static",
                    "Admiral Parity",
                    workspace_dir=tdp / "wf_rb",
                    generator="trellis2_underlay_authored_planar",
                    theme_world="sunken_galley",
                    creativity=8,
                )
                wf_rb["process_log"] = {
                    "blockout_tournament": {
                        "candidates": ["b1", "b2", "b3", "b4", "b5", "b6"],
                        "blind_votes": [{"match": "m1", "j1": "A", "j2": "B"}],
                        "winner": "b1",
                        "judged_at_gameplay_scale": True,
                        "neutral_or_silhouette_control": True,
                        "timestamp": "2026-12-10T08:00:00Z",
                    },
                    "rounds": [
                        {"round_id": f"r{i:02d}", "summary": f"Round {i}", "timestamp": f"2026-12-10T09:{i:02d}:00Z"}
                        for i in range(1, 5)
                    ],
                }
                l_rb_noreceipt = lint_workflow(wf_rb, enforce_process_gates=True)
                self.assertFalse(l_rb_noreceipt["ok"], l_rb_noreceipt)
                self.assertIn("missing-route-b-trellis2-receipt", {e["rule"] for e in l_rb_noreceipt["errors"]})

                # Adding recorded trellis_meta clears the Route B provenance error cleanly!
                wf_rb["trellis_meta"] = {
                    "space": "microsoft/TRELLIS.2",
                    "out_glb": "work/admiral_raw.glb",
                    "raw_npz": "work/raw-master.npz",
                }
                l_rb_ok = lint_workflow(wf_rb, enforce_process_gates=True)
                self.assertTrue(l_rb_ok["ok"], l_rb_ok)

            # Under strict isolation, Route A offline fallback does NOT fail with route-b-trellis2-required
            with mock.patch("asset_forge.paths.is_strict_isolation", return_value=True):
                l_iso = lint_workflow(wf_route_a)
                self.assertNotIn("route-b-trellis2-required", {e["rule"] for e in l_iso["errors"]})

            # reduce_and_paint_osrs_crisp caps even pale-white/grey raw input to primary p90_L <= 56 & crevices <= 14!
            m_chalk_in = Mesh("pale_input")
            sp_c = [(0.0, 0.0, float(z)) for z in np.linspace(0.0, 260.0, 10)]
            rd_c = [(40.0, 34.0)] * 10
            angular_loft(m_chalk_in, sp_c, rd_c, pack(0, 0, 72), n_sides=8, pulse=0.05, twist=0.12)
            Vc, Fc, _, _, _ = m_chalk_in.arrays()
            C_rgb_pale = np.full((len(Fc), 3), [0.84, 0.84, 0.86], dtype=np.float64)
            _, _, C_grounded = reduce_and_paint_osrs_crisp(
                Vc, Fc, C_rgb_pale, target_tris=120, n_materials=2, tone_steps=4, use_blender_ao=False
            )
            L_g = C_grounded & 127
            self.assertLessEqual(int(np.percentile(L_g, 90)), 56)
            self.assertLessEqual(int(L_g.min()), 14)

            # audit_boss_material_contrast MUST catch pale-grey chalky head/coils (L > 60) AND 2-material flatness!
            C_pale_snake = np.array(
                [pack(38, 1, 66)] * 50 + [pack(38, 1, 62)] * 25 + [pack(30, 3, 38)] * 25,
                dtype=np.int64,
            )
            mc_chalky = audit_boss_material_contrast(C_pale_snake)
            self.assertFalse(mc_chalky["ok"], mc_chalky)
            self.assertFalse(mc_chalky["checks"]["primary_body_p90_L_le_56"])
            self.assertFalse(mc_chalky["checks"]["has_dark_structural_grounding"])
            self.assertFalse(mc_chalky["checks"]["restrained_highlight_under_20pct"])

            # Grounded 3-material boss (dark iron L=12..24 + crimson L=14..48 + <20% bone highlight L=58..60) PASSES!
            C_rich_boss = np.array(
                [pack(40, 1, 12)] * 20 + [pack(40, 1, 22)] * 25
                + [pack(1, 5, 16)] * 15 + [pack(1, 5, 44)] * 27
                + [pack(8, 2, 58)] * 13,
                dtype=np.int64,
            )
            mc_rich = audit_boss_material_contrast(C_rich_boss)
            self.assertTrue(mc_rich["ok"], mc_rich)
            self.assertGreaterEqual(mc_rich["distinct_grounded_materials"], 3)
            self.assertLessEqual(mc_rich["overall_p10_L"], 20.0)
            self.assertLessEqual(mc_rich["primary_body_p90_L"], 56.0)

            # ----------------------------------------------------------------
            # UPGRADE #2: room_lair_hd — Monumental >= 480u (520u default) walls + true dark gothic floor (median_L <= 24, p10_L <= 14)
            # ----------------------------------------------------------------
            sig_bay = inspect.signature(lair_kit.build_gothic_wall_bay)
            sig_per = inspect.signature(lair_kit.build_perimeter_walls_open_south)
            self.assertGreaterEqual(sig_bay.parameters["height_u"].default, 480.0)
            self.assertLessEqual(sig_bay.parameters["height_u"].default, 540.0)
            self.assertGreaterEqual(sig_per.parameters["wall_height_u"].default, 480.0)
            self.assertLessEqual(sig_per.parameters["wall_height_u"].default, 540.0)

            # Default lair_kit build PASSES all monumental & dark-gothic floor gates!
            m_lair_v73 = lair_kit.build_boss_dais_and_radial_floor(arena_tiles=16, dais_radius_tiles=3.5)
            lair_kit.build_perimeter_walls_open_south(m_lair_v73, arena_tiles=16)
            lr_ok = audit_lair_surface_richness(m_lair_v73)
            self.assertTrue(lr_ok["ok"], lr_ok)
            self.assertGreaterEqual(lr_ok["perimeter_wall_height_u"], 480.0)
            self.assertLessEqual(lr_ok["floor_median_L"], 24.0)
            self.assertLessEqual(lr_ok["floor_p10_L"], 14.0)

            # Squat 200u tabletop box wall MUST FAIL monumental wall height gate!
            m_lair_squat = lair_kit.build_boss_dais_and_radial_floor(arena_tiles=16, dais_radius_tiles=3.5)
            lair_kit.build_perimeter_walls_open_south(m_lair_squat, arena_tiles=16, wall_height_u=200.0)
            lr_squat = audit_lair_surface_richness(m_lair_squat)
            self.assertFalse(lr_squat["ok"], lr_squat)
            self.assertFalse(lr_squat["checks"]["monumental_wall_height_ge_480u"])
            self.assertLess(lr_squat["perimeter_wall_height_u"], 480.0)

            # Washed-out mid-grey floor (L=32..36) inside tall 520u walls MUST FAIL dark gothic floor gate!
            washed_pal = {
                "floor_dark": pack(40, 1, 32),
                "floor_mid": pack(40, 1, 36),
                "floor_grout": pack(40, 1, 30),
                "dais_plain": pack(38, 1, 35),
            }
            m_lair_washed = lair_kit.build_boss_dais_and_radial_floor(arena_tiles=16, dais_radius_tiles=3.5, palette=washed_pal)
            lair_kit.build_perimeter_walls_open_south(m_lair_washed, arena_tiles=16, wall_height_u=520.0, palette=washed_pal)
            lr_washed = audit_lair_surface_richness(m_lair_washed)
            self.assertFalse(lr_washed["ok"], lr_washed)
            self.assertTrue(lr_washed["checks"]["monumental_wall_height_ge_480u"])
            self.assertFalse(lr_washed["checks"]["floor_dark_gothic_median_le_24"])
            self.assertFalse(lr_washed["checks"]["floor_dark_grout_p10_le_14"])

            # ----------------------------------------------------------------
            # UPGRADE #3: weapon_hd — Anti-sun-blowout cap (L <= 62) + sturdy >= 5.5u shaft thickness
            # ----------------------------------------------------------------
            # Bad weapon: pale bone crook (L=78) blowing out on reverse sun + spindly <4u shaft (r=1.6)
            m_wep_blow = Mesh("chalky_thin_crook")
            bk_rod(m_wep_blow, [(0.0, 0.0, -90.0), (0.0, 0.0, 75.0)], [1.6, 1.6], pack(40, 1, 18), n=5)
            bk_torus(m_wep_blow, (0.0, 0.0, 112.0), R=32.0, r=5.0, col=pack(8, 2, 78), n=12, sect=4)
            p_wep_blow = _write_mesh_bin(tdp / "chalky_thin_crook.bin", m_wep_blow)
            bt_bad = audit_weapon_sun_blowout_and_thickness(p_wep_blow)
            self.assertFalse(bt_bad["ok"], bt_bad)
            self.assertFalse(bt_bad["checks"]["anti_sun_blowout_non_gem_L_le_62"])
            self.assertFalse(bt_bad["checks"]["sturdy_1x_shaft_width_ge_5_5u"])
            self.assertLess(bt_bad["shaft_median_width_u"], 5.5)
            wh_bad = audit_weapon_head_silhouette(p_wep_blow)
            self.assertFalse(wh_bad["ok"], wh_bad)

            # Good weapon: sturdy dark shaft (r=3.2 -> >=5.5u, L=18) + burnished gold open halo (L=54) + small glowing gem (L=72, <12%)
            m_wep_good = Mesh("sturdy_gilded_halo")
            bk_rod(m_wep_good, [(0.0, 0.0, -90.0), (0.0, 0.0, 75.0)], [3.2, 3.2], pack(40, 1, 18), n=6)
            bk_torus(m_wep_good, (0.0, 0.0, 114.0), R=32.0, r=5.0, col=pack(8, 4, 54), n=16, sect=4)
            bk_ball(m_wep_good, (0.0, 0.0, 114.0), r=5.5, col=pack(1, 7, 72), n=4)  # small vivid ruby focal orb (<12% faces)
            p_wep_good = _write_mesh_bin(tdp / "sturdy_gilded_halo.bin", m_wep_good)
            bt_ok = audit_weapon_sun_blowout_and_thickness(p_wep_good)
            self.assertTrue(bt_ok["ok"], bt_ok)
            self.assertGreaterEqual(bt_ok["shaft_median_width_u"], 5.5)
            self.assertLess(bt_ok["above_L64_face_share"], 0.12)
            wh_ok = audit_weapon_head_silhouette(p_wep_good)
            self.assertTrue(wh_ok["ok"], wh_ok)

            # ----------------------------------------------------------------
            # UPGRADE #4: armour_tweak — Bold chunky OSRS silhouette & focal restraint (audit_armour_chunky_silhouette)
            # ----------------------------------------------------------------
            # Build clean chunky helm (box dome + chunky twin horns >= 5u wide at base)
            m_helm_chunky = Mesh("chunky_helm")
            lair_kit._add_closed_box(m_helm_chunky, -12.0, 12.0, -192.0, -168.0, -12.0, 12.0, pack(40, 1, 18))
            for sgn in (-1.0, 1.0):
                # Chunky 6u-wide horn tapering cleanly over 14u (zero needle-thin <2.5u slivers)
                lair_kit._add_closed_box(m_helm_chunky, sgn * 10.0, sgn * 16.0, -206.0, -190.0, -3.0, 3.0, pack(8, 2, 58))

            # Build clean chunky body grid with ONE cohesive bold gold chest medallion
            def _make_chest_plate_grid(zigzag_speckle: bool) -> dict:
                nx, ny = 8, 8
                verts = []
                for iy in range(ny + 1):
                    for ix in range(nx + 1):
                        verts.append((float(-16 + ix * 4), float(-156 + iy * 5), -10.0))
                faces = []
                cols = []
                for iy in range(ny):
                    for ix in range(nx):
                        i00 = iy * (nx + 1) + ix
                        i10 = i00 + 1
                        i01 = i00 + (nx + 1)
                        i11 = i01 + 1
                        if zigzag_speckle:
                            # Busy jagged alternating 1-tri gold zigzag speckles!
                            c_a = pack(8, 4, 54) if ((ix + iy) % 2 == 0) else pack(40, 1, 18)
                            c_b = pack(40, 1, 18) if ((ix + iy) % 2 == 0) else pack(8, 4, 54)
                        else:
                            # ONE cohesive 2x2 central chest medallion in the middle of clean dark plate!
                            in_med = (3 <= ix <= 4) and (3 <= iy <= 4)
                            c_a = pack(8, 4, 54) if in_med else pack(40, 1, 18)
                            c_b = c_a
                        faces.append((i00, i10, i11))
                        cols.append(c_a)
                        faces.append((i00, i11, i01))
                        cols.append(c_b)
                return {"vertices": verts, "faces": faces, "colors": cols}

            Vh_ok, Fh_ok, Ch_ok, _, _ = m_helm_chunky.arrays()
            helm_chunky_d = {"vertices": Vh_ok, "faces": Fh_ok, "colors": Ch_ok}
            body_medallion_d = _make_chest_plate_grid(zigzag_speckle=False)
            cs_ok = audit_armour_chunky_silhouette(helm_chunky_d, body_medallion_d)
            self.assertTrue(cs_ok["ok"], cs_ok)

            # Needle-thin <2.5u crown spikes on helm MUST FAIL!
            spiky_verts = list(Vh_ok.tolist())
            spiky_faces = list(Fh_ok.tolist())
            spiky_cols = list(Ch_ok.tolist())
            for k in range(8):
                bx = -10.5 + k * 3.0
                v0 = len(spiky_verts)
                spiky_verts.extend([
                    [bx - 0.5, -192.0, -0.5],
                    [bx + 0.5, -192.0, -0.5],
                    [bx, -192.0, 0.5],
                    [bx, -210.0, 0.0],  # 18u tall, 1.0u wide needle-thin sliver spike!
                ])
                spiky_faces.extend([(v0, v0 + 1, v0 + 3), (v0 + 1, v0 + 2, v0 + 3), (v0 + 2, v0, v0 + 3)])
                spiky_cols.extend([pack(8, 4, 54)] * 3)
            helm_spiky_d = {"vertices": spiky_verts, "faces": spiky_faces, "colors": spiky_cols}
            body_zigzag_d = _make_chest_plate_grid(zigzag_speckle=True)
            cs_bad = audit_armour_chunky_silhouette(helm_spiky_d, body_zigzag_d)
            self.assertFalse(cs_bad["ok"], cs_bad)
            self.assertFalse(cs_bad["checks"]["low_sliver_share_le_0_08"])
            self.assertFalse(cs_bad["checks"]["no_needle_thin_spikes_under_2_5u"])
            self.assertFalse(cs_bad["checks"]["cohesive_accent_regions_no_speckle"])

            # Verify bootstrap & playbooks reflect v8.5.0-frozen
            boot73 = get_agent_bootstrap("boss_hd_static")
            self.assertIn("v9.2.0-frozen", boot73["system"])
            self.assertIn("require_route_b_when_trellis_available", read_guide("boss_hd_static")["portable_playbook"])

    def test_40_forge_v74_fable_paint_lair520_armour_weapon(self):
        """Forge v7.4.0-frozen regression suite verifying all 4 Fable-formula craft upgrades."""
        import math

        import numpy as np
        from PIL import Image

        from asset_forge import __version__
        from asset_forge.doctor import get_agent_bootstrap
        from asset_forge.fable_craft import (
            FABLE_LAIR_VIEWS,
            Mesh,
            angular_loft,
            audit_armour_endgame_contrast,
            audit_boss_concept_color_fidelity,
            audit_boss_material_contrast,
            audit_lair_surface_richness,
            audit_weapon_head_silhouette,
            audit_weapon_sun_blowout_and_thickness,
            bk_ball,
            bk_rod,
            bk_torus,
            build_beveled_flagstone_floor,
            build_colonnade_pier,
            check_camera_sightline_occlusion,
            fable_lair_camera_lines,
            fable_lair_camera_params,
            lair_kit,
            pack,
            reduce_and_paint_osrs_crisp,
        )
        from asset_forge.osrs_codec import encode_model
        from asset_forge.registry import inspect_domain, read_guide, verify_domain_lock

        self.assertEqual(__version__, "9.2.0-frozen")
        self.assertTrue(verify_domain_lock()["ok"])
        self.assertEqual(inspect_domain("room_lair_hd")["hard_budgets"]["min_perimeter_wall_height_u"], 480)
        self.assertEqual(inspect_domain("room_lair_hd")["hard_budgets"]["recommended_wall_height_u"], 520)
        self.assertEqual(inspect_domain("armour_tweak")["hard_budgets"]["max_body_legs_median_L"], 34)
        self.assertEqual(inspect_domain("armour_tweak")["hard_budgets"]["max_body_shoulder_x_span_u"], 98)
        self.assertEqual(inspect_domain("weapon_hd")["hard_budgets"]["burnished_gold_hsl_range"]["H"], [7, 9])

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)

            def _write_mesh_bin(path: Path, mesh: Mesh) -> Path:
                Vm, Fm, Cm, FLm, _ = mesh.arrays()
                Vq = np.rint(Vm).astype(np.int32)
                path.write_bytes(encode_model({
                    "vertices": [(int(v[0]), int(v[1]), int(v[2])) for v in Vq],
                    "faces": [(int(a), int(b), int(c)) for a, b, c in Fm],
                    "colors": [int(c) for c in Cm],
                    "priorities": [0] * len(Fm),
                    "render_types": [int(x) for x in FLm],
                }))
                return path

            # ----------------------------------------------------------------
            # UPGRADE #1: boss_hd_static — Fable boss-01 4-value-group material_ramps + anti-lavender/magenta drift
            # ----------------------------------------------------------------
            m_org = Mesh("kiln_cantor_organic")
            sp = [(0.0, 0.0, float(z)) for z in np.linspace(0.0, 320.0, 16)]
            rd = [(46.0 + 12.0 * math.sin(i * 0.45), 38.0 + 8.0 * math.sin(i * 0.45)) for i in range(16)]
            angular_loft(m_org, sp, rd, pack(4, 2, 16), n_sides=8, pulse=0.05, twist=0.14)
            Vo, Fo, _, _, _ = m_org.arrays()
            cz = Vo[Fo].mean(axis=1)[:, 2]

            # Raw AI colours prone to K-means drift: dark brown fur with slight cool tint, deep crimson with blue bounce,
            # dark bronze/iron base, and pale ivory crest (>20% raw to test strict <18% pale cap!)
            C_raw = np.zeros((len(Fo), 3), dtype=np.float64)
            C_raw[cz < 75.0] = [0.14, 0.14, 0.18]                       # cool dark iron/anchor
            C_raw[(cz >= 75.0) & (cz < 165.0)] = [0.24, 0.17, 0.16]     # dark brown fur (warm bias!)
            C_raw[(cz >= 165.0) & (cz < 250.0)] = [0.54, 0.12, 0.21]    # deep crimson with cool shadow bounce!
            C_raw[cz >= 250.0] = [0.88, 0.84, 0.76]                     # pale ivory crest

            # 1a. Explicit 4-value-group Fable material_ramps (`<= 24` colours, `pale < 18%`)
            fable_ramps = {
                "dark": [(4, 2, 10), (4, 2, 14), (4, 3, 18), (4, 3, 21)],
                "mid": [(1, 6, 14), (1, 6, 26), (1, 6, 36), (1, 6, 44)],
                "pale": [(8, 2, 72), (8, 2, 82), (8, 2, 92)],
                "iron": [(40, 1, 6), (40, 1, 10), (40, 1, 15)],
            }
            _, _, C_mapped = reduce_and_paint_osrs_crisp(
                Vo, Fo, C_raw, target_tris=180, material_ramps=fable_ramps, use_blender_ao=False
            )
            allowed_hsls = {pack(*t) for ramp in fable_ramps.values() for t in ramp}
            self.assertTrue(set(int(c) for c in C_mapped).issubset(allowed_hsls))
            self.assertLessEqual(len(np.unique(C_mapped)), 24)
            pale_hsls = {pack(*t) for t in fable_ramps["pale"]}
            pale_share = float(np.mean([int(c) in pale_hsls for c in C_mapped]))
            self.assertLess(pale_share, 0.18, f"Pale ramp must stay < 18%, got {pale_share:.3f}")
            mc_mapped = audit_boss_material_contrast(C_mapped)
            self.assertTrue(mc_mapped["ok"], mc_mapped)

            # 1b. Default (material_ramps=None) MUST NOT drift into washed lavender (H=38..48, L=30..50) or pastel magenta-pink!
            _, _, C_auto = reduce_and_paint_osrs_crisp(
                Vo, Fo, C_raw, target_tris=180, n_materials=4, tone_steps=4, use_blender_ao=False
            )
            H_a = (C_auto >> 10) & 63
            S_a = (C_auto >> 7) & 7
            L_a = C_auto & 127
            lav_a = float(np.mean((H_a >= 38) & (H_a <= 48) & (S_a >= 1) & (S_a <= 3) & (L_a >= 30) & (L_a <= 50)))
            mag_a = float(np.mean((H_a >= 52) & (H_a <= 61) & (S_a >= 2) & (L_a >= 36)))
            self.assertEqual(lav_a, 0.0, f"Auto grounding drifted into washed lavender-grey: {lav_a:.3f}")
            self.assertEqual(mag_a, 0.0, f"Auto grounding drifted into pastel magenta-pink: {mag_a:.3f}")
            self.assertLessEqual(len(np.unique(C_auto)), 28)

            # 1c. audit_boss_material_contrast + audit_boss_concept_color_fidelity catch lavender & magenta drift!
            concept_img = Image.new("RGB", (64, 64), (255, 255, 255))
            arr_c = np.asarray(concept_img).copy()
            arr_c[10:34, 16:48] = (72, 46, 36)    # dark warm brown fur
            arr_c[34:54, 16:48] = (148, 28, 28)   # deep crimson robes
            concept_p = tdp / "cantor_concept.png"
            Image.fromarray(arr_c).save(concept_p)

            C_drifted = np.array(
                [pack(44, 2, 40)] * 45 + [pack(56, 4, 52)] * 35 + [pack(40, 1, 14)] * 10 + [pack(8, 2, 58)] * 10,
                dtype=np.int64,
            )
            mc_drift = audit_boss_material_contrast(C_drifted)
            self.assertFalse(mc_drift["ok"], mc_drift)
            self.assertFalse(mc_drift["checks"]["no_washed_lavender_grey_drift"])
            self.assertFalse(mc_drift["checks"]["no_flat_magenta_pink_drift"])

            cf_bad = audit_boss_concept_color_fidelity(concept_p, C_drifted)
            self.assertFalse(cf_bad["ok"], cf_bad)
            self.assertFalse(cf_bad["checks"]["warm_concept_not_drifted_lavender"])
            self.assertFalse(cf_bad["checks"]["crimson_concept_not_drifted_magenta"])

            cf_good = audit_boss_concept_color_fidelity(concept_p, C_mapped)
            self.assertTrue(cf_good["ok"], cf_good)

            # ----------------------------------------------------------------
            # UPGRADE #2: room_lair_hd — Fable lair-04 cameras, beveled grout floor, & 520u dark basalt walls
            # ----------------------------------------------------------------
            self.assertEqual(FABLE_LAIR_VIEWS, {"behind": (0, 256), "high": (0, 383), "diag": (2048, 256), "side": (4096, 300)})
            cam_p = fable_lair_camera_params((12, 4), (12, 14), "diag", width=512, height=334)
            self.assertEqual(cam_p["yaw"], 2048)
            self.assertEqual(cam_p["pitch"], 256)
            self.assertAlmostEqual(cam_p["dist"], 600.0 + 3.0 * 256.0, places=3)
            self.assertAlmostEqual(cam_p["tx"], 12.5, places=4)
            self.assertAlmostEqual(cam_p["ty"], 4.5 + 10.0 * 0.35, places=4)
            self.assertEqual(cam_p["focal"], 256)
            cam_lines_hi = fable_lair_camera_lines((12, 4), (12, 14), "behind", width=1024, height=668)
            self.assertEqual(cam_lines_hi[0], "size 1024 668")
            self.assertEqual(cam_lines_hi[1], "focal 512")
            self.assertTrue(cam_lines_hi[2].startswith("camera 12.50000 8.00000 0 "))

            # Beveled dark-grout stone floor + 520u dark basalt walls & colonnade piers PASS richness + sightline!
            m_lair520 = build_beveled_flagstone_floor(arena_tiles=18, dais_radius_tiles=3.5, wear_stains=40)
            lair_kit.build_perimeter_walls_open_south(m_lair520, arena_tiles=18)
            lr520 = audit_lair_surface_richness(m_lair520)
            self.assertTrue(lr520["ok"], lr520)
            self.assertGreaterEqual(lr520["perimeter_wall_height_u"], 500.0)
            self.assertLessEqual(lr520["wall_median_L"], 24.0)
            self.assertLessEqual(lr520["floor_median_L"], 24.0)
            self.assertLessEqual(lr520["floor_p10_L"], 14.0)
            self.assertGreaterEqual(lr520["distinct_floor_stone_tones"], 3)
            Vl520, Fl520, _, _, _ = m_lair520.arrays()
            occ520 = check_camera_sightline_occlusion(Vl520, Fl520, combat_half_tiles=5.5)
            self.assertTrue(occ520["ok"], occ520)

            # Free-standing colonnade pier reaches 520u
            m_pier = build_colonnade_pier(height_u=520.0, width_u=108.0)
            Vp, _, _, _, _ = m_pier.arrays()
            self.assertAlmostEqual(float(Vp[:, 1].max() - Vp[:, 1].min()), 520.0, places=1)

            # Squat 400u wall (< 480u) MUST FAIL!
            m_squat400 = build_beveled_flagstone_floor(arena_tiles=16, dais_radius_tiles=3.5)
            lair_kit.build_perimeter_walls_open_south(m_squat400, arena_tiles=16, wall_height_u=400.0)
            lr400 = audit_lair_surface_richness(m_squat400)
            self.assertFalse(lr400["ok"], lr400)
            self.assertFalse(lr400["checks"]["monumental_wall_height_ge_480u"])

            # Pale lavender-grey 520u walls (L=36) MUST FAIL dark basalt wall gate!
            lav_wall_pal = {"wall_dark": pack(42, 2, 34), "wall_mid": pack(42, 2, 38), "wall_frieze": pack(42, 2, 40)}
            m_lav_wall = build_beveled_flagstone_floor(arena_tiles=16, dais_radius_tiles=3.5)
            lair_kit.build_perimeter_walls_open_south(m_lav_wall, arena_tiles=16, wall_height_u=520.0, palette=lav_wall_pal)
            lr_lav = audit_lair_surface_richness(m_lav_wall)
            self.assertFalse(lr_lav["ok"], lr_lav)
            self.assertTrue(lr_lav["checks"]["monumental_wall_height_ge_480u"])
            self.assertFalse(lr_lav["checks"]["dark_basalt_walls_median_le_28"])

            # ----------------------------------------------------------------
            # UPGRADE #3: armour_tweak — Deep rich tabard (tabard_L <= 38) + non-bulbous tight shoulder check (<= 98u)
            # ----------------------------------------------------------------
            def _armour_box(x_half: float, y0: float, y1: float, colors_seq: list[int]) -> dict:
                # Closed box vertices in cache coords (x, y_down, z) duplicated across faces to match colors_seq
                verts = [
                    [-x_half, y0, -10.0], [x_half, y0, -10.0], [x_half, y1, -10.0], [-x_half, y1, -10.0],
                    [-x_half, y0, 10.0], [x_half, y0, 10.0], [x_half, y1, 10.0], [-x_half, y1, 10.0],
                ]
                base_f = [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6)]
                faces = [base_f[i % len(base_f)] for i in range(len(colors_seq))]
                return {"vertices": verts, "faces": faces, "colors": colors_seq}

            helm_oss_d = _armour_box(12.0, -196.0, -168.0, [pack(40, 1, 6)] * 6 + [pack(40, 1, 20)] * 74 + [pack(8, 2, 64)] * 20)
            # Ossuary-style dark steel body (96u male shoulder span <= 98u) + deep emerald tabard legs (L=28..34, <18% bone)
            body_tight_d = _armour_box(48.0, -162.0, -114.0, [pack(40, 1, 18)] * 45 + [pack(40, 1, 24)] * 35 + [pack(8, 2, 62)] * 20)
            legs_emerald_d = _armour_box(18.0, -114.0, -18.0, [pack(40, 1, 18)] * 45 + [pack(24, 5, 30)] * 42 + [pack(8, 2, 60)] * 13)
            arm_pass = audit_armour_endgame_contrast(helm_oss_d, body_tight_d, legs_emerald_d)
            self.assertTrue(arm_pass["ok"], arm_pass)
            self.assertEqual(arm_pass["body_shoulder_x_span_u"], 96.0)
            self.assertLessEqual(arm_pass["legs_p75_L"], 40.0)
            self.assertLess(arm_pass["legs_bright_L48_share"], 0.18)

            # Bright chalky L=60 front skirt on legs + oversized bulbous 112u dome pauldrons MUST FAIL!
            body_bulbous_d = _armour_box(56.0, -162.0, -114.0, [pack(40, 1, 18)] * 50 + [pack(40, 1, 24)] * 35 + [pack(8, 2, 62)] * 15)
            legs_chalky_skirt_d = _armour_box(18.0, -114.0, -18.0, [pack(40, 1, 20)] * 55 + [pack(32, 2, 60)] * 45)
            arm_fail = audit_armour_endgame_contrast(helm_oss_d, body_bulbous_d, legs_chalky_skirt_d)
            self.assertFalse(arm_fail["ok"], arm_fail)
            self.assertFalse(arm_fail["checks"]["legs_no_bright_chalky_skirt_p75_le_40"])
            self.assertFalse(arm_fail["checks"]["tight_shoulder_silhouette_le_98u"])
            self.assertEqual(arm_fail["body_shoulder_x_span_u"], 112.0)

            # ----------------------------------------------------------------
            # UPGRADE #4: weapon_hd — Warm burnished OSRS gold (H=7..9, S=5..6, L=38..58) vs olive-mustard + bold crystal
            # ----------------------------------------------------------------
            # Bad weapon: dull desaturated olive-mustard head (H=11, S=3, L=44) + tiny 6u crystal
            m_olive = Mesh("olive_escapement")
            bk_rod(m_olive, [(0.0, 0.0, -90.0), (0.0, 0.0, 75.0)], [3.2, 3.2], pack(40, 1, 18), n=6)
            bk_torus(m_olive, (0.0, 0.0, 114.0), R=32.0, r=5.0, col=pack(11, 3, 44), n=16, sect=4)
            bk_ball(m_olive, (0.0, 0.0, 114.0), r=3.0, col=pack(34, 7, 72), n=4)  # tiny 6u diameter crystal
            p_olive = _write_mesh_bin(tdp / "olive_escapement.bin", m_olive)
            bt_olive = audit_weapon_sun_blowout_and_thickness(p_olive)
            self.assertFalse(bt_olive["ok"], bt_olive)
            self.assertFalse(bt_olive["checks"]["head_not_dull_olive_mustard"])
            self.assertFalse(bt_olive["bold_focal_crystal_ok"])
            self.assertTrue(any("crystal" in a.lower() for a in bt_olive["advisories"]))
            wh_olive = audit_weapon_head_silhouette(p_olive)
            self.assertFalse(wh_olive["ok"], wh_olive)
            self.assertFalse(wh_olive["checks"]["head_not_dull_olive_mustard"])

            # Good weapon: rich burnished OSRS gold (H=8, S=5, L=48) + sturdy dark shaft + bold 14u focal crystal (>= 4% head)
            m_gold = Mesh("burnished_escapement")
            bk_rod(m_gold, [(0.0, 0.0, -90.0), (0.0, 0.0, 75.0)], [3.2, 3.2], pack(40, 1, 18), n=6)
            bk_torus(m_gold, (0.0, 0.0, 114.0), R=32.0, r=5.0, col=pack(8, 5, 48), n=16, sect=4)
            bk_ball(m_gold, (0.0, 0.0, 114.0), r=7.0, col=pack(34, 7, 72), n=4)  # bold 14u diameter crystal (<12% total faces)
            p_gold = _write_mesh_bin(tdp / "burnished_escapement.bin", m_gold)
            bt_gold = audit_weapon_sun_blowout_and_thickness(p_gold)
            self.assertTrue(bt_gold["ok"], bt_gold)
            self.assertTrue(bt_gold["checks"]["head_not_dull_olive_mustard"])
            self.assertGreater(bt_gold["head_burnished_gold_share"], 0.70)
            self.assertTrue(bt_gold["bold_focal_crystal_ok"], bt_gold)
            self.assertGreaterEqual(bt_gold["focal_crystal_diameter_u"], 12.0)
            wh_gold = audit_weapon_head_silhouette(p_gold)
            self.assertTrue(wh_gold["ok"], wh_gold)

            # Verify bootstrap & playbooks reflect v8.5.0-frozen
            boot74 = get_agent_bootstrap("room_lair_hd")
            self.assertIn("v9.2.0-frozen", boot74["system"])
            self.assertIn("fable_lair_camera_lines", read_guide("room_lair_hd")["portable_playbook"])
            self.assertIn("material_ramps", read_guide("boss_hd_static")["portable_playbook"])
            self.assertIn("tabard_L <= 38", read_guide("armour_tweak")["portable_playbook"])
            self.assertIn("H=7..9, S=5..6, L=38..58", read_guide("weapon_hd")["portable_playbook"])

    def test_41_forge_v75_parity_loop_and_v7_guards(self):
        """Forge v8.5.0-frozen regression suite verifying the Fable Blind-Panel Parity Loop & all 4 Wave v7 craft guards."""
        import numpy as np

        from asset_forge import __version__
        from asset_forge.doctor import get_agent_bootstrap
        from asset_forge.fable_craft import (
            CANONICAL_WEAPON_STANCE_DONORS,
            REAL_WEAPON_SPECS,
            Mesh,
            angular_loft,
            articulated_limb_and_foot,
            audit_armour_endgame_contrast,
            audit_boss_material_contrast,
            audit_boss_silhouette_presence,
            audit_lair_surface_richness,
            audit_weapon_head_silhouette,
            audit_weapon_sun_blowout_and_thickness,
            bk_ball,
            bk_rod,
            bk_torus,
            build_beveled_flagstone_floor,
            lair_kit,
            pack,
            sculpted_head_with_jaw,
        )
        from asset_forge.gates import check_blind_panel_parity, run_all_applicable_gates
        from asset_forge.osrs_codec import encode_model
        from asset_forge.registry import inspect_domain, read_guide, verify_domain_lock
        from asset_forge.workflow import (
            create_workflow,
            load_workflow,
            record_blind_panel,
            record_build_round,
        )

        self.assertEqual(__version__, "9.2.0-frozen")
        self.assertTrue(verify_domain_lock()["ok"])
        self.assertEqual(verify_domain_lock()["count"], 10)
        _srv = _load_forge_mcp_server()
        self.assertEqual(len(_srv.TOOLS), EXPECTED_MCP_TOOL_COUNT)

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)

            def _write_mesh_bin(path: Path, mesh: Mesh) -> Path:
                Vm, Fm, Cm, FLm, _ = mesh.arrays()
                Vq = np.rint(Vm).astype(np.int32)
                path.write_bytes(encode_model({
                    "vertices": [(int(v[0]), int(v[1]), int(v[2])) for v in Vq],
                    "faces": [(int(a), int(b), int(c)) for a, b, c in Fm],
                    "colors": [int(c) for c in Cm],
                    "priorities": [0] * len(Fm),
                    "render_types": [int(x) for x in FLm],
                }))
                return path

            # ----------------------------------------------------------------
            # UPGRADE #1: Fable Blind-Panel Parity Loop Guard (r09 block vs r16+ honest handoff vs >=50% pass)
            # ----------------------------------------------------------------
            wf_dir = tdp / "wf_parity_loop"
            wf = create_workflow("boss_hd_static", "Kiln Heron", workspace_dir=wf_dir, creativity=8)
            for ri in range(1, 10):  # 9 rounds (r01..r09)
                record_build_round(
                    wf,
                    f"r{ri:02d}",
                    summary=f"Refinement round {ri}",
                    defects_targeted=["side_depth", "wing_colour"],
                    worst_3_problems_vs_peer=["Thin side profile", "Flat orange wings", "Weak iron framing"],
                )

            # 0/8 colour votes at r09 -> needs_more_refinement=True + concrete remediation_directive, parity gate FAILS!
            losing_votes = [
                {"pair": "vs_yama_f", "mode": "colour", "order": "o1", "winner": "B", "result": "loss"},
                {"pair": "vs_yama_f", "mode": "colour", "order": "o2", "winner": "A", "result": "loss"},
                {"pair": "vs_araxxor_f", "mode": "colour", "order": "o1", "winner": "B", "result": "loss"},
                {"pair": "vs_araxxor_f", "mode": "colour", "order": "o2", "winner": "A", "result": "loss"},
                {"pair": "vs_sol_s", "mode": "colour", "order": "o1", "winner": "B", "result": "loss"},
                {"pair": "vs_sol_s", "mode": "colour", "order": "o2", "winner": "A", "result": "loss"},
                {"pair": "vs_admiral_r", "mode": "colour", "order": "o1", "winner": "B", "result": "loss"},
                {"pair": "vs_admiral_r", "mode": "colour", "order": "o2", "winner": "A", "result": "loss"},
            ]
            bp_r09 = _srv.dispatch_tool("forge_record_blind_panel", {
                "workflow": str(wf_dir),
                "judge_backend": "codex",
                "votes": losing_votes,
                "verbatim_non_win_quotes": ["Paper-thin in side profile and wings collapse into flat red-orange panels."],
            })
            self.assertFalse(bp_r09["ok"], bp_r09)  # No panel evidence, retain loss diagnostics.
            self.assertEqual(bp_r09["overall_win_rate"], 0.0)
            self.assertEqual(bp_r09["colour_votes"], 8)
            self.assertEqual(bp_r09["colour_win_rate"], 0.0)
            self.assertTrue(bp_r09["needs_more_refinement"], bp_r09)
            self.assertIsNotNone(bp_r09["remediation_directive"])
            self.assertIn("Fable Parity Loop", bp_r09["remediation_directive"])

            par_r09 = check_blind_panel_parity(bp_r09["receipt_path"], workflow_path=wf_dir / "workflow.json")
            self.assertFalse(par_r09["ok"], par_r09)
            self.assertTrue(par_r09["needs_more_refinement"])
            self.assertEqual(par_r09["round_count"], 9)

            # run_all_applicable_gates also fails blind_panel_parity at r09!
            g_r09 = run_all_applicable_gates(domain_id="boss_hd_static", workflow_path=wf_dir / "workflow.json")
            bp_gate_r09 = next((g for g in g_r09["gates"] if g.get("gate") == "blind_panel_parity"), None)
            self.assertIsNotNone(bp_gate_r09)
            self.assertFalse(bp_gate_r09["ok"], bp_gate_r09)
            self.assertFalse(g_r09["all_gates_pass"])

            # Mixed colour-loss (0/4 colour) + neutral-win (4/4 neutral => 50% overall):
            # record_blind_panel flags needs_more_refinement=True (colour_win_rate < 0.35),
            # while check_blind_panel_parity ONLY fails when overall_win_rate < 0.50 AND round_count < 16!
            mixed_votes = [
                {"pair": "vs_yama_c", "mode": "colour", "order": "o1", "winner": "B", "result": "loss"},
                {"pair": "vs_yama_c", "mode": "colour", "order": "o2", "winner": "A", "result": "loss"},
                {"pair": "vs_araxxor_c", "mode": "colour", "order": "o1", "winner": "B", "result": "loss"},
                {"pair": "vs_araxxor_c", "mode": "colour", "order": "o2", "winner": "A", "result": "loss"},
                {"pair": "vs_yama_n", "mode": "neutral", "order": "o1", "winner": "A", "result": "win"},
                {"pair": "vs_yama_n", "mode": "neutral", "order": "o2", "winner": "B", "result": "win"},
                {"pair": "vs_araxxor_n", "mode": "neutral", "order": "o1", "winner": "A", "result": "win"},
                {"pair": "vs_araxxor_n", "mode": "neutral", "order": "o2", "winner": "B", "result": "win"},
            ]
            bp_mixed = record_blind_panel(
                wf_dir,
                judge_backend="codex",
                votes=mixed_votes,
                verbatim_non_win_quotes=["Colour still loses on flat panels."],
            )
            self.assertEqual(bp_mixed["overall_win_rate"], 0.5)
            self.assertEqual(bp_mixed["colour_win_rate"], 0.0)
            self.assertTrue(bp_mixed["needs_more_refinement"])
            par_mixed = check_blind_panel_parity(bp_mixed, round_count=9)
            self.assertFalse(par_mixed["ok"], par_mixed)
            self.assertEqual(par_mixed["status"], "unverified_panel_evidence")

            # Reach r16 (16 genuine rounds): honest handoff allowed even if overall_win_rate < 0.50!
            wf = load_workflow(wf_dir)
            for ri in range(10, 17):
                record_build_round(
                    wf,
                    f"r{ri:02d}",
                    summary=f"Targeted defect fix round {ri}",
                    defects_targeted=["colour_contrast"],
                    worst_3_problems_vs_peer=["Still slightly softer than Yama"],
                )
            bp_r16 = record_blind_panel(
                wf_dir,
                judge_backend="codex",
                votes=losing_votes,
                verbatim_non_win_quotes=["Still behind Yama after 16 rounds."],
            )
            self.assertEqual(bp_r16["round_count"], 16)
            self.assertFalse(bp_r16["needs_more_refinement"])
            par_r16 = check_blind_panel_parity(bp_r16["receipt_path"], workflow_path=wf_dir / "workflow.json")
            self.assertFalse(par_r16["ok"], par_r16)
            self.assertFalse(par_r16["handoff_allowed"])
            self.assertEqual(par_r16["status"], "unverified_panel_evidence")

            # ----------------------------------------------------------------
            # UPGRADE #2: armour_tweak — Anti-Canary-Yellow Pauldrons & Anti-Primary-Red Toy Skirt
            # ----------------------------------------------------------------
            def _armour_box(x_half: float, y0: float, y1: float, colors_seq: list[int]) -> dict:
                verts = [
                    [-x_half, y0, -10.0], [x_half, y0, -10.0], [x_half, y1, -10.0], [-x_half, y1, -10.0],
                    [-x_half, y0, 10.0], [x_half, y0, 10.0], [x_half, y1, 10.0], [-x_half, y1, 10.0],
                ]
                base_f = [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6)]
                faces = [base_f[i % len(base_f)] for i in range(len(colors_seq))]
                return {"vertices": verts, "faces": faces, "colors": colors_seq}

            # Bad Bellwarden-style canary-yellow pauldrons (>12% H=10, S=6, L=52) + fire-engine primary-red skirt (>22% H=1, S=6, L=46)
            helm_canary = _armour_box(12.0, -196.0, -168.0, [pack(40, 1, 6)] * 6 + [pack(40, 1, 20)] * 70 + [pack(10, 6, 52)] * 24)
            body_canary = _armour_box(46.0, -162.0, -114.0, [pack(40, 1, 18)] * 70 + [pack(10, 6, 52)] * 30)
            legs_toyred = _armour_box(18.0, -114.0, -18.0, [pack(40, 1, 18)] * 60 + [pack(1, 6, 46)] * 32 + [pack(8, 2, 58)] * 8)
            arm_toy = audit_armour_endgame_contrast(helm_canary, body_canary, legs_toyred)
            self.assertFalse(arm_toy["ok"], arm_toy)
            self.assertFalse(arm_toy["checks"]["no_garish_saturated_yellow_or_primary_slabs"])
            self.assertGreater(arm_toy["helm_garish_yellow_share"], 0.12)
            self.assertGreater(arm_toy["body_garish_yellow_share"], 0.12)
            self.assertGreater(arm_toy["legs_primary_red_share"], 0.22)

            # Good Ossuary-style dark gunmetal + restrained <=10% antique gold/muted bone + deep rich crimson tabard (L=26) PASSES!
            helm_oss = _armour_box(12.0, -196.0, -168.0, [pack(40, 1, 6)] * 6 + [pack(40, 1, 20)] * 78 + [pack(8, 2, 62)] * 16)
            body_oss = _armour_box(47.0, -162.0, -114.0, [pack(40, 1, 18)] * 50 + [pack(40, 1, 24)] * 34 + [pack(8, 2, 60)] * 10 + [pack(8, 4, 44)] * 6)
            legs_deep = _armour_box(18.0, -114.0, -18.0, [pack(40, 1, 18)] * 50 + [pack(1, 5, 26)] * 40 + [pack(8, 2, 58)] * 10)
            arm_good = audit_armour_endgame_contrast(helm_oss, body_oss, legs_deep)
            self.assertTrue(arm_good["ok"], arm_good)
            self.assertTrue(arm_good["checks"]["no_garish_saturated_yellow_or_primary_slabs"])

            # ----------------------------------------------------------------
            # UPGRADE #3: boss_hd_static — Volumetric 3D Mass (>= 0.42) + Anti-Flat Red/Orange Wing Slab
            # ----------------------------------------------------------------
            # Bad paper-thin Kiln Heron: wide X wingspan (~620u) but flat thin Y depth (~120u -> ratio ~0.19 < 0.42!)
            m_thin_bird = Mesh("paper_thin_heron")
            angular_loft(
                m_thin_bird,
                [(0.0, 0.0, 120.0 + i * 75.0) for i in range(7)],
                [(65.0, 38.0), (75.0, 44.0), (62.0, 38.0), (72.0, 42.0), (60.0, 36.0), (45.0, 30.0), (30.0, 24.0)],
                pack(2, 6, 42),
                n_sides=8,
            )
            for sx in (-1.0, 1.0):
                angular_loft(
                    m_thin_bird,
                    [(sx * 70.0, 0.0, 420.0), (sx * 190.0, 8.0, 500.0), (sx * 310.0, 12.0, 460.0)],
                    [(22.0, 14.0), (18.0, 10.0), (0.0, 0.0)],
                    pack(3, 6, 44),
                    n_sides=5,
                )
            V_tb, F_tb, _, _, _ = m_thin_bird.arrays()
            sil_thin = audit_boss_silhouette_presence(V_tb, F_tb)
            self.assertFalse(sil_thin["ok"], sil_thin)
            self.assertFalse(sil_thin["checks"]["volumetric_3d_mass_ratio_ge_0_42"])
            self.assertLess(sil_thin["volumetric_depth_ratio"], 0.42)

            # Good volumetric 3D boss (heavy depth in BOTH X and Y -> ratio >= 0.42) PASSES!
            m_vol = Mesh("volumetric_colossus")
            angular_loft(
                m_vol,
                [(0.0, 0.0, 140.0 + i * 70.0) for i in range(7)],
                [(78.0, 68.0), (88.0, 74.0), (74.0, 64.0), (96.0, 80.0), (104.0, 84.0), (82.0, 68.0), (54.0, 48.0)],
                pack(4, 3, 18),
                n_sides=8,
                pulse=0.05,
                twist=0.16,
            )
            for sx in (-1.0, 1.0):
                articulated_limb_and_foot(
                    m_vol,
                    [(sx * 56.0, 0.0, 160.0), (sx * 70.0, -24.0, 82.0), (sx * 64.0, -8.0, 20.0)],
                    [34.0, 26.0, 20.0],
                    foot_style="armored_foot",
                    ground_z=0.0,
                )
                angular_loft(
                    m_vol,
                    [(sx * 82.0, 35.0, 430.0), (sx * 165.0, 95.0, 515.0), (sx * 240.0, 145.0, 470.0)],
                    [(28.0, 24.0), (22.0, 18.0), (0.0, 0.0)],
                    pack(40, 1, 18),
                    n_sides=6,
                )
            sculpted_head_with_jaw(m_vol, origin=(0.0, -40.0, 540.0), scale=0.80)
            V_vol, F_vol, _, _, _ = m_vol.arrays()
            sil_vol = audit_boss_silhouette_presence(V_vol, F_vol)
            self.assertTrue(sil_vol["ok"], sil_vol)
            self.assertTrue(sil_vol["checks"]["volumetric_3d_mass_ratio_ge_0_42"])
            self.assertGreaterEqual(sil_vol["volumetric_depth_ratio"], 0.42)

            # Broad flat saturated red-orange wing panels (>30% H=0..5, S>=6 with p90-p10 < 18) MUST FAIL!
            C_flat_ro = np.array(
                [pack(40, 1, 12)] * 25 + [pack(40, 1, 20)] * 20
                + [pack(2, 6, 40)] * 22 + [pack(3, 6, 46)] * 20
                + [pack(8, 2, 58)] * 13,
                dtype=np.int64,
            )
            mc_ro_bad = audit_boss_material_contrast(C_flat_ro)
            self.assertFalse(mc_ro_bad["ok"], mc_ro_bad)
            self.assertFalse(mc_ro_bad["checks"]["no_flat_saturated_red_orange_slab"])
            self.assertGreater(mc_ro_bad["sat_red_orange_share"], 0.30)
            self.assertLess(mc_ro_bad["sat_red_orange_intra_L_span"], 18.0)

            # ----------------------------------------------------------------
            # UPGRADE #4: room_lair_hd — Warm-vs-Cool Contrast (>= 3%) + True 3D Stepped Dais Relief (>= 16u)
            # ----------------------------------------------------------------
            # Cold monochrome room (zero warm gold/fire accents) MUST FAIL warm_vs_cool_accent_ge_3pct!
            cold_pal = {
                "wall_trim": pack(40, 1, 26),
                "dais_kerb": pack(40, 1, 24),
                "keystone": pack(40, 1, 26),
                "carpet_main": pack(40, 2, 20),
                "carpet_trim": pack(40, 1, 26),
                "brazier_flame": pack(38, 2, 46),
            }
            m_cold = build_beveled_flagstone_floor(arena_tiles=16, dais_radius_tiles=3.5, palette=cold_pal)
            lair_kit.build_perimeter_walls_open_south(m_cold, arena_tiles=16, wall_height_u=520.0, palette=cold_pal)
            lr_cold = audit_lair_surface_richness(m_cold)
            self.assertFalse(lr_cold["ok"], lr_cold)
            self.assertFalse(lr_cold["checks"]["warm_vs_cool_accent_ge_3pct"])
            self.assertLess(lr_cold["warm_accent_share"], 0.03)

            # Sticker-flat flush floor dais (gold_rim_height_u=4.0 < 16u) MUST FAIL stepped_dais_rim_relief_ge_16u!
            m_flat_dais = build_beveled_flagstone_floor(arena_tiles=16, dais_radius_tiles=3.5, gold_rim_height_u=4.0)
            lair_kit.build_perimeter_walls_open_south(m_flat_dais, arena_tiles=16, wall_height_u=520.0)
            lr_flat = audit_lair_surface_richness(m_flat_dais)
            self.assertFalse(lr_flat["ok"], lr_flat)
            self.assertFalse(lr_flat["checks"]["stepped_dais_rim_relief_ge_16u"])
            self.assertLess(lr_flat["dais_rim_height_u"], 16.0)

            # Default beveled flagstone floor + 520u basalt walls + braziers PASSES both!
            m_lair_good = build_beveled_flagstone_floor(arena_tiles=18, dais_radius_tiles=3.5)
            lair_kit.build_perimeter_walls_open_south(m_lair_good, arena_tiles=18, wall_height_u=520.0)
            lr_good = audit_lair_surface_richness(m_lair_good)
            self.assertTrue(lr_good["ok"], lr_good)
            self.assertGreaterEqual(lr_good["warm_accent_share"], 0.03)
            self.assertGreaterEqual(lr_good["dais_rim_height_u"], 16.0)

            # ----------------------------------------------------------------
            # UPGRADE #5: weapon_hd — Canonical Upright Staff Donors + >= 10u 3D Head Edge-On Thickness
            # ----------------------------------------------------------------
            self.assertEqual(REAL_WEAPON_SPECS["shadow"]["stance"], "upright_staff")
            self.assertEqual(REAL_WEAPON_SPECS["nmstaff"]["stance"], "upright_staff")
            self.assertEqual(REAL_WEAPON_SPECS["kodai"]["stance"], "upright_staff")
            self.assertEqual(REAL_WEAPON_SPECS["scythe"]["stance"], "diagonal_polearm")
            self.assertIn(27275, CANONICAL_WEAPON_STANCE_DONORS["upright_staff"]["item_ids"])
            self.assertIn(22325, CANONICAL_WEAPON_STANCE_DONORS["diagonal_polearm"]["item_ids"])

            # Paper-thin crown ring (r=2.0 -> 3D head depth ~4u < 10u) MUST FAIL head_3d_depth_ge_10u!
            m_paper_head = Mesh("paper_thin_halo")
            bk_rod(m_paper_head, [(0.0, 0.0, -90.0), (0.0, 0.0, 75.0)], [3.2, 3.2], pack(40, 1, 18), n=6)
            bk_torus(m_paper_head, (0.0, 0.0, 114.0), R=32.0, r=2.0, col=pack(8, 5, 48), n=16, sect=4)
            p_paper = _write_mesh_bin(tdp / "paper_thin_halo.bin", m_paper_head)
            bt_paper = audit_weapon_sun_blowout_and_thickness(p_paper)
            self.assertFalse(bt_paper["ok"], bt_paper)
            self.assertFalse(bt_paper["checks"]["head_3d_depth_ge_10u"])
            self.assertLess(bt_paper["head_depth_u"], 10.0)
            wh_paper = audit_weapon_head_silhouette(p_paper)
            self.assertFalse(wh_paper["ok"], wh_paper)
            self.assertFalse(wh_paper["checks"]["head_3d_depth_ge_10u"])

            # Thick sculpted 3D crown ring (r=5.5 -> 3D head depth >= 11u) + bold 14u crystal PASSES!
            m_thick_head = Mesh("sculpted_3d_halo")
            bk_rod(m_thick_head, [(0.0, 0.0, -90.0), (0.0, 0.0, 75.0)], [3.2, 3.2], pack(40, 1, 18), n=6)
            bk_torus(m_thick_head, (0.0, 0.0, 114.0), R=32.0, r=5.5, col=pack(8, 5, 48), n=16, sect=4)
            bk_ball(m_thick_head, (0.0, 0.0, 114.0), r=7.0, col=pack(34, 7, 72), n=4)
            p_thick = _write_mesh_bin(tdp / "sculpted_3d_halo.bin", m_thick_head)
            bt_thick = audit_weapon_sun_blowout_and_thickness(p_thick)
            self.assertTrue(bt_thick["ok"], bt_thick)
            self.assertGreaterEqual(bt_thick["head_depth_u"], 10.0)
            wh_thick = audit_weapon_head_silhouette(p_thick)
            self.assertTrue(wh_thick["ok"], wh_thick)

            # Verify bootstrap, locked domains & playbooks reflect v8.5.0-frozen
            boot75 = get_agent_bootstrap("boss_hd_static")
            self.assertIn("v9.2.0-frozen", boot75["system"])
            self.assertTrue(any("FABLE BLIND-PANEL PARITY LOOP" in r for r in boot75["non_negotiable_rules"]))
            self.assertEqual(inspect_domain("boss_hd_static")["hard_budgets"]["min_volumetric_depth_ratio"], 0.42)
            self.assertEqual(inspect_domain("armour_tweak")["hard_budgets"]["max_body_helm_garish_yellow_share"], 0.12)
            self.assertEqual(inspect_domain("room_lair_hd")["hard_budgets"]["min_dais_rim_height_u"], 16)
            self.assertEqual(inspect_domain("weapon_hd")["hard_budgets"]["min_head_depth_u"], 10.0)
            self.assertIn("no_garish_saturated_yellow_or_primary_slabs", read_guide("armour_tweak")["portable_playbook"])
            self.assertIn("0.42", read_guide("boss_hd_static")["portable_playbook"])
            self.assertIn("dais_rim_height_u", read_guide("room_lair_hd")["portable_playbook"])
            self.assertIn("CANONICAL_WEAPON_STANCE_DONORS", read_guide("weapon_hd")["portable_playbook"])

    def test_42_forge_v80_true_fable_goal_v6_parity(self):
        """Forge v8.5.0-frozen regression suite verifying TRUE verbatim Fable Goal v6 Method & Executable Toolkit parity."""
        import math

        import numpy as np
        from PIL import Image

        from asset_forge import __version__, osrs_codec
        from asset_forge.doctor import get_agent_bootstrap
        from asset_forge.fable_craft import (
            BARE_HEAD_RINGS,
            CHEST,
            HEAD,
            Design,
            Mesh,
            Piece,
            PosedClearanceSolver,
            apply_female_helm_fit,
            audit_boss_per_view_families,
            audit_weapon_grip_bare_zone,
            audit_weapon_size_creep,
            bk_ball,
            bk_rod,
            bk_torus,
            build_fitted_helm_shell,
            build_flagstone_cell,
            build_lair_sanctuary_ark,
            check_bare_head_standoff,
            diagnose_plate_hits,
            get_fable_craft_info,
            layout_donor_inventory_model,
            make_neutral_steel_bin,
            measure_boss_anatomy,
            measure_boss_surround_luma,
            pack,
            polar_zip_socket,
            reduce_and_paint_osrs_crisp,
            relief,
            render_backface_cull_check,
            render_debug_sides_check,
            standing_object_inward_rotation,
            taubin_fair_outside_focal,
            tidy_snap_safe,
            to_cache,
            unpack,
        )
        from asset_forge.linter import lint_workflow
        from asset_forge.registry import inspect_domain, read_guide, verify_domain_lock
        from asset_forge.workflow import create_workflow, load_workflow

        self.assertEqual(__version__, "9.2.0-frozen")
        _srv = _load_forge_mcp_server()
        self.assertEqual(len(_srv.TOOLS), EXPECTED_MCP_TOOL_COUNT)
        lock = verify_domain_lock()
        self.assertTrue(lock["ok"], lock)
        self.assertEqual(lock["count"], 10)

        def _write_mesh_bin(path: Path, mesh: Mesh, *, z_up: bool = False) -> Path:
            V, F, C, FL, _ = mesh.arrays()
            V_c = np.stack([V[:, 0], -V[:, 2], V[:, 1]], axis=1) if z_up else V
            raw = osrs_codec.encode_model({
                "vertices": np.rint(V_c).astype(np.int32),
                "faces": F.astype(np.int32),
                "colors": C.astype(np.int64).tolist(),
                "render_types": FL.astype(np.int32).tolist(),
            })
            path.write_bytes(raw)
            return path

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)

            # ----------------------------------------------------------------
            # 1. armour_kit: BARE_HEAD_RINGS, build_fitted_helm_shell, apply_female_helm_fit,
            #    PosedClearanceSolver, diagnose_plate_hits, layout_donor_inventory_model, make_neutral_steel_bin
            # ----------------------------------------------------------------
            self.assertEqual(len(BARE_HEAD_RINGS), 8)
            shell_m = build_fitted_helm_shell(setback_front_d=2.8)
            Vs, Fs, Cs, _, _ = shell_m.arrays()
            self.assertGreater(len(Fs), 60)
            # Front centre vertex on middle ring (h=184.0) was set back by +2.8u from -19.0 -> ~ -16.2
            mid_front = Vs[(np.abs(Vs[:, 0]) < 1e-3) & (np.abs(Vs[:, 2] - 184.0) < 0.2) & (Vs[:, 1] < 0.0)]
            self.assertGreater(len(mid_front), 0)
            self.assertAlmostEqual(float(mid_front[0, 1]), -16.2, places=2)
            # Fits cleanly 1-2u off the bare head (median standoff in ideal 1-2u band; with front face plate or 0 setback passes all 4 checks!)
            helm_p = Piece(to_cache(Vs), Fs, Cs, np.full(len(Fs), 6), np.full(len(Vs), HEAD), np.zeros(len(Fs), dtype=np.int64))
            helm_bin = tdp / "fitted_helm_male.bin"
            helm_p.save(helm_bin)
            fit_shell = check_bare_head_standoff(helm_bin)
            self.assertTrue(fit_shell["in_ideal_1_to_2u_band"], fit_shell)
            self.assertTrue(fit_shell["checks"]["not_bucket_helm"], fit_shell)
            shell_full = build_fitted_helm_shell(setback_front_d=0.0)
            Vsf, Fsf, Csf, _, _ = shell_full.arrays()
            helm_full_bin = tdp / "fitted_helm_full.bin"
            Piece(to_cache(Vsf), Fsf, Csf, np.full(len(Fsf), 6), np.full(len(Vsf), HEAD), np.zeros(len(Fsf), dtype=np.int64)).save(helm_full_bin)
            fit_chk = check_bare_head_standoff(helm_full_bin)
            self.assertTrue(fit_chk["ok"], fit_chk)

            # apply_female_helm_fit shrinks width & depth by 0.93 and shifts +0.9
            helm_f = helm_p.copy()
            x_span_before = float(helm_f.V[:, 0].max() - helm_f.V[:, 0].min())
            d_mean_before = float(helm_f.V[:, 2].mean())
            apply_female_helm_fit(helm_f, scale_x=0.93, scale_d=0.93, shift_d=0.9)
            self.assertAlmostEqual(float(helm_f.V[:, 0].max() - helm_f.V[:, 0].min()), x_span_before * 0.93, places=3)
            self.assertAlmostEqual(float(helm_f.V[:, 2].mean()), d_mean_before + 0.9, places=3)

            # PosedClearanceSolver (synthetic posed Kabsch + static fallback + Design.conform wiring)
            # Build a small flat donor chest wall at d = -10 (kit), h = 130..160, x = -15..15
            m_donor = Mesh("donor_chest")
            relief(m_donor, [([(-15.0, 130.0), (15.0, 130.0), (15.0, 160.0), (-15.0, 160.0)], pack(40, 1, 22))], 2.0, pos=-10.0)
            Vd, Fd, Cd, FLd, _ = m_donor.arrays()
            donor_p = Piece(to_cache(Vd), Fd, Cd, np.full(len(Fd), 3), np.full(len(Vd), CHEST), np.zeros(len(Fd), dtype=np.int64), FLd)
            D_test = Design("test_arm", "Test Armour", {"helm": (helm_p, helm_f), "body": (donor_p, donor_p.copy()), "legs": (donor_p.copy(), donor_p.copy())})
            solver = PosedClearanceSolver(D_test, use_native_poses=False)
            self.assertEqual(solver.mode, "static_fallback")
            # Register synthetic rigid-translated pose to exercise Kabsch path directly
            vb_syn = donor_p.V.copy()
            posed_syn = [vb_syn + np.array([2.0, -1.0, 0.5]), vb_syn + np.array([-2.0, 0.5, -0.5])]
            solver.register_synthetic_poses(0, vb_syn, donor_p.F, posed_syn, {("body", CHEST): list(range(len(vb_syn)))})
            # Plate initially intersecting the donor wall at d = -9.5 -> solve_best_lift lifts it clear along -d!
            m_plate = Mesh("chest_emblem")
            relief(m_plate, [([(-4.0, 140.0), (4.0, 140.0), (4.0, 150.0), (-4.0, 150.0)], pack(9, 4, 48))], 2.0, pos=-9.5)
            Vp_k, Fp_k, _, _, _ = m_plate.arrays()
            Vp_c = to_cache(Vp_k)
            lift_res = solver.solve_best_lift(0, "body", CHEST, Vp_c, Fp_k, direction="front", max_steps=9, step_u=0.5, static_base=donor_p)
            self.assertTrue(lift_res["ok"], lift_res)
            self.assertEqual(lift_res["min_cuts"], 0)
            self.assertGreater(lift_res["lift_u"], 0.0)

            # Conform via Design with clear_solver and export; also add an intentionally intersecting tag for diagnose_plate_hits
            D_test.conform("body", m_plate, CHEST, side="front", tag="clean_plate", clear_solver=solver)
            m_bad = Mesh("piercing_plate")
            relief(m_bad, [([(-5.0, 142.0), (5.0, 142.0), (5.0, 148.0), (-5.0, 148.0)], pack(0, 6, 40))], 4.0, pos=-9.0)
            D_test.add("body", m_bad, CHEST, tag="piercing_plate", conform=None)
            exp_dir = tdp / "armour_build"
            D_test.export(exp_dir)
            hits_rep = diagnose_plate_hits(exp_dir, "piercing_plate", gender=0, use_native_poses=False)
            self.assertTrue(hits_rep["ok"], hits_rep)
            self.assertGreater(hits_rep["tagged_tris"], 0)
            self.assertGreater(hits_rep["total_hits"], 0)
            self.assertIn("body", hits_rep["by_owner"])

            # layout_donor_inventory_model: exact recovery of known 90-deg rotation + 1.25 scale + shift
            # Build asymmetric L-shaped donor worn mesh so principal axes are unambiguous
            m_asym = Mesh("asym_worn")
            bk_rod(m_asym, [(0.0, 0.0, 0.0), (0.0, 0.0, 60.0)], [6.0, 5.0], pack(40, 1, 24), n=6)
            bk_rod(m_asym, [(0.0, 0.0, 52.0), (24.0, 8.0, 52.0)], [4.0, 2.5], pack(9, 5, 48), n=5)
            Va, Fa, Ca, FLa, _ = m_asym.arrays()
            dw_bin = tdp / "donor_worn.bin"
            di_bin = tdp / "donor_inv.bin"
            out_inv_bin = tdp / "ours_inv.bin"
            # Known proper rotation (90 deg around X) * 1.25 + [10, -5, 12]
            R_true = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]], dtype=np.float64)
            Va_q = np.rint(Va).astype(np.int32)
            Vi_q = np.rint(Va_q.astype(np.float64) @ R_true.T * 1.25 + np.array([10.0, -5.0, 12.0])).astype(np.int32)
            dw_bin.write_bytes(osrs_codec.encode_model({
                "vertices": Va_q, "faces": Fa.astype(np.int32), "colors": Ca.astype(np.int64),
                "vertex_skins": [8] * len(Va_q), "priorities": [3] * len(Fa),
            }))
            di_bin.write_bytes(osrs_codec.encode_model({"vertices": Vi_q, "faces": Fa.astype(np.int32), "colors": Ca.astype(np.int64)}))
            inv_rep = layout_donor_inventory_model(dw_bin, 26384, out_inv_bin, donor_worn_bin=dw_bin, donor_inv_bin=di_bin)
            self.assertTrue(inv_rep["ok"], inv_rep)
            self.assertEqual(inv_rep["mode"], "principal_axes_similarity")
            self.assertLess(inv_rep["fit_error_u"], 1.0)
            self.assertAlmostEqual(inv_rep["scale"], 1.25, places=2)
            dec_inv = osrs_codec.decode_model(out_inv_bin.read_bytes())
            self.assertIsNone(dec_inv.get("vertex_skins"))
            self.assertTrue(all(p == 0 for p in (dec_inv.get("priorities") or [])))

            # make_neutral_steel_bin: ranks faces onto hue=40, sat=1, l=14..58 keeping V/F intact
            steel_bin = tdp / "neutral_steel.bin"
            ns_rep = make_neutral_steel_bin(helm_bin, steel_bin, hue=40, sat=1, l_min=14, l_max=58)
            self.assertTrue(ns_rep["ok"], ns_rep)
            dec_orig = osrs_codec.decode_model(helm_bin.read_bytes())
            dec_ns = osrs_codec.decode_model(steel_bin.read_bytes())
            self.assertEqual(len(dec_orig["vertices"]), len(dec_ns["vertices"]))
            self.assertEqual(len(dec_orig["faces"]), len(dec_ns["faces"]))
            for col_i in dec_ns["colors"]:
                hh, ss, ll = unpack(int(col_i))
                self.assertEqual(hh, 40)
                self.assertEqual(ss, 1)
                self.assertGreaterEqual(ll, 14)
                self.assertLessEqual(ll, 58)

            # ----------------------------------------------------------------
            # 2. trellis_route_b & boss_kit: taubin_fair_outside_focal, tidy_snap_safe,
            #    reduce_and_paint_osrs_crisp(seam_mode='material'), render_backface_cull_check,
            #    measure_boss_anatomy, audit_boss_per_view_families, polar_zip_socket
            # ----------------------------------------------------------------
            # Build a dense noisy sphere (500+ tris) to test Taubin fairing + material-only QEM + tidy_snap_safe
            lat, lon = 16, 20
            pts_s = []
            for i in range(lat + 1):
                phi = math.pi * i / lat
                for j in range(lon):
                    th = 2.0 * math.pi * j / lon
                    r_n = 100.0 + (6.0 if (i + j) % 2 == 0 else -6.0)
                    pts_s.append([r_n * math.sin(phi) * math.cos(th), r_n * math.sin(phi) * math.sin(th), r_n * math.cos(phi)])
            V_sph = np.array(pts_s, dtype=np.float64)
            F_sph_l = []
            for i in range(lat):
                for j in range(lon):
                    jn = (j + 1) % lon
                    a, b, c_i, d_i = i * lon + j, i * lon + jn, (i + 1) * lon + jn, (i + 1) * lon + j
                    if i > 0:
                        F_sph_l.append([a, b, c_i])
                    if i < lat - 1:
                        F_sph_l.append([a, c_i, d_i])
            F_sph = np.array(F_sph_l, dtype=np.int64)
            focal_m = V_sph[:, 2] > 70.0
            V_fair = taubin_fair_outside_focal(V_sph, F_sph, focal_mask=focal_m, iters=30)
            # Focal vertices untouched; non-focal vertices smoothed toward radius 100
            self.assertAlmostEqual(float(np.abs(V_fair[focal_m] - V_sph[focal_m]).max()), 0.0, places=9)
            r_before_std = float(np.linalg.norm(V_sph[~focal_m], axis=1).std())
            r_after_std = float(np.linalg.norm(V_fair[~focal_m], axis=1).std())
            self.assertLess(r_after_std, r_before_std)

            # tidy_snap_safe drops back-to-back flaps & snaps cleanly to integers
            V_t = np.array([
                [0.1, 0.2, 0.0], [10.4, 0.1, 0.0], [5.2, 9.8, 0.0],
                [20.2, 0.3, 0.0], [30.1, 0.4, 0.0], [25.4, 9.7, 0.0],
            ], dtype=np.float64)
            F_t = np.array([[0, 1, 2], [0, 2, 1], [3, 4, 5]], dtype=np.int64)  # [0,2,1] back-to-back flap with [0,1,2]
            L_t = np.array([1, 1, 2], dtype=np.int64)
            Vr_t, Fr_t, Lr_t, log_t = tidy_snap_safe(V_t, F_t, L_t, min_edge=0.5)
            self.assertEqual(log_t["flaps"], 2)
            self.assertEqual(len(Fr_t), 1)
            self.assertTrue(np.allclose(Vr_t, np.rint(Vr_t)))
            self.assertEqual(len(Fr_t), len(Lr_t))

            # reduce_and_paint_osrs_crisp default seam_mode='material'
            fc_z = V_sph[F_sph].mean(axis=1)[:, 2]
            C_sph = np.where((fc_z > 20.0)[:, None], np.array([0.65, 0.15, 0.12]), np.array([0.16, 0.17, 0.20]))
            V_red, F_red, C_red = reduce_and_paint_osrs_crisp(
                V_sph, F_sph, C_sph, target_tris=220, n_materials=2, tone_steps=4,
                seam_mode="material", taubin_iters=20, use_blender_ao=False,
            )
            self.assertGreater(len(F_red), 40)
            self.assertLessEqual(len(F_red), 260)
            self.assertEqual(len(C_red), len(F_red))
            self.assertLessEqual(len(set(int(x) for x in C_red.tolist())), 28)

            # render_backface_cull_check detects flipped triangles as magenta
            V_box = np.array([[-20, -20, 0], [20, -20, 0], [20, -20, 40], [-20, -20, 40]], dtype=np.float64)
            F_box = np.array([[0, 2, 1], [0, 3, 2]], dtype=np.int64)  # facing +y (away from front camera at -y!)
            cull_png = tdp / "cull.png"
            cull_rep = render_backface_cull_check(V_box, F_box, np.array([pack(0, 6, 30), pack(0, 6, 30)]), az_deg=0.0, el_deg=0.0, out_png=cull_png, size=200)
            self.assertTrue(cull_rep["ok"], cull_rep)
            self.assertEqual(cull_rep["backface_count"], 2)
            self.assertGreater(cull_rep["magenta_px"], 100)
            self.assertTrue(cull_png.is_file())

            # measure_boss_anatomy & audit_boss_per_view_families
            # Build a multi-family boss cube/prism with 2 non-pale families + pale trim visible from all 4 views
            m_boss = Mesh("boss_vfam")
            # Core body in crimson (hue 0) + dark iron (grey-dark) + pale bone (L=58) bands across all 4 faces
            for zi, (z0, z1, col) in enumerate((
                (0.0, 80.0, pack(40, 1, 16)),
                (80.0, 200.0, pack(0, 6, 26)),
                (200.0, 235.0, pack(9, 1, 58)),
                (235.0, 320.0, pack(0, 6, 32)),
            )):
                r0 = m_boss.vs([(-60, -60, z0), (60, -60, z0), (60, 60, z0), (-60, 60, z0)])
                r1 = m_boss.vs([(-56, -56, z1), (56, -56, z1), (56, 56, z1), (-56, 56, z1)])
                m_boss.loft([r0, r1], col, ("axis", (0, 0, 0), (0, 0, 1)), cap0=col if zi == 0 else None, cap1=pack(9, 1, 58) if zi == 3 else None)
            boss_bin = _write_mesh_bin(tdp / "boss_vfam.bin", m_boss, z_up=True)
            anat = measure_boss_anatomy(boss_bin, scale=128)
            self.assertIn("families", anat)
            self.assertIn("faces_per_colour_island_mean", anat)
            self.assertIn("colour_boundary_edge_share", anat)
            self.assertIn("edge_median_scaled", anat)
            vfam_ok = audit_boss_per_view_families(boss_bin, size=160)
            self.assertTrue(vfam_ok["ok"], vfam_ok)
            # Single-colour boss fails vfam!
            m_mono = Mesh("boss_mono")
            r0 = m_mono.vs([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)])
            r1 = m_mono.vs([(-60, -60, 200), (60, -60, 200), (60, 60, 200), (-60, 60, 200)])
            m_mono.loft([r0, r1], pack(30, 5, 22), ("axis", (0, 0, 0), (0, 0, 1)), cap0=pack(30, 5, 22), cap1=pack(30, 5, 22))
            mono_bin = _write_mesh_bin(tdp / "boss_mono.bin", m_mono, z_up=True)
            vfam_bad = audit_boss_per_view_families(mono_bin, size=160)
            self.assertFalse(vfam_bad["ok"])

            # polar_zip_socket: 4-vertex hole -> 6-vertex oblique ring => exact 10 manifold triangles
            hole4 = np.array([[0, -10, 0], [0, 10, 0], [0, 10, 20], [0, -10, 20]], dtype=np.float64)
            ring6 = np.array([
                [18.0, 8.0 * math.cos(2 * math.pi * k / 6), 10.0 + 8.0 * math.sin(2 * math.pi * k / 6)]
                for k in range(6)
            ], dtype=np.float64)
            z_res = polar_zip_socket(hole4, ring6, hole_normal=(1.0, 0.0, 0.0))
            self.assertTrue(z_res["ok"])
            self.assertEqual(z_res["triangle_count"], 10)
            self.assertEqual(z_res["vertices"].shape, (10, 3))

            # ----------------------------------------------------------------
            # 3. lair_kit: measure_boss_surround_luma, standing_object_inward_rotation,
            #    build_flagstone_cell, build_lair_sanctuary_ark
            # ----------------------------------------------------------------
            self.assertEqual(standing_object_inward_rotation("north"), 0)
            self.assertEqual(standing_object_inward_rotation("east"), 1)
            self.assertEqual(standing_object_inward_rotation("south"), 2)
            self.assertEqual(standing_object_inward_rotation("west"), 3)
            with self.assertRaises(ValueError):
                standing_object_inward_rotation("diagonal")

            # measure_boss_surround_luma: dark frame ~43.6 with bright boss (~85) over 41 surround -> delta ~44 PASS
            off_arr = np.full((120, 120, 3), 41, dtype=np.uint8)
            on_arr = off_arr.copy()
            on_arr[45:75, 45:75, :] = 85
            on_p, off_p = tdp / "lair_on.png", tdp / "lair_off.png"
            Image.fromarray(on_arr).save(on_p)
            Image.fromarray(off_arr).save(off_p)
            sur = measure_boss_surround_luma(on_p, off_p, ring_px=24)
            self.assertTrue(sur["ok"], sur)
            self.assertAlmostEqual(sur["boss_luma"], 85.0, delta=0.5)
            self.assertAlmostEqual(sur["surround_luma"], 41.0, delta=0.5)
            self.assertGreaterEqual(sur["contrast_delta"], 40.0)
            self.assertTrue(sur["checks"]["frame_in_real_41_45_band"])

            # build_flagstone_cell: 1 inset flag + 4 grout quads = 10 tris, 2 colours, zero overlap
            fc_m = build_flagstone_cell(0.0, 0.0, 128.0, 128.0, pack(40, 1, 24), pack(40, 1, 10), gap=5.0, z=1.0)
            _, F_fc, C_fc, _, _ = fc_m.arrays()
            self.assertEqual(len(F_fc), 10)
            self.assertEqual(len(set(int(x) for x in C_fc.tolist())), 2)

            # build_lair_sanctuary_ark: dramatic gilded focal landmark + flanking braziers
            ark_m = build_lair_sanctuary_ark(0.0, 0.0, 0.0, with_flanking_braziers=True)
            V_ark, F_ark, C_ark, _, _ = ark_m.arrays()
            self.assertGreater(len(F_ark), 180)
            self.assertGreater(float(V_ark[:, 1].max()), 380.0)

            # ----------------------------------------------------------------
            # 4. weapon_kit: render_debug_sides_check, audit_weapon_grip_bare_zone (P10),
            #    audit_weapon_size_creep (P13)
            # ----------------------------------------------------------------
            m_wpn = Mesh("staff_ok")
            bk_rod(m_wpn, [(0.0, 0.0, -110.0), (0.0, 0.0, 110.0)], [3.2, 3.2], pack(40, 1, 18), n=6)
            bk_torus(m_wpn, (0.0, 0.0, 130.0), R=24.0, r=5.0, col=pack(8, 5, 48), n=12, sect=4)
            Vw_ok, Fw_ok, _, _, _ = m_wpn.arrays()
            dbg_png = tdp / "debug_sides.png"
            dbg = render_debug_sides_check(Vw_ok, Fw_ok, out_png=dbg_png, size=240)
            self.assertTrue(dbg["ok"], dbg)
            self.assertGreater(dbg["plus_y_faces"], 0)
            self.assertGreater(dbg["minus_y_faces"], 0)
            self.assertTrue(dbg_png.is_file())

            grip_ok = audit_weapon_grip_bare_zone(m_wpn)
            self.assertTrue(grip_ok["ok"], grip_ok)
            # Add a protruding collar inside z=-12..45 -> MUST FAIL Pitfall P10!
            m_wpn_bad_grip = Mesh("staff_bad_grip")
            bk_rod(m_wpn_bad_grip, [(0.0, 0.0, -110.0), (0.0, 0.0, 110.0)], [3.2, 3.2], pack(40, 1, 18), n=6)
            bk_rod(m_wpn_bad_grip, [(0.0, 0.0, 10.0), (0.0, 0.0, 20.0)], [9.5, 9.5], pack(8, 5, 48), n=6)
            grip_bad = audit_weapon_grip_bare_zone(m_wpn_bad_grip)
            self.assertFalse(grip_bad["ok"], grip_bad)
            self.assertGreater(grip_bad["offending_vertex_count"], 0)

            creep_ok = audit_weapon_size_creep(m_wpn)
            self.assertTrue(creep_ok["ok"], creep_ok)
            m_wpn_huge = Mesh("staff_huge")
            bk_rod(m_wpn_huge, [(0.0, 0.0, -160.0), (0.0, 0.0, 220.0)], [4.0, 4.0], pack(40, 1, 18), n=6)
            bk_ball(m_wpn_huge, (0.0, 0.0, 220.0), r=70.0, col=pack(8, 5, 48), n=4)
            creep_bad = audit_weapon_size_creep(m_wpn_huge, donor_bin_or_V=m_wpn)
            self.assertFalse(creep_bad["ok"], creep_bad)

            # ----------------------------------------------------------------
            # 5. Domain contracts, workflow/linter v8 pre-build discipline, & bootstrap/playbooks
            # ----------------------------------------------------------------
            self.assertEqual(inspect_domain("armour_tweak")["hard_budgets"]["min_blockout_candidates"], 12)
            self.assertTrue(inspect_domain("armour_tweak")["hard_budgets"]["require_r01_bare_head_fit"])
            self.assertEqual(inspect_domain("boss_hd_static")["hard_budgets"]["min_blockout_candidates"], 12)
            self.assertTrue(inspect_domain("boss_hd_static")["hard_budgets"]["require_real_flat_confirmation"])
            self.assertTrue(inspect_domain("boss_hd_static")["hard_budgets"]["require_concept_reblock"])
            self.assertEqual(inspect_domain("weapon_hd")["hard_budgets"]["min_blockout_candidates"], 12)
            self.assertTrue(inspect_domain("room_lair_hd")["hard_budgets"]["require_floor_first_check"])

            # Armour strict workflow: missing separate 12-helm tournament fails enforce_strong_rounds=True; adding it passes!
            wf_arm_dir = tdp / "wf_arm_v8"
            create_workflow("armour_tweak", "Ossuary v8", workspace_dir=wf_arm_dir, theme_world="ossuary", creativity=8)
            _srv.dispatch_tool("forge_record_blockout_tournament", {
                "workflow": str(wf_arm_dir),
                "candidates": [f"s{i:02d}" for i in range(1, 13)],
                "blind_votes": [{"match": "m1", "j1": "A", "j2": "B"}],
                "winner": "s09",
                "timestamp": "2026-12-10T08:00:00Z",
            })
            for i in range(1, 11):
                _srv.dispatch_tool("forge_record_round", {
                    "workflow": str(wf_arm_dir),
                    "round_id": f"r{i:02d}",
                    "summary": f"Armour pass {i}",
                    "defects_targeted": [f"plate_{i}"],
                    "timestamp": f"2026-12-10T09:{i:02d}:00Z",
                })
            l_arm_nohelm = lint_workflow(load_workflow(wf_arm_dir), enforce_process_gates=True, enforce_strong_rounds=True)
            self.assertFalse(l_arm_nohelm["ok"], l_arm_nohelm)
            self.assertIn("process:missing-separate-helm-tournament", {e["rule"] for e in l_arm_nohelm["errors"]})

            _srv.dispatch_tool("forge_record_blockout_tournament", {
                "workflow": str(wf_arm_dir),
                "candidates": [f"s{i:02d}" for i in range(1, 13)],
                "winner": "s09",
                "helm_candidates": [f"h{i:02d}" for i in range(1, 13)],
                "helm_winner": "h03",
                "blind_votes": [{"match": "m1", "j1": "A", "j2": "B"}],
                "timestamp": "2026-12-10T08:00:00Z",
            })
            l_arm_ok = lint_workflow(load_workflow(wf_arm_dir), enforce_process_gates=True, enforce_strong_rounds=True)
            self.assertTrue(l_arm_ok["ok"], l_arm_ok)

            # Bootstrap & playbooks reflect v8.5.0-frozen verbatim Goal v6 parity
            boot80 = get_agent_bootstrap("armour_tweak")
            self.assertIn("v9.2.0-frozen", boot80["system"])
            self.assertTrue(any("forge_get_playbook" in r for r in boot80["non_negotiable_rules"]))
            info80 = get_fable_craft_info()
            self.assertIn("build_fitted_helm_shell", info80["modules"]["asset_forge.fable_craft.armour_kit"]["exports"])
            self.assertIn("taubin_fair_outside_focal", info80["modules"]["asset_forge.fable_craft.trellis_route_b"]["exports"])
            self.assertIn("measure_boss_anatomy", info80["modules"]["asset_forge.fable_craft.boss_kit"]["exports"])
            self.assertIn("measure_boss_surround_luma", info80["modules"]["asset_forge.fable_craft.lair_kit"]["exports"])
            self.assertIn("audit_weapon_grip_bare_zone", info80["modules"]["asset_forge.fable_craft.weapon_kit"]["exports"])
            self.assertIn("PosedClearanceSolver", read_guide("armour_tweak")["portable_playbook"])
            self.assertIn("taubin_fair_outside_focal", read_guide("boss_hd_static")["portable_playbook"])
            self.assertIn("standing_object_inward_rotation", read_guide("room_lair_hd")["portable_playbook"])
            self.assertIn("render_debug_sides_check", read_guide("weapon_hd")["portable_playbook"])

    def test_43_forge_v81_boss_hybrid_and_armour_polish(self):
        """Forge v8.5.0-frozen regression suite verifying boss-01 r25 hybrid plated limbs/sawtooth cleanup & Ossuary r17 armour polish."""
        import math

        import numpy as np

        from asset_forge import __version__, osrs_codec
        from asset_forge.doctor import get_agent_bootstrap
        from asset_forge.fable_craft import (
            CHEST,
            HEAD,
            Mesh,
            Piece,
            audit_armour_helm_taper_and_polish,
            audit_boss_sawtooth_and_cad_balance,
            build_faceted_chest_medallion,
            build_fitted_helm_shell,
            build_joint_knuckle,
            build_layered_pauldron_ribs,
            build_plated_articulated_limb,
            build_plated_limb_segment,
            build_swept_tapered_horns,
            get_fable_craft_info,
            pack,
            reduce_and_paint_osrs_crisp,
            relief,
            strip_trellis_limbs_and_crumbs,
            to_cache,
            unpack,
        )
        from asset_forge.fable_craft.trellis_route_b import _smooth_material_teeth
        from asset_forge.registry import inspect_domain, read_guide, verify_domain_lock

        self.assertEqual(__version__, "9.2.0-frozen")
        _srv = _load_forge_mcp_server()
        self.assertEqual(len(_srv.TOOLS), EXPECTED_MCP_TOOL_COUNT)
        lock = verify_domain_lock()
        self.assertTrue(lock["ok"], lock)
        self.assertEqual(lock["count"], 10)

        def _write_mesh_bin(path: Path, mesh: Mesh, *, z_up: bool = False) -> Path:
            V, F, C, FL, _ = mesh.arrays()
            V_c = np.stack([V[:, 0], -V[:, 2], V[:, 1]], axis=1) if z_up else to_cache(V)
            raw = osrs_codec.encode_model({
                "vertices": np.rint(V_c).astype(np.int32),
                "faces": F.astype(np.int32),
                "colors": C.astype(np.int64).tolist(),
                "render_types": FL.astype(np.int32).tolist(),
            })
            path.write_bytes(raw)
            return path

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)

            # ----------------------------------------------------------------
            # 1. boss_kit: build_plated_limb_segment, build_joint_knuckle,
            #    build_plated_articulated_limb (exact limbs.py parity)
            # ----------------------------------------------------------------
            shell_ramp = [(0, 6, 12), (0, 6, 20), (0, 6, 28), (0, 6, 36), (0, 6, 44)]
            belly_ramp = [(8, 2, 34), (8, 2, 46), (8, 2, 58), (8, 2, 70)]

            m_seg = Mesh("seg")
            seg_res = build_plated_limb_segment(
                m_seg, (150.0, -150.0, 156.0), (318.0, -128.0, 268.0), 50.0, 42.0, shell_ramp, plates=3, tipped=False, n_sides=6
            )
            self.assertTrue(seg_res["ok"], seg_res)
            self.assertGreater(seg_res["tris"], 60)
            V_seg, F_seg, C_seg, _, _ = m_seg.arrays()
            # Closed solid: zero open edges on integer-welded coords
            Vq_s = np.rint(V_seg).astype(np.int64)
            _, inv_s = np.unique(Vq_s, axis=0, return_inverse=True)
            Fw_s = inv_s.reshape(-1)[F_seg]
            e_s = np.sort(np.concatenate([Fw_s[:, [0, 1]], Fw_s[:, [1, 2]], Fw_s[:, [2, 0]]], axis=0), axis=1)
            _, cnt_s = np.unique(e_s, axis=0, return_counts=True)
            self.assertEqual(int((cnt_s == 1).sum()), 0)
            # Distinct top/side/underside/step tones painted
            self.assertGreaterEqual(len(set(int(c) for c in C_seg.tolist())), 3)

            m_kn = Mesh("knuckle")
            kn_res = build_joint_knuckle(m_kn, (318.0, -128.0, 268.0), 34.0, (0, 6, 12))
            self.assertTrue(kn_res["ok"], kn_res)
            self.assertEqual(kn_res["tris"], 36)

            m_leg = Mesh("leg_fl")
            leg_res = build_plated_articulated_limb(
                m_leg,
                [(-150, -170, 156), (-322, -206, 268), (-396, -238, 124), (-414, -248, 0)],
                [50.0, 42.0, 32.0, 12.0],
                shell_ramp,
                tip_ramp=belly_ramp,
            )
            self.assertTrue(leg_res["ok"], leg_res)
            self.assertEqual(leg_res["segment_count"], 3)
            self.assertEqual(leg_res["knuckle_count"], 2)
            self.assertTrue(leg_res["tipped"])
            self.assertGreater(leg_res["total_tris"], 200)

            # Non-tipped articulated arm adds wrist knuckle too
            m_arm = Mesh("crusher_arm")
            arm_res = build_plated_articulated_limb(
                m_arm,
                [(150, -95, 160), (220, -120, 210), (275, -180, 225)],
                [52.0, 46.0, 40.0],
                shell_ramp,
                tipped=False,
            )
            self.assertTrue(arm_res["ok"], arm_res)
            self.assertEqual(arm_res["segment_count"], 2)
            self.assertEqual(arm_res["knuckle_count"], 2)
            self.assertFalse(arm_res["tipped"])

            # ----------------------------------------------------------------
            # 2. trellis_route_b: strip_trellis_limbs_and_crumbs & _smooth_material_teeth
            # ----------------------------------------------------------------
            def _make_grid_patch(x0: float, y0: float, z0: float, nx: int, ny: int, dx: float = 10.0) -> tuple[np.ndarray, np.ndarray]:
                vs = []
                for iy in range(ny + 1):
                    for ix in range(nx + 1):
                        vs.append([x0 + ix * dx, y0 + iy * dx, z0])
                fs = []
                for iy in range(ny):
                    for ix in range(nx):
                        a = iy * (nx + 1) + ix
                        b = a + 1
                        c = a + (nx + 1)
                        d = c + 1
                        fs.append([a, b, d])
                        fs.append([a, d, c])
                return np.array(vs, dtype=np.float64), np.array(fs, dtype=np.int64)

            # Core (128 faces inside keep_box), detached raw AI limb (80 faces outside keep_box), tiny crumb (8 faces inside)
            V_core, F_core = _make_grid_patch(-40.0, -40.0, 100.0, 8, 8, dx=10.0)
            V_limb, F_limb = _make_grid_patch(180.0, -40.0, 80.0, 8, 5, dx=10.0)
            V_crumb, F_crumb = _make_grid_patch(-5.0, -5.0, 120.0, 2, 2, dx=5.0)
            V_all = np.vstack([V_core, V_limb, V_crumb])
            F_all = np.vstack([F_core, F_limb + len(V_core), F_crumb + len(V_core) + len(V_limb)])
            C_all = np.tile(np.array([[0.55, 0.22, 0.18]], dtype=np.float64), (len(F_all), 1))
            V_st, F_st, C_st, st_rep = strip_trellis_limbs_and_crumbs(
                V_all, F_all, C_all, keep_box=((-60.0, -60.0, 50.0), (60.0, 60.0, 200.0)), min_component_faces=60
            )
            self.assertTrue(st_rep["ok"], st_rep)
            self.assertEqual(len(F_st), len(F_core))
            self.assertEqual(len(C_st), len(F_core))
            self.assertEqual(st_rep["dropped_components"], 2)
            self.assertEqual(st_rep["kept_components"], 1)

            # _smooth_material_teeth: zero sawtooth regression on seam with injected single-tri teeth!
            V_g, F_g = _make_grid_patch(0.0, 0.0, 0.0, 10, 10, dx=10.0)
            fc_g = V_g[F_g].mean(axis=1)
            mat_clean = (fc_g[:, 0] > 50.0).astype(np.int64)
            # Inject 6 isolated single-triangle sawtooth protrusions along and inside the regions
            mat_saw = mat_clean.copy()
            for idx_flip in (25, 45, 65, 85, 110, 130):
                mat_saw[idx_flip] = 1 - mat_saw[idx_flip]
            mat_fixed = _smooth_material_teeth(F_g, mat_saw, max_passes=3)
            # Every isolated single-tri tooth must be flipped back cleanly!
            self.assertTrue(np.array_equal(mat_fixed, mat_clean))

            # Verify reduce_and_paint_osrs_crisp with seam_mode='material' runs fair_boundaries(12) + _smooth_material_teeth
            lat, lon = 14, 18
            pts_s = []
            for i in range(lat + 1):
                phi = math.pi * i / lat
                for j in range(lon):
                    th = 2.0 * math.pi * j / lon
                    pts_s.append([100.0 * math.sin(phi) * math.cos(th), 100.0 * math.sin(phi) * math.sin(th), 100.0 * math.cos(phi)])
            V_sph = np.array(pts_s, dtype=np.float64)
            F_sph_l = []
            for i in range(lat):
                for j in range(lon):
                    jn = (j + 1) % lon
                    a, b, c_i, d_i = i * lon + j, i * lon + jn, (i + 1) * lon + jn, (i + 1) * lon + j
                    if i > 0:
                        F_sph_l.append([a, b, c_i])
                    if i < lat - 1:
                        F_sph_l.append([a, c_i, d_i])
            F_sph = np.array(F_sph_l, dtype=np.int64)
            C_sph = np.where((V_sph[F_sph].mean(axis=1)[:, 2] > 15.0)[:, None], np.array([0.68, 0.14, 0.12]), np.array([0.15, 0.16, 0.20]))
            V_red, F_red, C_red = reduce_and_paint_osrs_crisp(
                V_sph, F_sph, C_sph, target_tris=200, n_materials=2, tone_steps=4, seam_mode="material", taubin_iters=15, use_blender_ao=False
            )
            self.assertGreater(len(F_red), 40)
            self.assertEqual(len(C_red), len(F_red))

            # ----------------------------------------------------------------
            # 3. audit_boss_sawtooth_and_cad_balance (PASS + 3 failure modes)
            # ----------------------------------------------------------------
            # Good hybrid boss: crisp planar torso + proud forward head + 4 plated limbs
            m_good = Mesh("torso")
            r0 = m_good.vs([(-110, -80, 90), (110, -80, 90), (110, 120, 90), (-110, 120, 90)])
            r1 = m_good.vs([(-100, -70, 260), (100, -70, 260), (100, 110, 260), (-100, 110, 260)])
            m_good.loft([r0, r1], pack(40, 1, 20), ("axis", (0, 20, 175), (0, 0, 1)), cap0=pack(40, 1, 14), cap1=pack(40, 1, 28))
            # Head projecting cleanly forward (-y = -180!) at z = 140..220
            m_good.part = "head"
            rh0 = m_good.vs([(-55, -80, 140), (55, -80, 140), (55, -80, 220), (-55, -80, 220)])
            rh1 = m_good.vs([(-35, -185, 148), (35, -185, 148), (35, -185, 206), (-35, -185, 206)])
            m_good.loft([rh0, rh1], pack(0, 6, 30), ("axis", (0, -130, 175), (0, -1, 0)), cap0=pack(0, 6, 20), cap1=pack(0, 6, 36))
            for sx in (-1.0, 1.0):
                build_plated_articulated_limb(
                    m_good,
                    [(sx * 110, -40, 130), (sx * 210, -80, 200), (sx * 250, -100, 90), (sx * 265, -110, 0)],
                    [36.0, 30.0, 22.0, 9.0],
                    shell_ramp,
                    tip_ramp=belly_ramp,
                )
            good_boss_bin = _write_mesh_bin(tdp / "boss_good.bin", m_good, z_up=True)
            aud_ok = audit_boss_sawtooth_and_cad_balance(good_boss_bin, cad_face_share=0.45)
            self.assertTrue(aud_ok["ok"], aud_ok)
            self.assertTrue(aud_ok["cad_in_ideal_35_55_band"])
            self.assertLessEqual(aud_ok["sawtooth_face_share"], 0.14)
            self.assertTrue(aud_ok["checks"]["head_proud_forward"])

            # Fail 1: CAD face share too low (single tiny flat coin = 0.05)
            aud_low_cad = audit_boss_sawtooth_and_cad_balance(good_boss_bin, cad_face_share=0.05)
            self.assertFalse(aud_low_cad["ok"])
            self.assertFalse(aud_low_cad["checks"]["cad_face_share_balanced"])

            # Fail 2: Checkerboard sawtooth colour soup (> 14%)
            C_soup = np.array([pack(0, 6, 30) if (i % 2 == 0) else pack(32, 6, 30) for i in range(len(F_g))], dtype=np.int64)
            aud_soup = audit_boss_sawtooth_and_cad_balance({"V": V_g, "F": F_g, "C": C_soup})
            self.assertFalse(aud_soup["ok"])
            self.assertFalse(aud_soup["checks"]["sawtooth_seam_clean"])
            self.assertGreater(aud_soup["sawtooth_face_share"], 0.14)

            # Fail 3: Head buried deep behind overhanging front wings/shell
            m_buried = Mesh("hunched_shell")
            # Outer wings/claws extend to y=-260 while central head/body stays back at y=-40..+160
            rw0 = m_buried.vs([(-180, -260, 40), (-110, -260, 40), (-110, 120, 40), (-180, 120, 40)])
            rw1 = m_buried.vs([(-180, -260, 240), (-110, -260, 240), (-110, 120, 240), (-180, 120, 240)])
            m_buried.loft([rw0, rw1], pack(40, 1, 20), ("axis", (-145, -70, 140), (0, 0, 1)), cap0=pack(40, 1, 14), cap1=pack(40, 1, 26))
            rc0 = m_buried.vs([(-50, 20, 80), (50, 20, 80), (50, 160, 80), (-50, 160, 80)])
            rc1 = m_buried.vs([(-50, 20, 220), (50, 20, 220), (50, 160, 220), (-50, 160, 220)])
            m_buried.loft([rc0, rc1], pack(40, 1, 20), ("axis", (0, 90, 150), (0, 0, 1)), cap0=pack(40, 1, 14), cap1=pack(40, 1, 26))
            buried_bin = _write_mesh_bin(tdp / "boss_buried.bin", m_buried, z_up=True)
            aud_buried = audit_boss_sawtooth_and_cad_balance(buried_bin)
            self.assertFalse(aud_buried["checks"]["head_proud_forward"], aud_buried)

            # ----------------------------------------------------------------
            # 4. armour_kit: build_swept_tapered_horns, build_layered_pauldron_ribs,
            #    build_faceted_chest_medallion, audit_armour_helm_taper_and_polish
            # ----------------------------------------------------------------
            m_helm_ok = build_fitted_helm_shell(setback_front_d=2.8)
            h_res = build_swept_tapered_horns(m_helm_ok, mirror=True)
            self.assertTrue(h_res["ok"], h_res)
            self.assertLess(h_res["tip_radius"], 0.2)
            self.assertEqual(h_res["tip"], [12.4, 23.0, 208.6])
            self.assertGreater(h_res["tris"], 40)
            helm_ok_bin = _write_mesh_bin(tdp / "helm_ossuary_ok.bin", m_helm_ok, z_up=False)

            m_body_ok = Mesh("body_ossuary_ok")
            # Smooth base chest plate + layered pauldron ribs + faceted chest medallion
            relief(m_body_ok, [([(-14.0, 132.0), (14.0, 132.0), (14.0, 162.0), (-14.0, 162.0)], pack(40, 1, 22))], 3.0, pos=-10.0)
            rib_res = build_layered_pauldron_ribs(m_body_ok, mirror=True)
            self.assertTrue(rib_res["ok"], rib_res)
            self.assertEqual(rib_res["rib_count"], 3)
            self.assertGreater(rib_res["tris"], 100)
            med_res = build_faceted_chest_medallion(m_body_ok, center_h=148.1, outer_r=3.6, inner_r=2.3, pos=-13.2)
            self.assertTrue(med_res["ok"], med_res)
            self.assertEqual(med_res["facet_zones"], 9)
            self.assertGreater(med_res["tris"], 30)
            body_ok_bin = _write_mesh_bin(tdp / "body_ossuary_ok.bin", m_body_ok, z_up=False)

            pol_ok = audit_armour_helm_taper_and_polish(helm_ok_bin, body_ok_bin)
            self.assertTrue(pol_ok["ok"], pol_ok)
            self.assertEqual(pol_ok["helm_metrics"]["blunt_crown_cap_count"], 0)
            self.assertLessEqual(pol_ok["body_metrics"]["tiny_stud_component_count"], 7)

            # Negative 1: Blunt truncated upper crown paddle prongs (h=196..208 with 5x4 = 20 u^2 flat horizontal cap!)
            m_helm_blunt = build_fitted_helm_shell(setback_front_d=2.8)
            for sgn in (-1.0, 1.0):
                p0 = m_helm_blunt.vs([
                    (sgn * 7.0, -10.0, 196.0), (sgn * 12.0, -10.0, 196.0),
                    (sgn * 12.0, -6.0, 196.0), (sgn * 7.0, -6.0, 196.0),
                ])
                p1 = m_helm_blunt.vs([
                    (sgn * 7.0, -10.0, 208.0), (sgn * 12.0, -10.0, 208.0),
                    (sgn * 12.0, -6.0, 208.0), (sgn * 7.0, -6.0, 208.0),
                ])
                m_helm_blunt.loft([p0, p1], pack(9, 1, 72), ("axis", (sgn * 9.5, -8.0, 202.0), (0, 0, 1)), cap0=pack(9, 1, 50), cap1=pack(9, 1, 82))
            helm_blunt_bin = _write_mesh_bin(tdp / "helm_blunt.bin", m_helm_blunt, z_up=False)
            pol_blunt = audit_armour_helm_taper_and_polish(helm_blunt_bin, body_ok_bin)
            self.assertFalse(pol_blunt["ok"], pol_blunt)
            self.assertFalse(pol_blunt["checks"]["no_blunt_truncated_crown_prongs"])
            self.assertGreaterEqual(pol_blunt["helm_metrics"]["blunt_crown_cap_count"], 2)

            # Negative 2: Scattered primitive tiny cone studs (>= 8 sub-12-face spikes on shoulders & wrist cuffs!)
            m_body_studs = Mesh("body_studs")
            relief(m_body_studs, [([(-14.0, 132.0), (14.0, 132.0), (14.0, 162.0), (-14.0, 162.0)], pack(40, 1, 22))], 3.0, pos=-10.0)
            for idx_s in range(10):
                sx = 22.0 + (idx_s % 5) * 6.0
                sy = -6.0 + (idx_s // 5) * 12.0
                sz = 152.0
                b0 = m_body_studs.v((sx - 1.5, sy - 1.5, sz))
                b1 = m_body_studs.v((sx + 1.5, sy - 1.5, sz))
                b2 = m_body_studs.v((sx, sy + 1.5, sz))
                tp = m_body_studs.v((sx, sy, sz + 5.0))
                want_s = ("from", (sx, sy, sz + 1.0))
                m_body_studs.tri(b0, b1, tp, pack(9, 1, 72), want_s)
                m_body_studs.tri(b1, b2, tp, pack(9, 1, 72), want_s)
                m_body_studs.tri(b2, b0, tp, pack(9, 1, 72), want_s)
                m_body_studs.tri(b0, b2, b1, pack(9, 1, 50), (0, 0, -1))
            body_studs_bin = _write_mesh_bin(tdp / "body_studs.bin", m_body_studs, z_up=False)
            pol_studs = audit_armour_helm_taper_and_polish(helm_ok_bin, body_studs_bin)
            self.assertFalse(pol_studs["ok"], pol_studs)
            self.assertFalse(pol_studs["checks"]["no_scattered_primitive_cone_studs"])
            self.assertGreaterEqual(pol_studs["body_metrics"]["tiny_stud_component_count"], 8)

            # ----------------------------------------------------------------
            # 5. Contracts, playbooks, bootstrap, and fable_craft inventory
            # ----------------------------------------------------------------
            self.assertEqual(inspect_domain("boss_hd_static")["hard_budgets"]["max_sawtooth_seam_share"], 0.14)
            self.assertEqual(inspect_domain("boss_hd_static")["hard_budgets"]["route_b_cad_face_share_range"], [0.35, 0.55])
            self.assertEqual(inspect_domain("armour_tweak")["hard_budgets"]["max_body_tiny_cone_stud_components"], 7)
            boot81 = get_agent_bootstrap("boss_hd_static")
            self.assertIn("v9.2.0-frozen", boot81["system"])
            info81 = get_fable_craft_info()
            self.assertIn("build_plated_articulated_limb", info81["modules"]["asset_forge.fable_craft.boss_kit"]["exports"])
            self.assertIn("audit_boss_sawtooth_and_cad_balance", info81["modules"]["asset_forge.fable_craft.boss_kit"]["exports"])
            self.assertIn("strip_trellis_limbs_and_crumbs", info81["modules"]["asset_forge.fable_craft.trellis_route_b"]["exports"])
            self.assertIn("build_swept_tapered_horns", info81["modules"]["asset_forge.fable_craft.armour_kit"]["exports"])
            self.assertIn("build_layered_pauldron_ribs", info81["modules"]["asset_forge.fable_craft.armour_kit"]["exports"])
            self.assertIn("build_faceted_chest_medallion", info81["modules"]["asset_forge.fable_craft.armour_kit"]["exports"])
            self.assertIn("audit_armour_helm_taper_and_polish", info81["modules"]["asset_forge.fable_craft.armour_kit"]["exports"])
            self.assertIn("build_plated_articulated_limb", read_guide("boss_hd_static")["portable_playbook"])
            self.assertIn("strip_trellis_limbs_and_crumbs", read_guide("boss_hd_static")["portable_playbook"])
            self.assertIn("audit_boss_sawtooth_and_cad_balance", read_guide("boss_hd_static")["portable_playbook"])
            self.assertIn("build_swept_tapered_horns", read_guide("armour_tweak")["portable_playbook"])
            self.assertIn("build_layered_pauldron_ribs", read_guide("armour_tweak")["portable_playbook"])
            self.assertIn("build_faceted_chest_medallion", read_guide("armour_tweak")["portable_playbook"])
            self.assertIn("audit_armour_helm_taper_and_polish", read_guide("armour_tweak")["portable_playbook"])

    def test_44_forge_v82_boss_final_knockout(self):
        """Forge v8.5.0-frozen regression suite verifying final boss_hd_static Goal v6 Strong (boss-01 r25) knockout tools & audit."""
        import math

        import numpy as np

        from asset_forge import __version__, osrs_codec
        from asset_forge.doctor import get_agent_bootstrap
        from asset_forge.fable_craft import (
            BOSS01_CHUNKY_LIMB_RADII,
            Mesh,
            audit_boss_v82_craft_readiness,
            build_boss_cad_asymmetric_claw_or_weapon,
            build_boss_cad_dorsal_structure,
            build_plated_articulated_limb,
            get_fable_craft_info,
            pack,
        )
        from asset_forge.registry import inspect_domain, read_guide, verify_domain_lock

        self.assertEqual(__version__, "9.2.0-frozen")
        self.assertEqual(BOSS01_CHUNKY_LIMB_RADII, (50.0, 42.0, 32.0, 14.0))
        _srv = _load_forge_mcp_server()
        self.assertEqual(len(_srv.TOOLS), EXPECTED_MCP_TOOL_COUNT)
        lock = verify_domain_lock()
        self.assertTrue(lock["ok"], lock)
        self.assertEqual(lock["count"], 10)
        self.assertNotIn(b"\r\n", (FORGE_ROOT / "domains" / "LOCK.sha256").read_bytes())

        def _count_open_edges(mesh: Mesh) -> int:
            V, F, _, _, _ = mesh.arrays()
            Vq = np.rint(V).astype(np.int64)
            _, inv = np.unique(Vq, axis=0, return_inverse=True)
            Fw = inv.reshape(-1)[F]
            e = np.sort(np.concatenate([Fw[:, [0, 1]], Fw[:, [1, 2]], Fw[:, [2, 0]]], axis=0), axis=1)
            _, cnt = np.unique(e, axis=0, return_counts=True)
            return int((cnt == 1).sum())

        def _write_boss_bin(path: Path, mesh: Mesh) -> Path:
            V, F, C, FL, _ = mesh.arrays()
            V_c = np.stack([V[:, 0], -V[:, 2], V[:, 1]], axis=1)
            raw = osrs_codec.encode_model({
                "vertices": np.rint(V_c).astype(np.int32),
                "faces": F.astype(np.int32),
                "colors": C.astype(np.int64).tolist(),
                "render_types": FL.astype(np.int32).tolist(),
            })
            path.write_bytes(raw)
            return path

        shell_ramp = [(0, 5, 14), (0, 6, 22), (0, 6, 30), (0, 6, 38), (0, 6, 46)]
        wood_ramp = [(7, 3, 14), (7, 3, 20), (7, 3, 28), (7, 3, 36), (7, 3, 44)]
        trim_ramp = [(8, 5, 22), (8, 5, 34), (8, 5, 44), (8, 5, 54)]
        pale_ramp = [(8, 2, 34), (8, 2, 46), (8, 2, 56), (8, 2, 66)]
        iron_ramp = [(40, 1, 10), (40, 1, 16), (40, 1, 24), (40, 1, 32)]

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)

            # ----------------------------------------------------------------
            # 1. Upgraded build_plated_articulated_limb: chunky boss-01 defaults
            #    + skinny girth warning/clamping
            # ----------------------------------------------------------------
            m_def = Mesh("def_leg")
            def_res = build_plated_articulated_limb(
                m_def,
                [(-150, -170, 156), (-322, -206, 268), (-396, -238, 124), (-414, -248, 0)],
                radii=None,
                ramp=shell_ramp,
                tip_ramp=pale_ramp,
            )
            self.assertTrue(def_res["ok"], def_res)
            self.assertFalse(def_res["was_girth_clamped"])
            self.assertGreaterEqual(def_res["min_final_girth_ratio"], 0.14)
            self.assertEqual(def_res["segments"][0]["r0_used"], 50.0)
            self.assertEqual(def_res["segments"][0]["r1_used"], 42.0)
            self.assertEqual(_count_open_edges(m_def), 0)

            # Skinny toothpick call: warn + clamp up when clamp_girth=True, warn without mutating when clamp_girth=False
            skinny_joints = [(-120, -100, 420), (-260, -120, 220), (-340, -140, 0)]
            m_clamp = Mesh("clamped_leg")
            cl_res = build_plated_articulated_limb(
                m_clamp, skinny_joints, [12.0, 10.0, 8.0], shell_ramp, tipped=True, min_girth_ratio=0.14, clamp_girth=True
            )
            self.assertTrue(cl_res["was_girth_clamped"])
            self.assertGreaterEqual(len(cl_res["girth_warnings"]), 1)
            self.assertGreaterEqual(cl_res["min_final_girth_ratio"], 0.139)
            self.assertEqual(_count_open_edges(m_clamp), 0)

            m_noclamp = Mesh("unclamped_leg")
            nocl_res = build_plated_articulated_limb(
                m_noclamp, skinny_joints, [12.0, 10.0, 8.0], shell_ramp, tipped=True, min_girth_ratio=0.14, clamp_girth=False
            )
            self.assertFalse(nocl_res["was_girth_clamped"])
            self.assertGreaterEqual(len(nocl_res["girth_warnings"]), 1)
            self.assertLess(nocl_res["min_final_girth_ratio"], 0.08)

            # ----------------------------------------------------------------
            # 2. build_boss_cad_dorsal_structure (solid multi-tier + lantern)
            # ----------------------------------------------------------------
            m_dor = Mesh("dorsal_test")
            dor_res = build_boss_cad_dorsal_structure(
                m_dor,
                center=(0.0, 60.0, 360.0),
                width=260.0,
                depth=260.0,
                height=220.0,
                wood_or_stone_ramp=wood_ramp,
                trim_ramp=trim_ramp,
                glow_col=pack(6, 7, 66),
                include_lantern=True,
            )
            self.assertTrue(dor_res["ok"], dor_res)
            self.assertGreater(dor_res["tris"], 300)
            self.assertGreater(dor_res["lantern_tris"], 60)
            self.assertEqual(_count_open_edges(m_dor), 0)

            m_dor_nol = Mesh("dorsal_nolantern")
            dor_nol_res = build_boss_cad_dorsal_structure(m_dor_nol, include_lantern=False)
            self.assertTrue(dor_nol_res["ok"])
            self.assertEqual(dor_nol_res["lantern_tris"], 0)
            self.assertLess(dor_nol_res["tris"], dor_res["tris"])
            self.assertEqual(_count_open_edges(m_dor_nol), 0)

            # ----------------------------------------------------------------
            # 3. build_boss_cad_asymmetric_claw_or_weapon (claw, anchor, cleaver)
            # ----------------------------------------------------------------
            for kind in ("claw", "anchor", "cleaver"):
                mk = Mesh(f"wpn_{kind}")
                wk_res = build_boss_cad_asymmetric_claw_or_weapon(
                    mk,
                    wrist_pos=(260.0, -180.0, 210.0),
                    forward_dir=(0.45, -0.85, -0.15),
                    up_dir=(0.0, 0.0, 1.0),
                    scale=0.95,
                    body_ramp=shell_ramp if kind == "claw" else iron_ramp,
                    pale_ramp=pale_ramp,
                    kind=kind,
                )
                self.assertTrue(wk_res["ok"], (kind, wk_res))
                self.assertGreater(wk_res["tris"], 80, kind)
                self.assertEqual(_count_open_edges(mk), 0, f"Open edges in kind={kind}")

            # ----------------------------------------------------------------
            # 4. audit_boss_v82_craft_readiness — Positive + 6 Negative Cases
            # ----------------------------------------------------------------
            def _build_good_v82_boss() -> Mesh:
                mb = Mesh("torso")
                # Solid torso block (calm 1-family dark carapace)
                r0 = mb.vs([(-150, -130, 110), (150, -130, 110), (150, 140, 110), (-150, 140, 110)])
                r1 = mb.vs([(-145, -125, 270), (145, -125, 270), (145, 135, 270), (-145, 135, 270)])
                mb.loft([r0, r1], pack(0, 5, 26), ("axis", (0, 5, 190), (0, 0, 1)), cap0=pack(0, 5, 16), cap1=pack(0, 5, 34))
                # Proud forward head (-y)
                mb.part = "head"
                rh0 = mb.vs([(-72, -130, 150), (72, -130, 150), (72, -130, 245), (-72, -130, 245)])
                rh1 = mb.vs([(-48, -255, 160), (48, -255, 160), (48, -255, 232), (-48, -255, 232)])
                mb.loft([rh0, rh1], pack(0, 6, 30), ("axis", (0, -190, 195), (0, -1, 0)), cap0=pack(0, 6, 20), cap1=pack(0, 6, 36))
                # Solid CAD dorsal cabin + hanging lantern
                build_boss_cad_dorsal_structure(
                    mb,
                    center=(0.0, 55.0, 360.0),
                    width=250.0,
                    depth=240.0,
                    height=210.0,
                    wood_or_stone_ramp=wood_ramp,
                    trim_ramp=trim_ramp,
                    glow_col=pack(6, 7, 66),
                    include_lantern=True,
                )
                # 4 chunky boss-01 plated walking legs (cohesive dark ramp, modest pale tip <= 12%)
                leg_specs = [
                    [(-150, -110, 156), (-310, -160, 250), (-385, -190, 120), (-405, -200, 0)],
                    [(150, -110, 156), (310, -160, 250), (385, -190, 120), (405, -200, 0)],
                    [(-156, 30, 150), (-326, 75, 244), (-400, 120, 114), (-418, 138, 0)],
                    [(156, 30, 150), (326, 75, 244), (400, 120, 114), (418, 138, 0)],
                ]
                for idx_l, lpts in enumerate(leg_specs):
                    build_plated_articulated_limb(
                        mb, lpts, radii=None, ramp=shell_ramp, tip_ramp=[(8, 2, 34), (8, 2, 44), (8, 2, 54)], part_prefix=f"leg{idx_l}"
                    )
                # Asymmetric crusher claw (+x) + ship anchor (-x)
                build_boss_cad_asymmetric_claw_or_weapon(
                    mb, (215, -160, 205), (0.55, -0.82, -0.10), scale=0.82, body_ramp=shell_ramp, pale_ramp=[(8, 2, 36), (8, 2, 46), (8, 2, 56)], kind="claw"
                )
                build_boss_cad_asymmetric_claw_or_weapon(
                    mb, (-215, -155, 200), (-0.45, -0.88, -0.12), scale=0.80, body_ramp=iron_ramp, pale_ramp=trim_ramp, kind="anchor"
                )
                return mb

            m_v82_ok = _build_good_v82_boss()
            self.assertEqual(_count_open_edges(m_v82_ok), 0)
            ok_bin = _write_boss_bin(tdp / "boss_v82_ok.bin", m_v82_ok)
            res_ok = audit_boss_v82_craft_readiness(ok_bin, target_max_tris=3860)
            self.assertTrue(res_ok["ok"], res_ok)
            self.assertTrue(res_ok["tris_ideal"], res_ok)
            self.assertTrue(all(res_ok["checks"].values()), res_ok)
            self.assertLessEqual(res_ok["pale_area_share"], 0.12)
            self.assertLessEqual(res_ok["sawtooth_ratio"], 0.10)

            # Negative 1: Hollow rear circular donut cavity in the abdomen
            m_donut = Mesh("donut_boss")
            # Front head/torso block
            f0 = m_donut.vs([(-90, -200, 120), (90, -200, 120), (90, -40, 120), (-90, -40, 120)])
            f1 = m_donut.vs([(-90, -200, 280), (90, -200, 280), (90, -40, 280), (-90, -40, 280)])
            m_donut.loft([f0, f1], pack(0, 5, 26), ("axis", (0, -120, 200), (0, 0, 1)), cap0=pack(0, 5, 16), cap1=pack(0, 5, 34))
            # Large hollow donut ring along the Y axis in the rear abdomen (y=20..260, z_center=260, R_outer=150, R_inner=105)
            n_seg = 16
            zc_d = 260.0
            ro_d, ri_d = 150.0, 105.0
            y0_d, y1_d = 20.0, 260.0
            r_fo = m_donut.vs([(ro_d * math.cos(2 * math.pi * k / n_seg), y0_d, zc_d + ro_d * math.sin(2 * math.pi * k / n_seg)) for k in range(n_seg)])
            r_fi = m_donut.vs([(ri_d * math.cos(2 * math.pi * k / n_seg), y0_d, zc_d + ri_d * math.sin(2 * math.pi * k / n_seg)) for k in range(n_seg)])
            r_bo = m_donut.vs([(ro_d * math.cos(2 * math.pi * k / n_seg), y1_d, zc_d + ro_d * math.sin(2 * math.pi * k / n_seg)) for k in range(n_seg)])
            r_bi = m_donut.vs([(ri_d * math.cos(2 * math.pi * k / n_seg), y1_d, zc_d + ri_d * math.sin(2 * math.pi * k / n_seg)) for k in range(n_seg)])
            for k in range(n_seg):
                kn = (k + 1) % n_seg
                m_donut.quad(r_fo[k], r_fo[kn], r_bo[kn], r_bo[k], pack(7, 3, 28), ("axis", (0, 140, zc_d), (0, 1, 0)))
                # Inner tunnel wall faces INWARD toward (0, y, zc_d) -> hollow donut cavity!
                m_donut.quad(r_fi[k], r_fi[kn], r_bi[kn], r_bi[k], pack(7, 3, 14), lambda c: np.array([-c[0], 0.0, zc_d - c[2]]))
                m_donut.quad(r_fo[k], r_fo[kn], r_fi[kn], r_fi[k], pack(7, 3, 24), (0, -1, 0))
                m_donut.quad(r_bo[k], r_bo[kn], r_bi[kn], r_bi[k], pack(7, 3, 24), (0, 1, 0))
            donut_bin = _write_boss_bin(tdp / "boss_donut.bin", m_donut)
            res_donut = audit_boss_v82_craft_readiness(donut_bin)
            self.assertFalse(res_donut["ok"], res_donut)
            self.assertFalse(res_donut["checks"]["no_hollow_rear_cavity"], res_donut)
            self.assertGreaterEqual(res_donut["rear_cavity_inward_quadrants"], 3)

            # Negative 2: Pale L >= 62 face area bloat (> 12%)
            V_ok, F_ok, C_ok, _, _ = m_v82_ok.arrays()
            C_pale = C_ok.copy()
            C_pale[: len(C_pale) // 2] = pack(8, 2, 74)
            res_pale = audit_boss_v82_craft_readiness({"V": V_ok, "F": F_ok, "C": C_pale})
            self.assertFalse(res_pale["ok"], res_pale)
            self.assertFalse(res_pale["checks"]["pale_area_share_ok"], res_pale)
            self.assertGreater(res_pale["pale_area_share"], 0.12)

            # Negative 3: Triangle count > 4,400 hard fail
            F_big = np.vstack([F_ok, F_ok, F_ok])
            C_big = np.concatenate([C_ok, C_ok, C_ok])
            self.assertGreater(len(F_big), 4400)
            res_big = audit_boss_v82_craft_readiness({"V": V_ok, "F": F_big, "C": C_big}, target_max_tris=3860)
            self.assertFalse(res_big["ok"], res_big)
            self.assertFalse(res_big["checks"]["tris_within_hard_ceiling"], res_big)

            # Negative 4: Clashing high-saturation primary red-orange + blue/navy split (> 18% each, hue gap >= 24)
            C_clash = np.array([pack(2, 6, 36) if (i < len(C_ok) // 2) else pack(40, 4, 30) for i in range(len(C_ok))], dtype=np.int64)
            res_clash = audit_boss_v82_craft_readiness({"V": V_ok, "F": F_ok, "C": C_clash})
            self.assertFalse(res_clash["ok"], res_clash)
            self.assertFalse(res_clash["checks"]["palette_cohesion_ok"], res_clash)
            self.assertGreaterEqual(len(res_clash["clashing_palette_pairs"]), 1)

            # Negative 5: Skinny toothpick legs (r=12u stretched over 420u straight stilt legs)
            m_sticks = Mesh("stick_boss")
            st0 = m_sticks.vs([(-110, -100, 380), (110, -100, 380), (110, 100, 380), (-110, 100, 380)])
            st1 = m_sticks.vs([(-110, -100, 560), (110, -100, 560), (110, 100, 560), (-110, 100, 560)])
            m_sticks.loft([st0, st1], pack(0, 5, 24), ("axis", (0, 0, 470), (0, 0, 1)), cap0=pack(0, 5, 16), cap1=pack(0, 5, 32))
            for sx in (-1.0, 1.0):
                build_plated_articulated_limb(
                    m_sticks,
                    [(sx * 100, -40, 420), (sx * 190, -60, 0)],
                    [12.0, 10.0],
                    shell_ramp,
                    tipped=False,
                    clamp_girth=False,
                    part_prefix=f"stick_{int(sx)}",
                )
            sticks_bin = _write_boss_bin(tdp / "boss_sticks.bin", m_sticks)
            res_sticks = audit_boss_v82_craft_readiness(sticks_bin)
            self.assertFalse(res_sticks["ok"], res_sticks)
            self.assertFalse(res_sticks["checks"]["chunky_limb_girth_ok"], res_sticks)
            self.assertGreaterEqual(len(res_sticks["thin_limb_clusters"]), 1)

            # Negative 6: Tighter v8.2 sawtooth ratio > 10%
            # Build a small 10x10 grid with alternating checkerboard hues
            vg = np.array([[ix * 20.0, iy * 20.0, 200.0] for iy in range(11) for ix in range(11)], dtype=np.float64)
            fg = []
            for iy in range(10):
                for ix in range(10):
                    a = iy * 11 + ix
                    fg.append([a, a + 1, a + 12])
                    fg.append([a, a + 12, a + 11])
            fg_arr = np.array(fg, dtype=np.int64)
            cg_arr = np.array([pack(0, 5, 28) if (i % 2 == 0) else pack(8, 5, 42) for i in range(len(fg_arr))], dtype=np.int64)
            res_saw = audit_boss_v82_craft_readiness({"V": vg, "F": fg_arr, "C": cg_arr})
            self.assertFalse(res_saw["ok"], res_saw)
            self.assertFalse(res_saw["checks"]["sawtooth_ratio_ok"], res_saw)
            self.assertGreater(res_saw["sawtooth_ratio"], 0.10)

            # ----------------------------------------------------------------
            # 5. Contracts, playbooks, bootstrap & fable_craft exports
            # ----------------------------------------------------------------
            dom_boss = inspect_domain("boss_hd_static")
            self.assertTrue(dom_boss["hard_budgets"]["require_boss_v82_craft_readiness_audit"])
            self.assertEqual(dom_boss["hard_budgets"]["v82_ideal_max_tris"], 3860)
            self.assertEqual(dom_boss["hard_budgets"]["v82_hard_max_tris"], 4400)
            self.assertEqual(dom_boss["hard_budgets"]["v82_max_pale_area_share"], 0.12)
            self.assertEqual(dom_boss["hard_budgets"]["v82_max_sawtooth_ratio"], 0.10)
            self.assertEqual(dom_boss["hard_budgets"]["v82_min_limb_girth_ratio"], 0.14)
            self.assertEqual(dom_boss["hard_budgets"]["v82_max_trellis_core_materials"], 2)
            self.assertIn("hollow_rear_donut_cavity", dom_boss["legacy_forbidden_patterns"])

            boot82 = get_agent_bootstrap("boss_hd_static")
            self.assertIn("v9.2.0-frozen", boot82["system"])
            info82 = get_fable_craft_info()
            bk_exports = info82["modules"]["asset_forge.fable_craft.boss_kit"]["exports"]
            self.assertIn("build_boss_cad_dorsal_structure", bk_exports)
            self.assertIn("build_boss_cad_asymmetric_claw_or_weapon", bk_exports)
            self.assertIn("audit_boss_v82_craft_readiness", bk_exports)

            pb_boss = read_guide("boss_hd_static")["portable_playbook"]
            self.assertIn("v9.2.0-frozen", pb_boss)
            self.assertIn("build_boss_cad_dorsal_structure", pb_boss)
            self.assertIn("build_boss_cad_asymmetric_claw_or_weapon", pb_boss)
            self.assertIn("audit_boss_v82_craft_readiness", pb_boss)

    def test_45_forge_v83_boss_rear_and_concept_palette_fidelity(self):
        """Forge v8.5.0-frozen regression suite fixing the Wave v9/v11 dark-obsidian rear & teal-bleach bug:
        1. `verify_rear_lightness()` defaults (`min_rear_L=14`, `dark_L_threshold=10`, `max_dark_rear_share=0.55`)
           ACCEPT authentic dark obsidian/charcoal/timber rears (`L=12..20`), while still FAILING pitch-black void (`L=4..7`).
        2. `audit_boss_concept_color_fidelity` REJECTS bright sea-green teal drift (`H=26, S=4, L=38`) on a dark
           charcoal + bronze concept (`no_invented_teal_green_drift == False`) and REJECTS bleached light models on
           dark concepts (`dark_concept_keeps_dark_anchor == False`), while PASSING matching dark obsidian + bronze.
        3. Legitimate green/swamp concept + green/swamp model still PASSES `audit_boss_concept_color_fidelity`.
        4. `boss_hd_static` contract, playbook, bootstrap, and `LOCK.sha256` all reflect `8.5.0-frozen`.
        """
        import numpy as np
        from PIL import Image
        from asset_forge import __version__
        from asset_forge.doctor import get_agent_bootstrap
        from asset_forge.fable_craft.boss_kit import (
            Mesh,
            angular_loft,
            audit_boss_concept_color_fidelity,
            pack,
            verify_rear_lightness,
        )
        from asset_forge.registry import inspect_domain, read_guide, verify_domain_lock

        self.assertEqual(__version__, "9.2.0-frozen")
        _srv = _load_forge_mcp_server()
        self.assertEqual(len(_srv.TOOLS), EXPECTED_MCP_TOOL_COUNT)
        lock = verify_domain_lock()
        self.assertTrue(lock["ok"], lock)
        self.assertEqual(lock["count"], 10)

        # Build a clean closed boss torso mesh with clear front (-y) and rear (+y) faces
        m = Mesh("v83_obsidian_boss")
        spine = [(0.0, 0.0, float(z)) for z in np.linspace(0.0, 320.0, 14)]
        radii = [(62.0, 48.0) for _ in range(14)]
        angular_loft(m, spine, radii, pack(40, 1, 14), n_sides=8, pulse=0.05, twist=0.10)
        V, F, _, _, _ = m.arrays()
        n_faces = len(F)

        # 1a. Authentic dark obsidian/charcoal rear (L=12..20) PASSES verify_rear_lightness() by default!
        obs_vals = np.array([pack(40, 1, 12), pack(40, 1, 15), pack(40, 1, 18), pack(40, 1, 20)], dtype=np.int64)
        C_obsidian = obs_vals[np.arange(n_faces) % len(obs_vals)]
        rl_obs = verify_rear_lightness(V, F, C_obsidian)
        self.assertTrue(rl_obs["ok"], rl_obs)
        self.assertEqual(rl_obs["thresholds"]["min_rear_L"], 14.0)
        self.assertEqual(rl_obs["thresholds"]["dark_L_threshold"], 10)
        self.assertEqual(rl_obs["thresholds"]["max_dark_rear_share"], 0.55)
        self.assertTrue(rl_obs["checks"]["mean_rear_L_ok"])
        self.assertTrue(rl_obs["checks"]["rear_below_dark_L_ok"])
        self.assertGreaterEqual(rl_obs["mean_rear_L"], 14.0)
        self.assertLessEqual(rl_obs["mean_rear_L"], 20.0)

        # 1b. Pitch-black void rear (L=4..7) MUST STILL FAIL verify_rear_lightness() by default!
        void_vals = np.array([pack(40, 0, 4), pack(40, 0, 5), pack(40, 0, 6), pack(40, 0, 7)], dtype=np.int64)
        C_void = void_vals[np.arange(n_faces) % len(void_vals)]
        rl_void = verify_rear_lightness(V, F, C_void)
        self.assertFalse(rl_void["ok"], rl_void)
        self.assertFalse(rl_void["checks"]["mean_rear_L_ok"])
        self.assertFalse(rl_void["checks"]["rear_below_dark_L_ok"])
        self.assertLess(rl_void["mean_rear_L"], 10.0)
        self.assertGreaterEqual(rl_void["rear_below_dark_L_share"], 0.55)

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)

            # 2a. Dark charcoal/obsidian + burnished bronze concept PNG (like Wave v11 Tithe Eater concept)
            dark_concept = np.full((64, 64, 3), 245, dtype=np.uint8)
            dark_concept[10:44, 14:50] = (34, 32, 36)     # dark obsidian-charcoal body (luma ~ 0.13)
            dark_concept[44:56, 16:48] = (146, 102, 48)   # burnished bronze armour mantle
            dark_png = tdp / "obsidian_bronze_concept.png"
            Image.fromarray(dark_concept).save(dark_png)

            # Bleached bright sea-green teal model (H=26, S=4, L=38) MUST FAIL!
            C_teal_bleach = np.array(
                [pack(26, 4, 38)] * 60 + [pack(26, 4, 32)] * 15 + [pack(7, 5, 42)] * 15 + [pack(8, 2, 54)] * 10,
                dtype=np.int64,
            )
            cf_teal = audit_boss_concept_color_fidelity(dark_png, C_teal_bleach)
            self.assertFalse(cf_teal["ok"], cf_teal)
            self.assertFalse(cf_teal["checks"]["no_invented_teal_green_drift"], cf_teal)
            self.assertFalse(cf_teal["checks"]["dark_concept_keeps_dark_anchor"], cf_teal)
            self.assertLess(cf_teal["concept_stats"]["concept_green_teal_share"], 0.12)
            self.assertGreaterEqual(cf_teal["concept_stats"]["concept_dark_share"], 0.35)
            self.assertGreater(cf_teal["model_stats"]["model_teal_green_share"], 0.20)

            # Bleached non-teal bright tan/stone model on dark obsidian concept MUST FAIL dark_concept_keeps_dark_anchor!
            C_bleached_tan = np.array(
                [pack(7, 3, 44)] * 50 + [pack(6, 4, 38)] * 30 + [pack(8, 2, 52)] * 10 + [pack(40, 1, 24)] * 10,
                dtype=np.int64,
            )
            cf_bleached = audit_boss_concept_color_fidelity(dark_png, C_bleached_tan)
            self.assertFalse(cf_bleached["ok"], cf_bleached)
            self.assertTrue(cf_bleached["checks"]["no_invented_teal_green_drift"], cf_bleached)
            self.assertFalse(cf_bleached["checks"]["dark_concept_keeps_dark_anchor"], cf_bleached)

            # Matching dark obsidian + burnished bronze + restrained pale crest model MUST PASS!
            C_obsidian_bronze = np.array(
                [pack(40, 1, 10)] * 20
                + [pack(40, 1, 14)] * 20
                + [pack(40, 1, 18)] * 20
                + [pack(7, 5, 28)] * 15
                + [pack(7, 5, 40)] * 15
                + [pack(8, 2, 58)] * 10,
                dtype=np.int64,
            )
            cf_match = audit_boss_concept_color_fidelity(dark_png, C_obsidian_bronze)
            self.assertTrue(cf_match["ok"], cf_match)
            self.assertTrue(cf_match["checks"]["no_invented_teal_green_drift"])
            self.assertTrue(cf_match["checks"]["dark_concept_keeps_dark_anchor"])
            self.assertLessEqual(cf_match["model_stats"]["overall_p10_L"], 18.0)
            self.assertLessEqual(cf_match["model_stats"]["overall_median_L"], 36.0)

            # 3. Legitimate green/swamp concept PNG + green/swamp model MUST STILL PASS!
            swamp_concept = np.full((64, 64, 3), 245, dtype=np.uint8)
            swamp_concept[10:42, 14:50] = (52, 128, 62)   # authentic swamp green carapace
            swamp_concept[42:56, 16:48] = (46, 36, 26)    # dark swamp bark/mud shadow
            swamp_png = tdp / "swamp_boss_concept.png"
            Image.fromarray(swamp_concept).save(swamp_png)

            C_swamp_model = np.array(
                [pack(22, 4, 28)] * 35
                + [pack(24, 4, 36)] * 20
                + [pack(4, 3, 12)] * 20
                + [pack(4, 3, 18)] * 15
                + [pack(8, 2, 56)] * 10,
                dtype=np.int64,
            )
            cf_swamp = audit_boss_concept_color_fidelity(swamp_png, C_swamp_model)
            self.assertTrue(cf_swamp["ok"], cf_swamp)
            self.assertGreaterEqual(cf_swamp["concept_stats"]["concept_green_teal_share"], 0.12)
            self.assertTrue(cf_swamp["checks"]["no_invented_teal_green_drift"])
            self.assertTrue(cf_swamp["checks"]["dark_concept_keeps_dark_anchor"])

        # 4. Contract, playbook, and bootstrap checks for 8.5.0-frozen
        dom = inspect_domain("boss_hd_static")
        hb = dom["hard_budgets"]
        self.assertEqual(hb["min_rear_lightness_L"], 14)
        self.assertEqual(hb["v83_min_rear_lightness_L"], 14.0)
        self.assertEqual(hb["v83_dark_rear_L_threshold"], 10)
        self.assertEqual(hb["v83_max_dark_rear_share"], 0.55)
        self.assertEqual(hb["v83_max_invented_teal_green_share"], 0.20)
        self.assertTrue(hb["v83_forbid_bleaching_dark_obsidian_to_teal"])
        self.assertIn("bleached_sea_green_teal_drift_on_dark_concept", dom["legacy_forbidden_patterns"])

        pb = read_guide("boss_hd_static")["portable_playbook"]
        self.assertIn("v9.2.0-frozen", pb)
        self.assertIn("min_rear_L=14", pb)
        self.assertNotIn("min_rear_L=28", pb)
        self.assertIn("no_invented_teal_green_drift", pb)
        self.assertIn("dark_concept_keeps_dark_anchor", pb)

        boot = get_agent_bootstrap("boss_hd_static")
        self.assertIn("v9.2.0-frozen", boot["system"])

    def test_46_forge_v84_boss_intact_trellis_kairos_route(self):
        """Forge v8.5.0-frozen regression suite verifying Intact Full-Sculpt Kairos Route B primary:
        1. `drop_floating_crumbs(V, F, C_rgb=None, min_component_faces=60)` drops ONLY tiny `< 60`-face dust
           specks while preserving 100% of the intact sculpted creature (body, head, limbs, wings, claws),
           works with `C_rgb` and `C_rgb=None`, and never empties a mesh when all components are small.
        2. `reduce_and_paint_osrs_crisp` defaults to `taubin_iters=18` (gentle ridge-preserving fairing;
           explicit `taubin_iters=70` still supported) and `drop_crumbs=True` (auto-cleans `< 32`-face
           floating crumbs on dense meshes `nF >= 400` so output stays `>= 95%` single welded skin).
        3. `audit_boss_sawtooth_and_cad_balance` treats `cad_face_share=None` as `not_applicable` / `True`
           for intact full-sculpt Kairos Route B bosses while still checking explicit `cad_face_share`.
        4. `audit_boss_v82_craft_readiness` passes intact single-welded full-sculpt bosses cleanly without
           forced limb replacement and enforces optional `six_view_mean_iou >= 0.72` (catching Wave v12
           `0.45` IoU sculpt butchery!).
        5. `boss_hd_static` contract, playbook, bootstrap, `fable_craft` exports, and `LOCK.sha256`
           all reflect `8.5.0-frozen`.
        """
        import inspect
        import math

        import numpy as np
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components

        from asset_forge import __version__, osrs_codec
        from asset_forge.doctor import get_agent_bootstrap
        from asset_forge.fable_craft import (
            drop_floating_crumbs,
            get_fable_craft_info,
            reduce_and_paint_osrs_crisp,
        )
        from asset_forge.fable_craft.boss_kit import (
            Mesh,
            angular_loft,
            audit_boss_sawtooth_and_cad_balance,
            audit_boss_v82_craft_readiness,
            boss_to_cache_coords,
            pack,
        )
        from asset_forge.registry import inspect_domain, read_guide, verify_domain_lock

        self.assertEqual(__version__, "9.2.0-frozen")
        _srv = _load_forge_mcp_server()
        self.assertEqual(len(_srv.TOOLS), EXPECTED_MCP_TOOL_COUNT)
        lock = verify_domain_lock()
        self.assertTrue(lock["ok"], lock)
        self.assertEqual(lock["count"], 10)

        def _make_grid(x0: float, y0: float, z0: float, nx: int, ny: int, dx: float = 10.0):
            vs = [[x0 + ix * dx, y0 + iy * dx, z0] for iy in range(ny + 1) for ix in range(nx + 1)]
            fs = []
            for iy in range(ny):
                for ix in range(nx):
                    a = iy * (nx + 1) + ix
                    fs.append([a, a + 1, a + nx + 2])
                    fs.append([a, a + nx + 2, a + nx + 1])
            return np.array(vs, dtype=np.float64), np.array(fs, dtype=np.int64)

        # 1. drop_floating_crumbs: keeps intact body (128 faces) + intact wing/limb (80 faces), drops 2 dust specks (8 + 18 faces)
        V_body, F_body = _make_grid(-40.0, -40.0, 100.0, 8, 8, dx=10.0)
        V_limb, F_limb = _make_grid(180.0, -40.0, 80.0, 8, 5, dx=10.0)
        V_dust1, F_dust1 = _make_grid(-5.0, -5.0, 220.0, 2, 2, dx=4.0)
        V_dust2, F_dust2 = _make_grid(95.0, 40.0, 240.0, 3, 3, dx=4.0)
        off1 = len(V_body)
        off2 = off1 + len(V_limb)
        off3 = off2 + len(V_dust1)
        V_all = np.vstack([V_body, V_limb, V_dust1, V_dust2])
        F_all = np.vstack([F_body, F_limb + off1, F_dust1 + off2, F_dust2 + off3])
        C_all = np.tile(np.array([[0.45, 0.28, 0.16]], dtype=np.float64), (len(F_all), 1))

        V_cl, F_cl, C_cl, rep_cl = drop_floating_crumbs(V_all, F_all, C_all, min_component_faces=60)
        self.assertTrue(rep_cl["ok"], rep_cl)
        self.assertEqual(len(F_cl), len(F_body) + len(F_limb))
        self.assertIsNotNone(C_cl)
        self.assertEqual(len(C_cl), len(F_cl))
        self.assertEqual(rep_cl["dropped_components"], 2)
        self.assertEqual(rep_cl["kept_components"], 2)
        self.assertEqual(rep_cl["dropped_faces"], len(F_dust1) + len(F_dust2))

        # C_rgb=None mode
        V_cl_n, F_cl_n, C_cl_n, rep_cl_n = drop_floating_crumbs(V_all, F_all, None, min_component_faces=60)
        self.assertIsNone(C_cl_n)
        self.assertEqual(len(F_cl_n), len(F_body) + len(F_limb))
        self.assertEqual(rep_cl_n["dropped_components"], 2)

        # Safety guard: when ALL components are < min_component_faces, largest component is preserved!
        V_sm, F_sm, _, rep_sm = drop_floating_crumbs(
            np.vstack([V_dust1, V_dust2]),
            np.vstack([F_dust1, F_dust2 + len(V_dust1)]),
            min_component_faces=60,
        )
        self.assertEqual(len(F_sm), len(F_dust2))
        self.assertEqual(rep_sm["kept_components"], 1)
        self.assertEqual(rep_sm["dropped_components"], 1)

        # 2. reduce_and_paint_osrs_crisp defaults (taubin_iters=18, drop_crumbs=True) + auto crumb removal on dense mesh
        sig = inspect.signature(reduce_and_paint_osrs_crisp)
        self.assertEqual(sig.parameters["taubin_iters"].default, 18)
        self.assertIs(sig.parameters["drop_crumbs"].default, True)
        self.assertEqual(sig.parameters["seam_mode"].default, "material")

        # Dense spiky closed sphere (504 faces >= 400) + 2 tiny floating crumbs (8 faces each < 32)
        lat, lon = 14, 18
        pts_s = []
        for i in range(lat + 1):
            phi = math.pi * i / lat
            for j in range(lon):
                th = 2.0 * math.pi * j / lon
                # Pronounced dorsal spike at top pole to verify gentle taubin_iters=18 preserves spike height vs 70
                r_sc = 155.0 if i <= 1 else (105.0 + 18.0 * abs(math.cos(2.0 * th)))
                pts_s.append([
                    r_sc * math.sin(phi) * math.cos(th),
                    r_sc * math.sin(phi) * math.sin(th),
                    r_sc * math.cos(phi) + 180.0,
                ])
        V_sph = np.array(pts_s, dtype=np.float64)
        F_sph_l = []
        for i in range(lat):
            for j in range(lon):
                jn = (j + 1) % lon
                a, b, c_i, d_i = i * lon + j, i * lon + jn, (i + 1) * lon + jn, (i + 1) * lon + j
                if i > 0:
                    F_sph_l.append([a, b, c_i])
                if i < lat - 1:
                    F_sph_l.append([a, c_i, d_i])
        F_sph = np.array(F_sph_l, dtype=np.int64)
        self.assertGreaterEqual(len(F_sph), 400)

        V_cr1, F_cr1 = _make_grid(260.0, 0.0, 200.0, 2, 2, dx=4.0)
        V_cr2, F_cr2 = _make_grid(-260.0, 0.0, 200.0, 2, 2, dx=4.0)
        V_dense_cr = np.vstack([V_sph, V_cr1, V_cr2])
        F_dense_cr = np.vstack([F_sph, F_cr1 + len(V_sph), F_cr2 + len(V_sph) + len(V_cr1)])
        C_dense_cr = np.where(
            (V_dense_cr[F_dense_cr].mean(axis=1)[:, 2] > 195.0)[:, None],
            np.array([0.58, 0.36, 0.14]),
            np.array([0.16, 0.14, 0.14]),
        )

        # Default call (taubin_iters=18, drop_crumbs=True) drops both floating crumbs -> 100% single welded skin!
        V_r18, F_r18, C_r18 = reduce_and_paint_osrs_crisp(
            V_dense_cr, F_dense_cr, C_dense_cr, target_tris=220, n_materials=2, use_blender_ao=False
        )
        self.assertGreater(len(F_r18), 60)
        self.assertEqual(len(C_r18), len(F_r18))
        e18 = np.concatenate([F_r18[:, [0, 1]], F_r18[:, [1, 2]], F_r18[:, [2, 0]]], axis=0)
        g18 = coo_matrix((np.ones(len(e18)), (e18[:, 0], e18[:, 1])), shape=(len(V_r18), len(V_r18)))
        nc18, vlab18 = connected_components(g18, directed=False)
        _, fcnt18 = np.unique(vlab18[F_r18[:, 0]], return_counts=True)
        self.assertEqual(nc18, 1)
        self.assertGreaterEqual(float(fcnt18.max()) / len(F_r18), 0.95)
        # No vertices left out at x=+/-260 where crumbs lived!
        self.assertLess(float(np.abs(V_r18[:, 0]).max()), 200.0)

        # Explicit taubin_iters=70 still works cleanly if requested by caller
        V_r70, F_r70, C_r70 = reduce_and_paint_osrs_crisp(
            V_dense_cr, F_dense_cr, C_dense_cr, target_tris=220, n_materials=2, taubin_iters=70, use_blender_ao=False
        )
        self.assertGreater(len(F_r70), 60)
        self.assertEqual(len(C_r70), len(F_r70))

        # 3 & 4. Intact single-welded full-sculpt Route B boss passes BOTH audits without forced CAD limbs,
        #        and audit_boss_v82_craft_readiness enforces optional six_view_mean_iou >= 0.72!
        m_intact = Mesh("intact_kairos_boss")
        spine = [
            (0.0, 20.0, 0.0),
            (0.0, 15.0, 90.0),
            (0.0, 5.0, 190.0),
            (0.0, -25.0, 290.0),
            (0.0, -75.0, 360.0),
            (0.0, -145.0, 400.0),
            (0.0, -185.0, 410.0),
        ]
        rads = [
            (58.0, 48.0),
            (68.0, 56.0),
            (92.0, 74.0),
            (108.0, 84.0),
            (72.0, 62.0),
            (46.0, 40.0),
            (24.0, 22.0),
        ]
        angular_loft(m_intact, spine, rads, pack(4, 3, 20), n_sides=8, keel_top=0.30, pulse=0.06, twist=0.14)
        V_in, F_in, C_in, _, _ = m_intact.arrays()

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            Vc_in = np.rint(boss_to_cache_coords(V_in)).astype(np.int32)
            raw_in = osrs_codec.encode_model({
                "vertices": [(int(v[0]), int(v[1]), int(v[2])) for v in Vc_in],
                "faces": [(int(f[0]), int(f[1]), int(f[2])) for f in F_in],
                "colors": [int(c) for c in C_in],
                "priorities": [0] * len(F_in),
                "render_types": [0] * len(F_in),
            })
            intact_bin = tdp / "intact_boss.bin"
            intact_bin.write_bytes(raw_in)

            # audit_boss_sawtooth_and_cad_balance with cad_face_share=None -> not_applicable / True!
            aud_sc = audit_boss_sawtooth_and_cad_balance(intact_bin, cad_face_share=None)
            self.assertTrue(aud_sc["ok"], aud_sc)
            self.assertEqual(aud_sc["cad_share_status"], "not_applicable")
            self.assertTrue(aud_sc["checks"]["cad_face_share_balanced"])
            self.assertIsNone(aud_sc["cad_face_share"])

            # audit_boss_v82_craft_readiness: intact full-sculpt + six_view_mean_iou=0.82 PASSES!
            aud_v84_ok = audit_boss_v82_craft_readiness(intact_bin, six_view_mean_iou=0.82)
            self.assertTrue(aud_v84_ok["ok"], aud_v84_ok)
            self.assertTrue(aud_v84_ok["is_intact_welded_sculpt"])
            self.assertTrue(aud_v84_ok["checks"]["six_view_mean_iou_ok"])
            self.assertEqual(aud_v84_ok["six_view_iou_status"], "evaluated")
            self.assertAlmostEqual(aud_v84_ok["six_view_mean_iou"], 0.82, places=3)

            # Wave v12 regression: butchered sculpt with six_view_mean_iou=0.45 FAILS!
            aud_v84_low = audit_boss_v82_craft_readiness(intact_bin, six_view_mean_iou=0.45)
            self.assertFalse(aud_v84_low["ok"], aud_v84_low)
            self.assertFalse(aud_v84_low["checks"]["six_view_mean_iou_ok"])
            self.assertEqual(aud_v84_low["thresholds"]["min_six_view_mean_iou"], 0.72)

            # Backward-compatible call omitting six_view_mean_iou still passes!
            aud_v84_none = audit_boss_v82_craft_readiness(intact_bin)
            self.assertTrue(aud_v84_none["ok"], aud_v84_none)
            self.assertEqual(aud_v84_none["six_view_iou_status"], "not_provided")
            self.assertTrue(aud_v84_none["checks"]["six_view_mean_iou_ok"])

        # 5. Contract, playbook, bootstrap & fable_craft exports reflect 8.5.0-frozen
        dom = inspect_domain("boss_hd_static")
        hb = dom["hard_budgets"]
        self.assertTrue(hb["prefer_intact_trellis_sculpt"])
        self.assertEqual(hb["min_six_view_iou_target"], 0.72)
        self.assertEqual(hb["default_taubin_iters"], 18)
        self.assertTrue(hb["auto_drop_floating_crumbs"])
        self.assertIn("stripping_intact_trellis_limbs_into_bulky_tube_legs", dom["legacy_forbidden_patterns"])

        pb = read_guide("boss_hd_static")["portable_playbook"]
        self.assertIn("v9.2.0-frozen", pb)
        self.assertIn("drop_floating_crumbs", pb)
        self.assertIn("taubin_iters=18", pb)
        self.assertIn("six_view_mean_iou", pb)

        boot = get_agent_bootstrap("boss_hd_static")
        self.assertIn("v9.2.0-frozen", boot["system"])
        self.assertIn("drop_floating_crumbs", "\n".join(boot["non_negotiable_rules"]))

        fc_info = get_fable_craft_info()
        self.assertIn("drop_floating_crumbs", fc_info["modules"]["asset_forge.fable_craft.trellis_route_b"]["exports"])

    def test_47_forge_v85_zero_camouflage_material_islands(self):
        """Forge v8.5.0-frozen regression suite fixing the Wave v13 camouflage-speckle bug:
        1. `_cleanup_small_material_islands(V, F, mat, min_faces=14, min_area_share=0.005)` merges
           tiny scattered material speckles into their longest-boundary neighbor while ALWAYS
           preserving the single largest component of every active material family.
        2. `reduce_and_paint_osrs_crisp` exposes `mrf_lam=None` (3.5 on dense `nF >= 4000`, 1.5 on
           small meshes), proportional `min_material_island_share=0.007` on `nF >= 1000` (fixing
           the old `min(32.0, nF * 0.004)` cap), and post-QEM `_smooth_material_teeth(5)` ->
           `_cleanup_small_material_islands` -> `_smooth_material_teeth(3)` -> gentle
           `fair_boundaries(iters=6, step=0.35)` so a dense multi-material mesh with deliberately
           injected tiny camouflage speckles reduces to `tiny_material_island_face_share <= 0.08`
           while preserving all real large material regions!
        3. `audit_boss_v82_craft_readiness` rejects a speckled camouflage mesh
           (`no_camouflage_material_noise == False`) AND a dusty Fortis-sand tan mesh
           (`no_sand_camouflage_mud == False`), while passing a clean bold multi-region boss mesh.
        4. `boss_hd_static` contract (`v85_*` thresholds + forbidden patterns), playbook, bootstrap,
           and `domains/LOCK.sha256` all reflect `8.5.0-frozen`.
        """
        import inspect
        import math

        import numpy as np

        from asset_forge import __version__
        from asset_forge.doctor import get_agent_bootstrap
        from asset_forge.fable_craft import reduce_and_paint_osrs_crisp
        from asset_forge.fable_craft.boss_kit import (
            Mesh,
            angular_loft,
            audit_boss_v82_craft_readiness,
            pack,
        )
        from asset_forge.fable_craft.trellis_route_b import _cleanup_small_material_islands
        from asset_forge.registry import inspect_domain, read_guide, verify_domain_lock

        self.assertEqual(__version__, "9.2.0-frozen")
        _srv = _load_forge_mcp_server()
        self.assertEqual(len(_srv.TOOLS), EXPECTED_MCP_TOOL_COUNT)
        lock = verify_domain_lock()
        self.assertTrue(lock["ok"], lock)
        self.assertEqual(lock["count"], 10)

        sig = inspect.signature(reduce_and_paint_osrs_crisp)
        self.assertIsNone(sig.parameters["mrf_lam"].default)
        self.assertAlmostEqual(sig.parameters["min_material_island_share"].default, 0.007, places=6)
        self.assertEqual(sig.parameters["min_reduced_material_faces"].default, 22)

        # 1. Direct unit test of `_cleanup_small_material_islands`
        nx_g, ny_g = 12, 12
        Vg = np.array(
            [[ix * 10.0, iy * 10.0, 0.0] for iy in range(ny_g + 1) for ix in range(nx_g + 1)],
            dtype=np.float64,
        )
        Fg_l = []
        mat_g = []
        for iy in range(ny_g):
            for ix in range(nx_g):
                a = iy * (nx_g + 1) + ix
                Fg_l.append([a, a + 1, a + nx_g + 2])
                Fg_l.append([a, a + nx_g + 2, a + nx_g + 1])
                base_m = 0 if ix < 6 else 1
                mat_g.extend([base_m, base_m])
        Fg = np.array(Fg_l, dtype=np.int64)
        mat_g_arr = np.array(mat_g, dtype=np.int64)
        # Single small active accent material (mat 2, 4 faces) — MUST be preserved as its largest component!
        for ix, iy in ((10, 10), (11, 10)):
            cell = (iy * nx_g + ix) * 2
            mat_g_arr[cell : cell + 2] = 2
        # Inject scattered tiny 2-to-4-face camouflage speckles of mat 1 inside mat 0 and mat 0 inside mat 1
        speck_cells_in_0 = [(1, 2), (3, 5), (2, 8), (4, 9)]
        for ix, iy in speck_cells_in_0:
            cell = (iy * nx_g + ix) * 2
            mat_g_arr[cell : cell + 2] = 1
        speck_cells_in_1 = [(8, 2), (9, 5), (7, 8)]
        for ix, iy in speck_cells_in_1:
            cell = (iy * nx_g + ix) * 2
            mat_g_arr[cell : cell + 2] = 0

        mat_clean = _cleanup_small_material_islands(Vg, Fg, mat_g_arr, min_faces=14, min_area_share=0.005, max_passes=4)
        # Every scattered speckle is merged into its surrounding material:
        for ix, iy in speck_cells_in_0:
            cell = (iy * nx_g + ix) * 2
            self.assertTrue(np.all(mat_clean[cell : cell + 2] == 0), "mat-1 speckle inside mat-0 should merge to 0")
        for ix, iy in speck_cells_in_1:
            cell = (iy * nx_g + ix) * 2
            self.assertTrue(np.all(mat_clean[cell : cell + 2] == 1), "mat-0 speckle inside mat-1 should merge to 1")
        # Active material 2's single largest component is preserved!
        self.assertEqual(int((mat_clean == 2).sum()), 4)

        # 2. Dense multi-material mesh (nF >= 1,200) with deliberately injected tiny camouflage speckles
        lat, lon = 24, 30
        pts_d = []
        for i in range(lat + 1):
            phi = math.pi * i / lat
            for j in range(lon):
                th = 2.0 * math.pi * j / lon
                r_d = 140.0 + 12.0 * math.cos(2.0 * th) * math.sin(phi)
                pts_d.append([
                    r_d * math.sin(phi) * math.cos(th),
                    r_d * math.sin(phi) * math.sin(th),
                    r_d * math.cos(phi) + 200.0,
                ])
        V_d = np.array(pts_d, dtype=np.float64)
        F_dl = []
        for i in range(lat):
            for j in range(lon):
                jn = (j + 1) % lon
                a, b, c_i, d_i = i * lon + j, i * lon + jn, (i + 1) * lon + jn, (i + 1) * lon + j
                if i > 0:
                    F_dl.append([a, b, c_i])
                if i < lat - 1:
                    F_dl.append([a, c_i, d_i])
        F_d = np.array(F_dl, dtype=np.int64)
        self.assertGreaterEqual(len(F_d), 1200)

        fc_d = V_d[F_d].mean(axis=1)
        # 3 bold solid-colour anatomical zones: obsidian lower/core, crimson upper carapace, burnished gold flanks
        col_obs = np.array([0.12, 0.11, 0.13], dtype=np.float64)
        col_crim = np.array([0.58, 0.14, 0.12], dtype=np.float64)
        col_gold = np.array([0.74, 0.56, 0.16], dtype=np.float64)
        C_d = np.tile(col_obs, (len(F_d), 1))
        C_d[fc_d[:, 2] > 235.0] = col_crim
        C_d[(fc_d[:, 2] <= 235.0) & (fc_d[:, 2] >= 150.0) & (np.abs(fc_d[:, 0]) > 75.0)] = col_gold

        # Deliberately inject 45 tiny 2-to-4-face contrasting camouflage speckles across the dense mesh!
        rng_sp = np.random.default_rng(85)
        speck_indices = rng_sp.choice(len(F_d), size=45, replace=False)
        for idx_s, fi_s in enumerate(speck_indices):
            end_s = min(len(F_d), int(fi_s) + 3)
            C_d[int(fi_s) : end_s] = col_gold if (idx_s % 2 == 0) else col_crim

        V_red, F_red, C_red = reduce_and_paint_osrs_crisp(
            V_d,
            F_d,
            C_d,
            target_tris=420,
            n_materials=3,
            mrf_lam=3.5,
            min_material_island_share=0.007,
            min_reduced_material_faces=14,
            use_blender_ao=False,
        )
        self.assertGreater(len(F_red), 150)
        self.assertEqual(len(C_red), len(F_red))

        aud_red = audit_boss_v82_craft_readiness({"V": V_red, "F": F_red, "C": C_red})
        self.assertTrue(aud_red["checks"]["no_camouflage_material_noise"], aud_red)
        self.assertLessEqual(aud_red["tiny_material_island_face_share"], 0.08, aud_red)
        # All 3 real large material families survive reduction (not collapsed to 1 flat colour)
        H_r = (C_red >> 10) & 63
        S_r = (C_red >> 7) & 7
        fam_r = np.where(S_r == 0, -1, H_r // 4)
        u_fr, cnt_fr = np.unique(fam_r, return_counts=True)
        large_fams = [int(u) for u, c in zip(u_fr, cnt_fr) if int(c) >= 16]
        self.assertGreaterEqual(len(large_fams), 2, f"Expected >=2 preserved large material regions, got {dict(zip(u_fr, cnt_fr))}")

        # 3. audit_boss_v82_craft_readiness: rejects speckled camouflage + dusty Fortis-sand tan; passes clean bold boss
        m_boss = Mesh("v85_test_boss")
        spine = [
            (0.0, 20.0, 0.0),
            (0.0, 15.0, 80.0),
            (0.0, 5.0, 170.0),
            (0.0, -15.0, 260.0),
            (0.0, -55.0, 340.0),
            (0.0, -110.0, 390.0),
            (0.0, -150.0, 405.0),
        ]
        rads = [
            (62.0, 52.0),
            (72.0, 60.0),
            (96.0, 78.0),
            (112.0, 88.0),
            (78.0, 66.0),
            (50.0, 44.0),
            (28.0, 24.0),
        ]
        angular_loft(m_boss, spine, rads, pack(4, 1, 16), n_sides=12, keel_top=0.28, pulse=0.05, twist=0.12)
        V_b, F_b, C_b_base, _, _ = m_boss.arrays()
        fc_b = V_b[F_b].mean(axis=1)

        # Positive: Clean bold multi-region boss (obsidian body + crimson dorsal carapace + modest gold crest)
        C_bold = np.full(len(F_b), pack(4, 1, 16), dtype=np.int64)
        C_bold[fc_b[:, 2] > 230.0] = pack(0, 6, 30)
        C_bold[fc_b[:, 2] > 350.0] = pack(7, 5, 46)
        res_bold = audit_boss_v82_craft_readiness({"V": V_b, "F": F_b, "C": C_bold})
        self.assertTrue(res_bold["ok"], res_bold)
        self.assertTrue(res_bold["checks"]["no_camouflage_material_noise"], res_bold)
        self.assertTrue(res_bold["checks"]["no_sand_camouflage_mud"], res_bold)
        self.assertLessEqual(res_bold["tiny_material_island_face_share"], 0.08)
        self.assertGreater(res_bold["mean_faces_per_material_island"], 12.0)

        # Negative A: Speckled camouflage mesh (scattered 1-to-2-face contrasting triangles across the mesh)
        C_camo = C_bold.copy()
        for fi in range(0, len(C_camo), 3):
            C_camo[fi] = pack(24, 5, 36) if (fi % 6 == 0) else pack(8, 5, 44)
        res_camo = audit_boss_v82_craft_readiness({"V": V_b, "F": F_b, "C": C_camo})
        self.assertFalse(res_camo["ok"], res_camo)
        self.assertFalse(res_camo["checks"]["no_camouflage_material_noise"], res_camo)
        self.assertGreater(res_camo["tiny_material_island_face_share"], 0.08)

        # Negative B: Dusty Fortis-sand tan camouflage (> 40% H=6..10, S=2..3, L=30..50 without >= 20% dark L<=20 framing)
        C_sand = np.full(len(F_b), pack(8, 2, 40), dtype=np.int64)
        C_sand[fc_b[:, 2] > 320.0] = pack(7, 3, 44)
        res_sand = audit_boss_v82_craft_readiness({"V": V_b, "F": F_b, "C": C_sand})
        self.assertFalse(res_sand["ok"], res_sand)
        self.assertFalse(res_sand["checks"]["no_sand_camouflage_mud"], res_sand)
        self.assertGreater(res_sand["sand_camouflage_area_share"], 0.40)
        self.assertLess(res_sand["dark_frame_area_share"], 0.20)

        # 4. Contract, playbook & bootstrap reflect 8.5.0-frozen
        dom = inspect_domain("boss_hd_static")
        hb = dom["hard_budgets"]
        self.assertAlmostEqual(hb["v85_max_tiny_material_island_face_share"], 0.08, places=6)
        self.assertAlmostEqual(hb["v85_default_min_material_island_share"], 0.007, places=6)
        self.assertAlmostEqual(hb["v85_default_dense_mrf_lam"], 3.5, places=6)
        self.assertIn("busy_filigree_camouflage_material_speckles", dom["legacy_forbidden_patterns"])
        self.assertIn("dusty_fortis_sand_tan_camouflage_claws", dom["legacy_forbidden_patterns"])

        pb = read_guide("boss_hd_static")["portable_playbook"]
        self.assertIn("v9.2.0-frozen", pb)
        self.assertIn("LARGE, SOLID-COLOUR-BLOCKED ANATOMICAL ZONES", pb)
        self.assertIn("no_camouflage_material_noise", pb)
        self.assertIn("no_sand_camouflage_mud", pb)
        self.assertIn("min_material_island_share=0.007", pb)

        boot = get_agent_bootstrap("boss_hd_static")
        self.assertIn("v9.2.0-frozen", boot["system"])
        self.assertIn("no_camouflage_material_noise", "\n".join(boot["non_negotiable_rules"]))

    def test_48_forge_v86_boss_obsidian_extremity_and_no_shadow_clusters(self):
        """Forge v8.6.0-frozen regression suite fixing the 3 Wave v14 (`Furnace Harrier`) root causes:
        1. `_default_focal_importance` protects `+4.0` upper-front head/face AND `>= 2.5` silhouette
           extremities (wingtips `|nx| > 0.72`, grounded feet/talons `nz < 0.16`, crown/horn tips
           `nz > 0.84`, front/rear tips `ny < 0.14` or `ny > 0.88`), while interior flat back stays `< 1.2`.
        2. `_merge_shadow_clusters` merges redundant low-chroma lighting-split clusters
           (`hypot(da, db) < 16.0` & both chroma `< 18.0`) and tiny `< 4%` shadow-artifact clusters
           while preserving genuine multi-material separation (obsidian + crimson + gold, and dark
           obsidian vs bright pale bone/ivory).
        3. Dark charcoal/obsidian auto-ramps in `reduce_and_paint_osrs_crisp` anchor strictly in
           `L = [8, 13, 18, 24]` and deep crimson/rust in `L = [12, 20, 28, 38]` (zero chalky
           putty-grey wash-out!), with tightened default `min_reduced_material_faces=22`.
        4. `audit_boss_concept_color_fidelity` FAILS a dark charcoal/obsidian concept PNG paired
           with a chalky putty-grey model (`S <= 2, L in 34..48`: `no_putty_grey_body_wash == False`
           and `dark_concept_keeps_dark_anchor == False`), while PASSING true dark obsidian
           (`L=10..22`) + rich crimson (`L=16..36`).
        5. `boss_hd_static` contract (`v86_*` metadata + forbidden patterns), playbook, bootstrap,
           and `domains/LOCK.sha256` all reflect `8.6.0-frozen`.
        """
        import inspect
        import math
        import tempfile
        from pathlib import Path

        import numpy as np
        from PIL import Image

        from asset_forge import __version__
        from asset_forge.doctor import get_agent_bootstrap
        from asset_forge.fable_craft import reduce_and_paint_osrs_crisp
        from asset_forge.fable_craft.boss_kit import (
            audit_boss_concept_color_fidelity,
            pack,
        )
        from asset_forge.fable_craft.trellis_route_b import (
            _default_focal_importance,
            _merge_shadow_clusters,
        )
        from asset_forge.registry import inspect_domain, read_guide, verify_domain_lock

        self.assertEqual(__version__, "9.2.0-frozen")
        _srv = _load_forge_mcp_server()
        self.assertEqual(len(_srv.TOOLS), EXPECTED_MCP_TOOL_COUNT)
        lock = verify_domain_lock()
        self.assertTrue(lock["ok"], lock)
        self.assertEqual(lock["count"], 10)

        sig = inspect.signature(reduce_and_paint_osrs_crisp)
        self.assertEqual(sig.parameters["min_reduced_material_faces"].default, 22)

        # 1. `_default_focal_importance`: protects head/face AND wingtips, talons/feet, crown/horn tips, front/rear tips
        V_ext = np.array(
            [
                [-200.0, 0.0, 200.0],    # 0: left wingtip (nx = -1.0)
                [200.0, 0.0, 200.0],     # 1: right wingtip (nx = +1.0)
                [-40.0, -20.0, 0.0],     # 2: left grounded talon/foot (nz = 0.0)
                [40.0, -20.0, 12.0],     # 3: right grounded talon/foot (nz = 0.03)
                [0.0, -10.0, 400.0],     # 4: top crown / horn tip (nz = 1.0)
                [0.0, -90.0, 320.0],     # 5: upper-front head/face (nz = 0.80, ny = 0.05)
                [0.0, -100.0, 180.0],    # 6: forward weapon/snout tip (ny = 0.0)
                [0.0, 100.0, 180.0],     # 7: rear tail/wing tip (ny = 1.0)
                [0.0, 50.0, 200.0],      # 8: interior flat back (nx = 0.0, ny = 0.75, nz = 0.50)
            ],
            dtype=np.float64,
        )
        w_ext = _default_focal_importance(V_ext)
        self.assertGreaterEqual(float(w_ext[0]), 2.5, f"Left wingtip weight too low: {w_ext[0]:.3f}")
        self.assertGreaterEqual(float(w_ext[1]), 2.5, f"Right wingtip weight too low: {w_ext[1]:.3f}")
        self.assertGreaterEqual(float(w_ext[2]), 2.5, f"Left talon weight too low: {w_ext[2]:.3f}")
        self.assertGreaterEqual(float(w_ext[3]), 2.5, f"Right talon weight too low: {w_ext[3]:.3f}")
        self.assertGreaterEqual(float(w_ext[4]), 2.5, f"Crown/horn tip weight too low: {w_ext[4]:.3f}")
        self.assertGreaterEqual(float(w_ext[5]), 4.0, f"Head/face weight too low: {w_ext[5]:.3f}")
        self.assertGreaterEqual(float(w_ext[6]), 2.5, f"Forward tip weight too low: {w_ext[6]:.3f}")
        self.assertGreaterEqual(float(w_ext[7]), 2.5, f"Rear tip weight too low: {w_ext[7]:.3f}")
        self.assertLess(float(w_ext[8]), 1.2, f"Interior flat back should stay low priority: {w_ext[8]:.3f}")

        # 2a. `_merge_shadow_clusters`: merges redundant low-chroma lighting splits & tiny <4% shadow artifacts
        # 4 clusters: dark obsidian (45%), lit grey-charcoal shadow split (25%), tiny dark-blue shadow (2.5%), crimson (27.5%)
        n_obs, n_lit, n_shad, n_crim = 180, 100, 10, 110
        Lab_s = np.vstack(
            [
                np.tile([14.0, 0.5, -2.5], (n_obs, 1)),
                np.tile([34.0, 2.0, 1.5], (n_lit, 1)),
                np.tile([18.0, -5.0, -14.0], (n_shad, 1)),
                np.tile([34.0, 46.0, 28.0], (n_crim, 1)),
            ]
        )
        init_s = np.array([0] * n_obs + [1] * n_lit + [2] * n_shad + [3] * n_crim, dtype=np.int64)
        centers_s = np.array(
            [[14.0, 0.5, -2.5], [34.0, 2.0, 1.5], [18.0, -5.0, -14.0], [34.0, 46.0, 28.0]],
            dtype=np.float64,
        )
        merged_lab, merged_c = _merge_shadow_clusters(
            Lab_s, init_s, centers_s, min_chroma_sep=16.0, min_cluster_share=0.04
        )
        self.assertEqual(len(merged_c), 2, f"Expected 2 real materials after shadow merge, got {len(merged_c)}: {merged_c}")
        self.assertEqual(len(np.unique(merged_lab)), 2)
        # All obsidian + lit-charcoal + tiny blue shadow faces share 1 label; crimson keeps its own distinct label!
        obs_lbl = int(merged_lab[0])
        crim_lbl = int(merged_lab[-1])
        self.assertNotEqual(obs_lbl, crim_lbl)
        self.assertTrue(np.all(merged_lab[: n_obs + n_lit + n_shad] == obs_lbl))
        self.assertTrue(np.all(merged_lab[n_obs + n_lit + n_shad :] == crim_lbl))

        # 2b. `_merge_shadow_clusters`: preserves genuine multi-material separation (obsidian + crimson + gold + pale bone)
        Lab_m = np.vstack(
            [
                np.tile([14.0, 0.5, -2.0], (160, 1)),    # dark obsidian
                np.tile([34.0, 46.0, 28.0], (100, 1)),   # rich crimson
                np.tile([68.0, 12.0, 52.0], (80, 1)),    # burnished gold
                np.tile([84.0, 1.0, 9.0], (60, 1)),      # pale ivory bone (high L* >= 62 preserved!)
            ]
        )
        init_m = np.array([0] * 160 + [1] * 100 + [2] * 80 + [3] * 60, dtype=np.int64)
        centers_m = np.array(
            [[14.0, 0.5, -2.0], [34.0, 46.0, 28.0], [68.0, 12.0, 52.0], [84.0, 1.0, 9.0]],
            dtype=np.float64,
        )
        merged_lab_m, merged_c_m = _merge_shadow_clusters(
            Lab_m, init_m, centers_m, min_chroma_sep=16.0, min_cluster_share=0.04
        )
        self.assertEqual(len(merged_c_m), 4, f"All 4 genuine materials must be preserved, got {len(merged_c_m)}")
        self.assertEqual(len(np.unique(merged_lab_m)), 4)

        # 3. End-to-end dark obsidian + rich crimson auto-grounding in `reduce_and_paint_osrs_crisp`
        lat, lon = 18, 24
        pts_o = []
        for i in range(lat + 1):
            phi = math.pi * i / lat
            for j in range(lon):
                th = 2.0 * math.pi * j / lon
                pts_o.append([
                    120.0 * math.sin(phi) * math.cos(th),
                    100.0 * math.sin(phi) * math.sin(th),
                    160.0 * math.cos(phi) + 180.0,
                ])
        V_o = np.array(pts_o, dtype=np.float64)
        F_ol = []
        for i in range(lat):
            for j in range(lon):
                jn = (j + 1) % lon
                a, b, c_i, d_i = i * lon + j, i * lon + jn, (i + 1) * lon + jn, (i + 1) * lon + j
                if i > 0:
                    F_ol.append([a, b, c_i])
                if i < lat - 1:
                    F_ol.append([a, c_i, d_i])
        F_o = np.array(F_ol, dtype=np.int64)
        fc_o = V_o[F_o].mean(axis=1)
        # Simulated TRELLIS lighting shadow split on obsidian body + deep crimson mantle
        C_o = np.tile(np.array([0.11, 0.11, 0.13]), (len(F_o), 1))
        C_o[(fc_o[:, 2] <= 230.0) & (fc_o[:, 1] < 0.0)] = [0.27, 0.27, 0.29]  # front-lit charcoal shadow split
        C_o[fc_o[:, 2] > 230.0] = [0.54, 0.11, 0.10]                          # rich crimson crest/mantle

        V_r, F_r, C_r = reduce_and_paint_osrs_crisp(
            V_o, F_o, C_o, target_tris=320, n_materials=4, tone_steps=4, use_blender_ao=False
        )
        S_r = (C_r >> 7) & 7
        L_r = (C_r & 127).astype(np.float64)
        putty_auto = float(np.mean((S_r <= 2) & (L_r >= 30.0) & (L_r <= 52.0)))
        self.assertEqual(putty_auto, 0.0, f"Auto dark-obsidian ramp must NEVER produce chalky putty-grey, got {putty_auto:.3f}")
        self.assertLessEqual(float(np.percentile(L_r, 10)), 14.0)
        self.assertLessEqual(float(np.median(L_r)), 27.0)

        # 4. `audit_boss_concept_color_fidelity`: rejects chalky putty-grey wash-out; passes true dark obsidian + crimson
        with tempfile.TemporaryDirectory(prefix="forge_v86_obsidian_") as td:
            tdp = Path(td)
            dark_concept = np.full((64, 64, 3), 245, dtype=np.uint8)
            dark_concept[8:42, 12:52] = (30, 28, 34)     # dark obsidian-charcoal body (luma ~ 0.11)
            dark_concept[42:56, 16:48] = (152, 26, 24)   # rich crimson armour/crest
            concept_png = tdp / "furnace_harrier_concept.png"
            Image.fromarray(dark_concept).save(concept_png)

            # Negative: Chalky putty-grey washed-out model (S <= 2, L in 34..48) MUST FAIL BOTH checks!
            C_putty = np.array(
                [pack(40, 1, 36)] * 30
                + [pack(40, 1, 42)] * 30
                + [pack(40, 1, 48)] * 10
                + [pack(1, 5, 34)] * 20
                + [pack(8, 2, 54)] * 10,
                dtype=np.int64,
            )
            cf_putty = audit_boss_concept_color_fidelity(concept_png, C_putty)
            self.assertFalse(cf_putty["ok"], cf_putty)
            self.assertFalse(cf_putty["checks"]["no_putty_grey_body_wash"], cf_putty)
            self.assertFalse(cf_putty["checks"]["dark_concept_keeps_dark_anchor"], cf_putty)
            self.assertGreater(cf_putty["model_stats"]["putty_grey_share"], 0.30)

            # Positive: True dark obsidian (L=10..22) + rich crimson (L=16..36) + restrained highlight MUST PASS!
            C_obsidian_crimson = np.array(
                [pack(40, 1, 10)] * 20
                + [pack(40, 1, 14)] * 20
                + [pack(40, 1, 18)] * 15
                + [pack(40, 1, 22)] * 10
                + [pack(1, 6, 16)] * 10
                + [pack(1, 6, 26)] * 10
                + [pack(1, 6, 36)] * 10
                + [pack(7, 5, 56)] * 5,
                dtype=np.int64,
            )
            cf_good = audit_boss_concept_color_fidelity(concept_png, C_obsidian_crimson)
            self.assertTrue(cf_good["ok"], cf_good)
            self.assertTrue(cf_good["checks"]["no_putty_grey_body_wash"], cf_good)
            self.assertTrue(cf_good["checks"]["dark_concept_keeps_dark_anchor"], cf_good)
            self.assertLessEqual(cf_good["model_stats"]["overall_p10_L"], 14.0)
            self.assertLessEqual(cf_good["model_stats"]["overall_median_L"], 27.0)
            self.assertLessEqual(cf_good["model_stats"]["putty_grey_share"], 0.30)

        # 5. Contract, playbook & bootstrap reflect 8.6.0-frozen
        dom = inspect_domain("boss_hd_static")
        hb = dom["hard_budgets"]
        self.assertAlmostEqual(hb["v86_dark_concept_min_share"], 0.30, places=6)
        self.assertAlmostEqual(hb["v86_dark_concept_max_p10_L"], 14.0, places=6)
        self.assertAlmostEqual(hb["v86_dark_concept_max_median_L"], 27.0, places=6)
        self.assertAlmostEqual(hb["v86_max_putty_grey_body_wash_share"], 0.30, places=6)
        self.assertEqual(hb["v86_obsidian_auto_ramp_L"], [8, 13, 18, 24])
        self.assertEqual(hb["v86_crimson_auto_ramp_L"], [12, 20, 28, 38])
        self.assertEqual(hb["v86_default_min_reduced_material_faces"], 22)
        self.assertAlmostEqual(hb["v86_extremity_focal_importance_boost"], 2.5, places=6)
        self.assertTrue(hb["v86_require_one_cad_focal_assembly_plus_slit_eyes"])
        self.assertTrue(hb["v86_require_open_side_profile_visibility"])
        self.assertIn("chalky_putty_grey_wash_out_on_dark_obsidian_concept", dom["legacy_forbidden_patterns"])
        self.assertIn("phantom_shadow_cluster_checkerboard_patches", dom["legacy_forbidden_patterns"])
        self.assertIn("wing_or_limb_occluding_head_and_chest_in_side_profile", dom["legacy_forbidden_patterns"])

        pb = read_guide("boss_hd_static")["portable_playbook"]
        self.assertIn("v9.2.0-frozen", pb)
        self.assertIn("L = [8, 13, 18, 24]", pb)
        self.assertIn("no_putty_grey_body_wash", pb)
        self.assertIn("_merge_shadow_clusters", pb)
        self.assertIn("Open Profile Visibility", pb)

        boot = get_agent_bootstrap("boss_hd_static")
        self.assertIn("v9.2.0-frozen", boot["system"])
        self.assertIn("no_putty_grey_body_wash", "\n".join(boot["non_negotiable_rules"]))

    def test_49_forge_v90_boss_traced_underlay_authored_planar(self):
        """Forge v9.2.0-frozen regression suite verifying the TRELLIS.2-Underlay + 100% Authored Clean Planar OSRS Craft architecture:
        1. `extract_raw_slice_landmarks(raw_npz_or_V, F=None, n_slices=16)` slices a raw TRELLIS.2 underlay
           (`.npz` path or `(V, F)` arrays) into horizontal bands returning accurate `z_mid`, `x_min`,
           `x_max`, `width_x`, `y_min`, `y_max`, `depth_y`, `center_x`, `center_y`, `left_reach`,
           `right_reach`, overall extents (`span_x`, `span_y`, `span_z`, `height_ph`), and top 4 dominant
           concept RGB / RS2-HSL swatches when `C_rgb` is present.
        2. `audit_boss_authored_planar_craft(bin_path, six_view_mean_iou=None)` passes a clean 100% authored
           planar boss (`sawtooth_ratio <= 0.05`, `tiny_material_island_face_share <= 0.03`, `2,000 <= tris <= 3,860`,
           `unique_osrs_colors <= 24`, `pale_area_share <= 0.12`, `0/0/0` open/non-manifold/degenerate edges,
           `main_welded_share >= 0.70`, `six_view_mean_iou >= 0.70`, plus delegated v82 checks) and rejects
           sawtooth-bleeding QEM-like meshes (`sawtooth_ratio > 0.05`), low IoU (`< 0.70`), and open edges.
        3. `linter.py` accepts `trellis2_underlay_authored_planar` workflows with `trellis_meta` / `raw_npz`
           provenance cleanly (`0` errors) and recommends `trellis2_underlay_authored_planar` in Route B lint messages.
        4. `9.2.0-frozen` version, `domains/LOCK.sha256` (10/10 OK), `domains/boss_hd_static.json`,
           `playbooks/boss_hd_static.md`, `get_agent_bootstrap`, and `fable_craft` exports all match cleanly.
        """
        import tempfile
        from pathlib import Path
        from unittest import mock

        import numpy as np

        from asset_forge import __version__
        from asset_forge.doctor import get_agent_bootstrap
        from asset_forge.fable_craft import (
            audit_boss_authored_planar_craft,
            extract_raw_slice_landmarks,
            get_fable_craft_info,
        )
        from asset_forge.fable_craft.boss_kit import Mesh, angular_loft, export_boss_bin, pack
        from asset_forge.linter import lint_workflow
        from asset_forge.registry import inspect_domain, read_guide, verify_domain_lock
        from asset_forge.workflow import create_workflow

        self.assertEqual(__version__, "9.2.0-frozen")
        _srv = _load_forge_mcp_server()
        self.assertEqual(len(_srv.TOOLS), EXPECTED_MCP_TOOL_COUNT)
        lock = verify_domain_lock()
        self.assertTrue(lock["ok"], lock)
        self.assertEqual(lock["count"], 10)

        with tempfile.TemporaryDirectory(prefix="forge_v90_planar_") as td:
            tdp = Path(td)

            # 1. `extract_raw_slice_landmarks`: synthetic boss-scale underlay .npz (570u = 3.0 PH) with asymmetric right weapon reach + 3 swatches
            m_raw = Mesh("raw_underlay")
            # Main torso from z=0..570 (x in [-70, 70], y in [-55, 55])
            spine_r = [(0.0, 0.0, float(z)) for z in np.linspace(0.0, 570.0, 20)]
            rads_r = [(70.0, 55.0) for _ in range(20)]
            angular_loft(m_raw, spine_r, rads_r, pack(40, 1, 14), n_sides=10, pulse=0.0, twist=0.0)
            # Asymmetric right weapon/wing fin extending to x = +195 at z in [320, 480]
            wing_sp = [(70.0, 0.0, 360.0), (135.0, -10.0, 410.0), (195.0, -18.0, 460.0)]
            wing_rd = [(28.0, 22.0), (24.0, 18.0), (14.0, 12.0)]
            angular_loft(m_raw, wing_sp, wing_rd, pack(1, 6, 26), n_sides=8, pulse=0.0, twist=0.0)

            V_raw, F_raw, _, _, _ = m_raw.arrays()
            fc_raw = V_raw[F_raw].mean(axis=1)
            C_rgb_raw = np.tile(np.array([0.10, 0.10, 0.12], dtype=np.float32), (len(F_raw), 1))   # dark obsidian
            C_rgb_raw[fc_raw[:, 2] > 310.0] = np.array([0.58, 0.12, 0.11], dtype=np.float32)       # deep crimson upper
            C_rgb_raw[fc_raw[:, 0] > 95.0] = np.array([0.78, 0.58, 0.16], dtype=np.float32)        # burnished gold weapon

            raw_npz_path = tdp / "work" / "raw-master.npz"
            raw_npz_path.parent.mkdir(parents=True, exist_ok=True)
            np.savez(raw_npz_path, V=V_raw, F=F_raw, C_rgb=C_rgb_raw)

            lm = extract_raw_slice_landmarks(raw_npz_path, n_slices=16)
            self.assertTrue(lm["ok"], lm)
            self.assertEqual(lm["n_slices"], 16)
            self.assertEqual(len(lm["slices"]), 16)
            self.assertAlmostEqual(lm["span_z"], 570.0, delta=2.0)
            self.assertAlmostEqual(lm["height_ph"], 3.0, delta=0.02)
            self.assertGreaterEqual(lm["span_x"], 250.0)
            self.assertGreaterEqual(lm["span_y"], 95.0)
            for sl in lm["slices"]:
                for key in (
                    "z_mid", "x_min", "x_max", "width_x",
                    "y_min", "y_max", "depth_y",
                    "center_x", "center_y", "left_reach", "right_reach",
                ):
                    self.assertIn(key, sl)
                self.assertFalse(sl["empty"], sl)
                self.assertGreater(sl["width_x"], 0.0)
                self.assertGreater(sl["depth_y"], 0.0)

            # Lower torso slice is symmetric (~70u each side); upper weapon slice reaches >= 180u on +X!
            low_sl = lm["slices"][2]
            self.assertLess(abs(low_sl["left_reach"] - low_sl["right_reach"]), 10.0)
            upper_right_max = max(sl["right_reach"] for sl in lm["slices"] if 310.0 <= sl["z_mid"] <= 485.0)
            self.assertGreaterEqual(upper_right_max, 180.0, f"Expected asymmetric right weapon reach >=180u, got {upper_right_max}")

            # Concept RGB / RS2-HSL swatches extracted from C_rgb (sorted descending by share, <= 4)
            self.assertGreaterEqual(len(lm["swatches"]), 3)
            self.assertLessEqual(len(lm["swatches"]), 4)
            self.assertGreaterEqual(lm["swatches"][0]["share"], lm["swatches"][1]["share"])
            for sw in lm["swatches"]:
                self.assertEqual(len(sw["rgb"]), 3)
                self.assertEqual(len(sw["rs2_hsl"]), 3)
                self.assertTrue(sw["hex"].startswith("#"))

            # Direct `(V, F)` call works identically without a file
            lm_arr = extract_raw_slice_landmarks(V_raw, F_raw, n_slices=16)
            self.assertTrue(lm_arr["ok"], lm_arr)
            self.assertAlmostEqual(lm_arr["height_ph"], lm["height_ph"], places=3)
            self.assertEqual(len(lm_arr["slices"]), 16)
            self.assertEqual(lm_arr["swatches"], [])

            # 2. `audit_boss_authored_planar_craft`: clean authored planar boss PASSES; sawtooth QEM-like mesh FAILS
            m_clean = Mesh("v90_authored_planar_boss")
            ctrl_sp = np.array([
                [0.0, 20.0, 0.0],
                [0.0, 15.0, 80.0],
                [0.0, 5.0, 170.0],
                [0.0, -15.0, 260.0],
                [0.0, -55.0, 340.0],
                [0.0, -110.0, 390.0],
                [0.0, -150.0, 405.0],
            ], dtype=np.float64)
            ctrl_rd = np.array([
                [62.0, 52.0],
                [72.0, 60.0],
                [96.0, 78.0],
                [112.0, 88.0],
                [78.0, 66.0],
                [50.0, 44.0],
                [28.0, 24.0],
            ], dtype=np.float64)
            n_rings = 98
            t_ctrl = np.linspace(0.0, 1.0, len(ctrl_sp))
            t_dense = np.linspace(0.0, 1.0, n_rings)
            spine_c = [
                (
                    float(np.interp(t, t_ctrl, ctrl_sp[:, 0])),
                    float(np.interp(t, t_ctrl, ctrl_sp[:, 1])),
                    float(np.interp(t, t_ctrl, ctrl_sp[:, 2])),
                )
                for t in t_dense
            ]
            rads_c = [
                (
                    float(np.interp(t, t_ctrl, ctrl_rd[:, 0])),
                    float(np.interp(t, t_ctrl, ctrl_rd[:, 1])),
                )
                for t in t_dense
            ]
            # 97 bands * 12 sides * 2 tris + 2 * 10 cap tris = 2,348 closed manifold tris on 1 welded skin!
            angular_loft(m_clean, spine_c, rads_c, pack(40, 1, 14), n_sides=12, keel_top=0.25, pulse=0.0, twist=0.04)
            V_c, F_c, _, _, _ = m_clean.arrays()
            self.assertGreaterEqual(len(F_c), 2000)
            self.assertLessEqual(len(F_c), 3860)

            # Paint cleanly strictly by horizontal ring-loop bands (ZERO sawtooth, ZERO tiny islands, <= 24 colours, pale <= 12%, >= 18 L* broad-family separation, deep oxblood L<=26)
            fc_c = V_c[F_c].mean(axis=1)
            C_clean = np.full(len(F_c), pack(0, 1, 8), dtype=np.int64)
            C_clean[(fc_c[:, 2] >= 90.0) & (fc_c[:, 2] < 190.0)] = pack(0, 1, 12)     # dark charcoal mid (L*=13.3)
            C_clean[(fc_c[:, 2] >= 190.0) & (fc_c[:, 2] < 290.0)] = pack(0, 6, 19)    # deep blood-oxblood cuirass band (Grasp L=19)
            C_clean[(fc_c[:, 2] >= 290.0) & (fc_c[:, 2] < 365.0)] = pack(0, 6, 23)    # deep blood-oxblood shoulder mantle (Yama L=23)
            C_clean[(fc_c[:, 2] >= 365.0) & (fc_c[:, 2] < 395.0)] = pack(7, 5, 44)    # burnished gold gorget/crown
            C_clean[fc_c[:, 2] >= 395.0] = pack(8, 2, 64)                             # restrained pale ivory crest (<= 12%)

            clean_bin = tdp / "boss_authored_planar.bin"
            export_boss_bin(m_clean, clean_bin, colors=C_clean)

            aud_ok = audit_boss_authored_planar_craft(clean_bin, six_view_mean_iou=0.78)
            self.assertTrue(aud_ok["ok"], aud_ok)
            self.assertLessEqual(aud_ok["sawtooth_ratio"], 0.05)
            self.assertLessEqual(aud_ok["tiny_material_island_face_share"], 0.03)
            self.assertTrue(aud_ok["checks"]["tris_in_range"])
            self.assertTrue(aud_ok["checks"]["unique_osrs_colors_ok"])
            self.assertTrue(aud_ok["checks"]["pale_area_share_ok"])
            self.assertEqual(aud_ok["open_edges"], 0)
            self.assertEqual(aud_ok["non_manifold_edges"], 0)
            self.assertEqual(aud_ok["degenerate_faces"], 0)
            self.assertGreaterEqual(aud_ok["main_welded_share"], 0.70)
            self.assertTrue(aud_ok["checks"]["six_view_mean_iou_ok"])
            self.assertTrue(aud_ok["checks"]["no_hollow_rear_cavity"])
            self.assertTrue(aud_ok["checks"]["no_sand_camouflage_mud"])
            self.assertTrue(aud_ok["checks"]["no_clashing_primary_split"])

            # Low six_view_mean_iou (< 0.70) MUST FAIL six_view_mean_iou_ok!
            aud_low_iou = audit_boss_authored_planar_craft(clean_bin, six_view_mean_iou=0.58)
            self.assertFalse(aud_low_iou["ok"], aud_low_iou)
            self.assertFalse(aud_low_iou["checks"]["six_view_mean_iou_ok"])

            # Negative: Sawtooth-bleeding QEM-like mesh (checkerboard material bleeding across interior triangles -> sawtooth > 0.05!)
            C_saw = C_clean.copy()
            for fi in range(0, len(C_saw), 2):
                C_saw[fi] = pack(1, 6, 30) if (fi % 4 == 0) else pack(7, 5, 44)
            saw_bin = tdp / "boss_qem_sawtooth.bin"
            export_boss_bin(m_clean, saw_bin, colors=C_saw)

            aud_saw = audit_boss_authored_planar_craft(saw_bin, six_view_mean_iou=0.78)
            self.assertFalse(aud_saw["ok"], aud_saw)
            self.assertFalse(aud_saw["checks"]["sawtooth_ratio_ok"], aud_saw)
            self.assertGreater(aud_saw["sawtooth_ratio"], 0.05)

            # Negative: Open edge defect (dropping 1 face from closed mesh) MUST FAIL zero_open_edges!
            aud_open = audit_boss_authored_planar_craft({"V": V_c, "F": F_c[:-1], "C": C_clean[:-1]}, six_view_mean_iou=0.78)
            self.assertFalse(aud_open["ok"], aud_open)
            self.assertFalse(aud_open["checks"]["zero_open_edges"])
            self.assertGreater(aud_open["open_edges"], 0)

            # 3. `linter.py`: accepts `trellis2_underlay_authored_planar` with `trellis_meta` / `raw_npz` provenance cleanly (0 errors)
            wf_v90 = create_workflow(
                "boss_hd_static",
                "Sunken Bellwarden",
                workspace_dir=tdp / "wf_v90",
                theme_world="sunken_cathedral",
                creativity=8,
                generator="trellis2_underlay_authored_planar",
            )
            wf_v90["config"]["route"] = "trellis2_underlay_authored_planar"
            wf_v90["process_log"] = {
                "blockout_tournament": {
                    "candidates": [f"b{i}" for i in range(1, 13)],
                    "blind_votes": [{"match": "m1", "j1": "A", "j2": "B"}],
                    "winner": "b1",
                    "judged_at_gameplay_scale": True,
                    "neutral_or_silhouette_control": True,
                    "real_confirmation": {"peers": ["Yama", "Sol Heredit", "Araxxor"], "passed": True},
                    "concept_reblock": {"variants": ["v1", "v2", "v3"], "winner": "v2"},
                    "timestamp": "2026-12-11T08:00:00Z",
                },
                "rounds": [
                    {"round_id": f"r{i:02d}", "summary": f"Authored planar trace round {i}", "timestamp": f"2026-12-11T09:{i:02d}:00Z"}
                    for i in range(1, 9)
                ],
            }
            with mock.patch("asset_forge.paths.is_strict_isolation", return_value=False), mock.patch(
                "asset_forge.fable_craft.trellis_route_b.discover_trellis_runtime",
                return_value={"ok": True, "python_exe": "python", "has_hf_token": True, "space": "microsoft/TRELLIS.2", "strict_isolation": False},
            ):
                # Without trellis_meta/raw_npz -> fails with missing-route-b-trellis2-receipt mentioning trellis2_underlay_authored_planar
                l_no_rec = lint_workflow(wf_v90, enforce_process_gates=True)
                self.assertFalse(l_no_rec["ok"], l_no_rec)
                rec_errs = [e for e in l_no_rec["errors"] if e["rule"] == "missing-route-b-trellis2-receipt"]
                self.assertTrue(rec_errs, l_no_rec)
                self.assertIn("trellis2_underlay_authored_planar", rec_errs[0]["message"])

                # With trellis_meta (raw_npz underlay provenance) -> 0 errors!
                wf_v90["trellis_meta"] = {
                    "space": "microsoft/TRELLIS.2",
                    "out_glb": "work/vesper_raw.glb",
                    "raw_npz": "work/raw-master.npz",
                    "route": "trellis2_underlay_authored_planar",
                }
                l_ok = lint_workflow(wf_v90, enforce_process_gates=True, enforce_strong_rounds=True)
                self.assertTrue(l_ok["ok"], l_ok)
                self.assertEqual(l_ok["error_count"], 0)

                # With config.raw_npz alone (no trellis_meta dict) -> also 0 errors!
                wf_v90_raw = dict(wf_v90)
                wf_v90_raw.pop("trellis_meta", None)
                wf_v90_raw["config"] = dict(wf_v90["config"], raw_npz="work/raw-master.npz")
                l_raw_ok = lint_workflow(wf_v90_raw, enforce_process_gates=True)
                self.assertTrue(l_raw_ok["ok"], l_raw_ok)
                self.assertEqual(l_raw_ok["error_count"], 0)

        # 4. Contract, playbook, bootstrap & fable_craft exports reflect 9.2.0-frozen
        dom = inspect_domain("boss_hd_static")
        hb = dom["hard_budgets"]
        self.assertEqual(hb["primary_route"], "trellis2_underlay_authored_planar")
        self.assertAlmostEqual(hb["v90_authored_planar_max_sawtooth"], 0.05, places=6)
        self.assertAlmostEqual(hb["v90_authored_planar_max_tiny_island_share"], 0.03, places=6)
        self.assertAlmostEqual(hb["v90_min_underlay_six_view_iou"], 0.70, places=6)
        self.assertIn("trellis2_underlay_authored_planar", dom["source_split"]["allowed_generators"])
        self.assertIn("raw_qem_decimated_trellis_final_boss_mesh", dom["legacy_forbidden_patterns"])

        pb = read_guide("boss_hd_static")["portable_playbook"]
        self.assertIn("v9.2.0-frozen", pb)
        self.assertIn("extract_raw_slice_landmarks", pb)
        self.assertIn("audit_boss_authored_planar_craft", pb)
        self.assertIn("trellis2_underlay_authored_planar", pb)
        self.assertIn("sawtooth_ratio <= 0.05", pb)
        self.assertIn("NEVER Ship Raw QEM-Decimated TRELLIS Triangles", pb)

        boot = get_agent_bootstrap("boss_hd_static")
        self.assertIn("v9.2.0-frozen", boot["system"])
        self.assertIn("extract_raw_slice_landmarks", "\n".join(boot["non_negotiable_rules"]))
        self.assertIn("audit_boss_authored_planar_craft", "\n".join(boot["non_negotiable_rules"]))

        fc_info = get_fable_craft_info()
        self.assertIn("extract_raw_slice_landmarks", fc_info["modules"]["asset_forge.fable_craft.trellis_route_b"]["exports"])
        self.assertIn("audit_boss_authored_planar_craft", fc_info["modules"]["asset_forge.fable_craft.boss_kit"]["exports"])

    def test_50_forge_v91_boss_stepped_limbs_crimson_and_band_contrast(self):
        """Forge v9.2.0-frozen regression suite closing the 4 Wave v16 authored-planar boss craft gaps:
        1. `build_splayed_claw_foot`, `build_stepped_segmented_limb`, and `build_boss_ornate_shackle_and_chain`
           produce closed 0-open-edge / 0-non-manifold / 0-degenerate manifold meshes on the OSRS integer
           lattice with valid OSRS colours and crisp fold angles (`over40_share >= 0.24`, `hard_over_firm >= 1.10`).
        2. `audit_boss_authored_planar_craft` enforces all 4 new v9.1.0 craft gates:
           - rejects `< 12 L*` muddy grey-on-grey separation (`material_band_contrast_ge_12_Lstar == False`),
           - rejects bright tomato-red `L=46` shell (`no_bright_tomato_red_wash == False`),
           - rejects stray white seam slivers (`no_white_seam_slivers == False`),
           - rejects smooth unsegmented Play-Doh tubes / missing dark creases (`crisp_fold_articulation_ok == False`),
           while PASSING a crisp dark-obsidian + deep-crimson + antique-bronze + ivory authored boss!
        3. `9.2.0-frozen` version, `domains/LOCK.sha256` (10/10 OK), `domains/boss_hd_static.json` (`v91_*`),
           `playbooks/boss_hd_static.md`, `get_agent_bootstrap`, and `fable_craft` exports all match cleanly.
        """
        import collections
        import tempfile
        from pathlib import Path

        import numpy as np

        from asset_forge import __version__
        from asset_forge.doctor import get_agent_bootstrap
        from asset_forge.fable_craft import (
            audit_boss_authored_planar_craft,
            audit_boss_folds,
            build_boss_ornate_shackle_and_chain,
            build_splayed_claw_foot,
            build_stepped_segmented_limb,
            get_fable_craft_info,
        )
        from asset_forge.fable_craft.boss_kit import Mesh, angular_loft, export_boss_bin, pack
        from asset_forge.registry import inspect_domain, read_guide, verify_domain_lock

        self.assertEqual(__version__, "9.2.0-frozen")
        _srv = _load_forge_mcp_server()
        self.assertEqual(len(_srv.TOOLS), EXPECTED_MCP_TOOL_COUNT)
        lock = verify_domain_lock()
        self.assertTrue(lock["ok"], lock)
        self.assertEqual(lock["count"], 10)

        def _assert_closed_manifold_and_crisp(mesh_obj: Mesh, label: str, *, expect_z0: bool = False) -> None:
            V_m, F_m, C_m, _, _ = mesh_obj.arrays()
            self.assertGreater(len(F_m), 40, label)
            self.assertTrue(((C_m >= 0) & (C_m <= 65535)).all(), f"{label} invalid OSRS HSL colors")
            Vq = np.rint(V_m).astype(np.int64)
            _, inv = np.unique(Vq, axis=0, return_inverse=True)
            Fw = inv.reshape(-1)[F_m]
            tri_q = Vq[F_m].astype(np.float64)
            area_q = 0.5 * np.linalg.norm(np.cross(tri_q[:, 1] - tri_q[:, 0], tri_q[:, 2] - tri_q[:, 0]), axis=1)
            dup = (Fw[:, 0] == Fw[:, 1]) | (Fw[:, 1] == Fw[:, 2]) | (Fw[:, 2] == Fw[:, 0])
            degen = int((dup | (area_q <= 1e-6)).sum())
            ec: dict[tuple[int, int], int] = collections.defaultdict(int)
            for fi, f in enumerate(Fw):
                if dup[fi]:
                    continue
                for ei in range(3):
                    a, b = int(f[ei]), int(f[(ei + 1) % 3])
                    ec[(a, b) if a < b else (b, a)] += 1
            open_e = sum(1 for v in ec.values() if v == 1)
            nonman_e = sum(1 for v in ec.values() if v > 2)
            self.assertEqual(open_e, 0, f"{label} had {open_e} open edges")
            self.assertEqual(nonman_e, 0, f"{label} had {nonman_e} non-manifold edges")
            self.assertEqual(degen, 0, f"{label} had {degen} degenerate faces")
            if expect_z0:
                self.assertAlmostEqual(float(V_m[:, 2].min()), 0.0, delta=0.5, msg=f"{label} not grounded at z=0")
            fa = audit_boss_folds(V_m, F_m)
            self.assertGreaterEqual(fa["over40_share"], 0.24, f"{label} folds too soft: {fa}")
            self.assertGreaterEqual(fa["hard_over_firm"], 1.10, f"{label} hard/firm too low: {fa}")

        # 1. Verify all 3 new Forge v9.1.0 geometry builders
        m_foot = Mesh("v91_foot")
        res_foot = build_splayed_claw_foot(
            m_foot,
            ankle_pos=(0.0, 0.0, 34.0),
            forward_dir=(0.0, -1.0, 0.0),
            foot_radius=42.0,
            dark_ramp=((40, 1, 8), (40, 1, 12), (40, 1, 18), (40, 1, 24)),
            claw_ramp=((8, 2, 54), (8, 2, 62), (8, 2, 68)),
            n_toes=3,
        )
        self.assertTrue(res_foot["ok"], res_foot)
        self.assertEqual(res_foot["n_toes"], 3)
        self.assertAlmostEqual(res_foot["min_z"], 0.0, delta=0.5)
        _assert_closed_manifold_and_crisp(m_foot, "build_splayed_claw_foot", expect_z0=True)

        m_limb = Mesh("v91_limb")
        res_limb = build_stepped_segmented_limb(
            m_limb,
            joints=[(85.0, 5.0, 260.0), (98.0, -24.0, 145.0), (88.0, -10.0, 34.0)],
            radii=[34.0, 26.0, 20.0],
            main_ramp=((40, 1, 10), (40, 1, 15), (40, 1, 20), (40, 1, 26)),
            crevice_col=(40, 1, 8),
            cuff_ramp=((7, 5, 22), (7, 5, 32), (7, 5, 42)),
            claw_ramp=((8, 2, 54), (8, 2, 62), (8, 2, 68)),
            n_sides=6,
            add_foot=True,
        )
        self.assertTrue(res_limb["ok"], res_limb)
        self.assertEqual(res_limb["segment_count"], 2)
        self.assertGreaterEqual(res_limb["knuckle_count"], 1)
        self.assertGreaterEqual(res_limb["cuff_count"], 1)
        self.assertIsNotNone(res_limb["foot"])
        # Verify caller-supplied radii were honored (NOT inflated to 50u!)
        self.assertAlmostEqual(res_limb["segments"][0]["r0"], 34.0, delta=0.1)
        self.assertAlmostEqual(res_limb["segments"][0]["flared_lip_r"], 34.0 * 1.12, delta=0.2)
        _assert_closed_manifold_and_crisp(m_limb, "build_stepped_segmented_limb", expect_z0=True)

        m_shackle = Mesh("v91_shackle")
        res_shackle = build_boss_ornate_shackle_and_chain(
            m_shackle,
            center=(160.0, -60.0, 280.0),
            axis=(0.0, 0.0, 1.0),
            radius=70.0,
            bronze_ramp=((7, 5, 22), (7, 5, 32), (7, 5, 42), (7, 5, 52)),
            iron_ramp=((40, 1, 8), (40, 1, 14), (40, 1, 20), (40, 1, 26)),
            n_links=6,
            chain_drop=220.0,
        )
        self.assertTrue(res_shackle["ok"], res_shackle)
        self.assertEqual(res_shackle["n_links"], 6)
        self.assertGreater(res_shackle["collar_tris"], 120)
        self.assertGreater(res_shackle["chain_tris"], 200)
        _assert_closed_manifold_and_crisp(m_shackle, "build_boss_ornate_shackle_and_chain", expect_z0=False)

        # 2. Verify all 4 new v9.1.0 checks in `audit_boss_authored_planar_craft`
        with tempfile.TemporaryDirectory(prefix="forge_v91_craft_") as td:
            tdp = Path(td)

            # Build a crisp 2,348-tri welded authored planar boss body
            m_boss = Mesh("v91_boss_body")
            ctrl_sp = np.array([
                [0.0, 20.0, 0.0],
                [0.0, 15.0, 80.0],
                [0.0, 5.0, 170.0],
                [0.0, -15.0, 260.0],
                [0.0, -55.0, 340.0],
                [0.0, -110.0, 390.0],
                [0.0, -150.0, 405.0],
            ], dtype=np.float64)
            ctrl_rd = np.array([
                [62.0, 52.0],
                [72.0, 60.0],
                [96.0, 78.0],
                [112.0, 88.0],
                [78.0, 66.0],
                [50.0, 44.0],
                [28.0, 24.0],
            ], dtype=np.float64)
            t_ctrl = np.linspace(0.0, 1.0, len(ctrl_sp))
            t_dense = np.linspace(0.0, 1.0, 98)
            spine_b = [
                (
                    float(np.interp(t, t_ctrl, ctrl_sp[:, 0])),
                    float(np.interp(t, t_ctrl, ctrl_sp[:, 1])),
                    float(np.interp(t, t_ctrl, ctrl_sp[:, 2])),
                )
                for t in t_dense
            ]
            rads_b = [
                (
                    float(np.interp(t, t_ctrl, ctrl_rd[:, 0])),
                    float(np.interp(t, t_ctrl, ctrl_rd[:, 1])),
                )
                for t in t_dense
            ]
            angular_loft(m_boss, spine_b, rads_b, pack(40, 1, 10), n_sides=12, keel_top=0.25, pulse=0.0, twist=0.04)
            V_b, F_b, _, _, _ = m_boss.arrays()
            fc_b = V_b[F_b].mean(axis=1)

            # PASS fixture: Dark charcoal (L=8..12) + deep blood-oxblood (L=19..23, median <= 26)
            # + antique bronze (L=42) + restrained ivory crest (L=64, <= 12%)
            C_good = np.full(len(F_b), pack(0, 1, 8), dtype=np.int64)
            C_good[(fc_b[:, 2] >= 65.0) & (fc_b[:, 2] < 185.0)] = pack(0, 1, 12)      # dark charcoal body
            C_good[(fc_b[:, 2] >= 185.0) & (fc_b[:, 2] < 290.0)] = pack(0, 6, 19)     # deep blood-oxblood shell (Grasp L=19)
            C_good[(fc_b[:, 2] >= 290.0) & (fc_b[:, 2] < 355.0)] = pack(0, 6, 23)     # deep blood-oxblood ridge (Yama L=23)
            C_good[(fc_b[:, 2] >= 355.0) & (fc_b[:, 2] < 395.0)] = pack(7, 5, 42)     # antique bronze shackle/gorget
            C_good[fc_b[:, 2] >= 395.0] = pack(8, 2, 64)                              # ivory claws/crest (<= 12%)

            good_bin = tdp / "boss_v91_good.bin"
            export_boss_bin(m_boss, good_bin, colors=C_good)
            aud_good = audit_boss_authored_planar_craft(good_bin, six_view_mean_iou=0.78)
            self.assertTrue(aud_good["ok"], aud_good)
            self.assertTrue(aud_good["checks"]["material_band_contrast_ge_12_Lstar"], aud_good)
            self.assertGreaterEqual(aud_good["material_band_delta_Lstar"], 12.0)
            self.assertTrue(aud_good["checks"]["no_bright_tomato_red_wash"], aud_good)
            self.assertTrue(aud_good["checks"]["no_white_seam_slivers"], aud_good)
            self.assertTrue(aud_good["checks"]["crisp_fold_articulation_ok"], aud_good)

            # FAIL (a): Muddy grey-on-grey (< 12 L* separation across all broad material families!)
            C_mud = np.full(len(F_b), pack(40, 1, 24), dtype=np.int64)
            C_mud[(fc_b[:, 2] >= 180.0) & (fc_b[:, 2] < 365.0)] = pack(0, 0, 24)      # flat grey-on-grey mud
            C_mud[fc_b[:, 2] < 45.0] = pack(0, 0, 20)                                 # flat dark grey base
            C_mud[fc_b[:, 2] >= 365.0] = pack(40, 1, 26)                              # flat grey cap (still grey_dark)
            mud_bin = tdp / "boss_v91_mud_grey.bin"
            export_boss_bin(m_boss, mud_bin, colors=C_mud)
            aud_mud = audit_boss_authored_planar_craft(mud_bin, six_view_mean_iou=0.78)
            self.assertFalse(aud_mud["ok"], aud_mud)
            self.assertFalse(aud_mud["checks"]["material_band_contrast_ge_12_Lstar"], aud_mud)
            self.assertLess(aud_mud["material_band_delta_Lstar"], 12.0)

            # FAIL (b): Bright plastic tomato-red L=46 shell covering > 18% surface area!
            C_tomato = C_good.copy()
            C_tomato[(fc_b[:, 2] >= 185.0) & (fc_b[:, 2] < 355.0)] = pack(1, 6, 46)
            tomato_bin = tdp / "boss_v91_tomato_red.bin"
            export_boss_bin(m_boss, tomato_bin, colors=C_tomato)
            aud_tomato = audit_boss_authored_planar_craft(tomato_bin, six_view_mean_iou=0.78)
            self.assertFalse(aud_tomato["ok"], aud_tomato)
            self.assertFalse(aud_tomato["checks"]["no_bright_tomato_red_wash"], aud_tomato)
            self.assertGreater(aud_tomato["sat_red_area_share"], 0.18)
            self.assertGreater(aud_tomato["sat_red_median_L"], 32.0)

            # FAIL (c): Stray isolated near-white seam slivers (S<=1, L>=75 in < 6-face islands, > 0.5% face share)!
            C_sliver = C_good.copy()
            # Paint 18 isolated 1-face near-white seam slivers spaced well apart along the crimson band
            crim_idx = np.nonzero((fc_b[:, 2] >= 185.0) & (fc_b[:, 2] < 355.0))[0]
            for si in range(0, min(len(crim_idx), 18 * 17), 17):
                C_sliver[crim_idx[si]] = pack(0, 0, 88)
            sliver_bin = tdp / "boss_v91_white_slivers.bin"
            export_boss_bin(m_boss, sliver_bin, colors=C_sliver)
            aud_sliver = audit_boss_authored_planar_craft(sliver_bin, six_view_mean_iou=0.78)
            self.assertFalse(aud_sliver["ok"], aud_sliver)
            self.assertFalse(aud_sliver["checks"]["no_white_seam_slivers"], aud_sliver)
            self.assertGreater(aud_sliver["white_seam_sliver_face_share"], 0.005)

            # FAIL (d): Smooth unsegmented Play-Doh cylinder (24-sided smooth tube -> over40_share << 0.24!)
            m_tube = Mesh("v91_smooth_tube")
            tube_rings = []
            for zi in range(50):
                z = zi * 8.5
                ang_ring = [
                    (70.0 * np.cos(2.0 * np.pi * k / 24), 70.0 * np.sin(2.0 * np.pi * k / 24), z)
                    for k in range(24)
                ]
                tube_rings.append(m_tube.vs(ang_ring))
            m_tube.loft(tube_rings, pack(40, 1, 10), ("axis", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0)), close=True, cap0=pack(40, 1, 10), cap1=pack(40, 1, 10))
            V_t, F_t, _, _, _ = m_tube.arrays()
            fc_t = V_t[F_t].mean(axis=1)
            C_tube = np.where(fc_t[:, 2] < 210.0, pack(40, 1, 10), pack(1, 6, 26)).astype(np.int64)
            aud_tube = audit_boss_authored_planar_craft({"V": V_t, "F": F_t, "C": C_tube}, six_view_mean_iou=0.78)
            self.assertFalse(aud_tube["ok"], aud_tube)
            self.assertFalse(aud_tube["checks"]["crisp_fold_articulation_ok"], aud_tube)
            self.assertLess(aud_tube["over40_fold_share"], 0.24)

        # 3. Contract, playbook, bootstrap & fable_craft exports reflect 9.2.0-frozen
        dom = inspect_domain("boss_hd_static")
        hb = dom["hard_budgets"]
        self.assertAlmostEqual(hb["v91_min_material_band_delta_Lstar"], 12.0, places=6)
        self.assertAlmostEqual(hb["v91_max_bright_red_area_share"], 0.18, places=6)
        self.assertAlmostEqual(hb["v91_max_sat_red_median_L"], 32.0, places=6)
        self.assertAlmostEqual(hb["v91_max_white_seam_sliver_face_share"], 0.005, places=6)
        self.assertAlmostEqual(hb["v91_min_over40_fold_share"], 0.24, places=6)
        self.assertAlmostEqual(hb["v91_max_crevice_p10_L"], 16.0, places=6)
        self.assertIn("low_contrast_grey_on_grey_material_bands_below_12_Lstar", dom["legacy_forbidden_patterns"])
        self.assertIn("over_saturated_bright_tomato_red_smooth_cone_shell", dom["legacy_forbidden_patterns"])

        pb = read_guide("boss_hd_static")["portable_playbook"]
        self.assertIn("v9.2.0-frozen", pb)
        self.assertIn("build_stepped_segmented_limb", pb)
        self.assertIn("build_splayed_claw_foot", pb)
        self.assertIn("build_boss_ornate_shackle_and_chain", pb)
        self.assertIn("material_band_contrast_ge_12_Lstar", pb)
        self.assertIn("no_bright_tomato_red_wash", pb)
        self.assertIn("no_white_seam_slivers", pb)
        self.assertIn("crisp_fold_articulation_ok", pb)

        boot = get_agent_bootstrap("boss_hd_static")
        self.assertIn("v9.2.0-frozen", boot["system"])
        rules_txt = "\n".join(boot["non_negotiable_rules"])
        self.assertIn("build_stepped_segmented_limb", rules_txt)
        self.assertIn("build_splayed_claw_foot", rules_txt)
        self.assertIn("build_boss_ornate_shackle_and_chain", rules_txt)
        self.assertIn("material_band_contrast_ge_12_Lstar", rules_txt)

        fc_info = get_fable_craft_info()
        boss_exports = fc_info["modules"]["asset_forge.fable_craft.boss_kit"]["exports"]
        self.assertIn("build_splayed_claw_foot", boss_exports)
        self.assertIn("build_stepped_segmented_limb", boss_exports)
        self.assertIn("build_boss_ornate_shackle_and_chain", boss_exports)

    def test_51_forge_v92_boss_family_cohesion_framed_wing_and_deep_oxblood(self):
        """Forge v9.2.0-frozen regression suite closing the Wave v17 (Ossuary Kite) forensic root causes:
        1. `build_boss_framed_wing` produces a closed 0/0/0 manifold Yama-grade framed wing with
           distinct dark skeletal bone spars (`bone_ramp`) + deep double-sided taut membrane panels
           (`membrane_ramp`) and crisp fold articulation.
        2. Upgraded `build_boss_cad_asymmetric_claw_or_weapon(kind='claw')` produces a closed 0/0/0
           manifold open-V-gap hinged crusher pincer with armored carpal cuff, distinct arched upper
           beak & open lower mandible (`open_v_gap_u > 40`), and serrated pale-ivory inner teeth.
        3. `audit_boss_authored_planar_craft`:
           - PASSES a Grasp-style deep-oxblood (`H=0, S=6, L=19`) + near-black charcoal (`H=0, S=2, L=7`)
             + bronze/gold (`H=7, S=4, L=32`) + ivory (`H=8, S=2, L=60`) clean-region mesh (including
             separate-shell wings/props at `main_welded_share >= 0.65`, `major_family_Lstar_span >= 18`,
             `cross_family_edge_share <= 0.16`, `tiny_family_component_face_share <= 0.08`,
             `sat_red_median_L <= 26.0`, `no_slate_blue_body_drift == True`),
           - FAILS a Wave-v17-style red/slate-blue zebra-striped mesh (`cross_family_edge_share > 0.16`,
             `sat_red_median_L == 32.0 > 26.0`, `slate_blue_midtone_area_share > 0.30`) on ALL 3
             new/tightened checks (`no_cross_family_camouflage`, `no_bright_tomato_red_wash`,
             `no_slate_blue_body_drift`).
        4. `9.2.0-frozen` version, `domains/LOCK.sha256` (10/10 OK), `domains/boss_hd_static.json` (`v92_*`),
           `playbooks/boss_hd_static.md`, `get_agent_bootstrap`, and `fable_craft` exports all match cleanly.
        """
        import collections
        import tempfile
        from pathlib import Path

        import numpy as np

        from asset_forge import __version__
        from asset_forge.doctor import get_agent_bootstrap
        from asset_forge.fable_craft import (
            audit_boss_authored_planar_craft,
            audit_boss_folds,
            build_boss_cad_asymmetric_claw_or_weapon,
            build_boss_framed_wing,
            get_fable_craft_info,
        )
        from asset_forge.fable_craft.boss_kit import Mesh, angular_loft, export_boss_bin, pack
        from asset_forge.registry import inspect_domain, read_guide, verify_domain_lock

        self.assertEqual(__version__, "9.2.0-frozen")
        _srv = _load_forge_mcp_server()
        self.assertEqual(len(_srv.TOOLS), EXPECTED_MCP_TOOL_COUNT)
        lock = verify_domain_lock()
        self.assertTrue(lock["ok"], lock)
        self.assertEqual(lock["count"], 10)

        def _assert_closed_manifold_0_0_0(mesh_obj: Mesh, label: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
            V_m, F_m, C_m, _, _ = mesh_obj.arrays()
            self.assertGreater(len(F_m), 60, label)
            self.assertTrue(((C_m >= 0) & (C_m <= 65535)).all(), f"{label} invalid OSRS HSL colors")
            Vq = np.rint(V_m).astype(np.int64)
            _, inv = np.unique(Vq, axis=0, return_inverse=True)
            Fw = inv.reshape(-1)[F_m]
            tri_q = Vq[F_m].astype(np.float64)
            area_q = 0.5 * np.linalg.norm(np.cross(tri_q[:, 1] - tri_q[:, 0], tri_q[:, 2] - tri_q[:, 0]), axis=1)
            dup = (Fw[:, 0] == Fw[:, 1]) | (Fw[:, 1] == Fw[:, 2]) | (Fw[:, 2] == Fw[:, 0])
            degen = int((dup | (area_q <= 1e-6)).sum())
            ec: dict[tuple[int, int], int] = collections.defaultdict(int)
            for fi, f in enumerate(Fw):
                if dup[fi]:
                    continue
                for ei in range(3):
                    a, b = int(f[ei]), int(f[(ei + 1) % 3])
                    ec[(a, b) if a < b else (b, a)] += 1
            open_e = sum(1 for v in ec.values() if v == 1)
            nonman_e = sum(1 for v in ec.values() if v > 2)
            self.assertEqual(open_e, 0, f"{label} had {open_e} open edges")
            self.assertEqual(nonman_e, 0, f"{label} had {nonman_e} non-manifold edges")
            self.assertEqual(degen, 0, f"{label} had {degen} degenerate faces")
            fa = audit_boss_folds(V_m, F_m)
            self.assertGreaterEqual(fa["over40_share"], 0.24, f"{label} folds too soft: {fa}")
            self.assertGreaterEqual(fa["hard_over_firm"], 1.10, f"{label} hard/firm too low: {fa}")
            return V_m, F_m, C_m

        # 1. Verify `build_boss_framed_wing` (0/0/0 closed manifold + distinct bone spars & deep membrane)
        m_wing = Mesh("v92_wing")
        bone_ramp = ((0, 1, 7), (0, 1, 12), (0, 1, 17), (0, 1, 22))
        mem_ramp = ((0, 6, 12), (0, 6, 17), (0, 6, 21), (0, 6, 24))
        res_wing = build_boss_framed_wing(
            m_wing,
            shoulder=(70.0, 20.0, 320.0),
            elbow=(175.0, 65.0, 410.0),
            wrist=(275.0, 30.0, 465.0),
            finger_tips=[
                (440.0, -10.0, 485.0),
                (420.0, 35.0, 360.0),
                (350.0, 55.0, 250.0),
                (235.0, 50.0, 190.0),
            ],
            bone_ramp=bone_ramp,
            membrane_ramp=mem_ramp,
            spar_radius=18.0,
            membrane_thickness=6.0,
        )
        self.assertTrue(res_wing["ok"], res_wing)
        self.assertGreater(res_wing["bone_tris"], 120, res_wing)
        self.assertGreater(res_wing["membrane_tris"], 80, res_wing)
        self.assertEqual(res_wing["n_fingers"], 4)
        self.assertEqual(res_wing["n_panels"], 4)
        _, _, C_wing = _assert_closed_manifold_0_0_0(m_wing, "build_boss_framed_wing")
        bone_set = {pack(*t) for t in bone_ramp}
        mem_set = {pack(*t) for t in mem_ramp}
        self.assertGreater(int(np.isin(C_wing, list(bone_set)).sum()), 120)
        self.assertGreater(int(np.isin(C_wing, list(mem_set)).sum()), 80)

        # 2. Verify upgraded `build_boss_cad_asymmetric_claw_or_weapon(kind='claw')` (0/0/0 open-V pincer + teeth)
        m_claw = Mesh("v92_claw")
        claw_body = ((0, 6, 10), (0, 6, 16), (0, 6, 20), (0, 6, 24))
        claw_ivory = ((8, 2, 48), (8, 2, 56), (8, 2, 62), (8, 2, 66))
        res_claw = build_boss_cad_asymmetric_claw_or_weapon(
            m_claw,
            wrist_pos=(180.0, -120.0, 220.0),
            forward_dir=(0.45, -0.88, -0.10),
            up_dir=(0.0, 0.0, 1.0),
            scale=1.0,
            body_ramp=claw_body,
            pale_ramp=claw_ivory,
            kind="claw",
            teeth=True,
        )
        self.assertTrue(res_claw["ok"], res_claw)
        self.assertEqual(res_claw["kind"], "claw")
        self.assertGreater(res_claw["upper_jaw_tris"], 30, res_claw)
        self.assertGreater(res_claw["lower_jaw_tris"], 20, res_claw)
        self.assertGreater(res_claw["teeth_tris"], 20, res_claw)
        self.assertGreater(res_claw["open_v_gap_u"], 40.0, res_claw)
        _, _, C_claw = _assert_closed_manifold_0_0_0(m_claw, "build_boss_cad_asymmetric_claw_or_weapon(claw)")
        claw_parts = set(m_claw.arrays()[4])
        self.assertIn("claw_upper_jaw", claw_parts)
        self.assertIn("claw_lower_jaw", claw_parts)
        self.assertIn("claw_upper_teeth", claw_parts)
        self.assertIn("claw_lower_teeth", claw_parts)
        ivory_set = {pack(*t) for t in claw_ivory}
        self.assertGreater(int(np.isin(C_claw, list(ivory_set)).sum()), 20)

        # 3. Verify `audit_boss_authored_planar_craft` (Grasp-style PASS vs Wave-v17-style multi-FAIL)
        with tempfile.TemporaryDirectory(prefix="forge_v92_craft_") as td:
            tdp = Path(td)

            # Build a crisp 2,348-tri welded authored planar boss body
            m_body = Mesh("v92_boss_body")
            ctrl_sp = np.array([
                [0.0, 20.0, 0.0],
                [0.0, 15.0, 80.0],
                [0.0, 5.0, 170.0],
                [0.0, -15.0, 260.0],
                [0.0, -55.0, 340.0],
                [0.0, -110.0, 390.0],
                [0.0, -150.0, 405.0],
            ], dtype=np.float64)
            ctrl_rd = np.array([
                [62.0, 52.0],
                [72.0, 60.0],
                [96.0, 78.0],
                [112.0, 88.0],
                [78.0, 66.0],
                [50.0, 44.0],
                [28.0, 24.0],
            ], dtype=np.float64)
            t_ctrl = np.linspace(0.0, 1.0, len(ctrl_sp))
            t_dense = np.linspace(0.0, 1.0, 98)
            spine_b = [
                (
                    float(np.interp(t, t_ctrl, ctrl_sp[:, 0])),
                    float(np.interp(t, t_ctrl, ctrl_sp[:, 1])),
                    float(np.interp(t, t_ctrl, ctrl_sp[:, 2])),
                )
                for t in t_dense
            ]
            rads_b = [
                (
                    float(np.interp(t, t_ctrl, ctrl_rd[:, 0])),
                    float(np.interp(t, t_ctrl, ctrl_rd[:, 1])),
                )
                for t in t_dense
            ]
            angular_loft(m_body, spine_b, rads_b, pack(0, 2, 7), n_sides=12, keel_top=0.25, pulse=0.0, twist=0.04)
            V_b, F_b, _, _, _ = m_body.arrays()
            fc_b = V_b[F_b].mean(axis=1)

            # PASS fixture: Grasp-style deep-oxblood (0,6,19) + near-black charcoal (0,2,7)
            # + bronze/gold (7,4,32) + ivory (8,2,60) in clean anatomical regions!
            C_grasp = np.full(len(F_b), pack(0, 2, 7), dtype=np.int64)                # near-black charcoal base
            C_grasp[(fc_b[:, 2] >= 120.0) & (fc_b[:, 2] < 320.0)] = pack(0, 6, 19)    # Grasp deep-oxblood torso/carapace
            C_grasp[(fc_b[:, 2] >= 320.0) & (fc_b[:, 2] < 385.0)] = pack(7, 4, 32)    # antique bronze/gold gorget
            C_grasp[fc_b[:, 2] >= 385.0] = pack(8, 2, 60)                             # crisp ivory claws/crest (<= 12%)

            grasp_bin = tdp / "boss_v92_grasp_clean.bin"
            export_boss_bin(m_body, grasp_bin, colors=C_grasp)
            aud_grasp = audit_boss_authored_planar_craft(grasp_bin, six_view_mean_iou=0.78)
            self.assertTrue(aud_grasp["ok"], aud_grasp)
            self.assertGreaterEqual(aud_grasp["major_family_Lstar_span"], 18.0, aud_grasp)
            self.assertLessEqual(aud_grasp["min_major_family_Lstar"], 18.0, aud_grasp)
            self.assertTrue(aud_grasp["checks"]["material_band_contrast_ge_12_Lstar"], aud_grasp)
            self.assertLessEqual(aud_grasp["cross_family_edge_share"], 0.16, aud_grasp)
            self.assertLessEqual(aud_grasp["tiny_family_component_face_share"], 0.08, aud_grasp)
            self.assertTrue(aud_grasp["checks"]["no_cross_family_camouflage"], aud_grasp)
            self.assertLessEqual(aud_grasp["sat_red_median_L"], 26.0, aud_grasp)
            self.assertTrue(aud_grasp["checks"]["no_bright_tomato_red_wash"], aud_grasp)
            self.assertEqual(aud_grasp["slate_blue_midtone_area_share"], 0.0, aud_grasp)
            self.assertTrue(aud_grasp["checks"]["no_slate_blue_body_drift"], aud_grasp)
            self.assertAlmostEqual(aud_grasp["thresholds"]["min_main_welded_share"], 0.65, places=6)

            # Also verify separate-shell symmetric framed wings + claw assembly at ~66-69% main_welded_share PASSES (testing lowered 0.65 floor)!
            m_assembled = Mesh("v92_assembled")
            angular_loft(m_assembled, spine_b, rads_b, pack(0, 2, 7), n_sides=12, keel_top=0.25, pulse=0.0, twist=0.04)
            for fi_a in range(len(m_assembled.F)):
                m_assembled.C[fi_a] = int(C_grasp[fi_a])
            for side_s, pref in ((1.0, "r_wing"), (-1.0, "l_wing")):
                build_boss_framed_wing(
                    m_assembled,
                    shoulder=(side_s * 70.0, 20.0, 290.0),
                    elbow=(side_s * 170.0, 60.0, 370.0),
                    wrist=(side_s * 260.0, 25.0, 420.0),
                    finger_tips=[
                        (side_s * 400.0, -5.0, 440.0),
                        (side_s * 380.0, 35.0, 320.0),
                        (side_s * 300.0, 50.0, 220.0),
                    ],
                    bone_ramp=((0, 2, 7), (0, 2, 10), (0, 1, 14)),
                    membrane_ramp=((0, 6, 14), (0, 6, 19), (0, 6, 22)),
                    spar_radius=18.0,
                    membrane_thickness=6.0,
                    part_prefix=pref,
                )
            build_boss_cad_asymmetric_claw_or_weapon(
                m_assembled,
                wrist_pos=(110.0, -110.0, 240.0),
                forward_dir=(0.40, -0.90, -0.10),
                scale=0.80,
                body_ramp=((0, 6, 12), (0, 6, 18), (0, 6, 22)),
                pale_ramp=((8, 2, 48), (8, 2, 56), (8, 2, 60)),
                kind="claw",
                part_prefix="r_claw",
            )
            asm_bin = tdp / "boss_v92_assembled.bin"
            export_boss_bin(m_assembled, asm_bin)
            aud_asm = audit_boss_authored_planar_craft(asm_bin, six_view_mean_iou=0.78)
            self.assertTrue(aud_asm["ok"], aud_asm)
            self.assertGreaterEqual(aud_asm["main_welded_share"], 0.65)
            self.assertLess(aud_asm["main_welded_share"], 0.72)
            self.assertEqual(aud_asm["open_edges"], 0)
            self.assertEqual(aud_asm["non_manifold_edges"], 0)
            self.assertEqual(aud_asm["degenerate_faces"], 0)

            # FAIL fixture: Wave-v17-style red/slate-blue zebra-striped mesh failing ALL 3 new/tightened checks!
            # Alternate slate-blue (H=39, S=1, L=24) & bright tomato-red (H=0, S=6, L=32) every ring along z
            ring_idx = np.clip(((fc_b[:, 2] / 405.0) * 97.0).astype(np.int64), 0, 96)
            C_v17 = np.where((ring_idx % 2) == 0, pack(39, 1, 24), pack(0, 6, 32)).astype(np.int64)
            C_v17[fc_b[:, 2] < 35.0] = pack(0, 1, 8)                                  # dark base
            v17_bin = tdp / "boss_v92_wave17_zebra_fail.bin"
            export_boss_bin(m_body, v17_bin, colors=C_v17)
            aud_v17 = audit_boss_authored_planar_craft(v17_bin, six_view_mean_iou=0.78)
            self.assertFalse(aud_v17["ok"], aud_v17)
            self.assertFalse(aud_v17["checks"]["no_cross_family_camouflage"], aud_v17)
            self.assertGreater(aud_v17["cross_family_edge_share"], 0.16, aud_v17)
            self.assertFalse(aud_v17["checks"]["no_bright_tomato_red_wash"], aud_v17)
            self.assertAlmostEqual(aud_v17["sat_red_median_L"], 32.0, delta=0.5)
            self.assertFalse(aud_v17["checks"]["no_slate_blue_body_drift"], aud_v17)
            self.assertGreater(aud_v17["slate_blue_midtone_area_share"], 0.30, aud_v17)

        # 4. Contract, playbook, bootstrap & fable_craft exports reflect 9.2.0-frozen
        dom = inspect_domain("boss_hd_static")
        hb = dom["hard_budgets"]
        self.assertAlmostEqual(hb["v92_min_main_welded_share"], 0.65, places=6)
        self.assertAlmostEqual(hb["v92_min_major_family_Lstar_span"], 18.0, places=6)
        self.assertAlmostEqual(hb["v92_max_sat_red_median_L"], 26.0, places=6)
        self.assertAlmostEqual(hb["v92_max_cross_family_edge_share"], 0.16, places=6)
        self.assertAlmostEqual(hb["v92_max_tiny_family_component_face_share"], 0.08, places=6)
        self.assertAlmostEqual(hb["v92_max_slate_blue_midtone_area_share"], 0.30, places=6)
        self.assertIn("cross_family_zebra_striping_on_snout_torso_or_tail", dom["legacy_forbidden_patterns"])
        self.assertIn("slate_blue_midtone_drift_on_dark_charcoal_body", dom["legacy_forbidden_patterns"])

        pb = read_guide("boss_hd_static")["portable_playbook"]
        self.assertIn("v9.2.0-frozen", pb)
        self.assertIn("build_boss_framed_wing", pb)
        self.assertIn("no_cross_family_camouflage", pb)
        self.assertIn("no_slate_blue_body_drift", pb)
        self.assertIn("ambient=64, contrast=850", pb)

        boot = get_agent_bootstrap("boss_hd_static")
        self.assertIn("v9.2.0-frozen", boot["system"])
        rules_txt = "\n".join(boot["non_negotiable_rules"])
        self.assertIn("build_boss_framed_wing", rules_txt)
        self.assertIn("no_cross_family_camouflage", rules_txt)
        self.assertIn("no_slate_blue_body_drift", rules_txt)

        fc_info = get_fable_craft_info()
        boss_exports = fc_info["modules"]["asset_forge.fable_craft.boss_kit"]["exports"]
        self.assertIn("build_boss_framed_wing", boss_exports)


if __name__ == "__main__":
    unittest.main(verbosity=2)
