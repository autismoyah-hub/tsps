"""Use the same player-relative play cameras in original and cache rooms."""
from __future__ import annotations

import math
import os
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image

from . import paths
from .fable_craft.lair_kit import FABLE_LAIR_VIEWS, fable_lair_camera_params
from .native_renderer import _arena_shot, _sha256_file, _pack_temp_npc_cache
from .object_study import _integer, _capture

PLAY = tuple(FABLE_LAIR_VIEWS)
VIEWS = {**FABLE_LAIR_VIEWS, "reverse": (-2048, 256)}


CAMERAS = {**VIEWS, 'opposite': (8192, 256)}


def _tile(pos):
    if not isinstance(pos, (list, tuple)) or len(pos) != 2:
        raise ValueError("Expected a two-coordinate tile")
    return tuple(_integer(x, 32, 16351) for x in pos)


def _target_cache(revision):
    """Reject incompatible declarations without pretending to identify unknown cache bytes."""
    if revision != 239 or type(revision) is not int or os.environ.get("OSRS_CACHE_REVISION","239")!="239":
        raise ValueError("Native room studies support cache revision 239 only")


def _cameras(study, views):
    if not isinstance(study, dict) or set(study) - {"player", "boss", "plane", "kits", "cache_revision"}:
        raise ValueError("Expected a player, boss, optional plane and kits")
    if (not views or not isinstance(views, (list, tuple))
            or any(k not in CAMERAS for k in views) or len(views) != len(set(views))):
        raise ValueError("Use distinct lair views")
    _target_cache(study.get("cache_revision",239))
    player = _tile(study["player"])
    npc = study["boss"]
    side = _integer(npc["size"], 1, 16)
    bx, by = _tile(npc["tile"])
    dx, dy = bx + (side-1)*.5 - player[0], by + (side-1)*.5 - player[1]
    if max(abs(dx), abs(dy)) < side/2 or math.hypot(dx, dy) > 28:
        raise ValueError("Keep player outside footprint and within 28 tiles")
    angle = math.atan2(-dx, dy)/math.tau
    yaw = round(angle*16384)
    cameras = {}
    for key in views:
        offset, pitch = CAMERAS[key]
        cameras[key] = fable_lair_camera_params(
            player, (bx+(side-1)*.5, by+(side-1)*.5), key if key in PLAY else "diag",
            up=60, yaw_override=(yaw+offset) % 16384, pitch_override=pitch)
        cameras[key]["view"] = key
    return cameras, round(angle*2048) % 2048


def _save(im, dest):
    if im.size != (512, 334):
        raise ValueError("Room camera size changed")
    im.save(dest)
    return dict(file=dest.name, sha256=_sha256_file(dest),
                luma=round(float(np.mean(im.convert("L"))), 3))


def _outline(on, off):
    """Describe local separation at the changed silhouette, without an art score."""
    with Image.open(on) as a, Image.open(off) as b:
        actor = np.asarray(a.convert("RGB"))
        room = np.asarray(b.convert("RGB"))
    changed = np.any(actor != room, axis=2)
    core = changed
    for _ in range(2):
        padded = np.pad(core, 1)
        core = (core & padded[1:-1, :-2] & padded[1:-1, 2:]
                & padded[:-2, 1:-1] & padded[2:, 1:-1])
    border = changed & ~core
    rgb = actor[border].astype(float)
    behind = room[border].astype(float)
    weights = np.array([.299, .587, .114])
    luma = rgb @ weights
    delta = np.abs(luma - behind @ weights)
    dark = luma < 65

    def median(values):
        return round(float(np.median(values)), 2) if values.size else None

    return dict(changed_pixels=int(changed.sum()), mask_sha256=hashlib.sha256(changed.tobytes()).hexdigest(),
                edge_px=int(border.sum()), median_luma_delta=median(delta),
                median_rgb_distance=median(np.linalg.norm(rgb-behind, axis=1)),
                dark_edge_px=int(dark.sum()), dark_median_luma_delta=median(delta[dark]),
                dark_below_12=int((delta[dark] < 12).sum()))


def _support(out, controls, view, tick, room, empty):
    """Compare the visible player with the two ticks bracketing this layout."""
    def image(frame):
        with Image.open(out/frame["file"]) as im:
            return np.array(im.convert("RGB"))
    def mask(a,b):
        return np.any(image(a)!=image(b),axis=2)
    def control(index):
        return mask(controls[f"{index}-room-{view}"],controls[f"{index}-empty-{view}"])
    before,after = control(tick-1),control(tick+1)
    shown = mask(room,empty)
    stable = before & after
    count = int(stable.sum())
    retained = int((shown & stable).sum())
    return dict(stable_pixels=count,retained_pixels=retained,
                bracketing_disagreement=int((before^after).sum()),
                extra_pixels=int((shown & ~(before|after)).sum()),
                fraction=round(retained/count,4) if count else None)


