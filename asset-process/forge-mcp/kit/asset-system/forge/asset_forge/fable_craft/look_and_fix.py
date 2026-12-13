"""Iterative Look-and-Fix & Pre-Build Tournament Ledger (`asset_forge.fable_craft.look_and_fix`).

Prevents MSI Blind v1 failure modes:
  1. Post-hoc fake blockouts (blockout tournament rendered AFTER first build round).
  2. One-shot (<4 rounds) assets with no fresh-context visual fault-finding loop.
  3. Pitfall P9 oscillation/reversals (e.g., darkening then brightening, thinning then
     thickening, or reverting an earlier fix after contradictory judge feedback).
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from PIL import Image, ImageDraw

from ..image_ops import make_contact_sheet

LEDGER_FILENAME = "look_and_fix_ledger.json"

# Opposite-direction edit verbs for Pitfall P9 reversal detection
_OPPOSITE_PAIRS: tuple[tuple[str, str], ...] = (
    ("brighten", "darken"),
    ("lighter", "darker"),
    ("thicken", "thin"),
    ("widen", "narrow"),
    ("raise", "lower"),
    ("taller", "shorter"),
    ("larger", "smaller"),
    ("bigger", "smaller"),
    ("increase", "decrease"),
    ("add", "remove"),
    ("flatten", "round"),
    ("sharpen", "smooth"),
)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_iso(ts: str | None) -> datetime | None:
    if not ts:
        return None
    s = str(ts).strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
        return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9_]+", str(text).lower()))


def detect_reversals(rounds: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Detect Pitfall P9 reversals: later round undoing/flipping a directional edit or repeating an earlier resolved defect."""
    warnings: list[dict[str, Any]] = []
    if len(rounds) < 2:
        return warnings

    for idx in range(1, len(rounds)):
        cur = rounds[idx]
        cur_txt = " ".join([str(cur.get("summary", "")), " ".join(str(x) for x in (cur.get("defects_targeted") or []))])
        cur_toks = _tokens(cur_txt)
        cur_id = str(cur.get("round_id", f"r{idx + 1:02d}"))

        for prev_i in range(idx):
            prev = rounds[prev_i]
            prev_txt = " ".join([str(prev.get("summary", "")), " ".join(str(x) for x in (prev.get("defects_targeted") or []))])
            prev_toks = _tokens(prev_txt)
            prev_id = str(prev.get("round_id", f"r{prev_i + 1:02d}"))

            # Shared anatomical/part noun overlap (excluding generic verbs)
            stop = {"the", "and", "for", "with", "from", "that", "this", "more", "less", "fix", "fixed", "round", "make"}
            shared_nouns = (cur_toks & prev_toks) - stop
            for a, b in _OPPOSITE_PAIRS:
                if ((a in prev_toks and b in cur_toks) or (b in prev_toks and a in cur_toks)) and len(shared_nouns) >= 1:
                    warnings.append(
                        {
                            "type": "pitfall_p9_directional_reversal",
                            "previous_round": prev_id,
                            "current_round": cur_id,
                            "opposite_pair": [a, b],
                            "shared_subject_tokens": sorted(shared_nouns)[:6],
                            "advice": "Pitfall P9 reversal detected: stop stacking edits if judges contradict or reverse an earlier fix.",
                        }
                    )
                    break
    return warnings


def _sync_to_workflow_json(workspace_dir: Path, ledger: dict[str, Any]) -> None:
    wf_p = workspace_dir / "workflow.json"
    if not wf_p.is_file():
        return
    try:
        wf = json.loads(wf_p.read_text(encoding="utf-8"))
        wf["process_log"] = {
            "blockout_tournament": ledger.get("blockout_tournament"),
            "hero_prop_tournament": ledger.get("hero_prop_tournament"),
            "rounds": ledger.get("rounds", []),
            "early_lock_blind_parity": bool(ledger.get("early_lock_blind_parity", False)),
            "early_lock_reason": ledger.get("early_lock_reason"),
            "updated_at": ledger.get("updated_at"),
        }
        wf_p.write_text(json.dumps(wf, indent=2) + "\n", encoding="utf-8")
    except Exception:
        pass


