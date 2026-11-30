"""w2lib.py: shared helpers for research track W2-B (humanoid bosses, endgame weapons/off-hands, modern NPCs and
boss pets, player specials and talking chatheads).  Venv Python 3.13, numpy + Pillow.

Every rule drawn from these measurements is UNTESTED until the owner judges an asset built to it.

Read-only reuse (nothing is written outside the two W2-B folders):
  * research-w1a-surface-palette/w1lib.py  (its WORK/DATA are redirected into this folder before use)
  * research-r2-jagex-shading/r2lib.py     (via w1lib; client renderer wrapper, HSL helpers)
  * research-weapons-craft/wlib.py, weapons_study.py (worn-weapon geometry and paint measures)
  * research-w1a-surface-palette/surface_audit.py (colour / tone / micro-tonal metrics)
  * the TSPS server's gameval names (AnimationID.ts, SpotanimID.ts) and special-attack plugins, for NAMES and
    the server's graphic ids only (sequence bytes always come from the revision-239 cache).
Renders use the game's own renderer: client-build examples asset_npc.exe (NPCs, our defs), asset_pose.exe
(player figure + items at sequence frames), asset_anim.exe (label tracking).

Private: every render and number here is cache-derived and stays on this machine.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, re, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
B = TF / 'builds'
WORK = HERE / 'work'; WORK.mkdir(exist_ok=True)
DATA = HERE / 'data'; DATA.mkdir(exist_ok=True)
RENDER = TF / 'render/research-w2b-weapons-humanoids-npcs'; RENDER.mkdir(parents=True, exist_ok=True)
IMG = WORK / 'img'; IMG.mkdir(exist_ok=True)
sys.dont_write_bytecode = True
W1DIR = B / 'research-w1a-surface-palette'
WCDIR = B / 'research-weapons-craft'
sys.path[:0] = [str(W1DIR), str(WCDIR)]
import w1lib as W1          # noqa: E402  read-only
W1.WORK = WORK; W1.DATA = DATA          # redirect W1 temp/def output into W2-B
W1.R.WORK = WORK
W1.R.DATA = DATA
R = W1.R
OC = W1.OC
import surface_audit as SA  # noqa: E402  read-only

CACHE = R.CACHE
EX = _AP.bindir()
NPC_EXE = _AP.exe('asset_npc.exe', EX)
POSE_EXE = _AP.exe('asset_pose.exe', EX)
ANIM_EXE = _AP.exe('asset_anim.exe', EX)
PY = _AP.fix('<PYTHON>')
GAMEVAL = Path(_AP.fix(r'<TSPS_CHECKOUT>/client/runelite/api/gameval'))
SPECS_DIR = Path(_AP.fix(r'<TSPS_CHECKOUT>/server/plugins/combat/specials'))
BG = R.BG

# ------------------------------------------------------------------------------------------------ names
_names = {}


def gameval(kind):
    """id -> NAME from RuneLite gameval (AnimationID / SpotanimID); names only."""
    if kind not in _names:
        d = {}
        for line in (GAMEVAL / f'{kind}.ts').read_text(encoding='utf-8').splitlines():
            m = re.match(r'export const (\w+) = (\d+);', line)
            if m:
                d[int(m.group(2))] = m.group(1)
        _names[kind] = d
    return _names[kind]


def seq_name(i):
    return gameval('AnimationID').get(int(i), '?')


def spot_name(i):
    return gameval('SpotanimID').get(int(i), '?')


# ------------------------------------------------------------------------------------------------ census
_npcs = None


def npcs():
    global _npcs
    if _npcs is None:
        _npcs = {}
        for line in (B / 'research-npc/census/npcs.jsonl').open(encoding='utf-8'):
            d = json.loads(line); _npcs[d['id']] = d
    return _npcs


def items():
    return W1.I.items()


_seqinfo = {}
SEQ_RE = re.compile(r'seq (\d+): frames=(\d+) lengths=\[([^\]]*)\] total=(\d+) loop=(-?\d+) priority=(-?\d+) '
                    r'weapon=(-?\d+) shield=(-?\d+) interleave=(\S+|\[[^\]]*\]) bone_mask=(\w+) cached=(\S+) '
                    r'range=\[(\d+), (\d+)\]')


def seqinfo(*ids):
    """per sequence: frames, lengths (cycles per frame), total cycles, loop, priority, weapon/shield override,
    cached (skeletal) animation and range.  From asset_pose info (the client's Sequence::decode)."""
    need = [int(i) for i in ids if int(i) not in _seqinfo]
    if need:
        r = subprocess.run([str(POSE_EXE), CACHE, 'info'] + [str(i) for i in need], capture_output=True, text=True)
        for line in r.stdout.splitlines():
            m = re.match(r'seq (\d+): frames=(\d+) lengths=\[([^\]]*)\] total=(\d+) loop=(-?\d+) priority=(-?\d+) '
                         r'weapon=(-?\d+) shield=(-?\d+) .*?cached=(\S+) range=\[(\d+), (\d+)\]', line)
            if m:
                i = int(m.group(1))
                L = [int(x) for x in m.group(3).split(',') if x.strip()]
                cached = m.group(9) != 'None'
                rng = (int(m.group(10)), int(m.group(11)))
                _seqinfo[i] = dict(id=i, name=seq_name(i), frames=int(m.group(2)), lengths=L,
                                   total=int(m.group(4)) if not cached else rng[1] - rng[0],
                                   loop=int(m.group(5)), priority=int(m.group(6)), weapon=int(m.group(7)),
                                   shield=int(m.group(8)), skeletal=cached, range=rng)
    return [_seqinfo.get(int(i)) for i in ids]


def frame_at_cycle(si, cyc):
    """classic: index of the frame shown at cycle `cyc` (lengths are cycles per frame); skeletal: the cycle."""
    if si['skeletal']:
        return min(int(cyc), max(si['total'] - 1, 0))
    t = 0
    for k, L in enumerate(si['lengths']):
        t += max(L, 1)
        if cyc < t:
            return k
    return len(si['lengths']) - 1


def frame_start_cycles(si):
    out, t = [], 0
    for L in si['lengths']:
        out.append(t); t += max(L, 1)
    return out


# ------------------------------------------------------------------------------------------------ rendering
def npc_draw(entries, rows=('bind',), yaw=1536, pitch=128, zoom=900, cell=(400, 400), aim='own', draw=None,
             cache=None):
    """asset_npc draw; entries 'npc:ID' or def paths.  returns [entry][row] images."""
    with tempfile.TemporaryDirectory(dir=WORK) as t:
        out = Path(t) / 'o.bmp'
        args = [str(NPC_EXE), cache or CACHE, 'draw', str(out), f'zoom={zoom}', f'yaw={yaw}', f'pitch={pitch}',
                f'cell={cell[0]}x{cell[1]}', 'rows=' + ','.join(rows)]
        if aim is not None:
            args.append(f'aim={aim}')
        if draw:
            args.append(f'draw={draw}')
        args += [('def:' + Path(d).as_posix()) if not str(d).startswith(('npc:', 'player:', 'def:')) else str(d)
                 for d in entries]
        r = subprocess.run(args, capture_output=True, text=True)
        if r.returncode or 'NOT APPLIED' in r.stdout:
            raise RuntimeError('asset_npc failed\n' + ' '.join(args) + '\n' + r.stdout[-2000:] + r.stderr[-2000:])
        im = Image.open(out).convert('RGB'); im.load()
    W, H = cell
    return [[im.crop((k * W, j * H, (k + 1) * W, (j + 1) * H)) for j in range(len(rows))] for k in range(len(entries))]


def pose_draw(entries, seq=None, frames=('bind',), yaw=1536, pitch=128, zoom=900, cell=(300, 300), aim=None,
              under=None, draw=None, center=None, log=False):
    """asset_pose (player figure wearing items) at frames of a sequence.  returns [entry][frame] images (+ stdout)."""
    with tempfile.TemporaryDirectory(dir=WORK) as t:
        out = Path(t) / 'o.bmp'
        args = [str(POSE_EXE), CACHE, str(out), f'zoom={zoom}', f'yaw={yaw}', f'pitch={pitch}',
                f'cell={cell[0]}x{cell[1]}', 'frames=' + ','.join(str(f) for f in frames)]
        if seq is not None:
            args.append(f'seq={seq}')
        if aim is not None:
            args.append(f'aim={aim}')
        if under:
            args.append(f'under={under}')
        if draw:
            args.append(f'draw={draw}')
        if center:
            args.append(f'center={center}')
        args += list(entries)
        r = subprocess.run(args, capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError('asset_pose failed\n' + ' '.join(args) + '\n' + r.stdout[-2000:] + r.stderr[-2000:])
        im = Image.open(out).convert('RGB'); im.load()
    W, H = cell
    ims = [[im.crop((k * W, j * H, (k + 1) * W, (j + 1) * H)) for j in range(len(frames))] for k in range(len(entries))]
    return (ims, r.stdout) if log else ims


def anim_track(entry, seq, frames, labels):
    """asset_anim track=: per frame, centroid (x, height, z; worn space, height up) of each listed vertex label.
    returns {frame: {label: (x, h, z)}}."""
    with tempfile.TemporaryDirectory(dir=WORK) as t:
        out = Path(t) / 'o.bmp'
        args = [str(ANIM_EXE), CACHE, str(out), f'seq={seq}', 'frames=' + ','.join(str(f) for f in frames),
                'cell=64x64', 'zoom=2000', 'track=' + ','.join(str(l) for l in labels), entry]
        r = subprocess.run(args, capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError('asset_anim failed\n' + ' '.join(args) + '\n' + r.stdout[-3000:] + r.stderr[-2000:])
    return r.stdout


def mask_of(im):
    return R.mask_of(im)


def bbox(ims):
    return R.bbox(ims if isinstance(ims, (list, tuple)) else [ims])


def lstar(rgb):
    return R.lstar(rgb)


def hsl_split(c):
    return R.hsl_split(c)


def hsl_rgb(c):
    return W1.hsl_rgb(c)


# ------------------------------------------------------------------------------------------------ boards
def font(size=14, bold=False):
    for f in ((_AP.fix('<FONT_DIR>/segoeuib.ttf') if bold else _AP.fix('<FONT_DIR>/segoeui.ttf')),
              _AP.fix('<FONT_DIR>/arial.ttf')):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()


def text(d, xy, s, size=14, fill=(235, 230, 220), bold=False, anchor=None):
    d.text(xy, s, font=font(size, bold), fill=fill, anchor=anchor)


def upscale(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def crop_to(im, box, pad=4):
    x0, y0, x1, y1 = box
    return im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))


def fit_into(im, w, h, bg=BG):
    """centre-crop or pad an image to w x h, no resampling."""
    out = Image.new('RGB', (w, h), bg)
    out.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return out


def jdump(path, obj):
    Path(path).write_text(json.dumps(obj, indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o)),
                          encoding='utf-8')


def jload(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_def(path, models, ambient=0, contrast=0, recolor=(), scale=None, name='w2', extra=()):
    return R.write_def(path, models, ambient=ambient, contrast=contrast, recolor=recolor, scale=scale, name=name,
                       extra=extra)


def npc_def_for(npc_id, models=None, scale=None, name=None, extra=()):
    """a def file reproducing a real NPC (optionally with a subset of its models, or another scale)."""
    d = npcs()[npc_id]
    ms = models if models is not None else d['models']
    p = WORK / 'defs' / f'npc{npc_id}-{name or "full"}.def'
    p.parent.mkdir(parents=True, exist_ok=True)
    rec = [tuple(x) for x in d['recolor']] if d['recolor'] else []
    sc = scale or tuple(d['scale'])
    ex = list(extra) + ([] if d['zbuffer'] else ['zbuffer=0'])
    return write_def(p, [f'cache:{m}' for m in ms], ambient=d['ambient'], contrast=d['contrast'], recolor=rec,
                     scale=sc if tuple(sc) != (128, 128) else None, name=name or str(npc_id), extra=ex)
