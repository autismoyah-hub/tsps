"""Compile joint-authored hard-shell animation into Archive 22 and sampled XYZ.

Input joints and rigid transforms are in builder coordinates (X right, Y back,
Z up). Each 3x4 transform is a world orientation followed by the posed joint
position, not a displacement. The rest orientation is identity. No scripts or
cache paths are read from an animation order.
"""
from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import zlib

import numpy as np

from .fable_craft.anim_kit import validate_skinned_extended_rig
from .object_study import _integer
from .osrs_codec import decode_model, encode_model


CLIPS = ("idle", "walk", "attack", "death")
LOOPS = ("idle", "walk")
MAYA = np.array([[1,0,0],[0,0,1],[0,-1,0]], float)
CACHE = np.array([[1,0,0],[0,0,-1],[0,1,0]], float)


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _rig(model, manifest, recipe):
    joints = recipe["joints"]
    if not isinstance(joints, dict) or not 1 <= len(joints) <= 48:
        raise ValueError("Supply 1..48 joints in parent-first order")
    index = {}
    parents, origins = [], []
    for name, item in joints.items():
        parent = item["parent"]
        if not name or (not index and parent is not None) or (index and parent not in index):
            raise ValueError("Use one root and declare parents before their children")
        parents.append(index.get(parent, -1))
        origins.append(item["origin"])
        index[name] = len(index)
    rest = np.asarray(origins, float)
    if rest.shape != (len(joints),3) or not np.isfinite(rest).all() or np.abs(rest).max() > 4095:
        raise ValueError("Invalid joint origins")
    parts = manifest["parts"]
    assignment = recipe["assignments"]
    if set(assignment) != set(parts) or any(j not in index for j in assignment.values()):
        raise ValueError("Bind every named surface to a declared joint")
    vertices, faces = np.asarray(model["vertices"]), np.asarray(model["faces"])
    ids = np.full(len(vertices), -1, dtype=int)
    expected = 0
    for key, part in sorted(parts.items(), key=lambda row:row[1]["first_face"]):
        count = _integer(part["face_count"], 1, len(faces)-expected)
        if part["first_face"] != expected:
            raise ValueError("Non-contiguous surface ranges")
        idx = np.unique(faces[expected:expected+count])
        owner = index[assignment[key]]
        if np.any((ids[idx] >= 0) & (ids[idx] != owner)):
            raise ValueError("Split the joint at a rigid seam or use a blended skin")
        ids[idx] = owner
        expected += count
    if expected != len(faces) or np.min(ids) < 0:
        raise ValueError("The rigid binding leaves unassigned geometry")
    model["bone_weights"] = [[(bone, 255)] for bone in ids.tolist()]
    return np.array(parents), rest, ids


def _blend_skin(model, manifest, rig, parents, rest, ids):
    """Paint a bounded transition to one child, restricted to named surfaces."""
    bands = rig.get("flex", {})
    if not isinstance(bands, dict) or set(bands)-set(manifest["parts"]):
        raise ValueError("flex must be keyed by surface name")
    if not bands:
        return None
    names = list(rig["joints"])
    vertices = np.asarray(model["vertices"]) @ CACHE
    faces = np.asarray(model["faces"])
    child = ids.copy()
    weight = np.zeros(len(ids), dtype=int)
    seen = np.zeros(len(ids), bool)
    for part, data in manifest["parts"].items():
        start = data["first_face"]
        at = np.unique(faces[start:start+data["face_count"]])
        if part not in bands:
            if np.any(weight[at]):
                raise ValueError("A welded edge cannot have two skin profiles")
            seen[at] = True
            continue
        band = bands[part]
        if (not isinstance(band,dict) or set(band)!={"child","axis","radius"}
                or band["child"] not in names):
            raise ValueError(f"{part} needs child, axis and radius")
        j = names.index(band["child"])
        axis = np.asarray(band["axis"],float)
        radius = band["radius"]
        if (not np.all(ids[at]==parents[j]) or axis.shape!=(3,) or
                not np.isfinite(axis).all() or not 1e-6 < np.linalg.norm(axis) < 1e6 or
                type(radius) not in (int,float) or not 0 < radius <= 4095):
            raise ValueError(f"{part} needs a direct child, nonzero axis and positive radius")
        u = .5 + (vertices[at]-rest[j]) @ (axis/np.linalg.norm(axis))/(2*radius)
        u = np.clip(u,0.,1.)
        w = np.rint(255*u*u*(3-2*u)).astype(int)
        if not np.any((w>0)&(w<255)):
            raise ValueError(f"{part} has no vertices in its bend. Add a ring or widen the radius")
        if np.any(seen[at] & ((weight[at]!=w) | ((w>0)&(child[at]!=j)))):
            raise ValueError("A welded edge cannot have two skin profiles")
        child[at], weight[at], seen[at] = j,w,True
    for v in np.flatnonzero(weight):
        amount = int(weight[v])
        model["bone_weights"][v] = ([(int(ids[v]),255-amount)] if amount<255 else []) + [(int(child[v]),amount)]
    return child,weight[None,:,None]/255.


