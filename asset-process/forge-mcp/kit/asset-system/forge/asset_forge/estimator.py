"""Dry-run Cost & TSPS Wire-Budget Estimator (inspired by Genvas `estimate`).

Computes BEFORE execution:
1. Estimated USD spend per node and total (Standing Rule 5: $0.00 default for included tools).
2. Estimated TSPS packet bytes per part (safe <= 60,000 B, hard cap 65,535 B) and share of the
   4 MiB (4,194,304 B) TSPS login burst ceiling.
3. Optional exact packet measurement when actual `.bin` artifacts already exist on disk.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from .osrs_codec import measure_tsps_budget
from .paths import best_python, get_teacher_fable_root

TSPS_PACKET_SAFE = 60_000
TSPS_PACKET_HARD = 65_535
TSPS_LOGIN_BURST_CAP = 4_194_304

# Conservative reference USD estimates for optional BYOK/paid providers (included tools = $0.00)
PROVIDER_UNIT_USD: dict[str, float] = {
    "local_included": 0.0,
    "image_generator_subagent": 0.0,
    "image-generator": 0.0,
    "codex_astra_imagegen": 0.0,
    "included_image_gen": 0.0,
    "hf_pro_zerogpu_trellis2": 0.0,
    "blender_5_2_headless": 0.0,
    "arena_view_native": 0.0,
    "forge_gates": 0.0,
    "owner_manual": 0.0,
    "openai_api": 0.08,          # e.g., gpt-image-2 / 2.5 Flare high quality image
    "gemini_api_paid": 0.04,
    "hf_paid_gpu": 0.25,
    "elevenlabs_api": 0.05,
    "fal_api": 0.10,
    "genvas_byok": 0.10,
}

# Empirically calibrated compressed TSPS packet bytes per triangle (~5.6 B/tri static, ~6.4 B/tri A22)
BYTES_PER_TRI_STATIC = 5.6
BYTES_PER_TRI_RIGGED = 6.4
BYTES_PER_A22_SEQ_ROUTE2 = 64_000  # ~319 KB / 5 seqs measured on Raids IV Route 2


def measure_bin_packet_bytes(bin_paths: list[Path], *, room: bool = False) -> dict[str, Any] | None:
    """Measure exact TSPS packet bytes — works standalone on any machine AND uses workstation tsps_budget.py if present."""
    existing = [p for p in bin_paths if p.is_file()]
    if not existing:
        return None
    tf = get_teacher_fable_root()
    tsps_py = (tf / "tools" / "tsps_budget.py") if tf else None
    if tsps_py and tsps_py.is_file():
        cmd = [best_python(), "-I", "-B", str(tsps_py), "--json"]
        if room:
            cmd.append("--room")
        cmd.extend(str(p) for p in existing)
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        raw = (proc.stdout or "").strip()
        if raw:
            try:
                parsed = json.loads(raw)
                return {"exit_code": proc.returncode, "engine": "workstation_tsps_budget", "data": parsed}
            except json.JSONDecodeError:
                pass
    # Zero-context pure-Python fallback (byte-identical gzip + JS5 packet framing)
    portable = measure_tsps_budget(existing, room=room)
    return {
        "exit_code": 0 if portable.get("ok") else 1,
        "engine": "standalone_portable",
        "data": portable,
    }


def estimate_workflow(wf: dict[str, Any], existing_bins: list[str | Path] | None = None) -> dict[str, Any]:
    cfg = wf.get("config", {})
    allow_paid = bool(cfg.get("allow_paid_byok", False))
    spend_cap_usd = float(cfg.get("spend_cap_usd", 0.0))

    node_costs: list[dict[str, Any]] = []
    total_usd = 0.0
    blocked_paid_nodes: list[str] = []

    for n in wf.get("nodes", []):
        provider = n.get("provider", "local_included")
        unit = float(n.get("params", {}).get("estimated_usd", PROVIDER_UNIT_USD.get(provider, 0.0)))
        count = int(n.get("params", {}).get("units", 1))
        cost = round(unit * count, 4)
        total_usd = round(total_usd + cost, 4)
        if cost > 0.0 and not allow_paid:
            blocked_paid_nodes.append(n["id"])
        node_costs.append(
            {
                "node_id": n["id"],
                "stage": n.get("stage"),
                "provider": provider,
                "estimated_usd": cost,
                "included_free": cost == 0.0,
            }
        )

    parts = int(cfg.get("planned_parts", 1))
    tris_per_part = int(cfg.get("planned_tris_per_part", 4000))
    seqs = int(cfg.get("planned_sequences", 0))
    bpt = BYTES_PER_TRI_RIGGED if seqs > 0 else BYTES_PER_TRI_STATIC
    est_part_bytes = int(round(tris_per_part * bpt))
    est_model_total_bytes = est_part_bytes * max(parts, 1)
    est_anim_bytes = seqs * BYTES_PER_A22_SEQ_ROUTE2
    est_login_bytes = est_model_total_bytes + est_anim_bytes
    est_login_pct = round(100.0 * est_login_bytes / TSPS_LOGIN_BURST_CAP, 2)

    if est_part_bytes <= TSPS_PACKET_SAFE:
        packet_band = "SAFE"
    elif est_part_bytes <= TSPS_PACKET_HARD:
        packet_band = "TIGHT"
    else:
        packet_band = "REFUSED"

    measured = None
    if existing_bins:
        measured = measure_bin_packet_bytes(
            [Path(p) for p in existing_bins],
            room=(wf.get("domain_id") == "room_lair_hd"),
        )

    return {
        "workflow_id": wf.get("workflow_id"),
        "domain_id": wf.get("domain_id"),
        "pricing": {
            "total_estimated_usd": total_usd,
            "spend_cap_usd": spend_cap_usd,
            "allow_paid_byok": allow_paid,
            "policy_ok": len(blocked_paid_nodes) == 0 and total_usd <= spend_cap_usd + 1e-9,
            "exceeds_spend_cap": total_usd > spend_cap_usd + 1e-9,
            "blocked_paid_nodes": blocked_paid_nodes,
            "per_node": node_costs,
        },
        "tsps_wire_estimate": {
            "planned_parts": parts,
            "planned_tris_per_part": tris_per_part,
            "planned_sequences": seqs,
            "estimated_bytes_per_part": est_part_bytes,
            "packet_band": packet_band,
            "safe_cap_bytes": TSPS_PACKET_SAFE,
            "hard_cap_bytes": TSPS_PACKET_HARD,
            "estimated_login_burst_bytes": est_login_bytes,
            "estimated_login_burst_pct": est_login_pct,
            "login_burst_cap_bytes": TSPS_LOGIN_BURST_CAP,
        },
        "tsps_measured_bins": measured,
    }
