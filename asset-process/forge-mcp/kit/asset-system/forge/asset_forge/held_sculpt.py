"""Resolve named, twistable sections into the ordinary editable held loft format."""
import hashlib
import json
from pathlib import Path

import numpy as np

from .boss_surfaces import _unit, _compile, window
from .profiles import resolve_profile


def _rail(part):
    rows = np.asarray(part["rail"], float)
    if (rows.ndim != 2 or rows.shape[1] != 6 or not 2 <= len(rows) <= 128
            or not np.isfinite(rows).all() or np.any(rows[:, 3:5] <= 0)):
        raise ValueError("rail needs 2..128 rows [x,depth,height,widthRadius,depthRadius,twistDegrees]")
    profile = part.get("profile", 6)
    if type(profile) is int:
        if not 3 <= profile <= 32:
            raise ValueError("Use 3..32 section points")
        theta = np.arange(profile)*2*np.pi/profile
        profile = np.column_stack((np.cos(theta), np.sin(theta), np.zeros(len(theta))))
    section = np.asarray(profile, float)
    if (section.ndim != 2 or section.shape[1] != 3 or not 3 <= len(section) <= 32
            or not np.isfinite(section).all()):
        raise ValueError("Use a perimeter of [u,v,along] triples")
    centers = rows[:, :3]
    steps = [_unit(v) for v in np.diff(centers, axis=0)]
    directions = [steps[0], *[_unit(a+b) for a,b in zip(steps, steps[1:])], steps[-1]]
    u = np.asarray(part.get("axis", [1,0,0]), float)
    if u.shape != (3,):
        raise ValueError("Use a three-vector for axis")
    u = _unit(u - (u @ steps[0])*steps[0])
    rings = []
    prev = steps[0]
    for i, (row, d) in enumerate(zip(rows, directions)):
        # Minimal rotation between consecutive tangents. Twist is absolute, never accumulated.
        h = _unit(prev + d)
        u = _unit(u - 2*(u @ h)*h)
        v = np.cross(d, u)
        prev = d
        a = np.radians(row[5])
        c, s = np.cos(a), np.sin(a)
        basis = np.array([(c*u+s*v)*row[3], (c*v-s*u)*row[4], d])
        rings.append((centers[i] + section @ basis).tolist())
    tips = part.get("tips", [centers[0].tolist(), centers[-1].tolist()])
    return dict(name=part["name"], loft=rings, tips=tips, paint=part["paint"],
                mirror=part.get("mirror", False))


def guide_knots(pairs):
    """Paired contour midpoints in the same author frame. Protect with zero anchors."""
    a = np.asarray(pairs, float)
    if (a.ndim != 2 or a.shape[1] != 5 or not 2 <= len(a) <= 128
            or not np.isfinite(a).all() or not (np.diff(a[:,0]) > 0).all()):
        raise ValueError("Supply 2..128 increasing [z, x, y, desired_x, desired_y] stations")
    return np.column_stack((a[:,0], a[:,3:5]-a[:,1:3], np.zeros(len(a)))).tolist()


def displace(points, axis, knots):
    v = np.asarray(points, float)
    k = np.asarray(knots, float)
    return v + np.stack([np.interp(v@axis, k[:,0], col) for col in k.T[1:]], axis=-1)


