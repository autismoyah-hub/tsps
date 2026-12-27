"""Entry point for optional asset methods. Run from a private work folder."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
KIT = HERE.parent / "kit"
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(KIT)]
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")


# Keep review calls separate from building, installing, exporting and shared cleanup.
REVIEW = {
    "board": (), "check": (), "pair": (), "motion": (), "head": (), "pet": (),
    "gear": ("board", "motion", "check", "icon"),
    "scenery": ("look", "check", "ensemble"),
    "effect": ("check", "film"),
    "ui": ("draw", "board", "check"),
    "encounter": ("check",),
}


def review(tool, args):
    from osrskit import home
    from study.files import native_scratch
    options = REVIEW[tool]
    if options and (not args or args[0] not in options):
        raise ValueError(f"Use native {tool} with one of {', '.join(options)}")
    inputs = args[1:] if options else args
    if not inputs or inputs[0].startswith("-"):
        raise ValueError("Give the study folder before any native review options")
    if home.shut(Path.cwd() / "out"):
        raise ValueError("Run native review from your own work folder outside the kit")
    # A protected input can redirect the evidence itself into temporary scratch.
    primary = Path(inputs[0]).resolve()
    if home.shut(primary / "review.png"):
        raise ValueError("Copy the review input to your private work folder first")
    with native_scratch():
        return subprocess.run([sys.executable, str(HERE / "study" / "reviewer.py"), tool, *args]).returncode


def positive(value):
    n = float(value)
    if not math.isfinite(n) or n <= 0:
        raise argparse.ArgumentTypeError("give a finite positive height in game units")
    return n


def footprint(value):
    n = int(value)
    if n < 1:
        raise argparse.ArgumentTypeError("give a positive tile count")
    return n


class Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, allow_abbrev=False, **kwargs)


def parser():
    p = Parser(description=__doc__)
    cmds = p.add_subparsers(dest="command", required=True)
    cmds.add_parser("doctor", help="report local capabilities without rendering")
    cmds.add_parser("test", help="run the original fixtures without using a game cache")
    sample = cmds.add_parser("demo", help="make an offline example in a new folder")
    sample.add_argument("out")
    native = cmds.add_parser("native", help="run a kit review in private temporary scratch")
    native.add_argument("tool", choices=list(REVIEW), help="use the standard kit argument order")
    native.add_argument("args", nargs=argparse.REMAINDER, help="kit arguments in their usual order")
    sheets = cmds.add_parser("sheet", help="design selection, maker handoff and review")
    actions = sheets.add_subparsers(dest="action", required=True)

    refs = actions.add_parser("refs", help="private local NPC reference board, up to 72 IDs")
    refs.add_argument("out", help="new .png")
    refs.add_argument("ids", nargs="+", type=int)

    candidates = actions.add_parser("candidates", help="shortlist original designs at 35 and 90 degrees")
    candidates.add_argument("out", help="new .png")
    candidates.add_argument("sources", nargs="+", help="painted GLB, model.bin or local asset folder")
    brief = actions.add_parser("brief", help="make sheet.png, above.png and BRIEF.md")
    brief.add_argument("source", help="painted GLB, model.bin or local asset folder")
    brief.add_argument("out", help="new maker folder")
    brief.add_argument("--high", type=positive, help="game height, required for GLB")
    brief.add_argument("--size", type=footprint, default=2, help="tile footprint, default 2")
    mode = brief.add_mutually_exclusive_group()
    mode.add_argument("--sheet-only", action="store_true", help="three-file handoff (default)")
    mode.add_argument("--full", action="store_true", help="also give measurements template and camera data")
    for action in (candidates, brief):
        action.add_argument("--turn", type=float, default=0, help="yaw correction in degrees")

    inspect = actions.add_parser("inspect", help="check the saved, unrigged body against the brief")
    inspect.add_argument("folder")
    inspect.add_argument("--high", type=positive, help="expected in-game height, tolerance one unit")
    inspect.add_argument("--size", type=footprint, help="expected tile footprint")

    compare = actions.add_parser("compare", help="private blind comparison in the native client")
    compare.add_argument("out", help="new review folder")
    compare.add_argument("first")
    compare.add_argument("second")
    return p


def doctor():
    from importlib.metadata import version, PackageNotFoundError
    print("Python", sys.version.split()[0])
    missing = []
    for package in ("numpy", "scipy", "Pillow", "trimesh"):
        try:
            print(package, version(package))
        except PackageNotFoundError:
            print(package, "missing")
            missing.append(package)
    if missing:
        raise ValueError("Install dependencies with this interpreter and kit/requirements.txt")
    import trimesh
    from PIL import features
    from osrskit import config, sheet
    if not callable(getattr(trimesh, "load_scene", None)):
        raise ValueError("Upgrade trimesh for load_scene or use requirements-tested.txt with Python 3.13")
    print("Embedded WebP supported", features.check("webp"))
    cache, client = config.maybe("cache239"), config.maybe("client")
    print("Offline studies available")
    print("Local 239 cache configured", bool(cache and (cache/"main_file_cache.dat2").is_file()))
    print("Native renderer present", bool(client and client.is_file() and os.name == "nt"))
    print("For native review also run the kit doctor and a real comparison.")


def main(argv=None):
    args = parser().parse_args(argv)
    if not (KIT / "osrskit" / "sheet.py").is_file():
        raise ValueError("Keep experimental/ beside kit/ in an asset-process checkout")
    if args.command == "doctor":
        return doctor()
    if args.command == "test":
        import unittest
        suite = unittest.defaultTestLoader.discover(str(HERE / "tests"))
        if not suite.countTestCases():
            raise ValueError("No experimental tests found")
        return int(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
    if args.command == "demo":
        from study.demo import demo
        return demo(args.out)
    if args.command == "native":
        return review(args.tool, args.args)
    from study import brief
    if args.action == "refs":
        return brief.refs(args.ids, args.out)
    if args.action == "candidates":
        return brief.candidates(args.sources, args.out, args.turn)
    if args.action == "brief":
        return brief.brief(args.source, args.out, args.high, args.size, args.turn, sheet_only=not args.full)
    if args.action == "inspect":
        from study.source import inspect
        data = inspect(args.folder, height=args.high, size=args.size)
        print(json.dumps(data, indent=2))
        return int(bool(data["issues"]))
    if args.action == "compare":
        from study.compare import compare
        return compare(args.out, [args.first, args.second])


if __name__ == "__main__":
    try:
        if (KIT / "osrskit" / "home.py").is_file():
            from osrskit import home
            home.guard()
        raise SystemExit(main())
    except ImportError as exc:
        raise SystemExit(f"{exc}. Use Python 3.11+ with kit/requirements.txt installed.") from exc
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"Study stopped: {exc}") from exc
