"""Audit compiled motion, including the clock between client cycles."""
import base64
import json
from pathlib import Path
import zlib

import numpy as np

from .motion_curves import between, channels
from .motion_cuts import cuts
from .motion_package import bind_motion
from .native_motion import CACHE, _base, _digest, _skin_keys
from .osrs_codec import decode_model


def _maximum(values, times):
    i,j = np.unravel_index(values.argmax(),values.shape)
    return dict(value=float(values[i,j]),cycle=float(times[i]),index=int(j))


def _strongest(record,name,value):
    if name not in record or record[name]["value"] < value["value"]:
        record[name] = value


def _skin(model, parents, rest):
    vertices = np.array(model["vertices"])
    w = model["bone_weights"]
    if any(len(row) not in (1,2) or any(j>=len(parents) for j,_ in row) for row in w):
        raise ValueError("Expected a rigid or two-weight Forge rig")
    primary = np.array([row[0][0] for row in w])
    secondary = np.array([row[-1][0] for row in w])
    mix = np.array([row[-1][1] if len(row)==2 else 0 for row in w])[None,:,None]/255.
    def skin(track):
        pos = _skin_keys(track,parents,rest,primary,vertices)
        if mix.any():
            pos += mix*(_skin_keys(track,parents,rest,secondary,vertices)-pos)
        return pos
    return skin, np.where(mix.ravel()>.5,secondary,primary)


