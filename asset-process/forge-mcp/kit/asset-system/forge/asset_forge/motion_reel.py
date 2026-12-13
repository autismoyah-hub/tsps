"""Verified lossless playback for one or two local arena studies."""
from pathlib import Path
from .motion_output import publish
import hashlib
import json
import tempfile

from PIL import Image, ImageSequence

from .native_motion import CLIPS, LOOPS


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _load(folder):
    base=Path(folder).resolve(strict=True)
    raw=(base/"study.json").read_bytes()
    data=json.loads(raw)
    if data["renderer"]!="native_rev239_arena_view":
        raise ValueError("Supply a native arena study directory")
    size=(data["width"],data["height"])
    if any(type(v) is not int or not 1<=v<=1600 for v in size):
        raise ValueError("Invalid capture size")
    scene=data["scene"]
    if (not isinstance(scene,list) or not all(isinstance(line,str) for line in scene)
            or not any(x.startswith("camera ") for x in scene)):
        raise ValueError("The study must declare its camera")
    context=[x for x in scene if not x.startswith(("npc ","render "))]
    if not data["clips"] or set(data["clips"])-set(CLIPS):
        raise ValueError("Invalid set of clips")
    entries={}
    starts={}
    total=0
    for role in CLIPS:
        if role not in data["clips"]:
            continue
        _,n=data["clips"][role]
        if type(n) is not int or not 2<=n<=400:
            raise ValueError("Invalid clip duration")
        starts[role]=total
        total+=n
        entries[role]={}
    for tick,record in data["frames"].items():
        role,t=record["role"],record["cycle"]
        n=data["clips"][role][1]
        if (type(t) is not int or not 0<=t<=n-2 or t in entries[role] or
                str(starts[role]+t)!=tick or record["file"]!=f"{role}-{t:03d}.png"):
            raise ValueError("Frame offsets do not match the native clock")
        path=base/record["file"]
        if path.resolve(strict=True).parent!=base:
            raise ValueError("Study frame outside its directory")
        entries[role][t]=(path,record["sha256"])
    return dict(sha256=_sha(raw),context=context,yaw=data["yaw"],size=size,
                clips=data["clips"],entries=entries,starts=starts)


def _plan(studies, roles):
    common=set.intersection(*(set(s["clips"]) for s in studies))
    if roles is None:
        roles=[r for r in CLIPS if r in common]
    if (not isinstance(roles,list) or not roles or any(r not in common for r in roles)
            or len(set(roles))!=len(roles)):
        raise ValueError("Choose distinct roles present in every study")
    if len({(s["yaw"],s["size"]) for s in studies})!=1:
        raise ValueError("Use the same yaw and frame dimensions")
    issues=[]
    if any(s["context"]!=studies[0]["context"] for s in studies):
        issues.append("Camera, player placement or scene differs")
    spans=[]
    log=[]
    total=0
    for role in roles:
        tracks=[]
        offsets=[]
        durations=[]
        for s in studies:
            n=s["clips"][role][1]
            rows=s["entries"][role]
            times=sorted(rows)
            if not times or times[0]!=0 or times[-1]!=n-2:
                raise ValueError(f"Re-render {role} with include_last true and the opening sample")
            if any(b-a>3 for a,b in zip(times,times[1:])):
                issues.append(f"{role} has holds longer than three cycles")
            offsets.append(times)
            durations.append(n)
            track=[]
            for t in range(n):
                if t in rows:
                    source=rows[t]
                track.append(source)
            tracks.append(track)
        if len(studies)==2:
            if offsets[0]!=offsets[1]:
                issues.append(f"{role} has unequal sampling or duration")
            if (any(x.startswith("player ") for x in studies[0]["context"])
                    and studies[0]["starts"][role]!=studies[1]["starts"][role]):
                issues.append(f"{role} starts at different companion times")
        length=max(durations)
        log.append(dict(role=role,start=total,durations=durations,offsets=offsets))
        for t in range(length):
            frames=tuple(track[t%len(track) if role in LOOPS else min(t,len(track)-1)]
                         for track in tracks)
            if spans and spans[-1][0]==frames:
                spans[-1][1]+=1
            else:
                spans.append([frames,1])
        total+=length
    return spans,log,issues


def make_reel(study,out_dir,compare_to=None,roles=None,reverse=False):
    if type(reverse) is not bool or (reverse and compare_to is None):
        raise ValueError("Reverse is only available for paired review")
    studies=[_load(study)]
    if compare_to is not None:
        studies.append(_load(compare_to))
    if reverse:
        studies.reverse()
    spans,log,issues=_plan(studies,roles)
    out=Path(out_dir)
    if out.exists():
        raise FileExistsError("Use a new review directory")
    w,h=studies[0]["size"]
    shape=(w*len(studies),h)
    expected=[]
    def frames():
        for pair,cycles in spans:
            frame=Image.new("RGB",shape)
            for j,(path,digest) in enumerate(pair):
                import io
                raw=path.read_bytes()
                if _sha(raw)!=digest:
                    raise ValueError("Study frame hash changed")
                with Image.open(io.BytesIO(raw)) as im:
                    if im.format!="PNG" or im.size!=(w,h) or im.mode!="RGB":
                        raise ValueError("Use original RGB arena captures")
                    frame.paste(im,(j*w,0))
            expected.extend([_sha(frame.tobytes())]*cycles)
            yield frame
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        root=Path(temp)/"reel"
        root.mkdir()
        media=root/"play.webp"
        images=frames()
        first=next(images)
        first.save(media,save_all=True,append_images=images,duration=[20*k for _,k in spans],
                   lossless=True,loop=0,method=0)
        if len(set(expected))<2:
            raise ValueError("No visible change. Inspect the original study and add intermediate frames")
        decoded=[]
        with Image.open(media) as movie:
            for img in ImageSequence.Iterator(movie):
                img.load()
                ms=img.info.get("duration",0)
                if ms<=0 or ms%20 or img.size!=shape:
                    raise ValueError("Playback clock or dimensions changed")
                decoded.extend([_sha(img.convert("RGB").tobytes())]*(ms//20))
        if decoded!=expected or len(expected)!=sum(s[1] for s in spans):
            raise ValueError("Review differs from the original frames or timing")
        report=dict(studies=[s["sha256"] for s in studies],sha256=_sha(media.read_bytes()),
                    roles=log,cycles=len(expected),width=shape[0],height=shape[1],
                    cautions=issues,clock="20 ms per cycle. Advance-before-draw samples held to the next captured frame. Shorter idle and walk repeat. Shorter actions hold their end. No interpolation or speed change.")
        (root/"review.json").write_text(json.dumps(report,indent=2),encoding="utf8")
        publish(root, out)
    return dict(ok=True,media=str(out/"play.webp"),receipt=str(out/"review.json"),
                cycles=len(decoded),cautions=issues,
                next="Inspect at original scale. Resolve comparison cautions and withhold the receipt from independent readers.")
