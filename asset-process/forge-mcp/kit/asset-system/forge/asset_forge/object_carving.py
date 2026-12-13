"""Joined relief on an axis plane. Cells share vertices, including at forks."""
from collections import defaultdict

import numpy as np


def _orient(a, b, p):
    d, q = b - a, p - a
    return d[..., 0]*q[..., 1] - d[..., 1]*q[..., 0]


def _boundary(xy, faces):
    # Each triangle is CCW. An interior edge must be traversed both ways.
    owners = {}
    adjacent = defaultdict(set)
    for i, tri in enumerate(faces):
        a, b, c = xy[list(tri)]
        inside = ((_orient(a, b, xy) >= 0) & (_orient(b, c, xy) >= 0)
                  & (_orient(c, a, xy) >= 0))
        inside[list(tri)] = False
        if inside.any():
            raise ValueError(f"Point {inside.argmax()} on or inside {tri}. Split the cell at that point")
        for u, v in zip(tri, tri[1:] + tri[:1]):
            if (u, v) in owners:
                raise ValueError(f"Overlapping cells at edge {u},{v}")
            owners[u, v] = i
            if (v, u) in owners:
                j = owners[v, u]
                adjacent[i].add(j)
                adjacent[j].add(i)

    seen, todo = set(), [0]
    while todo:
        i = todo.pop()
        if i not in seen:
            seen.add(i)
            todo.extend(adjacent[i] - seen)
    if len(seen) != len(faces):
        raise ValueError("Disconnected carving. Join branches along a full edge")

    # Vertex-in-triangle alone misses crossed long thin cells.
    edges = [(u, v) for u, v in owners if u < v or (v, u) not in owners]
    a, b = xy[edges].transpose(1, 0, 2)
    for i, (p, q) in enumerate(zip(a, b)):
        cross = ((_orient(p, q, a)*_orient(p, q, b) < 0)
                 & (_orient(a, b, p)*_orient(a, b, q) < 0))
        if cross.any():
            raise ValueError(f"Crossing edges {edges[i]} and {edges[cross.argmax()]}. Redraw the fork")
    border = [(u, v, i) for (u, v), i in owners.items() if (v, u) not in owners]
    if len({u for u, _, _ in border}) != len(border):
        raise ValueError("Pinched boundary. Leave material between cutouts")
    return border


def carve_relief(spec):
    """Produce a closed surface from indexed convex facets, with real through openings."""
    if not isinstance(spec, dict) or set(spec) != {"normal", "plane", "points", "cells"}:
        raise ValueError("Carving needs normal, plane, points and cells")
    normal, plane, pts, cells = (spec[k] for k in ("normal", "plane", "points", "cells"))
    if normal not in ("+x", "-x", "+y", "-y", "+z", "-z") or type(plane) is not int or abs(plane) > 4095:
        raise ValueError("Use a signed axis such as +x and a signed integer back plane")
    if not isinstance(pts, list) or not 3 <= len(pts) <= 256:
        raise ValueError("Use 3..256 carving points")
    for i, pt in enumerate(pts):
        if (not isinstance(pt, list) or len(pt) != 3
                or any(type(v) is not int or abs(v) > 4095 for v in pt) or pt[2] <= 0):
            raise ValueError(f"Point {i} needs integer [u,v,positive relief]")
    xy = np.asarray(pts, dtype=np.int64)[:, :2]
    n = len(pts)
    if len(np.unique(xy, axis=0)) != n:
        raise ValueError("Reuse the point index at a join. Duplicate planar coordinates")
    if not isinstance(cells, list) or not 1 <= len(cells) <= 512:
        raise ValueError("Use 1..512 triangular or quadrilateral cells")
    faces, paints = [], []
    for i, cell in enumerate(cells):
        if (not isinstance(cell, list) or len(cell) != 4
                or any(not isinstance(k, str) or not k for k in cell[1:])):
            raise ValueError(f"Cell {i} needs [indices,front,edge,back]")
        ids = cell[0]
        if (not isinstance(ids, list) or len(ids) not in (3, 4)
                or any(type(j) is not int or not 0 <= j < n for j in ids)):
            raise ValueError(f"Cell {i} needs three or four valid point indices")
        ring = xy[ids]
        turns = _orient(ring, np.roll(ring, -1, axis=0), np.roll(ring, -2, axis=0))
        if np.all(turns < 0):
            ids = ids[:1] + ids[:0:-1]
        elif not np.all(turns > 0):
            raise ValueError(f"Cell {i} folds or collapses. Split it into convex faces")
        for j in range(1, len(ids)-1):
            faces.append((ids[0], ids[j], ids[j+1]))
            paints.append(cell[1:])
    if len(set().union(*faces)) != n:
        raise ValueError("Remove unused carving points")
    border = _boundary(xy, faces)
    # The backing follows the same triangulation. Only exposed edges get walls.
    tris, roles = [], []
    for (a, b, c), (front, _, back) in zip(faces, paints):
        tris.extend(((a, b, c), (c+n, b+n, a+n)))
        roles.extend((front, back))
    for a, b, i in border:
        tris.extend(((b, a, a+n), (a+n, b+n, b)))
        roles.extend([paints[i][1]]*2)
    axis = "xyz".index(normal[1])
    sign = 1 if normal[0] == "+" else -1
    coords = np.asarray(pts * 2, dtype=np.int64)
    coords[n:, 2] = 0
    coords[:, 2] = plane + sign*coords[:, 2]
    order = ((2, 0, 1), (0, 2, 1), (0, 1, 2))[axis]
    faces = np.asarray(tris, dtype=int)
    if (axis == 1) != (sign < 0):
        faces = faces[:, ::-1]
    return coords[:, order], faces, roles
