#!/usr/bin/env python3
"""Pure-stdlib JSON-RPC 2.0 Local Stdio MCP Server for OSRS Asset Forge development build.

Zero-context, cross-platform (Windows/macOS/Linux) all-domain OSRS & TSPS asset production engine:
- Discovery & Onboarding: forge_doctor, get_agent_bootstrap, list_domains, inspect_domain, read_guide,
  list_profiles, resolve_profile
- Typed DAG Boards: create_workflow, add_node, update_workflow, lint_workflow, estimate, run_workflow,
  run_status, inspect_node
- Prompts & Free Image Ops: build_prompt, lint_prompt, make_guide, cutout_white_to_alpha, split_sheet,
  make_icon_36x32, verify_icon_36x32, make_contact_sheet, make_slate_bg
- Standalone OSRS 3D Engine & TSPS Packager: render_osrs_model, audit_mesh_portable,
  clean_and_encode_glb, package_for_tsps, run_gates
- Visual Review & Gallery: render_canvas, render_gallery_index, list_gallery, genvas_status
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

FORGE_ROOT = Path(__file__).resolve().parent.parent
if str(FORGE_ROOT) not in sys.path:
    sys.path.insert(0, str(FORGE_ROOT))

from asset_forge import MCP_BUILD  # noqa: E402
from asset_forge.authoring_schema import BEAT_PROPERTIES, FLOW_TOOL  # noqa: E402
from asset_forge.first_look import AUDIT, PREPARE  # noqa: E402
from asset_forge.room_schema import ROOM_TOOLS  # noqa: E402
from asset_forge.quality_lab import QUALITY_TOOL, evaluate_quality_experiment  # noqa: E402
from asset_forge.research_peers import PEER_TOOL, research_npc_peers  # noqa: E402
from asset_forge.creature_change import READ_TOOL, inspect_creature_read  # noqa: E402
from asset_forge.creature_edit import POSE_TOOL, pose_creature_region  # noqa: E402
from asset_forge.creature_scale import SCALE_TOOL, scout_creature_scale  # noqa: E402
from asset_forge.creature_cover import COVER_TOOL, trace_creature_cover  # noqa: E402
from asset_forge.creature_export import EXPORT_TOOL, verify_creature_export  # noqa: E402
from asset_forge.creature_contact import CONTACT_TOOL, inspect_creature_contact  # noqa: E402
from asset_forge.creature_rest import REST_TOOL, correct_creature_rest  # noqa: E402
from asset_forge.creature_clearance import CLEARANCE_TOOL, balance_creature_opening  # noqa: E402
from asset_forge.creature_challenge import CHALLENGE_TOOL, challenge_creature_view  # noqa: E402
from asset_forge.doctor import forge_doctor, get_agent_bootstrap  # noqa: E402
from asset_forge.estimator import estimate_workflow  # noqa: E402
from asset_forge.gallery import list_gallery, render_canvas_html, render_gallery_index  # noqa: E402
from asset_forge.genvas_bridge import genvas_status  # noqa: E402
from asset_forge.linter import lint_workflow  # noqa: E402
from asset_forge.profiles import list_profiles, resolve_profile  # noqa: E402
from asset_forge.prompts import build_prompt, lint_prompt  # noqa: E402
from asset_forge.registry import inspect_domain, list_domains, read_guide  # noqa: E402
from asset_forge.workflow import (  # noqa: E402
    add_node,
    create_workflow,
    inspect_node,
    load_workflow,
    update_workflow,
)

_DRAW_OFFSETS = {"type":"array", "minItems":1, "maxItems":64, "uniqueItems":True,
                 "items":{"type":"integer","minimum":0,"maximum":398}}
_MOTION_BEATS = {"type":"object", "minProperties":1, "additionalProperties":False,
                 "properties":{r:_DRAW_OFFSETS for r in ("idle","walk","attack","death")},
                 "description":"Extra draw offsets by role, in addition to regular samples. The first draw shows key 1."}


TOOLS: list[dict[str, Any]] = [
    *ROOM_TOOLS,
    PEER_TOOL,
    READ_TOOL,
    POSE_TOOL,
    SCALE_TOOL,
    EXPORT_TOOL,
    CONTACT_TOOL,
    REST_TOOL,
    CLEARANCE_TOOL,
    CHALLENGE_TOOL,
    COVER_TOOL,
    FLOW_TOOL,
    QUALITY_TOOL,
    PREPARE,
    AUDIT,
    {
        "name": "inspect_effect_trace",
        "description": "Compare a recorded tile-locked cast with a five-stage scene. Inspect queued and started events, fine player positions and timing gaps.",
        "inputSchema": {
            "type": "object", "additionalProperties": False,
            "properties": {
                "trace_file": {"type": "string"}, "scene_file": {"type": "string"},
                "effects_file": {"type": "string"}, "intent": {"enum": ["still", "leave"]},
                "launch_cycle": {"type": "integer", "minimum": 0},
            },
            "required": ["trace_file", "scene_file", "effects_file", "intent"],
        },
    },
    {
        "name": "forge_doctor",
        "description": "Zero-context machine diagnostics: checks OS, Python/NumPy/PIL, Blender, ffmpeg, domain lock, 10 embedded playbooks, and optional workstation harness.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "get_agent_bootstrap",
        "description": "Start here. Omit domain_id to list choices. Supply a domain_id for a short research, construction and repair card. Request compact=false only for the earlier reconstruction workflow.",
        "inputSchema": {
            "type": "object",
            "properties": {"domain_id": {"type": "string"}, "compact": {"type": "boolean", "default": True}},
        },
    },
    {
        "name": "list_domains",
        "description": "List all 10 SHA-256-locked OSRS asset creation domains, required stages, gates, and allowed/forbidden generators.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "inspect_domain",
        "description": "Read the full SHA-256-locked JSON contract for one domain (budgets, source split, forbidden shortcuts, gates).",
        "inputSchema": {
            "type": "object",
            "properties": {"domain_id": {"type": "string"}},
            "required": ["domain_id"],
        },
    },
    {
        "name": "read_guide",
        "description": "Read a domain's locked contract + self-contained portable playbook (works on any computer with zero external files) + local workstation briefs if present.",
        "inputSchema": {
            "type": "object",
            "properties": {"domain_id": {"type": "string"}},
            "required": ["domain_id"],
        },
    },
    {
        "name": "list_profiles",
        "description": "List all adjustable Forge production knobs: rev_eras (2007_classic, rev239_osrs, r561_hd, r601_hd, r614_hd), creativity 1..10, polygon_tiers, scale_tiles, palette_guards, and concept engines.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "resolve_profile",
        "description": "Compute concrete contract-safe budgets, triangle targets, ambient/contrast lighting, and prompt directives for any domain + knob combination.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "domain_id": {"type": "string"},
                "rev_era": {"type": "string"},
                "creativity": {"type": "integer"},
                "polygon_tier": {"type": "string"},
                "scale_tiles": {"type": "string"},
                "palette_guard": {"type": "string"},
                "animation_track": {"type": "string"},
                "concept_engine": {"type": "string"},
                "target_engine": {"type": "string"},
            },
            "required": ["domain_id"],
        },
    },
    {
        "name": "create_workflow",
        "description": "Scaffold a complete, contract-locked, knob-resolved DAG workflow.json (revision=1) for any of the 10 domains.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "domain_id": {"type": "string"},
                "asset_name": {"type": "string"},
                "workspace_dir": {"type": "string"},
                "theme_world": {"type": "string"},
                "creativity": {"type": "integer"},
                "rev_era": {"type": "string"},
                "polygon_tier": {"type": "string"},
                "scale_tiles": {"type": "string"},
                "palette_guard": {"type": "string"},
                "animation_track": {"type": "string"},
                "concept_engine": {"type": "string"},
                "target_revision": {"type": "string"},
                "generator": {"type": "string"},
                "allow_paid_byok": {"type": "boolean"},
            },
            "required": ["domain_id", "asset_name"],
        },
    },
    {
        "name": "add_node",
        "description": "Add a typed node to an existing workflow DAG with optional optimistic concurrency expected_revision check.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workflow": {"type": "string"},
                "node_id": {"type": "string"},
                "kind": {"type": "string"},
                "label": {"type": "string"},
                "stage": {"type": "string"},
                "provider": {"type": "string"},
                "inputs": {"type": "array", "items": {"type": "string"}},
                "params": {"type": "object"},
                "expected_revision": {"type": "integer"},
            },
            "required": ["workflow", "node_id", "kind", "label"],
        },
    },
    {
        "name": "update_workflow",
        "description": "Patch workflow config or node artifacts/status/params with optimistic expected_revision check, prompt revision history, and immediate lint feedback.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workflow": {"type": "string"},
                "config_patch": {"type": "object"},
                "node_updates": {"type": "object"},
                "expected_revision": {"type": "integer"},
                "return_lint": {"type": "boolean"},
            },
            "required": ["workflow"],
        },
    },
    {
        "name": "lint_workflow",
        "description": "Pre-flight & process contract linter: catches forbidden generators, missing refs/A-pose, prompt slop/RGB-transparent traps, post-hoc blockouts, 1-shot (<4 rounds) builds, budget overflows, unauthorized paid APIs, and lock drift.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workflow": {"type": "string"},
                "enforce_process_gates": {"type": "boolean"},
            },
            "required": ["workflow"],
        },
    },
    {
        "name": "estimate",
        "description": "Dry-run USD cost estimator (enforces $0.00 default spend_cap_usd) AND TSPS wire/login-burst packet byte estimator.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workflow": {"type": "string"},
                "existing_bins": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["workflow"],
        },
    },
    {
        "name": "run_workflow",
        "description": "Validate (lint + estimate) and execute runnable local DAG nodes with content-hashed caching and optional partial --from-node reruns.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workflow": {"type": "string"},
                "dry_run": {"type": "boolean"},
                "execute_scripts": {"type": "boolean"},
                "from_node": {"type": "string"},
                "force_rerun": {"type": "boolean"},
                "model_bins": {"type": "array", "items": {"type": "string"}},
                "named_models": {"type": "object"},
                "named_stocks": {"type": "object"},
                "run_cleancheck": {"type": "boolean"},
                "rear34_png": {"type": "string"},
                "parity_pair": {"type": "array", "items": {"type": "string"}},
                "icon_png": {"type": "string"},
                "motion_args": {"type": "object"},
                "stretch_args": {"type": "object"},
            },
            "required": ["workflow"],
        },
    },
    {
        "name": "run_status",
        "description": "Report workflow revision, node completion counts, provenance SHA-256, and acceptance status (always pending_owner_verdict until owner grades).",
        "inputSchema": {
            "type": "object",
            "properties": {"workflow": {"type": "string"}},
            "required": ["workflow"],
        },
    },
    {
        "name": "run_gates",
        "description": "Run dual-mode hard gates (works standalone on any machine + workstation cross-checks): domain lock, Path 1 lock, lossless rev-239 round-trip, TSPS wire budget, cleancheck/portable audit, diversity, rear34 L* floor, 0 px parity, 36x32 icon, stretchcheck, motiondelta.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model_bins": {"type": "array", "items": {"type": "string"}},
                "named_models": {"type": "object"},
                "named_stocks": {"type": "object"},
                "candidate_names": {"type": "array", "items": {"type": "string"}},
                "peer_names": {"type": "array", "items": {"type": "string"}},
                "creativity": {"type": "integer"},
                "room": {"type": "boolean"},
                "json_dir": {"type": "string"},
                "run_cleancheck": {"type": "boolean"},
                "cleancheck_name": {"type": "string"},
                "flat_face_range": {"type": "array", "items": {"type": "number"}},
                "unarmed": {"type": "boolean"},
                "workflow_path": {"type": "string"},
                "rear34_png": {"type": "string"},
                "parity_pair": {"type": "array", "items": {"type": "string"}},
                "icon_png": {"type": "string"},
                "motion_args": {"type": "object"},
                "stretch_args": {"type": "object"},
                "domain_id": {"type": "string"},
                "strict_domain_contract": {"type": "boolean"},
                "contract_deviations": {"type": "array", "items": {"type": "object"}},
                "blind_review_receipt": {"type": "string"},
                "tsps_live_receipt": {"type": "string"},
                "extra_receipts": {"type": "object"},
            },
        },
    },
    {
        "name": "render_osrs_model",
        "description": "Standalone pure-Python/NumPy exact OSRS Gouraud software renderer: renders Front-3/4, Rear-3/4, Side, Gameplay-1x, 2x2 review sheet, and optional crisp 36x32 icon directly from ANY rev-239 `.bin` on ANY computer.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model_bin": {"type": "string"},
                "out_dir": {"type": "string"},
                "ambient": {"type": "integer"},
                "contrast_stored": {"type": "integer"},
                "size": {"type": "integer"},
                "title": {"type": "string"},
                "also_icon_36x32": {"type": "boolean"},
                "fixed_extent_u": {"type": "number"},
                "show_tile_grid": {"type": "boolean"},
            },
            "required": ["model_bin", "out_dir"],
        },
    },
    {
        "name": "audit_mesh_portable",
        "description": "Standalone OSRS mesh, palette, anti-crush CIELAB, shell/lump, sliver, open/non-manifold edge, round-trip, and TSPS wire packet auditor â€” works on ANY computer with zero external caches.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model_bin": {"type": "string"},
                "domain_id": {"type": "string"},
                "ambient": {"type": "integer"},
                "contrast_stored": {"type": "integer"},
                "max_sliver_share": {"type": "number"},
                "max_flat_ratio": {"type": "number"},
                "max_below_L14": {"type": "number"},
                "max_front_below_L14": {"type": "number"},
                "max_small_lumps": {"type": "integer"},
                "room": {"type": "boolean"},
            },
            "required": ["model_bin"],
        },
    },
    {
        "name": "clean_and_encode_glb",
        "description": "Production GLB -> OSRS single-skin cleaner (Blender headless): hole-sealed voxel single-shell (small_lumps=0) -> quadriflow -> watertight exterior shrinkwrap -> crease-protected Taubin + Sun et al. bilateral denoising -> 128-ray BVH hemispherical Micro-AO -> MRF region-aware UV color-blocking -> TSPS-SAFE rev-239 `.bin` + OSRS renders + audit.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "glb_path": {"type": "string"},
                "out_bin": {"type": "string"},
                "target_height_u": {"type": "number"},
                "target_quads": {"type": "integer"},
                "rev_era": {"type": "string"},
                "polygon_tier": {"type": "string"},
                "palette_guard": {"type": "string"},
                "voxel_size": {"type": "number"},
                "ao_rays": {"type": "integer"},
                "semantic_palette": {"type": "object"},
                "ambient": {"type": "integer"},
                "contrast_stored": {"type": "integer"},
                "render_dir": {"type": "string"},
                "attach_cad_bin": {"type": "string"},
                "weapon_height_ratio": {"type": "number"},
                "weapon_grip_frac": {"type": "number"},
            },
            "required": ["glb_path", "out_bin"],
        },
    },
    {
        "name": "package_for_tsps",
        "description": "Assemble a verified, drop-in TSPS deployment pack (`tsps-pack/`) for any of the 10 domains: validated `.bin` files, domain TSPS JSON definition, crisp `36x32` icon, OSRS 2x2 renders, `tsps-manifest.json`, and `SHA256SUMS.txt`.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "domain_id": {"type": "string"},
                "asset_name": {"type": "string"},
                "out_dir": {"type": "string"},
                "model_bins": {"type": "array", "items": {"type": "string"}},
                "icon_png": {"type": "string"},
                "sprite_files": {"type": "array", "items": {"type": "string"}},
                "anim_files": {"type": "array", "items": {"type": "string"}},
                "motion_kit": {"type":"object", "description":"For boss_animation_a22 supply motion (compiled motion.json path) and a free npc_id. Pass the one weighted model and matching base_model_id. Exports a standalone plugin for deferred registration, model and four clips. The host triggers both one-shots. No live installation."},
                "media_files": {"type": "array", "items": {"type": "string"}},
                "rev_era": {"type": "string"},
                "creativity": {"type": "integer"},
                "polygon_tier": {"type": "string", "enum": ["classic_low","balanced","flagship_max"], "description": "For controlled static bosses. Supply boss_spec and native_study for verification."},
                "boss_spec": {"type": "string", "description": "Original authored JSON including boss_plan. Rebuilds the exact reviewed model under the requested controls."},
                "scale_tiles": {"type": "string"},
                "palette_guard": {"type": "string"},
                "npc_scale": {"type": "integer", "minimum": 1, "maximum": 65535, "description": "Uniform NPC model scale matching the reviewed render. Default 128."},
                "static_npc_id": {"type": "integer", "minimum": 50000, "maximum": 65534, "description": "Include a static boss custom-definitions fragment and hash-named model assets. Reserve a free ID locally."},
                "object_pair": {"type": "object", "description": "Two hinged object models in closed.bin, open.bin order. Supply study (native scenery study.json), closed and open (study keys), loc_ids (two reserved IDs in the same order). The server must implement Open and Close."},
                "room_kit": {"type": "object", "description": "Static type 10 room_chunk. Supply study (five cameras, all three actor modes), kit key as key, loc_start, solid piece names, vacant_region ID and walkable_rects (inclusive W,S,E,N offsets about tile 32,32). Keep actions and journey from stage_room intact. Actions alone give feedback. A journey checks exact stops and can replace an inventory item if exchange is declared. Optional deck_checks maps deck names to lists of backdrop piece names. Inspect geometry_clearance in the manifest. Supply all models in build order and no lighting overrides. Writes a new map square. Verify vacancy before installing."},
                "held_item_id": {"type": "integer", "minimum": 50000, "maximum": 65534, "description": "Include a custom-items fragment. Supply an unused local ID and male, female, ground models in order."},
                "held_study": {"type": "string", "description": "Detailed local held study.json from render_w1b_studio."},
                "held_icon": {"type": "string", "description": "JSON result from render_native_item_icon with exact_model true. Also supply icon_png."},
                "armour_set": {"type": "object", "description": "One detailed native outfit study path under study and three records under helm, body and legs, each with name, item_id, base_item_id, icon_receipt and icon_png. Supply all nine models in slot order, each male/female/ground."},
                "native_study": {"type": "string", "description": "Optional local study.json for a static NPC. Check model hashes, play cameras, footprint, scale and lighting before packaging. Private frames stay out of the pack."},
                "base_model_id": {"type": "integer"},
                "ambient": {"type": "integer"},
                "contrast_stored": {"type": "integer"},
                "animation_id": {"type": "integer"},
                "sequence_ids": {"type": "object"},
            },
            "required": ["domain_id", "asset_name", "out_dir"],
        },
    },
    {
        "name": "build_prompt",
        "description": "Generate and auto-lint a knob-calibrated strict-OSRS prompt spec (modes: concept_grid_2x2, hero_concept, trellis2_apose, object_sheet, targeted_edit; supports rev_era, creativity 1..10, polygon_tier, scale_tiles).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "domain_id": {"type": "string"},
                "asset_name": {"type": "string"},
                "mode": {"type": "string"},
                "target_model": {"type": "string"},
                "rev_era": {"type": "string"},
                "creativity": {"type": "integer"},
                "polygon_tier": {"type": "string"},
                "scale_tiles": {"type": "string"},
                "palette_guard": {"type": "string"},
                "theme_world": {"type": "string"},
                "palette_hex": {"type": "array", "items": {"type": "string"}},
                "materials_desc": {"type": "string"},
                "silhouette_desc": {"type": "string"},
                "body_plan": {"type": "string", "description": "Static boss hero or concept grid anatomy. Replaces the default humanoid proportions for creatures."},
                "creature_role": {"enum": ["ambient", "elite", "raid"], "description": "For static creatures with a body_plan. Match the intended job without a triangle target in the drawing."},
                "creativity_focus": {"type": "string", "minLength": 1, "maxLength": 180, "description": "Name the feature whose shape should respond to creativity. Static boss hero or concept grid only. Keep this identical for a controlled series."},
                "reference_roles": {"type": "array", "items": {"type": "string"}},
                "sheet_items": {"type": "array", "items": {"type": "string"}},
                "sheet_grid": {"type": "string"},
                "ground_patch": {"type": "string"},
                "bg_hex": {"type": "string"},
                "edit_change": {"type": "string"},
                "edit_preserve": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["domain_id", "asset_name"],
        },
    },
    {
        "name": "lint_prompt",
        "description": "Lint an image generation prompt against strict-OSRS + Genvas hygiene rules.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string"},
                "target_model": {"type": "string"},
                "ref_count": {"type": "integer"},
                "is_trellis_apose": {"type": "boolean"},
            },
            "required": ["prompt"],
        },
    },
    {
        "name": "make_guide",
        "description": "Generate a free local silent placement guide PNG (corners or envelopes, zero text/labels) + .guide.json for multi-asset sheet generation.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "out_png": {"type": "string"},
                "cols": {"type": "integer"},
                "rows": {"type": "integer"},
                "width": {"type": "integer"},
                "height": {"type": "integer"},
                "style": {"type": "string"},
                "margin_px": {"type": "integer"},
                "gutter_px": {"type": "integer"},
            },
            "required": ["out_png"],
        },
    },
    {
        "name": "cutout_white_to_alpha",
        "description": "Flood-fill outer flat background AND enclosed pure-white interior holes (key bows, lantern loops, compass rings) to crisp alpha=0 with 0 semi-transparent halo pixels.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "src_img": {"type": "string"},
                "dst_png": {"type": "string"},
                "threshold": {"type": "integer"},
                "remove_interior_white": {"type": "boolean"},
            },
            "required": ["src_img", "dst_png"],
        },
    },
    {
        "name": "split_sheet",
        "description": "Split a transparent or white-bg sheet PNG into individual pieces (alpha connected components or grid) and write pieces.json preserving exact bbox & pivot_in_source.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "source_png": {"type": "string"},
                "out_dir": {"type": "string"},
                "names": {"type": "array", "items": {"type": "string"}},
                "mode": {"type": "string"},
                "cols": {"type": "integer"},
                "rows": {"type": "integer"},
                "min_area": {"type": "integer"},
                "pad": {"type": "integer"},
            },
            "required": ["source_png", "out_dir"],
        },
    },
    {
        "name": "make_icon_36x32",
        "description": "Crop, interior-hole cutout, auto-orient diagonal if needed, resize, and auto-verify an exact crisp 36x32 OSRS icon (>=82% diagonal, 0 halo px).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "src_img": {"type": "string"},
                "dst_png": {"type": "string"},
                "bg_threshold": {"type": "integer"},
                "remove_interior_white": {"type": "boolean"},
                "auto_orient_diagonal": {"type": "boolean"},
            },
            "required": ["src_img", "dst_png"],
        },
    },
    {
        "name": "verify_icon_36x32",
        "description": "Hard gate for OSRS 36x32 icons: exact 36x32 dimensions, 0 semi-transparent halo pixels, and >= 82% diagonal span.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "icon_png": {"type": "string"},
                "check_bank_readability": {
                    "type": "boolean",
                    "description": "also require numeric contrast of the icon against the #3E3529 bank slot colour",
                },
            },
            "required": ["icon_png"],
        },
    },
    {
        "name": "make_contact_sheet",
        "description": "Compose a labeled visual side-by-side comparison contact sheet PNG.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "labeled_images": {"type": "array", "items": {"type": "object"}},
                "out_png": {"type": "string"},
                "cols": {"type": "integer"},
                "cell_w": {"type": "integer"},
                "cell_h": {"type": "integer"},
                "title": {"type": "string"},
            },
            "required": ["labeled_images", "out_png"],
        },
    },
    {
        "name": "make_slate_bg",
        "description": "Flood-fill pure #FFFFFF outer background to #36404E slate for TRELLIS.2 /preprocess_image silhouette fallback.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "src_img": {"type": "string"},
                "dst_img": {"type": "string"},
            },
            "required": ["src_img", "dst_img"],
        },
    },
    {
        "name": "render_canvas",
        "description": "Render an interactive lightbox visual node-canvas HTML board showing every node, knob badges, A/B compare panels, TSPS meters, and gate receipts.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workflow": {"type": "string"},
                "out_html": {"type": "string"},
            },
            "required": ["workflow"],
        },
    },
    {
        "name": "render_gallery_index",
        "description": "Render a master HTML review hub linking every saved workflow canvas board under gallery_root.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "gallery_root": {"type": "string"},
                "out_html": {"type": "string"},
                "title": {"type": "string"},
                "subtitle": {"type": "string"},
                "enforce_visual_judge": {"type": "boolean", "default": True},
                "enforce_card_completeness": {"type": "boolean", "default": True},
            },
        },
    },
    {
        "name": "list_gallery",
        "description": "List all saved Forge workflow boards and visual canvas HTMLs in the gallery root.",
        "inputSchema": {
            "type": "object",
            "properties": {"gallery_root": {"type": "string"}},
        },
    },
    {
        "name": "inspect_node",
        "description": "Inspect one node's inputs, downstream dependents, parameters, artifacts, prompt_revisions, and verification receipt.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workflow": {"type": "string"},
                "node_id": {"type": "string"},
            },
            "required": ["workflow", "node_id"],
        },
    },
    {
        "name": "compare_held_focus",
        "description": "Compare two saved native held focus reports from the same study. Check named detail, optional motion_checks on both fits, wearer coverage and mesh damage. No artistic score.",
        "inputSchema": {"type":"object","required":["before","after"],"additionalProperties":False,
                        "properties":{"before":{"type":"string"},"after":{"type":"string"}}}
    },
    {
        "name": "trace_held_motion",
        "description": "Rebuild and check native fitted bytes. Scan standing, walk, run and cast keyframes for actor contact by named region on both fits. Requires ECLIPSE_TRACK W1B. Optionally check named pairs for projected separation.",
        "inputSchema":{"type":"object","required":["held_spec","report","stance","contact_parts"],"additionalProperties":False,
                       "properties":{"held_spec":{"type":"string"},"report":{"type":"string"},"stance":{"type":"string"},"inspect_pairs":{"type":"array","maxItems":8,"items":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"string"}}},"contact_parts":{"type":"array","items":{"type":"string"}}}}
    },
    {
        "name": "find_held_references",
        "description": "Start an original magical held prop from one sentence. Retrieve private native icons and fit handles from a rev239 cache. Use a fresh local directory.",
        "inputSchema":{"type":"object","required":["brief","out_dir"],"additionalProperties":False,
                       "properties":{"brief":{"type":"string"},"out_dir":{"type":"string"},
                                     "probe_tracking":{"type":"boolean","default":False,"description":"Check for native posed geometry on both fits of the reference. Still studies remain available if unsupported."},
                                     "reference_ids":{"type":"array","maxItems":7,"uniqueItems":True,
                                       "items":{"type":"integer","minimum":0},"description":"Optional exact fitted reference IDs. Does not change the stance."},
                                     "stance":{"type":"string","enum":["shadow","sangstaff","nmstaff"]},"rev_era":{"type":"string","enum":["rev239_osrs"]}}}
    },
    {
        "name": "inspect_held_slot",
        "description": "Measure clipped model pixels by exact native overscan. Supply one ground file and up to twelve complete rev239 cameras.",
        "inputSchema":{"type":"object","required":["model_bin","cameras"],"additionalProperties":False,
                       "properties":{"sheet_png":{"type":"string","description":"Optional new PNG. Compare bare and outlined native icons at 1x and 4x with margin and connectivity checks."},"repair":{"type":"boolean","description":"For one clipped camera try offsets and verify candidates natively."},"model_bin":{"type":"string"},"cameras":{"type":"array","minItems":1,"maxItems":12,"items":{"type":"object"}}}}
    },
    {
        "name": "sculpt_held_art",
        "description": "Resolve original twisted rails into editable native lofts. Pivot regions or reshape paths and folded panels with displacement knots and linked anchors. Writes a fresh sibling JSON for build_cad_asset. See weapon_hd playbook.",
        "inputSchema": {"type":"object","required":["source","destination"],"additionalProperties":False,
            "properties":{"source":{"type":"string"},"destination":{"type":"string"},"preserve":{"type":"boolean","description":"Try local thickness or twist edits for collapsing faces in ground and both fits. Inspect remaining and recheck contact."},
                          "edit":{"type":"object","oneOf":[{"required":["shape"]},{"required":["names","axis","pivot","degrees"]}],
                                  "properties":{"shape":{"type":"array","items":{"type":"object"},"description":"Ordered {names,axis,knots:[[station,dx,dy,dz],...]}, {name,links:[null,[part,index],...]} or splice {name,span:[first,last],replace:[full rows],bands:[roles],carry:[[part,oldIndex,newIndex]]}. See held playbook."},"names":{"type":"array","items":{"type":"string"}}, "axis":{"type":"array","items":{"type":"number"}},"pivot":{"type":"array","items":{"type":"number"}},"degrees":{"type":"number"}}},
                          "polygon_tier":{"type":"string","enum":["classic_low","balanced","flagship_max"]},
                          "creativity":{"type":"integer","minimum":1,"maximum":10}}}
    },
    {
        "name": "build_cad_asset",
        "description": "Build an authored static boss from a local boss_spec JSON, or build a Blender CAD model in other supported domains. Boss outputs include native colour, clay, named surface ranges and surface_contacts. Inspect self_pairs and examples before controlled export. See the boss playbook for the authoring grammar.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "domain_id": {"type": "string", "enum": ["object_furniture", "weapon_hd", "room_lair_hd", "vfx_spotanim", "boss_hd_static", "armour_tweak"]},
                "boss_spec": {"type": "string", "description": "Local JSON with reference_png, palette and named branching skins, sweeps, folded plates, grid panels or lofts with sockets. A loft tip may use nodes and plates for a continuous cap with raised bevels. A panel may include panel_positions mapping higher tiers to equally sized xyz grids. A named boss part may use era_shapes with one surface each for 2007_classic and rev239_osrs. Both target rev-239. Required for boss_hd_static."},
                "held_spec": {"type": "string", "description": "Local held-item surface JSON for weapon_hd, including male_fit, female_fit and reference_png. Use a new name ending in -master.bin."},
                "armour_spec": {"type": "string", "description": "Original labelled rings and reliefs for two fitted costumes with local rig references. For armour_tweak use out_bin as a new output directory."},
                "hinged_spec": {"type": "string", "description": "Original hinged scenery with reference_png, palette, pivot [depth,height], opening angle, and named parts grouped as base, lid or inside. For object_furniture supply a new directory as out_bin."},
                "room_spec": {"type": "string", "description": "For room_lair_hd supply a JSON file with reference_png, palette and pieces. Each has key, at [[east,north,rotation]], ambient, contrast and parts (sections, sweep or indexed facets). Use a fresh out_bin directory."},
                "out_bin": {"type": "string"},
                "archetype": {"type": "string"},
                "palette": {"type": "string"},
                "rev_era": {"type": "string"},
                "creativity": {"type": "integer"},
                "polygon_tier": {"type": "string"},
                "scale_tiles": {"type": "string"},
                "palette_guard": {"type": "string"},
                "priority": {"type": "integer"},
                "ao_rays": {"type": "integer"},
                "render_dir": {"type": "string"},
                "title": {"type": "string"},
                "vfx_frames": {"type": "integer"},
            },
            "required": ["domain_id", "out_bin"],
        },
    },
    {
        "name": "tweak_armour_mf",
        "description": "Standalone parametric Male+Female(+Ground) donor armour tweak engine preserving bone skinning and donor material/visor boundaries, adding creativity silhouette flair, anti-crush RS2 HSL ramps, and Before-vs-After comparison board.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "male_donor_bin": {"type": "string"},
                "female_donor_bin": {"type": "string"},
                "out_dir": {"type": "string"},
                "ground_donor_bin": {"type": "string"},
                "primary_hex": {"type": "string"},
                "trim_hex": {"type": "string"},
                "accent_hex": {"type": "string"},
                "rev_era": {"type": "string"},
                "creativity": {"type": "integer"},
                "palette_guard": {"type": "string"},
                "asset_name": {"type": "string"},
            },
            "required": ["male_donor_bin", "female_donor_bin", "out_dir"],
        },
    },
    {
        "name": "compile_native_effects",
        "description": "Build charge, travel, warning, impact and residue from a data-only labelled classic mesh and key recipe. Exports native graphics and a TSPS asset fragment. See vfx_spotanim.",
        "inputSchema": {
            "type": "object",
            "properties": {"spec_file":{"type":"string"}, "out_dir":{"type":"string"}},
            "required": ["spec_file","out_dir"]
        },
    },
    {
        "name": "render_native_effects",
        "description": "Capture a linked event in the native rev239 arena with an animated actor, a stationary player outside its footprint, a named tile and a timed set of compiled graphics or native peer IDs. See vfx_spotanim.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "cache_dir":{"type":"string"}, "scene_file":{"type":"string"},
                "out_dir":{"type":"string"}, "effects_file":{"type":"string"}
            },
            "required": ["cache_dir","scene_file","out_dir"]
        },
    },
    {
        "name": "render_native_motion",
        "description": "Read a private prepacked rev239 motion cache. Map role names to [sequence, cycles]. Set samples for evenly spaced inspection, or stride=2 for 25 fps playback. The standing player has an independent idle clock.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "cache_dir": {"type":"string"}, "npc_id": {"type":"integer"},
                "clips": {"type":"object"}, "size": {"type":"integer"}, "out_dir": {"type":"string"},
                "yaw": {"type":"integer"}, "stride": {"type":"integer"},
                "samples": {"type":"integer"}, "focal": {"type":"integer"},
                "beats": _MOTION_BEATS,
                "include_last":{"type":"boolean","description":"Include the last drawable offset before advancing to the next role."},
                "companion":{"type":"boolean","description":"Set false on both captures for a separate view without the player."}
            },
            "required": ["cache_dir","npc_id","size","clips","out_dir"]
        },
    },
    {
        "name": "inspect_motion_trace",
        "description": "Compare sampled roles and timing with the mounted SHA256SUMS.txt digest. Include death in order to bracket the last key and the final identical pose until client absence. Use a new output path.",
        "inputSchema":{"type":"object","properties":{
            "package":{"type":"string"},"package_sha256":{"type":"string"},
            "trace_file":{"type":"string"},"out_file":{"type":"string"},
            "order":{"type":"array","minItems":1,"items":{"enum":["idle","walk","attack","death"]}}
        },"required":["package","package_sha256","trace_file","order","out_file"],"additionalProperties":False}
    },
    {
        "name": "review_motion_beats",
        "description": "Compare two opposing native views at original size. Preserve nine-panel timing as far as possible while including chosen draw offsets. With sparse studies, retry render_native_motion with returned beats. Inspect full playback separately.",
        "inputSchema":{"type":"object","properties":{
            "study":{"type":"string"},"opposite":{"type":"string"},"out_dir":{"type":"string"},
            "role":{"enum":["idle","walk","attack","death"]},"keep":_DRAW_OFFSETS,
            "panels":{"type":"array","minItems":9,"maxItems":9,
                      "items":{"type":"array","minItems":2,"maxItems":2},
                      "description":"Optional nine [role, draw offset] pairs including any idle context. Defaults to an evenly spaced action."}
        },"required":["study","opposite","role","keep","out_dir"],"additionalProperties":False}
    },
    {
        "name": "review_motion_playback",
        "description": "Encode native study folders as one full-frame lossless WebP. Verify every held cycle and flag mismatched contexts. Use a fresh out_dir for reversed paired order.",
        "inputSchema":{"type":"object","properties":{
            "study":{"type":"string"},"out_dir":{"type":"string"},
            "compare_to":{"type":"string"},"reverse":{"type":"boolean"},
            "roles":{"type":"array","items":{"type":"string"}}
        },"required":["study","out_dir"],"additionalProperties":False}
    },
    {
        "name": "recover_motion_marker",
        "description": "Propose an advisory fill for a missing XYZ marker in original motion observations. Supply JSON with track[time][marker][xyz], marker index and a half-open window with null at the missing point. Inspect against the linear alternative.",
        "inputSchema":{"type":"object","properties":{"input_file":{"type":"string"},"out_file":{"type":"string"}},
                       "required":["input_file","out_file"],"additionalProperties":False}
    },
    {
        "name": "check_motion_visibility",
        "description": "Measure named surfaces in one native action using two diagnostic recolours. Returns pixel counts and the largest filled square width. Supply the original unweighted model and three consecutive free NPC and model IDs. Saves native colour frames and shadow-independent masks.",
        "inputSchema": {
            "type":"object","additionalProperties":False,
            "properties":{"motion":{"type":"string"},"model_bin":{"type":"string"},
                          "out_dir":{"type":"string"},"surfaces":{"type":"array","items":{"type":"string"}},
                          "spec_file":{"type":"string"},"paint":{"type":"array","items":{"type":"string"}},
                          "npc_id":{"type":"integer"},"model_id":{"type":"integer"},
                          "first_sequence":{"type":"integer"},"revision":{"type":"integer","enum":[239]},
                          "role":{"type":"string","enum":["idle","walk","attack","death"]},
                          "beats":_MOTION_BEATS,
                          "yaw":{"type":"integer"},"samples":{"type":"integer","minimum":2,"maximum":64},
                          "ambient":{"type":"integer"},"contrast":{"type":"integer"}},
            "required":["motion","model_bin","surfaces","out_dir","npc_id","model_id","first_sequence","revision","role"]
        }
    },
    {
        "name": "check_motion_promises",
        "description": "Test explicit motion commitments against named XYZ samples. Locate changes to pose, attachment, planted motion, peak timing, sustained threshold entrance, closure, speed or ending. Requires a verified probe clock. Dense native cue and entrance reports include draw offsets for render_native_motion.",
        "inputSchema": {
            "type":"object",
            "properties":{"track_file":{"type":"string"},"promise_file":{"type":"string"},"out_file":{"type":"string"},
                          "role":{"type":"string"},"stream":{"type":"string","enum":["native","sampled"]},
                          "max_gap_ms":{"type":"integer","minimum":20,"multipleOf":20,"description":"Optional longest interval between fitted draws. Requires plan_beats."},
                          "plan_beats":{"type":"boolean","description":"Fit nine draws to the native paths of distinct audited vertices while retaining measured events. Render nine regular samples plus returned beats. Pass plan.keep to review_motion_beats."}},
            "required":["track_file","promise_file","out_file"],"additionalProperties":False
        }
    },
    {
        "name": "fit_native_rig",
        "description": "Fit candidate joints at named surface joins and write an editable rig and weighted rest model. Inspect ambiguous hinges before scoring.",
        "inputSchema": {
            "type":"object",
            "properties":{"model_bin":{"type":"string"},"plan_file":{"type":"string"},"out_dir":{"type":"string"},"spec_file":{"type":"string"}},
            "required":["model_bin","plan_file","out_dir"],"additionalProperties":False
        }
    },
    {
        "name": "stage_native_motion",
        "description": "Stage one compiled motion with unused IDs in a new private copy of OSRS_CACHE_239. Verify every added file and return the next native playback call.",
        "inputSchema": {
            "type":"object",
            "properties":{
                "motion":{"type":"string"}, "out_dir":{"type":"string"},
                "npc_id":{"type":"integer"}, "model_id":{"type":"integer"},
                "first_sequence":{"type":"integer"}, "revision":{"type":"integer","enum":[239]},
                "ambient":{"type":"integer"}, "contrast":{"type":"integer"}
            },
            "required":["motion","out_dir","npc_id","model_id","first_sequence","revision"],
            "additionalProperties":False
        }
    },
    {
        "name": "find_motion_references",
        "description": "Match a creature brief to local revision 239 NPC movement clocks and a runnable native playback call. Override species with terms or NPC anchors.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "brief":{"type":"string"}, "out_dir":{"type":"string"}, "size_tiles":{"type":"integer"},
                "terms":{"type":"array","items":{"type":"string"}},
                "anchors":{"type":"array","items":{"type":"integer"}},
                "exclude":{"type":"array","items":{"type":"integer"}}
            },
            "required":["brief","out_dir"], "additionalProperties":False
        }
    },
    {
        "name": "audit_native_motion",
        "description": "Decode a compiled motion.json and its files at keys and half cycles. Locate floor, stretch, seam and sampled discrepancies. Writes a full mechanical report, no visual judgment.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "motion": {"type":"string"}, "rig_file":{"type":"string"}, "out_file":{"type":"string"},
                "probes":{"type":"object","additionalProperties":{"type":"integer"}},
                "crossings":{"type":"object","properties":{
                    "inside":{"type":"boolean","description":"Try a one-way winding witness when no transverse crossing is found."},
                    "model_bin":{"type":"string"},"role":{"type":"string"},
                    "pairs":{"type":"array","items":{"type":"array","items":{"type":"string"}}}
                },"required":["model_bin","role","pairs"],"additionalProperties":False}
            },
            "required":["motion","rig_file","out_file"], "additionalProperties":False
        }
    },
    {
        "name": "score_native_motion",
        "description": "Turn a sparse local score into four editable pose tracks. Supports bent legs, straight travel, phase offsets, stationary locks, independently timed joint arcs and windowed turn replacements with blend. Use accent for staggered turns. Add drive to relay a hidden turn to a visible child. Use bearing to rock a child about a support point. Feed poses_file and rig_file to compile_native_motion.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "rig_file": {
                    "type": "string"
                },
                "score_file": {
                    "type": "string"
                },
                "accent":{"type":"object","required":["role","beats"],"additionalProperties":False,
                    "description":"Add eased XYZ degrees inside each window. Keep listed poses exact. Optional joint pivots follow their old path relative to the parent.",
                    "properties":{
                        "role":{"enum":["attack","death"]},
                        "keep":{"type":"array","items":{"type":"integer","minimum":0}},
                        "pivots":{"type":"object","additionalProperties":{
                            "type":"array","minItems":3,"maxItems":3,"items":{"type":"number"}}},
                        "beats":{"type":"array","minItems":1,"maxItems":32,"items":{
                            "type":"object","required":["window","turn"],"additionalProperties":False,
                            "properties":{
                                "drive":{"type":"object","additionalProperties":False,
                                    "description":"Scale this beat from rest to full on a keyed local axis in degrees. Lag in cycles.",
                                    "required":["joint","axis","rest","full","lag"],
                                    "properties":{"joint":{"type":"string"},"axis":{"enum":["x","y","z"]},
                                                  "rest":{"type":"number"},"full":{"type":"number"},
                                                  "lag":{"type":"integer","minimum":0},
                                                  "smooth":{"type":"integer","minimum":1,"maximum":32,
                                                            "description":"Smoothing width in cycles, default 1"},
                                                  "alignment":{"enum":["trailing","centered"],
                                                               "description":"Trailing for follow-through (default). Centered anticipates the turn to limit delay. Check responses for peak shifts."}}},
                                "window":{"type":"array","description":"Start < full <= release < end, in cycles",
                                    "minItems":4,"maxItems":4,"items":{"type":"integer","minimum":0}},
                                "turn":{"type":"object","minProperties":1,"additionalProperties":{
                                    "type":"array","minItems":3,"maxItems":3,
                                    "items":{"type":"number","minimum":-90,"maximum":90}}}}}}}},
                "bearing":{"type":"object",
                    "description":"Pin a point relative to the parent from start through the action end. Offset is measured from the child origin in local builder units. Use an untranslated keyed child without wave or received follow.",
                    "properties":{"role":{"enum":["attack","death"]},"joint":{"type":"string"},
                        "start":{"type":"integer","minimum":0},
                        "offset":{"type":"array","minItems":3,"maxItems":3,"items":{"type":"number"}}},
                    "required":["role","joint","start","offset"],"additionalProperties":False},
                "blend":{"type":"object","properties":{
                    "role":{"enum":["idle","walk","attack","death"]},
                    "window":{"type":"array","minItems":4,"maxItems":4,"items":{"type":"integer"}},
                    "turn":{"type":"object"}
                },"required":["role","window","turn"],"additionalProperties":False},
                "clearance":{"type":"object","properties":{
                    "model_bin":{"type":"string"},"role":{"type":"string"},"joint":{"type":"string"},
                    "pairs":{"type":"array","items":{"type":"array","items":{"type":"string"}}},
                    "alternatives":{"type":"array","items":{"type":"array","items":{"type":"number"}}}
                },"required":["model_bin","role","joint","pairs","alternatives"],"additionalProperties":False},
                "travel_speed": {
                    "type": "number",
                    "description": "Retarget a generated walk to measured signed units per cycle. Writes a revised score in the new take."
                },
                "out_dir": {
                    "type": "string"
                }
            },
            "required": [
                "rig_file",
                "score_file",
                "out_dir"
            ],
            "additionalProperties": False
        }
    },
    {
        "name": "compile_native_motion",
        "description": "Compile an authored rev239 surface model, parent-first rigid surface joint assignments and four tracks of world 3x4 poses to a weighted native model, Archive 1 base, Archive 22 curves, sequences and absolute sampled XYZ rows. The actor and sequences need free IDs. See boss_animation_a22.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model_bin": {"type":"string"}, "rig_file": {"type":"string"},
                "poses_file": {"type":"string"}, "out_dir": {"type":"string"},
                "base_id": {"type":"integer"}, "first_group": {"type":"integer"},
                "model_id": {"type":"integer"}, "first_sequence": {"type":"integer"}
            },
            "required": ["model_bin","rig_file","poses_file","out_dir","base_id","first_group","model_id","first_sequence"]
        },
    },
    {
        "name": "build_a22_showcase",
        "description": "Validate a single-part Archive 22 rigged TSPS boss `.bin` (verifying real Maya skeletal bone weights, anti-crush floor, and TSPS compliance) and render a 4-panel Rig & Bone-Group Diagnostic Board + OSRS 2x2 review sheet.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model_bin": {"type": "string"},
                "out_dir": {"type": "string"},
                "asset_name": {"type": "string"},
                "auto_anti_crush_lift": {"type": "boolean"},
                "palette_guard": {"type": "string"},
            },
            "required": ["model_bin", "out_dir"],
        },
    },
    {
        "name": "inspect_interface_playback",
        "description": "Check a presented TSPS 242 route at 1x against its widgets and freshly rendered cues. Locate lost sprites and report first visible samples per visit.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "pack_dir": {"type": "string"},
                "cache_file": {"type": "string"},
                "trace_file": {"type": "string"}
            },
            "required": ["pack_dir", "cache_file", "trace_file"],
            "additionalProperties": False
        }
    },
    {
        "name": "inspect_interface_ink",
        "description": "Check promised label ink against a registered PNG and its text-free underpaint. Use a grayscale region ID mask.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "reference": {
                    "type": "string"
                },
                "underpaint": {
                    "type": "string"
                },
                "mask": {
                    "type": "string"
                },
                "capture": {
                    "type": "string"
                }
            },
            "required": [
                "reference",
                "underpaint",
                "mask",
                "capture"
            ],
            "additionalProperties": False
        }
    },
    {
        "name": "revise_native_interface",
        "description": "Rebuild a native interface into a fresh folder with named edits, protected files and an undo request. Use confirm to move a direct resource action behind a review.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "spec_file": {
                    "type": "string"
                },
                "edit_file": {
                    "type": "string"
                },
                "out_dir": {
                    "type": "string"
                }
            },
            "required": [
                "spec_file",
                "edit_file",
                "out_dir"
            ],
            "additionalProperties": False
        }
    },
    {
        "name": "plan_native_interface",
        "description": "Retrieve annotated same-function interface studies from a local library.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "brief": {
                    "type": "string"
                },
                "library_file": {
                    "type": "string"
                }
            },
            "required": [
                "brief",
                "library_file"
            ],
            "additionalProperties": False
        }
    },
    {
        "name": "preview_native_interface",
        "description": "Render a private 1x offline panel and labelled ink masks using a declared local 242 cache. Set hover to an active control key or an empty string.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "pack_dir": {
                    "type": "string"
                },
                "cache_file": {
                    "type": "string"
                },
                "out_dir": {
                    "type": "string"
                },
                "mode": {
                    "type": "string"
                },
                "snapshot_file": {"type": "string", "description": "Optional complete ledger value map or scarcity visit JSON path"},
                "hover": {
                    "type": "string"
                }
            },
            "required": [
                "pack_dir",
                "cache_file",
                "out_dir",
                "mode",
                "hover"
            ],
            "additionalProperties": False
        }
    },
    {
        "name": "compile_native_interface",
        "description": "Compile a reference-bound TSPS widget group, 1x PNG sprites and action bindings. Use story and art for a generated TSPS 242 plugin, or supply host logic for legacy specs. For ledgers check automatic_writes for actions that spend IDs on refresh.",
        "inputSchema": {
            "type": "object",
            "properties": {"spec_file": {"type": "string"}, "out_dir": {"type": "string"}},
            "required": ["spec_file", "out_dir"],
        },
    },
    {
        "name": "build_ui_pack",
        "description": "Build a verified set of interior-hole-cleared, auto-oriented 36x32 OSRS inventory icons (0 halo px) + 8x audit board + native 1x OSRS backpack widget mockup.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "out_dir": {"type": "string"},
                "source_sheets": {"type": "array", "items": {"type": "object"}},
                "extra_icon_sources": {"type": "array", "items": {"type": "object"}},
                "model_icon_sources": {"type": "array", "items": {"type": "object"}},
                "mode": {"type": "string"},
                "pack_title": {"type": "string"},
            },
            "required": ["out_dir"],
        },
    },
    {
        "name": "encode_showcase_reel",
        "description": "Encode 1280x840 at 25 fps with a decoded board. Supply model_bin for a turntable or gameplay_video with concept_sheets for continuous real-time playback. Video mode preserves the timeline and omits audio.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model_bin": {"type": "string"},
                "out_mp4": {"type": "string"},
                **BEAT_PROPERTIES,
                "gameplay_video": {"type": "string"},
                "concept_sheets": {"type": "array", "minItems": 1, "maxItems": 2, "items": {"type": "string"}},
                "intro_s": {"type": "number", "minimum": 1},
                "second_title": {"type": "string", "description": "Optional neutral name for the second concept sheet."},
                "sample_s": {"type": "array", "description": "Four or eight times (seconds) to decode for inspection.",
                             "oneOf": [{"minItems": 4, "maxItems": 4}, {"minItems": 8, "maxItems": 8}],
                             "items": {"type": "number", "minimum": 0}},
                "title": {"type": "string"},
                "reference_image": {"type": "string"},
                "concept_png": {"type": "string"},
                "ambient": {"type": "integer"},
                "contrast_stored": {"type": "integer"},
                "extra_anim_frames": {"type": "array", "items": {"type": "string"}},
                "live_tsps_capture": {"type": "string"},
                "frames": {"type": "integer"},
                "fps": {"type": "integer"},
            },
            "required": ["out_mp4"],
        },
    },
    {
        "name": "genvas_status",
        "description": "Check whether optional Genvas Desktop 1.4.4 / genvas-1.4.4.mcpb is installed locally and report BYOK guardrail policy.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    # --- Forge v3.0 Production Tools (#39 - #47) ---
    {
        "name": "score_concept_realization",
        "description": "Pure-Python (NumPy+PIL) 0-100% Concept-to-Model Realization scorer (35% silhouette, 30% palette, 20% color zones, 15% edge structure) with alignment strip export.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "concept_png": {"type": "string"},
                "render_png": {"type": "string"},
                "out_strip_png": {"type": "string"},
                "title": {"type": "string"},
                "allow_mirror": {"type": "boolean"},
                "inapplicable_reason": {"type": "string"},
                "min_pass_pct": {"type": "number"},
                "frame_renders": {"type": "array", "items": {"type": "string"}},
                "cell_pairs": {"type": "array", "items": {"type": "array", "items": {"type": "string"}}},
            },
        },
    },
    {
        "name": "generate_trellis2_glb",
        "description": "Single-provider HF PRO ZeroGPU microsoft/TRELLIS.2 1024-res runner gated by trusted HMAC Concept Ledger verification before any upload.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "concept_png": {"type": "string"},
                "out_glb": {"type": "string"},
                "ledger_path": {"type": "string"},
                "key_path": {"type": "string"},
                "seed": {"type": "integer"},
                "resolution": {"type": "string"},
                "decimation_target": {"type": "integer"},
                "texture_size": {"type": "integer"},
            },
            "required": ["concept_png", "out_glb", "ledger_path"],
        },
    },
    {
        "name": "rig_and_animate_a22",
        "description": "[LEGACY PROTOTYPE HELPER â€” do NOT use as final flagship build; follow forge_get_playbook(domain_id) + asset_forge.fable_craft iterative Blender craft instead] Build a 45-52 bone Archive 22 Maya skeleton (weight_sum==255, single-part <=60 KB SAFE), author 5 distinct clips (idle/walk/attack_1/attack_2/death), enforce stretchcheck & motiondelta anti-clone gates.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model_bin": {"type": "string"},
                "out_dir": {"type": "string"},
                "asset_name": {"type": "string"},
                "choreography_style": {"type": "string"},
                "bone_count": {"type": "integer"},
                "weapon_bin": {"type": "string"},
                "concept_png": {"type": "string"},
                "ambient": {"type": "integer"},
                "contrast_stored": {"type": "integer"},
                "compare_signature_json": {"type": "string"},
                "seq_id_base": {"type": "integer"},
                "weapon_mount": {"type": "string", "enum": ["regrip", "as_authored"], "description": "as_authored keeps the weapon exactly where the static boss holds it (same space as model_bin)"},
                "weapon_grip_point": {"type": "array", "items": {"type": "number"}, "description": "OSRS x, y_down, z of the authored grip (as_authored only)"},
                "weapon_grip_frac": {"type": "number", "description": "regrip only: grip position along the weapon above the pommel (0.06 default; ~0.4 for a staff)"},
                "limb_weight_mode": {"type": "string", "enum": ["legacy", "limb_relative"], "description": "limb_relative: skin collars / joint pivots as fractions of each limb's own geodesic length, arms trimmed at the shoulder, grip snapped onto the real shaft (use when the legacy H-scaled collars leave the arms on the chest bone: horned / crowned / short-armed bosses)"},
            },
            "required": ["model_bin", "out_dir"],
        },
    },
    {
        "name": "build_concept_cad",
        "description": "[LEGACY PROTOTYPE HELPER â€” do NOT use as final flagship build; follow forge_get_playbook(domain_id) + asset_forge.fable_craft iterative Blender craft instead] Execute a fresh concept-matched headless Blender CAD script (-t 1 deterministic, welded smooth-default), verify floor footprints, M/F weapon packs, SpotAnim classic sequences, and score concept realization.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "domain_id": {"type": "string"},
                "script_path": {"type": "string"},
                "out_bin": {"type": "string"},
                "concept_png": {"type": "string"},
                "rev_era": {"type": "string"},
                "creativity": {"type": "integer"},
                "polygon_tier": {"type": "string"},
                "scale_tiles": {"type": "string"},
                "palette_guard": {"type": "string"},
                "palette_hex": {"type": "object"},
                "priority": {"type": "integer"},
                "ao_rays": {"type": "integer"},
                "render_dir": {"type": "string"},
                "title": {"type": "string"},
            },
            "required": ["domain_id", "script_path", "out_bin"],
        },
    },
    {
        "name": "verify_sanitized_provenance",
        "description": "Audit a proof suite against a frozen pre-build corpus manifest (or self-contained standalone portable mode checking workflow.json, domains/LOCK.sha256, ledger integrity, CAD AST scan, and zero private cache leaks when workstation manifest is absent).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "suite_root": {"type": "string"},
                "corpus_manifest_path": {"type": "string"},
                "roster_path": {"type": "string"},
                "ledger_path": {"type": "string"},
                "key_path": {"type": "string"},
                "stock_donor_allowlist": {"type": "object"},
            },
            "required": ["suite_root"],
        },
    },
    {
        "name": "verify_tsps_live",
        "description": "Package-first live TSPS pack verifier: validates pack_sha256, stages into isolated TSPS worktree, triggers packaged asset/sequence ID, verifies 0 console/network/graphic-store errors (returns ok:null not_run on blank PC).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "pack_dir": {"type": "string"},
                "out_dir": {"type": "string"},
                "tsps_url": {"type": "string"},
                "trigger_action": {"type": "string"},
            },
            "required": ["pack_dir"],
        },
    },
    {
        "name": "import_owner_grades",
        "description": "Import an authorized grade export verbatim into docs/verdicts/, compare predictions with recorded grades and emit revision entries when required.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "owner_grades_json": {"type": "string"},
                "out_verdict_json": {"type": "string"},
                "locked_predictions_json": {"type": "string"},
                "sitting_id": {"type": "string"},
            },
            "required": ["owner_grades_json", "out_verdict_json"],
        },
    },
    {
        "name": "port_highrev_donor",
        "description": "Legacy label transfer and sampled transform diagnostics only. See highrev_flow_study for original material experiments.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "donor_bin": {"type": "string"},
                "candidate_body_bin": {"type": "string"},
                "out_dir": {"type": "string"},
                "source_rev": {"type": "string"},
                "donor_cache_id": {"type": "integer"},
                "asset_name": {"type": "string"},
                "concept_png": {"type": "string"},
            },
            "required": ["candidate_body_bin", "out_dir"],
        },
    },
    {
        "name": "render_native_item_icon",
        "description": "Render an authentic 36x32 RGBA OSRS bank icon via native rev-239 research_items.exe (dual-bg alpha matte, angles [xan,yan,zan], offset [x,y]), with diagnostic-only pure-Python fallback under strict isolation.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model_bin": {"type": "string"},
                "out_png": {"type": "string"},
                "zoom": {"type": "integer"},
                "xan2d": {"type": "integer"},
                "yan2d": {"type": "integer"},
                "zan2d": {"type": "integer"},
                "xof2d": {"type": "integer"},
                "yof2d": {"type": "integer"},
                "item_ambient": {"type": "integer", "description": "native path: real item-definition ambient (opcode 113); raise it when the icon melts into the #3E3529 bank slot"},
                "item_contrast": {"type": "integer", "description": "native path: real item-definition contrast, decoded value (multiple of 5, opcode 114)"},
                "exact_model": {"type": "boolean", "description": "Require the native renderer and preserve the submitted ground model coordinates, including in isolated mode."},
                "auto_fit": {"type": "boolean", "description": "Calibrate the native camera. False renders the requested definition once."},
                "yaw_deg": {"type": "number"},
                "pitch_deg": {"type": "number"},
                "roll_deg": {"type": "number"},
                "ambient": {"type": "integer"},
                "contrast_stored": {"type": "integer"},
                "also_zoom_8x": {"type": "string"},
            },
            "required": ["model_bin", "out_png"],
        },
    },
    {
        "name": "ideate_concept",
        "description": "Anti-trope concept brief linter and domain-aware image-generator prompt builder (enforces 3-5 contrasting OSRS material families, real Jagex peer references, zero recycled tropes, $0.00 cost).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "brief": {"type": "object"},
                "out_dir": {"type": "string"},
                "for_trellis_apose": {"type": "boolean"},
            },
            "required": ["brief"],
        },
    },
    {
        "name": "audit_concept_readiness",
        "description": "Write and verify a Pre-3D Concept Readiness Audit receipt for an image-generator concept PNG before 3D modeling or TRELLIS.2 generation.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "concept_png": {"type": "string"},
                "out_dir": {"type": "string"},
                "verdict": {"type": "string"},
                "scores": {"type": "object"},
                "defects": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["concept_png", "out_dir", "verdict", "scores"],
        },
    },
    {
        "name": "inspect_raw_glb_4view",
        "description": "Render an automated 4-view (front, front34, side, rear) Blender inspection contact sheet of a raw TRELLIS.2 GLB before OSRS conversion.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "glb_path": {"type": "string"},
                "out_png": {"type": "string"},
            },
            "required": ["glb_path", "out_png"],
        },
    },
    {
        "name": "convert_trellis_crisp_osrs",
        "description": "Run the generalized 6-stage Crisp AI3D-to-OSRS pipeline (.npz stage-cached: dense/escape-ray inner strip -> 128-ray Micro-AO+convexity -> Lab/MRF + intra-material tone smoothing -> boundary fairing -> feature-weighted seam-locked QEM + anti-sliver polish -> CAD accessory assembly + manifold-preserving quantization).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "glb_path": {"type": "string"},
                "recipe": {"type": "object"},
                "out_dir": {"type": "string"},
                "from_stage": {"type": "string"},
                "cad_accessories": {"type": "array", "items": {"type": "object"}},
            },
            "required": ["glb_path", "recipe", "out_dir"],
        },
    },
    {
        "name": "build_hd_weapon_blender",
        "description": "[LEGACY PROTOTYPE HELPER â€” do NOT use as final flagship build; follow forge_get_playbook(domain_id) + asset_forge.fable_craft iterative Blender craft instead] Execute a headless Blender 5.2 HD weapon/item craft script with hd_craft_lib available and enforce the 11-point WEARABLES-GATE structural audit.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "script_path": {"type": "string"},
                "out_dir": {"type": "string"},
                "two_handed": {"type": "boolean"},
                "extra_args": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["script_path", "out_dir"],
        },
    },
    {
        "name": "audit_wearables_gate",
        "description": "Run WEARABLES-GATE structural craft audit: full 11-point check for weapon_hd, or armour_tweak mode skipping weapon-only checks, enforcing 0 open/non-manifold ONLY on newly added plates, verifying donor vertex_skins preservation, and optional bare-head 1-2u stand-off fit.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model_bin": {"type": "string"},
                "two_handed": {"type": "boolean"},
                "max_tris": {"type": "integer"},
                "domain_id": {"type": "string"},
                "slot": {"type": "string"},
                "donor_bin": {"type": "string"},
                "new_plate_face_start": {"type": "integer"},
                "check_helm_standoff": {"type": "boolean"},
                "female": {"type": "boolean"},
                "mf_clearance_receipt": {"type": "string"},
                "craft_style": {"type": "string", "enum": ["auto", "smooth_sculpt", "hard_bevel"]},
            },
            "required": ["model_bin"],
        },
    },
    {
        "name": "build_monumental_lair_blender",
        "description": "[LEGACY PROTOTYPE HELPER â€” do NOT use as final flagship build; follow forge_get_playbook(domain_id) + asset_forge.fable_craft iterative Blender craft instead] Build closed-shell watertight 0/0/0 monumental OSRS lair chunks with unified world-space Micro-AO and authentic rev-239 face_textures via lair_kit_builder.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "spec_json": {"type": "string"},
                "out_dir": {"type": "string"},
                "max_face_textures": {"type": "integer"},
            },
            "required": ["spec_json", "out_dir"],
        },
    },
    {
        "name": "tweak_armour_v4",
        "description": "[LEGACY PROTOTYPE HELPER â€” do NOT use as final flagship build; follow forge_get_playbook(domain_id) + asset_forge.fable_craft iterative Blender craft instead] Portable low-level OSRS armour sculpt & stepped Gouraud palette re-authoring preserving vertex_skins/face_skins and running real ECLIPSE_TRACK M+F BVH clearance (no floating halo templates).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "base_bin": {"type": "string"},
                "out_bin": {"type": "string"},
                "recipe": {"type": "object"},
            },
            "required": ["base_bin", "out_bin", "recipe"],
        },
    },
    {
        "name": "run_mf_anim_clearance",
        "description": "Run real client-posed Male + Female animation BVH triangle-intersection clearance via ECLIPSE_TRACK=1 w1b_lab.exe + Blender BVHTree across weapon/shield or multi-slot armour sequences.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {"type": "string", "enum": ["weapon", "armour"]},
                "male_weapon_bin": {"type": "string"},
                "female_weapon_bin": {"type": "string"},
                "slot": {"type": "string"},
                "male_slots": {"type": "object"},
                "female_slots": {"type": "object"},
                "seqs": {"type": "array", "items": {"type": "integer"}},
                "grip_radius_u": {"type": "number"},
                "out_dir": {"type": "string"},
            },
            "required": ["mode"],
        },
    },
    {
        "name": "render_native_fortis",
        "description": "Render native rev-239 Fortis views. npc_study uses four fixed cameras for a custom NPC or a cached peer. For peers supply model_bins=[] and the real size_tiles. A study requires a fresh output folder.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model_bins": {"type": "array", "items": {"type": "string"}},
                "out_dir": {"type": "string"},
                "name": {"type": "string"},
                "size_tiles": {"type": "integer"},
                "boss_focus": {
                    "type": "object", "additionalProperties": False, "required": ["part"],
                    "description": "Separate visibility study for one colour bin with its surfaces recipe. Optional temporary translation in author xyz units.",
                    "properties": {
                        "part": {"type": "string", "minLength": 1},
                        "region": {"type": "string", "minLength": 1, "description": "Optional named region within a skin. Redraw welded edges in the source."},
                        "half": {"enum": ["both", "source", "reflection"]},
                        "pair": {"enum": ["quarters", "profiles"]},
                        "shift": {"type": "array", "items": {"type": "integer"}, "minItems": 3, "maxItems": 3},
                    },
                },
                "npc_study": {"type": "boolean"},
                "probe_parts": {"type": "array", "items": {"type": "string"}, "minItems": 1, "uniqueItems": True, "description": "With npc_fit and one authored bin, tint named surfaces on a diagnostic copy. Needs adjacent .surfaces.json. Count their overlap with hidden player pixels."},
                "npc_fit": {"enum": ["default", "wide"], "description": "Separate player-centred adjacency diagnostic. Set size_tiles and supply models or a cached peer. Saves four layers per view. Does not replace npc_study or a client test."},
                "object_center": {"type": "array", "items": {"type": "integer"}, "description": "Optional plane zero tile [x,y] for alternate floor checks on object_study."},
                "object_focus_height": {"type": "integer", "minimum": 0, "maximum": 512, "description": "Height of the shared camera target for a separate tall scenery study. Default 80 for interactive pairs."},
                "room_study": {"type": "object", "description": "Use model_bins=[] and player [x,y], plane, boss with tile [SW x,y], size, angle and either cache id or model with scale, ambient and contrast. Optional kits maps labels to arrays of pieces with key, model, size, ambient, contrast, at [[dx,dy,rotation]] relative to boss centre. Request behind, high, diag, side and reverse. Add opposite for a half-turn from behind."},
                "room_modes": {"type": "array", "items": {"enum": ["play", "room", "empty"]}, "description": "With both actors, player only, or neither."},
                "object_study": {"type": "array", "items": {"type": "object"}, "description": "Static scenery entries. Each has key, size [width,depth], optional rotation 0..3, and either peer_id or local model path with optional ambient, contrast and scale. Supply model_bins=[] and a new folder. Use matching rotated footprints and focal 256 or 640."},
                "npc_scale": {"type": "integer", "minimum": 1, "maximum": 65535},
                "peer_npc_id": {"type": "integer"},
                "focal": {"type": "integer", "description": "Study focal length, 256 for play, 512 for detail at identical framing."},
                "show_player": {"type": "boolean"},
                "yaw_offset": {"type": "integer", "minimum": -2047, "maximum": 2047, "description": "Supplementary diagnostic turn in 2048ths of a rotation. Preserve the standard zero-offset set."},
                "compare_npc_study": {"type": "string", "description": "Optional prior custom study.json with matching NPC settings and cameras. Writes a before, after and difference sheet."},
                "ambient": {"type": "integer"},
                "contrast": {"type": "integer"},
                "views": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["model_bins", "out_dir"],
        },
    },
    {
        "name": "render_w1b_studio",
        "description": "Render authentic native rev-239 studio views (front34, side, rear34 + blind card) via w1b_lab.exe for weapons, armour & items.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model_bin": {"type": "string"},
                "out_dir": {"type": "string"},
                "name": {"type": "string"},
                "slot": {"type": "string"},
                "held_study": {"type": "boolean", "description": "Capture both fits at actual game size with an explicitly configured native lab. Set model_bin to an empty string for a stock peer."},
                "armour_trim": {
                    "type": "array", "description": "Optional triples of ornament, joint, support. Measure both contacts with armour_seams.",
                    "items": {"type": "array", "minItems": 3, "maxItems": 3, "items": {"type": "string"}},
                },
                "armour_seams": {
                    "type": "array", "maxItems": 16,
                    "items": {"type": "array", "minItems": 2, "maxItems": 2,
                              "items": {"type": "string", "minLength": 1}},
                    "description": "With armour_study scan contacts on both fits. Use slot/part or signed endpoints. Empty list draws matching controls.",
                },
                "armour_study": {"type": "boolean", "description": "Draw two fitted outfits, the front and side of the mask and motion at native player scale. Use model_bin for the directory of six fitted files, or an empty string with armour_peer."},
                "armour_peer": {"type": "array", "items": {"type": "integer"}, "minItems": 3, "maxItems": 3, "description": "Reference item IDs in helm, body, legs order."},
                "female_bin": {"type": "string"},
                "peer_item_id": {"type": "integer"},
                "stance": {"type": "string"},
                "detail": {"type": "boolean", "description": "Add orthogonal, motion and enlarged views."},
            },
            "required": ["model_bin", "out_dir"],
        },
    },
    {
        "name": "audit_jagex_crispness",
        "description": "Run the exact Q1 Jagex Crispness mathematical audit (offhue_share, speckle_share, PAINT_DEFICIT, sliver_share, light_numbers) with runtime-only private baseline.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model_bins": {"type": "array", "items": {"type": "string"}},
                "scale": {"type": "array", "items": {"type": "integer"}},
                "ambient": {"type": "integer"},
                "contrast_stored": {"type": "integer"},
            },
            "required": ["model_bins"],
        },
    },
    {
        "name": "judge_asset_visual",
        "description": "Write and verify a hash-bound visual_judge_receipt.json (enforcing Rule 6 third-party refusal, native-render-only guard, crispness caps, and 3x swapped Pairwise A/B pass/fail).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "asset_dir": {"type": "string"},
                "domain_id": {"type": "string"},
                "model_bins": {"type": "array", "items": {"type": "string"}},
                "native_renders": {"type": "object"},
                "judge_backend": {"type": "string"},
                "calibration_id": {"type": "string"},
                "calibration_status": {"type": "string"},
                "tier": {"type": "string"},
                "scores": {"type": "object"},
                "noul": {"type": "object"},
                "pairwise_runs": {"type": "array", "items": {"type": "object"}},
                "pairwise_mode": {"type": "string"},
                "renderer_mode": {"type": "string"},
                "iteration": {"type": "integer"},
                "notes": {"type": "string"},
            },
            "required": ["asset_dir", "domain_id", "model_bins", "native_renders", "judge_backend", "calibration_id", "calibration_status", "tier", "scores", "noul"],
        },
    },
    {
        "name": "open_judge_ticket",
        "description": "Reserve a fresh-context visual judge run BEFORE delegating it: binds the run to the judged image's sha256 + mtime, stages label-stripped blind A/B copies for pairwise runs, and returns the ticket (judge_ledger).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "asset_dir": {"type": "string"},
                "image_path": {"type": "string"},
                "mode": {"type": "string", "enum": ["single_card", "pairwise_ab"]},
                "purpose": {"type": "string", "description": "'primary', 'parity:<benchmark key>', or 'diagnostic:<tag>' (diagnostic calls are capped at 3 per asset and cannot share an image_sha256 with primary runs)"},
                "pw_mode": {"type": "string", "enum": ["candidate", "parity"]},
                "candidate_side": {"type": "string", "enum": ["A", "B"]},
                "opponent_image": {"type": "string"},
                "opponent_label": {"type": "string"},
                "extra_images": {"type": "object"},
            },
            "required": ["asset_dir", "image_path"],
        },
    },
    {
        "name": "close_judge_ticket",
        "description": "Store a judge's VERBATIM reply for an open ticket (raw text + parsed JSON + judge thread id + judged_at_utc) in raw_judge_runs/; refuses if the image changed since the ticket, if the reply is not schema-valid JSON, or if the run file exists (never overwrites).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "asset_dir": {"type": "string"},
                "ticket_id": {"type": "string"},
                "thread_id": {"type": "string"},
                "verbatim_output": {"type": ["string", "object"]},
            },
            "required": ["asset_dir", "ticket_id", "thread_id", "verbatim_output"],
        },
    },
    {
        "name": "cancel_judge_ticket",
        "description": "Void an OPEN, never-judged ticket with a recorded reason (e.g. the render was rebuilt before a judge was delegated); the ticket file is kept for audit.",
        "inputSchema": {
            "type": "object",
            "properties": {"asset_dir": {"type": "string"}, "ticket_id": {"type": "string"}, "reason": {"type": "string"}},
            "required": ["asset_dir", "ticket_id", "reason"],
        },
    },
    {
        "name": "seal_asset_visual",
        "description": "Aggregate the judge runs bound to the CURRENT primary render (lower-median tier, mean scores, OR'ed noul, 3-run swapped pairwise evaluation) and write the fail-closed visual_judge_receipt.json + append-only judge_calls.jsonl line; idempotent for an unchanged verdict.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "asset_dir": {"type": "string"},
                "domain_id": {"type": "string"},
                "model_bins": {"type": "array", "items": {"type": "string"}},
                "native_renders": {"type": "object", "description": "must contain primary_key (default 'primary_blind_card')"},
                "renderer_mode": {"type": "string"},
                "calibration_id": {"type": "string"},
                "calibration_status": {"type": "string"},
                "judge_backend": {"type": "string"},
                "notes": {"type": "string"},
                "primary_key": {"type": "string", "description": "key in native_renders for the primary render (default 'primary_blind_card')"},
                "primary_purpose": {"type": "string", "description": "ticket purpose for primary runs (default 'primary'; cannot be empty, parity:*, or diagnostic*)"},
            },
            "required": ["asset_dir", "domain_id", "model_bins", "native_renders", "renderer_mode", "calibration_id", "calibration_status"],
        },
    },
    {
        "name": "export_a22_posed_frame",
        "description": "Bake ONE choreographed frame of an A22-rigged model into a static .bin (for a native still of the animated pose) using the saved a22_rest_skeleton.json and the gate LBS evaluator.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "skinned_bin": {"type": "string"},
                "skeleton_json": {"type": "string"},
                "out_bin": {"type": "string"},
                "clip": {"type": "string"},
                "t": {"type": "number"},
                "choreography_style": {"type": "string"},
            },
            "required": ["skinned_bin", "skeleton_json", "out_bin"],
        },
    },
    {
        "name": "write_a22_route2_animation",
        "description": "Write the TSPS WebGL Route-2 payload (animation_route2.json: real Archive 1 Maya base + Archive 22 keyframes) for one choreographed clip from the saved rest skeleton; returns unverified_no_a22lib when the private a22lib is absent.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "skeleton_json": {"type": "string"},
                "out_json": {"type": "string"},
                "clip": {"type": "string"},
                "choreography_style": {"type": "string"},
                "n_frames": {"type": "integer"},
                "skeletal_id": {"type": "integer"},
                "base_id": {"type": "integer"},
                "a22lib_dir": {"type": "string"},
            },
            "required": ["skeleton_json", "out_json"],
        },
    },
    {
        "name": "encode_slide_reel",
        "description": "Encode a 1280x840 @ 25fps H.264 High slide reel from EXISTING native renders / live captures / UI sprites (refuses software or diagnostic frames and any caption leaking verdict vocabulary), optionally extracting a balanced 2x2 contact sheet from the encoded MP4.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "slides": {"type": "array", "items": {"type": "object"}, "description": "[{image, title, subtitle, seconds, source}]"},
                "out_mp4": {"type": "string"},
                "fps": {"type": "integer"},
                "contact_sheet_png": {"type": "string"},
                "contact_sheet_timestamps": {"type": "array", "items": {"type": "number"}},
            },
            "required": ["slides", "out_mp4"],
        },
    },
    {
        "name": "export_highrev_donor",
        "description": "Export a REAL stock high-revision donor model (vertex_skins + face_skins) from the private workstation high-rev cache to a rev-239 .bin for port_highrev_donor; returns unverified_no_cache when the cache tools are absent (Rule 6: never committed).",
        "inputSchema": {
            "type": "object",
            "properties": {"model_id": {"type": "integer"}, "out_bin": {"type": "string"}, "source_rev": {"type": "string"}, "tools_dir": {"type": "string"}},
            "required": ["model_id", "out_bin"],
        },
    },
    {
        "name": "jev_tripwire_check",
        "description": "Optional JEV 1.14 visual defect check. Disabled by default. Set enabled=true to flag potential defects for review. A clean result cannot establish quality.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "render_png": {"type": "string"},
                "domain_id": {"type": "string"},
                "concept_png": {"type": "string"},
                "jagex_peer_png": {"type": "string"},
                "strict_threshold": {"type": "number"},
                "min_raids4_prob": {"type": "number"},
                "max_defect_prob": {"type": "number"},
                "enabled": {"type": "boolean"},
            },
            "required": ["render_png", "domain_id"],
        },
    },
    {
        "name": "calibrate_jev_tripwire",
        "description": "Check JEV 1.14 against at least 20 labelled negative cases and revision 242 positive controls. A false pass disables use.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "negative_cases": {"type": "array", "items": {"type": "object"}},
                "positive_raids4_cases": {"type": "array", "items": {"type": "object"}},
                "out_json": {"type": "string"},
                "strict_threshold": {"type": "number"},
                "min_raids4_prob": {"type": "number"},
                "max_defect_prob": {"type": "number"},
            },
            "required": ["negative_cases", "positive_raids4_cases"],
        },
    },
    {
        "name": "extract_concept_rs2_palette",
        "description": "Cluster an approved hero concept PNG's foreground colors into stepped anti-crush RS2 16-bit HSL ramps (prevents hue/saturation drift).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "concept_png": {"type": "string"},
                "out_json": {"type": "string"},
                "n_families": {"type": "integer"},
                "min_lightness": {"type": "integer"},
                "max_saturation": {"type": "integer"},
            },
            "required": ["concept_png"],
        },
    },
    {
        "name": "decompose_concept_parts",
        "description": "Crop named signature parts from the approved hero concept into parts/ + annotated map + part_roster.json so geometry authors never model blind.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "concept_png": {"type": "string"},
                "part_specs": {"type": "array", "items": {"type": "object"}},
                "out_dir": {"type": "string"},
            },
            "required": ["concept_png", "part_specs", "out_dir"],
        },
    },
    {
        "name": "make_matched_camera_overlay",
        "description": "Build a 3-panel matched-bounding-box overlay [Approved Concept | 50/50 Amber-Missing/Cyan-Extra Overlay | Model Render] for critic & owner eyes.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "concept_png": {"type": "string"},
                "render_png": {"type": "string"},
                "out_png": {"type": "string"},
                "regions": {
                    "type": "object",
                    "description": "Named focal areas or gaps as [left, top, right, bottom] from 0 to 1 within the fitted square, origin top left. Use isolated subjects with matching pose and camera.",
                    "additionalProperties": {"type": "array", "items": {"type": "number", "minimum": 0, "maximum": 1}, "minItems": 4, "maxItems": 4},
                },
                "cell": {"type": "integer"},
            },
            "required": ["concept_png", "render_png", "out_png"],
        },
    },
    {
        "name": "build_modeling_critic_packet",
        "description": "Assemble a grade-word-free System-2 Cross-Model Visual Modeling Critic brief emitting <=3 surgical per-part Blender geometric/color edit directives.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "asset_name": {"type": "string"},
                "domain_id": {"type": "string"},
                "concept_png": {"type": "string"},
                "render_png": {"type": "string"},
                "overlay_png": {"type": "string"},
                "jagex_peer_png": {"type": "string"},
                "part_roster_json": {"type": "string"},
                "palette_json": {"type": "string"},
            },
            "required": ["asset_name", "domain_id", "concept_png", "render_png"],
        },
    },
    {
        "name": "resolve_craft_grammar",
        "description": "Resolve OSRS Forge v5.0 geometric detail ladders for polygon_tier and concept-level morphological divergence directives for creativity.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "domain_id": {"type": "string"},
                "polygon_tier": {"type": "string"},
                "creativity": {"type": "integer"},
            },
            "required": ["domain_id"],
        },
    },
    {
        "name": "register_kit_piece",
        "description": "Register an individually crafted hero scenery/prop asset into a reusable Forge Kit Library JSON for ensemble area/lair composition.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "library_json": {"type": "string"},
                "piece_id": {"type": "string"},
                "display_name": {"type": "string"},
                "role": {"type": "string"},
                "model_bin": {"type": "string"},
                "footprint_tiles": {"type": "array", "items": {"type": "integer"}},
                "concept_png": {"type": "string"},
                "owner_verdict": {"type": "string"},
                "theme_tags": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["library_json", "piece_id", "display_name", "role", "model_bin"],
        },
    },
    {
        "name": "compose_ensemble_lair",
        "description": "Compose a cohesive >=24x24 OSRS boss lair from individually crafted Forge Kit Library pieces with <=8x8 tile chunking and walkable graph verification.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "library_json": {"type": "string"},
                "placements": {"type": "array", "items": {"type": "object"}},
                "out_dir": {"type": "string"},
                "lair_name": {"type": "string"},
                "tiles_x": {"type": "integer"},
                "tiles_z": {"type": "integer"},
                "combat_floor_x": {"type": "integer"},
                "combat_floor_z": {"type": "integer"},
            },
            "required": ["library_json", "placements", "out_dir"],
        },
    },
    {
        "name": "attach_rigid_armour_crest",
        "description": "Attach a zero-intersection, label-anchored rigid beveled crest/pauldron/collar onto a real donor armour piece preserving vertex_skins and exact RS2 face priorities.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "donor_bin": {"type": "string"},
                "out_bin": {"type": "string"},
                "anchor_vertex_skin": {"type": "integer"},
                "crest_rings_local": {"type": "array", "items": {"type": "array", "items": {"type": "number"}}},
                "tones": {"type": "array", "items": {"type": "integer"}},
                "sides": {"type": "integer"},
                "axis": {"type": "integer"},
                "anchor_side": {"type": "string"},
                "clearance_gap_u": {"type": "number"},
                "mirror_x": {"type": "boolean"},
                "priority": {"type": "integer"},
                "palette_rules": {"type": "array", "items": {"type": "object"}},
            },
            "required": ["donor_bin", "out_bin", "anchor_vertex_skin", "crest_rings_local", "tones"],
        },
    },
    # --- Forge v6.1/v6.2/v6.3-frozen Fable Craft Toolkit, Playbook Alias & Blind Panel Tools (#79 - #83) ---
    {
        "name": "forge_fable_craft_info",
        "description": "Inspect portable executable Fable Goal v6 craft helpers (`asset_forge.fable_craft.trellis_route_b`, `boss_kit`, `armour_kit`, `weapon_kit`, `lair_kit`, `vfx_kit`, `ui_kit`, `anim_kit`, `look_and_fix`), Python quickstart import snippets, and auto-discovered native tools (`osrs-cache-239`, `w1b_lab.exe`, `research_items.exe`, `arena_view.exe`, `blender.exe`).",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "forge_get_playbook",
        "description": "Alias for read_guide. Return the locked contract, current portable playbook, review layout and available helpers for one domain.",
        "inputSchema": {
            "type": "object",
            "properties": {"domain_id": {"type": "string"}},
            "required": ["domain_id"],
        },
    },
    {
        "name": "forge_record_blockout_tournament",
        "description": "Log the mandatory pre-build blockout tournament BEFORE r01 into both look_and_fix_ledger.json and workflow.json (12 blockouts for armour/boss/weapon; optional helm_candidates & helm_winner for armour_tweak's separate 12-helm tournament; real_confirmation & concept_reblock for boss/weapon; hero_prop_candidates & floor_first_check for room_lair_hd).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workspace_dir": {"type": "string"},
                "workflow": {"type": "string"},
                "candidates": {"type": "array", "items": {"type": "string"}},
                "hero_prop_candidates": {"type": "array", "items": {"type": "string"}},
                "helm_candidates": {"type": "array", "items": {"type": "string"}},
                "helm_winner": {"type": "string"},
                "real_confirmation": {},
                "concept_reblock": {},
                "floor_first_check": {},
                "blind_votes": {"type": "array", "items": {"type": "object"}},
                "winner": {"type": "string"},
                "judged_at_gameplay_scale": {"type": "boolean"},
                "neutral_or_silhouette_control": {"type": "boolean"},
                "verbatim_non_win_quotes": {"type": "array", "items": {"type": "string"}},
                "timestamp": {"type": "string"},
            },
            "required": ["candidates", "blind_votes", "winner"],
        },
    },
    {
        "name": "forge_record_round",
        "description": "Log one numbered iterative look-and-fix build round (`r01 -> r02 -> r03 -> r04+`) with targeted defects, fresh-context blind '3 worst visible problems vs real peer' critique, optional before/after diff contact sheet, and Pitfall P9 reversal detection.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workspace_dir": {"type": "string"},
                "workflow": {"type": "string"},
                "round_id": {"type": "string"},
                "summary": {"type": "string"},
                "defects_targeted": {"type": "array", "items": {"type": "string"}},
                "worst_3_problems_vs_peer": {"type": "array", "items": {"type": "string"}},
                "blind_critique_quotes": {"type": "array", "items": {"type": "string"}},
                "pair_votes": {"type": "array", "items": {"type": "object"}},
                "before_png": {"type": "string"},
                "after_png": {"type": "string"},
                "timestamp": {"type": "string"},
            },
            "required": ["round_id", "summary", "defects_targeted"],
        },
    },
    {
        "name": "forge_record_blind_panel",
        "description": "Record an advisory panel. Pass votes as objects containing only ticket_id from closed pairwise_ab tickets in this workspace. Use a distinct fresh judge for each order of each exact pair. Totals and unticketed votes remain unverified. Only owner verdicts accept artwork.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workspace_dir": {"type": "string"},
                "asset_dir": {"type": "string"},
                "workflow": {"type": "string"},
                "domain_id": {"type": "string"},
                "votes": {"type": "array", "items": {"type": "object"}},
                "wins": {"type": "integer"},
                "losses": {"type": "integer"},
                "splits": {"type": "integer"},
                "colour_wins": {"type": "integer"},
                "colour_votes": {"type": "integer"},
                "b_rate": {"type": "number"},
                "b_picks": {"type": "integer"},
                "total_votes": {"type": "integer"},
                "table_md": {"type": "string"},
                "verbatim_non_win_quotes": {"type": "array", "items": {"type": "string"}},
                "model_bins": {"type": "array", "items": {"type": "string"}},
                "native_renders": {"type": "object"},
                "judge_backend": {"type": "string"},
                "renderer_mode": {"type": "string"},
                "notes": {"type": "string"},
            },
        },
    },
    # --- Forge v7.0-frozen Portable Route B TRELLIS.2 Runtime Status (#84) ---
    {
        "name": "forge_trellis_status",
        "description": "Discover portable `gradio_client` Python runtime and `HF_TOKEN` availability for Fable's Route B `microsoft/TRELLIS.2` pipeline (`asset_forge.fable_craft.trellis_route_b.discover_trellis_runtime`). Never prints or returns any token secret.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def dispatch_tool(name: str, args: dict[str, Any]) -> Any:
    if name == "pose_creature_region":
        return pose_creature_region(**args)
    if name == "scout_creature_scale":
        return scout_creature_scale(**args)
    if name == "trace_creature_cover":
        return trace_creature_cover(**args)
    if name == "verify_creature_export":
        return verify_creature_export(**args)
    if name == "inspect_creature_contact":
        return inspect_creature_contact(**args)
    if name == "correct_creature_rest":
        return correct_creature_rest(**args)
    if name == "balance_creature_opening":
        return balance_creature_opening(**args)
    if name == "challenge_creature_view":
        return challenge_creature_view(**args)
    if name == "inspect_creature_read":
        return inspect_creature_read(**args)
    if name == "research_npc_peers":
        return research_npc_peers(**args)
    if name == "highrev_flow_study":
        from asset_forge.highrev_flow import highrev_flow_study
        return highrev_flow_study(**args)
    if name == "inspect_effect_trace":
        from asset_forge.effect_timing import inspect_effect_trace
        return inspect_effect_trace(**args)
    if name == "prepare_first_look":
        from asset_forge.first_look import prepare_first_look
        return prepare_first_look(**args)
    if name == "audit_first_look":
        from asset_forge.first_look import audit_first_look
        return audit_first_look(**args)
    if name == "evaluate_quality_experiment":
        return evaluate_quality_experiment(**args)
    if name == "forge_doctor":
        return forge_doctor()
    if name == "get_agent_bootstrap":
        return get_agent_bootstrap(args.get("domain_id"), compact=args.get("compact", True))
    if name == "list_domains":
        return list_domains()
    if name == "inspect_domain":
        return inspect_domain(args["domain_id"])
    if name in ("read_guide", "forge_get_playbook"):
        return read_guide(args["domain_id"])
    if name == "list_profiles":
        return list_profiles()
    if name == "resolve_profile":
        return resolve_profile(
            args["domain_id"],
            rev_era=args.get("rev_era", "rev239_osrs"),
            creativity=int(args.get("creativity", 8)),
            polygon_tier=args.get("polygon_tier", "balanced"),
            scale_tiles=args.get("scale_tiles"),
            palette_guard=args.get("palette_guard", "strict_anti_crush"),
            animation_track=args.get("animation_track"),
            concept_engine=args.get("concept_engine", "image-generator"),
            target_engine=args.get("target_engine", "tsps_rev239"),
        )
    if name == "create_workflow":
        return create_workflow(
            args["domain_id"],
            args["asset_name"],
            args.get("workspace_dir"),
            theme_world=args.get("theme_world"),
            creativity=args.get("creativity"),
            rev_era=args.get("rev_era", "rev239_osrs"),
            polygon_tier=args.get("polygon_tier", "balanced"),
            scale_tiles=args.get("scale_tiles"),
            palette_guard=args.get("palette_guard", "strict_anti_crush"),
            animation_track=args.get("animation_track"),
            concept_engine=args.get("concept_engine", "image-generator"),
            target_revision=args.get("target_revision"),
            generator=args.get("generator"),
            allow_paid_byok=bool(args.get("allow_paid_byok", False)),
        )
    if name == "add_node":
        wf = load_workflow(args["workflow"])
        return add_node(
            wf,
            args["node_id"],
            args["kind"],
            args["label"],
            stage=args.get("stage"),
            provider=args.get("provider", "local_included"),
            inputs=args.get("inputs"),
            params=args.get("params"),
            expected_revision=args.get("expected_revision"),
        )
    if name == "update_workflow":
        wf = load_workflow(args["workflow"])
        updated = update_workflow(
            wf,
            config_patch=args.get("config_patch"),
            node_updates=args.get("node_updates"),
            expected_revision=args.get("expected_revision"),
        )
        if args.get("return_lint"):
            return {"workflow": updated, "lint": lint_workflow(updated)}
        return updated
    if name == "lint_workflow":
        return lint_workflow(
            load_workflow(args["workflow"]),
            enforce_process_gates=bool(args.get("enforce_process_gates", False)),
        )
    if name == "estimate":
        return estimate_workflow(load_workflow(args["workflow"]), existing_bins=args.get("existing_bins"))
    if name == "run_workflow":
        from asset_forge.runner import run_workflow

        return run_workflow(
            args["workflow"],
            dry_run=bool(args.get("dry_run", False)),
            execute_scripts=bool(args.get("execute_scripts", False)),
            from_node=args.get("from_node"),
            force_rerun=bool(args.get("force_rerun", False)),
            model_bins=args.get("model_bins"),
            named_models=args.get("named_models"),
            named_stocks=args.get("named_stocks"),
            run_cleancheck=bool(args.get("run_cleancheck", False)),
            rear34_png=args.get("rear34_png"),
            parity_pair=args.get("parity_pair"),
            icon_png=args.get("icon_png"),
            motion_args=args.get("motion_args"),
            stretch_args=args.get("stretch_args"),
        )
    if name == "run_status":
        from asset_forge.runner import run_status

        return run_status(args["workflow"])
    if name == "run_gates":
        from asset_forge.gates import run_all_applicable_gates

        return run_all_applicable_gates(
            model_bins=args.get("model_bins"),
            named_models=args.get("named_models"),
            named_stocks=args.get("named_stocks"),
            candidate_names=args.get("candidate_names"),
            peer_names=args.get("peer_names"),
            creativity=int(args.get("creativity", 10)),
            room=bool(args.get("room", False)),
            json_dir=args.get("json_dir"),
            run_cleancheck=bool(args.get("run_cleancheck", False)),
            cleancheck_name=args.get("cleancheck_name", "forge_asset"),
            flat_face_range=args.get("flat_face_range"),
            unarmed=bool(args.get("unarmed", False)),
            workflow_path=args.get("workflow_path"),
            rear34_png=args.get("rear34_png"),
            parity_pair=args.get("parity_pair"),
            icon_png=args.get("icon_png"),
            motion_args=args.get("motion_args"),
            stretch_args=args.get("stretch_args"),
            domain_id=args.get("domain_id"),
            strict_domain_contract=bool(args.get("strict_domain_contract", False)),
            contract_deviations=args.get("contract_deviations"),
            blind_review_receipt=args.get("blind_review_receipt"),
            tsps_live_receipt=args.get("tsps_live_receipt"),
            extra_receipts=args.get("extra_receipts"),
        )
    if name == "render_osrs_model":
        from asset_forge.osrs_renderer import render_model_views

        return render_model_views(
            args["model_bin"],
            args["out_dir"],
            ambient=int(args.get("ambient", 25)),
            contrast_stored=int(args.get("contrast_stored", 20)),
            size=int(args.get("size", 440)),
            title=args.get("title"),
            also_icon_36x32=bool(args.get("also_icon_36x32", False)),
            fixed_extent_u=float(args["fixed_extent_u"]) if args.get("fixed_extent_u") is not None else None,
            show_tile_grid=bool(args.get("show_tile_grid", False)),
        )
    if name == "audit_mesh_portable":
        from asset_forge.mesh_audit import audit_mesh_portable

        return audit_mesh_portable(
            args["model_bin"],
            domain_id=args.get("domain_id"),
            ambient=int(args.get("ambient", 25)),
            contrast_stored=int(args.get("contrast_stored", 20)),
            max_sliver_share=float(args.get("max_sliver_share", 0.20)),
            max_flat_ratio=float(args.get("max_flat_ratio", 0.05)),
            max_below_L14=float(args.get("max_below_L14", 0.50)),
            max_front_below_L14=float(args.get("max_front_below_L14", 0.35)),
            max_small_lumps=int(args.get("max_small_lumps", 2)),
            room=bool(args.get("room", False)),
        )
    if name == "clean_and_encode_glb":
        if args.get("recipe"):
            from asset_forge.crisp_osrs_pipeline import convert_trellis_crisp_osrs

            out_dir = Path(args["out_bin"]).parent if args.get("out_bin") else Path(args.get("out_dir", "."))
            return convert_trellis_crisp_osrs(
                args["glb_path"],
                args["recipe"],
                out_dir,
                from_stage=str(args.get("from_stage", "dense")),
                cad_accessories=args.get("cad_accessories"),
            )
        from asset_forge.mesh_pipeline import clean_and_encode_glb

        res = clean_and_encode_glb(
            args["glb_path"],
            args["out_bin"],
            target_height_u=float(args.get("target_height_u", 580.0)),
            target_quads=int(args["target_quads"]) if args.get("target_quads") is not None else None,
            rev_era=str(args.get("rev_era", "rev239_osrs")),
            polygon_tier=str(args.get("polygon_tier", "balanced")),
            palette_guard=str(args.get("palette_guard", "strict_anti_crush")),
            voxel_size=float(args.get("voxel_size", 0.045)),
            ao_rays=int(args.get("ao_rays", 128)),
            semantic_palette=args.get("semantic_palette"),
            ambient=args.get("ambient"),
            contrast_stored=args.get("contrast_stored"),
            render_dir=args.get("render_dir"),
            attach_cad_bin=args.get("attach_cad_bin"),
            weapon_height_ratio=float(args.get("weapon_height_ratio", 1.04)),
            weapon_grip_frac=float(args.get("weapon_grip_frac", 0.42)),
        )
        res["legacy_v3_mesh_pipeline"] = True
        res["recommended_v4_tool"] = "convert_trellis_crisp_osrs"
        return res
    if name == "package_for_tsps":
        from asset_forge.tsps_packager import package_for_tsps

        return package_for_tsps(
            args["domain_id"],
            args["asset_name"],
            args["out_dir"],
            model_bins=args.get("model_bins"),
            icon_png=args.get("icon_png"),
            sprite_files=args.get("sprite_files"),
            anim_files=args.get("anim_files"),
            media_files=args.get("media_files"),
            rev_era=args.get("rev_era", "rev239_osrs"),
            creativity=int(args.get("creativity", 8)),
            polygon_tier=args.get("polygon_tier"),
            boss_spec=args.get("boss_spec"),
            scale_tiles=args.get("scale_tiles"),
            palette_guard=str(args.get("palette_guard", "strict_anti_crush")),
            npc_scale=args.get("npc_scale", 128),
            static_npc_id=args.get("static_npc_id"),
            held_item_id=args.get("held_item_id"),
            held_study=args.get("held_study"),
            held_icon=args.get("held_icon"),
            armour_set=args.get("armour_set"),
            object_pair=args.get("object_pair"),
            room_kit=args.get("room_kit"),
            motion_kit=args.get("motion_kit"),
            native_study=args.get("native_study"),
            base_model_id=int(args.get("base_model_id", 1004000)),
            ambient=args.get("ambient"),
            contrast_stored=args.get("contrast_stored"),
            animation_id=int(args["animation_id"]) if args.get("animation_id") is not None else None,
            sequence_ids=args.get("sequence_ids"),
        )
    if name == "build_prompt":
        return build_prompt(
            args["domain_id"],
            args["asset_name"],
            mode=args.get("mode", "hero_concept"),
            target_model=args.get("target_model", "image-generator"),
            rev_era=args.get("rev_era", "rev239_osrs"),
            creativity=int(args.get("creativity", 8)),
            polygon_tier=args.get("polygon_tier", "balanced"),
            scale_tiles=args.get("scale_tiles"),
            palette_guard=args.get("palette_guard", "strict_anti_crush"),
            theme_world=args.get("theme_world", "classic_osrs"),
            palette_hex=args.get("palette_hex"),
            materials_desc=args.get("materials_desc", ""),
            silhouette_desc=args.get("silhouette_desc", ""),
            body_plan=args.get("body_plan"),
            creativity_focus=args.get("creativity_focus"),
            creature_role=args.get("creature_role"),
            reference_roles=args.get("reference_roles"),
            sheet_items=args.get("sheet_items"),
            sheet_grid=args.get("sheet_grid", "2x2"),
            ground_patch=args.get("ground_patch"),
            bg_hex=args.get("bg_hex", "#302B25"),
            edit_change=args.get("edit_change"),
            edit_preserve=args.get("edit_preserve"),
        )
    if name == "lint_prompt":
        return lint_prompt(
            args["prompt"],
            target_model=args.get("target_model", "image-generator"),
            ref_count=int(args.get("ref_count", 0)),
            is_trellis_apose=bool(args.get("is_trellis_apose", False)),
        )
    if name == "make_guide":
        from asset_forge.image_ops import make_guide

        return make_guide(
            args["out_png"],
            cols=int(args.get("cols", 4)),
            rows=int(args.get("rows", 2)),
            width=int(args.get("width", 1536)),
            height=int(args.get("height", 1024)),
            style=args.get("style", "corners"),
            margin_px=int(args.get("margin_px", 48)),
            gutter_px=int(args.get("gutter_px", 36)),
        )
    if name == "cutout_white_to_alpha":
        from asset_forge.image_ops import cutout_white_to_alpha

        return cutout_white_to_alpha(
            args["src_img"],
            args["dst_png"],
            threshold=int(args.get("threshold", 236)),
            remove_interior_white=bool(args.get("remove_interior_white", True)),
        )
    if name == "split_sheet":
        from asset_forge.image_ops import split_sheet

        return split_sheet(
            args["source_png"],
            args["out_dir"],
            names=args.get("names"),
            mode=args.get("mode", "alpha"),
            cols=args.get("cols"),
            rows=args.get("rows"),
            min_area=int(args.get("min_area", 64)),
            pad=int(args.get("pad", 4)),
        )
    if name == "make_icon_36x32":
        from asset_forge.image_ops import make_icon_36x32

        return make_icon_36x32(
            args["src_img"],
            args["dst_png"],
            bg_threshold=int(args.get("bg_threshold", 236)),
            remove_interior_white=bool(args.get("remove_interior_white", True)),
            auto_orient_diagonal=bool(args.get("auto_orient_diagonal", True)),
        )
    if name == "verify_icon_36x32":
        from asset_forge.gates import check_icon_36x32

        res = check_icon_36x32(args["icon_png"])
        if args.get("check_bank_readability"):
            from asset_forge.image_ops import check_icon_bank_readability

            res = dict(res)
            res["bank_readability"] = check_icon_bank_readability(args["icon_png"])
            res["ok"] = bool(res.get("ok")) and bool(res["bank_readability"]["ok"])
        return res
    if name == "make_contact_sheet":
        from asset_forge.image_ops import make_contact_sheet

        return make_contact_sheet(
            args["labeled_images"],
            args["out_png"],
            cols=int(args.get("cols", 2)),
            cell_w=int(args.get("cell_w", 512)),
            cell_h=int(args.get("cell_h", 512)),
            title=args.get("title"),
        )
    if name == "make_slate_bg":
        from asset_forge.image_ops import make_slate_bg

        return make_slate_bg(args["src_img"], args["dst_img"])
    if name == "render_canvas":
        return render_canvas_html(args["workflow"], out_html=args.get("out_html"))
    if name == "render_gallery_index":
        return render_gallery_index(
            args.get("gallery_root"),
            out_html=args.get("out_html"),
            title=args.get("title", "OSRS Asset Forge â€” Master Review Hub"),
            subtitle=args.get("subtitle", "Click any test card to open its full interactive node-canvas board."),
            enforce_visual_judge=bool(args.get("enforce_visual_judge", True)),
            enforce_card_completeness=bool(args.get("enforce_card_completeness", True)),
        )
    if name == "list_gallery":
        return list_gallery(args.get("gallery_root"))
    if name == "inspect_node":
        return inspect_node(load_workflow(args["workflow"]), args["node_id"])
    if name == "compare_held_focus":
        from asset_forge.held_compare import compare_focus
        return compare_focus(**args)
    if name == "trace_held_motion":
        from asset_forge.held_motion import motion_contact
        return motion_contact(**args)
    if name == "find_held_references":
        from asset_forge.held_refs import references
        return references(**args)
    if name == "inspect_held_slot":
        from asset_forge.held_slot import inspect_slot
        return inspect_slot(**args)
    if name == "sculpt_held_art":
        from asset_forge.held_sculpt import sculpt
        return sculpt(**args)
    if name == "verify_room_walk":
        from asset_forge.room_walk import verify_room_walk
        return verify_room_walk(**args)
    if name == "find_room_peers":
        from asset_forge.room_peers import find_room_peers
        return find_room_peers(**args)
    if name == "stage_room":
        from asset_forge.room_stage import prepare_room_study
        return prepare_room_study(**args)
    if name == "compose_room":
        from asset_forge.room_compose import compose_room
        return compose_room(**args)
    if name == "build_cad_asset":
        if "room_spec" in args:
            from asset_forge.room_build import build_room
            if (args["domain_id"] != "room_lair_hd" or args.get("scale_tiles", "room_chunk") != "room_chunk"
                    or any(k in args for k in ("armour_spec", "held_spec", "boss_spec", "hinged_spec"))):
                raise ValueError("Use room_spec only with room_lair_hd and room_chunk")
            return build_room(args["room_spec"], args["out_bin"], polygon_tier=args.get("polygon_tier", "balanced"),
                              creativity=int(args.get("creativity", 8)), rev_era=args.get("rev_era", "rev239_osrs"))
        if "hinged_spec" in args:
            from asset_forge.object_build import build_hinged

            if args["domain_id"] != "object_furniture" or any(k in args for k in ("armour_spec", "held_spec", "boss_spec")):
                raise ValueError("hinged_spec requires object_furniture alone")
            return build_hinged(args["hinged_spec"], args["out_bin"], polygon_tier=args.get("polygon_tier", "balanced"),
                                creativity=int(args.get("creativity", 8)), scale_tiles=args.get("scale_tiles", "3x3"),
                                rev_era=args.get("rev_era", "rev239_osrs"))
        if "armour_spec" in args:
            from asset_forge.armour_build import build_armour

            if args["domain_id"] != "armour_tweak" or "boss_spec" in args or "held_spec" in args:
                raise ValueError("armour_spec requires armour_tweak alone")
            return build_armour(args["armour_spec"], args["out_bin"],
                                polygon_tier=args.get("polygon_tier", "balanced"),
                                creativity=int(args.get("creativity", 8)),
                                rev_era=args.get("rev_era", "rev239_osrs"))
        if "held_spec" in args:
            from asset_forge.held_study import build_held_item

            if args["domain_id"] != "weapon_hd" or "boss_spec" in args:
                raise ValueError("held_spec is only for held items in weapon_hd")
            return build_held_item(args["held_spec"], args["out_bin"],
                                   polygon_tier=args.get("polygon_tier", "balanced"),
                                   creativity=int(args.get("creativity", 8)),
                                   rev_era=args.get("rev_era", "rev239_osrs"))
        if args["domain_id"] == "boss_hd_static":
            from asset_forge.boss_surfaces import build_boss_surfaces

            if not args.get("boss_spec"):
                raise ValueError("A boss requires an authored boss_spec")
            return build_boss_surfaces(
                args["boss_spec"], args["out_bin"], polygon_tier=args.get("polygon_tier", "balanced"),
                scale_tiles=args.get("scale_tiles", "5x5"), creativity=int(args.get("creativity", 8)),
                rev_era=args.get("rev_era", "rev239_osrs"), palette_guard=args.get("palette_guard", "strict_anti_crush"),
            )
        from asset_forge.domain_builders import build_cad_asset

        return build_cad_asset(
            args["domain_id"],
            args["out_bin"],
            archetype=str(args.get("archetype", "default")),
            palette=str(args.get("palette", "default")),
            rev_era=str(args.get("rev_era", "rev239_osrs")),
            creativity=int(args.get("creativity", 8)),
            polygon_tier=str(args.get("polygon_tier", "balanced")),
            scale_tiles=str(args.get("scale_tiles", "1x1")),
            palette_guard=str(args.get("palette_guard", "strict_anti_crush")),
            priority=int(args.get("priority", 0)),
            ao_rays=int(args.get("ao_rays", 64)),
            render_dir=args.get("render_dir"),
            title=args.get("title"),
            vfx_frames=int(args.get("vfx_frames", 0)),
        )
    if name == "tweak_armour_mf":
        if args.get("v4_recipe") or args.get("slot_recipes"):
            from asset_forge.armour_tweak_v4 import build_armour_set_mf

            slot = str(args.get("slot", "platebody"))
            slot_bases = {slot: (args["male_donor_bin"], args["female_donor_bin"])}
            slot_recipes = args.get("slot_recipes") or {slot: args["v4_recipe"]}
            return build_armour_set_mf(slot_bases, slot_recipes, args["out_dir"], run_bvh_clearance=bool(args.get("run_bvh_clearance", True)))
        from asset_forge.domain_builders import tweak_armour_mf

        res = tweak_armour_mf(
            args["male_donor_bin"],
            args["female_donor_bin"],
            args["out_dir"],
            ground_donor_bin=args.get("ground_donor_bin"),
            primary_hex=str(args.get("primary_hex", "#3E535E")),
            trim_hex=str(args.get("trim_hex", "#C99A44")),
            accent_hex=str(args.get("accent_hex", "#2FC4B8")),
            rev_era=str(args.get("rev_era", "rev239_osrs")),
            creativity=int(args.get("creativity", 7)),
            palette_guard=str(args.get("palette_guard", "strict_anti_crush")),
            asset_name=str(args.get("asset_name", "Tweaked Armour")),
        )
        res["legacy_v3_armour_fallback"] = True
        res["diagnostic_only"] = True
        res["recommended_v4_tool"] = "tweak_armour_v4"
        return res
    if name == "compile_native_effects":
        from asset_forge.classic_effects import compile_effects
        return compile_effects(**args)
    if name == "render_native_effects":
        from asset_forge.effect_study import render_effects
        return render_effects(**args)
    if name == "inspect_motion_trace":
        from asset_forge.motion_trace import inspect_trace
        return inspect_trace(**args)
    if name == "review_motion_beats":
        from asset_forge.motion_beats import review_beats
        return review_beats(**args)
    if name == "review_motion_playback":
        from asset_forge.motion_reel import make_reel
        return make_reel(**args)
    if name == "render_native_motion":
        from asset_forge.motion_study import render_motion
        return render_motion(**args)
    if name == "recover_motion_marker":
        from asset_forge.motion_gap import recover_marker
        return recover_marker(**args)
    if name == "check_motion_visibility":
        from asset_forge.motion_visibility import check_visibility
        return check_visibility(**args)
    if name == "check_motion_promises":
        from asset_forge.motion_promises import check_promises
        return check_promises(**args)
    if name == "fit_native_rig":
        from asset_forge.motion_fit import fit_rig
        return fit_rig(**args)
    if name == "stage_native_motion":
        from asset_forge.motion_stage import stage_motion
        return stage_motion(**args)
    if name == "find_motion_references":
        from asset_forge.motion_references import motion_references
        return motion_references(**args)
    if name == "audit_native_motion":
        from asset_forge.motion_audit import audit_motion
        return audit_motion(**args)
    if name == "score_native_motion":
        from asset_forge.motion_score import score_motion
        return score_motion(**args)
    if name == "compile_native_motion":
        from asset_forge.native_motion import compile_motion
        return compile_motion(**args)
    if name == "build_a22_showcase":
        from asset_forge.domain_builders import build_a22_showcase

        return build_a22_showcase(
            args["model_bin"],
            args["out_dir"],
            asset_name=str(args.get("asset_name", "A22 Animated Boss")),
            auto_anti_crush_lift=bool(args.get("auto_anti_crush_lift", False)),
            palette_guard=str(args.get("palette_guard", "strict_anti_crush")),
        )
    if name == "inspect_interface_playback":
        from asset_forge.interface_playback import inspect_playback
        return inspect_playback(**args)
    if name == "inspect_interface_ink":
        from asset_forge.interface_ink import inspect_ink
        return inspect_ink(**args)
    if name == "revise_native_interface":
        from asset_forge.interface_revision import revise_interface
        return revise_interface(**args)
    if name == "plan_native_interface":
        from asset_forge.interface_layout import plan_interface
        return plan_interface(**args)
    if name == "preview_native_interface":
        from asset_forge.interface_preview import preview_interface
        return preview_interface(**args)
    if name == "compile_native_interface":
        from asset_forge.interface_pack import compile_interface
        return compile_interface(**args)
    if name == "build_ui_pack":
        from asset_forge.domain_builders import build_ui_pack

        return build_ui_pack(
            args["out_dir"],
            source_sheets=args.get("source_sheets"),
            extra_icon_sources=args.get("extra_icon_sources"),
            model_icon_sources=args.get("model_icon_sources"),
            pack_title=str(args.get("pack_title", "OSRS Inventory & Widget Suite")),
            mode=str(args.get("mode", "inventory_sheet")),
        )
    if name == "encode_showcase_reel":
        if bool(args.get("gameplay_video")) == bool(args.get("model_bin")):
            raise ValueError("Supply exactly one of gameplay_video and model_bin")
        if args.get("gameplay_video"):
            from asset_forge.gameplay_reel import encode_gameplay_reel

            return encode_gameplay_reel(
                args["gameplay_video"], args["out_mp4"], title=args.get("title", "In play"),
                concepts=args.get("concept_sheets", []), intro_s=float(args.get("intro_s", 4.8)),
                sample_s=args.get("sample_s"), second_title=args.get("second_title"),
                beats=args.get("beats"), panel_side=args.get("panel_side", "auto"),
            )
        if "beats" in args or "panel_side" in args:
            raise ValueError("Use beats and panel_side with gameplay_video")
        from asset_forge.domain_builders import encode_showcase_reel

        return encode_showcase_reel(
            args["model_bin"],
            args["out_mp4"],
            title=str(args.get("title", "OSRS Asset Forge Showcase")),
            reference_image=args.get("reference_image"),
            concept_png=args.get("concept_png"),
            frames=int(args.get("frames", 36)),
            fps=int(args.get("fps", 25)),
            ambient=int(args.get("ambient", 25)),
            contrast_stored=int(args.get("contrast_stored", 20)),
            extra_anim_frames=args.get("extra_anim_frames"),
            live_tsps_capture=args.get("live_tsps_capture"),
        )
    if name == "genvas_status":
        return genvas_status()
    if name == "score_concept_realization":
        from asset_forge.concept_fidelity import score_concept_realization

        cpairs = [tuple(p) for p in args["cell_pairs"]] if args.get("cell_pairs") else None
        return score_concept_realization(
            args.get("concept_png"),
            args.get("render_png"),
            out_strip_png=args.get("out_strip_png"),
            title=str(args.get("title", "Concept vs Realization")),
            allow_mirror=bool(args.get("allow_mirror", True)),
            inapplicable_reason=args.get("inapplicable_reason"),
            min_pass_pct=args.get("min_pass_pct"),
            frame_renders=args.get("frame_renders"),
            cell_pairs=cpairs,
        )
    if name == "generate_trellis2_glb":
        from asset_forge.trellis_bridge import generate_trellis2_glb

        return generate_trellis2_glb(
            args["concept_png"],
            args["out_glb"],
            ledger_path=args["ledger_path"],
            key_path=args.get("key_path"),
            seed=int(args.get("seed", 42)),
            resolution=str(args.get("resolution", "1024")),
            decimation_target=int(args.get("decimation_target", 100000)),
            texture_size=int(args.get("texture_size", 1024)),
            allow_paid_hf_gpu=bool(args.get("allow_paid_hf_gpu", False)),
            spend_cap_usd=float(args.get("spend_cap_usd", 0.0)),
        )
    if name == "rig_and_animate_a22":
        from asset_forge.a22_rig_builder import rig_and_animate_a22

        return rig_and_animate_a22(
            args["model_bin"],
            args["out_dir"],
            asset_name=str(args.get("asset_name", "Animated Boss")),
            choreography_style=str(args.get("choreography_style", "agile_glaive")),
            bone_count=int(args.get("bone_count", 48)),
            weapon_bin=args.get("weapon_bin"),
            concept_png=args.get("concept_png"),
            ambient=int(args.get("ambient", 25)),
            contrast_stored=int(args.get("contrast_stored", 20)),
            compare_signature_json=args.get("compare_signature_json"),
            seq_id_base=int(args.get("seq_id_base", 1010510)),
            weapon_mount=str(args.get("weapon_mount", "regrip")),
            weapon_grip_point=tuple(args["weapon_grip_point"]) if args.get("weapon_grip_point") else None,
            weapon_grip_frac=float(args.get("weapon_grip_frac", 0.06)),
            limb_weight_mode=str(args.get("limb_weight_mode", "legacy")),
        )
    if name == "build_concept_cad":
        from asset_forge.domain_builders import build_concept_cad

        return build_concept_cad(
            args["domain_id"],
            args["script_path"],
            args["out_bin"],
            concept_png=args.get("concept_png"),
            rev_era=str(args.get("rev_era", "rev239_osrs")),
            creativity=int(args.get("creativity", 8)),
            polygon_tier=str(args.get("polygon_tier", "balanced")),
            scale_tiles=str(args.get("scale_tiles", "1x1")),
            palette_guard=str(args.get("palette_guard", "strict_anti_crush")),
            palette_hex=args.get("palette_hex"),
            priority=int(args.get("priority", 0)),
            ao_rays=int(args.get("ao_rays", 128)),
            render_dir=args.get("render_dir"),
            title=args.get("title"),
        )
    if name == "verify_sanitized_provenance":
        from asset_forge.provenance import verify_sanitized_provenance

        return verify_sanitized_provenance(
            args["suite_root"],
            corpus_manifest_path=args.get("corpus_manifest_path"),
            roster_path=args.get("roster_path"),
            ledger_path=args.get("ledger_path"),
            key_path=args.get("key_path"),
            stock_donor_allowlist=args.get("stock_donor_allowlist"),
        )
    if name == "verify_tsps_live":
        from asset_forge.tsps_live import verify_tsps_live

        return verify_tsps_live(
            args["pack_dir"],
            out_dir=args.get("out_dir"),
            tsps_url=args.get("tsps_url"),
            trigger_action=str(args.get("trigger_action", "spawn_and_render")),
        )
    if name == "import_owner_grades":
        from asset_forge.verdict_bridge import import_owner_grades

        return import_owner_grades(
            args["owner_grades_json"],
            args["out_verdict_json"],
            locked_predictions_json=args.get("locked_predictions_json"),
            sitting_id=str(args.get("sitting_id", "sitting-forge-v3")),
        )
    if name == "port_highrev_donor":
        from asset_forge.highrev_porter import port_highrev_donor

        return port_highrev_donor(
            args.get("donor_bin"),
            args["candidate_body_bin"],
            args["out_dir"],
            source_rev=str(args.get("source_rev", "r614")),
            donor_cache_id=args.get("donor_cache_id"),
            asset_name=str(args.get("asset_name", "High-Rev Port Boss")),
            concept_png=args.get("concept_png"),
        )
    if name == "render_native_item_icon":
        from asset_forge import native_renderer, paths as _paths

        exact = args.get("exact_model", False)
        if exact or (not _paths.is_strict_isolation() and _paths.get_research_items_exe()):
            return native_renderer.render_native_item_icon(
                args["model_bin"],
                args["out_png"],
                zoom=int(args.get("zoom", 1400)),
                xan2d=int(args.get("xan2d", 225)),
                yan2d=int(args.get("yan2d", 385)),
                zan2d=int(args.get("zan2d", 0)),
                xof2d=int(args.get("xof2d", 0)),
                yof2d=int(args.get("yof2d", 0)),
                ambient=int(args.get("item_ambient", 0)),
                contrast=int(args.get("item_contrast", 0)),
                center_model=not exact,
                auto_fit=args.get("auto_fit", True),
            )
        from asset_forge.ui_native import render_native_item_icon as _py_icon

        res = _py_icon(
            args["model_bin"],
            args["out_png"],
            yaw_deg=float(args.get("yaw_deg", 38.0)),
            pitch_deg=float(args.get("pitch_deg", 24.0)),
            roll_deg=float(args.get("roll_deg", 0.0)),
            ambient=int(args.get("ambient", 25)),
            contrast_stored=int(args.get("contrast_stored", 20)),
            also_zoom_8x=args.get("also_zoom_8x"),
        )
        res["diagnostic_only"] = True
        return res
    if name == "ideate_concept":
        from asset_forge.concept_ideation import ideate_concept as _ideate_concept, lint_concept_brief

        if args.get("out_dir"):
            return _ideate_concept(args["brief"], args["out_dir"])
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            res = _ideate_concept(args["brief"], td)
        return res
    if name == "audit_concept_readiness":
        from asset_forge.concept_ideation import audit_concept_readiness as _audit_concept_readiness

        verdict_obj = args.get("judge_verdict")
        if verdict_obj is None and ("verdict" in args or "scores" in args):
            v_str = str(args.get("verdict", "")).lower()
            ok_v = v_str in ("ready", "ready_for_3d", "pass", "strong", "close")
            verdict_obj = {
                "ready_for_3d": ok_v,
                "silhouette_hook_clear": ok_v,
                "material_contrast_3_to_4_families": ok_v,
                "focal_anatomy_or_craft_crisp": ok_v,
                "osrs_readability_at_1x": ok_v,
                "no_banned_tropes": ok_v,
                "notes": str(args.get("notes") or args.get("defects") or ""),
            }
        brief_j = args.get("brief_json") or (Path(args["out_dir"]) / "concept_brief.json" if args.get("out_dir") else Path(args["concept_png"]).parent / "concept_brief.json")
        return _audit_concept_readiness(args["concept_png"], brief_j, judge_verdict=verdict_obj)
    if name == "inspect_raw_glb_4view":
        from asset_forge.trellis_bridge import inspect_raw_glb_4view

        return inspect_raw_glb_4view(args["glb_path"], args["out_png"])
    if name == "convert_trellis_crisp_osrs":
        from asset_forge.crisp_osrs_pipeline import convert_trellis_crisp_osrs

        return convert_trellis_crisp_osrs(
            args["glb_path"],
            args["recipe"],
            args["out_dir"],
            from_stage=str(args.get("from_stage", "dense")),
            cad_accessories=args.get("cad_accessories"),
        )
    if name == "build_hd_weapon_blender":
        from asset_forge.hd_blender_craft import build_hd_weapon_blender

        return build_hd_weapon_blender(
            args["script_path"],
            args["out_dir"],
            extra_args=args.get("extra_args"),
            two_handed=bool(args.get("two_handed", True)),
        )
    if name == "audit_wearables_gate":
        from asset_forge.hd_blender_craft import audit_wearables_gate

        return audit_wearables_gate(
            args["model_bin"],
            two_handed=bool(args.get("two_handed", True)),
            max_tris=int(args["max_tris"]) if args.get("max_tris") is not None else None,
            domain_id=str(args.get("domain_id", "weapon_hd")),
            slot=args.get("slot"),
            donor_bin=args.get("donor_bin"),
            new_plate_face_start=int(args["new_plate_face_start"]) if args.get("new_plate_face_start") is not None else None,
            check_helm_standoff=bool(args.get("check_helm_standoff", False)),
            female=bool(args.get("female", False)),
            mf_clearance_receipt=args.get("mf_clearance_receipt"),
            craft_style=str(args.get("craft_style", "auto")),
        )
    if name == "build_monumental_lair_blender":
        from asset_forge.lair_kit_builder import ClosedChunkBuilder, bake_world_ao_and_export_chunks

        spec = json.loads(Path(args["spec_json"]).read_text(encoding="utf-8"))
        chunks = []
        for ch_spec in spec.get("chunks", []):
            cb = ClosedChunkBuilder(ch_spec["name"])
            for p in ch_spec.get("boxes", []):
                cb.add_beveled_box(**p)
            for p in ch_spec.get("pillars", []):
                cb.add_fluted_pillar(**p)
            for p in ch_spec.get("friezes", []):
                cb.add_ring_frieze(**p)
            chunks.append(cb)
        return bake_world_ao_and_export_chunks(
            chunks,
            spec["palettes"],
            args["out_dir"],
            max_face_textures=args.get("max_face_textures"),
        )
    if name == "tweak_armour_v4":
        from asset_forge.armour_tweak_v4 import tweak_armour_piece

        return tweak_armour_piece(args["base_bin"], args["out_bin"], args["recipe"])
    if name == "run_mf_anim_clearance":
        from asset_forge import mf_anim_clearance

        if args.get("mode") == "weapon":
            return mf_anim_clearance.run_weapon_bvh_clearance(
                args["male_weapon_bin"],
                args.get("female_weapon_bin"),
                slot=str(args.get("slot", "weapon")),
                seqs=args.get("seqs"),
                grip_radius_u=float(args.get("grip_radius_u", 24.0)),
                out_dir=args.get("out_dir"),
            )
        return mf_anim_clearance.run_mf_anim_clearance(
            args["male_slots"],
            args.get("female_slots"),
            seqs=args.get("seqs"),
            out_dir=args.get("out_dir"),
        )
    if name == "render_native_fortis":
        from asset_forge.native_renderer import render_native_fortis, render_npc_study

        if "boss_focus" in args:
            from asset_forge.boss_focus import inspect_boss_focus
            if set(args) - {"model_bins", "out_dir", "boss_focus", "npc_scale", "ambient", "contrast"}:
                raise ValueError("Use boss_focus by itself on one colour bin")
            return inspect_boss_focus(**args)
        if "npc_fit" in args:
            from asset_forge.npc_fit import render_npc_fit

            allowed = {"npc_fit", "model_bins", "out_dir", "size_tiles", "npc_scale",
                       "ambient", "contrast", "peer_npc_id", "probe_parts"}
            if "size_tiles" not in args or set(args) - allowed:
                raise ValueError("Use npc_fit with the real size_tiles and no other study or camera options")
            return render_npc_fit(**args)
        if "probe_parts" in args:
            raise ValueError("Use probe_parts only with npc_fit")

        if "room_study" in args or "room_modes" in args:
            from asset_forge.room_study import PLAY, render_room_study

            if "room_study" not in args or args["model_bins"] or set(args) - {"model_bins", "out_dir", "views", "room_study", "room_modes"}:
                raise ValueError("Use only room_study options and an empty model_bins array")
            return render_room_study(args["room_study"], args["out_dir"], views=args.get("views", PLAY),
                                     modes=args.get("room_modes", ("play", "room")))

        if "object_study" in args or "object_center" in args or "object_focus_height" in args:
            from asset_forge.object_study import STANDARD, render_object_study

            if "object_study" not in args or args["model_bins"] or set(args) - {"model_bins", "object_study", "object_center", "object_focus_height", "out_dir", "views", "focal", "show_player"}:
                raise ValueError("Supply the object models and definitions inside object_study only")
            return render_object_study(args["object_study"], args["out_dir"],
                                       views=args.get("views", STANDARD), focal=args.get("focal", 256),
                                       show_player=args.get("show_player", True),
                                       center=args.get("object_center", (1825, 3107)),
                                       focus_height=args.get("object_focus_height", 80))
        if args.get("npc_study"):
            if "size_tiles" not in args:
                raise ValueError("An NPC study needs the actual size_tiles")
            return render_npc_study(
                args["model_bins"], args["out_dir"], size_tiles=int(args["size_tiles"]),
                npc_scale=int(args.get("npc_scale", 128)), ambient=int(args.get("ambient", 0)),
                contrast=int(args.get("contrast", 0)), peer_npc_id=args.get("peer_npc_id"),
                focal=int(args.get("focal", 256)), show_player=args.get("show_player", True),
                yaw_offset=args.get("yaw_offset", 0),
                compare_npc_study=args.get("compare_npc_study"),
            )
        if any(k in args for k in ("peer_npc_id", "show_player", "focal", "yaw_offset", "compare_npc_study")):
            raise ValueError("Use npc_study for peers, player positioning or fixed focal length")
        scale = int(args.get("npc_scale", 128))
        return render_native_fortis(
            args["model_bins"],
            args["out_dir"],
            scale=(scale, scale),
            name=str(args.get("name", "boss")),
            size_tiles=int(args.get("size_tiles", 3)),
            ambient=int(args.get("ambient", 0)),
            contrast=int(args.get("contrast", 0)),
            views=tuple(args["views"]) if args.get("views") else ("hero550", "head600", "onex", "rear34", "side"),
        )
    if name == "render_w1b_studio":
        from asset_forge.native_renderer import render_w1b_studio

        if "armour_trim" in args and "armour_seams" not in args:
            raise ValueError("Use armour_trim with armour_seams")
        if "armour_seams" in args:
            if not args.get("armour_study") or args.get("held_study") or args.get("detail"):
                raise ValueError("Use armour_seams with armour_study alone")
            from asset_forge.armour_seams import scan_armour_seams
            return scan_armour_seams(args["model_bin"], args["out_dir"], args["armour_seams"],
                                     peer=args.get("armour_peer"), trim=args.get("armour_trim"))
        if args.get("armour_study"):
            from asset_forge.armour_study import armour_study

            if args.get("held_study"):
                raise ValueError("Select one native study at a time")
            return armour_study(args["model_bin"], args["out_dir"],
                                peer=args.get("armour_peer"), detail=args.get("detail", False))
        if args.get("held_study"):
            from asset_forge.held_study import held_study
            return held_study(args["model_bin"], args["out_dir"], female_bin=args.get("female_bin"),
                              peer_item_id=args.get("peer_item_id"), stance=args.get("stance", "shadow"),
                              detail=args.get("detail", False))

        return render_w1b_studio(
            args["model_bin"],
            args["out_dir"],
            name=str(args.get("name", "item")),
            slot=str(args.get("slot", "head+hair+jaw+body+arms+hands+legs+feet")),
        )
    if name == "audit_jagex_crispness":
        from asset_forge.crispness_audit import audit_jagex_crispness

        sc = tuple(int(x) for x in args["scale"]) if args.get("scale") else (128, 128)
        return audit_jagex_crispness(
            args["model_bins"],
            scale=sc,
            ambient=int(args.get("ambient", 0)),
            contrast_stored=int(args.get("contrast_stored", 0)),
        )
    if name == "judge_asset_visual":
        from asset_forge.visual_judge import evaluate_pairwise_ab, write_visual_judge_receipt

        pw = (
            evaluate_pairwise_ab(args["pairwise_runs"], mode=str(args.get("pairwise_mode", "candidate")))
            if args.get("pairwise_runs")
            else None
        )
        return write_visual_judge_receipt(
            args["asset_dir"],
            domain_id=str(args["domain_id"]),
            model_bins=list(args["model_bins"]),
            native_renders=dict(args["native_renders"]),
            judge_backend=str(args["judge_backend"]),
            calibration_id=str(args["calibration_id"]),
            calibration_status=str(args["calibration_status"]),
            tier=str(args["tier"]),
            scores=dict(args["scores"]),
            noul=dict(args["noul"]),
            pairwise_ab=pw,
            renderer_mode=str(args.get("renderer_mode", "native_rev239_arena_view")),
            iteration=int(args.get("iteration", 1)),
            notes=str(args.get("notes", "")),
        )
    if name == "open_judge_ticket":
        from asset_forge import judge_ledger

        return judge_ledger.open_judge_ticket(
            args["asset_dir"], args["image_path"], mode=str(args.get("mode", "single_card")), purpose=str(args.get("purpose", "primary")),
            pw_mode=str(args.get("pw_mode", "candidate")), candidate_side=args.get("candidate_side"), opponent_image=args.get("opponent_image"),
            opponent_label=args.get("opponent_label"), extra_images=args.get("extra_images"),
        )
    if name == "close_judge_ticket":
        from asset_forge import judge_ledger

        res = judge_ledger.close_judge_ticket(args["asset_dir"], str(args["ticket_id"]), thread_id=str(args["thread_id"]), verbatim_output=args["verbatim_output"])
        return {k: v for k, v in res.items() if k != "run"} | ({"run_number": res["run"]["run"], "purpose": res["run"]["purpose"]} if res.get("ok") else {})
    if name == "cancel_judge_ticket":
        from asset_forge import judge_ledger

        return judge_ledger.cancel_judge_ticket(args["asset_dir"], str(args["ticket_id"]), reason=str(args["reason"]))
    if name == "seal_asset_visual":
        from asset_forge import judge_ledger

        return judge_ledger.seal_asset(
            args["asset_dir"], domain_id=str(args["domain_id"]), model_bins=list(args["model_bins"]), native_renders=dict(args["native_renders"]),
            renderer_mode=str(args["renderer_mode"]), calibration_id=str(args["calibration_id"]), calibration_status=str(args["calibration_status"]),
            judge_backend=str(args.get("judge_backend", "antigravity/gemini-4-neon")), notes=str(args.get("notes", "")),
            primary_key=str(args.get("primary_key", "primary_blind_card")), primary_purpose=str(args.get("primary_purpose", "primary")),
        )
    if name == "export_a22_posed_frame":
        from asset_forge import a22_rig_builder

        return a22_rig_builder.export_posed_frame_bin(
            args["skinned_bin"], args["skeleton_json"], args["out_bin"], clip=str(args.get("clip", "attack_1")), t=float(args.get("t", 0.52)),
            choreography_style=str(args.get("choreography_style", "agile_glaive")),
        )
    if name == "write_a22_route2_animation":
        from asset_forge import a22_rig_builder

        return a22_rig_builder.write_route2_anim_json(
            args["skeleton_json"], args["out_json"], a22lib_dir=args.get("a22lib_dir"), clip=str(args.get("clip", "attack_1")),
            choreography_style=str(args.get("choreography_style", "agile_glaive")), n_frames=int(args.get("n_frames", 24)),
            skeletal_id=int(args.get("skeletal_id", 1010512)), base_id=int(args.get("base_id", 9001)),
        )
    if name == "encode_slide_reel":
        from asset_forge import showcase_reel

        res = showcase_reel.encode_slide_reel(list(args["slides"]), args["out_mp4"], fps=int(args.get("fps", 25)))
        if res.get("ok") and args.get("contact_sheet_png"):
            ts = args.get("contact_sheet_timestamps") or [res["duration_s"] * f for f in (0.08, 0.36, 0.62, 0.90)]
            res["contact_sheet"] = showcase_reel.extract_contact_sheet(args["out_mp4"], args["contact_sheet_png"], [float(x) for x in ts])
        return res
    if name == "export_highrev_donor":
        from asset_forge import highrev_porter

        return highrev_porter.export_highrev_donor(int(args["model_id"]), args["out_bin"], source_rev=str(args.get("source_rev", "r561")), tools_dir=args.get("tools_dir"))
    if name == "jev_tripwire_check":
        from asset_forge import jev_tripwire

        return jev_tripwire.evaluate_tripwire(
            args["render_png"],
            domain_id=str(args["domain_id"]),
            concept_png=args.get("concept_png"),
            jagex_peer_png=args.get("jagex_peer_png"),
            strict_threshold=float(args.get("strict_threshold", 0.50)),
            min_raids4_prob=float(args.get("min_raids4_prob", 0.55)),
            max_defect_prob=float(args.get("max_defect_prob", 0.45)),
            enabled=args.get("enabled"),
        )
    if name == "calibrate_jev_tripwire":
        from asset_forge import jev_tripwire

        return jev_tripwire.calibrate_jev_tripwire(
            list(args["negative_cases"]),
            list(args["positive_raids4_cases"]),
            out_json=args.get("out_json"),
            strict_threshold=float(args.get("strict_threshold", 0.50)),
            min_raids4_prob=float(args.get("min_raids4_prob", 0.55)),
            max_defect_prob=float(args.get("max_defect_prob", 0.45)),
        )
    if name == "extract_concept_rs2_palette":
        from asset_forge import concept_parts

        return concept_parts.extract_concept_rs2_palette(
            args["concept_png"],
            out_json=args.get("out_json"),
            n_families=int(args.get("n_families", 5)),
            min_lightness=int(args.get("min_lightness", 20)),
            max_saturation=int(args.get("max_saturation", 6)),
        )
    if name == "decompose_concept_parts":
        from asset_forge import concept_parts

        return concept_parts.decompose_concept_parts(args["concept_png"], list(args["part_specs"]), args["out_dir"])
    if name == "make_matched_camera_overlay":
        from asset_forge import concept_parts

        return concept_parts.make_matched_camera_overlay(args["concept_png"], args["render_png"], args["out_png"], cell=int(args.get("cell", 384)), regions=args.get("regions"))
    if name == "build_modeling_critic_packet":
        from asset_forge import concept_parts

        return concept_parts.build_modeling_critic_packet(
            args["asset_name"],
            args["domain_id"],
            args["concept_png"],
            args["render_png"],
            overlay_png=args.get("overlay_png"),
            jagex_peer_png=args.get("jagex_peer_png"),
            part_roster_json=args.get("part_roster_json"),
            palette_json=args.get("palette_json"),
        )
    if name == "resolve_craft_grammar":
        from asset_forge import osrs_craft_grammar

        return {
            "ok": True,
            "polygon_tier_craft": osrs_craft_grammar.resolve_polygon_tier_craft(str(args.get("polygon_tier", "balanced"))),
            "creativity_morphology": osrs_craft_grammar.resolve_creativity_morphology(int(args.get("creativity", 8)), str(args["domain_id"])),
        }
    if name == "register_kit_piece":
        from asset_forge import kit_library

        ft = args.get("footprint_tiles") or [1, 1]
        return kit_library.register_kit_piece(
            args["library_json"],
            piece_id=str(args["piece_id"]),
            display_name=str(args["display_name"]),
            role=str(args["role"]),
            model_bin=args["model_bin"],
            footprint_tiles=(int(ft[0]), int(ft[1])),
            concept_png=args.get("concept_png"),
            owner_verdict=str(args.get("owner_verdict", "pending_owner_verdict")),
            theme_tags=args.get("theme_tags"),
        )
    if name == "compose_ensemble_lair":
        from asset_forge import kit_library

        return kit_library.compose_ensemble_lair(
            args["library_json"],
            list(args["placements"]),
            args["out_dir"],
            lair_name=str(args.get("lair_name", "Ensemble Raid Sanctuary")),
            tiles_x=int(args.get("tiles_x", 24)),
            tiles_z=int(args.get("tiles_z", 24)),
            combat_floor_x=int(args.get("combat_floor_x", 16)),
            combat_floor_z=int(args.get("combat_floor_z", 16)),
        )
    if name == "attach_rigid_armour_crest":
        from asset_forge import armour_attachments

        rings = [tuple(float(x) for x in r) for r in args["crest_rings_local"]]
        return armour_attachments.attach_rigid_armour_crest(
            args["donor_bin"],
            args["out_bin"],
            anchor_vertex_skin=int(args["anchor_vertex_skin"]),
            crest_rings_local=rings,
            tones=[int(t) for t in args["tones"]],
            sides=int(args.get("sides", 6)),
            axis=int(args.get("axis", 1)),
            anchor_side=str(args.get("anchor_side", "top")),
            clearance_gap_u=float(args.get("clearance_gap_u", 2.0)),
            mirror_x=bool(args.get("mirror_x", False)),
            priority=int(args.get("priority", 10)),
            palette_rules=args.get("palette_rules"),
        )
    if name == "forge_fable_craft_info":
        from asset_forge.fable_craft import get_fable_craft_info

        return get_fable_craft_info()
    if name == "forge_record_blockout_tournament":
        if args.get("workflow"):
            from asset_forge.workflow import record_blockout_tournament

            wf = load_workflow(args["workflow"])
            return record_blockout_tournament(
                wf,
                list(args["candidates"]),
                list(args["blind_votes"]),
                winner=str(args["winner"]),
                judged_at_gameplay_scale=bool(args.get("judged_at_gameplay_scale", True)),
                neutral_or_silhouette_control=bool(args.get("neutral_or_silhouette_control", True)),
                verbatim_non_win_quotes=args.get("verbatim_non_win_quotes"),
                hero_prop_candidates=args.get("hero_prop_candidates"),
                helm_candidates=args.get("helm_candidates"),
                helm_winner=args.get("helm_winner"),
                real_confirmation=args.get("real_confirmation"),
                concept_reblock=args.get("concept_reblock"),
                floor_first_check=args.get("floor_first_check"),
                timestamp=args.get("timestamp"),
            )
        from asset_forge.fable_craft.look_and_fix import LookAndFixSession

        ws = args.get("workspace_dir")
        if not ws:
            raise ValueError("Provide either 'workflow' or 'workspace_dir'.")
        return LookAndFixSession(ws).record_blockout_tournament(
            list(args["candidates"]),
            list(args["blind_votes"]),
            winner=str(args["winner"]),
            judged_at_gameplay_scale=bool(args.get("judged_at_gameplay_scale", True)),
            neutral_or_silhouette_control=bool(args.get("neutral_or_silhouette_control", True)),
            verbatim_non_win_quotes=args.get("verbatim_non_win_quotes"),
            hero_prop_candidates=args.get("hero_prop_candidates"),
            helm_candidates=args.get("helm_candidates"),
            helm_winner=args.get("helm_winner"),
            real_confirmation=args.get("real_confirmation"),
            concept_reblock=args.get("concept_reblock"),
            floor_first_check=args.get("floor_first_check"),
            timestamp=args.get("timestamp"),
        )
    if name == "forge_record_round":
        if args.get("workflow"):
            from asset_forge.workflow import record_build_round

            wf = load_workflow(args["workflow"])
            return record_build_round(
                wf,
                str(args["round_id"]),
                summary=str(args["summary"]),
                defects_targeted=list(args["defects_targeted"]),
                worst_3_problems_vs_peer=args.get("worst_3_problems_vs_peer"),
                blind_critique_quotes=args.get("blind_critique_quotes"),
                pair_votes=args.get("pair_votes"),
                before_png=args.get("before_png"),
                after_png=args.get("after_png"),
                timestamp=args.get("timestamp"),
            )
        from asset_forge.fable_craft.look_and_fix import LookAndFixSession

        ws = args.get("workspace_dir")
        if not ws:
            raise ValueError("Provide either 'workflow' or 'workspace_dir'.")
        return LookAndFixSession(ws).record_round(
            str(args["round_id"]),
            summary=str(args["summary"]),
            defects_targeted=list(args["defects_targeted"]),
            worst_3_problems_vs_peer=args.get("worst_3_problems_vs_peer"),
            blind_critique_quotes=args.get("blind_critique_quotes"),
            pair_votes=args.get("pair_votes"),
            before_png=args.get("before_png"),
            after_png=args.get("after_png"),
            timestamp=args.get("timestamp"),
        )
    if name == "forge_record_blind_panel":
        from asset_forge.workflow import record_blind_panel

        target = args.get("workflow") or args.get("workspace_dir") or args.get("asset_dir")
        if not target:
            raise ValueError("Provide 'workflow', 'workspace_dir', or 'asset_dir'.")
        return record_blind_panel(
            target,
            domain_id=args.get("domain_id"),
            votes=args.get("votes"),
            wins=int(args["wins"]) if args.get("wins") is not None else None,
            losses=int(args["losses"]) if args.get("losses") is not None else None,
            splits=int(args["splits"]) if args.get("splits") is not None else None,
            colour_wins=int(args["colour_wins"]) if args.get("colour_wins") is not None else None,
            colour_votes=int(args["colour_votes"]) if args.get("colour_votes") is not None else None,
            b_rate=float(args["b_rate"]) if args.get("b_rate") is not None else None,
            b_picks=int(args["b_picks"]) if args.get("b_picks") is not None else None,
            total_votes=int(args["total_votes"]) if args.get("total_votes") is not None else None,
            table_md=args.get("table_md"),
            verbatim_non_win_quotes=args.get("verbatim_non_win_quotes"),
            model_bins=args.get("model_bins"),
            native_renders=args.get("native_renders"),
            judge_backend=str(args.get("judge_backend", "antigravity/fresh-subagent-blind-panel")),
            renderer_mode=args.get("renderer_mode"),
            notes=str(args.get("notes", "")),
        )
    if name == "forge_trellis_status":
        from asset_forge.fable_craft.trellis_route_b import discover_trellis_runtime

        return discover_trellis_runtime()
    raise KeyError(f"Unknown tool: {name}")


def handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "osrs-asset-forge", "version": MCP_BUILD},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name = params.get("name", "")
        arguments = params.get("arguments") or {}
        try:
            data = dispatch_tool(name, arguments)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(data, indent=2)}],
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps({"error": str(exc)})}],
                    "isError": True,
                },
            }
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> int:
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
            continue
        resp = handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