def _label(text):
    if not isinstance(text, str) or not re.fullmatch("[a-zA-Z0-9_-]{1,48}", text):
        raise ValueError("Use an alphanumeric kit or piece name")
    return text


def _layouts(kits, tmp, origin):
    if not isinstance(kits, dict) or not 1 <= len(kits) <= 12:
        raise ValueError("Compare 1 to 12 layouts")
    lines, layouts, keys = [], {}, set()
    for index, (name, items) in enumerate(kits.items()):
        if _label(name).lower() in keys or not isinstance(items, list) or not 1 <= len(items) <= 96:
            raise ValueError("Give each kit a distinct key and 1 to 96 pieces")
        keys.add(name.lower())
        tick = 2*index+1
        layouts[name] = dict(tick=tick, pieces={})
        occupied, names = Counter(), set()
        for j, item in enumerate(items):
            key = _label(item["key"])
            if (key.lower() in names or set(item) - {"key", "model", "size", "scale", "ambient", "contrast",
                                                      "at", "shape", "recolor"}):
                raise ValueError("Duplicate piece key or unexpected field")
            names.add(key.lower())
            w, d = (_integer(k, 1, 16) for k in item.get("size", [1, 1]))
            shape = item.get("shape", 10)
            if type(shape) is not int or shape not in (10, 22):
                raise ValueError("Use standing or floor decoration pieces")
            scale = _integer(item.get("scale", 128), 1, 512)
            amb = _integer(item.get("ambient", 0), -128, 127)
            con = _integer(item.get("contrast", 0), -128, 127)
            path = Path(item["model"]).resolve(strict=True)
            if path.suffix.lower() != ".bin":
                raise ValueError("Expected a native binary")
            staged = tmp / f"mesh{index}_{j}.bin"
            staged.write_bytes(path.read_bytes())
            values = [f"model={staged.as_posix()}", f"size={w},{d}", f"scale={scale},{scale},{scale}",
                      f"ambient={amb}", f"contrast={con}", "randomstart=0"]
            rec = item.get("recolor", [])
            if rec:
                values.append("recolor=" + ",".join(f"{_integer(a,0,65535)}:{_integer(b,0,65535)}" for a,b in rec))
            loc = staged.with_suffix(".loc")
            loc.write_text("\n".join(values)+"\n", encoding="utf8")
            spots = item["at"]
            if not isinstance(spots, list) or not 1 <= len(spots) <= 512:
                raise ValueError("A room piece needs 1 to 512 placements")
            for x, y, r in spots:
                x, y = _integer(x, -30, 30), _integer(y, -30, 30)
                r = _integer(r, 0, 3)
                a, b = (w, d) if r % 2 == 0 else (d, w)
                for dx in range(a):
                    for dy in range(b):
                        tile = (x+dx, y+dy, shape)
                        occupied[tile] += 1
                        if occupied[tile] > (5 if shape == 10 else 1):
                            raise ValueError(f"Too many objects at {tile}")
                lines.append(f"floc {loc.name} {origin[0]+x} {origin[1]+y} {shape} {r} {tick} {tick+1}")
            layouts[name]["pieces"][key] = dict(sha256=_sha256_file(staged), size=[w,d], shape=shape,
                ambient=amb, contrast=con, scale=scale, recolor=rec, at=spots)
    return layouts, lines


