"""lab.py: thin Python wrapper round w1b_lab.exe and the installed live_ground.exe (read-only use).

Every picture is drawn by the client's own code (model combine/weld, lighting, priority painter). Run with -I.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import os, re, subprocess, math
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
CACHE = _AP.fix(r"<OSRS_CACHE_239>")
LAB = _AP.exe('w1b_lab.exe', HERE)
GROUND = _AP.bindir() / 'live_ground.exe'
SCR = HERE / "work"
SCR.mkdir(exist_ok=True)

WORN_LIGHT = (64, 850, -30, -50, -30)          # client player light (player_model / asset_pose)
def ground_light(amb=0, con=0):                 # client ground-item light (live_ground.rs)
    return (64 + amb, 768 + con, -50, -10, -50)

# the live_ground close camera: eye (28,-278,-340) -> target (0,-4,0), focal 700 (helms) / 495 (wide)
G_EYE = np.array([28., -278., -340.]); G_TGT = np.array([0., -4., 0.])
G_DIST = float(np.linalg.norm(G_EYE - G_TGT))                           # 440.3
G_PITCH = round(math.degrees(math.atan2(-(G_EYE[1] - G_TGT[1]), math.hypot(G_EYE[0], G_EYE[2]))) / 360 * 2048)  # ~223
G_YAW = round(math.degrees(math.atan2(G_EYE[0], -G_EYE[2])) / 360 * 2048)  # ~27

BODY_ALL = "head+hair+jaw+body+arms+legs+hands+feet"   # hide every body kit -> the piece alone


def lab(entries, *, yaw=0, pitch=0, dist=300, focal=512, aim=180, cell=(200, 200), light=WORN_LIGHT,
        bg="302b25", gender=0, seq=None, frame=None, jaw=True, draw="actor"):
    """-> (list of PIL RGB cells, stdout). One camera for every entry."""
    with TemporaryDirectory(dir=SCR) as t:
        out = Path(t) / "o.bmp"
        args = [str(LAB), CACHE, str(out), f"aim={aim}", f"yaw={yaw}", f"pitch={pitch}", f"zoom={round(dist)}",
                f"cell={cell[0]}x{cell[1]}", f"gender={gender}", f"draw={draw}"]
        if seq is not None:
            args += [f"seq={seq}", f"frames={frame}"]
        if not jaw:
            args += ["jaw=0"]
        args += list(entries)
        env = {**os.environ, "CRAFT_FOCAL": f"{focal:g}", "W1B_LIGHT": ",".join(map(str, light)), "W1B_BG": bg}
        r = subprocess.run(args, capture_output=True, text=True, env=env)
        if r.returncode or "NOT APPLIED" in r.stdout or "WARNING" in r.stdout:
            raise RuntimeError(" ".join(args) + "\n" + r.stdout[-2000:] + r.stderr[-2000:])
        with Image.open(out) as im:
            im = im.convert("RGB")
    w, h = cell
    cols = [im.crop((k * w, 0, (k + 1) * w, h)) for k in range(len(entries))]
    return cols, r.stdout


def boxes(stdout):
    """worn-piece boxes printed by the lab: list of (min, max) in client coords (y down)."""
    out = []
    for m in re.finditer(r"box min \[(-?\d+), (-?\d+), (-?\d+)\] max \[(-?\d+), (-?\d+), (-?\d+)\]", stdout):
        v = list(map(int, m.groups()))
        out.append((v[:3], v[3:]))
    return out


def live_ground(specs, focal=700):
    """the installed live_ground.exe (three specs): -> full 766x210 RGB image."""
    with TemporaryDirectory(dir=SCR) as t:
        out = Path(t) / "g.bmp"
        r = subprocess.run([str(GROUND), CACHE, str(out), *specs], capture_output=True, text=True,
                           env={**os.environ, "LIVE_FOCAL": f"{focal:g}"})
        if r.returncode:
            raise RuntimeError(r.stdout + r.stderr)
        with Image.open(out) as im:
            return im.convert("RGB")


def mask(im, bg):
    a = np.asarray(im).astype(int)
    b = np.array([int(bg[i:i + 2], 16) for i in (0, 2, 4)])
    return (np.abs(a - b).sum(2) > 0)


def nearest(im, k):
    return im.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)
