"""Compile scenery from the same labelled parts in two positions of a hinge."""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import tempfile
import time

import numpy as np
from PIL import Image

from .armour_build import _loft
from .boss_surfaces import _surface
from .fable_craft.mesh_kit import pack_hsl
from .object_carving import carve_relief
from .osrs_codec import decode_model, encode_model
from .profiles import resolve_profile


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _sections(part, level):
    if "carving" in part:
        if set(part) - {"name", "group", "flat", "carving"}:
            raise ValueError("Carving includes its own geometry and paint. Remove other surface fields")
        return carve_relief(part["carving"])
    if "sections" not in part:
        return _surface(part, level)
    if any(s in part for s in ("rim", "sweep", "panel")):
        raise ValueError("Choose one surface type")
    n = len(part["sections"])
    v, f, roles, _ = _loft(dict(part, skin=[0]*n))
    if "caps" in part:
        m = len(part["sections"][0])
        low, high = part["caps"]
        roles[-2*m:] = [low]*m + [high]*m
    return v, f, roles


def _state(spec, palette, level, budget, tiles, opened):
    y, z = spec["pivot"]
    deg = spec["angle"]
    if any(type(v) not in (int, float) or not math.isfinite(v) for v in (y, z, deg)) or not 0 < deg <= 150:
        raise ValueError("Give pivot [depth, height] and opening angle (0, 150] in degrees")
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    vertices, faces, colors, shading, tags = [], [], [], [], {}
    for part in spec["parts"]:
        name, group = part["name"], part["group"]
        if (not isinstance(name, str) or not name.strip() or name in tags
                or group not in ("base", "lid", "inside") or type(part["flat"]) is not bool):
            raise ValueError("Give each solid a unique name, a base/lid/inside group and a flat shading flag")
        if not opened and group == "inside":
            continue
        try:
            raw, f, roles = _sections(part, level)
            v = np.asarray(raw, dtype=float)
            if opened and group == "lid":
                dy, dz = v[:, 1]-y, v[:, 2]-z
                v[:, 1], v[:, 2] = y+c*dy+s*dz, z-s*dy+c*dz
            if not np.isfinite(v).all() or np.abs(v).max() > 4095:
                raise ValueError("Invalid solid coordinates")
            posed = v
            v = np.rint(v).astype(int)
            if np.any(np.abs(v[:, :2]) > np.array(tiles)*64) or np.min(v[:, 2]) < 0:
                raise ValueError("Surface leaves the footprint or goes underground")
            a, b, d = v[f].transpose(1, 0, 2)
            if np.any(~np.any(np.cross(b-a, d-a), axis=1)) or len(np.unique(v, axis=0)) != len(v):
                raise ValueError("Snapping collapsed this solid")
            if "carving" in part and opened and group == "lid":
                # A narrow relief can turn inside out without collapsing to zero area.
                pa, pb, pd = posed[f].transpose(1, 0, 2)
                alignment = (np.cross(pb-pa, pd-pa)*np.cross(b-a, d-a)).sum(axis=1)
                if np.any(alignment <= 0):
                    i = int(np.flatnonzero(alignment <= 0)[0])
                    raise ValueError(f"Open carving face {i} turned during snapping. Widen the cut")
            if len(faces)+len(f) > budget:
                raise ValueError(f"Exceeds resolved budget of {budget} faces")
            paint = [palette[k] for k in roles]
        except (ValueError, TypeError, KeyError) as exc:
            raise ValueError(f"{name} • {exc}") from exc
        tags[name] = dict(first_face=len(faces), face_count=len(f), group=group,
                          paint=dict(Counter(roles)), flat=part["flat"])
        faces.extend(f + len(vertices))
        vertices.extend(v)
        colors.extend(paint)
        shading.extend([int(part["flat"])] * len(f))
    if not {"lid", "base"}.issubset({v["group"] for v in tags.values()}):
        raise ValueError("Both lid and base required")
    xyz = np.asarray(vertices)
    if np.min(xyz[:, 2]) != 0:
        raise ValueError("The base must meet the floor")
    model = dict(vertices=(xyz[:, [0, 2, 1]] * [1, -1, 1]).tolist(), faces=np.asarray(faces).tolist(),
                 colors=colors, render_types=shading)
    blob = encode_model(model)
    result = decode_model(blob)
    if any(not np.array_equal(result[k], model[k]) for k in model):
        raise ValueError("Scenery changed in the native codec")
    return blob, dict(parts=tags, vertices=len(vertices), triangles=len(faces),
                      flat_share=sum(shading)/len(shading), height=int(xyz[:, 2].max()),
                      bytes=len(blob), sha256=hashlib.sha256(blob).hexdigest())


def build_hinged(spec_path, out_dir, *, polygon_tier="balanced", creativity=8,
                 rev_era="rev239_osrs", scale_tiles="3x3"):
    if rev_era != "rev239_osrs":
        raise ValueError("Hinged scenery targets revision 239")
    prof = resolve_profile("object_furniture", polygon_tier=polygon_tier, scale_tiles=scale_tiles,
                           creativity=creativity, rev_era=rev_era)
    src, dst = Path(spec_path), Path(out_dir)
    if dst.exists():
        raise FileExistsError("Supply a fresh directory for both states")
    spec = json.loads(src.read_text(encoding="utf-8-sig"))
    ref = src.parent / spec["reference_png"]
    with Image.open(ref) as im:
        if im.format != "PNG":
            raise ValueError("Use a local PNG reference")
        im.load()
    palette = {}
    for key, hsl in spec["palette"].items():
        if len(hsl) != 3 or any(type(v) is not int or not 0 <= v < limit for v, limit in zip(hsl, (64, 8, 128))):
            raise ValueError(f"Invalid HSL for {key}")
        palette[key] = pack_hsl(*hsl)
    if not 2 <= len(spec["parts"]) <= 500:
        raise ValueError("Use between 2 and 500 named surfaces")
    level = ("classic_low", "balanced", "flagship_max").index(polygon_tier)
    report = dict(profile=prof, reference_sha256=_sha(ref), spec_sha256=_sha(src), models={},
                  pivot=spec["pivot"], angle=spec["angle"], acceptance_status="pending_owner_verdict")
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as folder:
        root = Path(folder) / "states"
        root.mkdir()
        for state in ("closed", "open"):
            raw, info = _state(spec, palette, level, prof["computed_budgets"]["target_tris_per_part"],
                               prof["scale"]["tiles"], state == "open")
            report["models"][state] = info
            (root / (state+".bin")).write_bytes(raw)
        if report["models"]["closed"]["sha256"] == report["models"]["open"]["sha256"]:
            raise ValueError("No visible state change encoded")
        report["ok"] = True
        (root / "build.json").write_text(json.dumps(report, indent=2), encoding="utf8")
        for delay in (0.05, 0.15, 0.4, None):
            try:
                root.rename(dst)
                break
            except PermissionError:
                if dst.exists() or delay is None:
                    raise
                time.sleep(delay)
    return report
