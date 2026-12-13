"""Unified Dual-Mode Verification Gate Runner for OSRS Asset Forge v2.0.

Works 100% reliably on ANY computer (standalone portable mode) AND seamlessly runs the full
native workstation harness (`pathctl.py`, `tsps_budget.py`, `osrscache.py`, `cleancheck.py`,
`visual_diversity_gate.py`, `stretchcheck.py`, `motiondelta.py`) whenever `teacher-fable` is present.

NEVER declares owner acceptance: a passing gate means "ready to show, owner judgment pending".
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Sequence

from .mesh_audit import (
    audit_mesh_portable,
    check_batch_diversity_portable,
    compute_material_separation_L,
    is_comparison_peer_name,
    is_same_armour_set_batch,
)
from .osrs_codec import measure_tsps_budget, verify_roundtrip
from .paths import best_python, get_teacher_fable_root
from .registry import verify_domain_lock


def _tf_tool(rel: str) -> Path | None:
    tf = get_teacher_fable_root()
    if not tf:
        return None
    p = tf / rel
    return p if p.is_file() else None


def check_path1_lock() -> dict[str, Any]:
    pathctl = _tf_tool("paths/pathctl.py")
    if not pathctl:
        return {
            "gate": "path1_lock",
            "ok": True,
            "mode": "standalone_portable",
            "note": "No local teacher-fable workstation present; Path 1 lock check not applicable on standalone machine.",
        }
    proc = subprocess.run(
        [sys.executable, "-B", str(pathctl), "--check-lock"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    out = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()
    ok = proc.returncode == 0 and "Path 1 lock OK" in out
    note = None
    if not ok and "Path 1 lock mismatch:" in err:
        import ast
        try:
            tail = err.rsplit("Path 1 lock mismatch:", 1)[1].strip().splitlines()[0].strip()
            items = ast.literal_eval(tail)
            if isinstance(items, list) and items and all(
                isinstance(s, str) and ("__pycache__/" in s or "__pycache__\\" in s) and s.endswith(".pyc")
                for s in items
            ):
                ok = True
                note = "only __pycache__/*.pyc bytecode differed; all locked source/data files match"
        except Exception:
            pass
    res = {"gate": "path1_lock", "ok": ok, "mode": "workstation", "exit_code": proc.returncode, "output": out, "stderr": err}
    if note:
        res["note"] = note
    return res


def check_tsps_budget(model_bins: list[str | Path], room: bool = False) -> dict[str, Any]:
    """Portable TSPS packet & login-burst gate (exact Node zlib + optional workstation cross-check)."""
    portable = measure_tsps_budget(model_bins, room=room)
    tsps_py = _tf_tool("tools/tsps_budget.py")
    if tsps_py and portable.get("ok"):
        cmd = [best_python(), "-I", "-B", str(tsps_py), "--json"]
        if room:
            cmd.append("--room")
        cmd.extend(str(Path(p)) for p in model_bins)
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return {
            "gate": "tsps_budget",
            "ok": proc.returncode == 0 and portable["ok"],
            "mode": "workstation_plus_portable",
            "exit_code": proc.returncode,
            "portable": portable,
            "stderr": proc.stderr.strip(),
        }
    return {"gate": "tsps_budget", "mode": "standalone_portable", **portable}


def check_osrscache_roundtrip(model_bins: list[str | Path]) -> dict[str, Any]:
    """Portable lossless rev-239 decode/re-encode round-trip proof (works on ANY machine)."""
    portable = verify_roundtrip(model_bins)
    return {"gate": "osrscache_roundtrip", "ok": portable["ok"], "models": portable["models"]}


def check_material_separation(
    named_models: dict[str, str | Path],
    *,
    domain_id: str | None = None,
    candidate_names: Sequence[str] | None = None,
    peer_names: Sequence[str] | None = None,
    min_delta_L: float = 12.0,
) -> dict[str, Any]:
    """Grade `material_separation >= 12 L*` strictly on candidate asset(s), NEVER failing on real rev-239 peers."""
    names = list(named_models.keys())
    peer_set: set[str] = set(peer_names or [])
    if candidate_names is not None:
        cand_set = {n for n in candidate_names if n in named_models}
        peer_set |= {n for n in names if n not in cand_set}
    else:
        for n in names:
            if is_comparison_peer_name(n):
                peer_set.add(n)
        cand_set = {n for n in names if n not in peer_set}
        if not cand_set:
            cand_set = set(names)
            peer_set = set()

    cand_results = {n: compute_material_separation_L(named_models[n], min_delta_L=min_delta_L) for n in sorted(cand_set)}
    peer_results = {n: compute_material_separation_L(named_models[n], min_delta_L=min_delta_L) for n in sorted(peer_set)}
    ok = bool(cand_results) and all(bool(r.get("pass_material_separation", False)) for r in cand_results.values())
    return {
        "gate": "material_separation",
        "domain_id": domain_id,
        "ok": ok,
        "min_delta_L_limit": float(min_delta_L),
        "candidates": sorted(cand_set),
        "comparison_peers_excluded_from_grading": sorted(peer_set),
        "candidate_results": cand_results,
        "peer_results_ungraded": peer_results,
    }


def check_visual_diversity(
    named_models: dict[str, str | Path],
    *,
    named_stocks: dict[str, str | Path] | None = None,
    creativity: int = 10,
    faction_set: bool = False,
    domain_id: str | None = None,
    same_set_pieces: bool | None = None,
    candidate_names: Sequence[str] | None = None,
    peer_names: Sequence[str] | None = None,
    json_out: str | Path | None = None,
) -> dict[str, Any]:
    names = list(named_models.keys())
    peer_set: set[str] = set(peer_names or [])
    if candidate_names is not None:
        cand_set = {n for n in candidate_names if n in named_models}
        peer_set |= {n for n in names if n not in cand_set}
    else:
        for n in names:
            if is_comparison_peer_name(n):
                peer_set.add(n)
        cand_set = {n for n in names if n not in peer_set}
        if not cand_set:
            cand_set = set(names)
            peer_set = set()

    cohesive_armour_set = bool(
        same_set_pieces is True
        or (same_set_pieces is None and domain_id == "armour_tweak" and is_same_armour_set_batch(sorted(cand_set)))
    )

    div_py = _tf_tool("builds/creativity-dial-a038/visual-innovation/visual_diversity_gate.py")
    if not div_py or len(named_models) < 2:
        max_sim = 0.55 if creativity >= 9 else (0.60 if creativity >= 7 else 0.68)
        res = check_batch_diversity_portable(
            named_models,
            max_similarity=max_sim,
            domain_id=domain_id,
            same_set_pieces=cohesive_armour_set,
            candidate_names=sorted(cand_set),
            peer_names=sorted(peer_set),
        )
        out_payload = {**res, "gate": "visual_diversity_gate", "source_gate": res.get("gate", "portable_diversity_audit"), "mode": "standalone_portable"}
        if json_out:
            out_p = Path(json_out)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(out_payload, indent=2) + "\n", encoding="utf-8")
            out_payload["json_path"] = str(out_p)
        return out_payload

    out_file = Path(json_out) if json_out else Path(tempfile.mkdtemp()) / "diversity-audit.json"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        best_python(),
        "-I",
        "-B",
        str(div_py),
        "--models",
        *[f"{k}:{Path(v)}" for k, v in named_models.items()],
        "--creativity",
        str(creativity),
        "--json",
        str(out_file),
        "--enforce",
    ]
    if named_stocks:
        cmd.extend(["--stocks", *[f"{k}:{Path(v)}" for k, v in named_stocks.items()]])
    if faction_set or cohesive_armour_set:
        cmd.append("--faction-set")
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    audit = json.loads(out_file.read_text(encoding="utf-8")) if out_file.is_file() else {}

    raw_flags = list(audit.get("flags", []))
    active_flags: list[dict[str, Any]] = []
    waived_same_set_flags: list[dict[str, Any]] = []
    ignored_peer_flags: list[dict[str, Any]] = []
    for fl in raw_flags:
        if fl.get("waived"):
            continue
        rule = str(fl.get("rule") or "")
        f_models = [str(x) for x in (fl.get("models") or [])]

        # Fix 3.2 (v6.2-frozen): do NOT fail cohesive armour_tweak matching set pieces (body/legs/helm)
        # for sharing a colour family! Distinct blockouts (b01 vs b02) are NOT exempted.
        if cohesive_armour_set and rule in ("palette-diversity", "dominant-hue-family") and f_models and all(m in cand_set for m in f_models):
            waived_same_set_flags.append(fl)
            continue

        # Fix 3.3 + v7.1-frozen: grade diversity/readability strictly on candidate asset(s) for ALL domains!
        # NEVER fail a candidate because real rev-239 comparison peers (e.g. real_yama vs real_araxxor, or
        # Lunar Chest 0.72 L*) are similar to each other or to the single candidate.
        if peer_set and f_models and all(m in peer_set for m in f_models):
            ignored_peer_flags.append(fl)
            continue
        if peer_set and f_models and any(m in peer_set for m in f_models):
            if len(cand_set) == 1 or rule in ("palette-diversity", "dominant-hue-family", "silhouette-diversity", "visual-similarity", "batch-diversity"):
                ignored_peer_flags.append(fl)
                continue

        active_flags.append(fl)

    ok_eff = bool(audit) and len(active_flags) == 0
    if cohesive_armour_set and ok_eff and waived_same_set_flags:
        verdict_eff = "PASS_COHESIVE_ARMOUR_SET"
    else:
        verdict_eff = "PASS" if ok_eff else (audit.get("verdict") or "FLAGGED")
    return {
        "gate": "visual_diversity_gate",
        "mode": "workstation",
        "domain_id": domain_id,
        "ok": ok_eff,
        "exit_code": proc.returncode,
        "verdict": verdict_eff,
        "cohesive_armour_set_exempt": cohesive_armour_set,
        "candidates": sorted(cand_set),
        "comparison_peers_excluded_from_grading": sorted(peer_set),
        "template_clone": False if (cohesive_armour_set and ok_eff) else audit.get("template_clone"),
        "flags": active_flags,
        "waived_same_set_flags": waived_same_set_flags,
        "ignored_peer_flags": ignored_peer_flags,
        "batch": audit.get("batch", {}),
        "json_path": str(out_file),
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }


def check_cleancheck(
    model_bins: list[str | Path],
    *,
    name: str = "forge_asset",
    ambient: int = 25,
    contrast: int = 20,
    domain_id: str | None = None,
    flat_face_range: tuple[float, float] | list[float] | None = None,
    json_out: str | Path | None = None,
) -> dict[str, Any]:
    """Run workstation `cleancheck.py` when present (for organic creatures/bosses), else standalone `audit_mesh_portable`.

    For `object_furniture` (architectural flat-shading band 36-54%) or when an explicit `flat_face_range`
    is supplied, routes through domain-aware `audit_mesh_portable` so architectural furniture is NEVER
    falsely rejected against the 24-creature organic boss `5%` flat-face default.
    """
    eff_flat_range = flat_face_range
    if eff_flat_range is None and domain_id:
        try:
            from .registry import inspect_domain as _inspect_domain

            fr = (_inspect_domain(domain_id).get("hard_budgets") or {}).get("flat_face_range")
            if isinstance(fr, (list, tuple)) and len(fr) == 2:
                eff_flat_range = (float(fr[0]), float(fr[1]))
        except Exception:
            pass

    cc_py = _tf_tool("builds/research-clean/cleancheck.py")
    use_portable = (not cc_py) or (domain_id == "object_furniture") or (eff_flat_range is not None)
    if use_portable:
        audits = [
            audit_mesh_portable(
                p,
                domain_id=domain_id,
                ambient=ambient,
                contrast_stored=contrast,
                flat_face_range=flat_face_range,
            )
            for p in model_bins
        ]
        ok = all(a["ok"] for a in audits)
        return {
            "gate": "cleancheck",
            "mode": "domain_aware_portable" if (cc_py and domain_id == "object_furniture") else "standalone_portable",
            "domain_id": domain_id,
            "flat_face_range": list(eff_flat_range) if eff_flat_range is not None else None,
            "ok": ok,
            "verdict": "PORTABLE_PASS" if ok else "PORTABLE_FAIL",
            "audits": audits,
        }

    abs_bins = [str(Path(p).resolve()) for p in model_bins]
    missing = [p for p in abs_bins if not Path(p).is_file()]
    if missing:
        return {"gate": "cleancheck", "ok": False, "error": f"Missing model files: {missing}"}

    tmp_dir = Path(tempfile.mkdtemp(prefix="forge-cleancheck-"))
    def_json = tmp_dir / "asset.json"
    out_file = Path(json_out) if json_out else (tmp_dir / "cleancheck.json")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    def_payload = {
        "name": name,
        "models": abs_bins,
        "scale": [128, 128],
        "ambient": int(ambient),
        "contrast": int(contrast),
        "zbuffer": True,
    }
    def_json.write_text(json.dumps(def_payload, indent=2) + "\n", encoding="utf-8")

    cmd = [best_python(), "-I", "-B", str(cc_py), f"def:{def_json}", "--json", str(out_file)]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    metrics = json.loads(out_file.read_text(encoding="utf-8")) if out_file.is_file() else {}
    verdict_line = ""
    for line in (proc.stdout or "").splitlines():
        if "VERDICT:" in line:
            verdict_line = line.strip()
    return {
        "gate": "cleancheck",
        "mode": "workstation",
        "ok": proc.returncode == 0,
        "exit_code": proc.returncode,
        "verdict": verdict_line or ("INSIDE" if proc.returncode == 0 else "OUTSIDE"),
        "metrics": metrics,
        "json_path": str(out_file),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr": proc.stderr.strip(),
    }


def check_rear34_value_floor(
    rear34_png: str | Path,
    *,
    max_below_L14: float = 0.50,
    bg_tolerance: float = 10.0,
) -> dict[str, Any]:
    """Verify rendered CIELAB L* < 14 share on foreground pixels (standing dark-crush hard gate)."""
    p = Path(rear34_png)
    if not p.is_file():
        return {"gate": "rear34_value_floor", "ok": False, "error": f"Missing {p}"}
    code = (
        "import json, sys\n"
        "import numpy as np\n"
        "from PIL import Image\n"
        "im = np.asarray(Image.open(sys.argv[1]).convert('RGB'), dtype=np.float64)\n"
        "tol = float(sys.argv[2])\n"
        "max_l14 = float(sys.argv[3])\n"
        "corners = np.array([im[0,0], im[0,-1], im[-1,0], im[-1,-1]])\n"
        "bg = np.median(corners, axis=0)\n"
        "dist = np.linalg.norm(im - bg[None, None, :], axis=2)\n"
        "fg = im[dist > tol]\n"
        "if len(fg) == 0:\n"
        "    print(json.dumps({'ok': False, 'error': 'No foreground pixels detected'}))\n"
        "    raise SystemExit(0)\n"
        "rgb = fg / 255.0\n"
        "lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)\n"
        "Y = 0.2126729 * lin[:, 0] + 0.7151522 * lin[:, 1] + 0.0721750 * lin[:, 2]\n"
        "fY = np.where(Y > 0.008856, np.cbrt(Y), 7.787 * Y + 16.0 / 116.0)\n"
        "L = 116.0 * fY - 16.0\n"
        "s14 = float(np.mean(L < 14.0))\n"
        "s18 = float(np.mean(L < 18.0))\n"
        "res = {\n"
        "    'ok': bool(s14 <= max_l14),\n"
        "    'fg_pixels': int(len(fg)),\n"
        "    'bg_rgb': [round(float(x), 1) for x in bg],\n"
        "    'share_below_L14': round(s14, 5),\n"
        "    'share_below_L18': round(s18, 5),\n"
        "    'p10_L': round(float(np.percentile(L, 10)), 2),\n"
        "    'median_L': round(float(np.median(L)), 2),\n"
        "    'max_below_L14_limit': max_l14,\n"
        "}\n"
        "print(json.dumps(res))\n"
    )
    proc = subprocess.run(
        [best_python(), "-I", "-B", "-c", code, str(p), str(bg_tolerance), str(max_below_L14)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if proc.returncode != 0:
        return {"gate": "rear34_value_floor", "ok": False, "stderr": proc.stderr.strip()}
    return {"gate": "rear34_value_floor", "image": str(p), **json.loads(proc.stdout)}


def check_packed_loose_parity(
    loose_png: str | Path,
    packed_png: str | Path,
    *,
    max_diff_px: int = 0,
) -> dict[str, Any]:
    """Verify 0 differing pixels between loose-file render and packed-cache render."""
    pa, pb = Path(loose_png), Path(packed_png)
    if not pa.is_file() or not pb.is_file():
        return {"gate": "packed_loose_parity", "ok": False, "error": f"Missing render file(s): {pa}, {pb}"}
    code = (
        "import json, sys\n"
        "import numpy as np\n"
        "from PIL import Image\n"
        "a = np.asarray(Image.open(sys.argv[1]).convert('RGB'), dtype=np.int16)\n"
        "b = np.asarray(Image.open(sys.argv[2]).convert('RGB'), dtype=np.int16)\n"
        "max_px = int(sys.argv[3])\n"
        "if a.shape != b.shape:\n"
        "    print(json.dumps({'ok': False, 'same_dimensions': False, 'shape_a': list(a.shape), 'shape_b': list(b.shape), 'diff_pixels': -1}))\n"
        "    raise SystemExit(0)\n"
        "diff = np.abs(a - b)\n"
        "diff_px = int(np.any(diff > 0, axis=2).sum())\n"
        "max_delta = int(diff.max()) if diff.size else 0\n"
        "print(json.dumps({'ok': bool(diff_px <= max_px), 'same_dimensions': True, 'shape': list(a.shape), 'diff_pixels': diff_px, 'max_channel_delta': max_delta, 'max_diff_px_limit': max_px}))\n"
    )
    proc = subprocess.run(
        [best_python(), "-I", "-B", "-c", code, str(pa), str(pb), str(max_diff_px)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if proc.returncode != 0:
        return {"gate": "packed_loose_parity", "ok": False, "stderr": proc.stderr.strip()}
    return {"gate": "packed_loose_parity", "loose_png": str(pa), "packed_png": str(pb), **json.loads(proc.stdout)}


def check_weapon_body_clearance(
    body_bin: str | Path | None = None,
    armed_bin: str | Path | None = None,
    *,
    grip_radius_ratio: float = 0.08,
    unarmed: bool = False,
    json_out: str | Path | None = None,
) -> dict[str, Any]:
    """Real 3D Moller-Trumbore triangle-triangle intersection test between body and attached weapon outside right-hand grip.

    When `unarmed=True`, marks the gate `not_applicable` (`ok: True`) so unarmed creatures/bosses
    (e.g., Route A arachnids, serpents, beasts) are not falsely failed on an inapplicable weapon check.
    """
    if unarmed:
        res = {
            "gate": "bvh_weapon_clearance",
            "ok": True,
            "status": "not_applicable",
            "not_applicable": True,
            "measurement": "unarmed_creature_exempt",
            "body_bin": str(body_bin) if body_bin else None,
            "armed_bin": None,
            "clip_outside_grip_torso": 0,
            "reason": "Unarmed creature/boss has no attached handheld weapon; weapon-body clearance is not applicable.",
        }
        if json_out:
            op = Path(json_out)
            op.parent.mkdir(parents=True, exist_ok=True)
            op.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
            res["source_receipt_path"] = str(op)
        return res

    import numpy as np
    from .a22_rig_builder import measure_tri_tri_crossings
    from .osrs_codec import decode_model

    if not body_bin or not armed_bin:
        return {"gate": "bvh_weapon_clearance", "ok": False, "error": f"Missing body or armed .bin: {body_bin}, {armed_bin}"}
    bp = Path(body_bin)
    ap = Path(armed_bin)
    if not bp.is_file() or not ap.is_file():
        return {"gate": "bvh_weapon_clearance", "ok": False, "error": f"Missing body or armed .bin: {bp}, {ap}"}
    mb = decode_model(bp.read_bytes())
    ma = decode_model(ap.read_bytes())
    nb_v = len(mb["vertices"])
    nb_f = len(mb["faces"])
    Va = np.asarray(ma["vertices"], dtype=np.float64)
    Fa = np.asarray(ma["faces"], dtype=np.int32)
    if len(Va) <= nb_v or len(Fa) <= nb_f:
        return {"gate": "bvh_weapon_clearance", "ok": False, "error": "Armed model does not append weapon geometry after body."}
    Vb = Va[:nb_v]
    F_body = Fa[:nb_f]
    F_wep = Fa[nb_f:]
    H = max(float(Vb[:, 1].max() - Vb[:, 1].min()), 1.0)
    hand_grip = Vb[int(np.argmin(Vb[:, 0]))]
    grip_r = float(grip_radius_ratio * H)
    ii, jj = measure_tri_tri_crossings(Va, F_body, F_wep)
    if len(ii):
        cb = Va[F_body[ii]].mean(axis=1)
        dists = np.linalg.norm(cb - hand_grip, axis=1)
        non_grip = int((dists > grip_r).sum())
        max_dist = round(float(dists.max()), 3)
    else:
        non_grip = 0
        max_dist = 0.0
    res = {
        "gate": "bvh_weapon_clearance",
        "ok": non_grip == 0,
        "measurement": "exact_moller_trumbore_tri_tri",
        "body_bin": str(bp),
        "armed_bin": str(ap),
        "body_faces": int(len(F_body)),
        "weapon_faces": int(len(F_wep)),
        "total_crossing_tri_pairs": int(len(ii)),
        "clip_outside_grip_torso": non_grip,
        "grip_center": [round(float(x), 2) for x in hand_grip],
        "grip_radius_u": round(grip_r, 2),
        "max_crossing_dist_from_grip_u": max_dist,
    }
    if json_out:
        op = Path(json_out)
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
        res["source_receipt_path"] = str(op)
    return res


def check_ui_contrast_and_overflow(
    spec_json: str | Path,
    *,
    min_contrast: float = 4.5,
) -> dict[str, Any]:
    """Verify deterministic HUD widget WCAG contrast & overflow directly against widget-layout-spec.json + rendered PNG."""
    import numpy as np
    from PIL import Image
    from .provenance import sha256_file as _sha256_file

    sp = Path(spec_json)
    if not sp.is_file():
        return {"gate": "ui_contrast_and_overflow_check", "ok": False, "error": f"Missing HUD layout spec: {sp}"}
    spec = json.loads(sp.read_text(encoding="utf-8"))
    w1_p = Path(str(spec.get("widget_1x_png") or (sp.parent / "hud_widget_1x.png")))
    if not w1_p.is_file():
        return {"gate": "ui_contrast_and_overflow_check", "ok": False, "error": f"Missing widget_1x_png: {w1_p}"}
    with Image.open(w1_p) as im:
        im.load()
        actual_dims = [im.width, im.height]
        arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    actual_sha = _sha256_file(w1_p)
    expected_sha = str(spec.get("widget_1x_sha256") or "").strip()
    img_std = round(float(arr.std()), 2)
    expected_dims = list(spec.get("dimensions_1x") or [])
    dims_ok = bool(expected_dims and actual_dims == expected_dims)
    tchecks = list(spec.get("text_checks") or [])
    ratios = [float(c["contrast_ratio"]) for c in tchecks if "contrast_ratio" in c]
    measured_min_cr = round(min(ratios), 2) if ratios else 0.0
    all_in_bounds = bool(tchecks) and all(bool(c.get("in_bounds")) for c in tchecks)
    overflow_errs = list(spec.get("overflow_errors") or [])
    checks = {
        "dimensions_match_png": dims_ok,
        "widget_1x_sha256_present": bool(expected_sha),
        "widget_1x_sha256_matches_spec": bool(expected_sha and actual_sha == expected_sha),
        "widget_1x_non_blank": img_std > 5.0,
        "text_checks_present": len(tchecks) > 0,
        "min_contrast_ge_4_5": measured_min_cr >= min_contrast,
        "all_text_in_bounds": all_in_bounds,
        "zero_overflow_errors": len(overflow_errs) == 0,
    }
    return {
        "gate": "ui_contrast_and_overflow_check",
        "ok": all(checks.values()),
        "measurement": "widget_layout_spec_plus_png_sha256_verify",
        "source_receipt_path": str(sp),
        "source_receipt_sha256": _sha256_file(sp),
        "widget_1x_png": str(w1_p),
        "widget_1x_sha256": actual_sha,
        "expected_widget_1x_sha256": expected_sha or None,
        "widget_1x_std": img_std,
        "dimensions_1x_actual": actual_dims,
        "wcag_contrast": measured_min_cr,
        "text_items_checked": len(tchecks),
        "overflow_px": len(overflow_errs),
        "checks": checks,
    }


def check_media_decode_integrity(
    mp4_path: str | Path,
    decoded_board_png: str | Path | None = None,
    *,
    expected_width: int = 1280,
    expected_height: int = 840,
) -> dict[str, Any]:
    """Real ffprobe/ffmpeg H.264 stream decode + PIL decoded-board pixel verification (rejects dummy/corrupt files!)."""
    import numpy as np
    from PIL import Image
    from .paths import get_ffmpeg_exe

    mp = Path(mp4_path)
    if not mp.is_file():
        return {"gate": "media_decode_integrity", "ok": False, "error": f"Missing MP4: {mp}"}
    board_p = Path(decoded_board_png) if decoded_board_png else mp.with_name(f"{mp.stem}_decoded_board.png")
    ffmpeg = get_ffmpeg_exe()
    if not ffmpeg or not ffmpeg.is_file():
        return {"gate": "media_decode_integrity", "ok": False, "error": "ffmpeg executable not available for stream decode"}
    ffprobe = ffmpeg.with_name("ffprobe.exe" if ffmpeg.suffix.lower() == ".exe" else "ffprobe")

    codec_name = ""
    pix_fmt = ""
    width = 0
    height = 0
    nb_frames = 0
    probe_ok = False
    probe_err = ""
    if ffprobe.is_file():
        pr = subprocess.run(
            [str(ffprobe), "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name,pix_fmt,width,height,nb_frames", "-of", "json", str(mp)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if pr.returncode == 0 and pr.stdout.strip():
            try:
                streams = json.loads(pr.stdout).get("streams") or []
                if streams:
                    s0 = streams[0]
                    codec_name = str(s0.get("codec_name") or "")
                    pix_fmt = str(s0.get("pix_fmt") or "")
                    width = int(s0.get("width") or 0)
                    height = int(s0.get("height") or 0)
                    nf_raw = s0.get("nb_frames")
                    nb_frames = int(nf_raw) if (nf_raw is not None and str(nf_raw).isdigit()) else 0
                    probe_ok = True
            except Exception as exc:
                probe_err = str(exc)
        else:
            probe_err = (pr.stderr or pr.stdout).strip()[:300]

    # Full stream decode check with ffmpeg -v error -i <mp4> -f null -
    dec = subprocess.run(
        [str(ffmpeg), "-v", "error", "-i", str(mp), "-f", "null", "-"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    decode_ok = dec.returncode == 0 and not (dec.stderr or "").strip()
    if not probe_ok and decode_ok:
        # Fallback stream metadata + exact decoded frame count via ffmpeg when ffprobe is absent
        inf = subprocess.run([str(ffmpeg), "-i", str(mp), "-f", "null", "-"], capture_output=True, text=True, timeout=60)
        import re as _re

        err_txt = inf.stderr or ""
        m_v = _re.search(r"Video:\s*([a-z0-9_]+).*?(yuv420p).*?(\d{3,4})x(\d{3,4})", err_txt)
        m_f = _re.findall(r"frame=\s*(\d+)", err_txt)
        if m_v:
            codec_name, pix_fmt, width, height = m_v.group(1), m_v.group(2), int(m_v.group(3)), int(m_v.group(4))
            probe_ok = True
            nb_frames = int(m_f[-1]) if m_f else 0

    board_ok = False
    board_dims = [0, 0]
    board_std = 0.0
    board_err = ""
    if board_p.is_file():
        try:
            with Image.open(board_p) as bim:
                bim.load()
                arr = np.asarray(bim.convert("RGB"), dtype=np.float32)
                board_dims = [bim.width, bim.height]
                board_std = round(float(arr.std()), 2)
                board_ok = bool(bim.width >= 320 and bim.height >= 180 and board_std > 5.0)
        except Exception as exc:
            board_err = str(exc)
    else:
        board_err = f"Missing decoded board: {board_p}"

    checks = {
        "ffprobe_ok": probe_ok,
        "codec_h264": codec_name == "h264",
        "pix_fmt_yuv420p": pix_fmt == "yuv420p",
        "exact_dimensions": width == expected_width and height == expected_height,
        "frames_gt_zero": nb_frames > 0,
        "ffmpeg_full_decode_zero_errors": decode_ok,
        "decoded_board_valid_image": board_ok,
    }
    return {
        "gate": "media_decode_integrity",
        "ok": all(checks.values()),
        "measurement": "ffprobe_ffmpeg_full_decode_plus_pil",
        "mp4_path": str(mp),
        "bytes": int(mp.stat().st_size),
        "codec_name": codec_name,
        "pix_fmt": pix_fmt,
        "width": width,
        "height": height,
        "nb_frames": nb_frames,
        "decode_stderr": (dec.stderr or "").strip()[:300],
        "probe_error": probe_err,
        "decoded_board_path": str(board_p),
        "decoded_board_dims": board_dims,
        "decoded_board_std": board_std,
        "decoded_board_error": board_err,
        "checks": checks,
    }


def check_icon_36x32(icon_png: str | Path) -> dict[str, Any]:
    p = Path(icon_png)
    if not p.is_file():
        return {"gate": "icon_36x32_check", "ok": False, "error": f"Missing {p}"}
    try:
        from .image_ops import verify_icon_36x32

        return verify_icon_36x32(p)
    except Exception:
        forge_root = str(Path(__file__).resolve().parent.parent)
        code = (
            "import json, sys\n"
            f"sys.path.insert(0, {forge_root!r})\n"
            "from asset_forge.image_ops import verify_icon_36x32\n"
            "print(json.dumps(verify_icon_36x32(sys.argv[1])))\n"
        )
        proc = subprocess.run([best_python(), "-I", "-B", "-c", code, str(p)], capture_output=True, text=True, timeout=30)
        if proc.returncode != 0:
            return {"gate": "icon_36x32_check", "ok": False, "stderr": proc.stderr.strip()}
        return json.loads(proc.stdout)


def check_motiondelta(
    *,
    cache_dir: str | Path | None = None,
    npc_id: int | None = None,
    seqs: str | None = None,
    model_bin: str | Path | None = None,
    base_dat: str | Path | None = None,
    anims: list[str] | None = None,
    receipt_json: str | Path | None = None,
    json_out: str | Path | None = None,
) -> dict[str, Any]:
    if receipt_json:
        rp = Path(receipt_json)
        if not rp.is_file():
            return {"gate": "motiondelta", "ok": False, "error": f"Missing receipt {rp}"}
        data = json.loads(rp.read_text(encoding="utf-8"))
        return {"gate": "motiondelta", "ok": bool(data.get("hard_gate_pass", False)), "source": str(rp), "result": data}
    md_py = _tf_tool("tools/motiondelta.py")
    if not md_py:
        return {"gate": "motiondelta", "ok": False, "error": "motiondelta.py requires workstation harness or precomputed receipt_json."}
    out_file = Path(json_out) if json_out else Path(tempfile.mkdtemp(prefix="forge-motion-")) / "motiondelta.json"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    cmd = [best_python(), "-I", "-B", str(md_py)]
    if cache_dir and npc_id is not None and seqs:
        cmd.extend(["--cache", str(cache_dir), "--npc", str(npc_id), "--seqs", seqs])
    elif model_bin and base_dat and anims:
        cmd.extend(["--model", str(model_bin), "--base", str(base_dat), "--anims", *anims])
    else:
        return {"gate": "motiondelta", "ok": False, "error": "Provide receipt_json, (cache_dir, npc_id, seqs), or (model_bin, base_dat, anims)."}
    cmd.extend(["--json", str(out_file)])
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    data = json.loads(out_file.read_text(encoding="utf-8")) if out_file.is_file() else {}
    gate_pass = bool(data.get("hard_gate_pass", proc.returncode == 0))
    return {"gate": "motiondelta", "ok": proc.returncode == 0 and gate_pass, "exit_code": proc.returncode, "json_path": str(out_file), "result": data, "stderr": proc.stderr.strip()}


def check_stretchcheck(
    *,
    receipt_json: str | Path | dict[str, Any] | None = None,
    model_bin: str | Path | None = None,
    base_dat: str | Path | None = None,
    anims: dict[str, str | Path] | list[str | Path] | None = None,
    V_rest: Any | None = None,
    F: Any | None = None,
    posed_frames: Any | None = None,
    rigid_vert_mask: Any | None = None,
    rigid_edge_mask: Any | None = None,
    rigid_limit: float = 1.12,
    organic_limit: float = 2.00,
    label: str = "forge_a22",
) -> dict[str, Any]:
    """Dual-mode A22 stretchcheck: runs 100% portable `run_portable_stretchcheck` on standalone machines
    (or for receipts / posed frames / portable IR binaries), separating rigid plates (`<= 1.12x`) from
    organic skinned joint edges (`<= 2.00x`)."""
    from .a22_rig_builder import run_portable_stretchcheck

    if receipt_json is not None or posed_frames is not None:
        return run_portable_stretchcheck(
            model_bin=model_bin,
            V_rest=V_rest,
            F=F,
            posed_frames=posed_frames,
            rigid_vert_mask=rigid_vert_mask,
            rigid_edge_mask=rigid_edge_mask,
            receipt_json=receipt_json,
            rigid_limit=rigid_limit,
            organic_limit=organic_limit,
            label=label,
        )

    # Check if base_dat is portable IR (0xA22B) or if workstation stretchcheck.py is absent
    sc_py = _tf_tool("tools/stretchcheck.py")
    is_portable_ir = False
    if base_dat and Path(base_dat).is_file():
        try:
            hdr = Path(base_dat).read_bytes()[:2]
            is_portable_ir = hdr == b"\xa2\x2b"
        except Exception:
            is_portable_ir = False

    if (not sc_py) or is_portable_ir:
        return run_portable_stretchcheck(
            model_bin=model_bin,
            base_dat=base_dat,
            anims=anims,
            rigid_vert_mask=rigid_vert_mask,
            rigid_edge_mask=rigid_edge_mask,
            rigid_limit=rigid_limit,
            organic_limit=organic_limit,
            label=label,
        )

    if not (model_bin and base_dat and anims):
        return {"gate": "stretchcheck", "ok": False, "error": "Provide receipt_json, posed_frames, or (model_bin, base_dat, anims)."}
    anim_dict = anims if isinstance(anims, dict) else {Path(v).stem: v for v in anims}
    payload = json.dumps({"model": str(model_bin), "base": str(base_dat), "anims": {k: str(v) for k, v in anim_dict.items()}, "label": label})
    code = (
        "import json, pathlib, sys\n"
        f"sys.path.insert(0, {str(sc_py.parent)!r})\n"
        "import stretchcheck as SC\n"
        "cfg = json.loads(sys.argv[1])\n"
        "rep = SC.check_a22_files(pathlib.Path(cfg['model']), pathlib.Path(cfg['base']), {k: pathlib.Path(v) for k, v in cfg['anims'].items()}, label=cfg['label'])\n"
        "print(json.dumps(rep))\n"
    )
    proc = subprocess.run([best_python(), "-I", "-B", "-c", code, payload], capture_output=True, text=True, timeout=180)
    if proc.returncode != 0:
        return {"gate": "stretchcheck", "ok": False, "stderr": proc.stderr.strip(), "stdout": proc.stdout.strip()}
    rep = json.loads(proc.stdout)
    return {"gate": "stretchcheck", "mode": "workstation", "ok": bool(rep.get("hard_gate_pass", False)), "result": rep}


def check_anim_liveliness(
    clips_posed_verts_or_metrics: dict[str, Any],
    *,
    bone_groups: Any | None = None,
    V_rest: Any | None = None,
    y_up: bool = False,
) -> dict[str, Any]:
    """Verify per-clip boss animation articulation & liveliness across idle/walk/attack/death (v7.2-frozen)."""
    from .fable_craft.anim_kit import audit_clip_liveliness

    return audit_clip_liveliness(
        clips_posed_verts_or_metrics,
        bone_groups=bone_groups,
        V_rest=V_rest,
        y_up=y_up,
    )


def check_blind_panel_parity(
    blind_panel_receipt: dict[str, Any] | str | Path,
    *,
    round_count: int | None = None,
    workflow_path: str | Path | None = None,
    min_overall_win_rate: float = 0.50,
    min_colour_win_rate: float = 0.35,
    max_parity_loop_rounds: int = 16,
) -> dict[str, Any]:
    """Enforce the Forge v7.5 Fable Blind-Panel Parity Loop guard.

    Computes `overall_win_rate` and `colour_win_rate` (when colour votes exist) from `blind_panel_receipt.json`:
      - Flags `needs_more_refinement=True` with concrete `remediation_directive` whenever
        `overall_win_rate < 0.50` OR (`colour_votes > 0` and `colour_win_rate < 0.35`) while `round_count < 16`.
      - Only closed, rechecked ballots can satisfy this gate. At the round
        limit a weak result can be reported, while acceptance stays open.
    """
    from .workflow import FABLE_PARITY_LOOP_DIRECTIVE, _is_colour_blind_vote, load_workflow as _load_workflow

    src_path: str | None = None
    if isinstance(blind_panel_receipt, (str, Path)):
        p = Path(blind_panel_receipt)
        if not p.is_file():
            return {"gate": "blind_panel_parity", "ok": False, "error": f"Missing blind panel receipt: {p}"}
        rec = json.loads(p.read_text(encoding="utf-8"))
        src_path = str(p)
    else:
        rec = dict(blind_panel_receipt or {})
        src_path = str(rec.get("receipt_path") or rec.get("source_receipt_path") or "") or None

    vt = rec.get("vote_tally") or {}
    votes_list = list(rec.get("votes") or [])

    wins = int(vt.get("wins", 0))
    losses = int(vt.get("losses", 0))
    splits = int(vt.get("splits", 0))
    total = int(vt.get("total", max(len(votes_list), wins + losses + splits)))

    if rec.get("overall_win_rate") is not None:
        overall_win_rate = round(float(rec["overall_win_rate"]), 4)
    elif vt.get("overall_win_rate") is not None:
        overall_win_rate = round(float(vt["overall_win_rate"]), 4)
    elif vt.get("win_rate") is not None and total > 0:
        overall_win_rate = round(float(vt["win_rate"]), 4)
    else:
        overall_win_rate = round(wins / max(total, 1), 4) if total > 0 else 0.0

    # Colour-specific vote tally (if explicitly recorded or detectable from structured `votes`)
    c_votes_raw = rec.get("colour_votes", vt.get("colour_votes"))
    c_wins_raw = rec.get("colour_wins", vt.get("colour_wins"))
    c_rate_raw = rec.get("colour_win_rate", vt.get("colour_win_rate"))
    if c_votes_raw is not None:
        colour_votes = int(c_votes_raw)
        colour_wins = int(c_wins_raw or 0)
        colour_win_rate = (
            round(float(c_rate_raw), 4)
            if c_rate_raw is not None
            else (round(colour_wins / colour_votes, 4) if colour_votes > 0 else None)
        )
    else:
        colour_votes = 0
        colour_wins = 0
        for v in votes_list:
            if not isinstance(v, dict):
                continue
            if _is_colour_blind_vote(v):
                colour_votes += 1
                out_res = str(v.get("result") or v.get("outcome") or "").strip().lower()
                if out_res in ("win", "candidate", "ours", "pass"):
                    colour_wins += 1
        colour_win_rate = round(colour_wins / colour_votes, 4) if colour_votes > 0 else None

    # Resolve current round count (explicit arg > workflow_path > receipt > 0)
    if round_count is not None:
        eff_rounds = int(round_count)
    elif workflow_path is not None and Path(workflow_path).is_file():
        wf_obj = _load_workflow(workflow_path)
        eff_rounds = len((wf_obj.get("process_log") or {}).get("rounds") or [])
    elif rec.get("round_count") is not None:
        eff_rounds = int(rec["round_count"])
    else:
        eff_rounds = 0

    overall_below = bool(total > 0 and overall_win_rate < float(min_overall_win_rate))
    colour_below = bool(colour_votes > 0 and colour_win_rate is not None and colour_win_rate < float(min_colour_win_rate))
    parity_below_threshold = bool(overall_below or colour_below)
    max_rounds_reached = bool(eff_rounds >= int(max_parity_loop_rounds))
    needs_more_refinement = bool(parity_below_threshold and not max_rounds_reached)
    from .judge_ledger import verify_panel_receipt
    evidence_ok = rec.get("ok") is True and verify_panel_receipt(rec)
    handoff_allowed = evidence_ok and (not parity_below_threshold or max_rounds_reached)
    ok = bool(handoff_allowed)
    remediation = FABLE_PARITY_LOOP_DIRECTIVE if needs_more_refinement else None
    warnings: list[str] = []
    if needs_more_refinement and remediation:
        warnings.append(remediation)
    elif evidence_ok and parity_below_threshold and max_rounds_reached:
        warnings.append(
            f"Fable Parity Loop max-rounds handoff reached (round_count={eff_rounds} >= {max_parity_loop_rounds}): "
            f"overall_win_rate={overall_win_rate:.1%}"
            + (f", colour_win_rate={colour_win_rate:.1%}" if colour_win_rate is not None else "")
            + ". Honest handoff allowed — report plainly to the owner what remains weaker than real OSRS peers."
        )

    return {
        "gate": "blind_panel_parity",
        "ok": ok,
        "status": ("unverified_panel_evidence" if not evidence_ok else "advisory_threshold_met"
                   if not parity_below_threshold else "honest_handoff_max_rounds" if ok else "needs_more_refinement"),
        "receipt_path": src_path,
        "overall_win_rate": overall_win_rate,
        "wins": wins,
        "losses": losses,
        "splits": splits,
        "total_votes": total,
        "colour_votes": colour_votes,
        "colour_wins": colour_wins,
        "colour_win_rate": colour_win_rate,
        "round_count": eff_rounds,
        "max_parity_loop_rounds": int(max_parity_loop_rounds),
        "parity_below_threshold": parity_below_threshold,
        "needs_more_refinement": needs_more_refinement,
        "handoff_allowed": handoff_allowed,
        "remediation_directive": remediation,
        "thresholds": {
            "min_overall_win_rate": float(min_overall_win_rate),
            "min_colour_win_rate": float(min_colour_win_rate),
            "max_parity_loop_rounds": int(max_parity_loop_rounds),
        },
        "checks": {
            "overall_parity_or_max_rounds": ok,
        },
        "warnings": warnings,
    }


def check_minimum_rounds_by_domain(
    domain_id: str,
    process_log: dict[str, Any] | None,
    *,
    strict_strong: bool = True,
) -> dict[str, Any]:
    """Check iterative visual look-and-fix round counts against Forge v7.0 `MINIMUM_ROUNDS_BY_DOMAIN`."""
    from .workflow import MINIMUM_ROUNDS_BY_DOMAIN

    pl = process_log or {}
    rounds = list(pl.get("rounds") or [])
    early_lock = bool(pl.get("early_lock_blind_parity", False))
    strong_req = int(MINIMUM_ROUNDS_BY_DOMAIN.get(str(domain_id), 4))
    legacy_req = 4
    req = strong_req if strict_strong else legacy_req
    ok = (len(rounds) >= req) or early_lock
    return {
        "gate": "minimum_rounds_by_domain",
        "domain_id": str(domain_id),
        "ok": bool(ok),
        "strict_strong": bool(strict_strong),
        "round_count": len(rounds),
        "required_strong_rounds": strong_req,
        "required_rounds_applied": req,
        "early_lock_blind_parity": early_lock,
    }


def run_all_applicable_gates(
    *,
    domain_id: str | None = None,
    model_bins: list[str | Path] | None = None,
    named_models: dict[str, str | Path] | None = None,
    named_stocks: dict[str, str | Path] | None = None,
    candidate_names: Sequence[str] | None = None,
    peer_names: Sequence[str] | None = None,
    creativity: int = 10,
    room: bool = False,
    json_dir: str | Path | None = None,
    run_cleancheck: bool = False,
    cleancheck_name: str = "forge_asset",
    flat_face_range: tuple[float, float] | list[float] | None = None,
    unarmed: bool = False,
    rear34_png: str | Path | None = None,
    parity_pair: tuple[str | Path, str | Path] | list[str | Path] | None = None,
    icon_png: str | Path | None = None,
    motion_args: dict[str, Any] | None = None,
    stretch_args: dict[str, Any] | None = None,
    liveliness_args: dict[str, Any] | None = None,
    blind_review_receipt: dict[str, Any] | str | Path | None = None,
    tsps_live_receipt: dict[str, Any] | str | Path | None = None,
    extra_receipts: dict[str, Any] | list[str | Path] | None = None,
    workflow_path: str | Path | None = None,
    strict_domain_contract: bool = False,
    contract_deviations: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Run all applicable deterministic gates (dual-mode: works on ANY machine!) and return a structured receipt.

    When `strict_domain_contract=True` and `domain_id` is provided, every required gate declared
    in the locked `domains/<domain_id>.json` contract MUST have an explicit `ok === True` receipt
    before `all_gates_pass` is True (omitted evidence is marked `status: "missing", ok: False`).
    """
    results: list[dict[str, Any]] = []

    dom_lock = verify_domain_lock()
    results.append({"gate": "domain_lock", **dom_lock})
    results.append(check_path1_lock())

    bins = list(model_bins or [])
    if not bins and named_models:
        bins = list(named_models.values())

    if bins:
        results.append(check_osrscache_roundtrip(bins))
        results.append(check_tsps_budget(bins, room=room))
        if run_cleancheck:
            cc_out = (Path(json_dir) / "cleancheck.json") if json_dir else None
            results.append(
                check_cleancheck(
                    bins,
                    name=cleancheck_name,
                    domain_id=domain_id,
                    flat_face_range=flat_face_range,
                    json_out=cc_out,
                )
            )

    if named_models:
        div_out = (Path(json_dir) / "diversity-audit.json") if json_dir else None
        results.append(
            check_visual_diversity(
                named_models,
                named_stocks=named_stocks,
                creativity=creativity,
                domain_id=domain_id,
                candidate_names=candidate_names,
                peer_names=peer_names,
                json_out=div_out,
            )
        )

    if rear34_png:
        results.append(check_rear34_value_floor(rear34_png))

    if parity_pair and len(parity_pair) == 2:
        results.append(check_packed_loose_parity(parity_pair[0], parity_pair[1]))

    if icon_png:
        results.append(check_icon_36x32(icon_png))

    if stretch_args:
        results.append(check_stretchcheck(**stretch_args))

    if liveliness_args:
        results.append(check_anim_liveliness(**liveliness_args))

    if motion_args:
        mo_out = (Path(json_dir) / "motiondelta.json") if json_dir else None
        m_kwargs = dict(motion_args)
        if mo_out and "json_out" not in m_kwargs:
            m_kwargs["json_out"] = mo_out
        results.append(check_motiondelta(**m_kwargs))

    def _load_rec(val: dict[str, Any] | str | Path | None, gate_name: str) -> dict[str, Any] | None:
        if val is None:
            return None
        from .provenance import sha256_file as _sha256_file

        if isinstance(val, (str, Path)):
            p = Path(val)
            if not p.is_file():
                return {"gate": gate_name, "ok": False, "status": "missing", "error": f"Receipt not found: {p}"}
            data = json.loads(p.read_text(encoding="utf-8"))
            data["source_receipt_path"] = str(p)
            data["source_receipt_sha256"] = _sha256_file(p)
        else:
            data = dict(val)
            src_p = data.get("source_receipt_path")
            if src_p and Path(str(src_p)).is_file():
                data["source_receipt_sha256"] = _sha256_file(src_p)
            else:
                data["unbacked_inline_receipt"] = True
        data.setdefault("gate", gate_name)
        # Never blindly accept self-declared ok:true if an embedded `checks` dict has any non-True check!
        raw_ok = data.get("ok")
        if isinstance(data.get("checks"), dict) and data["checks"]:
            checks_all_true = all(v is True for v in data["checks"].values())
            raw_ok = bool(raw_ok is True and checks_all_true)
        if data.get("schema") == "forge_v62_blind_panel_receipt" or "vote_tally" in data:
            from .judge_ledger import verify_panel_receipt

            if not verify_panel_receipt(data):
                raw_ok = False
                data["status"] = "unverified_panel_evidence"
        data["ok"] = True if raw_ok is True else (None if raw_ok is None else False)
        return data

    br = _load_rec(blind_review_receipt, "blind_visual_review")
    if br is not None:
        results.append(br)
    tl = _load_rec(tsps_live_receipt, "tsps_live")
    if tl is not None:
        results.append(tl)
    if isinstance(extra_receipts, dict):
        ex_items = sorted(extra_receipts.items())
    elif isinstance(extra_receipts, list):
        ex_items = [(Path(str(x)).stem, x) for x in extra_receipts]
    else:
        ex_items = []
    for gname, grec in ex_items:
        rec = _load_rec(grec, gname)
        if rec is not None:
            if (
                rec.get("gate") == "bvh_weapon_clearance"
                and (rec.get("not_applicable") is True or rec.get("status") == "not_applicable")
                and rec.get("ok") is not False
            ):
                rec["ok"] = True
            results.append(rec)

    if unarmed and not any(r.get("gate") == "bvh_weapon_clearance" for r in results):
        results.append(check_weapon_body_clearance(body_bin=bins[0] if bins else None, unarmed=True))

    if workflow_path is not None:
        from .linter import lint_workflow as _lint_workflow
        from .workflow import MINIMUM_ROUNDS_BY_DOMAIN, load_workflow as _load_workflow

        wf_obj = _load_workflow(workflow_path)
        wl = _lint_workflow(wf_obj, enforce_process_gates=True)
        proc_errs = [e for e in wl.get("errors", []) if str(e.get("rule", "")).startswith("process:")]
        eff_dom = str(domain_id or wf_obj.get("domain_id") or "")
        min_rnd_check = check_minimum_rounds_by_domain(eff_dom, wf_obj.get("process_log"), strict_strong=True)
        results.append(
            {
                "gate": "process_craft_discipline",
                "ok": len(proc_errs) == 0,
                "workflow_path": str(workflow_path),
                "minimum_rounds_by_domain": MINIMUM_ROUNDS_BY_DOMAIN,
                "strong_rounds_audit": min_rnd_check,
                "errors": proc_errs,
                "warnings": [w for w in wl.get("warnings", []) if str(w.get("rule", "")).startswith("process:")],
            }
        )
        # Auto-discover recorded balanced o1/o2 blind panel receipt from workflow.json / workspace if not passed explicitly!
        has_vj = any(r.get("gate") in ("visual_judge", "visual_judge_receipt", "blind_visual_review", "blind_panel", "blind_panel_receipt") for r in results)
        if not has_vj:
            bp_meta = (wf_obj.get("process_log") or {}).get("blind_panel") or {}
            bp_rec_path = bp_meta.get("receipt_path")
            if not bp_rec_path and wf_obj.get("workspace_dir"):
                cand_bp = Path(wf_obj["workspace_dir"]) / "blind_panel_receipt.json"
                if cand_bp.is_file():
                    bp_rec_path = str(cand_bp)
            if bp_rec_path and Path(bp_rec_path).is_file():
                bp_rec = _load_rec(bp_rec_path, "visual_judge")
                if bp_rec is not None:
                    results.append(bp_rec)

    # Forge v7.5-frozen Fable Blind-Panel Parity Loop Guard: whenever a blind panel receipt with vote_tally is present,
    # Recheck the ticket evidence before evaluating the advisory threshold.
    bp_for_parity = next(
        (
            r
            for r in results
            if r.get("gate") in ("visual_judge", "visual_judge_receipt", "blind_visual_review", "blind_panel", "blind_panel_receipt")
            and isinstance(r.get("vote_tally"), dict)
            and int((r.get("vote_tally") or {}).get("total", 0)) > 0
        ),
        None,
    )
    if bp_for_parity is not None and not any(r.get("gate") == "blind_panel_parity" for r in results):
        rc_for_parity: int | None = None
        if workflow_path is not None:
            try:
                from .workflow import load_workflow as _load_wf_parity

                wf_p = _load_wf_parity(workflow_path)
                rc_for_parity = len((wf_p.get("process_log") or {}).get("rounds") or [])
            except Exception:
                rc_for_parity = None
        results.append(check_blind_panel_parity(bp_for_parity, round_count=rc_for_parity))

    missing_required: list[str] = []
    failed_required: list[str] = []
    recorded_deviations: list[dict[str, Any]] = list(contract_deviations or [])
    if strict_domain_contract and domain_id:
        from .registry import inspect_domain

        contract = inspect_domain(domain_id)
        # Enforce locked `hard_budgets.target_tris_min` when model_bins are present!
        hb = contract.get("hard_budgets") or {}
        t_min = hb.get("target_tris_min")
        if isinstance(t_min, (int, float)) and int(t_min) > 0 and bins:
            from .osrs_codec import decode_model as _decode_model

            total_tris = 0
            for bp in bins:
                p_b = Path(bp)
                if p_b.is_file():
                    total_tris += len(_decode_model(p_b.read_bytes())["faces"])
            if total_tris < int(t_min):
                dev_match = next(
                    (d for d in recorded_deviations if str(d.get("gate")) == "poly_min_contract" or str(d.get("contract_field")) == "hard_budgets.target_tris_min"),
                    None,
                )
                if dev_match is None:
                    dev_entry = {
                        "gate": "poly_min_contract",
                        "contract_field": "hard_budgets.target_tris_min",
                        "required_min_tris": int(t_min),
                        "actual_tris": total_tris,
                        "status": "breach_undocumented",
                    }
                    recorded_deviations.append(dev_entry)
                results.append(
                    {
                        "gate": "poly_min_contract",
                        "ok": False,
                        "status": "contract_deviation_documented" if dev_match is not None else "failed_below_locked_min",
                        "contract_field": "hard_budgets.target_tris_min",
                        "required_min_tris": int(t_min),
                        "actual_tris": total_tris,
                        "reason": (dev_match or {}).get("reason") or f"Total triangles ({total_tris}) below locked target_tris_min ({int(t_min)}).",
                    }
                )
            else:
                results.append(
                    {
                        "gate": "poly_min_contract",
                        "ok": True,
                        "status": "pass",
                        "contract_field": "hard_budgets.target_tris_min",
                        "required_min_tris": int(t_min),
                        "actual_tris": total_tris,
                    }
                )

        # Enforce locked `hard_budgets.require_tsps_vs_idle_screencast_proof` (e.g., boss_animation_a22)!
        if hb.get("require_tsps_vs_idle_screencast_proof") is True:
            tl_rec = next((r for r in results if r.get("gate") == "tsps_live"), None)
            screencast_ok = bool(tl_rec and tl_rec.get("ok") is True and tl_rec.get("animated_vs_idle_screencast_verified") is True)
            if not screencast_ok:
                dev_match = next(
                    (
                        d
                        for d in recorded_deviations
                        if str(d.get("gate")) in ("tsps_vs_idle_screencast_proof", "tsps_live_playback_proof")
                        or str(d.get("contract_field")) == "hard_budgets.require_tsps_vs_idle_screencast_proof"
                    ),
                    None,
                )
                if dev_match is None:
                    recorded_deviations.append(
                        {
                            "gate": "tsps_vs_idle_screencast_proof",
                            "contract_field": "hard_budgets.require_tsps_vs_idle_screencast_proof",
                            "required": True,
                            "actual": False,
                            "status": "breach_undocumented",
                        }
                    )
                results.append(
                    {
                        "gate": "tsps_vs_idle_screencast_proof",
                        "ok": False,
                        "status": "contract_deviation_documented" if dev_match is not None else "failed_missing_screencast_proof",
                        "contract_field": "hard_budgets.require_tsps_vs_idle_screencast_proof",
                        "live_mode": (tl_rec or {}).get("live_mode"),
                        "reason": (dev_match or {}).get("reason")
                        or "Locked contract requires an animated TSPS attack-vs-idle screencast proof; static client model decoding alone does not satisfy it.",
                    }
                )
            else:
                results.append(
                    {
                        "gate": "tsps_vs_idle_screencast_proof",
                        "ok": True,
                        "status": "pass",
                        "contract_field": "hard_budgets.require_tsps_vs_idle_screencast_proof",
                    }
                )

        # Enforce locked `highrev_port.json` dissolve/open/non-manifold budgets when `highrev_port_transcode` receipt is present!
        if domain_id == "highrev_port":
            hr_rec = next((r for r in results if r.get("gate") == "highrev_port_transcode"), None)
            if hr_rec is not None:
                chks = hr_rec.get("checks") or {}
                failed_chks = [k for k, v in chks.items() if v is not True]
                if failed_chks:
                    dev_gates = {str(d.get("gate")) for d in recorded_deviations}
                    dev_fields = {str(d.get("contract_field")) for d in recorded_deviations}
                    chk_to_field = {
                        "dissolve_face_coverage_ge_099": "hard_budgets.require_dissolve_face_coverage_ratio",
                        "zero_open_edges": "hard_budgets.require_zero_open_edges",
                        "zero_nonmanifold_edges": "hard_budgets.require_zero_nonmanifold",
                    }
                    all_failed_documented = (
                        bool(hr_rec.get("core_transcode_ok") is True)
                        and all(
                            ("highrev_port_transcode" in dev_gates or chk_to_field.get(fc) in dev_fields)
                            for fc in failed_chks
                        )
                    )
                    hr_rec["ok"] = False
                    hr_rec["failed_checks"] = failed_chks
                    hr_rec["status"] = "contract_deviation_documented" if all_failed_documented else "failed_highrev_contract"
                    if not all_failed_documented:
                        for fc in failed_chks:
                            cf = chk_to_field.get(fc, fc)
                            if cf not in dev_fields:
                                recorded_deviations.append({"gate": "highrev_port_transcode", "contract_field": cf, "status": "breach_undocumented"})

        req_gates = list(contract.get("required_gates") or [])
        aliases: dict[str, set[str]] = {
            "tsps_budget": {"tsps_budget", "tsps_budget_portable"},
            "tsps_budget_room": {"tsps_budget", "tsps_budget_portable", "tsps_budget_room"},
            "osrscache_roundtrip": {"osrscache_roundtrip", "osrscache_roundtrip_portable"},
            "cleancheck": {"cleancheck", "cleancheck_portable"},
            "visual_diversity_gate": {
                "visual_diversity_gate",
                "visual_diversity_portable",
                "visual_diversity_readability",
                "portable_diversity_audit",
                "diversity_audit",
                "diversity-audit",
            },
            "visual_diversity_readability": {
                "visual_diversity_readability",
                "visual_diversity_gate",
                "visual_diversity_portable",
                "portable_diversity_audit",
                "diversity_audit",
                "diversity-audit",
                "jagex_crispness",
                "jagex_crispness_caps",
            },
            "rear34_value_floor": {"rear34_value_floor"},
            "packed_loose_parity": {"packed_loose_parity"},
            "icon_36x32_check": {"icon_36x32_check"},
            "stretchcheck": {"stretchcheck"},
            "motiondelta": {"motiondelta"},
            "path1_lock": {"path1_lock"},
            "pathctl_verify_all": {"path1_lock", "pathctl_verify_all"},
            "blind_visual_review": {"blind_visual_review", "visual_judge", "visual_judge_receipt", "blind_panel", "blind_panel_receipt"},
            "visual_judge": {"visual_judge", "visual_judge_receipt", "blind_visual_review", "blind_panel", "blind_panel_receipt"},
            "jagex_crispness_caps": {"jagex_crispness_caps", "jagex_crispness"},
            "wearables_gate": {"wearables_gate"},
            "portable_topo_audit": {"portable_topo_audit", "portable_mesh_audit", "mesh_audit_portable"},
            "mf_anim_clearance": {"mf_anim_clearance", "weapon_bvh_clearance", "bvh_weapon_clearance", "bvh_clearance_mf"},
            "bvh_clearance_mf": {"bvh_clearance_mf", "bvh_weapon_clearance", "weapon_bvh_clearance", "mf_anim_clearance"},
            "roof_occlusion_zero": {"roof_occlusion_zero", "arena_layout"},
            "walkable_graph_connected": {"walkable_graph_connected", "arena_layout"},
            "boss_vs_prop_bvh_clearance": {"boss_vs_prop_bvh_clearance", "arena_layout"},
            "tsps_live_playback_proof": {"tsps_live", "tsps_live_playback_proof"},
            "tsps_graphic_store_zero_refusals": {"tsps_live", "tsps_graphic_store_zero_refusals"},
            "tsps_zero_console_errors": {"tsps_live", "tsps_zero_console_errors"},
            "playwright_tsps_webgpu_capture": {"tsps_live", "playwright_tsps_webgpu_capture"},
        }
        # Live TSPS contract gates require real 3D client decoder+WebGL for 3D domains,
        # and permit real 2D sprite/UI canvas verification ONLY for ui_interface!
        live_gates = {
            "tsps_live_playback_proof",
            "tsps_graphic_store_zero_refusals",
            "tsps_zero_console_errors",
            "playwright_tsps_webgpu_capture",
        }
        allowed_live_modes = {"playwright_tsps_webgpu", "cdp_tsps_client_decoder_viewer"}
        if domain_id == "ui_interface":
            allowed_live_modes.add("cdp_tsps_sprite_ui_viewer")
        present_ok = set()
        for r in results:
            gname = str(r.get("gate"))
            if r.get("ok") is True:
                if gname == "tsps_live":
                    if r.get("live_mode") not in allowed_live_modes:
                        continue
                    if not r.get("custom_asset_rendered"):
                        continue
                present_ok.add(gname)
        present_any = {str(r.get("gate")) for r in results}
        dev_gate_names = {str(d.get("gate")) for d in recorded_deviations if d.get("status") != "breach_undocumented"}
        present_doc_dev = {
            str(r.get("gate"))
            for r in results
            if r.get("status") == "contract_deviation_documented" and str(r.get("gate")) in dev_gate_names
        }
        for rg in req_gates:
            cand = aliases.get(rg, {rg})
            if not (cand & present_any):
                missing_required.append(rg)
                results.append({"gate": rg, "ok": False, "status": "missing", "error": f"Required contract gate '{rg}' omitted from run_gates inputs."})
            elif not (cand & present_ok):
                if cand & present_doc_dev:
                    # Explicitly documented contract deviation: forces all_gates_pass=False & contract_strict_pass=False,
                    # while keeping all_non_deviated_gates_pass=True for honest owner-grade triage.
                    continue
                failed_required.append(rg)
                if rg in live_gates:
                    results.append({"gate": rg, "ok": None, "status": "not_run_offline_pack_ingest_only"})

    all_ok = all(r.get("ok") is True for r in results) and len(missing_required) == 0 and len(failed_required) == 0
    non_dev_ok = all(
        (r.get("ok") is True or r.get("status") == "contract_deviation_documented")
        for r in results
    ) and len(missing_required) == 0 and len(failed_required) == 0
    has_documented_dev = any(r.get("status") == "contract_deviation_documented" for r in results)
    if all_ok:
        readiness = "GATES MET — AWAITING OWNER GRADE"
    elif non_dev_ok and has_documented_dev:
        readiness = "DOCUMENTED CONTRACT DEVIATION — AWAITING OWNER GRADE"
    elif missing_required:
        readiness = "GATES INCOMPLETE"
    else:
        readiness = "GATES FAILED — SEE RECEIPT"
    return {
        "all_gates_pass": all_ok,
        "contract_strict_pass": all_ok and len(recorded_deviations) == 0,
        "all_non_deviated_gates_pass": non_dev_ok,
        "contract_deviations": recorded_deviations,
        "missing_required_gates": missing_required,
        "failed_required_gates": failed_required,
        "acceptance_status": "pending_owner_verdict",
        "readiness_label": readiness,
        "note": "Passing automated gates means ready to show; owner judgment of the native render is the ONLY acceptance.",
        "gates": results,
    }
