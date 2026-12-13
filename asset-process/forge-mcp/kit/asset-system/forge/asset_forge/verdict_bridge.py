"""Locked Predictions, Full-Evidence-Manifest Grade Keying & Owner Verdict Loop Importer (Tool #45).

Closes the owner verdict loop required by `AGENTS.md` Rule 1 and `teacher/project/PROFILE.md`:
  - `compute_evidence_manifest_hash`: hashes ALL reviewed evidence artifacts for an asset (`.bin`,
    worn M/F models, room chunks, animation clips, real benchmark ref, live TSPS capture) so changing
    ANY reviewed component automatically invalidates stale grades!
  - `lock_predictions`: writes SHA-256-locked reviewer & metric predictions (`predictions-locked.json`)
    BEFORE presenting the board to the owner.
  - `import_owner_grades`: validates exported owner JSON against full evidence-manifest keys, preserves
    exact owner wording verbatim into `docs/verdicts/sitting-forge-v3.json`, computes Prediction
    Agreement Rate and Spearman rank correlation vs `score_concept_realization` (excluding `8B`),
    and emits authorized revision entries for any `Weak`, `Reject`, or `Worse` owner verdict!
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np

from .provenance import sha256_file
from .workflow import utc_now


def compute_evidence_manifest_hash(files: list[str | Path]) -> dict[str, Any]:
    """Hash ALL reviewed evidence artifacts deterministically into a single manifest digest."""
    entries: list[dict[str, str]] = []
    for f in sorted({str(Path(p).resolve()) for p in files if p and Path(p).is_file()}):
        p = Path(f)
        entries.append({"name": p.name, "sha256": sha256_file(p)})
    canonical = json.dumps(entries, sort_keys=True, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(canonical).hexdigest()
    return {"evidence_manifest_sha256": digest, "short_key": digest[:12], "files": entries}


def make_grade_key(asset_id: str, revision: int, evidence_manifest_sha256: str) -> str:
    return f"{asset_id}::r{int(revision)}::{evidence_manifest_sha256[:12]}"


def lock_predictions(
    out_json: str | Path,
    predictions: list[dict[str, Any]],
) -> dict[str, Any]:
    """Lock pre-grading reviewer & metric predictions with a SHA-256 commitment digest."""
    canonical = json.dumps(predictions, sort_keys=True, separators=(",", ":")).encode("utf-8")
    lock_sha = hashlib.sha256(canonical).hexdigest()
    doc = {
        "schema_version": "3.0.0",
        "locked_at": utc_now(),
        "prediction_count": len(predictions),
        "predictions_sha256": lock_sha,
        "predictions": predictions,
    }
    dst = Path(out_json)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, "predictions_path": str(dst), "predictions_sha256": lock_sha, "count": len(predictions)}


def _spearman_rank_corr(x: list[float], y: list[float]) -> float | None:
    if len(x) < 3 or len(x) != len(y):
        return None
    xa = np.asarray(x, dtype=np.float64)
    ya = np.asarray(y, dtype=np.float64)

    def _ranks(a: np.ndarray) -> np.ndarray:
        order = np.argsort(a)
        ranks = np.empty_like(a)
        i = 0
        n = len(a)
        while i < n:
            j = i
            while j + 1 < n and a[order[j + 1]] == a[order[i]]:
                j += 1
            avg_r = 0.5 * (i + j) + 1.0
            for k in range(i, j + 1):
                ranks[order[k]] = avg_r
            i = j + 1
        return ranks

    rx, ry = _ranks(xa), _ranks(ya)
    rx = rx - rx.mean()
    ry = ry - ry.mean()
    denom = float(np.sqrt((rx * rx).sum() * (ry * ry).sum()))
    if denom < 1e-12:
        return None
    return round(float((rx * ry).sum() / denom), 4)


def import_owner_grades(
    owner_grades_json: str | Path,
    out_verdict_json: str | Path,
    *,
    locked_predictions_json: str | Path | None = None,
    sitting_id: str = "sitting-forge-v3",
) -> dict[str, Any]:
    """Import exported owner grading JSON verbatim into `docs/verdicts/` and compute Agreement Rate & Spearman rho."""
    src = Path(owner_grades_json)
    if not src.is_file():
        return {"ok": False, "error": f"Owner grades JSON not found: {src}"}
    raw = json.loads(src.read_text(encoding="utf-8"))
    assets_map = raw.get("assets") or raw.get("grades") or {}
    pre_mcp_cmp = raw.get("pre_mcp_comparisons") or {}
    knob_grades = raw.get("knob_boards") or {}

    preds_by_key: dict[str, dict[str, Any]] = {}
    pred_sha = None
    if locked_predictions_json is not None:
        lp = Path(locked_predictions_json)
        if not lp.is_file():
            return {
                "ok": False,
                "error": f"Locked predictions file not found: {lp}",
            }
        pd = json.loads(lp.read_text(encoding="utf-8"))
        pred_sha = pd.get("predictions_sha256")
        pred_list = pd.get("predictions") or []
        if not isinstance(pred_list, list) or len(pred_list) == 0:
            return {
                "ok": False,
                "error": f"Locked predictions file contains zero predictions: {lp}",
            }
        canonical = json.dumps(pred_list, sort_keys=True, separators=(",", ":")).encode("utf-8")
        computed_sha = hashlib.sha256(canonical).hexdigest()
        if not pred_sha or str(pred_sha) != computed_sha:
            return {
                "ok": False,
                "error": f"Locked predictions SHA-256 mismatch: expected {pred_sha}, computed {computed_sha}",
            }
        for p in pred_list:
            preds_by_key[str(p["grade_key"])] = p

    unknown_grade_keys = [k for k in sorted(assets_map.keys()) if preds_by_key and k not in preds_by_key]
    if unknown_grade_keys:
        return {
            "ok": False,
            "error": f"Unknown or stale grade_key(s) not present in locked predictions: {unknown_grade_keys}",
            "unknown_grade_keys": unknown_grade_keys,
        }

    # Validate asset/domain metadata against matched locked records BEFORE emitting any output or authorization
    for gkey, gval in sorted(assets_map.items()):
        pred = preds_by_key.get(gkey)
        if pred:
            locked_asset_id = str(pred.get("asset_id") or pred.get("build_id") or gkey.split("::")[0])
            given_asset_id = gval.get("asset_id")
            if given_asset_id is not None and str(given_asset_id) != locked_asset_id:
                return {
                    "ok": False,
                    "error": (
                        f"Conflicting asset_id '{given_asset_id}' for grade_key '{gkey}' "
                        f"(locked predictions bind this key to '{locked_asset_id}')."
                    ),
                    "grade_key": gkey,
                    "locked_asset_id": locked_asset_id,
                    "given_asset_id": str(given_asset_id),
                }
            locked_dom = pred.get("domain_id")
            given_dom = gval.get("domain_id")
            if locked_dom and given_dom is not None and str(given_dom) != str(locked_dom):
                return {
                    "ok": False,
                    "error": (
                        f"Conflicting domain_id '{given_dom}' for grade_key '{gkey}' "
                        f"(locked predictions bind this key to '{locked_dom}')."
                    ),
                    "grade_key": gkey,
                    "locked_domain_id": str(locked_dom),
                    "given_domain_id": str(given_dom),
                }

    verdict_entries: list[dict[str, Any]] = []
    authorized_revisions: list[dict[str, Any]] = []
    agreed = 0
    compared = 0
    metric_xs: list[float] = []
    owner_ys: list[float] = []

    for gkey, gval in sorted(assets_map.items()):
        pred = preds_by_key.get(gkey)
        locked_asset_id = str(pred.get("asset_id") or pred.get("build_id") or gkey.split("::")[0]) if pred else str(gval.get("asset_id") or gkey.split("::")[0])
        locked_dom = (pred.get("domain_id") if pred else None) or gval.get("domain_id")
        verdict = gval.get("verdict")
        reason = str(gval.get("owner_reason", ""))  # Preserved verbatim!
        axis1 = gval.get("concept_realization")
        blind_pick = gval.get("blind_pick")
        entry = {
            "grade_key": gkey,
            "asset_id": locked_asset_id,
            "domain_id": locked_dom,
            "verdict": verdict,
            "owner_reason_verbatim": reason,
            "blind_pick": blind_pick,
            "axes": {k: v for k, v in gval.items() if k not in ("asset_id", "domain_id", "owner_reason", "verdict", "blind_pick")},
        }
        verdict_entries.append(entry)

        # Agreement rate & Spearman correlation vs locked predictions (excluding inapplicable 8B)
        if pred:
            if verdict and pred.get("predicted_verdict"):
                compared += 1
                if str(verdict).lower() == str(pred["predicted_verdict"]).lower():
                    agreed += 1
            if (
                pred.get("realization_applicable", True)
                and pred.get("realization_score_pct") is not None
                and isinstance(axis1, (int, float))
            ):
                metric_xs.append(float(pred["realization_score_pct"]))
                owner_ys.append(float(axis1))

        # Automatic owner-verdict revision authorization for Weak / Reject
        if str(verdict) in ("Weak", "Reject"):
            authorized_revisions.append(
                {
                    "finding_id": f"owner-verdict:{sitting_id}:{entry['asset_id']}",
                    "asset_id": entry["asset_id"],
                    "grade_key": gkey,
                    "trigger_verdict": verdict,
                    "owner_reason_verbatim": reason,
                    "authorizes_concept_refeed": True,
                }
            )

    for dom_id, cmp_val in sorted(pre_mcp_cmp.items()):
        choice = cmp_val.get("choice") if isinstance(cmp_val, dict) else cmp_val
        if str(choice) == "Worse":
            authorized_revisions.append(
                {
                    "finding_id": f"owner-verdict:{sitting_id}:pre_mcp:{dom_id}",
                    "domain_id": dom_id,
                    "trigger_verdict": "Worse",
                    "owner_reason_verbatim": str(cmp_val.get("reason", "")) if isinstance(cmp_val, dict) else "",
                    "authorizes_concept_refeed": True,
                }
            )

    agreement_rate = round(100.0 * agreed / compared, 2) if compared > 0 else None
    spearman = _spearman_rank_corr(metric_xs, owner_ys)

    out_doc = {
        "schema_version": "3.0.0",
        "sitting_id": sitting_id,
        "imported_at": utc_now(),
        "source_grades_file": str(src),
        "locked_predictions_sha256": pred_sha,
        "agreement_rate_pct": agreement_rate,
        "agreement_compared": compared,
        "realization_spearman_rho": spearman,
        "realization_pairs_n": len(metric_xs),
        "entries": verdict_entries,
        "pre_mcp_comparisons": pre_mcp_cmp,
        "knob_board_grades": knob_grades,
        "authorized_revisions": authorized_revisions,
    }
    dst = Path(out_verdict_json)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(out_doc, indent=2) + "\n", encoding="utf-8")
    return {
        "ok": True,
        "verdict_json": str(dst),
        "entries_imported": len(verdict_entries),
        "agreement_rate_pct": agreement_rate,
        "realization_spearman_rho": spearman,
        "authorized_revisions_count": len(authorized_revisions),
    }
