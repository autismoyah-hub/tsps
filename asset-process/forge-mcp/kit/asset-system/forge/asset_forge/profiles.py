"""Adjustable Production Knob & Era Profile Matrix for OSRS Asset Forge v4.0.

Turns every Forge workflow from static defaults into a precision-tuned, deterministic
configuration matrix across:
  - rev_era         : 2007_classic | rev239_osrs | r561_hd | r601_hd | r614_hd
  - creativity      : 1..10 (strictly decoupled from theme_world!)
  - polygon_tier    : classic_low | balanced | flagship_max
  - scale_tiles     : 1x1 | 2x1 | 2x2 | 3x1 | 3x2 | 3x3 | 4x4 | 5x5 | 6x6 | room_chunk
  - palette_guard   : strict_anti_crush | high_contrast_dark | classic_earthy
  - animation_track : none | classic_vertex_labels | archive22_maya
  - concept_engine  : image_generator_subagent
  - target_engine   : tsps_rev239 | osrs_cache_raw
"""
from __future__ import annotations

from typing import Any

from .registry import inspect_domain

# Art direction and the native cache format are separate choices. Only these
# two static boss profiles use our rev-239 surface codec and arena capture.
NATIVE_BOSS_ERAS = ("2007_classic", "rev239_osrs")

REV_ERAS: dict[str, dict[str, Any]] = {
    "2007_classic": {
        "rev_era": "2007_classic",
        "label": "2007 Classic OSRS (rev 317-468)",
        "target_revision": "rev-239",
        "tri_scale": 0.40,
        "ambient": 0,
        "contrast_stored": 15,
        "default_animation_track": "classic_vertex_labels",
        "object_prompt_anchor": "Old School RuneScape (2007-era), shown exactly as in-game 3D models",
        "npc_prompt_anchor": "Old School RuneScape classic 2007-era NPC/boss, shown exactly as a real in-game 3D model rendered in the OSRS client (800-1800 crisp untextured triangles, sharp angular limbs, zero textures)",
        "object_tri_hint": "about 300-1000 triangles each",
        "npc_tri_hint": "about 900-2000 triangles",
        "shading_note": "flat untextured vertex-coloured polygons with classic crisp 2007 OSRS shading",
    },
    "rev239_osrs": {
        "rev_era": "rev239_osrs",
        "label": "Modern OSRS Rev-239 (Colosseum / DT2 / Varlamore / Sailing)",
        "target_revision": "rev-239",
        "tri_scale": 0.88,
        "ambient": 25,
        "contrast_stored": 20,  # client multiplies by 5 -> 100 (Sol Heredit stock)
        "default_animation_track": "archive22_maya",
        "object_prompt_anchor": "Old School RuneScape (2007-era), shown exactly as in-game 3D models",
        "npc_prompt_anchor": "Old School RuneScape endgame boss/NPC, shown exactly as a real in-game 3D character model rendered inside the OSRS client",
        "object_tri_hint": "about 600-1600 triangles",
        "npc_tri_hint": "about 2500-5500 triangles",
        "shading_note": "crisp visible untextured flat-shaded and Gouraud-shaded triangular facets with bold OSRS color-blocking",
    },
    "r561_hd": {
        "rev_era": "r561_hd",
        "label": "Higher-Rev r561 HD (2009 Transition Era)",
        "target_revision": "r561",
        "tri_scale": 0.92,
        "ambient": 20,
        "contrast_stored": 18,
        "default_animation_track": "classic_vertex_labels",
        "object_prompt_anchor": "2009 RuneScape HD (rev-561) in-game 3D model with crisp beveled untextured polygons",
        "npc_prompt_anchor": "2009 RuneScape HD (rev-561) endgame boss 3D character model with sharp beveled untextured Gouraud-shaded armor plates and tall heroic proportions",
        "object_tri_hint": "about 800-2000 triangles",
        "npc_tri_hint": "about 3500-7500 triangles",
        "shading_note": "crisp beveled untextured Gouraud-shaded polygons with clean 2009 HD silhouette relief",
    },
    "r601_hd": {
        "rev_era": "r601_hd",
        "label": "Higher-Rev r601 HD (2010 Articulated Era)",
        "target_revision": "r601",
        "tri_scale": 0.96,
        "ambient": 22,
        "contrast_stored": 18,
        "default_animation_track": "classic_vertex_labels",
        "object_prompt_anchor": "2010 RuneScape HD (rev-601) in-game 3D model with clean articulated faceted geometry",
        "npc_prompt_anchor": "2010 RuneScape HD (rev-601) endgame boss 3D character model with articulated faceted plates, strong value separation, and tall athletic proportions",
        "object_tri_hint": "about 1000-2400 triangles",
        "npc_tri_hint": "about 4000-8500 triangles",
        "shading_note": "articulated faceted untextured Gouraud-shaded polygons with crisp trim contrast",
    },
    "r614_hd": {
        "rev_era": "r614_hd",
        "label": "Higher-Rev r614 Late-HD (2010-2011 Flagship Era)",
        "target_revision": "r614",
        "tri_scale": 1.0,
        "ambient": 25,
        "contrast_stored": 20,
        "default_animation_track": "classic_vertex_labels",
        "object_prompt_anchor": "2011 RuneScape HD (rev-614) in-game 3D model with layered beveled vertex-coloured facets",
        "npc_prompt_anchor": "2011 RuneScape HD (rev-614) flagship boss 3D character model with bold layered faceted armor, strong oxidized/forged metal contrast, and tall towering proportions",
        "object_tri_hint": "about 1200-2800 triangles",
        "npc_tri_hint": "about 5000-9500 triangles",
        "shading_note": "layered beveled untextured vertex-coloured polygons with flagship Micro-AO depth",
    },
}