def _reshape(parts, operations):
    """Deform named sections, then connect paths to literal or fractional anchors."""
    import copy
    if not isinstance(operations, list) or not 1 <= len(operations) <= 100:
        raise ValueError("Use 1..100 shape operations")
    parts = copy.deepcopy(parts)
    lookup = {p["name"]: p for p in parts}
    if len(lookup) != len(parts):
        raise ValueError("Duplicate part")
    def vector(v):
        a = np.asarray(v, float)
        if a.shape != (3,) or not np.isfinite(a).all():
            raise ValueError("Expected finite xyz")
        return a
    def path(name):
        p = lookup.get(name, {})
        for key in ("rail", "sweep", "rim"):
            if key in p:
                return p[key]
        raise ValueError("Use named rail, sweep or rim")
    def anchor(ref):
        name, index = ref
        rows = path(name)
        if not 0 <= index <= len(rows)-1:
            raise ValueError("Anchor outside path")
        j = int(index)
        return (1-index+j)*vector(rows[j][:3]) + (index-j)*vector(rows[min(j+1,len(rows)-1)][:3])
    for op in operations:
        if not isinstance(op, dict):
            raise ValueError("Each shape operation must be an object")
        if "names" in op and (not isinstance(op["names"], list) or
                not all(isinstance(n, str) and n in lookup for n in op["names"])):
            raise ValueError("Supply a list of known region names")
        if "replace" in op:
            from .held_splice import splice
            if not isinstance(op.get("name"), str) or op["name"] not in lookup:
                raise ValueError("Choose a named path to splice")
            splice(lookup, op)
            continue
        if set(op) == {"names", "guides"}:
            op = dict(names=op["names"], axis=[0,0,1], knots=guide_knots(op["guides"]))
        if set(op) == {"names", "axis", "knots"}:
            axis = _unit(vector(op["axis"]))
            knots = np.asarray(op["knots"], float)
            if (knots.ndim != 2 or knots.shape[1] != 4 or len(knots)<2
                    or not np.isfinite(knots).all() or not (np.diff(knots[:,0])>0).all()):
                raise ValueError("Increasing [station,dx,dy,dz] knots required")
            if not op["names"] or len(set(op["names"])) != len(op["names"]):
                raise ValueError("Select unique regions")
            for name in op["names"]:
                p = lookup.get(name, {})
                for row in path(name) + p.get("peaks", []) + p.get("tips", []):
                    v = vector(row[:3])
                    row[:3] = displace(v, axis, knots).tolist()
        elif set(op) == {"name","links"}:
            rows = path(op["name"])
            if not isinstance(op["links"],list) or len(rows) != len(op["links"]):
                raise ValueError("One anchor or null per station")
            for row, ref in zip(rows, op["links"]):
                if ref is not None:
                    if (not isinstance(ref, list) or len(ref) != 2 or not isinstance(ref[0], str)
                            or type(ref[1]) not in (int, float) or not np.isfinite(ref[1])):
                        raise ValueError("An anchor needs a name and finite station index")
                    if ref[0] == op["name"]:
                        raise ValueError("Cannot link to self")
                    row[:3] = anchor(ref).tolist()
        else:
            raise ValueError("Use names/axis/knots or name/links")
    return parts


def resolve(spec, edit=None):
    if not 1 <= len(spec["parts"]) <= 500:
        raise ValueError("Use 1..500 named parts")
    if edit is not None and set(edit) == {"shape"}:
        spec = dict(spec, parts=_reshape(spec["parts"], edit["shape"]))
        edit = None
    resolved = []
    for p in spec["parts"]:
        if "rail" in p:
            if set(p)-{"rail","profile","axis","name","paint","mirror","tips"}:
                raise ValueError("Unknown rail field")
            p = _rail(p)
        resolved.append(p)
    if edit is not None:
        if set(edit) != {"names","pivot","axis","degrees"} or not edit["names"]:
            raise ValueError("Supply names, pivot, axis and degrees")
        pivot, axis = (np.asarray(edit[k],float) for k in ("pivot","axis"))
        if pivot.shape != (3,) or axis.shape != (3,) or not -360 <= edit["degrees"] <= 360:
            raise ValueError("Use xyz pivot and axis and a signed angle within 360 degrees")
        axis = _unit(axis)
        angle = np.radians(edit["degrees"])
        def turn(points):
            v = np.asarray(points, float)-pivot
            return (pivot+v*np.cos(angle)+np.cross(axis,v)*np.sin(angle)
                    +np.outer(v@axis,axis)*(1-np.cos(angle))).tolist()
        targets = set(edit["names"])
        for index, p in enumerate(resolved):
            if p["name"] in targets:
                if "loft" in p and not p.get("sockets"):
                    p = dict(p, loft=[turn(r) for r in p["loft"]], tips=turn(p["tips"]))
                elif "window" in p:
                    p = dict(p,window=[turn(r) for r in p["window"]])
                elif "rim" in p:
                    p = dict(p, rim=turn(p["rim"]), peaks=turn(p["peaks"]))
                else:
                    raise ValueError("Pivot rails, simple lofts, windows or folded rims only")
                targets.remove(p["name"])
                resolved[index] = p
        if targets:
            raise ValueError("Missing named region")
    return dict(spec, parts=resolved)



def losses(mesh, parts, frames, scale, roll):
    from .fable_craft.weapon_kit import to_worn, to_ground
    vertices = np.asarray(mesh["vertices"])[:, [0,2,1]] * [1,1,-1]
    forms = {"ground": to_ground(vertices, scale=scale)}
    for key, frame in frames.items():
        forms[key] = to_worn(vertices, frame, female=key=="female", roll_deg=roll)
    names = [name for name, part in parts.items() for _ in range(part["face_count"])]
    lost = {}
    for key, v in forms.items():
        a,b,c = np.rint(v)[np.asarray(mesh["faces"])].transpose(1,0,2)
        for index in np.flatnonzero(~np.any(np.cross(b-a,c-a), axis=1)):
            lost.setdefault(names[index], {}).setdefault(key, []).append(int(index))
    return lost


