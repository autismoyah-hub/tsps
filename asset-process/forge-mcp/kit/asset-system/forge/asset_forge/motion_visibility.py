"""Native part visibility by two counterfactual face colours on the identical rig."""
from pathlib import Path
from .motion_output import publish
import json
import tempfile

import numpy as np
from PIL import Image

from .motion_stage import _stage_motion
from .motion_study import render_motion
from .native_motion import CLIPS, _digest
from .osrs_codec import decode_model,encode_model
from .object_study import _integer
from .paths import get_rev239_cache_dir


def _markers(raw,parts,surfaces,palette=None):
    model=decode_model(raw)
    if not isinstance(surfaces,list) or not surfaces or set(surfaces)-set(parts):
        raise ValueError("Select one or more exact names from the surface manifest")
    first=0
    faces=[]
    for part,record in sorted(parts.items(),key=lambda row:row[1]["first_face"]):
        count=_integer(record["face_count"],1,len(model["faces"]))
        if first!=record["first_face"]:
            raise ValueError("Surface ranges must partition the model")
        if part in surfaces:
            faces.extend(range(first,first+count))
        first+=count
    if first!=len(model["faces"]):
        raise ValueError("Incomplete face ranges")
    if palette is not None:
        faces=[i for i in faces if model["colors"][i] in palette]
        if not faces:
            raise ValueError("None of the selected faces uses that paint")
    for hue in (20,52):
        colors=list(model["colors"])
        for face in faces:
            colors[face]=(hue<<10)|(7<<7)|72
        probe=dict(model,colors=colors)
        blob=encode_model(probe)
        actual=decode_model(blob)
        if any(actual[k]!=probe[k] for k in ("colors","vertices","faces","bone_weights")):
            raise ValueError("Changing probe colours altered model data")
        yield blob


def _mask(positive,negative):
    mask=np.any(positive!=negative,axis=2)
    y,x=np.nonzero(mask)
    n=len(x)
    region=None if not n else [int(x.min()),int(y.min()),int(x.max())+1,int(y.max())+1]
    return Image.fromarray(mask),dict(pixels=n,box=region)


def _square_width(mask):
    """Exact largest filled axis-aligned square. Tiny detached specks cannot add up."""
    box = mask.getbbox()
    if box is None:
        return 0
    field = np.asarray(mask.crop(box), dtype=bool)
    integral = np.pad(field, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    lo, hi = 1, min(field.shape)
    while lo < hi:
        k = (lo + hi + 1) // 2
        count = (integral[k:, k:] - integral[:-k, k:]
                 - integral[k:, :-k] + integral[:-k, :-k])
        if np.any(count == k*k):
            lo = k
        else:
            hi = k-1
    return lo


def check_visibility(motion,model_bin,surfaces,out_dir,npc_id,model_id,first_sequence,revision,
                     role,yaw=1792,samples=8,ambient=0,contrast=0,spec_file=None,paint=None,beats=None):
    if role not in CLIPS or revision!=239:
        raise ValueError("Specify a supported action in revision 239")
    if beats is not None and (not isinstance(beats, dict) or set(beats) != {role}):
        raise ValueError("Request extra draw offsets only for the selected role")
    _integer(yaw,0,2047)
    _integer(samples,2,64)
    path=Path(motion).resolve(strict=True)
    origin=Path(model_bin)
    meta=json.loads(path.read_bytes())
    spec=origin.with_suffix(".surfaces.json")
    manifest=json.loads(spec.read_bytes())
    if (manifest["model_sha256"]!=meta["surface_sha256"] or
            _digest(origin.read_bytes())!=meta["surface_sha256"] or manifest["recipe"]!=meta["profile"]):
        raise ValueError("Use the source surface model and manifest that generated this motion")
    root=get_rev239_cache_dir()
    out=Path(out_dir).resolve()
    if not root or out.exists() or out.is_relative_to(root.resolve()):
        raise ValueError("Configure a local cache and use a new output path outside it")
    raw=(path.parent/"weighted.bin").read_bytes()
    palette=None
    if paint is not None or spec_file is not None:
        if not isinstance(paint,list) or not paint or not spec_file:
            raise ValueError("Provide the original spec_file and a list of paint names")
        design=Path(spec_file).read_bytes()
        if _digest(design)!=meta["profile"]["spec_sha256"]:
            raise ValueError("The design no longer matches the compiled model")
        from .fable_craft.mesh_kit import pack_hsl
        choices=json.loads(design)["palette"]
        palette={pack_hsl(*choices[name]) for name in paint}
    marks=tuple(_markers(raw,manifest["parts"],surfaces,palette))
    out.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage=Path(tmp)/"cache"
        info=_stage_motion(path,stage,npc_id,model_id,first_sequence,revision,ambient,contrast,marks)
        result=Path(tmp)/"result"
        result.mkdir()
        rows=[]
        for i in (0,1,2):
            target=Path(tmp)/str(i) if i else result/"original"
            args=info["next"]["arguments"]
            # Preserve the full schedule, including the companion player's idle clock.
            if beats:
                args = dict(args, beats=beats)
            render_motion(**(args|dict(npc_id=npc_id+i,out_dir=target,yaw=yaw,samples=samples)))
            rows.append(json.loads((target/"study.json").read_bytes()))
        report=dict(role=role,yaw=yaw,surfaces=surfaces,paint=paint,model=_digest(raw),manifest=_digest(spec.read_bytes()),
                    motion=_digest(path.read_bytes()),source=info["configuration_sha256"],
                    markers=[_digest(m) for m in marks],frames=[],
                    caveat="Colour-responsive rendered pixels only. Hidden faces may be intentional. Verify clock, size and visible contrast in original frames.")
        for tick,frame in rows[0]["frames"].items():
            if frame["role"]!=role:
                continue
            name=frame["file"]
            pair=[]
            for i in (1,2):
                check=rows[i]["frames"][tick]
                if check["file"]!=name or check["cycle"]!=frame["cycle"]:
                    raise ValueError("Marker clocks differ")
                with Image.open(Path(tmp)/str(i)/name) as im:
                    pair.append(np.array(im.convert("RGB")))
            mask,extent=_mask(*pair)
            mask.save(result/name)
            report["frames"].append(dict(cycle=frame["cycle"],file=name,mask_sha256=_digest((result/name).read_bytes()),
                                         square_width=_square_width(mask),**extent))
        (result/"visibility.json").write_text(json.dumps(report,indent=2))
        publish(result, out)
    return dict(ok=True,report=str(out/"visibility.json"),original=str(out/"original"),
                pixels=[[r["cycle"],r["pixels"]] for r in report["frames"]],
                square_width=[[r["cycle"],r["square_width"]] for r in report["frames"]],scope=report["caveat"])
