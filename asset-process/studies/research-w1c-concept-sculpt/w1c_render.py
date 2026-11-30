"""w1c_render.py: client renders for Track W1-C, drawn only by the client's own code (read-only use of existing exes).

Three paths, each returning (subject_image, plate_image) at the SAME camera, so the subject mask is exact
(pixels that differ from the plate):

  worn(entry, yaw, focal, cell, aim)      craft_pose.exe (research-jagex-craft/equip_board.pose): the standard male
                                          figure wearing ENTRY; plate = the same figure with `none` (bare).
  arena_npc(spec, cam, res)               arena_view.exe in the Fortis Colosseum (inscene_boss.capture / camera_lines);
                                          spec = submission:PATH.json | packed:CACHE:NPC | npc:ID; plate = arena + player.
  arena_loc(locfile, cam, res)            asset_arena.exe (research-effects2/fx.run) with an `floc` line; same camera.

CONCEPT_CLOSE34 is the exact camera the Vaelgor and Obelisk hero concepts were painted over
(render/boss-vaelgor-stage1/refs/inscene.json, view close34; the concepts' backgrounds register to
plate-close34-hires.png). Private caches made by packing a submission go to work/caches here, never to another build.
"""
import json, math, os, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
WORK = HERE / "work"
sys.path.insert(0, str(TF / "studies/research-jagex-craft"))
import equip_board as E          # noqa: E402
import inscene_boss as I         # noqa: E402

I.CACHES = WORK / "caches"       # never write into research-jagex-craft/caches
I.Q.L.cmesh.DATA = WORK / "cmesh"
(WORK / "cmesh").mkdir(parents=True, exist_ok=True)

CONCEPT_CLOSE34 = dict(tile=(1825.5, 3107.5), up=385.64, yaw=14336, pitch=128, dist=984, focal=155.8)
COLOSSEUM_PLAYER_CLOSE34 = (1829, 3103, 768)        # inscene_boss.stage('colosseum', 5)['player']['close34']


def worn(entry, yaw, focal, cell, aim, seq=E.STAND):
    with TemporaryDirectory(dir=WORK) as t:
        im, plate = E.pose([entry, "none"], yaw, focal, cell, aim, Path(t), seq=seq)
    return im, plate


def resolve(spec):
    return I.resolve(spec)


def arena_npc(spec, cam=CONCEPT_CLOSE34, res=3, player=COLOSSEUM_PLAYER_CLOSE34, angle=0, boss_tile=None):
    b = I.resolve(spec) if isinstance(spec, str) else spec
    st = I.stage("colosseum", b["size"] or 5)
    tile = boss_tile or st["boss"]
    base = ["plane 0", *I.camera_lines(cam["tile"], cam["yaw"], cam["pitch"], cam["dist"], cam["up"], res, cam["focal"]), "pin"]
    pl = [f"player {player[0]} {player[1]} 0 {player[2]} -"] if player else []
    with TemporaryDirectory(dir=WORK) as t:
        plate, _, _ = I.capture(I.SOURCE, base + pl, Path(t))
        im, _, log = I.capture(b["cache"], base + [f"npc {b['npc']} {tile[0]} {tile[1]} {angle}"] + pl, Path(t))
    return im, plate


def arena_loc(locfile, tile, cam=CONCEPT_CLOSE34, res=3, player=COLOSSEUM_PLAYER_CLOSE34, cycle=4, rot=0):
    sys.path.insert(0, str(TF / "studies/research-effects2"))
    import fx
    shp = [l.split("=")[1].strip() for l in Path(locfile).read_text().splitlines() if l.startswith("#shape=")]
    locfile = local_loc(locfile)
    base = [*I.camera_lines(cam["tile"], cam["yaw"], cam["pitch"], cam["dist"], cam["up"], res, cam["focal"]), "pin"]
    pl = [f"player {player[0]} {player[1]} 0 {player[2]} -"] if player else []
    out = []
    with TemporaryDirectory(dir=WORK) as t:
        for extra in ([], [f"floc {Path(locfile).as_posix()} {tile[0]} {tile[1]} {shp[0] if shp else 10} {rot} 4 - sync"]):
            prefix = Path(t).as_posix() + "/frame"
            fx.run(base + pl + extra + [f"render {cycle} {prefix}"])
            out.append(fx.frames(prefix, [cycle])[0])
    return out[1], out[0]


def local_loc(locfile):
    """a copy of a deployment .loc the offline harness accepts: absolute model/anim paths, no `animation=` key."""
    src = Path(locfile); lines = []
    for l in src.read_text().splitlines():
        if l.startswith("animation="):
            continue
        for key in ("model=", "anim="):
            if l.startswith(key) and not Path(l[len(key):]).is_absolute():
                l = key + (src.parent / l[len(key):]).as_posix()
        lines.append(l)
    dst = WORK / "locs" / (src.parent.name + "-" + src.name)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(chr(10).join(lines) + chr(10))
    return dst


def arena_real_loc(loc_id, tile, cam, res=3, player=None, cycle=4, rot=0):
    sys.path.insert(0, str(TF / "studies/research-effects2"))
    import fx
    base = [*I.camera_lines(cam["tile"], cam["yaw"], cam["pitch"], cam["dist"], cam["up"], res, cam["focal"]), "pin"]
    pl = [f"player {player[0]} {player[1]} 0 {player[2]} -"] if player else []
    out = []
    with TemporaryDirectory(dir=WORK) as t:
        for extra in ([], [f"loc {loc_id} {tile[0]} {tile[1]} 10 {rot} 4 - sync"]):
            prefix = Path(t).as_posix() + "/frame"
            fx.run(base + pl + extra + [f"render {cycle} {prefix}"])
            out.append(fx.frames(prefix, [cycle])[0])
    return out[1], out[0]


def orbit_cam(centre, yaw, pitch, up, focal, dist=None):
    """A camera on the client's rig looking at `centre` (tile coords) from yaw (16384ths), pitch (2048ths)."""
    return dict(tile=centre, yaw=int(yaw) % 16384, pitch=int(pitch), dist=dist or (600 + 3 * int(pitch)), up=up, focal=focal)


def mask_of(im, plate, tol=0):
    a = np.asarray(im).astype(int); b = np.asarray(plate).astype(int)
    return (np.abs(a - b).max(2) > tol)