def _touch_floor(world, model, manifest, rig, parents, ids, relative, flex, edits):
    """Pitch an unplanted branch about world X to seat one rigid action surface."""
    spec = rig["touch"]
    if not isinstance(spec,dict) or set(spec)!={"surface","hinge","window","degrees"}:
        raise ValueError("touch needs surface, hinge, window and degrees")
    names = list(rig["joints"])
    hinge = names.index(spec["hinge"])
    if not hinge or spec["surface"] not in manifest["parts"]:
        raise ValueError("Select a non-root hinge and named contact surface")
    branch = {hinge}
    for j,p in enumerate(parents):
        if p in branch:
            branch.add(j)
    if any(names.index(k) in branch for k in edits.get("attack",{}).get("plants",{})):
        raise ValueError("A planted leg cannot be part of the contact branch")
    part = manifest["parts"][spec["surface"]]
    first = part["first_face"]
    at = np.unique(model["faces"][first:first+part["face_count"]])
    joint = ids[at[0]]
    if (joint not in branch or np.any(ids[at]!=joint) or
            (flex is not None and np.any(flex[0][at]!=joint))):
        raise ValueError("Select a rigid surface below the hinge")
    start,hit,leave,end = spec["window"]
    if (any(type(t) is not int for t in spec["window"]) or
            not 0<=start<hit<=leave<end<len(world)):
        raise ValueError("Use an ordered [begin, contact, release, finish] window")
    limit = np.deg2rad(_integer(spec["degrees"],1,90))
    turns, gaps = [], []
    for t in range(start,end+1):
        frame = world[t]
        pivot = frame[hinge,:,3].copy()
        v = relative[at] @ frame[joint,:,:3].T + frame[joint,:,3]-pivot
        def floor(angle):
            return float((pivot[2]+np.sin(angle)*v[:,1]+np.cos(angle)*v[:,2]).min())
        gaps.append(floor(0.))
        if not hit<=t<=leave:
            continue
        lo, hi = -limit, limit
        if floor(lo)<0 or floor(hi)>0:
            raise ValueError(f"attack cycle {t} cannot touch within pitch range. Check reach and forward axis")
        for _ in range(36):
            mid = (lo+hi)/2
            if floor(mid)>0:
                lo = mid
            else:
                hi = mid
        turns.append(lo)
    for t in range(start,end+1):
        if t<hit:
            u,angle = (t-start)/(hit-start),turns[0]
        elif t>leave:
            u,angle = (end-t)/(end-leave),turns[-1]
        else:
            u,angle = 1.,turns[t-hit]
        a = angle*u*u*(3-2*u)
        c,s = np.cos(a),np.sin(a)
        rotation = np.array([[1.,0,0],[0,c,-s],[0,s,c]])
        pivot = world[t,hinge,:,3].copy()
        for j in branch:
            frame = world[t,j]
            frame[:,3] = pivot + rotation @ (frame[:,3]-pivot)
            frame[:,:3] = rotation @ frame[:,:3]
    return at,dict(surface=spec["surface"],window=spec["window"],
                   prior_min_gap=min(gaps),pitch_degrees=np.rad2deg(turns).tolist())


