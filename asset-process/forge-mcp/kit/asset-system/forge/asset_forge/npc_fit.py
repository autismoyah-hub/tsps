"""Player-centred Fortis measurements. No HUD, collision simulation or art verdict."""
from __future__ import annotations

import hashlib
import json
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from . import native_renderer as native, paths
from .osrs_codec import decode_model, encode_model

LENSES = {"default": 1085, "wide": 820}


def _views(size):
    # Keep the same central tile on odd footprints. Take the eastern or
    # northern middle tile for an even edge, recording the exact coordinates.
    x, y = 1824, 3111
    bx, by = x - size // 2, y - size // 2
    for side, px, py, angles in (
        ("south", x, by - 1, (2, 256, 768, 1024, 1280, 1792)),
        ("north", x, by + size, (2, 1024)),
        ("east", bx + size, y, (512, 1536)),
        ("west", bx - 1, y, (512, 1536)),
    ):
        for yaw in angles:
            yield f"{side}-{yaw}", (bx, by), (px, py), yaw


def _probe(model: Path, names: list[str], *, within=None):
    """Create a diagnostic copy. Keep geometry, ordering and render flags identical."""
    if (not isinstance(names, list) or not names or
            any(not isinstance(n, str) or not n.strip() for n in names) or len(set(names)) != len(names)):
        raise ValueError("probe_parts must contain distinct surface names")
    raw = model.read_bytes()
    source = model.with_suffix(".surfaces.json").read_bytes()
    record = json.loads(source)
    if record.get("model_sha256") != hashlib.sha256(raw).hexdigest():
        raise ValueError("Surface manifest does not match the NPC model")
    mesh = decode_model(raw)
    parts = record.get("parts")
    if not isinstance(parts, dict) or not (set(names) if within is None else {within}).issubset(parts):
        raise ValueError("Unknown surface in probe_parts")
    if any(mesh.get("alphas") or []) or any(t != -1 for t in mesh.get("face_textures") or []):
        raise ValueError("Only opaque, untextured surfaces support a visibility probe")
    count = len(mesh["faces"])
    assigned = set()
    chosen = set()
    for part, span in parts.items():
        if not isinstance(span, dict):
            raise ValueError("Invalid surface record")
        start, length = span.get("first_face"), span.get("face_count")
        if (type(start) is not int or type(length) is not int or
                start < 0 or length < 1 or start + length > count):
            raise ValueError("Invalid surface face range")
        indices = range(start, start + length)
        if not assigned.isdisjoint(indices):
            raise ValueError("Overlapping surface face ranges")
        assigned.update(indices)
        if within is not None and part == within:
            labels = span.get("regions", []) * (2 if span.get("mirrored") else 1)
            if len(labels) != length or not set(names) <= set(labels):
                raise ValueError("Unknown or incomplete surface regions")
            chosen.update(i for i, label in zip(indices, labels) if label in names)
        elif within is None and part in names:
            chosen.update(indices)
    if len(assigned) != count:
        raise ValueError("Incomplete surface ranges")
    for i in chosen:
        # Opposite hue, high saturation, mid value. Retain all face metadata.
        mesh["colors"][i] = ((mesh["colors"][i] ^ 0x8000) & 0xfc00) | (7 << 7) | 64
    probe = encode_model(mesh)
    if decode_model(probe) != mesh:
        raise ValueError("Diagnostic model did not round trip")
    return probe, dict(parts=names, face_count=len(chosen),
                       surface_sha256=hashlib.sha256(source).hexdigest(),
                       probe_sha256=hashlib.sha256(probe).hexdigest())


def _measure(empty, player, npc, both, probe=None):
    """Count only unique colour matches. Keep ambiguous pixels out of both classes."""
    if len({(im.mode, im.size) for im in (empty, player, npc, both)}) != 1 or empty.mode != "RGB":
        raise ValueError("Expected matching RGB layers")
    bg, p, n, b = map(np.asarray, (empty, player, npc, both))
    pm = np.any(p != bg, axis=2)
    nm = np.any(n != bg, axis=2)
    if not pm.any() or not nm.any():
        raise ValueError("No player or NPC difference against the empty view")
    same_p = np.all(b == p, axis=2)
    same_n = np.all(b == n, axis=2)
    seen = pm & same_p & ~same_n
    hidden = pm & nm & same_n & ~same_p
    unknown = pm & ~(seen | hidden)
    y, x = np.nonzero(nm)
    w, h = empty.size
    box = [int(x.min()), int(y.min()), int(x.max()) + 1, int(y.max()) + 1]
    edges = [k for k, a, limit in zip(("left", "top", "right", "bottom"), box, (0, 0, w, h)) if a == limit]
    extra = {}
    if probe is not None:
        if probe.size != npc.size or probe.mode != npc.mode:
            raise ValueError("Mismatched probe layer")
        delta = np.any(np.asarray(probe) != n, axis=2)
        extra = dict(probe_px=int(delta.sum()), probe_hidden_px=int((delta & hidden).sum()),
                     probe_outside_npc_px=int((delta & ~nm).sum()))
    return dict(player_px=int(pm.sum()), visible_px=int(seen.sum()), hidden_px=int(hidden.sum()),
                ambiguous_px=int(unknown.sum()), npc_px=int(nm.sum()), npc_box=box, npc_edges=edges,
                outside_player_changes=int((~pm & ~same_n).sum()), **extra)