POLYGON_TIERS: dict[str, dict[str, Any]] = {
    "classic_low": {"factor": 0.50, "description": "Ultra-lightwire TSPS budget (~10-25 KB/part), classic OSRS silhouette simplicity."},
    "balanced": {"factor": 0.80, "description": "Recommended production balance (~25-45 KB/part SAFE) with crisp silhouette bevels."},
    "flagship_max": {"factor": 1.00, "description": "Maximum domain contract budget (capped strictly <= 60,000 B TSPS SAFE)."},
}

SCALE_PRESETS: dict[str, dict[str, Any]] = {
    "1x1": {"tiles": [1, 1], "target_height_u": 165, "description": "Human / standard prop / weapon scale (~128x128 u footprint)."},
    "2x1": {"tiles": [2, 1], "target_height_u": 195, "description": "Wide bench / altar / table rectangular footprint (~256x128 u)."},
    "2x2": {"tiles": [2, 2], "target_height_u": 270, "description": "Vardorvis / large altar / heavy statue scale (~256x256 u footprint)."},
    "3x1": {"tiles": [3, 1], "target_height_u": 340, "description": "Monumental gateway arch / wide shrine rectangular footprint (~384x128 u)."},
    "3x2": {"tiles": [3, 2], "target_height_u": 310, "description": "Grand dais / organ / war-table rectangular footprint (~384x256 u)."},
    "3x3": {"tiles": [3, 3], "target_height_u": 360, "description": "Large raid mini-boss / monumental brazier scale (~384x384 u footprint)."},
    "4x4": {"tiles": [4, 4], "target_height_u": 430, "description": "Tekton / major raid boss scale (~512x512 u footprint)."},
    "6x6": {"tiles": [6, 6], "target_height_u": 600, "description": "Wide six-tile boss footprint."},
    "5x5": {"tiles": [5, 5], "target_height_u": 540, "description": "Sol Heredit / Yama flagship colossus boss scale (~640x640 u footprint)."},
    "room_chunk": {"tiles": [8, 8], "target_height_u": 640, "description": "Monumental lair / arena architectural chunk (<= 8x8 tiles, <= 60 KB/chunk)."},
}

