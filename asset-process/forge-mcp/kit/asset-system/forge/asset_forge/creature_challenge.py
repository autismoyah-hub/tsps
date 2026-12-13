"""Extra native actor views for a covered footprint. The baseline alone selects the camera."""
import json
from pathlib import Path
import tempfile

from . import paths, native_renderer as native
from .npc_fit import _views
from .creature_read import _sha, player_relation
from .creature_change import _change, transitions
from .osrs_codec import decode_model


CHALLENGE_TOOL = {
    "name": "challenge_creature_view",
    "description": ("Replay paired bodies and the player at one contact. Retain an obstructed view and "
                    "turn the camera when too little player remains for a further loss test."),
    "inputSchema": {
        "type": "object", "additionalProperties": False,
        "required": ["original", "revision", "view", "out_dir", "size_tiles"],
        "properties": {
            **{k: {"type": "array", "items":{"type":"string"}, "minItems":1, "maxItems":16}
               for k in ("original","revision")},
            "view": {"enum": [k for k,*_ in _views(1)]}, "out_dir":{"type":"string"},
            "size_tiles":{"type":"integer","minimum":1,"maximum":6},
            "npc_scale":{"type":"integer","minimum":1,"maximum":65535},
            "ambient":{"type":"integer"}, "contrast":{"type":"integer"}
        },
    },
}


def _angles(yaw):
    return [yaw, *((yaw-yaw%256+k)%2048 for k in (192,320))]


def _room(row):
    return not row["outside_changes"] and row["visible"]*10 >= row["total"] > 0


def challenge_creature_view(original, revision, view, out_dir, size_tiles, npc_scale=128, ambient=0, contrast=0):
    if (any(type(v) is not int for v in (size_tiles,npc_scale,ambient,contrast))
            or not 1 <= size_tiles <= 6 or not 1 <= npc_scale <= 65535
            or not -128 <= ambient <= 127 or not -128 <= contrast <= 127):
        raise ValueError("Invalid footprint, definition scale or lighting")
    positions = {name:(a,b,yaw) for name,a,b,yaw in _views(size_tiles)}
    if view not in positions or any(not isinstance(files,list) or not 1 <= len(files) <= 16
                                    for files in (original,revision)):
        raise ValueError("Choose a native fit view and one to sixteen files per body")
    (bx,by),(px,py),yaw = positions[view]
    arena, cache, pack = paths.get_arena_view_exe(), paths.get_rev239_cache_dir(), paths.get_fxpack_py()
    if not arena or not cache or not pack:
        return dict(ok=False,status="unavailable",missing=[
            k for k,v in (("OSRS_ARENA_VIEW",arena),("OSRS_CACHE_239",cache),("OSRS_FXPACK_PY",pack)) if not v])
    dest = Path(out_dir).resolve()
    result = dict(view=view,anchor=[bx,by],tile=[px,py],size_tiles=size_tiles,npc_scale=npc_scale,
                  ambient=ambient,contrast=contrast,source_hashes={},frames={},trials=[],selected=None,
                  scope="Default lens, static tick one. Coverage may include shadows. "
                        "A clear comparison angle cannot excuse an earlier obstruction or prove click access.")
    with tempfile.TemporaryDirectory(prefix="player-") as td:
        tmp = Path(td)
        models, npcs = {}, {}
        for i, files in enumerate((original,revision)):
            keys, hashes = [], []
            for file in files:
                raw = Path(file).read_bytes()
                if not decode_model(raw)["faces"]:
                    raise ValueError("Empty body part")
                key = 66880+len(models)
                local = tmp/f"{key}.bin"
                local.write_bytes(raw)
                keys.append(key)
                hashes.append(_sha(raw))
                models[key] = str(local)
            npcs[19880+i] = dict(name="trial",models=keys,size=size_tiles,scale=[npc_scale]*2,
                                 ambient=ambient,contrast=contrast,recolor=[],zbuffer=True)
            result["source_hashes"][("original","revision")[i]] = hashes
        config = tmp/"manifest.json"
        config.write_text(json.dumps(dict(models=models,npcs=npcs)),encoding="utf-8")
        stage = tmp/"cache"
        dest.mkdir(parents=True,exist_ok=False)
        native._run_cmd([paths.best_python(),"-I","-B",str(pack),str(cache),str(stage),str(config)])
        player = f"player {px} {py} 0 1024 -"
        n, m = [f"npc {k} {bx} {by} 0" for k in npcs]
        for angle in _angles(yaw):
            camera = ["size 1256 708","focal 1085",f"camera {px+.5} {py+.5} {(-8*angle)%16384} 1210 1206 50","pin"]
            def shot(tag,*actors):
                im = native._arena_shot(arena,stage,camera+list(actors),tmp,tick=1)
                path = dest/f"{angle}-{tag}.png"
                im.save(path)
                result["frames"][path.name] = _sha(path.read_bytes())
                return im
            layers = (shot("empty"),shot("player",player),shot("original",n),shot("original-both",player,n))
            a = player_relation(*layers)
            selected = _room(a)
            pair = (shot("revision",m),shot("revision-both",player,m))
            b = player_relation(*layers[:2],*pair)
            change = _change(a,b)
            if change["state"] != "scene_changed":
                change["movement"] = transitions(layers,*pair)
            result["trials"].append(dict(yaw=angle,original=a,revision=b,change=change))
            if selected:
                result["selected"] = angle
                break
    result["status"] = ("insufficient_room" if result["selected"] is None else
                        "scene_changed" if change["state"] == "scene_changed" else "measured")
    receipt = dest/"challenge.json"
    receipt.write_text(json.dumps(result,indent=2),encoding="utf-8")
    return dict(result,receipt=str(receipt))