class LookAndFixSession:
    """Structured ledger for pre-build blockout tournaments and numbered `r01..r04+` look-and-fix rounds."""

    def __init__(self, workspace_dir: str | Path) -> None:
        self.workspace = Path(workspace_dir)
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.ledger_path = self.workspace / LEDGER_FILENAME
        if self.ledger_path.is_file():
            self.data: dict[str, Any] = json.loads(self.ledger_path.read_text(encoding="utf-8"))
        else:
            self.data = {
                "schema": "forge_v61_look_and_fix",
                "workspace_dir": str(self.workspace),
                "created_at": utc_now(),
                "updated_at": utc_now(),
                "blockout_tournament": None,
                "rounds": [],
                "early_lock_blind_parity": False,
                "early_lock_reason": None,
            }

    def save(self) -> Path:
        self.data["updated_at"] = utc_now()
        self.ledger_path.write_text(json.dumps(self.data, indent=2) + "\n", encoding="utf-8")
        _sync_to_workflow_json(self.workspace, self.data)
        return self.ledger_path

    def record_blockout_tournament(
        self,
        candidates: Sequence[str],
        blind_votes: Sequence[dict[str, Any]],
        *,
        winner: str,
        judged_at_gameplay_scale: bool = True,
        neutral_or_silhouette_control: bool = True,
        verbatim_non_win_quotes: Sequence[str] | None = None,
        hero_prop_candidates: Sequence[str] | None = None,
        helm_candidates: Sequence[str] | None = None,
        helm_winner: str | None = None,
        real_confirmation: dict[str, Any] | bool | str | None = None,
        concept_reblock: dict[str, Any] | bool | str | None = None,
        floor_first_check: dict[str, Any] | bool | str | None = None,
        timestamp: str | None = None,
    ) -> dict[str, Any]:
        """Record the MANDATORY pre-build blockout tournament BEFORE r01 (Forge v8.0 Goal v6 discipline).

        - `armour_tweak`: 12 set blockouts + separate 12-helm tournament (`helm_candidates`, `helm_winner`).
        - `boss_hd_static` & `weapon_hd`: 12 blockouts + `real_confirmation` + `concept_reblock`.
        - `room_lair_hd`: `>= 6` room blockouts + `hero_prop_candidates` (`>= 6` isolated hero props) + `floor_first_check`.
        """
        distinct = list(dict.fromkeys(str(c).strip() for c in candidates if str(c).strip()))
        ts = timestamp or utc_now()
        entry: dict[str, Any] = {
            "timestamp": ts,
            "candidates": distinct,
            "candidate_count": len(distinct),
            "winner": str(winner),
            "judged_at_gameplay_scale": bool(judged_at_gameplay_scale),
            "neutral_or_silhouette_control": bool(neutral_or_silhouette_control),
            "blind_votes": list(blind_votes),
            "vote_count": len(blind_votes),
            "verbatim_non_win_quotes": list(verbatim_non_win_quotes or []),
        }
        if hero_prop_candidates is not None:
            hp_distinct = list(dict.fromkeys(str(c).strip() for c in hero_prop_candidates if str(c).strip()))
            entry["hero_prop_candidates"] = hp_distinct
            self.data["hero_prop_tournament"] = {
                "timestamp": ts,
                "candidates": hp_distinct,
                "candidate_count": len(hp_distinct),
                "judged_at_gameplay_scale": bool(judged_at_gameplay_scale),
                "blind_votes": list(blind_votes),
            }
        if helm_candidates is not None:
            hc_distinct = list(dict.fromkeys(str(c).strip() for c in helm_candidates if str(c).strip()))
            entry["helm_candidates"] = hc_distinct
            entry["helm_candidate_count"] = len(hc_distinct)
        if helm_winner is not None:
            entry["helm_winner"] = str(helm_winner)
        if real_confirmation is not None:
            entry["real_confirmation"] = real_confirmation
        if concept_reblock is not None:
            entry["concept_reblock"] = concept_reblock
        if floor_first_check is not None:
            entry["floor_first_check"] = floor_first_check
        self.data["blockout_tournament"] = entry
        self.save()
        return entry

    def record_hero_prop_tournament(
        self,
        hero_prop_candidates: Sequence[str],
        blind_votes: Sequence[dict[str, Any]],
        *,
        winner: str | None = None,
        judged_at_gameplay_scale: bool = True,
        timestamp: str | None = None,
    ) -> dict[str, Any]:
        """Record the isolated hero-prop tournament (`>= 6` isolated props judged BEFORE `r01` room assembly)."""
        hp_distinct = list(dict.fromkeys(str(c).strip() for c in hero_prop_candidates if str(c).strip()))
        entry = {
            "timestamp": timestamp or utc_now(),
            "candidates": hp_distinct,
            "candidate_count": len(hp_distinct),
            "winner": str(winner) if winner is not None else (hp_distinct[0] if hp_distinct else None),
            "judged_at_gameplay_scale": bool(judged_at_gameplay_scale),
            "blind_votes": list(blind_votes),
            "vote_count": len(blind_votes),
        }
        self.data["hero_prop_tournament"] = entry
        self.save()
        return entry

    def record_round(
        self,
        round_id: str,
        *,
        summary: str,
        defects_targeted: Sequence[str],
        worst_3_problems_vs_peer: Sequence[str] | None = None,
        blind_critique_quotes: Sequence[str] | None = None,
        pair_votes: Sequence[dict[str, Any]] | None = None,
        before_png: str | Path | None = None,
        after_png: str | Path | None = None,
        make_diff_sheet: bool = True,
        timestamp: str | None = None,
    ) -> dict[str, Any]:
        """Record one iterative build round (`r01`, `r02`, `r03`, `r04`, ...), optional before/after sheet, and P9 check."""
        rid = str(round_id).strip()
        diff_sheet_path: str | None = None
        if make_diff_sheet and before_png and after_png:
            pb, pa = Path(before_png), Path(after_png)
            if pb.is_file() and pa.is_file():
                out_cs = self.workspace / f"diff_{rid}.png"
                cs = make_contact_sheet(
                    [{"path": str(pb), "label": f"BEFORE ({rid})"}, {"path": str(pa), "label": f"AFTER ({rid})"}],
                    out_cs,
                    cols=2,
                    title=f"Look-and-Fix {rid}: {summary[:72]}",
                )
                if cs.get("ok"):
                    diff_sheet_path = str(out_cs)

        rec = {
            "round_id": rid,
            "timestamp": timestamp or utc_now(),
            "summary": str(summary),
            "defects_targeted": [str(x) for x in defects_targeted],
            "worst_3_problems_vs_peer": [str(x) for x in (worst_3_problems_vs_peer or [])],
            "blind_critique_quotes": [str(x) for x in (blind_critique_quotes or [])],
            "pair_votes": list(pair_votes or []),
            "before_png": str(before_png) if before_png else None,
            "after_png": str(after_png) if after_png else None,
            "diff_sheet_png": diff_sheet_path,
        }
        # Replace existing round_id or append in order
        rounds = list(self.data.get("rounds", []))
        existing_idx = next((i for i, r in enumerate(rounds) if r.get("round_id") == rid), None)
        if existing_idx is not None:
            rounds[existing_idx] = rec
        else:
            rounds.append(rec)
        self.data["rounds"] = rounds
        reversals = detect_reversals(rounds)
        self.data["reversals_detected"] = reversals
        self.save()
        return {
            "ok": True,
            "round": rec,
            "total_rounds": len(rounds),
            "pitfall_p9_reversals": reversals,
            "ledger_path": str(self.ledger_path),
        }

    def set_early_lock(self, reason: str, *, blind_parity_verified: bool = True) -> dict[str, Any]:
        """Document an explicit early defect-free lock with blind judge parity (narrow exemption for <4 rounds)."""
        self.data["early_lock_blind_parity"] = bool(blind_parity_verified)
        self.data["early_lock_reason"] = str(reason)
        self.save()
        return {"early_lock_blind_parity": self.data["early_lock_blind_parity"], "reason": self.data["early_lock_reason"]}

    def validate(
        self,
        *,
        require_blockout_tournament: bool = True,
        min_blockout_candidates: int = 6,
        min_rounds: int = 4,
    ) -> dict[str, Any]:
        return validate_process_log(
            self.data,
            require_blockout_tournament=require_blockout_tournament,
            min_blockout_candidates=min_blockout_candidates,
            min_rounds=min_rounds,
        )