def render_npc_fit(model_bins, out_dir, *, npc_fit, size_tiles, npc_scale=128,
                   ambient=0, contrast=0, peer_npc_id=None, probe_parts=None):
    """Four fixed layers per angle in the native rev-239 renderer, at tick one."""
    if not isinstance(npc_fit, str) or npc_fit not in LENSES:
        raise ValueError("Choose default or wide for npc_fit")
    if type(size_tiles) is not int or not 1 <= size_tiles <= 16:
        raise ValueError("Invalid size_tiles")
    if not isinstance(model_bins, list) or bool(model_bins) == (peer_npc_id is not None):
        raise ValueError("Supply custom model_bins or one peer_npc_id")
    if probe_parts is not None and len(model_bins) != 1:
        raise ValueError("probe_parts requires one authored model")
    if any(type(v) is not int for v in (npc_scale, ambient, contrast)) or not (
            1 <= npc_scale <= 65535 and -128 <= ambient <= 127 and -128 <= contrast <= 127):
        raise ValueError("Invalid NPC scale or stored lighting")
    if peer_npc_id is not None and (type(peer_npc_id) is not int or not 0 <= peer_npc_id < 65535
                                    or (npc_scale, ambient, contrast) != (128, 0, 0)):
        raise ValueError("A cached NPC requires a valid ID and owns its scale and lighting")
    arena, cache = paths.get_arena_view_exe(), paths.get_rev239_cache_dir()
    pack = paths.get_fxpack_py() if model_bins else None
    if not arena or not cache or (model_bins and not pack):
        return {"ok": False, "status": "unavailable", "missing": [
            k for k, v in (("OSRS_ARENA_VIEW", arena), ("OSRS_CACHE_239", cache),
                           ("OSRS_FXPACK_PY", pack or not model_bins)) if not v]}
    bins = [Path(p).resolve(strict=True) for p in model_bins]
    if probe_parts is not None:
        diagnostic, metadata = _probe(bins[0], probe_parts)
    out = Path(out_dir)
    if out.exists() and any(out.iterdir()):
        raise ValueError("Use a new output directory for every fit test")
    out.mkdir(parents=True, exist_ok=True)
    lens = LENSES[npc_fit]
    hashes = [hashlib.sha256(p.read_bytes()).hexdigest() for p in bins]
    views = {}
    with tempfile.TemporaryDirectory(prefix="forge_fit_") as td:
        tmp = Path(td)
        npc = peer_npc_id
        if probe_parts is not None:
            stage = tmp / "probe"
            stage.mkdir()
            alt = stage / "tint.bin"
            alt.write_bytes(diagnostic)
            probe_cache, probe_npc = native._pack_temp_npc_cache(
                [alt], src_cache=cache, fxpack_py=pack, tmp_root=stage, size_tiles=size_tiles,
                scale=(npc_scale, npc_scale), ambient=ambient, contrast=contrast)
        if bins:
            cache, npc = native._pack_temp_npc_cache(
                bins, src_cache=cache, fxpack_py=pack, tmp_root=tmp, size_tiles=size_tiles,
                scale=(npc_scale, npc_scale), ambient=ambient, contrast=contrast)
        # One cache per subject. _arena_shot creates a unique folder per process.
        def capture(row):
            name, (bx, by), (px, py), yaw = row
            base = ["size 1256 708", f"focal {lens}",
                    f"camera {px+.5} {py+.5} {(-8*yaw) % 16384} 1210 1206 50", "pin"]
            p = f"player {px} {py} 0 1024 -"
            n = f"npc {npc} {bx} {by} 0"
            frames, digests = [], {}
            layers = [("empty", cache, []), ("player", cache, [p]), ("npc", cache, [n]), ("both", cache, [p, n])]
            if probe_parts is not None:
                layers.append(("probe", probe_cache, [f"npc {probe_npc} {bx} {by} 0"]))
            for layer, scene, actors in layers:
                im = native._arena_shot(arena, scene, base + actors, tmp, tick=1)
                dest = out / f"{name}-{layer}.png"
                im.save(dest)
                digests[layer] = hashlib.sha256(dest.read_bytes()).hexdigest()
                frames.append(im)
            return name, dict(anchor=[bx, by], tile=[px, py], yaw=yaw, sha256=digests,
                              **_measure(*frames))

        with ThreadPoolExecutor(max_workers=3) as workers:
            views.update(workers.map(capture, _views(size_tiles)))
    report = dict(ok=True, status="captured", renderer_mode="native_rev239_arena_view",
                  scope="Player-only differences include shadows. No HUD, movement, collision or verdict.",
                  npc_fit=npc_fit, size_tiles=size_tiles, peer_npc_id=peer_npc_id, model_sha256s=hashes,
                  npc_scale=npc_scale if bins else None, ambient=ambient if bins else None,
                  contrast=contrast if bins else None, lens=lens, viewport=[1256, 708],
                  distance=1210, elevation=1206, target_up=50, tick=1, views=views)
    if probe_parts is not None:
        report["probe"] = {**metadata, "scope": "Tint difference on NPC-only frames. Check scene drift and unseen surfaces."}
    (out / "fit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
