"""Read back a flat TSPS room using only the shipped map, definitions and assets for occupancy."""
from collections import Counter, deque
import hashlib
import json
from pathlib import Path
import struct

from .room_journey import journey, effects
from .room_study import _label
from .room_package import _interaction, _services, _service_actions
from .object_study import _integer


def _require(condition, why):
    if not condition:
        raise ValueError(why)


def _inside(folder, rel):
    path = (folder/rel).resolve(strict=True)
    _require(path.is_relative_to(folder) and path.is_file(), "File escapes order or package")
    return path


def _unpack(raw):
    _require(28 <= len(raw) <= 60000, "Unexpected region size")
    version, a, b, rx, ry, length = struct.unpack_from(">6i", raw)
    _require((version, a, b) == (1, -1, -1) and 0 <= rx < 256 and 0 <= ry < 256,
             "Expected a vacant square v1 flat map")
    _require(0 < length < len(raw)-28, "Bad loc length")
    stream = iter(raw[24:24+length])
    def smart():
        v = next(stream)
        return v if v < 128 else ((v & 127) << 8) + next(stream)
    obj = -1
    decoded = {}
    try:
        while True:
            step = smart()
            if not step:
                break
            while step % 32767 == 0:
                n = smart()
                step += n
                if n != 32767:
                    break
            obj += step
            _require(obj < 65536, "Oversize loc id")
            tile = 0
            points = decoded[obj] = []
            while (d := smart()):
                tile += d-1
                flags = next(stream)
                _require(tile < 4096 and flags >> 2 == 10, "Expected plane zero type 10")
                points.append((tile//64-32, tile%64-32, flags & 3))
            _require(points, "Loc without placement")
    except StopIteration:
        raise ValueError("Truncated loc stream") from None
    _require(next(stream, None) is None, "Trailing loc data")
    terrain = raw[28+length:]
    _require(struct.unpack_from(">I", raw, 24+length)[0] == len(terrain) == 45056
             and not any(terrain[20480:]), "Unexpected upper planes or height map")
    open_tiles = set()
    for i, (opcode, end, elevation) in enumerate(struct.iter_unpack(">HHB", terrain[:20480])):
        _require(opcode in (50,82) and (end,elevation) == (1,24), "Unsupported terrain flag")
        if opcode == 82:
            open_tiles.add((i//64-32, i%64-32))
    return [rx*64+32, ry*64+32], decoded, open_tiles


def _distance(start, goal, free):
    if start not in free or goal not in free:
        return None
    queue = deque([(start,0)])
    seen = {start}
    while queue:
        (x,y), dist = queue.popleft()
        if (x,y) == goal:
            return dist
        for pos in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
            if pos in free and pos not in seen:
                seen.add(pos)
                queue.append((pos, dist+1))
    return None


def _opposing(free, original, stops):
    """Reserve one fixed path in time and find the earliest return around it."""
    if len(original)>65:
        return dict(status="Choose a section of at most 64 steps")
    if not set(original)<=free:
        return dict(status="Stationary crowd already blocks the reserved route")
    timeline = original+[None]*17
    def next_stop(tile,index):
        while index<len(stops) and stops[index]==tile:
            index+=1
        return index
    stops = stops[::-1]
    start = original[-1]
    if start==original[0]:
        return dict(status="Shared start at step zero")
    first = (start,0,next_stop(start,0))
    queue = deque([first])
    parent = {first:None}
    while queue:
        state = queue.popleft()
        tile,tick,index = state
        if index==len(stops):
            trace = []
            while state is not None:
                trace.append(state[0])
                state = parent[state]
            return dict(status="scheduled",path=trace[::-1],extra_steps=len(trace)-len(original),
                        waits=sum(a==b for a,b in zip(trace,trace[1:])))
        if tick>=len(original)+15:
            continue
        x,y = tile
        for q in ((x,y+1),(x+1,y),(x,y-1),(x-1,y),tile):
            if q not in free or q==timeline[tick+1]:
                continue
            if timeline[tick]==q and timeline[tick+1]==tile:
                continue
            candidate = (q,tick+1,next_stop(q,index))
            if candidate in parent:
                continue
            if len(parent)>=120000:
                return dict(status="Search limit reached")
            queue.append(candidate)
            parent[candidate] = state
    return dict(status="No schedule found within 16 extra steps")


def verify_room_walk(order, package, crowd=None, passing=None):
    """Replay authored steps and independently look for detours around stationary people."""
    base = Path(order).resolve(strict=True)
    pack = Path(package).resolve(strict=True)
    read = lambda folder, name: json.loads(_inside(folder, name).read_bytes())
    sha = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
    kit = read(base, "kit/build.json")
    bound = bool(kit.get("route_sha256"))
    if bound:
        _require(kit["route_sha256"] == sha(_inside(base,"routes.json")), "Rebuild changed routes")
    if kit.get("scene_sha256"):
        _require(kit["scene_sha256"]==sha(_inside(base,"scene.json")), "Rebuild changed source")
    scene = read(base,"scene.json")
    nav = read(base,"routes.json")
    world = read(pack,"tsps-room_lair_hd-def.json")
    manifest = read(pack,"tsps-manifest.json")
    native = manifest["native_study"]
    _require(manifest["domain_id"]=="room_lair_hd" and manifest["rev_era"]=="rev239_osrs"
             and world["name"]==manifest["asset_name"], "Wrong room identity or revision")
    _require(native["build_sha256"]==sha(_inside(base,"kit/build.json")), "Wrong packaged build")
    _require(native["origin"]==world["origin"] and native["walkable_rects"]==nav["walkable_rects"]
             and set(native["solid"])==set(nav["solid"]), "Room footprint differs from manifest")
    slots = {k:native["loc_start"]+i for i,k in enumerate(native["pieces"])}
    _require(set(slots)==set(kit["pieces"]), "Manifest modules differ")
    frag = read(pack,"custom-definitions.fragment.json")
    _require(frag["rows"] == world["rows"], "Conflicting loc definitions")
    raw = _inside(pack,world["map_file"])
    origin, points, ground = _unpack(raw.read_bytes())
    _require(origin == world["origin"], "Map origin differs")
    floor = {(i,j) for a,b,c,d in nav["walkable_rects"] for i in range(a,c+1) for j in range(b,d+1)}
    _require(floor == ground, "Terrain differs from the compiled walk mask")
    assets = {r["id"]:r["file"] for r in frag["assets"] if r["kind"]=="model"}
    _require(len(assets)==len(frag["assets"]), "Duplicated or unsupported asset")
    occupied = set()
    seen = set()
    actions = []
    for row in world["rows"]:
        fields = row["fields"]
        name = _label(fields["name"].removeprefix(world["name"]+" "))
        _require(name not in seen and row["kind"]=="loc", "Duplicated or unexpected definition")
        seen.add(name)
        piece = kit["pieces"][name]
        _require(row["id"]==slots[name] and row["baseId"] is None and row["id"] in points,
                 f"Changed loc binding on {name}")
        placed = points.pop(row["id"])
        _require(Counter(placed)==Counter(map(tuple,piece["at"])), f"Placement changed on {name}")
        [[model]] = fields["models"]
        _require(piece["sha256"]==sha(_inside(pack,Path("assets")/assets[model])), f"Wrong bytes for {name}")
        _require(fields["types"]==[10] and piece["size"]==[fields["sizeX"],fields["sizeY"]], f"Footprint changed on {name}")
        solid = name in nav["solid"]
        _require(fields["clipType"]==(2 if solid else 0), f"Collision changed on {name}")
        action = native.get("actions",{}).get(name)
        verb = action["verb"] if action else None
        _require(fields==dict(name=world["name"]+" "+name,types=[10],models=[[model]],
                              isInteractive=int(bool(action)),sizeX=piece["size"][0],sizeY=piece["size"][1],
                              actions=[verb,None,None,None,None],ambient=piece["ambient"],
                              contrast=piece["contrast"]*5,clipType=2 if solid else 0,blocksProjectile=solid),
                 f"Unexpected definition or action on {name}")
        if fields["isInteractive"]:
            _require(solid and fields["actions"][0], "Invalid active target")
            actions.append(name)
        if solid:
            for x,y,rot in placed:
                w,h = fields["sizeX"],fields["sizeY"]
                if rot%2:
                    w,h = h,w
                occupied.update((x+i,y+j) for i in range(w) for j in range(h))
    _require(not points and seen==set(kit["pieces"]), "Incomplete region bindings")
    free = ground - occupied
    if crowd is None:
        crowd = []
    _require(isinstance(crowd,list) and len(crowd)<=128, "Use a list of at most 128 local tiles")
    people = {(_integer(x,-32,31),_integer(y,-32,31)) for x,y in crowd}
    _require(people<=free, "Choose walkable crowd tiles")
    routes = {}
    _require(set(nav["walks"])==set(scene["walks"]), "Missing compiled walks")
    _require(passing is None or passing in nav["walks"], "Choose a known walk for passing")
    for key, row in nav["walks"].items():
        path = list(map(tuple,row["path"]))
        _require(path and set(path)<=free, f"Blocked exported walk {key}")
        _require(all(abs(x-u)+abs(y-v)==1 for (x,y),(u,v) in zip(path,path[1:])), "Non-adjacent steps")
        plan = scene["walks"][key]
        _require(tuple(plan["from"])==path[0] and tuple(plan["to"])==path[-1], "Changed endpoints")
        if "touch" in plan:
            obj, index = plan["touch"]
            piece = kit["pieces"][obj]
            x,y,r = piece["at"][index]
            w,h = piece["size"][::(-1 if r%2 else 1)]
            _require(any(abs(x+i-path[-1][0])+abs(y+j-path[-1][1])==1
                         for i in range(w) for j in range(h)), f"Lost contact at {key}")
        allowed = free-set(map(tuple,plan.get("avoid",[])))
        _require(set(path)<=allowed, f"Walk enters a protected tile on {key}")
        checkpoints=[path[0],*map(tuple,plan.get("via",[])),path[-1]]
        cursor=0
        for point in checkpoints:
            try:
                cursor=path.index(point,cursor)
            except ValueError:
                raise ValueError(f"Changed waypoint order in {key}") from None
        def reroute(tiles):
            total=0
            for start,end in zip(checkpoints,checkpoints[1:]):
                leg=_distance(start,end,tiles)
                if leg is None:
                    return None,[start,end]
                total+=leg
            return total,None
        length,broken=reroute(allowed)
        _require(not broken, f"Lost compiled approach on {key}")
        crowded,cut=reroute(allowed-people)
        routes[key] = dict(steps=len(path)-1, shortest=_distance(path[0],path[-1],allowed),
                           via_steps=length, crowded_via=crowded, blocked_leg=cut,
                           crowded_shortest=_distance(path[0],path[-1],allowed-people),
                           conflicts=sorted(set(path)&people))
        if key==passing:
            routes[key]["passing"] = dict(
                forward=_opposing(allowed-people,path,checkpoints),
                reverse=_opposing(allowed-people,path[::-1],checkpoints[::-1]),
                scope="One actor follows the saved route in the stated direction. The second starts at the far end and may wait. No shared tiles or exchanged edges. Actors leave after arrival. Abstract steps, not live ticks.")
    _require(set(actions)==set(native.get("actions",{})), "Changed interaction targets")
    services = _services(scene, nav)
    plan = journey(scene, services, kit["pieces"], nav)
    _require(kit.get("journey")==native.get("journey")==plan.get("journey"), "Changed journey")
    declared = "actions" in scene
    if declared:
        _require(bound and kit.get("scene_sha256") and kit.get("service_points")==services,
                 "Service points differ from the authored walks")
        _require(native.get("actions", {})==_service_actions(services),
                 "Export differs from the authored actions")
    if actions:
        filename, payload = _interaction(native)
        file = _inside(pack,world["interaction_file"])
        _require(world["interaction_file"]==filename and file.read_bytes()==payload
                 and sha(file)==world["interaction_sha256"],
                 "Wrong interaction script bytes")
    else:
        _require("interaction_file" not in world, "Unexpected interaction script")
    # A package can predate service declarations. Never infer author intent from
    # a nearby prop or silently bind one of several visits to a shared location.
    unbound = {}
    if actions and not declared:
        for name in actions:
            visits = [key for key in routes if scene["walks"][key].get("touch", [None])[0] == name]
            unbound[name] = dict(candidate_walks=visits, **native["actions"][name])
    return dict(**plan, effects=effects(actions, plan.get("journey")), ok=True, route_bound=bound, region_sha256=sha(raw), origin=origin,
                actions_bound=declared, service_points=services, unbound_actions=unbound,
                action_check=("Choose or add a walk with touch for each unbound action. Put walk, verb and "
                              "message in scene.json actions. Rebuild and verify again before live testing."
                              if unbound else None),
                walkable=len(free), actions=actions, routes=routes,
                scope="Static plane zero. Crowd blocks one tile each. Shortest joins endpoints. Via keeps every waypoint and exclusion. Check clicks, scripts and player visibility live.")
