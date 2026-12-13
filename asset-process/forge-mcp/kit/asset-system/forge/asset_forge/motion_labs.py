"""Select a native pose reader from the installation's explicit list, never from asset data."""
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import tempfile

from . import paths


def configured():
    """Return the existing primary, then absolute paths explicitly trusted by the host."""
    primary = paths.get_w1b_lab_exe()
    options = [("primary", Path(primary))] if primary else []
    for n, raw in enumerate(os.environ.get("OSRS_W1B_TRACK_LABS", "").split(os.pathsep)):
        if raw.strip():
            options.append((f"alternate-{n+1}", Path(raw.strip())))
    return options


def capabilities():
    # Discovery must not run a lab or import any numerical libraries.
    entries = configured()
    return dict(status="untested" if entries else "unconfigured",
                entries=[name for name, _ in entries],
                next="Try find_held_references with probe_tracking true or an armour seam study. "
                     "Set OSRS_W1B_TRACK_LABS to trusted absolute executable paths if the viewer lacks poses.")


def _digest(path):
    with path.open("rb") as stream:
        h = sha256()
        for block in iter(lambda: stream.read(1024*1024), b""):
            h.update(block)
        return h.hexdigest()


def select(cache, entries, sequence):
    """Demand a real geometry sample on each fit. Cross-check alternate pixels with the primary."""
    from .armour_seams import _capture
    import numpy as np

    if len(entries) != 2:
        raise ValueError("Need exactly two actor entries")
    choices = configured()
    record = dict(status="unconfigured" if not choices else "unverified",
                  sequence=sequence, frame=0, fits=[], attempts=[])
    seen = set()
    primary = next((p for key,p in choices if key == "primary"), None)
    if primary is None and choices:
        record.update(status="unverified", issue="missing_primary",
                      next="Set OSRS_W1B_LAB_EXE to the trusted viewer before testing alternates.")
        return None, record
    reference = {}
    for name, path in choices:
        attempt = dict(source=name, fits=[])
        record["attempts"].append(attempt)
        if name != "primary" and not path.is_absolute():
            attempt["issue"] = "absolute_path_required"
            continue
        try:
            path = path.resolve(strict=True)
            if not path.is_file():
                raise ValueError("Need a native executable")
            digest = _digest(path)
            attempt["lab_sha256"] = digest
            if digest in seen:
                attempt["issue"] = "duplicate_binary"
                continue
            seen.add(digest)
            if name == "primary":
                record["primary_sha256"] = digest
            with tempfile.TemporaryDirectory() as tmp:
                for gender, fit in enumerate(("male_fit","female_fit")):
                    entry = entries[gender]
                    sample = Path(tmp) / fit
                    sample.mkdir()
                    rows, image = _capture(path, cache, sample, entry, gender, 300,
                                           sequence=sequence, count=1, track=True)
                    if len(rows) != 1 or rows[0][0] != 0:
                        raise ValueError("Expected only native frame zero")
                    _, _, vertices, tris = rows[0]
                    if (vertices.ndim != 2 or vertices.shape[1] != 3 or not len(vertices)
                            or not np.isfinite(vertices).all() or tris.ndim != 2 or tris.shape[1] != 3
                            or not np.issubdtype(tris.dtype, np.integer) or not len(tris)
                            or tris.min() < 0 or tris.max() >= len(vertices)):
                        raise ValueError("Invalid posed geometry")
                    if image.convert("RGB").getcolors(1) is not None:
                        raise ValueError("Empty actor probe")
                    if name != "primary":
                        if gender not in reference:
                            control = sample / "original"
                            control.mkdir()
                            _, original = _capture(primary, cache, control, entry, gender, 300,
                                                   sequence=sequence, count=1, track=False)
                            reference[gender] = sha256(original.convert("RGB").tobytes()).hexdigest()
                        pixels = sha256(image.convert("RGB").tobytes()).hexdigest()
                        if reference[gender] != pixels:
                            attempt["issue"] = "different_actor_pixels"
                            raise ValueError("Renderer differs from the configured primary")
                        attempt.setdefault("matched_actor_pixels", {})[fit] = pixels
                    attempt["fits"].append(fit)
            if _digest(path) != digest:
                raise ValueError("Lab changed during capture")
        except (OSError, RuntimeError, ValueError, IndexError, subprocess.SubprocessError) as exc:
            attempt.setdefault("issue", type(exc).__name__)
            record["fits"] = list(attempt["fits"])
            continue
        record.update(status="sampled", source=name, lab_sha256=digest, fits=list(attempt["fits"]),
                      scope="One native frame on both fits. Any alternate was compared with the "
                            "primary on both fits. Sample agreement does not establish full motion.")
        return path, record
    record["next"] = ("Keep the original viewer for stills. Set OSRS_W1B_TRACK_LABS to a trusted "
                      "absolute path for a compatible ECLIPSE_TRACK build. Recheck both fits.")
    if record["attempts"]:
        record["issue"] = record["attempts"][0]["issue"]
    return None, record


def require(cache, entries, sequence):
    lab, report = select(cache, entries, sequence)
    if not lab:
        issues = ", ".join(r["source"]+" "+r["issue"] for r in report["attempts"])
        raise RuntimeError(f"Cannot verify native pose output ({issues or 'no lab'}). {report['next']}")
    return lab, report


def check_identity(lab, report):
    if _digest(lab) != report["lab_sha256"]:
        raise RuntimeError("Motion lab changed during the study. Repeat the capture.")
