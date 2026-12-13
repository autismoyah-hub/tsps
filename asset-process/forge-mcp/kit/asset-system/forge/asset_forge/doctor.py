"""Zero-Context Environment Doctor & Cold-Start Agent Bootstrap for OSRS Asset Forge v9.2-frozen (84-Tool MCP).

Allows ANY AI agent or developer on ANY computer (Windows, macOS, Linux, with or without
`teacher-fable` or local OSRS caches) to immediately inspect capabilities and execute the
exact repeatable Goal v6 Strong TSPS OSRS asset pipeline with zero prior conversation context.
"""
from __future__ import annotations

import importlib.util
import json
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any

from . import MCP_BUILD, __version__
from .jev_tripwire import is_jev_tripwire_enabled
from .paths import (
    DOMAINS_DIR,
    FORGE_ROOT,
    PLAYBOOKS_DIR,
    best_python,
    get_arena_view_exe,
    get_blender_exe,
    get_default_gallery_root,
    get_ffmpeg_exe,
    get_fxpack_py,
    get_node_exe,
    get_research_items_exe,
    get_rev239_cache_dir,
    get_teacher_fable_root,
    get_tsps_repo_root,
    get_w1b_lab_exe,
    is_strict_isolation,
)
from .profiles import list_profiles
from .registry import list_domains, read_guide, verify_domain_lock


def _probe_module(mod_name: str) -> bool:
    return importlib.util.find_spec(mod_name) is not None


def _probe_blender_version(exe: Path | None) -> str | None:
    if not exe or not exe.is_file():
        return None
    try:
        p = subprocess.run([str(exe), "--version"], capture_output=True, text=True, timeout=15)
        first = (p.stdout or "").splitlines()
        return first[0].strip() if first else "unknown"
    except Exception:
        return None


def forge_doctor() -> dict[str, Any]:
    """Inspect local machine readiness across portable built-in tools & optional workstation harnesses."""
    tf = get_teacher_fable_root()
    blender = get_blender_exe()
    ffmpeg = get_ffmpeg_exe()
    node = get_node_exe()
    arena_view = get_arena_view_exe()
    w1b_lab = get_w1b_lab_exe(require_eclipse_track=False)
    research_items = get_research_items_exe()
    rev239_cache = get_rev239_cache_dir()
    tsps_repo = get_tsps_repo_root()
    dom_lock = verify_domain_lock()
    hf_token = False if is_strict_isolation() else (Path.home() / ".cache" / "huggingface" / "token").is_file()

    from .motion_labs import capabilities
    tf_tools: dict[str, bool] = {}
    if tf:
        for name, rel in (
            ("pathctl", "paths/pathctl.py"),
            ("tsps_budget", "tools/tsps_budget.py"),
            ("osrscache", "tools/osrscache.py"),
            ("stretchcheck", "tools/stretchcheck.py"),
            ("motiondelta", "tools/motiondelta.py"),
            ("cleancheck", "builds/research-clean/cleancheck.py"),
            ("visual_diversity_gate", "builds/creativity-dial-a038/visual-innovation/visual_diversity_gate.py"),
            ("npc_harness", "builds/research-npc/npc.py"),
        ):
            tf_tools[name] = (tf / rel).is_file()

    playbooks = sorted(p.stem for p in PLAYBOOKS_DIR.glob("*.md")) if PLAYBOOKS_DIR.is_dir() else []

    packer = get_fxpack_py()
    portable_ready = bool(dom_lock["ok"] and len(playbooks) == 10)
    return {
        "ok": portable_ready,
        "mode": "workstation_plus_portable" if (tf and any(tf_tools.values())) else "standalone_portable",
        "platform": {
            "os": platform.system(),
            "release": platform.release(),
            "python": sys.version.split()[0],
            "best_python": best_python(),
        },
        "forge": {
            "version": __version__,
            "mcp_build": MCP_BUILD,
            "root": str(FORGE_ROOT),
            "domains_dir": str(DOMAINS_DIR),
            "domain_lock_ok": dom_lock["ok"],
            "domain_count": dom_lock["count"],
            "embedded_playbooks": len(playbooks),
            "default_gallery_root": str(get_default_gallery_root()),
            "jev_tripwire_enabled_by_default": is_jev_tripwire_enabled(),
        },
        "python_libs": {
            "numpy": _probe_module("numpy"),
            "PIL": _probe_module("PIL"),
            "scipy": _probe_module("scipy"),
            "gradio_client": _probe_module("gradio_client"),
        },
        "external_tools": {
            "blender_exe": str(blender) if blender else None,
            "blender_version": _probe_blender_version(blender),
            "ffmpeg_exe": str(ffmpeg) if ffmpeg else None,
            "node_exe": str(node) if node else None,
            "arena_view_exe": str(arena_view) if arena_view else None,
            "fxpack_py": str(packer) if packer else None,
            "npc_study_paths_present": bool(arena_view and rev239_cache and packer),
            "w1b_lab_exe": str(w1b_lab) if w1b_lab else None,
            "motion_tracking": capabilities(),
            "research_items_exe": str(research_items) if research_items else None,
            "rev239_cache_dir": str(rev239_cache) if rev239_cache else None,
            "tsps_repo_root": str(tsps_repo) if tsps_repo else None,
            "hf_pro_token_present": hf_token,
            "teacher_fable_root": str(tf) if tf else None,
            "teacher_fable_tools": tf_tools,
        },
        "zero_context_guarantees": [
            "Pure-Python RS2 rev-239 model codec (decode/encode) works with zero external cache or tools.",
            "Built-in OSRS exact Gouraud software renderer works on any OS (Windows/macOS/Linux).",
            "Built-in TSPS wire packet (<= 60,000 B SAFE, 65,535 B HARD, 4 MiB login burst) verifier works offline.",
            "Built-in portable mesh & palette auditor (slivers, lumps, normals, L* dark-crush, Delta-L*) works offline.",
            "All 10 domain contracts (SHA-256 locked) + 10 full domain playbooks ship inside this repo.",
            "Owner feedback is optional. Keep any recorded owner grades separate from technical evidence.",
        ],
    }


