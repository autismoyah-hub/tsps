"""Declarative typed DAG Workflow Board for repeatable multi-domain OSRS asset creation."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import paths
from .paths import get_default_gallery_root
from .profiles import resolve_profile
from .registry import inspect_domain, workflow_stages


class RevisionConflictError(ValueError):
    """Raised when expected_revision does not match the workflow board's current revision."""


VALID_NODE_KINDS = {
    "reference",
    "concept",
    "image_ops",
    "sculpt_3d",
    "cad_mesh",
    "tweak_engine",
    "transcode",
    "paint_bake",
    "decimate_polish",
    "rig_animate",
    "gate",
    "render",
    "package",
    "media_encode",
    "genvas_byok",
    "owner_verdict",
}

STAGE_TO_DEFAULT_KIND = {
    "reference_pack": "reference",
    "native_creature_build": "cad_mesh",
    "inspect_and_revise_creature": "gate",
    "package_for_tsps": "package",
    "donor_real_set_selection": "reference",
    "boss_envelope_and_real_arena_benchmarks": "reference",
    "real_spotanim_benchmark_selection": "reference",
    "real_osrs_ui_reference_capture": "reference",
    "source_rev_decode_and_donor_audit": "reference",
    "concept_art": "concept",
    "concept_hero_and_apose": "concept",
    "concept_art_and_tile_plan": "concept",
    "concept_and_silhouette_scale_plan": "concept",
    "theme_and_creativity_spec": "concept",
    "layout_and_sprite_sheet_spec": "concept",
    "trellis2_4b_sculpt": "sculpt_3d",
    "dense_watertight_extract": "sculpt_3d",
    "blender_cad_build": "cad_mesh",
    "blender_cad_welded_relief": "cad_mesh",
    "blender_cad_weapon_only": "cad_mesh",
    "blender_chunked_architecture_build": "cad_mesh",
    "blender_volumetric_core_plus_sheath_build": "cad_mesh",
    "deterministic_sprite_and_widget_build": "cad_mesh",
    "tweak_engine_build_mf": "tweak_engine",
    "scale_and_anti_mud_transcode": "transcode",
    "classic_anim_lossless_transcode": "transcode",
    "micro_ao_and_hsl_bake": "paint_bake",
    "quad_coherent_micro_ao": "paint_bake",
    "semantic_segment_micro_ao_hsl": "paint_bake",
    "raycast_room_light_and_micro_ao_bake": "paint_bake",
    "organic_polish_and_stage23_review": "decimate_polish",
    "feature_weighted_qem_and_sliver_polish": "decimate_polish",
    "mount_and_mf_bvh_check": "decimate_polish",
    "mount_bvh_snap_encode": "package",
    "rig_partition_and_weights": "rig_animate",
    "choreograph_signature_sequences": "rig_animate",
    "keyframe_animation_and_alpha_fade": "rig_animate",
    "verify_gates": "gate",
    "icon_36x32_verify": "gate",
    "icon_and_contrast_audit": "gate",
    "motion_clearance_audit_mf": "gate",
    "stretchcheck_and_bvh_gate": "gate",
    "motiondelta_and_anticlone_gate": "gate",
    "boss_clearance_and_walkability_audit": "gate",
    "tsps_chunk_budget_and_verify": "gate",
    "motion_and_dissolve_audit": "gate",
    "native_render_lineup": "render",
    "native_render_lineup_mf": "render",
    "native_render_board_and_blind_gate": "render",
    "native_1280x840_mp4_showcase": "render",
    "native_and_tsps_camera_renders": "render",
    "head_to_head_benchmark_render_and_tsps_proof": "render",
    "tsps_live_ui_screenshot_proof": "render",
    "tsps_live_playback_proof": "render",
    "native_rev239_board_and_mp4": "render",
    "capture_frames_or_byok_dry_run_estimate": "media_encode",
    "encode_1280x840_h264_high": "media_encode",
    "full_decode_and_visual_frame_audit": "gate",
    "stage_sitting_review_page": "package",
    "owner_verdict": "owner_verdict",
}


