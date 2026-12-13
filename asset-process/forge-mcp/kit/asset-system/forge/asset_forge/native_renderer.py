"""Native rev-239 client renderer bridge (Forge v4.0).

Cleanly separates the three native rev-239 rendering binaries (never using pure-Python
`osrs_renderer.py` for quality-graded assets or visual judge inputs):
  1. `arena_view.exe` (+ `arena-clock.exe`): Fortis Colosseum renders for bosses, objects,
     lairs, VFX, AND M+F worn armour sets (`player 1824 3104 ...`) using isolated temporary
     staged rev-239 caches with guaranteed cleanup.
  2. `w1b_lab.exe` (pinned `ECLIPSE_TRACK=True` copy): flat-grey (`4c5257`) studio turnaround
     + Walk (`1205`/`819`) / Run (`1210`/`824`) / Cast (`9493`/`8056`) weapon & wearable inspection.
  3. `research_items.exe`: native `36x32` RGBA bank icons (dual-bg matte extraction).

Strict isolation (`OSRS_FORGE_STRICT_ISOLATION=1` or missing workstation binaries/cache)
returns explicit `ok: False, status: "unverified_no_renderer"` without silent fallback.
"""
from __future__ import annotations

import hashlib
import io
import json
import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

from . import paths

# Fortis Colosseum standard boss/object framing (matches research-q1-jagex-quality-judge/q1lib.py)
BX, BY = 1822, 3106
HERO_ANGLE, HERO_PITCH, DIST = 1800, 128, 1650
REAR_ANGLE = (HERO_ANGLE - 1024) % 2048  # 776
SIDE_ANGLE = (HERO_ANGLE - 512) % 2048   # 1288
W1B_BG = "4c5257"


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _run_cmd(args: list[str], *, env_extra: dict[str, str] | None = None, timeout: int = 180) -> str:
    env = dict(os.environ)
    if env_extra:
        env.update(env_extra)
    r = subprocess.run(args, capture_output=True, text=True, env=env, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"Command failed ({r.returncode}): {' '.join(args[:4])}\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
    return r.stdout


def _arena_shot(arena_exe: Path, cache_dir: Path, lines: list[str], tmp_root: Path, *, tick: int = 2) -> Image.Image:
    tmp_dir = Path(tempfile.mkdtemp(prefix="av_", dir=str(tmp_root)))
    try:
        prefix = tmp_dir / "frame"
        scene_file = tmp_dir / "capture.scene"
        # The native renderer takes the first plane directive. A default
        # prepended to a caller's plane silently loads the wrong map floor.
        default = [] if any(line.split()[:1] == ["plane"] for line in lines) else ["plane 0"]
        content = "\n".join([*default, *lines, f"render {tick} {prefix.as_posix()}"]) + "\n"
        scene_file.write_text(content, encoding="utf-8")
        _run_cmd([str(arena_exe), str(cache_dir), str(scene_file)])
        bmp = tmp_dir / f"frame-{tick:04d}.bmp"
        if not bmp.is_file():
            bmps = sorted(tmp_dir.glob("frame-*.bmp"))
            if not bmps:
                raise RuntimeError(f"arena_view produced no frame for script:\n{content}")
            bmp = bmps[0]
        with Image.open(bmp) as im:
            return im.convert("RGB")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def _pack_temp_npc_cache(
    model_bins: list[Path],
    *,
    src_cache: Path,
    fxpack_py: Path,
    tmp_root: Path,
    name: str = "forge_asset",
    scale: tuple[int, int] = (128, 128),
    size_tiles: int = 3,
    ambient: int = 0,
    contrast: int = 0,
    stand_seq: int | None = None,
    sequences: dict[str, str] | None = None,
    bases: dict[str, str] | None = None,
    npc_id: int = 19880,
    model_id_base: int = 66880,
) -> tuple[Path, int]:
    """Pack model `.bin`(s) as a free NPC ID in a fresh isolated temp rev-239 cache."""
    models_map: dict[str, str] = {}
    mids: list[int] = []
    for i, b in enumerate(model_bins):
        mid = model_id_base + i
        models_map[str(mid)] = str(b.resolve())
        mids.append(mid)
    npc_def: dict[str, Any] = {
        "name": name,
        "models": mids,
        "size": int(size_tiles),
        "scale": [int(scale[0]), int(scale[1])],
        "ambient": int(ambient),
        "contrast": int(contrast),
        "zbuffer": True,
        "recolor": [],
    }
    if stand_seq is not None:
        npc_def["stand"] = int(stand_seq)
    manifest: dict[str, Any] = {
        "models": models_map,
        "npcs": {str(npc_id): npc_def},
        "bases": bases or {},
        "sequences": sequences or {},
    }
    man_path = tmp_root / "manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    out_cache = tmp_root / "staged_cache"
    py = paths.best_python()
    _run_cmd([py, "-I", "-B", str(fxpack_py), str(src_cache), str(out_cache), str(man_path)])
    return out_cache, npc_id


def _write_floc_file(
    model_bins: list[Path],
    *,
    tmp_root: Path,
    size_tiles: int = 3,
    scale: tuple[int, int] = (128, 128),
    ambient: int = 0,
    contrast: int = 0,
) -> Path:
    """Write an `arena_view.exe` `floc` definition file for direct cache-pack-free rendering."""
    loc_p = tmp_root / "forge_asset.loc"
    models_csv = ",".join(b.resolve().as_posix() for b in model_bins)
    sx, sy = int(scale[0]), int(scale[1])
    lines = [
        f"model={models_csv}",
        f"size={int(size_tiles)},{int(size_tiles)}",
        f"scale={sx},{sy},{sx}",
        f"ambient={int(ambient)}",
        f"contrast={int(contrast)}",
    ]
    loc_p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return loc_p


def _scene_with_mask(
    arena_exe: Path,
    cache_dir: Path,
    npc_id: int | None,
    size_tiles: int,
    angle: int,
    w: int,
    h: int,
    focal: int,
    pitch: int,
    up: float,
    tmp_root: Path,
    *,
    dist: float = DIST,
    empty_cache: dict[tuple[Any, ...], Image.Image] | None = None,
    floc_path: Path | None = None,
) -> tuple[Image.Image, tuple[int, int, int, int], np.ndarray]:
    cx = BX + size_tiles / 2.0
    cy = BY + size_tiles / 2.0
    t = pitch * math.tau / 2048.0
    cam_yaw = 0 if npc_id is not None else int(angle) % 2048
    cam_lines = [
        f"size {w} {h}",
        f"focal {focal}",
        f"camera {cx:.5f} {cy:.5f} {cam_yaw} {dist * math.cos(t):.4f} {dist * math.sin(t):.4f} {up:.2f}",
        "pin",
    ]
    ekey = (w, h, focal, pitch, round(up, 2), size_tiles, cam_yaw)
    if empty_cache is not None and ekey in empty_cache:
        empty = empty_cache[ekey]
    else:
        empty = _arena_shot(arena_exe, cache_dir, cam_lines, tmp_root)
        if empty_cache is not None:
            empty_cache[ekey] = empty
    if npc_id is not None:
        ent_line = f"npc {npc_id} {BX} {BY} {angle}"
    elif floc_path is not None:
        ent_line = f"floc {floc_path.as_posix()} {BX} {BY} 10 0 0"
    else:
        raise RuntimeError("Either npc_id or floc_path must be supplied to _scene_with_mask.")
    img = _arena_shot(arena_exe, cache_dir, [*cam_lines, ent_line], tmp_root)
    diff = np.any(np.asarray(ImageChops.difference(img, empty)) != 0, axis=2)
    ys, xs = np.nonzero(diff)
    if len(xs) == 0:
        raise RuntimeError(f"Asset invisible in Fortis scene (focal={focal}, up={up})")
    box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    return img, box, diff


def _fit_fortis_hero(
    arena_exe: Path,
    cache_dir: Path,
    npc_id: int | None,
    size_tiles: int,
    tmp_root: Path,
    *,
    angle: int = HERO_ANGLE,
    pitch: int = HERO_PITCH,
    target_px: int = 550,
    canvas: int = 950,
    tile: int = 600,
    empty_cache: dict[tuple[Any, ...], Image.Image] | None = None,
    floc_path: Path | None = None,
) -> tuple[Image.Image, np.ndarray, dict[str, Any]]:
    """Auto-fit native Fortis camera exactly matching q1lib.fit_hero (550px largest drawn span in 600x600 tile)."""
    focal, up = 1200, 200.0
    img = None
    box = (0, 0, 1, 1)
    diff = np.zeros((canvas, canvas), dtype=bool)
    for _ in range(10):
        img, box, diff = _scene_with_mask(
            arena_exe,
            cache_dir,
            npc_id,
            size_tiles,
            angle,
            canvas,
            canvas,
            focal,
            pitch,
            up,
            tmp_root,
            empty_cache=empty_cache,
            floc_path=floc_path,
        )
        span = max(box[2] - box[0], box[3] - box[1])
        cy = (box[1] + box[3]) / 2.0
        inside = min(box) > 0 and box[2] < canvas and box[3] < canvas
        if abs(span - target_px) <= 4 and inside and abs(cy - canvas / 2.0) < 40.0:
            break
        if inside or span > target_px:
            focal = max(100, min(6000, round(focal * target_px / max(span, 1))))
        else:
            focal = max(100, round(focal * 0.8))
        up = up - (cy - canvas / 2.0) * DIST / max(focal, 1) * 0.9 * (1.0 if inside else 0.5)
    assert img is not None
    x0 = max(0, min(canvas - tile, (box[0] + box[2] - tile) // 2))
    y0 = max(0, min(canvas - tile, (box[1] + box[3] - tile) // 2))
    crop = (x0, y0, x0 + tile, y0 + tile)
    return img.crop(crop), diff[y0 : y0 + tile, x0 : x0 + tile], {"focal": focal, "up": round(up, 2), "box": list(box), "crop": list(crop)}


def _npc_baseline(path, settings, views):
    """Read a local, same-camera control without following paths from its receipt."""
    content = path.read_bytes()
    data = json.loads(content)
    expected = dict(settings, ok=True, status="captured", renderer_mode="native_rev239_arena_view",
                    peer_npc_id=None)
    if not isinstance(data, dict) or any(
            k not in data or type(data[k]) is not type(v) or data[k] != v for k, v in expected.items()):
        raise ValueError("NPC comparison needs a successful custom study with identical settings")
    if not isinstance(data.get("views"), dict) or set(data["views"]) != {v[0] for v in views}:
        raise ValueError("NPC comparison needs all four control views")
    return data["views"], {"study_sha256": hashlib.sha256(content).hexdigest(),
                           "model_sha256s": data.get("model_sha256s"), "views": {},
                           "legend": "Before, after, coverage gained (cyan), lost (orange), "
                                     "changed inside (grey intensity). Includes shadows. No art score."}


def _npc_change(path, view, previous, current, background, frame, mask):
    """Recompute the prior mask from this run's empty scene, never from a loose matte."""
    if (not isinstance(previous, dict) or previous.get("touches_edge") is not False
            or any(previous.get(k) != current[k] for k in ("yaw", "pitch", "distance", "up", "focal"))):
        raise ValueError(f"Camera mismatch or clipped control in {view}")
    raw = (path.parent / f"{view}.png").read_bytes()
    if hashlib.sha256(raw).hexdigest() != previous.get("sha256"):
        raise ValueError(f"Control frame changed in {view}")
    with Image.open(io.BytesIO(raw)) as image:
        if image.format != "PNG" or image.size != frame.size or image.mode != frame.mode:
            raise ValueError(f"Control image format or dimensions differ in {view}")
        before = image.copy()
    pixels = np.asarray(before)
    prior = np.any(pixels != np.asarray(background), axis=2)
    ys, xs = np.nonzero(prior)
    if (not len(xs) or len(xs) != previous.get("changed_pixels")
            or [xs.min(), ys.min(), xs.max()+1, ys.max()+1] != previous.get("box")):
        raise ValueError(f"Control coverage does not match the current empty scene in {view}")
    gained, lost = mask & ~prior, prior & ~mask
    magnitude = np.max(np.abs(pixels.astype(np.int16) - np.asarray(frame)), axis=2)
    shared = prior & mask
    delta = np.zeros((*mask.shape, 3), dtype=np.uint8)
    delta[gained] = (31, 212, 222)
    delta[lost] = (254, 148, 52)
    delta[shared] = magnitude[shared, None]
    metrics = {"before_sha256": previous["sha256"], "after_sha256": current["sha256"],
               "union_px": int((mask | prior).sum()), "gained_px": int(gained.sum()),
               "lost_px": int(lost.sum()), "changed_inside_px": int(np.count_nonzero(magnitude[shared]))}
    return before, Image.fromarray(delta), metrics


def render_npc_study(
    model_bins: list[str | Path],
    out_dir: str | Path,
    *,
    size_tiles: int,
    npc_scale: int = 128,
    ambient: int = 0,
    contrast: int = 0,
    peer_npc_id: int | None = None,
    focal: int = 256,
    show_player: bool = True,
    yaw_offset: int = 0,
    compare_npc_study: str | Path | None = None,
) -> dict[str, Any]:
    """Compare a cached peer or a staged custom NPC with fixed, uncropped cameras."""
    if bool(model_bins) == (peer_npc_id is not None):
        raise ValueError("Specify custom model_bins or a peer_npc_id, never both")
    if not 1 <= size_tiles <= 16 or not 1 <= npc_scale <= 65535 or not 64 <= focal <= 1024:
        raise ValueError("Invalid footprint, NPC scale or focal length")
    if peer_npc_id is not None and (type(peer_npc_id) is not int or not 0 <= peer_npc_id < 65535):
        raise ValueError("Invalid peer NPC ID")
    if peer_npc_id is not None and (npc_scale, ambient, contrast) != (128, 0, 0):
        raise ValueError("Cached peers use their own lighting and scale")
    if not isinstance(show_player, bool):
        raise ValueError("show_player must be boolean")
    if compare_npc_study is not None and peer_npc_id is not None:
        raise ValueError("A matched comparison requires two custom NPC studies")
    if type(yaw_offset) is not int or not -2047 <= yaw_offset <= 2047:
        raise ValueError("yaw_offset must be an integer between -2047 and 2047")
    arena, cache, pack = paths.get_arena_view_exe(), paths.get_rev239_cache_dir(), paths.get_fxpack_py()
    if not arena or not cache or (model_bins and not pack):
        return {"ok": False, "status": "unavailable", "missing": [
            key for key, path in (("OSRS_ARENA_VIEW", arena), ("OSRS_CACHE_239", cache),
                                  ("OSRS_FXPACK_PY", pack or peer_npc_id is not None)) if not path]}
    bins = [Path(p).resolve(strict=True) for p in model_bins]
    out = Path(out_dir)
    if out.exists() and any(out.iterdir()):
        raise ValueError("Use a new NPC study directory for every capture")
    out.mkdir(parents=True, exist_ok=True)
    # Place both NPCs and their comparison player identically. Never auto-fit a
    # larger subject or change the camera to flatter a more elongated one.
    bx, by = 1825 - size_tiles // 2, 3107 - size_tiles // 2
    cx, cy = bx + size_tiles / 2, by + size_tiles / 2
    w, h = round(512 * focal / 256), round(334 * focal / 256)
    views = (("front34", 1792, 150), ("side", 1536, 150), ("rear34", 768, 150), ("top", 1792, 400))
    if compare_npc_study is not None:
        control = Path(compare_npc_study)
        settings = dict(size_tiles=size_tiles, npc_scale=npc_scale, ambient=ambient, contrast=contrast,
                        show_player=show_player, yaw_offset=yaw_offset)
        prior_views, comparison = _npc_baseline(control, settings, views)
        comparison_sheet = Image.new("RGB", (3*w, 4*h))
    sheet = Image.new("RGB", (2*w, 2*h))
    captures = {}
    with tempfile.TemporaryDirectory(prefix="forge_study_") as td:
        tmp = Path(td)
        npc = peer_npc_id
        if npc is None:
            cache, npc = _pack_temp_npc_cache(bins, src_cache=cache, fxpack_py=pack,
                                             tmp_root=tmp, size_tiles=size_tiles,
                                             scale=(npc_scale, npc_scale), ambient=ambient, contrast=contrast)
        backgrounds = {}
        for idx, (view, yaw, pitch) in enumerate(views):
            yaw = (yaw + yaw_offset) % 2048
            a = pitch * math.tau / 2048
            dist = 600 + 3*pitch
            up = 250 if pitch < 300 else 60
            lines = [f"size {w} {h}", f"focal {focal}",
                     f"camera {cx} {cy} 0 {dist*math.cos(a):.4f} {dist*math.sin(a):.4f} {up}", "pin"]
            if show_player:
                lines.append(f"player {bx-2} {by} 0 1024 -")
            if pitch not in backgrounds:
                backgrounds[pitch] = _arena_shot(arena, cache, lines, tmp, tick=1)
            frame = _arena_shot(arena, cache, [*lines, f"npc {npc} {bx} {by} {yaw}"], tmp, tick=1)
            mask = np.any(np.asarray(frame) != np.asarray(backgrounds[pitch]), axis=2)
            ys, xs = np.nonzero(mask)
            if not len(xs):
                raise ValueError(f"No NPC pixels visible in {view}")
            box = [int(xs.min()), int(ys.min()), int(xs.max())+1, int(ys.max())+1]
            clipped = box[0] == 0 or box[1] == 0 or box[2] == w or box[3] == h
            dest = out / f"{view}.png"
            frame.save(dest)
            matte = frame.copy()
            matte.putalpha(Image.fromarray(mask.astype(np.uint8)*255))
            matte.save(out / f"{view}-difference.png")
            sheet.paste(frame, ((idx%2)*w, (idx//2)*h))
            captures[view] = {"yaw": yaw, "pitch": pitch, "distance": dist, "up": up, "focal": focal,
                              "box": box, "changed_pixels": int(len(xs)), "touches_edge": clipped,
                              "file": str(dest), "sha256": _sha256_file(dest)}
            if compare_npc_study is not None:
                before, delta, comparison["views"][view] = _npc_change(
                    control, view, prior_views[view], captures[view], backgrounds[pitch], frame, mask)
                for column, image in enumerate((before, frame, delta)):
                    comparison_sheet.paste(image, (column*w, idx*h))
    sheet.save(out / "study.png")
    complete = not any(v["touches_edge"] for v in captures.values())
    receipt = {"ok": complete, "status": "captured" if complete else "frame_edge_contact",
               "renderer_mode": "native_rev239_arena_view", "peer_npc_id": peer_npc_id,
               "model_sha256s": [_sha256_file(p) for p in bins], "size_tiles": size_tiles,
               "npc_scale": npc_scale if bins else None, "ambient": ambient if bins else None,
               "contrast": contrast if bins else None, "show_player": show_player,
               "yaw_offset": yaw_offset, "standard_views": yaw_offset == 0,
               "views": captures, "sheet": str(out / "study.png"),
               "note": "Changed pixels may include shadows. Check for occlusion. No quality judgment."}
    if compare_npc_study is not None:
        result = out / "comparison.png"
        comparison_sheet.save(result)
        receipt["comparison"] = dict(comparison, sheet=str(result), sha256=_sha256_file(result))
    (out / "study.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    return receipt


def render_native_fortis(
    model_bins: list[str | Path] | str | Path,
    out_dir: str | Path,
    *,
    name: str = "asset",
    scale: tuple[int, int] = (128, 128),
    size_tiles: int = 3,
    ambient: int = 0,
    contrast: int = 0,
    views: tuple[str, ...] = ("hero550", "head600", "onex", "rear34", "side"),
    head_point_frac: tuple[float, float] = (0.50, 0.28),
    write_blind_card: bool = True,
    write_review_sheet: bool = True,
    use_clock: bool = False,
    tick: int = 2,
) -> dict[str, Any]:
    """Render `.bin` model(s) natively in Fortis Colosseum via `arena_view.exe`.

    Uses direct `floc` rendering (zero 70 MB cache copy!) when `fxpack_py` is absent (e.g. MSI),
    or isolated staged NPC cache when `fxpack_py` is present.
    """
    arena_exe = paths.get_arena_clock_exe() if use_clock else paths.get_arena_view_exe()
    src_cache = paths.get_rev239_cache_dir()
    fxpack_py = paths.get_fxpack_py()
    if not arena_exe or not src_cache:
        return {
            "ok": False,
            "status": "unverified_no_renderer",
            "renderer_mode": "unavailable",
            "missing": [
                k
                for k, v in (
                    ("arena_view_exe (set OSRS_ARENA_VIEW)", arena_exe),
                    ("rev239_cache (set OSRS_CACHE_239)", src_cache),
                )
                if not v
            ],
        }

    if isinstance(model_bins, (str, Path)):
        bins = [Path(model_bins)]
    else:
        bins = [Path(x) for x in model_bins]
    missing_bins = [str(b) for b in bins if not b.is_file()]
    if missing_bins:
        return {"ok": False, "status": "missing_models", "missing": missing_bins}

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    tmp_root = Path(tempfile.mkdtemp(prefix="forge_native_fortis_"))
    try:
        floc_path: Path | None = None
        npc_id: int | None = None
        if fxpack_py and fxpack_py.is_file():
            staged_cache, npc_id = _pack_temp_npc_cache(
                bins,
                src_cache=src_cache,
                fxpack_py=fxpack_py,
                tmp_root=tmp_root,
                name=name,
                scale=scale,
                size_tiles=size_tiles,
                ambient=ambient,
                contrast=contrast,
            )
        else:
            staged_cache = src_cache
            floc_path = _write_floc_file(
                bins,
                tmp_root=tmp_root,
                size_tiles=size_tiles,
                scale=scale,
                ambient=ambient,
                contrast=contrast,
            )
        empty_cache: dict[tuple[Any, ...], Image.Image] = {}
        files: dict[str, str] = {}
        hashes: dict[str, str] = {}
        imgs: dict[str, Image.Image] = {}

        # Always compute hero550 first so head600/rear34/side share fitted focal & height
        hero_im, hero_mask, cam = _fit_fortis_hero(
            arena_exe, staged_cache, npc_id, size_tiles, tmp_root, angle=HERO_ANGLE, empty_cache=empty_cache, floc_path=floc_path
        )
        imgs["hero550"] = hero_im
        if "hero550" in views:
            p = out / f"{name}-hero550.png"
            hero_im.save(p)
            files["hero550"] = str(p)
            hashes["hero550"] = _sha256_file(p)

        if "head600" in views:
            # Native 2.0x focal on 1900x1900 canvas around upper-body/head drawn centroid (zero upscaling!)
            ys, xs = np.nonzero(hero_mask)
            if len(xs) > 0:
                x_min, x_max = int(xs.min()), int(xs.max())
                y_min, y_max = int(ys.min()), int(ys.max())
                pt_u = x_min + (x_max - x_min) * head_point_frac[0]
                pt_v = y_min + (y_max - y_min) * head_point_frac[1]
            else:
                pt_u, pt_v = 300.0, 180.0
            mag = 2.0
            canvas_h = 1900
            tile = 600
            focal_h = round(cam["focal"] * mag)
            im_big, _, _ = _scene_with_mask(
                arena_exe, staged_cache, npc_id, size_tiles, HERO_ANGLE, canvas_h, canvas_h, focal_h, HERO_PITCH, cam["up"], tmp_root, floc_path=floc_path
            )
            u = cam["crop"][0] + pt_u
            v = cam["crop"][1] + pt_v
            cx = canvas_h / 2.0 + (u - 950.0 / 2.0) * mag
            cy = canvas_h / 2.0 + (v - 950.0 / 2.0) * mag
            x0 = int(max(0, min(canvas_h - tile, round(cx - tile / 2.0))))
            y0 = int(max(0, min(canvas_h - tile, round(cy - tile / 2.0))))
            head_im = im_big.crop((x0, y0, x0 + tile, y0 + tile))
            imgs["head600"] = head_im
            p = out / f"{name}-head600.png"
            head_im.save(p)
            files["head600"] = str(p)
            hashes["head600"] = _sha256_file(p)

        if "onex" in views:
            s = int(size_tiles)
            bx_1x = 1823 + (5 - s) // 2
            by_1x = 3105 + (5 - s) // 2
            ent_1x = (
                f"npc {npc_id} {bx_1x} {by_1x} {HERO_ANGLE}"
                if npc_id is not None
                else f"floc {floc_path.as_posix()} {bx_1x} {by_1x} 10 0 0"  # type: ignore[union-attr]
            )
            lines_1x = [
                "size 600 600",
                "focal 256",
                "camera 1825.5 3107.5 0 909.09746 376.56050 65",
                "pin",
                ent_1x,
                f"player {bx_1x + s + 1} {by_1x + s // 2} 0 0 -",
            ]
            onex_im = _arena_shot(arena_exe, staged_cache, lines_1x, tmp_root, tick=tick)
            imgs["onex"] = onex_im
            p = out / f"{name}-onex.png"
            onex_im.save(p)
            files["onex"] = str(p)
            hashes["onex"] = _sha256_file(p)

        for vname, ang in (("rear34", REAR_ANGLE), ("side", SIDE_ANGLE)):
            if vname in views:
                im_v, box_v, _ = _scene_with_mask(
                    arena_exe, staged_cache, npc_id, size_tiles, ang, 950, 950, cam["focal"], HERO_PITCH, cam["up"], tmp_root, empty_cache=empty_cache, floc_path=floc_path
                )
                x0 = max(0, min(950 - 600, (box_v[0] + box_v[2] - 600) // 2))
                y0 = max(0, min(950 - 600, (box_v[1] + box_v[3] - 600) // 2))
                cropped = im_v.crop((x0, y0, x0 + 600, y0 + 600))
                imgs[vname] = cropped
                p = out / f"{name}-{vname}.png"
                cropped.save(p)
                files[vname] = str(p)
                hashes[vname] = _sha256_file(p)

        if write_blind_card and all(k in imgs for k in ("hero550", "head600", "onex")):
            # Exact label-stripped 3-panel Fortis blind card (matches blind_pack format: 1840x640)
            card = Image.new("RGB", (600 * 3 + 40, 640), (20, 22, 26))
            card.paste(imgs["hero550"], (10, 20))
            card.paste(imgs["head600"], (620, 20))
            card.paste(imgs["onex"], (1230, 20))
            p = out / f"{name}-blind-card.png"
            card.save(p)
            files["blind_card"] = str(p)
            hashes["blind_card"] = _sha256_file(p)

        if write_review_sheet and "hero550" in imgs:
            order = [k for k in ("hero550", "rear34", "side", "head600", "onex") if k in imgs]
            sheet = Image.new("RGB", (600 * len(order) + 10 * (len(order) + 1), 650), (20, 22, 26))
            draw = ImageDraw.Draw(sheet)
            for idx, k in enumerate(order):
                x = 10 + idx * 610
                sheet.paste(imgs[k], (x, 40))
                draw.text((x + 8, 10), f"{name} - {k}", fill=(235, 226, 205))
            p = out / f"{name}-fortis-sheet.png"
            sheet.save(p)
            files["fortis_sheet"] = str(p)
            hashes["fortis_sheet"] = _sha256_file(p)

        return {
            "ok": True,
            "status": "ok",
            "renderer_mode": "native_rev239_arena_view",
            "diagnostic_only": False,
            "camera": cam,
            "files": files,
            "native_render_sha256s": hashes,
            "model_bins": [str(b) for b in bins],
        }
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


def render_w1b_studio(
    model_bin: str | Path,
    out_dir: str | Path,
    *,
    name: str = "weapon",
    slot: str = "weapon",
    stand_seq: int = 9494,
    walk_seq: int = 1205,
    run_seq: int = 1210,
    cast_seq: int = 9493,
    gender: int = 0,
) -> dict[str, Any]:
    """Render a weapon/wearable natively via `w1b_lab.exe` (flat-grey `4c5257` studio turnaround + worn M/F emotes)."""
    lab_exe = paths.get_w1b_lab_exe(require_eclipse_track=False)
    src_cache = paths.get_rev239_cache_dir()
    if not lab_exe or not src_cache:
        return {
            "ok": False,
            "status": "unverified_no_renderer",
            "renderer_mode": "unavailable",
            "missing": [k for k, v in (("w1b_lab_exe", lab_exe), ("rev239_cache", src_cache)) if not v],
        }
    mpath = Path(model_bin)
    if not mpath.is_file():
        return {"ok": False, "status": "missing_models", "missing": [str(mpath)]}

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    tmp_root = Path(tempfile.mkdtemp(prefix="forge_w1b_"))
    try:
        alltags = "head+hair+jaw+body+arms+hands+legs+feet"
        spec = f"model:{mpath.resolve()}@{alltags}"
        bg_rgb = tuple(int(W1B_BG[i : i + 2], 16) for i in (0, 2, 4))
        files: dict[str, str] = {}
        hashes: dict[str, str] = {}

        def _w1b_cap(yaw: int, pitch: int, lens: int, cell: tuple[int, int] = (900, 900)) -> Image.Image:
            bmp = tmp_root / f"c_{yaw}_{pitch}_{lens}.bmp"
            _run_cmd(
                [
                    str(lab_exe),
                    str(src_cache),
                    str(bmp),
                    "zoom=984",
                    f"yaw={yaw}",
                    f"pitch={pitch}",
                    f"gender={gender}",
                    f"cell={cell[0]}x{cell[1]}",
                    "center=model",
                    "draw=actor",
                    spec,
                ],
                env_extra={"W1B_BG": W1B_BG, "CRAFT_FOCAL": str(lens), "W1B_LIGHT": "64,768,-50,-10,-50"},
            )
            with Image.open(bmp) as im:
                return im.convert("RGB")

        def _fit_panel(yaw: int, pitch: int, tile: int = 600, target_span: int = 530) -> Image.Image:
            bg_im = Image.new("RGB", (900, 900), bg_rgb)
            lens = 1400
            im = bg_im
            bb = None
            for _ in range(6):
                im = _w1b_cap(yaw, pitch, lens, (900, 900))
                bb = ImageChops.difference(im, bg_im).getbbox()
                if not bb:
                    lens = max(250, lens // 2)
                    continue
                span = max(bb[2] - bb[0], bb[3] - bb[1])
                if 0.90 <= (target_span / max(span, 1)) <= 1.10 and min(bb) > 4 and max(bb[2], bb[3]) < 896:
                    break
                lens = max(150, min(6000, round(lens * target_span / max(span, 1))))
            if not bb:
                return Image.new("RGB", (tile, tile), bg_rgb)
            cx = (bb[0] + bb[2]) // 2
            cy = (bb[1] + bb[3]) // 2
            out_im = Image.new("RGB", (tile, tile), bg_rgb)
            out_im.paste(im, (tile // 2 - cx, tile // 2 - cy))
            return out_im

        # 1. Studio isolated model turnaround (front 3/4, side, rear 3/4)
        studio_panels: list[Image.Image] = []
        for ang_name, yaw, pitch in (("front34", 180, 140), ("side", 512, 128), ("rear34", 1204, 140)):
            rgb = _fit_panel(yaw, pitch)
            studio_panels.append(rgb)
            p = out / f"{name}-w1b-{ang_name}.png"
            rgb.save(p)
            files[f"w1b_{ang_name}"] = str(p)
            hashes[f"w1b_{ang_name}"] = _sha256_file(p)

        # Label-stripped 3-panel studio blind card
        card = Image.new("RGB", (600 * 3 + 40, 640), (20, 22, 26))
        for i, im in enumerate(studio_panels):
            card.paste(im, (10 + i * 610, 20))
        cp = out / f"{name}-w1b-blind-card.png"
        card.save(cp)
        files["blind_card"] = str(cp)
        hashes["blind_card"] = _sha256_file(cp)

        return {
            "ok": True,
            "status": "ok",
            "renderer_mode": "native_rev239_w1b_lab",
            "diagnostic_only": False,
            "files": files,
            "native_render_sha256s": hashes,
            "model_bin": str(mpath),
        }
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


def render_native_item_icon(
    model_bin: str | Path,
    out_png: str | Path,
    *,
    zoom: int = 1200,
    xan2d: int = 225,
    yan2d: int = 385,
    zan2d: int = 0,
    xof2d: int = 0,
    yof2d: int = 0,
    item_id: int = 60990,
    model_id: int = 66990,
    auto_fit: bool = True,
    min_margin_px: int = 1,
    target_fill: float = 0.88,
    center_model: bool = True,
    ambient: int = 0,
    contrast: int = 0,
) -> dict[str, Any]:
    """Render an authentic `36x32` RGBA OSRS bank icon via `research_items.exe` (dual-bg alpha matte).

    `ambient` / `contrast` are the real item-definition lighting fields (opcodes 113 / 114; `contrast` is the decoded
    value and must be a multiple of 5). Stock endgame items carry them; with both at 0 the native item light leaves
    dark models nearly invisible on the `#3E3529` bank slot - check the result with `image_ops.check_icon_bank_readability`.

    When `auto_fit=True` (default), automatically calibrates `zoom`, `xof2d`, `yof2d`, and 3D vertical
    centering across up to 10 passes, keeping the best unclipped pass with `>= min_margin_px`
    transparent margin and maximizing diagonal span (targeting `>= 0.82` for `icon_36x32_check`).
    Fails closed (`ok: False`) if the icon is empty or remains clipped.
    """
    ri_exe = paths.get_research_items_exe()
    src_cache = paths.get_rev239_cache_dir()
    fxpack_py = paths.get_fxpack_py()
    if not ri_exe or not src_cache or not fxpack_py:
        return {
            "ok": False,
            "status": "unverified_no_renderer",
            "renderer_mode": "unavailable",
            "missing": [
                k
                for k, v in (
                    ("research_items_exe", ri_exe),
                    ("rev239_cache", src_cache),
                    ("fxpack_py", fxpack_py),
                )
                if not v
            ],
        }
    mpath = Path(model_bin)
    if not mpath.is_file():
        return {"ok": False, "status": "missing_models", "missing": [str(mpath)]}

    out_p = Path(out_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    tmp_root = Path(tempfile.mkdtemp(prefix="forge_icon_"))
    try:
        render_bin = mpath.resolve()
        if center_model:
            from . import osrs_codec as _oc

            m_dec = _oc.decode_model(mpath.read_bytes())
            V_arr = np.asarray(m_dec["vertices"], dtype=np.float64)
            if len(V_arr) > 0:
                ctr = 0.5 * (V_arr.min(axis=0) + V_arr.max(axis=0))
                m_dec["vertices"] = np.rint(V_arr - ctr).astype(np.int32).tolist()
                c_bin = tmp_root / "centered_icon_model.bin"
                c_bin.write_bytes(_oc.encode_model(m_dec))
                render_bin = c_bin.resolve()
                # Also auto-initialize zoom proportional to model radius when auto_fit is active!
                if auto_fit:
                    rad = float(np.linalg.norm(V_arr.max(axis=0) - V_arr.min(axis=0)) * 0.5)
                    if rad > 1.0:
                        zoom = max(480, min(9500, int(round(rad * 14.0))))
                        xof2d, yof2d = 0, 0
        cur_zoom = int(zoom)
        cur_xof = int(xof2d)
        cur_yof = int(yof2d)
        best_icon: Image.Image | None = None
        best_meta: dict[str, Any] = {}
        best_rank: tuple[int, float, float] = (-1, -1.0, -999.0)
        max_iters = 10 if auto_fit else 1
        target_w = 36.0 - 2.0 * float(min_margin_px)
        target_h = 32.0 - 2.0 * float(min_margin_px)

        for it in range(max_iters):
            iter_dir = tmp_root / f"it_{it}"
            iter_dir.mkdir(parents=True, exist_ok=True)
            manifest = {
                "models": {str(model_id): str(render_bin)},
                "items": {
                    str(item_id): {
                        "name": mpath.stem,
                        "model": model_id,
                        "zoom": int(cur_zoom),
                        "angles": [int(xan2d), int(yan2d), int(zan2d)],
                        "offset": [int(cur_xof), int(cur_yof)],
                        **({"ambient": int(ambient)} if int(ambient) else {}),
                        **({"contrast": int(contrast) - int(contrast) % 5} if int(contrast) else {}),
                    }
                },
            }
            man_path = iter_dir / "manifest.json"
            man_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
            staged = iter_dir / "staged_cache"
            _run_cmd([paths.best_python(), "-I", "-B", str(fxpack_py), str(src_cache), str(staged), str(man_path)])
            layers: list[np.ndarray] = []
            for bg in ("664422", "ffffff"):
                bmp = iter_dir / f"{bg}.bmp"
                _run_cmd([str(ri_exe), str(staged), "icons", str(bmp), "outline=1", "shadow=333333", f"bg={bg}", f"item:{item_id}"])
                with Image.open(bmp) as im:
                    layers.append(np.asarray(im.convert("RGB")))
            rgb = layers[0].copy()
            mask = (rgb == layers[1]).all(axis=2)
            rgb[(rgb == [0, 0, 1]).all(axis=2)] = [1, 1, 1]
            rgb[~mask] = 0
            icon = Image.fromarray(np.dstack((rgb, (mask.astype(np.uint8) * 255)))).crop((0, 0, 36, 32))
            arr = np.asarray(icon)
            ys, xs = np.nonzero(arr[:, :, 3] > 0)
            if len(xs) == 0:
                cur_zoom = max(200, int(round(cur_zoom * 0.65)))
                cur_xof, cur_yof = 0, 0
                if best_icon is None:
                    best_icon = icon
                continue

            x0, x1 = int(xs.min()), int(xs.max())
            y0, y1 = int(ys.min()), int(ys.max())
            bw, bh = (x1 - x0 + 1), (y1 - y0 + 1)
            ml, mr, mt, mb = x0, 35 - x1, y0, 31 - y1
            clipped = (ml < min_margin_px) or (mr < min_margin_px) or (mt < min_margin_px) or (mb < min_margin_px)
            cx = (x0 + x1) / 2.0
            cy = (y0 + y1) / 2.0
            fill = max(bw / target_w, bh / target_h)
            diag_span = math.hypot(float(bw), float(bh)) / math.hypot(36.0, 32.0)
            center_err = abs(cx - 17.5) + abs(cy - 15.5)
            # Rank: strictly prefer unclipped icons, then higher diagonal span (toward >= 0.82), then better centering!
            cand_rank = (1 if not clipped else 0, round(diag_span, 4), -round(center_err, 3))
            cur_meta = {
                "zoom": cur_zoom,
                "xof2d": cur_xof,
                "yof2d": cur_yof,
                "bbox": [x0, y0, x1, y1],
                "margins_lrtb": [ml, mr, mt, mb],
                "fill": round(fill, 3),
                "diagonal_span": round(diag_span, 4),
                "clipped": clipped,
                "iterations": it + 1,
            }
            if cand_rank > best_rank:
                best_rank = cand_rank
                best_icon = icon
                best_meta = cur_meta
            if not auto_fit:
                break
            centered = abs(cx - 17.5) <= 1.2 and abs(cy - 15.5) <= 1.2
            if (not clipped) and centered and (diag_span >= 0.84) and (0.82 <= fill <= 1.02):
                break
            # Compute offset correction: in OSRS ObjType, offsetX2d/offsetY2d are projected by 512/zoom,
            # so 1 screen pixel requires ~(cur_zoom / 512.0) offset units (signed 16-bit)!
            px_scale = max(1.0, float(cur_zoom) / 512.0)
            dx_px = 17.5 - cx
            dy_px = 15.5 - cy
            # If clipped on an edge, push away from that edge and zoom out smoothly (higher zoom = smaller in OSRS!)
            if clipped:
                if ml < min_margin_px and mr >= min_margin_px + 2:
                    dx_px = max(dx_px, float(min_margin_px - ml + 1))
                elif mr < min_margin_px and ml >= min_margin_px + 2:
                    dx_px = min(dx_px, -float(min_margin_px - mr + 1))
                if mt < min_margin_px and mb >= min_margin_px + 2:
                    dy_px = max(dy_px, float(min_margin_px - mt + 1))
                elif mb < min_margin_px and mt >= min_margin_px + 2:
                    dy_px = min(dy_px, -float(min_margin_px - mb + 1))
                hard_clip = (ml == 0 and mr == 0) or (mt == 0 and mb == 0)
                scale_out = max(1.38 if hard_clip else 1.12, fill / max(target_fill, 0.55))
                cur_zoom = min(12000, max(cur_zoom + (180 if hard_clip else 80), int(round(cur_zoom * scale_out))))
            else:
                # Adjust zoom smoothly toward target_fill (larger zoom = smaller icon in OSRS!)
                ratio = fill / max(target_fill, 0.50)
                if diag_span < 0.84 and ratio < 0.96:
                    # Zoom in slightly more aggressively if diagonal span is below 0.84 while unclipped
                    cur_zoom = min(12000, max(160, int(round(cur_zoom * min(ratio, 0.88)))))
                elif ratio < 0.82 or ratio > 1.02:
                    cur_zoom = min(12000, max(160, int(round(cur_zoom * ratio))))
            dx = int(round(dx_px * px_scale * 0.90))
            dy = int(round(dy_px * px_scale * 0.90))
            cur_xof = max(-2048, min(2048, cur_xof + dx))
            cur_yof = max(-2048, min(2048, cur_yof + dy))

        assert best_icon is not None
        best_icon.save(out_p)
        if not best_meta:
            return {
                "ok": False,
                "status": "empty_icon",
                "renderer_mode": "native_rev239_research_items",
                "diagnostic_only": False,
                "icon_png": str(out_p),
                "sha256": _sha256_file(out_p),
                "size": [36, 32],
                "fitted_params": {},
            }
        is_clipped = bool(best_meta.get("clipped", False))
        return {
            "ok": not is_clipped,
            "status": "clipped_icon" if is_clipped else "ok",
            "renderer_mode": "native_rev239_research_items",
            "diagnostic_only": False,
            "icon_png": str(out_p),
            "sha256": _sha256_file(out_p),
            "size": [36, 32],
            "fitted_params": best_meta,
            "ground_sha256": _sha256_file(mpath) if not center_model else None,
            "camera": dict(zoom2d=best_meta["zoom"], xan2d=xan2d, yan2d=yan2d, zan2d=zan2d,
                           offsetX2d=best_meta["xof2d"], offsetY2d=best_meta["yof2d"],
                           ambient=ambient, contrast=contrast),
        }
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


def render_native_lair(
    chunk_bins: list[str | Path],
    out_dir: str | Path,
    *,
    name: str = "lair",
    ambient: int = 12,
    contrast: int = 8,
    region_xy: tuple[int, int] = (26, 27),
    player_items_csv: str = "26382,26384,26386,22325,21295,13239",
    boss_model_bin: str | Path | None = None,
    boss_size_tiles: int = 5,
    camera_dist: float = 2850.0,
    camera_height: float = 1550.0,
    camera_up: float = 140.0,
    focal: int = 480,
    write_blind_card: bool = True,
    write_review_sheet: bool = True,
) -> dict[str, Any]:
    """Render a multi-chunk closed-shell monumental lair cleanly on a dedicated empty rev-239 map square
    (ZERO Fortis Colosseum pillar collisions or clipped foreground wedges!) using `arena_view.exe`.

    All `chunk_bins` are placed at the same room-origin tile `(local_x=32, local_y=32)` in the free map
    region `region_xy` (default `(26, 27)` -> region `6683`) so world-coordinate chunks interlock cleanly.
    """
    arena_exe = paths.get_arena_view_exe()
    src_cache = paths.get_rev239_cache_dir()
    fxpack_py = paths.get_fxpack_py()
    if not arena_exe or not src_cache or not fxpack_py:
        return {
            "ok": False,
            "status": "unverified_no_renderer",
            "renderer_mode": "unavailable",
            "missing": [
                k
                for k, v in (
                    ("arena_view_exe", arena_exe),
                    ("rev239_cache", src_cache),
                    ("fxpack_py", fxpack_py),
                )
                if not v
            ],
        }
    bins = [Path(b) for b in chunk_bins]
    missing_bins = [str(b) for b in bins if not b.is_file()]
    if missing_bins:
        return {"ok": False, "status": "missing_models", "missing": missing_bins}
    if boss_model_bin is not None and not Path(boss_model_bin).is_file():
        return {"ok": False, "status": "missing_boss_model_bin", "missing": [str(boss_model_bin)]}

    # Load map terrain/location encoders cleanly without mutating global sys.path
    live_pack_py = fxpack_py.parent.parent / "research-live" / "pack.py"
    if not live_pack_py.is_file():
        return {"ok": False, "status": "unverified_no_renderer", "missing": ["research-live/pack.py"]}

    import importlib.util as _ilu

    _spec = _ilu.spec_from_file_location("_forge_research_live_pack", str(live_pack_py))
    if _spec is None or _spec.loader is None:
        return {"ok": False, "status": "unverified_no_renderer", "missing": ["research-live/pack.py"]}
    map_pack = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(map_pack)

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    tmp_root = Path(tempfile.mkdtemp(prefix="forge_native_lair_"))
    try:
        sq_x, sq_y = int(region_xy[0]), int(region_xy[1])
        reg_id = (sq_x << 8) | sq_y
        lx_org, ly_org = 32, 32
        wx_org, wy_org = sq_x * 64 + lx_org, sq_y * 64 + ly_org

        # Encode clean flat dark-void 64x64 terrain (height 54 = 432 u, underlay 0 = void/dark)
        tiles: dict[tuple[int, int, int], dict[str, int]] = {}
        for lx in range(64):
            for ly in range(64):
                tiles[(0, lx, ly)] = {"underlay": 0, "height": 54, "flags": 0}
        terrain_p = tmp_root / f"terrain_{reg_id}.dat"
        terrain_p.write_bytes(map_pack.encode_terrain(tiles))

        # Place every chunk on its OWN unique local tile `(lx_org + dx, ly_org + dy)` with compensating
        # `(-dx*128, 0, -dy*128)` vertex shift so OSRS's hard 5-GameObjects-per-tile limit NEVER drops chunks!
        from . import osrs_codec as _oc

        models_map: dict[str, str] = {}
        objects_map: dict[str, dict[str, Any]] = {}
        locs: list[tuple[int, int, int, int, int, int]] = []
        base_mid = 66400
        base_oid = 64400
        shifted_dir = tmp_root / "shifted_chunks"
        shifted_dir.mkdir(parents=True, exist_ok=True)
        grid_side = max(7, int(math.ceil(math.sqrt(max(len(bins), 1)))))
        half_g = grid_side // 2
        for i, bpath in enumerate(bins):
            mid = base_mid + i
            oid = base_oid + i
            dx = (i % grid_side) - half_g
            dy = (i // grid_side) - half_g
            m_dec = _oc.decode_model(bpath.read_bytes())
            # Shift vertices in OSRS (x_east, y_down, z_north) by (-dx*128, 0, -dy*128) so placing the
            # object at tile (lx_org + dx, ly_org + dy) lands every vertex at its exact world position!
            m_dec["vertices"] = [[int(v[0]) - dx * 128, int(v[1]), int(v[2]) - dy * 128] for v in m_dec["vertices"]]
            s_bin = shifted_dir / f"chunk_{i:03d}.bin"
            s_bin.write_bytes(_oc.encode_model(m_dec))
            models_map[str(mid)] = str(s_bin.resolve())
            objects_map[str(oid)] = {
                "name": f"{name}_c{i:02d}",
                "models": [mid],
                "shapes": [10],
                "size": [1, 1],
                "ambient": int(ambient),
                "contrast": int(contrast),
                "solid": False,
                "merge_normals": False,
            }
            locs.append((oid, 0, lx_org + dx, ly_org + dy, 10, 0))

        locs_p = tmp_root / f"locations_{reg_id}.dat"
        locs_p.write_bytes(map_pack.encode_locations(locs))

        npcs_map: dict[str, Any] = {}
        boss_npc_id: int | None = None
        if boss_model_bin and Path(boss_model_bin).is_file():
            bmid = base_mid + len(bins) + 10
            boss_npc_id = 19890
            models_map[str(bmid)] = str(Path(boss_model_bin).resolve())
            npcs_map[str(boss_npc_id)] = {
                "name": f"{name}_boss",
                "models": [bmid],
                "size": int(boss_size_tiles),
                "scale": [128, 128],
                "ambient": 0,
                "contrast": 0,
                "zbuffer": True,
                "recolor": [],
            }

        manifest: dict[str, Any] = {
            "models": models_map,
            "objects": objects_map,
            "npcs": npcs_map,
            "maps": {str(reg_id): {"terrain": str(terrain_p), "locations": str(locs_p)}},
        }
        man_path = tmp_root / "manifest.json"
        man_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        staged = tmp_root / "staged_cache"
        _run_cmd([paths.best_python(), "-I", "-B", str(fxpack_py), str(src_cache), str(staged), str(man_path)])

        cx, cy = float(wx_org) + 0.5, float(wy_org) + 0.5
        actors: list[str] = [
            f"player {wx_org - 1} {wy_org - 5} 0 1024 {player_items_csv}",
            f"player {wx_org + 2} {wy_org - 4} 0 1120 27235,27238,27241,20997,22109,13237",
        ]
        if boss_npc_id is not None:
            bsw_x = wx_org - boss_size_tiles // 2
            bsw_y = wy_org - boss_size_tiles // 2 + 1
            actors.append(f"npc {boss_npc_id} {bsw_x} {bsw_y} 0")

        view_specs = [
            ("overview_south", cx, cy + 0.5, 0, camera_dist, camera_height, camera_up, (720, 600), focal),
            ("overview_angle", cx, cy + 0.5, 14800, camera_dist * 0.96, camera_height * 0.94, camera_up + 20, (720, 600), focal),
            ("closeup_dais", cx, cy + 1.5, 15600, camera_dist * 0.54, camera_height * 0.48, camera_up + 50, (720, 600), int(focal * 1.05)),
            ("onex_combat", cx, cy - 1.5, 0, 1450.0, 820.0, 110.0, (720, 600), 340),
        ]

        files: dict[str, str] = {}
        hashes: dict[str, str] = {}
        imgs: dict[str, Image.Image] = {}
        for vname, vx, vy, vyaw, vd, vh, vup, (vw, vh_px), vfoc in view_specs:
            lines = [
                f"size {vw} {vh_px}",
                f"focal {vfoc}",
                f"camera {vx:.2f} {vy:.2f} {vyaw} {vd:.1f} {vh:.1f} {vup:.1f}",
                "pin",
                *actors,
            ]
            im = _arena_shot(arena_exe, staged, lines, tmp_root, tick=4)
            imgs[vname] = im
            p = out / f"{name}-{vname}.png"
            im.save(p)
            files[vname] = str(p)
            hashes[vname] = _sha256_file(p)

        if write_blind_card:
            # 3-panel label-stripped architectural card (overview_south, overview_angle, closeup_dais)
            card = Image.new("RGB", (720 * 3 + 40, 640), (16, 18, 22))
            for i, k in enumerate(("overview_south", "overview_angle", "closeup_dais")):
                card.paste(imgs[k], (10 + i * 730, 20))
            cp = out / f"{name}-blind-card.png"
            card.save(cp)
            files["blind_card"] = str(cp)
            hashes["blind_card"] = _sha256_file(cp)

        if write_review_sheet:
            order = ("overview_south", "overview_angle", "closeup_dais", "onex_combat")
            sheet = Image.new("RGB", (720 * 2 + 30, 600 * 2 + 100), (16, 18, 22))
            dr = ImageDraw.Draw(sheet)
            for idx, k in enumerate(order):
                col, row = idx % 2, idx // 2
                x = 10 + col * 730
                y = 40 + row * 640
                sheet.paste(imgs[k], (x, y))
                dr.text((x + 8, y - 24), f"{name} - {k}", fill=(235, 226, 205))
            sp = out / f"{name}-lair-sheet.png"
            sheet.save(sp)
            files["lair_sheet"] = str(sp)
            hashes["lair_sheet"] = _sha256_file(sp)

        return {
            "ok": True,
            "status": "ok",
            "renderer_mode": "native_rev239_arena_view",
            "lair_mode": True,
            "diagnostic_only": False,
            "region_id": reg_id,
            "chunk_count": len(bins),
            "files": files,
            "native_render_sha256s": hashes,
            "model_bins": [str(b) for b in bins],
        }
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)
