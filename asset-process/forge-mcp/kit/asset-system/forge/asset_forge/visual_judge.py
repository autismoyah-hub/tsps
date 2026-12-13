"""Advisory Blind Fresh-Context Visual Judge, Decision Receipts & Rule 6 Privacy Guard (Forge v6.0-frozen).

Goal v6 Calibration Policy:
  - JEV 1.14 external tripwire is OFF by default (`jev_tripwire.JEV_TRIPWIRE_ENABLED_BY_DEFAULT = False`;
    Goal v6 proved JEV scored 69% vs 86% for fresh-context agent judges and mostly tracked contrast).
  - Blind fresh-context pairwise A/B judging is strictly ADVISORY ONLY — it surfaces design defects and
    helps pick blockouts, and NEVER certifies owner acceptance (`AGENTS.md` Rule 1).
  - Hard Rule 6 Third-Party Refusal Guard: ONLY the owner's named subscription providers
    (`antigravity`, `claudeAgent`) may view game-cache-derived or Jagex-peer renders. External APIs
    (`api.typesafe.ai`, OpenRouter, Hugging Face, or arbitrary URLs) are strictly refused without
    explicit owner authorization (`allow_paid_jev_api=False`, `default_max_usd_without_owner_auth=0.0`).
  - Stopping rule: logs EVERY judge call to `judge_calls.jsonl` and caps auto-reject retries at 3.
  - Hash-bound `visual_judge_receipt.json` verification for fail-closed `gallery.py` filtering.
"""
from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from . import crispness_audit, paths

AUTHORIZED_SUBSCRIPTION_PROVIDERS = frozenset({"antigravity", "claudeAgent"})
BLOCKED_EXTERNAL_SERVICES = frozenset({"api.typesafe.ai", "openrouter", "huggingface", "hf_inference"})
MAX_AUTO_REJECT_ITERATIONS = 3
MAX_PRIMARY_RUNS_PER_RENDER = 3
MAX_DIAGNOSTIC_CALLS_PER_ASSET = 3
MAX_CANCELLED_PRIMARY_TICKETS_PER_RENDER = 3
MAX_PARITY_KEYS_PER_ASSET = 2
MAX_PARITY_OPPONENTS_PER_RENDER = 1
MAX_PARITY_RUNS_PER_RENDER_TOTAL = 6
CALIBRATED_DOMAINS = frozenset({"boss_hd_static", "boss_animation_a22", "highrev_port"})
PAIRWISE_ADVISORY_DOMAINS = frozenset({"weapon_hd", "armour_tweak", "room_lair_hd"})
UNCALIBRATED_ADVISORY_DOMAINS = frozenset({"object_furniture", "vfx_spotanim", "ui_interface", "media_showcase"})
_TIER_ORDER = {"Reject": 0, "Clearly below": 1, "Usable": 2, "Close": 3, "Strong": 4, "Better": 5}


def _is_parity_purpose(purpose: Any) -> bool:
    return str(purpose or "").strip().lower().startswith("parity:")


def _is_diagnostic_purpose(purpose: Any) -> bool:
    pl = str(purpose or "").strip().lower()
    return pl == "diagnostic" or pl.startswith("diagnostic:") or pl.startswith("diagnostic_")


def _extract_entry_primary_sha(entry: Any) -> str | None:
    """Return ONLY the primary render SHA from a judge_calls.jsonl entry (never bulk-dumping extra keys)."""
    if not isinstance(entry, dict):
        return None
    ps = entry.get("primary_render_sha256")
    if isinstance(ps, str) and ps.strip():
        return ps.strip()
    rh = entry.get("native_render_sha256s")
    if isinstance(rh, dict):
        pbc = rh.get("primary_blind_card")
        if isinstance(pbc, str) and pbc.strip():
            return pbc.strip()
        if len(rh) == 1:
            only_v = next(iter(rh.values()))
            if isinstance(only_v, str) and only_v.strip():
                return only_v.strip()
    return None


def _diagnostic_run_looks_rejected(run: dict[str, Any]) -> bool:
    """Detect rubric-style failures filed under purpose='diagnostic*' (case-insensitive, recursive) so diagnostic tickets cannot shed rejects."""
    vo = run.get("verbatim_output")
    if not isinstance(vo, dict):
        return False

    def _scan(obj: Any) -> bool:
        if isinstance(obj, (list, tuple)):
            return any(_scan(item) for item in obj)
        if not isinstance(obj, dict):
            return False
        for k, v in obj.items():
            kl = str(k).strip().lower()
            if kl == "verdict" and isinstance(v, str) and v.strip().upper() in {"FAIL", "FAILED", "REJECT", "REJECTED", "NEEDS_WORK"}:
                return True
            if kl in {"tier", "option_a_tier", "option_b_tier", "candidate_tier"} and isinstance(v, str) and v.strip().lower() in {"reject", "rejected", "clearly below"}:
                return True
            if kl in {"noul", "option_a_noul", "option_b_noul", "candidate_noul"} and isinstance(v, dict) and any(bool(nv) for nv in v.values()):
                return True
            if isinstance(v, (dict, list, tuple)) and _scan(v):
                return True
        return False

    return _scan(vo)


