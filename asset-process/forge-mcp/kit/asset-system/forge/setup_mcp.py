#!/usr/bin/env python3
"""Zero-Context Cross-Platform MCP Installer for OSRS Asset Forge v5.0 (78 Tools).

One command on Windows, macOS, or Linux registers `osrs_asset_forge` cleanly in Codex,
Claude Code, and/or prints a portable JSON snippet for Cursor / Antigravity / any MCP client.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import sys
from pathlib import Path

FORGE_ROOT = Path(__file__).resolve().parent


def launcher_path() -> str:
    if platform.system() == "Windows":
        return str((FORGE_ROOT / "mcp" / "run.cmd").resolve())
    p = (FORGE_ROOT / "mcp" / "run.sh").resolve()
    try:
        os.chmod(p, 0o755)
    except OSError:
        pass
    return str(p)


def register_codex(cmd: str) -> str:
    cfg = Path.home() / ".codex" / "config.toml"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    txt = cfg.read_text(encoding="utf-8") if cfg.is_file() else ""
    if "[mcp_servers.osrs_asset_forge]" in txt:
        return f"Already registered in {cfg}"
    block = f"\n\n[mcp_servers.osrs_asset_forge]\ncommand = '{cmd}'\nargs = []\n"
    cfg.write_text(txt.rstrip() + block, encoding="utf-8")
    return f"Registered in {cfg}"


def register_claude(cmd: str) -> str:
    cfg = Path.home() / ".claude.json"
    data = json.loads(cfg.read_text(encoding="utf-8")) if cfg.is_file() else {}
    data.setdefault("mcpServers", {})["osrs-asset-forge"] = {
        "type": "stdio",
        "command": cmd,
        "args": [],
        "env": {},
    }
    cfg.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return f"Registered in {cfg}"


def main() -> int:
    ap = argparse.ArgumentParser(description="Install/verify OSRS Asset Forge v2.0 local MCP server on any computer.")
    ap.add_argument("--codex", action="store_true", help="Register in ~/.codex/config.toml")
    ap.add_argument("--claude", action="store_true", help="Register in ~/.claude.json")
    ap.add_argument("--all", action="store_true", help="Register in all detected clients (Codex + Claude)")
    args = ap.parse_args()

    cmd = launcher_path()
    out: dict[str, object] = {"launcher": cmd, "actions": []}
    if args.all or args.codex:
        out["actions"].append(register_codex(cmd))
    if args.all or args.claude:
        out["actions"].append(register_claude(cmd))
    if not (args.all or args.codex or args.claude):
        out["snippet"] = {
            "mcpServers": {
                "osrs-asset-forge": {"type": "stdio", "command": cmd, "args": []}
            }
        }
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
