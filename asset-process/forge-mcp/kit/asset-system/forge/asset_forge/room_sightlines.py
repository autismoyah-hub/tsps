"""Inspect authored scenery between captured eyes and a standing player."""
from __future__ import annotations

from collections import deque

import numpy as np

from .object_study import _integer
from .osrs_codec import decode_model
from .room_package import _touches
from .room_study import _label


def _rectangles(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 256:
        raise ValueError("Give 1..256 inclusive walkable or reserved rectangles")
    tiles = set()
    for row in rows:
        if not isinstance(row, list) or len(row) != 4:
            raise ValueError("Expected [west,south,east,north]")
        w, s, e, n = (_integer(t, -31, 30) for t in row)
        if w > e or s > n:
            raise ValueError("Inverted rectangle")
        tiles.update((x, y) for x in range(w, e+1) for y in range(s, n+1))
    return tiles


class _Scene:
    def __init__(self, objects):
        self.objects = objects
        self.low = np.array([obj["low"] for obj in objects])
        self.high = np.array([obj["high"] for obj in objects])

    def overlapping(self, low, high):
        match = ((self.low <= high) & (self.high >= low)).all(axis=1)
        return (self.objects[i] for i in np.flatnonzero(match))


def _scene(root, pieces, solid):
    if (not isinstance(solid, list) or any(not isinstance(k, str) or k not in pieces for k in solid)
            or len(set(solid)) != len(solid)):
        raise ValueError("Use unique known solid keys")
    blocked, placed = set(), []
    for key, p in pieces.items():
        if p["shape"] != 10 or p["scale"] != 128:
            raise ValueError("Sightlines require unscaled type 10 scenery")
        model = decode_model((root / (key+".bin")).read_bytes())
        rest = np.asarray(model["vertices"], float)[:, [0, 2, 1]] * [1, 1, -1]
        for i, (x, y, r) in enumerate(p["at"]):
            w, h = p["size"][::(-1 if r % 2 else 1)]
            if key in solid:
                blocked.update((x+a, y+b) for a in range(w) for b in range(h))
            center = np.array([(2*x+w-1)*64, (2*y+h-1)*64, 0])
            world = rest.copy()
            for _ in range(r):
                world[:, :2] = world[:, [1, 0]] * [1, -1]
            world += center
            placed.append(dict(piece=key, index=i, at=[x, y, r], center=center,
                               faces=world[model["faces"]], tags=p["first_face_and_count"],
                               low=world.min(axis=0), high=world.max(axis=0)))
    return _Scene(placed), blocked


def _rays(tile, eye):
    base = np.array([128*tile[0], 128*tile[1], 0])
    side = np.array([-eye[1], eye[0], 0.], float)
    side *= 32 / np.linalg.norm(side)
    starts = base + np.array([[0, 0, z] for z in (24, 104, 184) for _ in range(3)])
    starts = starts + np.tile([-side, np.zeros(3), side], (3, 1))
    return starts, base + eye - starts


def _intersections(faces, starts, rays):
    """Trace from player to eye. Front faces have normals toward that eye."""
    a, b, c = faces.transpose(1, 0, 2)
    ab, ac = b-a, c-a
    p = np.cross(rays[:, None], ac)
    det = (ab*p).sum(-1)
    # det is -dot(ray, normal). Retain every facing layer, including shared edges.
    inv = np.divide(1., det, out=np.zeros_like(det), where=det < -1e-8)
    v = starts[:, None]-a
    q = np.cross(v, ab)
    u = (v*p).sum(-1)*inv
    w = (rays[:, None]*q).sum(-1)*inv
    t = (ac*q).sum(-1)*inv
    eps = 1e-9
    return np.nonzero((u >= -eps) & (w >= -eps) & (u+w <= 1+eps) & (t > eps) & (t < 1-eps))


def _opening(obj, starts, rays):
    """Conservative void for ALL samples through the placement's original bounds."""
    lo, hi = obj["low"], obj["high"]
    # Intersect the ray intervals in each axis, treating parallel slabs separately.
    d = np.where(rays == 0, 1, rays)
    a, b = (lo-starts)/d, (hi-starts)/d
    enter = np.maximum(0, np.where(rays == 0, -np.inf, np.minimum(a, b)).max(1))
    leave = np.minimum(1, np.where(rays == 0, np.inf, np.maximum(a, b)).min(1))
    inside = ~np.any((rays == 0) & ((starts < lo) | (starts > hi)), axis=1)
    valid = inside & (enter <= leave+1e-9)
    points = np.vstack([starts[valid] + t[valid, None]*rays[valid] for t in (enter, leave)])
    points -= obj["center"]
    for _ in range(obj["at"][2]):
        points[:, :2] = points[:, [1, 0]] * [-1, 1]
    return [np.floor(points.min(0)-1).astype(int).tolist(),
            np.ceil(points.max(0)+1).astype(int).tolist()]


def _trace(scene, tile, eye, *, first=False):
    starts, rays = _rays(tile, eye)
    bounds = np.vstack([starts, starts+rays])
    lo, hi = bounds.min(0), bounds.max(0)
    hits = np.zeros(9, bool)
    blockers = []
    for obj in scene.overlapping(lo, hi):
        samples, faces = _intersections(obj["faces"], starts, rays)
        if not len(samples):
            continue
        if first:
            return True
        hits[samples] = True
        parts = [k for k, (start, count) in obj["tags"].items()
                 if np.any((faces >= start) & (faces < start+count))]
        blockers.append(dict(piece=obj["piece"], at_index=obj["index"], at=obj["at"],
                             parts=parts, rays=len(set(samples)), open_local=_opening(obj, starts, rays)))
    if first:
        return False
    return dict(eye=eye, blocked=hits.reshape(3, 3).sum(1).tolist(), blockers=blockers)


def _standing(scene, tile):
    x, y = tile
    low = np.array([128*x-48, 128*y-48, 24])
    high = np.array([128*x+48, 128*y+48, 220])
    return not any(_touches(obj["faces"], low, high) for obj in scene.overlapping(low, high))


def _detour(scene, free, start, eyes, steps):
    """Shortest cardinal walk to a clear stop for every relative eye, tie order fixed."""
    todo = deque([[start]])
    seen = {start}
    while todo:
        path = todo.popleft()
        x, y = path[-1]
        if len(path) > steps:
            continue
        for tile in ((x, y+1), (x+1, y), (x, y-1), (x-1, y)):
            if tile in seen or tile not in free:
                continue
            seen.add(tile)
            if not _standing(scene, tile):
                continue
            if not any(_trace(scene, tile, eye, first=True) for eye in eyes):
                return [list(t) for t in path+[tile]]
            todo.append(path+[tile])
    return None


def inspect_sightlines(root, pieces, plan):
    """Run before publishing a build. Invalid requests fail, occlusions only advise."""
    required = {"solid", "walkable_rects", "stops"}
    if not isinstance(plan, dict) or set(plan)-{"reserve_rects", "steps"} != required:
        raise ValueError("Give solid, walkable_rects, stops and optional reserve_rects, steps")
    steps = _integer(plan.get("steps", 3), 0, 6)
    free = _rectangles(plan["walkable_rects"])
    if "reserve_rects" in plan:
        free -= _rectangles(plan["reserve_rects"])
    stops = plan["stops"]
    if not isinstance(stops, list) or not 1 <= len(stops) <= 64:
        raise ValueError("Use 1..64 stops")
    scene, blocked = _scene(root, pieces, plan["solid"])
    free -= blocked
    results = {}
    for stop in stops:
        if not isinstance(stop, dict) or set(stop) != {"name", "tile", "eyes"}:
            raise ValueError("Each stop needs name, tile and eyes")
        name, tile, eyes = _label(stop["name"]), stop["tile"], stop["eyes"]
        if name in results or not isinstance(tile, list) or len(tile) != 2:
            raise ValueError("Use unique names and two-coordinate tiles")
        pos = tuple(_integer(t, -31, 30) for t in tile)
        if pos not in free:
            raise ValueError(f"{name} is outside free ground or reserved")
        if not isinstance(eyes, dict) or not 1 <= len(eyes) <= 8:
            raise ValueError("Give 1..8 labelled eye offsets")
        views = {}
        for label, eye in eyes.items():
            if not isinstance(eye, list) or len(eye) != 3:
                raise ValueError("Eye offsets are [east,north,height] in model units")
            dx, dy, z = (_integer(t, -8192, 8192) for t in eye)
            if not (dx or dy) or z <= 0:
                raise ValueError("Use an above-ground eye with horizontal offset")
            views[_label(label)] = _trace(scene, pos, eye)
        standing = _standing(scene, pos)
        result = dict(tile=tile, standing_contact=not standing, views=views)
        if any(v["blockers"] for v in views.values()) or not standing:
            result["alternate_path"] = _detour(scene, free, pos, eyes.values(), steps)
        results[name] = result
    return dict(stops=results, steps=steps, scope="Advisory static geometry. Counts at feet, chest, head "
                "out of three each. For a fixed stop, split each listed placement and leave open_local empty "
                "in authored coordinates for each view. Otherwise try alternate_path with unchanged "
                "eye offsets. Rebuild and verify real clicks, contact and visibility in both directions.")
