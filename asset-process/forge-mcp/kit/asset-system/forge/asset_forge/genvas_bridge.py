"""Optional Genvas Desktop 1.4.4 detector & BYOK guardrail bridge.

Inspects whether Genvas Desktop (`https://github.com/deeflect/genvas`, `genvas-1.4.4.mcpb`)
is installed locally. Strictly enforces Standing Rule 5: paid BYOK calls are NEVER invoked
without explicit owner authorization and prior dry-run pricing (`estimate`).
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any


def find_genvas_mcp_runner(override: str | None = None) -> Path | None:
    candidates: list[Path] = []
    if override and override.strip():
        candidates.append(Path(override.strip()))
    env_override = os.environ.get("GENVAS_MCP_PATH", "").strip()
    if env_override:
        candidates.append(Path(env_override))
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        candidates.append(Path(local_app) / "Genvas" / "resources" / "server" / "mcp" / "run.cmd")
    candidates.extend(
        [
            Path("/Applications/Genvas.app/Contents/Resources/server/mcp/run"),
            Path.home() / "Applications" / "Genvas.app" / "Contents" / "Resources" / "server" / "mcp" / "run",
            Path("/usr/lib/Genvas/resources/server/mcp/run"),
            Path("/opt/Genvas/resources/server/mcp/run"),
        ]
    )
    for c in candidates:
        if c.is_file():
            return c
    return None


def genvas_status(mcpb_path: str | Path = r"C:\temp\genvas-1.4.4.mcpb") -> dict[str, Any]:
    runner = find_genvas_mcp_runner()
    mcpb = Path(mcpb_path)
    return {
        "mcpb_bundle_present": mcpb.is_file(),
        "mcpb_path": str(mcpb),
        "desktop_app_installed": runner is not None,
        "mcp_runner_path": str(runner) if runner else None,
        "policy": "opt_in_byok_only_requires_owner_auth_and_dry_run_estimate",
        "cache_privacy_rule": "NEVER upload game-cache renders or raw meshes to third-party BYOK services outside approved method.",
    }
