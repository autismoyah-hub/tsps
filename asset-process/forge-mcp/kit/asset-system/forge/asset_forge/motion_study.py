"""Read-only native play-camera capture from a private animation test cache."""
from pathlib import Path
from .motion_output import publish
import json
import math
import tempfile
import subprocess

from PIL import Image

from .motion_beats import beat_offsets
from .native_motion import CLIPS, _digest
from .object_study import _integer
from .paths import get_arena_view_exe


def render_motion(cache_dir, npc_id, size, clips, out_dir, *, yaw=1792, stride=2,
                  samples=0, focal=256, include_last=False, companion=True, beats=None):
    arena = get_arena_view_exe()
    if not arena:
        raise ValueError("Configure the native arena renderer")
    cache = Path(cache_dir).resolve(strict=True)
    npc_id = _integer(npc_id,1,65534)
    size = _integer(size,1,16)
    yaw = _integer(yaw,0,2047)
    stride = _integer(stride,1,10)
    samples = _integer(samples,0,64)
    focal = _integer(focal,128,640)
    if type(companion) is not bool:
        raise ValueError("companion must be a boolean")
    if not clips or set(clips) - set(CLIPS) or samples == 1:
        raise ValueError("Give named clips and either zero or at least two samples")
    if beats is not None and (not isinstance(beats, dict) or not beats or set(beats) - set(clips)):
        raise ValueError("Map captured role names to extra draw offsets")
    extra = {}
    out = Path(out_dir)
    if out.exists():
        raise FileExistsError("Use a new motion study folder")
    out.parent.mkdir(parents=True, exist_ok=True)
    x, y = 1825 - size//2, 3107 - size//2
    a = 150*math.tau/2048
    width, height = round(512*focal/256), round(334*focal/256)
    shots, tokens, begin = {}, [], 0
    for role in CLIPS:
        if role not in clips:
            continue
        seq, count = clips[role]
        seq = _integer(seq,1,65534)
        count = _integer(count,2,400)
        tokens.append(f"seq={seq}@{begin}")
        ticks = (range(0,count-1,stride) if not samples else
                 sorted({round((count-2)*i/(samples-1)) for i in range(samples)}))
        if beats and role in beats:
            extra[role] = beat_offsets(beats[role], count)
            ticks = sorted(set(ticks) | set(extra[role]))
        if include_last:
            ticks = sorted(set(ticks) | {count-2})
        for t in ticks:
            shots[begin+t] = dict(role=role, cycle=t, file=f"{role}-{t:03d}.png")
        begin += count
    # Native client advances once before drawing. Avoid the first cycle of the
    # next action or the looping idle when sampling the last pose.
    scene = ["plane 0", f"size {width} {height}", f"focal {focal}",
             f"camera {x+size/2} {y+size/2} 0 {1050*math.cos(a):.4f} {1050*math.sin(a):.4f} 250",
             "pin", f"npc {npc_id} {x} {y} {yaw} " + " ".join(tokens),
             f"player {x-2} {y} 0 1024 -", "render "+",".join(map(str,shots))+" frame"]
    if not companion:
        scene=[line for line in scene if not line.startswith("player ")]
    data = dict(renderer="native_rev239_arena_view", width=width, height=height,
                scene=scene, clips=clips, yaw=yaw, frames=shots)
    if extra:
        data["beats"] = extra
    with tempfile.TemporaryDirectory(dir=out.parent) as folder:
        root = Path(folder)
        (root/"scene.txt").write_text("\n".join(scene)+"\n", encoding="utf8")
        proc = subprocess.run([str(arena.resolve()),str(cache),"scene.txt"],cwd=root,
                              capture_output=True,timeout=480)
        if proc.returncode or b"pending:" in (proc.stdout+proc.stderr).lower():
            raise ValueError("Native scene failed or has pending assets: " +
                             (proc.stderr+proc.stdout)[-450:].decode(errors="replace"))
        dest = root/"study"
        dest.mkdir()
        for tick, row in shots.items():
            with Image.open(root/f"frame-{tick:04d}.bmp") as im:
                if im.size != (width,height):
                    raise ValueError("Motion capture dimensions changed")
                p = dest/row["file"]
                im.convert("RGB").save(p)
                row["sha256"] = _digest(p.read_bytes())
        counts = {k:len({s["sha256"] for s in shots.values() if s["role"]==k}) for k in clips}
        data.update(distinct=counts, ok=all(x>1 for x in counts.values()))
        (dest/"study.json").write_text(json.dumps(data,indent=2),encoding="utf8")
        publish(dest, out)
    return dict(ok=data["ok"], distinct=counts, frames=len(shots), out_dir=str(out),
                **({"beats": extra} if extra else {}))
