"""Hash-bound, append-only visual-judge ticket ledger + proof-suite sealer (Forge v4.0).

Earlier proof suites kept judge outputs in a hand-edited `_verbatim_judge_store.json` and sealed them with a
700-line per-suite script; that is where judge-time hashes went missing, an archive was overwritten and reset
markers were auto-written. This module makes the discipline a tool:

  1. `open_judge_ticket(...)`  BEFORE a fresh-context judge is delegated: records the judged image's sha256 and
     mtime, stages label-stripped blind copies (`blind_ab/<purpose>/runN_A.png|B.png` for pairwise runs) and
     reserves the next run number. Nothing about the verdict exists yet.
  2. `close_judge_ticket(...)` when the judge returns: re-hashes the image (it must be byte-identical to the
     ticket), stamps `judged_at_utc`, stores the judge's reply verbatim (raw text + parsed JSON) together with
     the judge thread id in `raw_judge_runs/run_XX.json` (or `parity_<key>_run_XX.json`). Run files are never
     overwritten; a ticket closes once.
  3. `seal_asset(...)` aggregates the runs bound to the CURRENT render hash (median tier, mean scores, OR'ed
     `noul`, 3-run swapped pairwise evaluation), writes the fail-closed `visual_judge_receipt.json` through
     `visual_judge.write_visual_judge_receipt` (which appends `judge_calls.jsonl`) - idempotently, so re-sealing
     an unchanged verdict never burns one of the three auto-reject iterations.
  4. `seal_proof_suite(...)` packs / live-verifies / writes `workflow.json` for every asset in a declarative
     spec and renders both fail-closed hubs.

The module never truncates or rewrites `judge_calls.jsonl`, never writes owner reset authorizations, and never
decides that an asset is good: it records what the judge said about which bytes (AGENTS.md Rules 1 and 5).
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import visual_judge as VJ

TIER_ORDER = {"Reject": 0, "Clearly below": 1, "Usable": 2, "Close": 3, "Strong": 4, "Better": 5}
AXES = ("geometry", "paint", "material", "appeal")
NOUL_KEYS = ("melted_geometry", "camo_speckle", "floating_halo", "clipping")
RUN_SCHEMA = "forge_v4_raw_judge_run"
TICKET_SCHEMA = "forge_v4_judge_ticket"
MAX_PRIMARY_RUNS_PER_RENDER = int(getattr(VJ, "MAX_PRIMARY_RUNS_PER_RENDER", 3))
MAX_DIAGNOSTIC_CALLS_PER_ASSET = int(getattr(VJ, "MAX_DIAGNOSTIC_CALLS_PER_ASSET", 3))
MAX_CANCELLED_PRIMARY_TICKETS_PER_RENDER = int(getattr(VJ, "MAX_CANCELLED_PRIMARY_TICKETS_PER_RENDER", 3))
MAX_PARITY_KEYS_PER_ASSET = int(getattr(VJ, "MAX_PARITY_KEYS_PER_ASSET", 2))
MAX_PARITY_OPPONENTS_PER_RENDER = int(getattr(VJ, "MAX_PARITY_OPPONENTS_PER_RENDER", 1))
MAX_PARITY_RUNS_PER_RENDER_TOTAL = int(getattr(VJ, "MAX_PARITY_RUNS_PER_RENDER_TOTAL", 6))


def _is_parity_purpose(purpose: Any) -> bool:
    return VJ._is_parity_purpose(purpose)


def _is_diagnostic_purpose(purpose: Any) -> bool:
    return VJ._is_diagnostic_purpose(purpose)


def _is_primary_purpose(purpose: Any) -> bool:
    p = str(purpose or "").strip()
    return bool(p) and not _is_parity_purpose(p) and not _is_diagnostic_purpose(p)


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _mtime_utc(p: Path) -> datetime:
    return datetime.fromtimestamp(Path(p).stat().st_mtime, tz=timezone.utc)


def _slug(purpose: str) -> str:
    return re.sub(r"[^a-z0-9_]+", "_", purpose.lower()).strip("_") or "primary"


def _run_prefix(purpose: str) -> str:
    return "run_" if purpose == "primary" else f"{_slug(purpose)}_run_"


def _next_run_number(rdir: Path, purpose: str) -> int:
    pfx = _run_prefix(purpose)
    used = set()
    for fp in rdir.glob(f"{pfx}*.json"):
        m = re.fullmatch(re.escape(pfx) + r"(\d+)\.json", fp.name)
        if m:
            used.add(int(m.group(1)))
    tdir = rdir / "_tickets"
    if tdir.is_dir():
        for fp in tdir.glob("*.json"):
            try:
                t = json.loads(fp.read_text(encoding="utf-8"))
            except Exception:
                continue
            if t.get("purpose") == purpose:
                used.add(int(t.get("run", 0)))
    return (max(used) + 1) if used else 1


def open_judge_ticket(
    asset_dir: str | Path,
    image_path: str | Path,
    *,
    mode: str = "single_card",
    purpose: str = "primary",
    pw_mode: str = "candidate",
    candidate_side: str | None = None,
    opponent_image: str | Path | None = None,
    opponent_label: str | None = None,
    extra_images: dict[str, str | Path] | None = None,
) -> dict[str, Any]:
    """Reserve a judge run and bind it to the exact bytes of the image the judge is about to see."""
    adir = Path(asset_dir)
    img = Path(image_path)
    if mode not in ("single_card", "pairwise_ab"):
        return {"ok": False, "status": "invalid_mode", "mode": mode}
    purpose = str(purpose or "").strip()
    if not purpose:
        return {"ok": False, "status": "invalid_purpose", "purpose": purpose}
    if not img.is_file():
        return {"ok": False, "status": "missing_image", "path": str(img)}
    img_sha = _sha256_file(img)
    rdir = adir / "raw_judge_runs"
    tdir = rdir / "_tickets"
    tdir.mkdir(parents=True, exist_ok=True)
    if _is_parity_purpose(purpose):
        # Parity comparisons must be pairwise_ab, bound to a render with an existing primary-type ticket/run,
        # capped per (purpose, image_sha256) and total per render, with one opponent hash per key/render and
        # <= MAX_PARITY_KEYS_PER_ASSET keys per asset so neither the primary nor opponent slot can shed rejects.
        if mode != "pairwise_ab":
            return {"ok": False, "status": "parity_requires_pairwise_ab_mode", "purpose": purpose, "mode": mode}
        opp_p = Path(opponent_image) if opponent_image else None
        if opp_p is None or not opp_p.is_file():
            return {"ok": False, "status": "missing_opponent_image", "path": str(opponent_image)}
        opp_sha = _sha256_file(opp_p)
        has_primary_for_sha = False
        parity_ids_for_purpose_sha: set[str] = set()
        parity_ids_total_for_sha: set[str] = set()
        parity_keys_seen: set[str] = set()
        key_opp_shas: set[str] = set()
        render_opp_shas: set[str] = set()
        for fp in sorted(tdir.glob("*.json")):
            try:
                ot = json.loads(fp.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(ot, dict) or ot.get("state") == "cancelled":
                continue
            op = str(ot.get("purpose") or "primary").strip()
            osha = str(ot.get("image_sha256") or "").strip()
            oopp = str(ot.get("opponent_image_sha256") or "").strip()
            if _is_parity_purpose(op):
                parity_keys_seen.add(op)
                if op == purpose and oopp:
                    key_opp_shas.add(oopp)
                if osha == img_sha:
                    parity_ids_total_for_sha.add(str(ot.get("ticket_id") or fp.stem))
                    if oopp:
                        render_opp_shas.add(oopp)
                    if op == purpose:
                        parity_ids_for_purpose_sha.add(str(ot.get("ticket_id") or fp.stem))
            elif _is_primary_purpose(op) and osha == img_sha:
                has_primary_for_sha = True
        for fp in sorted(rdir.glob("*.json")):
            try:
                orr = json.loads(fp.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(orr, dict) or orr.get("schema") != RUN_SCHEMA:
                continue
            op = str(orr.get("purpose") or "primary").strip()
            osha = str(orr.get("image_sha256") or "").strip()
            oopp = str(orr.get("opponent_image_sha256") or "").strip()
            if _is_parity_purpose(op):
                parity_keys_seen.add(op)
                if op == purpose and oopp:
                    key_opp_shas.add(oopp)
                if osha == img_sha:
                    parity_ids_total_for_sha.add(str(orr.get("ticket_id") or fp.name))
                    if oopp:
                        render_opp_shas.add(oopp)
                    if op == purpose:
                        parity_ids_for_purpose_sha.add(str(orr.get("ticket_id") or fp.name))
            elif _is_primary_purpose(op) and osha == img_sha:
                has_primary_for_sha = True
        if not has_primary_for_sha:
            return {
                "ok": False,
                "status": "parity_requires_existing_primary_ticket_for_image",
                "purpose": purpose,
                "image_sha256": img_sha,
            }
        if key_opp_shas and opp_sha not in key_opp_shas:
            return {
                "ok": False,
                "status": "parity_opponent_hash_changed_for_key",
                "purpose": purpose,
                "existing_opponents": sorted(key_opp_shas),
                "opponent_image_sha256": opp_sha,
            }
        if len(render_opp_shas | {opp_sha}) > MAX_PARITY_OPPONENTS_PER_RENDER:
            return {
                "ok": False,
                "status": "parity_multiple_opponents_on_render",
                "image_sha256": img_sha,
                "existing_opponents": sorted(render_opp_shas),
                "opponent_image_sha256": opp_sha,
            }
        if len(parity_keys_seen | {purpose}) > MAX_PARITY_KEYS_PER_ASSET:
            return {
                "ok": False,
                "status": f"max_{MAX_PARITY_KEYS_PER_ASSET}_parity_keys_per_asset_exceeded",
                "existing_keys": sorted(parity_keys_seen),
                "purpose": purpose,
            }
        if len(parity_ids_for_purpose_sha) >= MAX_PRIMARY_RUNS_PER_RENDER:
            return {
                "ok": False,
                "status": f"max_{MAX_PRIMARY_RUNS_PER_RENDER}_parity_runs_per_render_exceeded",
                "purpose": purpose,
                "existing_count": len(parity_ids_for_purpose_sha),
                "image_sha256": img_sha,
            }
        if len(parity_ids_total_for_sha) >= MAX_PARITY_RUNS_PER_RENDER_TOTAL:
            return {
                "ok": False,
                "status": f"max_{MAX_PARITY_RUNS_PER_RENDER_TOTAL}_total_parity_runs_per_render_exceeded",
                "existing_count": len(parity_ids_total_for_sha),
                "image_sha256": img_sha,
            }
    elif _is_diagnostic_purpose(purpose):
        # Cap total diagnostic judge calls per asset and forbid diagnostic tickets on a primary-judged image.
        diag_ids: set[str] = set()
        for fp in sorted(tdir.glob("*.json")):
            try:
                ot = json.loads(fp.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(ot, dict) or ot.get("state") == "cancelled":
                continue
            op = str(ot.get("purpose") or "primary").strip()
            if _is_diagnostic_purpose(op):
                diag_ids.add(str(ot.get("ticket_id") or fp.stem))
            elif _is_primary_purpose(op) and ot.get("image_sha256") == img_sha:
                return {"ok": False, "status": "diagnostic_on_primary_judged_image_forbidden", "image_sha256": img_sha}
        for fp in sorted(rdir.glob("*.json")):
            try:
                orr = json.loads(fp.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(orr, dict) or orr.get("schema") != RUN_SCHEMA:
                continue
            op = str(orr.get("purpose") or "primary").strip()
            if _is_diagnostic_purpose(op):
                diag_ids.add(str(orr.get("ticket_id") or fp.name))
            elif _is_primary_purpose(op) and orr.get("image_sha256") == img_sha:
                return {"ok": False, "status": "diagnostic_on_primary_judged_image_forbidden", "image_sha256": img_sha}
        ddir = rdir / "diagnostics"
        if ddir.is_dir():
            for fp in sorted(ddir.glob("*.json")):
                diag_ids.add(f"diagnostics/{fp.name}")
        if len(diag_ids) >= MAX_DIAGNOSTIC_CALLS_PER_ASSET:
            return {
                "ok": False,
                "status": f"max_{MAX_DIAGNOSTIC_CALLS_PER_ASSET}_diagnostic_calls_exceeded",
                "existing_count": len(diag_ids),
            }
    elif _is_primary_purpose(purpose):
        # Prevent cross-purpose run-shedding, >MAX_PRIMARY_RUNS_PER_RENDER flooding, cancel-cycling, and diagnostic reuse on the same image bytes.
        seen_primary_tickets: set[str] = set()
        other_purposes: set[str] = set()
        cancelled_on_sha = 0
        for fp in sorted(tdir.glob("*.json")):
            try:
                ot = json.loads(fp.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(ot, dict):
                continue
            op = str(ot.get("purpose") or "primary").strip()
            if ot.get("state") == "cancelled":
                if _is_primary_purpose(op) and ot.get("image_sha256") == img_sha:
                    cancelled_on_sha += 1
                continue
            if _is_diagnostic_purpose(op) and ot.get("image_sha256") == img_sha:
                return {"ok": False, "status": "primary_on_diagnostic_judged_image_forbidden", "image_sha256": img_sha}
            if not _is_primary_purpose(op):
                continue
            if ot.get("image_sha256") == img_sha:
                seen_primary_tickets.add(str(ot.get("ticket_id") or fp.stem))
                if op != purpose:
                    other_purposes.add(op)
        for fp in sorted(rdir.glob("*.json")):
            try:
                orr = json.loads(fp.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(orr, dict) or orr.get("schema") != RUN_SCHEMA:
                continue
            op = str(orr.get("purpose") or "primary").strip()
            if _is_diagnostic_purpose(op) and orr.get("image_sha256") == img_sha:
                return {"ok": False, "status": "primary_on_diagnostic_judged_image_forbidden", "image_sha256": img_sha}
            if not _is_primary_purpose(op):
                continue
            if orr.get("image_sha256") == img_sha:
                seen_primary_tickets.add(str(orr.get("ticket_id") or fp.name))
                if op != purpose:
                    other_purposes.add(op)
        if cancelled_on_sha >= MAX_CANCELLED_PRIMARY_TICKETS_PER_RENDER:
            return {
                "ok": False,
                "status": "too_many_cancelled_tickets_for_image",
                "cancelled_count": cancelled_on_sha,
                "image_sha256": img_sha,
            }
        if other_purposes:
            return {
                "ok": False,
                "status": "conflicting_primary_purpose_for_image",
                "purpose": purpose,
                "existing_purposes": sorted(other_purposes),
                "image_sha256": img_sha,
            }
        if len(seen_primary_tickets) >= MAX_PRIMARY_RUNS_PER_RENDER:
            return {
                "ok": False,
                "status": f"max_{MAX_PRIMARY_RUNS_PER_RENDER}_primary_runs_per_render_exceeded",
                "existing_count": len(seen_primary_tickets),
                "image_sha256": img_sha,
            }
    run = _next_run_number(rdir, purpose)
    ticket: dict[str, Any] = {
        "schema": TICKET_SCHEMA, "ticket_id": uuid.uuid4().hex[:16], "state": "open", "purpose": purpose, "mode": mode, "run": run,
        "primary_render_path": str(img), "image_sha256": img_sha,
        "image_mtime_utc": _mtime_utc(img).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "judged_started_utc": _utc_now(),
        "extra_images": {k: {"path": str(Path(v)), "sha256": _sha256_file(Path(v))} for k, v in (extra_images or {}).items() if Path(v).is_file()},
    }
    if mode == "pairwise_ab":
        side = str(candidate_side or "").upper()
        if side not in ("A", "B"):
            return {"ok": False, "status": "invalid_candidate_side", "candidate_side": candidate_side}
        opp = Path(opponent_image) if opponent_image else None
        if opp is None or not opp.is_file():
            return {"ok": False, "status": "missing_opponent_image", "path": str(opponent_image)}
        bdir = adir / "blind_ab" / _slug(purpose)
        bdir.mkdir(parents=True, exist_ok=True)
        a_png, b_png = bdir / f"run{run}_A.png", bdir / f"run{run}_B.png"
        shutil.copyfile(img if side == "A" else opp, a_png)
        shutil.copyfile(opp if side == "A" else img, b_png)
        ticket.update({
            "pw_mode": pw_mode, "candidate_side": side, "opponent_label": opponent_label, "opponent_image_path": str(opp),
            "opponent_image_sha256": _sha256_file(opp), "blind_option_a": str(a_png), "blind_option_b": str(b_png),
        })
    (tdir / f"{ticket['ticket_id']}.json").write_text(json.dumps(ticket, indent=2), encoding="utf-8")
    return {"ok": True, **ticket}


def cancel_judge_ticket(asset_dir: str | Path, ticket_id: str, *, reason: str) -> dict[str, Any]:
    """Void an OPEN ticket that was never judged (e.g. the render was rebuilt before a judge was delegated).

    The ticket file is kept (state `cancelled` + reason + timestamp) so the reserved run number stays accounted
    for; a ticket that already has a run file can never be cancelled.
    """
    tp = Path(asset_dir) / "raw_judge_runs" / "_tickets" / f"{ticket_id}.json"
    if not tp.is_file():
        return {"ok": False, "status": "unknown_ticket", "ticket_id": ticket_id}
    t = json.loads(tp.read_text(encoding="utf-8"))
    if t.get("state") != "open":
        return {"ok": False, "status": f"ticket_not_open:{t.get('state')}", "ticket_id": ticket_id}
    if not str(reason or "").strip():
        return {"ok": False, "status": "missing_reason"}
    # Refuse cancelling a primary ticket when closed parity:* runs already exist for its image_sha256 (prevents orphaning parity runs).
    if _is_primary_purpose(t.get("purpose")):
        tsha = str(t.get("image_sha256") or "").strip()
        rdir = Path(asset_dir) / "raw_judge_runs"
        if tsha and rdir.is_dir():
            for fp in sorted(rdir.glob("*.json")):
                try:
                    orr = json.loads(fp.read_text(encoding="utf-8"))
                except Exception:
                    continue
                if (
                    isinstance(orr, dict)
                    and orr.get("schema") == RUN_SCHEMA
                    and orr.get("image_sha256") == tsha
                    and _is_parity_purpose(orr.get("purpose"))
                ):
                    return {
                        "ok": False,
                        "status": "cannot_cancel_image_has_closed_runs",
                        "ticket_id": ticket_id,
                        "existing_run_file": fp.name,
                        "image_sha256": tsha,
                    }
    t.update({"state": "cancelled", "cancel_reason": str(reason).strip(), "cancelled_utc": _utc_now()})
    tp.write_text(json.dumps(t, indent=2), encoding="utf-8")
    return {"ok": True, "ticket_id": ticket_id, "state": "cancelled"}


def parse_judge_json(text: str | dict[str, Any]) -> dict[str, Any] | None:
    """Parse the judge's reply: a dict, a JSON string, or prose containing one JSON object."""
    if isinstance(text, dict):
        return text
    s = str(text).strip()
    try:
        obj = json.loads(s)
        return obj if isinstance(obj, dict) else None
    except Exception:
        pass
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", s, flags=re.S)
    cands = [m.group(1)] if m else []
    i, j = s.find("{"), s.rfind("}")
    if 0 <= i < j:
        cands.append(s[i:j + 1])
    for c in cands:
        try:
            obj = json.loads(c)
            if isinstance(obj, dict):
                return obj
        except Exception:
            continue
    return None