def slugify(value: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return s or "asset"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def compute_workflow_hash(wf: dict[str, Any]) -> str:
    canonical = {
        "workflow_id": wf.get("workflow_id"),
        "domain_id": wf.get("domain_id"),
        "domain_sha256": wf.get("domain_sha256"),
        "asset_name": wf.get("asset_name"),
        "config": wf.get("config", {}),
        "nodes": [
            {
                "id": n["id"],
                "stage": n.get("stage"),
                "kind": n["kind"],
                "provider": n.get("provider"),
                "inputs": n.get("inputs", []),
                "params": n.get("params", {}),
            }
            for n in wf.get("nodes", [])
        ],
        "edges": wf.get("edges", []),
    }
    raw = json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _check_expected_revision(wf: dict[str, Any], expected_revision: int | None) -> None:
    if expected_revision is None:
        return
    cur = int(wf.get("revision", 1))
    if cur != int(expected_revision):
        raise RevisionConflictError(
            f"Revision conflict on workflow '{wf.get('workflow_id')}': expected revision {expected_revision}, "
            f"current revision is {cur}. Reload the workflow before mutating."
        )


def create_workflow(
    domain_id: str,
    asset_name: str,
    workspace_dir: str | Path | None = None,
    *,
    theme_world: str | None = None,
    creativity: int | None = None,
    rev_era: str = "rev239_osrs",
    polygon_tier: str = "balanced",
    scale_tiles: str | None = None,
    palette_guard: str = "strict_anti_crush",
    animation_track: str | None = None,
    concept_engine: str = "image_generator_subagent",
    target_revision: str | None = None,
    generator: str | None = None,
    allow_paid_byok: bool = False,
) -> dict[str, Any]:
    """Scaffold a complete, contract-locked, knob-resolved DAG workflow for any of the 10 domains."""
    contract = inspect_domain(domain_id)
    eff_creativity = 8 if creativity is None else int(creativity)
    prof = resolve_profile(
        domain_id,
        rev_era=rev_era,
        creativity=eff_creativity,
        polygon_tier=polygon_tier,
        scale_tiles=scale_tiles,
        palette_guard=palette_guard,
        animation_track=animation_track,
        concept_engine=concept_engine,
    )
    slug = slugify(asset_name)
    wf_id = f"{domain_id}-{slug}"
    ws = Path(workspace_dir) if workspace_dir else (get_default_gallery_root() / wf_id)
    ws.mkdir(parents=True, exist_ok=True)

    allowed_gens = contract["source_split"].get("allowed_generators", [])
    chosen_gen = generator or (allowed_gens[0] if allowed_gens else "local")

    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, str]] = []
    prev_id: str | None = None

    for idx, stage in enumerate(workflow_stages(contract, chosen_gen)):
        node_id = f"n{idx + 1:02d}_{stage}"
        kind = STAGE_TO_DEFAULT_KIND.get(stage, "package")
        provider = "local_included"
        if kind == "sculpt_3d":
            provider = "hf_pro_zerogpu_trellis2"
        elif kind == "concept":
            provider = concept_engine
        elif stage == "native_creature_build":
            provider = "local_included"
        elif kind == "cad_mesh":
            provider = "blender_5_2_headless"
        elif kind == "render":
            provider = "arena_view_native"
        elif kind == "gate":
            provider = "forge_gates"
        elif kind == "owner_verdict":
            provider = "owner_manual"

        params: dict[str, Any] = {}
        if domain_id == "boss_hd_static" and chosen_gen == "native_creature_skin":
            params["tools"] = {
                "reference_pack": ["research_npc_peers"],
                "concept_art": ["build_prompt"],
                "native_creature_build": ["build_cad_asset"],
                "native_render_lineup": ["render_native_fortis"],
                "inspect_and_revise_creature": ["inspect_creature_read", "trace_creature_cover",
                                                "pose_creature_region", "scout_creature_scale",
                                                "correct_creature_rest", "balance_creature_opening",
                                                "challenge_creature_view"],
                "verify_gates": ["audit_mesh_portable"],
                "package_for_tsps": ["package_for_tsps", "verify_creature_export", "inspect_creature_contact"],
            }.get(stage, [])
        if stage == "verify_gates":
            params["gates"] = list(contract.get("required_gates", []))
        elif stage == "owner_verdict":
            params["status"] = "pending_owner_verdict"
            params["rule"] = "Owner judgment of the native render is the ONLY acceptance."

        node = {
            "id": node_id,
            "stage": stage,
            "label": stage.replace("_", " ").title(),
            "kind": kind,
            "provider": provider,
            "inputs": [prev_id] if prev_id else [],
            "params": params,
            "status": "pending",
            "input_sha256": None,
            "artifacts": [],
            "receipt": None,
            "prompt_revisions": [],
            "updated_at": utc_now(),
        }
        nodes.append(node)
        if prev_id:
            edges.append({"from": prev_id, "to": node_id})
        prev_id = node_id

    wf: dict[str, Any] = {
        "schema_version": "2.0.0",
        "revision": 0,
        "workflow_id": wf_id,
        "asset_name": asset_name,
        "domain_id": domain_id,
        "domain_display_name": contract["display_name"],
        "domain_sha256": contract["_sha256"],
        "workspace_dir": str(ws),
        "created_at": utc_now(),
        "updated_at": utc_now(),
        "acceptance_status": "pending_owner_verdict",
        "config": {
            "generator": chosen_gen,
            "theme_world": theme_world,
            "creativity": creativity,
            "rev_era": rev_era,
            "polygon_tier": polygon_tier,
            "scale_tiles": prof["scale"]["name"],
            "palette_guard": palette_guard,
            "animation_track": prof["animation_track"],
            "concept_engine": concept_engine,
            "target_revision": target_revision or prof["era_spec"]["target_revision"],
            "allow_paid_byok": bool(allow_paid_byok),
            "spend_cap_usd": 0.0,
            "cost_policy": contract.get("default_cost_policy", "included_only_zero_usd"),
            "real_benchmarks": contract.get("render_benchmarks", []),
            "semantic_material_ramps": bool(
                contract.get("source_split", {}).get("require_semantic_material_ramps", False)
            ),
            "standalone_no_cache": bool(
                paths.is_strict_isolation() or paths.get_rev239_cache_dir() is None
            ),
            "has_real_game_reference": bool(
                (not paths.is_strict_isolation())
                and paths.get_rev239_cache_dir() is not None
                and contract.get("source_split", {}).get("require_real_game_reference", True)
            ),
            "has_clean_apose_concept": bool(
                chosen_gen != "native_creature_skin" and contract.get("source_split", {}).get("require_clean_apose_for_trellis2", False)
            ),
            "planned_parts": 1,
            "planned_tris_per_part": prof["computed_budgets"]["target_tris_per_part"],
            "ambient": prof["computed_budgets"]["ambient"],
            "contrast_stored": prof["computed_budgets"]["contrast_stored"],
            "planned_flat_face_ratio": 0.01,
            "planned_sequences": 0,
            "has_floating_halo": False,
            "uses_tex59_chest_core": False,
            "male_and_female_models": bool(
                contract.get("source_split", {}).get("require_male_and_female_models", False)
            ),
        },
        "nodes": nodes,
        "edges": edges,
        "process_log": {
            "blockout_tournament": None,
            "rounds": [],
            "early_lock_blind_parity": False,
            "early_lock_reason": None,
        },
    }
    save_workflow(wf)
    return wf


