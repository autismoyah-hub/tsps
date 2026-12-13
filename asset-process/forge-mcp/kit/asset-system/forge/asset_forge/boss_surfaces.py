"""Build an artist's closed, coloured boss surfaces from data, without executing author code."""
from __future__ import annotations

from collections import Counter
import hashlib
import io
import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from .fable_craft.mesh_kit import pack_hsl
from .osrs_codec import decode_model, encode_model
from .profiles import NATIVE_BOSS_ERAS, resolve_profile
from .surface_contacts import inspect_contacts


_TIERS = ("classic_low", "balanced", "flagship_max")


def _unit(v: np.ndarray) -> np.ndarray:
    length = np.linalg.norm(v)
    if not np.isfinite(length) or length < 1e-7:
        raise ValueError("A sweep needs distinct centres and cannot reverse at a ring")
    return v / length


def _sweep(part, level):
    """Transport a section along the author's path, including optional pointed ends."""
    rows = np.asarray(part["sweep"], dtype=float)
    if rows.ndim != 2 or rows.shape[1] != 5 or not 2 <= len(rows) <= 128:
        raise ValueError("sweep expects 2..128 [x,y,z,radius_u,radius_v] rows")
    if not np.isfinite(rows).all() or np.any(rows[:, 3:] < 0):
        raise ValueError("Invalid sweep coordinates or radii")
    sides = part.get("sides", [4, 6, 8])
    if isinstance(sides, list) and len(sides) == 3:
        sides = sides[level]
    if type(sides) is not int or not 3 <= sides <= 32:
        raise ValueError("Use 3..32 sides, or one sides value per polygon tier")
    u = np.asarray(part.get("axis", [1, 0, 0]), dtype=float)
    if u.shape != (3,):
        raise ValueError("axis must be a three-vector")
    u = _unit(u)
    theta = np.arange(sides) * (2 * np.pi / sides) + np.deg2rad(float(part.get("phase", 0)))
    points = []
    rings = []
    path = rows[:, :3]
    tangents = [_unit(v) for v in np.diff(path, axis=0)]
    for i, (p, (w, h)) in enumerate(zip(path, rows[:, 3:])):
        if w == 0 or h == 0:
            if w != h or i not in (0, len(rows)-1):
                raise ValueError("Only endpoints may have two zero radii")
            rings.append([len(points)])
            points.append(p)
            continue
        d = tangents[0] if i == 0 else tangents[-1] if i == len(rows)-1 else _unit(tangents[i-1]+tangents[i])
        if abs(u @ d) > .999:
            u = np.eye(3)[np.argmin(abs(d))]
        u = _unit(u - (u @ d) * d)
        v = np.cross(d, u)
        rings.append(list(range(len(points), len(points)+sides)))
        points.extend(p + np.outer(w*np.cos(theta), u) + np.outer(h*np.sin(theta), v))
    if len(points) < 4:
        raise ValueError("A sweep needs at least one nonzero cross section")
    faces, roles = [], []
    bands = part["paint"]
    if isinstance(bands, str):
        bands = [bands] * (len(rings)-1)
    if not isinstance(bands, list) or len(bands) != len(rings)-1:
        raise ValueError("Supply one paint role per interval")
    for band in bands:
        if isinstance(band, list) and len(band) != sides:
            raise ValueError("A section paint list requires one role per side")
    for a, b, role in zip(rings, rings[1:], bands):
        for k in range(sides):
            shade = role[k] if isinstance(role, list) else role
            i, j = k % len(a), (k+1) % len(a)
            g, h = k % len(b), (k+1) % len(b)
            if i != j:
                faces.append((a[i], a[j], b[h]))
                roles.append(shade)
            if g != h:
                faces.append((a[i], b[h], b[g]))
                roles.append(shade)
    for ring, role in ((rings[0][::-1], bands[0]), (rings[-1], bands[-1])):
        cap = role[0] if isinstance(role, list) else role
        for k in range(1, len(ring)-1):
            faces.append((ring[0], ring[k], ring[k+1]))
            roles.append(cap)
    return points, faces, roles


def window(part):
    """Join a closed sequence of contours, such as outer front, inner front, inner back, outer back."""
    rings=np.asarray(part["window"],float)
    if (rings.ndim!=3 or rings.shape[2]!=3 or not 3<=len(rings)<=16 or
            not 3<=rings.shape[1]<=64 or not np.isfinite(rings).all()):
        raise ValueError("Draw 3..16 corresponding window rings of 3..64 xyz points")
    count,width,_=rings.shape
    if len(np.unique(np.rint(rings.reshape(-1,3)),axis=0))!=count*width:
        raise ValueError("Window nodes coincide after snapping")
    paint=part["paint"]
    if isinstance(paint,str):
        paint=[paint]*count
    if not isinstance(paint,list) or len(paint)!=count:
        raise ValueError("Supply one paint per window band, including the closing band")
    faces,roles=[],[]
    for i,role in enumerate(paint):
        a=i*width
        b=((i+1)%count)*width
        for j in range(width):
            k=(j+1)%width
            faces.extend([(a+j,a+k,b+k),(a+j,b+k,b+j)])
            roles.extend([role,role])
    return rings.reshape(-1,3), faces, roles


