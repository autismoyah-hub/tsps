"""Bind a staged court to an optional, self-contained, vacant TSPS map square."""
from __future__ import annotations

import json
from pathlib import Path
import struct
import tempfile

import numpy as np
from PIL import Image

from .native_renderer import _sha256_file
from .object_study import _integer
from .osrs_codec import decode_model
from .room_study import VIEWS, _cameras, _label, _layouts


def _touches(faces, low, high):
    """Clip triangles to an axis aligned box, including edge-only crossings."""
    low, high = np.array(low), np.array(high)
    possible = np.all((faces.max(axis=1) >= low) & (faces.min(axis=1) <= high), axis=1)
    for triangle in faces[possible]:
        polygon = list(triangle)
        for axis in range(3):
            for sign, limit in ((1, low[axis]), (-1, high[axis])):
                if not polygon:
                    break
                result = []
                a = polygon[-1]
                for b in polygon:
                    da = (a[axis] - limit)*sign
                    db = (b[axis] - limit)*sign
                    if (da < 0) != (db < 0):
                        result.append(a + (b-a)*(da/(da-db)))
                    if db >= 0:
                        result.append(b)
                    a = b
                polygon = result
        if polygon:
            return True
    return False


def _clearance(paths, pieces, solid, free, decks):
    """Inspect physical geometry separately from declared blocking flags."""
    tiles = np.asarray(sorted(free))
    bands = tiles * 128
    report = dict(probe_z=[24, 220], edge_inset=16, draw_tiles=24, free_tiles=len(tiles),
                  solid_overhangs=[], non_solid_intrusions=[], deck_conflicts=[], beyond_draw_radius=[],
                  scope="Triangle contact with inset tile prisms and declared deck boxes. "
                        "Draw distance uses anchors only. Confirm in the client.")
    placed = []
    for path, (key, piece) in zip(paths, pieces.items(), strict=True):
        binary = decode_model(path.read_bytes())
        rest = np.asarray(binary["vertices"], float)[:, [0, 2, 1]] * [1, 1, -1]
        indices = np.asarray(binary["faces"])
        for x, y, r in piece["at"]:
            w, h = piece["size"][::(-1 if r % 2 else 1)]
            world = rest.copy()
            for _ in range(r):
                world[:, :2] = world[:, [1, 0]] * [1, -1]
            world[:, :2] += [(2*x+w-1)*64, (2*y+h-1)*64]
            record = dict(piece=key, anchor=[x, y], rotation=r)
            distance = np.max(np.abs(tiles-[x,y]), axis=1)
            far = int(distance.argmax())
            if distance[far] > report["draw_tiles"]:
                report["beyond_draw_radius"].append(dict(record, worst_walkable=tiles[far].tolist(),
                                                        chebyshev=int(distance[far])))
            lo, hi = world.min(axis=0), world.max(axis=0)
            faces = world[indices]
            placed.append((record, faces, lo, hi))
            if hi[2] < 24 or lo[2] > 220:
                continue
            nearby = np.all((bands+48 >= lo[:2]) & (bands-48 <= hi[:2]), axis=1)
            hit = []
            for tx, ty in tiles[nearby].tolist():
                if _touches(faces, [128*tx-48,128*ty-48,24], [128*tx+48,128*ty+48,220]):
                    hit.append([tx, ty])
            if hit:
                category = "solid_overhangs" if key in solid else "non_solid_intrusions"
                report[category].append(dict(record, tiles=hit))
    # Decks can extend beyond the last walkable tile. Check their full horizontal
    # bounds even where the server refuses movement. Height is relative to ground.
    for deck, _, lo, hi in placed:
        if deck["piece"] not in decks:
            continue
        for other, faces, bottom, top in placed:
            if other["piece"] not in decks[deck["piece"]] or top[2] <= 0:
                continue
            if _touches(faces, [*lo[:2], 1], [*hi[:2], top[2]]):
                report["deck_conflicts"].append(dict(deck=deck, other=other))
    return report


