"""Deterministic Content-Hashed DAG Runner & Provenance Ledger (Genvas run_workflow + caching)."""
from __future__ import annotations

import hashlib
import json
import subprocess
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

from .estimator import estimate_workflow
from .gallery import render_canvas_html
from .gates import check_icon_36x32, run_all_applicable_gates
from .linter import lint_workflow
from .paths import best_python, get_blender_env, get_blender_exe
from .prompts import build_prompt
from .workflow import load_workflow, save_workflow, utc_now


def _file_sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _topo_order(nodes: list[dict[str, Any]], edges: list[dict[str, str]]) -> list[dict[str, Any]]:
    by_id = {n["id"]: n for n in nodes}
    order_idx = {n["id"]: i for i, n in enumerate(nodes)}
    indeg = {n["id"]: 0 for n in nodes}
    adj: dict[str, list[str]] = defaultdict(list)
    for e in edges:
        u, v = e["from"], e["to"]
        if u in by_id and v in by_id:
            adj[u].append(v)
            indeg[v] += 1
    ready = sorted([nid for nid, d in indeg.items() if d == 0], key=lambda x: order_idx[x])
    q = deque(ready)
    out: list[dict[str, Any]] = []
    while q:
        cur = q.popleft()
        out.append(by_id[cur])
        newly = []
        for nxt in adj[cur]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                newly.append(nxt)
        if newly:
            newly.sort(key=lambda x: order_idx[x])
            q.extend(newly)
    return out if len(out) == len(nodes) else list(nodes)


def _downstream_set(start_node: str, edges: list[dict[str, str]]) -> set[str]:
    adj: dict[str, list[str]] = defaultdict(list)
    for e in edges:
        adj[e["from"]].append(e["to"])
    visited = {start_node}
    q = deque([start_node])
    while q:
        cur = q.popleft()
        for nxt in adj[cur]:
            if nxt not in visited:
                visited.add(nxt)
                q.append(nxt)
    return visited


