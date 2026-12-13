"""Creative Concept Ideation, Anti-Trope Linting & Readiness Audit (Forge v4.0).

Uses Antigravity's built-in `image-generator` subagent (included in subscription, `$0.00`
extra API — Rule 7) with real same-function Jagex peer references attached per `AGENTS.md`
Rule 2 (peers are NEVER uploaded to Hugging Face; only the generated original concept PNG
enters HMAC-chained `concept-ledger.jsonl`!).
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from . import paths

BANNED_TROPES = [
    ("purple_gold_halo", r"\b(purple|violet)\b.*\b(gold|golden)\b.*\b(halo|ring)\b"),
    ("generic_glass_bone", r"\bglass[\s-]?bone\b"),
    ("floating_halo_monoculture", r"\bfloating\s+(halo|ring)\s+behind\s+head\b"),
    ("monochrome_ice_clone", r"\b(all[\s-]?ice|monochrome\s+ice|pure\s+frost\s+knight)\b"),
    ("tex59_chest_core_clone", r"\btex[\s_]?59\s+chest\s+core\b"),
]

REQUIRED_BRIEF_FIELDS = (
    "asset_name",
    "domain_id",
    "silhouette_hook",
    "material_families",
    "focal_anatomy_or_craft",
    "peer_references",
)


def lint_concept_brief(brief: dict[str, Any]) -> dict[str, Any]:
    """Enforce creative anti-trope discipline and Rule 2 peer references before spending concept/3D compute."""
    errors: list[str] = []
    warnings: list[str] = []
    for k in REQUIRED_BRIEF_FIELDS:
        if not brief.get(k):
            errors.append(f"Missing required field: {k}")

    mats = brief.get("material_families") or []
    if not (3 <= len(mats) <= 5):
        errors.append(f"material_families must list 3-5 contrasting OSRS material families (got {len(mats)})")
    else:
        for m in mats:
            dl = float(m.get("min_delta_L", 12.0))
            if dl < 12.0:
                errors.append(f"Material {m.get('name', '?')} min_delta_L={dl} < 12.0")

    text_blob = json.dumps(brief, sort_keys=True).lower()
    triggered_tropes: list[str] = []
    for trope_id, pat in BANNED_TROPES:
        if re.search(pat, text_blob):
            triggered_tropes.append(trope_id)
    if triggered_tropes:
        errors.append(f"Banned visual trope(s) detected: {triggered_tropes}")

    peers = brief.get("peer_references") or []
    if len(peers) < 1:
        errors.append("Rule 2 violation: at least 1 real same-function Jagex peer reference is required.")

    return {
        "ok": len(errors) == 0,
        "provider": "image-generator",
        "cost_usd": 0.0,
        "errors": errors,
        "warnings": warnings,
        "triggered_tropes": triggered_tropes,
        "rule6_upload_guard": "Real Jagex peer references stay local for concept inspiration only; NEVER upload them to Hugging Face.",
    }


def ideate_concept(
    brief: dict[str, Any],
    out_dir: str | Path,
) -> dict[str, Any]:
    """Validate a creative concept brief, emit the structured `image-generator` prompt & save `concept_brief.json`."""
    lint = lint_concept_brief(brief)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    mats_desc = "; ".join(
        f"{m['name']} ({m.get('hue_desc', 'neutral')}, value L={m.get('value_band', 'mid')}, dL>={m.get('min_delta_L', 12)})"
        for m in (brief.get("material_families") or [])
    )
    dom_id = str(brief.get("domain_id", "asset")).strip()
    if dom_id in ("boss_hd_static", "boss_animation_a22", "highrev_port"):
        framing = "full-body front A-pose (arms clearly separated from torso/wings, NO weapon in hands for clean 3D sculpt extraction)"
    elif dom_id == "weapon_hd":
        framing = "isolated single weapon shown cleanly upright in crisp hero 3/4 view with clear hilt, grip, guard, and head proportions (NO character holding it)"
    elif dom_id == "armour_tweak":
        framing = "full wearable armour set on a neutral heroic mannequin showing helm front clearly, pauldrons, cuirass, and legs with crisp trim silhouette"
    elif dom_id == "room_lair_hd":
        framing = "elevated isometric 3/4 boss arena composition showing distinct hero landmarks (altar/dais, pillars, braziers, floor inlay, south sightline open)"
    elif dom_id == "vfx_spotanim":
        framing = "single centered magical spell effect burst on clean neutral slate background showing opaque core, outer silhouette rings, and clear contrast"
    else:
        framing = "isolated single hero 3/4 isometric asset resting cleanly on flat ground plane (NO characters, NO A-pose)"
    prompt = (
        f"Original Old School RuneScape (rev-239 modern endgame) {dom_id} concept art: "
        f"{brief.get('asset_name', 'unnamed')}. "
        f"Unforgettable silhouette hook: {brief.get('silhouette_hook', '')}. "
        f"Contrasting OSRS material blocking (zero camo/muddy gradients, crisp forged facet borders): {mats_desc}. "
        f"Focal anatomy/craft: {brief.get('focal_anatomy_or_craft', '')}. "
        f"Clean neutral slate-grey studio background (#5a626b), {framing}, "
        f"crisp silhouette readability at 1x gameplay zoom. "
        f"Strictly inspired in craft quality by attached real OSRS peers ({', '.join(brief.get('peer_references', []))}) while remaining 100% original."
    )
    record = {
        "ok": lint["ok"],
        "provider": "image-generator",
        "cost_usd": 0.0,
        "lint": lint,
        "brief": brief,
        "image_generator_prompt": prompt,
    }
    (out / "concept_brief.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    return record


def audit_concept_readiness(
    concept_png: str | Path,
    brief_json: str | Path,
    *,
    judge_verdict: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Record Pre-3D Concept Readiness Audit (performed by fresh-context Neon before spending 3D compute)."""
    img = Path(concept_png)
    if not img.is_file():
        return {"ok": False, "status": "missing_concept_png", "concept_png": str(img)}
    brief = json.loads(Path(brief_json).read_text(encoding="utf-8")) if Path(brief_json).is_file() else {}
    criteria = [
        "silhouette_hook_clear",
        "material_contrast_3_to_4_families",
        "focal_anatomy_or_craft_crisp",
        "osrs_readability_at_1x",
        "no_banned_tropes",
    ]
    if judge_verdict is None:
        return {
            "ok": None,
            "status": "awaiting_fresh_neon_concept_audit",
            "concept_png": str(img),
            "criteria": criteria,
            "brief_ok": brief.get("ok"),
        }
    passed = all(bool(judge_verdict.get(c, False)) for c in criteria) and bool(judge_verdict.get("ready_for_3d", False))
    receipt = {
        "ok": passed,
        "status": "ready_for_3d" if passed else "regenerate_concept",
        "concept_png": str(img),
        "judge_backend": judge_verdict.get("judge_backend", "antigravity/gemini-4-neon"),
        "criteria": {c: bool(judge_verdict.get(c, False)) for c in criteria},
        "notes": judge_verdict.get("notes", ""),
    }
    (img.parent / "concept_readiness_receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    return receipt
