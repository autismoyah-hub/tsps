"""Standalone Portable OSRS Mesh, Palette, Dark-Crush & Diversity Auditor.

Works on ANY computer with ZERO external caches or binaries:
- Geometry: sliver share, degenerate faces, flat-face ratio, sole grounding residual,
  connected shells, largest welded piece (`one_skin`), small disconnected lumps (`small_lumps`).
- Palette: hue families, face lightness L* floor, adjacent band Delta-L*, dark-crush share.
- Rendered OSRS rear-3/4 CIELAB L* < 14 & L* < 18 check via built-in `osrs_renderer`.
- TSPS wire packet budget & lossless rev-239 round-trip via built-in `osrs_codec`.
- Batch visual/silhouette diversity cosine similarity (anti-clone check).
"""
from __future__ import annotations

import collections
import math
import re
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from .fable_craft.boss_kit import audit_osrs_palette_groundedness
from .osrs_codec import decode_model, hsl_split, measure_tsps_budget, rgb_to_cielab_L, rs2_hsl_to_rgb, verify_roundtrip
from .osrs_renderer import BG_DEFAULT, render_model_array

_ARMOUR_SLOT_TOKENS = frozenset({
    "helm", "helmet", "head", "hood", "coif", "mask", "crown",
    "body", "platebody", "chest", "torso", "top", "hauberk", "cuirass", "robe", "robetop",
    "legs", "platelegs", "tassets", "skirt", "plateskirt", "bottom", "robebottom", "chaps", "greaves",
    "hands", "gloves", "gauntlets", "vambraces", "feet", "boots", "cape", "cloak",
})
_BLOCKOUT_OR_SET_DISTINCTION_RE = re.compile(
    r"(?:^|[_\-\s])(?:b\d{1,2}|bo\d{1,2}|blockout[_\-]?\d+|cand(?:idate)?[_\-]?\d+|opt(?:ion)?[_\-]?\d+|var(?:iant)?[_\-]?\d+|set[_\-]?[a-z0-9]+)(?:$|[_\-\s])",
    re.IGNORECASE,
)
_PEER_PREFIX_TOKENS = ("peer", "real", "ref", "stock", "jagex", "rev239", "benchmark", "baseline", "donor")
_KNOWN_REAL_PEER_SUBSTRINGS = (
    "lunar_chest", "lunarchest", "toa_chest", "cox_chest", "tob_chest",
    "brimstone_chest", "crystal_chest", "muddy_chest", "larran", "grubby_chest", "barrows_chest",
    "sol_heredit", "yama", "tekton", "araxxor", "vardorvis", "verzik",
    "torva", "justiciar", "masori", "ancestral", "oathplate", "inquisitor", "bandos", "virtus",
    "scythe_of_vitur", "tumeken", "twisted_bow", "tbow",
    "nightmare", "sanguinesti", "zulrah", "hydra", "leviathan", "kephri",
)
_KNOWN_REAL_PEER_TOKENS = frozenset({
    "yama", "araxxor", "sol", "torva", "justiciar", "oathplate", "scythe", "shadow",
    "tumeken", "nightmare", "sanguinesti", "zulrah", "hydra", "leviathan",
    "verzik", "vardorvis", "kephri", "cox", "toa", "tob", "tekton", "masori",
    "ancestral", "inquisitor", "bandos", "virtus", "tbow",
})


def is_same_armour_set_batch(names: Sequence[str]) -> bool:
    """Return True when `names` are matching equipment slots of ONE cohesive armour set (e.g. helm/body/legs).

    Returns False for distinct blockouts (`b01`, `b02`, `blockout_1`) or distinct armour sets so real
    blockout/batch diversity checks remain strictly enforced.
    """
    if len(names) < 2:
        return False
    slot_hits = 0
    for raw in names:
        low = str(raw).strip().lower()
        if _BLOCKOUT_OR_SET_DISTINCTION_RE.search(low):
            return False
        toks = set(re.findall(r"[a-z0-9]+", low))
        if toks & _ARMOUR_SLOT_TOKENS:
            slot_hits += 1
    return slot_hits == len(names)


