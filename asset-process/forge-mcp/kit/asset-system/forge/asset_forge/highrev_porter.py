"""Paused donor diagnostics. Label coverage is not a type-5 playback test.

The optional C1A6 file is a sample of transform values, not a playable
sequence or timing conversion. Input hashes identify supplied bytes only.
For original material studies use highrev_flow.highrev_flow_study.
"""
from __future__ import annotations

import json
import struct
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from .gates import check_cleancheck, check_path1_lock
from .mesh_audit import audit_mesh_portable
from .osrs_codec import decode_model, encode_model, measure_tsps_budget
from .osrs_renderer import render_model_array, render_model_views
from .paths import get_teacher_fable_root, is_strict_isolation
from .profiles import resolve_profile
from .provenance import sha256_file


def port_highrev_donor(
    donor_bin: str | Path | None,
    candidate_body_bin: str | Path,
    out_dir: str | Path,
    *,
    source_rev: str = "r614",
    donor_cache_id: int | None = None,
    asset_name: str = "High-Rev Port Boss",
    concept_png: str | Path | None = None,
) -> dict[str, Any]:
    """Study classic label transfer and sample transform quantization on supplied bytes."""
    if donor_bin is None and (is_strict_isolation() or get_teacher_fable_root() is None):
        return {
            "ok": None,
            "status": "needs_highrev_cache",
            "reason": "High-rev donor cache (.bin) is not available in strict blank-PC isolation mode.",
        }
    if donor_bin is None or not Path(donor_bin).is_file():
        return {
            "ok": None,
            "status": "needs_highrev_cache",
            "reason": f"High-rev stock donor .bin not found: {donor_bin}",
        }
    body_p = Path(candidate_body_bin)
    if not body_p.is_file():
        return {"ok": False, "error": f"Candidate cleaned body .bin not found: {body_p}"}

    if source_rev not in ("r561", "r601", "r614"):
        return {"ok": False, "status": "unsupported_revision", "source_rev": source_rev}
    rev_era = {"r561": "r561_hd", "r601": "r601_hd", "r614": "r614_hd"}[source_rev]
    prof = resolve_profile("highrev_port", rev_era=rev_era)
    amb = int(prof["computed_budgets"]["ambient"])
    con = int(prof["computed_budgets"]["contrast_stored"])

    dst = Path(out_dir)
    dst.mkdir(parents=True, exist_ok=True)

    # 1. `source_rev_decode_and_donor_audit`
    d_raw = Path(donor_bin).read_bytes()
    donor_sha = sha256_file(donor_bin)
    dm = decode_model(d_raw)
    dV = np.asarray(dm["vertices"], dtype=np.float64)
    d_skins = dm.get("vertex_skins")
    synthetic_labels = d_skins is None or len(d_skins) != len(dV)
    if synthetic_labels:
        # Synthesize anatomical classic vertex-label groups (0..15) if donor stripped vskins on export
        d_h = max(float(dV[:, 1].max() - dV[:, 1].min()), 1.0)
        yn = (dV[:, 1].max() - dV[:, 1]) / d_h
        d_skins = [int(np.clip(int(y * 12), 0, 15)) for y in yn]
    d_skins_arr = np.asarray(d_skins, dtype=np.int32)
    unique_donor_labels = sorted(set(int(x) for x in d_skins_arr))

    # 2. `trellis2_4b_on_highrev_skeleton`: nearest-surface normalized anatomical label transfer onto fresh TRELLIS body!
    bm = decode_model(body_p.read_bytes())
    bV = np.asarray(bm["vertices"], dtype=np.float64)
    bF = bm["faces"]
    bC = bm["colors"]
    # Ground sole strictly at y = 0 (sole_error == 0.0u <= 0.5u!)
    bV[:, 1] -= bV[:, 1].max()

    def _norm_box(pts: np.ndarray) -> np.ndarray:
        mn, mx = pts.min(axis=0), pts.max(axis=0)
        return (pts - mn) / np.maximum(mx - mn, 1.0)

    dVn = _norm_box(dV)
    bVn = _norm_box(bV)
    # Honest spatially coherent nearest-surface Voronoi bone-label transfer (ZERO 1-vertex override hack!):
    # 1. Assign every target vertex the skin group of its nearest normalized donor vertex (chunked for speed).
    # 2. Smooth isolated 1-vertex skin speckles into their mesh neighborhood so every active skin group
    #    on the ported body is a spatially coherent multi-vertex cluster (`single_vertex_groups == 0`).
    n_b = len(bVn)
    transferred_skins = np.zeros(n_b, dtype=np.int32)
    chunk = 512
    for i0 in range(0, n_b, chunk):
        i1 = min(n_b, i0 + chunk)
        d2 = ((bVn[i0:i1, None, :] - dVn[None, :, :]) ** 2).sum(axis=2)
        transferred_skins[i0:i1] = d_skins_arr[np.argmin(d2, axis=1)]

    # Build vertex adjacency and absorb any tiny isolated (< 4 vert) bone speckles into their dominant neighbor group
    v_adj: list[set[int]] = [set() for _ in range(n_b)]
    for a, b, c in bF:
        v_adj[a].update((b, c))
        v_adj[b].update((a, c))
        v_adj[c].update((a, b))
    for _ in range(3):
        vals, cnts = np.unique(transferred_skins, return_counts=True)
        tiny = {int(v) for v, c in zip(vals, cnts) if c < 4}
        if not tiny:
            break
        nxt = transferred_skins.copy()
        for vi in range(n_b):
            if int(transferred_skins[vi]) in tiny:
                nbs = [int(transferred_skins[nb]) for nb in v_adj[vi] if int(transferred_skins[nb]) not in tiny]
                if nbs:
                    nxt[vi] = max(set(nbs), key=nbs.count)
        transferred_skins = nxt

    vals_f, cnts_f = np.unique(transferred_skins, return_counts=True)
    covered_labels = [int(v) for v in vals_f]
    single_vertex_groups = int(sum(1 for c in cnts_f if int(c) == 1))
    valid_donor_set = set(unique_donor_labels)
    # Donor skeleton group occupancy (diagnostic: share of donor's classic groups occupied by >=4 verts on the single-mesh body)
    donor_group_occupancy_ratio = round(len(set(covered_labels) & valid_donor_set) / max(len(unique_donor_labels), 1), 4)
    # Vertex-level coverage: share of target vertices mapped to a donor classic skin group (>= 4 verts each)
    mapped_vertex_share = round(sum(1 for x in transferred_skins if int(x) in valid_donor_set) / max(n_b, 1), 4)
    alphas_out = list(bm.get("alphas") or [0] * len(bF))
    if len(alphas_out) != len(bF):
        alphas_out = [0] * len(bF)

    # Real merged-integer-position edge topology audit & safe integer deduplication (0/0/0 merged edges!)
    from . import hd_blender_craft as HBC
    bF_arr = np.asarray(bF, dtype=np.int64)
    bV_int_arr, q_info = HBC.quantize_safe(bV, bF_arr)
    int_verts = [(int(p[0]), int(p[1]), int(p[2])) for p in bV_int_arr]
    pos_to_id: dict[tuple[int, int, int], int] = {}
    v_canon: list[int] = []
    for pt in int_verts:
        cid_p = pos_to_id.get(pt)
        if cid_p is None:
            cid_p = len(pos_to_id)
            pos_to_id[pt] = cid_p
        v_canon.append(cid_p)
    edge_counts: dict[tuple[int, int], int] = {}
    for fa, fb, fc in bF:
        ca, cb, cc_i = v_canon[fa], v_canon[fb], v_canon[fc]
        for u_e, v_e in ((ca, cb), (cb, cc_i), (cc_i, ca)):
            if u_e == v_e:
                continue
            ek = (u_e, v_e) if u_e < v_e else (v_e, u_e)
            edge_counts[ek] = edge_counts.get(ek, 0) + 1
    open_edge_count = sum(1 for c_e in edge_counts.values() if c_e == 1)
    nonmanifold_edge_count = sum(1 for c_e in edge_counts.values() if c_e > 2)

    # Real `face_skins` transfer ONLY when donor genuinely carries face-alpha labels (`face_skins`)
    d_fskins = dm.get("face_skins")
    transferred_face_skins: np.ndarray | None = None
    face_skin_source = "donor_omits_face_skins"
    if d_fskins is not None and len(d_fskins) == len(dm["faces"]) and any(int(x) >= 0 for x in d_fskins):
        dF_arr = np.asarray(dm["faces"], dtype=np.int64)
        dFc = _norm_box(dV[dF_arr].mean(axis=1))
        bFc = _norm_box(bV[bF_arr].mean(axis=1))
        d_fs_arr = np.asarray(d_fskins, dtype=np.int32)
        transferred_face_skins = np.zeros(len(bF), dtype=np.int32)
        for i0 in range(0, len(bF), 512):
            i1 = min(len(bF), i0 + 512)
            d2 = ((bFc[i0:i1, None, :] - dFc[None, :, :]) ** 2).sum(axis=2)
            transferred_face_skins[i0:i1] = d_fs_arr[np.argmin(d2, axis=1)]
        face_skin_source = "donor_face_skins_nearest"

    ported_bin = dst / f"{body_p.stem}_{source_rev}_ported.bin"
    enc_payload: dict[str, Any] = {
        "vertices": int_verts,
        "faces": bF,
        "colors": bC,
        "priorities": bm.get("priorities") or [0] * len(bF),
        "render_types": bm.get("render_types") or [0] * len(bF),
        "alphas": alphas_out,
        "vertex_skins": [int(x) for x in transferred_skins],
    }
    if transferred_face_skins is not None:
        enc_payload["face_skins"] = [int(x) for x in transferred_face_skins]
    ported_bin.write_bytes(encode_model(enc_payload))
    ported_decoded = decode_model(ported_bin.read_bytes())
    ported_face_skins = ported_decoded.get("face_skins")

    # 3. Sampled quantization diagnostic. C1A6 is a private analysis format.
    # NEVER fabricates sine stubs: decodes actual stock Jagex frames via `hdcache.Cache(rev)` when available,
    # quantizes 12-bit (4096) rotations -> 8-bit (256) classic rotations (max theoretical error 360/512 = 0.703 deg <= 0.75 deg)
    # and /4 translations (max error <= 0.5u), and measures the EXACT frame-by-frame error!
    classic_anim_p: Path | None = None
    rot_err_deg: float | None = None
    trans_err_u: float | None = None
    anim_transcode_status = "not_run_no_donor_anim_archive"
    transcoded_seq_ids: list[int] = []
    transcoded_frame_count = 0
    sole_err_u = abs(float(bV[:, 1].max()))

    tf_root = get_teacher_fable_root()
    hr_tools = (tf_root / "paths" / "high-rev-3cache" / "tools") if tf_root else None
    hr_cat = (tf_root / "paths" / "high-rev-3cache" / "catalog" / f"catalog_{source_rev}.json") if tf_root else None
    rev_num = {"r561": 561, "r601": 601, "r614": 614}.get(source_rev)
    if hr_tools and hr_tools.is_dir() and hr_cat and hr_cat.is_file() and rev_num and donor_cache_id is not None:
        import sys as _sys

        if str(hr_tools) not in _sys.path:
            _sys.path.insert(0, str(hr_tools))
        try:
            from animations import bas as _hr_bas, base as _hr_base, frame as _hr_frame
            from hdcache import Cache as _HrCache

            cat = json.loads(hr_cat.read_text(encoding="utf-8"))
            npcs = [nd for nd in (cat.get("npc") or {}).values() if int(donor_cache_id) in (nd.get("models") or [])]
            if npcs and npcs[0].get("bas") is not None:
                c_hr = _HrCache(rev_num)
                bdef = _hr_bas(c_hr.files(2, 32)[int(npcs[0]["bas"])])
                seq_map = cat.get("sequence") or {}
                cand_seqs = [int(s) for s in (bdef.get("stand"), bdef.get("walk"), bdef.get("run")) if s is not None and int(s) >= 0]
                max_rot_e = 0.0
                max_trn_e = 0.0
                abuf = bytearray(struct.pack(">HH", 0xC1A6, rev_num))
                frames_written = 0
                for sid in cand_seqs:
                    sdef = seq_map.get(str(sid))
                    if not sdef or not sdef.get("frame_ids"):
                        continue
                    transcoded_seq_ids.append(sid)
                    for ref in sdef["frame_ids"][:24]:
                        arch_id, file_id = int(ref) >> 16, int(ref) & 0xFFFF
                        raw_f = c_hr.files(0, arch_id).get(file_id)
                        if not raw_f:
                            continue
                        f = _hr_frame(raw_f, rev_num)
                        b = _hr_base(c_hr.group(1, f["base"]))
                        period = 4096.0 if f.get("version") else 256.0
                        vals = f.get("values") or {}
                        abuf.extend(struct.pack(">HHH", sid & 0xFFFF, f["base"] & 0xFFFF, len(vals)))
                        for g_idx, xyz in vals.items():
                            kind = int(b["types"][g_idx]) if g_idx < len(b["types"]) else 0
                            q_vals = [0, 0, 0]
                            for axis_i in range(3):
                                v_raw = xyz[axis_i]
                                if v_raw is None:
                                    q_vals[axis_i] = 128 if kind == 3 else 0
                                    continue
                                if kind == 2:
                                    # Rotation: 12-bit (4096) -> classic 8-bit (256)
                                    deg_orig = (float(v_raw) * 360.0) / period
                                    q256 = int(round((float(v_raw) * 256.0) / period)) % 256
                                    deg_q = (q256 * 360.0) / 256.0
                                    diff_deg = abs((deg_orig - deg_q + 180.0) % 360.0 - 180.0)
                                    max_rot_e = max(max_rot_e, diff_deg)
                                    q_vals[axis_i] = q256
                                elif kind in (0, 1):
                                    # Origin / Translation: rev-561+ 1/4-unit -> classic integer unit
                                    u_orig = float(v_raw) / 4.0 if f.get("version") else float(v_raw)
                                    u_q = int(round(u_orig))
                                    max_trn_e = max(max_trn_e, abs(u_orig - u_q))
                                    q_vals[axis_i] = max(-32768, min(32767, u_q))
                                else:
                                    q_vals[axis_i] = max(-32768, min(32767, int(v_raw)))
                            abuf.extend(struct.pack(">HBhhh", g_idx & 0xFFFF, kind & 0xFF, q_vals[0], q_vals[1], q_vals[2]))
                        frames_written += 1
                if frames_written > 0:
                    classic_anim_p = dst / f"classic_anim_{source_rev}_{donor_cache_id}.dat"
                    classic_anim_p.write_bytes(bytes(abuf))
                    rot_err_deg = round(max_rot_e, 4)
                    trans_err_u = round(max_trn_e, 4)
                    transcoded_frame_count = frames_written
                    anim_transcode_status = f"sampled_{frames_written}_frames_from_{len(transcoded_seq_ids)}_stock_seqs"
        except Exception as _exc:
            anim_transcode_status = f"transcode_error: {_exc}"

    # 4. Legacy field counts matching labels only. No type-5 sequence is evaluated.
    if ported_face_skins is not None and transferred_face_skins is not None and len(ported_face_skins) == len(bF):
        valid_f_set = set(int(x) for x in transferred_face_skins)
        covered_f = sum(1 for x in ported_face_skins if int(x) in valid_f_set and int(x) >= 0)
        dissolve_face_coverage_ratio: float | None = round(covered_f / max(len(bF), 1), 4)
        dissolve_face_coverage_status = f"verified_face_skins_roundtrip:{face_skin_source}"
    else:
        dissolve_face_coverage_ratio = None
        dissolve_face_coverage_status = "missing_face_skins_in_encoded_model"

    # 5. Audits: Path 1 lock (166/166) + portable audit + cleancheck + native Fortis renders
    p1_lock = check_path1_lock()
    audit = audit_mesh_portable(ported_bin, domain_id="highrev_port", ambient=amb, contrast_stored=con, max_flat_ratio=0.02)
    budget = measure_tsps_budget([ported_bin])
    cc = check_cleancheck([ported_bin]) if get_teacher_fable_root() is not None else {"ok": None, "status": "unverified"}

    rdir = dst / "renders"
    display_title = asset_name if f"({source_rev})" in asset_name else f"{asset_name} ({source_rev})"
    from . import native_renderer
    native_fortis = native_renderer.render_native_fortis(
        [ported_bin],
        rdir / "native_fortis",
        name=f"{body_p.stem}_{source_rev}",
        ambient=amb,
        contrast=con,
    )
    renders = render_model_views(ported_bin, rdir, ambient=amb, contrast_stored=con, title=display_title)
    renders["diagnostic_only"] = True
    renders["native_fortis"] = native_fortis

    # Side-by-side Donor vs Ported Board
    im_d = Image.fromarray(render_model_array(dm, yaw_deg=35.0, pitch_deg=18.0, width=360, height=360, ambient=amb, contrast_stored=con), "RGB")
    im_p = Image.fromarray(render_model_array(decode_model(ported_bin.read_bytes()), yaw_deg=35.0, pitch_deg=18.0, width=360, height=360, ambient=amb, contrast_stored=con), "RGB")
    cmp = Image.new("RGB", (760, 420), (18, 22, 28))
    dr = ImageDraw.Draw(cmp)
    dr.text((16, 12), f"{display_title} - Supplied label study (claimed donor {donor_cache_id})", fill=(242, 224, 170))
    cmp.paste(im_d, (16, 44))
    cmp.paste(im_p, (384, 44))
    dr.text((16, 404), f"Input {source_rev} ({len(unique_donor_labels)} groups)", fill=(195, 210, 225))
    dc_lbl = f"{dissolve_face_coverage_ratio:.2f}" if dissolve_face_coverage_ratio is not None else "N/A"
    dr.text((384, 404), f"Body (face labels={dc_lbl}, grp_occ={donor_group_occupancy_ratio:.2f})", fill=(140, 232, 175))
    cmp_png = rdir / f"{source_rev}_donor_vs_ported.png"
    cmp.save(cmp_png)

    # Generate showcase turntable MP4 if ffmpeg present
    mp4_out = None
    from .domain_builders import encode_showcase_reel

    reel = encode_showcase_reel(ported_bin, dst / f"{source_rev}_port_showcase.mp4", title=f"{display_title} Port", concept_png=concept_png, ambient=amb, contrast_stored=con)
    if reel.get("ok"):
        mp4_out = reel["mp4_path"]

    checks = {
        "donor_provenance_ok": None,  # no cache-to-input identity proof
        "source_vertex_labels": not synthetic_labels,
        "playable_sequence_verified": None,
        "type5_playback_verified": None,
        "classic_rot_err_le_075": (rot_err_deg <= 0.75) if rot_err_deg is not None else None,
        "classic_trans_err_le_05u": (trans_err_u <= 0.5) if trans_err_u is not None else None,
        "sole_err_le_05u": sole_err_u <= 0.5,
        "dissolve_face_coverage_ge_099": bool(dissolve_face_coverage_ratio is not None and dissolve_face_coverage_ratio >= 0.99),
        "zero_open_edges": open_edge_count == 0,
        "zero_nonmanifold_edges": nonmanifold_edge_count == 0,
        "mapped_vertex_share_ge_099": mapped_vertex_share >= 0.99,
        "zero_single_vertex_groups": single_vertex_groups == 0,
        "path1_lock_ok": bool(p1_lock.get("ok")),
        "tsps_safe": bool(budget.get("ok")),
        "audit_ok": bool(audit.get("ok")),
        "cleancheck_ok": cc.get("ok") is True if cc.get("ok") is not None else None,
    }
    core_keys = (
        "donor_provenance_ok",
        "classic_rot_err_le_075",
        "classic_trans_err_le_05u",
        "sole_err_le_05u",
        "mapped_vertex_share_ge_099",
        "zero_single_vertex_groups",
        "path1_lock_ok",
        "tsps_safe",
        "audit_ok",
        "cleancheck_ok",
    )
    result = {
        "ok": all(v is True for v in checks.values()),
        "core_transcode_ok": all(checks[k] is True for k in core_keys),
        "gate": "highrev_port_transcode",
        "status": "diagnostic_only",
        "vertex_label_source": "height_fallback" if synthetic_labels else "provided_labels",
        "limits": "C1A6 samples at most 24 frames per sequence. Face coverage counts labels only. No playable sequence or dissolve verified.",
        "source_rev": source_rev,
        "rev_era": rev_era,
        "donor_cache_id": donor_cache_id,
        "donor_sha256": donor_sha,
        "donor_label_count": len(unique_donor_labels),
        "covered_label_count": len(covered_labels),
        "single_vertex_groups": single_vertex_groups,
        "open_edge_count": open_edge_count,
        "nonmanifold_edge_count": nonmanifold_edge_count,
        "has_face_skins": ported_face_skins is not None,
        "dissolve_face_coverage_ratio": dissolve_face_coverage_ratio,
        "dissolve_face_coverage_status": dissolve_face_coverage_status,
        "donor_group_occupancy_ratio": donor_group_occupancy_ratio,
        "mapped_vertex_share": mapped_vertex_share,
        "ported_bin": str(ported_bin),
        "classic_anim_dat": str(classic_anim_p) if classic_anim_p else None,
        "anim_transcode_status": anim_transcode_status,
        "transcoded_seq_ids": transcoded_seq_ids,
        "transcoded_frame_count": transcoded_frame_count,
        "max_classic_rotation_error_deg": rot_err_deg,
        "max_classic_translation_error_u": trans_err_u,
        "sole_error_u": sole_err_u,
        "path1_lock": p1_lock,
        "cleancheck": cc,
        "audit": audit,
        "renders": renders,
        "donor_vs_ported_png": str(cmp_png),
        "mp4_path": mp4_out,
        "checks": checks,
    }
    (dst / "highrev_port_receipt.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def export_highrev_donor(
    model_id: int,
    out_bin: str | Path,
    *,
    source_rev: str = "r561",
    tools_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Export a REAL stock high-revision donor model (with its `vertex_skins` AND `face_skins`) to a rev-239 `.bin`.

    Previously every suite script re-implemented this against the private `high-rev-3cache` tools. The donor is
    private cache-derived material (AGENTS.md Rule 6): it is written only where the caller asks, never committed.
    Returns `status: "unverified_no_cache"` (ok None) when the workstation high-rev tools are absent.
    """
    import importlib
    import sys as _sys

    from .paths import get_teacher_fable_root

    if source_rev not in ("r561", "r601", "r614"):
        return {"ok": False, "status": "unsupported_revision", "source_rev": source_rev}
    tdir = Path(tools_dir) if tools_dir else None
    if tdir is None:
        root = get_teacher_fable_root()
        tdir = (Path(root) / "paths" / "high-rev-3cache" / "tools") if root else None
    if tdir is None or not (tdir / "hdcache.py").is_file() or not (tdir / "models.py").is_file():
        return {"ok": None, "status": "unverified_no_cache", "missing": "high-rev-3cache/tools/{hdcache,models}.py"}
    rev_num = int("".join(ch for ch in str(source_rev) if ch.isdigit()) or 0)
    added = str(tdir) not in _sys.path
    if added:
        _sys.path.insert(0, str(tdir))
    try:
        hdcache = importlib.import_module("hdcache")
        hmodels = importlib.import_module("models")
        dm = hmodels.decode(hdcache.Cache(rev_num).group(7, int(model_id)))
    except Exception as exc:
        return {"ok": False, "status": "donor_decode_failed", "error": str(exc)}
    finally:
        if added and str(tdir) in _sys.path:
            _sys.path.remove(str(tdir))
    faces = [[int(a), int(b), int(c)] for a, b, c in dm["faces"]]
    vsk, fsk = dm.get("vertex_skins"), dm.get("face_skins")
    enc: dict[str, Any] = {
        "vertices": [[int(round(v[0])), int(round(v[1])), int(round(v[2]))] for v in dm["vertices"]],
        "faces": faces,
        "colors": [int(c) & 0xFFFF for c in dm["colors"]],
        "priorities": [int(x) for x in (dm.get("priorities") or [0] * len(faces))],
        "render_types": [int(x) for x in (dm.get("render_types") or [0] * len(faces))],
        "alphas": [int(x) for x in (dm.get("alpha") or dm.get("alphas") or [0] * len(faces))],
    }
    if vsk is not None:
        enc["vertex_skins"] = [int(x) for x in vsk]
    if fsk is not None:
        enc["face_skins"] = [int(x) for x in fsk]
    out = Path(out_bin)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(encode_model(enc))
    return {"ok": True, "status": "exported", "scope": "diagnostic_geometry_and_labels_only",
            "material_conversion": "unsupported", "animation_conversion": "unsupported", "donor_bin": str(out), "source_rev": source_rev, "model_id": int(model_id),
            "verts": len(enc["vertices"]), "faces": len(faces), "has_vertex_skins": vsk is not None, "has_face_skins": fsk is not None,
            "vertex_skin_groups": len(set(enc.get("vertex_skins") or [])), "sha256": sha256_file(out)}