def extract_run_fields(run: dict[str, Any]) -> dict[str, Any]:
    """Candidate-side tier / scores / noul (+ winner) from a stored run."""
    vo = run["verbatim_output"]
    if run.get("mode", "single_card") == "single_card":
        return {"tier": vo["tier"], "scores": dict(vo["scores"]), "noul": dict(vo["noul"]), "verdict": vo.get("verdict"),
                "rationale": vo.get("rationale") or vo.get("reason") or ""}
    side = str(run["candidate_side"]).upper()
    pfx = "option_a_" if side == "A" else "option_b_"
    return {"winner": vo["winner"], "candidate_side": side,
            "tier": vo.get(f"{pfx}tier") or vo.get("candidate_tier"), "scores": dict(vo.get(f"{pfx}scores") or vo.get("candidate_scores") or {}),
            "noul": dict(vo.get(f"{pfx}noul") or vo.get("candidate_noul") or {}), "rationale": vo.get("rationale") or vo.get("reason") or ""}


def _validate_fields(f: dict[str, Any], mode: str) -> str | None:
    if f.get("tier") not in TIER_ORDER:
        return f"tier_missing_or_unknown: {f.get('tier')!r}"
    if any(a not in f.get("scores", {}) for a in AXES):
        return "scores_missing_axes"
    if any(k not in f.get("noul", {}) for k in NOUL_KEYS):
        return "noul_missing_keys"
    if mode == "pairwise_ab" and f.get("winner") not in ("A_better", "B_better", "tie"):
        return f"winner_invalid: {f.get('winner')!r}"
    return None


