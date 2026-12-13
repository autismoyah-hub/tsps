"""Deterministic Pre-Flight Workflow & Domain Contract Linter (Genvas lint_workflow + OSRS rules).

Catches historical failure modes BEFORE spending compute or Blender/TRELLIS cycles:
- DAG cycles / dangling edge references / disconnected orphan nodes / missing required stages
- Domain contract drift (SHA-256 lock mismatch)
- Forbidden generators (e.g., procedural CAD humanoid boss bodies, from-scratch player armour)
- Missing real game references or clean A-pose for TRELLIS.2-4B
- Raw UV camouflage blotch paint instead of semantic material ramps on HD bosses
- Creativity/theme coupling or floating halo / tex 59 clone risks
- Multi-part animated TSPS NPCs (TSPS freezes multi-part animated NPCs!)
- Hard budget violations (tris/part, flat face ratio, TSPS packet ceiling)
- Paid BYOK APIs without explicit owner authorization
- Self-declared acceptance without owner verdict
- Genvas board hygiene: prompt slop boosters, RGB 'transparent background' trap, and batch-not-sheet
"""
from __future__ import annotations

from collections import defaultdict, deque
from typing import Any

from .prompts import lint_prompt
from .registry import inspect_domain, verify_domain_lock

PAID_PROVIDERS = {
    "openai_api",
    "gemini_api_paid",
    "elevenlabs_api",
    "fal_api",
    "kie_api",
    "openrouter_api",
    "fish_audio_api",
    "higgsfield_api",
    "hf_paid_gpu",
    "genvas_byok",
}


def _has_cycle(nodes: list[dict[str, Any]], edges: list[dict[str, str]]) -> bool:
    indeg = {n["id"]: 0 for n in nodes}
    adj: dict[str, list[str]] = defaultdict(list)
    for e in edges:
        u, v = e["from"], e["to"]
        if u in indeg and v in indeg:
            adj[u].append(v)
            indeg[v] += 1
    q = deque([nid for nid, d in indeg.items() if d == 0])
    visited = 0
    while q:
        cur = q.popleft()
        visited += 1
        for nxt in adj[cur]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                q.append(nxt)
    return visited != len(nodes)


