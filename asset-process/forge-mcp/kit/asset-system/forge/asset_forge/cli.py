"""Unified CLI for OSRS Asset Forge v4.0 (1:1 parity with the 60-tool local stdio MCP server)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .doctor import forge_doctor, get_agent_bootstrap
from .estimator import estimate_workflow
from .gallery import list_gallery, render_canvas_html, render_gallery_index
from .gates import check_icon_36x32, check_path1_lock, run_all_applicable_gates
from .genvas_bridge import genvas_status
from .linter import lint_workflow
from .profiles import list_profiles, resolve_profile
from .prompts import build_prompt, lint_prompt
from .registry import inspect_domain, list_domains, read_guide, verify_domain_lock, write_domain_lock
from .runner import run_status, run_workflow
from .workflow import add_node, create_workflow, inspect_node, load_workflow


def _emit(payload: Any) -> None:
    print(json.dumps(payload, indent=2))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="asset_forge", description="OSRS Asset Forge v4.0 CLI (60-tool portable all-domain TSPS pipeline)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("doctor")
    p_boot = sub.add_parser("bootstrap")
    p_boot.add_argument("--domain")

    sub.add_parser("list-domains")
    p_insp = sub.add_parser("inspect-domain")
    p_insp.add_argument("domain_id")

    p_guide = sub.add_parser("read-guide")
    p_guide.add_argument("domain_id")

    sub.add_parser("list-profiles")
    p_prof = sub.add_parser("resolve-profile")
    p_prof.add_argument("domain_id")
    p_prof.add_argument("--rev-era", default="rev239_osrs")
    p_prof.add_argument("--creativity", type=int, default=8)
    p_prof.add_argument("--polygon-tier", default="balanced")
    p_prof.add_argument("--scale")

    p_lock = sub.add_parser("verify-locks")
    p_lock.add_argument("--write-domain-lock", action="store_true")

    p_create = sub.add_parser("create-workflow")
    p_create.add_argument("--domain", required=True)
    p_create.add_argument("--name", required=True)
    p_create.add_argument("--workspace")
    p_create.add_argument("--theme")
    p_create.add_argument("--creativity", type=int)
    p_create.add_argument("--rev-era", default="rev239_osrs")
    p_create.add_argument("--polygon-tier", default="balanced")
    p_create.add_argument("--scale")
    p_create.add_argument("--generator")

    p_add = sub.add_parser("add-node")
    p_add.add_argument("workflow")
    p_add.add_argument("--id", required=True)
    p_add.add_argument("--kind", required=True)
    p_add.add_argument("--label", required=True)
    p_add.add_argument("--provider", default="local_included")
    p_add.add_argument("--inputs", nargs="*", default=[])
    p_add.add_argument("--expected-revision", type=int)

    p_lint = sub.add_parser("lint")
    p_lint.add_argument("workflow")

    p_est = sub.add_parser("estimate")
    p_est.add_argument("workflow")
    p_est.add_argument("--bins", nargs="*", default=[])

    p_run = sub.add_parser("run")
    p_run.add_argument("workflow")
    p_run.add_argument("--dry-run", action="store_true")
    p_run.add_argument("--execute-scripts", action="store_true")
    p_run.add_argument("--from-node")
    p_run.add_argument("--force-rerun", action="store_true")
    p_run.add_argument("--bins", nargs="*", default=[])
    p_run.add_argument("--cleancheck", action="store_true")
    p_run.add_argument("--rear34")
    p_run.add_argument("--parity", nargs=2)
    p_run.add_argument("--icon")

    p_st = sub.add_parser("status")
    p_st.add_argument("workflow")

    p_gates = sub.add_parser("run-gates")
    p_gates.add_argument("--bins", nargs="*", default=[])
    p_gates.add_argument("--models", nargs="*", default=[])
    p_gates.add_argument("--stocks", nargs="*", default=[])
    p_gates.add_argument("--creativity", type=int, default=10)
    p_gates.add_argument("--room", action="store_true")
    p_gates.add_argument("--cleancheck", action="store_true")
    p_gates.add_argument("--rear34")
    p_gates.add_argument("--parity", nargs=2)
    p_gates.add_argument("--icon")
    p_gates.add_argument("--json-dir")

    p_ros = sub.add_parser("render-osrs")
    p_ros.add_argument("model_bin")
    p_ros.add_argument("out_dir")
    p_ros.add_argument("--ambient", type=int, default=25)
    p_ros.add_argument("--contrast", type=int, default=20)
    p_ros.add_argument("--size", type=int, default=440)
    p_ros.add_argument("--icon", action="store_true")

    p_aud = sub.add_parser("audit-mesh")
    p_aud.add_argument("model_bin")
    p_aud.add_argument("--ambient", type=int, default=25)
    p_aud.add_argument("--contrast", type=int, default=20)
    p_aud.add_argument("--room", action="store_true")

    p_glb = sub.add_parser("clean-glb")
    p_glb.add_argument("glb_path")
    p_glb.add_argument("out_bin")
    p_glb.add_argument("--height", type=float, default=460.0)
    p_glb.add_argument("--quads", type=int, default=3400)

    p_pkg = sub.add_parser("package-tsps")
    p_pkg.add_argument("--domain", required=True)
    p_pkg.add_argument("--name", required=True)
    p_pkg.add_argument("--out", required=True)
    p_pkg.add_argument("--bins", nargs="*", default=[])
    p_pkg.add_argument("--icon")
    p_pkg.add_argument("--rev-era", default="rev239_osrs")
    p_pkg.add_argument("--creativity", type=int, default=8)

    p_bp = sub.add_parser("build-prompt")
    p_bp.add_argument("--domain", required=True)
    p_bp.add_argument("--name", required=True)
    p_bp.add_argument("--mode", default="hero_concept")
    p_bp.add_argument("--rev-era", default="rev239_osrs")
    p_bp.add_argument("--creativity", type=int, default=8)
    p_bp.add_argument("--theme", default="classic_osrs")
    p_bp.add_argument("--hex", nargs="*")

    p_lp = sub.add_parser("lint-prompt")
    p_lp.add_argument("prompt")
    p_lp.add_argument("--model", default="image-generator")
    p_lp.add_argument("--refs", type=int, default=0)
    p_lp.add_argument("--apose", action="store_true")

    p_mg = sub.add_parser("make-guide")
    p_mg.add_argument("out_png")
    p_mg.add_argument("--cols", type=int, default=4)
    p_mg.add_argument("--rows", type=int, default=2)
    p_mg.add_argument("--style", default="corners")

    p_ss = sub.add_parser("split-sheet")
    p_ss.add_argument("source_png")
    p_ss.add_argument("out_dir")
    p_ss.add_argument("--mode", default="alpha")
    p_ss.add_argument("--cols", type=int)
    p_ss.add_argument("--rows", type=int)

    p_sl = sub.add_parser("make-slate-bg")
    p_sl.add_argument("src_img")
    p_sl.add_argument("dst_img")

    p_ic = sub.add_parser("verify-icon")
    p_ic.add_argument("icon_png")

    p_cut = sub.add_parser("cutout")
    p_cut.add_argument("src_img")
    p_cut.add_argument("dst_png")
    p_cut.add_argument("--threshold", type=int, default=236)

    p_mi = sub.add_parser("make-icon")
    p_mi.add_argument("src_img")
    p_mi.add_argument("dst_png")

    p_canvas = sub.add_parser("render-canvas")
    p_canvas.add_argument("workflow")
    p_canvas.add_argument("--out")

    p_rg = sub.add_parser("render-gallery")
    p_rg.add_argument("--root")
    p_rg.add_argument("--out")
    p_rg.add_argument("--title", default="OSRS Asset Forge — Master Review Hub")

    p_gal = sub.add_parser("list-gallery")
    p_gal.add_argument("--root")

    p_node = sub.add_parser("inspect-node")
    p_node.add_argument("workflow")
    p_node.add_argument("node_id")

    sub.add_parser("genvas-status")

    # Forge v4.0 1:1 MCP tool parity bridge + dedicated v4.0 CLI subcommands
    p_mcp = sub.add_parser("mcp-tool", help="Invoke any of the 60 Forge v4.0 MCP tools directly by name + JSON args")
    p_mcp.add_argument("tool_name")
    p_mcp.add_argument("--args-json", default="{}")
    p_mcp.add_argument("--args-file")

    for v4_cmd, mcp_name in (
        ("ideate-concept", "ideate_concept"),
        ("audit-concept-readiness", "audit_concept_readiness"),
        ("inspect-raw-glb", "inspect_raw_glb_4view"),
        ("convert-trellis-crisp", "convert_trellis_crisp_osrs"),
        ("build-hd-weapon", "build_hd_weapon_blender"),
        ("build-armour-v4", "tweak_armour_v4"),
        ("check-mf-anim-clearance", "run_mf_anim_clearance"),
        ("audit-wearables-gate", "audit_wearables_gate"),
        ("build-lair-kit", "build_monumental_lair_blender"),
        ("render-native-fortis", "render_native_fortis"),
        ("render-w1b-studio", "render_w1b_studio"),
        ("audit-crispness", "audit_jagex_crispness"),
        ("write-visual-judge-receipt", "judge_asset_visual"),
        ("verify-visual-judge-receipt", "__verify_visual_judge_receipt__"),
    ):
        pv4 = sub.add_parser(v4_cmd, help=f"Forge v4.0 CLI wrapper for '{mcp_name}'")
        pv4.add_argument("--args-json", default="{}")
        pv4.add_argument("--args-file")
        pv4.set_defaults(_v4_mcp_name=mcp_name)

    args = parser.parse_args(argv)

    if args.cmd == "doctor":
        res = forge_doctor()
        _emit(res)
        return 0 if res["ok"] else 1
    if args.cmd == "bootstrap":
        _emit(get_agent_bootstrap(args.domain))
        return 0
    if args.cmd == "list-domains":
        _emit(list_domains())
        return 0
    if args.cmd == "inspect-domain":
        _emit(inspect_domain(args.domain_id))
        return 0
    if args.cmd == "read-guide":
        _emit(read_guide(args.domain_id))
        return 0
    if args.cmd == "list-profiles":
        _emit(list_profiles())
        return 0
    if args.cmd == "resolve-profile":
        _emit(resolve_profile(args.domain_id, rev_era=args.rev_era, creativity=args.creativity, polygon_tier=args.polygon_tier, scale_tiles=args.scale))
        return 0
    if args.cmd == "verify-locks":
        if args.write_domain_lock:
            write_domain_lock()
        dom = verify_domain_lock()
        p1 = check_path1_lock()
        res = {"domain_lock": dom, "path1_lock": p1, "ok": dom["ok"] and p1["ok"]}
        _emit(res)
        return 0 if res["ok"] else 1
    if args.cmd == "create-workflow":
        wf = create_workflow(
            args.domain,
            args.name,
            args.workspace,
            theme_world=args.theme,
            creativity=args.creativity,
            rev_era=args.rev_era,
            polygon_tier=args.polygon_tier,
            scale_tiles=args.scale,
            generator=args.generator,
        )
        _emit(wf)
        return 0
    if args.cmd == "add-node":
        wf = load_workflow(args.workflow)
        _emit(add_node(wf, args.id, args.kind, args.label, provider=args.provider, inputs=args.inputs, expected_revision=args.expected_revision))
        return 0
    if args.cmd == "lint":
        res = lint_workflow(load_workflow(args.workflow))
        _emit(res)
        return 0 if res["ok"] else 1
    if args.cmd == "estimate":
        res = estimate_workflow(load_workflow(args.workflow), existing_bins=args.bins)
        _emit(res)
        return 0 if res["pricing"]["policy_ok"] else 1
    if args.cmd == "run":
        res = run_workflow(
            args.workflow,
            dry_run=args.dry_run,
            execute_scripts=args.execute_scripts,
            from_node=args.from_node,
            force_rerun=args.force_rerun,
            model_bins=args.bins or None,
            run_cleancheck=args.cleancheck,
            rear34_png=args.rear34,
            parity_pair=args.parity,
            icon_png=args.icon,
        )
        _emit(res)
        return 0 if res["ok"] else 1
    if args.cmd == "status":
        _emit(run_status(args.workflow))
        return 0
    if args.cmd == "run-gates":
        nm = dict(item.split(":", 1) for item in args.models) if args.models else None
        ns = dict(item.split(":", 1) for item in args.stocks) if args.stocks else None
        res = run_all_applicable_gates(
            model_bins=args.bins or None,
            named_models=nm,
            named_stocks=ns,
            creativity=args.creativity,
            room=args.room,
            json_dir=args.json_dir,
            run_cleancheck=args.cleancheck,
            rear34_png=args.rear34,
            parity_pair=args.parity,
            icon_png=args.icon,
        )
        _emit(res)
        return 0 if res["all_gates_pass"] else 1
    if args.cmd == "render-osrs":
        from .osrs_renderer import render_model_views

        res = render_model_views(args.model_bin, args.out_dir, ambient=args.ambient, contrast_stored=args.contrast, size=args.size, also_icon_36x32=args.icon)
        _emit(res)
        return 0 if res["ok"] else 1
    if args.cmd == "audit-mesh":
        from .mesh_audit import audit_mesh_portable

        res = audit_mesh_portable(args.model_bin, ambient=args.ambient, contrast_stored=args.contrast, room=args.room)
        _emit(res)
        return 0 if res["ok"] else 1
    if args.cmd == "clean-glb":
        from .mesh_pipeline import clean_and_encode_glb

        res = clean_and_encode_glb(args.glb_path, args.out_bin, target_height_u=args.height, target_quads=args.quads)
        _emit(res)
        return 0 if res["ok"] else 1
    if args.cmd == "package-tsps":
        from .tsps_packager import package_for_tsps

        res = package_for_tsps(args.domain, args.name, args.out, model_bins=args.bins or None, icon_png=args.icon, rev_era=args.rev_era, creativity=args.creativity)
        _emit(res)
        return 0 if res["ok"] else 1
    if args.cmd == "build-prompt":
        res = build_prompt(args.domain, args.name, mode=args.mode, rev_era=args.rev_era, creativity=args.creativity, theme_world=args.theme, palette_hex=args.hex)
        _emit(res)
        return 0 if res["lint"]["ok"] else 1
    if args.cmd == "lint-prompt":
        res = lint_prompt(args.prompt, target_model=args.model, ref_count=args.refs, is_trellis_apose=args.apose)
        _emit(res)
        return 0 if res["ok"] else 1
    if args.cmd == "make-guide":
        from .image_ops import make_guide

        _emit(make_guide(args.out_png, cols=args.cols, rows=args.rows, style=args.style))
        return 0
    if args.cmd == "split-sheet":
        from .image_ops import split_sheet

        _emit(split_sheet(args.source_png, args.out_dir, mode=args.mode, cols=args.cols, rows=args.rows))
        return 0
    if args.cmd == "make-slate-bg":
        from .image_ops import make_slate_bg

        _emit(make_slate_bg(args.src_img, args.dst_img))
        return 0
    if args.cmd == "verify-icon":
        res = check_icon_36x32(args.icon_png)
        _emit(res)
        return 0 if res["ok"] else 1
    if args.cmd == "cutout":
        from .image_ops import cutout_white_to_alpha

        _emit(cutout_white_to_alpha(args.src_img, args.dst_png, threshold=args.threshold))
        return 0
    if args.cmd == "make-icon":
        from .image_ops import make_icon_36x32

        res = make_icon_36x32(args.src_img, args.dst_png)
        _emit(res)
        return 0 if res["ok"] else 1
    if args.cmd == "render-canvas":
        _emit(render_canvas_html(args.workflow, out_html=args.out))
        return 0
    if args.cmd == "render-gallery":
        _emit(render_gallery_index(args.root, out_html=args.out, title=args.title))
        return 0
    if args.cmd == "list-gallery":
        _emit(list_gallery(args.root))
        return 0
    if args.cmd == "inspect-node":
        _emit(inspect_node(load_workflow(args.workflow), args.node_id))
        return 0
    if args.cmd == "genvas-status":
        _emit(genvas_status())
        return 0
    if args.cmd == "mcp-tool" or getattr(args, "_v4_mcp_name", None):
        tname = args.tool_name if args.cmd == "mcp-tool" else args._v4_mcp_name
        targs = json.loads(Path(args.args_file).read_text(encoding="utf-8")) if args.args_file else json.loads(args.args_json)
        if tname == "__verify_visual_judge_receipt__":
            from .visual_judge import verify_visual_judge_receipt

            res = verify_visual_judge_receipt(**targs)
        else:
            import importlib.util

            srv_path = Path(__file__).resolve().parent.parent / "mcp" / "server.py"
            spec = importlib.util.spec_from_file_location("osrs_asset_forge_mcp_server", srv_path)
            assert spec is not None and spec.loader is not None
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            res = mod.dispatch_tool(tname, targs)
        _emit(res)
        return 0 if (not isinstance(res, dict) or res.get("ok") is not False) else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