def _check_pair_images(ticket: dict[str, Any]) -> None:
    """Check both sources and the actual files shown, including their order."""
    candidate, peer = ticket["image_sha256"], ticket["opponent_image_sha256"]
    expected = (candidate, peer) if ticket["candidate_side"] == "A" else (peer, candidate)
    paths = ("primary_render_path", "opponent_image_path", "blind_option_a", "blind_option_b")
    for field, digest in zip(paths, (candidate, peer, *expected)):
        p = Path(ticket[field])
        if not p.is_file() or _sha256_file(p) != digest:
            raise ValueError(f"{field} changed since ticket")


def panel_ballots(asset_dir: str | Path, ids: list[str]) -> list[dict[str, Any]]:
    """Derive votes from closed pairs. Local records cannot authenticate an external judge."""
    raw = Path(asset_dir) / "raw_judge_runs"
    seen_threads: set[str] = set()
    balances: dict[tuple[str, str], int] = {}
    ballots = []
    for tid in ids:
        if not isinstance(tid, str) or not re.fullmatch(r"[0-9a-f]{16}", tid):
            raise ValueError("Invalid panel ticket ID")
        t = json.loads((raw / "_tickets" / f"{tid}.json").read_text(encoding="utf-8"))
        if (t["ticket_id"] != tid or t["state"] != "closed" or t["mode"] != "pairwise_ab"
                or t["candidate_side"] not in ("A", "B") or _is_diagnostic_purpose(t["purpose"])):
            raise ValueError("Expected a closed, non-diagnostic pairwise ticket")
        _check_pair_images(t)
        path = raw / f"{_run_prefix(t['purpose'])}{int(t['run']):02d}.json"
        r = json.loads(path.read_text(encoding="utf-8"))
        fields = ("ticket_id", "run", "purpose", "mode", "image_sha256", "opponent_image_sha256",
                  "candidate_side", "opponent_label")
        if (r["schema"] != RUN_SCHEMA or any(r[k] != t[k] for k in fields)
                or parse_judge_json(r["verbatim_text"]) != r["verbatim_output"]):
            raise ValueError("Mismatched ticket and judge output")
        thread = r["thread_id"]
        if not isinstance(thread, str) or not thread.strip() or thread.strip() in seen_threads:
            raise ValueError("A panel needs distinct judge threads")
        thread = thread.strip()
        seen_threads.add(thread)
        pair = (t["image_sha256"], t["opponent_image_sha256"])
        if pair[0] == pair[1]:
            raise ValueError("The two comparison frames are identical")
        side = t["candidate_side"]
        balances[pair] = balances.get(pair, 0) + (1 if side == "A" else -1)
        result = extract_run_fields(r)
        error = _validate_fields(result, "pairwise_ab")
        if error:
            raise ValueError(error)
        winner = result["winner"].split("_")[0]
        condition = str(t["opponent_label"] or "").split(":", 1)[0].lower()
        ballots.append({"ticket_id": tid, "thread_id": thread, "run_sha256": _sha256_file(path),
                        "mode": condition if condition in ("colour", "neutral") else "unspecified",
                        "image_sha256": pair[0], "opponent_image_sha256": pair[1],
                        "order": "o1" if side == "A" else "o2", "winner": winner,
                        "result": "split" if winner == "tie" else ("win" if winner == side else "loss"),
                        "rationale": result["rationale"]})
    if not balances or any(balances.values()):
        raise ValueError("Show each exact pair equally often in both orders")
    return ballots