def is_comparison_peer_name(name: str) -> bool:
    """Return True when a named model in a batch is a real rev-239 comparison peer / benchmark."""
    low = str(name).strip().lower()
    toks = re.findall(r"[a-z0-9]+", low)
    if toks and toks[0] in _PEER_PREFIX_TOKENS:
        return True
    if any(f"_{p}_" in f"_{low}_" for p in ("peer", "real", "stock", "jagex", "rev239", "benchmark")):
        return True
    if any(t in _KNOWN_REAL_PEER_TOKENS for t in toks):
        return True
    return any(sub in low for sub in _KNOWN_REAL_PEER_SUBSTRINGS)


def compute_material_separation_L(
    model_bin: str | Path,
    *,
    min_delta_L: float = 12.0,
    band_min_share: float = 0.08,
    L_floor: float = 18.0,
    max_crush_share: float = 0.45,
) -> dict[str, Any]:
    """Compute area-weighted CIE L* primary material band separation (`delta_L`) matching `visual_diversity_gate.py`."""
    p = Path(model_bin)
    if not p.is_file():
        return {"ok": False, "error": f"Missing {p}", "delta_L": 0.0}
    m = decode_model(p.read_bytes())
    V = np.asarray(m["vertices"], dtype=np.float64).reshape(-1, 3)
    F = np.asarray(m["faces"], dtype=np.int64).reshape(-1, 3)
    C = np.asarray(m["colors"], dtype=np.int64)
    if len(F) == 0:
        return {"ok": False, "error": "Empty model", "delta_L": 0.0}
    tri = V[F]
    area = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    tex = np.asarray(m.get("face_textures") if m.get("face_textures") is not None else [-1] * len(F), dtype=np.int64)
    alpha = np.asarray(m.get("alphas") if m.get("alphas") is not None else [0] * len(F), dtype=np.int64)
    w = area * (1.0 - np.clip(alpha, 0, 255) / 255.0)
    painted = (tex < 0) & (w > 1e-9)
    if not painted.any():
        painted = w > 1e-9
    if not painted.any():
        return {"ok": False, "error": "No painted area", "delta_L": 0.0}

    cols = C[painted]
    wts = w[painted]
    wts = wts / float(wts.sum())
    Ls = np.array([rgb_to_cielab_L(*rs2_hsl_to_rgb(int(c))) for c in cols], dtype=np.float64)

    band_w: dict[int, float] = collections.defaultdict(float)
    band_l: dict[int, list[tuple[float, float]]] = collections.defaultdict(list)
    for c, wt, lv in zip(cols, wts, Ls):
        key = int(c) >> 7
        band_w[key] += float(wt)
        band_l[key].append((float(lv), float(wt)))

    def _wmed(pairs: list[tuple[float, float]]) -> float:
        sp = sorted(pairs)
        cum = np.cumsum([x for _, x in sp])
        return float(sp[int(np.searchsorted(cum, cum[-1] / 2.0))][0])

    primary = [b for b, share in sorted(band_w.items(), key=lambda kv: -kv[1]) if share >= band_min_share][:3]
    centers = sorted(_wmed(band_l[b]) for b in primary)
    order = np.argsort(Ls)
    cum = np.cumsum(wts[order])
    p10 = float(Ls[order[min(int(np.searchsorted(cum, 0.10)), len(Ls) - 1)]])
    p90 = float(Ls[order[min(int(np.searchsorted(cum, 0.90)), len(Ls) - 1)]])
    if len(centers) >= 2:
        delta_L = float(min(b - a for a, b in zip(centers, centers[1:])))
        basis = "primary_material_bands"
    else:
        delta_L = float(p90 - p10)
        basis = "p10_p90_spread"
    crush = float(wts[Ls < L_floor].sum())
    floor_L = float(min(centers)) if centers else p10
    pass_sep = delta_L >= float(min_delta_L)
    pass_floor = (floor_L >= float(L_floor)) and (crush <= float(max_crush_share))
    return {
        "ok": bool(pass_sep),
        "file": str(p),
        "delta_L": round(delta_L, 2),
        "basis": basis,
        "min_delta_L_limit": float(min_delta_L),
        "pass_material_separation": bool(pass_sep),
        "band_floor_L": round(floor_L, 2),
        "crush_share": round(crush, 4),
        "pass_floor": bool(pass_floor),
        "primary_bands": [
            {"hue": int(b >> 3), "sat": int(b & 7), "share": round(float(band_w[b]), 4), "L": round(_wmed(band_l[b]), 2)}
            for b in primary
        ],
    }


