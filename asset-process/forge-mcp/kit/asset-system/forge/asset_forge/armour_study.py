"""Native costume comparisons with a fixed camera, neutral accessories and both body fits."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image

from . import paths
from .native_renderer import _run_cmd


SLOTS = {"helm": "head+hair+jaw", "body": "body+arms", "legs": "legs"}
FITS = ("male", "female")
ACCESSORIES = (7462, 11836)
VIEWS = {"front": 0, "angle": 300, "side": 512, "back": 1024, "reverse": 1536}
LIGHT = "64,850,-30,-50,-30"


def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _entries(model_dir, peer):
    refs = {}
    if peer is not None:
        if model_dir or len(peer) != 3 or any(type(i) is not int or not 0 < i < 65535 for i in peer):
            raise ValueError("Provide only the three reference item IDs in head, torso, legs order")
        worn = ["+".join(f"item:{i}" for i in peer)] * 2
    else:
        if not model_dir:
            raise ValueError("Supply the directory with all six fitted forms")
        root = Path(model_dir).resolve()
        # The native entry syntax uses + and @ as delimiters.
        if any(c in str(root) for c in "+@"):
            raise ValueError("Use a directory without + or @ for the native preview")
        worn = []
        for fit in FITS:
            parts = []
            for slot, hide in SLOTS.items():
                src = root / f"{slot}-{fit}.bin"
                refs[src.name] = _sha(src)
                parts.append(f"model:{src}@{hide}")
            worn.append("+".join(parts))
    tail = "".join(f"+item:{i}" for i in ACCESSORIES)
    return [e + tail for e in worn], refs


def frame_plan(detail):
    for g in range(2):
        for name, yaw in VIEWS.items():
            yield f"{name}-{g}", g, 808, 0, yaw, (120, 150, 520, 95)
        for name, seq, frame, yaw in (("walk", 819, 3, 300), ("run", 824, 2, 1700), ("gesture", 390, 2, 300)):
            yield f"{name}-{g}", g, seq, frame, yaw, (120, 150, 520, 95)
        for name, yaw in VIEWS.items():
            if detail or name in ("front", "side"):
                yield f"helm-{name}-{g}", g, 808, 0, yaw, (400, 400, 3400, 178 - 6*g)
            if detail:
                yield f"large-{name}-{g}", g, 808, 0, yaw, (300, 400, 1500, 95)
        if detail:
            yield f"diagonal-{g}", g, 808, 0, 1792, (120, 150, 520, 95)


def visible_regions(image):
    """Eight-connected regions on the native studio background, including floating details."""
    y, x = np.nonzero(np.any(np.asarray(image.convert("RGB")) != (76, 82, 87), axis=2))
    remaining = set(zip(x.tolist(), y.tolist()))
    regions = []
    while remaining:
        left, top = right, bottom = remaining.pop()
        stack = [(left, top)]
        count = 0
        while stack:
            i, j = stack.pop()
            count += 1
            left, top, right, bottom = min(left, i), min(top, j), max(right, i), max(bottom, j)
            for a in (i-1, i, i+1):
                for b in (j-1, j, j+1):
                    if (a, b) in remaining:
                        remaining.remove((a, b))
                        stack.append((a, b))
        regions.append(dict(pixels=count, box=[left, top, right+1, bottom+1]))
    return sorted(regions, key=lambda row: (-row["pixels"], row["box"]))


def armour_study(model_dir, out_dir, *, peer=None, detail=False):
    entries, hashes = _entries(model_dir, peer)
    lab = paths.get_w1b_lab_exe(require_eclipse_track=False)
    cache = paths.get_rev239_cache_dir()
    if not lab or not cache:
        raise FileNotFoundError("Configure OSRS_W1B_LAB_EXE and OSRS_CACHE_239 for actor renders")
    dest = Path(out_dir)
    if dest.exists() and any(dest.iterdir()):
        raise FileExistsError("Use a new study directory")
    dest.mkdir(exist_ok=True, parents=True)
    views = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name, g, seq, frame, yaw, (w, h, lens, aim) in frame_plan(detail):
            bmp = Path(tmp) / (name + ".bmp")
            _run_cmd([str(lab), str(cache), str(bmp), "zoom=984", f"yaw={yaw}", "pitch=105",
                      f"gender={g}", *(["jaw=0"] if g else []), f"cell={w}x{h}", f"aim={aim}",
                      "draw=actor", f"seq={seq}", f"frames={frame}", entries[g]],
                     env_extra={"W1B_BG": "4c5257", "CRAFT_FOCAL": str(lens), "W1B_LIGHT": LIGHT})
            img = dest / (name + ".png")
            with Image.open(bmp) as raw:
                if raw.size != (w, h):
                    raise ValueError("Unexpected native canvas size")
                image = raw.convert("RGB")
                y, x = np.where(np.any(np.asarray(image) != (76, 82, 87), axis=2))
                if not len(x):
                    raise ValueError("Empty actor image")
                image.save(img)
            # The bust camera intentionally cuts the torso at the lower edge.
            clipped = x.min() == 0 or x.max() == w-1 or y.min() == 0 or (
                not name.startswith("helm-") and y.max() == h-1)
            views[name] = dict(sha256=_sha(img), gender=g, sequence=seq, frame=frame, yaw=yaw,
                               lens=lens, aim=aim, size=[w, h], edge=bool(clipped), pixels=len(x))
            if not name.startswith("helm-"):
                views[name]["visible_regions"] = visible_regions(image)
    if _entries(model_dir, peer)[1] != hashes:
        raise ValueError("A fitted model changed while capturing the study")
    data = dict(ok=not any(v["edge"] for v in views.values()), renderer="native_rev239_w1b_lab",
                model_sha256s=hashes, peer=peer, accessories=ACCESSORIES, pitch=105, zoom=984,
                light=LIGHT, views=views, acceptance_status="pending_owner_verdict")
    (dest / "study.json").write_text(json.dumps(data, indent=2), encoding="utf8")
    return data
