"""Launch an isolated kit command. Recheck the work volume before each cache file."""
import os
from pathlib import Path
import runpy
import shutil
import sys

GIB = 1 << 30
HEADROOM = 25 * GIB + 128 * (1 << 20)


def check_space(root, amount, *, starting=False):
    need = HEADROOM + amount
    if starting:
        need = max(30 * GIB, need)
    if shutil.disk_usage(root).free < need:
        raise ValueError(f"Native review needs {need/GIB:.2f} GiB free on its scratch volume. "
                         "Set OSRSKIT_SCRATCH to a different volume.")


def before_copy(root, event, args):
    # This kit copies main_file_cache.* with shutil. Check before the destination opens.
    if event != "shutil.copyfile":
        return
    source, destination = map(Path, args)
    if source.name.startswith("main_file_cache.") and destination.resolve().is_relative_to(root):
        check_space(root, source.stat().st_size)


def launch():
    from importlib.util import find_spec
    if any(find_spec(name) is None for name in ("numpy", "scipy", "PIL")):
        raise SystemExit("Run the experimental doctor with the same interpreter before native review")
    root = Path(os.environ["OSRSKIT_SCRATCH"]).resolve()
    if not root.is_dir() or not root.name.startswith("study-"):
        raise SystemExit("Start native reviews through experimental/run.py")
    kit = Path(__file__).resolve().parents[2] / "kit"
    # The hook lives only for the duration of this child, including any subsequent overlays.
    sys.addaudithook(lambda event, args: before_copy(root, event, args))
    try:
        runpy.run_path(str(kit / "osrs.py"), run_name="__main__")
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Native review stopped: {exc}") from exc


if __name__ == "__main__":
    launch()