def _fold(part):
    """A closed, ridged plate with independently drawn front and back apexes."""
    rim = np.asarray(part["rim"], dtype=float)
    if rim.ndim != 2 or rim.shape[1] != 3 or not 3 <= len(rim) <= 64:
        raise ValueError("rim expects 3..64 perimeter points")
    n = len(rim)
    points = np.vstack((rim, np.asarray(part["peaks"], dtype=float)))
    if points.shape != (n+2, 3):
        raise ValueError("Specify both peaks of a folded plate")
    paint = part["paint"]
    if isinstance(paint, str):
        paint = [paint]*n
    if not isinstance(paint, list) or len(paint) != n:
        raise ValueError("Specify one paint role per rim edge")
    faces = [(i, (i+1) % n, n) for i in range(n)]
    faces.extend(((i+1) % n, i, n+1) for i in range(n))
    return points, faces, list(paint) + [part.get("back", paint[0])]*n


def _panel(part):
    """Weld a shaped, two-sided grid into one skin, including its perimeter."""
    rows = np.asarray(part["panel"], dtype=float)
    if rows.ndim != 3 or rows.shape[2] != 6 or not all(2 <= n <= 32 for n in rows.shape[:2]):
        raise ValueError("panel expects a 2..32 by 2..32 grid of [x,y,z,dx,dy,dz]")
    h, w = rows.shape[:2]
    start = rows[:, :, :3].reshape(-1, 3)
    end = start + rows[:, :, 3:].reshape(-1, 3)
    points = np.rint(np.vstack((start, end)))
    if not np.isfinite(points).all() or np.abs(points).max() > 4095:
        raise ValueError("Invalid panel extent")
    if part.get("mirror") and points[:, 0].min() < 0 < points[:, 0].max():
        raise ValueError("Mirrored panel crosses the centre plane after snapping. "
                         "Check the back offsets or draw a single unmirrored panel")
    if len(np.unique(points, axis=0)) != len(points):
        raise ValueError("Panel nodes touch after rounding")
    def grid(value):
        if isinstance(value, str):
            return [[value]*(w-1) for _ in range(h-1)]
        if (not isinstance(value, list) or len(value) != h-1 or
                any(not isinstance(row, list) or len(row) != w-1 or
                    any(not isinstance(color, str) for color in row) for row in value)):
            raise ValueError("Supply one paint role or a grid of roles, one per panel cell")
        return value
    paint = grid(part["paint"])
    back = grid(part.get("back", paint))
    faces, roles = [], []
    n = w*h
    for y, row in enumerate(paint):
        for x, role in enumerate(row):
            a = y*w+x
            faces.extend([(a, a+1, a+w+1), (a, a+w+1, a+w)])
            roles.extend([role, role])
    # A local reversal of thickness can put one skin through the other. Check
    # both snapped surfaces at each corner, before reversing the back winding.
    ids = np.asarray(faces)
    offsets = (points[n:]-points[:n])[ids]
    normals = []
    for side in (0, n):
        a, b, c = points[ids+side].transpose(1, 0, 2)
        normals.append(np.cross(b-a, c-a))
    thickness = np.einsum("sij,ikj->sik", np.asarray(normals), offsets)
    if not (np.all(thickness > 0) or np.all(thickness < 0)):
        raise ValueError("A panel folds through its thickness or has a flat edge")
    faces.extend((c+n, b+n, a+n) for a, b, c in ids.tolist())
    roles.extend(role for row in back for role in row for _ in range(2))
    border = np.arange(n).reshape(h, w)
    rim = np.concatenate([border[0, :-1], border[:-1, -1],
                          border[-1, :0:-1], border[:0:-1, 0]]).tolist()
    for a, b in zip(rim, rim[1:]+rim[:1]):
        faces.extend([(b, a, a+n), (b, a+n, b+n)])
        roles.extend([part.get("edge", paint[0][0])]*2)
    return points, faces, roles