def render_room_study(study, out_dir, *, views=PLAY, modes=("play", "room")):
    cameras, yaw = _cameras(study, views)
    if (not isinstance(modes, (list, tuple)) or not modes
            or any(k not in ("play", "room", "empty") for k in modes) or len(set(modes)) != len(modes)):
        raise ValueError("Use play, room (player only) or empty (no actors)")
    arena, cache = paths.get_arena_view_exe(), paths.get_rev239_cache_dir()
    if not arena or not cache:
        return dict(ok=False, status="unavailable", needs=["OSRS_ARENA_VIEW", "OSRS_CACHE_239"])
    fingerprint = cache/"main_file_cache.idx255"
    expected = os.environ.get("OSRS_CACHE_239_INDEX_SHA256")
    actual = _sha256_file(fingerprint) if fingerprint.is_file() else None
    if expected and actual != expected.lower():
        raise ValueError("The reference cache index differs from the pinned revision 239 index")
    out = Path(out_dir)
    if out.exists():
        raise FileExistsError("Choose a fresh room study folder")
    npc = study["boss"]
    bx, by = npc["tile"]
    px, py = study["player"]
    plane = _integer(study.get("plane", 0), 0, 3)
    angle = _integer(npc.get("angle", 0), 0, 2047)
    with tempfile.TemporaryDirectory(prefix="forge_room_") as folder:
        tmp = Path(folder)
        if "id" in npc:
            if set(npc) - {"id", "tile", "angle", "size"}:
                raise ValueError("Cached bosses retain their native lighting")
            nid = _integer(npc["id"], 0, 65534)
            record = npc
        else:
            if set(npc) - {"model", "tile", "angle", "size", "scale", "ambient", "contrast"}:
                raise ValueError("Unexpected custom boss field")
            path = Path(npc["model"])
            if path.suffix.lower() != ".bin":
                raise ValueError("Use a local boss model")
            fx = paths.get_fxpack_py()
            if not fx:
                return dict(ok=False, status="unavailable", needs=["OSRS_FXPACK_PY"])
            scale = _integer(npc.get("scale", 128), 1, 512)
            staged = tmp / "actor.bin"
            staged.write_bytes(path.read_bytes())
            amb = _integer(npc.get("ambient", 0), -128, 127)
            con = _integer(npc.get("contrast", 0), -128, 127)
            record = dict(sha256=_sha256_file(staged), tile=[bx,by], angle=angle,
                          size=npc["size"], scale=scale, ambient=amb, contrast=con)
            cache, nid = _pack_temp_npc_cache([staged], src_cache=cache, fxpack_py=fx, tmp_root=tmp,
                scale=(scale, scale), size_tiles=npc["size"], ambient=amb, contrast=con)
        origin = (bx+npc["size"]//2, by+npc["size"]//2)
        layouts, placements = _layouts(study["kits"], tmp, origin) if "kits" in study else ({}, [])
        out.mkdir(parents=True)
        data = dict(renderer="native_rev239_arena_view", cameras=cameras,
                    cache=dict(revision=239, index_sha256=actual, pin_verified=bool(expected)),
                    renderer_sha256=_sha256_file(arena),
                    plane=plane, player=[px, py], boss=record, frames={}, layouts=layouts, origin=list(origin))
        for view, cam in cameras.items():
            for mode in modes:
                lines = [f"plane {plane}", *cam["lines"], "pin"]
                if mode == "play":
                    lines.append(f"npc {nid} {bx} {by} {angle}")
                if mode != "empty":
                    lines.append(f"player {px} {py} 0 {yaw} -")
                tag = f"{mode}-{view}"
                if layouts:
                    frames = _capture(arena, cache, lines+placements, tmp, len(layouts))
                    def control(index):
                        frame = next(frames)
                        if "room" in modes and "empty" in modes and mode in ("room","empty"):
                            label = f"{index}-{tag}"
                            data.setdefault("controls",{})[label] = _save(frame,out/("control."+label+".png"))
                    control(0)
                    for name in layouts:
                        image = next(frames)
                        ident = f"{name}-{tag}"
                        data["frames"][ident] = _save(image, out/(ident+".png"))
                        control(layouts[name]["tick"]+1)
                else:
                    image = _arena_shot(arena, cache, lines, tmp, tick=1)
                    data["frames"][tag] = _save(image, out/(tag+".png"))
    if "room" in modes:
        data["outline_note"] = (
            "Inner two pixels of the four-connected difference mask. Dark means luma below 65/255. "
            "Count absolute differences below 12 against the same pixels without that actor. "
            "Compare colour edits with identical mask hashes. Motion and occlusion can affect these diagnostics.")
        for prefix in ([key+"-" for key in layouts] if layouts else [""]):
            for view in views:
                room = data["frames"][prefix+"room-"+view]
                if "empty" in modes:
                    empty = data["frames"][prefix+"empty-"+view]
                    room["player_changes_frame"] = room["sha256"] != empty["sha256"]
                    room["player_outline"] = _outline(out/room["file"], out/empty["file"])
                    if layouts:
                        tick = layouts[prefix[:-1]]["tick"]
                        room["layout_support"] = _support(out,data["controls"],view,tick,room,empty)
                if "play" in modes:
                    play = data["frames"][prefix+"play-"+view]
                    play["boss_outline"] = _outline(out/play["file"], out/room["file"])
    if "controls" in data:
        data["control_note"] = (
            "The two adjacent ticks omit the authored layout. The fraction measures retained "
            "player pixels among the intersection of both control masks at this camera. Check "
            "any disagreement, extra pixels and underlying scenery before interpreting it.")
    data["ok"] = True
    (out/"study.json").write_text(json.dumps(data, indent=2), encoding="utf8")
    return data
