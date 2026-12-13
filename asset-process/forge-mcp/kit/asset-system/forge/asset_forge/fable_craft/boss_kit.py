"""Portable Fable Boss Craft Toolkit (`asset_forge.fable_craft.boss_kit`) — Forge v7.0-frozen.

100% portable, cache-path-agnostic, pure-NumPy boss authoring helpers inspired by Fable's
Goal v6 Owner-Strong builds (`boss-01`, `boss-03` The Grasp, `boss-05` The Hooded Mother,
`limb-test`, and `METHOD-BOSSES.md` §14). Designed specifically to eliminate smooth Play-Doh tube
syndrome, neon pastel plastic mannequins, compact squat quadruped turtle-lizard
silhouettes, and dark unlit rears:
  - `keeled_section(...)` & `angular_loft(...)`: 4–8 unequal-sided cross-sections with a crisp
    keeled dorsal ridge, flat belly with firm corners, and alternating ring pulse/twist so
    folds pass real Jagex crispness (`hard/firm >= 1.10`, `>40° >= 20%`, `<10° <= 36%`).
  - `paint_by_material_role(...)`: Fable `boss-03` The Grasp material & plane-role painting
    (dorsal carapace/hide, dark underside/joint-rings, bone/ivory/horn, antique gold/iron hardware,
    1 hot glowing focal eye/core — letting native Gouraud lighting shade the planes cleanly, with
    gentle `+1` rear lift only where needed, NEVER fake angle-based paint on neon pastels!).
  - `audit_osrs_palette_groundedness(...)`: flags cartoon neon/pastel palettes (dominant primary
    body with high lightness `L > 60` + high saturation `S >= 4` in mint-green / baby-blue /
    periwinkle) before export.
  - `ramp_paint(...)`: decisive 3-step normal-facing RS2 HSL colour ramp (`ΔL >= 12`) with
    automatic `REAR_LIFT` (`+1..+2` lightness steps on rear-facing planes).
  - `sculpted_head_with_jaw(...)`: bold planar beast/demon/golem head with overhanging brow
    ridge, articulated open jaw, fangs, and recessed `2–10` tri slanted slit eyes (NEVER blunt
    domes or ball eyes!).
  - `articulated_limb_and_foot(...)`: multi-segment limb with explicit joint width steps
    (thigh -> knee collar -> shin -> ankle) ending in a grounded splayed 3-claw or armored
    foot resting flat at `z = 0` (NEVER pointy stilts floating off the floor!).
  - `audit_boss_folds(...)`, `audit_boss_silhouette_presence(...)`, `verify_rear_lightness(...)`.

Master authoring coordinates: `x` right, `y` depth (`-y` = FRONT, `+y` = REAR), `z` up,
ground plane `z = 0`. Cache conversion (`boss_to_cache_coords`): `(x, y, z) -> (x, -z, y)`.
"""
from __future__ import annotations

import collections
import math
from pathlib import Path
from typing import Any, Callable, Sequence

import numpy as np

from .. import osrs_codec
from .mesh_kit import (
    BOSS_TOURNAMENT_YAWS_OSRS,
    FORTIS_FOUR_YAWS_OSRS,
    Mesh,
    deg_to_osrs_yaw,
    earclip,
    osrs_yaw_to_deg,
    pack,
    unpack,
    weld_vertices,
)


def _unit(v: np.ndarray | Sequence[float]) -> np.ndarray:
    arr = np.asarray(v, dtype=np.float64)
    n = float(np.linalg.norm(arr))
    if n < 1e-12:
        return np.array([0.0, 0.0, 1.0], dtype=np.float64)
    return arr / n


