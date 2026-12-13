"""Quick scale counterfactuals in the shipped native renderer. No production writes."""
from pathlib import Path
import hashlib
import json
import tempfile

from . import native_renderer as native, paths
from .creature_read import player_relation
from .npc_fit import _views


SCALE_TOOL = {
    "name": "scout_creature_scale",
    "description": ("Compare two or three visual scales at one square footprint in four adjacent native views. "
                    "Returns measured player coverage and image paths. Recheck the chosen definition in all twelve views."),
    "inputSchema": {
        "type": "object", "additionalProperties": False,
        "required": ["model_bin", "size_tiles", "scales", "out_dir"],
        "properties": {
            "model_bin": {"type": "string"}, "out_dir": {"type": "string"},
            "size_tiles": {"type": "integer", "minimum": 1, "maximum": 6},
            "scales": {"type": "array", "minItems": 2, "maxItems": 3, "uniqueItems": True,
                       "items": {"type": "integer", "minimum": 1, "maximum": 512}},
            "ambient": {"type": "integer"}, "contrast": {"type": "integer"},
        }
    }
}


def scout_creature_scale(model_bin, size_tiles, scales, out_dir, ambient=0, contrast=0):
    from .osrs_codec import decode_model
    if type(size_tiles) is not int or not 1 <= size_tiles <= 6:
        raise ValueError("Choose a supported square footprint of one to six tiles")
    if not isinstance(scales, list) or not 2 <= len(scales) <= 3 or (
            any(type(s) is not int or not 1 <= s <= 512 for s in scales) or len(set(scales)) != len(scales)):
        raise ValueError("Compare two or three distinct integer scales between 1 and 512")
    if any(type(v) is not int or not -128 <= v <= 127 for v in (ambient, contrast)):
        raise ValueError("Use stored ambient and contrast")
    arena, cache, pack = paths.get_arena_view_exe(), paths.get_rev239_cache_dir(), paths.get_fxpack_py()
    if not arena or not cache or not pack:
        return dict(ok=False, status="unavailable", missing=[
            k for k, v in (("OSRS_ARENA_VIEW", arena), ("OSRS_CACHE_239", cache), ("OSRS_FXPACK_PY", pack)) if not v])
    dest = Path(out_dir).resolve()
    raw = Path(model_bin).read_bytes()
    if not decode_model(raw)["faces"]:
        raise ValueError("Need one nonempty native body")
    dest.mkdir(parents=True, exist_ok=False)
    trials = {k: {} for k in scales}
    hashes = {}
    with tempfile.TemporaryDirectory(prefix="scale_") as work:
        tmp = Path(work)
        model = tmp/"body.bin"
        model.write_bytes(raw)
        recipe = tmp/"manifest.json"
        ids = {scale: 19880+i for i, scale in enumerate(scales)}
        definitions = {npc: dict(name="trial", models=[66880], size=size_tiles, scale=[s, s],
                                 ambient=ambient, contrast=contrast, recolor=[], zbuffer=True)
                       for s, npc in ids.items()}
        recipe.write_text(json.dumps(dict(npcs=definitions, models={66880: str(model)})), encoding="utf8")
        stage = tmp/"staged"
        native._run_cmd([paths.best_python(), "-I", "-B", str(pack), str(cache), str(stage), str(recipe)])

        def shot(stem, camera, actors):
            result = native._arena_shot(arena, stage, camera+actors, tmp, tick=1)
            file = dest/(stem+".png")
            result.save(file)
            hashes[file.name] = hashlib.sha256(file.read_bytes()).hexdigest()
            return result

        for name, (bx, by), (px, py), yaw in _views(size_tiles):
            if name not in {"south-1024", "north-2", "west-1536", "east-512"}:
                continue
            camera = ["size 1256 708", "focal 1085", f"camera {px+.5} {py+.5} {(-8*yaw)%16384} 1210 1206 50", "pin"]
            p = f"player {px} {py} 0 1024 -"
            empty = shot(name+"-empty", camera, [])
            solo = shot(name+"-player", camera, [p])
            for scale, npc in ids.items():
                n = f"npc {npc} {bx} {by} 0"
                stem = f"{name}-{scale}"
                single = shot(stem+"-npc", camera, [n])
                both = shot(stem+"-both", camera, [p,n])
                stats = player_relation(empty, solo, single, both)
                trials[scale][name] = dict(**stats, tile=[px, py], anchor=[bx, by], frame=stem+"-both.png")
    report = dict(status="scouted", model_sha256=hashlib.sha256(raw).hexdigest(),
                  size_tiles=size_tiles, scales=scales, ambient=ambient, contrast=contrast, trials=trials,
                  sha256=hashes, camera=dict(lens=1085, viewport=[1256,708], distance=1210, elevation=1206, target_up=50, tick=1))
    receipt = dest/"scale.json"
    receipt.write_text(json.dumps(report, indent=2), encoding="utf8")
    summary = []
    for scale, rows in trials.items():
        view = min(rows, key=lambda k:rows[k]["remaining"])
        summary.append(dict(scale=scale, worst=view, **rows[view]))
    return dict(ok=True, status="scouted", model_sha256=report["model_sha256"], receipt=str(receipt),
                trials=summary, next="Inspect each frame and the actor layers. Use a full npc_fit and matching study before packaging.",
                limits="Only four cameras. Shadows may contribute. Different footprints need new source plans. No HUD, interaction or verdict.")