def _seat_fall(world, posed, rig, ids, edits):
    """Ease an airborne fall onto the lowest vertex, preserving relative poses."""
    options = rig["landing"]
    if not isinstance(options,dict) or set(options)!={"begin","contact","support"}:
        raise ValueError("landing requires begin, contact and support")
    start = _integer(options["begin"],0,len(world)-2)
    contact = _integer(options["contact"],start+1,len(world)-1)
    allowed = options["support"]
    names = list(rig["joints"])
    if not isinstance(allowed,list) or not allowed or any(j not in names for j in allowed):
        raise ValueError("Declare the joints which may bear the landing")
    if edits.get("death",{}).get("plants"):
        raise ValueError("Cannot seat a fall with ongoing planted constraints")
    lowest = posed[:,:,2].argmin(axis=1)
    floor = posed[np.arange(len(world)),lowest,2]
    for t in range(contact,len(world)):
        joint = names[ids[lowest[t]]]
        if joint not in allowed:
            raise ValueError(f"death cycle {t} would balance on {joint}. Fold it away or change support")
    u = np.clip((np.arange(len(world))-start)/(contact-start),0,1)
    correction = -floor*u*u*(3-2*u)
    world[:,:,2,3] += correction[:,None]
    posed[:,:,2] += correction[:,None]
    return dict(begin=start,contact=contact,final_shift=float(correction[-1]),
                bearings=[names[ids[i]] for i in lowest[contact:]])


def _base(parents, rest):
    offsets = rest @ MAYA.T
    offsets[1:] -= offsets[parents[1:]]
    raw = bytearray(struct.pack(">BHB", 0, len(rest), 1))
    for parent, shift in zip(parents, offsets):
        bind = np.eye(4)
        bind[:3, 3] = shift
        raw += struct.pack(">h19f", parent, *bind.T.ravel(), 0, 0, 0)
    return bytes(raw)


def _angles(rotation):
    # Native orientation is Ry @ Rx @ Rz. At a pole put the twist on Y.
    s = -rotation[..., 1, 2].clip(-1, 1)
    singular = np.abs(s) > 1-1e-12
    y = np.where(singular, np.arctan2(-rotation[...,2,0],rotation[...,0,0]),
                 np.arctan2(rotation[...,0,2],rotation[...,2,2]))
    z = np.where(singular, 0., np.arctan2(rotation[...,1,0],rotation[...,1,1]))
    angles = np.stack((np.arcsin(s), y, z), axis=-1)
    # The principal X angle folds back at a pole. Unwrapping each component
    # separately then gives two simultaneous half turns between adjacent keys.
    # Compare both equivalent Y-X-Z decompositions against the preceding key.
    for t in range(1, len(angles)):
        prev = angles[t-1]
        now = angles[t]
        twist = np.where(singular[t], prev[...,2], 0.)
        now[...,1] += np.sign(s[t]) * twist
        now[...,2] += twist
        other = now * [-1,1,1] + np.pi
        for candidate in (now,other):
            candidate += np.rint((prev-candidate)/(2*np.pi))*(2*np.pi)
        choose = np.sum((other-prev)**2, axis=-1) < np.sum((now-prev)**2, axis=-1)
        angles[t] = np.where(choose[...,None], other, now)
    return angles


def _animation(world, parents, base_id, group, role):
    count = len(world)
    loop = role in LOOPS
    rotation = MAYA @ world[..., :3] @ MAYA.T
    offset = world[..., 3] @ MAYA.T
    inverse = rotation[:,parents[1:]].swapaxes(-2,-1)
    offset[:,1:] = np.einsum("...ij,...j->...i", inverse, offset[:,1:]-offset[:,parents[1:]])
    rotation[:,1:] = inverse @ rotation[:,1:]
    tracks = np.concatenate((_angles(rotation), offset), axis=2)
    output = bytearray(struct.pack(">BHHHBH", 1, base_id, 0, count, 0, len(parents)*6))
    for i in range(len(parents)):
        for channel, values in enumerate(tracks[:, i].T, 1):
            if loop:
                end = values[0]
                if channel <= 3:
                    end += np.rint((values[-1]-end)/(2*np.pi))*2*np.pi
                values = np.append(values, end)
            # Signed smart targets 0..47 all fit in a single byte. The renderer
            # reads integer cycles. Keep adjacent keys for sub-frame evaluation.
            output += struct.pack(">BBBH4x", 1, i+64, channel, len(values))
            slope = np.gradient(values)
            if loop:
                slope[0] = slope[-1] = (slope[0] + slope[-1]) / 2
            for t, (value, tangent) in enumerate(zip(values, slope)):
                output += struct.pack(">h5f", t, value, 1., tangent, 1., tangent)
    seq = struct.pack(">BH", 2, count if loop else 1) if loop or role == "death" else b""
    return (bytes(output), seq + struct.pack(">BIBHHB", 13, group << 16, 15, 0, count, 0),
            tracks.astype(np.float32).astype(float))


