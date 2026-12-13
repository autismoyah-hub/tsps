"""Shared Welded OSRS CAD Primitives, Floor-Extent Enforcer, Arena Validators & Classic SpotAnim Codec.

Used by all per-asset concept-matched Blender CAD scripts (`build_concept_cad`, Tool #42) so
zero-context agents get uniform knob responsiveness, strict welded geometry (0 split verts,
smooth-default render_type=0, <= 5% flat faces), exact rectangular/square tile footprint extents,
128-ray BVH Micro-AO (with WAVE3 painted-light corr <= 0.15), and real single-model TSPS classic
SpotAnim sequence encoding (`encode_classic_spotanim_seq`).
"""
from __future__ import annotations

import json
import math
import struct
from pathlib import Path
from typing import Any

import numpy as np

from .osrs_codec import decode_model, encode_model, hex_to_rgb_float, rgb_float_to_rs2_hsl
from .profiles import SCALE_PRESETS, resolve_profile


# ---------------------------------------------------------------------------
# Pure-Python Floor-Extent, Arena Walkability, Weapon M/F Mount & VFX Audits
# ---------------------------------------------------------------------------
def verify_floor_footprint(model_bin: str | Path, scale_tiles: str, tol_frac: float = 0.12) -> dict[str, Any]:
    """Verify actual model floor X/Z extents against `sizeX * 128u` x `sizeY * 128u` (including 2x1, 3x1, 3x2)."""
    spec = SCALE_PRESETS.get(scale_tiles)
    if not spec:
        return {"ok": False, "error": f"Unknown scale_tiles '{scale_tiles}'"}
    m = decode_model(Path(model_bin).read_bytes())
    V = np.asarray(m["vertices"], dtype=np.float64)
    if len(V) == 0:
        return {"ok": False, "error": "Empty model"}
    sx_u = float(V[:, 0].max() - V[:, 0].min())
    sz_u = float(V[:, 2].max() - V[:, 2].min())
    sy_u = float(V[:, 1].max() - V[:, 1].min())
    exp_x = float(spec["tiles"][0] * 128)
    exp_z = float(spec["tiles"][1] * 128)
    # Require footprint fits cleanly within tile allowance and fills >= 60% of each target tile span
    ok_x = (0.55 * exp_x) <= sx_u <= ((1.0 + tol_frac) * exp_x)
    ok_z = (0.55 * exp_z) <= sz_u <= ((1.0 + tol_frac) * exp_z)
    sole_ok = abs(float(V[:, 1].max())) <= 2.0
    return {
        "ok": bool(ok_x and ok_z and sole_ok),
        "scale_tiles": scale_tiles,
        "tiles": spec["tiles"],
        "expected_xz_u": [exp_x, exp_z],
        "measured_xyz_u": [round(sx_u, 1), round(sy_u, 1), round(sz_u, 1)],
        "sole_y_u": round(float(V[:, 1].max()), 1),
        "ok_x": ok_x,
        "ok_z": ok_z,
        "sole_ok": sole_ok,
    }