def _parse_iso_epoch(ts: Any) -> float | None:
    if not isinstance(ts, str) or not ts.strip():
        return None
    try:
        return datetime.fromisoformat(ts.strip().replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def _raw_group_failed(runs: list[dict[str, Any]], domain_id: str) -> bool:
    """Conservatively evaluate whether a group of ticketed primary runs for one image_sha256 failed."""
    tiers: list[str] = []
    noul_any = False
    pw_runs: list[dict[str, Any]] = []
    mode = str(runs[0].get("mode") or "single_card")
    for r in runs:
        vo = r.get("verbatim_output")
        if not isinstance(vo, dict):
            return True
        if mode == "single_card":
            tier = str(vo.get("tier") or "").strip()
            noul = vo.get("noul")
        else:
            side = str(r.get("candidate_side") or "").upper()
            pfx = "option_a_" if side == "A" else "option_b_"
            tier = str(vo.get(f"{pfx}tier") or vo.get("candidate_tier") or "").strip()
            noul = vo.get(f"{pfx}noul") or vo.get("candidate_noul")
            pw_runs.append({
                "run": r.get("run"),
                "candidate_side": side,
                "winner": vo.get("winner"),
                "tier": tier,
                "candidate_noul": noul if isinstance(noul, dict) else {},
                "thread": r.get("thread_id"),
            })
        if tier not in _TIER_ORDER or not isinstance(noul, dict):
            return True
        tiers.append(tier)
        if any(bool(v) for v in noul.values()):
            noul_any = True
    if not tiers:
        return True
    tiers.sort(key=lambda t: _TIER_ORDER.get(t, 0))
    med_tier = tiers[(len(tiers) - 1) // 2]
    if noul_any:
        return True
    if domain_id in CALIBRATED_DOMAINS:
        if med_tier not in VALID_PASSING_TIERS:
            return True
    elif med_tier not in VALID_ADVISORY_PASSING_TIERS:
        return True
    if mode == "pairwise_ab":
        if len(pw_runs) < 3:
            return True
        pw_mode = str(runs[0].get("pw_mode") or "candidate")
        if evaluate_pairwise_ab(pw_runs, mode=pw_mode).get("ok") is not True:
            return True
    elif domain_id in (CALIBRATED_DOMAINS | PAIRWISE_ADVISORY_DOMAINS):
        return True
    return False


def _inspect_raw_ticketed_history(
    adir: Path,
    *,
    domain_id: str,
    sealed_render_shas_total: set[str],
    sealed_render_shas_since_reset: set[str],
    current_render_shas: set[str],
    primary_render_sha: str | None = None,
    reset_epoch: float | None = None,
) -> dict[str, Any]:
    """Inspect ticketed `raw_judge_runs/*.json`, `_tickets/*.json`, and `diagnostics/*.json` for unsealed iterations,
    extra-render whitewashing, diagnostic reject-shedding, cancelled/open tickets, and run-shedding."""
    rdir = adir / "raw_judge_runs"
    diagnostic_files: list[str] = []
    diagnostic_shas: set[str] = set()
    diagnostic_reject_calls_total = 0
    diagnostic_reject_calls_since_reset = 0
    diagnostic_reject_shas_total: set[str] = set()
    diagnostic_reject_shas_since_reset: set[str] = set()
    by_sha: dict[str, list[dict[str, Any]]] = {}
    purposes_by_sha: dict[str, set[str]] = {}
    parity_by_sha: dict[str, list[dict[str, Any]]] = {}
    parity_keys_seen: set[str] = set()
    parity_opp_shas_by_key: dict[str, set[str]] = {}
    parity_opp_shas_by_render: dict[str, set[str]] = {}
    parity_empty_sha_files: list[str] = []

    if rdir.is_dir():
        for fp in sorted(rdir.glob("*.json")):
            try:
                r = json.loads(fp.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(r, dict) or r.get("schema") != "forge_v4_raw_judge_run":
                continue
            purp = str(r.get("purpose") or "primary").strip()
            if _is_parity_purpose(purp):
                psha = str(r.get("image_sha256") or "").strip()
                opp_sha = str(r.get("opponent_image_sha256") or "").strip()
                parity_keys_seen.add(purp)
                if opp_sha:
                    parity_opp_shas_by_key.setdefault(purp, set()).add(opp_sha)
                if not psha:
                    parity_empty_sha_files.append(fp.name)
                else:
                    parity_by_sha.setdefault(psha, []).append(r)
                    if opp_sha:
                        parity_opp_shas_by_render.setdefault(psha, set()).add(opp_sha)
                continue
            if _is_diagnostic_purpose(purp):
                diagnostic_files.append(f"raw_judge_runs/{fp.name}")
                dsha = str(r.get("image_sha256") or "").strip()
                if dsha:
                    diagnostic_shas.add(dsha)
                if _diagnostic_run_looks_rejected(r):
                    diagnostic_reject_calls_total += 1
                    if dsha:
                        diagnostic_reject_shas_total.add(dsha)
                    dep = _parse_iso_epoch(r.get("judged_at_utc"))
                    if (reset_epoch is None) or (dep is None) or (dep > reset_epoch):
                        diagnostic_reject_calls_since_reset += 1
                        if dsha:
                            diagnostic_reject_shas_since_reset.add(dsha)
                continue
            sha = str(r.get("image_sha256") or "").strip()
            if not sha:
                continue
            by_sha.setdefault(sha, []).append(r)
            purposes_by_sha.setdefault(sha, set()).add(purp)
        ddir = rdir / "diagnostics"
        if ddir.is_dir():
            for fp in sorted(ddir.glob("*.json")):
                diagnostic_files.append(f"raw_judge_runs/diagnostics/{fp.name}")

    # Resolve the SINGLE primary render SHA for this receipt (never letting extra keys in native_renders whitewash priors).
    matched_in_current = sorted(s for s in by_sha if s in current_render_shas)
    eff_primary_sha = primary_render_sha.strip() if isinstance(primary_render_sha, str) and primary_render_sha.strip() else None
    if eff_primary_sha is None and len(matched_in_current) == 1:
        eff_primary_sha = matched_in_current[0]
    if eff_primary_sha is not None:
        multiple_judged_in_native = [s for s in matched_in_current if s != eff_primary_sha]
    else:
        multiple_judged_in_native = matched_in_current if len(matched_in_current) > 1 else []

    conflicting_primary_purposes = {sha: sorted(ps) for sha, ps in purposes_by_sha.items() if len(ps) > 1}
    over_cap_primary_renders = {sha: len(rlist) for sha, rlist in by_sha.items() if len(rlist) > MAX_PRIMARY_RUNS_PER_RENDER}
    diagnostic_primary_sha_overlap = sorted(s for s in diagnostic_shas if (s in by_sha or (eff_primary_sha is not None and s == eff_primary_sha)))

    # Inspect primary-type tickets for cancelled and never-closed (open) runs (and collect all primary ticket SHAs).
    primary_ticket_shas: set[str] = set()
    open_unclosed_shas_total: set[str] = set()
    open_unclosed_shas_since_reset: set[str] = set()
    cancelled_shas_total: set[str] = set()
    cancelled_shas_since_reset: set[str] = set()
    cancelled_primary_tickets_count = 0
    open_unclosed_primary_tickets_count = 0
    cancelled_on_current_sha = 0
    tdir = rdir / "_tickets"
    if tdir.is_dir():
        for fp in sorted(tdir.glob("*.json")):
            try:
                tk = json.loads(fp.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(tk, dict):
                continue
            tp = str(tk.get("purpose") or "primary").strip()
            if _is_parity_purpose(tp) or _is_diagnostic_purpose(tp):
                continue
            st = str(tk.get("state") or "").strip().lower()
            tsha = str(tk.get("image_sha256") or "").strip()
            if tsha:
                primary_ticket_shas.add(tsha)
            tep = _parse_iso_epoch(tk.get("cancelled_utc") or tk.get("judged_started_utc"))
            after_reset = (reset_epoch is None) or (tep is None) or (tep > reset_epoch)
            if st == "open":
                open_unclosed_primary_tickets_count += 1
                if tsha and tsha not in by_sha and tsha != eff_primary_sha:
                    open_unclosed_shas_total.add(tsha)
                    if after_reset:
                        open_unclosed_shas_since_reset.add(tsha)
            elif st == "cancelled":
                cancelled_primary_tickets_count += 1
                if eff_primary_sha is not None and tsha == eff_primary_sha:
                    cancelled_on_current_sha += 1
                if tsha and tsha not in by_sha and tsha != eff_primary_sha:
                    cancelled_shas_total.add(tsha)
                    if after_reset:
                        cancelled_shas_since_reset.add(tsha)

    unsealed_iters_total = 0
    unsealed_rejs_total = 0
    unsealed_iters_since_reset = 0
    unsealed_rejs_since_reset = 0
    unsealed_prior_shas: list[str] = []

    # Detect orphaned (no CLOSED primary run on that render!) or invalid (single_card / empty sha) parity:* runs,
    # plus opponent-slot reject-shedding (multiple opponents per render/key or excessive parity keys/runs).
    orphaned_or_invalid_parity_shas: list[str] = list(parity_empty_sha_files)
    for psha, plist in parity_by_sha.items():
        has_single_card = any(str(pr.get("mode") or "") != "pairwise_ab" for pr in plist)
        # ONLY a CLOSED primary run in `by_sha` or the current `eff_primary_sha` is a valid anchor (NEVER a cancelled/open ticket!).
        is_orphaned = (psha not in by_sha) and (psha != eff_primary_sha)
        if not (has_single_card or is_orphaned):
            continue
        orphaned_or_invalid_parity_shas.append(psha)
        p_failed = has_single_card or _raw_group_failed(plist, domain_id)
        if psha not in by_sha and psha not in sealed_render_shas_total and psha != eff_primary_sha:
            unsealed_iters_total += 1
            unsealed_prior_shas.append(psha)
            if p_failed:
                unsealed_rejs_total += 1
        elif p_failed:
            unsealed_rejs_total += 1
        pepochs = [ep for ep in (_parse_iso_epoch(r.get("judged_at_utc")) for r in plist) if ep is not None]
        platest = max(pepochs) if pepochs else None
        pafter = (reset_epoch is None) or (platest is None) or (platest > reset_epoch)
        if pafter:
            if psha not in by_sha and psha not in sealed_render_shas_since_reset and psha != eff_primary_sha:
                unsealed_iters_since_reset += 1
                if p_failed:
                    unsealed_rejs_since_reset += 1
            elif p_failed:
                unsealed_rejs_since_reset += 1
    if parity_empty_sha_files:
        unsealed_rejs_total += len(parity_empty_sha_files)
        unsealed_rejs_since_reset += len(parity_empty_sha_files)

    parity_opponent_mismatch_by_key = {k: sorted(v) for k, v in parity_opp_shas_by_key.items() if len(v) > 1}
    parity_multiple_opponents_by_render = {s: sorted(v) for s, v in parity_opp_shas_by_render.items() if len(v) > MAX_PARITY_OPPONENTS_PER_RENDER}
    parity_over_cap_renders = {s: len(pl) for s, pl in parity_by_sha.items() if len(pl) > MAX_PARITY_RUNS_PER_RENDER_TOTAL}
    parity_keys_exceed_cap = len(parity_keys_seen) > MAX_PARITY_KEYS_PER_ASSET

    for sha, rlist in by_sha.items():
        if eff_primary_sha is not None and sha == eff_primary_sha:
            continue
        failed = _raw_group_failed(rlist, domain_id)
        if sha not in sealed_render_shas_total:
            unsealed_iters_total += 1
            unsealed_prior_shas.append(sha)
            if failed:
                unsealed_rejs_total += 1
        epochs = [ep for ep in (_parse_iso_epoch(r.get("judged_at_utc")) for r in rlist) if ep is not None]
        latest_ep = max(epochs) if epochs else None
        after_reset = (reset_epoch is None) or (latest_ep is None) or (latest_ep > reset_epoch)
        if after_reset and sha not in sealed_render_shas_since_reset:
            unsealed_iters_since_reset += 1
            if failed:
                unsealed_rejs_since_reset += 1

    # Never-closed open primary tickets on other render SHAs count conservatively as unsealed failed iterations.
    for osha in sorted(open_unclosed_shas_total):
        if osha not in sealed_render_shas_total:
            unsealed_iters_total += 1
            unsealed_rejs_total += 1
            unsealed_prior_shas.append(osha)
    for osha in sorted(open_unclosed_shas_since_reset):
        if osha not in sealed_render_shas_since_reset:
            unsealed_iters_since_reset += 1
            unsealed_rejs_since_reset += 1

    # Diagnostic runs carrying rubric Reject/Fail verdicts also count toward unsealed rejects (cannot shed rejects).
    unsealed_rejs_total += diagnostic_reject_calls_total
    unsealed_rejs_since_reset += diagnostic_reject_calls_since_reset
    for dsha in sorted(diagnostic_reject_shas_total):
        if dsha not in by_sha and dsha not in sealed_render_shas_total and dsha != eff_primary_sha:
            unsealed_iters_total += 1
            unsealed_prior_shas.append(dsha)
    for dsha in sorted(diagnostic_reject_shas_since_reset):
        if dsha not in by_sha and dsha not in sealed_render_shas_since_reset and dsha != eff_primary_sha:
            unsealed_iters_since_reset += 1

    cur_check_shas = ({eff_primary_sha} if eff_primary_sha else set()) | set(current_render_shas)
    return {
        "unsealed_prior_iterations_total": unsealed_iters_total,
        "unsealed_prior_rejects_total": unsealed_rejs_total,
        "unsealed_prior_iterations_since_reset": unsealed_iters_since_reset,
        "unsealed_prior_rejects_since_reset": unsealed_rejs_since_reset,
        "unsealed_prior_shas": sorted(set(unsealed_prior_shas)),
        "multiple_judged_renders_in_native_renders": multiple_judged_in_native,
        "orphaned_or_invalid_parity_shas": sorted(set(orphaned_or_invalid_parity_shas)),
        "parity_opponent_mismatch_by_key": parity_opponent_mismatch_by_key,
        "parity_multiple_opponents_by_render": parity_multiple_opponents_by_render,
        "parity_over_cap_renders": parity_over_cap_renders,
        "parity_keys_count": len(parity_keys_seen),
        "parity_keys_exceed_cap": parity_keys_exceed_cap,
        "diagnostic_judge_calls": len(diagnostic_files),
        "diagnostic_files": diagnostic_files,
        "diagnostic_reject_calls_total": diagnostic_reject_calls_total,
        "diagnostic_primary_sha_overlap": diagnostic_primary_sha_overlap,
        "cancelled_primary_tickets_count": cancelled_primary_tickets_count,
        "cancelled_primary_shas_total": sorted(cancelled_shas_total),
        "cancelled_primary_shas_since_reset": sorted(cancelled_shas_since_reset),
        "cancelled_on_current_sha": cancelled_on_current_sha,
        "open_unclosed_primary_tickets_count": open_unclosed_primary_tickets_count,
        "open_unclosed_primary_shas_total": sorted(open_unclosed_shas_total),
        "open_unclosed_primary_shas_since_reset": sorted(open_unclosed_shas_since_reset),
        "conflicting_primary_purposes": conflicting_primary_purposes,
        "current_conflicting_primary_purposes": {s: v for s, v in conflicting_primary_purposes.items() if s in cur_check_shas},
        "over_cap_primary_renders": over_cap_primary_renders,
        "current_over_cap_primary_renders": {s: v for s, v in over_cap_primary_renders.items() if s in cur_check_shas},
    }


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


VALID_CALIBRATED_STATUSES = frozenset({"calibrated", "passed"})
VALID_PASSING_TIERS = frozenset({"Strong", "Close"})
VALID_ADVISORY_PASSING_TIERS = frozenset({"Strong", "Close", "Usable"})
ALL_KNOWN_DOMAINS = CALIBRATED_DOMAINS | PAIRWISE_ADVISORY_DOMAINS | UNCALIBRATED_ADVISORY_DOMAINS
VALID_NATIVE_RENDERER_MODES = frozenset({
    "native_rev239_arena_view",
    "native_rev239_w1b_lab",
    "native_rev239_research_items",
    "deterministic_osrs_widget_2d",
    "native_ffmpeg_h264_from_fortis",
    "native_ffmpeg_h264_from_w1b",
})


def check_upload_privacy_guard(
    provider: str,
    *,
    contains_cache_or_peer_renders: bool = True,
    allow_paid_jev_api: bool = False,
    owner_auth_token: str | None = None,
    max_usd_without_owner_auth: float = 0.0,
) -> dict[str, Any]:
    """Enforce AGENTS.md Rules 6 & 7 before any visual judge call."""
    prov_low = provider.strip().lower()
    if any(b in prov_low for b in BLOCKED_EXTERNAL_SERVICES) and not (allow_paid_jev_api and owner_auth_token and len(owner_auth_token.strip()) >= 16):
        return {
            "ok": False,
            "status": "blocked_rule6_external_service",
            "error": (
                f"Rule 6/7 refusal: external service '{provider}' is in BLOCKED_EXTERNAL_SERVICES and requires explicit "
                "owner_auth_token (>=16 chars) and allow_paid_jev_api=True."
            ),
        }
    if (
        provider in AUTHORIZED_SUBSCRIPTION_PROVIDERS
        or (prov_low.startswith(("antigravity/", "claudeagent/")) and ".." not in prov_low)
    ):
        return {"ok": True, "provider": provider, "cost_usd": 0.0, "privacy_class": "authorized_subscription_provider"}
    if contains_cache_or_peer_renders and not (owner_auth_token and len(owner_auth_token.strip()) >= 16):
        return {
            "ok": False,
            "status": "blocked_rule6_cache_exfiltration",
            "error": (
                f"Rule 6 refusal: cannot send game-cache-derived or Jagex-peer renders to external service '{provider}'. "
                "Only authorized subscription providers ('antigravity', 'claudeAgent') are permitted without explicit owner authorization."
            ),
        }
    if not allow_paid_jev_api or max_usd_without_owner_auth <= 0.0:
        return {
            "ok": False,
            "status": "blocked_rule7_paid_api",
            "error": f"Rule 7 refusal: paid external judge API '{provider}' requires explicit allow_paid_jev_api=True and owner cost authorization.",
        }
    return {"ok": True, "provider": provider, "privacy_class": "owner_authorized_external"}


def evaluate_pairwise_ab(
    runs: list[dict[str, Any]],
    *,
    mode: str = "candidate",
) -> dict[str, Any]:
    """Evaluate 3 swapped independent fresh-context Blind Pairwise A/B runs (Parity Mode or Candidate Mode).

    Each run dict has:
      - `candidate_side`: "A" | "B"
      - `winner`: "A_better" | "B_better" | "tie"
      - `candidate_noul`: dict[str, bool] (optional; any True disqualifies)
      - `axes_delta`: dict[str, float] (optional)
    Both Parity Mode and Candidate Mode require `0` losses in `3/3` swapped runs and zero `noul` defects
    (always-tie judges are eliminated by Phase 0 Step 0D's directional test).
    """
    if len(runs) < 3:
        return {"ok": False, "status": "insufficient_runs", "runs_count": len(runs), "mode": mode}
    sides = {r.get("candidate_side") for r in runs}
    if not ({"A", "B"} <= sides):
        return {"ok": False, "status": "missing_ab_order_swap", "sides": sorted(str(s) for s in sides), "mode": mode}

    wins = ties = losses = 0
    noul_triggered = False
    for r in runs:
        cside = r["candidate_side"]
        w = r["winner"]
        cn = r.get("candidate_noul") or {}
        if any(bool(v) for v in cn.values()):
            noul_triggered = True
        if w == "tie":
            ties += 1
        elif (w == "A_better" and cside == "A") or (w == "B_better" and cside == "B"):
            wins += 1
        else:
            losses += 1

    ok = (losses == 0) and (not noul_triggered)
    return {
        "ok": ok,
        "status": "pass" if ok else ("noul_disqualified" if noul_triggered else "pairwise_loss"),
        "mode": mode,
        "wins": wins,
        "ties": ties,
        "losses": losses,
        "noul_triggered": noul_triggered,
        "runs": runs,
    }


def write_visual_judge_receipt(
    asset_dir: str | Path,
    *,
    domain_id: str,
    model_bins: list[str | Path],
    native_renders: dict[str, str | Path],
    judge_backend: str,
    calibration_id: str,
    calibration_status: str,
    tier: str,
    scores: dict[str, float],
    noul: dict[str, bool],
    pairwise_ab: dict[str, Any] | None = None,
    crispness_result: dict[str, Any] | None = None,
    renderer_mode: str = "native_rev239_arena_view",
    iteration: int = 1,
    notes: str = "",
    owner_reset_reason: str | None = None,
    primary_render_sha256: str | None = None,
) -> dict[str, Any]:
    """Write a hash-bound `visual_judge_receipt.json` and append to `judge_calls.jsonl` (max 3 iterations).

    NEVER deletes or truncates `judge_calls.jsonl`. When `owner_reset_reason` is provided (e.g. an
    explicit owner-directed rebuild after an escalation checkpoint), appends an immutable
    `owner_authorized_reset` marker to `judge_calls.jsonl` while preserving 100% of historical reject
    entries (`total_historical_rejects` stays recorded; strict `allow_owner_direct_calibration=False`
    verification continues to enforce `total_historical_rejects < 3`).
    """
    adir = Path(asset_dir)
    adir.mkdir(parents=True, exist_ok=True)

    # Hard guard: refuse software/fallback/unknown renderer modes!
    rm_clean = str(renderer_mode or "").strip()
    if "software" in rm_clean.lower() or "portable_software" in rm_clean.lower():
        return {
            "ok": False,
            "status": "rejected_software_renderer",
            "error": "Pure-Python software renders (osrs_renderer.py) MUST NEVER feed the Visual Judge or owner hub.",
        }
    if rm_clean not in VALID_NATIVE_RENDERER_MODES:
        return {
            "ok": False,
            "status": "rejected_invalid_renderer_mode",
            "error": f"Renderer mode {rm_clean!r} is not in VALID_NATIVE_RENDERER_MODES.",
        }

    # Check privacy guard
    priv = check_upload_privacy_guard(judge_backend, contains_cache_or_peer_renders=True)
    if not priv["ok"]:
        return priv

    model_hashes: dict[str, str] = {}
    for b in model_bins:
        bp = Path(b)
        if not bp.is_file():
            return {"ok": False, "status": "missing_model_bin", "path": str(bp)}
        model_hashes[bp.name] = _sha256_file(bp)
    combined_model_sha = hashlib.sha256(json.dumps(model_hashes, sort_keys=True).encode("utf-8")).hexdigest()

    render_hashes: dict[str, str] = {}
    for k, rp in native_renders.items():
        p = Path(rp)
        if not p.is_file():
            return {"ok": False, "status": "missing_native_render", "key": k, "path": str(p)}
        render_hashes[k] = _sha256_file(p)

    # Compute crispness audit automatically on boss domains if not passed
    if crispness_result is None and domain_id in CALIBRATED_DOMAINS:
        crispness_result = crispness_audit.audit_jagex_crispness([Path(b) for b in model_bins])

    noul_any = any(bool(v) for v in (noul or {}).values())
    crisp_ok = True if crispness_result is None else bool(crispness_result.get("ok", False))
    crisp_status = "not_applicable" if crispness_result is None else str(crispness_result.get("status", "unknown"))
    pw_ok = True if pairwise_ab is None else bool(pairwise_ab.get("ok", False))

    if domain_id in CALIBRATED_DOMAINS:
        domain_cal_tag = calibration_status if calibration_status.startswith("failed_") else (
            "calibrated_boss_static" if domain_id == "boss_hd_static" else "calibrated_static_motion_advisory"
        )
    elif domain_id in PAIRWISE_ADVISORY_DOMAINS:
        domain_cal_tag = "pairwise_ab_advisory"
    else:
        domain_cal_tag = "uncalibrated_domain_advisory"

    # Determine gate verdict (strict allowlist, fail-closed!)
    reasons: list[str] = []
    cal_st_clean = str(calibration_status or "").strip()
    if cal_st_clean.startswith("failed_"):
        reasons.append(f"calibration_failed_hard_block: {cal_st_clean}")
    if noul_any:
        reasons.append(f"noul_disqualified: {[k for k, v in noul.items() if v]}")
    if domain_id in CALIBRATED_DOMAINS and not crisp_ok:
        reasons.append(f"crispness_failed: {crisp_status}")
    if pairwise_ab is not None and not pw_ok:
        reasons.append(f"pairwise_ab_failed: {pairwise_ab.get('status')}")
    tier = str(tier or "").strip()
    if domain_id in CALIBRATED_DOMAINS:
        if tier not in VALID_PASSING_TIERS:
            reasons.append(f"tier_below_bar_or_invalid: {tier!r}")
    elif tier not in VALID_ADVISORY_PASSING_TIERS:
        reasons.append(f"tier_below_bar_or_invalid: {tier!r}")

    # Track real attempt & prior-rejection count from judge_calls.jsonl to ENFORCE max 3 auto-reject stopping rule in code!
    # NEVER delete or truncate judge_calls.jsonl; an explicit owner_reset_reason appends an immutable audit marker.
    log_path = adir / "judge_calls.jsonl"
    if owner_reset_reason and str(owner_reset_reason).strip():
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(
                json.dumps(
                    {
                        "ts": round(time.time(), 2),
                        "event": "owner_authorized_reset",
                        "reason": str(owner_reset_reason).strip(),
                        "domain_id": domain_id,
                    }
                )
                + "\n"
            )

    prior_logged = 0
    prior_logged_since_reset = 0
    # An ITERATION is a distinct judged (model, render) pair. Re-sealing the SAME model + render (e.g. after a
    # notes-only change) appends an audit line but must not burn one of the 3 iterations: entries whose
    # (model_sha256, native_render_sha256s) were already logged are counted once. Rejects are still counted per line.
    seen_iter_keys: set[str] = set()
    seen_iter_keys_since_reset: set[str] = set()
    sealed_render_shas_total: set[str] = set()
    sealed_render_shas_since_reset: set[str] = set()
    total_historical_rejects = 0
    prior_rejects_since_reset = 0
    owner_reset_seen: dict[str, Any] | None = None
    if log_path.is_file():
        for ln in log_path.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            try:
                entry = json.loads(ln)
            except Exception:
                prior_logged += 1
                prior_logged_since_reset += 1
                total_historical_rejects += 1
                prior_rejects_since_reset += 1
                continue
            if isinstance(entry, dict) and entry.get("event") == "owner_authorized_reset":
                owner_reset_seen = {"ts": entry.get("ts"), "reason": entry.get("reason")}
                prior_logged_since_reset = 0
                prior_rejects_since_reset = 0
                seen_iter_keys_since_reset = set()
                sealed_render_shas_since_reset = set()
                continue
            ik = json.dumps([entry.get("model_sha256"), entry.get("native_render_sha256s")], sort_keys=True) if isinstance(entry, dict) else None
            if ik is None or entry.get("model_sha256") is None or ik not in seen_iter_keys:
                prior_logged += 1
            if ik is None or entry.get("model_sha256") is None or ik not in seen_iter_keys_since_reset:
                prior_logged_since_reset += 1
            if ik is not None and entry.get("model_sha256") is not None:
                seen_iter_keys.add(ik)
                seen_iter_keys_since_reset.add(ik)
            psha = _extract_entry_primary_sha(entry)
            if psha:
                sealed_render_shas_total.add(psha)
                sealed_render_shas_since_reset.add(psha)
            if not isinstance(entry, dict) or entry.get("ok") is not True:
                total_historical_rejects += 1
                prior_rejects_since_reset += 1

    eff_primary_sha = (
        primary_render_sha256.strip()
        if isinstance(primary_render_sha256, str) and primary_render_sha256.strip()
        else (render_hashes.get("primary_blind_card") or (next(iter(render_hashes.values())) if len(render_hashes) == 1 else None))
    )
    reset_epoch = float(owner_reset_seen["ts"]) if (owner_reset_seen and isinstance(owner_reset_seen.get("ts"), (int, float))) else None
    raw_hist = _inspect_raw_ticketed_history(
        adir,
        domain_id=domain_id,
        sealed_render_shas_total=sealed_render_shas_total,
        sealed_render_shas_since_reset=sealed_render_shas_since_reset,
        current_render_shas=set(render_hashes.values()),
        primary_render_sha=eff_primary_sha,
        reset_epoch=reset_epoch,
    )
    if raw_hist["multiple_judged_renders_in_native_renders"]:
        reasons.append(f"multiple_judged_renders_in_native_renders: {raw_hist['multiple_judged_renders_in_native_renders']}")
    if raw_hist["orphaned_or_invalid_parity_shas"]:
        reasons.append(f"orphaned_or_invalid_parity_runs: {raw_hist['orphaned_or_invalid_parity_shas']}")
    if raw_hist["parity_opponent_mismatch_by_key"]:
        reasons.append(f"parity_opponent_hash_mismatch: {raw_hist['parity_opponent_mismatch_by_key']}")
    if raw_hist["parity_multiple_opponents_by_render"]:
        reasons.append(f"parity_multiple_opponents_on_render: {raw_hist['parity_multiple_opponents_by_render']}")
    if raw_hist["parity_over_cap_renders"]:
        reasons.append(f"parity_runs_exceed_cap: {raw_hist['parity_over_cap_renders']}")
    if raw_hist["parity_keys_exceed_cap"]:
        reasons.append(f"parity_keys_exceed_cap: {raw_hist['parity_keys_count']}>{MAX_PARITY_KEYS_PER_ASSET}")
    if raw_hist["current_conflicting_primary_purposes"]:
        reasons.append(f"conflicting_primary_purposes_on_same_render: {raw_hist['current_conflicting_primary_purposes']}")
    if raw_hist["current_over_cap_primary_renders"]:
        reasons.append(f"primary_run_count_exceeds_cap: {raw_hist['current_over_cap_primary_renders']}")
    if raw_hist["diagnostic_judge_calls"] > MAX_DIAGNOSTIC_CALLS_PER_ASSET:
        reasons.append(f"diagnostic_calls_exceed_cap: {raw_hist['diagnostic_judge_calls']}>{MAX_DIAGNOSTIC_CALLS_PER_ASSET}")
    if raw_hist["diagnostic_primary_sha_overlap"]:
        reasons.append(f"diagnostic_and_primary_on_same_render: {raw_hist['diagnostic_primary_sha_overlap']}")
    if raw_hist["cancelled_on_current_sha"] >= MAX_CANCELLED_PRIMARY_TICKETS_PER_RENDER:
        reasons.append(f"too_many_cancelled_tickets_on_render: {raw_hist['cancelled_on_current_sha']}")
    eff_cancelled_shas = raw_hist["cancelled_primary_shas_since_reset"] if owner_reset_seen else raw_hist["cancelled_primary_shas_total"]
    eff_open_shas = raw_hist["open_unclosed_primary_shas_since_reset"] if owner_reset_seen else raw_hist["open_unclosed_primary_shas_total"]
    if (len(eff_cancelled_shas) + len(eff_open_shas)) >= MAX_AUTO_REJECT_ITERATIONS:
        reasons.append(
            f"excessive_unclosed_or_cancelled_primary_tickets: cancelled_shas={len(eff_cancelled_shas)}, open_shas={len(eff_open_shas)}"
        )

    unsealed_iters = raw_hist["unsealed_prior_iterations_since_reset"] if owner_reset_seen else raw_hist["unsealed_prior_iterations_total"]
    unsealed_rejs = raw_hist["unsealed_prior_rejects_since_reset"] if owner_reset_seen else raw_hist["unsealed_prior_rejects_total"]
    total_historical_rejects_all = total_historical_rejects + raw_hist["unsealed_prior_rejects_total"]
    prior_rejects = (prior_rejects_since_reset + unsealed_rejs) if owner_reset_seen else total_historical_rejects_all
    cur_iter_key = json.dumps([combined_model_sha, render_hashes], sort_keys=True)
    is_reseal = cur_iter_key in (seen_iter_keys_since_reset if owner_reset_seen else seen_iter_keys)
    base_iters = (prior_logged_since_reset if owner_reset_seen else prior_logged) + unsealed_iters
    effective_iteration = max(int(iteration), base_iters + (0 if is_reseal else 1))
    if prior_rejects >= MAX_AUTO_REJECT_ITERATIONS:
        reasons.append(f"stopping_rule_max_{MAX_AUTO_REJECT_ITERATIONS}_auto_rejects_exceeded: prior_rejects={prior_rejects}")
    if effective_iteration > MAX_AUTO_REJECT_ITERATIONS:
        reasons.append(f"stopping_rule_max_{MAX_AUTO_REJECT_ITERATIONS}_iterations_exceeded: iteration={effective_iteration}")

    ok = len(reasons) == 0
    stopping_reached = (
        (prior_rejects >= MAX_AUTO_REJECT_ITERATIONS)
        or (effective_iteration > MAX_AUTO_REJECT_ITERATIONS)
        or (not ok and (prior_rejects + 1) >= MAX_AUTO_REJECT_ITERATIONS)
        or (not ok and effective_iteration >= MAX_AUTO_REJECT_ITERATIONS)
    )
    receipt = {
        "schema": "forge_v4_visual_judge_receipt",
        "ok": ok,
        "status": "ready_to_show" if ok else "rejected",
        "reasons": reasons,
        "domain_id": domain_id,
        "judge_backend": judge_backend,
        "calibration_id": calibration_id,
        "calibration_status": calibration_status,
        "visual_judge_calibration": domain_cal_tag,
        "renderer_mode": renderer_mode,
        "diagnostic_only": False,
        "model_sha256": combined_model_sha,
        "model_file_sha256s": model_hashes,
        "primary_render_sha256": eff_primary_sha,
        "native_render_sha256s": render_hashes,
        "native_render_paths": {k: str(Path(v)) for k, v in native_renders.items()},
        "tier": tier,
        "scores": scores,
        "noul": noul,
        "pairwise_ab": pairwise_ab,
        "crispness_audit": crispness_result,
        "iteration": effective_iteration,
        "prior_rejects": prior_rejects,
        "total_historical_rejects": total_historical_rejects_all,
        "unsealed_prior_iterations": unsealed_iters,
        "unsealed_prior_rejects": unsealed_rejs,
        "diagnostic_judge_calls": raw_hist["diagnostic_judge_calls"],
        "diagnostic_files": raw_hist["diagnostic_files"],
        "cancelled_primary_tickets_count": raw_hist["cancelled_primary_tickets_count"],
        "cancelled_primary_shas": eff_cancelled_shas,
        "open_unclosed_primary_tickets_count": raw_hist["open_unclosed_primary_tickets_count"],
        "owner_reset_authorization": owner_reset_seen,
        "max_iterations": MAX_AUTO_REJECT_ITERATIONS,
        "stopping_rule_reached": stopping_reached,
        "escalate_to_owner": stopping_reached,
        "notes": notes,
        "written_at_epoch": round(time.time(), 2),
    }
    rec_path = adir / "visual_judge_receipt.json"
    rec_path.write_text(json.dumps(receipt, indent=2), encoding="utf-8")

    # Append immutable audit log to judge_calls.jsonl (anti-judge-hacking trace, bound to BOTH models AND judged renders!)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(
            json.dumps(
                {
                    "ts": receipt["written_at_epoch"],
                    "iteration": effective_iteration,
                    "domain_id": domain_id,
                    "judge_backend": judge_backend,
                    "model_sha256": combined_model_sha,
                    "primary_render_sha256": eff_primary_sha,
                    "native_render_sha256s": render_hashes,
                    "tier": tier,
                    "ok": ok,
                    "reasons": reasons,
                    "unsealed_prior_iterations": unsealed_iters,
                    "unsealed_prior_rejects": unsealed_rejs,
                    "diagnostic_judge_calls": raw_hist["diagnostic_judge_calls"],
                    "cancelled_primary_tickets_count": raw_hist["cancelled_primary_tickets_count"],
                    "open_unclosed_primary_tickets_count": raw_hist["open_unclosed_primary_tickets_count"],
                }
            )
            + "\n"
        )
    return receipt


def verify_visual_judge_receipt(
    asset_dir: str | Path,
    *,
    domain_id: str,
    model_bins: list[str | Path],
    allow_owner_direct_calibration: bool = False,
) -> dict[str, Any]:
    """Fail-closed verifier called by `gallery.py:render_gallery_index()` before showing ANY asset on the owner hub.

    Never raises on malformed/corrupt receipts or logs; always fails closed with `{"ok": False, "blocked": True, "reason": ...}`.
    """
    try:
        return _verify_visual_judge_receipt_impl(
            asset_dir,
            domain_id=domain_id,
            model_bins=model_bins,
            allow_owner_direct_calibration=allow_owner_direct_calibration,
        )
    except Exception as exc:
        return {"ok": False, "blocked": True, "reason": f"malformed_receipt_exception:{type(exc).__name__}:{exc}"}


def _verify_visual_judge_receipt_impl(
    asset_dir: str | Path,
    *,
    domain_id: str,
    model_bins: list[str | Path],
    allow_owner_direct_calibration: bool = False,
) -> dict[str, Any]:
    adir = Path(asset_dir)
    rec_path = adir / "visual_judge_receipt.json"
    if not rec_path.is_file():
        return {"ok": False, "blocked": True, "reason": "missing_visual_judge_receipt"}
    try:
        rec = json.loads(rec_path.read_text(encoding="utf-8"))
    except Exception as e:
        return {"ok": False, "blocked": True, "reason": f"corrupt_receipt: {e}"}
    if not isinstance(rec, dict):
        return {"ok": False, "blocked": True, "reason": "malformed_receipt_not_object"}

    # Strict boolean & status checks (reject missing diagnostic_only, string "false", int 1, mismatched status, etc.)
    if not isinstance(rec.get("ok"), bool) or rec.get("ok") is not True:
        return {"ok": False, "blocked": True, "reason": f"receipt_rejected:{rec.get('reasons')}"}
    if rec.get("status") != "ready_to_show":
        return {"ok": False, "blocked": True, "reason": f"invalid_receipt_status:{rec.get('status')}"}
    if "diagnostic_only" not in rec:
        return {"ok": False, "blocked": True, "reason": "missing_diagnostic_only"}
    diag_val = rec["diagnostic_only"]
    if not isinstance(diag_val, bool) or diag_val is not False:
        return {"ok": False, "blocked": True, "reason": "software_or_diagnostic_render_forbidden"}

    # Strict renderer_mode ALLOWLIST check (blocks None, "", "unavailable", "fallback", "pure_python", "software", "diagnostic")
    rmode = rec.get("renderer_mode")
    if not isinstance(rmode, str) or not rmode.strip():
        return {"ok": False, "blocked": True, "reason": "invalid_renderer_mode:empty"}
    rmode_clean = rmode.strip()
    if rmode_clean not in VALID_NATIVE_RENDERER_MODES:
        return {"ok": False, "blocked": True, "reason": f"invalid_renderer_mode:{rmode_clean}"}

    # Re-verify known domain + exact domain match & Rule 6 judge backend privacy guard
    dom_clean = str(domain_id).strip()
    if dom_clean not in ALL_KNOWN_DOMAINS:
        return {"ok": False, "blocked": True, "reason": f"unknown_domain_id:{dom_clean}"}
    rec_dom = rec.get("domain_id")
    if not isinstance(rec_dom, str) or rec_dom.strip() != dom_clean:
        return {"ok": False, "blocked": True, "reason": f"domain_id_mismatch:{rec_dom}!={dom_clean}"}
    j_backend = rec.get("judge_backend")
    if not isinstance(j_backend, str) or not j_backend.strip():
        return {"ok": False, "blocked": True, "reason": "unauthorized_judge_backend:missing"}
    priv_chk = check_upload_privacy_guard(j_backend, contains_cache_or_peer_renders=True)
    if not priv_chk.get("ok"):
        return {"ok": False, "blocked": True, "reason": f"unauthorized_judge_backend:{priv_chk.get('status')}"}

    # Require non-empty model_bins on 3D domains
    if dom_clean not in ("ui_interface", "media_showcase") and not model_bins:
        return {"ok": False, "blocked": True, "reason": "missing_model_bins_for_3d_domain"}

    # Recompute model hashes
    cur_models: dict[str, str] = {}
    for b in model_bins:
        bp = Path(b)
        if not bp.is_file():
            return {"ok": False, "blocked": True, "reason": f"missing_model_bin:{bp.name}"}
        cur_models[bp.name] = _sha256_file(bp)
    cur_sha = hashlib.sha256(json.dumps(cur_models, sort_keys=True).encode("utf-8")).hexdigest()
    if cur_sha != rec.get("model_sha256"):
        return {"ok": False, "blocked": True, "reason": "stale_model_sha256"}

    # Recompute native render hashes (strict non-empty dict + 1:1 key equality across ALL domains!)
    rpaths = rec.get("native_render_paths")
    rhashes = rec.get("native_render_sha256s")
    if not isinstance(rpaths, dict) or not isinstance(rhashes, dict):
        return {"ok": False, "blocked": True, "reason": "malformed_native_render_maps"}
    if not rhashes:
        return {"ok": False, "blocked": True, "reason": "missing_native_render_hashes"}
    if set(rpaths.keys()) != set(rhashes.keys()):
        return {"ok": False, "blocked": True, "reason": "render_paths_hashes_key_mismatch"}
    for k, exp_h in rhashes.items():
        rp_raw = rpaths.get(k)
        if not isinstance(rp_raw, str) or not rp_raw.strip() or not isinstance(exp_h, str) or not exp_h.strip():
            return {"ok": False, "blocked": True, "reason": f"malformed_render_path_or_hash:{k}"}
        rp = Path(rp_raw)
        if not rp.is_file() or _sha256_file(rp) != exp_h:
            return {"ok": False, "blocked": True, "reason": f"stale_or_missing_render_hash:{k}"}

    # Block any unverified_* status in calibrated & 3D domains
    ca_raw = rec.get("crispness_audit")
    ca_status = ca_raw.get("status", "") if isinstance(ca_raw, dict) else ""
    for field_val in (rec.get("status", ""), ca_status):
        if str(field_val).startswith("unverified_"):
            return {"ok": False, "blocked": True, "reason": f"unverified_status:{field_val}"}

    # Strict allowlist calibration check: failed_* calibration ALWAYS hard-blocks ALL domains!
    cal_st = str(rec.get("calibration_status", "") or "").strip()
    if cal_st.startswith("failed_") and not allow_owner_direct_calibration:
        return {"ok": False, "blocked": True, "reason": f"uncalibrated_judge_backend:calibration_failed:{cal_st}"}
    if dom_clean in CALIBRATED_DOMAINS and cal_st not in VALID_CALIBRATED_STATUSES and not allow_owner_direct_calibration:
        return {"ok": False, "blocked": True, "reason": f"uncalibrated_judge_backend:{cal_st or 'empty'}"}

    # Strict tier allowlist + independent crispness check on calibrated domains (and strict advisory allowlist elsewhere)
    tier_raw = rec.get("tier")
    tier_val = tier_raw.strip() if isinstance(tier_raw, str) else ""
    if dom_clean in CALIBRATED_DOMAINS:
        if tier_val not in VALID_PASSING_TIERS:
            return {"ok": False, "blocked": True, "reason": f"tier_below_bar_or_invalid:{tier_val or 'empty'}"}
        if not isinstance(ca_raw, dict) or ca_raw.get("ok") is not True:
            return {"ok": False, "blocked": True, "reason": "crispness_audit_missing_or_failed"}
    elif tier_val not in VALID_ADVISORY_PASSING_TIERS:
        return {"ok": False, "blocked": True, "reason": f"tier_below_bar_or_invalid:{tier_val or 'empty'}"}

    # Strict mandatory stopping-rule field validation (reject missing, non-bool stopping_rule_reached, null/non-int prior_rejects or iteration!)
    if "stopping_rule_reached" not in rec:
        return {"ok": False, "blocked": True, "reason": "missing_stopping_rule_reached"}
    sr_val = rec["stopping_rule_reached"]
    if not isinstance(sr_val, bool):
        return {"ok": False, "blocked": True, "reason": "malformed_stopping_rule_reached"}
    if sr_val is True:
        return {"ok": False, "blocked": True, "reason": f"stopping_rule_max_{MAX_AUTO_REJECT_ITERATIONS}_auto_rejects_exceeded"}
    if "prior_rejects" not in rec:
        return {"ok": False, "blocked": True, "reason": "missing_prior_rejects"}
    pr_val = rec["prior_rejects"]
    if isinstance(pr_val, bool) or not isinstance(pr_val, int) or pr_val < 0:
        return {"ok": False, "blocked": True, "reason": "malformed_prior_rejects"}
    if pr_val >= MAX_AUTO_REJECT_ITERATIONS:
        return {"ok": False, "blocked": True, "reason": f"stopping_rule_max_{MAX_AUTO_REJECT_ITERATIONS}_auto_rejects_exceeded"}
    if "iteration" not in rec:
        return {"ok": False, "blocked": True, "reason": "missing_iteration"}
    it_val = rec["iteration"]
    if isinstance(it_val, bool) or not isinstance(it_val, int) or it_val < 1:
        return {"ok": False, "blocked": True, "reason": "malformed_iteration"}
    if it_val > MAX_AUTO_REJECT_ITERATIONS:
        return {"ok": False, "blocked": True, "reason": f"stopping_rule_max_{MAX_AUTO_REJECT_ITERATIONS}_auto_rejects_exceeded"}

    # Independently enforce mandatory, non-empty, receipt-bound judge_calls.jsonl!
    log_path = adir / "judge_calls.jsonl"
    if not log_path.is_file():
        return {"ok": False, "blocked": True, "reason": "missing_judge_calls_log"}
    raw_lines = [ln for ln in log_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not raw_lines:
        return {"ok": False, "blocked": True, "reason": "empty_judge_calls_log"}
    logged_rejects_total = 0
    logged_rejects_since_reset = 0
    saw_owner_reset = False
    reset_epoch: float | None = None
    seen_iter_keys_total: set[str] = set()
    seen_iter_keys_since_reset: set[str] = set()
    sealed_render_shas_total: set[str] = set()
    sealed_render_shas_since_reset: set[str] = set()
    last_entry: dict[str, Any] | None = None
    for ln in raw_lines:
        try:
            entry = json.loads(ln)
        except Exception:
            logged_rejects_total += 1
            logged_rejects_since_reset += 1
            last_entry = None
            continue
        if isinstance(entry, dict) and entry.get("event") == "owner_authorized_reset":
            saw_owner_reset = True
            logged_rejects_since_reset = 0
            seen_iter_keys_since_reset = set()
            sealed_render_shas_since_reset = set()
            reset_epoch = float(entry["ts"]) if isinstance(entry.get("ts"), (int, float)) else None
            continue
        if isinstance(entry, dict):
            ik = json.dumps([entry.get("model_sha256"), entry.get("native_render_sha256s")], sort_keys=True) if entry.get("model_sha256") is not None else None
            if ik is not None:
                seen_iter_keys_total.add(ik)
                seen_iter_keys_since_reset.add(ik)
            psha = _extract_entry_primary_sha(entry)
            if psha:
                sealed_render_shas_total.add(psha)
                sealed_render_shas_since_reset.add(psha)
        if not isinstance(entry, dict) or entry.get("ok") is not True:
            logged_rejects_total += 1
            logged_rejects_since_reset += 1
            last_entry = entry if isinstance(entry, dict) else None
        else:
            last_entry = entry

    rec_primary_sha = _extract_entry_primary_sha(rec)
    raw_hist = _inspect_raw_ticketed_history(
        adir,
        domain_id=dom_clean,
        sealed_render_shas_total=sealed_render_shas_total,
        sealed_render_shas_since_reset=sealed_render_shas_since_reset,
        current_render_shas=set(rhashes.values()),
        primary_render_sha=rec_primary_sha,
        reset_epoch=reset_epoch,
    )
    if raw_hist["multiple_judged_renders_in_native_renders"]:
        return {"ok": False, "blocked": True, "reason": f"multiple_judged_renders_in_native_renders:{raw_hist['multiple_judged_renders_in_native_renders']}"}
    if raw_hist["orphaned_or_invalid_parity_shas"]:
        return {"ok": False, "blocked": True, "reason": f"orphaned_or_invalid_parity_runs:{raw_hist['orphaned_or_invalid_parity_shas']}"}
    if raw_hist["parity_opponent_mismatch_by_key"]:
        return {"ok": False, "blocked": True, "reason": f"parity_opponent_hash_mismatch:{raw_hist['parity_opponent_mismatch_by_key']}"}
    if raw_hist["parity_multiple_opponents_by_render"]:
        return {"ok": False, "blocked": True, "reason": f"parity_multiple_opponents_on_render:{raw_hist['parity_multiple_opponents_by_render']}"}
    if raw_hist["parity_over_cap_renders"]:
        return {"ok": False, "blocked": True, "reason": f"parity_runs_exceed_cap:{raw_hist['parity_over_cap_renders']}"}
    if raw_hist["parity_keys_exceed_cap"]:
        return {"ok": False, "blocked": True, "reason": f"parity_keys_exceed_cap:{raw_hist['parity_keys_count']}>{MAX_PARITY_KEYS_PER_ASSET}"}
    if raw_hist["current_conflicting_primary_purposes"]:
        return {"ok": False, "blocked": True, "reason": f"conflicting_primary_purposes_on_same_render:{raw_hist['current_conflicting_primary_purposes']}"}
    if raw_hist["current_over_cap_primary_renders"]:
        return {"ok": False, "blocked": True, "reason": f"primary_run_count_exceeds_cap:{raw_hist['current_over_cap_primary_renders']}"}
    if raw_hist["diagnostic_judge_calls"] > MAX_DIAGNOSTIC_CALLS_PER_ASSET:
        return {"ok": False, "blocked": True, "reason": f"diagnostic_calls_exceed_cap:{raw_hist['diagnostic_judge_calls']}>{MAX_DIAGNOSTIC_CALLS_PER_ASSET}"}
    if raw_hist["diagnostic_primary_sha_overlap"]:
        return {"ok": False, "blocked": True, "reason": f"diagnostic_and_primary_on_same_render:{raw_hist['diagnostic_primary_sha_overlap']}"}
    if raw_hist["cancelled_on_current_sha"] >= MAX_CANCELLED_PRIMARY_TICKETS_PER_RENDER:
        return {"ok": False, "blocked": True, "reason": f"too_many_cancelled_tickets_on_render:{raw_hist['cancelled_on_current_sha']}"}

    use_reset = bool(allow_owner_direct_calibration and saw_owner_reset)
    eff_cancelled_shas = raw_hist["cancelled_primary_shas_since_reset"] if use_reset else raw_hist["cancelled_primary_shas_total"]
    eff_open_shas = raw_hist["open_unclosed_primary_shas_since_reset"] if use_reset else raw_hist["open_unclosed_primary_shas_total"]
    if (len(eff_cancelled_shas) + len(eff_open_shas)) >= MAX_AUTO_REJECT_ITERATIONS:
        return {"ok": False, "blocked": True, "reason": f"excessive_unclosed_or_cancelled_primary_tickets:cancelled={len(eff_cancelled_shas)},open={len(eff_open_shas)}"}

    effective_logged_rejects = logged_rejects_since_reset if use_reset else logged_rejects_total
    eff_unsealed_rejs = raw_hist["unsealed_prior_rejects_since_reset"] if use_reset else raw_hist["unsealed_prior_rejects_total"]
    eff_unsealed_iters = raw_hist["unsealed_prior_iterations_since_reset"] if use_reset else raw_hist["unsealed_prior_iterations_total"]
    eff_logged_iters = len(seen_iter_keys_since_reset) if use_reset else len(seen_iter_keys_total)

    if (effective_logged_rejects + eff_unsealed_rejs) >= MAX_AUTO_REJECT_ITERATIONS:
        return {"ok": False, "blocked": True, "reason": f"stopping_rule_max_{MAX_AUTO_REJECT_ITERATIONS}_auto_rejects_exceeded"}
    if (eff_logged_iters + eff_unsealed_iters) > MAX_AUTO_REJECT_ITERATIONS:
        return {"ok": False, "blocked": True, "reason": f"stopping_rule_max_{MAX_AUTO_REJECT_ITERATIONS}_iterations_exceeded"}
    if not isinstance(last_entry, dict) or last_entry.get("ok") is not True:
        return {"ok": False, "blocked": True, "reason": "judge_calls_latest_not_passing"}
    # Cryptographically bind latest passing log entry to THIS receipt's model_sha256, native_render_sha256s, domain_id, judge_backend, and tier!
    log_render_hashes = last_entry.get("native_render_sha256s")
    if (
        last_entry.get("model_sha256") != cur_sha
        or not isinstance(log_render_hashes, dict)
        or log_render_hashes != rhashes
        or str(last_entry.get("domain_id") or "").strip() != dom_clean
        or str(last_entry.get("judge_backend") or "").strip() != j_backend.strip()
        or str(last_entry.get("tier") or "").strip() != tier_val
    ):
        return {"ok": False, "blocked": True, "reason": "judge_calls_receipt_mismatch"}

    # Strict noul typing: MUST be dict of bools, ALL strictly False!
    noul_obj = rec.get("noul")
    if not isinstance(noul_obj, dict):
        return {"ok": False, "blocked": True, "reason": "malformed_noul_not_object"}
    for nk, nv in noul_obj.items():
        if not isinstance(nv, bool):
            return {"ok": False, "blocked": True, "reason": f"malformed_noul_value:{nk}"}
        if nv is True:
            return {"ok": False, "blocked": True, "reason": "noul_disqualified"}

    if dom_clean in (CALIBRATED_DOMAINS | PAIRWISE_ADVISORY_DOMAINS):
        pw = rec.get("pairwise_ab")
        if not isinstance(pw, dict) or pw.get("ok") is not True:
            return {"ok": False, "blocked": True, "reason": "pairwise_ab_loss_or_missing"}
        pw_runs = pw.get("runs")
        if not isinstance(pw_runs, list) or len(pw_runs) < 3:
            return {"ok": False, "blocked": True, "reason": "pairwise_ab_missing_or_insufficient_runs"}
        re_pw = evaluate_pairwise_ab(pw_runs, mode=str(pw.get("mode", "candidate")))
        if re_pw.get("ok") is not True:
            return {"ok": False, "blocked": True, "reason": f"pairwise_ab_reeval_failed:{re_pw.get('status')}"}

    return {
        "ok": True,
        "blocked": False,
        "badge": rec.get("visual_judge_calibration", "uncalibrated_domain_advisory"),
        "tier": rec.get("tier"),
        "calibration_id": rec.get("calibration_id"),
        "unsealed_prior_iterations": eff_unsealed_iters,
        "unsealed_prior_rejects": eff_unsealed_rejs,
        "diagnostic_judge_calls": raw_hist["diagnostic_judge_calls"],
        "cancelled_primary_tickets_count": raw_hist["cancelled_primary_tickets_count"],
        "open_unclosed_primary_tickets_count": raw_hist["open_unclosed_primary_tickets_count"],
    }