def _local_rotations(tracks):
    rotations = np.broadcast_to(np.eye(3), (*tracks.shape[:2], 3, 3)).copy()
    for axis in (1, 0, 2):
        a, b = (axis+1)%3, (axis+2)%3
        angle = tracks[..., axis]
        cs, sn = np.cos(angle), np.sin(angle)
        step = np.broadcast_to(np.eye(3), rotations.shape).copy()
        step[..., a, a] = step[..., b, b] = cs
        step[..., a, b], step[..., b, a] = -sn, sn
        rotations = rotations @ step
    return rotations


def _skin_keys(tracks, parents, rest, ids, vertices):
    """Evaluate the serialized f32 keys at whole cycles, including bind rounding."""
    rotations = _local_rotations(tracks)
    bind = rest @ MAYA.T
    bind[1:] -= bind[parents[1:]]
    bind = bind.astype(np.float32).astype(float)
    centers = tracks[...,3:].copy()
    for joint, parent in enumerate(parents[1:], 1):
        bind[joint] += bind[parent]
        centers[:,joint] = centers[:,parent] + np.einsum(
            "tij,tj->ti", rotations[:,parent], centers[:,joint])
        rotations[:,joint] = rotations[:,parent] @ rotations[:,joint]
    flip = [1., -1., -1.]
    local = np.asarray(vertices)*flip - bind[ids]
    result = np.empty((len(tracks), len(ids), 3))
    for joint in np.unique(ids):
        at = ids == joint
        result[:,at] = local[at] @ rotations[:,joint].transpose(0,2,1) + centers[:,joint,None]
    return result * flip


def _check_snapping(posed, faces, keys, role):
    """Reject triangles which disappear or turn over on the integer wire."""
    a, b, c = np.asarray(faces).T
    def normals(v):
        return np.cross(v[:,b]-v[:,a], v[:,c]-v[:,a])
    for start in range(0, len(keys), 12):
        batch = keys[start:start+12]
        src = posed[batch]
        snap = normals(np.rint(src))
        bad = np.argwhere(np.sum(normals(src)*snap, axis=-1) <= 0)
        if len(bad):
            t, face = bad[0]
            raise ValueError(f"{role} cycle {batch[t]} face {face} collapses or flips on rounding")


def _fnv(raw):
    value = 2166136261
    for byte in raw:
        value = ((value ^ byte) * 16777619) & 0xffffffff
    return format(value, "x")


def _sample(posed, model_id, sequence_id, loop, preserve=()):
    count, vertices, _ = posed.shape
    if len(preserve) > 240:
        raise ValueError("More than 240 mandatory sampled keys. Reduce beat markers")
    for stride in range(1, count):
        keys = sorted(set(range(0, count, stride)).union(preserve))
        if not loop and keys[-1] != count-1:
            keys.append(count-1)
        if len(keys) > 240 or len(keys) < 2:
            continue
        raw = np.rint(posed[keys]).astype("<i2").tobytes()
        compressed = zlib.compress(raw, 9)
        payload = base64.b64encode(compressed).decode("ascii")
        chunks = [payload[j:j+32000] for j in range(0,len(payload),32000)]
        if len(chunks) > 48:
            continue
        lengths = np.diff(keys+[count]).tolist()
        header = dict(id=sequence_id, modelId=model_id, vertexCount=vertices,
                      frameLengths=lengths, loop=loop, total=len(chunks), hash=_fnv(compressed))
        rows = [dict(header, part=i, data=part) for i,part in enumerate(chunks)]
        decoded = np.frombuffer(zlib.decompress(compressed), dtype="<i2").reshape(len(keys),vertices,3)
        held = np.repeat(decoded, lengths, axis=0)
        return rows, dict(keys=keys, chunks=len(chunks), raw_sha256=_digest(raw),
                          hold_error_max=float(np.linalg.norm(held-posed, axis=2).max()))
    raise ValueError("No sampled representation fits the per-clip limit")

