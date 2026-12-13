"""TypeSafe AI JEV 1.14 Block-Only Visual Tripwire & Rev-242 Calibration Harness (Forge v5.0).

Uses TypeSafe AI's real multimodal `assets` schema (`POST https://api.typesafe.ai/v1/systemone`,
header `TypeSafe-Danger-Zone-Images: true`) so JEV 1.14's vision encoder inspects actual image pixels
(candidate render, approved concept, and Rev-242 Raids 4 Jagex endgame peer) rather than text strings.

Design contract (Neon x Fable converged):
  1. JEV is a NON-GENERATIVE System-1 decision model (`jev-latest` -> `jev-1.14.0`).
     It NEVER writes prose modeling instructions and NEVER certifies an asset as Strong/Accepted.
  2. Every option name is blunt and self-contained.
  3. A tripwire FAIL blocks; a tripwire PASS means ONLY "not blocked by automated tripwire"
     (owner judgment of native renders beside real Jagex peers remains the sole acceptance).
  4. Calibration Kill Criterion:
     - Negative floor: >= 20 real Owner Reject / Rework / Clearly-Below / Weak assets.
     - Positive ceiling: real Jagex Rev-242 (Raids 4 / endgame) peers.
     - MUST achieve `0` false passes on Owner Rejects (`false_pass_rate == 0.0`) or be killed/retuned!
  5. Rule 6 Privacy Guard: never hardcode API keys; read only from `OSRS_JEV_API_KEY` or `~/.forge-jev-key`.
"""
from __future__ import annotations

import base64
import io
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from PIL import Image

JEV_ENDPOINT = "https://api.typesafe.ai/v1/systemone"
JEV_DEFAULT_MODEL = "jev-latest"
# Goal v6 empirical finding (2026-12-09): JEV 1.14 scored 69% vs 86% for fresh-context agent judges
# and mostly tracked contrast. OFF by default in Forge v6.0-frozen; explicit opt-in only.
JEV_TRIPWIRE_ENABLED_BY_DEFAULT = False


def is_jev_tripwire_enabled(explicit: bool | None = None) -> bool:
    if explicit is not None:
        return bool(explicit)
    env_flag = os.environ.get("OSRS_JEV_TRIPWIRE_ENABLE", "").strip().lower()
    if env_flag in ("1", "true", "yes"):
        return True
    return JEV_TRIPWIRE_ENABLED_BY_DEFAULT


def get_jev_api_key() -> str | None:
    env_k = os.environ.get("OSRS_JEV_API_KEY", "").strip()
    if env_k:
        return env_k
    p = Path.home() / ".forge-jev-key"
    if p.is_file():
        k = p.read_text(encoding="utf-8").strip()
        if k:
            return k
    return None


