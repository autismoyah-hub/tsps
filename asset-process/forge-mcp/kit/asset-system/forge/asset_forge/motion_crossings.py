"""Strict transverse surface crossings. An advisory witness, not a solid classifier."""
from pathlib import Path
import json
import numpy as np
from .native_motion import _digest
from .osrs_codec import decode_model


def _pierces(p, q):
    # Proper crossing of one triangle edge through another triangle interior.
    # Signed scalar triples avoid dividing by near-zero intersection angles.
    def dot(a, b):
        return np.einsum("...i,...i->...",a,b)
    a,b,c = q.transpose(1,0,2)
    e,f = b-a,c-a
    s = p-a[:,None]
    d = np.roll(p,-1,axis=1)-p
    h = np.cross(d,f[:,None])
    g = np.cross(s,e[:,None])
    det = dot(e[:,None],h)
    sign = np.sign(det)
    u,v,t = sign*dot(s,h),sign*dot(d,g),sign*dot(f[:,None],g)
    mag = np.abs(det)
    eps = 1e-7*mag
    return ((mag>1e-8)&(u>eps)&(v>eps)&(u+v<mag-eps)&(t>eps)&(t<mag-eps)).any(axis=1)


def _hits(pos, left, right):
    x,y = pos[:,left],pos[:,right]
    low, high = x.min(2), x.max(2)
    lo, hi = y.min(2), y.max(2)
    candidates = ((low[:,:,None]<=hi[:,None]) & (lo[:,None]<=high[:,:,None])).all(-1)
    t,i,j = np.nonzero(candidates)
    out = np.zeros(len(pos),dtype=int)
    first = [None]*len(pos)
    for start in range(0,len(t),4096):
        r = slice(start,start+4096)
        a,b = x[t[r],i[r]],y[t[r],j[r]]
        cross = _pierces(a,b)|_pierces(b,a)
        ticks = t[r][cross]
        out += np.bincount(ticks,minlength=len(pos))
        for tick,k in zip(*np.unique(ticks,return_index=True)):
            if first[tick] is None:
                first[tick] = [int(i[r][cross][k]),int(j[r][cross][k])]
    return out.tolist(),first


def _closed(faces):
    """Two opposite uses of each edge are necessary for a winding witness."""
    edges=np.vstack((faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]))
    if len(np.unique(edges,axis=0))!=len(edges):
        return False
    flat=np.sort(edges,axis=1)
    return bool(np.all(flat[:,0]!=flat[:,1]) and np.all(np.unique(flat,axis=0,return_counts=True)[1]==2))


def _inside(pos, vertices, shell):
    """Return a strictly enclosed vertex, or None when inconclusive."""
    tri=pos[shell]
    v=pos[vertices]
    candidates=vertices[((v>tri.min((0,1)))&(v<tri.max((0,1)))).all(1)]
    if not len(candidates):
        return None
    normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    lengths=np.linalg.norm(normal,axis=1)
    if lengths.min()<1.e-9:
        return None
    def dot(a,b):
        return np.einsum("...k,...k->...",a,b)
    u,v,w=(tri[None]-pos[candidates,None,None]).transpose(2,0,1,3)
    # Exclude ambiguous points on a facet plane, even outside the facet.
    away=(np.abs(dot(u,normal))>lengths*1.e-8).all(1)
    a,b,c=[np.linalg.norm(x,axis=2) for x in (u,v,w)]
    num=dot(u,np.cross(v,w))
    den=a*b*c+dot(u,v)*c+dot(v,w)*a+dot(w,u)*b
    winding=np.abs(np.arctan2(num,den).sum(1)/(2*np.pi))
    found=candidates[away&(np.abs(winding-1)<1.e-7)]
    return int(found[0]) if len(found) else None


def prepare(config, meta, faces):
    if (not isinstance(config,dict) or set(config)-{"inside"}!={"model_bin","role","pairs"} or
            type(config.get("inside",False)) is not bool or
            config["role"] not in meta["clips"] or not isinstance(config["pairs"],list) or
            not 1<=len(config["pairs"])<=16):
        raise ValueError("Supply crossings with the original model_bin, one role and 1..16 surface pairs")
    path=Path(config["model_bin"])
    blob=path.read_bytes()
    raw=path.with_suffix(".surfaces.json").read_bytes()
    manifest=json.loads(raw)
    if (_digest(blob)!=meta["surface_sha256"] or manifest["model_sha256"]!=meta["surface_sha256"] or
            manifest["recipe"]!=meta["profile"] or not np.array_equal(decode_model(blob)["faces"],faces)):
        raise ValueError("Use the source surface model and manifest for this motion")
    index={}
    start=0
    for name,v in sorted(manifest["parts"].items(),key=lambda r:r[1]["first_face"]):
        length=v["face_count"]
        if v["first_face"]!=start or type(length) is not int or length<=0:
            raise ValueError("Surface face ranges must partition the mesh")
        index[name]=(start,faces[start:start+length])
        start+=length
    if start!=len(faces):
        raise ValueError("Incomplete surface ranges")
    jobs=[]
    seen=set()
    cost=0
    for pair in config["pairs"]:
        if (not isinstance(pair,list) or len(pair)!=2 or any(type(k) is not str or k not in index for k in pair)
                or pair[0]==pair[1] or frozenset(pair) in seen):
            raise ValueError("Use unique pairs of distinct surface names")
        seen.add(frozenset(pair))
        a,b=[index[k] for k in pair]
        cost+=len(a[1])*len(b[1])
        jobs.append((pair,a,b))
    if cost>65536:
        raise ValueError("Split the inspection into smaller surface sets")
    return jobs,_digest(raw)