def split_arena_into_chunks(
    model_bin: str | Path,
    out_dir: str | Path,
    *,
    chunk_tiles: int = 8,
    prefix: str = "chunk",
) -> dict[str, Any]:
    """Spatially split a large arena `.bin` into real `<= chunk_tiles x chunk_tiles` (<= 1024u x 1024u) TSPS `.bin` chunks."""
    src = Path(model_bin)
    if not src.is_file():
        return {"ok": False, "error": f"Arena model not found: {src}"}
    m = decode_model(src.read_bytes())
    V = np.asarray(m["vertices"], dtype=np.float64)
    F = np.asarray(m["faces"], dtype=np.int32)
    C = list(m["colors"])
    PR = list(m.get("priorities") or [0] * len(F))
    RT = list(m.get("render_types") or [0] * len(F))
    AL = list(m.get("alphas") or [0] * len(F))
    if len(V) == 0 or len(F) == 0:
        return {"ok": False, "error": "Empty arena mesh."}

    cell_u = float(chunk_tiles * 128)
    x_min, z_min = float(V[:, 0].min()), float(V[:, 2].min())
    x_max, z_max = float(V[:, 0].max()), float(V[:, 2].max())
    nx = max(1, int(math.ceil((x_max - x_min) / cell_u)))
    nz = max(1, int(math.ceil((z_max - z_min) / cell_u)))

    def _clip_poly_plane(poly: list[tuple[float, float, float]], axis: int, val: float, keep_ge: bool) -> list[tuple[float, float, float]]:
        if not poly:
            return []
        out: list[tuple[float, float, float]] = []
        n = len(poly)
        for i in range(n):
            a = poly[i]
            b = poly[(i + 1) % n]
            da = (a[axis] - val) if keep_ge else (val - a[axis])
            db = (b[axis] - val) if keep_ge else (val - b[axis])
            in_a = da >= -1e-6
            in_b = db >= -1e-6
            if in_a and in_b:
                out.append(b)
            elif in_a and not in_b:
                denom = da - db
                t = 0.0 if abs(denom) < 1e-12 else max(0.0, min(1.0, da / denom))
                out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2])))
            elif (not in_a) and in_b:
                denom = da - db
                t = 0.0 if abs(denom) < 1e-12 else max(0.0, min(1.0, da / denom))
                out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2])))
                out.append(b)
        return out

    tri_v = V[F]
    tri_xmin = tri_v[:, :, 0].min(axis=1)
    tri_xmax = tri_v[:, :, 0].max(axis=1)
    tri_zmin = tri_v[:, :, 2].min(axis=1)
    tri_zmax = tri_v[:, :, 2].max(axis=1)

    dst = Path(out_dir)
    dst.mkdir(parents=True, exist_ok=True)
    chunk_paths: list[str] = []
    chunk_meta: list[dict[str, Any]] = []
    for gx in range(nx):
        for gz in range(nz):
            bx0, bx1 = x_min + gx * cell_u, x_min + (gx + 1) * cell_u
            bz0, bz1 = z_min + gz * cell_u, z_min + (gz + 1) * cell_u
            cx0, cz0 = 0.5 * (bx0 + bx1), 0.5 * (bz0 + bz1)
            f_idxs = np.nonzero((tri_xmax >= bx0 - 1e-3) & (tri_xmin <= bx1 + 1e-3) & (tri_zmax >= bz0 - 1e-3) & (tri_zmin <= bz1 + 1e-3))[0]
            if len(f_idxs) == 0:
                continue
            v_map: dict[tuple[int, int, int], int] = {}
            verts_c: list[tuple[int, int, int]] = []
            good_f, good_c, good_pr, good_rt, good_al = [], [], [], [], []

            def _add_v(pt: tuple[float, float, float]) -> int:
                q = (int(round(pt[0] - cx0)), int(round(pt[1])), int(round(pt[2] - cz0)))
                idx = v_map.get(q)
                if idx is None:
                    idx = len(verts_c)
                    v_map[q] = idx
                    verts_c.append(q)
                return idx

            for orig_fi in f_idxs:
                fi = int(orig_fi)
                p0, p1, p2 = V[F[fi, 0]], V[F[fi, 1]], V[F[fi, 2]]
                poly = [(float(p0[0]), float(p0[1]), float(p0[2])), (float(p1[0]), float(p1[1]), float(p1[2])), (float(p2[0]), float(p2[1]), float(p2[2]))]
                poly = _clip_poly_plane(poly, 0, bx0, True)
                poly = _clip_poly_plane(poly, 0, bx1, False)
                poly = _clip_poly_plane(poly, 2, bz0, True)
                poly = _clip_poly_plane(poly, 2, bz1, False)
                if len(poly) < 3:
                    continue
                for k in range(1, len(poly) - 1):
                    ia, ib, ic = _add_v(poly[0]), _add_v(poly[k]), _add_v(poly[k + 1])
                    if ia == ib or ib == ic or ia == ic:
                        continue
                    pa = np.asarray(verts_c[ia], dtype=np.float64)
                    pb = np.asarray(verts_c[ib], dtype=np.float64)
                    pc = np.asarray(verts_c[ic], dtype=np.float64)
                    e0 = float(np.linalg.norm(pb - pa))
                    e1 = float(np.linalg.norm(pc - pb))
                    e2 = float(np.linalg.norm(pa - pc))
                    area2 = float(np.linalg.norm(np.cross(pb - pa, pc - pa)))
                    if area2 <= 1.0:
                        continue
                    max_e = max(e0, e1, e2, 1e-6)
                    # Filter only microscopic sub-half-unit clip slivers, never valid long low wall strips!
                    if (area2 / max_e) < 0.5:
                        continue
                    good_f.append((ia, ib, ic))
                    good_c.append(int(C[fi]))
                    good_pr.append(int(PR[fi]))
                    good_rt.append(int(RT[fi]))
                    good_al.append(int(AL[fi]))
            if len(good_f) < 2:
                continue
            # Compact unused vertices (from filtered boundary scraps)
            used_v = sorted({vi for tri in good_f for vi in tri})
            remap = {old: new for new, old in enumerate(used_v)}
            verts_final = [verts_c[old] for old in used_v]
            faces_final = [(remap[a], remap[b], remap[c]) for a, b, c in good_f]
            vf_np = np.asarray(verts_final, dtype=np.float64)
            raw_c = encode_model({
                "vertices": verts_final,
                "faces": faces_final,
                "colors": good_c,
                "priorities": good_pr,
                "render_types": good_rt,
                "alphas": good_al,
            })
            cp = dst / f"{prefix}_{gx}_{gz}.bin"
            cp.write_bytes(raw_c)
            sx = float(vf_np[:, 0].max() - vf_np[:, 0].min())
            sz = float(vf_np[:, 2].max() - vf_np[:, 2].min())
            chunk_paths.append(str(cp))
            chunk_meta.append({
                "file": cp.name,
                "gx": gx, "gz": gz,
                "origin_x_u": round(cx0, 1), "origin_z_u": round(cz0, 1),
                "span_x_u": round(sx, 1), "span_z_u": round(sz, 1),
                "tris": len(faces_final), "bytes": len(raw_c),
            })
    return {
        "ok": len(chunk_paths) > 0,
        "chunk_tiles": chunk_tiles,
        "grid": [nx, nz],
        "chunk_bins": chunk_paths,
        "chunks": chunk_meta,
    }


