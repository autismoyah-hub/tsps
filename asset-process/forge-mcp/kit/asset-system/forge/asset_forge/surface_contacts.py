"""Locate interior intersections on a decoded, snapped boss mesh."""
from __future__ import annotations

from collections import Counter

import numpy as np


def _overlap(a, b, axes):
    """The projected interiors must meet on every nonzero separating axis."""
    x = a @ axes.swapaxes(1, 2)
    y = b @ axes.swapaxes(1, 2)
    return np.all(((x.max(1) > y.min(1)) & (y.max(1) > x.min(1))) |
                  ~np.any(axes, axis=2), axis=1)


def _interiors(a, b):
    """Return proper crossings and coplanar overlaps, excluding mere touches.

    All coordinates are signed integers within ±4095. The largest expression
    is a scalar triple product of differences, well within signed int64.
    """
    ea = np.roll(a, -1, axis=1) - a
    eb = np.roll(b, -1, axis=1) - b
    na = np.cross(ea[:, 0], ea[:, 1])
    nb = np.cross(eb[:, 0], eb[:, 1])
    da = np.einsum('ijk,ik->ij', b - a[:, :1], na)
    db = np.einsum('ijk,ik->ij', a - b[:, :1], nb)
    cross = (da.min(1) < 0) & (da.max(1) > 0) & (db.min(1) < 0) & (db.max(1) > 0)
    if cross.any():
        axes = np.cross(ea[cross, :, None], eb[cross, None, :]).reshape(-1, 9, 3)
        cross[cross] = _overlap(a[cross], b[cross], axes)
    flat = ~np.any(da, axis=1)
    if flat.any():
        # Project out the dominant normal component. Test all six edge
        # perpendiculars in that plane, including pairs sharing an edge.
        cut = np.eye(3, dtype=np.int64)[np.abs(na[flat]).argmax(axis=1)]
        edges = np.concatenate((ea[flat], eb[flat]), axis=1)
        flat[flat] = _overlap(a[flat], b[flat], np.cross(cut[:, None], edges))
    return cross, flat


def _pairs(triangles):
    """Sweep the widest axis and bound temporary storage even for dense models."""
    lo, hi = triangles.min(axis=1), triangles.max(axis=1)
    k = int((hi.max(0) - lo.min(0)).argmax())
    order = np.argsort(lo[:, k], kind="stable")
    stop = np.searchsorted(lo[order, k], hi[order, k], side="right")
    left, right = [], []
    for pos, i in enumerate(order):
        rest = order[pos+1:stop[pos]]
        j = rest[np.all((lo[rest] <= hi[i]) & (lo[i] <= hi[rest]), axis=1)]
        left.extend([i]*len(j))
        right.extend(j)
        if len(left) >= 8192 or (left and pos == len(order)-1):
            yield np.asarray(left), np.asarray(right)
            left.clear()
            right.clear()


def inspect_contacts(decoded, parts, *, join_map=None):
    """Use the compiler's face ranges to distinguish folded skin from separate joins."""
    vertices = np.asarray(decoded["vertices"], dtype=np.int64)
    if np.any((vertices < -4095) | (vertices > 4095)):
        raise ValueError("Surface inspection requires native coordinates within ±4095")
    faces = np.asarray(decoded["faces"], dtype=np.int64)
    triangles = vertices[faces]
    names = list(parts)
    part = np.empty(len(faces), dtype=int)
    mirrored_half = np.zeros(len(faces), dtype=bool)
    start = 0
    for index, name in enumerate(names):
        row = parts[name]
        n = row["face_count"]
        if row["first_face"] != start or n <= 0 or (row["mirrored"] and n % 2):
            raise ValueError("Surface inspection requires contiguous authored face ranges")
        part[start:start+n] = index
        if row["mirrored"]:
            mirrored_half[start+n//2:start+n] = True
        start += n
    if start != len(faces):
        raise ValueError("Incomplete surface face ranges")
    counts, joins, examples = Counter(), Counter(), {}
    for left, right in _pairs(triangles):
        cross, flat = _interiors(triangles[left], triangles[right])
        for match in np.flatnonzero(cross | flat):
            i, j = sorted((int(left[match]), int(right[match])))
            first, second = names[part[i]], names[part[j]]
            if first != second or mirrored_half[i] != mirrored_half[j]:
                joins[first, second] += 1
                if join_map is not None:
                    key = ((first, bool(mirrored_half[i])), (second, bool(mirrored_half[j])))
                    join_map[key] = join_map.get(key, 0) + 1
                continue
            counts[first] += 1
            if first not in examples:
                # Reverse the native [x,-z,y] mapping for the author.
                points = triangles[[i, j]][:, :, [0, 2, 1]] * [1, 1, -1]
                examples[first] = dict(kind="crossing" if cross[match] else "coplanar",
                                       faces=[i, j], author_xyz=points.tolist(),
                                       mirrored_half=bool(mirrored_half[i]))
    return dict(scope="triangle_interiors_per_authored_half", self_pairs=sum(counts.values()),
                mirror_pairs=sum(n for (a, b), n in joins.items() if a == b),
                by_part=dict(counts), examples=examples, join_pairs=sum(joins.values()),
                largest_joins=[dict(parts=list(pair), pairs=n) for pair, n in joins.most_common(8)])


def compare_joins(before, after):
    """Review changed interior intersections, including the non-dominant mirrored half."""
    def rows(keys):
        return [dict(parts=[dict(name=name, reflected=half) for name, half in pair],
                     before=before.get(pair, 0), after=after.get(pair, 0)) for pair in sorted(keys)]
    lost = before.keys() - after.keys()
    gained = after.keys() - before.keys()
    return dict(lost=rows(lost), gained=rows(gained),
                scope="Triangle interiors only. Touching and enclosed surfaces need visual inspection.",
                next=("Inspect changed joins in clay and reverse profile. Move the lock toward the tip "
                      "or include the adjacent part if the root should stay seated." if lost or gained else
                      "No pair appeared or vanished. Inspect overlap depth and the seam in clay."))
