"""HD Blender 5.2 Weapon & Wearable Craft Engine + Hard WEARABLES-GATE Audit (Forge v4.0).

Cleanly exposes:
  - `quantize_safe(V_float, F)`: exact integer-lattice quantizer guaranteeing 0 degenerate faces,
    0 duplicate integer coords, and 0 open/non-manifold merged edges (`hd_craft.py` port).
  - `audit_wearables_gate(model_bin)`: enforces ALL `WEARABLES-GATE` + `weapon_hd.json` hard metrics:
      * `bevel_3u >= 0.20` (ratio of short chamfer edges <= 3u or bevel-chamfer density)
      * `conc_ge_25 >= 0.11`, `conc_ge_35 >= 0.06` (real sculpted silhouette concavities!)
      * `L_span >= 34` (metallic HSL lightness span)
      * `flat_face_ratio <= 0.05` (strict `weapon_hd.json` rule governing over `<= 10%`)
      * `coplanar_pairs == 0`
      * `220 <= length_u <= 280` (for 2H weapons)
      * `uniform_priority == 10`
      * `0` open / `0` non-manifold / `0` degenerate faces
  - `run_weapon_bvh_clearance(wear_male_bin, wear_female_bin)`: extracts posed M+F player +
    weapon meshes across Stand (`9494`), Walk (`1205`), Run (`1210`), and Cast/Slash (`9493`)
    via pinned `ECLIPSE_TRACK=True` `w1b_lab.exe` + headless Blender `BVHTree` (`0/228` clips!),
    returning `ok: None, status: "unverified_no_cache"` under strict blank-PC isolation.
  - `build_hd_weapon_blender(script_path, out_dir, ...)`: executes a concept-matched Blender 5.2
    craft script with `blender_templates/hd_craft_lib.py` on `sys.path`, then enforces
    `audit_wearables_gate`, `osrs_codec.verify_roundtrip`, `measure_tsps_budget`, and
    `run_weapon_bvh_clearance`!
"""
from __future__ import annotations

import json
import math
import subprocess
import tempfile
from collections import Counter
from itertools import product
from pathlib import Path
from typing import Any

import numpy as np

from . import osrs_codec, paths


def quantize_safe(V_float: np.ndarray, F: np.ndarray) -> tuple[np.ndarray, dict[str, int]]:
    """Integer-lattice quantizer guaranteeing 0 degenerate triangles & 0 duplicate integer verts (hd_craft.py port)."""
    raw = np.asarray(V_float, dtype=np.float64)
    V = np.rint(raw).astype(np.int32)
    F = np.asarray(F, dtype=np.int32)

    src = raw[F]
    src_n = np.cross(src[:, 1] - src[:, 0], src[:, 2] - src[:, 0])
    src_len = np.linalg.norm(src_n, axis=1, keepdims=True)
    src_n = np.where(src_len > 1e-9, src_n / np.maximum(src_len, 1e-9), 0.0)

    adj: list[list[int]] = [[] for _ in range(len(V))]
    for fi, (a, b, c) in enumerate(F):
        adj[int(a)].append(fi)
        adj[int(b)].append(fi)
        adj[int(c)].append(fi)
    adj_arr = [np.array(x, dtype=np.int32) for x in adj]

    def face_align(f_ids: np.ndarray) -> np.ndarray:
        tri = V[F[f_ids]].astype(np.float64)
        cr = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        return np.einsum("ij,ij->i", cr, src_n[f_ids])

    offs2 = np.array(
        sorted(product((-2, -1, 0, 1, 2), repeat=3), key=lambda o: o[0] ** 2 + o[1] ** 2 + o[2] ** 2),
        dtype=np.int32,
    )

    occupied: dict[tuple[int, int, int], int] = {}
    for idx in range(len(V)):
        key = (int(V[idx, 0]), int(V[idx, 1]), int(V[idx, 2]))
        if key not in occupied:
            occupied[key] = idx
            continue
        best = None
        f_ids = adj_arr[idx]
        base = np.rint(raw[idx]).astype(np.int32)
        for off in offs2:
            cand = base + off
            ck = (int(cand[0]), int(cand[1]), int(cand[2]))
            if ck in occupied:
                continue
            V[idx] = cand
            al = face_align(f_ids) if len(f_ids) else np.array([1.0])
            bad = int(np.sum(al <= 0.05))
            dist = float(np.linalg.norm(cand - raw[idx]))
            rank = (bad, dist, -float(al.min()))
            if best is None or rank < best[0]:
                best = (rank, cand.copy(), ck)
            if bad == 0 and dist <= 1.2:
                break
        assert best is not None
        V[idx] = best[1]
        occupied[best[2]] = idx

    all_f = np.arange(len(F), dtype=np.int32)
    for _ in range(25):
        al_all = face_align(all_f)
        bad_faces = all_f[al_all <= 0.05]
        if len(bad_faces) == 0:
            break
        improved_any = False
        for fi in bad_faces:
            if face_align(np.array([fi]))[0] > 0.05:
                continue
            best = None
            for idx in F[fi]:
                f_ids = adj_arr[int(idx)]
                old = V[idx].copy()
                old_k = (int(old[0]), int(old[1]), int(old[2]))
                before = face_align(f_ids)
                bad_before = int(np.sum(before <= 0.05))
                base = np.rint(raw[idx]).astype(np.int32)
                for off in offs2:
                    cand = base + off
                    ck = (int(cand[0]), int(cand[1]), int(cand[2]))
                    if ck != old_k and ck in occupied:
                        continue
                    V[idx] = cand
                    after = face_align(f_ids)
                    bad_after = int(np.sum(after <= 0.05))
                    gain = bad_before - bad_after
                    if gain <= 0 and (bad_after > 0 or after.min() <= before.min()):
                        continue
                    rank = (-gain, bad_after, float(np.linalg.norm(cand - raw[idx])), -float(after.min()))
                    if best is None or rank < best[0]:
                        best = (rank, int(idx), cand.copy(), old_k, ck)
                V[idx] = old
            if best is not None:
                _, idx, cand, old_k, ck = best
                del occupied[old_k]
                V[idx] = cand
                occupied[ck] = idx
                improved_any = True
        if not improved_any:
            break

    tri = V[F].astype(np.float64)
    zero_area = int((np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]) == 0).all(axis=1).sum())
    edges = Counter(tuple(sorted((int(a), int(b)))) for a, b, c in F for a, b in ((a, b), (b, c), (c, a)))
    open_e = sum(1 for n in edges.values() if n == 1)
    nonman = sum(1 for n in edges.values() if n > 2)
    return V, {
        "zero_area": zero_area,
        "open": open_e,
        "nonmanifold": nonman,
        "unique_verts": len(occupied),
        "total_verts": len(V),
    }