def measure(report, jobs, times, pos, linear, inside=False):
    if not report:
        for pair,a,b in jobs:
            report.append(dict(pair=pair,first_faces=[a[0],b[0]],cycles=[],native=[],sampled=[]))
            if inside:
                report[-1].update(shell_closed=_closed(b[1]),native_inside=[],sampled_inside=[])
    for row,(_,a,b) in zip(report,jobs):
        row["cycles"].extend(times.tolist())
        for key,points in (("native",pos),("sampled",linear)):
            count,example = _hits(points,a[1],b[1])
            row[key].extend(count)
            if inside and row["shell_closed"]:
                vertices=np.unique(a[1])
                row[key+"_inside"].extend(
                    None if n else _inside(x,vertices,b[1]) for x,n in zip(points,count))
            for k,hits in enumerate(count):
                if hits>row.get(key+"_peak",{}).get("pairs",0):
                    row[key+"_peak"]=dict(cycle=float(times[k]),pairs=hits,
                        example_faces=[a[0]+example[k][0],b[0]+example[k][1]])


def _choose(initial, alternatives, inspect):
    if not isinstance(alternatives,list) or not 1<=len(alternatives)<=8:
        raise ValueError("Supply one to eight alternative gain triples, in preference order")
    attempts=[]
    for gain in [initial,*alternatives]:
        if (not isinstance(gain,list) or len(gain)!=3 or
                any(type(x) not in (int,float) or not abs(x)<=4 for x in gain)):
            raise ValueError("Each gain needs three finite values within +/-4")
    for gain in [initial,*alternatives]:
        failure=inspect(gain)
        attempts.append(dict(gain=gain,crossing=failure))
        if failure is None:
            return gain,attempts
    raise ValueError("Every proposed gain crosses a protected surface. Change the hinge or geometry. "
                     +json.dumps(attempts,allow_nan=False))


def resolve(config,rig,clips):
    """Pick the first author-approved gain with no protected transverse crossing."""
    import copy
    from .native_motion import CACHE, _rig
    from .motion_score import perform
    if not isinstance(config,dict) or set(config)!={"model_bin","role","pairs","joint","alternatives"}:
        raise ValueError("Clearance requires model_bin, role, pairs, joint and alternatives")
    role=config["role"]
    if role not in clips or rig.get("flex") or rig.get("motion_edit",{}).get(role) or (
            role=="attack" and "touch" in rig) or (role=="death" and ("roll" in rig or "landing" in rig)):
        raise ValueError("Use clearance only on a rigid clip without later pose edits")
    clip=copy.deepcopy(clips[role])
    rows=[r for r in clip.get("follow",[]) if r["joint"]==config["joint"]]
    if len(rows)!=1:
        raise ValueError("Select exactly one receiving follow joint")
    path=Path(config["model_bin"])
    blob=path.read_bytes()
    mesh=decode_model(blob)
    manifest=json.loads(path.with_suffix(".surfaces.json").read_bytes())
    meta=dict(clips=clips,surface_sha256=_digest(blob),profile=manifest["recipe"])
    jobs,digest=prepare({k:config[k] for k in ("model_bin","role","pairs")},meta,np.array(mesh["faces"]))
    _,rest,ids=_rig(mesh,manifest,rig)
    local=np.asarray(mesh["vertices"])@CACHE-rest[ids]
    def inspect(gain):
        rows[0]["gain"]=gain
        frames,_=perform(rig["joints"],role,clip)
        for i in range(0,len(frames),12):
            bones=frames[i:i+12,ids]
            pos=np.einsum("tvij,vj->tvi",bones[:,:,:,:3],local)+bones[:,:,:,3]
            for pair,a,b in jobs:
                count,_=_hits(pos,a[1],b[1])
                if any(count):
                    tick=next(k for k,x in enumerate(count) if x)
                    return dict(pair=pair,cycle=i+tick,pairs=count[tick])
        return None
    gain,attempts=_choose(rows[0]["gain"],config["alternatives"],inspect)
    clips[role]=clip
    return dict(role=role,joint=config["joint"],selected=gain,attempts=attempts,
                model_sha256=_digest(blob),manifest_sha256=digest,pairs=config["pairs"],
                scope="Rigid source whole keys only. Recheck the encoded halves and sampled path with audit_native_motion.")