def _compute_node_input_hash(
    node: dict[str, Any],
    by_id: dict[str, dict[str, Any]],
    extra_context: dict[str, Any] | None = None,
) -> str:
    upstream_digests = {}
    for up_id in node.get("inputs", []):
        up = by_id.get(up_id)
        if up:
            upstream_digests[up_id] = {
                "input_sha256": up.get("input_sha256"),
                "status": up.get("status"),
                "artifacts": up.get("artifacts", []),
            }
    payload = {
        "id": node["id"],
        "stage": node.get("stage"),
        "kind": node["kind"],
        "provider": node.get("provider"),
        "params": node.get("params", {}),
        "upstream": upstream_digests,
        "extra": extra_context or {},
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _artifacts_exist(node: dict[str, Any]) -> bool:
    arts = node.get("artifacts") or []
    return all(Path(a).is_file() for a in arts)


def _execute_builtin_op(node: dict[str, Any], wf: dict[str, Any], ws: Path) -> tuple[bool, dict[str, Any], list[str]] | None:
    params = node.get("params") or {}
    op = params.get("op")
    if not op:
        return None

    if op == "make_guide":
        from .image_ops import make_guide

        out_png = Path(params.get("out_png") or (ws / f"{node['id']}-guide.png"))
        res = make_guide(
            out_png,
            cols=int(params.get("cols", 4)),
            rows=int(params.get("rows", 2)),
            width=int(params.get("width", 1536)),
            height=int(params.get("height", 1024)),
            style=str(params.get("style", "corners")),
            margin_px=int(params.get("margin_px", 48)),
            gutter_px=int(params.get("gutter_px", 36)),
        )
        return True, res, [str(out_png), str(out_png.with_suffix(".guide.json"))]

    if op == "split_sheet":
        from .image_ops import split_sheet

        src = params.get("source_png")
        if not src:
            return False, {"error": "split_sheet node requires params.source_png"}, []
        out_dir = Path(params.get("out_dir") or (ws / f"{node['id']}-pieces"))
        res = split_sheet(
            src,
            out_dir,
            names=params.get("names"),
            mode=str(params.get("mode", "alpha")),
            cols=params.get("cols"),
            rows=params.get("rows"),
            min_area=int(params.get("min_area", 64)),
            pad=int(params.get("pad", 4)),
        )
        arts = [res["manifest_path"], *[p["file"] for p in res.get("pieces", [])]]
        return bool(res.get("ok")), res, arts

    if op == "make_slate_bg":
        from .image_ops import make_slate_bg

        src = params.get("src_img")
        if not src:
            return False, {"error": "make_slate_bg node requires params.src_img"}, []
        dst = Path(params.get("dst_img") or (ws / f"{node['id']}-slate.jpg"))
        res = make_slate_bg(src, dst)
        return bool(res.get("ok")), res, [str(dst)]

    if op == "cutout_white_to_alpha":
        from .image_ops import cutout_white_to_alpha

        src = params.get("src_img")
        if not src:
            return False, {"error": "cutout_white_to_alpha node requires params.src_img"}, []
        dst = Path(params.get("dst_png") or (ws / f"{node['id']}-cutout.png"))
        res = cutout_white_to_alpha(
            src,
            dst,
            threshold=int(params.get("threshold", 236)),
            remove_interior_white=bool(params.get("remove_interior_white", True)),
        )
        return bool(res.get("ok")), res, [str(dst)]

    if op == "make_icon_36x32":
        from .image_ops import make_icon_36x32

        src = params.get("src_img")
        if not src:
            return False, {"error": "make_icon_36x32 node requires params.src_img"}, []
        dst = Path(params.get("dst_png") or (ws / f"{node['id']}-icon-36x32.png"))
        res = make_icon_36x32(
            src,
            dst,
            bg_threshold=int(params.get("bg_threshold", 236)),
            margin_px=int(params.get("margin_px", 0)),
            remove_interior_white=bool(params.get("remove_interior_white", True)),
            auto_orient_diagonal=bool(params.get("auto_orient_diagonal", True)),
        )
        return bool(res.get("ok")), res, [str(dst)]

    if op == "make_contact_sheet":
        from .image_ops import make_contact_sheet

        imgs = params.get("labeled_images") or []
        dst = Path(params.get("out_png") or (ws / f"{node['id']}-contact-sheet.png"))
        res = make_contact_sheet(
            imgs,
            dst,
            cols=int(params.get("cols", 2)),
            cell_w=int(params.get("cell_w", 512)),
            cell_h=int(params.get("cell_h", 512)),
            title=params.get("title"),
        )
        return bool(res.get("ok")), res, [str(dst)]

    if op == "build_prompt":
        cfg = wf.get("config") or {}
        spec = build_prompt(
            wf["domain_id"],
            wf["asset_name"],
            mode=str(params.get("mode", "hero_concept")),
            target_model=str(params.get("target_model", "image_generator_subagent")),
            theme_world=str(params.get("theme_world") or cfg.get("theme_world") or "distinct_osrs_world"),
            rev_era=str(params.get("rev_era") or cfg.get("rev_era") or "rev239_osrs"),
            creativity=int(params.get("creativity") or cfg.get("creativity") or 8),
            polygon_tier=str(params.get("polygon_tier") or cfg.get("polygon_tier") or "balanced"),
            scale_tiles=params.get("scale_tiles") or cfg.get("scale_tiles"),
            palette_guard=str(params.get("palette_guard") or cfg.get("palette_guard") or "standard_osrs"),
            palette_hex=params.get("palette_hex"),
            materials_desc=str(params.get("materials_desc", "")),
            silhouette_desc=str(params.get("silhouette_desc", "")),
            reference_roles=params.get("reference_roles"),
            sheet_items=params.get("sheet_items"),
            sheet_grid=str(params.get("sheet_grid", "4x2")),
            edit_change=params.get("edit_change"),
            edit_preserve=params.get("edit_preserve"),
        )
        prompt_txt = ws / f"{node['id']}-prompt.txt"
        prompt_json = ws / f"{node['id']}-prompt.json"
        prompt_txt.write_text(spec["prompt"] + "\n", encoding="utf-8")
        prompt_json.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
        node.setdefault("params", {})["prompt"] = spec["prompt"]
        return bool(spec["lint"]["ok"]), spec, [str(prompt_txt), str(prompt_json)]

    if op == "render_osrs_model":
        from .osrs_renderer import render_model_views

        model_bin = params.get("model_bin")
        if not model_bin:
            return False, {"error": "render_osrs_model node requires params.model_bin"}, []
        out_dir = Path(params.get("out_dir") or (ws / f"{node['id']}-renders"))
        res = render_model_views(
            model_bin,
            out_dir,
            title=str(params.get("title") or wf.get("asset_name") or ""),
            size=int(params.get("size", 512)),
            make_icon=bool(params.get("make_icon", True)),
        )
        arts = [v for v in (res.get("views") or {}).values() if isinstance(v, str) and Path(v).is_file()]
        return bool(res.get("ok")), res, arts

    if op == "audit_mesh_portable":
        from .mesh_audit import audit_mesh_portable

        model_bin = params.get("model_bin")
        if not model_bin:
            return False, {"error": "audit_mesh_portable node requires params.model_bin"}, []
        res = audit_mesh_portable(
            model_bin,
            domain_id=str(params.get("domain_id") or wf.get("domain_id") or "boss_hd_static"),
            render_check=bool(params.get("render_check", True)),
        )
        audit_json = ws / f"{node['id']}-audit.json"
        audit_json.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
        return bool(res.get("ok")), res, [str(audit_json)]

    if op == "clean_and_encode_glb":
        from .mesh_pipeline import clean_and_encode_glb

        glb_path = params.get("glb_path")
        if not glb_path:
            return False, {"error": "clean_and_encode_glb node requires params.glb_path"}, []
        out_bin = Path(params.get("out_bin") or (ws / f"{wf['asset_name'].lower().replace(' ', '_')}.bin"))
        res = clean_and_encode_glb(
            glb_path,
            out_bin,
            target_height_u=float(params.get("target_height_u", 460.0)),
            target_quads=int(params.get("target_quads", 3400)),
            voxel_size=float(params.get("voxel_size", 0.045)),
            ao_rays=int(params.get("ao_rays", 64)),
            semantic_palette=params.get("semantic_palette"),
            ambient=int(params.get("ambient", 25)),
            contrast_stored=int(params.get("contrast_stored", 20)),
            render_dir=params.get("render_dir"),
        )
        arts = [str(out_bin)] if out_bin.is_file() else []
        for v in ((res.get("renders") or {}).get("outputs") or {}).values():
            if isinstance(v, str) and Path(v).is_file():
                arts.append(v)
        return bool(res.get("ok")), res, arts

    if op == "package_for_tsps":
        from .tsps_packager import package_for_tsps

        cfg = wf.get("config") or {}
        out_dir = Path(params.get("out_dir") or (ws / "tsps-pack"))
        res = package_for_tsps(
            wf["domain_id"],
            wf["asset_name"],
            out_dir,
            model_bins=params.get("model_bins"),
            icon_png=params.get("icon_png"),
            sprite_files=params.get("sprite_files"),
            anim_files=params.get("anim_files"),
            media_files=params.get("media_files"),
            rev_era=str(params.get("rev_era") or cfg.get("rev_era") or "rev239_osrs"),
            creativity=int(params.get("creativity") or cfg.get("creativity") or 8),
            scale_tiles=params.get("scale_tiles") or cfg.get("scale_tiles"),
        )
        arts = [res["manifest_path"], res["sha256sums_path"], res["tsps_def_path"]]
        return bool(res.get("ok")), res, arts

    if op == "verify_icon_36x32":
        icon = params.get("icon_png")
        if not icon:
            return False, {"error": "verify_icon_36x32 node requires params.icon_png"}, []
        res = check_icon_36x32(icon)
        return bool(res.get("ok")), res, [str(icon)]

    if op == "render_canvas":
        out_html = params.get("out_html")
        res = render_canvas_html(wf["workspace_dir"], out_html=out_html)
        return True, res, [res["canvas_html"]]

    return False, {"error": f"Unknown built-in op '{op}'"}, []


def run_workflow(
    path_or_dir: str | Path,
    *,
    dry_run: bool = False,
    execute_scripts: bool = False,
    from_node: str | None = None,
    force_rerun: bool = False,
    model_bins: list[str | Path] | None = None,
    named_models: dict[str, str | Path] | None = None,
    named_stocks: dict[str, str | Path] | None = None,
    run_cleancheck: bool = False,
    rear34_png: str | Path | None = None,
    parity_pair: list[str | Path] | tuple[str | Path, str | Path] | None = None,
    icon_png: str | Path | None = None,
    motion_args: dict[str, Any] | None = None,
    stretch_args: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate (lint + estimate) and execute runnable local DAG nodes with content-hashed caching."""
    wf = load_workflow(path_or_dir)
    lint = lint_workflow(wf)
    est = estimate_workflow(wf, existing_bins=model_bins)

    if not lint["ok"]:
        return {
            "ok": False,
            "status": "blocked_by_lint",
            "lint": lint,
            "estimate": est,
        }
    if not est["pricing"]["policy_ok"]:
        return {
            "ok": False,
            "status": "blocked_by_cost_policy",
            "lint": lint,
            "estimate": est,
        }
    if dry_run:
        return {
            "ok": True,
            "status": "dry_run_ok",
            "lint": lint,
            "estimate": est,
        }

    ws = Path(wf["workspace_dir"])
    ws.mkdir(parents=True, exist_ok=True)
    ordered_nodes = _topo_order(wf["nodes"], wf.get("edges", []))
    by_id = {n["id"]: n for n in wf["nodes"]}

    dirty_nodes: set[str] | None = None
    if from_node:
        if from_node not in by_id:
            raise KeyError(f"from_node '{from_node}' not found in workflow '{wf['workflow_id']}'")
        dirty_nodes = _downstream_set(from_node, wf.get("edges", []))

    executed: list[dict[str, Any]] = []

    for node in ordered_nodes:
        nid = node["id"]
        kind = node["kind"]
        params = node.get("params") or {}

        extra_ctx: dict[str, Any] = {}
        if kind == "gate" and node.get("stage") in ("verify_gates", "tsps_chunk_budget_and_verify"):
            extra_ctx = {
                "model_bins": [str(p) for p in (model_bins or params.get("model_bins") or [])],
                "named_models": {k: str(v) for k, v in (named_models or params.get("named_models") or {}).items()},
                "run_cleancheck": bool(run_cleancheck or params.get("run_cleancheck", False)),
                "rear34_png": str(rear34_png or params.get("rear34_png") or ""),
                "parity_pair": [str(p) for p in (parity_pair or params.get("parity_pair") or [])],
                "icon_png": str(icon_png or params.get("icon_png") or ""),
            }

        cur_hash = _compute_node_input_hash(node, by_id, extra_ctx)
        is_forced = force_rerun or (dirty_nodes is not None and nid in dirty_nodes)
        can_skip = (
            not is_forced
            and node.get("status") == "completed"
            and node.get("input_sha256") == cur_hash
            and _artifacts_exist(node)
        )
        if can_skip:
            executed.append({"node_id": nid, "status": "cached_skip", "input_sha256": cur_hash})
            continue

        # 1. Built-in free local op nodes (make_guide, split_sheet, make_slate_bg, build_prompt, verify_icon_36x32)
        op_out = _execute_builtin_op(node, wf, ws)
        if op_out is not None:
            ok, receipt, arts = op_out
            node["status"] = "completed" if ok else "failed"
            node["receipt"] = receipt
            if arts:
                node["artifacts"] = arts
            node["input_sha256"] = _compute_node_input_hash(node, by_id, extra_ctx)
            node["updated_at"] = utc_now()
            executed.append({"node_id": nid, "status": node["status"], "op": params.get("op")})
            continue

        # 2. Automated gate nodes execute real verification tools directly
        if kind == "gate" and node.get("stage") in ("verify_gates", "tsps_chunk_budget_and_verify"):
            bins = model_bins or params.get("model_bins") or []
            nm = named_models or params.get("named_models")
            ns = named_stocks or params.get("named_stocks")
            gate_res = run_all_applicable_gates(
                model_bins=bins,
                named_models=nm,
                named_stocks=ns,
                creativity=int(wf.get("config", {}).get("creativity") or 10),
                room=(wf.get("domain_id") == "room_lair_hd"),
                json_dir=ws,
                run_cleancheck=bool(run_cleancheck or params.get("run_cleancheck", False)),
                cleancheck_name=wf.get("asset_name", "forge_asset"),
                rear34_png=rear34_png or params.get("rear34_png"),
                parity_pair=parity_pair or params.get("parity_pair"),
                icon_png=icon_png or params.get("icon_png"),
                motion_args=motion_args or params.get("motion_args"),
                stretch_args=stretch_args or params.get("stretch_args"),
            )
            node["status"] = "completed" if gate_res["all_gates_pass"] else "failed"
            node["receipt"] = gate_res
            node["input_sha256"] = cur_hash
            node["updated_at"] = utc_now()
            executed.append({"node_id": nid, "status": node["status"]})
            continue

        # 3. Optional deterministic local Python/Blender script nodes when explicitly opted in
        script = params.get("script")
        if execute_scripts and script:
            sp = Path(script)
            if not sp.is_file():
                node["status"] = "failed"
                node["receipt"] = {"error": f"Script not found: {sp}"}
                node["input_sha256"] = cur_hash
                node["updated_at"] = utc_now()
                executed.append({"node_id": nid, "status": "failed"})
                continue
            if params.get("runner") == "blender":
                blender_exe = get_blender_exe()
                if blender_exe is None:
                    node["status"] = "failed"
                    node["receipt"] = {"error": "Blender executable not found on this machine (set OSRS_BLENDER_EXE or install Blender)."}
                    node["input_sha256"] = cur_hash
                    node["updated_at"] = utc_now()
                    executed.append({"node_id": nid, "status": "failed"})
                    continue
                cmd = [str(blender_exe), "--background", "--factory-startup", "--python-use-system-env", "--python", str(sp), "--", *params.get("args", [])]
                run_env = get_blender_env()
            else:
                cmd = [best_python(), "-I", "-B", str(sp), *params.get("args", [])]
                run_env = None
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=int(params.get("timeout_s", 600)), env=run_env)
            node["status"] = "completed" if proc.returncode == 0 else "failed"
            node["receipt"] = {
                "exit_code": proc.returncode,
                "stdout_tail": (proc.stdout or "")[-1500:],
                "stderr_tail": (proc.stderr or "")[-1500:],
            }
            node["input_sha256"] = cur_hash
            node["updated_at"] = utc_now()
            executed.append({"node_id": nid, "status": node["status"]})
            continue

        # 4. Record SHA-256 provenance on any already-attached artifacts
        if node.get("artifacts"):
            digests = {}
            all_exist = True
            for a in node["artifacts"]:
                p = Path(a)
                d = _file_sha256(p)
                digests[str(p)] = d
                if d is None:
                    all_exist = False
            if all_exist and kind != "owner_verdict":
                node["status"] = "completed"
                node["receipt"] = {"artifact_sha256": digests}
                node["input_sha256"] = cur_hash
                node["updated_at"] = utc_now()
                executed.append({"node_id": nid, "status": "completed"})

    save_workflow(wf)
    manifest = {
        "workflow_id": wf["workflow_id"],
        "revision": wf.get("revision", 1),
        "workflow_sha256": wf["workflow_sha256"],
        "domain_id": wf["domain_id"],
        "domain_sha256": wf["domain_sha256"],
        "ran_at": utc_now(),
        "from_node": from_node,
        "acceptance_status": wf["acceptance_status"],
        "lint_ok": lint["ok"],
        "estimate": est,
        "executed": executed,
        "node_statuses": {n["id"]: n["status"] for n in wf["nodes"]},
    }
    manifest_path = ws / "run-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return {
        "ok": all(e["status"] != "failed" for e in executed),
        "status": "completed_run",
        "revision": wf.get("revision", 1),
        "manifest_path": str(manifest_path),
        "manifest": manifest,
    }


def run_status(path_or_dir: str | Path) -> dict[str, Any]:
    wf = load_workflow(path_or_dir)
    counts: dict[str, int] = {}
    for n in wf.get("nodes", []):
        s = n.get("status", "pending")
        counts[s] = counts.get(s, 0) + 1
    ws = Path(wf["workspace_dir"])
    manifest_path = ws / "run-manifest.json"
    return {
        "workflow_id": wf["workflow_id"],
        "revision": wf.get("revision", 1),
        "asset_name": wf["asset_name"],
        "domain_id": wf["domain_id"],
        "acceptance_status": wf.get("acceptance_status", "pending_owner_verdict"),
        "workflow_sha256": wf.get("workflow_sha256"),
        "node_count": len(wf.get("nodes", [])),
        "status_counts": counts,
        "has_run_manifest": manifest_path.is_file(),
        "updated_at": wf.get("updated_at"),
    }