def _frames(path, study, key):
    """Require both actors, player alone and empty room at the same five angles."""
    camera_input = {k: study[k] for k in ("player", "plane", "boss")}
    expected, _ = _cameras(camera_input, list(VIEWS))
    if study["plane"] != 0 or any(study["cameras"].get(k) != v for k, v in expected.items()):
        raise ValueError("Use the five standard ground-level room cameras")
    hashes = {}
    for view in VIEWS:
        group = set()
        for mode in ("play", "room", "empty"):
            tag = f"{key}-{mode}-{view}"
            frame = study["frames"].get(tag)
            if not frame:
                raise ValueError(f"Missing actor state {tag}")
            source = path.parent / (tag+".png")
            if frame["file"] != source.name or _sha256_file(source) != frame["sha256"]:
                raise ValueError(f"Missing or changed image for {tag}")
            with Image.open(source) as im:
                if im.format != "PNG" or im.size != (512, 334):
                    raise ValueError("Wrong native image dimensions")
                im.load()
            hashes[tag] = frame["sha256"]
            group.add(frame["sha256"])
        if len(group) != 3:
            raise ValueError(f"No visible frame change between actor states for {view}")
    return hashes


def _check_actions(actions, solid):
    if not isinstance(actions,dict) or not set(actions).issubset(solid):
        raise ValueError("Give actions only to named solid modules")
    for name, spec in actions.items():
        if not isinstance(spec,dict) or set(spec)!={"verb","message"}:
            raise ValueError("Each action needs verb and message")
        for field,limit in [("verb",16),("message",120)]:
            val = spec[field]
            if not isinstance(val,str) or not val.strip() or len(val)>limit or not val.isascii() or not val.isprintable() or any(c in val for c in "<>"):
                raise ValueError("Use plain short action text")
        if not spec["verb"].replace("-","").isalpha():
            raise ValueError("Use one verb")


def _services(scene, nav):
    """Link an option shared by a module to the walk testing a particular placement."""
    services = {}
    declarations = scene.get("actions", {})
    if not isinstance(declarations, dict):
        raise ValueError("Map solid module keys to actions")
    for name, spec in declarations.items():
        if not isinstance(spec, dict) or set(spec) != {"walk", "verb", "message"}:
            raise ValueError("Each scene action needs walk, verb and message")
        key = _label(spec["walk"])
        touch = scene["walks"].get(key, {}).get("touch")
        if not isinstance(touch, list) or len(touch) != 2 or touch[0] != name or type(touch[1]) is not int:
            raise ValueError(f"Action {name} needs a walk ending with touch on that module")
        row = nav["walks"][key]
        services[name] = dict(walk=key, placement=touch[1], verb=spec["verb"], message=spec["message"],
                              stop=list(row["path"][-1]) if row["path"] else None,
                              adjacent=row.get("adjacent") is True)
    _check_actions({k:dict(verb=v["verb"], message=v["message"]) for k,v in services.items()}, nav["solid"])
    return services


def _service_actions(services):
    actions = {}
    for name, row in services.items():
        if not row["stop"] or row["adjacent"] is not True:
            raise ValueError(f"Repair walk {row['walk']} to finish beside {name} before export")
        actions[name] = dict(verb=row["verb"], message=row["message"])
    return actions


