"""Stage either compiled graphics or native peers around an animated actor."""
import json
from pathlib import Path
import re
import subprocess
import tempfile

from PIL import Image

from .classic_effects import ROLES, _vector
from .native_motion import _digest
from .object_study import _integer
from .paths import get_arena_view_exe


def _load_native(folder, report, root, role):
    """Stage only digest-checked loose files. Regenerate the definition without user paths."""
    info = report["stages"][role]
    dest = root/role
    (dest/"anim").mkdir(parents=True)
    group = 30000 + ROLES.index(role)
    base = _integer(info["frame_map"],30000,65535)
    count = _integer(info["frames"],2,240)
    names = ["model.bin","anim/seq.dat",f"anim/base_{base}.dat"]
    names += [f"anim/frame_{group}_{j}.dat" for j in range(1,count+1)]
    for name in names:
        rel = f"native/{role}/{name}"
        data = (folder/rel).read_bytes()
        if _digest(data) != report["files"][rel]:
            raise ValueError("Effect file changed: "+rel)
        (dest/name).write_bytes(data)
    if not re.fullmatch("[a-z][a-z0-9_]{0,49}",report["name"]):
        raise ValueError("Invalid effect name")
    sx,sy = _vector(info["scale"],2,1,1024)
    light = _integer(info["ambient"],0,255)
    contrast = _integer(info["contrast"],0,255)
    header = (f"name={report['name']}_{role}\nmodel=model.bin\nanim=anim\nscale={sx},{sy}\n"
              f"ambient={light}\ncontrast={contrast}\n").encode()
    rel = f"native/{role}/effect.def"
    if header != (folder/rel).read_bytes() or report["files"][rel] != _digest(header):
        raise ValueError("Definition changed after compilation")
    (dest/"effect.def").write_bytes(header)
    return role+"/effect.def"


def render_effects(cache_dir, scene_file, out_dir, *, effects_file=None):
    exe = get_arena_view_exe()
    if not exe:
        raise ValueError("Configure the native arena renderer")
    cache = Path(cache_dir).resolve(strict=True)
    out = Path(out_dir)
    if out.exists():
        raise FileExistsError("Choose a new study directory")
    req = json.loads(Path(scene_file).read_bytes())
    npc,seq = (_integer(req[k],1,65534) for k in ("npc","sequence"))
    x,y = _vector(req["anchor"],2,0,16383)
    px,py = _vector(req["player"],2,0,16383)
    tx,ty = _vector(req["tile"],2,0,16383)
    size = _integer(req["size"],1,16)
    if x<=px<x+size and y<=py<y+size:
        raise ValueError("Keep the player outside the actor footprint")
    focal = _integer(req["focal"],128,768)
    width,height = _vector(req["viewport"],2,128,1920)
    yaw,dist,up,offset = _vector(req["camera"],4,0,16383)
    if dist<128 or dist>5000 or up>4096 or offset>1000:
        raise ValueError("Unsupported camera distance or height")
    facing = _integer(req.get("facing",0),0,2047)
    cx,cy = (x+size/2+px+.5)/2,(y+size/2+py+.5)/2
    ticks = [_integer(t,0,999) for t in req["ticks"]]
    if not ticks or len(ticks)>300 or ticks != sorted(set(ticks)):
        raise ValueError("Expected 1..300 distinct cycles in ascending order")
    roles = req["events"]
    if not set(roles)<=set(ROLES):
        raise ValueError("Unknown stage")
    inspect = req.get("inspect_roles", [])
    if (not isinstance(inspect, list) or any(k not in ROLES or k not in roles for k in inspect)
            or len(inspect) != len(set(inspect))):
        raise ValueError("inspect_roles must list distinct event names from this scene")
    scene = ["plane 0",f"size {width} {height}",f"focal {focal}",
             f"camera {cx} {cy} {yaw} {dist} {up} {offset}", "pin",
             f"npc {npc} {x} {y} {facing} seq={seq}@0",f"player {px} {py} 0 1024 -"]
    out.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        root = Path(tmp)
        digest = None
        if effects_file:
            manifest = Path(effects_file)
            data = manifest.read_bytes()
            digest = _digest(data)
            report = json.loads(data)
        base = scene.copy()
        for role, event in roles.items():
            start = _integer(event["start"],0,999)
            if "peer" in event:
                id_ = _integer(event["peer"],0,65534)
                prefix = ""
            elif effects_file:
                id_ = _load_native(manifest.parent,report,root,role)
                prefix = "f"
            else:
                raise ValueError("Supply a peer ID or the compiled effects manifest")
            if role == "travel":
                end = _integer(event["end"],start+1,999)
                h0,h1 = _vector(event["heights"],2,0,1020)
                slope = _integer(event.get("slope",0),0,63)
                gap = _integer(event.get("offset",0),0,255)
                scene.append(f"{prefix}proj {id_} n1 {tx},{ty} {h0} {h1} {start} {end} {slope} {gap}")
            elif role == "charge":
                lift = _integer(event["height"],0,32767)
                scene.append(f"{prefix}aspot n1 {id_} {lift} {start}")
            else:
                lift = _integer(event["height"],0,255)
                scene.append(f"{prefix}spot {id_} {tx} {ty} {lift} {start}")
        scene.append("render "+",".join(map(str,ticks))+" frame")

        def capture(lines, dest, prefix):
            (root/"scene.txt").write_text("\n".join(lines)+"\n",encoding="ascii")
            proc = subprocess.run([str(exe.resolve()),str(cache),"scene.txt"],cwd=root,
                                  capture_output=True,timeout=540)
            log = proc.stderr+proc.stdout
            if proc.returncode or b"pending:" in log.lower():
                raise ValueError("Linked effect scene failed: "+log[-480:].decode(errors="replace"))
            dest.mkdir()
            frames = {}
            for tick in ticks:
                bitmap = root/f"{prefix}-{tick:04d}.bmp"
                with Image.open(bitmap) as im:
                    if im.size != (width,height):
                        raise ValueError("Unexpected frame size")
                    file = dest/f"f{tick:03d}.png"
                    im.convert("RGB").save(file)
                    frames[file.name] = _digest(file.read_bytes())
                bitmap.unlink()
            return frames

        dest = root/"out"
        frames = capture(scene, dest, "frame")
        summary = {}
        if inspect:
            from .effect_clarity import analyze_clarity
            variants = {"clean": base, "empty": base[:-1]}
            events = dict(zip(roles, scene[len(base):-1]))
            for omit in inspect:
                variants["without_"+omit] = base + [line for k,line in events.items() if k != omit]
            controls = {}
            for label, lines in variants.items():
                commands = lines + [scene[-1].rsplit(" ", 1)[0]+" "+label]
                controls[label] = dict(scene=commands, frames=capture(commands, dest/label, label))
            summary["clarity"] = analyze_clarity(dest, req, inspect, controls)
        result = dict(scene=scene,renderer="native_rev239_arena_view",effects_sha256=digest,
                      request=req,frames=frames,player_motion="stationary", **summary)
        (dest/"study.json").write_text(json.dumps(result,indent=2),encoding="utf8")
        dest.rename(out)
    return dict(ok=True,frames=len(ticks),out_dir=str(out),effects_sha256=digest, **summary)