def get_agent_bootstrap(domain_id: str | None = None, *, compact: bool = False) -> dict[str, Any]:
    """Return a single zero-context cold-start briefing for any AI agent connecting to this MCP."""
    from .registry import AUTHORSHIP
    if type(compact) is not bool:
        raise ValueError("compact must be a boolean")
    if compact:
        domains = [d["domain_id"] for d in list_domains()]
        if domain_id is None:
            return {"domains": domains, "next": "Call get_agent_bootstrap with domain_id and compact=true."}
        if domain_id not in domains:
            raise ValueError("Choose a domain from list_domains")
        card = FORGE_ROOT / "quickstarts" / f"{domain_id}.json"
        return {"domain_id": domain_id, "authorship": AUTHORSHIP,
                "next": {"name": "forge_doctor", "arguments": {}},
                "guide": {"name": "read_guide", "arguments": {"domain_id": domain_id}},
                "card": json.loads(card.read_text(encoding="utf-8"))}
    doc = forge_doctor()
    from .fable_craft import discover_trellis_runtime, get_fable_craft_info
    from .workflow import BLIND_JUDGE_ANTI_FOOLING_RUBRIC, MINIMUM_ROUNDS_BY_DOMAIN

    payload: dict[str, Any] = {
        "system": f"OSRS Asset Forge {MCP_BUILD} • v{__version__} base • Autonomous authorship development",
        "authorship": AUTHORSHIP,
        "fable_craft_quickstart": get_fable_craft_info()["quickstart_imports"],
        "boss_study": {
            "construct": "build_cad_asset with domain_id=boss_hd_static and boss_spec, following the playbook. Inspect both the native model and clay companion.",
            "compare": "render_native_fortis with npc_study=true and size_tiles. Use peer_npc_id with model_bins=[] for cached peers. Match focal and show_player.",
            "paths": "Configure OSRS_ARENA_VIEW, OSRS_CACHE_239 and OSRS_FXPACK_PY. Presence alone does not verify a render.",
            "review": "Keep first shows unchanged. Evaluate the repair on independent evidence.",
        },
        "trellis_route_b_runtime": discover_trellis_runtime(),
        "minimum_rounds_by_domain": MINIMUM_ROUNDS_BY_DOMAIN,
        "blind_judge_anti_fooling_rubric_p14": BLIND_JUDGE_ANTI_FOOLING_RUBRIC,
        "non_negotiable_rules": [
            AUTHORSHIP,
            "2. CALL `forge_get_playbook(domain_id)` FIRST AND FOLLOW THE FULL VERBATIM FABLE GOAL v6 STEP-BY-STEP METHOD! Always start from real same-function OSRS reference material, read the complete frozen v9.2 Goal v6 playbook (`forge_get_playbook(domain_id)` / `read_guide(domain_id)`), and import executable helpers from `asset_forge.fable_craft` (`trellis_route_b`, `boss_kit`, `armour_kit`, `weapon_kit`, `lair_kit`, `vfx_kit`, `ui_kit`, `anim_kit`, `look_and_fix`) before modeling. Do NOT use legacy one-shot prototype helpers for final flagship builds.",
            "3. Fable Goal v6 Pre-Build Discipline BEFORE r01: `armour_tweak` = 12 set blockouts + SEPARATE 12-helm tournament (`helm_candidates`/`helm_winner`) + `r01` bare-head fit check (`build_fitted_helm_shell` + `apply_female_helm_fit` + `build_swept_tapered_horns` + `build_layered_pauldron_ribs` + `build_faceted_chest_medallion` + `audit_armour_helm_taper_and_polish` + `check_bare_head_standoff` + `PosedClearanceSolver` + `diagnose_plate_hits` + `layout_donor_inventory_model` + `make_neutral_steel_bin`); `boss_hd_static` & `weapon_hd` = 12 blockouts + real-peer flat/silhouette confirmation (`real_confirmation`) + concept variant re-blocking (`concept_reblock`) before choosing; `room_lair_hd` = floor-first check (`floor_first_check` via `build_flagstone_cell`/`build_beveled_flagstone_floor` + `measure_boss_surround_luma`) + isolated `>= 6` hero-prop tournament (`hero_prop_candidates`) + `standing_object_inward_rotation` + `build_lair_sanctuary_ark`. Log via `forge_record_blockout_tournament`, iterate `>= MINIMUM_ROUNDS_BY_DOMAIN[domain_id]` look-and-fix rounds (`boss >= 8`, `weapon >= 8`, `armour >= 10`, `object >= 8`, `lair/anim/vfx/ui >= 6`) via `forge_record_round`, AND obey the FABLE BLIND-PANEL PARITY LOOP (`forge_record_blind_panel` + `check_blind_panel_parity`): NEVER stop early and ship when your blind panel loses (`overall_win_rate < 50%` or `colour_win_rate < 35%`) — run 2–4 more targeted rounds until `>= 50%` parity (or `>= 16` genuine rounds reached)!",
            "4. Forge v9.2 True Goal v6 Parity Executable Locks: Boss Route B (`trellis2_underlay_authored_planar`) uses the EXACT TRELLIS.2-Underlay + 100% Authored Clean Planar OSRS Craft architecture (matching `weapon_hd` 2-0 sweep & `boss-03 r22` / `boss-05 r04` / `boss-01 r25` / `limb-test f22`) — send the ACTUAL selected hero concept (LARGE, SOLID-COLOUR-BLOCKED anatomical zones, Open Profile Visibility) to TRELLIS.2 (`generate_trellis2_glb` 1024-res -> `glb_to_raw_npz(..., out_npz='work/raw-master.npz')`), extract exact numerical coordinates & top 4 swatches via `extract_raw_slice_landmarks('work/raw-master.npz', n_slices=16)`, NEVER ship raw QEM-decimated TRELLIS triangles (`reduce_and_paint_osrs_crisp` / `drop_floating_crumbs` remain legacy/diagnostic only!), instead author 100% clean planar OSRS geometry in Python/Blender (`Mesh` + `keeled_section` + `angular_loft` + `polar_zip_socket` + `sculpted_head_with_jaw` + `build_stepped_segmented_limb` proportioned directly to `raw-master.npz` + `build_splayed_claw_foot` + `build_boss_framed_wing` + `build_boss_ornate_shackle_and_chain` + `build_boss_cad_dorsal_structure` + `build_boss_cad_asymmetric_claw_or_weapon` open-V-gap crusher pincer + `2–10` tri glowing slit eyes), weld ONLY the continuous organic body+limbs+tail skin (`>= 65%` welded, `0/0/0` topology, keeping cloaks/framed wings/dorsal cages/shackles/weapons as clean separate `0/0/0` shells — NEVER Boolean+decimate across differently colored parts!), paint strictly by authored ring/band/part role (`paint_by_material_role` / `ramp_paint`, `<= 24` colours, true neutral/warm charcoal `S=0` or `H=0..8, S=1..2, L=6..14` NEVER slate-blue `H=39, L=18..26`, deep blood-oxblood `H=0` or `63`, `S=5..6`, `L=14..25` median `<= 26.0`, broad-family `major_family_Lstar_span >= 18.0`, ZERO cross-family zebra-striping, strict standard client lighting `ambient=64, contrast=850`), trace every round with `render_six_view_overlay` (`six_view_mean_iou >= 0.70`), and pass `audit_boss_authored_planar_craft(bin_path, six_view_mean_iou=...)` (`sawtooth_ratio <= 0.05`, `tiny_material_island_face_share <= 0.03`, `2,000 <= tris <= 3,860`, `unique_osrs_colors <= 24`, `pale_area_share <= 0.12`, `0/0/0` open/non-manifold/degenerate edges, `main_welded_share >= 0.65`, `six_view_mean_iou >= 0.70`, `material_band_contrast_ge_12_Lstar` `major_family_Lstar_span >= 18.0`, `no_bright_tomato_red_wash` `L <= 26.0`, `no_white_seam_slivers`, `crisp_fold_articulation_ok`, `no_cross_family_camouflage`, `no_slate_blue_body_drift`, plus `no_hollow_rear_cavity`, `no_sand_camouflage_mud`, `no_clashing_primary_split`, `no_camouflage_material_noise`), `verify_rear_lightness(min_rear_L=14)` (authentic dark obsidian/charcoal/timber rears `L=10..22` are VALID — NEVER bleach dark concepts into sea-green teal or chalky putty-grey!), `audit_boss_concept_color_fidelity` (`no_invented_teal_green_drift`, `dark_concept_keeps_dark_anchor` `p10_L <= 14.0` & `median_L <= 27.0`, `no_putty_grey_body_wash <= 30%`), `render_backface_cull_check` (`gcull.py`), `measure_boss_anatomy` (`sb_ours.py`), `audit_boss_per_view_families` (`vfam.py`), volumetric 3D mass `>= 0.42`, and anti-flat-red-slab/anti-drift guards; Weapons enforce `r01` `render_debug_sides_check`, `audit_weapon_grip_bare_zone` (`P10` `z=-12..45`), `audit_weapon_size_creep` (`P13`), `CANONICAL_WEAPON_STANCE_DONORS`, `>= 10 u` 3D head depth, burnished gold (`H=7..9, S=5..6, L=38..58`), bold focal crystal, `L <= 62` non-gem cap, and `>= 5.5 u` dark-anchored shaft; Armour prefers full-plate endgame donors (`Torva`, `Oathplate`, `Justiciar` — never bare-armed `Bandos` for full-plate sets) and enforces `build_fitted_helm_shell` (`BARE_HEAD_RINGS` with `+2.8 u` front setback for `1.5 u` eye pits), `apply_female_helm_fit`, razor-tapered `build_swept_tapered_horns` (never blunt paddle prongs), `build_layered_pauldron_ribs` over smooth-shaved pauldrons (never scattered primitive cone studs), converging cuirass chevrons framing ONE `build_faceted_chest_medallion`, `audit_armour_helm_taper_and_polish`, `PosedClearanceSolver`, `diagnose_plate_hits`, `layout_donor_inventory_model`, `make_neutral_steel_bin`, Ossuary r17 dark-steel restraint (`p10_L <= 24`, `median_L <= 34`, `tabard_L <= 38`, `<= 98 u` shoulders, anti-canary-yellow/primary-red guards), hole-free `shave()`, `check_neck_collar_coverage`, and female `jaw=0`; Lairs enforce `fable_lair_camera_lines`, `standing_object_inward_rotation`, `build_flagstone_cell`, `measure_boss_surround_luma` (24-px ring), `build_lair_sanctuary_ark`, monumental `>= 480 u` (`520 u` rec) dark basalt walls (`L=11..23`), dark beveled flagstones (`median_L <= 24`, `p10_L <= 14`), `warm_accent_share >= 3%`, and `dais_rim_height_u >= 16 u`; Animations enforce `anim_kit.audit_clip_liveliness`, `0xFFFD` `weights_sum==255`, `<= 48` bones, `1` part, `0.00 u` floor clamp, death sprawl without alpha fade; VFX require 5-stage (`vfx_kit`) kits with `>= 8` breakup fragments; UI requires authentic OSRS `#00c800`/`#c80000` HP bar (`ui_kit`, WCAG `>= 4.5:1`, 0 overflow) + native `36x32` icons.",
            "5. Default cost policy is $0.00 included tools only. JEV 1.14 tripwire is OFF by default; blind fresh-context pairwise judging (both colour AND neutral/silhouette control, balanced o1/o2 order, Pitfall P14 anti-fooling rubric, verbatim non-win quotes) is strictly advisory only.",
            "6. TSPS wire invariants: <= 60,000 B compressed per model packet (65,535 B hard ceiling), <= 4 MiB total login burst, animated TSPS NPCs MUST be 1 single model part.",
            "7. Always render exact Fable review-card layouts (`review-card.png`, plus `native-motion.webp` / `encounter.webp` if animated; `card_r17`-style full/game/helm/motion for armour, `handsheet` + `render_six_view_overlay` + close-up + motion + icon for weapons, Fortis multi-angle using canonical 2048-unit yaws `FORTIS_FOUR_YAWS_OSRS`/`BOSS_TOURNAMENT_YAWS_OSRS` + 1x game size beside real peer for bosses/objects/rooms) when cache is present, or stamp NO REAL PEER (STANDALONE MODE) on blank PCs, and report plainly what is worse than real OSRS benchmarks.",
        ],
        "recommended_execution_sequence": [
            "1. CALL `forge_get_playbook(domain_id)` FIRST alongside `forge_doctor` + `get_agent_bootstrap(domain_id)` + `resolve_profile(domain_id, ...)` -> load the full verbatim Fable Goal v6 / Forge v9.2 step-by-step method, SHA-256-locked contract, and auto-discovered native tools.",
            "2. Study real same-function rev-239 peers in native arena_view.exe / w1b_lab.exe / research_items.exe (measure scale, silhouette fill, flat-face ratio, lighting ambient/contrast, material palette, and review-card angles using OSRS 2048-unit yaws) before authoring.",
            "3. Execute the full Fable Goal v6 pre-build discipline BEFORE r01: 12 blockouts for armour/boss/weapon (two separate tournaments for armour sets + helms; real-peer flat/silhouette confirmation + concept variant re-blocking for boss/weapon; patterned floor-first check + >= 6 isolated hero-prop tournament for room_lair_hd), logging via `forge_record_blockout_tournament`.",
            "4. Author iteratively using `asset_forge.fable_craft` (`trellis_route_b` with `generate_trellis2_glb` -> `glb_to_raw_npz` -> `extract_raw_slice_landmarks` + `render_six_view_overlay` as 3D underlay for 100% authored clean planar bosses audited by `audit_boss_authored_planar_craft`, `boss_kit`, `armour_kit`, `weapon_kit`, `lair_kit`, `vfx_kit`, `ui_kit`, `anim_kit`) + headless Blender across `>= MINIMUM_ROUNDS_BY_DOMAIN[domain_id]` numbered rounds (`r01..r06/r08/r10+`), logging every round via `forge_record_round` with fresh-context blind '3 worst visible problems vs real peer' critiques, before/after sheets, and Pitfall P9 reversal checks.",
            "5. Run `lint_workflow(enforce_process_gates=True, enforce_strong_rounds=True)`, `run_gates(strict_domain_contract=True)`, balanced o1/o2 fresh-context blind panel (`forge_record_blind_panel` with Pitfall P14 rubric + Fable Blind-Panel Parity Loop), compose the exact Fable review card (`review-card.png`, plus `native-motion.webp` / `encounter.webp` if animated), and run `package_for_tsps` + `verify_sanitized_provenance` before the live check and optional review.",
        ],
        "doctor_summary": {
            "mode": doc["mode"],
            "blender": doc["external_tools"]["blender_version"],
            "ffmpeg": bool(doc["external_tools"]["ffmpeg_exe"]),
            "domain_lock_ok": doc["forge"]["domain_lock_ok"],
            "embedded_playbooks": doc["forge"]["embedded_playbooks"],
        },
        "available_profiles": list_profiles(),
        "domains": [d["domain_id"] for d in list_domains()],
    }
    if domain_id:
        payload["selected_domain_guide"] = read_guide(domain_id)
    return payload