def _analyze_shells(V: np.ndarray, F: np.ndarray) -> dict[str, Any]:
    nf = len(F)
    if nf == 0:
        return {"shells": 0, "largest_piece_share": 0.0, "small_lumps": 0}
    parent = list(range(nf))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    vert_to_face: dict[int, int] = {}
    for fi in range(nf):
        for vi in (int(F[fi, 0]), int(F[fi, 1]), int(F[fi, 2])):
            prev = vert_to_face.get(vi)
            if prev is None:
                vert_to_face[vi] = fi
            else:
                union(prev, fi)

    comp_faces: dict[int, list[int]] = collections.defaultdict(list)
    for fi in range(nf):
        comp_faces[find(fi)].append(fi)

    h_total = max(float(V[:, 1].max() - V[:, 1].min()), 1.0)
    sizes = [len(fl) for fl in comp_faces.values()]
    largest = max(sizes) / nf
    small_lumps = 0
    for fl in comp_faces.values():
        if len(fl) == max(sizes):
            continue
        vs = np.unique(F[fl])
        pts = V[vs]
        span = float(np.linalg.norm(pts.max(axis=0) - pts.min(axis=0)))
        if span <= 0.09 * h_total and len(fl) <= max(40, int(0.03 * nf)):
            small_lumps += 1

    return {
        "shells": len(comp_faces),
        "largest_piece_share": round(float(largest), 4),
        "small_lumps": small_lumps,
    }


def _rendered_cielab_stats(img: np.ndarray, bg_rgb: tuple[int, int, int] = BG_DEFAULT) -> dict[str, Any]:
    arr = img.astype(np.float64)
    bg = np.array(bg_rgb, dtype=np.float64)
    dist = np.linalg.norm(arr - bg[None, None, :], axis=2)
    fg = arr[dist > 8.0]
    if len(fg) == 0:
        return {"fg_pixels": 0, "share_below_L14": 1.0, "share_below_L18": 1.0, "median_L": 0.0, "p10_L": 0.0}
    rgb = fg / 255.0
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    Y = 0.2126729 * lin[:, 0] + 0.7151522 * lin[:, 1] + 0.0721750 * lin[:, 2]
    fY = np.where(Y > 0.008856, np.cbrt(Y), 7.787 * Y + 16.0 / 116.0)
    L = 116.0 * fY - 16.0
    return {
        "fg_pixels": int(len(fg)),
        "share_below_L14": round(float(np.mean(L < 14.0)), 5),
        "share_below_L18": round(float(np.mean(L < 18.0)), 5),
        "p10_L": round(float(np.percentile(L, 10)), 2),
        "median_L": round(float(np.median(L)), 2),
    }


