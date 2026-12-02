"""stretchcheck.py — Automated Edge-Stretch & Face-Integrity Hard Gate for OSRS Boss Animations.

Evaluates BOTH classic vertex-label sequences (Archive 0/1) AND modern Archive 22 Maya
weighted skeletal sequences (Archive 1/22), reporting per-sequence and overall:
  - max_edge_strain           : max(L_frame / L_rest, L_rest / L_frame) across all edges & frames
  - p99_edge_strain           : 99th percentile edge strain across all (frame, edge) samples
  - stretched_edges_gt_1_12x  : unique edges (and frame-edge occurrences) exceeding 1.12x
  - stretched_edges_gt_1_20x  : unique edges (and frame-edge occurrences) exceeding 1.20x
  - stretched_edges_gt_1_50x  : unique edges (and frame-edge occurrences) exceeding 1.50x
  - rigid_max_edge_strain     : max strain restricted to rigid armor/weapon plate edges
  - rigid_edges_gt_1_12x      : unique rigid-plate edges exceeding 1.12x (hard gate target: 0)
  - collapsed_faces           : non-degenerate rest faces whose area drops below 5% of rest area
  - inverted_faces            : faces whose normal flips opposite to their local transported rest normal
  - worst_cases               : top-10 worst stretched edges with frame index and 3D OSRS midpoint

Hard Gate Targets (Track A22):
  - rigid_edges_gt_1_12x == 0
  - max_edge_strain <= 1.25  (across all soft cloth & joint seams)
  - inverted_or_collapsed_faces == 0
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
from typing import Any

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import a22lib as A22
import animlib as AL


def unique_edges(faces: np.ndarray) -> np.ndarray:
    """Return sorted unique undirected edges (E, 2) from (F, 3) face array."""
    e01 = faces[:, [0, 1]]
    e12 = faces[:, [1, 2]]
    e20 = faces[:, [2, 0]]
    all_e = np.vstack([e01, e12, e20])
    all_e = np.sort(all_e, axis=1)
    return np.unique(all_e, axis=0)


def face_normals_and_areas(V: np.ndarray, F: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    e1 = V[F[:, 1]] - V[F[:, 0]]
    e2 = V[F[:, 2]] - V[F[:, 0]]
    cross = np.cross(e1, e2)
    norms = np.linalg.norm(cross, axis=1)
    areas = 0.5 * norms
    normals = np.zeros_like(cross)
    valid = norms > 1e-9
    normals[valid] = cross[valid] / norms[valid, None]
    return normals, areas


def build_face_one_ring_verts(F: np.ndarray, nv: int) -> list[np.ndarray]:
    """For each face, gather vertices of its own triangle plus edge-adjacent triangles."""
    edge_to_faces: dict[tuple[int, int], list[int]] = {}
    for fi, (a, b, c) in enumerate(F):
        for u, v in ((a, b), (b, c), (c, a)):
            key = (u, v) if u < v else (v, u)
            edge_to_faces.setdefault(key, []).append(fi)
    rings = []
    for fi, (a, b, c) in enumerate(F):
        vs = {int(a), int(b), int(c)}
        for u, v in ((a, b), (b, c), (c, a)):
            key = (u, v) if u < v else (v, u)
            for nb in edge_to_faces[key]:
                vs.update(int(x) for x in F[nb])
        rings.append(np.array(sorted(vs), dtype=np.int32))
    return rings


def _kabsch_rotation(P: np.ndarray, Q: np.ndarray) -> np.ndarray:
    """Best-fit proper rotation R (det=+1) mapping centered P -> centered Q."""
    Pc = P - P.mean(axis=0, keepdims=True)
    Qc = Q - Q.mean(axis=0, keepdims=True)
    H = Pc.T @ Qc
    U, _, Vt = np.linalg.svd(H)
    R = Vt.T @ U.T
    if np.linalg.det(R) < 0:
        Vt[-1, :] *= -1.0
        R = Vt.T @ U.T
    return R


def evaluate_frames(
    V_rest: np.ndarray,
    F: np.ndarray,
    frames_V: list[np.ndarray],
    rigid_vert_mask: np.ndarray | None = None,
    rigid_edge_mask: np.ndarray | None = None,
    vertex_labels: list[str] | None = None,
    skin_mats_per_frame: list[np.ndarray] | None = None,
    bone_weights: list[list[tuple[int, int]]] | None = None,
    seq_name: str = "seq",
) -> dict[str, Any]:
    """Measure edge strain and face integrity across all frames of one sequence."""
    V0 = np.asarray(V_rest, dtype=np.float64)
    F = np.asarray(F, dtype=np.int32)
    E = unique_edges(F)
    L0 = np.linalg.norm(V0[E[:, 0]] - V0[E[:, 1]], axis=1)
    valid_e = L0 >= 1e-4

    N0, A0 = face_normals_and_areas(V0, F)
    valid_f = A0 >= 1e-2

    if rigid_edge_mask is None and rigid_vert_mask is not None:
        rm = np.asarray(rigid_vert_mask, dtype=bool)
        rigid_edge_mask = rm[E[:, 0]] & rm[E[:, 1]]
    if rigid_edge_mask is not None:
        rigid_edge_mask = np.asarray(rigid_edge_mask, dtype=bool) & valid_e

    # Precompute per-face average bone weights if A22 skin matrices are provided
    face_bw = None
    if skin_mats_per_frame is not None and bone_weights is not None:
        face_bw = []
        for a, b, c in F:
            acc: dict[int, float] = {}
            for vi in (a, b, c):
                for bone, wt in bone_weights[vi]:
                    acc[bone] = acc.get(bone, 0.0) + (wt / 255.0) / 3.0
            face_bw.append(list(acc.items()))
    else:
        rings = build_face_one_ring_verts(F, len(V0))

    nframes = len(frames_V)
    max_strain_per_edge = np.ones(len(E), dtype=np.float64)
    worst_frame_per_edge = np.zeros(len(E), dtype=np.int32)
    worst_lt_per_edge = L0.copy()
    all_strains_list = []

    occ_gt_112 = 0
    occ_gt_120 = 0
    occ_gt_150 = 0
    occ_gt_200 = 0
    rigid_occ_gt_112 = 0
    rigid_max_strain = 1.0

    min_area_ratio = 1.0
    collapsed_occ = 0
    inverted_occ = 0
    collapsed_faces_set: set[int] = set()
    inverted_faces_set: set[int] = set()
    worst_frame_summary = []

    for fi, Vt_raw in enumerate(frames_V):
        Vt = np.asarray(Vt_raw, dtype=np.float64)
        Lt = np.linalg.norm(Vt[E[:, 0]] - Vt[E[:, 1]], axis=1)
        strain = np.ones(len(E), dtype=np.float64)
        lt_safe = np.maximum(Lt[valid_e], 1e-6)
        r_hi = lt_safe / L0[valid_e]
        r_lo = L0[valid_e] / lt_safe
        st_valid = np.maximum(r_hi, r_lo)
        strain[valid_e] = st_valid

        all_strains_list.append(st_valid)
        occ_gt_112 += int(np.sum(st_valid > 1.12))
        occ_gt_120 += int(np.sum(st_valid > 1.20))
        occ_gt_150 += int(np.sum(st_valid > 1.50))
        occ_gt_200 += int(np.sum(st_valid > 2.00))

        better = strain > max_strain_per_edge
        max_strain_per_edge[better] = strain[better]
        worst_frame_per_edge[better] = fi
        worst_lt_per_edge[better] = Lt[better]

        if rigid_edge_mask is not None and np.any(rigid_edge_mask):
            rs = strain[rigid_edge_mask]
            rmax = float(rs.max())
            if rmax > rigid_max_strain:
                rigid_max_strain = rmax
            rigid_occ_gt_112 += int(np.sum(rs > 1.12))

        Nt, At = face_normals_and_areas(Vt, F)
        ar = At[valid_f] / A0[valid_f]
        if len(ar):
            min_area_ratio = min(min_area_ratio, float(ar.min()))
        coll_mask = valid_f & ((At / np.maximum(A0, 1e-9)) < 0.05)
        coll_idx = np.nonzero(coll_mask)[0]
        collapsed_occ += len(coll_idx)
        collapsed_faces_set.update(int(x) for x in coll_idx)

        # Check face normal inversion relative to local rigid transport
        inv_this = 0
        if face_bw is not None and skin_mats_per_frame is not None:
            sm = skin_mats_per_frame[fi]
            # Convert N0 from OSRS (x, y_down, z) to Maya (x, -y_down, -z), apply M[:3,:3] cofactor/linear, convert back
            S_flip = np.diag([1.0, -1.0, -1.0])
            # Vectorized approximation: compute per-vertex blended 3x3 linear transform, average on face
            # Exact per-face blended matrix
            M_face = np.zeros((len(F), 3, 3), dtype=np.float64)
            for idx_f, bw_list in enumerate(face_bw):
                if not bw_list:
                    M_face[idx_f] = np.eye(3)
                else:
                    m3 = np.zeros((3, 3), dtype=np.float64)
                    for b, w in bw_list:
                        if 0 <= b < len(sm):
                            m3 += w * sm[b, :3, :3]
                    M_face[idx_f] = S_flip @ m3 @ S_flip
            # Transport rest normal by M_face (or inverse-transpose; since scale~1, M_face @ N0 is exact for rotations)
            N_exp = np.einsum("fij,fj->fi", M_face, N0)
            n_exp_norm = np.linalg.norm(N_exp, axis=1)
            ok_exp = valid_f & (~coll_mask) & (n_exp_norm > 1e-6)
            dots = np.sum(Nt[ok_exp] * (N_exp[ok_exp] / n_exp_norm[ok_exp, None]), axis=1)
            inv_idx = np.nonzero(ok_exp)[0][dots < -0.15]
            inv_this = len(inv_idx)
            inverted_faces_set.update(int(x) for x in inv_idx)
        else:
            # Only check faces that have a deformed edge > 1.15x or collapsed neighbor to keep speed fast
            # Compute per-face max edge strain
            e0 = np.linalg.norm(Vt[F[:, 1]] - Vt[F[:, 0]], axis=1) / np.maximum(np.linalg.norm(V0[F[:, 1]] - V0[F[:, 0]], axis=1), 1e-6)
            e1 = np.linalg.norm(Vt[F[:, 2]] - Vt[F[:, 1]], axis=1) / np.maximum(np.linalg.norm(V0[F[:, 2]] - V0[F[:, 1]], axis=1), 1e-6)
            e2 = np.linalg.norm(Vt[F[:, 0]] - Vt[F[:, 2]], axis=1) / np.maximum(np.linalg.norm(V0[F[:, 0]] - V0[F[:, 2]], axis=1), 1e-6)
            f_str = np.maximum.reduce([np.maximum(e0, 1.0 / np.maximum(e0, 1e-6)),
                                       np.maximum(e1, 1.0 / np.maximum(e1, 1e-6)),
                                       np.maximum(e2, 1.0 / np.maximum(e2, 1e-6))])
            cand = np.nonzero(valid_f & (~coll_mask) & (f_str > 1.15))[0]
            for idx_f in cand:
                rv = rings[idx_f]
                if len(rv) < 4:
                    continue
                R_loc = _kabsch_rotation(V0[rv], Vt[rv])
                n_exp = R_loc @ N0[idx_f]
                if float(np.dot(Nt[idx_f], n_exp)) < -0.25:
                    inv_this += 1
                    inverted_faces_set.add(int(idx_f))
        inverted_occ += inv_this
        worst_frame_summary.append((fi, float(st_valid.max()) if len(st_valid) else 1.0))

    all_strains = np.concatenate(all_strains_list) if all_strains_list else np.array([1.0])
    top_edges = np.argsort(-max_strain_per_edge)[:10]
    worst_cases = []
    for ei in top_edges:
        if max_strain_per_edge[ei] <= 1.0001:
            continue
        u, v = int(E[ei, 0]), int(E[ei, 1])
        wf = int(worst_frame_per_edge[ei])
        mid_rest = ((V0[u] + V0[v]) * 0.5).round(1).tolist()
        mid_frame = ((frames_V[wf][u] + frames_V[wf][v]) * 0.5).round(1).tolist()
        item = dict(
            edge=[u, v],
            frame=wf,
            strain=round(float(max_strain_per_edge[ei]), 4),
            len_rest=round(float(L0[ei]), 2),
            len_frame=round(float(worst_lt_per_edge[ei]), 2),
            mid_rest=mid_rest,
            mid_frame=mid_frame,
            rigid=bool(rigid_edge_mask[ei]) if rigid_edge_mask is not None else None,
        )
        if vertex_labels is not None:
            item["labels"] = [str(vertex_labels[u]), str(vertex_labels[v])]
        worst_cases.append(item)

    rigid_unique_gt_112 = (
        int(np.sum(max_strain_per_edge[rigid_edge_mask] > 1.12))
        if (rigid_edge_mask is not None and np.any(rigid_edge_mask))
        else None
    )

    return dict(
        seq=seq_name,
        frames=nframes,
        edges_total=int(np.sum(valid_e)),
        faces_total=int(np.sum(valid_f)),
        max_edge_strain=round(float(all_strains.max()), 4),
        p99_edge_strain=round(float(np.percentile(all_strains, 99)), 4),
        p95_edge_strain=round(float(np.percentile(all_strains, 95)), 4),
        mean_edge_strain=round(float(all_strains.mean()), 4),
        stretched_edges_gt_1_12x=int(np.sum(max_strain_per_edge[valid_e] > 1.12)),
        stretched_edges_gt_1_20x=int(np.sum(max_strain_per_edge[valid_e] > 1.20)),
        stretched_edges_gt_1_50x=int(np.sum(max_strain_per_edge[valid_e] > 1.50)),
        stretched_edges_gt_2_00x=int(np.sum(max_strain_per_edge[valid_e] > 2.00)),
        occ_gt_1_12x=occ_gt_112,
        occ_gt_1_20x=occ_gt_120,
        occ_gt_1_50x=occ_gt_150,
        occ_gt_2_00x=occ_gt_200,
        rigid_edges_total=int(np.sum(rigid_edge_mask)) if rigid_edge_mask is not None else None,
        rigid_max_edge_strain=round(rigid_max_strain, 4) if rigid_edge_mask is not None else None,
        rigid_edges_gt_1_12x=rigid_unique_gt_112,
        rigid_occ_gt_1_12x=rigid_occ_gt_112 if rigid_edge_mask is not None else None,
        min_face_area_ratio=round(float(min_area_ratio), 4),
        collapsed_faces_unique=len(collapsed_faces_set),
        collapsed_faces_occ=collapsed_occ,
        inverted_faces_unique=len(inverted_faces_set),
        inverted_faces_occ=inverted_occ,
        inverted_or_collapsed_faces=len(collapsed_faces_set | inverted_faces_set),
        worst_frame=max(worst_frame_summary, key=lambda kv: kv[1])[0] if worst_frame_summary else 0,
        worst_cases=worst_cases,
    )


def summarize_suite(results: list[dict[str, Any]], label: str) -> dict[str, Any]:
    rigid_vals = [r["rigid_max_edge_strain"] for r in results if r["rigid_max_edge_strain"] is not None]
    rigid_gt = [r["rigid_edges_gt_1_12x"] for r in results if r["rigid_edges_gt_1_12x"] is not None]
    summary = dict(
        label=label,
        sequences=len(results),
        total_frames=sum(r["frames"] for r in results),
        max_edge_strain=round(max(r["max_edge_strain"] for r in results), 4),
        p99_edge_strain_max=round(max(r["p99_edge_strain"] for r in results), 4),
        max_stretched_edges_gt_1_20x=max(r["stretched_edges_gt_1_20x"] for r in results),
        total_occ_gt_1_20x=sum(r["occ_gt_1_20x"] for r in results),
        max_stretched_edges_gt_1_50x=max(r["stretched_edges_gt_1_50x"] for r in results),
        rigid_max_edge_strain=round(max(rigid_vals), 4) if rigid_vals else None,
        rigid_edges_gt_1_12x_max=max(rigid_gt) if rigid_gt else None,
        inverted_or_collapsed_total=sum(r["inverted_or_collapsed_faces"] for r in results),
        per_sequence=results,
    )
    gate_pass = (
        summary["max_edge_strain"] <= 1.25
        and (summary["rigid_edges_gt_1_12x_max"] in (None, 0))
        and summary["inverted_or_collapsed_total"] == 0
    )
    summary["hard_gate_pass"] = gate_pass
    return summary


def check_classic_dir(
    model_path: pathlib.Path,
    base_path: pathlib.Path,
    seq_dirs: dict[str, pathlib.Path],
    rigid_vert_mask: np.ndarray | None = None,
    vertex_labels: list[str] | None = None,
    label: str = "classic",
) -> dict[str, Any]:
    m = A22.decode_model(model_path.read_bytes())
    V0 = np.array(m["vertices"], dtype=np.float64)
    F = np.array(m["faces"], dtype=np.int32)
    vskins = m["vertex_skins"] or [0] * len(V0)
    base = AL.decode_base(base_path.read_bytes())
    results = []
    for role, sdir in seq_dirs.items():
        seq = AL.decode_sequence((sdir / "seq.dat").read_bytes())
        frames_V = []
        for fid in seq["frames"]:
            g, f = fid >> 16, fid & 65535
            fr = AL.decode_frame((sdir / f"frame_{g}_{f}.dat").read_bytes(), base)
            verts = [list(map(int, v)) for v in m["vertices"]]
            AL.apply_frame(verts, vskins, fr, base)
            frames_V.append(np.array(verts, dtype=np.float64))
        results.append(
            evaluate_frames(
                V0,
                F,
                frames_V,
                rigid_vert_mask=rigid_vert_mask,
                vertex_labels=vertex_labels,
                seq_name=role,
            )
        )
    return summarize_suite(results, label)


def check_a22_files(
    model_path: pathlib.Path,
    base_path: pathlib.Path,
    anim_paths: dict[str, pathlib.Path],
    rigid_vert_mask: np.ndarray | None = None,
    rigid_edge_mask: np.ndarray | None = None,
    vertex_labels: list[str] | None = None,
    label: str = "a22",
) -> dict[str, Any]:
    m = A22.decode_model(model_path.read_bytes())
    V0 = np.array(m["vertices"], dtype=np.float64)
    F = np.array(m["faces"], dtype=np.int32)
    bw = m["bone_weights"]
    assert bw is not None, "Model has no bone_weights"
    base = A22.decode_base(base_path.read_bytes())
    results = []
    for role, apath in anim_paths.items():
        anim = A22.decode_anim(apath.read_bytes())
        rig = A22.Rig(base, anim["pose"])
        t0, t1 = anim["range"]
        frames_V = []
        sm_list = []
        for t in range(t0, t1):
            sm = rig.skin_matrices(anim, float(t))
            sm_list.append(sm)
            frames_V.append(A22.skin_vertices(V0, bw, sm))
        results.append(
            evaluate_frames(
                V0,
                F,
                frames_V,
                rigid_vert_mask=rigid_vert_mask,
                rigid_edge_mask=rigid_edge_mask,
                vertex_labels=vertex_labels,
                skin_mats_per_frame=sm_list,
                bone_weights=bw,
                seq_name=role,
            )
        )
    return summarize_suite(results, label)


def check_cache_a22_npc(
    cache_dir: pathlib.Path,
    model_id: int,
    seq_ids: dict[str, int],
    label: str = "cache_a22",
    step: int = 1,
) -> dict[str, Any]:
    c = AL.Cache(cache_dir)
    m = A22.decode_model(c.file(7, model_id, 0))
    V0 = np.array(m["vertices"], dtype=np.float64)
    F = np.array(m["faces"], dtype=np.int32)
    bw = m["bone_weights"]
    assert bw is not None
    results = []
    for role, sid in seq_ids.items():
        seq = AL.sequence(sid, c)
        aid = seq["cached_animation"]
        anim = A22.decode_anim(c.file(22, aid >> 16, aid & 65535))
        base = A22.decode_base(c.file(1, anim["base"], 0))
        rig = A22.Rig(base, anim["pose"])
        r0, r1 = seq["cached_range"]
        count = r1 - r0
        frames_V = []
        sm_list = []
        for t in range(0, count, step):
            sm = rig.skin_matrices(anim, float(t))
            sm_list.append(sm)
            frames_V.append(A22.skin_vertices(V0, bw, sm))
        results.append(
            evaluate_frames(
                V0,
                F,
                frames_V,
                skin_mats_per_frame=sm_list,
                bone_weights=bw,
                seq_name=f"{role}({sid})",
            )
        )
    return summarize_suite(results, label)


def print_report(rep: dict[str, Any]) -> None:
    print(f"\n=== STRETCHCHECK: {rep['label']} ===")
    print(
        f"Overall: max_strain={rep['max_edge_strain']:.4f}x | p99_max={rep['p99_edge_strain_max']:.4f}x | "
        f"edges>1.20x(max_seq)={rep['max_stretched_edges_gt_1_20x']} | edges>1.50x(max_seq)={rep['max_stretched_edges_gt_1_50x']} | "
        f"rigid_max={rep['rigid_max_edge_strain']} (rigid>1.12x={rep['rigid_edges_gt_1_12x_max']}) | "
        f"inv_or_coll={rep['inverted_or_collapsed_total']} | HARD_GATE={'PASS' if rep['hard_gate_pass'] else 'FAIL'}"
    )
    print(f"{'Sequence':<16} {'Frames':>6} {'MaxStr':>8} {'P99Str':>8} {'>1.12x':>7} {'>1.20x':>7} {'>1.50x':>7} {'>2.00x':>7} {'RigMax':>8} {'Rig>1.12':>8} {'MinA/A0':>8} {'Inv/Col':>8}")
    for r in rep["per_sequence"]:
        rm = f"{r['rigid_max_edge_strain']:.3f}x" if r["rigid_max_edge_strain"] is not None else "   n/a"
        rg = str(r["rigid_edges_gt_1_12x"]) if r["rigid_edges_gt_1_12x"] is not None else "n/a"
        print(
            f"{r['seq']:<16} {r['frames']:>6} {r['max_edge_strain']:>7.3f}x {r['p99_edge_strain']:>7.3f}x "
            f"{r['stretched_edges_gt_1_12x']:>7} {r['stretched_edges_gt_1_20x']:>7} {r['stretched_edges_gt_1_50x']:>7} {r['stretched_edges_gt_2_00x']:>7} "
            f"{rm:>8} {rg:>8} {r['min_face_area_ratio']:>8.3f} {r['inverted_or_collapsed_faces']:>8}"
        )
        if r["worst_cases"]:
            w0 = r["worst_cases"][0]
            lbl = f" labels={w0.get('labels')}" if "labels" in w0 else ""
            print(f"    worst: frame {w0['frame']} edge {w0['edge']} strain={w0['strain']}x ({w0['len_rest']}->{w0['len_frame']}) mid={w0['mid_rest']}{lbl}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline-old-malakor", action="store_true")
    ap.add_argument("--benchmark-jagex", action="store_true")
    ap.add_argument("--json", type=pathlib.Path)
    args = ap.parse_args()
    out = {}
    if args.baseline_old_malakor:
        S4 = pathlib.Path(A22._AP.fix('<ROOT>/builds/raid-senntisten/boss-malakor-p1-stage4'))  # your own build folder
        skin = np.load(S4 / "skin.npy")
        # Rigid armor plates / weapon / helm (everything except cape/tabard soft cloth)
        rigid_mask = ~np.isin(skin, ["cape1", "cape2", "cape3", "tabard"])
        seq_dirs = {r: S4 / f"seq_{r}" for r in ("stand", "walk", "melee", "special", "death")}
        rep = check_classic_dir(
            S4 / "malakor_p1.bin",
            S4 / "skeleton/base_3082.dat",
            seq_dirs,
            rigid_vert_mask=rigid_mask,
            vertex_labels=skin.tolist(),
            label="OLD Malakor P1 Stage 4 (Classic Single-Label)",
        )
        print_report(rep)
        out["old_malakor"] = rep
    if args.benchmark_jagex:
        sol = check_cache_a22_npc(
            A22.CACHE_DEFAULT,
            52580,
            {"stand": 10874, "walk": 10878, "attack": 10884, "death": 10888},
            label="Real Jagex Sol Heredit (Archive 22)",
            step=2,
        )
        print_report(sol)
        out["sol_heredit"] = sol
        yama = check_cache_a22_npc(
            A22.CACHE_DEFAULT,
            10468,
            {"stand": 12140, "walk": 12141, "attack": 12145},
            label="Real Jagex Yama (Archive 22)",
            step=2,
        )
        print_report(yama)
        out["yama"] = yama
    if args.json:
        args.json.write_text(json.dumps(out, indent=2), encoding="utf-8")