def audit_motion(motion, rig_file, out_file, probes=None, crossings=None):
    path = Path(motion)
    folder = path.parent
    meta = json.loads(path.read_bytes())
    rig_raw = Path(rig_file).read_bytes()
    if _digest(rig_raw)!=meta["rig_sha256"]:
        raise ValueError("Rig changed since compilation")
    profile = meta["profile"]
    model_file = folder/"weighted.bin"
    bind_motion([model_file],dict(motion=str(path),npc_id=50000),meta["model_id"],
                [profile["size_tiles"]]*2,profile["creativity"],profile["palette_guard"])
    joints = json.loads(rig_raw)["joints"]
    names = list(joints)
    parents = np.array([-1 if v["parent"] is None else names.index(v["parent"]) for v in joints.values()])
    rest = np.array([v["origin"] for v in joints.values()],float)
    if (_base(parents,rest)!=(folder/"base.dat").read_bytes() or parents[0]!=-1 or
            any(not 0<=parents[i]<i for i in range(1,len(parents)))):
        raise ValueError("Rig does not reconstruct the encoded skeleton")
    model = decode_model(model_file.read_bytes())
    if probes is None:
        probes = {}
    if (not isinstance(probes,dict) or len(probes)>128 or
            any(not name or type(i) is not int or not 0<=i<len(model["vertices"]) for name,i in probes.items())):
        raise ValueError("Use up to 128 labels mapped to existing vertex indices")
    skin, owner = _skin(model,parents,rest)
    v = np.array(model["vertices"])
    faces = np.array(model["faces"])
    if crossings is not None:
        from .motion_crossings import prepare, measure
        jobs,manifest_hash = prepare(crossings,meta,faces)
        witness = []
    edges = np.unique(np.sort(np.vstack([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]),axis=1),axis=0)
    a,b = edges.T
    length = np.linalg.norm(v[a]-v[b],axis=1)
    if np.any(length==0):
        raise ValueError("A rest edge is collapsed")
    rows = json.loads((folder/"sampled.json").read_bytes())
    clips, findings, streams = {}, [], {}
    for role,clip in meta["clips"].items():
        loop,n = clip["loop"],clip["cycles"]
        keys = channels((folder/(role+".dat")).read_bytes(),len(names),n,loop)
        stream = [x for x in rows if x["id"]==clip["sequence"]]
        raw = zlib.decompress(base64.b64decode("".join(x["data"] for x in stream)))
        sample = np.frombuffer(raw,dtype="<i2").reshape(-1,len(v),3)
        times = np.array(clip["sampled"]["keys"])
        durations = np.array(stream[0]["frameLengths"])
        streams[role] = (sample,durations)
        report = clips[role] = dict(cycles=n,keys=len(times),mismatch=0)
        if probes:
            report["probes"]={k:{name:[] for name in probes} for k in ("native","sampled")}
        # A pair of near-half-turns can cancel exactly at whole keys while
        # sending the surface through a wide arc between them.
        jumps = np.abs(np.diff(keys["value"][:,:,:3].astype(float),axis=0))
        suspect = np.argwhere((jumps>np.pi*.9).sum(axis=2)>=2)
        if len(suspect):
            t,joint = suspect[0]
            findings.append(dict(role=role,field="rotation_branch",
                location=dict(cycle=float(t)+.5,joint=names[joint]),
                advice="Check the intermediate turn. Recompile with continuous Euler branches or split an intentional half turn."))
        previous = None
        for i in range(0,len(keys),9):
            sub = keys[i:i+10]
            count = 2*(len(sub)-1)+int(i+10>len(keys))
            if not count:
                continue
            track = np.empty((count,len(names),6))
            track[::2] = sub["value"][:len(track[::2])]
            track[1::2] = between(sub,.5)
            t = i+np.arange(count)/2
            pos = skin(track)
            index = np.searchsorted(times,t,side="right")-1
            f = ((t-times[index])/durations[index])[:,None,None]
            nxt = (index+1)%len(times) if loop else np.minimum(index+1,len(times)-1)
            linear = sample[index]*(1-f)+sample[nxt]*f
            for name,vertex in probes.items():
                for key,source in (("native",pos),("sampled",linear)):
                    report["probes"][key][name].extend((source[:,vertex]@CACHE).round(7).tolist())
            exact = t==times[index]
            report["mismatch"] += int(np.sum(np.rint(pos[exact])!=linear[exact]))
            if crossings is not None and role==crossings["role"]:
                measure(witness,jobs,t,pos,linear,crossings.get("inside",False))
            if i==0:
                first = pos[0]
            if previous is not None:
                pos = np.concatenate([previous[None],pos])
                t = np.r_[t[0]-.5,t]
            previous = pos[-1]
            d = np.linalg.norm(np.diff(pos,axis=0),axis=2)
            if len(d):
                _strongest(report,"half_step",_maximum(d,t[1:]))
            pos = pos[-count:]
            t = t[-count:]
            _strongest(report,"floor_penetration",_maximum(pos[:,:,1].clip(min=0),t))
            _strongest(report,"linear_error",_maximum(np.abs(pos-linear).max(axis=2),t))
            strain = np.linalg.norm(pos[:,a]-pos[:,b],axis=2)/length
            _strongest(report,"edge_ratio",_maximum(np.maximum(strain,1/np.maximum(strain,1.e-12)),t))
        for field in ("floor_penetration","half_step","linear_error"):
            item = report[field]
            item["joint"] = names[owner[item.pop("index")]]
        item = report["edge_ratio"]
        item["vertices"] = edges[item.pop("index")].tolist()
        report["end_distance"] = float(np.linalg.norm(previous-first,axis=1).max())
        for field,limit,advice in [
            ("floor_penetration",.00011,"Inspect sole and tip. Repose or try guard_floor for small subcycle dips."),
            ("edge_ratio",2.,"Inspect the named edge. Broaden the bend or add a ring in the transition.")]:
            if report[field]["value"]>limit:
                findings.append(dict(role=role,field=field,location=report[field],advice=advice))
        if report["mismatch"]:
            findings.append(dict(role=role,field="mismatch",advice="Rebuild both streams from one rig and clock."))
        if loop and report["end_distance"]>.02:
            findings.append(dict(role=role,field="loop",advice="Verify the extra encoded closing key."))
    result = dict(ok=not findings,clips=clips,findings=findings,
                  cuts=cuts(streams,owner,names),
                  cut_scope="Hard switch from each held key to the destination opening. Model coordinates only. Check the indicated phases on the actual host.",
                  scope="Dense Forge keys and half keys. Linear sampled comparison is a prediction. No host, preference, self-intersection or continuous guarantee.")
    if probes:
        result.update(vertices=probes,sample_ms=10,coordinate_system="builder",
                      model_sha256=_digest(model_file.read_bytes()),motion_sha256=_digest(path.read_bytes()))
    if crossings is not None:
        result.update(crossings=dict(role=crossings["role"],manifest_sha256=manifest_hash,
            motion_sha256=_digest(path.read_bytes()),rows=witness,
            scope="Strict edge-through-face at 10 ms. Counts triangle pairs, not depth. Excludes coplanar and boundary contact. Optional inside gives a first-part vertex enclosed by the second on zero-crossing frames only. Null is inconclusive. Compare to deliberate rest overlap. Advisory only."))
    dest = Path(out_file)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("x",encoding="utf8") as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
    return dict(ok=result["ok"],out_file=str(dest),findings=findings)