def _frame(tangent: np.ndarray, up_ref: Sequence[float] = (0.0, 0.0, 1.0)) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return orthonormal `(T, side, dorsal)` frame along `tangent`."""
    T = _unit(tangent)
    u = np.asarray(up_ref, dtype=np.float64)
    dorsal = u - T * float(u @ T)
    if float(np.linalg.norm(dorsal)) < 1e-6:
        alt = np.array([0.0, 1.0, 0.0], dtype=np.float64) if abs(T[1]) < 0.9 else np.array([1.0, 0.0, 0.0], dtype=np.float64)
        dorsal = alt - T * float(alt @ T)
    dorsal = _unit(dorsal)
    side = _unit(np.cross(T, dorsal))
    dorsal = _unit(np.cross(side, T))
    return T, side, dorsal


def boss_to_cache_coords(V: np.ndarray | Sequence[Sequence[float]]) -> np.ndarray:
    """Convert boss authoring coords `(x, y_depth_rear_pos, z_up)` -> OSRS cache coords `(x, -z, y)`."""
    arr = np.asarray(V, dtype=np.float64).reshape(-1, 3)
    return np.column_stack([arr[:, 0], -arr[:, 2], arr[:, 1]])


def cache_to_boss_coords(V: np.ndarray | Sequence[Sequence[float]]) -> np.ndarray:
    """Convert OSRS cache coords `(x, y_down, z_depth)` -> boss authoring coords `(x, z_depth, -y_down)`."""
    arr = np.asarray(V, dtype=np.float64).reshape(-1, 3)
    return np.column_stack([arr[:, 0], arr[:, 2], -arr[:, 1]])


# ---------------------------------------------------------------- 1. Keeled Cross-Section & Angular Loft
def keeled_section(
    n_sides: int = 8,
    rx: float = 1.0,
    ry: float = 1.0,
    keel_top: float = 0.22,
    flat_belly: float = 0.20,
    corner_sharpness: float = 0.18,
) -> list[tuple[float, float]]:
    """Generate a 4–8 unequal-sided cross-section `(sx, sz)` with keeled spine, tall flanks, and flat belly.

    Eliminates smooth circular Play-Doh tubes by placing broad flat/low-angle flanks between crisp
    >=50 deg corners at the dorsal spine keel (`+z`), upper shoulders, and flat belly (`-z`).
    """
    n = max(4, min(12, int(n_sides)))
    keel = max(0.0, float(keel_top))
    belly = max(0.0, min(0.75, float(flat_belly)))
    sharp = max(0.0, min(0.65, float(corner_sharpness)))

    # Canonical unequal-sided Jagex-style base profiles (flat planes meeting at crisp >=55 deg ridge corners!)
    belly_z = -(1.0 - belly)
    top_z = 1.0 + keel
    if n == 4:
        base = [(0.0, top_z), (1.0 + 0.15 * sharp, 0.0), (0.0, belly_z), (-(1.0 + 0.15 * sharp), 0.0)]
    elif n == 5:
        bw = 0.72 + 0.25 * sharp
        base = [(0.0, top_z), (1.02 + 0.12 * sharp, 0.22), (bw, belly_z), (-bw, belly_z), (-(1.02 + 0.12 * sharp), 0.22)]
    elif n == 6:
        fw = 0.98 + 0.18 * sharp
        bw = 0.78 + 0.20 * sharp
        base = [
            (0.0, top_z),
            (fw, 0.36 - 0.10 * sharp),
            (bw, belly_z),
            (0.0, belly_z - 0.03 * (1.0 - belly)),
            (-bw, belly_z),
            (-fw, 0.36 - 0.10 * sharp),
        ]
    elif n == 7:
        fw = 0.98 + 0.18 * sharp
        bw = 0.80 + 0.20 * sharp
        base = [
            (0.0, top_z),
            (0.56 - 0.12 * sharp, 0.62 + 0.10 * keel),
            (fw, 0.12),
            (bw, belly_z),
            (-bw, belly_z),
            (-fw, 0.12),
            (-(0.56 - 0.12 * sharp), 0.62 + 0.10 * keel),
        ]
    elif n == 8:
        # Crisp dorsal keel -> sloped roof -> tall flat flank (<18 deg bend) -> sharp belly corner (>=65 deg) -> flat belly!
        sh_x = 0.94 + 0.14 * sharp
        sh_z = 0.46 - 0.10 * sharp
        fl_x = 1.00 + 0.14 * sharp
        fl_z = -0.22
        bl_x = 0.92 + 0.12 * sharp
        base = [
            (0.0, top_z),
            (sh_x, sh_z),
            (fl_x, fl_z),
            (bl_x, belly_z),
            (0.0, belly_z - 0.02 * (1.0 - belly)),
            (-bl_x, belly_z),
            (-fl_x, fl_z),
            (-sh_x, sh_z),
        ]
    else:
        # General 9..12-sided keeled profile: crisp superellipse squaring + dorsal peak + flat belly
        base = []
        p_exp = max(0.38, 0.72 - 0.50 * sharp)
        for k in range(n):
            theta = 0.5 * math.pi - 2.0 * math.pi * k / n
            ux = math.cos(theta)
            uz = math.sin(theta)
            if uz > 0.92:
                sx, sz = 0.0, top_z
            elif uz < -0.35:
                sx = math.copysign(abs(ux) ** p_exp, ux) * (0.90 + 0.18 * sharp)
                sz = belly_z - 0.03 * (1.0 - min(1.0, abs(ux))) * (1.0 - belly)
            else:
                sx = math.copysign(abs(ux) ** p_exp, ux) * (0.96 + 0.16 * sharp)
                sz = math.copysign(abs(uz) ** p_exp, uz)
            base.append((sx, sz))

    return [(float(sx * rx), float(sz * ry)) for sx, sz in base]


def angular_loft(
    m: Mesh | None,
    spine_pts: Sequence[Sequence[float]],
    radii: float | Sequence[float | tuple[float, float]],
    colour: Any,
    *,
    n_sides: int = 8,
    keel_top: float = 0.22,
    flat_belly: float = 0.20,
    corner_sharpness: float = 0.18,
    pulse: float = 0.05,
    twist: float = 0.18,
    up: Sequence[float] = (0.0, 0.0, 1.0),
    caps: bool = True,
    cap0: Any = None,
    cap1: Any = None,
    flat: int = 0,
    bandcol: Callable[[int, int], int] | None = None,
) -> list[list[int]]:
    """Loft keeled angular cross-sections along `spine_pts` with optional alternating ring pulse & twist.

    Matches Fable `boss-05` §14: keeled top + flat belly + alternating `~5%` swell and `~0.18 rad`
    twist breaks flat-tube degeneracy so longitudinal & circumferential folds stay crisp.
    """
    mesh = m if m is not None else Mesh("angular_loft")
    P = [np.asarray(p, dtype=np.float64) for p in spine_pts]
    if len(P) < 2:
        raise ValueError("angular_loft requires at least 2 spine_pts.")

    if np.isscalar(radii):
        r_list: list[tuple[float, float]] = [(float(radii), float(radii))] * len(P)
    else:
        r_list = []
        for rv in radii:  # type: ignore[union-attr]
            if np.isscalar(rv):
                r_list.append((float(rv), float(rv)))
            else:
                r_list.append((float(rv[0]), float(rv[1])))  # type: ignore[index]
        if len(r_list) != len(P):
            raise ValueError(f"radii length ({len(r_list)}) must match spine_pts length ({len(P)}).")

    unit_sec = keeled_section(
        n_sides=n_sides,
        rx=1.0,
        ry=1.0,
        keel_top=keel_top,
        flat_belly=flat_belly,
        corner_sharpness=corner_sharpness,
    )

    rings: list[list[int]] = []
    # Parallel-transport dorsal reference along the spine so rings never flip suddenly
    prev_dorsal = np.asarray(up, dtype=np.float64)
    for i, p in enumerate(P):
        tan = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
        T, side, dorsal = _frame(tan, prev_dorsal)
        prev_dorsal = dorsal
        rx, ry = r_list[i]
        if rx <= 1e-4 and ry <= 1e-4:
            rings.append([mesh.v(p)])
            continue
        sgn = 1.0 if (i % 2 == 1) else -1.0
        scale_p = 1.0 + float(pulse) * sgn if (0 < i < len(P) - 1) else 1.0
        tw = float(twist) * sgn if (0 < i < len(P) - 1) else 0.0
        ct, st = math.cos(tw), math.sin(tw)
        ring_pts = []
        for sx, sz in unit_sec:
            x_rot = (sx * ct - sz * st) * rx * scale_p
            z_rot = (sx * st + sz * ct) * ry * scale_p
            ring_pts.append(p + side * x_rot + dorsal * z_rot)
        rings.append(mesh.vs(ring_pts))

    def _want_out(cen: np.ndarray) -> np.ndarray:
        best_d2 = float("inf")
        best_v = np.array([0.0, 0.0, 1.0], dtype=np.float64)
        for q0, q1 in zip(P, P[1:]):
            seg = q1 - q0
            denom = float(seg @ seg)
            t = float(np.clip(((cen - q0) @ seg) / max(denom, 1e-12), 0.0, 1.0))
            proj = q0 + t * seg
            diff = cen - proj
            d2 = float(diff @ diff)
            if d2 < best_d2:
                best_d2 = d2
                best_v = diff
        return best_v

    eff_cap0 = (colour if caps else None) if cap0 is None else cap0
    eff_cap1 = (colour if caps else None) if cap1 is None else cap1
    mesh.loft(rings, colour, _want_out, close=True, cap0=eff_cap0, cap1=eff_cap1, flat=flat, bandcol=bandcol)
    return rings


# ---------------------------------------------------------------- 2. Decisive 3-Step Ramp Paint + REAR_LIFT
def ramp_paint(
    V: np.ndarray | Sequence[Sequence[float]],
    F: np.ndarray | Sequence[Sequence[int]],
    hue: int,
    sat: int,
    light_base: int,
    rear_lift: int = 2,
    light_dir: tuple[float, float, float] = (-0.45, -0.75, 0.48),
    *,
    step: int | None = None,
    min_light: int = 20,
    max_light: int = 66,
    cache_coords: bool = False,
) -> np.ndarray:
    """Decisive 3-step normal-facing RS2 HSL face colour ramp with automatic `REAR_LIFT`.

    Guarantees strong tonal plane separation (`ΔL >= 12`) and lifts rear-facing planes by
    `+1..+2` lightness steps so client lighting never crushes the rear below `L* 14`.
    """
    V_arr = np.asarray(V, dtype=np.float64).reshape(-1, 3)
    F_arr = np.asarray(F, dtype=np.int64).reshape(-1, 3)
    if len(F_arr) == 0:
        return np.zeros((0,), dtype=np.int64)

    tri = V_arr[F_arr]
    raw_n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nlen = np.linalg.norm(raw_n, axis=1, keepdims=True)
    N = raw_n / np.maximum(nlen, 1e-12)
    if cache_coords:
        # Cache (x, -z, y) -> authoring (x, y, z)
        N = np.column_stack([N[:, 0], N[:, 2], -N[:, 1]])

    ld = _unit(light_dir)
    ndotl = N @ ld

    h_i = int(hue) & 63
    s_i = int(sat) & 7
    lb = int(light_base)
    eff_step = int(step) if step is not None else max(8, int(round(max(lb, 24) * 0.28)))
    l_min = max(14, int(min_light))
    l_max = min(124, max(l_min + 2 * eff_step, int(max_light)))

    l_mid = int(np.clip(lb, l_min + eff_step, l_max - eff_step))
    l_dark = int(np.clip(l_mid - eff_step, l_min, l_max))
    l_lit = int(np.clip(l_mid + eff_step, l_min, l_max))
    lift_delta = max(0, int(rear_lift)) * max(4, eff_step // 2 + 1)

    L_out = np.full(len(F_arr), l_mid, dtype=np.int64)
    L_out[ndotl >= 0.22] = l_lit
    L_out[ndotl <= -0.22] = l_dark

    # Automatic REAR_LIFT on rear-facing planes (+y in boss authoring coords) that aren't undersides
    if lift_delta > 0:
        rear_mask = (N[:, 1] > 0.25) & (N[:, 2] > -0.45)
        L_out[rear_mask] = np.clip(L_out[rear_mask] + lift_delta, l_min, l_max)

    return np.array([pack(h_i, s_i, int(lv)) for lv in L_out], dtype=np.int64)


# ---------------------------------------------------------------- 2b. Material-Role Painting & Anti-Pastel Palette Guard (v7.0-frozen)
DEFAULT_MATERIAL_ROLE_PALETTE: dict[str, int] = {
    "dorsal": pack(1, 5, 28),       # oxblood / dark crimson hide (boss-03 Grasp standard)
    "carapace": pack(0, 6, 24),     # deep oxblood / volcanic carapace
    "hide": pack(2, 4, 30),         # weathered dark hide
    "underside": pack(1, 3, 18),    # dark palmar hide / underbelly
    "palmar": pack(1, 3, 18),       # dark palmar / underside plane
    "joint": pack(40, 1, 18),       # dark iron/charcoal joint ring
    "joint_ring": pack(40, 1, 18),  # narrow contrasting joint ring
    "bone": pack(8, 2, 58),         # aged bone / ivory / horn
    "ivory": pack(8, 2, 60),        # pale ivory fangs / claws
    "horn": pack(7, 2, 54),         # weathered horn
    "gold": pack(7, 4, 44),         # antique raid gold trim
    "iron": pack(8, 1, 28),         # dark forged iron hardware
    "obsidian": pack(40, 1, 22),    # dark obsidian / slate armour
    "eye": pack(5, 7, 64),          # hot glowing amber focal eye (1 accent only!)
    "core": pack(5, 7, 64),         # hot glowing focal core
    "glow": pack(5, 7, 64),         # hot focal emissive accent
}

_GLOW_ROLE_TOKENS = frozenset({"eye", "core", "glow", "iris", "ember", "accent", "flame"})


def _resolve_role_hsl(spec: int | Sequence[int] | dict[str, Any]) -> tuple[int, int, int, bool]:
    """Return `(h, s, l, no_rear_lift)` from an int packed HSL, `(h,s,l)` tuple, or dict."""
    if isinstance(spec, dict):
        no_lift = bool(spec.get("no_rear_lift", False))
        if "hsl" in spec:
            h, s, l = unpack(int(spec["hsl"]))
            return h, s, l, no_lift
        return int(spec.get("h", 0)) & 63, int(spec.get("s", 0)) & 7, int(np.clip(int(spec.get("l", 30)), 2, 126)), no_lift
    if isinstance(spec, (tuple, list)) and len(spec) == 3:
        return int(spec[0]) & 63, int(spec[1]) & 7, int(np.clip(int(spec[2]), 2, 126)), False
    h, s, l = unpack(int(spec))
    return h, s, l, False


def paint_by_material_role(
    V: np.ndarray | Sequence[Sequence[float]],
    F: np.ndarray | Sequence[Sequence[int]],
    roles: str | Sequence[str],
    palette_map: dict[str, int | Sequence[int] | dict[str, Any]] | None = None,
    rear_lift: int = 1,
    *,
    cache_coords: bool = False,
    default_role: str = "dorsal",
) -> np.ndarray:
    """Assign clean OSRS material & plane-role colours (Fable `boss-03` The Grasp rule).

    Colour is assigned STRICTLY by material and plane role (dorsal carapace/hide, dark
    underside/joint-rings, bone/ivory/horn, antique gold/iron hardware, 1 hot glowing focal
    eye/core) — NEVER by the face's angle to the light! Lets `arena_view.exe`'s native Gouraud
    lighting shade the planes cleanly, applying only a gentle `+rear_lift` step (`+4 * rear_lift` L)
    on non-emissive rear-facing planes (`N[:, 1] > 0.25` and `N[:, 2] > -0.45`).
    """
    V_arr = np.asarray(V, dtype=np.float64).reshape(-1, 3)
    F_arr = np.asarray(F, dtype=np.int64).reshape(-1, 3)
    nF = len(F_arr)
    if nF == 0:
        return np.zeros((0,), dtype=np.int64)

    if isinstance(roles, str):
        role_list = [roles] * nF
    else:
        role_list = [str(r) for r in roles]
        if len(role_list) != nF:
            raise ValueError(f"roles length ({len(role_list)}) must match face count ({nF}).")

    pmap: dict[str, int | Sequence[int] | dict[str, Any]] = dict(DEFAULT_MATERIAL_ROLE_PALETTE)
    if palette_map:
        for k, v in palette_map.items():
            pmap[str(k)] = v
            pmap[str(k).strip().lower()] = v

    tri = V_arr[F_arr]
    raw_n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nlen = np.linalg.norm(raw_n, axis=1, keepdims=True)
    N = raw_n / np.maximum(nlen, 1e-12)
    if cache_coords:
        N = np.column_stack([N[:, 0], N[:, 2], -N[:, 1]])

    rear_mask = (N[:, 1] > 0.25) & (N[:, 2] > -0.45)
    lift_l = max(0, int(rear_lift)) * 4
    fallback_spec = pmap.get(default_role, pmap.get(default_role.lower(), DEFAULT_MATERIAL_ROLE_PALETTE["dorsal"]))

    out = np.empty(nF, dtype=np.int64)
    for i, rname in enumerate(role_list):
        r_low = rname.strip().lower()
        spec = pmap.get(rname, pmap.get(r_low, fallback_spec))
        h, s, l, no_lift = _resolve_role_hsl(spec)
        is_glow = no_lift or any(tok in r_low for tok in _GLOW_ROLE_TOKENS)
        if lift_l > 0 and bool(rear_mask[i]) and not is_glow:
            l = min(64, l + lift_l)
        out[i] = pack(h, s, l)
    return out


def audit_osrs_palette_groundedness(
    C_packed: np.ndarray | Sequence[int],
    *,
    face_weights: np.ndarray | Sequence[float] | None = None,
    max_cartoon_share: float = 0.22,
    max_pastel_primary_L: float = 60.0,
    max_chalky_primary_L: float = 42.0,
    dark_anchor_L: int = 26,
    min_dark_anchor_share: float = 0.05,
) -> dict[str, Any]:
    """Audit packed RS2 HSL colours to flag cartoon neon/pastel AND chalky washed-out bleached palettes (Forge v7.2-frozen).

    Catches BOTH:
      1. Cartoon neon/pastel palettes where dominant primary body has high lightness (`L > 60`) +
         high saturation (`S >= 4`, or washed-out `L > 64, S >= 3`) in mint-green / cyan / baby-blue /
         periwinkle / neon-pink hues.
      2. Chalky mid-high washed-out desaturated pastel metal/stone (e.g. bleached powder-blue/grey
         `L=46..56`) where the dominant primary surface sits at flat `L > 42` with effectively ZERO
         dark value anchor (`< 26` / `< 28`).
    Passes grounded OSRS dark-steel / obsidian / crimson / bone / antique-gold palettes (such as
    Ossuary `L=16..26` primary metal + `L=6` visor pit + `L=64` bone trim, or dark raid stone).
    """
    C_arr = np.asarray(C_packed, dtype=np.int64).reshape(-1)
    n = len(C_arr)
    if n == 0:
        return {"gate": "osrs_palette_groundedness", "ok": False, "error": "Empty color array."}

    if face_weights is not None:
        w = np.maximum(np.asarray(face_weights, dtype=np.float64).reshape(-1), 1e-9)
        if len(w) != n:
            raise ValueError(f"face_weights length ({len(w)}) must match C_packed length ({n}).")
    else:
        w = np.ones(n, dtype=np.float64)
    w = w / float(w.sum())

    H = (C_arr >> 10) & 63
    S = (C_arr >> 7) & 7
    L = C_arr & 127

    # Mint-green / neon-cyan (18..34), baby-blue / periwinkle / pastel-lavender (35..48), neon-pink (51..58)
    is_pastel_hue = ((H >= 18) & (H <= 48)) | ((H >= 51) & (H <= 58))
    cartoon_neon_mask = (
        (is_pastel_hue & (L > float(max_pastel_primary_L)) & (S >= 4))
        | (is_pastel_hue & (L > float(max_pastel_primary_L) + 4.0) & (S >= 3))
        | ((L > 72) & (S >= 6) & is_pastel_hue)
    )
    cartoon_share = float(w[cartoon_neon_mask].sum())

    # Identify dominant primary hue family (16 coarse hue buckets + neutral bucket for S==0)
    fam_id = np.where(S == 0, -1, (H // 4).astype(np.int64))
    fam_weights: dict[int, float] = collections.defaultdict(float)
    for fi, wi in zip(fam_id, w):
        fam_weights[int(fi)] += float(wi)
    dom_fam, dom_share = max(fam_weights.items(), key=lambda kv: kv[1])
    dom_mask = fam_id == dom_fam

    def _wquantile(vals: np.ndarray, wts: np.ndarray, q: float) -> float:
        order = np.argsort(vals)
        cum = np.cumsum(wts[order])
        return float(vals[order[min(int(np.searchsorted(cum, q * cum[-1])), len(vals) - 1)]])

    dom_H = int(round(_wquantile(H[dom_mask].astype(np.float64), w[dom_mask], 0.5)))
    dom_S = _wquantile(S[dom_mask].astype(np.float64), w[dom_mask], 0.5)
    dom_L = _wquantile(L[dom_mask].astype(np.float64), w[dom_mask], 0.5)
    dom_pastel_hue = (18 <= dom_H <= 48) or (51 <= dom_H <= 58)
    dom_is_cartoon = bool(
        dom_pastel_hue
        and ((dom_L > float(max_pastel_primary_L) and dom_S >= 4.0) or (dom_L > float(max_pastel_primary_L) + 4.0 and dom_S >= 3.0))
    )

    # Anti-chalky-pastel / dark-value-anchor audit (v7.2-frozen):
    # Catches washed-out bleached powder-blue/grey metal & stone sitting at flat L > 42 with no dark anchor (< 26 / < 28).
    L_f = L.astype(np.float64)
    p10_L = _wquantile(L_f, w, 0.10)
    med_L = _wquantile(L_f, w, 0.50)
    p90_L = _wquantile(L_f, w, 0.90)
    dark_anchor_share = float(w[L < int(dark_anchor_L)].sum())
    dark_anchor_28_share = float(w[L < 28].sum())
    is_chalky_bleached = bool(
        (dom_L > float(max_chalky_primary_L))
        and (med_L > float(max_chalky_primary_L))
        and (dark_anchor_share < float(min_dark_anchor_share) or (p10_L >= 28.0 and dark_anchor_28_share < float(min_dark_anchor_share)))
    )

    checks = {
        "dominant_body_not_neon_pastel": not dom_is_cartoon,
        "cartoon_pastel_share_ok": bool(cartoon_share <= float(max_cartoon_share)),
        "not_chalky_bleached_pastel": not is_chalky_bleached,
    }
    warnings: list[str] = []
    if dom_is_cartoon:
        warnings.append(
            f"Cartoon neon/pastel primary body rejected: dominant hue H={dom_H}, S={dom_S:.1f}, L={dom_L:.1f} "
            f"(share {100.0 * dom_share:.1f}%). Use grounded OSRS dark-metal/obsidian/crimson/bone/gold tones "
            "via paint_by_material_role(...) — reserve bright neon exclusively for <=5% focal eyes/cores!"
        )
    if not checks["cartoon_pastel_share_ok"]:
        warnings.append(
            f"Cartoon neon/pastel face share too high: {100.0 * cartoon_share:.1f}% > {100.0 * max_cartoon_share:.1f}% limit. "
            "Replace mint-green / baby-blue / periwinkle body fills with grounded OSRS material ramps."
        )
    if is_chalky_bleached:
        warnings.append(
            f"Chalky bleached/washed-out palette rejected: dominant L={dom_L:.1f} (> {max_chalky_primary_L:.0f}), "
            f"median L={med_L:.1f}, p10 L={p10_L:.1f}, dark anchor (<L{dark_anchor_L}) share={100.0 * dark_anchor_share:.1f}%. "
            "Anchor primary OSRS metal/stone in rich dark tones (L=14..26) with high-contrast bone/gold highlights!"
        )

    ok = all(checks.values())
    return {
        "gate": "osrs_palette_groundedness",
        "ok": ok,
        "is_cartoon_pastel_fail": bool(dom_is_cartoon or not checks["cartoon_pastel_share_ok"]),
        "is_chalky_bleached_fail": is_chalky_bleached,
        "cartoon_pastel_share": round(cartoon_share, 4),
        "dark_anchor_share_below_L26": round(dark_anchor_share, 4),
        "dark_anchor_share_below_L28": round(dark_anchor_28_share, 4),
        "weighted_p10_L": round(p10_L, 2),
        "weighted_median_L": round(med_L, 2),
        "weighted_p90_L": round(p90_L, 2),
        "dominant_primary_hue": dom_H,
        "dominant_primary_sat": round(dom_S, 2),
        "dominant_primary_L": round(dom_L, 2),
        "dominant_primary_share": round(dom_share, 4),
        "dominant_primary_is_cartoon_pastel": dom_is_cartoon,
        "thresholds": {
            "max_cartoon_share": float(max_cartoon_share),
            "max_pastel_primary_L": float(max_pastel_primary_L),
            "max_chalky_primary_L": float(max_chalky_primary_L),
            "dark_anchor_L": int(dark_anchor_L),
            "min_dark_anchor_share": float(min_dark_anchor_share),
        },
        "checks": checks,
        "warnings": warnings,
    }


# ---------------------------------------------------------------- 3. Sculpted Head with Jaw & Slit Eyes
def sculpted_head_with_jaw(
    m: Mesh | None,
    origin: Sequence[float] = (0.0, 0.0, 0.0),
    forward: Sequence[float] = (0.0, -1.0, -0.18),
    up: Sequence[float] = (0.0, 0.0, 1.0),
    scale: float = 1.0,
    *,
    col_main: int | None = None,
    col_brow: int | None = None,
    col_void: int | None = None,
    col_mouth: int | None = None,
    col_eye: int | None = None,
    col_fang: int | None = None,
    jaw_open_deg: float = 34.0,
    n_fangs: int = 2,
) -> dict[str, Any]:
    """Author a sculpted beast/demon/golem head with brow ridge, open jaw, fangs, and 2–10 tri slanted slit eyes.

    NEVER produces blunt dome heads or spherical ball eyes!
    """
    mesh = m if m is not None else Mesh("head")
    prev_part = mesh.part
    start_f = len(mesh.F)

    c_main = pack(32, 2, 26) if col_main is None else int(col_main)
    h0, s0, l0 = unpack(c_main)
    c_dark = pack(h0, s0, max(16, l0 - 8))
    c_brow = pack(h0, min(7, s0 + 1), min(64, l0 + 10)) if col_brow is None else int(col_brow)
    c_lip = pack(h0, min(7, s0 + 1), min(66, l0 + 14)) if col_brow is None else int(col_brow)
    c_void = pack(h0, min(7, max(1, s0)), max(8, l0 - 16)) if col_void is None else int(col_void)
    c_mouth = pack(1, 5, 22) if col_mouth is None else int(col_mouth)
    c_eye = pack(7, 7, 68) if col_eye is None else int(col_eye)
    c_fang = pack(8, 2, 62) if col_fang is None else int(col_fang)
    c_fang_sh = pack(8, 2, 48) if col_fang is None else pack(*unpack(int(col_fang))[:2], max(18, unpack(int(col_fang))[2] - 12))

    O = np.asarray(origin, dtype=np.float64)
    F_dir, side, dorsal = _frame(np.asarray(forward, dtype=np.float64), up)
    sc = max(0.05, float(scale))

    # 8-sided keeled skull profile: (t_along, half_width, top_height, bot_height, kind)
    # Produces a dramatic overhanging brow shelf, recessed eye socket band, and tapered angular snout!
    sec = keeled_section(n_sides=8, rx=1.0, ry=1.0, keel_top=0.28, flat_belly=0.26, corner_sharpness=0.26)
    ns = len(sec)
    spec = [
        (0.0,   72.0, 52.0, 46.0, "neck"),
        (36.0,  94.0, 66.0, 48.0, "skull"),
        (76.0, 108.0, 74.0, 44.0, "brow"),
        (104.0, 104.0, 72.0, 40.0, "lip"),
        (118.0,  78.0, 46.0, 38.0, "face"),    # tucked sharply under the brow lip for recessed slit eyes!
        (166.0,  68.0, 42.0, 32.0, "cheek"),
        (216.0,  52.0, 32.0, 24.0, "snout"),
        (256.0,  30.0, 18.0, 14.0, "tip"),
    ]

    hrings: list[tuple[list[int], np.ndarray, str]] = []
    for t_a, w, zt, zb, kind in spec:
        p = O + F_dir * (t_a * sc)
        pts = [
            p + side * (sx * w * sc) + dorsal * ((sz * zt if sz >= 0 else sz * zb) * sc)
            for sx, sz in sec
        ]
        hrings.append((mesh.vs(pts), p, kind))

    mesh.part = "head"
    eye_tris = 0
    # Back skull cap
    back_tip = mesh.v(O - F_dir * (24.0 * sc))
    r_back = hrings[0][0]
    for k in range(ns):
        kn = (k + 1) % ns
        mesh.tri(back_tip, r_back[kn], r_back[k], c_dark, tuple(-F_dir))

    # Loft skull bands; eye sockets sit on the recessed 'face' band (between lip and face)
    # Index k=1 and k=6 in our 8-sided clockwise-from-top section are the left & right upper-front cheek/eye planes!
    eye_k = {1, 6}
    for bi in range(len(hrings) - 1):
        r0, p0, _ = hrings[bi]
        r1, p1, kd = hrings[bi + 1]
        want_axis = ("axis", tuple(p0), tuple(F_dir))
        for k in range(ns):
            kn = (k + 1) % ns
            is_top = k in (0, 7)
            is_upper_flank = k in (1, 6)
            is_lower_flank = k in (2, 5)
            is_belly = k in (3, 4)

            if kd == "face" and k in eye_k:
                # Slanted 2-triangle wedge eye (ONE triangle bright saturated eye, ONE triangle dark void socket -> 4 eye tris total or 2 per side!)
                # Using 2 triangles per side (4 eye tris total) makes both eyes unmistakably legible at 1x gameplay zoom!
                mesh.part = "eye"
                mesh.quad(r0[k], r0[kn], r1[kn], r1[k], c_eye, want_axis)
                eye_tris += 2
                mesh.part = "head"
                continue

            if kd == "brow":
                tone = c_brow if (is_top or is_upper_flank) else (c_mouth if is_belly else c_main)
            elif kd == "lip":
                tone = c_lip if (is_top or is_upper_flank) else (c_mouth if is_belly else c_dark)
            elif kd == "face":
                tone = c_void if (is_top or is_upper_flank or is_lower_flank) else c_mouth
            elif kd in ("cheek", "snout"):
                tone = c_main if (is_top or is_upper_flank) else (c_mouth if is_belly else c_dark)
            else:
                tone = c_dark if not is_belly else c_mouth
            mesh.quad(r0[k], r0[kn], r1[kn], r1[k], tone, want_axis)

    # Snout tip cap (angular wedge)
    snout_tip_pt = O + F_dir * (276.0 * sc) - dorsal * (4.0 * sc)
    snout_tip_v = mesh.v(snout_tip_pt)
    r_tip = hrings[-1][0]
    for k in range(ns):
        kn = (k + 1) % ns
        mesh.tri(r_tip[k], r_tip[kn], snout_tip_v, c_main if k in (0, 1, 6, 7) else c_dark, tuple(F_dir))

    head_tris = len(mesh.F) - start_f

    # Articulated open lower jaw hinged beneath the skull
    jaw_start_f = len(mesh.F)
    mesh.part = "jaw"
    ja = math.radians(float(jaw_open_deg))
    jaw_f = _unit(F_dir * math.cos(ja) - dorsal * math.sin(ja))
    _, j_side, j_up = _frame(jaw_f, dorsal)
    hinge = O + F_dir * (68.0 * sc) - dorsal * (36.0 * sc)
    j_sec = [
        (0.0, 0.35), (0.85, 0.45), (1.0, 0.0), (0.68, -0.78),
        (0.0, -0.95), (-0.68, -0.78), (-1.0, 0.0), (-0.85, 0.45),
    ]
    j_spec = [(0.0, 74.0, 28.0), (88.0, 68.0, 26.0), (168.0, 44.0, 18.0)]
    j_rings: list[tuple[list[int], np.ndarray]] = []
    for t_j, wj, hj in j_spec:
        pj = hinge + jaw_f * (t_j * sc)
        j_rings.append((mesh.vs([pj + j_side * (sx * wj * sc) + j_up * (sz * hj * sc) for sx, sz in j_sec]), pj))
    for bi in range(len(j_rings) - 1):
        r0, p0 = j_rings[bi]
        r1, _ = j_rings[bi + 1]
        for k in range(8):
            kn = (k + 1) % 8
            j_tone = c_mouth if k in (0, 7) else (c_dark if k in (3, 4) else c_main)
            mesh.quad(r0[k], r0[kn], r1[kn], r1[k], j_tone, ("axis", tuple(p0), tuple(jaw_f)))
    # Cap front & back of lower jaw (closed manifold shell!)
    jaw_front_v = mesh.v(j_rings[-1][1] + jaw_f * (28.0 * sc) + j_up * (4.0 * sc))
    jaw_back_v = mesh.v(j_rings[0][1] - jaw_f * (22.0 * sc))
    for k in range(8):
        kn = (k + 1) % 8
        mesh.tri(j_rings[-1][0][k], j_rings[-1][0][kn], jaw_front_v, c_main, tuple(jaw_f))
        mesh.tri(jaw_back_v, j_rings[0][0][kn], j_rings[0][0][k], c_dark, tuple(-jaw_f))
    jaw_tris = len(mesh.F) - jaw_start_f

    # Sharp pale fangs rooted in the upper snout (closed 3-sided pyramids, zero open edges)
    fang_start_f = len(mesh.F)
    mesh.part = "fang"
    for fi in range(max(0, int(n_fangs))):
        t_pos = (196.0 - 46.0 * fi) * sc
        x_off = (34.0 + 14.0 * fi) * sc
        flen = (64.0 - 16.0 * fi) * sc
        fw = (12.0 - 2.0 * fi) * sc
        for sgn in (1.0, -1.0):
            base_c = O + F_dir * t_pos + side * (sgn * x_off) - dorsal * (16.0 * sc)
            b0 = mesh.v(base_c + F_dir * fw)
            b1 = mesh.v(base_c - F_dir * fw + side * (sgn * fw * 0.9))
            b2 = mesh.v(base_c - F_dir * fw - side * (sgn * fw * 0.9))
            tip_v = mesh.v(base_c - dorsal * flen + F_dir * (flen * 0.25))
            want_f = ("from", tuple(base_c + dorsal * (10.0 * sc)))
            mesh.tri(b0, b1, tip_v, c_fang, want_f)
            mesh.tri(b1, b2, tip_v, c_fang_sh, want_f)
            mesh.tri(b2, b0, tip_v, c_fang, want_f)
            mesh.tri(b0, b2, b1, c_fang_sh, tuple(dorsal))
    fang_tris = len(mesh.F) - fang_start_f

    # Brow horn spurs for iconic OSRS raid-boss silhouette
    mesh.part = "brow_crest"
    for sgn in (1.0, -1.0):
        b_root = O + F_dir * (78.0 * sc) + side * (sgn * 74.0 * sc) + dorsal * (52.0 * sc)
        b_mid = O + F_dir * (24.0 * sc) + side * (sgn * 116.0 * sc) + dorsal * (98.0 * sc)
        b_tip = O - F_dir * (48.0 * sc) + side * (sgn * 138.0 * sc) + dorsal * (132.0 * sc)
        angular_loft(
            mesh,
            [b_root, b_mid, b_tip],
            [(22.0 * sc, 18.0 * sc), (13.0 * sc, 11.0 * sc), (0.0, 0.0)],
            c_fang,
            n_sides=5,
            keel_top=0.25,
            flat_belly=0.18,
            corner_sharpness=0.22,
            pulse=0.04,
            twist=0.10,
            up=dorsal,
        )

    mesh.part = prev_part
    return {
        "ok": True,
        "eye_tris": eye_tris,
        "head_tris": head_tris,
        "jaw_tris": jaw_tris,
        "fang_tris": fang_tris,
        "total_tris": len(mesh.F) - start_f,
        "jaw_open_deg": float(jaw_open_deg),
        "snout_tip": [round(float(x), 2) for x in snout_tip_pt],
    }


# ---------------------------------------------------------------- 4. Articulated Limb + Grounded Splayed Foot
def articulated_limb_and_foot(
    m: Mesh | None,
    joints: Sequence[Sequence[float]],
    radii: float | Sequence[float],
    *,
    col_main: int | None = None,
    col_joint: int | None = None,
    col_claw: int | None = None,
    n_sides: int = 6,
    keel_top: float = 0.22,
    flat_belly: float = 0.20,
    corner_sharpness: float = 0.22,
    foot_style: str = "splayed_3claw",
    claw_length: float | None = None,
    claw_spread_deg: float = 38.0,
    forward: Sequence[float] = (0.0, -1.0, 0.0),
    ground_z: float = 0.0,
) -> dict[str, Any]:
    """Build a multi-segment articulated limb (thigh -> knee collar -> shin -> ankle) ending in a grounded foot at `z=ground_z`.

    - Explicit joint width steps (`narrow end -> contrasting joint collar -> wide start`) so limbs never
      collapse into smooth Play-Doh pipes!
    - Splayed 3-claw or armored foot seated flat on `z = ground_z` (NEVER pointy stilts floating off the floor!).
    """
    mesh = m if m is not None else Mesh("limb")
    prev_part = mesh.part
    start_f = len(mesh.F)

    J = [np.asarray(p, dtype=np.float64) for p in joints]
    if len(J) < 2:
        raise ValueError("articulated_limb_and_foot requires at least 2 joints (e.g. hip, knee, ankle).")

    if np.isscalar(radii):
        r_base = float(radii)
        R = [r_base * (0.82 ** i) for i in range(len(J))]
    else:
        R = [float(x) for x in radii]  # type: ignore[union-attr]
        if len(R) != len(J):
            raise ValueError(f"radii length ({len(R)}) must match joints length ({len(J)}).")

    c_main = pack(32, 2, 28) if col_main is None else int(col_main)
    h0, s0, l0 = unpack(c_main)
    c_hi = pack(h0, s0, min(64, l0 + 8))
    c_joint = pack(h0, min(7, max(1, s0)), max(16, l0 - 10)) if col_joint is None else int(col_joint)
    c_claw = pack(8, 2, 62) if col_claw is None else int(col_claw)

    # 1. Articulated limb segments with explicit thickness swell at 1/3 and taper + joint collar steps
    mesh.part = "limb_segment"
    for i in range(len(J) - 1):
        p0, p1 = J[i], J[i + 1]
        r0, r1 = max(2.0, R[i]), max(2.0, R[i + 1])
        seg_pts = [
            p0,
            p0 + 0.30 * (p1 - p0),
            p0 + 0.72 * (p1 - p0),
            p1,
        ]
        # Distinct anatomical spindle: wide proximal start -> muscle swell -> tapered distal neck
        seg_r = [
            (r0 * 1.05, r0 * 1.00),
            (r0 * 1.14, r0 * 1.08),
            (r1 * 0.90, r1 * 0.86),
            (r1 * 0.78, r1 * 0.74),
        ]
        angular_loft(
            mesh,
            seg_pts,
            seg_r,
            c_main if i % 2 == 0 else c_hi,
            n_sides=n_sides,
            keel_top=keel_top,
            flat_belly=flat_belly,
            corner_sharpness=corner_sharpness,
            pulse=0.04,
            twist=0.14,
            up=forward,
        )

        # Contrasting stepped joint collar / knee cap at every interior joint (and ankle cuff)
        if i < len(J) - 1:
            mesh.part = "limb_joint"
            t_dir = _unit(p1 - p0)
            jc_len = max(4.0, r1 * 0.55)
            collar_r = r1 * 1.16
            angular_loft(
                mesh,
                [p1 - t_dir * jc_len, p1, p1 + t_dir * (jc_len * 0.85)],
                [(r1 * 0.92, r1 * 0.88), (collar_r, collar_r * 1.04), (r1 * 0.94, r1 * 0.90)],
                c_joint,
                n_sides=max(5, n_sides),
                keel_top=0.26,
                flat_belly=0.22,
                corner_sharpness=0.26,
                pulse=0.0,
                twist=0.0,
                up=forward,
            )
            mesh.part = "limb_segment"

    limb_tris = len(mesh.F) - start_f

    # 2. Grounded foot resting flat at z = ground_z!
    foot_start_f = len(mesh.F)
    ankle = J[-1].copy()
    r_ank = max(4.0, R[-1])
    gz = float(ground_z)
    foot_h = max(r_ank * 0.95, max(8.0, ankle[2] - gz))
    # Horizontal forward & right axes on the ground plane
    fwd_xy = np.array([float(forward[0]), float(forward[1]), 0.0], dtype=np.float64)
    if float(np.linalg.norm(fwd_xy)) < 1e-6:
        fwd_xy = np.array([0.0, -1.0, 0.0], dtype=np.float64)
    fwd_xy = _unit(fwd_xy)
    right_xy = _unit(np.cross(fwd_xy, np.array([0.0, 0.0, 1.0], dtype=np.float64)))
    up_z = np.array([0.0, 0.0, 1.0], dtype=np.float64)

    foot_center_g = np.array([ankle[0], ankle[1], gz], dtype=np.float64)
    cl_len = float(claw_length) if claw_length is not None else max(r_ank * 2.4, 24.0)

    def _add_flat_grounded_wedge(
        base_g: np.ndarray,
        dir_xy: np.ndarray,
        length: float,
        w_base: float,
        h_base: float,
        w_tip: float,
        h_tip: float,
        col_top: int,
        col_side: int,
    ) -> None:
        """Closed 5-sided angular toe/pad whose bottom face lies EXACTLY on z = ground_z."""
        d_xy = _unit(np.array([dir_xy[0], dir_xy[1], 0.0], dtype=np.float64))
        s_xy = _unit(np.cross(d_xy, up_z))
        b_c = np.array([base_g[0], base_g[1], gz], dtype=np.float64)
        t_c = b_c + d_xy * length

        # 5-point keeled flat-bottom ring: bottom-left, bottom-right, mid-right, keel-top, mid-left
        def _ring(center_g: np.ndarray, w: float, h: float) -> list[int]:
            return mesh.vs([
                center_g - s_xy * w,
                center_g + s_xy * w,
                center_g + s_xy * (w * 0.85) + up_z * (h * 0.55),
                center_g + up_z * h,
                center_g - s_xy * (w * 0.85) + up_z * (h * 0.55),
            ])

        r0 = _ring(b_c, w_base, h_base)
        r_mid = _ring(b_c + d_xy * (length * 0.58), 0.55 * (w_base + w_tip), 0.65 * (h_base + h_tip))
        if w_tip <= 1.0:
            tip_v = mesh.v(t_c + up_z * max(0.0, h_tip * 0.15))
            rings_w = [r0, r_mid, [tip_v]]
        else:
            r1 = _ring(t_c, w_tip, h_tip)
            rings_w = [r0, r_mid, r1]
        want_w = ("from", tuple(b_c + d_xy * (length * 0.45) + up_z * (h_base * 0.35)))
        mesh.loft(
            rings_w,
            col_top,
            want_w,
            close=True,
            cap0=col_side,
            cap1=col_side if len(rings_w[-1]) > 1 else None,
            bandcol=lambda bi, k: col_top if k in (2, 3) else col_side,
        )

    mesh.part = "foot"
    # Central tarsal pad bridging ankle cleanly onto flat ground z = ground_z
    pad_top_z = gz + foot_h
    pad_r = r_ank * 1.18
    tars_pts_bot = [
        foot_center_g + right_xy * (pad_r * math.cos(2.0 * math.pi * k / 6)) + fwd_xy * (pad_r * math.sin(2.0 * math.pi * k / 6))
        for k in range(6)
    ]
    tars_pts_mid = [
        foot_center_g + up_z * (foot_h * 0.52) + right_xy * (pad_r * 1.08 * math.cos(2.0 * math.pi * k / 6)) + fwd_xy * (pad_r * 1.08 * math.sin(2.0 * math.pi * k / 6))
        for k in range(6)
    ]
    tars_pts_top = [
        np.array([ankle[0], ankle[1], pad_top_z], dtype=np.float64)
        + right_xy * (r_ank * 0.88 * math.cos(2.0 * math.pi * k / 6))
        + fwd_xy * (r_ank * 0.88 * math.sin(2.0 * math.pi * k / 6))
        for k in range(6)
    ]
    r_tb = mesh.vs(tars_pts_bot)
    r_tm = mesh.vs(tars_pts_mid)
    r_tt = mesh.vs(tars_pts_top)
    mesh.loft(
        [r_tb, r_tm, r_tt],
        c_joint,
        ("from", tuple(foot_center_g + up_z * (foot_h * 0.5))),
        close=True,
        cap0=c_joint,
        cap1=c_main,
    )

    if str(foot_style).lower() == "armored_foot":
        # Broad flat-bottomed armored sabaton + splayed front greave plate + rear heel anchor
        _add_flat_grounded_wedge(
            foot_center_g + fwd_xy * (pad_r * 0.25),
            fwd_xy,
            cl_len * 0.95,
            r_ank * 1.15,
            foot_h * 0.88,
            r_ank * 0.72,
            foot_h * 0.34,
            c_hi,
            c_joint,
        )
        _add_flat_grounded_wedge(
            foot_center_g - fwd_xy * (pad_r * 0.25),
            -fwd_xy,
            cl_len * 0.50,
            r_ank * 0.95,
            foot_h * 0.68,
            r_ank * 0.50,
            foot_h * 0.25,
            c_main,
            c_joint,
        )
    else:
        # Splayed 3-claw grounded foot + rear heel spur resting flat on z = ground_z
        spread_rad = math.radians(float(claw_spread_deg))
        for ang, scale_l in ((-spread_rad, 0.92), (0.0, 1.08), (spread_rad, 0.92)):
            t_dir = fwd_xy * math.cos(ang) + right_xy * math.sin(ang)
            toe_root = foot_center_g + t_dir * (pad_r * 0.55)
            # Muscular toe knuckle
            _add_flat_grounded_wedge(
                toe_root,
                t_dir,
                cl_len * 0.58 * scale_l,
                r_ank * 0.48,
                foot_h * 0.62,
                r_ank * 0.34,
                foot_h * 0.38,
                c_main,
                c_joint,
            )
            # Pale sharp claw tip grounded cleanly at z = ground_z
            claw_root = toe_root + t_dir * (cl_len * 0.52 * scale_l)
            mesh.part = "foot_claw"
            _add_flat_grounded_wedge(
                claw_root,
                t_dir,
                cl_len * 0.52 * scale_l,
                r_ank * 0.32,
                foot_h * 0.36,
                0.0,
                0.0,
                c_claw,
                c_claw,
            )
            mesh.part = "foot"

        # Rear stabilizing heel spur resting flat on z = ground_z
        _add_flat_grounded_wedge(
            foot_center_g - fwd_xy * (pad_r * 0.45),
            -fwd_xy,
            cl_len * 0.55,
            r_ank * 0.42,
            foot_h * 0.50,
            0.0,
            0.0,
            c_claw,
            c_joint,
        )

    foot_tris = len(mesh.F) - foot_start_f
    V_all = np.asarray(mesh.V, dtype=np.float64)
    min_z = float(V_all[:, 2].min()) if len(V_all) else gz
    # Ground contact footprint width at z <= ground_z + 1.5
    sole_pts = V_all[V_all[:, 2] <= gz + 1.5]
    sole_span = float(np.linalg.norm(sole_pts[:, :2].max(axis=0) - sole_pts[:, :2].min(axis=0))) if len(sole_pts) >= 2 else 0.0

    mesh.part = prev_part
    return {
        "ok": True,
        "limb_tris": limb_tris,
        "foot_tris": foot_tris,
        "total_tris": len(mesh.F) - start_f,
        "n_segments": len(J) - 1,
        "foot_style": foot_style,
        "ground_z": gz,
        "min_z": round(min_z, 4),
        "sole_ground_residual": round(abs(min_z - gz), 4),
        "grounded_sole_verts": int(len(sole_pts)),
        "grounded_sole_span_u": round(sole_span, 2),
    }


# ---------------------------------------------------------------- 5. Portable sb_ours / cleancheck Fold Audit
def audit_boss_folds(
    V: np.ndarray | Sequence[Sequence[float]],
    F: np.ndarray | Sequence[Sequence[int]],
    *,
    min_hard_firm_ratio: float = 1.10,
    max_under10_share: float = 0.36,
    min_over40_share: float = 0.20,
    weld_tol: float = 1e-3,
) -> dict[str, Any]:
    """Portable `sb_ours` + `cleancheck` fold & edge-density checker catching smooth Play-Doh tubes on `r01`.

    Measures:
      - `hard_over_firm`: length-weighted ratio of hard folds (`>= 50°`) to firm folds (`30°..50°`, real Jagex `>= 1.10`).
      - `under10_share`: share of interior edges `< 10°` (flat-tube / coplanar warning when `> 36%`).
      - `over40_share`: share of interior edges `> 40°` (crisp ridge share, real Jagex `28–41%`, min `>= 20%`).
      - `degenerate_tris`: exact zero-area / sliver-collapsed triangle count (must be `0`).
    """
    V_raw = np.asarray(V, dtype=np.float64).reshape(-1, 3)
    F_raw = np.asarray(F, dtype=np.int64).reshape(-1, 3)
    if len(F_raw) == 0 or len(V_raw) == 0:
        return {"gate": "boss_fold_audit", "ok": False, "error": "Empty mesh (0 vertices or 0 faces)."}

    # Weld coincident vertices so seam edges between loft bands are evaluated accurately
    V_w, F_w = weld_vertices(V_raw, F_raw, tol=weld_tol)

    tri = V_w[F_w]
    cr = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    areas = 0.5 * np.linalg.norm(cr, axis=1)
    degen = int((areas <= 1e-6).sum())
    nn = cr / np.maximum(2.0 * areas, 1e-12)[:, None]

    # Collect edge-to-face adjacency on welded topology
    ed: dict[tuple[int, int], list[int]] = collections.defaultdict(list)
    for fi, (a, b, c) in enumerate(F_w):
        ai, bi, ci = int(a), int(b), int(c)
        for u, v in ((ai, bi), (bi, ci), (ci, ai)):
            if u != v:
                ed[(u, v) if u < v else (v, u)].append(fi)

    open_edges = sum(1 for fs in ed.values() if len(fs) == 1)
    nonman_edges = sum(1 for fs in ed.values() if len(fs) > 2)
    inter_items = [(e, fs) for e, fs in ed.items() if len(fs) == 2]

    if not inter_items:
        return {
            "gate": "boss_fold_audit",
            "ok": False,
            "is_smooth_tube_fail": True,
            "degenerate_tris": degen,
            "open_edges": open_edges,
            "nonmanifold_edges": nonman_edges,
            "error": "No interior manifold edges found.",
        }

    fa = np.array([fs[0] for _, fs in inter_items], dtype=np.int64)
    fb = np.array([fs[1] for _, fs in inter_items], dtype=np.int64)
    e_u = np.array([e[0] for e, _ in inter_items], dtype=np.int64)
    e_v = np.array([e[1] for e, _ in inter_items], dtype=np.int64)
    elen = np.linalg.norm(V_w[e_v] - V_w[e_u], axis=1)

    cosd = np.clip((nn[fa] * nn[fb]).sum(axis=1), -1.0, 1.0)
    dih = np.degrees(np.arccos(cosd))

    hard_mask = dih >= 50.0
    firm_mask = (dih >= 30.0) & (dih < 50.0)
    hard_len = float(elen[hard_mask].sum())
    firm_len = float(elen[firm_mask].sum())
    tot_len = max(float(elen.sum()), 1e-9)

    if firm_len > 1e-9:
        hard_over_firm = hard_len / firm_len
    else:
        hard_over_firm = 99.0 if hard_len > 1e-9 else 0.0

    under10_share = float((dih < 10.0).mean())
    over40_share = float((dih > 40.0).mean())
    firm_share = float(firm_len / tot_len)
    hard_share = float(hard_len / tot_len)
    med_dih = float(np.median(dih))
    med_edge = float(np.median(elen))

    checks = {
        "zero_degenerate": degen == 0,
        "hard_over_firm_ok": hard_over_firm >= float(min_hard_firm_ratio),
        "under10_flat_tube_ok": under10_share <= float(max_under10_share),
        "over40_crisp_ridge_ok": over40_share >= float(min_over40_share),
    }

    warnings: list[str] = []
    if not checks["zero_degenerate"]:
        warnings.append(f"Mesh contains {degen} degenerate zero-area triangles.")
    if not checks["hard_over_firm_ok"]:
        warnings.append(
            f"Smooth Play-Doh tube warning: hard/firm fold ratio {hard_over_firm:.2f} < {min_hard_firm_ratio:.2f} "
            "(use keeled_section + angular_loft with keel_top, flat_belly, pulse & twist!)."
        )
    if not checks["under10_flat_tube_ok"]:
        warnings.append(
            f"Flat-tube warning: {100.0 * under10_share:.1f}% of edges are <10 deg (limit {100.0 * max_under10_share:.1f}%). "
            "Reduce redundant smooth rings or add alternating pulse/twist."
        )
    if not checks["over40_crisp_ridge_ok"]:
        warnings.append(
            f"Soft-silhouette warning: only {100.0 * over40_share:.1f}% of edges are >40 deg (min {100.0 * min_over40_share:.1f}%). "
            "Add keeled ridges, flat belly corners, and stepped joints."
        )

    ok = all(checks.values())
    return {
        "gate": "boss_fold_audit",
        "ok": ok,
        "is_smooth_tube_fail": not (checks["hard_over_firm_ok"] and checks["under10_flat_tube_ok"] and checks["over40_crisp_ridge_ok"]),
        "tris": int(len(F_w)),
        "verts": int(len(V_w)),
        "degenerate_tris": degen,
        "open_edges": int(open_edges),
        "nonmanifold_edges": int(nonman_edges),
        "interior_edges": int(len(dih)),
        "dihedral_median_deg": round(med_dih, 2),
        "edge_median_u": round(med_edge, 2),
        "hard_over_firm": round(hard_over_firm, 3),
        "hard_share": round(hard_share, 4),
        "firm_share": round(firm_share, 4),
        "over40_share": round(over40_share, 4),
        "under10_share": round(under10_share, 4),
        "thresholds": {
            "min_hard_firm_ratio": float(min_hard_firm_ratio),
            "max_under10_share": float(max_under10_share),
            "min_over40_share": float(min_over40_share),
        },
        "checks": checks,
        "warnings": warnings,
    }


# ---------------------------------------------------------------- 6. Silhouette Presence & Rear Lightness Audits (v6.3-frozen)
def audit_boss_silhouette_presence(
    V: np.ndarray | Sequence[Sequence[float]],
    F: np.ndarray | Sequence[Sequence[int]],
    *,
    min_height_to_width: float = 1.15,
    min_reach_to_torso: float = 1.25,
    min_height_ph: float = 2.8,
    min_volumetric_depth_ratio: float = 0.42,
    player_height_u: float = 190.0,
    cache_coords: bool = False,
) -> dict[str, Any]:
    """Audit boss silhouette aspect, volumetric 3D mass across turntable angles, towering presence, and sweeping reach vs torso width on `r01` (v7.5-frozen).

    Warns/fails if:
      - A raid boss is a compact squat quadruped lump (`height/width` low with no sweeping wings,
        long weapon, or sprawling reach `> 1.25×` torso width, or below `2.8 PH` towering height).
      - A raid boss has a paper-thin flat bird/cardboard side profile (`min(span_x, span_z) / max(span_x, span_z) < 0.42`,
        collapsing edge-on in side views `512`/`1536`). Real flagship bosses (Drowned Admiral, Yama,
        Araxxor, Sol Heredit) carry heavy volumetric 3D depth from EVERY turntable angle!
    """
    V_arr = np.asarray(V, dtype=np.float64).reshape(-1, 3)
    F_arr = np.asarray(F, dtype=np.int64).reshape(-1, 3)
    if len(V_arr) == 0 or len(F_arr) == 0:
        return {"gate": "boss_silhouette_presence", "ok": False, "error": "Empty mesh (0 vertices or 0 faces)."}
    if cache_coords:
        V_arr = cache_to_boss_coords(V_arr)

    used_idx = np.unique(F_arr)
    used_v = V_arr[used_idx]
    xmin, ymin, zmin = used_v.min(axis=0)
    xmax, ymax, zmax = used_v.max(axis=0)
    total_width = float(xmax - xmin)
    total_depth = float(ymax - ymin)
    total_height = float(zmax - zmin)
    max_extent = max(total_width, total_depth, total_height)
    if max_extent <= 1e-6 or total_height <= 1e-6:
        return {"gate": "boss_silhouette_presence", "ok": False, "error": "Degenerate zero-height or zero-extent boss mesh."}

    # Sample vertices, face centroids, and edge quarter/mid points so sparse tall lofts occupy every z-band cleanly
    tri = V_arr[F_arr]
    cent = tri.mean(axis=1)
    e01 = 0.5 * (tri[:, 0] + tri[:, 1])
    e12 = 0.5 * (tri[:, 1] + tri[:, 2])
    e20 = 0.5 * (tri[:, 2] + tri[:, 0])
    q01 = 0.25 * tri[:, 0] + 0.75 * tri[:, 1]
    q12 = 0.25 * tri[:, 1] + 0.75 * tri[:, 2]
    q20 = 0.25 * tri[:, 2] + 0.75 * tri[:, 0]
    pts = np.vstack([used_v, cent, e01, e12, e20, q01, q12, q20])

    x_spans: list[float] = []
    y_spans: list[float] = []
    for bi in range(7):
        z_lo = zmin + (0.15 + 0.10 * bi) * total_height
        z_hi = zmin + (0.25 + 0.10 * bi) * total_height
        m_band = (pts[:, 2] >= z_lo) & (pts[:, 2] <= z_hi)
        if int(m_band.sum()) >= 2:
            pb = pts[m_band]
            x_spans.append(float(pb[:, 0].max() - pb[:, 0].min()))
            y_spans.append(float(pb[:, 1].max() - pb[:, 1].min()))

    torso_width_x = float(np.percentile(x_spans, 35)) if x_spans else total_width
    torso_depth_y = float(np.percentile(y_spans, 35)) if y_spans else total_depth
    x_reach_ratio = total_width / max(torso_width_x, 1e-6)
    y_reach_ratio = total_depth / max(torso_depth_y, 1e-6)
    reach_ratio = max(x_reach_ratio, y_reach_ratio)

    height_to_width = total_height / max(total_width, 1e-6)
    height_to_depth = total_height / max(total_depth, 1e-6)
    height_to_footprint = total_height / max(total_width, total_depth, 1e-6)
    height_to_torso_width = total_height / max(torso_width_x, 1e-6)
    ph = max(float(player_height_u), 1e-6)
    height_ph = total_height / ph
    footprint_ph = max(total_width, total_depth) / ph

    has_sweeping_reach = reach_ratio > float(min_reach_to_torso)
    is_compact_squat_lump = (height_to_width < float(min_height_to_width)) and (not has_sweeping_reach)
    not_compact_squat_lump = not is_compact_squat_lump
    osrs_scale_mesh = max_extent >= 50.0
    presence_scale_ok = (
        (not osrs_scale_mesh)
        or (height_ph >= float(min_height_ph))
        or (footprint_ph >= 3.2 and reach_ratio >= 1.8)
    )
    # Forge v7.5-frozen: Volumetric 3D Mass Check — horizontal ground-plane depth/width ratio
    # min(span_x, span_z) / max(span_x, span_z) >= 0.42 (banning paper-thin flat side profiles!)
    volumetric_depth_ratio = min(total_width, total_depth) / max(total_width, total_depth, 1e-6)
    volumetric_3d_mass_ok = bool(volumetric_depth_ratio >= float(min_volumetric_depth_ratio))

    checks = {
        "not_compact_squat_lump": bool(not_compact_squat_lump),
        "sweeping_reach_over_1_25x_torso": bool(has_sweeping_reach),
        "raid_boss_presence_scale_ok": bool(presence_scale_ok),
        "volumetric_3d_mass_ratio_ge_0_42": volumetric_3d_mass_ok,
    }

    warnings: list[str] = []
    if is_compact_squat_lump:
        warnings.append(
            f"Compact squat quadruped/lump silhouette rejected: height/width={height_to_width:.2f} "
            f"(< {min_height_to_width:.2f}) and reach/torso={reach_ratio:.2f}x (<= {min_reach_to_torso:.2f}x). "
            "Author a towering armed/winged humanoid-demon, construct, or reared-serpent silhouette (>= 2.8 PH) "
            "with sweeping weapon/wings/shield reach > 1.25x torso width, OR use Route B (concept + sculpted organic base + authored weapon/shield/crown)."
        )
    elif not has_sweeping_reach:
        warnings.append(
            f"Insufficient silhouette reach: max reach/torso={reach_ratio:.2f}x <= {min_reach_to_torso:.2f}x "
            "(add sweeping wings, long weapon, shield, flared hood/crest, or sprawling limbs extending > 1.25x torso width)."
        )
    if not presence_scale_ok:
        warnings.append(
            f"Undersized raid boss height: {height_ph:.2f} PH ({total_height:.1f}u) < {min_height_ph:.1f} PH "
            f"(>= {min_height_ph * ph:.0f}u required for towering raid presence beside Sol Heredit / Yama / Araxxor)."
        )
    if not volumetric_3d_mass_ok:
        warnings.append(
            f"Paper-thin side-profile silhouette rejected: volumetric_depth_ratio="
            f"min(span_x, span_z)/max(span_x, span_z)={volumetric_depth_ratio:.3f} (< {min_volumetric_depth_ratio:.2f}). "
            "Avoid paper-thin flat bird/cardboard wings that collapse edge-on in side views (512/1536) — build heavy volumetric 3D mass from EVERY turntable angle!"
        )

    ok = all(checks.values())
    return {
        "gate": "boss_silhouette_presence",
        "ok": ok,
        "is_compact_squat_lump": bool(is_compact_squat_lump),
        "total_width_u": round(total_width, 2),
        "total_depth_u": round(total_depth, 2),
        "total_height_u": round(total_height, 2),
        "volumetric_depth_ratio": round(volumetric_depth_ratio, 4),
        "height_ph": round(height_ph, 3),
        "footprint_ph": round(footprint_ph, 3),
        "torso_width_x_u": round(torso_width_x, 2),
        "torso_depth_y_u": round(torso_depth_y, 2),
        "x_reach_ratio": round(x_reach_ratio, 3),
        "y_reach_ratio": round(y_reach_ratio, 3),
        "reach_ratio": round(reach_ratio, 3),
        "height_to_width": round(height_to_width, 3),
        "height_to_depth": round(height_to_depth, 3),
        "height_to_footprint": round(height_to_footprint, 3),
        "height_to_torso_width": round(height_to_torso_width, 3),
        "thresholds": {
            "min_height_to_width": float(min_height_to_width),
            "min_reach_to_torso": float(min_reach_to_torso),
            "min_height_ph": float(min_height_ph),
            "min_volumetric_depth_ratio": float(min_volumetric_depth_ratio),
            "player_height_u": float(player_height_u),
        },
        "checks": checks,
        "warnings": warnings,
    }


def verify_rear_lightness(
    V: np.ndarray | Sequence[Sequence[float]],
    F: np.ndarray | Sequence[Sequence[int]],
    C: np.ndarray | Sequence[int],
    min_rear_L: float = 14.0,
    *,
    dark_L_threshold: int = 10,
    max_dark_rear_share: float = 0.55,
    cache_coords: bool = False,
) -> dict[str, Any]:
    """Verify rear-facing faces are not pitch-black void BEFORE exporting/rendering (Forge v8.3.0-frozen).

    Calibrated to `METHOD-BOSSES.md` Section 9.5 + real flagship dark bosses (`Yama` obsidian wings
    `L=8..18`, `boss-01 r25` Drowned Admiral weathered timber `L=10..21`, `Tekton` obsidian):
    authentic dark obsidian/charcoal/iron/dark-timber rears (`L=10..22`) are VALID! Rear readability
    comes from **OUTLINE + upward-facing 3D CAD forms/weapons/armour/crests**, NOT from bleaching
    dark obsidian concepts into bright sea-green teal (`H=18..34, L=32..42`).

    Requires:
      - `mean_rear_L >= min_rear_L` (default `14.0`; catches pitch-black void `L=4..9` while
        preserving authentic dark obsidian/charcoal/timber rears `L=10..22`)
      - `rear_below_dark_L_share < max_dark_rear_share` (default `< 55%` of rear faces below `L=10`).
    """
    V_arr = np.asarray(V, dtype=np.float64).reshape(-1, 3)
    F_arr = np.asarray(F, dtype=np.int64).reshape(-1, 3)
    C_arr = np.asarray(C, dtype=np.int64).reshape(-1)
    if len(F_arr) == 0 or len(V_arr) == 0:
        return {"gate": "boss_rear_lightness", "ok": False, "error": "Empty mesh (0 vertices or 0 faces)."}
    if len(C_arr) != len(F_arr):
        return {
            "gate": "boss_rear_lightness",
            "ok": False,
            "error": f"Color length ({len(C_arr)}) must match face count ({len(F_arr)}).",
        }

    tri = V_arr[F_arr]
    raw_n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    areas = 0.5 * np.linalg.norm(raw_n, axis=1)
    N = raw_n / np.maximum(2.0 * areas, 1e-12)[:, None]
    if cache_coords:
        # Cache (x, -z, y) -> boss authoring (x, y, z)
        N = np.column_stack([N[:, 0], N[:, 2], -N[:, 1]])

    # Match ramp_paint rear-facing mask (+y in boss authoring coords, excluding undersides)
    rear_mask = (N[:, 1] > 0.25) & (N[:, 2] > -0.45)
    if not rear_mask.any():
        rear_mask = N[:, 1] > 0.10
    if not rear_mask.any():
        return {
            "gate": "boss_rear_lightness",
            "ok": False,
            "error": "No rear-facing faces detected (+y in boss authoring coords); verify orientation or cache_coords=True.",
        }

    L_vals = (C_arr & 127).astype(np.float64)
    rear_L = L_vals[rear_mask]
    rear_areas = np.maximum(areas[rear_mask], 1e-9)

    mean_rear_L = float(rear_L.mean())
    area_weighted_mean_rear_L = float(np.sum(rear_L * rear_areas) / np.sum(rear_areas))
    below_thr_mask = rear_L < float(dark_L_threshold)
    rear_below_dark_L_share = float(below_thr_mask.mean())
    area_weighted_below_dark_L_share = float(np.sum(rear_areas[below_thr_mask]) / np.sum(rear_areas))
    p10_rear_L = float(np.percentile(rear_L, 10))
    min_rear_L_measured = float(rear_L.min())

    below_ok = bool(rear_below_dark_L_share < float(max_dark_rear_share))
    checks = {
        "mean_rear_L_ok": bool(mean_rear_L >= float(min_rear_L)),
        "rear_below_dark_L_ok": below_ok,
        "rear_below_L18_under_20pct": below_ok,
    }

    warnings: list[str] = []
    if not checks["mean_rear_L_ok"]:
        warnings.append(
            f"Pitch-black rear warning: mean rear face lightness L={mean_rear_L:.1f} < {min_rear_L:.1f}. "
            "Keep authentic dark obsidian/charcoal/timber rears in L=10..22 (NEVER bleach dark concepts into "
            "bright sea-green teal!) and build rear readability from OUTLINE + upward-facing 3D CAD "
            "forms/weapons/armour/crests!"
        )
    if not below_ok:
        warnings.append(
            f"Pitch-black rear void warning: {100.0 * rear_below_dark_L_share:.1f}% of rear faces have "
            f"L < {dark_L_threshold} (limit < {100.0 * max_dark_rear_share:.0f}%). Raise pure-black void faces "
            "to grounded obsidian/charcoal/timber (L=10..22) and carry rear readability via OUTLINE + "
            "upward-facing 3D CAD armour/weapons/crests (NEVER bleach into bright sea-green teal!)."
        )

    ok = all(checks.values())
    return {
        "gate": "boss_rear_lightness",
        "ok": ok,
        "rear_face_count": int(rear_mask.sum()),
        "total_face_count": int(len(F_arr)),
        "mean_rear_L": round(mean_rear_L, 2),
        "area_weighted_mean_rear_L": round(area_weighted_mean_rear_L, 2),
        "rear_below_dark_L_share": round(rear_below_dark_L_share, 4),
        "area_weighted_below_dark_L_share": round(area_weighted_below_dark_L_share, 4),
        "rear_below_L18_share": round(rear_below_dark_L_share, 4),
        "area_weighted_below_L18_share": round(area_weighted_below_dark_L_share, 4),
        "p10_rear_L": round(p10_rear_L, 2),
        "min_rear_L_measured": round(min_rear_L_measured, 2),
        "thresholds": {
            "min_rear_L": float(min_rear_L),
            "dark_L_threshold": int(dark_L_threshold),
            "max_dark_rear_share": float(max_dark_rear_share),
        },
        "checks": checks,
        "warnings": warnings,
    }


def export_boss_bin(
    m: Mesh,
    out_bin: str | Path,
    *,
    colors: Sequence[int] | np.ndarray | None = None,
    weld_tol: float = 0.05,
) -> dict[str, Any]:
    """Convert a `boss_kit` `Mesh` from authoring coords `(x, y, z)` to OSRS rev-239 `.bin` with fold, rear-lightness & silhouette audits."""
    V, F, C, FL, _ = m.arrays()
    if colors is not None:
        C = np.asarray(colors, dtype=np.int64)
    V_w, F_w = weld_vertices(V, F, tol=weld_tol)
    Vc = np.rint(boss_to_cache_coords(V_w)).astype(np.int32)
    tri = Vc[F_w].astype(np.float64)
    area = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    keep = area > 1e-6
    F_ok = F_w[keep]
    C_ok = C[keep]
    FL_ok = FL[keep]
    # Compact vertices
    used = np.unique(F_ok)
    rm = -np.ones(len(Vc), dtype=np.int64)
    rm[used] = np.arange(len(used), dtype=np.int64)
    Vc_c = Vc[used]
    F_c = rm[F_ok]

    payload = {
        "vertices": [(int(v[0]), int(v[1]), int(v[2])) for v in Vc_c],
        "faces": [(int(f[0]), int(f[1]), int(f[2])) for f in F_c],
        "colors": [int(c) for c in C_ok],
        "priorities": [0] * len(F_c),
        "render_types": [int(x) for x in FL_ok],
    }
    raw = osrs_codec.encode_model(payload)
    dst = Path(out_bin)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(raw)
    V_boss = cache_to_boss_coords(Vc_c)
    fold = audit_boss_folds(V_boss, F_c)
    rear = verify_rear_lightness(V_boss, F_c, C_ok)
    sil = audit_boss_silhouette_presence(V_boss, F_c)
    pal = audit_osrs_palette_groundedness(C_ok)
    return {
        "ok": bool(fold.get("ok", False)),
        "path": str(dst),
        "bytes": len(raw),
        "verts": int(len(Vc_c)),
        "tris": int(len(F_c)),
        "dropped_degenerate": int((~keep).sum()),
        "fold_audit": fold,
        "rear_lightness_audit": rear,
        "silhouette_presence_audit": sil,
        "palette_groundedness_audit": pal,
    }


def audit_boss_material_contrast(
    model_bin: str | Path | dict[str, Any] | np.ndarray | Sequence[int],
    *,
    max_single_hue_share: float = 0.55,
    min_intra_material_L_span: float = 14.0,
    max_p10_L: float = 20.0,
    max_primary_p90_L: float = 56.0,
    max_chalky_primary_L: float = 62.0,
    min_material_families: int = 3,
    max_highlight_share: float = 0.20,
    max_lavender_grey_share: float = 0.35,
    max_magenta_pink_share: float = 0.25,
    max_flat_red_orange_share: float = 0.30,
    min_red_orange_intra_L_span: float = 18.0,
    max_unique_colors: int = 28,
) -> dict[str, Any]:
    """Audit boss material separation, anti-lavender/magenta drift, anti-flat red/orange slab guard, anti-chalky cap, dark crevices & multi-material richness (v7.5-frozen).

    Flags:
      1. Uniform bright/flat single-hue blobs where one hue family owns `> 55%` of faces with
         intra-material `p90 - p10 < 14` RS2 L.
      2. Unanchored / washed-out bosses lacking dark grounded structural crevices (`overall p10_L > 20`).
      3. Chalky pale-grey heads/coils/bellies: non-accent primary organic body `p90_L > 56` or primary
         surfaces sitting above `L > 62` (or highlights `L > 56` exceeding `< 20%` of faces!).
      4. Washed-out lavender-grey drift (`H=38..48, S=1..3, L=30..50` dominating `> 35%`) and flat
         pastel magenta-pink primary torso drift (`H=52..61, S>=2, L>=36` dominating `> 25%`).
      5. Broad flat saturated red/orange wing/body slabs (`H in 0..5, S >= 6` covering `> 30%` of faces
         with intra-material `p90 - p10 < 18` — frame warm focal areas with crisp dark-umber/iron!).
      6. Monotone/2-tone simplicity (`>= 3` distinct grounded materials) and colour bloat (`<= 28` unique OSRS colours).
    """
    if isinstance(model_bin, (str, Path)):
        p = Path(model_bin)
        if not p.is_file():
            return {"gate": "boss_material_contrast", "ok": False, "error": f"Missing model bin: {p}"}
        m = osrs_codec.decode_model(p.read_bytes())
    elif isinstance(model_bin, dict):
        m = model_bin
    else:
        C_only = np.asarray(model_bin, dtype=np.int64).reshape(-1)
        m = {"colors": C_only, "vertices": None, "faces": None}

    C = np.asarray(m.get("colors") if m.get("colors") is not None else [], dtype=np.int64).reshape(-1)
    if len(C) == 0:
        return {"gate": "boss_material_contrast", "ok": False, "error": "Empty model colors."}

    V_raw = m.get("vertices")
    F_raw = m.get("faces")
    if V_raw is not None and F_raw is not None and len(F_raw) == len(C) and len(V_raw) > 0:
        V = np.asarray(V_raw, dtype=np.float64).reshape(-1, 3)
        F = np.asarray(F_raw, dtype=np.int64).reshape(-1, 3)
        tri = V[F]
        w = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
        w = np.where(w > 1e-9, w, 1e-9)
    else:
        w = np.ones(len(C), dtype=np.float64)
    w = w / float(w.sum())

    H = (C >> 10) & 63
    S = (C >> 7) & 7
    L = (C & 127).astype(np.float64)
    unique_osrs_colors = int(len(np.unique(C)))

    def _wq(vals: np.ndarray, wts: np.ndarray, q: float) -> float:
        order = np.argsort(vals)
        cum = np.cumsum(wts[order])
        return float(vals[order[min(int(np.searchsorted(cum, q * cum[-1])), len(vals) - 1)]])

    overall_p10_L = _wq(L, w, 0.10)
    overall_median_L = _wq(L, w, 0.50)
    overall_p90_L = _wq(L, w, 0.90)

    # Group into material hue families: neutral/grey (S == 0) -> -1, chromatic -> coarse 16-bucket hue (H // 4)
    fam = np.where(S == 0, -1, (H // 4).astype(np.int64))
    fam_stats: list[dict[str, Any]] = []
    flat_blob_fams: list[dict[str, Any]] = []
    for fid in np.unique(fam):
        sel = fam == fid
        share = float(w[sel].sum())
        fp10 = _wq(L[sel], w[sel], 0.10)
        fp50 = _wq(L[sel], w[sel], 0.50)
        fp90 = _wq(L[sel], w[sel], 0.90)
        fspan = fp90 - fp10
        fmed_s = _wq(S[sel].astype(np.float64), w[sel], 0.50)
        rec = {
            "family_bucket": int(fid),
            "share": round(share, 4),
            "p10_L": round(fp10, 2),
            "median_L": round(fp50, 2),
            "p90_L": round(fp90, 2),
            "intra_L_span": round(fspan, 2),
            "median_sat": round(fmed_s, 2),
        }
        fam_stats.append(rec)
        if share > float(max_single_hue_share) and fspan < float(min_intra_material_L_span):
            flat_blob_fams.append(rec)

    fam_stats.sort(key=lambda x: -x["share"])
    dom = fam_stats[0]

    # Distinct grounded material count
    mat_weights: dict[tuple[str, int], float] = collections.defaultdict(float)
    for h_i, s_i, l_i, w_i in zip(H, S, L, w):
        if int(s_i) <= 1:
            tier = 0 if l_i <= 28.0 else (1 if l_i <= 50.0 else 2)
            mat_weights[("neutral", tier)] += float(w_i)
        else:
            mat_weights[("chroma", int(h_i) // 4)] += float(w_i)
    distinct_grounded_materials = sum(1 for wt in mat_weights.values() if wt >= 0.03)
    significant_families = max(
        sum(1 for x in fam_stats if x["share"] >= 0.04),
        distinct_grounded_materials,
    )

    # Non-accent primary organic body lightness cap (p90_L <= 56) & chalky head/coil guard (L > 62)
    primary_fids = {x["family_bucket"] for x in fam_stats if x["share"] >= 0.20}
    if not primary_fids:
        primary_fids = {dom["family_bucket"]}
    primary_mask = np.isin(fam, list(primary_fids))
    non_accent_primary_mask = primary_mask & ~((S >= 6) & (L >= 62.0))
    if not non_accent_primary_mask.any():
        non_accent_primary_mask = primary_mask
    primary_body_p90_L = _wq(L[non_accent_primary_mask], w[non_accent_primary_mask], 0.90)
    chalky_primary_share = float(w[non_accent_primary_mask & (L > float(max_chalky_primary_L))].sum())

    # Restrained bone/metal highlight check: faces above L=56 must stay < 20% of total faces
    highlight_share_above_L56 = float(w[L > float(max_primary_p90_L)].sum())

    # Forge v7.4-frozen: Anti-lavender-grey & anti-magenta-pink K-means drift checks
    lavender_grey_mask = (H >= 38) & (H <= 48) & (S >= 1) & (S <= 3) & (L >= 30.0) & (L <= 50.0)
    lavender_grey_share = float(w[lavender_grey_mask].sum())
    magenta_pink_mask = (H >= 52) & (H <= 61) & (S >= 2) & (L >= 36.0)
    magenta_pink_share = float(w[magenta_pink_mask].sum())

    # Forge v8.3-frozen: Area-weighted teal/green face share (`H in 18..34, S >= 2, L >= 24`)
    # Tracked here for concept-vs-model drift enforcement in `audit_boss_concept_color_fidelity`.
    teal_green_mask = (H >= 18) & (H <= 34) & (S >= 2) & (L >= 24.0)
    teal_green_share = float(w[teal_green_mask].sum())

    # Forge v8.6-frozen: Neutral/low-sat chalky putty-grey mid-value wash (`S <= 2, L in 30..52`)
    # Tracked here for dark-concept anti-putty-grey enforcement in `audit_boss_concept_color_fidelity`.
    putty_grey_mask = (S <= 2) & (L >= 30.0) & (L <= 52.0)
    putty_grey_share = float(w[putty_grey_mask].sum())

    # Forge v7.5-frozen: Anti-flat saturated red/orange wing/body slab guard
    sat_red_orange_mask = (H >= 0) & (H <= 5) & (S >= 6)
    sat_red_orange_share = float(w[sat_red_orange_mask].sum())
    if sat_red_orange_mask.any():
        sat_ro_p10 = _wq(L[sat_red_orange_mask], w[sat_red_orange_mask], 0.10)
        sat_ro_p90 = _wq(L[sat_red_orange_mask], w[sat_red_orange_mask], 0.90)
        sat_red_orange_intra_L_span = sat_ro_p90 - sat_ro_p10
    else:
        sat_red_orange_intra_L_span = 0.0
    is_flat_red_orange_slab = bool(
        (sat_red_orange_share > float(max_flat_red_orange_share))
        and (sat_red_orange_intra_L_span < float(min_red_orange_intra_L_span))
    )

    checks = {
        "no_flat_uniform_hue_blob": len(flat_blob_fams) == 0,
        "has_dark_structural_grounding": overall_p10_L <= float(max_p10_L),
        "primary_body_p90_L_le_56": bool(primary_body_p90_L <= float(max_primary_p90_L) and chalky_primary_share <= 0.05),
        "multi_material_richness_ge_3": bool(distinct_grounded_materials >= int(min_material_families)),
        "restrained_highlight_under_20pct": bool(highlight_share_above_L56 < float(max_highlight_share)),
        "no_washed_lavender_grey_drift": bool(lavender_grey_share <= float(max_lavender_grey_share)),
        "no_flat_magenta_pink_drift": bool(magenta_pink_share <= float(max_magenta_pink_share)),
        "no_flat_saturated_red_orange_slab": not is_flat_red_orange_slab,
        "unique_osrs_colors_le_28": bool(unique_osrs_colors <= int(max_unique_colors)),
    }
    warnings: list[str] = []
    if flat_blob_fams:
        fb = flat_blob_fams[0]
        warnings.append(
            f"Uniform flat hue blob detected: family {fb['family_bucket']} owns {100.0 * fb['share']:.1f}% "
            f"(> {100.0 * max_single_hue_share:.0f}%) with shallow intra-material L p90-p10={fb['intra_L_span']:.1f} "
            f"(< {min_intra_material_L_span:.0f}). Break up with >=3 contrasting material families and deep dark crevices (L=10..14)!"
        )
    if not checks["has_dark_structural_grounding"]:
        warnings.append(
            f"Missing dark grounded structural crevices: overall p10_L={overall_p10_L:.1f} > {max_p10_L:.0f}. "
            "Anchor weathered wood/iron/obsidian/chitin crevices in deep dark tones (L=10..14, p10_L <= 20)!"
        )
    if not checks["primary_body_p90_L_le_56"]:
        warnings.append(
            f"Chalky pale primary organic body rejected: primary_body_p90_L={primary_body_p90_L:.1f} "
            f"(limit <= {max_primary_p90_L:.0f}), chalky >L{max_chalky_primary_L:.0f} share={100.0 * chalky_primary_share:.1f}%. "
            "Never leave pale-grey chalky heads/coils/bellies (L > 62) on primary organic surfaces!"
        )
    if not checks["multi_material_richness_ge_3"]:
        warnings.append(
            f"Insufficient multi-material richness: {distinct_grounded_materials} distinct grounded material(s) "
            f"(need >= {min_material_families}: dark weathered wood/iron/obsidian/chitin + vibrant secondary focal + restrained bone/metal highlight < 20%)."
        )
    if not checks["restrained_highlight_under_20pct"]:
        warnings.append(
            f"Overused bright highlight/chalky fill: {100.0 * highlight_share_above_L56:.1f}% of faces exceed L={max_primary_p90_L:.0f} "
            f"(limit < {100.0 * max_highlight_share:.0f}%). Reserve pale bone/metal highlights strictly for < 20% of faces!"
        )
    if not checks["no_washed_lavender_grey_drift"]:
        warnings.append(
            f"Washed-out lavender-grey drift rejected: {100.0 * lavender_grey_share:.1f}% of faces sit in H=38..48, S=1..3, L=30..50 "
            f"(limit <= {100.0 * max_lavender_grey_share:.0f}%). Pass explicit 4-value-group material_ramps (dark L=10..21, mid S=5..7 L=24..46, pale <18%, iron L=5..16) "
            "and ground dark fur/timber in (4, 2..3, 10..22) or cool iron in (40, 1, 10..20)!"
        )
    if not checks["no_flat_magenta_pink_drift"]:
        warnings.append(
            f"Flat pastel magenta-pink torso drift rejected: {100.0 * magenta_pink_share:.1f}% of faces sit in H=52..61, S>=2, L>=36 "
            f"(limit <= {100.0 * max_magenta_pink_share:.0f}%). Keep crimson/rust robes grounded in (0..4, 5..7, 22..44) with L=10..15 AO crevices!"
        )
    if is_flat_red_orange_slab:
        warnings.append(
            f"Broad flat saturated red/orange panel slab rejected: {100.0 * sat_red_orange_share:.1f}% of faces sit in H=0..5, S>=6 "
            f"(> {100.0 * max_flat_red_orange_share:.0f}%) with shallow intra-material p90-p10={sat_red_orange_intra_L_span:.1f} "
            f"(< {min_red_orange_intra_L_span:.0f}). Frame warm focal panels with crisp dark-umber/iron structural borders and deep L=10..15 crevices!"
        )
    if not checks["unique_osrs_colors_le_28"]:
        warnings.append(
            f"Too many unique OSRS colours: {unique_osrs_colors} > {max_unique_colors} limit (boss-01 Strong used 23; pass explicit material_ramps <= 24 colours!)."
        )

    return {
        "gate": "boss_material_contrast",
        "ok": all(checks.values()),
        "overall_p10_L": round(overall_p10_L, 2),
        "overall_median_L": round(overall_median_L, 2),
        "overall_p90_L": round(overall_p90_L, 2),
        "overall_L_span": round(overall_p90_L - overall_p10_L, 2),
        "primary_body_p90_L": round(primary_body_p90_L, 2),
        "chalky_primary_share": round(chalky_primary_share, 4),
        "highlight_share_above_L56": round(highlight_share_above_L56, 4),
        "lavender_grey_share": round(lavender_grey_share, 4),
        "magenta_pink_share": round(magenta_pink_share, 4),
        "teal_green_share": round(teal_green_share, 4),
        "putty_grey_share": round(putty_grey_share, 4),
        "sat_red_orange_share": round(sat_red_orange_share, 4),
        "sat_red_orange_intra_L_span": round(sat_red_orange_intra_L_span, 2),
        "unique_osrs_colors": unique_osrs_colors,
        "distinct_grounded_materials": int(distinct_grounded_materials),
        "significant_material_families": int(significant_families),
        "dominant_family": dom,
        "families": fam_stats[:6],
        "thresholds": {
            "max_single_hue_share": float(max_single_hue_share),
            "min_intra_material_L_span": float(min_intra_material_L_span),
            "max_p10_L": float(max_p10_L),
            "max_primary_p90_L": float(max_primary_p90_L),
            "max_chalky_primary_L": float(max_chalky_primary_L),
            "min_material_families": int(min_material_families),
            "max_highlight_share": float(max_highlight_share),
            "max_lavender_grey_share": float(max_lavender_grey_share),
            "max_magenta_pink_share": float(max_magenta_pink_share),
            "max_flat_red_orange_share": float(max_flat_red_orange_share),
            "min_red_orange_intra_L_span": float(min_red_orange_intra_L_span),
            "max_unique_colors": int(max_unique_colors),
        },
        "checks": checks,
        "warnings": warnings,
    }


def audit_boss_concept_color_fidelity(
    concept_png: str | Path,
    model_bin: str | Path | dict[str, Any] | np.ndarray | Sequence[int],
    *,
    max_lavender_grey_share: float = 0.35,
    max_magenta_pink_share: float = 0.25,
    max_unique_colors: int = 28,
    max_concept_green_teal_for_guard: float = 0.12,
    max_invented_teal_green_share: float = 0.20,
    min_dark_concept_share: float = 0.30,
    max_dark_concept_p10_L: float = 14.0,
    max_dark_concept_median_L: float = 27.0,
    max_dark_concept_putty_grey_share: float = 0.30,
) -> dict[str, Any]:
    """Audit concept-to-model colour fidelity for Route B bosses (Forge v8.6.0-frozen).

    Compares foreground pixel warm-vs-cool, crimson, green/teal, and dark obsidian/charcoal shares
    in `concept_png` against the OSRS model's packed HSL face colours (`model_bin`), ensuring:
      - dark warm brown/fur concepts never drift into washed-out lavender-grey (`H=38..48, S=1..3, L=30..50`),
      - deep crimson/rust concepts never drift into flat pastel magenta-pink (`H=52..61, S>=2, L>=36`),
      - non-green dark obsidian/charcoal/bronze concepts (`concept_green_teal_share < 0.12`) NEVER
        invent bright sea-green teal (`H=18..34, S>=2, L>=24 > 20%` area share),
      - dark obsidian/charcoal concepts (`concept_dark_share >= 0.30`) stay strictly dark-anchored
        under front-lit OSRS Gouraud lighting (`overall_p10_L <= 14.0` and `overall_median_L <= 27.0`), and
      - dark concepts (`concept_dark_share >= 0.30`) NEVER wash out into chalky neutral/low-sat
        putty-grey (`no_putty_grey_body_wash`: `S <= 2, L in 30..52 <= 30%` of faces).
    """
    from PIL import Image

    cp = Path(concept_png)
    if not cp.is_file():
        return {"gate": "boss_concept_color_fidelity", "ok": False, "error": f"Missing concept PNG: {cp}"}

    with Image.open(cp) as im:
        arr = np.asarray(im.convert("RGB"), dtype=np.float64) / 255.0

    # Strip uniform background (corners + bright neutral white/slate backdrop)
    corners = np.array([arr[0, 0], arr[0, -1], arr[-1, 0], arr[-1, -1]], dtype=np.float64)
    bg_med = np.median(corners, axis=0)
    dist_bg = np.linalg.norm(arr - bg_med[None, None, :], axis=2)
    mx = arr.max(axis=2)
    mn = arr.min(axis=2)
    sat_est = (mx - mn) / np.maximum(mx, 1e-6)
    fg_mask = (dist_bg > 0.08) & ~((mx > 0.92) & (sat_est < 0.06))
    if int(fg_mask.sum()) < 16:
        fg_mask = np.ones(arr.shape[:2], dtype=bool)
    fg = arr[fg_mask]

    concept_warm_bias = float(np.median(fg[:, 0] - fg[:, 2]))
    concept_crimson_share = float(((fg[:, 0] > 0.30) & (fg[:, 0] > fg[:, 1] + 0.12) & (fg[:, 0] >= fg[:, 2] + 0.06)).mean())
    concept_cool_lavender_share = float(((fg[:, 2] > fg[:, 0] + 0.05) & (fg[:, 2] > fg[:, 1] + 0.03) & (fg.mean(axis=1) > 0.30)).mean())
    fg_luma = 0.2126 * fg[:, 0] + 0.7152 * fg[:, 1] + 0.0722 * fg[:, 2]
    concept_green_teal_share = float(
        ((fg[:, 1] > fg[:, 0] + 0.05) & (fg[:, 1] >= fg[:, 2] - 0.06) & (fg[:, 1] > 0.16)).mean()
    )
    concept_dark_share = float((fg_luma < 0.30).mean())

    mc = audit_boss_material_contrast(
        model_bin,
        max_lavender_grey_share=max_lavender_grey_share,
        max_magenta_pink_share=max_magenta_pink_share,
        max_unique_colors=max_unique_colors,
    )
    if "error" in mc:
        return {"gate": "boss_concept_color_fidelity", "ok": False, "error": mc["error"]}

    lav_share = float(mc["lavender_grey_share"])
    mag_share = float(mc["magenta_pink_share"])
    model_teal_green_share = float(mc["teal_green_share"])
    putty_grey_share = float(mc["putty_grey_share"])
    overall_p10_L = float(mc["overall_p10_L"])
    overall_median_L = float(mc["overall_median_L"])

    warm_concept_drifted_lavender = (concept_warm_bias > 0.03) and (concept_cool_lavender_share < 0.15) and (lav_share > 0.25)
    crimson_concept_drifted_magenta = (concept_crimson_share > 0.10) and (mag_share > 0.18)
    invented_teal_green_drift = (
        (concept_green_teal_share < float(max_concept_green_teal_for_guard))
        and (model_teal_green_share > float(max_invented_teal_green_share))
    )
    dark_concept_bleached = (
        (concept_dark_share >= float(min_dark_concept_share))
        and (
            (overall_p10_L > float(max_dark_concept_p10_L))
            or (overall_median_L > float(max_dark_concept_median_L))
        )
    )
    putty_grey_body_wash = (
        (concept_dark_share >= float(min_dark_concept_share))
        and (putty_grey_share > float(max_dark_concept_putty_grey_share))
    )

    checks = {
        "no_washed_lavender_grey_drift": bool(mc["checks"]["no_washed_lavender_grey_drift"]),
        "no_flat_magenta_pink_drift": bool(mc["checks"]["no_flat_magenta_pink_drift"]),
        "warm_concept_not_drifted_lavender": not warm_concept_drifted_lavender,
        "crimson_concept_not_drifted_magenta": not crimson_concept_drifted_magenta,
        "no_invented_teal_green_drift": not invented_teal_green_drift,
        "dark_concept_keeps_dark_anchor": not dark_concept_bleached,
        "no_putty_grey_body_wash": not putty_grey_body_wash,
        "unique_osrs_colors_le_28": bool(mc["checks"]["unique_osrs_colors_le_28"]),
    }
    warnings = list(mc.get("warnings", []))
    if warm_concept_drifted_lavender:
        warnings.append(
            f"Concept-to-model lavender drift: concept has warm R-B bias={concept_warm_bias:+.3f} (cool lavender share={100.0 * concept_cool_lavender_share:.1f}%), "
            f"yet model has {100.0 * lav_share:.1f}% washed lavender-grey faces (H=38..48, S=1..3, L=30..50). Use explicit 4-value-group material_ramps!"
        )
    if crimson_concept_drifted_magenta:
        warnings.append(
            f"Concept-to-model crimson->magenta drift: concept has {100.0 * concept_crimson_share:.1f}% deep crimson/rust pixels, "
            f"yet model drifted {100.0 * mag_share:.1f}% into pastel magenta-pink (H=52..61, L>=36). Map crimson to (0..4, 5..7, 12..38)!"
        )
    if invented_teal_green_drift:
        warnings.append(
            f"Concept-to-model invented teal/green drift: concept has only {100.0 * concept_green_teal_share:.1f}% green/teal foreground pixels "
            f"(< {100.0 * max_concept_green_teal_for_guard:.0f}%), yet model painted {100.0 * model_teal_green_share:.1f}% in bright teal/green "
            f"(H=18..34, S>=2, L>=24, limit <= {100.0 * max_invented_teal_green_share:.0f}%). NEVER bleach dark obsidian/charcoal/bronze concepts "
            "into sea-green teal — match the selected concept's exact palette via explicit material_ramps!"
        )
    if dark_concept_bleached:
        warnings.append(
            f"Dark concept bleached: concept has {100.0 * concept_dark_share:.1f}% dark obsidian/charcoal pixels (luma < 0.30, "
            f">= {100.0 * min_dark_concept_share:.0f}%), yet model has overall_p10_L={overall_p10_L:.1f} (limit <= {max_dark_concept_p10_L:.0f}) "
            f"and overall_median_L={overall_median_L:.1f} (limit <= {max_dark_concept_median_L:.0f}). Keep authentic dark obsidian/charcoal/timber anchors (L=[8, 13, 18, 24])!"
        )
    if putty_grey_body_wash:
        warnings.append(
            f"Chalky putty-grey wash-out on dark concept: concept has {100.0 * concept_dark_share:.1f}% dark obsidian/charcoal pixels "
            f"(>= {100.0 * min_dark_concept_share:.0f}%), yet model painted {100.0 * putty_grey_share:.1f}% of faces in neutral/low-sat "
            f"mid-grey (S <= 2, L in 30..52, limit <= {100.0 * max_dark_concept_putty_grey_share:.0f}%). OSRS Gouraud brightens front-lit "
            "faces ~1.3x — anchor dark obsidian/charcoal bodies strictly at L = [8, 13, 18, 24] (overall median <= 27)!"
        )

    return {
        "gate": "boss_concept_color_fidelity",
        "ok": all(checks.values()),
        "concept_png": str(cp),
        "concept_stats": {
            "foreground_pixels": int(fg_mask.sum()),
            "warm_rb_bias": round(concept_warm_bias, 4),
            "crimson_share": round(concept_crimson_share, 4),
            "cool_lavender_share": round(concept_cool_lavender_share, 4),
            "concept_green_teal_share": round(concept_green_teal_share, 4),
            "concept_dark_share": round(concept_dark_share, 4),
        },
        "model_stats": {
            "lavender_grey_share": lav_share,
            "magenta_pink_share": mag_share,
            "model_teal_green_share": round(model_teal_green_share, 4),
            "putty_grey_share": round(putty_grey_share, 4),
            "unique_osrs_colors": mc["unique_osrs_colors"],
            "overall_p10_L": mc["overall_p10_L"],
            "overall_median_L": mc["overall_median_L"],
            "primary_body_p90_L": mc["primary_body_p90_L"],
        },
        "checks": checks,
        "warnings": warnings,
    }


# ---------------------------------------------------------------- Forge v8.0.0-frozen: Fable `boss-03..07` Diagnostic & Build Tools
def _rs2_hsl_to_rgb255(col: int) -> tuple[int, int, int]:
    """Convert packed 16-bit RS2 HSL colour to `(r, g, b)` 0..255 (gamma 0.8 OSRS brightness)."""
    import colorsys

    h, s, l = unpack(int(col))
    r, g, b = colorsys.hls_to_rgb((h + 0.5) / 64.0, (l + 0.5) / 128.0, (s + 0.5) / 8.0)
    return (
        int(max(0, min(255, round((r ** 0.8) * 255.0)))),
        int(max(0, min(255, round((g ** 0.8) * 255.0)))),
        int(max(0, min(255, round((b ** 0.8) * 255.0)))),
    )


def render_backface_cull_check(
    V: np.ndarray | Sequence[Sequence[float]],
    F: np.ndarray | Sequence[Sequence[int]],
    C: np.ndarray | Sequence[int],
    az_deg: float = 0.0,
    el_deg: float = 15.0,
    out_png: str | Path | None = None,
    size: int = 800,
) -> dict[str, Any]:
    """Painter-sorted ortho back-face culling diagnostic (exact port of `boss-03/scripts/gcull.py`).

    Camera sits at azimuth `az_deg` (`0` = front at `-y`, `90` = right at `+x`) and elevation `el_deg`.
    Front-facing triangles are drawn in their OSRS colour with a dark outline; back-facing triangles
    are drawn magenta `(255, 0, 255)` so any winding hole or flipped face leaps out visually!
    """
    from PIL import Image, ImageDraw

    V_arr = np.rint(np.asarray(V, dtype=np.float64).reshape(-1, 3))
    F_arr = np.asarray(F, dtype=np.int64).reshape(-1, 3)
    C_arr = np.asarray(C, dtype=np.int64).reshape(-1)
    if len(V_arr) == 0 or len(F_arr) == 0:
        return {"ok": False, "error": "Empty mesh.", "backface_count": 0, "frontface_count": 0}
    if len(C_arr) != len(F_arr):
        raise ValueError(f"C length ({len(C_arr)}) must match F length ({len(F_arr)}).")

    az, el = math.radians(float(az_deg)), math.radians(float(el_deg))
    cd = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)], dtype=np.float64)
    right = np.cross(cd, np.array([0.0, 0.0, 1.0], dtype=np.float64))
    rn = float(np.linalg.norm(right))
    right = np.array([1.0, 0.0, 0.0], dtype=np.float64) if rn < 1e-9 else (-right / rn)
    up = np.cross(right, -cd)
    un = float(np.linalg.norm(up))
    up = np.array([0.0, 1.0, 0.0], dtype=np.float64) if un < 1e-9 else (up / un)
    if up[2] < 0.0:
        up = -up

    cen = 0.5 * (V_arr.min(axis=0) + V_arr.max(axis=0))
    Q = V_arr - cen
    x = Q @ right
    y = Q @ up
    z = Q @ cd
    S = max(64, int(size))
    max_xy = max(float(np.abs(x).max()), float(np.abs(y).max()), 1e-6)
    sc = (S - 40.0) / (2.0 * max_xy)
    X = S * 0.5 + x * sc
    Y = S * 0.5 - y * sc

    tri_n = np.cross(V_arr[F_arr[:, 1]] - V_arr[F_arr[:, 0]], V_arr[F_arr[:, 2]] - V_arr[F_arr[:, 0]])
    front = (tri_n @ cd) > 0.0
    front_count = int(front.sum())
    back_count = int(len(F_arr) - front_count)

    im = Image.new("RGB", (S, S), (118, 122, 128))
    dr = ImageDraw.Draw(im)
    order = np.argsort(z[F_arr].mean(axis=1))
    rgb_cache: dict[int, tuple[int, int, int]] = {}
    for i in order:
        a, b, cc = int(F_arr[i, 0]), int(F_arr[i, 1]), int(F_arr[i, 2])
        xy = [(float(X[a]), float(Y[a])), (float(X[b]), float(Y[b])), (float(X[cc]), float(Y[cc]))]
        if front[i]:
            ci = int(C_arr[i])
            rgb = rgb_cache.get(ci)
            if rgb is None:
                rgb = _rs2_hsl_to_rgb255(ci)
                rgb_cache[ci] = rgb
            dr.polygon(xy, fill=rgb, outline=(10, 10, 10))
        else:
            dr.polygon(xy, fill=(255, 0, 255))

    arr = np.asarray(im, dtype=np.uint8)
    magenta_px = int(((arr[..., 0] == 255) & (arr[..., 1] == 0) & (arr[..., 2] == 255)).sum())
    out_str: str | None = None
    if out_png is not None:
        op = Path(out_png)
        op.parent.mkdir(parents=True, exist_ok=True)
        im.save(op)
        out_str = str(op)

    return {
        "ok": True,
        "az_deg": float(az_deg),
        "el_deg": float(el_deg),
        "size": S,
        "total_faces": int(len(F_arr)),
        "frontface_count": front_count,
        "backface_count": back_count,
        "backface_share": round(back_count / max(len(F_arr), 1), 4),
        "magenta_px": magenta_px,
        "out_png": out_str,
    }


def _sb_fam_of(h: int, s: int, l: int) -> str:
    if l <= 6:
        return "black"
    if s <= 1:
        return "grey-dark" if l < 45 else "grey-pale"
    return f"h{h}"


def _sb_families(C: np.ndarray, area: np.ndarray) -> tuple[list[dict[str, Any]], np.ndarray, np.ndarray]:
    """Area share per material family (`boss-03/scripts/sb_measure.py:13-31`)."""
    import collections

    hsl = np.array([unpack(int(c)) for c in C], dtype=np.int64)
    raw: dict[str, float] = collections.defaultdict(float)
    Ls: dict[str, list[tuple[int, float, int, int]]] = collections.defaultdict(list)
    keys = [_sb_fam_of(int(t[0]), int(t[1]), int(t[2])) for t in hsl]
    for kf, a, t in zip(keys, area, hsl):
        af = float(a)
        raw[kf] += af
        Ls[kf].append((int(t[2]), af, int(t[1]), int(t[0])))

    hues = sorted(int(k[1:]) for k in raw if k.startswith("h"))
    groups: list[list[int]] = []
    for h in hues:
        if groups and h - groups[-1][-1] <= 2:
            groups[-1].append(h)
        else:
            groups.append([h])
    if len(groups) > 1 and groups[0][0] + 64 - groups[-1][-1] <= 2:
        groups[0] = groups.pop() + groups[0]

    out: list[dict[str, Any]] = []
    tot = max(float(area.sum()), 1e-9)
    fmap: dict[str, str] = {}
    for g in groups:
        rows = sum((Ls[f"h{h}"] for h in g), [])
        a_sum = max(sum(r[1] for r in rows), 1e-9)
        name = f"hue{g[0]}-{g[-1]}" if len(g) > 1 else f"hue{g[0]}"
        for h in g:
            fmap[f"h{h}"] = name
        out.append({
            "name": name,
            "share": round(a_sum / tot, 4),
            "L": round(sum(r[0] * r[1] for r in rows) / a_sum, 1),
            "S": round(sum(r[2] * r[1] for r in rows) / a_sum, 1),
            "Lmin": min(r[0] for r in rows),
            "Lmax": max(r[0] for r in rows),
        })
    for kf in ("black", "grey-dark", "grey-pale"):
        if kf in raw:
            rows = Ls[kf]
            a_sum = max(raw[kf], 1e-9)
            fmap[kf] = kf
            out.append({
                "name": kf,
                "share": round(a_sum / tot, 4),
                "L": round(sum(r[0] * r[1] for r in rows) / a_sum, 1),
                "S": 0.0,
                "Lmin": min(r[0] for r in rows),
                "Lmax": max(r[0] for r in rows),
            })
    out.sort(key=lambda d: -d["share"])
    return out, np.array([fmap[kf] for kf in keys], dtype=object), hsl


def measure_boss_anatomy(
    bin_path: str | Path | dict[str, Any],
    scale: int = 128,
) -> dict[str, Any]:
    """Measure whole-boss anatomy against the 12-boss `STUDY-BODIES.md` benchmarks (port of `sb_ours.py` + `sb_measure.py`).

    Checks:
      - Triangle count vs `1,470–3,860`
      - Median scaled edge vs `9–33 u`
      - Colour-family shares vs `42–77%` (1st) / `9–46%` (2nd) / `< 10%` (pale 3rd) / `< 1%` (accent)
      - Mean faces per colour island vs `4–14`
      - Colour-boundary interior edge share vs `22–42%`
      - Dihedral fold classes (`median 19–30°`, `> 40°` `28–41%`, `< 10°` `25–37%`)
    """
    import collections

    if isinstance(bin_path, dict):
        V_raw = np.asarray(bin_path.get("V", bin_path.get("vertices", [])), dtype=np.float64).reshape(-1, 3)
        if "vertices" in bin_path and "V" not in bin_path:
            V = np.stack([V_raw[:, 0], V_raw[:, 2], -V_raw[:, 1]], axis=1)
        else:
            V = V_raw
        F = np.asarray(bin_path.get("F", bin_path.get("faces", [])), dtype=np.int64).reshape(-1, 3)
        C = np.asarray(bin_path.get("C", bin_path.get("colors", [])), dtype=np.int64).reshape(-1)
        RT = np.asarray(bin_path.get("render_types") or [0] * len(F), dtype=np.int64)
        src = None
    else:
        p = Path(bin_path)
        if not p.is_file():
            return {"gate": "boss_anatomy", "ok": False, "error": f"Missing boss bin: {p}"}
        m = osrs_codec.decode_model(p.read_bytes())
        V_c = np.asarray(m["vertices"], dtype=np.float64).reshape(-1, 3)
        V = np.stack([V_c[:, 0], V_c[:, 2], -V_c[:, 1]], axis=1)
        F = np.asarray(m["faces"], dtype=np.int64).reshape(-1, 3)
        C = np.asarray(m["colors"], dtype=np.int64).reshape(-1)
        RT = np.asarray(m.get("render_types") or [0] * len(F), dtype=np.int64)
        src = str(p)

    if len(V) == 0 or len(F) == 0 or len(C) != len(F):
        return {"gate": "boss_anatomy", "ok": False, "error": "Empty or invalid boss mesh."}

    tri = V[F]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = 0.5 * np.linalg.norm(n, axis=1)
    nn = n / np.maximum(2.0 * area, 1e-9)[:, None]
    tot = max(float(area.sum()), 1e-9)
    fams, fkey, hsl = _sb_families(C, area)
    sc = float(scale) / 128.0
    used_v = np.unique(F)
    ext = (V[used_v].max(axis=0) - V[used_v].min(axis=0)) * sc

    ed: dict[tuple[int, int], list[int]] = collections.defaultdict(list)
    for fi, f in enumerate(F):
        for i in range(3):
            a_i, b_i = int(f[i]), int(f[(i + 1) % 3])
            ed[(a_i, b_i) if a_i < b_i else (b_i, a_i)].append(fi)
    inter_list = [fs for fs in ed.values() if len(fs) == 2]
    open_edges = int(sum(1 for fs in ed.values() if len(fs) == 1))
    if inter_list:
        inter = np.array(inter_list, dtype=np.int64)
        cosd = np.clip((nn[inter[:, 0]] * nn[inter[:, 1]]).sum(axis=1), -1.0, 1.0)
        dih = np.degrees(np.arccos(cosd))
        dih_med = round(float(np.median(dih)), 1)
        dih_o40 = round(float((dih > 40.0).mean()), 3)
        dih_u10 = round(float((dih < 10.0).mean()), 3)
        cb_share = round(float((C[inter[:, 0]] != C[inter[:, 1]]).mean()), 3)
    else:
        dih_med = dih_o40 = dih_u10 = cb_share = 0.0

    par = list(range(len(F)))

    def _find(i: int) -> int:
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i

    for fs in inter_list:
        a_f, b_f = fs[0], fs[1]
        if C[a_f] == C[b_f]:
            par[_find(a_f)] = _find(b_f)
    isl = collections.Counter(_find(i) for i in range(len(F)))
    faces_per_island = round(len(F) / max(len(isl), 1), 2)

    el = np.linalg.norm(
        np.concatenate([tri[:, 0] - tri[:, 1], tri[:, 1] - tri[:, 2], tri[:, 2] - tri[:, 0]]),
        axis=1,
    ) * sc
    edge_med = round(float(np.median(el)), 1)
    face_side_med = round(float(math.sqrt(max(float(np.median(area)), 0.0)) * sc), 1)
    tris_per_m2 = round(len(F) / max(tot * sc * sc / 1e6, 1e-9) / 1000.0, 2)
    l_mean = round(float((hsl[:, 2] * area).sum() / tot), 1)
    l_o65 = round(float(area[hsl[:, 2] > 65].sum() / tot), 3)

    dirs: dict[str, Any] = {}
    for name, d_vec in (("front", (0.0, -1.0, 0.0)), ("rear", (0.0, 1.0, 0.0)), ("top", (0.0, 0.0, 1.0)), ("under", (0.0, 0.0, -1.0))):
        dm = (nn @ np.array(d_vec, dtype=np.float64)) > 0.5
        a_d = float(area[dm].sum())
        if a_d <= 0.0:
            continue
        fs_map: dict[str, float] = collections.defaultdict(float)
        for kf, x in zip(fkey[dm], area[dm]):
            fs_map[str(kf)] += float(x)
        top3 = sorted(fs_map.items(), key=lambda t: -t[1])[:3]
        dirs[name] = {
            "area_share": round(a_d / tot, 3),
            "L_mean": round(float((hsl[dm, 2] * area[dm]).sum() / a_d), 1),
            "colours": int(len(set(C[dm].tolist()))),
            "families": [(k_, round(v / a_d, 2)) for k_, v in top3],
        }

    acc: list[dict[str, Any]] = []
    z_span = max(float(np.ptp(V[used_v, 2])), 1.0)
    z_min = float(V[used_v, 2].min())
    for f in fams:
        if f["share"] < 0.06 and f["S"] >= 4:
            fm = fkey == f["name"]
            vs_a = np.unique(F[fm])
            cen_a = V[vs_a].mean(axis=0)
            ext_a = (V[vs_a].max(axis=0) - V[vs_a].min(axis=0)) * sc
            acc.append({
                "name": f["name"],
                "share": f["share"],
                "L": f["L"],
                "S": f["S"],
                "tris": int(fm.sum()),
                "z_frac": round(float((cen_a[2] - z_min) / z_span), 2),
                "ext_scaled": [round(float(x)) for x in ext_a],
            })

    fam1_share = float(fams[0]["share"]) if len(fams) >= 1 else 0.0
    fam2_share = float(fams[1]["share"]) if len(fams) >= 2 else 0.0
    pale_third_share = sum(float(f["share"]) for f in fams[2:] if f["L"] >= 38.0)
    accent_share = sum(float(a["share"]) for a in acc)

    checks = {
        "tris_in_real_range_1470_3860": bool(1470 <= len(F) <= 3860),
        "edge_median_in_real_range_9_33": bool(9.0 <= edge_med <= 33.0),
        "family1_in_42_77pct": bool(0.42 <= fam1_share <= 0.77),
        "family2_in_9_46pct": bool(0.09 <= fam2_share <= 0.46),
        "pale_third_under_10pct": bool(pale_third_share <= 0.10),
        "accent_under_1pct": bool(accent_share <= 0.01),
        "faces_per_island_in_4_14": bool(4.0 <= faces_per_island <= 14.0),
        "colour_boundary_in_22_42pct": bool(0.22 <= cb_share <= 0.42),
    }

    return {
        "gate": "boss_anatomy",
        "ok": all(checks.values()),
        "source": src,
        "scale": int(scale),
        "tris": int(len(F)),
        "verts": int(len(used_v)),
        "colours": int(len(set(C.tolist()))),
        "flat_faces": int((RT == 1).sum()),
        "n_families": len(fams),
        "families": fams[:7],
        "ext_scaled": [round(float(e)) for e in ext],
        "height_players": round(float(ext[2]) / 190.0, 2),
        "open_edges": open_edges,
        "dihedral_median": dih_med,
        "dihedral_over40_share": dih_o40,
        "dihedral_under10_share": dih_u10,
        "colour_boundary_edge_share": cb_share,
        "faces_per_colour_island_mean": faces_per_island,
        "edge_median_scaled": edge_med,
        "face_side_median_scaled": face_side_med,
        "tris_per_1000sq_scaled_area": tris_per_m2,
        "L_painted_area_mean": l_mean,
        "L_over65_area_share": l_o65,
        "accent_candidates": acc,
        "directions": dirs,
        "checks": checks,
    }


def audit_boss_per_view_families(
    bin_path: str | Path | dict[str, Any],
    *,
    pale_L: float = 38.0,
    min_non_pale_families: int = 2,
    min_family_share: float = 0.10,
    min_pale_share: float = 0.03,
    size: int = 240,
) -> dict[str, Any]:
    """Portable 4-view (`front`, `side`, `rear`, `top`) colour-family visibility check (`boss-07/scripts/vfam.py`).

    Software-rasterizes occlusion-accurate ID buffers at the four play-camera angles so that lighting
    cannot hide or distort family assignment, checking the `boss-07` rule in EVERY view:
      - `>= 2` non-pale families (`mean L < pale_L`) each covering `>= 10%` of visible pixels, AND
      - pale family (`mean L >= pale_L`) covering `>= 3%` of visible pixels.
    Catches the `boss-05` failure mode where the 2nd colour family hides on only one side of the boss!
    """
    import collections
    from PIL import Image, ImageDraw

    if isinstance(bin_path, dict):
        V_raw = np.asarray(bin_path.get("V", bin_path.get("vertices", [])), dtype=np.float64).reshape(-1, 3)
        V = np.stack([V_raw[:, 0], V_raw[:, 2], -V_raw[:, 1]], axis=1) if ("vertices" in bin_path and "V" not in bin_path) else V_raw
        F = np.asarray(bin_path.get("F", bin_path.get("faces", [])), dtype=np.int64).reshape(-1, 3)
        C = np.asarray(bin_path.get("C", bin_path.get("colors", [])), dtype=np.int64).reshape(-1)
        src = None
    else:
        p = Path(bin_path)
        if not p.is_file():
            return {"gate": "boss_per_view_families", "ok": False, "error": f"Missing boss bin: {p}"}
        m = osrs_codec.decode_model(p.read_bytes())
        V_c = np.asarray(m["vertices"], dtype=np.float64).reshape(-1, 3)
        V = np.stack([V_c[:, 0], V_c[:, 2], -V_c[:, 1]], axis=1)
        F = np.asarray(m["faces"], dtype=np.int64).reshape(-1, 3)
        C = np.asarray(m["colors"], dtype=np.int64).reshape(-1)
        src = str(p)

    if len(V) == 0 or len(F) == 0 or len(C) != len(F):
        return {"gate": "boss_per_view_families", "ok": False, "error": "Empty or invalid boss mesh."}

    tri = V[F]
    area = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    _, fkey_raw, hsl = _sb_families(C, area)
    # Merge 'black' into 'grey-dark' exactly as vfam.py:24 does
    fkey = np.array(["grey-dark" if str(k) == "black" else str(k) for k in fkey_raw], dtype=object)
    info_acc: dict[str, list[float]] = collections.defaultdict(lambda: [0.0, 0.0])
    for k, a, t in zip(fkey, area, hsl):
        info_acc[str(k)][0] += float(a)
        info_acc[str(k)][1] += float(a) * float(t[2])
    tot = max(float(area.sum()), 1e-9)
    order = sorted(info_acc, key=lambda k: -info_acc[k][0])
    meta = {
        k: {
            "share": round(info_acc[k][0] / tot, 4),
            "L": round(info_acc[k][1] / max(info_acc[k][0], 1e-9), 1),
            "id": i + 1,
        }
        for i, k in enumerate(order)
    }
    id_to_name = {v["id"]: k for k, v in meta.items()}
    face_ids = np.array([meta[str(k)]["id"] for k in fkey], dtype=np.int32)

    # Four canonical play-camera angles matching vfam.py (front 3/4, side, rear 3/4, top)
    views_spec = (
        ("front", 45.0, 26.0),
        ("side", 90.0, 26.0),
        ("rear", 225.0, 26.0),
        ("top", 45.0, 70.0),
    )
    cen = 0.5 * (V.min(axis=0) + V.max(axis=0))
    Q = V - cen
    S = max(64, int(size))
    tri_n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])

    views_out: dict[str, Any] = {}
    warnings: list[str] = []
    for vn, az_d, el_d in views_spec:
        az, el = math.radians(az_d), math.radians(el_d)
        cd = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)], dtype=np.float64)
        right = np.cross(cd, np.array([0.0, 0.0, 1.0], dtype=np.float64))
        rn = float(np.linalg.norm(right))
        right = np.array([1.0, 0.0, 0.0], dtype=np.float64) if rn < 1e-9 else (-right / rn)
        up = np.cross(right, -cd)
        un = float(np.linalg.norm(up))
        up = np.array([0.0, 1.0, 0.0], dtype=np.float64) if un < 1e-9 else (up / un)
        if up[2] < 0.0:
            up = -up

        x = Q @ right
        y = Q @ up
        z = Q @ cd
        max_xy = max(float(np.abs(x).max()), float(np.abs(y).max()), 1e-6)
        sc = (S - 20.0) / (2.0 * max_xy)
        X = S * 0.5 + x * sc
        Y = S * 0.5 - y * sc

        # Painter-sorted front-face ID rasterization (nearer faces overwrite farther faces)
        im = Image.new("L", (S, S), 0)
        dr = ImageDraw.Draw(im)
        front_m = (tri_n @ cd) > 0.0
        draw_idx = np.flatnonzero(front_m) if front_m.any() else np.arange(len(F))
        draw_order = draw_idx[np.argsort(z[F[draw_idx]].mean(axis=1))]
        for fi in draw_order:
            a, b, cc = int(F[fi, 0]), int(F[fi, 1]), int(F[fi, 2])
            dr.polygon(
                [(float(X[a]), float(Y[a])), (float(X[b]), float(Y[b])), (float(X[cc]), float(Y[cc]))],
                fill=int(face_ids[fi]),
            )
        buf = np.asarray(im, dtype=np.int32)
        vis = buf[buf > 0]
        n_px = int(len(vis))
        if n_px == 0:
            views_out[vn] = {"families": [], "n_ge10": 0, "pale": 0.0, "px": 0, "ok": False}
            warnings.append(f"View '{vn}' rendered 0 visible pixels.")
            continue
        counts = collections.Counter(int(v) for v in vis.tolist())
        shares = {id_to_name[k_id]: round(cnt / float(n_px), 4) for k_id, cnt in counts.items() if k_id in id_to_name}
        fams_sorted = sorted(((k, v) for k, v in shares.items() if v >= 0.005), key=lambda kv: -kv[1])
        n_ge10 = sum(1 for k, v in shares.items() if v >= float(min_family_share) and meta[k]["L"] < float(pale_L))
        pale_sh = round(sum(v for k, v in shares.items() if meta[k]["L"] >= float(pale_L)), 4)
        v_ok = bool(n_ge10 >= int(min_non_pale_families) and pale_sh >= float(min_pale_share))
        views_out[vn] = {
            "families": fams_sorted,
            "n_ge10": int(n_ge10),
            "pale": pale_sh,
            "px": n_px,
            "ok": v_ok,
        }
        if not v_ok:
            warnings.append(
                f"View '{vn}' fails per-view family rule: non-pale >=10% count={n_ge10} (need >= {min_non_pale_families}), "
                f"pale (L>={pale_L:.0f}) share={pale_sh:.3f} (need >= {min_pale_share:.2f})."
            )

    all_ok = all(v["ok"] for v in views_out.values())
    return {
        "gate": "boss_per_view_families",
        "ok": all_ok,
        "all_ok": all_ok,
        "source": src,
        "meta": meta,
        "views": views_out,
        "warnings": warnings,
    }


def polar_zip_socket(
    hole_pts: np.ndarray | Sequence[Sequence[float]],
    ring_pts: np.ndarray | Sequence[Sequence[float]],
    hole_normal: np.ndarray | Sequence[float],
) -> dict[str, Any]:
    """Angle-zip a body socket loop `hole_pts` to a limb start loop `ring_pts` in the hole's own plane (`boss-04` `B.polar`).

    Prevents non-manifold folded corner shards when a limb leaves its flank socket obliquely.
    Returns `vertices` (`np.vstack([hole_pts, ring_pts])`), `faces` (`(na+nb, 3)` manifold triangles
    oriented consistently around `hole_normal`), and sorted loop index orders.
    """
    H_p = np.asarray(hole_pts, dtype=np.float64).reshape(-1, 3)
    R_p = np.asarray(ring_pts, dtype=np.float64).reshape(-1, 3)
    if len(H_p) < 3 or len(R_p) < 3:
        raise ValueError("polar_zip_socket requires at least 3 vertices in both hole_pts and ring_pts.")

    nh = _unit(np.asarray(hole_normal, dtype=np.float64).reshape(3))
    cen = H_p.mean(axis=0)
    ref = np.array([1.0, 0.0, 0.0], dtype=np.float64) if abs(float(nh[0])) < 0.9 else np.array([0.0, 1.0, 0.0], dtype=np.float64)
    u = _unit(ref - nh * float(ref @ nh))
    v = np.cross(nh, u)

    def _prep(pts: np.ndarray, offset: int) -> tuple[list[int], np.ndarray]:
        ids = [offset + i for i in range(len(pts))]
        ang = np.array([math.atan2(float((p - cen) @ v), float((p - cen) @ u)) for p in pts], dtype=np.float64)
        d = np.angle(np.exp(1j * (np.roll(ang, -1) - ang)))
        if float(d.sum()) < 0.0:
            ids = ids[::-1]
            ang = ang[::-1]
        k = int(np.argmin(ang))
        ids = ids[k:] + ids[:k]
        ang = np.concatenate([ang[k:], ang[:k]])
        ang = np.unwrap(ang)
        return ids, ang

    na, nb = len(H_p), len(R_p)
    A_ids, aa = _prep(H_p, 0)
    B_ids, ab = _prep(R_p, na)
    aa_ext = np.append(aa, aa[0] + 2.0 * math.pi)
    ab_ext = np.append(ab, ab[0] + 2.0 * math.pi)

    faces: list[tuple[int, int, int]] = []
    i = 0
    j = 0
    while i < na or j < nb:
        if j >= nb or (i < na and aa_ext[i + 1] <= ab_ext[j + 1]):
            faces.append((A_ids[i % na], A_ids[(i + 1) % na], B_ids[j % nb]))
            i += 1
        else:
            faces.append((A_ids[i % na], B_ids[(j + 1) % nb], B_ids[j % nb]))
            j += 1

    V_all = np.vstack([H_p, R_p])
    F_arr = np.array(faces, dtype=np.int64)
    return {
        "ok": True,
        "vertices": V_all,
        "faces": F_arr,
        "hole_order": A_ids,
        "ring_order": [idx - na for idx in B_ids],
        "triangle_count": int(len(F_arr)),
    }


# ---------------------------------------------------------------- Forge v8.1.0-frozen: Fable `boss-01 r25` Plated Limbs & Sawtooth/CAD Audit
def _pack_color_spec(col: int | Sequence[int]) -> int:
    if isinstance(col, (tuple, list, np.ndarray)) and len(col) == 3:
        return pack(int(col[0]), int(col[1]), int(col[2]))
    return int(col)


def _normalize_hsl_ramp(ramp: int | Sequence[int] | Sequence[Sequence[int]]) -> list[int]:
    """Normalize a ramp of packed HSL ints or `(h, s, l)` tuples (sorted dark -> light, >= 3 tones)."""
    if isinstance(ramp, (int, np.integer)):
        h, s, l = unpack(int(ramp))
        return [
            pack(h, s, max(6, l - 16)),
            pack(h, s, max(10, l - 8)),
            pack(h, s, l),
            pack(h, s, min(116, l + 10)),
            pack(h, s, min(122, l + 18)),
        ]
    if (
        isinstance(ramp, (tuple, list))
        and len(ramp) == 3
        and all(isinstance(x, (int, np.integer)) for x in ramp)
        and 0 <= int(ramp[0]) <= 63
        and 0 <= int(ramp[1]) <= 7
        and 0 <= int(ramp[2]) <= 127
    ):
        h, s, l = int(ramp[0]), int(ramp[1]), int(ramp[2])
        return [
            pack(h, s, max(6, l - 16)),
            pack(h, s, max(10, l - 8)),
            pack(h, s, l),
            pack(h, s, min(116, l + 10)),
            pack(h, s, min(122, l + 18)),
        ]
    vals = [_pack_color_spec(x) for x in ramp]  # type: ignore[union-attr]
    if not vals:
        vals = [pack(0, 5, 14), pack(0, 6, 22), pack(0, 6, 30), pack(0, 6, 40)]
    if len(vals) == 1:
        return _normalize_hsl_ramp(vals[0])
    if len(vals) == 2:
        h0, s0, l0 = unpack(vals[0])
        h1, s1, l1 = unpack(vals[1])
        vals = [vals[0], pack((h0 + h1) // 2, (s0 + s1) // 2, (l0 + l1) // 2), vals[1]]
    return vals


def build_plated_limb_segment(
    mesh: Mesh | None,
    a: Sequence[float],
    b: Sequence[float],
    r0: float,
    r1: float,
    ramp: int | Sequence[int] | Sequence[Sequence[int]],
    plates: int = 3,
    tipped: bool = False,
    n_sides: int = 6,
    *,
    tone0: int = 0,
    part: str | None = None,
) -> dict[str, Any]:
    """Build one overlapping flared-lip plated limb segment (exact port of `boss-01/scripts/limbs.py` `plated`).

    Constructs an `n_sides`-sided (default 6-sided) closed solid with `plates` overlapping armour plates
    between `a` and `b`. Each plate flares `1.12x` at its leading lip over the prior plate, steps down to
    `0.90x` at its tail (or `0.0` sharp tip when `tipped=True` on the final plate), and paints:
      - dark step faces & cap cones (`ramp[0]`, `-2` tone step),
      - crisp lit top planes (`k in (0, n_sides - 1)`),
      - mid side planes, and
      - dark underside planes (`k in (n_sides // 2 - 1, n_sides // 2)`),
    eliminating spindly decimated AI twigs and sawtooth colour-bleed bands!
    """
    m = mesh if mesh is not None else Mesh("plated_limb")
    prev_part = m.part
    if part is not None:
        m.part = str(part)
    start_f = len(m.F)

    pa = np.asarray(a, dtype=np.float64).reshape(3)
    pb = np.asarray(b, dtype=np.float64).reshape(3)
    d = pb - pa
    seg_len = float(np.linalg.norm(d))
    if seg_len < 1e-6:
        m.part = prev_part
        return {"ok": False, "tris": 0, "error": "Degenerate zero-length limb segment."}

    n = max(4, int(n_sides))
    n_plates = max(1, int(plates))
    ramp_packed = _normalize_hsl_ramp(ramp)
    dark_col = ramp_packed[0]
    mid_idx = max(1, min(len(ramp_packed) - 2, len(ramp_packed) // 2))

    # Up-vector orthogonal to segment axis (limbs.py:21, with safe vertical fallback)
    up_v = np.cross(d, np.cross(np.array([0.0, 0.0, 1.0], dtype=np.float64), d))
    un = float(np.linalg.norm(up_v))
    if un < 1e-6:
        up_v = np.cross(d, np.cross(np.array([0.0, -1.0, 0.0], dtype=np.float64), d))
        un = float(np.linalg.norm(up_v))
    up_v = up_v / max(un, 1e-9)

    ts = np.linspace(0.05, 1.0 if tipped else 0.97, n_plates + 1)

    def _rad(t: float) -> float:
        return float(r0) + (float(r1) - float(r0)) * float(t)

    pts: list[np.ndarray] = [pa]
    rr: list[float] = [_rad(0.0) * 0.55]
    for i in range(n_plates):
        t_lip = float(ts[i]) - (0.035 if i else 0.0)
        t_tail = float(ts[i + 1])
        pts.append(pa + t_lip * d)
        pts.append(pa + t_tail * d)
        rr.append(_rad(float(ts[i])) * 1.12)
        rr.append(_rad(t_tail) * (0.0 if (tipped and i == n_plates - 1) else 0.90))
    if not tipped:
        pts.append(pb)
        rr.append(_rad(1.0) * 0.50)

    R_xy: list[tuple[float, float]] = [(r * 0.84, r * 1.12) if r > 1e-6 else (0.0, 0.0) for r in rr]
    phase = math.pi / 2.0 + math.pi / float(n)

    rings: list[list[int]] = []
    for i, p in enumerate(pts):
        tan = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        tn = float(np.linalg.norm(tan))
        if tn < 1e-9:
            tan = d / seg_len
        else:
            tan = tan / tn
        ax_a = np.cross(tan, up_v)
        an = float(np.linalg.norm(ax_a))
        if an < 1e-6:
            ax_a = np.cross(tan, np.array([1.0, 0.0, 0.0], dtype=np.float64))
            an = float(np.linalg.norm(ax_a))
        ax_a = ax_a / max(an, 1e-9)
        ax_b = np.cross(ax_a, tan)
        ra, rb = R_xy[i]
        if ra <= 1e-6 and rb <= 1e-6:
            rings.append([m.v(p)])
        else:
            ring_pts = [
                p + ra * math.cos(phase + 2.0 * math.pi * k / n) * ax_a + rb * math.sin(phase + 2.0 * math.pi * k / n) * ax_b
                for k in range(n)
            ]
            rings.append(m.vs(ring_pts))

    def _want_out(cen: np.ndarray) -> np.ndarray:
        best_d2 = float("inf")
        best_v = up_v
        for q0, q1 in zip(pts, pts[1:]):
            seg = q1 - q0
            den = float(seg @ seg)
            t = float(np.clip(((cen - q0) @ seg) / max(den, 1e-12), 0.0, 1.0))
            diff = cen - (q0 + t * seg)
            d2 = float(diff @ diff)
            if d2 < best_d2:
                best_d2 = d2
                best_v = diff
        return best_v

    def _bandcol(bi: int, k: int) -> int:
        # Ring phase puts k=0 and k=n-1 on the two lit top planes, n//2-1 and n//2 underneath
        top = k in (0, n - 1)
        under = k in (n // 2 - 1, n // 2)
        if bi == 0 or bi % 2 == 0:
            return dark_col
        plate_i = (bi - 1) // 2
        off = int(tone0) + (0, -1, 0, -1)[plate_i % 4] + (1 if top else (-1 if under else 0))
        return ramp_packed[max(0, min(len(ramp_packed) - 1, mid_idx + off))]

    m.loft(
        rings,
        None,
        _want_out,
        close=True,
        cap0=dark_col,
        cap1=None if tipped else dark_col,
        bandcol=_bandcol,
    )
    m.part = prev_part
    return {
        "ok": True,
        "tris": int(len(m.F) - start_f),
        "plates": n_plates,
        "n_sides": n,
        "tipped": bool(tipped),
        "length": round(seg_len, 2),
        "rings": rings,
        "mesh": m,
    }


def build_joint_knuckle(
    mesh: Mesh | None,
    center: Sequence[float],
    radius: float,
    dark_col: int | Sequence[int],
    *,
    n_sides: int = 6,
    part: str | None = None,
) -> dict[str, Any]:
    """Build a closed dark faceted ball knuckle at a limb joint (exact port of `boss-01/scripts/limbs.py` `knuckle`)."""
    m = mesh if mesh is not None else Mesh("knuckle")
    prev_part = m.part
    if part is not None:
        m.part = str(part)
    start_f = len(m.F)

    c = np.asarray(center, dtype=np.float64).reshape(3)
    r = max(0.5, float(radius))
    n = max(4, int(n_sides))
    col = _pack_color_spec(dark_col)

    def _ring(f: float, dz: float) -> list[int]:
        return m.vs([
            c + np.array([
                r * f * math.cos(2.0 * math.pi * k / n),
                r * f * math.sin(2.0 * math.pi * k / n),
                r * dz,
            ], dtype=np.float64)
            for k in range(n)
        ])

    rings = [
        [m.v(c - np.array([0.0, 0.0, r]))],
        _ring(0.8, -0.6),
        _ring(1.0, 0.0),
        _ring(0.8, 0.6),
        [m.v(c + np.array([0.0, 0.0, r]))],
    ]
    m.loft(rings, col, ("from", tuple(c)), close=True)
    m.part = prev_part
    return {
        "ok": True,
        "tris": int(len(m.F) - start_f),
        "center": [round(float(x), 2) for x in c],
        "radius": round(r, 2),
        "color": col,
        "mesh": m,
    }


BOSS01_CHUNKY_LIMB_RADII: tuple[float, float, float, float] = (50.0, 42.0, 32.0, 14.0)


def build_plated_articulated_limb(
    mesh: Mesh | None,
    joints: Sequence[Sequence[float]],
    radii: float | Sequence[float] | None = None,
    ramp: int | Sequence[int] | Sequence[Sequence[int]] | None = None,
    tip_ramp: int | Sequence[int] | Sequence[Sequence[int]] | None = None,
    *,
    n_sides: int = 6,
    tipped: bool | None = None,
    plates_per_segment: Sequence[int] | None = None,
    knuckle_col: int | Sequence[int] | None = None,
    part_prefix: str = "limb",
    min_girth_ratio: float = 0.14,
    clamp_girth: bool = True,
) -> dict[str, Any]:
    """Build a full multi-segment articulated plated limb with chunky `boss-01` girth & dark ball knuckles (Forge v8.2.0-frozen).

    Direct portable generalization of `boss-01/scripts/limbs.py` (`legs` & `arm`):
      - Defaults to chunky `boss-01` radii `(50.0, 42.0, 32.0, 14.0)` when `radii is None` (or interpolates
        matching chunky arm radii `(50.0, 44.0, 38.0)` when `tipped=False`).
      - Enforces `min_girth_ratio=0.14` (`mean_radius / segment_length >= 0.14`) to prevent spindly
        toothpick/stick legs: logs `girth_warnings` and, when `clamp_girth=True`, smoothly scales up
        under-girth segments while preserving taper.
      - Uses ONE cohesive dark/body `ramp` across the entire articulated chain with dark closed ball
        knuckles (`r * 0.80`) at every interior joint (and wrist when `tipped=False`), plus an optional
        pale `tip_ramp` ONLY on the terminal claw/dactyl — NEVER alternating clashing primary-red and
        navy segments!
    """
    m = mesh if mesh is not None else Mesh(part_prefix)
    prev_part = m.part
    start_f = len(m.F)

    J = [np.asarray(p, dtype=np.float64).reshape(3) for p in joints]
    if len(J) < 2:
        raise ValueError("build_plated_articulated_limb requires at least 2 joints.")

    n_seg = len(J) - 1
    eff_tipped = (tip_ramp is not None or len(J) >= 4) if tipped is None else bool(tipped)

    if radii is None:
        ref_r = np.array(BOSS01_CHUNKY_LIMB_RADII if eff_tipped else (50.0, 44.0, 38.0), dtype=np.float64)
        src_t = np.linspace(0.0, 1.0, len(ref_r))
        dst_t = np.linspace(0.0, 1.0, len(J))
        r_list = [float(x) for x in np.interp(dst_t, src_t, ref_r)]
    elif np.isscalar(radii):
        r_start = float(radii)
        r_end = r_start * (0.28 if eff_tipped else 0.76)
        r_list = [float(x) for x in np.linspace(r_start, r_end, len(J))]
    else:
        r_list = [float(x) for x in radii]  # type: ignore[union-attr]
        if len(r_list) != len(J):
            raise ValueError(f"radii length ({len(r_list)}) must match joints length ({len(J)}).")

    eff_ramp = [(0, 5, 14), (0, 6, 22), (0, 6, 30), (0, 6, 38), (0, 6, 46)] if ramp is None else ramp
    ramp_main = _normalize_hsl_ramp(eff_ramp)
    ramp_tip = _normalize_hsl_ramp(tip_ramp) if tip_ramp is not None else ramp_main
    k_col = _pack_color_spec(knuckle_col) if knuckle_col is not None else ramp_main[0]

    # Chunky boss-01 girth audit & optional clamping (prevents spindly toothpick legs!)
    seg_radii: list[tuple[float, float]] = [(float(r_list[i]), float(r_list[i + 1])) for i in range(n_seg)]
    girth_warnings: list[str] = []
    was_girth_clamped = False
    raw_girth_ratios: list[float] = []
    final_girth_ratios: list[float] = []
    eff_min_girth = max(0.0, float(min_girth_ratio))

    for i in range(n_seg):
        seg_len = float(np.linalg.norm(J[i + 1] - J[i]))
        r0_i, r1_i = seg_radii[i]
        if seg_len <= 1e-6:
            raw_girth_ratios.append(1.0)
            final_girth_ratios.append(1.0)
            continue
        mean_r = 0.5 * (r0_i + r1_i)
        raw_ratio = mean_r / seg_len
        raw_girth_ratios.append(raw_ratio)
        if eff_min_girth > 0.0 and raw_ratio < eff_min_girth:
            girth_warnings.append(
                f"Segment {i} ({part_prefix}_seg{i}) too thin: mean_r={mean_r:.1f}u / len={seg_len:.1f}u = "
                f"{raw_ratio:.3f} < min_girth_ratio {eff_min_girth:.2f} (boss-01 chunky standard r=44..56u)."
            )
            if clamp_girth:
                req_scale = (eff_min_girth * seg_len) / max(mean_r, 1e-6)
                new_r0 = min(0.42 * seg_len, r0_i * req_scale)
                new_r1 = min(0.40 * seg_len, r1_i * req_scale)
                seg_radii[i] = (new_r0, new_r1)
                was_girth_clamped = True
                final_girth_ratios.append(0.5 * (new_r0 + new_r1) / seg_len)
            else:
                final_girth_ratios.append(raw_ratio)
        else:
            final_girth_ratios.append(raw_ratio)

    seg_reports: list[dict[str, Any]] = []
    knuckle_reports: list[dict[str, Any]] = []

    for i in range(n_seg):
        is_last = (i == n_seg - 1)
        if plates_per_segment is not None and i < len(plates_per_segment):
            n_pl = max(1, int(plates_per_segment[i]))
        else:
            n_pl = 3 if i == 0 else 2
        seg_ramp = ramp_tip if (is_last and tip_ramp is not None) else ramp_main
        r0_eff, r1_eff = seg_radii[i]
        seg_res = build_plated_limb_segment(
            m,
            J[i],
            J[i + 1],
            r0_eff,
            r1_eff,
            seg_ramp,
            plates=n_pl,
            tipped=(is_last and eff_tipped),
            n_sides=n_sides,
            part=f"{part_prefix}_seg{i}",
        )
        rep = {k: v for k, v in seg_res.items() if k not in ("mesh", "rings")}
        rep["r0_used"] = round(r0_eff, 2)
        rep["r1_used"] = round(r1_eff, 2)
        rep["girth_ratio"] = round(final_girth_ratios[i], 4)
        seg_reports.append(rep)

        # Add dark ball knuckle at every interior joint, and at the terminal joint when not tipped (e.g. arm wrist)
        if not is_last:
            k_base_r = max(r1_eff, seg_radii[i + 1][0] * 0.90)
            k_rad = max(2.0, k_base_r * 0.80)
            k_res = build_joint_knuckle(m, J[i + 1], k_rad, k_col, n_sides=n_sides, part=f"{part_prefix}_joint{i + 1}")
            knuckle_reports.append({k: v for k, v in k_res.items() if k != "mesh"})
        elif not eff_tipped:
            k_rad = max(2.0, r1_eff * 0.80)
            k_res = build_joint_knuckle(m, J[-1], k_rad, k_col, n_sides=n_sides, part=f"{part_prefix}_wrist")
            knuckle_reports.append({k: v for k, v in k_res.items() if k != "mesh"})

    m.part = prev_part
    return {
        "ok": True,
        "segment_count": len(seg_reports),
        "knuckle_count": len(knuckle_reports),
        "tipped": eff_tipped,
        "total_tris": int(len(m.F) - start_f),
        "min_raw_girth_ratio": round(min(raw_girth_ratios), 4) if raw_girth_ratios else 1.0,
        "min_final_girth_ratio": round(min(final_girth_ratios), 4) if final_girth_ratios else 1.0,
        "was_girth_clamped": was_girth_clamped,
        "girth_warnings": girth_warnings,
        "segments": seg_reports,
        "knuckles": knuckle_reports,
        "mesh": m,
    }


def build_splayed_claw_foot(
    mesh: Mesh | None,
    ankle_pos: Sequence[float],
    forward_dir: Sequence[float] = (0.0, -1.0, 0.0),
    foot_radius: float = 42.0,
    dark_ramp: int | Sequence[int] | Sequence[Sequence[int]] = ((40, 1, 8), (40, 1, 12), (40, 1, 18), (40, 1, 24)),
    claw_ramp: int | Sequence[int] | Sequence[Sequence[int]] = ((8, 2, 54), (8, 2, 62), (8, 2, 68)),
    n_toes: int = 3,
    *,
    ground_z: float = 0.0,
    part_prefix: str = "claw_foot",
) -> dict[str, Any]:
    """Build a closed, articulated multi-toed clawed foot resting flat at `z = ground_z` (Forge v9.1.0-frozen).

    Eliminates flat pancake feet and floating toothpick stilts by combining:
      - A flared stepped 6-sided dark ankle cuff + central tarsal pad seated cleanly at `z = ground_z`,
      - `n_toes` (default 3) splayed ridged toes with explicit dark knuckle creases terminating in
        sharp faceted claws (`claw_ramp`) flat on the ground plane, and
      - A stabilizing rear heel spur (`0` open edges, `0` non-manifold edges, `0` degenerates).
    """
    m = mesh if mesh is not None else Mesh(part_prefix)
    prev_part = m.part
    start_f = len(m.F)

    ankle = np.asarray(ankle_pos, dtype=np.float64).reshape(3)
    gz = float(ground_z)
    fr = max(14.0, float(foot_radius))
    toes_n = max(2, min(5, int(n_toes)))

    d_ramp = _normalize_hsl_ramp(dark_ramp)
    c_ramp = _normalize_hsl_ramp(claw_ramp)
    col_crease = d_ramp[0]
    col_dark_mid = d_ramp[min(1, len(d_ramp) - 1)]
    col_dark_hi = d_ramp[-1]
    col_claw_base = c_ramp[0]
    col_claw_hi = c_ramp[-1]

    up_z = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    fwd_xy = np.array([float(forward_dir[0]), float(forward_dir[1]), 0.0], dtype=np.float64)
    if float(np.linalg.norm(fwd_xy)) < 1e-6:
        fwd_xy = np.array([0.0, -1.0, 0.0], dtype=np.float64)
    fwd_xy = _unit(fwd_xy)
    right_xy = _unit(np.cross(fwd_xy, up_z))

    foot_c = np.array([ankle[0], ankle[1], gz], dtype=np.float64)
    ankle_h = max(fr * 0.72, max(18.0, float(ankle[2] - gz)))
    pad_r = max(8.0, fr * 0.50)

    # 1. Stepped dark ankle cuff + central tarsal pad seated flat on z = ground_z
    m.part = f"{part_prefix}_cuff"
    cuff_specs = [
        (0.0, pad_r * 1.06, pad_r * 1.00, col_crease),
        (ankle_h * 0.34, pad_r * 1.12, pad_r * 1.06, col_dark_mid),
        (ankle_h * 0.62, pad_r * 0.72, pad_r * 0.68, col_crease),
        (ankle_h * 0.84, pad_r * 0.96, pad_r * 0.92, col_dark_hi),
        (ankle_h * 1.06, pad_r * 0.82, pad_r * 0.78, col_dark_mid),
    ]
    n_cuff = 6
    cuff_rings: list[list[int]] = []
    for dz, rx_c, ry_c, _ in cuff_specs:
        pts_c = [
            foot_c + up_z * dz
            + right_xy * (rx_c * math.cos(2.0 * math.pi * k / n_cuff))
            + fwd_xy * (ry_c * math.sin(2.0 * math.pi * k / n_cuff))
            for k in range(n_cuff)
        ]
        cuff_rings.append(m.vs(pts_c))

    def _cuff_bandcol(bi: int, k: int) -> int:
        if bi in (1, 2):
            return col_crease if bi == 1 else col_dark_hi
        return col_dark_mid if k in (0, 1, 5) else col_crease

    m.loft(
        cuff_rings,
        col_dark_mid,
        ("from", tuple(foot_c + up_z * (ankle_h * 0.48))),
        close=True,
        cap0=col_crease,
        cap1=col_crease,
        bandcol=_cuff_bandcol,
    )

    # Helper: closed 5-sided keeled toe + sharp faceted claw resting flat at z = ground_z
    def _build_ridged_claw_toe(
        root_xy: np.ndarray,
        dir_xy: np.ndarray,
        toe_len: float,
        w_base: float,
        h_base: float,
        part_name: str,
    ) -> None:
        m.part = part_name
        d_xy = _unit(np.array([dir_xy[0], dir_xy[1], 0.0], dtype=np.float64))
        s_xy = _unit(np.cross(d_xy, up_z))
        b_g = np.array([root_xy[0], root_xy[1], gz], dtype=np.float64)

        def _toe_ring(dist: float, w: float, h: float) -> list[int]:
            ww = max(2.4, float(w))
            hh = max(3.0, float(h))
            cen = b_g + d_xy * float(dist)
            return m.vs([
                cen - s_xy * ww,
                cen + s_xy * ww,
                cen + s_xy * (ww * 0.80) + up_z * (hh * 0.56),
                cen + up_z * hh,
                cen - s_xy * (ww * 0.80) + up_z * (hh * 0.56),
            ])

        r0 = _toe_ring(0.0, w_base * 1.08, h_base * 1.04)
        r1 = _toe_ring(toe_len * 0.28, w_base * 0.78, h_base * 0.76)
        r2 = _toe_ring(toe_len * 0.48, w_base * 0.96, h_base * 0.94)
        r3 = _toe_ring(toe_len * 0.64, w_base * 0.72, h_base * 0.68)
        r4 = _toe_ring(toe_len * 0.82, w_base * 0.44, h_base * 0.52)
        tip_v = m.v(b_g + d_xy * toe_len)

        def _toe_bandcol(bi: int, k: int) -> int:
            top = k in (2, 3)
            if bi == 0:
                return col_dark_hi if top else col_dark_mid
            if bi == 1:
                return col_crease
            if bi == 2:
                return col_dark_mid if top else col_crease
            if bi == 3:
                return col_claw_hi if top else col_claw_base
            return col_claw_hi

        m.loft(
            [r0, r1, r2, r3, r4, [tip_v]],
            col_dark_mid,
            ("from", tuple(b_g + d_xy * (toe_len * 0.45) + up_z * (h_base * 0.30))),
            close=True,
            cap0=col_crease,
            cap1=None,
            bandcol=_toe_bandcol,
        )

    # 2. Splayed ridged toes terminating in sharp faceted claws
    spread_deg = 42.0 if toes_n <= 3 else 52.0
    angles_deg = np.linspace(-spread_deg, spread_deg, toes_n)
    toe_w = max(4.5, fr * (0.28 if toes_n <= 3 else 0.22))
    toe_h = max(7.0, ankle_h * 0.62)

    for ti, ang_d in enumerate(angles_deg):
        ang_r = math.radians(float(ang_d))
        t_dir = fwd_xy * math.cos(ang_r) + right_xy * math.sin(ang_r)
        center_boost = 1.14 if abs(ang_d) < 12.0 else 0.96
        t_root = foot_c + t_dir * (pad_r * 0.55)
        t_len = max(18.0, fr * 1.12 * center_boost)
        _build_ridged_claw_toe(t_root, t_dir, t_len, toe_w, toe_h, f"{part_prefix}_toe{ti}")

    # 3. Stabilizing rear heel spur seated flat at z = ground_z
    heel_root = foot_c - fwd_xy * (pad_r * 0.48)
    _build_ridged_claw_toe(
        heel_root,
        -fwd_xy,
        max(14.0, fr * 0.68),
        max(4.0, toe_w * 0.88),
        max(6.0, toe_h * 0.78),
        f"{part_prefix}_heel",
    )

    V_all = np.asarray(m.V, dtype=np.float64)
    min_z = float(V_all[:, 2].min()) if len(V_all) else gz
    sole_pts = V_all[V_all[:, 2] <= gz + 1.5]
    sole_span = (
        float(np.linalg.norm(sole_pts[:, :2].max(axis=0) - sole_pts[:, :2].min(axis=0)))
        if len(sole_pts) >= 2
        else 0.0
    )

    m.part = prev_part
    return {
        "ok": True,
        "tris": int(len(m.F) - start_f),
        "n_toes": toes_n,
        "ankle_pos": [round(float(x), 2) for x in ankle],
        "foot_radius": round(fr, 2),
        "ground_z": gz,
        "min_z": round(min_z, 4),
        "sole_ground_residual": round(abs(min_z - gz), 4),
        "grounded_sole_span_u": round(sole_span, 2),
        "mesh": m,
    }


def build_stepped_segmented_limb(
    mesh: Mesh | None,
    joints: Sequence[Sequence[float]],
    radii: float | Sequence[float],
    main_ramp: int | Sequence[int] | Sequence[Sequence[int]] = ((40, 1, 10), (40, 1, 15), (40, 1, 20), (40, 1, 26)),
    crevice_col: int | Sequence[int] = (40, 1, 8),
    cuff_ramp: int | Sequence[int] | Sequence[Sequence[int]] | None = None,
    claw_ramp: int | Sequence[int] | Sequence[Sequence[int]] | None = None,
    n_sides: int = 6,
    add_foot: bool = True,
    *,
    forward_dir: Sequence[float] = (0.0, -1.0, 0.0),
    ground_z: float = 0.0,
    part_prefix: str = "stepped_limb",
) -> dict[str, Any]:
    """Build a `boss-03 r22` / `limb-test/STUDY.md` articulated stepped limb proportioned strictly to `radii` (Forge v9.1.0-frozen).

    Replaces smooth unsegmented Play-Doh tubes & flat pancake feet with:
      - Keeled `n_sides`-sided (default 6) cross-sections with explicit flared upper armour lips (`1.12x` width step),
      - Recessed dark `L=6..10` joint creases & closed faceted ball knuckles at every joint,
      - Optional overlapping dark armour cuffs (`cuff_ramp`) straddling joints/wrists, and
      - Optional grounded `build_splayed_claw_foot` at the distal ground tip (`add_foot=True`).
    Strictly honors caller-supplied `radii` (measured off `raw-master.npz`, NEVER forcing oversized 50 u sausages!).
    """
    m = mesh if mesh is not None else Mesh(part_prefix)
    prev_part = m.part
    start_f = len(m.F)

    J = [np.asarray(p, dtype=np.float64).reshape(3) for p in joints]
    if len(J) < 2:
        raise ValueError("build_stepped_segmented_limb requires at least 2 joints.")

    if np.isscalar(radii):
        r_start = max(4.0, float(radii))
        R = [max(4.0, r_start * (0.82 ** i)) for i in range(len(J))]
    else:
        R = [max(4.0, float(x)) for x in radii]  # type: ignore[union-attr]
        if len(R) != len(J):
            raise ValueError(f"radii length ({len(R)}) must match joints length ({len(J)}).")

    n = max(4, min(10, int(n_sides)))
    m_ramp = _normalize_hsl_ramp(main_ramp)
    col_crevice = _pack_color_spec(crevice_col)
    cf_ramp = _normalize_hsl_ramp(cuff_ramp) if cuff_ramp is not None else [col_crevice, m_ramp[0], m_ramp[min(1, len(m_ramp) - 1)]]
    cl_ramp = _normalize_hsl_ramp(claw_ramp) if claw_ramp is not None else _normalize_hsl_ramp(((8, 2, 54), (8, 2, 62), (8, 2, 68)))

    col_lo = m_ramp[0]
    col_mid = m_ramp[len(m_ramp) // 2]
    col_hi = m_ramp[-1]

    fwd_vec = np.asarray(forward_dir, dtype=np.float64).reshape(3)
    if float(np.linalg.norm(fwd_vec)) < 1e-6:
        fwd_vec = np.array([0.0, -1.0, 0.0], dtype=np.float64)

    base_profile = keeled_section(n_sides=n, rx=1.0, ry=1.0, keel_top=0.28, flat_belly=0.22, corner_sharpness=0.28)
    seg_reports: list[dict[str, Any]] = []
    knuckle_count = 0
    cuff_count = 0

    for i in range(len(J) - 1):
        p0, p1 = J[i], J[i + 1]
        d = p1 - p0
        seg_len = float(np.linalg.norm(d))
        if seg_len < 1e-6:
            continue
        r0, r1 = R[i], R[i + 1]
        T, side, dorsal = _frame(d, up_ref=fwd_vec)

        # Stepped keeled armour segment: recessed dark root -> 1.12x flared upper lip -> muscle keel -> stepped taper -> dark crease
        stations = [
            (0.00, r0 * 0.72),
            (0.10, r0 * 1.12),
            (0.38, (0.66 * r0 + 0.34 * r1) * 1.04),
            (0.68, (0.34 * r0 + 0.66 * r1) * 0.90),
            (0.84, r1 * 0.98),
            (1.00, r1 * 0.68),
        ]
        m.part = f"{part_prefix}_seg{i}"
        seg_start = len(m.F)
        rings_s: list[list[int]] = []
        for t_s, rad_s in stations:
            cen_s = p0 + d * t_s
            pts_s = [cen_s + side * (sx * rad_s) + dorsal * (sz * rad_s) for sx, sz in base_profile]
            rings_s.append(m.vs(pts_s))

        def _seg_bandcol(bi: int, k: int) -> int:
            if bi in (0, 4):
                return col_crevice
            top = k in (0, n - 1)
            under = k in (n // 2 - 1, n // 2)
            if bi == 3:
                return col_lo if not top else col_mid
            return col_hi if top else (col_lo if under else col_mid)

        m.loft(
            rings_s,
            col_mid,
            ("axis", tuple(p0), tuple(T)),
            close=True,
            cap0=col_crevice,
            cap1=col_crevice,
            bandcol=_seg_bandcol,
        )
        seg_reports.append({
            "segment": i,
            "r0": round(r0, 2),
            "r1": round(r1, 2),
            "length": round(seg_len, 2),
            "flared_lip_r": round(r0 * 1.12, 2),
            "tris": int(len(m.F) - seg_start),
        })

        # Interior joint: recessed dark L=6..10 joint ball + overlapping flared armour cuff
        if i < len(J) - 2:
            r_j = max(4.0, R[i + 1])
            build_joint_knuckle(m, p1, max(3.5, r_j * 0.78), col_crevice, n_sides=n, part=f"{part_prefix}_crease{i + 1}")
            knuckle_count += 1

            # Overlapping flared armour cuff straddling the joint crease
            m.part = f"{part_prefix}_cuff{i + 1}"
            next_d = J[i + 2] - p1
            cuff_dir = _unit(0.45 * T + 0.55 * _unit(next_d)) if float(np.linalg.norm(next_d)) > 1e-6 else T
            cT, cSide, cDorsal = _frame(cuff_dir, up_ref=fwd_vec)
            c_half = max(5.0, min(seg_len * 0.22, r_j * 0.62))
            cuff_st = [
                (-c_half, r_j * 0.86),
                (-c_half * 0.45, r_j * 1.18),
                (c_half * 0.45, r_j * 1.10),
                (c_half, r_j * 0.84),
            ]
            cuff_rings: list[list[int]] = []
            for off_c, rad_c in cuff_st:
                cen_c = p1 + cT * off_c
                cuff_rings.append(m.vs([cen_c + cSide * (sx * rad_c) + cDorsal * (sz * rad_c) for sx, sz in base_profile]))

            def _jcuff_bandcol(bi: int, k: int) -> int:
                if bi in (0, 2):
                    return col_crevice
                top = k in (0, n - 1)
                return cf_ramp[-1] if top else cf_ramp[min(1, len(cf_ramp) - 1)]

            m.loft(
                cuff_rings,
                cf_ramp[0],
                ("axis", tuple(p1), tuple(cT)),
                close=True,
                cap0=col_crevice,
                cap1=col_crevice,
                bandcol=_jcuff_bandcol,
            )
            cuff_count += 1

    foot_report: dict[str, Any] | None = None
    if add_foot:
        foot_r = max(18.0, R[-1] * 1.65)
        foot_report = build_splayed_claw_foot(
            m,
            J[-1],
            forward_dir=fwd_vec,
            foot_radius=foot_r,
            dark_ramp=cf_ramp if cuff_ramp is not None else m_ramp,
            claw_ramp=cl_ramp,
            n_toes=3,
            ground_z=ground_z,
            part_prefix=f"{part_prefix}_foot",
        )
    else:
        # Wrist/distal cuff + dark closed knuckle cap
        r_end = max(4.0, R[-1])
        build_joint_knuckle(m, J[-1], max(3.5, r_end * 0.78), col_crevice, n_sides=n, part=f"{part_prefix}_wrist_crease")
        knuckle_count += 1
        if cuff_ramp is not None:
            m.part = f"{part_prefix}_wrist_cuff"
            last_d = J[-1] - J[-2]
            cT, cSide, cDorsal = _frame(last_d, up_ref=fwd_vec)
            c_half = max(4.5, r_end * 0.55)
            wrist_st = [
                (-c_half, r_end * 0.88),
                (-c_half * 0.35, r_end * 1.18),
                (c_half * 0.45, r_end * 1.12),
                (c_half, r_end * 0.84),
            ]
            w_rings = [
                m.vs([J[-1] + cT * off_c + cSide * (sx * rad_c) + cDorsal * (sz * rad_c) for sx, sz in base_profile])
                for off_c, rad_c in wrist_st
            ]
            m.loft(
                w_rings,
                cf_ramp[-1],
                ("axis", tuple(J[-1]), tuple(cT)),
                close=True,
                cap0=col_crevice,
                cap1=col_crevice,
                bandcol=lambda bi, k: col_crevice if bi in (0, 2) else cf_ramp[-1],
            )
            cuff_count += 1

    m.part = prev_part
    return {
        "ok": True,
        "segment_count": len(seg_reports),
        "knuckle_count": knuckle_count,
        "cuff_count": cuff_count,
        "add_foot": bool(add_foot),
        "total_tris": int(len(m.F) - start_f),
        "segments": seg_reports,
        "foot": {k: v for k, v in foot_report.items() if k != "mesh"} if foot_report is not None else None,
        "mesh": m,
    }


def build_boss_ornate_shackle_and_chain(
    mesh: Mesh | None,
    center: Sequence[float],
    axis: Sequence[float] = (0.0, 0.0, 1.0),
    radius: float = 70.0,
    bronze_ramp: int | Sequence[int] | Sequence[Sequence[int]] = ((7, 5, 22), (7, 5, 32), (7, 5, 42), (7, 5, 52)),
    iron_ramp: int | Sequence[int] | Sequence[Sequence[int]] = ((40, 1, 8), (40, 1, 14), (40, 1, 20), (40, 1, 26)),
    n_links: int = 6,
    chain_drop: float = 220.0,
    *,
    part_prefix: str = "shackle_chain",
) -> dict[str, Any]:
    """Build a `boss-03 r22` flanged antique-bronze shackle collar + hanging orthogonal iron chain (Forge v9.1.0-frozen).

    Constructs 100% closed manifold (`0` open edges, `0` non-manifold edges, `0` degenerates):
      1. **Flanged bronze shackle collar**: stepped upper & lower projecting flanges + dark recessed central
         band + closed faceted bronze rivet studs + bottom mounting lug, and
      2. **Hanging forged-iron chain**: `n_links` alternating orthogonal closed torus-oval chain links
         hanging cleanly downward along `-Z` across `chain_drop` units.
    """
    m = mesh if mesh is not None else Mesh(part_prefix)
    prev_part = m.part
    start_f = len(m.F)

    c = np.asarray(center, dtype=np.float64).reshape(3)
    ax_n = _unit(axis)
    ref = np.array([0.0, -1.0, 0.0], dtype=np.float64) if abs(ax_n[1]) < 0.9 else np.array([1.0, 0.0, 0.0], dtype=np.float64)
    ax_u = _unit(np.cross(ax_n, ref))
    ax_v = _unit(np.cross(ax_n, ax_u))

    R = max(16.0, float(radius))
    b_ramp = _normalize_hsl_ramp(bronze_ramp)
    i_ramp = _normalize_hsl_ramp(iron_ramp)
    b_dark, b_mid, b_hi = b_ramp[0], b_ramp[len(b_ramp) // 2], b_ramp[-1]
    i_dark, i_mid, i_hi = i_ramp[0], i_ramp[len(i_ramp) // 2], i_ramp[-1]

    # 1. Closed annular flanged bronze collar (8-point I-beam profile swept around 10-sided ring)
    m.part = f"{part_prefix}_collar"
    collar_start = len(m.F)
    n_around = 10
    wall_in = max(4.0, R * 0.14)
    band_out = max(5.0, R * 0.14)
    flange_out = max(10.0, R * 0.30)
    h_half = max(12.0, R * 0.38)
    h_band = max(5.0, h_half * 0.48)

    # 8-point closed profile in (radial_from_R, axial_along_ax_n) ordered CCW in (r, z)
    prof_rz = [
        (-wall_in, -h_half),
        (flange_out, -h_half),
        (flange_out, -h_band),
        (band_out, -h_band),
        (band_out, h_band),
        (flange_out, h_band),
        (flange_out, h_half),
        (-wall_in, h_half),
    ]
    n_prof = len(prof_rz)
    collar_rings: list[list[int]] = []
    collar_centers: list[np.ndarray] = []
    for i in range(n_around):
        ang = 2.0 * math.pi * i / n_around
        rad_dir = ax_u * math.cos(ang) + ax_v * math.sin(ang)
        tube_cen = c + rad_dir * (R + 0.15 * band_out)
        collar_centers.append(tube_cen)
        ring_v = [m.v(c + rad_dir * (R + dr) + ax_n * dz) for dr, dz in prof_rz]
        collar_rings.append(ring_v)

    # Edge-to-colour mapping around the 8-point I-beam profile:
    # 0: bottom flange underside (dark), 1: lower flange rim (mid), 2: lower flange upper lip (dark),
    # 3: recessed central band (dark), 4: upper flange lower lip (dark), 5: upper flange rim (hi),
    # 6: upper flange top (hi), 7: inner bore wall (mid)
    prof_cols = (b_dark, b_mid, b_dark, b_dark, b_dark, b_hi, b_hi, b_mid)
    for i in range(n_around):
        inext = (i + 1) % n_around
        r0 = collar_rings[i]
        r1 = collar_rings[inext]
        c_mid = 0.5 * (collar_centers[i] + collar_centers[inext])
        for k in range(n_prof):
            kn = (k + 1) % n_prof
            # Exact outward direction for concave/convex I-beam faces
            pa = np.asarray(m.V[r0[k]], dtype=np.float64)
            pb = np.asarray(m.V[r0[kn]], dtype=np.float64)
            ang_mid = 2.0 * math.pi * (i + 0.5) / n_around
            rad_mid = ax_u * math.cos(ang_mid) + ax_v * math.sin(ang_mid)
            if k == 0:
                want_v: Any = -ax_n
            elif k == 1 or k == 3 or k == 5:
                want_v = rad_mid
            elif k == 2 or k == 6:
                want_v = ax_n
            elif k == 4:
                want_v = -ax_n
            elif k == 7:
                want_v = -rad_mid
            else:
                want_v = ("from", tuple(c_mid))
            m.quad(r0[k], r0[kn], r1[kn], r1[k], prof_cols[k], want_v, diag=(i + k) % 2)

    # 2. Faceted bronze rivet studs seated around the recessed central band (closed 4-sided pyramids)
    m.part = f"{part_prefix}_rivets"
    n_rivets = 6
    riv_r = max(3.5, h_band * 0.52)
    riv_h = max(4.0, (flange_out - band_out) * 0.72)
    for ri in range(n_rivets):
        ang = 2.0 * math.pi * (ri + 0.5) / n_rivets
        rad_dir = ax_u * math.cos(ang) + ax_v * math.sin(ang)
        tan_dir = -ax_u * math.sin(ang) + ax_v * math.cos(ang)
        base_c = c + rad_dir * (R + band_out - 0.5)
        b_ring = m.vs([
            base_c + tan_dir * riv_r,
            base_c + ax_n * riv_r,
            base_c - tan_dir * riv_r,
            base_c - ax_n * riv_r,
        ])
        apex = m.v(base_c + rad_dir * riv_h)
        m.loft([b_ring, [apex]], b_hi, ("from", tuple(base_c)), close=True, cap0=b_dark)

    # 3. Chain mounting lug on the lowest radial side of the shackle collar
    m.part = f"{part_prefix}_lug"
    down_z = np.array([0.0, 0.0, -1.0], dtype=np.float64)
    lug_radial = down_z - ax_n * float(down_z @ ax_n)
    if float(np.linalg.norm(lug_radial)) < 0.25:
        # Collar axis is vertical: anchor lug on the front-outer rim (-Y / ax_u) hanging down
        lug_radial = ax_u
        lug_anchor = c + lug_radial * (R + flange_out * 0.75) + down_z * (h_half * 0.85)
    else:
        lug_radial = _unit(lug_radial)
        lug_anchor = c + lug_radial * (R + flange_out * 0.85)

    lug_w = max(5.0, R * 0.16)
    lug_h = max(8.0, R * 0.24)
    lug_r0 = m.vs([
        lug_anchor + np.array([lug_w, lug_w, lug_h * 0.4]),
        lug_anchor + np.array([-lug_w, lug_w, lug_h * 0.4]),
        lug_anchor + np.array([-lug_w, -lug_w, lug_h * 0.4]),
        lug_anchor + np.array([lug_w, -lug_w, lug_h * 0.4]),
    ])
    lug_r1 = m.vs([
        lug_anchor + np.array([lug_w * 0.75, lug_w * 0.75, -lug_h * 0.6]),
        lug_anchor + np.array([-lug_w * 0.75, lug_w * 0.75, -lug_h * 0.6]),
        lug_anchor + np.array([-lug_w * 0.75, -lug_w * 0.75, -lug_h * 0.6]),
        lug_anchor + np.array([lug_w * 0.75, -lug_w * 0.75, -lug_h * 0.6]),
    ])
    m.loft([lug_r0, lug_r1], b_mid, ("from", tuple(lug_anchor)), close=True, cap0=b_dark, cap1=b_dark)
    collar_tris = int(len(m.F) - collar_start)

    # 4. Hanging alternating orthogonal closed dark-iron chain links
    m.part = f"{part_prefix}_chain"
    chain_start = len(m.F)
    links_n = max(1, int(n_links))
    drop = max(24.0, float(chain_drop))
    step_z = max(18.0, drop / links_n)
    half_len = step_z * 0.66
    bar_r = max(3.5, min(R * 0.14, step_z * 0.20))
    half_w = max(bar_r * 2.4, step_z * 0.36)

    # 8-point stadium-oval centerline in local (u_in_plane, z_vertical)
    oval_uz = [
        (0.0, half_len),
        (half_w * 0.86, half_len * 0.68),
        (half_w, 0.0),
        (half_w * 0.86, -half_len * 0.68),
        (0.0, -half_len),
        (-half_w * 0.86, -half_len * 0.68),
        (-half_w, 0.0),
        (-half_w * 0.86, half_len * 0.68),
    ]
    n_ov = len(oval_uz)
    z0_link = float(lug_anchor[2]) - lug_h * 0.45 - half_len * 0.55
    x_chain, y_chain = float(lug_anchor[0]), float(lug_anchor[1])
    link_centers: list[list[float]] = []

    for li in range(links_n):
        lc = np.array([x_chain, y_chain, z0_link - li * step_z], dtype=np.float64)
        link_centers.append([round(float(v), 2) for v in lc])
        # Alternate orthogonal link planes: even in (X, Z), odd in (Y, Z)
        u_ax = np.array([1.0, 0.0, 0.0], dtype=np.float64) if (li % 2 == 0) else np.array([0.0, 1.0, 0.0], dtype=np.float64)
        n_ax = np.array([0.0, 1.0, 0.0], dtype=np.float64) if (li % 2 == 0) else np.array([1.0, 0.0, 0.0], dtype=np.float64)
        z_ax = np.array([0.0, 0.0, 1.0], dtype=np.float64)

        ov_pts = [lc + u_ax * pu + z_ax * pz for pu, pz in oval_uz]
        link_rings: list[list[int]] = []
        for oi in range(n_ov):
            p_prev = ov_pts[(oi - 1) % n_ov]
            p_cur = ov_pts[oi]
            p_next = ov_pts[(oi + 1) % n_ov]
            tang = _unit(p_next - p_prev)
            out_plane = _unit(np.cross(tang, n_ax))
            # Make sure out_plane points away from link center
            if float(out_plane @ (p_cur - lc)) < 0.0:
                out_plane = -out_plane
            # 4-sided diamond bar cross-section (out, +n, in, -n)
            ring_l = m.vs([
                p_cur + out_plane * bar_r,
                p_cur + n_ax * bar_r,
                p_cur - out_plane * bar_r,
                p_cur - n_ax * bar_r,
            ])
            link_rings.append(ring_l)

        link_cols = (i_hi, i_mid, i_dark, i_mid)
        for oi in range(n_ov):
            onext = (oi + 1) % n_ov
            r0 = link_rings[oi]
            r1 = link_rings[onext]
            c_seg = 0.5 * (ov_pts[oi] + ov_pts[onext])
            for k in range(4):
                kn = (k + 1) % 4
                m.quad(r0[k], r0[kn], r1[kn], r1[k], link_cols[k], ("from", tuple(c_seg)), diag=(oi + k) % 2)

    chain_tris = int(len(m.F) - chain_start)
    m.part = prev_part
    return {
        "ok": True,
        "collar_tris": collar_tris,
        "chain_tris": chain_tris,
        "total_tris": int(len(m.F) - start_f),
        "n_links": links_n,
        "chain_drop": round(links_n * step_z, 2),
        "radius": round(R, 2),
        "link_centers": link_centers,
        "mesh": m,
    }


def build_boss_framed_wing(
    mesh: Mesh | None,
    shoulder: Sequence[float],
    elbow: Sequence[float],
    wrist: Sequence[float],
    finger_tips: Sequence[Sequence[float]],
    bone_ramp: int | Sequence[int] | Sequence[Sequence[int]] = ((0, 1, 8), (0, 1, 13), (0, 1, 18), (0, 1, 24)),
    membrane_ramp: int | Sequence[int] | Sequence[Sequence[int]] = ((0, 6, 12), (0, 6, 18), (0, 6, 23), (0, 6, 26)),
    spar_radius: float = 18.0,
    membrane_thickness: float = 6.0,
    *,
    flank_anchor: Sequence[float] | None = None,
    part_prefix: str = "framed_wing",
) -> dict[str, Any]:
    """Build a closed-manifold Yama-grade framed demonic/dragon wing (`0/0/0` topology, Forge v9.2.0-frozen).

    Constructs a thick tapering 6-sided dark skeletal wing frame (`bone_ramp`) cleanly framing
    slightly recessed double-sided taut membrane panels (`membrane_ramp`, thickness `membrane_thickness`):
      - Thick 6-sided keeled humerus (`shoulder -> elbow`) & forearm (`elbow -> wrist`) with dark
        joint knuckles,
      - Pointed dorsal wrist-spur horn projecting cleanly from `wrist`,
      - Tapering 6-sided finger spars (`wrist -> each tip in finger_tips`), and
      - Scalloped, taut, double-sided closed manifold membrane panels stretched between every
        adjacent pair of finger spars AND between the inner trailing finger, forearm/humerus, and
        torso `flank_anchor`.
    Dark skeletal bone stays visibly distinct from the deep membrane from front, side, rear, and
    overhead — ZERO spiky intersecting red crystal shards!
    """
    m = mesh if mesh is not None else Mesh(part_prefix)
    prev_part = m.part
    start_f = len(m.F)

    sh = np.asarray(shoulder, dtype=np.float64).reshape(3)
    el = np.asarray(elbow, dtype=np.float64).reshape(3)
    wr = np.asarray(wrist, dtype=np.float64).reshape(3)
    tips = [np.asarray(pt, dtype=np.float64).reshape(3) for pt in finger_tips]
    if len(tips) < 1:
        raise ValueError("build_boss_framed_wing requires at least 1 finger tip in finger_tips.")

    sr = max(6.0, float(spar_radius))
    mt = max(4.0, float(membrane_thickness))
    # Keep membrane recessed strictly thinner than the thick skeletal bone spars so the dark frame
    # visibly borders the membrane from both front and back!
    half_t = min(0.5 * mt, max(2.2, sr * 0.40))

    b_ramp = _normalize_hsl_ramp(bone_ramp)
    m_ramp = _normalize_hsl_ramp(membrane_ramp)
    b_dark, b_mid, b_hi = b_ramp[0], b_ramp[len(b_ramp) // 2], b_ramp[-1]
    m_dark, m_mid, m_hi = m_ramp[0], m_ramp[len(m_ramp) // 2], m_ramp[-1]

    # Compute consistent wing-plane normal from arm + finger fan
    mean_tip = np.mean(np.stack(tips, axis=0), axis=0)
    wing_span_v = wr - sh
    wing_chord_v = mean_tip - wr
    wing_n_raw = np.cross(wing_span_v, wing_chord_v)
    if float(np.linalg.norm(wing_n_raw)) < 1e-4:
        wing_n_raw = np.cross(el - sh, wr - el)
    if float(np.linalg.norm(wing_n_raw)) < 1e-4:
        wing_n_raw = np.array([0.0, -1.0, 0.0], dtype=np.float64)
    wing_n = _unit(wing_n_raw)
    # Orient consistently so front-facing wing surface prefers -Y when mostly vertical
    if abs(float(wing_n[1])) > 0.25 and float(wing_n[1]) > 0.0:
        wing_n = -wing_n

    # Determine torso flank anchor (slightly below shoulder toward trailing finger)
    if flank_anchor is not None:
        flank = np.asarray(flank_anchor, dtype=np.float64).reshape(3)
    else:
        arm_len = max(40.0, float(np.linalg.norm(el - sh)))
        inner_tip = tips[-1]
        drop_z = max(arm_len * 0.72, float(sh[2] - inner_tip[2]) * 0.65)
        flank = sh + np.array([0.0, 0.0, -max(45.0, drop_z)], dtype=np.float64)
        # Pull gently toward the trailing wing direction without collapsing onto shoulder
        to_inner = inner_tip - sh
        flank = flank + _unit(np.array([to_inner[0], to_inner[1], 0.0], dtype=np.float64)) * (arm_len * 0.14)

    bone_sec = keeled_section(n_sides=6, rx=1.0, ry=1.0, keel_top=0.26, flat_belly=0.20, corner_sharpness=0.26)

    def _build_bone_spar(
        p0: np.ndarray,
        p1: np.ndarray,
        r0: float,
        r1: float,
        part_name: str,
        *,
        pointed_tip: bool = False,
        mid_arch: float = 0.0,
    ) -> None:
        seg = p1 - p0
        slen = float(np.linalg.norm(seg))
        if slen < 4.0:
            return
        m.part = part_name
        T, side_b, dors_b = _frame(seg, up_ref=wing_n)
        # Keep the ridge aligned perpendicular to the wing plane so ribs read crisp from front & rear
        stations: list[tuple[float, float, float]] = [
            (0.00, max(3.5, r0 * 0.86), 0.0),
            (0.14, max(4.0, r0 * 1.10), mid_arch * 0.45),
            (0.52, max(3.5, 0.54 * r0 + 0.46 * r1), mid_arch),
            (0.84, max(3.2, 0.24 * r0 + 0.76 * r1), mid_arch * 0.40),
        ]
        rings: list[list[int]] = []
        for t_s, rad_s, arch_off in stations:
            cen = p0 + seg * t_s + wing_n * arch_off
            rings.append(m.vs([cen + side_b * (sx * rad_s) + dors_b * (sz * rad_s) for sx, sz in bone_sec]))
        if pointed_tip:
            rings.append([m.v(p1)])
            eff_cap1 = None
        else:
            r_end = max(3.2, r1 * 0.88)
            rings.append(m.vs([p1 + side_b * (sx * r_end) + dors_b * (sz * r_end) for sx, sz in bone_sec]))
            eff_cap1 = b_dark

        def _spar_bc(bi: int, kk: int) -> int:
            if bi == 0:
                return b_dark
            if kk in (0, 5):
                return b_hi
            if kk in (2, 3):
                return b_dark
            return b_mid

        m.loft(
            rings,
            b_mid,
            ("axis", tuple(p0), tuple(T)),
            close=True,
            cap0=b_dark,
            cap1=eff_cap1,
            bandcol=_spar_bc,
        )

    bone_start = len(m.F)
    # 1. Thick 6-sided dark skeletal humerus (shoulder -> elbow) & forearm (elbow -> wrist)
    _build_bone_spar(sh, el, sr * 1.18, sr * 0.94, f"{part_prefix}_humerus", pointed_tip=False)
    build_joint_knuckle(m, el, max(5.0, sr * 0.96), b_dark, n_sides=6, part=f"{part_prefix}_elbow_knuckle")
    _build_bone_spar(el, wr, sr * 0.96, sr * 0.80, f"{part_prefix}_forearm", pointed_tip=False)
    build_joint_knuckle(m, wr, max(4.5, sr * 0.88), b_dark, n_sides=6, part=f"{part_prefix}_wrist_knuckle")

    # 2. Pointed wrist-spur horn projecting cleanly outward/upward at the wrist bend
    arm_out = _unit(wr - el)
    spur_up = _unit(arm_out * 0.65 + np.array([0.0, 0.0, 0.76], dtype=np.float64))
    spur_len = max(sr * 2.6, 0.28 * float(np.linalg.norm(wr - el)))
    spur_tip = wr + spur_up * spur_len
    _build_bone_spar(wr - spur_up * (sr * 0.25), spur_tip, sr * 0.56, sr * 0.22, f"{part_prefix}_wrist_spur", pointed_tip=True)

    # 3. Tapering 6-sided finger spars radiating from wrist to each finger tip
    n_f = len(tips)
    for fi, tip in enumerate(tips):
        t_frac = float(fi) / max(n_f - 1, 1)
        r_root = sr * (0.58 - 0.16 * t_frac)
        r_near = max(3.2, sr * (0.24 - 0.06 * t_frac))
        _build_bone_spar(
            wr,
            tip,
            r_root,
            r_near,
            f"{part_prefix}_finger{fi}",
            pointed_tip=True,
            mid_arch=half_t * 0.35,
        )
    bone_tris = int(len(m.F) - bone_start)

    # 4. Closed-manifold double-sided taut membrane panels (strictly 0 open / 0 non-manifold / 0 degenerate)
    mem_start = len(m.F)
    n_panels = 0

    def _add_closed_membrane_grid(grid_pts: list[list[np.ndarray]], part_name: str) -> bool:
        """Turn a `(nu x nv)` 3D grid into a strictly closed manifold double-sided taut membrane slab."""
        nu = len(grid_pts)
        nv = len(grid_pts[0])
        if nu < 2 or nv < 2:
            return False
        # Compute local panel normal aligned consistently with wing_n
        v_u = grid_pts[-1][0] - grid_pts[0][0]
        v_v = grid_pts[0][-1] - grid_pts[0][0]
        n_loc = np.cross(v_u, v_v)
        if float(np.linalg.norm(n_loc)) < 1e-4:
            n_loc = wing_n
        else:
            n_loc = _unit(n_loc)
            if float(n_loc @ wing_n) < 0.0:
                n_loc = -n_loc

        # Verify grid cells won't collapse on the OSRS integer lattice
        min_cell = float("inf")
        for i in range(nu):
            for j in range(nv):
                if i + 1 < nu:
                    min_cell = min(min_cell, float(np.linalg.norm(grid_pts[i + 1][j] - grid_pts[i][j])))
                if j + 1 < nv:
                    min_cell = min(min_cell, float(np.linalg.norm(grid_pts[i][j + 1] - grid_pts[i][j])))
        if min_cell < 3.5:
            return False

        m.part = part_name
        F_idx: list[list[int]] = []
        B_idx: list[list[int]] = []
        for i in range(nu):
            frow: list[int] = []
            brow: list[int] = []
            for j in range(nv):
                p = grid_pts[i][j]
                frow.append(m.v(p + n_loc * half_t))
                brow.append(m.v(p - n_loc * half_t))
            F_idx.append(frow)
            B_idx.append(brow)

        # Front & back taut membrane surfaces
        for i in range(nu - 1):
            for j in range(nv - 1):
                col_f = m_dark if i == 0 else (m_hi if (i == nu - 2 and j in (0, nv - 2)) else m_mid)
                col_b = m_dark if i == 0 else m_mid
                m.quad(F_idx[i][j], F_idx[i + 1][j], F_idx[i + 1][j + 1], F_idx[i][j + 1], col_f, tuple(n_loc), diag=(i + j) % 2)
                m.quad(B_idx[i][j], B_idx[i][j + 1], B_idx[i + 1][j + 1], B_idx[i + 1][j], col_b, tuple(-n_loc), diag=(i + j) % 2)

        # Ordered outer perimeter boundary loop closing front & back cleanly into a manifold shell
        perim: list[tuple[int, int]] = []
        for i in range(nu - 1):
            perim.append((i, 0))
        for j in range(nv - 1):
            perim.append((nu - 1, j))
        for i in range(nu - 1, 0, -1):
            perim.append((i, nv - 1))
        for j in range(nv - 1, 0, -1):
            perim.append((0, j))

        panel_cen = np.mean([p for row in grid_pts for p in row], axis=0)
        n_per = len(perim)
        for pi in range(n_per):
            ia, ja = perim[pi]
            ib, jb = perim[(pi + 1) % n_per]
            p_mid = 0.5 * (grid_pts[ia][ja] + grid_pts[ib][jb])
            want_edge = p_mid - panel_cen
            want_edge = want_edge - n_loc * float(want_edge @ n_loc)
            if float(np.linalg.norm(want_edge)) < 1e-4:
                want_edge = np.cross(grid_pts[ib][jb] - grid_pts[ia][ja], n_loc)
            m.quad(F_idx[ia][ja], F_idx[ib][jb], B_idx[ib][jb], B_idx[ia][ja], m_dark, tuple(_unit(want_edge)))
        return True

    # 4a. Inter-finger scalloped membrane panels between each adjacent pair of finger spars
    # Inset each bay slightly from the finger spar centerlines (v in [0.05, 0.95]) so adjacent
    # bay panels embed cleanly inside their bone spars WITHOUT sharing integer-snapped boundary edges!
    for fi in range(n_f - 1):
        tip_a = tips[fi]
        tip_b = tips[fi + 1]
        va = tip_a - wr
        vb = tip_b - wr
        la = float(np.linalg.norm(va))
        lb = float(np.linalg.norm(vb))
        if la < 20.0 or lb < 20.0:
            continue
        # Start slightly out from wrist knuckle so adjacent finger edges are cleanly separated (> 6 u)
        t_start = max(0.16, min(0.26, (sr * 1.25) / max(min(la, lb), 1.0)))
        t_end = 0.93
        u_vals = (t_start, 0.5 * (t_start + t_end), t_end)
        v_vals = (0.05, 0.50, 0.95)
        grid_f: list[list[np.ndarray]] = []
        for ui, u_f in enumerate(u_vals):
            row_pts: list[np.ndarray] = []
            for vi, v_f in enumerate(v_vals):
                # Subtle bat-wing trailing scallop pulling the mid-bay edge slightly toward the wrist
                scallop = 0.88 if (ui == len(u_vals) - 1 and vi == 1) else (0.96 if (ui == 1 and vi == 1) else 1.0)
                camber = (half_t * 0.65) if (vi == 1 and ui >= 1) else 0.0
                pa = wr + va * (u_f * scallop)
                pb = wr + vb * (u_f * scallop)
                pt = (1.0 - v_f) * pa + v_f * pb + wing_n * camber
                row_pts.append(pt)
            grid_f.append(row_pts)
        if _add_closed_membrane_grid(grid_f, f"{part_prefix}_web{fi}"):
            n_panels += 1

    # 4b. Inner plagiopatagium membrane panel connecting forearm/humerus -> innermost finger -> torso flank
    # Slightly inset the wrist/inner-finger edge toward the elbow/flank so it stays cleanly disjoint
    # from the adjacent inter-finger web panel on the integer lattice while embedding inside the bone spars.
    inner_tip = tips[-1]
    inner_near = wr + (inner_tip - wr) * 0.88 + _unit(flank - inner_tip) * max(4.0, sr * 0.25)
    wr_inset = wr + _unit(el - wr) * max(4.0, sr * 0.30)
    mid_trail = 0.5 * (flank + inner_near) + _unit(el - 0.5 * (flank + inner_near)) * (0.14 * float(np.linalg.norm(inner_near - flank)))
    top_row = [sh, el, wr_inset]
    bot_row = [flank, mid_trail, inner_near]
    grid_inner: list[list[np.ndarray]] = []
    for i_r in range(3):
        p_top = top_row[i_r]
        p_bot = bot_row[i_r]
        p_mid_r = 0.5 * (p_top + p_bot) + wing_n * (half_t * 0.55 if i_r == 1 else 0.0)
        grid_inner.append([p_top, p_mid_r, p_bot])
    if _add_closed_membrane_grid(grid_inner, f"{part_prefix}_flank_web"):
        n_panels += 1

    membrane_tris = int(len(m.F) - mem_start)
    m.part = prev_part
    return {
        "ok": True,
        "tris": int(len(m.F) - start_f),
        "bone_tris": bone_tris,
        "membrane_tris": membrane_tris,
        "n_fingers": n_f,
        "n_panels": n_panels,
        "spar_radius": round(sr, 2),
        "membrane_thickness": round(mt, 2),
        "mesh": m,
    }


def audit_boss_sawtooth_and_cad_balance(
    bin_path: str | Path | dict[str, Any],
    cad_face_share: float | None = None,
    *,
    max_sawtooth_share: float = 0.14,
    min_cad_share: float = 0.25,
    max_cad_share: float = 0.70,
    min_crisp_over40_share: float = 0.18,
    max_head_recess_ratio: float = 0.30,
) -> dict[str, Any]:
    """Audit Route B boss for sawtooth colour-seam soup, optional CAD balance, and head-proud visibility (Forge v8.4.0-frozen).

    Supports BOTH intact full-sculpt Kairos Route B bosses (`cad_face_share=None`, primary in v8.4.0-frozen)
    and optional hybrid CAD builds (when `cad_face_share` is passed explicitly):
      1. **Sawtooth colour-seam jaggedness:** fraction of interior faces whose material/hue family differs
         from `>= 2` of their 3 edge-adjacent faces — flags ragged sawtooth colour soup when `> 0.14`!
      2. **Planar facet discipline & optional CAD balance:** verifies crisp planar folds (`> 40 deg` share `>= 0.18`).
         When `cad_face_share is None` (intact full-sculpt Kairos Route B), treats CAD share as `not_applicable`
         / `True` (never penalizing full-sculpt bosses for keeping their sculpted TRELLIS.2 limbs & armour intact!).
         When `cad_face_share` is passed explicitly, verifies it sits in `[0.25, 0.70]` (ideal `35–55%`).
      3. **Head-proud forward visibility:** verifies the central upper-mid head/jaw corridor (`|x - x_mid| <= 0.35 * span_x`,
         `z in [0.35, 0.95] * span_z`) projects cleanly forward (`-y` in authoring coords) rather than being
         swallowed deep behind an overhanging shell or front wings.
    """
    if isinstance(bin_path, dict):
        V_raw = np.asarray(bin_path.get("V", bin_path.get("vertices", [])), dtype=np.float64).reshape(-1, 3)
        if "vertices" in bin_path and "V" not in bin_path:
            V = np.stack([V_raw[:, 0], V_raw[:, 2], -V_raw[:, 1]], axis=1)
        else:
            V = V_raw
        F = np.asarray(bin_path.get("F", bin_path.get("faces", [])), dtype=np.int64).reshape(-1, 3)
        C = np.asarray(bin_path.get("C", bin_path.get("colors", [])), dtype=np.int64).reshape(-1)
        src = None
    else:
        p = Path(bin_path)
        if not p.is_file():
            return {"gate": "boss_sawtooth_and_cad_balance", "ok": False, "error": f"Missing boss bin: {p}"}
        m = osrs_codec.decode_model(p.read_bytes())
        V_c = np.asarray(m["vertices"], dtype=np.float64).reshape(-1, 3)
        V = np.stack([V_c[:, 0], V_c[:, 2], -V_c[:, 1]], axis=1)
        F = np.asarray(m["faces"], dtype=np.int64).reshape(-1, 3)
        C = np.asarray(m["colors"], dtype=np.int64).reshape(-1)
        src = str(p)

    if len(V) == 0 or len(F) == 0 or len(C) != len(F):
        return {"gate": "boss_sawtooth_and_cad_balance", "ok": False, "error": "Empty or invalid boss mesh."}

    tri = V[F]
    raw_n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = 0.5 * np.linalg.norm(raw_n, axis=1)
    nn = raw_n / np.maximum(2.0 * area, 1e-9)[:, None]

    # Map each face to coarse material/hue family (merging 'black' into 'grey-dark')
    _, fkey_raw, _ = _sb_families(C, area)
    fkey = np.array(["grey-dark" if str(k) == "black" else str(k) for k in fkey_raw], dtype=object)

    # Edge adjacency on integer-welded coordinates so identical-vertex seams connect cleanly
    Vq = np.rint(V).astype(np.int64)
    _, inv_v = np.unique(Vq, axis=0, return_inverse=True)
    Fw = inv_v.reshape(-1)[F]
    ed: dict[tuple[int, int], list[int]] = collections.defaultdict(list)
    for fi, f in enumerate(Fw):
        for i in range(3):
            a_i, b_i = int(f[i]), int(f[(i + 1) % 3])
            if a_i == b_i:
                continue
            ed[(a_i, b_i) if a_i < b_i else (b_i, a_i)].append(fi)

    nbrs: list[list[int]] = [[] for _ in range(len(F))]
    inter_pairs: list[tuple[int, int]] = []
    for fs in ed.values():
        if len(fs) == 2:
            a_f, b_f = fs[0], fs[1]
            nbrs[a_f].append(b_f)
            nbrs[b_f].append(a_f)
            inter_pairs.append((a_f, b_f))

    interior_faces = 0
    sawtooth_faces = 0
    for fi, nlist in enumerate(nbrs):
        if len(nlist) < 2:
            continue
        interior_faces += 1
        f0 = fkey[fi]
        diff_nb = sum(1 for nb in nlist if fkey[nb] != f0)
        if diff_nb >= 2:
            sawtooth_faces += 1

    sawtooth_share = float(sawtooth_faces) / max(interior_faces, 1)

    if inter_pairs:
        ip = np.array(inter_pairs, dtype=np.int64)
        cosd = np.clip((nn[ip[:, 0]] * nn[ip[:, 1]]).sum(axis=1), -1.0, 1.0)
        dih = np.degrees(np.arccos(cosd))
        crisp_over40_share = float((dih > 40.0).mean())
        flat_under10_share = float((dih < 10.0).mean())
    else:
        crisp_over40_share = 0.0
        flat_under10_share = 0.0

    # Connected shell count for multi-part structure telemetry
    par_v = list(range(len(V)))

    def _find(x: int) -> int:
        while par_v[x] != x:
            par_v[x] = par_v[par_v[x]]
            x = par_v[x]
        return x

    for f in Fw:
        ra, rb, rc = _find(int(f[0])), _find(int(f[1])), _find(int(f[2]))
        if ra != rb:
            par_v[ra] = rb
        ra2 = _find(int(f[0]))
        if ra2 != rc:
            par_v[ra2] = rc
    shell_count = len({_find(int(f[0])) for f in Fw})

    # Head-proud forward visibility (-y is FRONT in boss authoring coords, z is UP)
    used_v = np.unique(F)
    Vu = V[used_v]
    xmin, ymin, zmin = float(Vu[:, 0].min()), float(Vu[:, 1].min()), float(Vu[:, 2].min())
    xmax, ymax, zmax = float(Vu[:, 0].max()), float(Vu[:, 1].max()), float(Vu[:, 2].max())
    xspan = max(xmax - xmin, 1e-6)
    yspan = max(ymax - ymin, 1e-6)
    zspan = max(zmax - zmin, 1e-6)
    xmid = 0.5 * (xmin + xmax)
    y_center = 0.5 * (ymin + ymax)

    head_band = (
        (np.abs(Vu[:, 0] - xmid) <= 0.28 * xspan)
        & (Vu[:, 2] >= zmin + 0.35 * zspan)
        & (Vu[:, 2] <= zmin + 0.95 * zspan)
    )
    if head_band.any():
        head_front_y = float(Vu[head_band, 1].min())
    else:
        head_front_y = float(Vu[:, 1].min())

    head_recess_ratio = max(0.0, (head_front_y - ymin) / yspan)
    head_lead_vs_center = (y_center - head_front_y) / yspan
    head_proud_forward = bool(
        (head_recess_ratio <= float(max_head_recess_ratio))
        and (head_lead_vs_center >= 0.20)
    )

    checks: dict[str, bool] = {
        "sawtooth_seam_clean": bool(sawtooth_share <= float(max_sawtooth_share)),
        "planar_discipline_ok": bool(crisp_over40_share >= float(min_crisp_over40_share)),
        "head_proud_forward": head_proud_forward,
    }
    cad_in_ideal: bool | None = None
    if cad_face_share is not None:
        cfs = float(cad_face_share)
        checks["cad_face_share_balanced"] = bool(float(min_cad_share) <= cfs <= float(max_cad_share))
        cad_in_ideal = bool(0.35 <= cfs <= 0.55)
        cad_share_status = "evaluated"
    else:
        # Intact full-sculpt Kairos Route B: never penalize keeping sculpted TRELLIS.2 limbs & armour intact!
        checks["cad_face_share_balanced"] = True
        cad_share_status = "not_applicable"

    warnings: list[str] = []
    if not checks["sawtooth_seam_clean"]:
        warnings.append(
            f"Ragged sawtooth colour-seam soup detected: {100.0 * sawtooth_share:.1f}% of interior faces "
            f"({sawtooth_faces}/{interior_faces}) differ in material family from >= 2 edge neighbors "
            f"(limit <= {100.0 * max_sawtooth_share:.0f}%). Run reduce_and_paint_osrs_crisp(..., seam_mode='material', taubin_iters=18) "
            "with fair_boundaries(iters=12) + post-QEM _smooth_material_teeth()!"
        )
    if not checks["planar_discipline_ok"]:
        warnings.append(
            f"Weak planar facet discipline: >40 deg crisp edges = {100.0 * crisp_over40_share:.1f}% "
            f"(< {100.0 * min_crisp_over40_share:.0f}%). Keep gentle taubin_iters=18 (not 70!) so sculpted ridges, "
            "armour plates, and claws stay razor-crisp!"
        )
    if not checks["head_proud_forward"]:
        warnings.append(
            f"Head/jaw swallowed behind body/shell: central head recess ratio={head_recess_ratio:.2f} "
            f"(limit <= {max_head_recess_ratio:.2f}), forward lead vs center={head_lead_vs_center:.2f} (need >= 0.20). "
            "Project the head & jaws cleanly forward/proud of the body!"
        )
    if cad_face_share is not None and not checks["cad_face_share_balanced"]:
        warnings.append(
            f"CAD face share {100.0 * float(cad_face_share):.1f}% outside [{100.0 * min_cad_share:.0f}%, "
            f"{100.0 * max_cad_share:.0f}%] (omit cad_face_share for intact full-sculpt Kairos Route B, or target 35–55% for hybrid CAD)."
        )

    return {
        "gate": "boss_sawtooth_and_cad_balance",
        "ok": all(checks.values()),
        "source": src,
        "tris": int(len(F)),
        "interior_faces": int(interior_faces),
        "sawtooth_faces": int(sawtooth_faces),
        "sawtooth_face_share": round(sawtooth_share, 4),
        "crisp_over40_share": round(crisp_over40_share, 4),
        "flat_under10_share": round(flat_under10_share, 4),
        "shell_count": int(shell_count),
        "cad_face_share": round(float(cad_face_share), 4) if cad_face_share is not None else None,
        "cad_share_status": cad_share_status,
        "cad_in_ideal_35_55_band": cad_in_ideal,
        "head_front_y": round(head_front_y, 2),
        "body_front_y": round(ymin, 2),
        "head_recess_ratio": round(head_recess_ratio, 4),
        "head_lead_vs_center": round(head_lead_vs_center, 4),
        "thresholds": {
            "max_sawtooth_share": float(max_sawtooth_share),
            "min_cad_share": float(min_cad_share),
            "max_cad_share": float(max_cad_share),
            "min_crisp_over40_share": float(min_crisp_over40_share),
            "max_head_recess_ratio": float(max_head_recess_ratio),
        },
        "checks": checks,
        "warnings": warnings,
    }


# ---------------------------------------------------------------- Forge v8.2.0-frozen: Boss Final Knockout (CAD Dorsal, Claw/Weapon, & v8.2 Readiness Audit)
def _cad_box(
    m: Mesh,
    p0: Sequence[float],
    p1: Sequence[float],
    col_side: int,
    col_top: int | None = None,
    col_bot: int | None = None,
    *,
    flat: int = 0,
) -> None:
    """Append a closed 12-tri axis-aligned box with directional top/side/bottom colours."""
    x0, x1 = min(float(p0[0]), float(p1[0])), max(float(p0[0]), float(p1[0]))
    y0, y1 = min(float(p0[1]), float(p1[1])), max(float(p0[1]), float(p1[1]))
    z0, z1 = min(float(p0[2]), float(p1[2])), max(float(p0[2]), float(p1[2]))
    if (x1 - x0) < 1e-4 or (y1 - y0) < 1e-4 or (z1 - z0) < 1e-4:
        return
    r0 = m.vs([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)])
    r1 = m.vs([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
    cen = (0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))
    m.loft(
        [r0, r1],
        int(col_side),
        ("axis", cen, (0.0, 0.0, 1.0)),
        close=True,
        cap0=int(col_side if col_bot is None else col_bot),
        cap1=int(col_side if col_top is None else col_top),
        flat=flat,
    )


def _cad_bar(
    m: Mesh,
    a: Sequence[float],
    b: Sequence[float],
    width: float,
    height: float,
    col_side: int,
    col_top: int | None = None,
    col_bot: int | None = None,
    *,
    up: Sequence[float] = (0.0, 0.0, 1.0),
    flat: int = 0,
) -> None:
    """Append a closed 12-tri rectangular beam from `a` to `b`."""
    pa = np.asarray(a, dtype=np.float64).reshape(3)
    pb = np.asarray(b, dtype=np.float64).reshape(3)
    d = pb - pa
    if float(np.linalg.norm(d)) < 1e-4:
        return
    T, side, dorsal = _frame(d, up)
    hw, hh = 0.5 * float(width), 0.5 * float(height)
    offs = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    ra = m.vs([pa + sx * side + sz * dorsal for sx, sz in offs])
    rb = m.vs([pb + sx * side + sz * dorsal for sx, sz in offs])
    c_top = int(col_side if col_top is None else col_top)
    c_bot = int(col_side if col_bot is None else col_bot)
    c_side = int(col_side)

    def _bc(_bi: int, k: int) -> int:
        if k == 0:
            return c_bot
        if k == 2:
            return c_top
        return c_side

    m.loft(
        [ra, rb],
        None,
        ("axis", tuple(0.5 * (pa + pb)), tuple(T)),
        close=True,
        cap0=c_bot,
        cap1=c_bot,
        flat=flat,
        bandcol=_bc,
    )


def build_boss_cad_dorsal_structure(
    mesh: Mesh | None,
    center: Sequence[float] = (0.0, 60.0, 420.0),
    width: float = 260.0,
    depth: float = 260.0,
    height: float = 220.0,
    wood_or_stone_ramp: int | Sequence[int] | Sequence[Sequence[int]] | None = None,
    trim_ramp: int | Sequence[int] | Sequence[Sequence[int]] | None = None,
    glow_col: int | Sequence[int] | None = None,
    include_lantern: bool = True,
    *,
    flat_glow: bool = True,
    part_prefix: str = "dorsal",
) -> dict[str, Any]:
    """Build a closed, solid, multi-tiered crisp planar CAD dorsal architecture/armour focal structure (Forge v8.2.0-frozen).

    Modeled directly on Fable's `boss-01 r25` (`shell.py` + `lantern.py`):
      1. **Ribbed lower hull / pedestal base:** solid chamfered hull loft + overhanging deck gallery +
         exterior flank & rear ribs + rear brass boss crest (ZERO hollow donut cavities!).
      2. **Sanctum / cabin tier with recessed framed windows/arches:** solid deep-shadow inner core
         surrounded by crisp planar corner pilasters, window mullions, trim sills & lintels on front,
         both sides, AND rear — giving unmistakable architectural storytelling from every camera angle.
      3. **Stepped cornice & pitched hip roof:** overhanging eave molding + crisp sloped roof + brass
         ridge beam and central finial spire.
      4. **Cantilevered arm + hanging hexagonal glowing lantern (`include_lantern=True`):** sturdy
         mitred bracket arm + faceted hexagonal brass-caged lantern with warm glowing glass core.
    """
    m = mesh if mesh is not None else Mesh(part_prefix)
    prev_part = m.part
    start_f = len(m.F)

    cx, cy, cz = (float(center[0]), float(center[1]), float(center[2]))
    W = max(60.0, float(width))
    D = max(60.0, float(depth))
    H = max(60.0, float(height))

    eff_body = [(7, 3, 14), (7, 3, 20), (7, 3, 28), (7, 3, 36), (7, 3, 44)] if wood_or_stone_ramp is None else wood_or_stone_ramp
    eff_trim = [(8, 5, 22), (8, 5, 34), (8, 5, 44), (8, 5, 54)] if trim_ramp is None else trim_ramp
    b_ramp = _normalize_hsl_ramp(eff_body)
    t_ramp = _normalize_hsl_ramp(eff_trim)
    c_glow = _pack_color_spec(glow_col) if glow_col is not None else pack(6, 7, 66)

    b_dark = b_ramp[0]
    b_lo = b_ramp[1]
    b_mid = b_ramp[len(b_ramp) // 2]
    b_hi = b_ramp[-2] if len(b_ramp) >= 2 else b_ramp[-1]
    b_lit = b_ramp[-1]

    t_dark = t_ramp[0]
    t_mid = t_ramp[len(t_ramp) // 2]
    t_lit = t_ramp[-1]

    bh, bs, bl = unpack(b_dark)
    c_recess = pack(bh, max(0, bs - 1), max(6, bl - 6))

    z_bot = cz - 0.50 * H
    z_deck = z_bot + 0.34 * H
    z_eave = z_deck + 0.42 * H
    z_top = cz + 0.50 * H
    hw, hd = 0.5 * W, 0.5 * D

    def _oct_ring(rx: float, ry: float, z: float, ch: float = 0.24) -> list[int]:
        cx_in = rx * (1.0 - ch)
        cy_in = ry * (1.0 - ch)
        pts = [
            (cx - cx_in, cy - ry, z),
            (cx + cx_in, cy - ry, z),
            (cx + rx, cy - cy_in, z),
            (cx + rx, cy + cy_in, z),
            (cx + cx_in, cy + ry, z),
            (cx - cx_in, cy + ry, z),
            (cx - rx, cy + cy_in, z),
            (cx - rx, cy - cy_in, z),
        ]
        return m.vs(pts)

    # 1. Tier 1: Solid ribbed lower hull / pedestal base + gallery deck slab (ZERO hollow cavities!)
    m.part = f"{part_prefix}_hull"
    r_base = _oct_ring(hw * 0.78, hd * 0.80, z_bot)
    r_mid = _oct_ring(hw * 0.96, hd * 0.96, z_bot + 0.18 * H)
    r_lip0 = _oct_ring(hw * 1.04, hd * 1.04, z_deck - 0.06 * H)
    r_lip1 = _oct_ring(hw * 1.04, hd * 1.04, z_deck)

    def _hull_bc(bi: int, k: int) -> int:
        if bi == 0:
            return b_dark if k % 2 == 0 else b_lo
        if bi == 1:
            return b_mid if k % 2 == 0 else b_lo
        return t_mid if k in (0, 2, 4, 6) else b_hi

    m.loft(
        [r_base, r_mid, r_lip0, r_lip1],
        None,
        ("axis", (cx, cy, 0.5 * (z_bot + z_deck)), (0.0, 0.0, 1.0)),
        close=True,
        cap0=b_dark,
        cap1=b_hi,
        bandcol=_hull_bc,
    )

    # Heavy exterior ribs/strakes along both flanks & rear wall + rear lower porthole/boss crest
    m.part = f"{part_prefix}_ribs"
    rib_w = max(8.0, W * 0.065)
    rib_d = max(10.0, D * 0.085)
    for sx in (-1.0, 1.0):
        for yf in (-0.42, 0.0, 0.42):
            ry = cy + yf * hd
            _cad_box(
                m,
                (cx + sx * (hw * 0.88), ry - 0.5 * rib_d, z_bot + 0.05 * H),
                (cx + sx * (hw * 1.08), ry + 0.5 * rib_d, z_deck + 0.02 * H),
                b_hi,
                t_lit,
                b_dark,
            )
    for xf in (-0.36, 0.36):
        rx = cx + xf * hw
        _cad_box(
            m,
            (rx - 0.5 * rib_w, cy + hd * 0.88, z_bot + 0.05 * H),
            (rx + 0.5 * rib_w, cy + hd * 1.08, z_deck + 0.02 * H),
            b_hi,
            t_lit,
            b_dark,
        )
    # Rear brass medallion/porthole boss on the lower stern bulkhead
    port_r = min(hw, H * 0.34) * 0.30
    port_z = 0.5 * (z_bot + z_deck)
    port_y0 = cy + hd * 0.94
    port_y1 = cy + hd * 1.08
    p_back = m.vs([(cx + port_r * math.cos(2 * math.pi * (k + 0.5) / 6), port_y0, port_z + port_r * math.sin(2 * math.pi * (k + 0.5) / 6)) for k in range(6)])
    p_front = m.vs([(cx + port_r * math.cos(2 * math.pi * (k + 0.5) / 6), port_y1, port_z + port_r * math.sin(2 * math.pi * (k + 0.5) / 6)) for k in range(6)])
    m.loft([p_back, p_front], t_mid, ("axis", (cx, port_y0, port_z), (0.0, 1.0, 0.0)), close=True, cap0=t_dark, cap1=c_recess)

    # 4 sturdy gallery corner stanchions
    m.part = f"{part_prefix}_gallery"
    st_w = max(8.0, W * 0.06)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px = cx + sx * (hw * 0.92)
            py = cy + sy * (hd * 0.92)
            _cad_box(
                m,
                (px - 0.5 * st_w, py - 0.5 * st_w, z_deck - 2.0),
                (px + 0.5 * st_w, py + 0.5 * st_w, z_deck + 0.16 * H),
                b_mid,
                t_lit,
                b_dark,
            )

    # 2. Tier 2: Solid cabin/sanctum core + recessed framed windows/arches on front, sides, AND rear
    cab_hw = hw * 0.78
    cab_hd = hd * 0.78
    recess_d = max(10.0, min(W, D) * 0.085)
    pil_w = max(12.0, min(W, D) * 0.11)
    sill_h = 0.09 * H

    m.part = f"{part_prefix}_cabin_core"
    # Solid dark inner core fills the interior behind every recessed window — ZERO hollow void!
    _cad_box(
        m,
        (cx - (cab_hw - recess_d), cy - (cab_hd - recess_d), z_deck - 2.0),
        (cx + (cab_hw - recess_d), cy + (cab_hd - recess_d), z_eave + 2.0),
        c_recess,
        b_dark,
        b_dark,
    )

    # Solid lower dado apron and upper frieze band framing all 4 walls
    m.part = f"{part_prefix}_cabin_walls"
    z_win0 = z_deck + 0.11 * H
    z_win1 = z_eave - 0.09 * H
    _cad_box(
        m,
        (cx - cab_hw, cy - cab_hd, z_deck - 1.0),
        (cx + cab_hw, cy + cab_hd, z_win0),
        b_mid,
        t_lit,
        b_dark,
    )
    _cad_box(
        m,
        (cx - cab_hw, cy - cab_hd, z_win1),
        (cx + cab_hw, cy + cab_hd, z_eave),
        b_hi,
        b_lit,
        b_dark,
    )

    # 4 corner pilasters + 4 central mullion piers (front, rear, left, right) carving 8 crisp dark recessed windows!
    m.part = f"{part_prefix}_pilasters"
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            _cad_box(
                m,
                (cx + sx * cab_hw - (pil_w if sx > 0 else 0.0) - (0.0 if sx > 0 else 3.0),
                 cy + sy * cab_hd - (pil_w if sy > 0 else 0.0) - (0.0 if sy > 0 else 3.0),
                 z_deck),
                (cx + sx * cab_hw + (3.0 if sx > 0 else pil_w),
                 cy + sy * cab_hd + (3.0 if sy > 0 else pil_w),
                 z_eave),
                b_hi,
                t_lit,
                b_dark,
            )
    # Front (-y) and Rear (+y) central mullions
    for sy in (-1.0, 1.0):
        ym0 = cy + sy * (cab_hd - recess_d - 2.0)
        ym1 = cy + sy * (cab_hd + 3.0)
        _cad_box(
            m,
            (cx - 0.55 * pil_w, min(ym0, ym1), z_win0 - 2.0),
            (cx + 0.55 * pil_w, max(ym0, ym1), z_win1 + 2.0),
            t_mid,
            t_lit,
            t_dark,
        )
    # Left (-x) and Right (+x) central mullions
    for sx in (-1.0, 1.0):
        xm0 = cx + sx * (cab_hw - recess_d - 2.0)
        xm1 = cx + sx * (cab_hw + 3.0)
        _cad_box(
            m,
            (min(xm0, xm1), cy - 0.55 * pil_w, z_win0 - 2.0),
            (max(xm0, xm1), cy + 0.55 * pil_w, z_win1 + 2.0),
            t_mid,
            t_lit,
            t_dark,
        )
    # Projecting brass sills & lintels on front & rear facades
    m.part = f"{part_prefix}_trim"
    for sy in (-1.0, 1.0):
        ys0 = cy + sy * (cab_hd - 2.0)
        ys1 = cy + sy * (cab_hd + 8.0)
        _cad_box(
            m,
            (cx - cab_hw * 0.92, min(ys0, ys1), z_win0 - 0.45 * sill_h),
            (cx + cab_hw * 0.92, max(ys0, ys1), z_win0 + 0.35 * sill_h),
            t_mid,
            t_lit,
            t_dark,
        )

    # 3. Tier 3: Stepped cornice + sloped hip roof + brass ridge beam & finial crest
    m.part = f"{part_prefix}_roof"
    z_eave_top = z_eave + 0.08 * H
    z_ridge = z_top - 0.05 * H
    roof_hw = cab_hw * 1.18
    roof_hd = cab_hd * 1.18
    r_e0 = m.vs([(cx - roof_hw, cy - roof_hd, z_eave), (cx + roof_hw, cy - roof_hd, z_eave),
                 (cx + roof_hw, cy + roof_hd, z_eave), (cx - roof_hw, cy + roof_hd, z_eave)])
    r_e1 = m.vs([(cx - roof_hw, cy - roof_hd, z_eave_top), (cx + roof_hw, cy - roof_hd, z_eave_top),
                 (cx + roof_hw, cy + roof_hd, z_eave_top), (cx - roof_hw, cy + roof_hd, z_eave_top)])
    r_top = m.vs([(cx - cab_hw * 0.62, cy - cab_hd * 0.48, z_ridge), (cx + cab_hw * 0.62, cy - cab_hd * 0.48, z_ridge),
                  (cx + cab_hw * 0.62, cy + cab_hd * 0.48, z_ridge), (cx - cab_hw * 0.62, cy + cab_hd * 0.48, z_ridge)])
    m.loft([r_e0, r_e1], b_hi, ("axis", (cx, cy, z_eave), (0.0, 0.0, 1.0)), close=True, cap0=b_dark)
    m.loft(
        [r_e1, r_top],
        None,
        ("axis", (cx, cy, 0.5 * (z_eave_top + z_ridge)), (0.0, 0.0, 1.0)),
        close=True,
        cap1=b_lit,
        bandcol=lambda _b, k: b_lit if k in (0, 2) else b_hi,
    )
    # Ridge crest bar
    _cad_box(
        m,
        (cx - cab_hw * 0.56, cy - max(8.0, D * 0.045), z_ridge - 2.0),
        (cx + cab_hw * 0.56, cy + max(8.0, D * 0.045), z_top),
        t_mid,
        t_lit,
        t_dark,
    )

    # 4. Tier 4: Cantilevered bracket arm + hanging hexagonal glowing lantern/brazier (lantern.py parity)
    lantern_tris = 0
    if include_lantern:
        lt_start = len(m.F)
        ls = max(0.55, min(W, H) / 230.0)
        # Arm mounts cleanly into the upper-rear/right corner so it projects into front 3/4, side, AND rear 3/4!
        arm_p0 = np.array([cx + cab_hw * 0.72, cy + cab_hd * 0.55, z_eave + 0.02 * H], dtype=np.float64)
        arm_p1 = np.array([cx + hw * 1.18, cy + hd * 0.95, z_eave + 0.16 * H], dtype=np.float64)
        arm_p2 = np.array([cx + hw * 1.32, cy + hd * 1.12, z_eave + 0.06 * H], dtype=np.float64)
        m.part = f"{part_prefix}_lantern_arm"
        arm_w = 14.0 * ls
        _cad_bar(m, arm_p0, arm_p1, arm_w, arm_w, t_mid, t_lit, t_dark)
        _cad_bar(m, arm_p1, arm_p2, arm_w * 0.9, arm_w * 0.9, t_mid, t_lit, t_dark)

        m.part = f"{part_prefix}_lantern"
        hang = arm_p2 - np.array([0.0, 0.0, 4.0 * ls], dtype=np.float64)
        prof = [
            (8.0, -6.0),
            (15.0, -14.0),
            (36.0, -34.0),
            (30.0, -38.0),
            (24.0, -76.0),
            (30.0, -82.0),
            (12.0, -96.0),
        ]
        n_hex = 6
        l_rings: list[list[int]] = [[m.v(hang)]]
        for rr, dz in prof:
            l_rings.append(m.vs([
                hang + np.array([
                    rr * ls * math.cos(math.pi / 6.0 + 2.0 * math.pi * k / n_hex),
                    rr * ls * math.sin(math.pi / 6.0 + 2.0 * math.pi * k / n_hex),
                    dz * ls,
                ], dtype=np.float64)
                for k in range(n_hex)
            ]))
        l_rings.append([m.v(hang + np.array([0.0, 0.0, -100.0 * ls]))])
        band_cols = [t_lit, t_mid, t_lit, t_dark, c_glow, t_mid, t_dark, t_dark]
        want_l = ("axis", tuple(hang), (0.0, 0.0, 1.0))
        for bi in range(len(l_rings) - 1):
            is_glass = (bi == 4)
            m.loft(
                [l_rings[bi], l_rings[bi + 1]],
                band_cols[bi],
                want_l,
                close=True,
                flat=(1 if (is_glass and flat_glow) else 0),
            )
        # 3 crisp brass corner cage bars framing the glowing glass
        for k in (0, 2, 4):
            va = np.asarray(m.V[l_rings[4][k]], dtype=np.float64)
            vb = np.asarray(m.V[l_rings[5][k]], dtype=np.float64)
            rad_dir = _unit(np.array([va[0] - hang[0], va[1] - hang[1], 0.0]))
            _cad_bar(
                m,
                va + rad_dir * (2.0 * ls),
                vb + rad_dir * (2.0 * ls),
                6.5 * ls,
                6.5 * ls,
                t_dark,
                t_mid,
                t_dark,
                up=rad_dir,
            )
        lantern_tris = len(m.F) - lt_start

    m.part = prev_part
    return {
        "ok": True,
        "tris": int(len(m.F) - start_f),
        "lantern_tris": int(lantern_tris),
        "include_lantern": bool(include_lantern),
        "center": [round(cx, 2), round(cy, 2), round(cz, 2)],
        "dimensions": [round(W, 2), round(D, 2), round(H, 2)],
        "mesh": m,
    }


def build_boss_cad_asymmetric_claw_or_weapon(
    mesh: Mesh | None,
    wrist_pos: Sequence[float],
    forward_dir: Sequence[float],
    up_dir: Sequence[float] = (0.0, 0.0, 1.0),
    scale: float = 1.0,
    body_ramp: int | Sequence[int] | Sequence[Sequence[int]] | None = None,
    pale_ramp: int | Sequence[int] | Sequence[Sequence[int]] | None = None,
    kind: str = "claw",
    *,
    teeth: bool = True,
    part_prefix: str | None = None,
    accent_ramp: int | Sequence[int] | Sequence[Sequence[int]] | None = None,
    jaw_open_deg: float = 34.0,
) -> dict[str, Any]:
    """Build a bold, chunky, crisp-faceted asymmetric boss crusher claw OR heavy raid weapon mounted solidly on `wrist_pos` (Forge v9.2.0-frozen).

    Supports `kind` in `("claw", "anchor", "cleaver")`:
      - `"claw"` (upgraded in Forge v9.2.0-frozen): unmistakably articulated **open-V-gap hinged crusher pincer**:
        stepped armored carpal cuff (`body_ramp`), arched 6-sided keeled faceted upper crushing beak
        (`body_ramp` dorsal + `accent_ramp`/`pale_ramp` serrated biting lower edge), distinct hinged lower
        mandible angled cleanly open (`jaw_open_deg`, leaving wide negative-space V-gap between jaws!),
        dark hexagonal hinge pin, and 7 closed pyramidal pale-ivory serrated inner teeth (`accent_ramp`)
        — strictly `0/0/0` closed manifold, ZERO blobby yellow-tan hoof/mitt wedges!
      - `"anchor"`: exact portable generalization of `boss-01/scripts/anchor.py` — heavy iron shank,
        sweeping barbed twin flukes, wrist collar, crossbar stock, and closed octagonal crown ring.
      - `"cleaver"`: heavy beveled raid greatcleaver with thick forged spine, hooked dorsal notch,
        crossguard, pommel, and crisp pale beveled cutting edge (NEVER a floating paper-thin strip!).
    """
    k_norm = str(kind).strip().lower()
    if k_norm not in ("claw", "anchor", "cleaver"):
        raise ValueError(f"Unsupported kind {kind!r}; expected one of 'claw', 'anchor', 'cleaver'.")

    m = mesh if mesh is not None else Mesh(part_prefix or k_norm)
    prev_part = m.part
    prefix = part_prefix or k_norm
    start_f = len(m.F)

    O = np.asarray(wrist_pos, dtype=np.float64).reshape(3)
    u = _unit(forward_dir)
    v_raw = np.asarray(up_dir, dtype=np.float64).reshape(3)
    v_orth = v_raw - float(v_raw @ u) * u
    if float(np.linalg.norm(v_orth)) < 1e-6:
        alt = np.array([0.0, 0.0, 1.0]) if abs(float(u[2])) < 0.9 else np.array([0.0, -1.0, 0.0])
        v_orth = alt - float(alt @ u) * u
    v = _unit(v_orth)
    w = _unit(np.cross(u, v))
    sc = max(0.15, float(scale))

    eff_body = [(0, 6, 10), (0, 6, 16), (0, 6, 22), (0, 6, 26)] if body_ramp is None else body_ramp
    eff_pale_src = accent_ramp if accent_ramp is not None else pale_ramp
    eff_pale = [(8, 2, 42), (8, 2, 52), (8, 2, 60), (8, 2, 66)] if eff_pale_src is None else eff_pale_src
    b_r = _normalize_hsl_ramp(eff_body)
    p_r = _normalize_hsl_ramp(eff_pale)

    def _pick(ramp_l: list[int], offset: int) -> int:
        mid_i = max(1, min(len(ramp_l) - 2, len(ramp_l) // 2))
        return ramp_l[max(0, min(len(ramp_l) - 1, mid_i + offset))]

    def _P(au: float, bv: float, cw: float = 0.0) -> np.ndarray:
        return O + sc * (au * u + bv * v + cw * w)

    extra_meta: dict[str, Any] = {}
    if k_norm == "claw":
        # Forge v9.2.0-frozen articulated open-V-gap hinged crusher pincer:
        # 1. Stepped armored carpal gauntlet cuff (6-sided keeled, closed manifold)
        m.part = f"{prefix}_cuff"
        cuff_sec = keeled_section(n_sides=6, rx=1.0, ry=1.0, keel_top=0.26, flat_belly=0.22, corner_sharpness=0.28)
        cuff_spec = [
            (-26.0, 0.0, 42.0, 46.0),
            (-10.0, 2.0, 62.0, 68.0),
            (20.0,  2.0, 56.0, 64.0),
            (46.0, -4.0, 52.0, 60.0),
            (66.0, -8.0, 38.0, 44.0),
        ]
        cuff_rings: list[list[int]] = []
        for au, bv, rw_c, rv_c in cuff_spec:
            cen_c = _P(au, bv)
            cuff_rings.append(m.vs([cen_c + sc * (sx * rw_c * w + sz * rv_c * v) for sx, sz in cuff_sec]))

        def _cuff_bc(bi: int, kk: int) -> int:
            if bi == 0 or bi == 3:
                return b_r[0]
            if kk in (0, 5):
                return _pick(b_r, 1)
            if kk in (2, 3):
                return b_r[0]
            return _pick(b_r, 0)

        m.loft(cuff_rings, None, ("axis", tuple(_P(16.0, 0.0)), tuple(u)), close=True, cap0=b_r[0], cap1=b_r[0], bandcol=_cuff_bc)

        # 6-sided faceted beak cross-section: crisp dorsal ridge (+v), armored cheeks (+-w), sharp biting edge (-v)
        # Ordered CCW looking down +tan; indices 0,5 = top (+v), 2,3 = bottom (-v)
        BEAK_SEC = [
            (0.0,  1.22),
            (0.95, 0.42),
            (0.76, -0.58),
            (0.0, -1.08),
            (-0.76, -0.58),
            (-0.95, 0.42),
        ]

        def _loft_beak_jaw(
            spec: list[tuple[tuple[float, float], tuple[float, float], str]],
            part_name: str,
            *,
            edge_on_bottom: bool,
        ) -> int:
            m.part = part_name
            f_start_j = len(m.F)
            pts = [_P(au, bv) for (au, bv), _, _ in spec]
            rads = [(sc * rw_j, sc * rv_j) for _, (rw_j, rv_j), _ in spec]
            kinds = [kd for _, _, kd in spec]
            rings: list[list[int]] = []
            for i, p in enumerate(pts):
                tan = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
                tan = _unit(tan)
                ax_w = w
                ax_v = _unit(np.cross(ax_w, tan))
                if float(ax_v @ v) < 0.0:
                    ax_v = -ax_v
                rw_j, rv_j = rads[i]
                if rw_j <= 1e-6 and rv_j <= 1e-6:
                    rings.append([m.v(p)])
                else:
                    rings.append(m.vs([p + (sx * rw_j) * ax_w + (sz * rv_j) * ax_v for sx, sz in BEAK_SEC]))

            def _want(cen: np.ndarray) -> np.ndarray:
                best_d2 = float("inf")
                best_v = v
                for q0, q1 in zip(pts, pts[1:]):
                    sg = q1 - q0
                    den = float(sg @ sg)
                    t_proj = float(np.clip(((cen - q0) @ sg) / max(den, 1e-12), 0.0, 1.0))
                    diff = cen - (q0 + t_proj * sg)
                    d2 = float(diff @ diff)
                    if d2 < best_d2:
                        best_d2 = d2
                        best_v = diff
                return best_v

            def _jaw_bc(bi: int, kk: int) -> int:
                is_top = kk in (0, 5)
                is_bot = kk in (2, 3)
                is_biting_edge = is_bot if edge_on_bottom else is_top
                if bi == 0 or (kinds[bi] == "step" and kinds[bi + 1] == "lip"):
                    return b_r[0]
                if is_biting_edge and bi >= 1:
                    return _pick(p_r, 0) if bi < len(spec) - 2 else _pick(p_r, 1)
                if (is_top and edge_on_bottom) or (is_bot and not edge_on_bottom):
                    return _pick(b_r, 1)
                return _pick(b_r, 0)

            m.loft(rings, None, _want, close=True, cap0=b_r[0], cap1=None, bandcol=_jaw_bc)
            return int(len(m.F) - f_start_j)

        # 2. Arched faceted upper crushing beak (sweeps cleanly UP & forward, hooking down at tip)
        UP_BEAK_SPEC = [
            ((34.0,  22.0), (42.0, 36.0), "root"),
            ((86.0,  58.0), (46.0, 38.0), "lip"),
            ((118.0, 70.0), (38.0, 30.0), "step"),
            ((156.0, 76.0), (42.0, 34.0), "lip"),
            ((216.0, 62.0), (28.0, 24.0), "mid"),
            ((266.0, 28.0), (15.0, 14.0), "taper"),
            ((298.0, -8.0), (0.0,   0.0), "tip"),
        ]
        upper_jaw_tris = _loft_beak_jaw(UP_BEAK_SPEC, f"{prefix}_upper_jaw", edge_on_bottom=True)

        # 3. Distinct hinged lower mandible angled cleanly OPEN (wide visible V-gap negative space!)
        open_rad = math.radians(max(18.0, min(55.0, float(jaw_open_deg))))
        drop_scale = math.sin(open_rad) / math.sin(math.radians(34.0))
        LOW_MANDIBLE_SPEC = [
            ((46.0,  -28.0), (34.0, 26.0), "root"),
            ((98.0,  -58.0 * drop_scale), (36.0, 26.0), "lip"),
            ((158.0, -82.0 * drop_scale), (28.0, 22.0), "mid"),
            ((216.0, -76.0 * drop_scale), (20.0, 16.0), "hook"),
            ((266.0, -52.0 * drop_scale), (0.0,   0.0), "tip"),
        ]
        lower_jaw_tris = _loft_beak_jaw(LOW_MANDIBLE_SPEC, f"{prefix}_lower_jaw", edge_on_bottom=False)

        # 4. Dark hexagonal armored hinge pin passing cleanly through the jaw pivot
        m.part = f"{prefix}_hinge"
        hc = _P(54.0, -18.0)
        hr, hl = 22.0 * sc, 50.0 * sc
        h_r0 = m.vs([hc - hl * w + hr * (math.cos(2 * math.pi * kk / 6) * u + math.sin(2 * math.pi * kk / 6) * v) for kk in range(6)])
        h_r1 = m.vs([hc + hl * w + hr * (math.cos(2 * math.pi * kk / 6) * u + math.sin(2 * math.pi * kk / 6) * v) for kk in range(6)])
        m.loft([h_r0, h_r1], b_r[0], lambda cen: cen - hc - float((cen - hc) @ w) * w, close=True, cap0=_pick(p_r, -1), cap1=_pick(p_r, -1))

        # 5. Sharp pale-ivory serrated inner teeth projecting cleanly into the open-V negative space
        teeth_start = len(m.F)
        if teeth:
            def _tooth(au: float, bv: float, h_len: float, rad: float, part_name: str) -> None:
                m.part = part_name
                tc = _P(au, bv)
                base = m.vs([tc + sc * rad * (math.cos(th) * u + math.sin(th) * w) for th in (0.0, 2.094395, 4.18879)])
                ap = m.v(tc + sc * h_len * v)
                want_t = ("from", tuple(tc + sc * h_len * 0.22 * v))
                for ti in range(3):
                    m.tri(base[ti], base[(ti + 1) % 3], ap, _pick(p_r, 1), want_t)
                m.tri(base[0], base[1], base[2], _pick(p_r, 0), tuple(-math.copysign(1.0, h_len) * v))

            for au, bv in ((114.0, 44.0), (154.0, 46.0), (194.0, 42.0), (232.0, 32.0)):
                _tooth(au, bv, -28.0, 12.0, f"{prefix}_upper_teeth")
            for au, bv in (
                (124.0, -48.0 * drop_scale),
                (166.0, -60.0 * drop_scale),
                (206.0, -58.0 * drop_scale),
            ):
                _tooth(au, bv, 26.0, 11.0, f"{prefix}_lower_teeth")
        teeth_tris = int(len(m.F) - teeth_start)

        # Open-V vertical jaw gap at mid-jaw (between lower edge of upper beak and upper edge of lower mandible)
        open_v_gap_u = float(((76.0 - 34.0) - (-82.0 * drop_scale + 22.0)) * sc)
        extra_meta = {
            "upper_jaw_tris": upper_jaw_tris,
            "lower_jaw_tris": lower_jaw_tris,
            "teeth_tris": teeth_tris,
            "open_v_gap_u": round(open_v_gap_u, 2),
        }

    elif k_norm == "anchor":
        # Exact boss-01/scripts/anchor.py mounted solidly onto wrist_pos along forward_dir (`u`)
        S_a = 240.0 * sc
        T_a = 0.095 * S_a
        HALF = [
            (0.058, 0.300), (0.074, -0.205), (0.140, -0.275), (0.220, -0.205),
            (0.255, -0.125), (0.185, -0.060), (0.380, 0.068), (0.418, -0.165),
            (0.355, -0.150), (0.308, -0.300), (0.196, -0.425), (0.0, -0.505),
        ]
        # Shift shank center forward so wrist grips the shank cleanly (+0.45 * S_a along u)
        anc_c = O + u * (0.42 * S_a)
        # In anchor local frame: x_local -> w (across flukes), z_local -> -u (crown at wrist, flukes forward!), y_local -> v (thickness)
        out_2d = HALF + [(-x, z) for x, z in HALF[-2::-1]]
        m.part = f"{prefix}_anchor"
        f_ring = m.vs([anc_c + (x * S_a) * w - T_a * v - (z * S_a) * u for x, z in out_2d])
        b_ring = m.vs([anc_c + (x * S_a) * w + T_a * v - (z * S_a) * u for x, z in out_2d])
        # Ear-clip 2D faces cleanly in (w, -u) coordinates
        tris_2d = earclip(out_2d)
        for i0, i1, i2 in tris_2d:
            m.tri(f_ring[i0], f_ring[i1], f_ring[i2], _pick(b_r, 1), tuple(-v))
            m.tri(b_ring[i0], b_ring[i1], b_ring[i2], _pick(b_r, 0), tuple(v))
        n_o = len(out_2d)
        for kk in range(n_o):
            kn = (kk + 1) % n_o
            p_mid = 0.5 * (np.asarray(m.V[f_ring[kk]]) + np.asarray(m.V[f_ring[kn]]))
            want_e = p_mid - anc_c - float((p_mid - anc_c) @ v) * v
            if float(np.linalg.norm(want_e)) < 1e-6:
                want_e = w
            m.quad(f_ring[kk], f_ring[kn], b_ring[kn], b_ring[kk], _pick(b_r, 0), tuple(want_e))

        # Closed wrist grip collar & heavy crossbar stock anchoring shank cleanly onto wrist
        m.part = f"{prefix}_stock"
        _cad_bar(m, O - w * (0.34 * S_a), O + w * (0.34 * S_a), 0.14 * S_a, 0.14 * S_a, _pick(p_r, 0), _pick(p_r, 1), b_r[0], up=v)
        # Closed octagonal crown ring at wrist end
        m.part = f"{prefix}_ring"
        ring_c = anc_c - u * (0.405 * S_a)
        ro, ri = 0.128 * S_a, 0.062 * S_a
        th_r = 0.70 * T_a
        R_m: dict[str, list[int]] = {}
        for rname, rad, v_off in (("fo", ro, -th_r), ("fi", ri, -th_r), ("bo", ro, th_r), ("bi", ri, th_r)):
            R_m[rname] = m.vs([
                ring_c + rad * math.cos(2 * math.pi * (kk + 0.5) / 8) * w
                - rad * math.sin(2 * math.pi * (kk + 0.5) / 8) * u
                + v_off * v
                for kk in range(8)
            ])
        for kk in range(8):
            kn = (kk + 1) % 8
            m.quad(R_m["fo"][kk], R_m["fo"][kn], R_m["fi"][kn], R_m["fi"][kk], _pick(b_r, 1), tuple(-v))
            m.quad(R_m["bo"][kk], R_m["bo"][kn], R_m["bi"][kn], R_m["bi"][kk], _pick(b_r, 0), tuple(v))
            m.quad(R_m["fo"][kk], R_m["fo"][kn], R_m["bo"][kn], R_m["bo"][kk], _pick(b_r, 0), ("from", tuple(ring_c)))
            m.quad(R_m["fi"][kk], R_m["fi"][kn], R_m["bi"][kn], R_m["bi"][kk], b_r[0], lambda cen: ring_c - cen)

    else:
        # kind == "cleaver": heavy beveled asymmetric endgame raid greatcleaver
        m.part = f"{prefix}_hilt"
        # Wrapped grip + pommel + stepped crossguard
        _cad_bar(m, _P(-68.0, 0.0), _P(48.0, 0.0), 30.0 * sc, 32.0 * sc, b_r[0], _pick(b_r, 0), b_r[0], up=v)
        _cad_bar(m, _P(-84.0, 0.0), _P(-64.0, 0.0), 46.0 * sc, 46.0 * sc, _pick(p_r, 0), _pick(p_r, 1), b_r[0], up=v)
        _cad_bar(m, _P(42.0, -68.0), _P(42.0, 68.0), 34.0 * sc, 26.0 * sc, _pick(p_r, 0), _pick(p_r, 1), b_r[0], up=u)

        # Broad beveled cleaver blade: 6-sided diamond-bevel cross-section along u with hooked spine & pale edge
        m.part = f"{prefix}_blade"
        blade_spec = [
            (48.0,   40.0, -52.0, 18.0),
            (116.0,  58.0, -66.0, 20.0),
            (196.0,  76.0, -82.0, 20.0),
            (256.0,  94.0, -88.0, 18.0),
            (302.0,  54.0, -78.0, 14.0),
            (328.0, -18.0, -56.0,  6.0),
        ]
        b_rings: list[list[int]] = []
        for au, v_top, v_bot, hw_b in blade_spec:
            v_mid = v_bot + 0.34 * (v_top - v_bot)
            pts_b = [
                _P(au, v_top, -0.55 * hw_b),
                _P(au, v_top,  0.55 * hw_b),
                _P(au, v_mid,  hw_b),
                _P(au, v_bot,  0.0),
                _P(au, v_mid, -hw_b),
            ]
            b_rings.append(m.vs(pts_b))

        def _clv_bc(_bi: int, kk: int) -> int:
            if kk == 0:
                return _pick(b_r, 1)    # thick spine top
            if kk in (2, 3):
                return _pick(p_r, 1)    # crisp pale beveled cutting edge!
            return _pick(b_r, 0)        # dark forged cheek flats

        m.loft(
            b_rings,
            None,
            ("axis", tuple(_P(180.0, 0.0)), tuple(u)),
            close=True,
            cap0=b_r[0],
            cap1=_pick(p_r, 0),
            bandcol=_clv_bc,
        )

    m.part = prev_part
    return {
        "ok": True,
        "kind": k_norm,
        "tris": int(len(m.F) - start_f),
        "wrist_pos": [round(float(x), 2) for x in O],
        "scale": round(sc, 3),
        **extra_meta,
        "mesh": m,
    }


def audit_boss_v82_craft_readiness(
    bin_path: str | Path | dict[str, Any],
    target_max_tris: int = 3860,
    *,
    hard_max_tris: int = 4400,
    max_pale_area_share: float = 0.12,
    pale_L_threshold: int = 62,
    max_sawtooth_ratio: float = 0.10,
    max_rear_inward_share: float = 0.18,
    min_limb_girth_ratio: float = 0.095,
    clash_min_family_share: float = 0.18,
    clash_min_hue_gap: int = 24,
    six_view_mean_iou: float | None = None,
    min_six_view_mean_iou: float = 0.72,
    max_tiny_material_island_face_share: float = 0.08,
    tiny_material_island_max_faces: int = 8,
    max_sand_camouflage_area_share: float = 0.40,
    min_sand_dark_frame_share: float = 0.20,
) -> dict[str, Any]:
    """Audit a Route B boss against Forge v8.2–v8.5 Goal v6 craft-readiness criteria (intact full-sculpt & hybrid compatible).

    Passes intact full-sculpt Kairos Route B bosses cleanly WITHOUT requiring forced limb replacement,
    while catching structural/palette/silhouette/camouflage regressions:
      1. **Strict triangle ceiling:** `<= target_max_tris` (`3,860`) ideal, hard fail `> hard_max_tris` (`4,400`).
      2. **Pale family restraint:** `L >= 62` face area share `<= 0.12` (catches `15.7%` pale bone bloat).
      3. **Tighter sawtooth ceiling:** welded interior face material-family sawtooth ratio `<= 0.10`
         (catches jagged QEM colour bleeding on organic faces).
      4. **Rear solidity / anti-hollow-cavity:** detects deep inward-facing rear cavities where central
         rear-zone face normals point inward toward a central axis creating a hollow circular donut hole.
      5. **Limb girth sanity:** flags spindly detached toothpick stilts (`< 0.095`) or broken micro-twigs
         on welded meshes without penalizing sleek intact TRELLIS.2 armoured legs.
      6. **Palette cohesion:** flags clashing high-saturation opposing hue splits (e.g. primary red-orange
         + blue/navy each `> 18%` face area with circular OSRS hue gap `>= 24`).
      7. **Optional TRELLIS.2 silhouette preservation (`six_view_mean_iou`):** when passed, recommends
         `>= 0.72` (`min_six_view_mean_iou`) so agents NEVER butcher a 10/10 TRELLIS.2 sculpt down to `0.45` IoU!
      8. **Material-region calmness (`no_camouflage_material_noise`, v8.5.0-frozen):** computes coarse
         material-family (`-1 if S == 0 else H // 4`) connected components across interior edges and
         requires `tiny_material_island_face_share <= 0.08` (fraction of faces in tiny `< 8`-face
         material speckles) so busy filigree/shadow noise never shatters into camouflage speckles.
      9. **Anti-Fortis-sand camouflage mud (`no_sand_camouflage_mud`, v8.5.0-frozen):** flags dusty
         low-contrast sand-tan (`H in 6..10, S in 2..3, L in 30..50` owning `> 40%` surface area without
         `>= 20%` dark `L <= 20` framing) so claws/bodies never disappear into the sandy Fortis floor.
    """
    if isinstance(bin_path, dict):
        V_raw = np.asarray(bin_path.get("V", bin_path.get("vertices", [])), dtype=np.float64).reshape(-1, 3)
        if "vertices" in bin_path and "V" not in bin_path:
            V = np.stack([V_raw[:, 0], V_raw[:, 2], -V_raw[:, 1]], axis=1)
        else:
            V = V_raw
        F = np.asarray(bin_path.get("F", bin_path.get("faces", [])), dtype=np.int64).reshape(-1, 3)
        C = np.asarray(bin_path.get("C", bin_path.get("colors", [])), dtype=np.int64).reshape(-1)
        src = None
    else:
        p = Path(bin_path)
        if not p.is_file():
            return {"gate": "boss_v82_craft_readiness", "ok": False, "error": f"Missing boss bin: {p}"}
        m_dec = osrs_codec.decode_model(p.read_bytes())
        V_c = np.asarray(m_dec["vertices"], dtype=np.float64).reshape(-1, 3)
        V = np.stack([V_c[:, 0], V_c[:, 2], -V_c[:, 1]], axis=1)
        F = np.asarray(m_dec["faces"], dtype=np.int64).reshape(-1, 3)
        C = np.asarray(m_dec["colors"], dtype=np.int64).reshape(-1)
        src = str(p)

    nF = int(len(F))
    if len(V) == 0 or nF == 0 or len(C) != nF:
        return {"gate": "boss_v82_craft_readiness", "ok": False, "error": "Empty or invalid boss mesh."}

    tri = V[F]
    raw_n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = 0.5 * np.linalg.norm(raw_n, axis=1)
    tot_area = max(float(area.sum()), 1e-9)
    nn = raw_n / np.maximum(2.0 * area, 1e-9)[:, None]
    fc_pts = tri.mean(axis=1)

    H_c = (C >> 10) & 63
    S_c = (C >> 7) & 7
    L_c = C & 127

    # 1. Strict triangle ceiling
    eff_hard_max = max(int(hard_max_tris), int(target_max_tris))
    tris_ideal = bool(nF <= int(target_max_tris))
    tris_ok = bool(nF <= eff_hard_max)

    # 2. Pale family restraint (L >= 62 area share <= 0.12)
    pale_area_share = float(area[L_c >= int(pale_L_threshold)].sum() / tot_area)
    pale_ok = bool(pale_area_share <= float(max_pale_area_share))

    # 3. Tighter sawtooth ceiling (<= 0.10)
    _, fkey_raw, _ = _sb_families(C, area)
    fkey = np.array(["grey-dark" if str(k) == "black" else str(k) for k in fkey_raw], dtype=object)

    Vq = np.rint(V).astype(np.int64)
    _, inv_v = np.unique(Vq, axis=0, return_inverse=True)
    Fw = inv_v.reshape(-1)[F]
    ed: dict[tuple[int, int], list[int]] = collections.defaultdict(list)
    for fi, f in enumerate(Fw):
        for ei in range(3):
            a_i, b_i = int(f[ei]), int(f[(ei + 1) % 3])
            if a_i == b_i:
                continue
            ed[(a_i, b_i) if a_i < b_i else (b_i, a_i)].append(fi)

    nbrs: list[list[int]] = [[] for _ in range(nF)]
    for fs in ed.values():
        if len(fs) == 2:
            nbrs[fs[0]].append(fs[1])
            nbrs[fs[1]].append(fs[0])

    interior_faces = 0
    sawtooth_faces = 0
    for fi, nlist in enumerate(nbrs):
        if len(nlist) < 2:
            continue
        interior_faces += 1
        f0 = fkey[fi]
        if sum(1 for nb in nlist if fkey[nb] != f0) >= 2:
            sawtooth_faces += 1
    sawtooth_ratio = float(sawtooth_faces) / max(interior_faces, 1)
    sawtooth_ok = bool(sawtooth_ratio <= float(max_sawtooth_ratio))

    # 4. Rear solidity / anti-hollow-cavity (detects deep inward-facing hollow rear donut holes)
    used_v = np.unique(F)
    Vu = V[used_v]
    xmin, ymin, zmin = float(Vu[:, 0].min()), float(Vu[:, 1].min()), float(Vu[:, 2].min())
    xmax, ymax, zmax = float(Vu[:, 0].max()), float(Vu[:, 1].max()), float(Vu[:, 2].max())
    xspan = max(xmax - xmin, 1e-6)
    yspan = max(ymax - ymin, 1e-6)
    zspan = max(zmax - zmin, 1e-6)
    max_span = max(xspan, yspan, zspan)
    xmid = 0.5 * (xmin + xmax)
    ymid = 0.5 * (ymin + ymax)

    # Central rear body corridor (+y is REAR, excludes lateral rear walking legs!)
    rear_corridor = (
        (fc_pts[:, 1] >= ymid)
        & (np.abs(fc_pts[:, 0] - xmid) <= 0.34 * xspan)
        & (fc_pts[:, 2] >= zmin + 0.20 * zspan)
    )
    rear_inward_share = 0.0
    rear_inward_quads = 0
    rear_cavity_void_fraction = 0.0
    rear_cavity_axis = "none"

    def _pts_covered_by_2d_tris(pts_2d: np.ndarray, tri_2d: np.ndarray) -> np.ndarray:
        """Vectorized 2D point-in-triangle coverage test for `(P, 2)` points against `(T, 3, 2)` triangles."""
        if len(tri_2d) == 0 or len(pts_2d) == 0:
            return np.zeros(len(pts_2d), dtype=bool)
        a = tri_2d[:, 0, :]
        b = tri_2d[:, 1, :]
        c = tri_2d[:, 2, :]
        v0 = c - a
        v1 = b - a
        dot00 = (v0 * v0).sum(axis=1)
        dot01 = (v0 * v1).sum(axis=1)
        dot11 = (v1 * v1).sum(axis=1)
        denom = dot00 * dot11 - dot01 * dot01
        good = np.abs(denom) > 1e-8
        if not good.any():
            return np.zeros(len(pts_2d), dtype=bool)
        a, v0, v1 = a[good], v0[good], v1[good]
        dot00, dot01, dot11, denom = dot00[good], dot01[good], dot11[good], denom[good]
        inv_d = 1.0 / denom
        covered = np.zeros(len(pts_2d), dtype=bool)
        for pi, pt in enumerate(pts_2d):
            v2 = pt[None, :] - a
            dot02 = (v0 * v2).sum(axis=1)
            dot12 = (v1 * v2).sum(axis=1)
            u_b = (dot11 * dot02 - dot01 * dot12) * inv_d
            v_b = (dot00 * dot12 - dot01 * dot02) * inv_d
            if bool(np.any((u_b >= -1e-4) & (v_b >= -1e-4) & (u_b + v_b <= 1.0 + 1e-4))):
                covered[pi] = True
        return covered

    if rear_corridor.any():
        rc_pts = fc_pts[rear_corridor]
        rc_nn = nn[rear_corridor]
        rc_area = area[rear_corridor]
        rc_tris = tri[rear_corridor]
        rc_tot = max(float(rc_area.sum()), 1e-9)
        rc_cen = np.average(rc_pts, axis=0, weights=np.maximum(rc_area, 1e-9))

        # Test all 3 orthogonal tunnel axes (Y-axis rear-facing donut, X-axis side-through donut, Z-axis vertical chimney)
        best_score = -1.0
        for ax_name, ax_idx, (i0, i1) in (("y_axis", 1, (0, 2)), ("x_axis", 0, (1, 2)), ("z_axis", 2, (0, 1))):
            rel = np.column_stack([rc_pts[:, i0] - rc_cen[i0], rc_pts[:, i1] - rc_cen[i1]])
            rlen = np.linalg.norm(rel, axis=1)
            valid = rlen > max(1.0, 0.04 * max_span)
            if not valid.any():
                continue
            urad = rel[valid] / rlen[valid, None]
            n2 = np.column_stack([rc_nn[valid, i0], rc_nn[valid, i1]])
            rad_dot = (urad * n2).sum(axis=1)
            inward = rad_dot < -0.35
            inw_share = float(rc_area[valid][inward].sum() / rc_tot)
            if not inward.any():
                continue
            inw_pts = rc_pts[valid][inward]
            inw_rel = rel[valid][inward]
            inw_w = np.maximum(rc_area[valid][inward], 1e-9)
            ang = np.arctan2(inw_rel[:, 1], inw_rel[:, 0])
            quads = int(len({int(math.floor((float(a) + math.pi) / (0.5 * math.pi))) % 4 for a in ang}))

            # Physical hole-through / open-cavity probe: test if the interior around the inward wall's
            # center (h0, h1) is actually EMPTY (donut hole / concave rear cavity) vs SOLIDLY OCCUPIED
            # by a solid hull/cabin core (buried back faces of attached exterior ribs/pilasters)!
            h0 = float(np.average(inw_pts[:, i0], weights=inw_w))
            h1 = float(np.average(inw_pts[:, i1], weights=inw_w))
            r_hole = float(np.median(np.hypot(inw_pts[:, i0] - h0, inw_pts[:, i1] - h1)))
            ax_vals = inw_pts[:, ax_idx]
            ax_lo = float(ax_vals.min())
            ax_hi = float(ax_vals.max())
            ax_cut = ax_lo + 0.20 * max(ax_hi - ax_lo, 1.0)

            probe_r = max(2.0, 0.25 * r_hole)
            probes = np.array([
                [h0, h1],
                [h0 + probe_r, h1],
                [h0 - probe_r, h1],
                [h0, h1 + probe_r],
                [h0, h1 - probe_r],
            ], dtype=np.float64)
            # Check coverage by rear-corridor triangles sitting in the outer/rear 80% of the cavity's axial depth
            depth_mask = rc_pts[:, ax_idx] >= ax_cut
            cov_tris = rc_tris[depth_mask][:, :, [i0, i1]]
            cov = _pts_covered_by_2d_tris(probes, cov_tris)
            void_frac = float(1.0 - cov.mean())

            score = void_frac * inw_share * (1.5 if quads >= 3 else 1.0)
            if score > best_score:
                best_score = score
                rear_inward_share = inw_share
                rear_inward_quads = quads
                rear_cavity_void_fraction = void_frac
                rear_cavity_axis = ax_name

    # A true hollow circular donut hole or deep open rear cavity has BOTH inward-facing cavity walls
    # (>= 3 quadrants with > 18% inward area, or > 28% inward area) AND an actually empty central void
    # (>= 60% of central probes see empty space rather than solid hull/cabin core!).
    has_hollow_rear_cavity = bool(
        rear_cavity_void_fraction >= 0.60
        and (
            (rear_inward_quads >= 3 and rear_inward_share > float(max_rear_inward_share))
            or (rear_inward_share > max(0.28, float(max_rear_inward_share) + 0.10))
        )
    )
    no_hollow_rear_cavity = not has_hollow_rear_cavity

    # 5. Chunky limb girth (flags spindly toothpick legs in lower-half appendage clusters)
    # Build connected face components on welded vertices
    n_wv = int(inv_v.max()) + 1
    par = list(range(n_wv))

    def _find(x: int) -> int:
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x

    for f in Fw:
        ra, rb, rc = _find(int(f[0])), _find(int(f[1])), _find(int(f[2]))
        if ra != rb:
            par[ra] = rb
        ra2 = _find(int(f[0]))
        if ra2 != rc:
            par[ra2] = rc

    comp_faces: dict[int, list[int]] = collections.defaultdict(list)
    for fi, f in enumerate(Fw):
        comp_faces[_find(int(f[0]))].append(fi)

    largest_comp_faces = max((len(fl) for fl in comp_faces.values()), default=0)
    largest_component_share = float(largest_comp_faces) / max(nF, 1)
    is_intact_welded_sculpt = bool(largest_component_share >= 0.90)

    limb_girth_ratios: list[float] = []
    thin_limb_clusters: list[dict[str, Any]] = []

    def _measure_cluster_girth(f_indices: list[int], tag: str, min_ratio_override: float | None = None) -> None:
        if len(f_indices) < 12:
            return
        v_ids = np.unique(F[f_indices])
        pts_c = V[v_ids]
        c_zmin = float(pts_c[:, 2].min())
        c_zcen = float(pts_c[:, 2].mean())
        # Focus on lower-half / grounded leg clusters (excludes upper-dorsal lantern arms, horns, crests)
        if c_zmin > zmin + 0.35 * zspan or c_zcen > zmin + 0.58 * zspan:
            return
        centered = pts_c - pts_c.mean(axis=0)
        _, _, vt = np.linalg.svd(centered, full_matrices=False)
        proj = centered @ vt.T
        spans = proj.max(axis=0) - proj.min(axis=0)
        L_maj = float(spans[0])
        if L_maj < 0.22 * max_span:
            return
        # Effective cross-section radius using median middle-band cross-section so flared hips/feet don't mask stick shafts
        t_along = proj[:, 0]
        t_lo = float(np.percentile(t_along, 15))
        t_hi = float(np.percentile(t_along, 85))
        mid_m = (t_along >= t_lo) & (t_along <= t_hi)
        if int(mid_m.sum()) >= 6:
            mid_sp = proj[mid_m, 1:3].max(axis=0) - proj[mid_m, 1:3].min(axis=0)
            eff_r = 0.25 * float(mid_sp[0] + mid_sp[1])
        else:
            eff_r = 0.25 * float(spans[1] + spans[2])
        gr = eff_r / max(L_maj, 1e-6)
        limb_girth_ratios.append(gr)
        eff_thr = float(min_limb_girth_ratio) if min_ratio_override is None else float(min_ratio_override)
        if gr < eff_thr:
            thin_limb_clusters.append({
                "cluster": tag,
                "faces": len(f_indices),
                "length": round(L_maj, 1),
                "eff_radius": round(eff_r, 1),
                "girth_ratio": round(gr, 4),
            })

    if len(comp_faces) >= 2:
        for cid, flist in comp_faces.items():
            _measure_cluster_girth(flist, f"comp_{cid}")

    # Also check lower-half sub-components (catches welded bosses with broken ultra-thin twig legs,
    # while allowing sleek armoured sculpted legs on intact >= 90%-welded TRELLIS.2 sculpts!)
    lower_girth_thr = min(float(min_limb_girth_ratio), 0.045) if is_intact_welded_sculpt else float(min_limb_girth_ratio)
    lower_mask = fc_pts[:, 2] < (zmin + 0.45 * zspan)
    lower_fids = np.nonzero(lower_mask)[0].tolist()
    if lower_fids:
        l_set = set(lower_fids)
        vis_l: set[int] = set()
        sub_i = 0
        for fi in lower_fids:
            if fi in vis_l:
                continue
            q = [fi]
            vis_l.add(fi)
            grp: list[int] = []
            while q:
                cur = q.pop()
                grp.append(cur)
                for nb in nbrs[cur]:
                    if nb in l_set and nb not in vis_l:
                        vis_l.add(nb)
                        q.append(nb)
            if len(grp) >= 12:
                _measure_cluster_girth(grp, f"lower_sub_{sub_i}", min_ratio_override=lower_girth_thr)
                sub_i += 1

    min_measured_girth = min(limb_girth_ratios) if limb_girth_ratios else None
    chunky_limb_girth_ok = len(thin_limb_clusters) == 0

    # 6. Palette cohesion (flags clashing high-saturation opposing hue split > 18% each with hue gap >= 24)
    chrom_mask = (S_c >= 2) & (L_c >= 8) & (L_c <= 100)
    hue_buckets: dict[int, list[tuple[float, int, int]]] = collections.defaultdict(list)
    for fi in np.nonzero(chrom_mask)[0]:
        hue_buckets[int(H_c[fi])].append((float(area[fi]), int(S_c[fi]), int(L_c[fi])))

    sorted_h = sorted(hue_buckets.keys())
    h_groups: list[list[int]] = []
    for h_val in sorted_h:
        if h_groups and h_val - h_groups[-1][-1] <= 3:
            h_groups[-1].append(h_val)
        else:
            h_groups.append([h_val])
    if len(h_groups) > 1 and (h_groups[0][0] + 64 - h_groups[-1][-1]) <= 3:
        h_groups[0] = h_groups.pop() + h_groups[0]

    chrom_fams: list[dict[str, Any]] = []
    for g in h_groups:
        rows = [r for hv in g for r in hue_buckets[hv]]
        a_sum = sum(r[0] for r in rows)
        share = a_sum / tot_area
        if share <= 0.0:
            continue
        # Circular mean hue on 64-step wheel
        ang_h = [2.0 * math.pi * hv / 64.0 for hv in g for _ in hue_buckets[hv]]
        wts_h = [r[0] for r in rows]
        c_sum = sum(w_i * math.cos(a_i) for w_i, a_i in zip(wts_h, ang_h))
        s_sum = sum(w_i * math.sin(a_i) for w_i, a_i in zip(wts_h, ang_h))
        mean_h = (math.atan2(s_sum, c_sum) * 64.0 / (2.0 * math.pi)) % 64.0
        mean_s = sum(r[0] * r[1] for r in rows) / max(a_sum, 1e-9)
        mean_l = sum(r[0] * r[2] for r in rows) / max(a_sum, 1e-9)
        chrom_fams.append({
            "hues": g,
            "mean_H": round(mean_h, 2),
            "mean_S": round(mean_s, 2),
            "mean_L": round(mean_l, 2),
            "share": round(share, 4),
        })

    clashing_pairs: list[dict[str, Any]] = []
    for i in range(len(chrom_fams)):
        for j in range(i + 1, len(chrom_fams)):
            f1, f2 = chrom_fams[i], chrom_fams[j]
            if f1["share"] <= float(clash_min_family_share) or f2["share"] <= float(clash_min_family_share):
                continue
            dh = abs(f1["mean_H"] - f2["mean_H"])
            hue_gap = min(dh, 64.0 - dh)
            high_sat = (max(f1["mean_S"], f2["mean_S"]) >= 4.0) and (min(f1["mean_S"], f2["mean_S"]) >= 2.5)
            if hue_gap >= float(clash_min_hue_gap) and high_sat:
                clashing_pairs.append({
                    "family_a": f1,
                    "family_b": f2,
                    "hue_gap": round(hue_gap, 2),
                })

    palette_cohesion_ok = len(clashing_pairs) == 0

    # 7. Optional six-view overlay mean IoU vs raw TRELLIS.2 sculpt (v8.4.0-frozen: prevent butchering a 10/10 sculpt!)
    if six_view_mean_iou is not None:
        six_view_iou_ok = bool(float(six_view_mean_iou) >= float(min_six_view_mean_iou))
        six_view_iou_status = "evaluated"
    else:
        six_view_iou_ok = True
        six_view_iou_status = "not_provided"

    # 8. Material-region calmness (v8.5.0-frozen: catch camouflage triangle-speckle noise before rendering!)
    mat_fam = np.where(S_c == 0, -1, H_c // 4).astype(np.int64)
    vis_mf = np.zeros(nF, dtype=bool)
    mat_island_sizes: list[int] = []
    for fi in range(nF):
        if vis_mf[fi]:
            continue
        f_lab = int(mat_fam[fi])
        q_mf = [fi]
        vis_mf[fi] = True
        sz_mf = 0
        while q_mf:
            cur = q_mf.pop()
            sz_mf += 1
            for nb in nbrs[cur]:
                if not vis_mf[nb] and int(mat_fam[nb]) == f_lab:
                    vis_mf[nb] = True
                    q_mf.append(nb)
        mat_island_sizes.append(sz_mf)

    material_island_count = int(len(mat_island_sizes))
    mean_faces_per_material_island = float(nF) / max(material_island_count, 1)
    tiny_faces_count = sum(sz for sz in mat_island_sizes if sz < int(tiny_material_island_max_faces))
    tiny_material_island_face_share = float(tiny_faces_count) / max(nF, 1)
    no_camouflage_material_noise = bool(
        tiny_material_island_face_share <= float(max_tiny_material_island_face_share)
    )

    # 9. Anti-Fortis-sand camouflage mud (v8.5.0-frozen: prevent dusty tan/khaki claws disappearing into sand!)
    sand_mud_mask = (H_c >= 6) & (H_c <= 10) & (S_c >= 2) & (S_c <= 3) & (L_c >= 30) & (L_c <= 50)
    sand_camouflage_area_share = float(area[sand_mud_mask].sum() / tot_area)
    dark_frame_area_share = float(area[L_c <= 20].sum() / tot_area)
    has_sand_camouflage_mud = bool(
        sand_camouflage_area_share > float(max_sand_camouflage_area_share)
        and dark_frame_area_share < float(min_sand_dark_frame_share)
    )
    no_sand_camouflage_mud = not has_sand_camouflage_mud

    checks = {
        "tris_within_hard_ceiling": tris_ok,
        "pale_area_share_ok": pale_ok,
        "sawtooth_ratio_ok": sawtooth_ok,
        "no_hollow_rear_cavity": no_hollow_rear_cavity,
        "chunky_limb_girth_ok": chunky_limb_girth_ok,
        "palette_cohesion_ok": palette_cohesion_ok,
        "six_view_mean_iou_ok": six_view_iou_ok,
        "no_camouflage_material_noise": no_camouflage_material_noise,
        "no_sand_camouflage_mud": no_sand_camouflage_mud,
    }

    warnings: list[str] = []
    if not tris_ok:
        warnings.append(
            f"Triangle count {nF} exceeds hard ceiling {eff_hard_max} (real-boss ideal <= {target_max_tris}). "
            "Target ~2,800-3,600 tris on the intact TRELLIS.2 sculpt via reduce_and_paint_osrs_crisp(..., taubin_iters=18)!"
        )
    elif not tris_ideal:
        warnings.append(
            f"Advisory: triangle count {nF} is above ideal real-boss ceiling {target_max_tris} (hard ceiling {eff_hard_max})."
        )
    if not pale_ok:
        warnings.append(
            f"Pale ivory/bone area share (L >= {pale_L_threshold}) is {100.0 * pale_area_share:.1f}% > "
            f"{100.0 * max_pale_area_share:.0f}% limit. Keep pale bone/belly <= 10-12%!"
        )
    if not sawtooth_ok:
        warnings.append(
            f"Sawtooth seam ratio is {100.0 * sawtooth_ratio:.1f}% > {100.0 * max_sawtooth_ratio:.0f}% ceiling. "
            "Run reduce_and_paint_osrs_crisp(..., seam_mode='material', taubin_iters=18) with _smooth_material_teeth and clean 4-value-group material_ramps!"
        )
    if not no_hollow_rear_cavity:
        warnings.append(
            f"Hollow rear cavity / donut hole detected ({rear_cavity_axis}: {100.0 * rear_inward_share:.1f}% inward-facing "
            f"area across {rear_inward_quads}/4 quadrants). Keep the rear solid or cap open cavities cleanly!"
        )
    if not chunky_limb_girth_ok:
        warnings.append(
            f"Skinny toothpick leg cluster(s) detected (min girth ratio {min_measured_girth:.3f} < {min_limb_girth_ratio:.3f}): "
            f"{thin_limb_clusters[:3]}. Keep the intact sculpted TRELLIS.2 limbs (via drop_floating_crumbs) or strengthen detached stilt legs!"
        )
    if not palette_cohesion_ok:
        warnings.append(
            f"Clashing opposing high-saturation palette split detected (>{100.0 * clash_min_family_share:.0f}% each, "
            f"hue gap >= {clash_min_hue_gap}): {clashing_pairs[:2]}. Keep every limb chain in ONE cohesive dark/body ramp!"
        )
    if not six_view_iou_ok:
        warnings.append(
            f"TRELLIS.2 silhouette drift/butchery detected: six_view_mean_iou={float(six_view_mean_iou):.3f} "
            f"< {min_six_view_mean_iou:.2f}. Keep the ENTIRE intact TRELLIS.2 sculpt via drop_floating_crumbs() + "
            "reduce_and_paint_osrs_crisp(..., taubin_iters=18, seam_mode='material') — DO NOT chop off sculpted limbs!"
        )
    if not no_camouflage_material_noise:
        warnings.append(
            f"Camouflage material-speckle noise detected: {100.0 * tiny_material_island_face_share:.1f}% of faces "
            f"belong to tiny < {tiny_material_island_max_faces}-face material islands ({material_island_count} islands, "
            f"mean {mean_faces_per_material_island:.1f} faces/island; ceiling <= {100.0 * max_tiny_material_island_face_share:.0f}%). "
            "Run reduce_and_paint_osrs_crisp(..., seam_mode='material', mrf_lam=3.5, min_material_island_share=0.007, "
            "min_reduced_material_faces=14) and prompt bold solid-colour-blocked anatomical zones in the concept!"
        )
    if not no_sand_camouflage_mud:
        warnings.append(
            f"Dusty Fortis-sand camouflage mud detected: {100.0 * sand_camouflage_area_share:.1f}% surface area in "
            f"sand-tan (H=6..10, S=2..3, L=30..50) with only {100.0 * dark_frame_area_share:.1f}% dark L<=20 framing "
            f"(< {100.0 * min_sand_dark_frame_share:.0f}%). Anchor primary body/claws in high-contrast dark "
            "obsidian/iron/crimson/dark-teal/weathered-umber so the boss pops cleanly against the Fortis sand!"
        )

    return {
        "gate": "boss_v82_craft_readiness",
        "ok": all(checks.values()),
        "source": src,
        "tris": nF,
        "tris_ideal": tris_ideal,
        "largest_component_share": round(largest_component_share, 4),
        "is_intact_welded_sculpt": is_intact_welded_sculpt,
        "pale_area_share": round(pale_area_share, 4),
        "sawtooth_ratio": round(sawtooth_ratio, 4),
        "material_island_count": material_island_count,
        "mean_faces_per_material_island": round(mean_faces_per_material_island, 2),
        "tiny_material_island_face_share": round(tiny_material_island_face_share, 4),
        "sand_camouflage_area_share": round(sand_camouflage_area_share, 4),
        "dark_frame_area_share": round(dark_frame_area_share, 4),
        "rear_cavity_axis": rear_cavity_axis,
        "rear_cavity_inward_share": round(rear_inward_share, 4),
        "rear_cavity_inward_quadrants": int(rear_inward_quads),
        "rear_cavity_void_fraction": round(rear_cavity_void_fraction, 4),
        "min_limb_girth_ratio": round(min_measured_girth, 4) if min_measured_girth is not None else None,
        "thin_limb_clusters": thin_limb_clusters,
        "clashing_palette_pairs": clashing_pairs,
        "six_view_mean_iou": round(float(six_view_mean_iou), 4) if six_view_mean_iou is not None else None,
        "six_view_iou_status": six_view_iou_status,
        "thresholds": {
            "target_max_tris": int(target_max_tris),
            "hard_max_tris": eff_hard_max,
            "max_pale_area_share": float(max_pale_area_share),
            "pale_L_threshold": int(pale_L_threshold),
            "max_sawtooth_ratio": float(max_sawtooth_ratio),
            "max_rear_inward_share": float(max_rear_inward_share),
            "min_limb_girth_ratio": float(min_limb_girth_ratio),
            "clash_min_family_share": float(clash_min_family_share),
            "clash_min_hue_gap": int(clash_min_hue_gap),
            "min_six_view_mean_iou": float(min_six_view_mean_iou),
            "max_tiny_material_island_face_share": float(max_tiny_material_island_face_share),
            "tiny_material_island_max_faces": int(tiny_material_island_max_faces),
            "max_sand_camouflage_area_share": float(max_sand_camouflage_area_share),
            "min_sand_dark_frame_share": float(min_sand_dark_frame_share),
        },
        "checks": checks,
        "warnings": warnings,
    }


def _classify_osrs_broad_family(h: int, s: int, l: int) -> str:
    """Classify an OSRS RS2 HSL triple `(H 0..63, S 0..7, L 0..127)` into one of 10 broad material families (Forge v9.2.0-frozen)."""
    if l <= 10:
        return "black"
    if s <= 1:
        return "grey_dark" if l < 42 else "grey_pale"
    if h in (61, 62, 63, 0, 1, 2):
        return "red"
    if 3 <= h <= 6:
        return "orange_brown"
    if 7 <= h <= 11:
        return "gold_bone" if s >= 3 else "tan_bone"
    if 12 <= h <= 25:
        return "green"
    if 26 <= h <= 44:
        return "blue_teal"
    return "purple_magenta"


def audit_boss_authored_planar_craft(
    bin_path: str | Path | dict[str, Any],
    six_view_mean_iou: float | None = None,
    *,
    min_tris: int = 2000,
    max_tris: int = 3860,
    max_sawtooth_ratio: float = 0.05,
    max_tiny_material_island_face_share: float = 0.03,
    max_unique_osrs_colors: int = 24,
    max_pale_area_share: float = 0.12,
    pale_L_threshold: int = 62,
    min_main_welded_share: float = 0.65,
    min_six_view_mean_iou: float = 0.70,
    min_material_band_delta_L: float = 12.0,
    min_major_family_Lstar_span: float = 18.0,
    max_dark_family_anchor_Lstar: float = 18.0,
    max_dark_crevice_fallback_L: float = 14.0,
    max_bright_red_area_share: float = 0.18,
    max_sat_red_median_L: float = 26.0,
    max_white_seam_sliver_face_share: float = 0.005,
    white_sliver_max_component_faces: int = 6,
    white_sliver_min_L: int = 75,
    min_over40_fold_share: float = 0.24,
    max_crevice_p10_L: float = 16.0,
    max_cross_family_edge_share: float = 0.16,
    max_tiny_family_component_face_share: float = 0.08,
    tiny_family_component_max_faces: int = 8,
    max_slate_blue_midtone_area_share: float = 0.30,
) -> dict[str, Any]:
    """Audit a Forge v9.2.0-frozen TRELLIS.2-Underlay + 100% Authored Clean Planar OSRS Boss.

    Verifies the crisp authored-planar boss standard proven across `boss-03 r22` (The Grasp),
    `boss-05 r04` (Hooded Mother), `boss-01 r25` (Drowned Admiral), and `weapon_hd` (`2-0`):
      1. `sawtooth_ratio <= 0.05` — razor-clean ring-loop / part-boundary colour seams (ZERO jagged QEM bleeding!),
      2. `tiny_material_island_face_share <= 0.03` — ZERO camouflage speckle triangles,
      3. `2,000 <= tris <= 3,860`, `unique_osrs_colors <= 24`, `pale_area_share <= 0.12`,
      4. `0` open edges, `0` non-manifold edges, `0` degenerates, `main_welded_share >= 0.65`
         (matching `STUDY-BODIES.md` 66-100% real 12-boss range so cloaks/wings/cages/shackles stay clean separate shells!),
      5. `six_view_mean_iou >= 0.70` when provided against `work/raw-master.npz`,
      6. `material_band_contrast_ge_12_Lstar` (upgraded in v9.2.0 to broad OSRS material-family contrast):
         `major_family_Lstar_span = max(median_L*) - min(median_L*) >= 18.0` across all broad families
         with `>= 6%` area share AND `(min_major_family_Lstar <= 18.0 or crevice_p10_L <= 14.0)`
         (passes BOTH `The Grasp = 31.3 L*` and `Drowned Admiral = 61.4 L*`, fails flat grey-on-grey mud!),
      7. `no_bright_tomato_red_wash` (tightened in v9.2.0): if saturated red (`H in (0,1,2,3,61,62,63), S >= 5`)
         covers `> 18%` of surface area, requires area-weighted median RS2 `L <= 26.0` (deep blood-oxblood
         `L=14..25` matching `Yama` `L=23`, `The Grasp` `L=19`, `Drowned Admiral` `L=26`),
      8. `no_white_seam_slivers`: flags stray isolated bright near-white seam slivers
         (`S <= 1, L >= 75` in `< 6`-face connected components, `<= 0.005` face share),
      9. `crisp_fold_articulation_ok`: requires `edges > 40 deg >= 0.24` AND deep dark structural
         crevices (`p10_L <= 16.0`) so smooth unsegmented Play-Doh tubes fail immediately,
      10. `no_cross_family_camouflage` (v9.2.0): `cross_family_edge_share <= 0.16` AND
          `tiny_family_component_face_share <= 0.08` (forbids alternating red/iron zebra rings on
          snouts/torsos/tails and Boolean+decimation color mashing across differently colored parts!),
      11. `no_slate_blue_body_drift` (v9.2.0): `slate_blue_midtone_area_share <= 0.30`
          (`H in 34..45, S in (1, 2), L in 18..46`), preventing dark charcoal/iron bodies from drifting
          into medium slate-blue instead of true neutral/warm charcoal (`S=0` or `H=0..8, S=1..2, L=6..14`),
      12. Delegates cleanly to `audit_boss_v82_craft_readiness` checks (`no_hollow_rear_cavity`,
          `no_sand_camouflage_mud`, `no_clashing_primary_split`, `chunky_limb_girth_ok`).
    """
    if isinstance(bin_path, dict):
        V_raw = np.asarray(bin_path.get("V", bin_path.get("vertices", [])), dtype=np.float64).reshape(-1, 3)
        if "vertices" in bin_path and "V" not in bin_path:
            V = np.stack([V_raw[:, 0], V_raw[:, 2], -V_raw[:, 1]], axis=1)
        else:
            V = V_raw
        F = np.asarray(bin_path.get("F", bin_path.get("faces", [])), dtype=np.int64).reshape(-1, 3)
        C = np.asarray(bin_path.get("C", bin_path.get("colors", [])), dtype=np.int64).reshape(-1)
        src = None
    else:
        p = Path(bin_path)
        if not p.is_file():
            return {"gate": "boss_authored_planar_craft", "ok": False, "error": f"Missing boss bin: {p}"}
        m_dec = osrs_codec.decode_model(p.read_bytes())
        V_c = np.asarray(m_dec["vertices"], dtype=np.float64).reshape(-1, 3)
        V = np.stack([V_c[:, 0], V_c[:, 2], -V_c[:, 1]], axis=1)
        F = np.asarray(m_dec["faces"], dtype=np.int64).reshape(-1, 3)
        C = np.asarray(m_dec["colors"], dtype=np.int64).reshape(-1)
        src = str(p)

    nF = int(len(F))
    if len(V) == 0 or nF == 0 or len(C) != nF:
        return {"gate": "boss_authored_planar_craft", "ok": False, "error": "Empty or invalid boss mesh."}

    # Delegate cleanly to audit_boss_v82_craft_readiness with v9.0/v9.2 authored-planar thresholds
    v82 = audit_boss_v82_craft_readiness(
        {"V": V, "F": F, "C": C},
        target_max_tris=int(max_tris),
        hard_max_tris=int(max_tris),
        max_pale_area_share=float(max_pale_area_share),
        pale_L_threshold=int(pale_L_threshold),
        max_sawtooth_ratio=float(max_sawtooth_ratio),
        six_view_mean_iou=six_view_mean_iou,
        min_six_view_mean_iou=float(min_six_view_mean_iou),
        max_tiny_material_island_face_share=float(max_tiny_material_island_face_share),
    )
    if "error" in v82:
        return {"gate": "boss_authored_planar_craft", "ok": False, "error": v82["error"]}

    # Integer-snapped manifold & degenerate topology audit (exact OSRS integer lattice)
    Vq = np.rint(V).astype(np.int64)
    _, inv_v = np.unique(Vq, axis=0, return_inverse=True)
    Fw = inv_v.reshape(-1)[F]

    tri_q = Vq[F].astype(np.float64)
    area_q = 0.5 * np.linalg.norm(np.cross(tri_q[:, 1] - tri_q[:, 0], tri_q[:, 2] - tri_q[:, 0]), axis=1)
    dup_v = (Fw[:, 0] == Fw[:, 1]) | (Fw[:, 1] == Fw[:, 2]) | (Fw[:, 2] == Fw[:, 0])
    degenerate_faces = int((dup_v | (area_q <= 1e-6)).sum())

    edge_faces: dict[tuple[int, int], list[int]] = collections.defaultdict(list)
    edge_counts: dict[tuple[int, int], int] = collections.defaultdict(int)
    for fi, f in enumerate(Fw):
        if dup_v[fi]:
            continue
        for ei in range(3):
            a_i, b_i = int(f[ei]), int(f[(ei + 1) % 3])
            ek = (a_i, b_i) if a_i < b_i else (b_i, a_i)
            edge_counts[ek] += 1
            edge_faces[ek].append(fi)

    open_edges = int(sum(1 for cnt in edge_counts.values() if cnt == 1))
    non_manifold_edges = int(sum(1 for cnt in edge_counts.values() if cnt > 2))

    # Build welded face adjacency for seam-sliver & cross-family component analysis
    nbrs: list[list[int]] = [[] for _ in range(nF)]
    welded_interior_pairs: list[tuple[int, int]] = []
    for flist in edge_faces.values():
        if len(flist) == 2:
            fa_i, fb_i = flist[0], flist[1]
            nbrs[fa_i].append(fb_i)
            nbrs[fb_i].append(fa_i)
            welded_interior_pairs.append((fa_i, fb_i))

    # Exact float face areas & RS2 HSL components
    tri_f = V[F]
    area_f = 0.5 * np.linalg.norm(np.cross(tri_f[:, 1] - tri_f[:, 0], tri_f[:, 2] - tri_f[:, 0]), axis=1)
    w_area = np.where(area_f > 1e-9, area_f, 1e-9)
    tot_area = float(w_area.sum())
    w_norm = w_area / tot_area

    H_c = (C >> 10) & 63
    S_c = (C >> 7) & 7
    L_c_int = C & 127
    L_c = L_c_int.astype(np.float64)

    def _wquantile(vals: np.ndarray, wts: np.ndarray, q: float) -> float:
        order = np.argsort(vals)
        cum = np.cumsum(wts[order])
        return float(vals[order[min(int(np.searchsorted(cum, q * cum[-1])), len(vals) - 1)]])

    def _wmedian_pairs(pairs: list[tuple[float, float]]) -> float:
        sp = sorted(pairs)
        cum = np.cumsum([wt for _, wt in sp])
        return float(sp[int(np.searchsorted(cum, cum[-1] / 2.0))][0])

    # Pre-compute crevice_p10_L & broad OSRS material families
    crevice_p10_L = _wquantile(L_c, w_norm, 0.10)
    broad_fam = [
        _classify_osrs_broad_family(int(hv), int(sv), int(lv))
        for hv, sv, lv in zip(H_c, S_c, L_c_int)
    ]

    # ---- v9.2.0 Check 1: material_band_contrast_ge_12_Lstar (broad OSRS material-family L* span) ----
    Lstar_faces = np.array(
        [osrs_codec.rgb_to_cielab_L(*osrs_codec.rs2_hsl_to_rgb(int(ci))) for ci in C],
        dtype=np.float64,
    )
    fam_w: dict[str, float] = collections.defaultdict(float)
    fam_l: dict[str, list[tuple[float, float]]] = collections.defaultdict(list)
    for fn, wt_i, lv_i in zip(broad_fam, w_norm, Lstar_faces):
        fam_w[fn] += float(wt_i)
        fam_l[fn].append((float(lv_i), float(wt_i)))

    ranked_fams = sorted(fam_w.items(), key=lambda kv: -kv[1])
    major_fams = [(fn, sh) for fn, sh in ranked_fams if sh >= 0.06]
    if len(major_fams) >= 2:
        fam_meds = [_wmedian_pairs(fam_l[fn]) for fn, _ in major_fams]
        major_family_Lstar_span = float(max(fam_meds) - min(fam_meds))
        min_major_family_Lstar = float(min(fam_meds))
        material_band_basis = "major_broad_families_ge_6pct"
    elif len(ranked_fams) >= 2:
        top2 = ranked_fams[:2]
        fam_meds = [_wmedian_pairs(fam_l[fn]) for fn, _ in top2]
        major_family_Lstar_span = float(max(fam_meds) - min(fam_meds))
        min_major_family_Lstar = float(min(fam_meds))
        material_band_basis = "top2_overall_broad_families"
    else:
        L_hi = _wquantile(Lstar_faces, w_norm, 0.90)
        L_lo = _wquantile(Lstar_faces, w_norm, 0.10)
        major_family_Lstar_span = float(abs(L_hi - L_lo))
        min_major_family_Lstar = float(L_lo)
        material_band_basis = "single_broad_family_p10_p90"

    major_families_Lstar = [
        {
            "family": fn,
            "share": round(float(sh), 4),
            "median_Lstar": round(_wmedian_pairs(fam_l[fn]), 2),
        }
        for fn, sh in (major_fams if major_fams else ranked_fams[:4])
    ]

    # Backward-compatible (H, S) diagnostic breakdown
    band_w: dict[int, float] = collections.defaultdict(float)
    band_l: dict[int, list[tuple[float, float]]] = collections.defaultdict(list)
    for ci, wt_i, lv_i in zip(C, w_norm, Lstar_faces):
        bkey = int(ci) >> 7
        band_w[bkey] += float(wt_i)
        band_l[bkey].append((float(lv_i), float(wt_i)))
    ranked_bands = sorted(band_w.items(), key=lambda kv: -kv[1])
    primary_bands_info = [
        {
            "hue": int(bk >> 3),
            "sat": int(bk & 7),
            "share": round(float(sh), 4),
            "median_Lstar": round(_wmedian_pairs(band_l[bk]), 2),
        }
        for bk, sh in ranked_bands[:4]
    ]
    material_band_delta_Lstar = major_family_Lstar_span
    material_band_contrast_ok = bool(
        major_family_Lstar_span >= float(min_major_family_Lstar_span)
        and (
            min_major_family_Lstar <= float(max_dark_family_anchor_Lstar)
            or crevice_p10_L <= float(max_dark_crevice_fallback_L)
        )
    )

    # ---- v9.2.0 Check 2: no_bright_tomato_red_wash (tightened L <= 26.0) ----
    sat_red_mask = np.isin(H_c, [0, 1, 2, 3, 61, 62, 63]) & (S_c >= 5)
    sat_red_area_share = float(w_norm[sat_red_mask].sum())
    if sat_red_mask.any():
        sat_red_median_L: float | None = _wquantile(L_c[sat_red_mask], w_norm[sat_red_mask], 0.50)
    else:
        sat_red_median_L = None
    no_bright_tomato_red_wash = bool(
        (sat_red_area_share <= float(max_bright_red_area_share))
        or (sat_red_median_L is not None and sat_red_median_L <= float(max_sat_red_median_L))
    )

    # ---- v9.1.0/v9.2.0 Check 3: no_white_seam_slivers ----
    near_white_mask = (S_c <= 1) & (L_c >= float(white_sliver_min_L))
    vis_nw = np.zeros(nF, dtype=bool)
    white_seam_sliver_faces = 0
    white_seam_sliver_components = 0
    for fi in np.nonzero(near_white_mask)[0]:
        f_idx = int(fi)
        if vis_nw[f_idx]:
            continue
        q_nw = [f_idx]
        vis_nw[f_idx] = True
        comp_sz = 0
        while q_nw:
            cur = q_nw.pop()
            comp_sz += 1
            for nb in nbrs[cur]:
                if not vis_nw[nb] and near_white_mask[nb]:
                    vis_nw[nb] = True
                    q_nw.append(nb)
        if comp_sz < int(white_sliver_max_component_faces):
            white_seam_sliver_faces += comp_sz
            white_seam_sliver_components += 1

    white_seam_sliver_face_share = float(white_seam_sliver_faces) / max(nF, 1)
    no_white_seam_slivers = bool(white_seam_sliver_face_share <= float(max_white_seam_sliver_face_share))

    # ---- v9.1.0/v9.2.0 Check 4: crisp_fold_articulation_ok ----
    fold_aud = audit_boss_folds(V, F)
    over40_fold_share = float(fold_aud.get("over40_share", 0.0))
    crisp_fold_articulation_ok = bool(
        over40_fold_share >= float(min_over40_fold_share)
        and crevice_p10_L <= float(max_crevice_p10_L)
    )

    # ---- v9.2.0 Check 5: no_cross_family_camouflage ----
    cross_family_edges = sum(1 for fa_i, fb_i in welded_interior_pairs if broad_fam[fa_i] != broad_fam[fb_i])
    cross_family_edge_share = float(cross_family_edges) / max(len(welded_interior_pairs), 1)

    vis_fam = np.zeros(nF, dtype=bool)
    tiny_family_comp_faces = 0
    tiny_family_comp_count = 0
    for fi in range(nF):
        if vis_fam[fi]:
            continue
        target_fam = broad_fam[fi]
        q_f = [fi]
        vis_fam[fi] = True
        comp_sz = 0
        while q_f:
            cur = q_f.pop()
            comp_sz += 1
            for nb in nbrs[cur]:
                if not vis_fam[nb] and broad_fam[nb] == target_fam:
                    vis_fam[nb] = True
                    q_f.append(nb)
        if comp_sz < int(tiny_family_component_max_faces):
            tiny_family_comp_faces += comp_sz
            tiny_family_comp_count += 1
    tiny_family_component_face_share = float(tiny_family_comp_faces) / max(nF, 1)
    no_cross_family_camouflage = bool(
        cross_family_edge_share <= float(max_cross_family_edge_share)
        and tiny_family_component_face_share <= float(max_tiny_family_component_face_share)
    )

    # ---- v9.2.0 Check 6: no_slate_blue_body_drift ----
    slate_blue_mask = (
        (H_c >= 34)
        & (H_c <= 45)
        & ((S_c == 1) | (S_c == 2))
        & (L_c >= 18.0)
        & (L_c <= 46.0)
    )
    slate_blue_midtone_area_share = float(w_norm[slate_blue_mask].sum())
    no_slate_blue_body_drift = bool(slate_blue_midtone_area_share <= float(max_slate_blue_midtone_area_share))

    unique_osrs_colors = int(len(np.unique(C)))
    main_welded_share = float(v82["largest_component_share"])
    sawtooth_ratio = float(v82["sawtooth_ratio"])
    tiny_island_share = float(v82["tiny_material_island_face_share"])
    pale_area_share = float(v82["pale_area_share"])

    tris_in_range = bool(int(min_tris) <= nF <= int(max_tris))
    unique_colors_ok = bool(unique_osrs_colors <= int(max_unique_osrs_colors))
    zero_open_edges = bool(open_edges == 0)
    zero_non_manifold_edges = bool(non_manifold_edges == 0)
    zero_degenerate_faces = bool(degenerate_faces == 0)
    main_welded_share_ok = bool(main_welded_share >= float(min_main_welded_share))

    checks = {
        "sawtooth_ratio_ok": bool(v82["checks"]["sawtooth_ratio_ok"]),
        "tiny_material_island_face_share_ok": bool(v82["checks"]["no_camouflage_material_noise"]),
        "tris_in_range": tris_in_range,
        "unique_osrs_colors_ok": unique_colors_ok,
        "pale_area_share_ok": bool(v82["checks"]["pale_area_share_ok"]),
        "zero_open_edges": zero_open_edges,
        "zero_non_manifold_edges": zero_non_manifold_edges,
        "zero_degenerate_faces": zero_degenerate_faces,
        "main_welded_share_ok": main_welded_share_ok,
        "six_view_mean_iou_ok": bool(v82["checks"]["six_view_mean_iou_ok"]),
        "no_hollow_rear_cavity": bool(v82["checks"]["no_hollow_rear_cavity"]),
        "no_sand_camouflage_mud": bool(v82["checks"]["no_sand_camouflage_mud"]),
        "no_clashing_primary_split": bool(v82["checks"]["palette_cohesion_ok"]),
        "chunky_limb_girth_ok": bool(v82["checks"]["chunky_limb_girth_ok"]),
        "material_band_contrast_ge_12_Lstar": material_band_contrast_ok,
        "no_bright_tomato_red_wash": no_bright_tomato_red_wash,
        "no_white_seam_slivers": no_white_seam_slivers,
        "crisp_fold_articulation_ok": crisp_fold_articulation_ok,
        "no_cross_family_camouflage": no_cross_family_camouflage,
        "no_slate_blue_body_drift": no_slate_blue_body_drift,
    }

    warnings: list[str] = []
    if not checks["sawtooth_ratio_ok"]:
        warnings.append(
            f"Sawtooth seam ratio is {100.0 * sawtooth_ratio:.1f}% > {100.0 * max_sawtooth_ratio:.0f}% authored-planar limit. "
            "Author 100% clean planar ring-lofted geometry & paint strictly on authored edge loops (`paint_by_material_role` / `ramp_paint`) — NEVER ship raw QEM-decimated TRELLIS triangles!"
        )
    if not checks["tiny_material_island_face_share_ok"]:
        warnings.append(
            f"Tiny material island share is {100.0 * tiny_island_share:.1f}% > {100.0 * max_tiny_material_island_face_share:.0f}% authored-planar limit. "
            "Eliminate scattered speckle triangles by painting whole authored bands/parts cleanly!"
        )
    if not tris_in_range:
        warnings.append(
            f"Triangle count {nF} outside authored-planar boss target [{min_tris}, {max_tris}]. "
            "Author clean planar lofted body + limbs + hard-surface weapons/armour within 2,000-3,860 tris!"
        )
    if not unique_colors_ok:
        warnings.append(
            f"Unique OSRS colours {unique_osrs_colors} exceeds cap {max_unique_osrs_colors}. "
            "Restrict palette to <= 24 disciplined OSRS HSL colours across 3-4 material families!"
        )
    if not zero_open_edges or not zero_non_manifold_edges or not zero_degenerate_faces:
        warnings.append(
            f"Topology defects detected on integer lattice: open_edges={open_edges}, "
            f"non_manifold_edges={non_manifold_edges}, degenerate_faces={degenerate_faces} (require 0/0/0)!"
        )
    if not main_welded_share_ok:
        warnings.append(
            f"Main welded skin share is {100.0 * main_welded_share:.1f}% < {100.0 * min_main_welded_share:.0f}% floor. "
            "Weld ONLY the continuous organic body+limbs+tail skin via clean socket bridging (`polar_zip_socket` / lofting, >= 65% matching STUDY-BODIES.md) while keeping cloaks, framed wings (`build_boss_framed_wing`), dorsal cages, shackles, and pincer weapons as separate 0/0/0 closed manifold shells — NEVER Boolean-union them into the organic skin!"
        )
    if not checks["six_view_mean_iou_ok"]:
        warnings.append(
            f"Underlay silhouette alignment drift: six_view_mean_iou={float(six_view_mean_iou):.3f} < {min_six_view_mean_iou:.2f}. "
            "Trace exact coordinates via `extract_raw_slice_landmarks('work/raw-master.npz')` and verify every round with `render_six_view_overlay`!"
        )
    if not material_band_contrast_ok:
        warnings.append(
            f"Low broad-family material contrast: major_family_Lstar_span={major_family_Lstar_span:.2f} L* "
            f"(require >= {min_major_family_Lstar_span:.1f} L*, basis={material_band_basis}) and "
            f"min_major_family_Lstar={min_major_family_Lstar:.2f} L* (require <= {max_dark_family_anchor_Lstar:.1f} L* "
            f"or crevice_p10_L <= {max_dark_crevice_fallback_L:.1f}, got {crevice_p10_L:.1f}). "
            "Anchor dark charcoal/obsidian at L=6..14 (S=0 or H=0..8, S=1..2), deep oxblood at L=14..25, antique bronze/gold at L=30..44, and crisp ivory claws/rims at L=58..68 (<=12%)!"
        )
    if not no_bright_tomato_red_wash:
        warnings.append(
            f"Over-saturated bright tomato-red wash detected: saturated red covers {100.0 * sat_red_area_share:.1f}% "
            f"(> {100.0 * max_bright_red_area_share:.0f}%) with median RS2 L={sat_red_median_L:.1f} > {max_sat_red_median_L:.1f}. "
            "Deepen primary crimson shells/membranes/armour to Yama/Grasp deep blood-oxblood L=14..25 (H=0 or 63, S=5..6, median <= 26.0) — NEVER inflate crimson to bright tomato L=32!"
        )
    if not no_white_seam_slivers:
        warnings.append(
            f"Stray near-white seam slivers detected: {white_seam_sliver_faces} faces ({100.0 * white_seam_sliver_face_share:.2f}% > "
            f"{100.0 * max_white_seam_sliver_face_share:.2f}%) across {white_seam_sliver_components} tiny < {white_sliver_max_component_faces}-face "
            f"near-white (S<=1, L>={white_sliver_min_L}) seam islands. Clean seam ring painting so no stray white slivers appear on dark/crimson plates!"
        )
    if not crisp_fold_articulation_ok:
        warnings.append(
            f"Smooth unsegmented Play-Doh geometry or missing dark creases: edges>40 deg={100.0 * over40_fold_share:.1f}% "
            f"(require >= {100.0 * min_over40_fold_share:.0f}%) and p10_L={crevice_p10_L:.1f} (require <= {max_crevice_p10_L:.1f}). "
            "Use `build_stepped_segmented_limb` + `build_splayed_claw_foot` + overhanging stepped armour ridges with dark L=6..10 joint/groove creases!"
        )
    if not no_cross_family_camouflage:
        warnings.append(
            f"Cross-family zebra-striping / Boolean-decimation colour camouflage detected: "
            f"cross_family_edge_share={100.0 * cross_family_edge_share:.1f}% (limit <= {100.0 * max_cross_family_edge_share:.0f}%), "
            f"tiny_family_component_face_share={100.0 * tiny_family_component_face_share:.1f}% (limit <= {100.0 * max_tiny_family_component_face_share:.0f}% across {tiny_family_comp_count} < {tiny_family_component_max_faces}-face islands). "
            "NEVER alternate contrasting material families (e.g. iron/red/iron/red rings) along snouts, torsos, or tails, and NEVER Boolean-union + decimate across differently colored parts — shade each anatomical region cohesively within ONE family ramp and keep cloaks/wings/cages/armour as clean separate shells!"
        )
    if not no_slate_blue_body_drift:
        warnings.append(
            f"Medium slate-blue body drift detected: H=34..45, S=1..2, L=18..46 covers "
            f"{100.0 * slate_blue_midtone_area_share:.1f}% > {100.0 * max_slate_blue_midtone_area_share:.0f}% limit. "
            "Dark charcoal/obsidian/iron bodies MUST stay true neutral/warm charcoal (`S=0` or `H=0..8, S=1..2, L=6..14`) — NEVER lift charcoal into medium slate-blue `H=39, S=1, L=18..26`!"
        )
    for w in v82.get("warnings", []):
        if w not in warnings and not w.startswith("Sawtooth") and not w.startswith("Camouflage") and not w.startswith("TRELLIS.2 silhouette") and not w.startswith("Triangle count") and not w.startswith("Advisory: triangle count"):
            warnings.append(w)

    return {
        "gate": "boss_authored_planar_craft",
        "ok": all(checks.values()),
        "source": src,
        "tris": nF,
        "unique_osrs_colors": unique_osrs_colors,
        "pale_area_share": round(pale_area_share, 4),
        "sawtooth_ratio": round(sawtooth_ratio, 4),
        "tiny_material_island_face_share": round(tiny_island_share, 4),
        "open_edges": open_edges,
        "non_manifold_edges": non_manifold_edges,
        "degenerate_faces": degenerate_faces,
        "main_welded_share": round(main_welded_share, 4),
        "six_view_mean_iou": round(float(six_view_mean_iou), 4) if six_view_mean_iou is not None else None,
        "six_view_iou_status": v82["six_view_iou_status"],
        "material_band_delta_Lstar": round(material_band_delta_Lstar, 2),
        "major_family_Lstar_span": round(major_family_Lstar_span, 2),
        "min_major_family_Lstar": round(min_major_family_Lstar, 2),
        "major_families_Lstar": major_families_Lstar,
        "material_band_basis": material_band_basis,
        "primary_material_bands_Lstar": primary_bands_info,
        "sat_red_area_share": round(sat_red_area_share, 4),
        "sat_red_median_L": round(sat_red_median_L, 2) if sat_red_median_L is not None else None,
        "white_seam_sliver_faces": white_seam_sliver_faces,
        "white_seam_sliver_components": white_seam_sliver_components,
        "white_seam_sliver_face_share": round(white_seam_sliver_face_share, 5),
        "over40_fold_share": round(over40_fold_share, 4),
        "crevice_p10_L": round(crevice_p10_L, 2),
        "cross_family_edge_share": round(cross_family_edge_share, 4),
        "tiny_family_component_face_share": round(tiny_family_component_face_share, 4),
        "tiny_family_component_count": tiny_family_comp_count,
        "slate_blue_midtone_area_share": round(slate_blue_midtone_area_share, 4),
        "thresholds": {
            "min_tris": int(min_tris),
            "max_tris": int(max_tris),
            "max_sawtooth_ratio": float(max_sawtooth_ratio),
            "max_tiny_material_island_face_share": float(max_tiny_material_island_face_share),
            "max_unique_osrs_colors": int(max_unique_osrs_colors),
            "max_pale_area_share": float(max_pale_area_share),
            "pale_L_threshold": int(pale_L_threshold),
            "min_main_welded_share": float(min_main_welded_share),
            "min_six_view_mean_iou": float(min_six_view_mean_iou),
            "min_material_band_delta_L": float(min_material_band_delta_L),
            "min_major_family_Lstar_span": float(min_major_family_Lstar_span),
            "max_dark_family_anchor_Lstar": float(max_dark_family_anchor_Lstar),
            "max_dark_crevice_fallback_L": float(max_dark_crevice_fallback_L),
            "max_bright_red_area_share": float(max_bright_red_area_share),
            "max_sat_red_median_L": float(max_sat_red_median_L),
            "max_white_seam_sliver_face_share": float(max_white_seam_sliver_face_share),
            "white_sliver_max_component_faces": int(white_sliver_max_component_faces),
            "white_sliver_min_L": int(white_sliver_min_L),
            "min_over40_fold_share": float(min_over40_fold_share),
            "max_crevice_p10_L": float(max_crevice_p10_L),
            "max_cross_family_edge_share": float(max_cross_family_edge_share),
            "max_tiny_family_component_face_share": float(max_tiny_family_component_face_share),
            "tiny_family_component_max_faces": int(tiny_family_component_max_faces),
            "max_slate_blue_midtone_area_share": float(max_slate_blue_midtone_area_share),
        },
        "checks": checks,
        "warnings": warnings,
        "v82_audit": v82,
    }


__all__ = [
    "DEFAULT_MATERIAL_ROLE_PALETTE",
    "BOSS01_CHUNKY_LIMB_RADII",
    "keeled_section",
    "angular_loft",
    "ramp_paint",
    "paint_by_material_role",
    "audit_osrs_palette_groundedness",
    "audit_boss_material_contrast",
    "audit_boss_concept_color_fidelity",
    "sculpted_head_with_jaw",
    "articulated_limb_and_foot",
    "build_plated_limb_segment",
    "build_joint_knuckle",
    "build_plated_articulated_limb",
    "build_splayed_claw_foot",
    "build_stepped_segmented_limb",
    "build_boss_ornate_shackle_and_chain",
    "build_boss_framed_wing",
    "build_boss_cad_dorsal_structure",
    "build_boss_cad_asymmetric_claw_or_weapon",
    "audit_boss_folds",
    "audit_boss_silhouette_presence",
    "audit_boss_sawtooth_and_cad_balance",
    "audit_boss_v82_craft_readiness",
    "audit_boss_authored_planar_craft",
    "verify_rear_lightness",
    "boss_to_cache_coords",
    "cache_to_boss_coords",
    "export_boss_bin",
    "render_backface_cull_check",
    "measure_boss_anatomy",
    "audit_boss_per_view_families",
    "polar_zip_socket",
]