def bind_room(paths, room, profile):
    fields = {"study", "key", "loc_start", "solid", "vacant_region", "walkable_rects"}
    if not isinstance(room, dict) or set(room) - {"deck_checks","actions","journey"} != fields:
        raise ValueError("Give a study, key, loc_start, solid keys, vacant_region and walkable_rects")
    key = _label(room["key"])
    start = _integer(room["loc_start"], 50000, 65535-len(paths))
    region = _integer(room["vacant_region"], 0, 65535)
    origin = [64*(region >> 8)+32, 64*(region & 255)+32]
    study_path = Path(room["study"])
    study = json.loads(study_path.read_bytes())
    if (study.get("renderer") != "native_rev239_arena_view" or study.get("ok") is not True
            or key not in study.get("layouts", {})):
        raise ValueError("Use an assembled native lair study")
    frames = _frames(study_path, study, key)
    paths = [Path(p) for p in paths]
    build = paths[0].parent / "build.json"
    report = json.loads(build.read_bytes())
    authored = report["profile"]
    if (report.get("ok") is not True or any(authored[k] != profile[k] for k in
            ("domain_id", "rev_era", "creativity", "scale", "palette_guard"))):
        raise ValueError("Use the same profile as the authored kit")
    names = list(report["pieces"])
    if paths != [build.parent/(k+".bin") for k in names]:
        raise ValueError("Supply the complete kit in build order")
    solid = room["solid"]
    if (not isinstance(solid, list) or len(set(solid)) != len(solid)
            or not set(solid).issubset(names)):
        raise ValueError("Give the unique names of the solid pieces")
    rects = room["walkable_rects"]
    if not isinstance(rects, list) or not 1 <= len(rects) <= 256:
        raise ValueError("Supply local walkable rectangles for the vacant map square")
    for a, b, c, d in rects:
        if (_integer(a,-31,30) > _integer(c,-31,30) or _integer(b,-31,30) > _integer(d,-31,30)):
            raise ValueError("Use inclusive west, south, east, north bounds")
    pieces = study["layouts"][key]["pieces"]
    if set(pieces) != set(names):
        raise ValueError("Build and study use different kits")
    items = []
    for name, path in zip(names, paths):
        part = report["pieces"][name]
        record = pieces[name]
        if (any(record.get(k) != part[k] for k in ("sha256", "at", "shape", "size", "scale",
                                                    "ambient", "contrast", "recolor"))
                or record["scale"] != 128 or record["recolor"] or record["shape"] != 10
                or record["sha256"] != _sha256_file(path)):
            raise ValueError(f"{name} must be a matching unscaled type 10 piece, without recolouring")
        items.append(dict(key=name, model=str(path), **{k:v for k,v in record.items() if k != "sha256"}))
    with tempfile.TemporaryDirectory() as tmp:
        _layouts({key:items}, Path(tmp), origin)
    used, blocked = set(), set()
    for name, part in pieces.items():
        for x, y, r in part["at"]:
            w, h = part["size"]
            if r % 2:
                w, h = h, w
            if (x,y) in used or x+w > 32 or y+h > 32:
                raise ValueError("Use one placement per anchor inside the square")
            used.add((x,y))
            if name in solid:
                blocked.update((x+i,y+j) for i in range(w) for j in range(h))
    boss = study["boss"]
    center = [p+boss["size"]//2 for p in boss["tile"]]
    player = [a-b for a,b in zip(study["player"], center)]
    if study["origin"] != center:
        raise ValueError("The layout origin differs from the staged actor")
    sw = -(boss["size"]//2)
    footprint = range(sw, sw+boss["size"])
    for x,y in [player] + [(i,j) for i in footprint for j in footprint]:
        if (x,y) in blocked or not any(a <= x <= c and b <= y <= d for a,b,c,d in rects):
            raise ValueError("Keep the staged player and boss footprint on walkable ground")
    actions = room.get("actions", {})
    _check_actions(actions, solid)
    if "service_points" in report:
        if actions != _service_actions(report["service_points"]):
            raise ValueError("Actions changed since compose_room. Preserve stage_room's room_kit")
        if solid != report["service_solid"] or rects != report["service_ground"]:
            raise ValueError("The action routes require their authored ground and solid modules")
    plan = {}
    if "journey" in report or "journey" in room:
        from .room_journey import journey
        scene, routes = (build.parent.parent/name for name in ("scene.json", "routes.json"))
        if (_sha256_file(scene) != report["scene_sha256"] or _sha256_file(routes) != report["route_sha256"]):
            raise ValueError("Rebuild the changed journey source")
        src, nav = json.loads(scene.read_bytes()), json.loads(routes.read_bytes())
        services = _services(src, nav)
        plan = journey(src, services, pieces, nav)
        if (not plan or report.get("service_points") != services or
                plan["journey"] != room.get("journey") or plan["journey"] != report.get("journey")):
            raise ValueError("Preserve the staged journey and service points")
    decks = room.get("deck_checks", {})
    if (not isinstance(decks, dict) or any(k not in names or not isinstance(v, list)
            or not v or k in v or any(other not in names for other in v) for k,v in decks.items())):
        raise ValueError("Map each deck to a list of other scenery keys to check")
    free = {(x,y) for a,b,c,d in rects for x in range(a,c+1) for y in range(b,d+1)} - blocked
    ordered = {key:pieces[key] for key in names}
    clearance = _clearance(paths, ordered, solid, free, decks)
    clearance["deck_checks"] = decks
    return dict(**plan, scope="local_file_consistency_only", model_sha256s=[pieces[n]["sha256"] for n in names],
                frames=frames, study_sha256=_sha256_file(study_path), build_sha256=_sha256_file(build),
                reference_sha256=report["reference_sha256"], polygon_tier=authored["polygon_tier"]["name"],
                actions=actions, key=key, pieces=ordered, loc_start=start, solid=solid, geometry_clearance=clearance,
                vacant_region=region, origin=origin, walkable_rects=rects, player_offset=player,
                staged_boss=study["boss"])


def _smart(i):
    return bytes([i]) if i < 128 else struct.pack(">H", 32768+i)


def _map(binding):
    """TSPS v1 .pack with wide terrain opcodes, one flat plane and static type 10 objects."""
    region = binding["vacant_region"]
    objects = bytearray()
    previous = -1
    for ident, piece in enumerate(binding["pieces"].values(), binding["loc_start"]):
        delta = ident-previous
        while delta >= 32767:
            objects.extend(_smart(32767))
            delta -= 32767
        objects.extend(_smart(delta))
        previous = ident
        last = 0
        for x,y,r in sorted(piece["at"]):
            tile = (x+32)*64+y+32
            objects.extend(_smart(tile-last+1))
            objects.append(40+r)
            last = tile
        objects.append(0)
    objects.append(0)
    terrain = bytearray()
    for x in range(-32,32):
        for y in range(-32,32):
            walk = any(a <= x <= c and b <= y <= d for a,b,c,d in binding["walkable_rects"])
            # Underlay 1 for a pickable floor, movement flag 1 outside the playable area.
            terrain.extend(struct.pack(">HHB", 82 if walk else 50, 1, 24))
    terrain.extend(bytes(3*4096*2))
    header = struct.pack(">6i", 1, -1, -1, region >> 8, region & 255, len(objects))
    return header+objects+struct.pack(">i", len(terrain))+terrain


def _interaction(binding):
    if "journey" in binding:
        from .room_journey import interaction
        return interaction(binding)
    responses = {binding["loc_start"]+i:binding["actions"][k]["message"]
                 for i,k in enumerate(binding["pieces"]) if k in binding["actions"]}
    plugin = "Room"+str(binding["vacant_region"])
    body = ("const responses = "+json.dumps(responses,ensure_ascii=True)+";\n"
            "module.exports = {name: "+json.dumps(plugin)+", register(registry) {\n"
            "  for (const [id, text] of Object.entries(responses)) {\n"
            "    registry.onObjectClick(Number(id), 1, ({player}) => {\n"
            "      player.sendMessage(text); return true;\n"
            "    });\n"
            "  }\n"
            "}};\n")
    return plugin+".plugin.js", body.encode("utf8")


def write_room(folder, title, ids, binding):
    rows = []
    for i, (key, part) in enumerate(binding["pieces"].items()):
        solid = key in binding["solid"]
        fields = dict(name=title+" "+key, types=[10], models=[[ids[i]]], isInteractive=0,
                      sizeX=part["size"][0], sizeY=part["size"][1], actions=[None]*5,
                      ambient=part["ambient"], contrast=part["contrast"]*5,
                      clipType=2 if solid else 0, blocksProjectile=solid)
        if key in binding.get("actions",{}):
            fields.update(isInteractive=1,actions=[binding["actions"][key]["verb"],None,None,None,None])
        rows.append(dict(kind="loc", id=binding["loc_start"]+i, baseId=None, fields=fields))
    dest = folder/"regions"/f"{binding['vacant_region']}.pack"
    dest.parent.mkdir()
    dest.write_bytes(_map(binding))
    if dest.stat().st_size > 60000:
        raise ValueError("Region pack exceeds conservative wire budget")
    spec = dict(kind="vacant_region", name=title, rows=rows, origin=binding["origin"],
                map_file="regions/"+dest.name, map_bytes=dest.stat().st_size,
                placements=sum(len(p["at"]) for p in binding["pieces"].values()),
                requires_vacant_region=True, includes_staging_boss=False,
                note="Install only in a vacant square. Terrain and placements are in the map. Supply the encounter separately.")
    if binding.get("actions"):
        # Text is JSON data, never executable input. The host handles pathfinding.
        path, body = _interaction(binding)
        dest = folder/path
        dest.write_bytes(body)
        spec.update(interaction_file=dest.name,interaction_sha256=_sha256_file(dest),
                    interaction_scope="Server object option 1 sends local feedback. No persistence or rewards.")
        if "journey" in binding:
            spec["interaction_scope"] = "Ordered checks in server memory per player object. No saves, travel or rewards."
            if "exchange" in binding["journey"]:
                spec["interaction_scope"] = (
                    "Player-object progress. Each stop checks for one plain item. The final stop replaces it "
                    "in its slot. Verify both definitions on the test host. No travel or saved progress.")
    return spec, rows