def lint_workflow(
    wf: dict[str, Any],
    *,
    enforce_process_gates: bool = False,
    enforce_strong_rounds: bool = False,
) -> dict[str, Any]:
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []

    def err(rule: str, msg: str, node_id: str | None = None) -> None:
        item = {"rule": rule, "severity": "error", "message": msg}
        if node_id:
            item["node_id"] = node_id
        errors.append(item)

    def warn(rule: str, msg: str, node_id: str | None = None) -> None:
        item = {"rule": rule, "severity": "warning", "message": msg}
        if node_id:
            item["node_id"] = node_id
        warnings.append(item)

    # 1. Domain lock integrity
    lock_res = verify_domain_lock()
    if not lock_res["ok"]:
        err("domain-lock", f"Domain contract SHA-256 lock failed: {lock_res}")

    domain_id = wf.get("domain_id", "")
    try:
        contract = inspect_domain(domain_id)
    except KeyError as exc:
        err("unknown-domain", str(exc))
        return {"ok": False, "errors": errors, "warnings": warnings}

    if wf.get("domain_sha256") and wf["domain_sha256"] != contract["_sha256"]:
        warn(
            "domain-sha-drift",
            f"Workflow pinned domain sha {wf['domain_sha256'][:12]} != current {contract['_sha256'][:12]}.",
        )

    # 2. DAG structure, disconnected nodes, & required stages
    nodes = wf.get("nodes", [])
    edges = wf.get("edges", [])
    node_ids = {n["id"] for n in nodes}
    if len(node_ids) != len(nodes):
        err("duplicate-node-id", "Workflow contains duplicate node IDs.")

    deg_in: dict[str, int] = {nid: 0 for nid in node_ids}
    deg_out: dict[str, int] = {nid: 0 for nid in node_ids}
    for e in edges:
        u, v = e.get("from"), e.get("to")
        if u not in node_ids or v not in node_ids:
            err("dangling-edge", f"Edge references unknown node: {e}")
        else:
            deg_out[u] += 1
            deg_in[v] += 1

    if _has_cycle(nodes, edges):
        err("dag-cycle", "Workflow graph contains a cycle; workflows must be strict DAGs.")

    if len(nodes) > 1:
        for n in nodes:
            nid = n["id"]
            if deg_in.get(nid, 0) == 0 and deg_out.get(nid, 0) == 0 and n.get("kind") not in ("reference", "owner_verdict"):
                warn("disconnected-node", f"Node '{nid}' has zero incoming and zero outgoing DAG edges.", node_id=nid)

    present_stages = {n.get("stage") for n in nodes}
    from .registry import workflow_stages
    for req_stage in workflow_stages(contract, wf.get("config", {}).get("generator")):
        if req_stage not in present_stages:
            err("missing-required-stage", f"Missing required stage '{req_stage}' for domain '{domain_id}'.")

    # 3. Source split & forbidden generators
    cfg = wf.get("config", {})
    src = contract.get("source_split", {})
    gen = cfg.get("generator")
    native_skin = domain_id == "boss_hd_static" and gen == "native_creature_skin"
    if gen in src.get("forbidden_generators", []):
        err(
            "forbidden-generator",
            f"Generator '{gen}' is explicitly FORBIDDEN for domain '{domain_id}'. "
            f"Allowed: {src.get('allowed_generators')}.",
        )
    elif src.get("allowed_generators") and gen not in src["allowed_generators"]:
        err(
            "unapproved-generator",
            f"Generator '{gen}' is not in locked allowed_generators {src['allowed_generators']} for '{domain_id}'.",
        )

    if src.get("require_real_game_reference") and not cfg.get("has_real_game_reference", False):
        if cfg.get("standalone_no_cache", False):
            warn(
                "standalone-no-local-cache",
                "Standalone cache-free mode: no local OSRS game cache present; gallery cards will be stamped NO REAL PEER (STANDALONE MODE).",
            )
        else:
            err("missing-real-reference", "Standing Rule 2: real same-function game reference is mandatory.")

    if not native_skin and src.get("require_clean_apose_for_trellis2") and not cfg.get("has_clean_apose_concept", False):
        err(
            "missing-apose-trellis2",
            "Boss TRELLIS.2-4B builds require a clean pure-white empty-handed A-pose/quadruped concept.",
        )

    if src.get("require_semantic_material_ramps") and not cfg.get("semantic_material_ramps", True):
        err(
            "raw-uv-blotch-paint",
            "HD bosses must use semantic material segmentation + 128-ray Micro-AO + forged RS2 HSL ramps, never raw UV blotch paint.",
        )

    if src.get("require_male_and_female_models") and not cfg.get("male_and_female_models", False):
        err("missing-female-armour", "Player armour/wearables MUST include both male and female worn models.")

    # 3b. Mandatory Route B (TRELLIS.2) when available for boss_hd_static (Forge v7.3-frozen)
    budgets = contract.get("hard_budgets", {})
    req_route_b = bool(budgets.get("require_route_b_when_trellis_available") or src.get("require_route_b_when_trellis_available"))
    if req_route_b and not native_skin:
        from pathlib import Path as _Path_rb
        import json as _json_rb
        from . import paths as _paths_rb
        from .fable_craft.trellis_route_b import discover_trellis_runtime

        strict_iso = _paths_rb.is_strict_isolation()
        trellis_rt = discover_trellis_runtime() if not strict_iso else {"ok": False, "strict_isolation": True}
        trellis_avail = (not strict_iso) and bool(trellis_rt.get("ok"))
        route_val = str(cfg.get("route") or "").strip().lower()
        is_route_a_bypass = (
            gen == "measured_smooth_welded_boss"
            or route_val in ("route_a", "a", "procedural_route_a")
            or bool(cfg.get("bypass_trellis2", False))
        )
        if trellis_avail and is_route_a_bypass:
            err(
                "route-b-trellis2-required",
                f"TRELLIS.2 runtime is available (`discover_trellis_runtime()['ok'] == True`): domain '{domain_id}' "
                "MUST use Route B (`trellis2_underlay_authored_planar` — TRELLIS.2 `work/raw-master.npz` 3D underlay via "
                "`trellis_route_b.generate_trellis2_glb` -> `glb_to_raw_npz` -> `extract_raw_slice_landmarks` + 100% authored "
                "clean planar OSRS geometry traced via `render_six_view_overlay` at 2,000–3,860 tris, `sawtooth_ratio <= 0.05`, "
                "`tiny_material_island_face_share <= 0.03`, `six_view_mean_iou >= 0.70`, NEVER shipping raw QEM-decimated TRELLIS triangles) "
                "rather than bypassing TRELLIS.2 for blind procedural Route A (`measured_smooth_welded_boss`).",
            )
        elif trellis_avail:
            # When process gates are enforced or build execution/rounds exist, verify recorded Route B / underlay TRELLIS.2 evidence
            pl_rb = dict(wf.get("process_log") or {})
            rounds_rb = list(pl_rb.get("rounds") or [])
            has_build_done_rb = any(
                n.get("status") == "completed"
                and n.get("kind") in ("cad_mesh", "sculpt_3d", "render", "package")
                for n in nodes
            )
            if enforce_process_gates or enforce_strong_rounds or has_build_done_rb or len(rounds_rb) > 0:
                has_trellis_evidence = False
                for meta_cand in (wf.get("trellis_meta"), cfg.get("trellis_meta"), wf.get("concept_ledger"), cfg.get("concept_ledger")):
                    if isinstance(meta_cand, dict) and any(
                        meta_cand.get(k) for k in ("out_glb", "trellis_glb", "source_glb", "raw_npz", "space", "trellis_route_b", "route_b_glb", "underlay_npz")
                    ):
                        has_trellis_evidence = True
                        break
                if not has_trellis_evidence and (cfg.get("trellis_glb") or cfg.get("raw_npz") or wf.get("raw_npz") or cfg.get("route_b_verified")):
                    has_trellis_evidence = True
                if not has_trellis_evidence:
                    for n in nodes:
                        if n.get("stage") == "trellis2_4b_sculpt" or n.get("kind") == "sculpt_3d":
                            rec = n.get("receipt") or {}
                            arts = n.get("artifacts") or []
                            if n.get("status") == "completed" and (rec or arts):
                                has_trellis_evidence = True
                                break
                            if isinstance(rec, dict) and any(rec.get(k) for k in ("out_glb", "space", "raw_npz", "underlay_npz")):
                                has_trellis_evidence = True
                                break
                ws_rb = wf.get("workspace_dir")
                if not has_trellis_evidence and ws_rb:
                    wsp = _Path_rb(ws_rb)
                    for fname in ("trellis_meta.json", "concept_ledger.json", "work/trellis_meta.json", "work/concept_ledger.json"):
                        fp = wsp / fname
                        if fp.is_file():
                            try:
                                raw_j = _json_rb.loads(fp.read_text(encoding="utf-8"))
                                if isinstance(raw_j, dict) and any(
                                    k in raw_j and raw_j[k]
                                    for k in ("out_glb", "trellis_glb", "raw_npz", "underlay_npz", "space", "trellis_meta", "trellis_route_b", "route_b_glb")
                                ):
                                    has_trellis_evidence = True
                                    break
                            except Exception:
                                pass
                    if not has_trellis_evidence and wsp.is_dir():
                        if (
                            any(wsp.glob("*.glb"))
                            or (wsp / "raw-master.npz").is_file()
                            or ((wsp / "work").is_dir() and (any((wsp / "work").glob("*.glb")) or (wsp / "work" / "raw-master.npz").is_file()))
                        ):
                            has_trellis_evidence = True
                if not has_trellis_evidence:
                    err(
                        "missing-route-b-trellis2-receipt",
                        f"TRELLIS.2 runtime is available: '{domain_id}' build must record Route B (`trellis2_underlay_authored_planar`) provenance "
                        "(`trellis_meta` / `raw_npz` / `concept_ledger` / completed `trellis2_4b_sculpt` node from "
                        "`trellis_route_b.generate_trellis2_glb` -> `glb_to_raw_npz` -> `extract_raw_slice_landmarks` + 100% authored clean planar mesh traced via `render_six_view_overlay`).",
                    )

    # 4. Hard budgets & platform invariants
    planned_tris = cfg.get("planned_tris_per_part")
    if planned_tris is not None and "max_tris_per_part" in budgets:
        if planned_tris > budgets["max_tris_per_part"]:
            err(
                "tri-budget-exceeded",
                f"planned_tris_per_part ({planned_tris}) exceeds hard cap ({budgets['max_tris_per_part']}).",
            )

    planned_parts = cfg.get("planned_parts", 1)
    if domain_id in ("boss_hd_static", "boss_animation_a22") and cfg.get("planned_sequences", 0) > 0:
        if planned_parts != 1:
            err(
                "tsps-multipart-frozen-npc",
                "TSPS freezes multi-part animated NPCs; animated bosses MUST have planned_parts == 1.",
            )
    elif "max_parts" in budgets and planned_parts > budgets["max_parts"]:
        err("max-parts-exceeded", f"planned_parts ({planned_parts}) exceeds max_parts ({budgets['max_parts']}).")

    flat_ratio = cfg.get("planned_flat_face_ratio")
    if flat_ratio is not None and "max_flat_face_ratio" in budgets:
        if flat_ratio > budgets["max_flat_face_ratio"]:
            err(
                "flat-face-cap-exceeded",
                f"planned_flat_face_ratio ({flat_ratio:.3f}) exceeds cap ({budgets['max_flat_face_ratio']:.3f}).",
            )

    # 5. Visual Innovation & Anti-Clone rules (Directive A-043)
    creativity = cfg.get("creativity")
    if creativity is not None:
        if not (1 <= int(creativity) <= 10):
            err("creativity-range", f"creativity must be in 1..10, got {creativity}.")
        if int(creativity) >= 5 and not cfg.get("theme_world"):
            err(
                "missing-explicit-theme",
                "Directive A-043: Creativity >= 5 requires an explicit theme_world (never collapse creativity into a hardcoded default theme).",
            )

    if cfg.get("has_floating_halo") and cfg.get("uses_tex59_chest_core"):
        warn(
            "template-clone-risk",
            "Combining a floating dorsal halo with a tex 59 chest core triggers Sitting w template-clone risk; justify or remove.",
        )

    # 6. Paid API / Cost policy gate (Standing Rule 5)
    allow_paid = bool(cfg.get("allow_paid_byok", False))
    for n in nodes:
        if n.get("provider") in PAID_PROVIDERS or n.get("kind") == "genvas_byok":
            if not allow_paid:
                err(
                    "unauthorized-paid-provider",
                    f"Node '{n['id']}' uses paid/BYOK provider '{n.get('provider')}' while allow_paid_byok=False "
                    "(Standing Rule 5: included subscriptions only without explicit owner authorization).",
                    node_id=n["id"],
                )

    # 7. Acceptance discipline (Standing Rule 1)
    if str(wf.get("acceptance_status", "")).strip().lower() in ("accepted", "strong", "passed", "complete", "approved"):
        has_owner_receipt = any(
            n.get("kind") == "owner_verdict" and isinstance(n.get("receipt"), dict) and n["receipt"].get("verdict_file")
            for n in nodes
        )
        if not has_owner_receipt:
            err(
                "self-declared-acceptance",
                "Standing Rule 1: acceptance_status cannot be marked accepted/Strong without a recorded owner verdict file.",
            )

    # 8. Genvas Prompt Hygiene & Batch-vs-Sheet Checks
    for n in nodes:
        params = n.get("params") or {}
        prompt_text = params.get("prompt")
        if isinstance(prompt_text, str) and prompt_text.strip():
            is_apose = bool(params.get("is_trellis_apose")) or ("apose" in str(n.get("stage", "")).lower())
            pl = lint_prompt(
                prompt_text,
                target_model=str(params.get("target_model") or n.get("provider") or "included_image_gen"),
                ref_count=int(params.get("ref_count", 0)),
                is_trellis_apose=is_apose,
            )
            for pe in pl["errors"]:
                err(f"prompt:{pe['rule']}", f"Node '{n['id']}': {pe['message']}", node_id=n["id"])
            for pw in pl["warnings"]:
                warn(f"prompt:{pw['rule']}", f"Node '{n['id']}': {pw['message']}", node_id=n["id"])

    isolated_sheet_candidates = [
        n
        for n in nodes
        if (domain_id in ("ui_interface", "object_furniture") and n.get("kind") == "concept")
        or (n.get("params") or {}).get("role") == "icon"
    ]
    has_guide_node = any(
        (n.get("params") or {}).get("op") == "make_guide" for n in nodes
    )
    if len(isolated_sheet_candidates) >= 3 and not has_guide_node:
        warn(
            "batch-not-sheet",
            f"Found {len(isolated_sheet_candidates)} isolated concept/icon nodes without a silent placement guide "
            "(Genvas best practice: use 1 make_guide + 1 sheet generation + split_sheet for cohesive sets).",
        )

    # 9. Required gates coverage check
    gate_nodes = [n for n in nodes if n.get("kind") == "gate"]
    configured_gates: set[str] = set()
    for gn in gate_nodes:
        for g in gn.get("params", {}).get("gates", []):
            configured_gates.add(g)
    missing_gates = [g for g in contract.get("required_gates", []) if g not in configured_gates]
    if missing_gates:
        warn("unwired-gates", f"Verify-gates node does not explicitly list required gates: {missing_gates}")

    # 10. Pre-build blockout tournament order & multi-round look-and-fix process enforcement (Forge v6.1 + v7.0 + v8.0 Fable Goal v6 discipline)
    from .workflow import MINIMUM_ROUNDS_BY_DOMAIN

    req_bt = bool(budgets.get("require_prebuild_blockout_tournament", False))
    req_hero_prop = bool(budgets.get("require_isolated_hero_prop_tournament", False))
    req_sep_helm = bool(budgets.get("require_separate_helm_tournament", False))
    req_real_conf = bool(budgets.get("require_real_flat_confirmation", False))
    req_reblock = bool(budgets.get("require_concept_reblock", False))
    req_floor_first = bool(budgets.get("require_floor_first_check", False))
    min_bt = int(budgets.get("min_blockout_candidates", 6))
    min_rounds = int(budgets.get("min_look_and_fix_rounds", 0))
    strong_min_rounds = int(budgets.get("strong_target_look_and_fix_rounds") or MINIMUM_ROUNDS_BY_DOMAIN.get(domain_id, min_rounds))
    if req_bt or req_hero_prop or min_rounds > 0 or strong_min_rounds > 0:
        import json as _json
        from pathlib import Path as _Path
        from .fable_craft.look_and_fix import LEDGER_FILENAME, validate_process_log

        pl = dict(wf.get("process_log") or {})
        ws_dir = wf.get("workspace_dir")
        if ws_dir:
            lp = _Path(ws_dir) / LEDGER_FILENAME
            if lp.is_file():
                try:
                    led = _json.loads(lp.read_text(encoding="utf-8"))
                    if not pl.get("blockout_tournament") and led.get("blockout_tournament"):
                        pl["blockout_tournament"] = led["blockout_tournament"]
                    if not pl.get("hero_prop_tournament") and led.get("hero_prop_tournament"):
                        pl["hero_prop_tournament"] = led["hero_prop_tournament"]
                    if not pl.get("rounds") and led.get("rounds"):
                        pl["rounds"] = led["rounds"]
                    if not pl.get("early_lock_blind_parity") and led.get("early_lock_blind_parity"):
                        pl["early_lock_blind_parity"] = led["early_lock_blind_parity"]
                except Exception:
                    pass

        has_bt = isinstance(pl.get("blockout_tournament"), dict)
        has_hpt = isinstance(pl.get("hero_prop_tournament"), dict)
        rounds_list = list(pl.get("rounds") or [])
        early_lock = bool(pl.get("early_lock_blind_parity", False))
        has_completed_build = any(
            n.get("status") == "completed"
            and n.get("kind") in ("cad_mesh", "sculpt_3d", "tweak_engine", "render", "package")
            for n in nodes
        )
        # Validate whenever process_gates/strong_rounds enforced OR any build round / tournament / build completion has occurred
        if enforce_process_gates or enforce_strong_rounds or has_bt or has_hpt or len(rounds_list) > 0 or has_completed_build:
            # Keep backward compatibility for existing 4-round / 6-candidate fixture workflows when enforce_strong_rounds=False;
            # enforce full v8 Fable Goal v6 pre-build discipline (12 blockouts, 2 armour tournaments, real confirmation,
            # concept re-block, floor-first check) & v7 MINIMUM_ROUNDS_BY_DOMAIN strictly when enforce_strong_rounds=True,
            # and emit explicit advisory warnings otherwise!
            base_min = strong_min_rounds if enforce_strong_rounds else min_rounds
            check_rounds = base_min if (enforce_process_gates or enforce_strong_rounds or len(rounds_list) > 0 or has_completed_build) else 0
            eff_min_bt = min_bt if enforce_strong_rounds else min(6, min_bt)
            pv = validate_process_log(
                pl,
                require_blockout_tournament=req_bt,
                min_blockout_candidates=eff_min_bt,
                min_rounds=check_rounds,
                require_isolated_hero_prop_tournament=bool(req_hero_prop and (enforce_process_gates or enforce_strong_rounds or len(rounds_list) > 0 or has_completed_build)),
                min_hero_prop_candidates=min(6, min_bt),
                require_separate_helm_tournament=bool(req_sep_helm and enforce_strong_rounds),
                min_helm_candidates=min_bt,
                require_real_flat_confirmation=bool(req_real_conf and enforce_strong_rounds),
                require_concept_reblock=bool(req_reblock and enforce_strong_rounds),
                require_floor_first_check=bool(req_floor_first and enforce_strong_rounds),
            )
            for pe in pv["errors"]:
                err(pe["rule"], pe["message"])
            for pw in pv["warnings"]:
                warn(pw["rule"], pw["message"])
            if not enforce_strong_rounds and isinstance(pl.get("blockout_tournament"), dict):
                bt_d = pl["blockout_tournament"]
                bt_cnt = int(bt_d.get("candidate_count") or len(bt_d.get("candidates") or []))
                if bt_cnt < min_bt:
                    warn(
                        "process:below-v8-fable-blockout-target",
                        f"Domain '{domain_id}' logged {bt_cnt} blockout candidates; Forge v8.0 Fable Goal v6 target is >= {min_bt} distinct blockouts.",
                    )
                missing_v8: list[str] = []
                if req_sep_helm and not (bt_d.get("helm_candidates") and bt_d.get("helm_winner")):
                    missing_v8.append("separate 12-helm tournament (helm_candidates/helm_winner)")
                if req_real_conf and not bt_d.get("real_confirmation"):
                    missing_v8.append("real-peer flat/silhouette confirmation (real_confirmation)")
                if req_reblock and not bt_d.get("concept_reblock"):
                    missing_v8.append("concept variant re-blocking (concept_reblock)")
                if req_floor_first and not bt_d.get("floor_first_check"):
                    missing_v8.append("floor-first check (floor_first_check)")
                if missing_v8:
                    warn(
                        "process:missing-v8-prebuild-discipline",
                        f"Domain '{domain_id}' missing Forge v8.0 Fable Goal v6 pre-build fields: {', '.join(missing_v8)}.",
                    )
            if (
                not enforce_strong_rounds
                and strong_min_rounds > min_rounds
                and check_rounds > 0
                and len(rounds_list) >= min_rounds
                and len(rounds_list) < strong_min_rounds
                and not early_lock
            ):
                warn(
                    "process:below-v7-strong-round-target",
                    f"Domain '{domain_id}' logged {len(rounds_list)} rounds; Forge v7.0 Strong target is >= {strong_min_rounds} "
                    f"visual look-and-fix rounds (`MINIMUM_ROUNDS_BY_DOMAIN['{domain_id}'] = {strong_min_rounds}`).",
                )

    return {
        "ok": len(errors) == 0,
        "workflow_id": wf.get("workflow_id"),
        "revision": wf.get("revision", 1),
        "domain_id": domain_id,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }
