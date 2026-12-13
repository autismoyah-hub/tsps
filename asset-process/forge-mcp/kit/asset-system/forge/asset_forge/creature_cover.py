"""Identify paint covering an adjacent player with logarithmically many native tint probes."""
import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np

from . import paths, native_renderer as native
from .creature_read import _frame, player_relation
from .npc_fit import _probe, _views


COVER_TOOL = {
    "name": "trace_creature_cover",
    "description": ("Name opaque surfaces covering the adjacent player in one default fit camera. "
                    "Paint-only counterfactuals plus direct confirmation of the leading part."),
    "inputSchema": {"type": "object", "additionalProperties": False,
                    "required": ["model_bin", "fit", "view", "out_dir"],
                    "properties": {**{k: {"type": "string"} for k in ("model_bin", "fit", "view", "out_dir")},
                                   "within": {"type": "string", "description": "Trace named skin regions of this part only."}}},
}


def decode_paint(original, all_tint, bits, count):
    """Per-pixel bit plane. Code zero is reserved for unresolvable pixels."""
    if len(bits) != count.bit_length() or not 1 <= count <= 1023:
        raise ValueError("Use one to 1023 named parts and a complete bit plane set")
    labels = np.zeros(original.shape[:-1], np.uint16)
    good = np.any(original != all_tint, axis=-1)
    for i, plane in enumerate(bits):
        changed = np.all(plane == all_tint, axis=-1)
        good &= changed | np.all(plane == original, axis=-1)
        labels |= changed.astype(np.uint16) << i
    labels[~good | (labels > count)] = 0
    return labels