def compile_motion(model_bin, rig_file, poses_file, out_dir, *, base_id, first_group,
                   model_id, first_sequence):
    """Build a single weighted mesh and all four clips into a new directory."""
    _integer(base_id, 0, 65535)
    _integer(first_group, 0, 32764)
    _integer(model_id, 1000000, 0x7fffffff)
    _integer(first_sequence, 50000, 65531)
    path, dest = Path(model_bin), Path(out_dir)
    if dest.exists():
        raise FileExistsError("Use a new directory for each animation revision")
    raw = path.read_bytes()
    manifest = json.loads(path.with_suffix(".surfaces.json").read_bytes())
    if _digest(raw) != manifest["model_sha256"] or manifest["recipe"]["rev_era"] != "rev239_osrs":
        raise ValueError("Expected the unchanged native surface model")
    model = decode_model(raw)
    if len(model["vertices"]) > 24000 or model.get("bone_weights"):
        raise ValueError("Start with one unrigged model of at most 24000 vertices")
    rig_data = Path(rig_file).read_bytes()
    pose_data = Path(poses_file).read_bytes()
    rig = json.loads(rig_data)
    parents, rest, ids = _rig(model, manifest, rig)
    edits = rig.get("motion_edit", {})
    if not isinstance(edits, dict) or set(edits) - set(CLIPS):
        raise ValueError("motion_edit must map clip names to edits")
    flex = _blend_skin(model, manifest, rig, parents, rest, ids)
    mesh = encode_model(model)
    check = validate_skinned_extended_rig(decode_model(mesh))
    if not check["ok"] or mesh[-2:] != b"\xff\xfd":
        raise ValueError(f"Rig failed native skin checks: {check['checks']}")
    data = json.loads(pose_data)
    if set(data) != set(CLIPS):
        raise ValueError("Give idle, walk, attack and death transforms")
    report = dict(schema=1, base_id=base_id, model_id=model_id, profile=manifest["recipe"],
                  surface_sha256=_digest(raw), rig_sha256=_digest(rig_data), poses_sha256=_digest(pose_data),
                  bones=len(rest), rig=check, clips={}, acceptance_status="pending_owner_verdict")
    relative = np.asarray(model["vertices"]) @ CACHE - rest[ids]
    files = {"weighted.bin":mesh, "base.dat":_base(parents, rest)}
    all_rows = []
    for i, role in enumerate(CLIPS):
        world = np.asarray(data[role],float)
        if (world.ndim != 4 or world.shape[1:] != (len(rest),3,4) or not 2 <= len(world) <= 400
                or not np.isfinite(world).all() or np.max(np.abs(world[...,3])) > 16000):
            raise ValueError(f"Expected 2..400 frames of finite 3x4 joint matrices for {role}")
        rotation = world[..., :3]
        if (not np.allclose(rotation @ rotation.swapaxes(-1,-2), np.eye(3), atol=1e-6)
                or np.any(np.linalg.det(rotation) < 0)):
            raise ValueError("Only proper rigid rotations are allowed")
        preserve = set()
        if role in edits:
            from .motion_edit import edit_clip, inspect_edit
            original = world
            world, edit = edit_clip(role, original, list(rig["joints"]), parents, rest, ids,
                                    relative, edits[role], role in LOOPS)
            if flex is not None:
                for foot in edit["contacts"]:
                    if np.any((flex[0]==list(rig["joints"]).index(foot)) & (flex[0]!=ids)):
                        raise ValueError("Leave contact feet rigid and separate from flexible bands")
            preserve.update(row[1] for row in edit["beats"])
            for _, start, end in edit["contacts"].values():
                preserve.update((start, end % len(world)))
            rotation = world[..., :3]
            if np.max(np.abs(world[..., 3])) > 16000:
                raise ValueError(f"{role} edited joint exceeds position limits")
        touch = None
        if role == "attack" and "touch" in rig:
            target, touch = _touch_floor(world, model, manifest, rig, parents, ids, relative, flex, edits)
            begin, hit, leave, end = touch["window"]
            preserve.update(range(hit,leave+1))
        posed = np.empty((len(world),len(ids),3))
        for bone in np.unique(ids):
            at = ids == bone
            posed[:,at] = relative[at] @ rotation[:,bone].transpose(0,2,1) + world[:,bone,None,:,3]
        if flex is not None:
            child, blend = flex
            for bone in np.unique(child):
                at = (child==bone) & (child!=ids)
                if not at.any():
                    continue
                local = relative[at]+rest[ids[at]]-rest[bone]
                other = local @ rotation[:,bone].transpose(0,2,1)+world[:,bone,None,:,3]
                posed[:,at] += blend[:,at]*(other-posed[:,at])
        landing = None
        roll = None
        if role == "death" and "roll" in rig:
            if "landing" in rig or edits.get("death",{}).get("plants"):
                raise ValueError("A grounded roll releases the feet. Remove landing or death plant edits")
            from .motion_roll import roll_fall
            roll = roll_fall(world,posed,rig["roll"],ids,list(rig["joints"]))
            preserve.update(int(t) for t,_ in rig["roll"]["keys"])
        if role == "death" and "landing" in rig:
            landing = _seat_fall(world, posed, rig, ids, edits)
        posed = posed @ CACHE.T
        if np.max(np.abs(posed)) > 32767:
            raise ValueError("Vertex exceeds sampled i16 range")
        if np.max(posed[...,1]) > .49999:
            t, vertex = np.unravel_index(posed[...,1].argmax(), posed.shape[:2])
            joint = list(rig["joints"])[ids[vertex]]
            raise ValueError(f"{role} penetrates the floor by {posed[t,vertex,1]:.2f} units "
                             f"at cycle {t}, joint {joint}, vertex {vertex}")
        group, seq = first_group+i, first_sequence+i
        files[role+".dat"], files[role+".seq"], keys = _animation(world, parents, base_id, group, role)
        decoded = _skin_keys(keys, parents, rest, ids, model["vertices"])
        if flex is not None:
            other = _skin_keys(keys, parents, rest, child, model["vertices"])
            decoded += blend*(other-decoded)
        error = float(np.max(np.abs(decoded-posed)))
        if error > .02 or np.rint(decoded[...,1]).max() > 0 or np.abs(decoded).max() > 32767:
            raise ValueError(f"{role} drifted outside the native pose or floor limits")
        guard = None
        supports = None
        if "seat_feet" in rig and rig.get("guard_floor") is not True:
            raise ValueError("seat_feet requires guard_floor")
        if rig.get("guard_floor") is True:
            from .motion_curves import guard_floor
            def skin(tracks):
                v = _skin_keys(tracks, parents, rest, ids, model["vertices"])
                if flex is not None:
                    other = _skin_keys(tracks, parents, rest, flex[0], model["vertices"])
                    v += flex[1]*(other-v)
                return v
            if role=="walk" and "seat_feet" in rig:
                from .motion_curves import seat_tangents
                feet=rig["seat_feet"]
                if (not isinstance(feet,list) or not feet or len(feet)>12 or
                        any(j not in rig["joints"] for j in feet) or len(set(feet))!=len(feet)):
                    raise ValueError("Name 1..12 distinct grounded terminal joints")
                index={name:list(rig["joints"]).index(name) for name in feet}
                if flex is not None and any(np.any((flex[0]==i)&(ids!=i)) for i in index.values()):
                    raise ValueError("Ground-contact joints must stay rigid")
                files[role+".dat"],supports=seat_tangents(
                    files[role+".dat"],parents,world,decoded,ids,index,skin,_local_rotations)
            files[role+".dat"], guard = guard_floor(
                files[role+".dat"], parents, len(world), role in LOOPS, skin)
        rows, stats = _sample(decoded, model_id, seq, role in LOOPS, preserve)
        _check_snapping(decoded, model["faces"], stats["keys"], role)
        stats.update(max_key_error=error, face_samples=len(model["faces"])*len(stats["keys"]))
        all_rows.extend(rows)
        report["clips"][role] = dict(cycles=len(world), group=group, sequence=seq,
            max_floor_gap=float((-posed[...,1].max(axis=1)).max()),
            peak_vertex_step=float(np.linalg.norm(np.diff(posed, axis=0), axis=2).max()),
            loop=role in LOOPS, sampled=stats)
        if guard is not None:
            report["clips"][role]["floor_guard"] = guard
        if supports is not None:
            report["clips"][role]["seat_feet"] = supports
        if touch is not None:
            touch["floor_gap"] = (-decoded[hit:leave+1][:,target,1].max(axis=1)).tolist()
            report["clips"][role]["touch"] = touch
        if landing is not None:
            report["clips"][role]["landing"] = landing
        if roll is not None:
            report["clips"][role]["roll"] = roll
        if role in edits:
            report["clips"][role]["edit"] = inspect_edit(
                original, relative, decoded, ids, stats["keys"], edit, role in LOOPS)
    files["sampled.json"] = json.dumps(all_rows, separators=(",",":")).encode()
    report["payload_bytes"] = len(files["sampled.json"]) + check["packet_bytes"]
    if report["payload_bytes"] >= 4*1024*1024:
        raise ValueError("Animated payload exceeds the local login budget")
    report["files"] = {key:_digest(v) for key,v in files.items()}
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        folder = Path(tmp)/"motion"
        folder.mkdir()
        for name, blob in files.items():
            (folder/name).write_bytes(blob)
        (folder/"motion.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        folder.rename(dest)
    return dict(ok=True, directory=str(dest), **report)