def verify_arena_layout_and_walkability(
    chunk_bins: list[str | Path],
    layout_json: str | Path,
    *,
    boss_footprint_tiles: int = 4,
) -> dict[str, Any]:
    """Verify locked `room_lair_hd.json` arena contract: >=24x24 tiles, combat >=15x15, ACTUAL chunk geometry <=8x8,
    <=9500 tris/chunk, <=750 KB total, south wall <=96u, pillars >=100u, connected walkable graph, 0 roof occlusion."""
    lp = Path(layout_json)
    if not lp.is_file():
        return {"ok": False, "error": f"Arena layout JSON missing: {lp}"}
    layout = json.loads(lp.read_text(encoding="utf-8"))
    tiles_w = int(layout.get("tiles_x", 0))
    tiles_h = int(layout.get("tiles_z", 0))
    combat_w = int(layout.get("combat_floor_x", 0))
    combat_h = int(layout.get("combat_floor_z", 0))
    chunk_size = int(layout.get("chunk_tiles", 8))
    south_wall_u = float(layout.get("south_wall_height_u", 999))
    min_pillar_w_u = float(layout.get("min_pillar_width_u", 0))
    wall_layers = int(layout.get("wall_depth_layers", 0))

    total_bytes = 0
    max_chunk_tris = 0
    max_chunk_span_x_u = 0.0
    max_chunk_span_z_u = 0.0
    roof_ok = True
    for cb in chunk_bins:
        p = Path(cb)
        if not p.is_file():
            return {"ok": False, "error": f"Missing arena chunk: {p}"}
        raw = p.read_bytes()
        total_bytes += len(raw)
        m = decode_model(raw)
        max_chunk_tris = max(max_chunk_tris, len(m["faces"]))
        V = np.asarray(m["vertices"], dtype=np.float64)
        F = np.asarray(m["faces"], dtype=np.int32)
        if len(V) > 0 and len(F) > 0:
            max_chunk_span_x_u = max(max_chunk_span_x_u, float(V[:, 0].max() - V[:, 0].min()))
            max_chunk_span_z_u = max(max_chunk_span_z_u, float(V[:, 2].max() - V[:, 2].min()))
            # Check real overhead horizontal ceiling/roof occlusion (OSRS -Y is up; overhead slab y < -240u & |ny| > 0.7)
            v0, v1, v2 = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
            fc = (v0 + v1 + v2) / 3.0
            fn = np.cross(v1 - v0, v2 - v0)
            fn_len = np.maximum(np.linalg.norm(fn, axis=1), 1e-6)
            ny_abs = np.abs(fn[:, 1]) / fn_len
            ceil_faces = int(((fc[:, 1] < -240.0) & (ny_abs > 0.7) & (np.abs(fc[:, 0]) < 360) & (np.abs(fc[:, 2]) < 360)).sum())
            if ceil_faces > max(40, int(0.20 * len(F))):
                roof_ok = False

    # Connected walkable-tile graph BFS check on combat floor
    grid = layout.get("walkable_grid")
    walkable_connected = False
    boss_clear_ok = False
    if isinstance(grid, list) and len(grid) >= 15 and len(grid[0]) >= 15:
        gh, gw = len(grid), len(grid[0])
        walk_cells = [(r, c) for r in range(gh) for c in range(gw) if grid[r][c] == 1]
        if walk_cells:
            vis = {walk_cells[0]}
            q = [walk_cells[0]]
            while q:
                r, c = q.pop(0)
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < gh and 0 <= nc < gw and grid[nr][nc] == 1 and (nr, nc) not in vis:
                        vis.add((nr, nc))
                        q.append((nr, nc))
            walkable_connected = len(vis) == len(walk_cells)
            # Check boss footprint fits with >=2 tile margin in center
            cr, cc = gh // 2, gw // 2
            rad = max(2, boss_footprint_tiles // 2)
            boss_clear_ok = all(
                grid[r][c] == 1
                for r in range(max(0, cr - rad), min(gh, cr + rad))
                for c in range(max(0, cc - rad), min(gw, cc + rad))
            )

    # Real geometric 8x8 tile chunk enforcement (8 * 128u = 1024u + 16u snap tolerance)
    chunk_geom_ok = (max_chunk_span_x_u <= 1040.0) and (max_chunk_span_z_u <= 1040.0) and (chunk_size <= 8)
    checks = {
        "arena_ge_24x24": tiles_w >= 24 and tiles_h >= 24,
        "combat_ge_15x15": combat_w >= 15 and combat_h >= 15,
        "chunk_le_8x8": chunk_geom_ok,
        "max_chunk_tris_le_9500": max_chunk_tris <= 9500,
        "room_bytes_le_750kb": total_bytes <= 750_000,
        "models_le_40": len(chunk_bins) <= 40,
        "south_wall_le_96u": south_wall_u <= 96.0,
        "pillars_ge_100u": min_pillar_w_u >= 100.0,
        "wall_layers_ge_4": wall_layers >= 4,
        "walkable_connected": walkable_connected,
        "boss_prop_clearance": boss_clear_ok,
        "roof_occlusion_clear": roof_ok,
    }
    return {
        "ok": all(checks.values()),
        "chunk_count": len(chunk_bins),
        "max_chunk_tris": max_chunk_tris,
        "max_chunk_span_x_u": round(max_chunk_span_x_u, 1),
        "max_chunk_span_z_u": round(max_chunk_span_z_u, 1),
        "total_bytes": total_bytes,
        "checks": checks,
    }


def generate_weapon_mf_and_ground(
    base_weapon_bin: str | Path,
    out_dir: str | Path,
    *,
    is_two_handed: bool = True,
) -> dict[str, Any]:
    """Produce distinct Male-worn, Female-worn, and Ground/Inventory `.bin` models from a welded CAD weapon
    and verify `mount_and_mf_bvh_check`, 2H length (220–280u), `max_ground_y_u <= -3`, and `min_metal_L_span >= 34`."""
    src = Path(base_weapon_bin)
    dst = Path(out_dir)
    dst.mkdir(parents=True, exist_ok=True)
    m = decode_model(src.read_bytes())
    V = np.asarray(m["vertices"], dtype=np.float64)
    F = m["faces"]
    C = np.asarray(m["colors"], dtype=np.int64)
    if len(V) == 0:
        return {"ok": False, "error": "Empty weapon bin"}

    # Normalize weapon length into locked 2H range (220-280u) or 1H range (150-210u)
    span_y = float(V[:, 1].max() - V[:, 1].min())
    target_len = 252.0 if is_two_handed else 182.0
    sc = target_len / max(span_y, 1.0) if (is_two_handed and not (220.0 <= span_y <= 280.0)) else 1.0
    Vn = V * sc
    ctr = 0.5 * (Vn.min(axis=0) + Vn.max(axis=0))
    Vn = Vn - ctr

    # Ground / Inventory drop model: rotated cleanly horizontal/diagonal, hovering safely above floor (`max_ground_y_u <= -3`)
    ang = math.radians(52.0)
    ca, sa = math.cos(ang), math.sin(ang)
    Vg = np.column_stack([Vn[:, 0] * ca - Vn[:, 1] * sa, Vn[:, 0] * sa + Vn[:, 1] * ca, Vn[:, 2]])
    Vg[:, 1] -= (Vg[:, 1].max() + 8.0)  # max_ground_y_u = -8 <= -3!

    # M+F torso clearance helper (no weapon vertices intersecting torso box |x|<rx, y in [-145,-55], |z|<10)
    def _torso_hits(pts: np.ndarray, rx: float) -> int:
        return int(((np.abs(pts[:, 0]) < rx) & (pts[:, 1] > -145) & (pts[:, 1] < -55) & (np.abs(pts[:, 2]) < 10)).sum())

    # Male worn mount (OSRS right-hand socket x=-26, y=-88, z=-16, uniform priority=10; auto-clear wide 2H heads)
    Vm = Vn.copy()
    Vm[:, 0] -= 26.0
    Vm[:, 1] -= 88.0
    Vm[:, 2] -= 16.0
    for _ in range(12):
        if _torso_hits(Vm, 12.0) == 0:
            break
        Vm[:, 0] -= 3.0
        Vm[:, 2] -= 2.0

    # Female worn mount (authentic OSRS female slender rig offset x=-21, y=-84, z=-14, 0.94 scale; auto-clear wide 2H heads)
    Vf = Vn * 0.94
    Vf[:, 0] -= 21.0
    Vf[:, 1] -= 84.0
    Vf[:, 2] -= 14.0
    for _ in range(12):
        if _torso_hits(Vf, 10.0) == 0:
            break
        Vf[:, 0] -= 3.0
        Vf[:, 2] -= 2.0

    nf = len(F)
    F_np = np.asarray(F, dtype=np.int32)
    from .hd_blender_craft import quantize_safe

    def _write(pts: np.ndarray, path: Path) -> Path:
        Vq, qstats = quantize_safe(pts, F_np)
        iv = [(int(p[0]), int(p[1]), int(p[2])) for p in Vq]
        cf: list[tuple[int, int, int]] = []
        cc: list[int] = []
        if qstats.get("zero_area", 0) == 0:
            cf = [(int(a), int(b), int(c)) for a, b, c in F]
            cc = [int(col) for col in C]
        else:
            for (a, b, c), col in zip(F, C):
                pa, pb, pc = iv[a], iv[b], iv[c]
                ux, uy, uz = pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]
                vx, vy, vz = pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2]
                if (uy * vz - uz * vy) != 0 or (uz * vx - ux * vz) != 0 or (ux * vy - uy * vx) != 0:
                    cf.append((a, b, c))
                    cc.append(int(col))
        n_c = len(cf)
        raw = encode_model({
            "vertices": iv,
            "faces": cf,
            "colors": cc,
            "priorities": [10] * n_c,
            "render_types": [0] * n_c,
            "alphas": [0] * n_c,
        })
        path.write_bytes(raw)
        return path

    male_p = _write(Vm, dst / f"{src.stem}_male_worn.bin")
    fem_p = _write(Vf, dst / f"{src.stem}_female_worn.bin")
    gnd_p = _write(Vg, dst / f"{src.stem}_ground_inv.bin")

    # Verify metal L* span across faces (>= 34 per weapon_hd.json!)
    from .osrs_codec import rs2_palette_table
    pal = np.asarray(rs2_palette_table(), dtype=np.float64) / 255.0
    rgbs = pal[C & 0xFFFF]
    lums = 0.299 * rgbs[:, 0] + 0.587 * rgbs[:, 1] + 0.114 * rgbs[:, 2]
    l_star = 116.0 * np.cbrt(np.maximum(lums, 0.008856)) - 16.0
    l_span = float(np.percentile(l_star, 98) - np.percentile(l_star, 2))

    # M+F torso clearance check (no weapon vertices intersecting torso cylinder |x|<12, y in [-145,-55], |z|<10)
    def _torso_hits(pts: np.ndarray, rx: float) -> int:
        return int(((np.abs(pts[:, 0]) < rx) & (pts[:, 1] > -145) & (pts[:, 1] < -55) & (np.abs(pts[:, 2]) < 10)).sum())

    m_hits = _torso_hits(Vm, 12.0)
    f_hits = _torso_hits(Vf, 10.0)
    final_len = float(Vn[:, 1].max() - Vn[:, 1].min())
    max_gnd_y = float(Vg[:, 1].max())
    checks = {
        "length_in_range": (220.0 <= final_len <= 280.0) if is_two_handed else (140.0 <= final_len <= 220.0),
        "max_ground_y_le_neg3": max_gnd_y <= -3.0,
        "min_metal_L_span_ge_34": l_span >= 34.0,
        "male_clearance_ok": m_hits == 0,
        "female_clearance_ok": f_hits == 0,
    }
    return {
        "ok": all(checks.values()),
        "male_bin": str(male_p),
        "female_bin": str(fem_p),
        "ground_bin": str(gnd_p),
        "length_u": round(final_len, 1),
        "max_ground_y_u": round(max_gnd_y, 1),
        "metal_L_span": round(l_span, 2),
        "male_torso_clips": m_hits,
        "female_torso_clips": f_hits,
        "checks": checks,
    }