def _plate_cap(ring, cap):
    """Tile a loft end with peaked polygons sharing the ring and interior nodes."""
    if set(cap) - {"nodes", "plates"}:
        raise ValueError("A plate cap takes nodes and plates")
    nodes = cap.get("nodes", [])
    plates = cap.get("plates")
    if not isinstance(nodes, list) or len(nodes) > 128 or not isinstance(plates, list) or not 1 <= len(plates) <= 128:
        raise ValueError("Use at most 128 internal nodes and 1..128 plates per cap")

    def xyz(point):
        a = np.asarray(point, dtype=float)
        if a.shape != (3,) or not np.isfinite(a).all() or np.max(np.abs(a)) > 4095:
            raise ValueError("Expected a finite xyz point for a plate")
        return a

    def paint(item, count):
        roles = item["paint"]
        if isinstance(roles, str):
            return [roles] * count
        if not isinstance(roles, list) or len(roles) != count or not all(isinstance(r, str) for r in roles):
            raise ValueError("Supply one paint role or one per plate edge")
        return roles

    points = [xyz(p) for p in ring] + [xyz(p) for p in nodes]
    boundary = len(ring)
    size = len(points)
    # Author the cap looking down its dominant axis. Reject backward facets even
    # if the complete loft would still have a positive signed volume.
    ends = np.rint(points[:boundary])
    normal = np.cross(ends, np.roll(ends, -1, axis=0)).sum(axis=0)
    axis = int(np.argmax(np.abs(normal)))
    sign = np.sign(normal[axis])
    if not sign:
        raise ValueError("Plate cap has no projected area")
    u, v = np.delete(ends, axis, axis=1).T
    # A self-crossing boundary can hide two layers with consistent winding.
    for i in range(boundary):
        a, b = (i - 1) % boundary, i
        side = (u[b]-u[a])*(v-v[a]) - (v[b]-v[a])*(u-u[a])
        for j in range(i+2, boundary):
            if i == 0 and j == boundary-1:
                continue
            c, d = j-1, j
            if side[c]*side[d] > 0:
                continue
            other = (u[d]-u[c])*(v-v[c]) - (v[d]-v[c])*(u-u[c])
            if other[a]*other[b] > 0:
                continue
            if all(max(min(t[a], t[b]), min(t[c], t[d])) <= min(max(t[a], t[b]), max(t[c], t[d]))
                   for t in (u, v)):
                raise ValueError("Crossing ring on plate cap")

    faces, roles = [], []
    # The end ring consumes one side of each perimeter edge. Interior edges
    # must occur once in each direction, even on unselected art variants.
    edges = Counter(((i+1) % boundary, i) for i in range(boundary))
    for cell in plates:
        if not isinstance(cell, dict) or set(cell) - {"rim", "peak", "paint", "bevel"}:
            raise ValueError("Plate needs rim, peak, paint and optional bevel")
        rim = cell["rim"]
        if (not isinstance(rim, list) or not 3 <= len(rim) <= 32 or
                any(type(k) is not int or not 0 <= k < size for k in rim) or len(set(rim)) != len(rim)):
            raise ValueError("A plate rim needs 3..32 distinct ring or node indices")
        edges.update(zip(rim, rim[1:] + rim[:1]))
        peak = xyz(cell["peak"])
        if "bevel" in cell:
            bevel = cell["bevel"]
            if not isinstance(bevel, dict) or set(bevel) != {"inset", "offset", "paint"}:
                raise ValueError("A bevel needs inset, offset and paint")
            fraction = bevel["inset"]
            if type(fraction) not in (float, int) or not 0 < fraction < 1:
                raise ValueError("Plate inset must lie strictly between zero and one")
            offset = xyz(bevel["offset"])
            inner = list(range(len(points), len(points)+len(rim)))
            points.extend(points[k] + fraction*(peak-points[k]) + offset for k in rim)
            for j, shade in enumerate(paint(bevel, len(rim))):
                k = (j+1) % len(rim)
                faces.extend([(rim[j], rim[k], inner[k]), (rim[j], inner[k], inner[j])])
                roles.extend([shade, shade])
            rim = inner
        faces.extend((a, b, len(points)) for a, b in zip(rim, rim[1:] + rim[:1]))
        roles.extend(paint(cell, len(rim)))
        points.append(peak)
    if (any(n != 1 or edges[b, a] != 1 for (a, b), n in edges.items()) or
            {a for a, _ in edges} != set(range(size)) or size - len(edges)//2 + len(plates) != 1):
        raise ValueError("Plate rims must tile the end ring once, with no gaps or unused nodes")
    snapped = np.rint(points)
    a, b, c = snapped[np.asarray(faces)].transpose(1, 0, 2)
    if len(np.unique(snapped, axis=0)) != len(points) or np.any(np.cross(b-a, c-a)[:, axis]*sign <= 0):
        raise ValueError("A plate folds or collapses after snapping. Check its peak, bevel and rim")
    return points[boundary:], faces, roles


def _loft(part):
    """Connect drawn cross sections. A limb can replace a rectangular patch of the skin."""
    def sections(rows, minimum):
        arr = np.asarray(rows, dtype=float)
        if (arr.ndim != 3 or arr.shape[2] != 3 or not minimum <= len(arr) <= 128
                or not 3 <= arr.shape[1] <= 32 or not np.isfinite(arr).all()):
            raise ValueError("Draw equal rings with 3..32 xyz points in each")
        return arr

    def paint(item, count, width):
        rows = item["paint"]
        if isinstance(rows, str):
            rows = [rows] * count
        if not isinstance(rows, list) or len(rows) != count:
            raise ValueError("Supply one paint role or row per loft interval")
        cells = [([r] * width if isinstance(r, str) else r) for r in rows]
        if any(not isinstance(r, list) or len(r) != width or
               not all(isinstance(role, str) for role in r) for r in cells):
            raise ValueError("Supply one paint role per loft edge")
        return cells

    grid = sections(part["loft"], 2)
    n, w, _ = grid.shape
    points = list(grid.reshape(-1, 3))
    faces, roles = [], []
    cells = paint(part, n-1, w)

    def close(ring, tip, shades, reverse=False):
        if isinstance(tip, dict):
            extra, triangles, paint_roles = _plate_cap([points[i] for i in ring], tip)
            ids = list(ring) + list(range(len(points), len(points)+len(extra)))
            points.extend(extra)
            for a, b, c in triangles:
                faces.append((ids[b], ids[a], ids[c]) if reverse else (ids[a], ids[b], ids[c]))
            roles.extend(paint_roles)
            return
        tip = np.asarray(tip, dtype=float)
        if tip.shape != (3,):
            raise ValueError("Each end requires an xyz point")
        for i, a in enumerate(ring):
            b = ring[(i+1) % len(ring)]
            faces.append((b, a, len(points)) if reverse else (a, b, len(points)))
            roles.append(shades[i])
        points.append(tip)

    def strip(a, b, shades, row=None):
        for i, shade in enumerate(shades):
            if (row, i) in holes:
                continue
            j = (i+1) % len(shades)
            faces.extend(((a[i], a[j], b[j]), (a[i], b[j], b[i])))
            roles.extend((shade, shade))

    holes = set()
    sockets = part.get("sockets", [])
    if not isinstance(sockets, list) or len(sockets) > 32:
        raise ValueError("Use a list of at most 32 socket attachments")
    for socket in sockets:
        if not isinstance(socket, dict):
            raise ValueError("Expected a socket object")
        patch = socket["patch"]
        if not isinstance(patch, list) or len(patch) != 4 or any(type(i) != int for i in patch):
            raise ValueError("A socket patch is [interval, edge, height, width]")
        y, x, h, d = patch
        if not (0 <= y < y+h < n and 0 <= x < w and 0 < d < w and 2*(h+d) <= 32):
            raise ValueError("Socket patch exceeds the loft or ring size")
        cut = {(r, c % w) for r in range(y, y+h) for c in range(x, x+d)}
        if cut & holes:
            raise ValueError("Overlapping socket patches")
        holes.update(cut)
        # Follow the winding of the removed faces, wrapping past the seam as needed.
        ring = ([y*w+(x+j) % w for j in range(d)] +
                [(y+j)*w+(x+d) % w for j in range(h)] +
                [(y+h)*w+(x+d-j) % w for j in range(d)] +
                [(y+h-j)*w+x for j in range(h)])
        branch = sections(socket["rings"], 1)
        if branch.shape[1] != len(ring):
            raise ValueError("Socket rings must match the patch perimeter")
        material = paint(socket, len(branch), len(ring))
        for coords, shades in zip(branch, material):
            fresh = list(range(len(points), len(points)+len(ring)))
            points.extend(coords)
            strip(ring, fresh, shades)
            ring = fresh
        close(ring, socket["tip"], material[-1])

    start, end = part["tips"]
    close(list(range(w)), start, cells[0], reverse=True)
    for y in range(n-1):
        strip(range(y*w, (y+1)*w), range((y+1)*w, (y+2)*w), cells[y], y)
    close(list(range((n-1)*w, n*w)), end, cells[-1])
    # Inner grid vertices of the removed patches have no incident faces.
    used, inverse = np.unique(faces, return_inverse=True)
    return np.asarray(points)[used], inverse.reshape(-1, 3), roles


def _frond(part):
    """Fold a plate along a curved midrib, keeping both edge bands on the same skin."""
    rows = np.asarray(part["frond"], dtype=float)
    ends = np.asarray(part.get("tips"), dtype=float)
    if rows.ndim != 2 or rows.shape[1] != 8 or not 2 <= len(rows) <= 128:
        raise ValueError("frond needs 2..128 [x,y,z,half_x,half_y,half_z,rise,back] rows")
    if ends.shape != (2, 3) or not np.isfinite(ends).all():
        raise ValueError("frond needs a base and a tip, both xyz points")
    if not np.isfinite(rows).all() or np.any(rows[:, 6:] <= 0):
        raise ValueError("Use finite frond coordinates and positive rise and back depth")
    path = np.vstack([ends[0], rows[:, :3], ends[1]])
    steps = np.diff(path, axis=0)
    lengths = np.linalg.norm(steps, axis=1)
    if np.any(lengths < 1e-6):
        raise ValueError("Use distinct frond stations including the tips")
    directions = steps / lengths[:, None]
    rings = []
    previous = None
    for i, row in enumerate(rows):
        centre, half = row[:3], row[3:6]
        tangent = directions[i] + directions[i+1]
        front = np.cross(half, tangent)
        if np.linalg.norm(front) < 1e-6:
            raise ValueError("Frond half-width must cross the local path")
        front /= np.linalg.norm(front)
        if previous is not None and front @ previous <= 0:
            raise ValueError("Frond turns inside out. Add a station to describe the turn")
        previous = front
        peak = front * row[6]
        rings.append([centre-half, centre-.75*half+.45*peak, centre+peak,
                      centre+.75*half+.45*peak, centre+half, centre-front*row[7]])
    return _loft(dict(part, loft=rings))


def _surface(part, level, regions=None):
    if sum(k in part for k in ("sweep", "rim", "panel", "loft", "frond", "window", "skin")) != 1:
        raise ValueError("Each part requires exactly one of sweep, rim, panel, loft, frond, window or skin")
    if "sockets" in part and "loft" not in part:
        raise ValueError("Sockets need a loft")
    if "skin" in part:
        from .creature_skin import sculpt
        points, faces, roles, labels = sculpt(part["skin"])
        if regions is not None:
            regions.extend(labels)
    elif "window" in part:
        points, faces, roles = window(part)
    elif "frond" in part:
        points, faces, roles = _frond(part)
    elif "loft" in part:
        points, faces, roles = _loft(part)
    elif "sweep" in part:
        points, faces, roles = _sweep(part, level)
    elif "panel" in part:
        points, faces, roles = _panel(part)
    else:
        points, faces, roles = _fold(part)
    if "lean" in part:
        # Apply after tiling so a raked notch need not be a height field in the
        # cap projection. The affine shear preserves winding and volume.
        lean = np.asarray(part["lean"], dtype=float)
        if lean.shape != (3,) or not np.isfinite(lean).all():
            raise ValueError("lean expects [dx per unit height, dy per unit height, pivot z]")
        points = np.array(points, dtype=float, copy=True)
        points[:, :2] += np.outer(points[:, 2]-lean[2], lean[:2])
    if "bend_above" in part:
        rule = part["bend_above"]
        if (not isinstance(rule, dict) or set(rule) != {"lock", "free", "dx", "dy"}
                or any(type(k) is not int or abs(k) > 4095 for k in rule.values())
                or rule["lock"] >= rule["free"]):
            raise ValueError("bend_above needs integer dx, dy and lock lower than free")
        points = np.array(points, dtype=float, copy=True)
        weight = np.clip((np.rint(points[:, 2])-rule["lock"])/(rule["free"]-rule["lock"]), 0, 1)
        points[:, :2] += np.outer(weight, [rule["dx"], rule["dy"]])
    if "plant" in part:
        # Keep the joint above the bend fixed. The last contact is an author
        # decision, including hovering or sinking into the ground.
        rule = part["plant"]
        if (not isinstance(rule, dict) or set(rule) != {"z", "lock_above"}
                or any(type(x) is not int or abs(x) > 4095 for x in rule.values())):
            raise ValueError("plant requires integer z and lock_above")
        points = np.array(points, dtype=float, copy=True)
        # A joint rounded up to the lock height is protected too.
        z = points[:, 2]
        z[:] = np.rint(z)
        root, stop = float(z.min()), rule["lock_above"]
        if not root < stop <= z.max() or not rule["z"] < stop:
            raise ValueError("lock_above must be above both soles and within the part")
        z += np.maximum(0, (stop-z)/(stop-root)) * (rule["z"]-root)
    v = np.rint(np.asarray(points, dtype=float))
    if not np.isfinite(v).all() or np.abs(v).max() > 4095:
        raise ValueError("Invalid point or extent outside +/-4095 game units")
    f = np.asarray(faces, dtype=int)
    a, b, c = v[f].transpose(1, 0, 2)
    cross = np.cross(b-a, c-a)
    if np.any(np.linalg.norm(cross, axis=1) < .5):
        raise ValueError("An integer-snapped triangle collapsed. Widen or remove the narrow section")
    volume6 = float(np.sum(cross * a))
    if abs(volume6) < 1:
        raise ValueError("Surface has no enclosed volume")
    if volume6 < 0:
        f = f[:, ::-1]
    return v.astype(int), f, roles


def _panel_variant(part, level):
    """Keep paint and wall thickness fixed while redrawing a panel at higher detail."""
    changes = part["panel_positions"]
    if "panel" not in part or not isinstance(changes, dict) or not changes:
        raise ValueError("panel_positions needs a panel and a nonempty map of higher tiers")
    first = _TIERS.index(part.get("min_tier", "classic_low"))
    available = _TIERS[first+1:]
    if not changes.keys() <= set(available):
        raise ValueError("panel_positions may only name tiers above this panel's starting tier")
    # Check even the unused variants so a shared specification cannot carry a
    # broken shape that only fails at the next detail level.
    previous, _, _ = _panel(part)
    base = np.asarray(part["panel"], dtype=float)
    selected, source = part, _TIERS[first]
    for tier in available:
        if tier not in changes:
            continue
        xyz = np.asarray(changes[tier], dtype=object)
        if xyz.shape != base[:, :, :3].shape or any(type(v) not in (int, float) for v in xyz.flat):
            raise ValueError(f"{tier} needs one numeric xyz triple per original panel node")
        grid = base.copy()
        grid[:, :, :3] = xyz
        variant = dict(part, panel=grid)
        points, _, _ = _panel(variant)
        if np.array_equal(points, previous):
            raise ValueError(f"{tier} panel positions have no effect after snapping")
        previous = points
        if _TIERS.index(tier) <= level:
            selected, source = variant, tier
    return selected, source


def _era_surface(part, level, era, palette):
    """Pick between two complete drawings of a named feature at the same tier."""
    options = part["era_shapes"]
    if (era not in NATIVE_BOSS_ERAS or not isinstance(options, dict)
            or set(options) != set(NATIVE_BOSS_ERAS)):
        raise ValueError("Static boss era_shapes needs both 2007_classic and rev239_osrs")
    if set(part) - {"name", "mirror", "min_tier", "era_shapes"}:
        raise ValueError("Keep surface geometry and paint inside each era_shapes entry")
    drawings = {}
    for key, drawing in options.items():
        if (not isinstance(drawing, dict) or set(drawing) &
                {"name", "mirror", "min_tier", "era_shapes", "panel_positions"}):
            raise ValueError("Supply a complete surface without nested selectors per era")
        v, f, roles = _surface(drawing, level)
        if any(role not in palette for role in roles):
            raise ValueError(f"Unknown paint role in {key}")
        drawings[key] = (v, f, roles)
    # Reordering indices, splitting the same points into different faces or
    # changing only colour does not constitute a second drawn contour.
    a, b = (np.unique(v, axis=0) for v, _, _ in drawings.values())
    if np.array_equal(a, b):
        raise ValueError("Era shapes must differ after snapping to native coordinates")
    return drawings[era]


def _reach(vertices, faces, tags, rule):
    """Resize one outer interval, leaving all other snapped author points locked."""
    if not isinstance(rule, dict) or set(rule) - {"parts"} != {"limit", "lock", "from", "to"}:
        raise ValueError("reshape_side requires limit, lock, from and to")
    if (rule["limit"] not in ("min_x", "max_x", "min_y", "max_y", "max_z")
            or any(type(rule[k]) is not int or abs(rule[k]) > 4095 for k in ("lock", "from", "to"))):
        raise ValueError("Use a signed side limit and integer lock, from and to")
    tip, axis = rule["limit"].split("_")
    dim = "xyz".index(axis)
    sign = 1 if tip == "max" else -1
    lock, old, new = [sign*rule[k] for k in ("lock","from","to")]
    v = np.array(vertices, dtype=int, copy=True)
    f = np.asarray(faces, dtype=int)
    u = sign*v[:,dim]
    if not (u.min() <= lock < min(old, new) and u.max() == old and old != new):
        raise ValueError("Check the measured from limit, unchanged lock and desired to limit")
    old_positions = np.unique(v, axis=0)
    change = u > lock
    if "parts" in rule:
        names = rule["parts"]
        if (not isinstance(names, list) or not names or
                any(not isinstance(n, str) or n not in tags for n in names) or len(set(names)) != len(names)):
            raise ValueError("Choose distinct active parts for the side adjustment")
        allowed = np.zeros(len(v), dtype=bool)
        for name in names:
            row = tags[name]
            first = row["first_face"]
            allowed[f[first:first+row["face_count"]]] = True
        if u[allowed].max() != old or (u[~allowed] > new).any():
            raise ValueError("Selected parts must reach the old limit and every protected part must fit the new one")
        change &= allowed
        fixed = {tuple(p) for p in v[~allowed]}
        if any(tuple(p) in fixed for p in v[change]):
            raise ValueError("Side would split a shared point. Include the connected parts or move the lock")
    v[change,dim] = sign*np.rint(lock+(u[change]-lock)*(new-lock)/(old-lock)).astype(int)
    a, b, c = v[f].transpose(1,0,2)
    if len(np.unique(v, axis=0)) != len(old_positions) or not np.all(np.any(np.cross(b-a,c-a), axis=1)):
        raise ValueError("reshape_side collapsed snapped geometry. Reduce the change or redraw the tip")
    for tag in tags.values():
        if "regions" not in tag:
            continue
        start = tag["first_face"]
        hashes = {}
        labels = tag["regions"] * (2 if tag["mirrored"] else 1)
        for i,label in enumerate(labels,start):
            if not change[f[i]].any():
                continue
            hashes.setdefault(label, hashlib.sha256(tag["region_sha256"][label].encode())).update(
                np.asarray(v[f[i]], dtype=">i4").tobytes())
        tag["region_sha256"].update({k:h.hexdigest() for k,h in hashes.items()})
    return v


def _stride(vertices, faces, rule, sign):
    """Offset two mirrored limbs in opposite directions, pinning the upper joint."""
    if (not isinstance(rule, dict) or set(rule) != {"forward", "free_below", "lock_above"}
            or any(type(x) is not int or abs(x) > 4095 for x in rule.values())
            or rule["free_below"] >= rule["lock_above"]):
        raise ValueError("stride needs integer forward and free_below lower than lock_above")
    low, high = rule["free_below"], rule["lock_above"]
    v = vertices.copy()
    weight = np.clip((high-v[:, 2]) / (high-low), 0, 1)
    v[:, 1] -= np.rint(weight * sign * rule["forward"]).astype(int)
    a, b, c = v[faces].transpose(1, 0, 2)
    normals = np.cross(b-a, c-a)
    if (np.abs(v).max() > 4095 or not np.all(normals.any(axis=1))
            or float(np.sum(normals*a)) < 1):
        raise ValueError("Step collapsed or inverted a limb. Reduce forward or move the lock")
    return v


def _bad_seams(vertices, edges, tags, face_count):
    """Report a few actual post-weld conflicts, preserving both reflected halves."""
    owners = []
    for name, span in tags.items():
        count = span["face_count"]
        for i in range(count):
            reflected = span["mirrored"] and i >= count//2
            owners.append(name + (" (reflected)" if reflected else ""))
    incidence = {}
    for i,(a,b) in enumerate(edges.tolist()):
        key = (min(a,b),max(a,b))
        incidence.setdefault(key,[]).append((a,b,owners[i%face_count]))
    issues = []
    for (a,b), hits in incidence.items():
        if a != b and len(hits) == 2 and hits[0][0] != hits[1][0]:
            continue
        names = list(dict.fromkeys(h[2] for h in hits))
        parts = ", ".join(names[:6]) + (", ..." if len(names)>6 else "")
        why = "same winding" if len(hits) == 2 else f"{len(hits)} incident faces"
        issues.append(f"{parts} at {vertices[a].tolist()} to {vertices[b].tolist()} ({why})")
        if len(issues) >= 4:
            break
    return ". ".join(issues)


def _compile(spec, level, budget, *, era=None):
    offset = spec.get("root_offset", [0, 0, 0])
    if (not isinstance(offset, list) or len(offset) != 3
            or any(type(n) is not int or abs(n) > 4095 for n in offset)):
        raise ValueError("root_offset requires three integer author coordinates")
    offset = np.asarray(offset, dtype=int)
    palette = {}
    for key, hsl in spec["palette"].items():
        if (not isinstance(hsl, list) or len(hsl) != 3 or
                any(type(v) is not int or not 0 <= v < limit for v, limit in zip(hsl, (64, 8, 128)))):
            raise ValueError(f"Invalid HSL for {key}")
        palette[key] = pack_hsl(*hsl)
    if not 1 <= len(spec["parts"]) <= 500:
        raise ValueError("Expect 1..500 authored parts")
    tags, vertices, triangles, colors = {}, [], [], []
    names = set()
    for part in spec["parts"]:
        name = part["name"]
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError("Use unique part names")
        names.add(name)
        mirror = part.get("mirror", False)
        if not isinstance(mirror, bool):
            raise ValueError("mirror must be boolean")
        source = None
        regions = []
        try:
            if "panel_positions" in part and "era_shapes" not in part:
                part, source = _panel_variant(part, level)
            if _TIERS.index(part.get("min_tier", "classic_low")) > level:
                continue
            if "era_shapes" in part:
                v, f, roles = _era_surface(part, level, era, palette)
            else:
                v, f, roles = _surface(part, level, regions)
            paint = [palette[k] for k in roles]
        except (ValueError, KeyError, TypeError, OverflowError) as exc:
            raise ValueError(f"{name} • {exc}") from exc
        start = len(triangles)
        stride = part.get("stride")
        if "stride" in part and (not mirror or "sweep" not in part or stride is None):
            raise ValueError("stride requires paired mirrored sweeps")
        for sign in ((1, -1) if mirror else (1,)):
            posed = v if stride is None else _stride(v, f, stride, sign)
            ids = f if sign == 1 else f[:, ::-1]
            triangles.extend(ids + len(vertices))
            vertices.extend(posed * [sign, 1, 1] + offset)
            colors.extend(paint)
        tags[name] = {"first_face": start, "face_count": len(triangles)-start,
                      "paint_roles": dict(Counter(roles * (2 if mirror else 1))), "mirrored": mirror}
        if regions:
            tags[name]["regions"] = regions
            # Hash author coordinates, not global indices, which change on every weld.
            hashes = {}
            for label, face, colour in zip(regions, f, paint, strict=True):
                hashes.setdefault(label, hashlib.sha256()).update(
                    np.asarray([*(v[face]+offset).flat, colour], dtype=">i4").tobytes())
            tags[name]["region_sha256"] = {k: h.hexdigest() for k, h in hashes.items()}
        if source is not None:
            tags[name]["panel_tier"] = source
        if "era_shapes" in part:
            tags[name]["era_shape"] = era
        if len(triangles) > budget:
            raise ValueError(f"{name} exceeds the resolved triangle budget of {budget}")
    if not tags:
        raise ValueError("No authored parts at the requested polygon tier")
    if "reshape_side" in spec:
        vertices = _reach(vertices, triangles, tags, spec["reshape_side"])
    # Weld after snapping, including joins shared by different authored parts.
    v, inverse = np.unique(vertices, axis=0, return_inverse=True)
    if np.abs(v).max() > 4095:
        raise ValueError("root_offset moves the drawing outside +/-4095 game units")
    f = inverse.reshape(-1)[np.asarray(triangles)]
    edges = np.vstack((f[:, :2], f[:, 1:], f[:, [2, 0]]))
    _, count = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    if np.any(count != 2) or len(np.unique(edges, axis=0)) != len(edges):
        detail = _bad_seams(v, edges, tags, len(f))
        raise ValueError(f"Bad shared seam after snapping. {detail}. Check coincident parts, "
                         "section sides or winding at these author coordinates.")
    return {"vertices": (v[:, [0, 2, 1]] * [1, -1, 1]).tolist(),
            "faces": f.tolist(), "colors": colors}, tags


def build_boss_surfaces(spec_path: str | Path, out_bin: str | Path, *,
                        join_map=None,
                        polygon_tier: str = "balanced", scale_tiles: str = "5x5",
                        creativity: int = 8, rev_era: str = "rev239_osrs",
                        palette_guard: str = "strict_anti_crush") -> dict[str, Any]:
    """Produce the actual model and an identical neutral-colour companion for inspection."""
    if rev_era not in NATIVE_BOSS_ERAS:
        raise ValueError("Static boss surfaces support 2007_classic and rev239_osrs")
    prof = resolve_profile("boss_hd_static", polygon_tier=polygon_tier, scale_tiles=scale_tiles,
                           creativity=creativity, rev_era=rev_era, palette_guard=palette_guard)
    tiles = prof["scale"]["tiles"]
    if tiles[0] != tiles[1] or scale_tiles == "room_chunk":
        raise ValueError("NPC footprints must be square")
    level = _TIERS.index(polygon_tier)
    source, out = Path(spec_path), Path(out_bin)
    if out.suffix.lower() != ".bin":
        raise ValueError("Use a .bin output")
    src = source.read_bytes()
    spec = json.loads(src.decode("utf-8-sig"))
    reference = (source.parent / spec["reference_png"]).read_bytes()
    if "boss_plan" in spec:
        _check_plan(spec["boss_plan"], prof)
    with Image.open(io.BytesIO(reference)) as ref:
        if ref.format != "PNG":
            raise ValueError("Expected a local PNG reference")
        ref.load()
    model, parts = _compile(spec, level, prof["computed_budgets"]["target_tris_per_part"], era=rev_era)
    raw = encode_model(model)
    clay = encode_model(dict(model, colors=[pack_hsl(0, 0, 62)] * len(model["faces"])))
    decoded = decode_model(raw)
    if any(not np.array_equal(decoded[k], model[k]) for k in ("vertices", "faces", "colors")):
        raise ValueError("Geometry or paint changed during native encoding")
    dest_clay, dest_meta = out.with_suffix(".clay.bin"), out.with_suffix(".surfaces.json")
    if any(p.exists() for p in (out, dest_clay, dest_meta)):
        raise FileExistsError("Preserve earlier builds. Use a new output stem")
    recipe = {"spec_sha256": hashlib.sha256(src).hexdigest(), "polygon_tier": polygon_tier,
              "reference_sha256": hashlib.sha256(reference).hexdigest(),
              "size_tiles": tiles[0], "rev_era": rev_era, "creativity": creativity,
              "palette_guard": palette_guard, "triangle_budget": prof["computed_budgets"]["target_tris_per_part"]}
    panel_tiers = {name: v["panel_tier"] for name, v in parts.items() if "panel_tier" in v}
    if panel_tiers:
        recipe["panel_tiers"] = panel_tiers
    variants = [k for k, v in parts.items() if "era_shape" in v]
    if variants:
        recipe["era_parts"] = variants
    if "boss_plan" in spec:
        plan = spec["boss_plan"]
        recipe.update(prompt_sha256=plan["prompt_sha256"], asset_name=plan["inputs"]["asset_name"],
                      omitted_parts=[p["name"] for p in spec["parts"] if p["name"] not in parts])
    stats = {"ok": True, "status": "encoded_for_inspection", "model_bin": str(out),
             "clay_bin": str(dest_clay), "surface_manifest": str(dest_meta), "recipe": recipe,
             "model_sha256": hashlib.sha256(raw).hexdigest(), "clay_sha256": hashlib.sha256(clay).hexdigest(),
             "verts": len(model["vertices"]), "tris": len(model["faces"]), "bytes": len(raw),
             "surface_contacts": inspect_contacts(decoded, parts, join_map=join_map),
             "acceptance_status": "pending_owner_verdict"}
    from .creature_read import reach_read, support_read
    stats["reach"] = reach_read(decoded, spec.get("reach"))
    if "supports" in spec:
        stats["stance"] = support_read(decoded, parts, spec["supports"])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(raw)
    dest_clay.write_bytes(clay)
    dest_meta.write_text(json.dumps(dict(stats, parts=parts), indent=2), encoding="utf-8")
    return stats


def _check_plan(plan, profile):
    """Reconstruct the hero prompt. These checks cannot establish authorship."""
    from .prompts import build_prompt

    if not isinstance(plan, dict) or not isinstance(plan.get("inputs"), dict):
        raise ValueError("Expected boss_plan from build_prompt")
    args = plan["inputs"]
    required = dict(domain_id="boss_hd_static", mode="hero_concept",
                    rev_era=profile["rev_era"], creativity=profile["creativity"]["level"],
                    scale_tiles=profile["scale"]["name"], polygon_tier=profile["polygon_tier"]["name"],
                    palette_guard=profile["palette_guard"]["name"])
    for key, value in required.items():
        if type(args.get(key)) is not type(value) or args[key] != value:
            raise ValueError(f"Hero prompt and build disagree on {key}")
    try:
        result = build_prompt(**args)
    except (KeyError, TypeError, AttributeError) as err:
        raise ValueError("Invalid boss_plan inputs") from err
    if result["boss_plan"] != plan or not result["lint"]["ok"]:
        raise ValueError("Hero prompt or plan changed since build_prompt")
