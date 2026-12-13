"""Draw one branching skin. Each live cell can be carved, extended or tunnelled once."""
from __future__ import annotations
import numpy as np


def _turn(v, axis, angle):
    # Rodrigues rotation. Use a common frame for the whole cross section.
    return (v * np.cos(angle) + np.cross(axis, v) * np.sin(angle)
            + np.expand_dims(v @ axis, -1) * axis * (1 - np.cos(angle)))


def _bend(points, stations, roots, nodes, active, name, axis, bend):
    """Curve a branch by arc length without stretching its sections or the centreline."""
    if any(k not in stations for k in active):
        raise ValueError("A bend requires a free tip. Leave both ends of a tunnel attached")
    # The free sections run in author order, including the one-point tip.
    rings = [roots[name], *stations[name]]
    original = np.array(points)
    centres = np.array([original[ids].mean(axis=0) for ids in rings])
    spans = np.diff(centres, axis=0)
    length = np.linalg.norm(spans, axis=1)
    if np.any(length < 1e-8):
        raise ValueError("Separate neighbouring section centres before bending")
    turns = np.r_[0., np.cumsum(length)] * (bend / length.sum())
    anchor = centres[0].copy()
    angles = dict.fromkeys(rings[0], 0.)
    for i, ids in enumerate(rings[1:], 1):
        anchor += _turn(spans[i-1], axis, (turns[i-1] + turns[i]) * .5)
        moved = anchor + _turn(original[ids] - centres[i], axis, turns[i])
        angles.update(dict.fromkeys(ids, turns[i]))
        for idx, xyz in zip(ids, moved, strict=True):
            points[idx] = xyz

    # Parents precede children in source order. Carry every inset (for example
    # an inner ear) as a rigid feature about its moving socket centre.
    for child, region in nodes.items():
        if child == name or child not in active:
            continue
        socket = roots[child]
        if any(i not in angles for i in socket):
            raise ValueError("A child spans an unrelated skin joint. Split the attachment first")
        angle = np.mean([angles[i] for i in socket])
        origin = original[socket].mean(axis=0)
        dest = np.mean([points[i] for i in socket], axis=0)
        moved = dest + _turn(original[list(region)] - origin, axis, angle)
        angles.update(dict.fromkeys(region, angle))
        for idx, xyz in zip(region, moved, strict=True):
            points[idx] = xyz