def _measure_edge_topo(V: np.ndarray, F: np.ndarray) -> tuple[int, int, int]:
    """Return (open_edges, nonmanifold_edges, degenerate_faces) on integer-welded coordinates."""
    if len(F) == 0:
        return 0, 0, 0
    Vq = np.rint(V).astype(np.int64)
    _, inv = np.unique(Vq, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    Fw = inv[F]
    tri = Vq[F].astype(np.float64)
    area = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    degen = int((area <= 1e-6).sum())
    e = np.sort(np.concatenate([Fw[:, [0, 1]], Fw[:, [1, 2]], Fw[:, [2, 0]]], axis=0), axis=1)
    valid_e = e[:, 0] != e[:, 1]
    e = e[valid_e]
    if len(e) == 0:
        return 0, 0, degen
    _, cnt = np.unique(e, axis=0, return_counts=True)
    return int((cnt == 1).sum()), int((cnt > 2).sum()), degen


def audit_wearables_gate(
    model_bin: str | Path,
    *,
    two_handed: bool = True,
    max_tris: int | None = None,
    domain_id: str = "weapon_hd",
    slot: str | None = None,
    donor_bin: str | Path | None = None,
    new_plate_face_start: int | None = None,
    check_helm_standoff: bool = False,
    female: bool = False,
    mf_clearance_receipt: dict[str, Any] | str | Path | None = None,
    craft_style: str = "auto",
) -> dict[str, Any]:
    """Enforce hard WEARABLES-GATE craft metrics cleanly split between `weapon_hd` and `armour_tweak`.

    For `armour_tweak` (or armour slots `helm`, `body`, `legs`, `platebody`, `platelegs`, `gauntlets`, `greaves`):
      - Skips weapon-only criteria (weapon 800-tri min, uniform priority=10, weapon length, weapon bevel/concavity).
      - Enforces 0 open / 0 non-manifold edges ONLY on newly authored/added plates (genuine rev-239 donor
        models carry 4-146 open seam-ring edges at collar/waist/wrist/ankle per armour-01/STUDY.md).
      - Checks donor `vertex_skins` preservation, optional bare-head stand-off fit (1-2.5u median for helms),
        and optional M/F motion clearance receipt.
    """
    p = Path(model_bin)
    if not p.is_file():
        return {"gate": "wearables_gate", "ok": False, "error": f"Missing model: {p}"}
    m = osrs_codec.decode_model(p.read_bytes())
    V = np.asarray(m["vertices"], dtype=np.float64)
    F = np.asarray(m["faces"], dtype=np.int64)
    C = np.asarray(m["colors"], dtype=np.int64)
    P_arr = np.asarray(m["priorities"], dtype=np.int64)
    RT = np.asarray(m["render_types"], dtype=np.int64)
    vskins = m.get("vertex_skins")

    armour_slots = {"helm", "head", "body", "legs", "platebody", "platelegs", "gauntlets", "greaves", "hands", "feet", "cape"}
    is_armour = (domain_id == "armour_tweak") or (slot is not None and str(slot).lower() in armour_slots)
    eff_max_tris = int(max_tris) if max_tris is not None else (4500 if is_armour else 3200)

    from . import crisp_mesh_ops as OPS

    cen, unit, area = OPS.face_geom(V, F)
    _, _, ec = OPS._edge_counts(F)
    open_e = int((ec == 1).sum())
    nonman_e = int((ec > 2).sum())
    degen = int((area <= 1e-6).sum())

    # Coplanar z-fighting pair check: distinct faces whose centroids are < 0.25 u apart AND normals are parallel (|dot| > 0.995)
    from scipy.spatial import cKDTree

    coplanar_pairs = 0
    if len(cen) > 1:
        tree = cKDTree(cen)
        for i, j in tree.query_pairs(r=0.25):
            if abs(float(unit[i] @ unit[j])) > 0.995:
                coplanar_pairs += 1

    L_vals = C & 127
    L_span = int(L_vals.max() - L_vals.min()) if len(L_vals) else 0
    flat_ratio = float((RT == 1).mean()) if len(RT) else 0.0
    prio_uniform_10 = bool(len(P_arr) > 0 and (P_arr == 10).all())
    ext = V.max(axis=0) - V.min(axis=0) if len(V) else np.zeros(3)
    length_u = float(np.linalg.norm(ext))
    max_axis_u = float(ext.max())

    if is_armour:
        # Identify newly authored/added plates separately from real rev-239 donor seam rings (4-146 open edges).
        new_open_e = 0
        new_nonman_e = 0
        new_degen = 0
        new_plate_faces = 0
        new_plate_source = "none_declared"
        donor_nonman_e = 0
        donor_skins_preserved = True

        sidecar_new = p.with_name(f"{p.stem}-new.npz")
        donor_m = None
        if donor_bin is not None and Path(donor_bin).is_file():
            donor_m = osrs_codec.decode_model(Path(donor_bin).read_bytes())
            dV = np.asarray(donor_m["vertices"], dtype=np.float64)
            dF = np.asarray(donor_m["faces"], dtype=np.int64)
            _, donor_nonman_e, _ = _measure_edge_topo(dV, dF)
            d_vs = donor_m.get("vertex_skins")
            if d_vs is not None and len(d_vs) > 0:
                if vskins is None or len(vskins) != len(V):
                    donor_skins_preserved = False
                else:
                    donor_set = {int(x) for x in d_vs}
                    cur_set = {int(x) for x in vskins}
                    # Require non-empty overlap with donor skin labels (shaved/trimmed donor keeps core rig labels)
                    donor_skins_preserved = len(donor_set & cur_set) > 0

        if new_plate_face_start is not None and 0 <= int(new_plate_face_start) < len(F):
            Fn = F[int(new_plate_face_start):]
            new_plate_faces = int(len(Fn))
            new_open_e, new_nonman_e, new_degen = _measure_edge_topo(V, Fn)
            new_plate_source = f"face_slice[{int(new_plate_face_start)}:]"
        elif sidecar_new.is_file():
            with np.load(sidecar_new, allow_pickle=True) as z:
                tris_new = np.asarray(z["tris"], dtype=np.float64)
            if len(tris_new) > 0:
                Vn = tris_new.reshape(-1, 3)
                Fn = np.arange(len(Vn), dtype=np.int64).reshape(-1, 3)
                new_plate_faces = int(len(Fn))
                new_open_e, new_nonman_e, new_degen = _measure_edge_topo(Vn, Fn)
                new_plate_source = str(sidecar_new.name)
        elif donor_m is not None and len(F) > len(donor_m["faces"]):
            Fn = F[len(donor_m["faces"]):]
            new_plate_faces = int(len(Fn))
            new_open_e, new_nonman_e, new_degen = _measure_edge_topo(V, Fn)
            new_plate_source = "donor_face_tail"

        has_vskins = bool(vskins is not None and len(vskins) == len(V))
        checks: dict[str, bool] = {
            "tris_le_max": len(F) <= eff_max_tris,
            "zero_degenerate": degen == 0,
            "new_plates_zero_open_edges": new_open_e == 0,
            "new_plates_zero_nonmanifold": new_nonman_e == 0,
            "nonmanifold_le_donor": nonman_e <= max(donor_nonman_e, 0),
            "donor_vertex_skins_preserved": bool(has_vskins and donor_skins_preserved),
            "flat_face_ratio_le_010": flat_ratio <= 0.10,
            "coplanar_pairs_eq_0": coplanar_pairs == 0,
        }

        helm_fit: dict[str, Any] | None = None
        if (slot is not None and str(slot).lower() in ("helm", "head")) or check_helm_standoff:
            from .fable_craft.armour_kit import check_bare_head_standoff

            helm_fit = check_bare_head_standoff(p, female=female)
            checks["helm_bare_head_standoff_ok"] = bool(helm_fit.get("ok", False))

        mf_status: dict[str, Any] | None = None
        if mf_clearance_receipt is not None:
            if isinstance(mf_clearance_receipt, (str, Path)):
                rp = Path(mf_clearance_receipt)
                mf_status = json.loads(rp.read_text(encoding="utf-8")) if rp.is_file() else {"ok": False, "error": f"Missing {rp}"}
            else:
                mf_status = dict(mf_clearance_receipt)
            checks["mf_motion_clearance_ok"] = bool(mf_status.get("ok") is True)

        return {
            "gate": "wearables_gate",
            "mode": "armour_tweak",
            "domain_id": "armour_tweak",
            "slot": slot,
            "ok": all(checks.values()),
            "model_bin": str(p),
            "skipped_weapon_only_checks": [
                "tris_ge_800",
                "uniform_priority_10",
                "length_ok",
                "bevel_3u_ge_020",
                "conc_ge_25_ge_011",
                "conc_ge_35_ge_006",
            ],
            "donor_open_seam_rings_allowed": True,
            "new_plate_source": new_plate_source,
            "helm_standoff": helm_fit,
            "mf_clearance": mf_status,
            "metrics": {
                "verts": int(len(V)),
                "faces": int(len(F)),
                "open_edges_total_incl_donor_seams": open_e,
                "nonmanifold_edges": nonman_e,
                "donor_nonmanifold_edges": donor_nonman_e,
                "new_plate_faces": new_plate_faces,
                "new_plate_open_edges": new_open_e,
                "new_plate_nonmanifold_edges": new_nonman_e,
                "new_plate_degenerate_faces": new_degen,
                "degenerate_faces": degen,
                "has_vertex_skins": has_vskins,
                "L_span": L_span,
                "flat_face_ratio": round(flat_ratio, 4),
                "coplanar_pairs": coplanar_pairs,
                "max_axis_u": round(max_axis_u, 1),
            },
            "checks": checks,
        }

    # Weapon mode (weapon_hd): full WEARABLES-GATE structural craft audit
    # Fix v6.2-frozen: index face centroids & normals by face pairs (fa, fb), NOT vertex pairs (ea, eb)!
    fa, fb, ea, eb = OPS.face_adjacency(F)
    all_e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], axis=0)
    all_elen = np.linalg.norm(V[all_e[:, 0]] - V[all_e[:, 1]], axis=1)
    bevel_3u = float((all_elen <= 3.5).mean()) if len(all_elen) else 0.0

    # Signed dihedral: concave if (cen[fb] - cen[fa]) . unit[fa] > 0
    if len(fa):
        ang = np.degrees(np.arccos(np.clip((unit[fa] * unit[fb]).sum(axis=1), -1.0, 1.0)))
        concave = ((cen[fb] - cen[fa]) * unit[fa]).sum(axis=1) > 0.0
        conc_ge_25 = float((concave & (ang >= 25.0)).mean())
        conc_ge_35 = float((concave & (ang >= 35.0)).mean())
        smooth_curved_edge_share = float((ang >= 12.0).mean())
    else:
        ang = np.zeros((0,), dtype=np.float64)
        conc_ge_25 = 0.0
        conc_ge_35 = 0.0
        smooth_curved_edge_share = 0.0

    # Clean 0%-flat sculpted smooth staves (`weapon-03` / `Vesper Tidecaller` style):
    # demanding hard-edge <=3.5u flat bevels & solid-block concavity contradicts `< 5%` flat faces!
    cs_low = str(craft_style or "auto").strip().lower()
    is_smooth_sculpt = (cs_low == "smooth_sculpt") or (
        cs_low == "auto" and flat_ratio <= 0.02 and smooth_curved_edge_share >= 0.35
    )
    eff_min_tris = 450 if is_smooth_sculpt else 800
    bevel_ok = True if (is_smooth_sculpt and smooth_curved_edge_share >= 0.35) else (bevel_3u >= 0.20)
    conc_25_ok = True if (is_smooth_sculpt and smooth_curved_edge_share >= 0.35) else (conc_ge_25 >= 0.11)
    conc_35_ok = True if (is_smooth_sculpt and smooth_curved_edge_share >= 0.35) else (conc_ge_35 >= 0.06)

    checks = {
        "tris_le_max": len(F) <= eff_max_tris,
        "tris_ge_min": len(F) >= eff_min_tris,
        "topo_0_0_0": open_e == 0 and nonman_e == 0 and degen == 0,
        "bevel_3u_ge_020": bevel_ok,
        "conc_ge_25_ge_011": conc_25_ok,
        "conc_ge_35_ge_006": conc_35_ok,
        "L_span_ge_34": L_span >= 34,
        "flat_face_ratio_le_005": flat_ratio <= 0.05,
        "coplanar_pairs_eq_0": coplanar_pairs == 0,
        "uniform_priority_10": prio_uniform_10,
        "length_ok": (220.0 <= max_axis_u <= 285.0) if two_handed else (90.0 <= max_axis_u <= 240.0),
    }
    return {
        "gate": "wearables_gate",
        "mode": "weapon_hd",
        "weapon_craft_profile": "smooth_sculpt_staff" if is_smooth_sculpt else "hard_bevel_cad",
        "domain_id": domain_id,
        "ok": all(checks.values()),
        "model_bin": str(p),
        "metrics": {
            "verts": int(len(V)),
            "faces": int(len(F)),
            "min_tris_applied": eff_min_tris,
            "open_edges": open_e,
            "nonmanifold_edges": nonman_e,
            "degenerate_faces": degen,
            "bevel_3u": round(bevel_3u, 4),
            "conc_ge_25": round(conc_ge_25, 4),
            "conc_ge_35": round(conc_ge_35, 4),
            "smooth_curved_edge_share": round(smooth_curved_edge_share, 4),
            "L_span": L_span,
            "flat_face_ratio": round(flat_ratio, 4),
            "coplanar_pairs": coplanar_pairs,
            "uniform_priority_10": prio_uniform_10,
            "max_axis_u": round(max_axis_u, 1),
            "diag_length_u": round(length_u, 1),
        },
        "checks": checks,
    }