def audit_mesh_portable(
    model_bin: str | Path,
    *,
    domain_id: str | None = None,
    render_check: bool = True,
    ambient: int = 25,
    contrast_stored: int = 20,
    max_sliver_share: float = 0.20,
    max_flat_ratio: float = 0.05,
    flat_face_range: tuple[float, float] | list[float] | None = None,
    max_below_L14: float = 0.50,
    max_front_below_L14: float = 0.35,
    legacy_software_rear_limit: float | None = None,
    max_small_lumps: int = 2,
    room: bool = False,
) -> dict[str, Any]:
    """Run full standalone OSRS mesh, palette, OSRS-render value-floor, and TSPS wire audit."""
    domain_flat_range: tuple[float, float] | None = None
    explicit_flat_range: tuple[float, float] | None = (
        (float(flat_face_range[0]), float(flat_face_range[1]))
        if flat_face_range is not None and len(flat_face_range) == 2
        else None
    )
    if domain_id:
        try:
            from .registry import inspect_domain as _inspect_domain

            hb = _inspect_domain(domain_id).get("hard_budgets") or {}
            fr = hb.get("flat_face_range")
            if isinstance(fr, (list, tuple)) and len(fr) == 2:
                domain_flat_range = (float(fr[0]), float(fr[1]))
            if max_flat_ratio == 0.05 and isinstance(hb.get("max_flat_face_ratio"), (int, float)):
                max_flat_ratio = float(hb["max_flat_face_ratio"])
        except Exception:
            pass
    if domain_id == "object_furniture":
        if domain_flat_range is None:
            domain_flat_range = (0.36, 0.54)
        if max_flat_ratio == 0.05:
            max_flat_ratio = domain_flat_range[1]
    if domain_id == "room_lair_hd":
        room = True
        if max_flat_ratio == 0.05:
            max_flat_ratio = 0.35  # Architectural luminous inlays/crystals use flat-shaded type=1
        if max_sliver_share == 0.20:
            max_sliver_share = 0.55  # Architectural trim curbs and slab bevels have long aspect ratios
    if domain_id == "vfx_spotanim":
        if max_flat_ratio == 0.05:
            max_flat_ratio = 1.0  # Volumetric emissive VFX intentionally uses flat-shaded type=1 faces
        if max_sliver_share == 0.20:
            max_sliver_share = 0.25  # Swirling energy ribbons
    if domain_id in ("object_furniture", "weapon_hd", "room_lair_hd", "vfx_spotanim", "armour_tweak") and max_small_lumps == 2:
        max_small_lumps = 16  # Multi-part CAD collars/prongs/braziers/VFX ribbons are intentional sub-parts
    p = Path(model_bin)
    if not p.is_file():
        return {"gate": "portable_mesh_audit", "ok": False, "error": f"Missing {p}"}

    raw = p.read_bytes()
    try:
        m = decode_model(raw)
    except Exception as exc:
        return {"gate": "portable_mesh_audit", "ok": False, "error": f"Corrupt OSRS model binary ({exc})", "file": str(p)}
    V = np.asarray(m["vertices"], dtype=np.float64)
    F = np.asarray(m["faces"], dtype=np.int32)
    if len(V) == 0 or len(F) == 0 or F.ndim != 2 or F.shape[1] != 3:
        return {"gate": "portable_mesh_audit", "ok": False, "error": "Empty or invalid OSRS model (0 vertices/faces)", "file": str(p)}
    C = np.asarray(m["colors"], dtype=np.int64)
    T = np.asarray(m.get("render_types") or [0] * len(F), dtype=np.int64)
    A = np.asarray(m.get("alphas") or [0] * len(F), dtype=np.int64)

    nf = len(F)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    e0 = b - a
    e1 = c - b
    e2 = a - c
    l0 = np.linalg.norm(e0, axis=1)
    l1 = np.linalg.norm(e1, axis=1)
    l2 = np.linalg.norm(e2, axis=1)
    areas = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    degenerate = int(np.sum(areas < 1e-2))

    # Slivers: aspect ratio (longest^2 / (2*area)) > 14 or min angle < 10 deg
    max_e = np.maximum(np.maximum(l0, l1), l2)
    min_e = np.minimum(np.minimum(l0, l1), l2)
    slivers = (areas < 1e-2) | ((max_e * max_e) / np.maximum(2.0 * areas, 1e-9) > 14.0) | (min_e < 0.08 * max_e)
    sliver_share = float(np.mean(slivers)) if nf else 0.0
    flat_ratio = float(np.mean(T == 1)) if nf else 0.0
    alpha_share = float(np.mean(A > 0)) if nf else 0.0

    shell_info = _analyze_shells(V, F)

    # Edge manifold / open-edge topology audit (catches broken ground drops & torn shells!)
    edge_counts: dict[tuple[int, int], int] = collections.Counter()
    for a_i, b_i, c_i in F:
        ai, bi, ci = int(a_i), int(b_i), int(c_i)
        edge_counts[(ai, bi) if ai < bi else (bi, ai)] += 1
        edge_counts[(bi, ci) if bi < ci else (ci, bi)] += 1
        edge_counts[(ci, ai) if ci < ai else (ai, ci)] += 1
    open_edges = sum(1 for cnt in edge_counts.values() if cnt == 1)
    nonmanifold_edges = sum(1 for cnt in edge_counts.values() if cnt > 2)

    # Bounding box & sole residual (OSRS Y-down, ground is y=0)
    vmin, vmax = V.min(axis=0), V.max(axis=0)
    height_u = float(vmax[1] - vmin[1])
    sole_y = float(vmax[1])

    # Palette & lightness stats directly from 16-bit RS2 colors
    hue_bins = set()
    face_L = []
    for col in C:
        h, s, l = hsl_split(int(col))
        if s >= 1 and 8 < l < 120:
            hue_bins.add(h // 4)
        r, g, b_ = rs2_hsl_to_rgb(int(col))
        face_L.append(rgb_to_cielab_L(r, g, b_))
    face_L_arr = np.asarray(face_L, dtype=np.float64) if face_L else np.array([0.0])

    # Built-in exact OSRS Gouraud front & rear renders -> CIELAB anti-crush audit
    if render_check:
        front_img = render_model_array(m, yaw_deg=35.0, pitch_deg=18.0, width=256, height=256, ambient=ambient, contrast_stored=contrast_stored)
        rear_img = render_model_array(m, yaw_deg=215.0, pitch_deg=18.0, width=256, height=256, ambient=ambient, contrast_stored=contrast_stored)
        front_lab = _rendered_cielab_stats(front_img)
        rear_lab = _rendered_cielab_stats(rear_img)
    else:
        front_lab = {"fg_pixels": 0, "share_below_L14": 0.0, "share_below_L18": 0.0, "p10_L": 0.0, "median_L": 0.0}
        rear_lab = {"fg_pixels": 0, "share_below_L14": 0.0, "share_below_L18": 0.0, "p10_L": 0.0, "median_L": 0.0}

    rt = verify_roundtrip([p])
    tsps = measure_tsps_budget([p], room=room)

    strict_manifold_domain = domain_id in ("weapon_hd", "object_furniture")
    if explicit_flat_range is not None:
        flat_ok = explicit_flat_range[0] <= flat_ratio <= explicit_flat_range[1]
    elif domain_flat_range is not None and domain_id == "object_furniture":
        # Architectural furniture allows 36-54% flat shading AND organic furniture allows 0% smooth
        flat_ok = (domain_flat_range[0] <= flat_ratio <= domain_flat_range[1]) or (flat_ratio <= max_flat_ratio)
    else:
        flat_ok = flat_ratio <= max_flat_ratio
    checks = {
        "roundtrip_ok": bool(rt["ok"]),
        "tsps_safe": bool(tsps["ok"]),
        "zero_degenerate": degenerate == 0,
        "sliver_ok": sliver_share <= max_sliver_share,
        "flat_ratio_ok": flat_ok,
        "small_lumps_ok": shell_info["small_lumps"] <= max_small_lumps,
        "front34_anti_crush_ok": front_lab["share_below_L14"] <= max_front_below_L14,
        "rear34_anti_crush_ok": rear_lab["share_below_L14"] <= max_below_L14,
    }
    # Keep historical packaging failures visible, separately from the selected
    # palette profile. Compare the actual shares before display rounding.
    advisory_checks = {}
    if render_check and legacy_software_rear_limit is not None:
        # For static bosses the legacy threshold otherwise silently overrides
        # every selected palette. Keep the actual front and rear gates above.
        target = advisory_checks if domain_id == "boss_hd_static" else checks
        target["legacy_software_rear_ok"] = rear_lab["share_below_L14"] <= legacy_software_rear_limit
    if strict_manifold_domain:
        checks["zero_open_edges"] = open_edges == 0
    # Boss fins and teeth may use open sheets. An edge shared by three
    # or more faces instead indicates a bad seam after integer welding.
    if strict_manifold_domain or domain_id == "boss_hd_static":
        checks["zero_nonmanifold_edges"] = nonmanifold_edges == 0

    tsps_entry = tsps["models"][0] if tsps.get("models") else tsps
    eff_flat_band = explicit_flat_range or domain_flat_range
    return {
        "gate": "portable_mesh_audit",
        "ok": all(checks.values()),
        "domain_id": domain_id,
        "file": str(p),
        "checks": checks,
        "advisory_checks": advisory_checks,
        "flat_face_range": list(eff_flat_band) if eff_flat_band is not None else None,
        "max_flat_ratio_applied": max_flat_ratio,
        "render_checked": render_check,
        "max_front_below_L14_applied": max_front_below_L14 if render_check else None,
        "max_rear_below_L14_applied": max_below_L14 if render_check else None,
        "legacy_software_rear_limit": legacy_software_rear_limit if render_check else None,
        "metrics": {
            "vertices": int(len(V)),
            "triangles": int(nf),
            "open_edges": int(open_edges),
            "nonmanifold_edges": int(nonmanifold_edges),
            "flat_face_ratio": round(flat_ratio, 4),
            "tsps_bytes": int(tsps_entry.get("packetBytes", tsps_entry.get("packet_bytes", 0))) if isinstance(tsps_entry, dict) else 0,
            "tsps_band": tsps_entry.get("verdict", tsps_entry.get("band")) if isinstance(tsps_entry, dict) else None,
            "small_lumps": int(shell_info.get("small_lumps", 0)),
            "sliver_share": round(sliver_share, 4),
            "front_dark_lt14_pct": round(100.0 * float(front_lab.get("share_below_L14", 0.0)), 2),
            "rear_dark_lt14_pct": round(100.0 * float(rear_lab.get("share_below_L14", 0.0)), 2),
        },
        "geometry": {
            "verts": int(len(V)),
            "faces": int(nf),
            "open_edges": int(open_edges),
            "nonmanifold_edges": int(nonmanifold_edges),
            "degenerate_faces": degenerate,
            "sliver_share": round(sliver_share, 4),
            "flat_face_ratio": round(flat_ratio, 4),
            "alpha_face_share": round(alpha_share, 4),
            "height_u": round(height_u, 1),
            "sole_y_u": round(sole_y, 1),
            "bbox_min": [round(float(x), 1) for x in vmin],
            "bbox_max": [round(float(x), 1) for x in vmax],
            **shell_info,
        },
        "palette": {
            "hue_clusters": len(hue_bins),
            "unlit_median_L": round(float(np.median(face_L_arr)), 2),
            "unlit_p10_L": round(float(np.percentile(face_L_arr, 10)), 2),
            "unlit_p90_L": round(float(np.percentile(face_L_arr, 90)), 2),
            "unlit_L_span_p10_p90": round(float(np.percentile(face_L_arr, 90) - np.percentile(face_L_arr, 10)), 2),
            "groundedness": audit_osrs_palette_groundedness(C),
        },
        "rendered_osrs_front34": front_lab,
        "rendered_osrs_rear34": rear_lab,
        "tsps": tsps_entry,
    }


def check_batch_diversity_portable(
    named_models: dict[str, str | Path],
    *,
    max_similarity: float = 0.55,
    domain_id: str | None = None,
    same_set_pieces: bool | None = None,
    candidate_names: Sequence[str] | None = None,
    peer_names: Sequence[str] | None = None,
    min_material_separation_L: float = 12.0,
) -> dict[str, Any]:
    """Portable anti-clone visual/silhouette/palette similarity & candidate-only material separation audit.

    v6.2-frozen fixes (MSI Blind v2-A):
      - `armour_tweak` matching set pieces (e.g., `helm`, `body`, `legs`) share a colour family intentionally
        and are NOT failed for intra-set palette similarity; distinct blockouts (`b01` vs `b02`) ARE still gated.
      - `object_furniture` (and any batch containing real rev-239 comparison peers) grades `material_separation >= 12 L*`
        strictly on the candidate asset(s), NEVER failing a candidate because a real peer (e.g. Lunar Chest `0.72 L*`)
        has low `delta_L`!
    """
    sigs: dict[str, np.ndarray] = {}
    mat_sep: dict[str, dict[str, Any]] = {}
    for name, raw_p in named_models.items():
        p = Path(raw_p)
        if not p.is_file():
            return {"gate": "portable_diversity_audit", "ok": False, "error": f"Missing {p}"}
        m = decode_model(p.read_bytes())
        V = np.asarray(m["vertices"], dtype=np.float64)
        C = np.asarray(m["colors"], dtype=np.int64)
        # 16-bin hue histogram + 8-bin lightness histogram + 3-dim normalized aspect signature
        h_hist = np.zeros(16, dtype=np.float64)
        l_hist = np.zeros(8, dtype=np.float64)
        for col in C:
            h, s, l = hsl_split(int(col))
            if s > 0:
                h_hist[h // 4] += 1.0
            l_hist[min(7, l // 16)] += 1.0
        h_hist /= max(h_hist.sum(), 1.0)
        l_hist /= max(l_hist.sum(), 1.0)
        span = np.maximum(V.max(axis=0) - V.min(axis=0), 1.0)
        aspect = span / np.linalg.norm(span)
        vec = np.concatenate([h_hist * 1.4, l_hist * 0.8, aspect * 0.8])
        sigs[name] = vec / max(np.linalg.norm(vec), 1e-9)
        mat_sep[name] = compute_material_separation_L(p, min_delta_L=min_material_separation_L)

    names = list(sigs.keys())
    peer_set: set[str] = set(peer_names or [])
    if candidate_names is not None:
        cand_set = {n for n in candidate_names if n in sigs}
        peer_set |= {n for n in names if n not in cand_set}
    else:
        for n in names:
            if is_comparison_peer_name(n):
                peer_set.add(n)
        cand_set = {n for n in names if n not in peer_set}
        if not cand_set:
            # If every name looked like a peer, treat all as candidates unless explicitly separated
            cand_set = set(names)
            peer_set = set()

    pairs: dict[str, float] = {}
    cand_pairs: dict[str, float] = {}
    max_sim = 0.0
    max_cand_sim = 0.0
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            ni, nj = names[i], names[j]
            sim = float(np.dot(sigs[ni], sigs[nj]))
            key = f"{ni}_vs_{nj}"
            pairs[key] = round(sim, 4)
            if sim > max_sim:
                max_sim = sim
            if ni in cand_set and nj in cand_set:
                cand_pairs[key] = round(sim, 4)
                if sim > max_cand_sim:
                    max_cand_sim = sim

    cohesive_armour_set = bool(
        same_set_pieces is True
        or (same_set_pieces is None and domain_id == "armour_tweak" and is_same_armour_set_batch(sorted(cand_set)))
    )

    # Pairwise diversity check (v7.1-frozen):
    # - Cohesive armour_tweak set pieces (e.g. helm+body+legs) are exempt.
    # - When len(cand_set) >= 2: ALWAYS grade strictly candidate-vs-candidate (`cand_pairs`), NEVER peer-vs-peer!
    # - When len(cand_set) == 1 and len(peer_set) >= 1 (ANY domain): real rev-239 peers are comparison benchmarks,
    #   NOT batch clones — NEVER fail `sim_ok` on `peer_vs_peer` or candidate-vs-real-peer similarity!
    if cohesive_armour_set:
        sim_ok = True
    elif len(cand_set) >= 2:
        sim_ok = max_cand_sim <= max_similarity
    elif len(cand_set) == 1 and len(peer_set) >= 1:
        sim_ok = True
    else:
        sim_ok = max_sim <= max_similarity

    # Candidate-only material separation check (>= 12 L*) for object_furniture (never penalized by real peer L*!)
    cand_sep = {n: mat_sep[n] for n in sorted(cand_set)}
    peer_sep = {n: mat_sep[n] for n in sorted(peer_set)}
    if domain_id == "object_furniture":
        mat_sep_ok = all(bool(v.get("pass_material_separation", False)) for v in cand_sep.values())
    else:
        mat_sep_ok = True

    ok = bool(sim_ok and mat_sep_ok)
    if cohesive_armour_set and ok:
        verdict = "PASS_COHESIVE_ARMOUR_SET"
    else:
        verdict = "PASS" if ok else "FLAGGED"
    reported_max_sim = max_cand_sim if len(cand_set) >= 2 else (0.0 if (len(cand_set) == 1 and len(peer_set) >= 1) else max_sim)
    return {
        "gate": "portable_diversity_audit",
        "domain_id": domain_id,
        "ok": ok,
        "verdict": verdict,
        "cohesive_armour_set_exempt": cohesive_armour_set,
        "candidates": sorted(cand_set),
        "comparison_peers_excluded_from_grading": sorted(peer_set),
        "max_similarity": round(reported_max_sim, 4),
        "all_pairs_max_similarity": round(max_sim, 4),
        "limit": max_similarity,
        "pairs": pairs,
        "candidate_pairs": cand_pairs,
        "material_separation_ok": mat_sep_ok,
        "candidate_material_separation": cand_sep,
        "peer_material_separation_ungraded": peer_sep,
    }