PALETTE_GUARDS: dict[str, dict[str, Any]] = {
    "strict_anti_crush": {
        "min_delta_L": 15.0,
        "min_band_floor_L": 16.0,
        "max_below_L14": 0.50,
        "max_front_below_L14": 0.35,
        "legacy_software_rear_limit": 0.14,
        "max_below_L18": 0.45,
        "description": "Dark-material diagnostic (allows authentic dark OSRS metal/stone L=14..26 without bleaching while blocking pitch-black crush >50% rear / >35% front).",
    },
    "high_contrast_dark": {
        "min_delta_L": 14.0,
        "min_band_floor_L": 14.0,
        "max_below_L14": 0.50,
        "max_front_below_L14": 0.35,
        "legacy_software_rear_limit": 0.22,
        "max_below_L18": 0.45,
        "description": "Dark obsidian/basalt/iron themes anchored at L=14..26 with high-contrast metal/bone trim.",
    },
    "classic_earthy": {
        "min_delta_L": 12.0,
        "min_band_floor_L": 18.0,
        "max_below_L14": 0.45,
        "max_front_below_L14": 0.30,
        "legacy_software_rear_limit": 0.18,
        "max_below_L18": 0.40,
        "description": "Authentic muted earthy 2007 stone/wood/iron with 1 saturated flat accent.",
    },
}


def describe_creativity_band(creativity: int) -> dict[str, Any]:
    c = int(creativity)
    if not (1 <= c <= 10):
        raise ValueError(f"creativity must be in 1..10, got {creativity}")
    if c <= 3:
        return {
            "level": c,
            "tier": "stock_variant",
            "require_explicit_theme": False,
            "require_2x2_exploration": False,
            "max_donor_similarity": 0.85,
            "max_batch_similarity": 0.72,
            "min_silhouette_change": 0.03,
            "prompt_directive": "Stay closely faithful to authentic stock OSRS silhouettes with subtle trim and palette variation.",
        }
    if c <= 6:
        return {
            "level": c,
            "tier": "regional_redesign",
            "require_explicit_theme": True,
            "require_2x2_exploration": False,
            "max_donor_similarity": 0.68,
            "max_batch_similarity": 0.62,
            "min_silhouette_change": 0.08,
            "prompt_directive": "Build a distinct regional OSRS redesign with new silhouette landmarks and a clear themed palette.",
        }
    if c <= 8:
        return {
            "level": c,
            "tier": "heroic_original",
            "require_explicit_theme": True,
            "require_2x2_exploration": True,
            "max_donor_similarity": 0.60,
            "max_batch_similarity": 0.58,
            "min_silhouette_change": 0.12,
            "prompt_directive": "Invent a memorable original OSRS endgame design with unmistakable silhouette landmarks and bold multi-band material contrast.",
        }
    return {
        "level": c,
        "tier": "flagship_beyond_jagex",
        "require_explicit_theme": True,
        "require_2x2_exploration": True,
        "max_donor_similarity": 0.55,
        "max_batch_similarity": 0.55,
        "min_silhouette_change": 0.15,
        "prompt_directive": "Push maximum original silhouette craft while remaining 100% authentic to OSRS engine polygon shading — zero donor silhouette reuse, zero floating halo + tex-59 monoculture.",
    }


def list_profiles() -> dict[str, Any]:
    return {
        "rev_eras": {k: {"label": v["label"], "ambient": v["ambient"], "contrast_stored": v["contrast_stored"], "tri_scale": v["tri_scale"]} for k, v in REV_ERAS.items()},
        "polygon_tiers": POLYGON_TIERS,
        "scale_presets": SCALE_PRESETS,
        "palette_guards": PALETTE_GUARDS,
        "creativity_scale": "1..10 (1-3 stock_variant, 4-6 regional_redesign, 7-8 heroic_original, 9-10 flagship_beyond_jagex)",
        "concept_engines": ["image_generator_subagent"],
        "target_engines": ["tsps_rev239", "osrs_cache_raw"],
    }


