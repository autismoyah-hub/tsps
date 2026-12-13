"""Fixed native scenery cameras. Several alternatives can share one scene load."""
from __future__ import annotations

import json
import math
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np
from PIL import Image

from . import paths
from .native_renderer import _sha256_file


CAMERAS = {"front34": (256, 150), "side": (512, 150), "rear34": (1280, 150),
           "top": (256, 400), "front": (0, 150), "reverse": (1536, 150)}
STANDARD = ("front34", "side", "rear34", "top")


def _integer(v, low, high):
    if type(v) is not int or not low <= v <= high:
        raise ValueError(f"Expected an integer in {low}..{high}")
    return v


def _prepare(entries, temp):
    if not isinstance(entries, list) or not 1 <= len(entries) <= 24:
        raise ValueError("Supply one to 24 scenery entries")
    records, placement = {}, []
    footprint = None
    for j, row in enumerate(entries):
        if not isinstance(row, dict) or set(row) - {"key", "peer_id", "model", "ambient", "contrast",
                                                   "rotation", "size", "scale"}:
            raise ValueError("Malformed scenery entry")
        key = row.get("key")
        if (not isinstance(key, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}", key)
                or key.lower() in {n.lower() for n in records}):
            raise ValueError("Use distinct alphanumeric scenery keys")
        size = row.get("size")
        if not isinstance(size, list) or len(size) != 2:
            raise ValueError("Supply the actual [width, depth] before rotation")
        w, d = (_integer(a, 1, 12) for a in size)
        rot = _integer(row.get("rotation", 0), 0, 3)
        dimensions = (d, w) if rot % 2 else (w, d)
        if footprint and footprint != dimensions:
            raise ValueError("Use a separate camera for a different footprint")
        footprint = dimensions
        data = {"size": size, "rotation": rot, "tick": 2*j+1}
        if "peer_id" in row:
            if any(k in row for k in ("model", "ambient", "contrast", "scale")):
                raise ValueError("Cached scenery uses its own definition")
            data["peer_id"] = _integer(row["peer_id"], 0, 65534)
            token = f'loc {data["peer_id"]}'
        else:
            if not isinstance(row.get("model"), str):
                raise ValueError("Supply a local model or a peer ID")
            p = Path(row["model"]).resolve(strict=True)
            if p.suffix.lower() != ".bin" or any(k in str(p) for k in ",\n\r"):
                raise ValueError("Expected a single local .bin file")
            amb = _integer(row.get("ambient", 0), -128, 127)
            con = _integer(row.get("contrast", 0), -128, 127)
            scale = _integer(row.get("scale", 128), 1, 512)
            data.update(model_sha256=_sha256_file(p), ambient=amb, contrast=con, scale=scale)
            staged = temp / f"source{j}.bin"
            staged.write_bytes(p.read_bytes())
            if _sha256_file(staged) != data["model_sha256"]:
                raise ValueError("Model changed while preparing scenery study")
            loc = temp / f"source{j}.loc"
            loc.write_text(f"model={staged.as_posix()}\nsize={w},{d}\nscale={scale},{scale},{scale}\n"
                           f"ambient={amb}\ncontrast={con}\nrandomstart=0\n", encoding="utf8")
            token = "floc " + loc.name
        records[key] = data
        placement.append((token, rot, data["tick"]))
    return records, placement, footprint


def _capture(arena, cache, lines, tmp, count):
    # Relative paths in the scene also work on hosts with spaces in TEMP.
    script = tmp / "scene.txt"
    script.write_text("\n".join(lines + [f"render 0:{2*count} frame", ""]), encoding="utf8")
    subprocess.run([str(arena.resolve()), str(cache.resolve()), script.name], cwd=tmp, capture_output=True,
                   check=True, timeout=300)
    for tick in range(2*count+1):
        with Image.open(tmp / f"frame-{tick:04}.bmp") as src:
            yield src.convert("RGB")


def _state_pairs(records):
    for closed in records:
        if closed == "closed" or closed.endswith("-closed"):
            opened = closed[:-6] + "open"
            if opened in records:
                yield closed, opened


def _compare_states(records, camera, masks, unstable, folder):
    """Advisory only. The empty-scene difference is a proxy and can include shadows."""
    pairs = {}
    for closed, opened in _state_pairs(records):
        row = pairs[closed] = dict(open=opened)
        left, right = records[closed], records[opened]
        fields = ("size", "rotation", "scale", "ambient", "contrast")
        if any(left.get(k) != right.get(k) for k in fields):
            row.update(status="unmatched", repair="Match rotation, size, scale and light in both states.")
            continue
        shots = [camera["frames"][k] for k in (closed, opened)]
        if any(f["touches_edge"] for f in shots):
            row.update(status="clipped", repair="Recenter both states before comparing the lid.")
            continue
        a, b = masks[closed], masks[opened]
        x0, y0, x1, y1 = zip(*(f["box"] for f in shots))
        motion = int(unstable[min(y0):max(y1), min(x0):max(x1)].sum())
        if motion:
            row.update(status="motion", unstable_pixels=motion,
                       repair="Move both states to a still floor and repeat this camera.")
            continue
        images = []
        for shot in shots:
            with Image.open(folder / shot["file"]) as image:
                images.append(np.asarray(image.convert("RGB")))
        delta = np.any(images[0] != images[1], axis=2)
        gained = int((b & ~a).sum())
        lost = int((a & ~b).sum())
        shared = int((a & b & delta).sum())
        row.update(status="advisory", closed_only_px=lost, open_only_px=gained,
                   changed_overlap_px=shared, union_px=int((a | b).sum()),
                   rise_px=y0[0]-y0[1])
        if not (gained or lost or shared):
            row["repair"] = "No visible change here. Verify lid group and pivot, then check occlusion."
        elif not (gained or lost):
            row["repair"] = "Only the interior changed. Move the lid edge clear of the fixed frame."
        elif camera["pitch"] >= 400:
            row["repair"] = "Check exposed lining from above. If hidden, increase travel or lower the rim."
        elif y0[0] <= y0[1]:
            row["repair"] = "No upward extension. Check whether fixed trim hides the moving edge."
        else:
            row["repair"] = "Check the gap under the lid. If filled, lower contents or widen the opening."
    return pairs