def workflow_path(workspace_dir: str | Path) -> Path:
    p = Path(workspace_dir)
    if p.suffix.lower() == ".json":
        return p
    return p / "workflow.json"


def save_workflow(wf: dict[str, Any], path: str | Path | None = None, *, bump_revision: bool = True) -> Path:
    if bump_revision:
        wf["revision"] = int(wf.get("revision", 0)) + 1
    wf["updated_at"] = utc_now()
    wf["workflow_sha256"] = compute_workflow_hash(wf)
    dst = workflow_path(path or wf["workspace_dir"])
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(wf, indent=2) + "\n", encoding="utf-8")
    return dst


def load_workflow(path_or_dir: str | Path) -> dict[str, Any]:
    p = workflow_path(path_or_dir)
    if not p.is_file():
        raise FileNotFoundError(f"Workflow file not found: {p}")
    wf = json.loads(p.read_text(encoding="utf-8"))
    wf.setdefault("revision", 1)
    return wf


def add_node(
    wf: dict[str, Any],
    node_id: str,
    kind: str,
    label: str,
    *,
    stage: str | None = None,
    provider: str = "local_included",
    inputs: list[str] | None = None,
    params: dict[str, Any] | None = None,
    expected_revision: int | None = None,
) -> dict[str, Any]:
    _check_expected_revision(wf, expected_revision)
    if kind not in VALID_NODE_KINDS:
        raise ValueError(f"Invalid node kind '{kind}'. Valid kinds: {sorted(VALID_NODE_KINDS)}")
    if any(n["id"] == node_id for n in wf["nodes"]):
        raise ValueError(f"Node '{node_id}' already exists in workflow '{wf['workflow_id']}'")
    existing_ids = {n["id"] for n in wf["nodes"]}
    in_list = list(inputs or [])
    for src in in_list:
        if src not in existing_ids:
            raise ValueError(f"Input node '{src}' does not exist")
    node = {
        "id": node_id,
        "stage": stage or node_id,
        "label": label,
        "kind": kind,
        "provider": provider,
        "inputs": in_list,
        "params": dict(params or {}),
        "status": "pending",
        "input_sha256": None,
        "artifacts": [],
        "receipt": None,
        "prompt_revisions": [],
        "updated_at": utc_now(),
    }
    wf["nodes"].append(node)
    for src in in_list:
        wf["edges"].append({"from": src, "to": node_id})
    save_workflow(wf)
    return node


def update_workflow(
    wf: dict[str, Any],
    *,
    config_patch: dict[str, Any] | None = None,
    node_updates: dict[str, dict[str, Any]] | None = None,
    process_log_patch: dict[str, Any] | None = None,
    expected_revision: int | None = None,
) -> dict[str, Any]:
    _check_expected_revision(wf, expected_revision)
    if config_patch:
        wf.setdefault("config", {}).update(config_patch)
    if process_log_patch:
        wf.setdefault("process_log", {"blockout_tournament": None, "rounds": [], "early_lock_blind_parity": False}).update(process_log_patch)
    if node_updates:
        by_id = {n["id"]: n for n in wf["nodes"]}
        for nid, patch in node_updates.items():
            if nid not in by_id:
                raise KeyError(f"Unknown node id '{nid}'")
            node = by_id[nid]
            if "params" in patch and isinstance(patch["params"], dict):
                old_prompt = node.get("params", {}).get("prompt")
                new_prompt = patch["params"].get("prompt")
                if old_prompt and new_prompt and old_prompt != new_prompt:
                    node.setdefault("prompt_revisions", []).append(
                        {"prompt": old_prompt, "replaced_at": utc_now()}
                    )
                node.setdefault("params", {}).update(patch["params"])
            for k in ("label", "provider", "status", "artifacts", "receipt"):
                if k in patch:
                    node[k] = patch[k]
            node["updated_at"] = utc_now()
    save_workflow(wf)
    return wf