def trace_creature_cover(model_bin, fit, view, out_dir, within=None):
    path = Path(model_bin).resolve(strict=True)
    sha = lambda data: hashlib.sha256(data).hexdigest()
    digest = sha(path.read_bytes())
    meta = json.loads(path.with_suffix(".surfaces.json").read_bytes())
    names = sorted(meta["parts"])
    if within is not None:
        if not isinstance(within, str) or within not in names or not meta["parts"][within].get("regions"):
            raise ValueError("Choose a named skin with regions")
        names = sorted(set(meta["parts"][within]["regions"]))
    size = meta["recipe"]["size_tiles"]
    if meta["model_sha256"] != digest or type(size) is not int or not 1 <= size <= 16 or not 1 <= len(names) <= 1023:
        raise ValueError("Use a matching named surface build")
    receipt = Path(fit)/"fit.json"
    info = json.loads(receipt.read_bytes())
    expected = dict(ok=True, model_sha256s=[digest], size_tiles=size, peer_npc_id=None,
                    renderer_mode="native_rev239_arena_view", npc_fit="default", viewport=[1256, 708],
                    lens=1085, distance=1210, elevation=1206, target_up=50, tick=1)
    if any(info[k] != v for k, v in expected.items()):
        raise ValueError("Use a default native fit of this model and footprint")
    scale, ambient, contrast = [info[k] for k in ("npc_scale", "ambient", "contrast")]
    if (any(type(v) is not int for v in (scale, ambient, contrast)) or
            not 1 <= scale <= 65535 or not -128 <= ambient <= 127 or not -128 <= contrast <= 127):
        raise ValueError("Invalid scale or lighting")
    placement = {k: (origin, tile, yaw) for k, origin, tile, yaw in _views(size)}
    if view not in placement:
        raise ValueError("Choose a view name from the fit receipt")
    origin, tile, yaw = placement[view]
    row = info["views"][view]
    if row["anchor"] != list(origin) or row["tile"] != list(tile) or row["yaw"] != yaw:
        raise ValueError("Camera mismatch")
    frames = [_frame(fit, view+"-"+k, row["sha256"][k]) for k in ("empty", "player", "npc", "both")]
    if any(im.size != (1256, 708) for im in frames):
        raise ValueError("Use full fit layers")
    relation = player_relation(*frames)
    result = dict(view=view, within=within, model_sha256=digest, fit_sha256=sha(receipt.read_bytes()), player=relation,
                  npc_edges=row["npc_edges"], status="unresolved", surfaces=[], unresolved=relation["hidden"],
                  limits="Visible paint only. Check underlying surfaces, shadows, clipping and other views before editing.")
    if relation["outside_changes"]:
        return dict(result, next="Resolve scene drift before probing the paint.")
    if not relation["hidden"]:
        return dict(result, status="no_confirmed_cover", next="Review ambiguous pixels, touching edges and HUD in play.")
    arena, cache, pack = paths.get_arena_view_exe(), paths.get_rev239_cache_dir(), paths.get_fxpack_py()
    if not arena or not cache or not pack:
        return dict(result, status="unavailable", missing=[
            k for k, v in (("OSRS_ARENA_VIEW", arena), ("OSRS_CACHE_239", cache), ("OSRS_FXPACK_PY", pack)) if not v])
    bg, p, n, b = map(np.asarray, frames)
    hidden = (np.any(bg != p, axis=2) & np.any(bg != n, axis=2) &
              np.all(b == n, axis=2) & np.any(p != b, axis=2))
    dest = Path(out_dir).resolve()
    dest.mkdir(parents=True, exist_ok=False)
    record = dict(names=names, frames={})
    bx, by = origin
    px, py = tile
    camera = ["size 1256 708", "focal 1085", f"camera {px+.5} {py+.5} {(-8*yaw)%16384} 1210 1206 50", "pin"]
    with tempfile.TemporaryDirectory(prefix="forge_cover_") as d:
        tmp = Path(d)

        def stage(groups, key):
            models, npcs, idx = {}, {}, {}
            for j, (label, parts) in enumerate(groups.items()):
                raw = path.read_bytes() if parts is None else _probe(path, parts, within=within)[0]
                file = tmp/(label+".bin")
                file.write_bytes(raw)
                models[66880+j] = str(file)
                idx[label] = 19880+j
                npcs[19880+j] = dict(name="trace", models=[66880+j], size=size, scale=[scale, scale],
                                     ambient=ambient, contrast=contrast, recolor=[], zbuffer=True)
                record["frames"][label] = dict(parts=parts, model_sha256=sha(raw))
            spec = tmp/(key+".json")
            spec.write_text(json.dumps(dict(models=models, npcs=npcs)), encoding="utf8")
            target = tmp/key
            native._run_cmd([paths.best_python(), "-I", "-B", str(pack), str(cache), str(target), str(spec)])

            def capture(label):
                shot = native._arena_shot(arena, target, camera+[f"npc {idx[label]} {bx} {by} 0"], tmp, tick=1)
                file = dest/(label+".png")
                shot.save(file)
                record["frames"][label]["sha256"] = sha(file.read_bytes())
                return np.asarray(shot)
            return capture

        planes = {f"bit{i}": [part for j, part in enumerate(names, 1) if j & (1 << i)]
                  for i in range(len(names).bit_length())}
        render = stage({"replay": None, "all": names, **planes}, "main")
        if not np.array_equal(render("replay"), n):
            raise ValueError("NPC replay drifted from the fit. Rerender the default fit.")
        tint = render("all")[hidden]
        labels = decode_paint(n[hidden], tint, [render(k)[hidden] for k in planes], len(names))
        ranked = sorted(((names[i-1], int(v)) for i, v in enumerate(np.bincount(labels)) if i and v),
                        key=lambda entry: -entry[1])
        if ranked:
            first = ranked[0][0]
            direct = stage({"direct": [first]}, "check")("direct")[hidden]
            observed = np.any(direct != n[hidden], axis=1)
            matched = labels == names.index(first)+1
            result["direct_disagreement"] = int(np.count_nonzero(observed != matched))
            if not result["direct_disagreement"]:
                regions = [{"region" if within else "part": k, "pixels": v} for k, v in ranked]
                result.update(status="localized", surfaces=regions,
                              unresolved=int((labels == 0).sum()),
                              next="Inspect the leading part in boss_focus. Test one reversible edit, then compare every player side.")
    if result["status"] == "unresolved":
        result["next"] = "Check shadows and paint ties. Keep the original until a single-part probe agrees."
    output = dest/"cover.json"
    output.write_text(json.dumps(dict(**record, **result), indent=2), encoding="utf8")
    return dict(result, receipt=str(output))
