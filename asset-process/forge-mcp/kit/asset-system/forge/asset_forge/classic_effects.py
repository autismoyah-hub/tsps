"""Labelled, moving classic graphics for the native renderer and TSPS asset store."""
import base64
import hashlib
import json
from pathlib import Path
import re
from struct import pack
import tempfile
import zlib

import numpy as np
from PIL import Image

from .native_motion import _digest
from .object_study import _integer
from .osrs_codec import decode_model, encode_model, _write_ssmart
from .profiles import resolve_profile


ROLES = ("charge", "travel", "warning", "impact", "residue")
# Channels are native absolute values, in transform order.
CHANNELS = ((3, 0, 3, 128), (2, 3, 6, 0), (1, 6, 9, 0), (5, 9, 10, 0))


def _vector(value, count, low, high):
    if not isinstance(value, list) or len(value) != count:
        raise ValueError(f"Expected {count} integer components")
    return tuple(_integer(v, low, high) for v in value)


def _frame(base, slots, i):
    flags = bytearray()
    values = bytearray()
    for kind, label, column in slots:
        bits = 0
        for axis, value in enumerate(column[i]):
            default = 128 if kind == 3 else 0
            # An explicit origin must reset the previous piece's pivot.
            if value != default or (kind == 0 and axis == 0):
                bits |= 1 << axis
                _write_ssmart(values, value)
        flags.append(bits)
    return pack(">HB", base, len(slots)) + flags + values


def _compile_layer(label, piece, n, model, slots):
    v = [_vector(p, 3, -4095, 4095) for p in piece["vertices"]]
    if not 4 <= len(v) <= 12000 or not 4 <= len(piece["faces"]) <= 12000:
        raise ValueError("Expected a closed piece")
    start = len(model["vertices"])
    edges, tri = [], []
    for face in piece["faces"]:
        if len(face) != 6:
            raise ValueError("Each face is [a,b,c,packed_hsl,alpha,flat]")
        a, b, c = _vector(face[:3], 3, 0, len(v)-1)
        tri.append((a,b,c))
        edges.extend(((a,b),(b,c),(c,a)))
        model["faces"].append((start+a,start+b,start+c))
        model["face_skins"].append(label)
        model["colors"].append(_integer(face[3],0,65535))
        model["alphas"].append(_integer(face[4],0,253))
        model["render_types"].append(_integer(face[5],0,1))
    if (len(set(edges)) != len(edges) or set(edges) != {(b,a) for a,b in edges}
            or len({a for a,b in edges}) != len(v)):
        raise ValueError("Unclosed, duplicated or unreferenced geometry in "+piece["name"])
    a,b,c = np.asarray(v, dtype=np.int64)[tri].transpose(1,0,2)
    if (np.cross(b-a,c-a) == 0).all(axis=1).any():
        raise ValueError("Zero-area rest triangle in "+piece["name"])
    model["vertices"].extend(v)
    model["vertex_skins"].extend([label]*len(v))
    pose = piece["keys"]
    if len(pose) != n:
        raise ValueError("Each piece needs one absolute key per frame")
    keys = [_vector(k,10,-8192,8192) for k in pose]
    if any(min(k[:3]) < 1 or max(k[:3]) > 1024 or not -32 <= k[-1] <= 32 for k in keys):
        raise ValueError("Scale outside 1..1024 or alpha delta outside -32..32")
    pivot = _vector(piece.get("pivot",[0,0,0]),3,-4095,4095)
    local = []
    for kind, first, end, default in CHANNELS:
        column = [k[first:end] for k in keys]
        if any(any(v != default for v in xyz) for xyz in column):
            local.append((kind,label,column))
    if any(k in (2,3) for k,_,_ in local):
        slots.append((0,None,[pivot]*n))
    slots.extend(local)


def _stage(spec, role, base, group):
    durations = [_integer(v,1,400) for v in spec["lengths"]]
    n = len(durations)
    layers = spec["pieces"]
    if not 2 <= n <= 240 or sum(durations)>400 or not 1 <= len(layers) <= 128:
        raise ValueError("Expected 2..240 frames within 400 cycles and 1..128 pieces")
    names = [p["name"] for p in layers]
    if any(not isinstance(s,str) or not s for s in names) or len(names) != len(set(names)):
        raise ValueError("Use distinct nonempty piece names within each stage")
    model = {key:[] for key in ("vertices","faces","vertex_skins","face_skins",
                                 "colors","alphas","render_types")}
    slots = []
    for label, piece in enumerate(layers,1):
        _compile_layer(label,piece,n,model,slots)
        if len(model["vertices"])>14000 or len(model["faces"])>16000:
            raise ValueError("Graphic model exceeds geometry limits")
    if not 1 <= len(slots) <= 255:
        raise ValueError("A classic frame map needs 1..255 transform slots")
    blob = encode_model(model)
    check = decode_model(blob)
    if any(model[k] != check[k] for k in model):
        raise ValueError("Effect geometry or labels failed round trip")
    fmap = (bytes([len(slots)]) + bytes(t[0] for t in slots) +
            bytes(int(t[1] is not None) for t in slots) +
            bytes(t[1] for t in slots if t[1] is not None))
    frames = [_frame(base, slots, i) for i in range(n)]
    if len(set(frames)) < 2:
        raise ValueError("No animation changes in "+role)
    seq = pack(">BH",1,n) + pack(f">{3*n}H", *durations,*range(1,n+1), *([group]*n))
    if role == "travel":
        seq += pack(">BH",2,n)
    sx,sy = _vector(spec["scale"],2,1,1024)
    ambient = _integer(spec["ambient"],0,255)
    contrast = _integer(spec["contrast"],0,255)
    return blob, fmap, frames, seq+b"\0", dict(cycles=sum(durations), frames=n,
        pieces=names, slots=len(slots), vertices=len(model["vertices"]), faces=len(model["faces"]),
        alpha_channels=sum(k==5 for k,_,_ in slots), scale=[sx,sy], ambient=ambient, contrast=contrast)