def record_blockout_tournament(
    wf: dict[str, Any],
    candidates: list[str],
    blind_votes: list[dict[str, Any]],
    *,
    winner: str,
    judged_at_gameplay_scale: bool = True,
    neutral_or_silhouette_control: bool = True,
    verbatim_non_win_quotes: list[str] | None = None,
    hero_prop_candidates: list[str] | None = None,
    helm_candidates: list[str] | None = None,
    helm_winner: str | None = None,
    real_confirmation: dict[str, Any] | bool | str | None = None,
    concept_reblock: dict[str, Any] | bool | str | None = None,
    floor_first_check: dict[str, Any] | bool | str | None = None,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Record the pre-build blockout tournament in both `look_and_fix_ledger.json` and `workflow.json`."""
    from .fable_craft.look_and_fix import LookAndFixSession

    sess = LookAndFixSession(wf["workspace_dir"])
    entry = sess.record_blockout_tournament(
        candidates,
        blind_votes,
        winner=winner,
        judged_at_gameplay_scale=judged_at_gameplay_scale,
        neutral_or_silhouette_control=neutral_or_silhouette_control,
        verbatim_non_win_quotes=verbatim_non_win_quotes,
        hero_prop_candidates=hero_prop_candidates,
        helm_candidates=helm_candidates,
        helm_winner=helm_winner,
        real_confirmation=real_confirmation,
        concept_reblock=concept_reblock,
        floor_first_check=floor_first_check,
        timestamp=timestamp,
    )
    pl = wf.setdefault("process_log", {})
    pl["blockout_tournament"] = entry
    if sess.data.get("hero_prop_tournament"):
        pl["hero_prop_tournament"] = sess.data["hero_prop_tournament"]
    save_workflow(wf)
    return entry


def record_build_round(
    wf: dict[str, Any],
    round_id: str,
    *,
    summary: str,
    defects_targeted: list[str],
    worst_3_problems_vs_peer: list[str] | None = None,
    blind_critique_quotes: list[str] | None = None,
    pair_votes: list[dict[str, Any]] | None = None,
    before_png: str | Path | None = None,
    after_png: str | Path | None = None,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Record one numbered iterative look-and-fix round (`r01..r04+`) into both ledger and `workflow.json`."""
    from .fable_craft.look_and_fix import LookAndFixSession

    sess = LookAndFixSession(wf["workspace_dir"])
    res = sess.record_round(
        round_id,
        summary=summary,
        defects_targeted=defects_targeted,
        worst_3_problems_vs_peer=worst_3_problems_vs_peer,
        blind_critique_quotes=blind_critique_quotes,
        pair_votes=pair_votes,
        before_png=before_png,
        after_png=after_png,
        timestamp=timestamp,
    )
    wf.setdefault("process_log", {})["rounds"] = list(sess.data.get("rounds", []))
    save_workflow(wf)
    return res


ALLOWED_FRESH_SUBAGENT_BACKENDS = frozenset({
    "codex",
    "spawn_agent",
    "antigravity",
    "claudeagent",
    "research",
    "claude",
    "subagent",
    "fresh_subagent",
})
DISALLOWED_BLIND_PANEL_BACKEND_TOKENS = frozenset({"jev", "self"})

# Pitfall P14 Anti-Fooling Blind Judge Rubric (Forge v7.0-frozen)
BLIND_JUDGE_ANTI_FOOLING_RUBRIC = (
    "Do NOT be fooled by bright pastel/neon colours or taller silhouette alone. "
    "Penalize plain single-shape hooks on sticks, flat donor recolours with pasted triangles, "
    "stiff T-pose mannequins, generic brown chests, and cartoon palettes. "
    "Reward sculpted 3D multi-part relief depth, grounded high-contrast OSRS "
    "dark-metal/crimson/bone/gold craft, and unmistakable flagship raid-drop character."
)

# Fable Blind-Panel Parity Loop Guard (Forge v7.5-frozen)
FABLE_PARITY_LOOP_MIN_OVERALL_WIN_RATE = 0.50
FABLE_PARITY_LOOP_MIN_COLOUR_WIN_RATE = 0.35
FABLE_PARITY_LOOP_MAX_ROUNDS = 16
FABLE_PARITY_LOOP_DIRECTIVE = (
    "Fable Parity Loop: your blind panel is below 50% parity against real OSRS peers (overall/colour). "
    "Do NOT ship yet — read the verbatim judge flaws, run 2–4 more targeted look-and-fix rounds fixing "
    "the #1 named defect, and re-run the blind panel until >= 50% parity (or >= 16 rounds reached)!"
)


def _is_colour_blind_vote(v: dict[str, Any]) -> bool:
    """Return True when a structured blind-panel vote entry represents a full-colour comparison."""
    if v.get("is_colour") is True or v.get("is_color") is True:
        return True
    if v.get("is_colour") is False or v.get("is_color") is False:
        return False
    neutral_tokens = ("neutral", "silhouette", "grey", "gray", "clay", "unlit_clay")
    for key in ("mode", "condition", "category", "type", "panel", "track", "control"):
        raw = str(v.get(key) or "").strip().lower()
        if raw:
            if any(t in raw for t in neutral_tokens):
                return False
            if "colour" in raw or "color" in raw:
                return True
    pair_raw = str(v.get("pair") or v.get("name") or v.get("label") or "").strip().lower()
    if pair_raw:
        if any(t in pair_raw for t in neutral_tokens):
            return False
        if "colour" in pair_raw or "color" in pair_raw:
            return True
    return False

# Minimum iterative visual look-and-fix rounds for Goal v6 Strong parity (Forge v7.0-frozen)
MINIMUM_ROUNDS_BY_DOMAIN: dict[str, int] = {
    "boss_hd_static": 8,
    "weapon_hd": 8,
    "armour_tweak": 10,
    "object_furniture": 8,
    "room_lair_hd": 6,
    "boss_animation_a22": 6,
    "vfx_spotanim": 6,
    "ui_interface": 6,
}


def get_minimum_rounds_for_domain(domain_id: str, *, default: int = 4) -> int:
    """Return the v7.0-frozen minimum visual look-and-fix round count for `domain_id`."""
    return int(MINIMUM_ROUNDS_BY_DOMAIN.get(str(domain_id), default))


def build_blind_judge_prompt(
    domain_id: str,
    *,
    task_instruction: str = "Compare Image A vs Image B at true 1x gameplay scale and enlarged views.",
) -> str:
    """Return a blind pairwise judge prompt embedding the mandatory Pitfall P14 anti-fooling rubric."""
    return (
        f"[Blind OSRS Asset Judge — domain: {domain_id}]\n"
        f"{task_instruction}\n"
        f"ANTI-FOOLING RUBRIC (Pitfall P14): {BLIND_JUDGE_ANTI_FOOLING_RUBRIC}\n"
        "Report your pick (A or B), concrete craft differences, and the 3 worst visible defects."
    )


def _validate_blind_panel_backend(judge_backend: str) -> dict[str, Any]:
    """Validate `judge_backend` for `record_blind_panel`: allow fresh-context subagent backends,
    reject `jev`/`self`/`single_turn`, and preserve the Rule 6 external-upload privacy guard."""
    from .visual_judge import BLOCKED_EXTERNAL_SERVICES, check_upload_privacy_guard

    jb_raw = str(judge_backend or "").strip()
    jb_low = jb_raw.lower()
    if not jb_raw or ".." in jb_low:
        return {
            "ok": False,
            "status": "rejected_invalid_blind_panel_backend",
            "error": f"Invalid blind panel judge_backend {judge_backend!r}.",
        }

    # Preserve Rule 6 external-service privacy guard first (always block external URLs & vendors)
    if (
        any(b in jb_low for b in BLOCKED_EXTERNAL_SERVICES)
        or "://" in jb_low
        or any(tld in jb_low for tld in (".ai", ".com", ".net", ".org", ".io"))
    ):
        return check_upload_privacy_guard(jb_raw, contains_cache_or_peer_renders=True)

    # Explicitly reject non-blind / single-turn / JEV / self-judge backends
    jb_norm = jb_low.replace("-", "_")
    tokens = [t for t in re.split(r"[/:\s\-_]+", jb_low) if t]
    if any(t in DISALLOWED_BLIND_PANEL_BACKEND_TOKENS for t in tokens) or "single_turn" in jb_norm or "singleturn" in jb_norm:
        return {
            "ok": False,
            "status": "rejected_disallowed_blind_panel_backend",
            "error": (
                f"Disallowed blind panel judge_backend '{judge_backend}': 'jev', 'self', and 'single_turn' are forbidden. "
                "Use a fresh-context subagent backend (e.g. 'codex', 'spawn_agent', 'antigravity', 'research', 'claude', "
                "'subagent', 'fresh_subagent')."
            ),
        }

    # Allow exact or prefixed fresh-context subagent backends
    if jb_norm in ALLOWED_FRESH_SUBAGENT_BACKENDS or any(
        jb_norm.startswith(f"{b}{sep}") for b in ALLOWED_FRESH_SUBAGENT_BACKENDS for sep in ("/", ":", "_")
    ):
        return {"ok": True, "provider": jb_raw, "cost_usd": 0.0, "privacy_class": "fresh_subagent_blind_panel"}

    # Fallback to strict Rule 6 privacy guard (blocks unknown/external APIs)
    return check_upload_privacy_guard(jb_raw, contains_cache_or_peer_renders=True)


def record_blind_panel(
    workspace_or_wf: dict[str, Any] | str | Path,
    *,
    domain_id: str | None = None,
    votes: list[dict[str, Any]] | None = None,
    wins: int | None = None,
    losses: int | None = None,
    splits: int | None = None,
    colour_wins: int | None = None,
    colour_votes: int | None = None,
    b_rate: float | None = None,
    b_picks: int | None = None,
    total_votes: int | None = None,
    table_md: str | Path | None = None,
    verbatim_non_win_quotes: list[str] | None = None,
    model_bins: list[str | Path] | None = None,
    native_renders: dict[str, str | Path] | None = None,
    judge_backend: str = "antigravity/fresh-subagent-blind-panel",
    renderer_mode: str | None = None,
    notes: str = "",
) -> dict[str, Any]:
    """Record a completed balanced `o1`/`o2` fresh-subagent blind panel (`judge/table.md` + vote tally + B-rate + verbatim non-win quotes).

    For a review, supply votes as closed pairwise ticket IDs. Legacy author
    summaries are retained for diagnosis but cannot establish a panel.
    Strictly ADVISORY ONLY: `acceptance_status` is ALWAYS `"pending_owner_verdict"`.
    """
    from .provenance import sha256_file as _sha256_file

    wf: dict[str, Any] | None = None
    if isinstance(workspace_or_wf, dict):
        wf = workspace_or_wf
        ws = Path(wf["workspace_dir"])
        eff_domain = domain_id or str(wf.get("domain_id") or "")
    else:
        p_in = Path(workspace_or_wf)
        if p_in.suffix.lower() == ".json" and p_in.is_file():
            wf = load_workflow(p_in)
            ws = Path(wf["workspace_dir"])
            eff_domain = domain_id or str(wf.get("domain_id") or "")
        else:
            ws = p_in
            cand_wf = ws / "workflow.json"
            if cand_wf.is_file():
                try:
                    wf = load_workflow(cand_wf)
                except Exception:
                    wf = None
            eff_domain = domain_id or (str(wf.get("domain_id") or "") if wf else "")

    ws.mkdir(parents=True, exist_ok=True)

    # Rule 6 privacy guard + fresh-subagent allowlist (rejects jev/self/single_turn & unauthorized external APIs)
    priv = _validate_blind_panel_backend(str(judge_backend))
    if not priv.get("ok"):
        return {"gate": "visual_judge", "ok": False, **priv}

    # Parse structured votes if supplied
    v_list = list(votes or [])
    ticketed = any(isinstance(v, dict) and "ticket_id" in v for v in v_list)
    if ticketed:
        from .judge_ledger import panel_ballots
        try:
            if any(n is not None for n in (wins, losses, splits, total_votes, colour_wins, colour_votes, b_picks, b_rate)):
                raise ValueError("Do not submit totals with panel tickets")
            if any(not isinstance(v, dict) or set(v) != {"ticket_id"} for v in v_list):
                raise ValueError("Each panel vote must contain only ticket_id")
            v_list = panel_ballots(ws, [v["ticket_id"] for v in v_list])
        except (ValueError, TypeError, KeyError, OSError, AttributeError) as exc:
            return {"gate": "visual_judge", "ok": False, "status": "invalid_panel_evidence", "error": str(exc)}
        verbatim_non_win_quotes = [v["rationale"] for v in v_list if v["result"] != "win"]
    o1_cnt = 0
    o2_cnt = 0
    calc_wins = 0
    calc_losses = 0
    calc_splits = 0
    calc_b_picks = 0
    calc_total_judges = 0
    calc_colour_votes = 0
    calc_colour_wins = 0
    for v in v_list:
        if not isinstance(v, dict):
            continue
        order_tag = str(v.get("order") or v.get("candidate_side") or "").strip().lower()
        if order_tag in ("o1", "a", "left", "candidate_a"):
            o1_cnt += 1
        elif order_tag in ("o2", "b", "right", "candidate_b"):
            o2_cnt += 1
        if "o1" in v:
            o1_cnt += 1
        if "o2" in v:
            o2_cnt += 1
        out_res = str(v.get("result") or v.get("outcome") or "").strip().lower()
        is_win = out_res in ("win", "candidate", "ours", "pass")
        if is_win:
            calc_wins += 1
        elif out_res in ("loss", "peer", "opponent", "lose"):
            calc_losses += 1
        elif out_res in ("split", "tie", "draw", "no_signal"):
            calc_splits += 1
        if _is_colour_blind_vote(v):
            calc_colour_votes += 1
            if is_win:
                calc_colour_wins += 1
        # Track raw B-position picks across j1/j2 or winner fields
        for k_pick in ("pick", "winner", "j1", "j2", "o1", "o2"):
            pv = v.get(k_pick)
            if isinstance(pv, str) and pv.strip():
                pl = pv.strip().upper()
                if pl in ("A", "B", "A_BETTER", "B_BETTER"):
                    calc_total_judges += 1
                    if pl.startswith("B"):
                        calc_b_picks += 1

    eff_wins = int(wins) if wins is not None else calc_wins
    eff_losses = int(losses) if losses is not None else calc_losses
    eff_splits = int(splits) if splits is not None else calc_splits
    eff_total = int(total_votes) if total_votes is not None else max(len(v_list), eff_wins + eff_losses + eff_splits)
    eff_colour_votes = int(colour_votes) if colour_votes is not None else calc_colour_votes
    eff_colour_wins = int(colour_wins) if colour_wins is not None else calc_colour_wins
    colour_win_rate = round(eff_colour_wins / eff_colour_votes, 4) if eff_colour_votes > 0 else None
    eff_b_picks = int(b_picks) if b_picks is not None else calc_b_picks
    if b_rate is not None:
        eff_b_rate = round(float(b_rate), 4)
    elif calc_total_judges > 0:
        eff_b_rate = round(eff_b_picks / calc_total_judges, 4)
    elif eff_total > 0 and b_picks is not None:
        eff_b_rate = round(eff_b_picks / eff_total, 4)
    else:
        eff_b_rate = 0.5

    balanced_orders = ticketed and o1_cnt == o2_cnt and o1_cnt > 0

    quotes = [str(q).strip() for q in (verbatim_non_win_quotes or []) if str(q).strip()]
    has_non_wins = (eff_losses + eff_splits) > 0
    non_win_quotes_ok = (len(quotes) > 0) if has_non_wins else True

    # Resolve or write judge/table.md
    table_path: Path
    if table_md is not None:
        cand_p = Path(str(table_md))
        if cand_p.is_file():
            table_path = cand_p
        else:
            table_path = ws / "judge" / "table.md"
            table_path.parent.mkdir(parents=True, exist_ok=True)
            table_path.write_text(str(table_md).rstrip() + "\n", encoding="utf-8")
    else:
        table_path = ws / "judge" / "table.md"
        table_path.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            f"# {'Ticketed comparison' if ticketed else 'Unverified author summary'} ({eff_domain or 'asset'})",
            "",
            f"- **Vote Tally:** `{eff_wins}` wins / `{eff_losses}` losses / `{eff_splits}` splits (`{eff_total}` total)",
            f"- **B-Position Rate:** `{eff_b_rate:.1%}`",
            f"- **Judge Backend:** `{judge_backend}` (advisory only; owner judgment is the sole acceptance)",
            f"- **Anti-Fooling Rubric (Pitfall P14):** {BLIND_JUDGE_ANTI_FOOLING_RUBRIC}",
            "",
            "## Verbatim Non-Win Quotes",
        ]
        if quotes:
            lines.extend(f"- \"{q}\"" for q in quotes)
        else:
            lines.append("- *(none — zero non-wins recorded)*")
        table_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    table_sha = _sha256_file(table_path)

    model_hashes: dict[str, str] = {}
    for b in (model_bins or []):
        bp = Path(b)
        if bp.is_file():
            model_hashes[bp.name] = _sha256_file(bp)
    render_hashes: dict[str, str] = {}
    render_paths_str: dict[str, str] = {}
    for k, rp in (native_renders or {}).items():
        p_r = Path(rp)
        if p_r.is_file():
            render_hashes[str(k)] = _sha256_file(p_r)
            render_paths_str[str(k)] = str(p_r)

    win_rate = round(eff_wins / max(eff_total, 1), 4) if eff_total > 0 else 0.0
    overall_win_rate = win_rate

    # Determine current look-and-fix round count from workflow or ledger
    from .fable_craft.look_and_fix import LEDGER_FILENAME

    lp = ws / LEDGER_FILENAME
    round_count = 0
    if wf is not None:
        round_count = len((wf.get("process_log") or {}).get("rounds") or [])
    if round_count == 0 and lp.is_file():
        try:
            led_probe = json.loads(lp.read_text(encoding="utf-8"))
            round_count = len(led_probe.get("rounds") or [])
        except Exception:
            pass

    overall_below_parity = bool(eff_total > 0 and overall_win_rate < FABLE_PARITY_LOOP_MIN_OVERALL_WIN_RATE)
    colour_below_parity = bool(
        eff_colour_votes > 0
        and colour_win_rate is not None
        and colour_win_rate < FABLE_PARITY_LOOP_MIN_COLOUR_WIN_RATE
    )
    parity_below_threshold = bool(overall_below_parity or colour_below_parity)
    max_rounds_reached = bool(round_count >= FABLE_PARITY_LOOP_MAX_ROUNDS)
    needs_more_refinement = bool(parity_below_threshold and not max_rounds_reached)
    remediation_directive = FABLE_PARITY_LOOP_DIRECTIVE if needs_more_refinement else None

    checks = {
        "privacy_guard_ok": True,
        "pairwise_tickets_checked": ticketed,
        "has_votes": eff_total >= 2,
        "balanced_o1_o2_orders": bool(balanced_orders),
        "table_md_exists": table_path.is_file(),
        "verbatim_non_win_quotes_logged": bool(non_win_quotes_ok),
    }
    ok = all(checks.values())
    warnings: list[str] = []
    if eff_b_rate > 0.72 or eff_b_rate < 0.28:
        warnings.append(f"High position bias detected in blind panel (B-rate={eff_b_rate:.1%}); discount splits and trust only unanimous order-swapped agreements.")
    if needs_more_refinement and remediation_directive:
        warnings.append(remediation_directive)
    elif parity_below_threshold and max_rounds_reached:
        warnings.append(
            f"Fable Parity Loop max-rounds handoff reached (round_count={round_count} >= {FABLE_PARITY_LOOP_MAX_ROUNDS}): "
            f"overall_win_rate={overall_win_rate:.1%}"
            + (f", colour_win_rate={colour_win_rate:.1%}" if colour_win_rate is not None else "")
            + ". Honest handoff allowed — report plainly what remains weaker than real OSRS peers."
        )

    eff_renderer = renderer_mode or (
        "native_rev239_w1b_lab" if eff_domain in ("weapon_hd", "armour_tweak") else "native_rev239_arena_view"
    )
    rec_path = ws / "blind_panel_receipt.json"
    receipt = {
        "schema": "forge_v62_blind_panel_receipt",
        "gate": "visual_judge",
        "source": "ticketed_pairwise_panel" if ticketed else "unverified_author_summary",
        "ok": ok,
        "status": ("unverified_author_summary" if not ticketed else
                   "incomplete_blind_panel" if not ok else
                   "needs_more_refinement" if needs_more_refinement else "ready_to_show_advisory"),
        "advisory_only": True,
        "requires_jev_ticket": False,
        "acceptance_status": "pending_owner_verdict",
        "domain_id": eff_domain,
        "judge_backend": str(judge_backend),
        "renderer_mode": eff_renderer,
        "table_md_path": str(table_path),
        "table_md_sha256": table_sha,
        "receipt_path": str(rec_path),
        "vote_tally": {
            "wins": eff_wins,
            "losses": eff_losses,
            "splits": eff_splits,
            "total": eff_total,
            "win_rate": win_rate,
            "overall_win_rate": overall_win_rate,
            "colour_wins": eff_colour_wins,
            "colour_votes": eff_colour_votes,
            "colour_win_rate": colour_win_rate,
            "o1_count": o1_cnt,
            "o2_count": o2_cnt,
            "balanced_orders": bool(balanced_orders),
        },
        "overall_win_rate": overall_win_rate,
        "colour_wins": eff_colour_wins,
        "colour_votes": eff_colour_votes,
        "colour_win_rate": colour_win_rate,
        "round_count": round_count,
        "max_parity_loop_rounds": FABLE_PARITY_LOOP_MAX_ROUNDS,
        "parity_below_threshold": parity_below_threshold,
        "needs_more_refinement": needs_more_refinement,
        "remediation_directive": remediation_directive,
        "b_picks": eff_b_picks,
        "b_rate": eff_b_rate,
        "anti_fooling_rubric_p14": BLIND_JUDGE_ANTI_FOOLING_RUBRIC,
        "verbatim_non_win_quotes": quotes,
        "votes": v_list,
        "model_file_sha256s": model_hashes,
        "native_render_sha256s": render_hashes,
        "native_render_paths": render_paths_str,
        "checks": checks,
        "warnings": warnings,
        "notes": str(notes),
        "recorded_at": utc_now(),
    }
    rec_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")

    # Sync summary into workflow.json & look_and_fix_ledger.json when present
    bp_summary = {
        "ok": ok,
        "receipt_path": str(rec_path),
        "table_md_path": str(table_path),
        "table_md_sha256": table_sha,
        "vote_tally": receipt["vote_tally"],
        "overall_win_rate": overall_win_rate,
        "colour_win_rate": colour_win_rate,
        "needs_more_refinement": needs_more_refinement,
        "remediation_directive": remediation_directive,
        "b_rate": eff_b_rate,
        "verbatim_non_win_quotes": quotes,
        "recorded_at": receipt["recorded_at"],
    }
    if wf is not None:
        wf.setdefault("process_log", {})["blind_panel"] = bp_summary
        save_workflow(wf)

    if lp.is_file():
        try:
            led = json.loads(lp.read_text(encoding="utf-8"))
            led["blind_panel"] = bp_summary
            led["updated_at"] = utc_now()
            lp.write_text(json.dumps(led, indent=2) + "\n", encoding="utf-8")
        except Exception:
            pass
    return receipt


def inspect_node(wf: dict[str, Any], node_id: str) -> dict[str, Any]:
    for n in wf["nodes"]:
        if n["id"] == node_id:
            downstream = [e["to"] for e in wf["edges"] if e["from"] == node_id]
            return {**n, "downstream": downstream}
    raise KeyError(f"Node '{node_id}' not found in workflow '{wf['workflow_id']}'")