def verify_panel_receipt(receipt: dict[str, Any]) -> bool:
    """Re-read the compared files, closed ballots and verbatim outputs at handoff."""
    try:
        file = Path(receipt.get("source_receipt_path") or receipt["receipt_path"])
        rows = panel_ballots(file.parent, [v["ticket_id"] for v in receipt["votes"]])
        tally = receipt["vote_tally"]
        wins = sum(v["result"] == "win" for v in rows)
        losses = sum(v["result"] == "loss" for v in rows)
        rate = round(wins / len(rows), 4)
        colour = [v for v in rows if v["mode"] == "colour"]
        colour_wins = sum(v["result"] == "win" for v in colour)
        colour_rate = round(colour_wins / len(colour), 4) if colour else None
        return (receipt.get("source") == "ticketed_pairwise_panel"
                and rows == receipt["votes"]
                and _sha256_file(Path(receipt["table_md_path"])) == receipt["table_md_sha256"]
                and (wins, losses, len(rows) - wins - losses, len(rows))
                == (tally["wins"], tally["losses"], tally["splits"], tally["total"])
                and len(colour) == receipt["colour_votes"] == tally["colour_votes"]
                and colour_wins == receipt["colour_wins"] == tally["colour_wins"]
                and colour_rate == receipt["colour_win_rate"] == tally["colour_win_rate"]
                and rate == receipt["overall_win_rate"] == tally["overall_win_rate"] == tally["win_rate"])
    except (KeyError, OSError, TypeError, ValueError, AttributeError):
        return False


