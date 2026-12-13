"""Check the frozen distribution, exercise it offline or print local MCP settings."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
KIT = ROOT / "kit"
FORGE = KIT / "asset-system" / "forge"
PIN = "4ad16704bd92ce5e5ccaf7e96acdf836935d984e1d86eab836e58d368bd4404b"


def verify():
    manifest = (KIT / "handoff.json").read_bytes()
    if hashlib.sha256(manifest).hexdigest() != PIN:
        raise SystemExit("Changed handoff.json. Check Git line endings and the checkout.")
    index = json.loads(manifest)
    files = index["files"]
    actual = {p.relative_to(KIT).as_posix() for p in KIT.rglob("*") if p.is_file()}
    problems = sorted(actual ^ (set(files) | {"handoff.json"}))
    for name, expected in files.items():
        path = KIT / name
        if name in actual and (path.is_symlink() or not path.resolve().is_relative_to(KIT)
                               or hashlib.sha256(path.read_bytes()).hexdigest() != expected):
            problems.append(name)
    if problems:
        raise SystemExit("Missing, changed or extra files in kit/\n" + "\n".join(problems))
    return f"{index['revision']} verified ({len(files)} files + manifest)"


def config(kind):
    name = "osrs_asset_forge"
    command = sys.executable
    args = ["-I", "-B", str(FORGE / "mcp" / "server.py")]
    env = {"OSRS_FORGE_STRICT_ISOLATION": "1",
           "OSRS_FXPACK_PY": str(KIT / "asset-system/builds/research-effects2/fxpack.py")}
    if kind == "json":
        print(json.dumps({"mcpServers": {name: dict(command=command, args=args, env=env)}},
                         indent=2, ensure_ascii=False))
    else:
        quote = lambda x: json.dumps(x, ensure_ascii=False)
        print(f"[mcp_servers.{name}]\ncommand = {quote(command)}\nargs = {quote(args)}")
        print(f"\n[mcp_servers.{name}.env]")
        for key, value in env.items():
            print(f"{key} = {quote(value)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--config", choices=("toml", "json"), help="print settings without editing your client")
    mode.add_argument("--replay", action="store_true", help="also exercise creature, room and motion workflows")
    mode.add_argument("--hashes", action="store_true", help="only verify bytes")
    args = parser.parse_args()
    result = verify()
    if args.config:
        config(args.config)
        return
    print(result, flush=True)
    if args.hashes:
        return
    scripts = ["smoke.py"]
    if args.replay:
        scripts.extend(["replay_creature.py", "room_replay.py", "replay_motion.py"])
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHON", "OSRS_"))}
    env["OSRS_FORGE_STRICT_ISOLATION"] = "1"
    for script in scripts:
        with tempfile.TemporaryDirectory(prefix="forge check ") as temp:
            print(f"Running {script}", flush=True)
            subprocess.run([sys.executable, "-I", "-B", str(FORGE / script)],
                           env=env, cwd=temp, check=True)
    print(verify())


if __name__ == "__main__":
    main()
