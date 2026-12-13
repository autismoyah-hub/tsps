"""Portable Fable Boss Attack VFX & SpotAnim Craft Toolkit (`asset_forge.fable_craft.vfx_kit`) — Forge v7.1-frozen.

100% portable, cache-path-agnostic implementation of Fable's Goal v6 `vfx-01..03` (3/3 Strong)
sequenced 5-stage boss attack VFX craft system:
  - 5-stage kit (`charge`, `projectile`, `warning`, `impact`, `hazard`) with one dominant threat
    hue in 4–5 wide lightness steps (`min_delta_L >= 14`), opaque core (`alpha=0`) + translucent
    outer shell (`alpha 70–210`), and dramatic multi-piece post-peak breakup/dispersion (`>= 8`
    rising fragments fading cleanly by alpha while a spreading ground hazard persists).
  - `build_five_stage_vfx_kit(...)`: authors all 5 labelled rev-239 meshes + multi-cycle post-peak
    breakup/dispersion frames.
  - `verify_vfx_motion_breakup(...)`: audits post-peak breakup fragments (`>= 8` distinct pieces)
    and verifies the longest identical consecutive post-peak outline run is `<= 2` cycles (blocking
    frozen static pops that merely scale down!).
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from .. import osrs_codec
from .mesh_kit import Mesh, connected_components, pack

VFX_STAGES: tuple[str, ...] = ("charge", "projectile", "warning", "impact", "hazard")

DEFAULT_VFX_RAMP: dict[str, tuple[int, int, int]] = {
    "core_hot": (21, 7, 74),      # bright venom green core
    "mid_body": (21, 6, 54),      # primary threat body
    "outer_wisp": (22, 5, 38),    # translucent outer sheath
    "rim_dark": (22, 4, 22),      # high-contrast outline edge
    "ember_tip": (18, 7, 82),     # rising fragment highlight
}


def _add_tapered_shard(
    m: Mesh,
    origin: tuple[float, float, float],
    direction: tuple[float, float, float],
    length: float,
    radius: float,
    col: int,
    *,
    sides: int = 4,
    part_name: str = "shard",
) -> None:
    prev = m.part
    m.part = part_name
    O = np.asarray(origin, dtype=np.float64)
    d = np.asarray(direction, dtype=np.float64)
    dn = float(np.linalg.norm(d))
    d = d / max(dn, 1e-9)
    ref = np.array([0.0, 1.0, 0.0]) if abs(d[1]) < 0.85 else np.array([1.0, 0.0, 0.0])
    u = np.cross(d, ref)
    u /= max(float(np.linalg.norm(u)), 1e-9)
    v = np.cross(d, u)

    n = max(3, int(sides))
    ring = m.vs([O + float(radius) * (math.cos(2.0 * math.pi * k / n) * u + math.sin(2.0 * math.pi * k / n) * v) for k in range(n)])
    tip = m.v(O + d * float(length))
    tail = m.v(O - d * (0.28 * float(length)))
    for k in range(n):
        kn = (k + 1) % n
        m.tri(ring[k], ring[kn], tip, col, ("from", tuple(O)))
        m.tri(ring[kn], ring[k], tail, col, ("from", tuple(O)))
    m.part = prev


def _add_lobed_ring(
    m: Mesh,
    y_up: float,
    r_inner: float,
    r_outer: float,
    col: int,
    *,
    n_seg: int = 14,
    lobe_amp: float = 0.16,
    lobe_freq: int = 5,
    part_name: str = "hazard",
) -> None:
    prev = m.part
    m.part = part_name
    in_pts = []
    out_pts = []
    for k in range(n_seg):
        th = 2.0 * math.pi * k / n_seg
        mod = 1.0 + float(lobe_amp) * math.sin(float(lobe_freq) * th)
        in_pts.append((float(r_inner) * mod * math.cos(th), float(y_up), float(r_inner) * mod * math.sin(th)))
        out_pts.append((float(r_outer) * mod * math.cos(th), float(y_up), float(r_outer) * mod * math.sin(th)))
    r0 = m.vs(in_pts)
    r1 = m.vs(out_pts)
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        m.quad(r0[k], r0[kn], r1[kn], r1[k], col, (0.0, 1.0, 0.0))
    m.part = prev


def build_post_peak_breakup_frames(
    *,
    n_fragments: int = 10,
    n_cycles: int = 12,
    peak_cycle: int = 4,
    hue: int = 21,
    sat: int = 6,
) -> dict[str, Any]:
    """Generate multi-piece post-peak breakup/dispersion geometry + per-cycle vertex/alpha keyframes.

    Every post-peak cycle actively lifts, spreads, rotates, and fades `>= 8` distinct disconnected
    ember/droplet fragments while expanding a ground hazard ring so consecutive outlines change cleanly.
    """
    nf = max(8, int(n_fragments))
    nc = max(peak_cycle + 4, int(n_cycles))
    col_core = pack(hue, min(7, sat + 1), 72)
    col_mid = pack(hue, sat, 52)
    col_dark = pack(hue, max(2, sat - 2), 24)

    m = Mesh("impact_breakup")
    frag_vert_ranges: list[tuple[int, int, float, float]] = []
    # Central eruptive core (shrinks/sinks after peak)
    v0_core = len(m.V)
    _add_tapered_shard(m, (0.0, 24.0, 0.0), (0.0, 1.0, 0.0), length=96.0, radius=26.0, col=col_core, sides=6, part_name="core")
    v1_core = len(m.V)

    # Disconnected multi-piece rising breakup fragments (each an independent closed 3D shell!)
    for fi in range(nf):
        th = 2.0 * math.pi * fi / nf + 0.25 * (fi % 2)
        r_start = 18.0 + 10.0 * (fi % 3)
        y_start = 18.0 + 14.0 * ((fi * 3) % 4)
        vs = len(m.V)
        ox, oz = r_start * math.cos(th), r_start * math.sin(th)
        _add_tapered_shard(
            m,
            (ox, y_start, oz),
            (0.42 * math.cos(th), 0.90, 0.42 * math.sin(th)),
            length=22.0 + 6.0 * (fi % 3),
            radius=6.5 + 2.0 * (fi % 2),
            col=col_core if fi % 2 == 0 else col_mid,
            sides=4,
            part_name=f"fragment_{fi:02d}",
        )
        ve = len(m.V)
        frag_vert_ranges.append((vs, ve, th, 1.0 + 0.18 * (fi % 3)))

    # Ground splash ring (spreads outward on floor y=18u to clear object-built floors)
    v0_ring = len(m.V)
    _add_lobed_ring(m, y_up=18.0, r_inner=24.0, r_outer=62.0, col=col_dark, part_name="hazard_ring")
    v1_ring = len(m.V)

    V_rest, F, C, _, PART = m.arrays()
    alphas_by_cycle: list[np.ndarray] = []
    frames_V: list[np.ndarray] = []
    face_is_frag = np.array([p.startswith("fragment_") for p in PART], dtype=bool)
    face_is_ring = np.array([p == "hazard_ring" for p in PART], dtype=bool)

    for cyc in range(nc):
        Vf = V_rest.copy()
        Af = np.zeros(len(F), dtype=np.int64)
        if cyc <= peak_cycle:
            u = cyc / float(max(peak_cycle, 1))
            # Fast overshoot burst (y scale 0.35 -> 1.18 at peak)
            sc = 0.35 + 0.83 * (u ** 0.7)
            Vf[:, 0] *= sc
            Vf[:, 2] *= sc
            Vf[:, 1] = 16.0 + (Vf[:, 1] - 16.0) * sc
            Af[face_is_frag] = int(round(160 * (1.0 - u)))
            Af[face_is_ring] = int(round(120 * (1.0 - 0.6 * u)))
        else:
            # Post-peak breakup & dispersion: fragments launch outward & upward while fading cleanly!
            post_t = (cyc - peak_cycle) / float(max(nc - 1 - peak_cycle, 1))
            # Core sinks & narrows
            Vf[v0_core:v1_core, 1] -= 42.0 * post_t
            Vf[v0_core:v1_core, 0] *= max(0.20, 1.0 - 0.72 * post_t)
            Vf[v0_core:v1_core, 2] *= max(0.20, 1.0 - 0.72 * post_t)
            # Each fragment disperses radially + lifts on a distinct ballistic arc
            for vs, ve, th, spd in frag_vert_ranges:
                rad_disp = (28.0 + 72.0 * post_t) * spd
                y_lift = (95.0 * post_t - 22.0 * (post_t ** 2)) * spd
                Vf[vs:ve, 0] += rad_disp * math.cos(th)
                Vf[vs:ve, 2] += rad_disp * math.sin(th)
                Vf[vs:ve, 1] += y_lift
            # Ground hazard spreads outward and persists
            spread = 1.0 + 0.58 * post_t
            Vf[v0_ring:v1_ring, 0] *= spread
            Vf[v0_ring:v1_ring, 2] *= spread
            Af[face_is_frag] = int(np.clip(round(40 + 195 * post_t), 0, 235))
            Af[face_is_ring] = int(np.clip(round(75 + 90 * post_t), 0, 210))
            Af[~(face_is_frag | face_is_ring)] = int(np.clip(round(30 + 190 * post_t), 0, 235))

        frames_V.append(Vf)
        alphas_by_cycle.append(Af)

    return {
        "V_rest": V_rest,
        "F": F,
        "C": C,
        "PART": PART,
        "frames_V": frames_V,
        "alphas_by_cycle": alphas_by_cycle,
        "peak_cycle": int(peak_cycle),
        "n_fragments": nf,
        "n_cycles": nc,
    }


def build_five_stage_vfx_kit(
    out_dir: str | Path,
    *,
    kit_name: str = "boss_vfx",
    hue: int = 21,
    sat: int = 6,
    n_breakup_fragments: int = 10,
) -> dict[str, Any]:
    """Build all 5 sequenced boss attack VFX stages (`charge`, `projectile`, `warning`, `impact`, `hazard`) as rev-239 `.bin`s."""
    dst = Path(out_dir)
    dst.mkdir(parents=True, exist_ok=True)
    col_hot = pack(hue, min(7, sat + 1), 74)
    col_mid = pack(hue, sat, 54)
    col_outer = pack(hue, max(2, sat - 1), 38)
    col_dark = pack(hue, max(1, sat - 2), 20)

    written: dict[str, dict[str, Any]] = {}

    def _write_mesh(stage: str, m: Mesh, alpha_by_part: dict[str, int] | None = None) -> None:
        V, F, C, FL, PART = m.arrays()
        # Convert Y-up authoring -> OSRS Y-down cache coords
        Vc = np.column_stack([V[:, 0], -V[:, 1], V[:, 2]])
        Vq = np.rint(Vc).astype(np.int32)
        amap = alpha_by_part or {}
        alphas = [int(amap.get(p, 0)) for p in PART]
        payload = {
            "vertices": [(int(v[0]), int(v[1]), int(v[2])) for v in Vq],
            "faces": [(int(a), int(b), int(c)) for a, b, c in F],
            "colors": [int(c) for c in C],
            "render_types": [int(x) for x in FL],
            "alphas": alphas,
            "vertex_skins": [1] * len(Vq),
            "face_skins": [1] * len(F),
        }
        bp = dst / f"{kit_name}_{stage}.bin"
        raw = osrs_codec.encode_model(payload)
        bp.write_bytes(raw)
        written[stage] = {
            "path": str(bp),
            "bytes": len(raw),
            "tris": int(len(F)),
            "opaque_share": round(float(np.mean(np.array(alphas) == 0)), 3) if alphas else 1.0,
        }

    # 1. Charge bud
    m_ch = Mesh("charge_core")
    for k in range(6):
        th = 2.0 * math.pi * k / 6.0
        _add_tapered_shard(m_ch, (0.0, 64.0, 0.0), (math.cos(th), 0.35, math.sin(th)), 44.0, 10.0, col_hot, part_name="core")
        _add_tapered_shard(m_ch, (0.0, 64.0, 0.0), (math.cos(th + 0.5), 0.65, math.sin(th + 0.5)), 58.0, 14.0, col_outer, part_name="sheath")
    _write_mesh("charge", m_ch, {"core": 0, "sheath": 130})

    # 2. Projectile (nose at -Z, centred at origin, crisp leading spike + trailing tongues)
    m_pr = Mesh("projectile")
    _add_tapered_shard(m_pr, (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), 62.0, 22.0, col_hot, sides=6, part_name="core")
    for k in range(4):
        th = 2.0 * math.pi * k / 4.0
        _add_tapered_shard(m_pr, (12.0 * math.cos(th), 12.0 * math.sin(th), 14.0), (0.18 * math.cos(th), 0.18 * math.sin(th), 1.0), 54.0, 10.0, col_outer, part_name="sheath")
    _write_mesh("projectile", m_pr, {"core": 0, "sheath": 120})

    # 3. Warning ring (telegraph on target tile, lifted to y=18u above object floors)
    m_wn = Mesh("warning")
    _add_lobed_ring(m_wn, y_up=18.0, r_inner=36.0, r_outer=62.0, col=col_mid, lobe_amp=0.06, part_name="core")
    _add_lobed_ring(m_wn, y_up=19.0, r_inner=56.0, r_outer=72.0, col=col_dark, lobe_amp=0.06, part_name="sheath")
    _write_mesh("warning", m_wn, {"core": 0, "sheath": 110})

    # 4. Impact breakup (multi-piece eruption + rising embers)
    breakup = build_post_peak_breakup_frames(n_fragments=n_breakup_fragments, hue=hue, sat=sat)
    m_im = Mesh("impact")
    m_im.V = [tuple(float(x) for x in p) for p in breakup["V_rest"]]
    m_im.F = [tuple(int(x) for x in f) for f in breakup["F"]]
    m_im.C = [int(c) for c in breakup["C"]]
    m_im.FL = [0] * len(m_im.F)
    m_im.PART = list(breakup["PART"])
    _write_mesh("impact", m_im, {"core": 0, "hazard_ring": 120})

    # 5. Ground hazard (lobed spreading pool + rising gas wisps)
    m_hz = Mesh("hazard")
    _add_lobed_ring(m_hz, y_up=18.0, r_inner=12.0, r_outer=64.0, col=col_mid, lobe_amp=0.18, part_name="core")
    _add_lobed_ring(m_hz, y_up=19.0, r_inner=58.0, r_outer=88.0, col=col_dark, lobe_amp=0.20, part_name="sheath")
    for k in range(4):
        th = 2.0 * math.pi * k / 4.0 + 0.4
        _add_tapered_shard(m_hz, (36.0 * math.cos(th), 18.0, 36.0 * math.sin(th)), (0.1 * math.cos(th), 1.0, 0.1 * math.sin(th)), 46.0, 12.0, col_outer, part_name="sheath")
    _write_mesh("hazard", m_hz, {"core": 0, "sheath": 145})

    motion_audit = verify_vfx_motion_breakup(
        breakup["F"],
        breakup["frames_V"],
        peak_cycle=breakup["peak_cycle"],
        alphas_by_cycle=breakup["alphas_by_cycle"],
    )
    return {
        "ok": bool(len(written) == 5 and motion_audit["ok"]),
        "kit_name": kit_name,
        "stages": written,
        "motion_breakup_audit": motion_audit,
    }


def verify_vfx_motion_breakup(
    F: np.ndarray,
    frames_V: Sequence[np.ndarray],
    *,
    peak_cycle: int = 0,
    alphas_by_cycle: Sequence[np.ndarray] | None = None,
    min_post_peak_fragments: int = 8,
    max_identical_outline_run: int = 2,
    outline_change_eps: float = 0.015,
) -> dict[str, Any]:
    """Audit post-peak VFX breakup/dispersion:
      1. Counts distinct disconnected post-peak 3D fragments (`>= 8` required).
      2. Measures longest consecutive run of near-identical post-peak outlines (`<= 2` cycles required),
         blocking frozen static pops that merely sit or uniformly scale down.
    """
    F_arr = np.asarray(F, dtype=np.int64).reshape(-1, 3)
    flist = [np.asarray(v, dtype=np.float64).reshape(-1, 3) for v in frames_V]
    if len(F_arr) == 0 or len(flist) == 0:
        return {"gate": "vfx_motion_breakup", "ok": False, "error": "Empty faces or frames."}

    # 1. Count distinct disconnected post-peak mesh components (ignoring fully invisible alpha >= 250 faces)
    post_frames = flist[max(0, int(peak_cycle)) :]
    post_alphas = list(alphas_by_cycle[max(0, int(peak_cycle)) :]) if alphas_by_cycle is not None else [None] * len(post_frames)

    max_distinct_pieces = 0
    for vf, af in zip(post_frames, post_alphas):
        if af is not None:
            vis = np.asarray(af) < 250
            F_vis = F_arr[vis]
        else:
            F_vis = F_arr
        if len(F_vis) == 0:
            continue
        comp = connected_components(len(vf), F_vis)
        used_v = np.unique(F_vis)
        n_pieces = len(set(int(comp[vi]) for vi in used_v))
        max_distinct_pieces = max(max_distinct_pieces, n_pieces)

    # 2. Measure longest identical consecutive post-peak outline run (scale-invariant normalized silhouette signature)
    def _outline_sig(V_fr: np.ndarray) -> np.ndarray:
        # Project onto front/side silhouette plane and normalize by bounding box radius so uniform scaling
        # WITHOUT real breakup/dispersion is detected as identical outline!
        pts = V_fr[:, [0, 1]]
        ctr = pts.mean(axis=0, keepdims=True)
        rel = pts - ctr
        rad = max(float(np.linalg.norm(rel, axis=1).max()), 1e-6)
        norm_pts = rel / rad
        # 24x24 occupancy grid
        gx = np.clip(((norm_pts[:, 0] + 1.0) * 11.5).astype(np.int32), 0, 23)
        gy = np.clip(((norm_pts[:, 1] + 1.0) * 11.5).astype(np.int32), 0, 23)
        grid = np.zeros((24, 24), dtype=np.float64)
        grid[gy, gx] = 1.0
        # Include normalized fragment centroid spread (radius/height ratio)
        span = V_fr.max(axis=0) - V_fr.min(axis=0)
        aspect = span / max(float(np.linalg.norm(span)), 1e-6)
        return np.concatenate([grid.ravel(), aspect * 4.0])

    sigs = [_outline_sig(vf) for vf in post_frames]
    longest_run = 1 if sigs else 0
    cur_run = 1 if sigs else 0
    step_deltas: list[float] = []
    for i in range(1, len(sigs)):
        # Relative L2 difference between consecutive normalized outlines
        denom = max(float(np.linalg.norm(sigs[i - 1])), float(np.linalg.norm(sigs[i])), 1e-6)
        delta = float(np.linalg.norm(sigs[i] - sigs[i - 1]) / denom)
        step_deltas.append(round(delta, 4))
        if delta < float(outline_change_eps):
            cur_run += 1
            longest_run = max(longest_run, cur_run)
        else:
            cur_run = 1

    checks = {
        "post_peak_fragments_ge_min": max_distinct_pieces >= int(min_post_peak_fragments),
        "longest_identical_outline_run_le_max": longest_run <= int(max_identical_outline_run),
    }
    return {
        "gate": "vfx_motion_breakup",
        "ok": all(checks.values()),
        "post_peak_cycles": len(post_frames),
        "distinct_post_peak_fragments": int(max_distinct_pieces),
        "longest_identical_consecutive_outline_cycles": int(longest_run),
        "step_outline_deltas": step_deltas,
        "limits": {
            "min_post_peak_fragments": int(min_post_peak_fragments),
            "max_identical_outline_run": int(max_identical_outline_run),
        },
        "checks": checks,
    }


__all__ = [
    "VFX_STAGES",
    "DEFAULT_VFX_RAMP",
    "build_post_peak_breakup_frames",
    "build_five_stage_vfx_kit",
    "verify_vfx_motion_breakup",
]