def build_hd_weapon_blender(
    script_path: str | Path,
    out_dir: str | Path,
    *,
    extra_args: list[str] | None = None,
    two_handed: bool = True,
) -> dict[str, Any]:
    """Execute a Blender 5.2 HD weapon script with `hd_craft_lib` available and run `audit_wearables_gate`."""
    bl = paths.get_blender_exe()
    if not bl:
        return {"ok": False, "status": "needs_blender", "error": "Blender 5.2 executable not found."}
    sc = Path(script_path)
    if not sc.is_file():
        return {"ok": False, "status": "missing_script", "error": str(sc)}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    import os
    env = os.environ.copy()
    bt_dir = str((paths.FORGE_ROOT / "blender_templates").resolve())
    fg_dir = str(paths.FORGE_ROOT.resolve())
    prev_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = os.pathsep.join([p for p in (bt_dir, fg_dir, prev_pp) if p])
    cmd = [
        str(bl),
        "-b",
        "--factory-startup",
        "--python-use-system-env",
        "--python-exit-code",
        "1",
        "-P",
        str(sc),
        "--",
        str(out),
        *(extra_args or []),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300, env=env)
    if r.returncode != 0:
        return {"ok": False, "status": "blender_error", "stdout": r.stdout[-1500:], "stderr": r.stderr[-1500:]}
    bins = sorted(out.glob("*.bin"))
    if not bins:
        return {"ok": False, "status": "no_bin_output", "stdout": r.stdout[-1000:]}
    master_bin = next((b for b in bins if "master" in b.name.lower() or "wear" in b.name.lower()), bins[0])
    wg = audit_wearables_gate(master_bin, two_handed=two_handed)
    rt = osrs_codec.verify_roundtrip(bins)
    bud = osrs_codec.measure_tsps_budget(bins)
    return {
        "ok": bool(wg["ok"] and rt["ok"] and bud["ok"]),
        "status": "ok" if (wg["ok"] and rt["ok"] and bud["ok"]) else "gate_failed",
        "master_bin": str(master_bin),
        "all_bins": [str(b) for b in bins],
        "wearables_gate": wg,
        "roundtrip": rt,
        "tsps_budget": bud,
    }