def validate_process_log(
    process_log: dict[str, Any] | None,
    *,
    require_blockout_tournament: bool = True,
    min_blockout_candidates: int = 6,
    min_rounds: int = 4,
    require_isolated_hero_prop_tournament: bool = False,
    min_hero_prop_candidates: int = 6,
    require_separate_helm_tournament: bool = False,
    min_helm_candidates: int = 12,
    require_real_flat_confirmation: bool = False,
    require_concept_reblock: bool = False,
    require_floor_first_check: bool = False,
) -> dict[str, Any]:
    """Validate pre-build blockout tournament ordering, Fable Goal v6 pre-build discipline, & multi-round look-and-fix compliance."""
    pl = process_log or {}
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []

    bt = pl.get("blockout_tournament")
    hpt = pl.get("hero_prop_tournament")
    rounds = list(pl.get("rounds") or [])
    early_lock = bool(pl.get("early_lock_blind_parity", False))

    first_round_ts = _parse_iso(rounds[0].get("timestamp")) if rounds else None
    bt_ts = _parse_iso(bt.get("timestamp")) if isinstance(bt, dict) else None

    if require_blockout_tournament:
        if not isinstance(bt, dict):
            errors.append({
                "rule": "process:missing-prebuild-blockout-tournament",
                "message": f"Missing required pre-build blockout_tournament (>= {min_blockout_candidates} distinct blockouts judged at 1x gameplay scale before r01).",
            })
        else:
            cand_count = int(bt.get("candidate_count") or len(bt.get("candidates") or []))
            if cand_count < int(min_blockout_candidates):
                errors.append({
                    "rule": "process:insufficient-blockout-candidates",
                    "message": f"blockout_tournament has {cand_count} distinct blockouts; minimum required is {min_blockout_candidates}.",
                })
            if not bt.get("judged_at_gameplay_scale", False):
                errors.append({
                    "rule": "process:blockout-not-gameplay-scale",
                    "message": "blockout_tournament must be judged at true 1x gameplay scale.",
                })
            if len(bt.get("blind_votes") or []) == 0:
                errors.append({
                    "rule": "process:blockout-missing-blind-votes",
                    "message": "blockout_tournament must record balanced blind pairwise votes (o1/o2).",
                })
            if bt_ts is not None and first_round_ts is not None and bt_ts > first_round_ts:
                errors.append({
                    "rule": "process:post-hoc-blockout-tournament",
                    "message": f"blockout_tournament timestamp ({bt.get('timestamp')}) is AFTER first_build_round ({rounds[0].get('timestamp')}); post-hoc fake blockouts are forbidden!",
                })
            elif bt_ts is None and rounds:
                errors.append({
                    "rule": "process:blockout-missing-timestamp",
                    "message": "blockout_tournament must include a UTC ISO timestamp proving it ran before r01.",
                })

            if require_separate_helm_tournament:
                hc = list(bt.get("helm_candidates") or [])
                hw = str(bt.get("helm_winner") or "").strip()
                if len(set(hc)) < int(min_helm_candidates) or not hw:
                    errors.append({
                        "rule": "process:missing-separate-helm-tournament",
                        "message": (
                            f"armour_tweak requires TWO separate pre-build tournaments: 12 sets + >= {min_helm_candidates} helms "
                            f"logged via helm_candidates & helm_winner (got {len(set(hc))} helms, helm_winner={hw!r})."
                        ),
                    })
            if require_real_flat_confirmation and not bt.get("real_confirmation"):
                errors.append({
                    "rule": "process:missing-real-flat-confirmation",
                    "message": "Fable Goal v6 requires confirming top blockouts against real peers in flat colour & pure-black silhouette (log real_confirmation).",
                })
            if require_concept_reblock and not bt.get("concept_reblock"):
                errors.append({
                    "rule": "process:missing-concept-reblock",
                    "message": "Fable Goal v6 requires re-blocking concept variants in-hand/in-arena BEFORE choosing the final variant (log concept_reblock).",
                })
            if require_floor_first_check and not bt.get("floor_first_check"):
                errors.append({
                    "rule": "process:missing-floor-first-check",
                    "message": "room_lair_hd requires building and judging the patterned floor + plain opposite-hue boss dais FIRST (log floor_first_check).",
                })

    if require_isolated_hero_prop_tournament:
        hp_cands: list[str] = []
        hp_ts = None
        if isinstance(hpt, dict):
            hp_cands = [str(c) for c in (hpt.get("candidates") or []) if str(c).strip()]
            hp_ts = _parse_iso(hpt.get("timestamp"))
        elif isinstance(bt, dict) and bt.get("hero_prop_candidates"):
            hp_cands = [str(c) for c in (bt.get("hero_prop_candidates") or []) if str(c).strip()]
            hp_ts = bt_ts
        if not hp_cands:
            errors.append({
                "rule": "process:missing-isolated-hero-prop-tournament",
                "message": (
                    f"room_lair_hd requires an isolated hero-prop tournament (>= {min_hero_prop_candidates} distinct hero props "
                    "judged singly BEFORE room assembly r01, via forge_record_blockout_tournament(..., hero_prop_candidates=[...]) "
                    "or process_log.hero_prop_tournament)."
                ),
            })
        elif len(set(hp_cands)) < int(min_hero_prop_candidates):
            errors.append({
                "rule": "process:insufficient-hero-prop-candidates",
                "message": f"Isolated hero-prop tournament has {len(set(hp_cands))} distinct prop(s); minimum required is {min_hero_prop_candidates}.",
            })
        if hp_ts is not None and first_round_ts is not None and hp_ts > first_round_ts:
            errors.append({
                "rule": "process:post-hoc-hero-prop-tournament",
                "message": "Isolated hero-prop tournament timestamp is AFTER first room assembly round r01; craft and judge hero props singly BEFORE room assembly!",
            })

    if int(min_rounds) > 0:
        if len(rounds) < int(min_rounds) and not early_lock:
            errors.append({
                "rule": "process:insufficient-look-and-fix-rounds",
                "message": f"Only {len(rounds)} iterative build round(s) logged; minimum required is {min_rounds} (`r01..r{min_rounds:02d}+`) with visual fault-finding critiques (or explicit early_lock_blind_parity exemption).",
            })
        # Verify rounds carry critiques / defect notes
        missing_crit = [str(r.get("round_id", "?")) for r in rounds if not (r.get("defects_targeted") or r.get("worst_3_problems_vs_peer") or r.get("blind_critique_quotes"))]
        if missing_crit and len(rounds) > 0:
            warnings.append({
                "rule": "process:rounds-missing-fault-critique",
                "message": f"Rounds {missing_crit} have no recorded defects_targeted or blind worst-3 fault-finding critiques.",
            })

    reversals = detect_reversals(rounds)
    for rev in reversals:
        warnings.append({
            "rule": "process:pitfall-p9-reversal",
            "message": f"Possible Pitfall P9 reversal between {rev['previous_round']} and {rev['current_round']} ({rev['opposite_pair']} on {rev['shared_subject_tokens']}).",
        })

    return {
        "ok": len(errors) == 0,
        "round_count": len(rounds),
        "has_blockout_tournament": isinstance(bt, dict),
        "early_lock_blind_parity": early_lock,
        "errors": errors,
        "warnings": warnings,
        "pitfall_p9_reversals": reversals,
    }