def preserve_sections(source, frames, tier, budget, edit=None):
    """Test bounded local changes. Never exchange a lost face for a different one."""
    import copy
    def check(doc):
        spec = resolve(doc, edit)
        mesh, parts = _compile(spec, tier, budget)
        bad = losses(mesh, parts, frames, spec.get("ground_scale", .62), spec.get("roll_deg", 0))
        return spec, mesh, parts, bad
    def keys(bad):
        return {(n, k, f) for n, group in bad.items() for k, faces in group.items() for f in faces}
    current = copy.deepcopy(source)
    state = check(current)
    log = dict(initial=state[-1], changes=[])
    for i, part in enumerate(current["parts"]):
        if not state[-1] or len(log["changes"]) >= 12:
            break
        if part["name"] not in state[-1] or "rail" not in part:
            continue
        for field, delta in [(4,.5),(4,1),(4,1.5),(4,2),(5,-10),(5,10),(5,20),(5,30),(5,-25),(5,45)]:
            candidate = copy.deepcopy(current)
            for row in candidate["parts"][i]["rail"]:
                row[field] += delta
            try:
                trial = check(candidate)
            except ValueError:
                continue
            if keys(trial[-1]) < keys(state[-1]):
                current, state = candidate, trial
                log["changes"].append(dict(part=part["name"],column=field,add=delta))
                break
    log["remaining"] = state[-1]
    return (*state[:3], log)


def separation(mesh, parts):
    """Conservative lower bound. A positive gap is certain, zero cannot establish contact."""
    v = np.asarray(mesh["vertices"])[:,[0,2,1]]*[1,1,-1]
    faces = np.asarray(mesh["faces"])
    boxes = []
    for name,part in parts.items():
        start = part["first_face"]
        vertices = v[faces[start:start+part["face_count"]].ravel()]
        boxes.append((name,vertices.min(0),vertices.max(0)))
    result = []
    for name,lo,hi in boxes:
        gaps = [(float(np.linalg.norm(np.maximum(0,np.maximum(lo-b,a-hi)))),other)
                for other,a,b in boxes if name!=other]
        if gaps and min(gaps)[0]>0:
            distance,neighbor=min(gaps)
            result.append(dict(name=name,nearest_box=neighbor,gap_at_least=round(distance,3),
                               lower_xyz=lo.tolist(),upper_xyz=hi.tolist()))
    return result


def sculpt(source, destination, edit=None, polygon_tier="balanced", creativity=8, preserve=False):
    src, dst = Path(source).resolve(), Path(destination).resolve()
    if dst.suffix.lower() != ".json" or src.parent != dst.parent:
        raise ValueError("Write a fresh sibling JSON to preserve relative references")
    raw = src.read_bytes()
    doc = json.loads(raw.decode("utf-8-sig"))
    profile = resolve_profile("weapon_hd", polygon_tier=polygon_tier, creativity=creativity,
                              scale_tiles="1x1", rev_era="rev239_osrs")
    budget = profile["computed_budgets"]["target_tris_per_part"]
    tier = ("classic_low","balanced","flagship_max").index(polygon_tier)
    if type(preserve) is not bool:
        raise ValueError("preserve must be boolean")
    log = None
    if preserve:
        from .fable_craft.weapon_kit import placement_from_bin
        frames = placement_from_bin(src.parent/doc["male_fit"], src.parent/doc["female_fit"])
        spec, mesh, parts, log = preserve_sections(doc, frames, tier, budget, edit)
    else:
        spec = resolve(doc, edit)
        mesh, parts = _compile(spec, tier, budget)
    spec["sculpt_origin"] = dict(source=src.name, sha256=hashlib.sha256(raw).hexdigest(),
                                 edit=edit, preservation=log, version=1)
    text = json.dumps(spec,indent=1,allow_nan=False)
    with dst.open("x",encoding="utf8") as f:
        f.write(text)
    return dict(held_spec=str(dst), faces=len(mesh["faces"]), budget=budget, parts=list(parts),
                isolated_boxes=separation(mesh,parts), preservation=log, next="Redraw remaining losses, then build_cad_asset at matching tier and creativity with fresh -master.bin")
