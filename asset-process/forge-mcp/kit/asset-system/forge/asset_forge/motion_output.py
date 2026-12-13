"""Publish completed motion captures without replacing an existing study."""
from pathlib import Path
import time


def publish(source, target):
    # A freshly written frame can still be open on Windows.
    target = Path(target)
    for attempt in range(6):
        if target.exists() or target.is_symlink():
            raise FileExistsError(f"Use a fresh output path: {target}")
        try:
            source.rename(target)
            return
        except PermissionError as exc:
            if (getattr(exc, "winerror", None) not in (5, 32)
                    or attempt == 5 or target.exists() or target.is_symlink()):
                raise
            time.sleep(0.05 * 2**attempt)