def render_object_study(entries, out_dir, *, views=STANDARD, focal=256, show_player=True,
                        center=(1825, 3107), focus_height=80):
    """Use empty frames surrounding each static object to isolate background changes."""
    if (not isinstance(views, (tuple, list)) or not views or any(k not in CAMERAS for k in views)
            or len(set(views)) != len(views) or type(show_player) is not bool):
        raise ValueError("Choose distinct object cameras and boolean show_player")
    if type(focal) is not int or focal not in (256, 640):
        raise ValueError("Use 256 for play or 640 for detail")
    if not isinstance(center, (list, tuple)) or len(center) != 2:
        raise ValueError("Supply a plane-zero center tile")
    center = [_integer(p, 32, 16351) for p in center]
    focus_height = _integer(focus_height, 0, 512)
    arena, cache = paths.get_arena_view_exe(), paths.get_rev239_cache_dir()
    if not arena or not cache:
        return dict(ok=False, status="unavailable", needs=["OSRS_ARENA_VIEW", "OSRS_CACHE_239"])
    out = Path(out_dir)
    if out.exists():
        raise FileExistsError("Choose a new scenery study directory")
    width, height = (512, 334) if focal == 256 else (1280, 840)
    with tempfile.TemporaryDirectory(prefix="forge_loc_") as folder:
        tmp = Path(folder)
        records, plan, (w, d) = _prepare(entries, tmp)
        out.mkdir(parents=True)
        bx, by = center[0]-w//2, center[1]-d//2
        cx, cy = bx + w/2, by + d/2
        receipt = dict(renderer="native_rev239_arena_view", focal=focal, show_player=show_player,
                       footprint=[w, d], tile=[bx, by], focus_height=focus_height, subjects=records, views={},
                       note="Differences may include shadows or animation. Check the native frames.")
        paired = {key for pair in _state_pairs(records) for key in pair}
        for view in views:
            yaw, pitch = CAMERAS[view]
            a, radius = pitch*math.tau/2048, 600+3*pitch
            lines = ["plane 0", f"size {width} {height}", f"focal {focal}",
                     f"camera {cx} {cy} {8*yaw} {radius*math.cos(a):.4f} {radius*math.sin(a):.4f} {focus_height}", "pin"]
            if show_player:
                lines.append(f"player {bx-2} {by+d//2} 0 1536 -")
            for token, rot, t in plan:
                lines.append(f"{token} {bx} {by} 10 {rot} {t} {t+1}")
            frames = _capture(arena, cache, lines, tmp, len(records))
            before = np.asarray(next(frames))
            initial = before
            unstable = np.zeros(before.shape[:2], dtype=bool)
            masks = {}
            camera = dict(yaw=yaw, pitch=pitch, size=[width, height], frames={})
            for key in records:
                shot, after = next(frames), np.asarray(next(frames))
                if shot.size != (width, height):
                    raise ValueError("Unexpected scenery frame size")
                changed = np.any(np.asarray(shot) != before, axis=2) & np.all(before == after, axis=2)
                if paired:
                    unstable |= np.any(initial != after, axis=2)
                    if key in paired:
                        masks[key] = changed
                y, x = np.nonzero(changed)
                if not len(x):
                    raise ValueError(f"No scenery change for {key} at {view}")
                bb = [int(x.min()), int(y.min()), int(x.max()+1), int(y.max()+1)]
                dest = out / f"{key}-{view}.png"
                shot.save(dest)
                camera["frames"][key] = dict(file=dest.name, sha256=_sha256_file(dest),
                    box=bb, changed_pixels=len(x), background_motion=int(np.any(before != after, axis=2).sum()),
                    touches_edge=0 in bb[:2] or bb[2] == width or bb[3] == height)
                before = after
            if paired:
                camera["state_pairs"] = _compare_states(records, camera, masks, unstable, out)
            receipt["views"][view] = camera
    receipt["ok"] = all(not f["touches_edge"] for v in receipt["views"].values() for f in v["frames"].values())
    (out / "study.json").write_text(json.dumps(receipt, indent=2), encoding="utf8")
    return receipt
