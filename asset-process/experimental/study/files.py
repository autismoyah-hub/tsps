"""Publish only complete new study folders. Never tidy a shared scratch tree."""
from contextlib import contextmanager
import os
from pathlib import Path
import tempfile

from osrskit import home
from .reviewer import check_space


def fresh(path):
    path = Path(path)
    if path.exists() or path.is_symlink():
        raise FileExistsError(f"Choose a fresh destination. Already exists at {path}")
    if home.shut(path.resolve()):
        raise ValueError(f"Keep the kit read-only. Choose a destination outside the kit at {path}")
    return path


@contextmanager
def packet(path):
    """Prepare a sibling folder and publish it in one rename after all writes succeed."""
    path = fresh(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".study-", dir=path.parent.resolve()) as tmp:
        work = Path(tmp) / "ready"
        work.mkdir()
        yield work
        work.rename(fresh(path))


def save_board(target, image):
    target = fresh(target)
    if target.suffix.lower() != ".png":
        raise ValueError("The output board needs a .png name")
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as out:
        try:
            image.save(out, format="PNG")
        except BaseException:
            out.close()
            target.unlink(missing_ok=True)
            raise


@contextmanager
def native_scratch():
    """Give one native comparison its own overlay. Never call the kit's shared tidy."""
    from osrskit import config
    source = config.path("cache239").resolve()
    override = os.environ.get("OSRSKIT_SCRATCH")
    if override and Path(os.path.expandvars(override)).expanduser().resolve().is_relative_to(source):
        raise ValueError("Set OSRSKIT_SCRATCH outside the game cache")
    root = config.path("scratch").resolve()
    if root.is_relative_to(source) or home.shut(root / "scratch"):
        raise ValueError("Set OSRSKIT_SCRATCH outside the game cache and kit")
    files = [p for p in source.glob("main_file_cache.*") if p.is_file()]
    if not (source / "main_file_cache.dat2").is_file():
        raise ValueError("Point OSRSKIT_CACHE239 at the unpacked local revision 239 cache")
    check_space(root, sum(p.stat().st_size for p in files), starting=True)
    previous_limit = os.environ.get("OSRSKIT_LIMIT")
    with tempfile.TemporaryDirectory(prefix="study-", dir=root) as tmp:
        try:
            os.environ["OSRSKIT_SCRATCH"] = tmp
            os.environ["OSRSKIT_LIMIT"] = "1"
            config.path.cache_clear()
            yield
        finally:
            for name, previous in (("OSRSKIT_SCRATCH", override), ("OSRSKIT_LIMIT", previous_limit)):
                if previous is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = previous
            config.path.cache_clear()