def _encode_jev_asset(img_path: str | Path, *, max_side: int = 384) -> dict[str, str]:
    """Encode an image as a padded square JPEG `assets` entry (avoids JEV aspect/token errors)."""
    im = Image.open(img_path).convert("RGB")
    im.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    sq = Image.new("RGB", (max_side, max_side), (56, 62, 70))
    sq.paste(im, ((max_side - im.width) // 2, (max_side - im.height) // 2))
    buf = io.BytesIO()
    sq.save(buf, format="JPEG", quality=88)
    return {
        "type": "image",
        "format": "jpg",
        "data_base64": base64.b64encode(buf.getvalue()).decode("ascii"),
    }


def _call_jev(
    state: dict[str, Any],
    assets: dict[str, Any],
    questions: dict[str, Any],
    *,
    model: str = JEV_DEFAULT_MODEL,
    timeout: int = 35,
) -> dict[str, Any]:
    key = get_jev_api_key()
    if not key:
        return {"ok": None, "status": "needs_jev_api_key", "error": "Set OSRS_JEV_API_KEY or ~/.forge-jev-key."}
    payload = json.dumps({"model": model, "state": state, "assets": assets, "questions": questions}).encode("utf-8")
    req = urllib.request.Request(
        JEV_ENDPOINT,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "TypeSafe-Danger-Zone-Images": "true",
            "TypeSafe-Danger-Zone-Long-Context": "true",
            "User-Agent": "osrs-asset-forge/5.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return {"ok": True, "response": data}
    except urllib.error.HTTPError as e:
        return {"ok": False, "status": f"http_{e.code}", "error": e.read().decode("utf-8", errors="replace")[:400]}
    except Exception as e:
        return {"ok": False, "status": "network_error", "error": f"{type(e).__name__}: {e}"}


def evaluate_tripwire(
    render_png: str | Path,
    *,
    domain_id: str,
    concept_png: str | Path | None = None,
    jagex_peer_png: str | Path | None = None,
    strict_threshold: float = 0.50,
    min_raids4_prob: float = 0.50,
    max_defect_prob: float = 0.50,
    enabled: bool | None = None,
) -> dict[str, Any]:
    """Run the opt-in block-only JEV 1.14 vision tripwire on a single asset render.

    OFF by default in Forge v6.0-frozen (Goal v6 proved JEV scored 69% vs 86% fresh-context agent judges
    and mostly tracked contrast). Pass `enabled=True` or set `OSRS_JEV_TRIPWIRE_ENABLE=1` to run explicitly.
    Never emits owner acceptance tiers (`Great`, `Strong`, `Mid`, `Weak`, `Reject`).
    """
    if not is_jev_tripwire_enabled(enabled):
        return {
            "ok": True,
            "blocked": False,
            "enabled": False,
            "status": "disabled_by_default_goal_v6",
            "reason": (
                "JEV 1.14 tripwire is OFF by default in Forge v6.0-frozen (Goal v6 scored 69% vs 86% "
                "fresh-context agent judges and mostly tracked contrast). Use blind fresh-context "
                "pairwise advisory judging instead, or pass enabled=True to opt in."
            ),
            "acceptance_note": "Advisory only. Owner judgment of native renders is the sole acceptance (Rule 1).",
        }
    rp = Path(render_png)
    if not rp.is_file():
        return {"ok": False, "blocked": True, "status": "missing_render_png", "path": str(rp)}

    assets: dict[str, Any] = {"candidate_img": _encode_jev_asset(rp, max_side=768)}
    state: dict[str, Any] = {
        "game_style": "Old School RuneScape (stylized untextured vertex-colored low-poly Gouraud 3D game asset)",
        "domain": domain_id,
        "candidate_render": "candidate_img",
    }
    questions: dict[str, Any] = {
        "craft_class": {
            "type": "choice",
            "instructions": (
                "Inspect candidate_img (a stylized Old School RuneScape low-poly vertex-colored 3D asset). "
                "Classify its craft quality relative to authentic modern Jagex endgame OSRS art."
            ),
            "criteria": {
                "jagex_endgame_raids4_craft": "Crisp authentic Old School RuneScape silhouette, clean faceted anatomy/craft, balanced earthy/muted palette with intentional highlights, zero melting or missing parts.",
                "melted_lumpy_ai_slop": "Melted, blobby, lumpy, noisy, crumpled, or distorted 3D sculpt surface.",
                "crude_primitive_or_weak_silhouette": "Weak, thin, awkward, flat, or simplistic amateur geometry that fails to read cleanly.",
                "oversaturated_or_muddy_palette": "Garish neon/magenta saturation, crushed dark shading, or flat noisy grey surfaces.",
                "broken_missing_or_floating_parts": "Missing worn armor slots, detached floating rings, severe clipping, or unreadable layout.",
            },
        },
        "has_obvious_visual_defect": {
            "type": "noul",
            "instructions": "Does candidate_img have obvious visual defects for a stylized OSRS game asset (lumps, melting, garish magenta/neon colors, crude flat shapes, missing worn pieces, or muddy noise)?",
        },
        "matches_jagex_endgame_bar": {
            "type": "noul",
            "instructions": "Within Old School RuneScape's stylized low-poly vertex-colored art style, does candidate_img look like polished official Jagex endgame raid content?",
        },
    }

    if concept_png and Path(concept_png).is_file():
        assets["concept_img"] = _encode_jev_asset(concept_png, max_side=768)
        state["approved_concept"] = "concept_img"
        questions["concept_parts_realized"] = {
            "type": "noul",
            "instructions": "Does the 3D model in candidate_img faithfully realize the signature parts, silhouette proportions, and colors of concept_img?",
        }

    if jagex_peer_png and Path(jagex_peer_png).is_file():
        assets["raids4_peer_img"] = _encode_jev_asset(jagex_peer_png, max_side=768)
        state["real_jagex_raids4_peer"] = "raids4_peer_img"
        questions["candidate_holds_up_to_jagex_peer"] = {
            "type": "noul",
            "instructions": "Comparing candidate_img directly against real Jagex Raids 4 endgame asset raids4_peer_img, does candidate_img hold up to raids4_peer_img in crispness, silhouette clarity, and OSRS authenticity?",
        }

    res = _call_jev(state, assets, questions)
    if res.get("ok") is not True:
        return {
            "ok": res.get("ok"),
            "blocked": True if res.get("ok") is False else None,
            "status": res.get("status", "jev_error"),
            "error": res.get("error"),
        }

    ans = res["response"].get("answers") or {}
    craft_choice = str((ans.get("craft_class") or {}).get("choice") or "")
    craft_probs = (ans.get("craft_class") or {}).get("probabilities") or {}
    p_raids4_choice = float(craft_probs.get("jagex_endgame_raids4_craft", 0.0))
    p_defect = float((ans.get("has_obvious_visual_defect") or {}).get("noul", 1.0))
    p_endgame = float((ans.get("matches_jagex_endgame_bar") or {}).get("noul", 0.0))
    p_concept = float((ans.get("concept_parts_realized") or {}).get("noul", 1.0)) if "concept_parts_realized" in ans else None
    p_peer = float((ans.get("candidate_holds_up_to_jagex_peer") or {}).get("noul", 1.0)) if "candidate_holds_up_to_jagex_peer" in ans else None

    triggers: list[str] = []
    if craft_choice != "jagex_endgame_raids4_craft":
        triggers.append(f"craft_class:{craft_choice}")
    if p_raids4_choice < strict_threshold:
        triggers.append(f"p_raids4_choice={p_raids4_choice:.2f}<{strict_threshold}")
    if p_defect > max_defect_prob:
        triggers.append(f"has_obvious_visual_defect={p_defect:.2f}>{max_defect_prob}")
    if p_endgame < min_raids4_prob:
        triggers.append(f"matches_jagex_endgame_bar={p_endgame:.2f}<{min_raids4_prob}")
    if p_concept is not None and p_concept < 0.55:
        triggers.append(f"concept_parts_realized={p_concept:.2f}<0.55")
    if p_peer is not None and p_peer < 0.50:
        triggers.append(f"candidate_holds_up_to_jagex_peer={p_peer:.2f}<0.50")

    blocked = len(triggers) > 0
    return {
        "ok": not blocked,
        "blocked": blocked,
        "status": "tripwire_blocked" if blocked else "tripwire_clear_not_acceptance",
        "model": res["response"].get("model", JEV_DEFAULT_MODEL),
        "usage": res["response"].get("usage") or {},
        "craft_class": craft_choice,
        "probabilities": {
            "jagex_endgame_raids4_craft": round(p_raids4_choice, 4),
            "has_obvious_visual_defect": round(p_defect, 4),
            "matches_jagex_endgame_bar": round(p_endgame, 4),
            "concept_parts_realized": round(p_concept, 4) if p_concept is not None else None,
            "candidate_holds_up_to_jagex_peer": round(p_peer, 4) if p_peer is not None else None,
        },
        "triggers": triggers,
        "acceptance_note": "Block-only tripwire. Clearing this check is NEVER asset acceptance (Rule 1).",
    }


def calibrate_jev_tripwire(
    negative_cases: list[dict[str, Any]],
    positive_raids4_cases: list[dict[str, Any]],
    *,
    out_json: str | Path | None = None,
    strict_threshold: float = 0.50,
    min_raids4_prob: float = 0.50,
    max_defect_prob: float = 0.50,
) -> dict[str, Any]:
    """Empirically calibrate & stress-test JEV 1.14 against >=20 real Owner Rejects/Weaks vs Rev-242 Raids 4 peers."""
    neg_results: list[dict[str, Any]] = []
    pos_results: list[dict[str, Any]] = []
    total_input_tokens = 0

    for item in negative_cases:
        r = evaluate_tripwire(
            item["render_png"],
            domain_id=item.get("domain_id", "unknown"),
            concept_png=item.get("concept_png"),
            jagex_peer_png=item.get("jagex_peer_png"),
            strict_threshold=strict_threshold,
            min_raids4_prob=min_raids4_prob,
            max_defect_prob=max_defect_prob,
            enabled=True,
        )
        total_input_tokens += int((r.get("usage") or {}).get("input_tokens", 0))
        neg_results.append({"id": item["id"], "owner_grade": item.get("owner_grade", "NEG"), **r})

    for item in positive_raids4_cases:
        r = evaluate_tripwire(
            item["render_png"],
            domain_id=item.get("domain_id", "boss_hd_static"),
            jagex_peer_png=item.get("jagex_peer_png"),
            strict_threshold=strict_threshold,
            min_raids4_prob=min_raids4_prob,
            max_defect_prob=max_defect_prob,
            enabled=True,
        )
        total_input_tokens += int((r.get("usage") or {}).get("input_tokens", 0))
        pos_results.append({"id": item["id"], "source": item.get("source", "rev242_raids4"), **r})

    neg_valid = [x for x in neg_results if x.get("craft_class")]
    pos_valid = [x for x in pos_results if x.get("craft_class")]
    false_passes = [x for x in neg_valid if x["blocked"] is False]
    true_blocks = [x for x in neg_valid if x["blocked"] is True]
    pos_clears = [x for x in pos_valid if x["blocked"] is False]

    neg_n = len(neg_valid)
    pos_n = len(pos_valid)
    fp_rate = len(false_passes) / max(neg_n, 1)
    pos_clear_rate = len(pos_clears) / max(pos_n, 1)
    est_cost_usd = round((total_input_tokens / 1_000_000.0) * 0.042, 6)

    # Compute ROC AUC across positive vs negative probabilities
    roc_auc: dict[str, float] = {}
    if pos_valid and neg_valid:
        for k, invert in [
            ("jagex_endgame_raids4_craft", False),
            ("matches_jagex_endgame_bar", False),
            ("has_obvious_visual_defect", True),
        ]:
            wins = 0.0
            for p in pos_valid:
                pv = float((p.get("probabilities") or {}).get(k, 0.0))
                if invert:
                    pv = 1.0 - pv
                for n in neg_valid:
                    nv = float((n.get("probabilities") or {}).get(k, 0.0))
                    if invert:
                        nv = 1.0 - nv
                    wins += 1.0 if pv > nv else (0.5 if pv == nv else 0.0)
            roc_auc[k] = round(wins / (len(pos_valid) * len(neg_valid)), 4)

    keep = (neg_n >= 20) and (len(false_passes) == 0) and (pos_clear_rate >= 0.50)
    report = {
        "schema": "forge_v5_jev_tripwire_calibration",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "thresholds": {
            "strict_threshold": strict_threshold,
            "min_raids4_prob": min_raids4_prob,
            "max_defect_prob": max_defect_prob,
        },
        "counts": {
            "negative_cases_valid": neg_n,
            "negative_blocked_correctly": len(true_blocks),
            "negative_false_passes": len(false_passes),
            "positive_raids4_valid": pos_n,
            "positive_raids4_cleared": len(pos_clears),
        },
        "false_pass_rate_on_negatives": round(fp_rate, 4),
        "raids4_clear_rate": round(pos_clear_rate, 4),
        "roc_auc": roc_auc,
        "total_input_tokens": total_input_tokens,
        "estimated_cost_usd": est_cost_usd,
        "verdict": "KEEP_BLOCK_ONLY_TRIPWIRE" if keep else "KILL_OR_RETUNE_JEV_TRIPWIRE",
        "false_pass_ids": [x["id"] for x in false_passes],
        "negative_results": neg_results,
        "positive_results": pos_results,
    }
    if out_json:
        p = Path(out_json)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
