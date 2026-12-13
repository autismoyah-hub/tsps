"""Forge v5.0 OSRS Craft & Construction Grammar (General Rules for Endless Original Assets).

Contains ZERO fixed asset templates, ZERO raw cache meshes, and ZERO cache renders.
Encodes general OSRS craft mechanics (bevel widths readable at 1x zoom, polygon-tier geometric detail
ladders, creativity morphological divergence directives, RS2 HSL anti-crush ramps, and face-priority
layering rules) so authors can build endless original assets across any theme or era.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from . import crisp_mesh_ops as OPS
from . import osrs_codec

POLYGON_TIER_CRAFT_LADDERS: dict[str, dict[str, Any]] = {
    "classic_low": {
        "radial_sides": 5,
        "bevel_segments": 1,
        "bevel_width_u": 3.0,
        "secondary_trim_layers": 0,
        "open_frame_bars": 0,
        "scallop_teeth": 0,
        "hsl_ramp_steps": 3,
        "tri_budget_multiplier": 0.45,
        "craft_directive": (
            "Classic 2007-style bold primary planes only: 5-sided shafts, single crisp chamfer (3u), "
            "zero filigree moldings, 3-step RS2 HSL shading."
        ),
    },
    "balanced": {
        "radial_sides": 8,
        "bevel_segments": 2,
        "bevel_width_u": 2.2,
        "secondary_trim_layers": 2,
        "open_frame_bars": 4,
        "scallop_teeth": 3,
        "hsl_ramp_steps": 4,
        "tri_budget_multiplier": 0.78,
        "craft_directive": (
            "Modern OSRS endgame craft: 8-sided tapered profiles, 2-step bevels (2.2u), "
            "2 layered collars/trim moldings, open-frame negative-space bars/cutouts, 4-step RS2 HSL ramps."
        ),
    },
    "flagship_max": {
        "radial_sides": 12,
        "bevel_segments": 3,
        "bevel_width_u": 1.6,
        "secondary_trim_layers": 4,
        "open_frame_bars": 6,
        "scallop_teeth": 5,
        "hsl_ramp_steps": 5,
        "tri_budget_multiplier": 1.0,
        "craft_directive": (
            "Raids 4 / Endgame Hero Flagship craft: 12-sided sculptural contours, 3-step crisp micro-bevels (1.6u), "
            "4 distinct layered relief moldings (filigree ribs, socket collars, scalloped crests, recessed inlays), "
            "open negative-space cages/fins, and 5-step anti-crush RS2 HSL ramps with micro-AO crevices."
        ),
    },
}


def resolve_polygon_tier_craft(polygon_tier: str = "balanced") -> dict[str, Any]:
    """Return concrete geometric detail parameters for `polygon_tier` (fixes 1-2/5 empty-subdiv knob!)."""
    key = str(polygon_tier or "balanced").strip().lower()
    if key not in POLYGON_TIER_CRAFT_LADDERS:
        key = "balanced"
    return {"polygon_tier": key, **POLYGON_TIER_CRAFT_LADDERS[key]}


def resolve_creativity_morphology(creativity: int, domain_id: str) -> dict[str, Any]:
    """Return concept-level morphological divergence directives for `creativity` 1..10 (fixes 2-3/5 knob!)."""
    c = max(1, min(10, int(creativity)))
    if c <= 3:
        band = "conservative_classic"
        symmetry = "strict_bilateral_canonical"
        silhouette_rule = "Strictly canonical OSRS archetype proportions and classic grounded silhouette; zero experimental appendages."
        negative_space = "minimal"
    elif c <= 6:
        band = "elevated_guild_craft"
        symmetry = "bilateral_with_focal_crest"
        silhouette_rule = "Recognizable OSRS archetype elevated with one distinctive forged crest, recessed relief, or secondary material collar."
        negative_space = "moderate_cutouts"
    elif c <= 8:
        band = "endgame_raid_signature"
        symmetry = "controlled_asymmetry_allowed"
        silhouette_rule = "Unmistakable endgame raid silhouette hook: bold negative-space frame (barred cage, split crescent, cantilevered horns), 3-4 contrasting material families."
        negative_space = "strong_architectural_cutouts"
    else:
        band = "c9_c10_unprecedented_hook"
        symmetry = "sculptural_asymmetry_or_non_humanoid"
        silhouette_rule = (
            "Radical, never-before-seen OSRS morphology (C9-C10): break default humanoid/box silhouette completely "
            "with dramatic negative-space framing, cantilevered structural wings/fins/chains, and bespoke focal anatomy "
            "while staying 100% crisp, welded, and readable at 1x classic zoom."
        )
        negative_space = "dramatic_open_silhouette"
    return {
        "creativity": c,
        "domain_id": domain_id,
        "band": band,
        "symmetry": symmetry,
        "negative_space": negative_space,
        "morphology_directive": silhouette_rule,
    }


def summarize_craft_cohort_metrics(model_bins: list[str | Path]) -> dict[str, Any]:
    """Compute aggregate OSRS craft statistics (no raw mesh data!) across a local reference cohort."""
    rows: list[dict[str, float]] = []
    for raw_p in model_bins:
        p = Path(raw_p)
        if not p.is_file():
            continue
        m = osrs_codec.decode_model(p.read_bytes())
        V = np.asarray(m["vertices"], dtype=np.float64)
        F = np.asarray(m["faces"], dtype=np.int64)
        C = np.asarray(m["colors"], dtype=np.int64)
        RT = np.asarray(m.get("render_types") or [0] * len(F), dtype=np.int64)
        if len(V) == 0 or len(F) == 0:
            continue
        cen, unit, _ = OPS.face_geom(V, F)
        fa, fb, ea, eb = OPS.face_adjacency(F)
        all_e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], axis=0)
        all_elen = np.linalg.norm(V[all_e[:, 0]] - V[all_e[:, 1]], axis=1)
        bevel_3u = float((all_elen <= 3.5).mean()) if len(all_elen) else 0.0
        ang = np.degrees(np.arccos(np.clip((unit[fa] * unit[fb]).sum(axis=1), -1.0, 1.0))) if len(fa) else np.array([])
        concave = ((cen[fb] - cen[fa]) * unit[fa]).sum(axis=1) > 0.0 if len(fa) else np.array([], dtype=bool)
        conc_25 = float((concave & (ang >= 25.0)).mean()) if len(ang) else 0.0
        L_vals = C & 127
        S_vals = (C >> 7) & 7
        rows.append({
            "tris": float(len(F)),
            "verts": float(len(V)),
            "bevel_3u": bevel_3u,
            "conc_ge_25": conc_25,
            "flat_ratio": float((RT == 1).mean()),
            "L_p10": float(np.percentile(L_vals, 10)),
            "L_median": float(np.median(L_vals)),
            "L_p90": float(np.percentile(L_vals, 90)),
            "L_span": float(np.percentile(L_vals, 95) - np.percentile(L_vals, 5)),
            "S_median": float(np.median(S_vals)),
            "S_p90": float(np.percentile(S_vals, 90)),
        })
    if not rows:
        return {"ok": False, "count": 0}
    summary = {}
    for k in rows[0].keys():
        vals = [r[k] for r in rows]
        summary[k] = {
            "p10": round(float(np.percentile(vals, 10)), 4),
            "median": round(float(np.median(vals)), 4),
            "p90": round(float(np.percentile(vals, 90)), 4),
        }
    return {"ok": True, "count": len(rows), "summary": summary}