def resolve_profile(
    domain_id: str,
    *,
    rev_era: str = "rev239_osrs",
    creativity: int = 8,
    polygon_tier: str = "balanced",
    scale_tiles: str | None = None,
    palette_guard: str = "strict_anti_crush",
    animation_track: str | None = None,
    concept_engine: str = "image_generator_subagent",
    target_engine: str = "tsps_rev239",
) -> dict[str, Any]:
    """Compute a concrete, contract-safe merged production profile for any domain + knob selection."""
    contract = inspect_domain(domain_id)
    if rev_era not in REV_ERAS:
        raise ValueError(f"Unknown rev_era '{rev_era}'. Valid: {sorted(REV_ERAS)}")
    if polygon_tier not in POLYGON_TIERS:
        raise ValueError(f"Unknown polygon_tier '{polygon_tier}'. Valid: {sorted(POLYGON_TIERS)}")
    if palette_guard not in PALETTE_GUARDS:
        raise ValueError(f"Unknown palette_guard '{palette_guard}'. Valid: {sorted(PALETTE_GUARDS)}")

    era = REV_ERAS[rev_era]
    cb = describe_creativity_band(creativity)
    pt = POLYGON_TIERS[polygon_tier]
    pg = PALETTE_GUARDS[palette_guard]

    default_scale = "1x1"
    if domain_id in ("boss_hd_static", "boss_animation_a22", "highrev_port"):
        default_scale = "4x4"
    elif domain_id == "room_lair_hd":
        default_scale = "room_chunk"
    elif domain_id == "vfx_spotanim":
        default_scale = "2x2"
    sc_key = scale_tiles or default_scale
    if sc_key not in SCALE_PRESETS:
        raise ValueError(f"Unknown scale_tiles '{sc_key}'. Valid: {sorted(SCALE_PRESETS)}")
    sc = SCALE_PRESETS[sc_key]

    budgets = contract.get("hard_budgets", {})
    hard_max_tris = int(budgets.get("max_tris_per_part", 4500))
    # Never exceed contract max_tris_per_part, scale smoothly with era & polygon_tier
    target_tris = max(250, min(hard_max_tris, int(round(hard_max_tris * era["tri_scale"] * pt["factor"]))))
    tsps_safe_cap = int(budgets.get("max_tsps_packet_bytes", 60000))

    anim = animation_track
    if not anim:
        anim = era["default_animation_track"] if domain_id in ("boss_animation_a22", "highrev_port") else "none"

    return {
        "domain_id": domain_id,
        "domain_display_name": contract["display_name"],
        "rev_era": rev_era,
        "era_spec": era,
        "creativity": cb,
        "polygon_tier": {"name": polygon_tier, **pt},
        "scale": {"name": sc_key, **sc},
        "palette_guard": {"name": palette_guard, **pg},
        "animation_track": anim,
        "concept_engine": concept_engine,
        "target_engine": target_engine,
        "computed_budgets": {
            "target_tris_per_part": target_tris,
            "hard_max_tris_per_part": hard_max_tris,
            "tsps_safe_packet_bytes": tsps_safe_cap,
            "tsps_hard_packet_bytes": 65535,
            "tsps_login_burst_bytes": 4194304,
            "ambient": era["ambient"],
            "contrast_stored": era["contrast_stored"],
            "min_delta_L": pg["min_delta_L"],
            "min_band_floor_L": pg["min_band_floor_L"],
            "max_below_L14": pg["max_below_L14"],
            "max_front_below_L14": pg["max_front_below_L14"],
            "legacy_software_rear_limit": pg["legacy_software_rear_limit"],
            "max_batch_similarity": cb["max_batch_similarity"],
        },
    }
