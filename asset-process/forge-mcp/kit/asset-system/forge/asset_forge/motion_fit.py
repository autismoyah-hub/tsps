"""Fit candidate hinges to rigid surface joins on an unweighted native creature."""
from pathlib import Path
import json
import tempfile

import numpy as np

from .native_motion import CACHE, _rig, _blend_skin, _digest
from .osrs_codec import decode_model, encode_model


def _interface(parent,child):
    """Collect mutual nearest pairs at a seam, giving both sides equal influence."""
    if not len(parent) or not len(child):
        raise ValueError("Pin virtual or disconnected pivots explicitly")
    ds = np.full(len(child),np.inf)
    pi = np.zeros(len(child),int)
    cj = np.zeros(len(parent),int)
    # Bounded working memory for detailed bodies.
    for n in range(0,len(parent),64):
        p = parent[n:n+64]
        d = ((p*p).sum(axis=1)[:,None]+(child*child).sum(axis=1)[None,:]-2*p@child.T)
        cj[n:n+len(p)] = d.argmin(axis=1)
        i=d.argmin(axis=0)
        nearest=d[i,np.arange(len(child))]
        take=nearest<ds
        pi[take],ds[take]=n+i[take],nearest[take]
    j=np.flatnonzero(cj[pi]==np.arange(len(child)))
    width = min(np.linalg.norm(np.ptp(x,axis=0)) for x in (parent,child))
    minimum = np.sqrt(max(0,ds.min()))
    j=j[np.sqrt(ds[j].clip(min=0))<=minimum+max(1.,width*.10)]
    if not len(j):
        raise ValueError("No consistent contact region. Supply origin")
    middle=(child[j]+parent[pi[j]])*.5
    centre=middle.mean(axis=0)
    radius=float(np.linalg.norm(middle-centre,axis=1).max())
    risk = []
    if len(j)<3:risk.append("sparse")
    if minimum>max(2.,width*.06):risk.append("separated")
    if radius>width*.5:risk.append("multiple possible seats")
    return centre.round(2).tolist(),dict(pairs=len(j),gap=round(float(minimum),2),
                                        radius=round(radius,2),inspect=risk)


def fit_rig(model_bin,plan_file,out_dir,spec_file=None):
    path = Path(model_bin)
    raw,plan_bytes = path.read_bytes(),Path(plan_file).read_bytes()
    manifest=json.loads(path.with_suffix(".surfaces.json").read_bytes())
    plan=json.loads(plan_bytes)
    if _digest(raw)!=manifest["model_sha256"] or manifest["recipe"]["rev_era"]!="rev239_osrs":
        raise ValueError("Use the unchanged revision 239 surface model and its manifest")
    model=decode_model(raw)
    if len(model["vertices"])>24000 or model.get("bone_weights"):
        raise ValueError("Start with one unrigged model of at most 24000 vertices")
    if not isinstance(plan,dict) or set(plan)-{"joints","flex"}:
        raise ValueError("Plan a parent-first joints object and optional flex map")
    items=plan["joints"]
    if not isinstance(items,dict) or not 1<=len(items)<=48:
        raise ValueError("Declare 1 to 48 named joints")
    dest=Path(out_dir)
    if dest.exists():
        raise FileExistsError("Use a new rig directory")
    vertices=np.array(model["vertices"],float)@CACHE
    faces=np.array(model["faces"])
    groups={}
    sweeps={}
    if spec_file is not None:
        design=Path(spec_file).read_bytes()
        if _digest(design)!=manifest["recipe"]["spec_sha256"]:
            raise ValueError("The design changed. Rebuild the surface model before fitting its joints")
        sweeps={part["name"]:part["sweep"] for part in json.loads(design)["parts"]
                if "sweep" in part and not part.get("era_shapes") and not part.get("mirror")}
    for name,p in manifest["parts"].items():
        i=p["first_face"]
        groups[name]=np.unique(faces[i:i+p["face_count"]])
    joints,assigned,notes,regions={},{},{},{}
    for name,row in items.items():
        if not name or not isinstance(row,dict) or set(row)-{"parent","parts","origin","seat","socket","ring"}:
            raise ValueError("Use parent, parts and optional origin, ring, seat or socket")
        if sum(["origin" in row,"ring" in row,bool({"seat","socket"}&set(row))])>1:
            raise ValueError("Choose a pinned origin, a design ring or a fitted seat")
        parent,parts=row["parent"],row["parts"]
        if (joints and parent not in joints) or (not joints and parent is not None):
            raise ValueError("Declare one root then parents before children")
        if not isinstance(parts,list):
            raise ValueError("List each surface exactly once")
        for part in parts:
            if part not in groups or part in assigned:
                raise ValueError(f"Unknown or repeated surface {part}")
            assigned[part]=name
        regions[name]=parts
        def cloud(keys):
            if not keys:
                raise ValueError(f"Pin virtual joint {name} explicitly")
            return vertices[np.unique(np.concatenate([groups[k] for k in keys]))]
        if "origin" in row:
            origin=row["origin"]
            notes[name]=dict(method="pinned")
        elif "ring" in row:
            anchor=row["ring"]
            if (not isinstance(anchor,list) or len(anchor)!=2 or anchor[0] not in sweeps
                    or anchor[0] not in parts+regions.get(parent,[]) or type(anchor[1]) is not int
                    or not 0<=anchor[1]<len(sweeps[anchor[0]])):
                raise ValueError("Use [surface,index] from this joint or its parent and the matching plain sweep spec_file")
            origin=sweeps[anchor[0]][anchor[1]][:3]
            notes[name]=dict(method="design ring",ring=anchor)
        elif parent is None:
            xyz=cloud(parts)
            origin=((xyz.min(axis=0)+xyz.max(axis=0))/2).tolist()
            notes[name]=dict(method="bounds",inspect=["check balance"])
        else:
            p,q=row.get("socket",regions[parent]),row.get("seat",parts)
            if not isinstance(p,list) or not isinstance(q,list) or set(p)-set(regions[parent]) or set(q)-set(parts):
                raise ValueError("socket names parent surfaces and seat names child surfaces")
            origin,notes[name]=_interface(cloud(p),cloud(q))
            notes[name]["method"]="opposing surfaces"
        joints[name]=dict(parent=parent,origin=origin)
    rig=dict(joints=joints,assignments=assigned)
    if "flex" in plan:rig["flex"]=plan["flex"]
    parents,rest,ids=_rig(model,manifest,rig)
    _blend_skin(model,manifest,rig,parents,rest,ids)
    preview=encode_model(model)
    receipt=dict(parts=len(assigned),joints=notes,plan_sha256=_digest(plan_bytes),
                 model_sha256=_digest(raw),weighted_sha256=_digest(preview))
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        root=Path(tmp)/"fit"
        root.mkdir()
        (root/"plan.json").write_bytes(plan_bytes)
        (root/"rig.json").write_text(json.dumps(rig,indent=2,allow_nan=False))
        (root/"fit.json").write_text(json.dumps(receipt,indent=2,allow_nan=False))
        (root/"rest.bin").write_bytes(preview)
        root.rename(dest)
    return dict(ok=True,rig_file=str(dest/"rig.json"),report=str(dest/"fit.json"),
                inspect=[k for k,v in notes.items() if v.get("inspect")],
                next="Check hinges through their widest pose. Pin uncertain origins then call score_native_motion.")