def close_judge_ticket(asset_dir: str | Path, ticket_id: str, *, thread_id: str, verbatim_output: str | dict[str, Any]) -> dict[str, Any]:
    """Store the judge's verbatim reply for an open ticket, bound to the unchanged image hash and the judge thread."""
    adir = Path(asset_dir)
    rdir = adir / "raw_judge_runs"
    tp = rdir / "_tickets" / f"{ticket_id}.json"
    if not tp.is_file():
        return {"ok": False, "status": "unknown_ticket", "ticket_id": ticket_id}
    t = json.loads(tp.read_text(encoding="utf-8"))
    if t.get("state") != "open":
        return {"ok": False, "status": "ticket_already_closed", "ticket_id": ticket_id}
    if not str(thread_id or "").strip():
        return {"ok": False, "status": "missing_thread_id"}
    img = Path(t["primary_render_path"])
    if not img.is_file() or _sha256_file(img) != t["image_sha256"]:
        return {"ok": False, "status": "image_changed_since_ticket", "ticket_id": ticket_id}
    if t["mode"] == "pairwise_ab":
        try:
            _check_pair_images(t)
        except (OSError, ValueError, KeyError) as exc:
            return {"ok": False, "status": "pair_changed_since_ticket", "error": str(exc)}
    parsed = parse_judge_json(verbatim_output)
    if parsed is None:
        return {"ok": False, "status": "verbatim_output_not_json"}
    run = {
        "schema": RUN_SCHEMA, "run": int(t["run"]), "purpose": t["purpose"], "mode": t["mode"], "pw_mode": t.get("pw_mode"),
        "candidate_side": t.get("candidate_side"), "opponent_label": t.get("opponent_label"),
        "opponent_image_sha256": t.get("opponent_image_sha256"), "thread_id": str(thread_id),
        "judged_started_utc": t["judged_started_utc"], "judged_at_utc": _utc_now(),
        "primary_render_path": t["primary_render_path"], "image_sha256": t["image_sha256"], "image_mtime_utc": t["image_mtime_utc"],
        "extra_images": t.get("extra_images") or {}, "ticket_id": ticket_id,
        "verbatim_text": verbatim_output if isinstance(verbatim_output, str) else json.dumps(verbatim_output, ensure_ascii=False),
        "verbatim_output": parsed,
    }
    if not _is_diagnostic_purpose(t["purpose"]):
        try:
            err = _validate_fields(extract_run_fields(run), t["mode"])
        except Exception as exc:
            err = f"unparseable_fields: {exc}"
        if err:
            return {"ok": False, "status": "invalid_judge_schema", "error": err}
    out = rdir / f"{_run_prefix(t['purpose'])}{int(t['run']):02d}.json"
    if out.exists():
        return {"ok": False, "status": "run_file_exists_refusing_overwrite", "path": str(out)}
    out.write_text(json.dumps(run, indent=2, ensure_ascii=False), encoding="utf-8")
    t["state"] = "closed"
    t["closed_utc"] = run["judged_at_utc"]
    t["run_file"] = str(out)
    tp.write_text(json.dumps(t, indent=2), encoding="utf-8")
    return {"ok": True, "run_file": str(out), "run": run}


def load_runs(asset_dir: str | Path, purpose: str = "primary", *, image_sha256: str | None = None) -> list[dict[str, Any]]:
    rdir = Path(asset_dir) / "raw_judge_runs"
    runs = []
    for fp in sorted(rdir.glob(f"{_run_prefix(purpose)}*.json")):
        try:
            r = json.loads(fp.read_text(encoding="utf-8"))
        except Exception:
            continue
        if r.get("schema") != RUN_SCHEMA or r.get("purpose", "primary") != purpose:
            continue
        if image_sha256 is not None and r.get("image_sha256") != image_sha256:
            continue
        runs.append(r)
    return sorted(runs, key=lambda r: int(r["run"]))


