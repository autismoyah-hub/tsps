"""Portable Low-Level OSRS Armour Tweak & Custom Set Engine (Forge v4.0 — Phase 2.1).

Replaces Forge v3's primitive `apply_creativity()` floating-halo template with authentic low-level
rev-239 armour modification:
  1. Decodes base M+F rev-239 `.bin` meshes directly via `osrs_codec.py`, preserving EVERY
     `vertex_skins`, `face_skins`, `priorities`, and `alphas` stream intact.
  2. Supports declarative anatomical sculpting rules (pauldron ridge extrusion, helm crest/visor
     beveling, cuirass gorget/tasset flaring, greave/gauntlet cuff layering) with ZERO floating
     halo rings and ZERO skin poke-through.
  3. Supports clean 3–4 family OSRS Gouraud palette re-authoring (remapping base HSL clusters into
     crisp stepped metal/trim/cloth/emissive families with rear bounce lift `>= L18`).
  4. Runs `osrs_codec.verify_roundtrip`, `measure_tsps_budget`, `crispness_audit`, and real
     client-posed M+F animation BVH clearance via `mf_anim_clearance.run_mf_anim_clearance`.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from . import crisp_mesh_ops as OPS
from . import crispness_audit, mf_anim_clearance, osrs_codec


def pack_hsl(h: int, s: int, l: int) -> int:
    return ((int(h) & 63) << 10) | ((int(s) & 7) << 7) | (int(l) & 127)


def unpack_hsl(c: int) -> tuple[int, int, int]:
    c = int(c) & 0xFFFF
    return (c >> 10) & 63, (c >> 7) & 7, c & 127


def _vertex_normals_osrs(V: np.ndarray, F: np.ndarray) -> np.ndarray:
    """Compute unit outward vertex normals in OSRS coordinates (x, y_down, z_back)."""
    p0, p1, p2 = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    fn = np.cross(p1 - p0, p2 - p0)
    vn = np.zeros_like(V, dtype=np.float64)
    np.add.at(vn, F[:, 0], fn)
    np.add.at(vn, F[:, 1], fn)
    np.add.at(vn, F[:, 2], fn)
    ln = np.linalg.norm(vn, axis=1, keepdims=True)
    return vn / np.maximum(ln, 1e-9)


def build_loft_relief(
    rings: list[tuple[float, float, float, float, float]],
    tones: list[int],
    *,
    sides: int = 6,
    axis: int = 1,
    vertex_skin: int | None = None,
    rigid_skin: bool = True,
    priority: int = 10,
) -> dict[str, Any]:
    """Build a watertight tapered multi-ring beveled relief attachment (Infernal-Torva loft method)
    in native OSRS coordinates `(x_right, y_down, z_back)`.

    Each ring is `(x, y, z, rx, ry)` where `(rx, ry)` are transverse radii perpendicular to `axis`;
    setting `rx=0, ry=0` creates a clean welded needle tip. Validates `len(rings) >= 2`,
    `len(tones) >= 1`, `sides >= 3`, and `axis in (0, 1, 2)`.
    """
    if len(rings) < 2:
        raise ValueError(f"build_loft_relief requires at least 2 rings, got {len(rings)}")
    if len(tones) < 1:
        raise ValueError("build_loft_relief requires at least 1 tone color")
    sides_i = int(sides)
    if sides_i < 3:
        raise ValueError(f"build_loft_relief requires sides >= 3, got {sides_i}")
    axis_i = int(axis)
    if axis_i not in (0, 1, 2):
        raise ValueError(f"build_loft_relief requires axis in (0, 1, 2), got {axis_i}")

    axes = [j for j in range(3) if j != axis_i]
    verts: list[tuple[int, int, int]] = []
    rows: list[list[int]] = []
    faces: list[tuple[int, int, int]] = []
    colors: list[int] = []

    for x, y, z, a, b in rings:
        row: list[int] = []
        n_r = sides_i if (a > 0 and b > 0) else 1
        for k in range(n_r):
            p = [float(x), float(y), float(z)]
            t = k * 2.0 * math.pi / sides_i
            p[axes[0]] += float(a) * math.cos(t)
            p[axes[1]] += float(b) * math.sin(t)
            row.append(len(verts))
            verts.append((int(round(p[0])), int(round(p[1])), int(round(p[2]))))
        rows.append(row)

    def _add_face(idx3: tuple[int, int, int], out_v: list[float], col: int) -> None:
        va, vb, vc = [np.array(verts[j], dtype=np.float64) for j in idx3]
        n = np.cross(vb - va, vc - va)
        if np.linalg.norm(n) < 1e-6:
            return
        faces.append(idx3 if float(np.dot(n, out_v)) > 0.0 else (idx3[0], idx3[2], idx3[1]))
        colors.append(int(col))

    for j, (row, nxt) in enumerate(zip(rows, rows[1:])):
        col = int(tones[min(j, len(tones) - 1)])
        for k in range(sides_i):
            q = [row[k % len(row)], row[(k + 1) % len(row)], nxt[(k + 1) % len(nxt)], nxt[k % len(nxt)]]
            q = list(dict.fromkeys(q))
            if len(q) < 3:
                continue
            out_v = [0.0, 0.0, 0.0]
            ang = (k + 0.5) * 2.0 * math.pi / sides_i
            out_v[axes[0]] = math.cos(ang)
            out_v[axes[1]] = math.sin(ang)
            for l in range(1, len(q) - 1):
                _add_face((q[0], q[l], q[l + 1]), out_v, col)

    for end_j in (0, -1):
        row = rows[end_j]
        if len(row) < 3:
            continue
        out_v = [0.0, 0.0, 0.0]
        ref_j = 1 if end_j == 0 else -2
        delta_ax = float(rings[end_j][axis_i] - rings[ref_j][axis_i])
        if abs(delta_ax) < 1e-6:
            delta_ax = -1.0 if end_j == 0 else 1.0
        out_v[axis_i] = delta_ax
        col = int(tones[0 if end_j == 0 else -1])
        for k in range(1, len(row) - 1):
            _add_face((row[0], row[k], row[k + 1]), out_v, col)

    att: dict[str, Any] = {
        "vertices": verts,
        "faces": faces,
        "colors": colors,
        "rigid_skin": bool(rigid_skin),
        "priority": int(priority),
    }
    if vertex_skin is not None:
        att["vertex_skin"] = int(vertex_skin)
    return att


def tweak_armour_piece(
    base_bin: str | Path,
    out_bin: str | Path,
    recipe: dict[str, Any],
) -> dict[str, Any]:
    """Apply declarative low-level OSRS armour sculpting + palette re-authoring to a single `.bin` piece.

    `recipe` keys:
      - `palette_map`: dict mapping source group (`dark`, `mid`, `bright`, `trim`, `accent`) OR
        explicit `[h_min, h_max]` rules to target `(H, S, L_min, L_max)` stepped OSRS ramps.
      - `sculpt_zones`: list of `{skin_groups?: [...], x_abs_min?, y_min?, y_max?, z_min?, z_max?,
        normal_push_u?: float, scale_xyz?: [sx, sy, sz], offset_xyz?: [dx, dy, dz]}`.
        NOTE: Coordinates are in OSRS units `(x_right, y_down, z_back)` where `-y` is UP!
      - `rear_L_floor`: minimum lightness on rear-facing faces (default `18`).
      - `priority`: optional uniform face priority override (e.g. `10` for wearables).
    """
    src = Path(base_bin)
    dst = Path(out_bin)
    dst.parent.mkdir(parents=True, exist_ok=True)
    m = osrs_codec.decode_model(src.read_bytes())

    V = np.asarray(m["vertices"], dtype=np.float64)
    F = np.asarray(m["faces"], dtype=np.int64)
    _, _, donor_ec = OPS._edge_counts(F)
    donor_nonmanifold = int((donor_ec > 2).sum())
    C = np.asarray(m["colors"], dtype=np.int32)
    vskins = np.asarray(m["vertex_skins"], dtype=np.int32) if m.get("vertex_skins") is not None else None
    vn = _vertex_normals_osrs(V, F)

    # 1. Apply declarative anatomical sculpt zones (strictly preserving topology & vertex_skins!)
    V_new = V.copy()
    for sz in recipe.get("sculpt_zones", []):
        mask = np.ones(len(V), dtype=bool)
        if "skin_groups" in sz and vskins is not None:
            mask &= np.isin(vskins, [int(g) for g in sz["skin_groups"]])
        if "abs_x_min" in sz:
            mask &= np.abs(V[:, 0]) >= float(sz["abs_x_min"])
        if "abs_x_max" in sz:
            mask &= np.abs(V[:, 0]) <= float(sz["abs_x_max"])
        if "y_min" in sz:
            mask &= V[:, 1] >= float(sz["y_min"])
        if "y_max" in sz:
            mask &= V[:, 1] <= float(sz["y_max"])
        if "z_min" in sz:
            mask &= V[:, 2] >= float(sz["z_min"])
        if "z_max" in sz:
            mask &= V[:, 2] <= float(sz["z_max"])
        if not mask.any():
            continue
        if "normal_push_u" in sz:
            V_new[mask] += vn[mask] * float(sz["normal_push_u"])
        if "scale_xyz" in sz:
            sc = np.asarray(sz["scale_xyz"], dtype=np.float64)
            ctr = V_new[mask].mean(axis=0)
            V_new[mask] = ctr + (V_new[mask] - ctr) * sc
        if "offset_xyz" in sz:
            V_new[mask] += np.asarray(sz["offset_xyz"], dtype=np.float64)

    # 2. Clean integer quantization preserving manifold edges and zero degenerates
    Vo = np.rint(V_new).astype(np.int32)
    def _area2(V_: np.ndarray, Fs: np.ndarray) -> np.ndarray:
        a, b, c = V_[Fs[:, 0]].astype(np.float64), V_[Fs[:, 1]].astype(np.float64), V_[Fs[:, 2]].astype(np.float64)
        return np.linalg.norm(np.cross(b - a, c - a), axis=1)

    for _ in range(40):
        bad = np.flatnonzero(_area2(Vo, F) == 0)
        if len(bad) == 0:
            break
        progressed = False
        for fi in bad:
            for vi in F[fi]:
                orig = Vo[vi].copy()
                inc = np.flatnonzero((F == vi).any(axis=1))
                for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                    Vo[vi] = orig + np.array(d, dtype=np.int32)
                    if (_area2(Vo, F[inc]) > 0).all():
                        progressed = True
                        break
                else:
                    Vo[vi] = orig
                    continue
                break
        if not progressed:
            break

    # 3. Clean stepped OSRS Gouraud palette re-authoring (zero muddy HSV drift!)
    _, fn_osrs, _ = OPS.face_geom(Vo.astype(np.float64), F)
    fc_osrs = Vo[F].mean(axis=1)
    C_new = C.copy()
    pal_rules = recipe.get("palette_rules", [])
    rear_floor = int(recipe.get("rear_L_floor", 18))

    if pal_rules:
        H0 = (C >> 10) & 63
        S0 = (C >> 7) & 7
        L0 = C & 127
        # Compute normalized face lightness & directional light for crisp stepped shading
        ld = np.array([-50.0, 50.0, -50.0], dtype=np.float64)
        ld /= np.linalg.norm(ld)
        lit = np.clip((-(fn_osrs @ ld) + 1.0) * 0.5, 0.0, 1.0)
        is_rear = fn_osrs[:, 2] > 0.15

        assigned = np.zeros(len(F), dtype=bool)
        for rule in pal_rules:
            rm = ~assigned
            if "src_L_min" in rule:
                rm &= L0 >= int(rule["src_L_min"])
            if "src_L_max" in rule:
                rm &= L0 <= int(rule["src_L_max"])
            if "src_S_min" in rule:
                rm &= S0 >= int(rule["src_S_min"])
            if "src_S_max" in rule:
                rm &= S0 <= int(rule["src_S_max"])
            if "src_H_in" in rule:
                rm &= np.isin(H0, [int(h) for h in rule["src_H_in"]])
            if "y_min" in rule:
                rm &= fc_osrs[:, 1] >= float(rule["y_min"])
            if "y_max" in rule:
                rm &= fc_osrs[:, 1] <= float(rule["y_max"])
            if "abs_x_min" in rule:
                rm &= np.abs(fc_osrs[:, 0]) >= float(rule["abs_x_min"])
            if not rm.any():
                continue
            steps = rule["palette"]  # list of [H, S, L] from brightest to darkest (or darkest to brightest)
            n_lv = len(steps)
            if n_lv == 1:
                h, s, l = steps[0]
                C_new[rm] = pack_hsl(h, s, l)
            else:
                # Blend original face L rank (65%) + directional shading (35%) for authentic crisp relief!
                l_rank = (L0[rm] - L0[rm].min()) / max(float(L0[rm].max() - L0[rm].min()), 1.0)
                comb = 0.65 * (1.0 - l_rank) + 0.35 * lit[rm]  # 0 = brightest, 1 = darkest
                comb = np.where(is_rear[rm], np.clip(comb - 0.16, 0.0, 1.0), comb)
                qs = np.linspace(0.0, 1.0, n_lv + 1)[1:-1]
                t_idx = np.digitize(comb, np.quantile(comb, qs))
                for idx_l, fi in enumerate(np.flatnonzero(rm).tolist()):
                    h, s, l = steps[int(t_idx[idx_l])]
                    if is_rear[fi]:
                        l = max(int(l), rear_floor)
                    C_new[fi] = pack_hsl(h, s, l)
            assigned |= rm

    # 4. Optional skin-bound 3D beveled relief attachments (spiked/crested pauldrons, raised chest
    #    medallions, sculpted backplate ribs — each closed watertight shell inherits exact nearest-
    #    vertex `vertex_skins` & `face_skins` from the donor so M+F animations deform cleanly with 0 tears!)
    V_final = Vo.copy()
    F_final = F.copy()
    C_final = C_new.copy()
    vskins_final = vskins.copy() if vskins is not None else None
    fskins_raw = m.get("face_skins")
    fskins_final = np.asarray(fskins_raw, dtype=np.int32) if fskins_raw is not None else None
    rtypes_raw = m.get("render_types")
    rtypes_final = np.asarray(rtypes_raw, dtype=np.int32) if rtypes_raw is not None else np.zeros(len(F), dtype=np.int32)
    prios_raw = m.get("priorities")
    if "priority" in recipe:
        prios_final = np.full(len(F), int(recipe["priority"]), dtype=np.int32)
    elif prios_raw is not None:
        prios_final = np.asarray(prios_raw, dtype=np.int32)
    else:
        prios_final = None
    alphas_raw = m.get("alphas")
    alphas_final = np.asarray(alphas_raw, dtype=np.int32) if alphas_raw is not None else None

    for att in recipe.get("attached_reliefs", []):
        av = np.rint(np.asarray(att["vertices"], dtype=np.float64)).astype(np.int32)
        af = np.asarray(att["faces"], dtype=np.int64)
        ac = np.asarray(att["colors"], dtype=np.int32)
        if len(av) == 0 or len(af) == 0:
            continue
        # Ensure zero degenerate triangles inside the relief
        if int((_area2(av, af) == 0).sum()) > 0:
            keep = _area2(av, af) > 0
            af = af[keep]
            ac = ac[keep]
            if len(af) == 0:
                continue
        v_off = len(V_final)
        V_final = np.vstack([V_final, av])
        F_final = np.vstack([F_final, af + v_off])
        C_final = np.concatenate([C_final, ac])
        ar = np.asarray(att["render_types"], dtype=np.int32) if "render_types" in att else np.zeros(len(af), dtype=np.int32)
        if len(ar) != len(af):
            ar = np.zeros(len(af), dtype=np.int32)
        rtypes_final = np.concatenate([rtypes_final, ar])
        if prios_final is not None:
            ap = int(att.get("priority", int(recipe.get("priority", 10))))
            prios_final = np.concatenate([prios_final, np.full(len(af), ap, dtype=np.int32)])
        if alphas_final is not None:
            alphas_final = np.concatenate([alphas_final, np.zeros(len(af), dtype=np.int32)])
        if vskins_final is not None:
            if "vertex_skin" in att:
                vs_add = np.full(len(av), int(att["vertex_skin"]), dtype=np.int32)
            else:
                # Bind each relief vertex (or whole rigid relief piece) to nearest donor vertex's exact skin group!
                donor_f = Vo.astype(np.float64)
                if att.get("rigid_skin", True):
                    ctr = av.astype(np.float64).mean(axis=0)
                    ni = int(np.argmin(np.sum((donor_f - ctr) ** 2, axis=1)))
                    vs_add = np.full(len(av), int(vskins[ni]), dtype=np.int32)
                else:
                    d2 = np.sum((av[:, None, :].astype(np.float64) - donor_f[None, :, :]) ** 2, axis=2)
                    vs_add = vskins[np.argmin(d2, axis=1)].astype(np.int32)
            vskins_final = np.concatenate([vskins_final, vs_add])
        if fskins_final is not None:
            if "face_skin" in att:
                fs_add = np.full(len(af), int(att["face_skin"]), dtype=np.int32)
            else:
                donor_fc = Vo[F].mean(axis=1).astype(np.float64)
                ctr = av.astype(np.float64).mean(axis=0)
                ni = int(np.argmin(np.sum((donor_fc - ctr) ** 2, axis=1)))
                fs_add = np.full(len(af), int(fskins_raw[ni]), dtype=np.int32)
            fskins_final = np.concatenate([fskins_final, fs_add])

    out_dict = dict(m)
    out_dict["vertices"] = V_final.tolist()
    out_dict["faces"] = F_final.tolist()
    out_dict["colors"] = [int(c) for c in C_final]
    if rtypes_raw is not None or any("render_types" in a for a in recipe.get("attached_reliefs", [])):
        out_dict["render_types"] = [int(x) for x in rtypes_final]
    if prios_final is not None:
        out_dict["priorities"] = [int(x) for x in prios_final]
    if alphas_final is not None:
        out_dict["alphas"] = [int(x) for x in alphas_final]
    if vskins_final is not None:
        out_dict["vertex_skins"] = [int(x) for x in vskins_final]
    if fskins_final is not None:
        out_dict["face_skins"] = [int(x) for x in fskins_final]

    raw = osrs_codec.encode_model(out_dict)
    dst.write_bytes(raw)
    _, _, ec = OPS._edge_counts(F_final)
    rt = osrs_codec.verify_roundtrip([dst])
    bud = osrs_codec.measure_tsps_budget([dst])
    crisp = crispness_audit.audit_jagex_crispness([dst])
    open_e = int((ec == 1).sum())
    nonman_e = int((ec > 2).sum())
    degen_f = int((_area2(V_final, F_final) == 0).sum())
    nonman_ok = nonman_e <= donor_nonmanifold
    # Enforce 0 open / 0 non-manifold edges strictly on newly added plates (real donor seam rings stay intact)
    new_plate_faces = int(len(F_final) - len(F))
    if new_plate_faces > 0:
        _, _, new_ec = OPS._edge_counts(F_final[len(F):])
        new_open_e = int((new_ec == 1).sum())
        new_nonman_e = int((new_ec > 2).sum())
    else:
        new_open_e = 0
        new_nonman_e = 0
    new_plates_ok = (new_open_e == 0) and (new_nonman_e == 0)
    return {
        "ok": bool(rt["ok"] and bud["ok"] and degen_f == 0 and nonman_ok and new_plates_ok),
        "bin": str(dst),
        "verts": int(len(V_final)),
        "faces": int(len(F_final)),
        "new_plate_faces": new_plate_faces,
        "new_plate_open_edges": new_open_e,
        "new_plate_nonmanifold_edges": new_nonman_e,
        "new_plates_ok": new_plates_ok,
        "bytes": len(raw),
        "packet_bytes": bud["models"][0]["packetBytes"],
        "open_edges": open_e,
        "donor_open_seam_rings_allowed": True,
        "nonmanifold_edges": nonman_e,
        "donor_nonmanifold_edges": donor_nonmanifold,
        "nonmanifold_ok": nonman_ok,
        "degenerate_faces": degen_f,
        "has_vertex_skins": out_dict.get("vertex_skins") is not None,
        "has_face_skins": out_dict.get("face_skins") is not None,
        "crispness_ok": crisp.get("ok"),
        "paint_deficit": (crisp.get("metrics") or {}).get("paint_deficit"),
        "offhue_share": (crisp.get("metrics") or {}).get("offhue_share"),
    }


def build_armour_set_mf(
    slot_bases: dict[str, tuple[str | Path, str | Path]],
    slot_recipes: dict[str, dict[str, Any]],
    out_dir: str | Path,
    *,
    run_bvh_clearance: bool = True,
    seqs: tuple[int, ...] = (808, 819, 824, 390),
) -> dict[str, Any]:
    """Build a complete Male + Female multi-slot armour set and run real ECLIPSE_TRACK M+F BVH clearance."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    male_bins: dict[str, Path] = {}
    female_bins: dict[str, Path] = {}
    piece_reports: dict[str, Any] = {}

    slot_tag_map = {
        "helm": "head+hair+jaw",
        "platebody": "body+arms",
        "platelegs": "legs",
        "gauntlets": "hands",
        "greaves": "feet",
    }

    for slot, (m_base, f_base) in slot_bases.items():
        rec = slot_recipes.get(slot, slot_recipes.get("default", {}))
        m_out = out / f"male-{slot}.bin"
        f_out = out / f"female-{slot}.bin"
        piece_reports[f"male-{slot}"] = tweak_armour_piece(m_base, m_out, rec)
        piece_reports[f"female-{slot}"] = tweak_armour_piece(f_base, f_out, rec)
        tag = slot_tag_map.get(slot, slot)
        male_bins[tag] = m_out
        female_bins[tag] = f_out

    bvh = (
        mf_anim_clearance.run_mf_anim_clearance(male_bins, female_bins, seqs=seqs, out_dir=out)
        if run_bvh_clearance
        else {"ok": True, "status": "skipped"}
    )
    all_ok = all(r["ok"] for r in piece_reports.values()) and (not run_bvh_clearance or bvh.get("ok", False))
    summary = {
        "ok": all_ok,
        "pieces": piece_reports,
        "mf_bvh_clearance": {k: v for k, v in bvh.items() if k != "per_sequence"},
    }
    (out / "armour_set_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
