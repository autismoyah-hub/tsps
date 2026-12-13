"""Native counterfactuals for one named boss feature. No cache or author edits."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image

from . import native_renderer as native, paths
from .osrs_codec import decode_model, encode_model

_PAIRS = {"quarters": (1792, 256), "profiles": (1536, 512)}
_DARK, _LIGHT = 8, 115  # packed neutral HSL


def _labels(parts, count, part, half, region=None):
    """One ID per built half, zero reserved for background."""
    if not isinstance(parts, dict) or not isinstance(part, str) or part not in parts:
        raise ValueError("Choose a part from the adjacent .surfaces.json")
    if half not in ("both", "source", "reflection"):
        raise ValueError("Expected both, source or reflection")
    ids = np.zeros(count, dtype=np.int32)
    names, selected = {}, []
    for name, row in parts.items():
        if not isinstance(row, dict):
            raise ValueError("Invalid part record")
        start, n, mirror = (row.get(k) for k in ("first_face", "face_count", "mirrored"))
        if (type(start) is not int or type(n) is not int or type(mirror) is not bool
                or start < 0 or n <= 0 or start+n > count or ids[start:start+n].any()
                or (mirror and n % 2)):
            raise ValueError("Invalid or overlapping surface ranges")
        sides = ("source", "reflection") if mirror else ("source",)
        width = n // len(sides)
        for side in sides:
            key = len(names)+1
            names[key] = dict(part=name, half=side, first_face=start, face_count=width)
            ids[start:start+width] = key
            if name == part and half in ("both", side):
                if region is None:
                    selected.append(key)
                else:
                    labels = row.get("regions", [])
                    if (not isinstance(region, str) or not isinstance(labels, list)
                            or len(labels) != width or region not in labels):
                        raise ValueError("Choose an existing skin region on this part")
                    names[key+1] = dict(part=name, half=side, region=region)
                    ids[start:start+width][np.asarray(labels) == region] = key+1
                    selected.append(key+1)
            start += width
    if not selected or not ids.all():
        raise ValueError("Missing requested half or incomplete surface ranges")
    return ids, names, selected


def _encode(vertices, faces, colors):
    raw = encode_model(dict(vertices=vertices, faces=faces, colors=colors))
    decoded = decode_model(raw)
    if not all(np.array_equal(decoded[k], v) for k, v in
               (("vertices", vertices), ("faces", faces), ("colors", colors))):
        raise ValueError("Focus probe changed during encoding")
    return raw


def _variants(raw, mesh, ids, names, selected, shift):
    v, f = np.asarray(mesh["vertices"]), np.asarray(mesh["faces"])
    chosen = np.isin(ids, selected)
    layers = {"colour": raw, "clay": _encode(v, f, np.full(len(f), 62))}
    for label, value in (("dark", _DARK), ("light", _LIGHT)):
        layers[label] = _encode(v, f, np.full(len(f), value))
        layers["solo_"+label] = _encode(v, f[chosen], np.full(chosen.sum(), value))
    for bit in range(len(names).bit_length()):
        layers[f"bit{bit}"] = _encode(v, f, np.where(ids & (1 << bit), _LIGHT, _DARK))
    # Independent focal pass checks the per-half decoding against a direct repaint.
    layers["marked"] = _encode(v, f, np.where(chosen, _LIGHT, _DARK))
    if shift is not None:
        moved = v.copy()
        for key in selected:
            own = ids == key
            idx = np.unique(f[own])
            if np.intersect1d(idx, f[~own]).size:
                raise ValueError("Shift would pull a welded neighbour. Omit shift and redraw the shared boundary")
            x, y, z = shift
            moved[idx] += [-x if names[key]["half"] == "reflection" else x, -z, y]
        layers["trial"] = _encode(moved, f, mesh["colors"])
        for label, value in (("dark", _DARK), ("light", _LIGHT)):
            layers["trial_"+label] = _encode(moved, f, np.where(chosen, value, _DARK))
            layers["trial_solo_"+label] = _encode(moved, f[chosen], np.full(chosen.sum(), value))
    return layers


def _diff(a, b):
    return np.any(np.asarray(a) != np.asarray(b), axis=2)


def _touch(mask):
    return bool(mask[[0, -1]].any() or mask[:, [0, -1]].any())


def _read_ids(frames, count, selected):
    dark, light = frames["dark"], frames["light"]
    painted = _diff(dark, light)
    ids = np.zeros(painted.shape, dtype=np.int32)
    for bit in range(count.bit_length()):
        layer = frames[f"bit{bit}"]
        one = _diff(layer, dark)
        if (one & _diff(layer, light)).any():
            raise ValueError("Unstable probe pixels across native passes")
        ids |= one.astype(np.int32) << bit
    if (ids.max() > count or not np.array_equal(painted, ids != 0)
            or not np.array_equal(np.isin(ids, selected), _diff(frames["marked"], dark))):
        raise ValueError("Ambiguous native surface attribution")
    return ids


def _rank(mask, ids, names):
    keys, counts = np.unique(ids[mask & (ids != 0)], return_counts=True)
    return [dict(names[int(key)], pixels=int(n)) for key, n in
            sorted(zip(keys, counts), key=lambda row: -int(row[1]))]


def _metrics(seen, solo):
    return dict(visible_px=int(seen.sum()), alone_px=int(solo.sum()),
                covered_px=int((solo & ~seen).sum()), outside_alone_px=int((seen & ~solo).sum()),
                touches_edge=_touch(solo | seen))


def _measure(frames, names, selected):
    ids = _read_ids(frames, len(names), selected)
    seen = np.isin(ids, selected)
    solo = _diff(frames["solo_dark"], frames["solo_light"])
    covered = solo & ~seen
    pad = np.pad(seen, 1)
    adjacent = (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]) & ~seen
    row = _metrics(seen, solo)
    row.update(covering=_rank(covered, ids, names), unassigned_px=int((covered & (ids == 0)).sum()),
               adjacent=_rank(adjacent, ids, names), model_edge=_touch(ids != 0))
    overlay = np.asarray(frames["colour"]).copy()
    overlay[seen] = (26, 232, 232)
    overlay[covered] = (255, 127, 28)
    overlay[covered & (ids == 0)] = (255, 0, 255)
    if "trial" in frames:
        trial = _diff(frames["trial_dark"], frames["trial_light"])
        alone = _diff(frames["trial_solo_dark"], frames["trial_solo_light"])
        row["trial"] = _metrics(trial, alone)
        row["trial"]["visible_delta_px"] = int(trial.sum()) - row["visible_px"]
    return row, Image.fromarray(overlay)


def _advice(rows):
    if any(r["model_edge"] or r["unassigned_px"] or any(
            s["touches_edge"] or s["outside_alone_px"] or not s["alone_px"]
            for s in ([r, r["trial"]] if "trial" in r else [r])) for r in rows.values()):
        return "Inconclusive projection. Check clipping, empty masks and registration before editing."
    yaw, worst = max(rows.items(), key=lambda item: item[1]["covered_px"] / item[1]["alone_px"])
    if worst["covering"]:
        p = worst["covering"][0]
        note = (f'Yaw {yaw}: inspect {p["part"]} ({p["half"]}) at the orange patch. '
                'If the overlap is unintended, recess its edge or advance the focus with its socket.')
    else:
        note = "No other surface covers the selected projection. Check size and shared contours in clay."
    covering = {(item["part"], item["half"]) for item in worst["covering"]}
    for item in worst["adjacent"]:
        if (item["part"], item["half"]) not in covering:
            note += (f' At yaw {yaw}, {item["part"]} ({item["half"]}) touches the outline '
                     'without covering it. Test a gap separately in clay.')
            break
    if "trial" in worst:
        deltas = [r["trial"]["visible_delta_px"] for r in rows.values()]
        tangent = any(
            (p["part"], p["half"]) not in {(c["part"], c["half"]) for c in r["covering"]}
            for r in rows.values() for p in r["adjacent"])
        if min(deltas) < 0:
            note += " The shift loses pixels in at least one view. Try reshaping the boundary instead."
        elif tangent:
            note += (" A pixel gain cannot resolve this tangent. Do not adopt the translation "
                     "until you inspect the trial outline and its attachment in both views.")
        elif max(deltas) > 0:
            note += " More pixels are exposed. Check for a broken join and any change in apparent size."
        else:
            note += " The shift does not increase exposed pixels."
    return note


def _capture(tmp, arena, cache, pack, layers, yaws, size, scale, ambient, contrast):
    # One temporary fxpack cache for all passes. Same camera as npc_study.
    manifest = {"models": {}, "npcs": {}}
    actors = {}
    for i, (label, raw) in enumerate(layers.items()):
        path = tmp / f"{label}.bin"
        path.write_bytes(raw)
        mid, npc = 66880+i, 19880+i
        manifest["models"][str(mid)] = str(path.resolve())
        manifest["npcs"][str(npc)] = dict(name="focus", models=[mid], size=size, scale=[scale]*2,
                                           ambient=ambient, contrast=contrast, zbuffer=True)
        actors[label] = npc
    spec = tmp / "manifest.json"
    spec.write_text(json.dumps(manifest), encoding="utf8")
    staged = tmp / "cache"
    native._run_cmd([paths.best_python(), "-I", "-B", str(pack), str(cache), str(staged), str(spec)])
    bx, by = 1825-size//2, 3107-size//2
    a = 150*math.tau/2048
    lines = ["size 512 334", "focal 256",
             f"camera {bx+size/2} {by+size/2} 0 {1050*math.cos(a):.4f} {1050*math.sin(a):.4f} 250",
             "pin", f"player {bx-2} {by} 0 1024 -"]
    for yaw in yaws:
        yield str(yaw), {label: native._arena_shot(
            arena, staged, [*lines, f"npc {npc} {bx} {by} {yaw}"], tmp, tick=1)
            for label, npc in actors.items()}


def inspect_boss_focus(model_bins, out_dir, *, boss_focus, npc_scale=128, ambient=0, contrast=0):
    """Inspect one authored static boss. Use as a separate render_native_fortis mode."""
    if not isinstance(model_bins, list) or len(model_bins) != 1:
        raise ValueError("Supply one build_cad_asset colour bin and its adjacent surface manifest")
    if not isinstance(boss_focus, dict) or set(boss_focus) - {"part", "half", "pair", "shift", "region"}:
        raise ValueError("Expected boss_focus with part and optional half, pair, shift")
    if any(type(v) is not int for v in (npc_scale, ambient, contrast)) or not (
            1 <= npc_scale <= 65535 and -128 <= ambient <= 127 and -128 <= contrast <= 127):
        raise ValueError("Invalid NPC scale or stored lighting")
    pair, shift = boss_focus.get("pair", "quarters"), boss_focus.get("shift")
    if not isinstance(pair, str) or pair not in _PAIRS:
        raise ValueError("Choose quarters or profiles")
    if shift is not None and (not isinstance(shift, list) or len(shift) != 3 or
                              any(type(u) is not int for u in shift) or not any(shift)):
        raise ValueError("Use a nonzero integer shift [x,y,z] in author units")
    out = Path(out_dir)
    if out.exists():
        raise FileExistsError("Use a fresh output path for each focus study")
    source = Path(model_bins[0])
    raw = source.read_bytes()
    meta = source.with_suffix(".surfaces.json").read_bytes()
    record = json.loads(meta)
    size = record.get("recipe", {}).get("size_tiles")
    if type(size) is not int or not 1 <= size <= 16 or record.get("model_sha256") != hashlib.sha256(raw).hexdigest():
        raise ValueError("Invalid or stale surface manifest")
    mesh = decode_model(raw)
    if _encode(mesh["vertices"], mesh["faces"], mesh["colors"]) != raw:
        raise ValueError("Requires an unmodified static boss surface build")
    ids, names, selected = _labels(record.get("parts"), len(mesh["faces"]), boss_focus.get("part"),
                                    boss_focus.get("half", "both"), boss_focus.get("region"))
    deps = dict(OSRS_ARENA_VIEW=paths.get_arena_view_exe(), OSRS_CACHE_239=paths.get_rev239_cache_dir(),
                OSRS_FXPACK_PY=paths.get_fxpack_py())
    missing = [key for key, value in deps.items() if not value]
    if missing:
        return dict(ok=False, status="unavailable", missing=missing)
    layers = _variants(raw, mesh, ids, names, selected, shift)
    out.mkdir(parents=True)
    rows = {}
    with tempfile.TemporaryDirectory(dir=out.resolve(), prefix="stage_") as td:
        for yaw, frames in _capture(Path(td), *deps.values(), layers, _PAIRS[pair], size,
                                    npc_scale, ambient, contrast):
            row, frames["overlay"] = _measure(frames, names, selected)
            row["files"] = {}
            for key in ("colour", "clay", "overlay", "trial"):
                if key in frames:
                    dest = out / f"{yaw}-{key}.png"
                    frames[key].save(dest)
                    row["files"][key] = str(dest)
            rows[yaw] = row
    result = dict(ok=True, status="diagnostic_only", model_sha256=record["model_sha256"],
                  manifest_sha256=hashlib.sha256(meta).hexdigest(), boss_focus=boss_focus,
                  selected=[names[k] for k in selected], size_tiles=size, npc_scale=npc_scale,
                  ambient=ambient, contrast=contrast, renderer="arena_view_rev239", focal=256,
                  pitch=150, views=rows, suggestion=_advice(rows),
                  note="Cyan exposed, orange covered, magenta unresolved. Trial moves only the selected geometry. "
                       "Check intended recesses, far halves, joins and four player sightlines separately.")
    (out / "focus.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    return result