def sculpt(skin):
    """Return vertices, triangles, paint and region names in author coordinates."""
    points, cells, caps = [], {}, []
    names = {"trunk"}
    children = {"trunk": []}
    nodes = {}
    roots = {}
    stations = {}
    tunnel_exits = {}

    def add(coords):
        a = np.asarray(coords, dtype=float)
        if a.ndim != 2 or a.shape[1] != 3 or not np.isfinite(a).all():
            raise ValueError("Expected finite xyz points")
        i = len(points)
        if i + len(a) > 16384:
            raise ValueError("Skin exceeds 16384 nodes")
        points.extend(a)
        return list(range(i, len(points)))

    def strip(region, step, a, b, paint):
        if isinstance(paint, str):
            paint = [paint] * len(a)
        if len(a) != len(b) or len(paint) != len(a) or not all(isinstance(c, str) for c in paint):
            raise ValueError(f"{region} needs {len(a)} matching points and paint roles")
        for i, role in enumerate(paint):
            j = (i+1) % len(a)
            cells[region, step, i] = ([a[i], a[j], b[j], b[i]], role)

    def cap(region, ring, tip, paint):
        v, = add([tip])
        for a, b in zip(ring, ring[1:] + ring[:1]):
            caps.append((region, [a, b, v], paint))

    def cut(selection):
        # Cancel interior edges. Anchor order to the first remaining directed edge.
        if not isinstance(selection, list) or not 1 <= len(selection) <= 128:
            raise ValueError("Select a disc of 1..128 live cells")
        boundary = {}
        vertices = set()
        for key in selection:
            if (not isinstance(key, list) or len(key) != 3 or not isinstance(key[0], str)
                    or any(type(x) is not int for x in key[1:]) or tuple(key) not in cells):
                raise ValueError(f"Missing or already consumed cell {key}")
            quad, _ = cells.pop(tuple(key))
            vertices.update(quad)
            for a, b in zip(quad, quad[1:] + quad[:1]):
                if (b, a) in boundary:
                    del boundary[b, a]
                else:
                    boundary[a, b] = True
        links = dict(boundary.keys())
        if (not links or len(links) != len(boundary)
                or 2*len(vertices) - 2*len(selection) - len(links) != 2):
            raise ValueError("Select one connected disc without pinches or holes")
        ring = [next(iter(links))]
        while ring[-1] in links:
            ring.append(links.pop(ring[-1]))
        if links or ring.pop() != ring[0]:
            raise ValueError("Selection must have one closed border")
        return ring

    rings = skin["rings"]
    if not 2 <= len(rings) <= 128 or not 3 <= len(rings[0]) <= 64:
        raise ValueError("Draw 2..128 rings with 3..64 points")
    a = add(rings[0])
    cap("trunk", a[::-1], skin["start"], skin["start_role"])
    bands = skin["paint"]
    if isinstance(bands, str):
        bands = [bands] * (len(rings)-1)
    for i, (row, paint) in enumerate(zip(rings[1:], bands, strict=True)):
        b = add(row)
        strip("trunk", i, a, b, paint)
        a = b
    cap("trunk", a, skin["end"], skin["end_role"])
    for branch in skin.get("branches", []):
        name = branch["name"]
        if not isinstance(name, str) or not name.strip() or name in names or len(names) >= 256:
            raise ValueError("Use unique skin regions, up to 256 including trunk")
        names.add(name)
        a = cut(branch["from"])
        roots[name] = a
        children[name] = []
        for parent in {key[0] for key in branch["from"]}:
            children[parent].append(name)
        first = len(points)
        steps = branch.get("steps", [])
        sections = []
        for i, step in enumerate(steps):
            if "ring" in step:
                if set(step) != {"ring", "paint"}:
                    raise ValueError("Use ring or relative transform, never both")
                b = add(step["ring"])
            else:
                if set(step) - {"move", "scale", "offsets", "paint"}:
                    raise ValueError("Unknown relative step parameter")
                xyz = np.array([points[v] for v in a])
                center = xyz.mean(axis=0)
                scale = np.asarray(step.get("scale", 1), dtype=float)
                move = np.asarray(step["move"], dtype=float)
                offsets = np.asarray(step.get("offsets", np.zeros_like(xyz)), dtype=float)
                if (move.shape != (3,) or scale.shape not in ((), (3,)) or np.any(scale <= 0)
                        or offsets.shape != xyz.shape):
                    raise ValueError("Use xyz move, positive scale and one offset per border point")
                b = add(center + (xyz-center)*scale + move + offsets)
            strip(name, i, a, b, step["paint"])
            sections.append(b)
            a = b
        if "through" in branch:
            if "tip" in branch:
                raise ValueError("Tunnel ends at a second cut, omit tip")
            b = cut(branch["through"])[::-1]
            tunnel_exits[name] = {key[0] for key in branch["through"]}
            k = branch.get("align", 0)
            if type(k) is not int or not 0 <= k < len(b):
                raise ValueError("Align to an index in the reversed exit loop")
            strip(name, len(steps), a, b[k:]+b[:k], branch["finish"])
        else:
            if not steps:
                raise ValueError("Add at least one extension or a tunnel exit")
            cap(name, a, branch["tip"], branch["finish"])
            stations[name] = sections + [[len(points)-1]]
        nodes[name] = range(first, len(points))
    # Pose after construction, so explicit rings and relative steps inherit the
    # same change. Keep the first shared border fixed at every named joint.
    for edit in skin.get("pose", []):
        name = edit["region"]
        if name not in nodes or set(edit) - {"region", "axis", "degrees", "move", "pivot", "bend_degrees"}:
            raise ValueError("Pose a named branch using axis, degrees, bend_degrees, move and optional pivot")
        active, pending = set(), [name]
        while pending:
            current = pending.pop()
            if current not in active:
                active.add(current)
                pending.extend(children[current])
        ids = [i for region in active for i in nodes[region]]
        if not ids:
            raise ValueError("A direct bridge has no free vertices to pose")
        center = np.mean([points[i] for i in roots[name]], axis=0)
        pivot = np.asarray(edit.get("pivot", center), dtype=float)
        axis = np.asarray(edit.get("axis", [0, 0, 1]), dtype=float)
        move = np.asarray(edit.get("move", [0, 0, 0]), dtype=float)
        angle = np.deg2rad(float(edit.get("degrees", 0)))
        if (any(a.shape != (3,) or not np.isfinite(a).all() for a in (axis, pivot, move))
                or not np.isfinite(angle) or np.linalg.norm(axis) < 1e-8):
            raise ValueError("Use finite xyz vectors and a nonzero pose axis")
        axis = axis / np.linalg.norm(axis)
        bend = edit.get("bend_degrees", 0)
        if type(bend) not in (int, float) or not -180 <= bend <= 180:
            raise ValueError("Use finite bend_degrees between -180 and 180")
        if bend:
            if any(parents & active for parents in tunnel_exits.values()):
                raise ValueError("A bend would move the exit of an attached tunnel")
            _bend(points, stations, roots, nodes, active, name, axis, np.deg2rad(bend))
        delta = np.asarray([points[i] for i in ids]) - pivot
        turned = (delta * np.cos(angle) + np.cross(axis, delta) * np.sin(angle)
                  + np.outer(delta @ axis, axis) * (1-np.cos(angle)))
        for i, xyz in zip(ids, turned + pivot + move, strict=True):
            points[i] = xyz
    for (name, _, _), (quad, paint) in cells.items():
        caps.extend(((name, quad[:3], paint), (name, [quad[0], *quad[2:]], paint)))
    labels, faces, roles = zip(*caps)
    used, inverse = np.unique(faces, return_inverse=True)
    return np.array(points)[used], inverse.reshape(-1, 3), list(roles), list(labels)