def _asset(kind, idx, name, files, **links):
    size = sum(map(len,files.values()))
    if kind == "model":
        raw = files[""]
        row = dict(id=idx,data=base64.b64encode(raw).decode("ascii"))
        data = dict(gamemodeId="server",datasets=[dict(key="customModels",rows=[row])])
        if 8+len(zlib.compress(json.dumps(data,separators=(",",":")).encode()))>60000:
            raise ValueError("Model packet exceeds local maximum")
        token = _digest(raw)[:32]
        path = "model/"+token+".dat"
        payload = {path:raw}
    else:
        if size > 1024*1024:
            raise ValueError("Animation or graphic exceeds the asset store limit")
        h = hashlib.sha256()
        for key, raw in sorted(files.items()):
            h.update(f"{key}\0{len(raw)}\0".encode())
            h.update(raw)
        token = h.hexdigest()[:32]
        path = f"{kind}/{token}"
        payload = {path+"/"+k:v for k,v in files.items()}
    entry = dict(kind=kind,id=idx,name=name,file=path,hash=token,size=size,**links)
    return entry, payload


def compile_effects(spec_file, out_dir):
    """Write a five-stage classic effect and matching asset fragment, without executing author code."""
    src = Path(spec_file)
    out = Path(out_dir)
    if out.exists():
        raise FileExistsError("Use a new destination for every revision")
    source = src.read_bytes()
    spec = json.loads(source)
    prefix = spec["name"]
    if not re.fullmatch("[a-z][a-z0-9_]{0,49}",prefix) or set(spec["stages"]) != set(ROLES):
        raise ValueError("Expected a lower_case name and all five effect stages")
    ref = src.parent/spec["reference_png"]
    with Image.open(ref) as im:
        if im.format != "PNG":
            raise ValueError("Supply a PNG reference")
        im.verify()
    model_id = _integer(spec["model_id"],1000000,0x7fffffff-4)
    seq_id = _integer(spec["sequence_id"],50000,65530)
    spot_id = _integer(spec["graphic_id"],50000,65530)
    map_id = _integer(spec["map_id"],30000,65531)
    profile = resolve_profile("vfx_spotanim", creativity=_integer(spec["creativity"],1,10),
                              polygon_tier=spec["polygon_tier"], scale_tiles=spec["scale_tiles"])
    assets, files, stages = [], {}, {}
    for j,role in enumerate(ROLES):
        mid, sid, gid, bid = model_id+j,seq_id+j,spot_id+j,map_id+j
        group = 30000+j
        name = prefix+"_"+role
        mesh,base,frames,seq,stats = _stage(spec["stages"][role],role,bid,group)
        if stats["faces"] > profile["computed_budgets"]["hard_max_tris_per_part"]:
            raise ValueError("Graphic exceeds the native triangle budget for "+role)
        anim = {"seq.dat":seq,f"framemap-{bid}.dat":base}
        anim.update({f"frames/{group}-{i}.dat":v for i,v in enumerate(frames,1)})
        sx,sy = stats["scale"]
        light, contrast = stats["ambient"],stats["contrast"]
        graphic = pack(">BIBHBHBHBBBBB",3,mid,2,sid,4,sx,5,sy,7,light,8,contrast,0)
        for entry, blobs in (_asset("model",mid,name,{"":mesh}),
                             _asset("animation",sid,name,anim),
                             _asset("graphic",gid,name,{"spotanim.dat":graphic},model=mid,animation=sid)):
            assets.append(entry)
            files.update({"assets/"+k:v for k,v in blobs.items()})
        native = {"model.bin":mesh, "anim/seq.dat":seq, f"anim/base_{bid}.dat":base}
        native.update({f"anim/frame_{group}_{i}.dat":v for i,v in enumerate(frames,1)})
        native["effect.def"] = (f"name={name}\nmodel=model.bin\nanim=anim\nscale={sx},{sy}\n"
                                f"ambient={light}\ncontrast={contrast}\n").encode()
        files.update({f"native/{role}/{k}":v for k,v in native.items()})
        stages[role] = dict(stats,model=mid,animation=sid,graphic=gid,frame_map=bid)
    files["custom-definitions.fragment.json"] = json.dumps(dict(version=1,rows=[],assets=assets),indent=2).encode()
    report = dict(schema=1,name=prefix,stages=stages,profile=profile,source_sha256=_digest(source),
                  reference_sha256=_digest(ref.read_bytes()),files={k:_digest(v) for k,v in files.items()},
                  acceptance_status="pending_owner_verdict",live_verification="required")
    files["effects.json"] = json.dumps(report,indent=2).encode()
    files["SHA256SUMS.txt"] = "".join(f"{_digest(v)}  {k}\n" for k,v in sorted(files.items())).encode()
    out.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        root = Path(tmp)/"build"
        for key,raw in files.items():
            p = root/key
            p.parent.mkdir(exist_ok=True,parents=True)
            p.write_bytes(raw)
        root.rename(out)
    return dict(ok=True,stages=stages,manifest=str(out/"effects.json"),acceptance_status="pending_owner_verdict")
