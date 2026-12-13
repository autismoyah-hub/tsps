"""Locked 10-domain contract registry and SHA-256 lock verifier."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .paths import DOMAINS_DIR, DOMAINS_LOCK, FORGE_ROOT, PLAYBOOKS_DIR

AUTHORSHIP = (
    "Follow AUTHORSHIP.md. Compare real peers, preserve a concept, test a specific repair and its "
    "risk in a withheld view, then verify the shipped package in play. Continue autonomously. "
    "Owner feedback is optional. Only an actual owner can assign an owner grade. "
    "This supersedes historical sequencing and voting requirements."
)


def _sha256_normalized(path: Path) -> str:
    """Hash UTF-8 text files with LF-normalized line endings so Git CRLF/LF checkouts always match."""
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def compute_domain_lock_rows(domains_dir: Path = DOMAINS_DIR) -> list[str]:
    rows: list[str] = []
    for path in sorted(domains_dir.glob("*.json")):
        digest = _sha256_normalized(path)
        rows.append(f"{digest}  {path.name}")
    return rows


def write_domain_lock(domains_dir: Path = DOMAINS_DIR, lock_path: Path = DOMAINS_LOCK) -> list[str]:
    rows = compute_domain_lock_rows(domains_dir)
    lock_path.write_bytes(("\n".join(rows) + "\n").encode("utf-8"))
    return rows


def verify_domain_lock(domains_dir: Path = DOMAINS_DIR, lock_path: Path = DOMAINS_LOCK) -> dict[str, Any]:
    current = compute_domain_lock_rows(domains_dir)
    if not lock_path.is_file():
        return {"ok": False, "reason": f"Missing domain lock file: {lock_path}", "count": len(current)}
    expected = [line.strip() for line in lock_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    cur_map = {r.split("  ", 1)[1]: r.split("  ", 1)[0] for r in current if "  " in r}
    exp_map = {r.split("  ", 1)[1]: r.split("  ", 1)[0] for r in expected if "  " in r}
    mismatches = []
    for fname in sorted(set(cur_map) | set(exp_map)):
        if cur_map.get(fname) != exp_map.get(fname):
            mismatches.append({"file": fname, "expected": exp_map.get(fname), "actual": cur_map.get(fname)})
    ok = len(mismatches) == 0 and current == expected
    return {
        "ok": ok,
        "count": len(current),
        "lock_path": str(lock_path),
        "mismatches": mismatches,
    }


def workflow_stages(contract, generator):
    """Keep previously authored reconstruction boards on their original stage sequence."""
    if (contract.get("domain_id") == "boss_hd_static" and generator != "native_creature_skin"
            and "legacy_required_stages" in contract):
        return contract["legacy_required_stages"]
    return contract.get("required_stages", [])


def list_domains(domains_dir: Path = DOMAINS_DIR) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for path in sorted(domains_dir.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        out.append(
            {
                "domain_id": data["domain_id"],
                "display_name": data["display_name"],
                "status": data.get("status", "locked_production"),
                "required_stages": data.get("required_stages", []),
                "required_gates": data.get("required_gates", []),
                "allowed_generators": data.get("source_split", {}).get("allowed_generators", []),
                "forbidden_generators": data.get("source_split", {}).get("forbidden_generators", []),
                "default_cost_policy": data.get("default_cost_policy", "included_only_zero_usd"),
                "contract_path": str(path),
            }
        )
    return out


def inspect_domain(domain_id: str, domains_dir: Path = DOMAINS_DIR) -> dict[str, Any]:
    path = domains_dir / f"{domain_id}.json"
    if not path.is_file():
        valid = [p.stem for p in sorted(domains_dir.glob("*.json"))]
        raise KeyError(f"Unknown domain '{domain_id}'. Valid domains: {', '.join(valid)}")
    data = json.loads(path.read_text(encoding="utf-8"))
    data["_contract_path"] = str(path)
    data["_sha256"] = _sha256_normalized(path)
    return data


def read_guide(domain_id: str, max_chars_per_brief: int = 4000, domains_dir: Path = DOMAINS_DIR) -> dict[str, Any]:
    """Return the locked domain contract, self-contained portable playbook, and any local workstation briefs."""
    contract = inspect_domain(domain_id, domains_dir)
    playbook_path = PLAYBOOKS_DIR / f"{domain_id}.md"
    playbook_text = playbook_path.read_text(encoding="utf-8") if playbook_path.is_file() else None
    from .paths import is_strict_isolation
    briefs: list[dict[str, Any]] = []
    strict = is_strict_isolation()
    for raw_path in contract.get("canonical_briefs", []):
        p = Path(raw_path)
        if not p.is_absolute():
            p = FORGE_ROOT / p
        elif strict:
            continue
        if p.is_file():
            text = p.read_text(encoding="utf-8", errors="replace")
            briefs.append(
                {
                    "path": str(p),
                    "exists": True,
                    "length": len(text),
                    "excerpt": text[:max_chars_per_brief],
                    "truncated": len(text) > max_chars_per_brief,
                }
            )
    from .fable_craft import get_fable_craft_info

    review_layouts = {
        "armour_tweak": "card_r17.png layout via compose_armour_review_sheets: full (male 4-view + helm close-up, female 4-view + helm close-up, 1x game-size M/F + walk/run/attack), game, helm, motion, plus 36x32 icons.",
        "weapon_hd": "handsheet.py layout via compose_handsheet: 4 enlarged top tiles (M stand 300/1324, F stand 300, M attack) + 5 game-size bottom tiles + 1x & 4x 36x32 icon on #38332c slot + black silhouette strip + pierce_parts report.",
        "boss_hd_static": "Compare colour, clay and the opposite profile at 1x with same-job peers and the selected concept. Check adjacent players, HUD, click and restore in the client.",
        "object_furniture": "Native arena_view.exe 4 views (front 3/4, side, rear 3/4, top-down) at 1x play size + enlarged beside real same-function peers + 36x32 icon.",
        "room_lair_hd": "Native arena_view.exe all 4 cameras (behind-player, high overview, side, diagonal) with boss in situ beside real raid arenas.",
        "boss_animation_a22": "8-frame contact strips (front 3/4 + side) + 1280x840 @ 25fps H.264 MP4 reels for idle/walk/attack/death playing natively in arena_view.exe.",
        "vfx_spotanim": "8-12 moment progression strips (charge -> projectile -> warning -> impact -> hazard) + playable 1x MP4 video in arena_view.exe.",
        "ui_interface": "1x + 4x/8x 36x32 native icons in 28-slot endgame inventory + live populated custom OSRS HUD composited over 512x334 fixed-mode 548 viewport.",
    }
    return {
        "domain_id": domain_id,
        "display_name": contract["display_name"],
        "authorship": AUTHORSHIP,
        "contract_sha256": contract["_sha256"],
        "source_split": contract["source_split"],
        **({"route_scope": contract["route_scope"]} if "route_scope" in contract else {}),
        "hard_budgets": contract["hard_budgets"],
        "required_stages": contract["required_stages"],
        "required_gates": contract["required_gates"],
        "forbidden_patterns": contract["forbidden_patterns"],
        "render_benchmarks": contract.get("render_benchmarks", []),
        "review_card_layout": review_layouts.get(domain_id),
        "fable_craft_helpers": get_fable_craft_info(),
        "portable_playbook_path": str(playbook_path) if playbook_text else None,
        "portable_playbook": playbook_text,
        "briefs": briefs,
    }