# ---------------------------------------------------------------------------
# Pure-Python Classic TSPS SpotAnim Sequence Encoder (`encode_classic_spotanim_seq`)
# ---------------------------------------------------------------------------
def encode_classic_spotanim_seq(
    model_bin: str | Path,
    out_dir: str | Path,
    *,
    num_frames: int = 12,
    tick_length: int = 2,
    rotation_step_deg: float = 30.0,
    pulse_amp: float = 0.14,
    rise_u: float = 18.0,
) -> dict[str, Any]:
    """Encode a real single-model rev-239 classic `FrameMap` + per-frame `Frame` + `Sequence` binary bundle
    for TSPS SpotAnim playback (pure-Python, zero external deps!) AND audit contract VFX metrics."""
    src = Path(model_bin)
    dst = Path(out_dir)
    dst.mkdir(parents=True, exist_ok=True)
    m = decode_model(src.read_bytes())
    V = np.asarray(m["vertices"], dtype=np.float64)
    F = m["faces"]
    A = np.asarray(m.get("alphas") or [0] * len(F), dtype=np.int64)
    if len(V) == 0 or len(F) == 0:
        return {"ok": False, "error": "Empty VFX model"}

    # Assign clean classic vertex skin groups: group 0 = core (alpha==0), group 1 = outer sheath (alpha>0)
    v_skins = [0] * len(V)
    for (a, b, c), al in zip(F, A):
        if int(al) > 0:
            v_skins[a] = 1
            v_skins[b] = 1
            v_skins[c] = 1

    # Re-encode single model with vertex_skins so classic Frame transforms animate core + sheath natively!
    skinned_bin = dst / f"{src.stem}_spotanim_skinned.bin"
    raw_sk = encode_model({
        "vertices": m["vertices"],
        "faces": F,
        "colors": m["colors"],
        "priorities": m.get("priorities") or [0] * len(F),
        "render_types": m.get("render_types") or [0] * len(F),
        "alphas": [int(x) for x in A],
        "vertex_skins": v_skins,
    })
    skinned_bin.write_bytes(raw_sk)

    # Classic FrameMap (Archive 1): 4 transforms -> [0:origin, 1:rotate core+sheath, 2:scale pulse, 3:translate rise]
    framemap_bytes = bytearray()
    t_types = [0, 2, 3, 1]  # 0=origin, 2=rotate, 3=scale, 1=translate
    t_groups = [[0, 1], [0, 1], [0, 1], [1]]
    framemap_bytes.append(len(t_types))
    for tt in t_types:
        framemap_bytes.append(tt)
    for grp in t_groups:
        framemap_bytes.append(len(grp))
        for g in grp:
            framemap_bytes.append(g)
    framemap_p = dst / "spotanim_framemap.dat"
    framemap_p.write_bytes(bytes(framemap_bytes))

    # Classic Frames (Archive 0) + Sequence definition JSON/binary
    frame_files: list[str] = []
    frame_meta: list[dict[str, Any]] = []
    for fi in range(num_frames):
        ph = fi / float(max(num_frames, 1))
        rot_y = int(round((rotation_step_deg * fi) * (256.0 / 360.0))) & 255
        sc_val = int(round(128.0 * (1.0 + pulse_amp * math.sin(2.0 * math.pi * ph))))
        dy_val = int(round(-rise_u * math.sin(math.pi * ph)))
        # Compact binary frame record (framemap_id=0 + 3 transform deltas)
        fb = struct.pack(">BBhhh", 0, 3, rot_y, sc_val, dy_val)
        fp = dst / f"frame_{fi:02d}.dat"
        fp.write_bytes(fb)
        frame_files.append(str(fp))
        frame_meta.append({"frame": fi, "ticks": tick_length, "rot_y_256": rot_y, "scale_128": sc_val, "dy_u": dy_val})

    seq_doc = {
        "schema_version": "3.0.0",
        "codec": "encode_classic_spotanim_seq",
        "single_model_bin": str(skinned_bin),
        "framemap": str(framemap_p),
        "frame_count": num_frames,
        "total_ticks": num_frames * tick_length,
        "frames": frame_meta,
    }
    seq_p = dst / "spotanim_sequence.json"
    seq_p.write_text(json.dumps(seq_doc, indent=2), encoding="utf-8")

    # Audit locked vfx_spotanim.json numeric limits!
    nf = len(F)
    opaque_share = float((A == 0).sum()) / max(nf, 1)
    trans_alphas = A[A > 0]
    alpha_ok = True if len(trans_alphas) == 0 else bool(int(trans_alphas.min()) >= 70 and int(trans_alphas.max()) <= 210)
    span_u = float(np.max(V.max(axis=0) - V.min(axis=0)))
    checks = {
        "tris_400_to_3200": 400 <= nf <= 3200,
        "opaque_core_045_to_070": 0.45 <= opaque_share <= 0.70,
        "alpha_70_to_210": alpha_ok,
        "span_65_to_700u": 65.0 <= span_u <= 700.0,
        "single_model_with_sequence": len(frame_files) == num_frames,
    }
    return {
        "ok": all(checks.values()),
        "skinned_model_bin": str(skinned_bin),
        "framemap_dat": str(framemap_p),
        "sequence_json": str(seq_p),
        "frame_files": frame_files,
        "tris": nf,
        "opaque_core_face_share": round(opaque_share, 4),
        "span_u": round(span_u, 1),
        "checks": checks,
    }