def aggregate_runs(runs: list[dict[str, Any]]) -> dict[str, Any]:
    ex = [extract_run_fields(r) for r in runs]
    tiers = sorted((e["tier"] for e in ex), key=lambda t: TIER_ORDER.get(t, 0))
    agg: dict[str, Any] = {
        "tier": tiers[(len(tiers) - 1) // 2],  # lower median: never rounds a split verdict upward
        "scores": {a: round(sum(float(e["scores"][a]) for e in ex) / len(ex), 2) for a in AXES},
        "noul": {k: any(bool(e["noul"].get(k, False)) for e in ex) for k in NOUL_KEYS},
        "thread_ids": [r["thread_id"] for r in runs], "pairwise_runs": None,
    }
    if runs and runs[0].get("mode") == "pairwise_ab":
        agg["pairwise_runs"] = [{"run": r["run"], "candidate_side": e["candidate_side"], "winner": e["winner"], "tier": e["tier"],
                                 "candidate_noul": e["noul"], "thread": r["thread_id"]} for r, e in zip(runs, ex)]
    return agg


def _check_run_binding(run: dict[str, Any], img: Path, sha: str) -> str | None:
    if run.get("image_sha256") != sha:
        return "image_sha256_mismatch"
    ts = run.get("judged_at_utc")
    if not isinstance(ts, str) or not ts.strip():
        return "missing_judged_at_utc"
    if datetime.fromisoformat(ts.replace("Z", "+00:00")) < _mtime_utc(img):
        return "judged_before_png_mtime"
    if not str(run.get("thread_id") or "").strip():
        return "missing_thread_id"
    return None


def summarize_parity(asset_dir: str | Path, key: str, primary_render: str | Path) -> dict[str, Any] | None:
    """Honest benchmark parity summary (never gates): runs bound to the current render hash only."""
    img = Path(primary_render)
    runs = load_runs(asset_dir, f"parity:{key}", image_sha256=_sha256_file(img))
    if not runs:
        return None
    agg = aggregate_runs(runs)
    ev = VJ.evaluate_pairwise_ab(agg["pairwise_runs"], mode="parity") if agg["pairwise_runs"] else None
    return {"key": key, "opponent_label": runs[0].get("opponent_label"), "run_count": len(runs), "tier": agg["tier"], "scores": agg["scores"],
            "noul": agg["noul"], "wins": (ev or {}).get("wins"), "ties": (ev or {}).get("ties"), "losses": (ev or {}).get("losses"),
            "status": (ev or {}).get("status"), "threads": agg["thread_ids"],
            "run_files": [f"raw_judge_runs/{_run_prefix('parity:' + key)}{int(r['run']):02d}.json" for r in runs]}


def seal_asset(
    asset_dir: str | Path,
    *,
    domain_id: str,
    model_bins: list[str | Path],
    native_renders: dict[str, str | Path],
    renderer_mode: str,
    calibration_id: str,
    calibration_status: str,
    judge_backend: str = "antigravity/gemini-4-neon",
    notes: str = "",
    primary_key: str = "primary_blind_card",
    primary_purpose: str = "primary",
) -> dict[str, Any]:
    """Aggregate the primary runs bound to the current render and write the fail-closed receipt (idempotent).

    `primary_purpose`: the ticket purpose the primary runs were filed under (default "primary").
    Cannot be empty, `parity:*`, or `diagnostic*`, and cannot shed failed runs filed under another
    primary-type purpose on the same render hash.
    """
    adir = Path(asset_dir)
    pp = str(primary_purpose or "").strip()
    if not _is_primary_purpose(pp):
        return {"ok": False, "status": f"invalid_primary_purpose:{pp!r}"}

    # Validate renderer_mode and judge_backend BEFORE any already_sealed short-circuit (fail closed!).
    rm_clean = str(renderer_mode or "").strip()
    if "software" in rm_clean.lower() or "portable_software" in rm_clean.lower():
        return {"ok": False, "status": "rejected_software_renderer", "renderer_mode": rm_clean}
    if rm_clean not in VJ.VALID_NATIVE_RENDERER_MODES:
        return {"ok": False, "status": "rejected_invalid_renderer_mode", "renderer_mode": rm_clean}
    priv = VJ.check_upload_privacy_guard(judge_backend, contains_cache_or_peer_renders=True)
    if not priv.get("ok"):
        return priv

    if primary_key not in native_renders:
        return {"ok": False, "status": f"missing_primary_key:{primary_key}"}
    prim = Path(native_renders[primary_key])
    if not prim.is_file():
        return {"ok": False, "status": "missing_primary_render", "path": str(prim)}
    sha = _sha256_file(prim)

    # Scan ALL closed primary-type runs so changing `primary_purpose` cannot drop failed runs,
    # and stuffing prior judged renders into extra `native_renders` keys fails closed.
    rdir = adir / "raw_judge_runs"
    other_primary_purposes: set[str] = set()
    all_primary_run_shas: set[str] = set()
    if rdir.is_dir():
        for fp in sorted(rdir.glob("*.json")):
            try:
                orr = json.loads(fp.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(orr, dict) or orr.get("schema") != RUN_SCHEMA:
                continue
            op = str(orr.get("purpose") or "primary").strip()
            if not _is_primary_purpose(op):
                continue
            osha = str(orr.get("image_sha256") or "").strip()
            if osha:
                all_primary_run_shas.add(osha)
            if osha == sha and op != pp:
                other_primary_purposes.add(op)
    if other_primary_purposes:
        return {
            "ok": False,
            "status": "conflicting_primary_purposes_on_same_render",
            "primary_purpose": pp,
            "conflicting_purposes": sorted(other_primary_purposes),
            "image_sha256": sha,
        }

    runs = load_runs(adir, pp, image_sha256=sha)
    if not runs:
        return {"ok": False, "status": "no_judge_runs_for_current_render", "image_sha256": sha}
    if len(runs) > MAX_PRIMARY_RUNS_PER_RENDER:
        return {
            "ok": False,
            "status": f"primary_run_count_exceeds_cap:{len(runs)}>{MAX_PRIMARY_RUNS_PER_RENDER}",
            "run_count": len(runs),
            "cap": MAX_PRIMARY_RUNS_PER_RENDER,
        }
    for r in runs:
        bad = _check_run_binding(r, prim, sha)
        if bad:
            return {"ok": False, "status": f"run_binding_failed:{bad}", "run": r.get("run")}
    agg = aggregate_runs(runs)
    pw_eval = None
    if agg["pairwise_runs"] is not None:
        pw_eval = VJ.evaluate_pairwise_ab(agg["pairwise_runs"], mode=str(runs[0].get("pw_mode") or "candidate"))
    bins = [Path(b) for b in model_bins]
    cur_models = {bp.name: _sha256_file(bp) for bp in bins}
    cur_msha = hashlib.sha256(json.dumps(cur_models, sort_keys=True).encode("utf-8")).hexdigest()
    cur_rh = {k: _sha256_file(Path(v)) for k, v in native_renders.items()}

    # Fail closed if any non-primary key in native_renders carries a distinct SHA that has primary judge runs.
    smuggled_keys = {k: h for k, h in cur_rh.items() if k != primary_key and h != sha and h in all_primary_run_shas}
    if smuggled_keys:
        return {
            "ok": False,
            "status": "extra_native_render_has_primary_judge_runs",
            "extra_keys": sorted(smuggled_keys.keys()),
            "image_sha256s": sorted(set(smuggled_keys.values())),
        }

    # Compute current unsealed raw-run history using ONLY primary render SHAs from judge_calls.jsonl.
    sealed_shas_total: set[str] = set()
    sealed_shas_since_reset: set[str] = set()
    saw_reset = False
    reset_epoch: float | None = None
    jcl = adir / "judge_calls.jsonl"
    if jcl.is_file():
        for ln in jcl.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            try:
                e = json.loads(ln)
            except Exception:
                continue
            if isinstance(e, dict) and e.get("event") == "owner_authorized_reset":
                saw_reset = True
                sealed_shas_since_reset = set()
                reset_epoch = float(e["ts"]) if isinstance(e.get("ts"), (int, float)) else None
                continue
            psha = VJ._extract_entry_primary_sha(e)
            if psha:
                sealed_shas_total.add(psha)
                sealed_shas_since_reset.add(psha)
    raw_hist = VJ._inspect_raw_ticketed_history(
        adir,
        domain_id=domain_id,
        sealed_render_shas_total=sealed_shas_total,
        sealed_render_shas_since_reset=sealed_shas_since_reset,
        current_render_shas=set(cur_rh.values()),
        primary_render_sha=sha,
        reset_epoch=reset_epoch,
    )
    if raw_hist["orphaned_or_invalid_parity_shas"]:
        return {"ok": False, "status": "orphaned_or_invalid_parity_runs", "image_sha256s": raw_hist["orphaned_or_invalid_parity_shas"]}
    if raw_hist["parity_opponent_mismatch_by_key"]:
        return {"ok": False, "status": "parity_opponent_hash_mismatch", "mismatches": raw_hist["parity_opponent_mismatch_by_key"]}
    if raw_hist["parity_multiple_opponents_by_render"]:
        return {"ok": False, "status": "parity_multiple_opponents_on_render", "renders": raw_hist["parity_multiple_opponents_by_render"]}
    if raw_hist["parity_over_cap_renders"]:
        return {"ok": False, "status": "parity_runs_exceed_cap", "renders": raw_hist["parity_over_cap_renders"]}
    if raw_hist["parity_keys_exceed_cap"]:
        return {"ok": False, "status": f"parity_keys_exceed_cap:{raw_hist['parity_keys_count']}>{MAX_PARITY_KEYS_PER_ASSET}"}
    if raw_hist["diagnostic_primary_sha_overlap"]:
        return {"ok": False, "status": "diagnostic_and_primary_on_same_render", "overlap_shas": raw_hist["diagnostic_primary_sha_overlap"]}
    if raw_hist["diagnostic_judge_calls"] > MAX_DIAGNOSTIC_CALLS_PER_ASSET:
        return {"ok": False, "status": f"diagnostic_calls_exceed_cap:{raw_hist['diagnostic_judge_calls']}>{MAX_DIAGNOSTIC_CALLS_PER_ASSET}"}
    if raw_hist["cancelled_on_current_sha"] >= MAX_CANCELLED_PRIMARY_TICKETS_PER_RENDER:
        return {"ok": False, "status": f"too_many_cancelled_tickets_on_render:{raw_hist['cancelled_on_current_sha']}"}
    exp_unsealed_iters = raw_hist["unsealed_prior_iterations_since_reset"] if saw_reset else raw_hist["unsealed_prior_iterations_total"]
    exp_unsealed_rejs = raw_hist["unsealed_prior_rejects_since_reset"] if saw_reset else raw_hist["unsealed_prior_rejects_total"]

    full_notes = f"{notes} | Raw judge threads: {', '.join(agg['thread_ids'])}"
    rec_p = adir / "visual_judge_receipt.json"
    if rec_p.is_file():
        old = json.loads(rec_p.read_text(encoding="utf-8"))
        if (
            old.get("model_sha256") == cur_msha
            and old.get("native_render_sha256s") == cur_rh
            and old.get("tier") == agg["tier"]
            and old.get("scores") == agg["scores"]
            and old.get("noul") == agg["noul"]
            and old.get("pairwise_ab") == pw_eval
            and old.get("domain_id") == domain_id
            and old.get("renderer_mode") == rm_clean
            and old.get("judge_backend") == judge_backend
            and old.get("calibration_id") == calibration_id
            and old.get("calibration_status") == calibration_status
            and int(old.get("unsealed_prior_iterations") or 0) == int(exp_unsealed_iters)
            and int(old.get("unsealed_prior_rejects") or 0) == int(exp_unsealed_rejs)
        ):
            # notes are NOT compared: a notes-only change must not append another judge_calls.jsonl line
            return {"ok": bool(old.get("schema")), "status": "already_sealed", "receipt": old, "aggregate": agg}
    rec = VJ.write_visual_judge_receipt(
        adir, domain_id=domain_id, model_bins=bins, native_renders=native_renders, judge_backend=judge_backend,
        calibration_id=calibration_id, calibration_status=calibration_status, tier=agg["tier"], scores=agg["scores"], noul=agg["noul"],
        pairwise_ab=pw_eval, renderer_mode=rm_clean, iteration=1, notes=full_notes, primary_render_sha256=sha,
    )
    return {"ok": bool(rec.get("schema")), "status": "sealed", "receipt": rec, "aggregate": agg}


def ledger_reject_count(asset_dir: str | Path) -> int:
    """Number of non-ok entries in the append-only judge_calls.jsonl (read-only)."""
    jcl = Path(asset_dir) / "judge_calls.jsonl"
    n = 0
    if jcl.is_file():
        for ln in jcl.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            try:
                e = json.loads(ln)
            except Exception:
                n += 1
                continue
            if isinstance(e, dict) and e.get("event"):
                continue
            if not isinstance(e, dict) or e.get("ok") is not True:
                n += 1
    return n


def _receipt_flag_ok(rd: dict[str, Any]) -> bool:
    present = [k for k in ("ok", "hard_gate_pass") if k in rd]
    return bool(present) and all(rd.get(k) is True for k in present)


def seal_proof_suite(
    suite_dir: str | Path,
    assets: list[dict[str, Any]],
    *,
    calibration_id: str,
    calibration_status: str,
    title: str = "OSRS Asset Forge v4.0 - Proof Suite",
    bench_extra: dict[str, Any] | None = None,
    base_model_id: int = 1006000,
    summary_name: str = "suite_summary.json",
) -> dict[str, Any]:
    """Seal every asset in `assets` and render both fail-closed hubs.

    Each asset spec: `slug`, `domain_id`, `name`, `bins` (list), `primary_render`, `renderer_mode`, optional
    `icon_png`, `sprite_files`, `media_files`, `showcase_mp4`, `concept_png`, `extra_renders` (dict), `tech_notes`,
    `extra_honest_disclosure`, `parity_keys` (list), `gate_receipts` (dict name -> json filename that must carry
    ok/hard_gate_pass True), `pack_kwargs` (dict forwarded to `package_for_tsps`).
    """
    from . import gallery, tsps_live, tsps_packager

    suite = Path(suite_dir)
    rows: list[dict[str, Any]] = []
    passing: set[str] = set()
    for idx, a in enumerate(assets, start=1):
        slug, dom = a["slug"], a["domain_id"]
        adir = suite / slug
        prim = Path(a["primary_render"])
        bins = [Path(b) for b in a.get("bins", []) if Path(b).is_file()]
        pack_dir, live_dir = adir / "tsps-pack", adir / "tsps-live"
        pack_man, live_rec = pack_dir / "tsps-manifest.json", live_dir / "tsps_live_receipt.json"
        srcs = bins + [Path(p) for p in (a.get("sprite_files") or []) + (a.get("media_files") or []) if Path(p).is_file()]
        stale = (not pack_man.is_file()) or any(s.stat().st_mtime > pack_man.stat().st_mtime for s in srcs)
        if stale:
            if pack_dir.exists() and a.get("repack_clean", True):
                shutil.rmtree(pack_dir)
            tsps_packager.package_for_tsps(
                domain_id=dom, asset_name=a["name"], out_dir=pack_dir, model_bins=bins or None,
                icon_png=a.get("icon_png") if (a.get("icon_png") and Path(a["icon_png"]).is_file()) else None,
                sprite_files=a.get("sprite_files"), media_files=a.get("media_files"), base_model_id=base_model_id + idx * 100,
                **(a.get("pack_kwargs") or {}),
            )
            for hook in a.get("post_pack_hooks") or []:
                hook(pack_dir)
        pack = json.loads(pack_man.read_text(encoding="utf-8")) if pack_man.is_file() else {}
        if dom != "media_showcase":
            if stale or not live_rec.is_file() or live_rec.stat().st_mtime < pack_man.stat().st_mtime:
                live = tsps_live.verify_tsps_live(pack_dir, out_dir=live_dir)
            else:
                live = json.loads(live_rec.read_text(encoding="utf-8"))
        else:
            mp4 = Path(a["showcase_mp4"])
            live = {"ok": mp4.is_file() and mp4.stat().st_size > 10000, "status": "media_h264_verified_na_for_webgl",
                    "live_mode": "h264_na_for_tsps_webgl", "capture_png": str(prim)}
        pm_dir = pack_dir / "models"
        gal_bins = sorted(p for p in pm_dir.glob("*.bin")) if pm_dir.is_dir() else []
        if not gal_bins and dom not in ("ui_interface", "media_showcase"):
            gal_bins = sorted(adir.glob("*.bin"))
        if dom in ("ui_interface", "media_showcase"):
            gal_bins = []
        renders: dict[str, Path] = {"primary_blind_card": prim}
        for k, v in (a.get("extra_renders") or {}).items():
            if Path(v).is_file():
                renders[k] = Path(v)
        sealed = seal_asset(adir, domain_id=dom, model_bins=gal_bins, native_renders=renders, renderer_mode=a["renderer_mode"],
                            calibration_id=calibration_id, calibration_status=calibration_status, notes=a.get("tech_notes", ""),
                            primary_purpose=str(a.get("primary_purpose", "primary")))
        rec = sealed.get("receipt") or {}
        v_owner = VJ.verify_visual_judge_receipt(adir, domain_id=dom, model_bins=gal_bins, allow_owner_direct_calibration=True)
        v_strict = VJ.verify_visual_judge_receipt(adir, domain_id=dom, model_bins=gal_bins, allow_owner_direct_calibration=False)
        if v_owner.get("ok"):
            passing.add(dom)
        extra: dict[str, bool] = {}
        for gname, fname in (a.get("gate_receipts") or {}).items():
            gp = adir / fname
            extra[gname] = gp.is_file() and _receipt_flag_ok(json.loads(gp.read_text(encoding="utf-8")))
        if dom == "boss_animation_a22":
            extra["a22_live_anim_verified"] = live.get("animated_vs_idle_screencast_verified") is True
        pack_ok = pack.get("roundtrip_ok") is True and pack.get("tsps_wire_ok") is True and pack.get("all_audits_ok") is True
        gates_ok = bool(pack_ok and live.get("ok") is True and v_owner.get("ok") is True and all(extra.values()))
        gate_receipt = {"all_gates_pass": gates_ok, "pack_audits_ok": pack_ok, "live_ok": live.get("ok") is True,
                        "visual_receipt_ok": v_owner.get("ok") is True, **extra}
        parity = [p for p in (summarize_parity(adir, k, prim) for k in a.get("parity_keys") or []) if p]
        runs = load_runs(adir, str(a.get("primary_purpose", "primary")), image_sha256=_sha256_file(prim)) if prim.is_file() else []
        first_rat = extract_run_fields(runs[0])["rationale"] if runs else ""
        worse = " || ".join(x for x in (a.get("extra_honest_disclosure", ""),
                                         "; ".join(f"PARITY vs {p['opponent_label']}: W{p['wins']}/T{p['ties']}/L{p['losses']} ({p['status']}), candidate tier {p['tier']}" for p in parity),
                                         f"Run 1 verbatim critique: {first_rat}" if first_rat else "") if x)
        ev_sha = _sha256_file(adir / "visual_judge_receipt.json") if (adir / "visual_judge_receipt.json").is_file() else ""
        wf = {
            "schema_version": "4.0.0", "version": 2, "workflow_id": f"forge-v4-{slug}", "domain_id": dom, "asset_name": a["name"],
            "workspace_dir": str(adir),
            "config": {"board_role": "domain_proof", "rev_era": "rev239_osrs", "creativity": 8, "polygon_tier": "hd_max"},
            "edges": [{"from": "build", "to": "gates"}, {"from": "gates", "to": "tsps_pack"}, {"from": "tsps_pack", "to": "owner_verdict"}],
            "nodes": [
                {"id": "build", "label": "Forge v4.0 Native Build", "kind": "build", "status": "completed", "artifacts": [str(prim)]},
                {"id": "gates", "label": "Deterministic, Crispness & Visual Judge Gates", "kind": "gate", "status": "completed" if gates_ok else "failed", "receipt": gate_receipt},
                {"id": "tsps_pack", "label": "TSPS Package & Live Verify", "kind": "package", "status": "completed" if live.get("ok") is True else "failed",
                 "receipt": {"pack_ok": pack.get("roundtrip_ok") is True and pack.get("tsps_wire_ok") is True, "all_audits_ok": pack.get("all_audits_ok") is True, "live_ok": live.get("ok") is True}},
                {"id": "owner_verdict", "label": "Owner Visual Acceptance (Rule 1)", "kind": "owner_verdict", "status": "pending"},
            ],
            "v3_evidence": {
                "evidence_manifest_sha256": ev_sha, "evidence_manifest_short": ev_sha[:12], "primary_render_png": str(prim),
                "concept_png": str(a["concept_png"]) if a.get("concept_png") and Path(a["concept_png"]).is_file() else None,
                "tsps_live_ok": live.get("ok") is True, "tsps_live_mode": str(live.get("live_mode") or live.get("status") or ""),
                "tsps_live_capture_png": None if dom == "media_showcase" else (str(live.get("capture_png")) if live.get("capture_png") else None),
                "showcase_mp4": str(a["showcase_mp4"]) if a.get("showcase_mp4") else None,
                "honest_notes": a.get("tech_notes", ""), "worse_than_ref_note": worse,
                "not_checked_note": "Owner visual acceptance pending (AGENTS.md Rule 1).",
                "visual_judge_status": rec.get("status"), "visual_judge_tier": rec.get("tier"),
                "total_historical_rejects": rec.get("total_historical_rejects"), "owner_reset_authorization": rec.get("owner_reset_authorization"),
                "escalate_to_owner": bool(rec.get("escalate_to_owner")),
            },
        }
        (adir / "workflow.json").write_text(json.dumps(wf, indent=2), encoding="utf-8")
        row_raw_hist = VJ._inspect_raw_ticketed_history(
            adir, domain_id=dom, sealed_render_shas_total=set(), sealed_render_shas_since_reset=set(), current_render_shas=set()
        )
        rows.append({
            "slug": slug, "domain_id": dom, "seal_status": sealed.get("status"), "tier": rec.get("tier"), "scores": rec.get("scores"),
            "noul": rec.get("noul"), "pairwise_ab": {k: (rec.get("pairwise_ab") or {}).get(k) for k in ("status", "wins", "ties", "losses")} if rec.get("pairwise_ab") else None,
            "parity": parity, "total_historical_rejects": rec.get("total_historical_rejects"), "ledger_rejects": ledger_reject_count(adir),
            "unsealed_prior_iterations": rec.get("unsealed_prior_iterations", 0), "unsealed_prior_rejects": rec.get("unsealed_prior_rejects", 0),
            "diagnostic_judge_calls": row_raw_hist["diagnostic_judge_calls"],
            "cancelled_primary_tickets_count": row_raw_hist["cancelled_primary_tickets_count"],
            "open_unclosed_primary_tickets_count": row_raw_hist["open_unclosed_primary_tickets_count"],
            "live_ok": live.get("ok") is True, "all_gates_pass": gates_ok, "gate_receipt": gate_receipt,
            "owner_hub_ok": v_owner.get("ok") is True, "owner_hub_reason": v_owner.get("reason") or v_owner.get("badge"),
            "strict_ok": v_strict.get("ok") is True, "strict_reason": v_strict.get("reason") or v_strict.get("badge"),
            "threads": [r["thread_id"] for r in runs],
        })
    passing_all_gates = {r["domain_id"] for r in rows if r.get("all_gates_pass") is True}
    bench = {
        "title": title,
        "domains_populated": len(passing),
        "domains_all_gates_pass": len(passing_all_gates),
        "domains_total": 10,
        **(bench_extra or {}),
    }
    (suite / "benchmark-report.json").write_text(json.dumps(bench, indent=2), encoding="utf-8")
    hub_owner = gallery.render_gallery_index(suite, title=f"{title} - Owner Review Hub", enforce_visual_judge=True, allow_owner_direct_calibration=True)
    hub_strict = gallery.render_gallery_index(suite, title=f"{title} - Strict Fail-Closed Calibration Audit Hub",
                                              out_html=suite / "index_strict_failclosed.html", enforce_visual_judge=True, allow_owner_direct_calibration=False)
    summary = {"passing_domains_count": len(passing), "passing_domains": sorted(passing), "rows": rows, "hub_owner": hub_owner, "hub_strict": hub_strict}
    (suite / summary_name).write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    return summary
