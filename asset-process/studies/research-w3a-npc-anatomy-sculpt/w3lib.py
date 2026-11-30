"""w3lib.py: shared helpers for research track W3-A (boss/NPC anatomy, sculpt paradigms, design grammar).
Venv Python 3.13 (<PYTHON> venv), numpy + scipy + Pillow + OpenCV.  Run scripts with  -I -B.

Every rule drawn from these measurements is UNTESTED until the owner judges an asset built from it.

What this module does
* SUBJECTS: real revision-239 bosses (NPC ids) and our own owner-graded creature/boss builds (judged .bin files, the
  verdict copied from docs/verdicts/sitting-*.json).
* posed(key): the mesh the client SHOWS at the stand sequence's first frame, from research-boss-motion/bmlib (validated
  integer port of deform.rs for classic frames, float64 port of skeletal.rs for weighted ones), imported READ ONLY with
  its WORK / DATA redirected into this folder.  Returned in (x, h, z) game units after the definition scale, h up.
* static_def(key): that pose written as a static model + def file, so the game's own painter (asset_npc draw) can draw
  our builds in their stand pose without packing their sequences.  Real NPCs are drawn as `npc:ID` with
  rows=seq:STAND:0 (the client path itself).
* draw(): asset_npc draw (classic software painter, the client's own code), any cell size: high resolution comes from
  the camera zoom, never from resampling.

Private: everything here is cache-derived and stays on this machine.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, math, re, sys, subprocess, tempfile, hashlib
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
B = TF / 'builds'
WORK = HERE / 'work'; WORK.mkdir(exist_ok=True)
DATA = HERE / 'data'; DATA.mkdir(exist_ok=True)
RENDER = TF / 'render/research-w3a-npc-anatomy-sculpt'; RENDER.mkdir(parents=True, exist_ok=True)
sys.dont_write_bytecode = True
sys.path[:0] = [str(B / 'research-boss-motion'), str(TF / 'tools'),
                _AP.fix(r'<NATIVE_ASSETS>')]
import bmlib as M          # noqa: E402  read-only use
M.WORK = WORK; M.DATA = DATA
import osrscache as OC     # noqa: E402
import native_codec        # noqa: E402

CACHE = M.CACHE
EXE = _AP.bindir()
NPC_EXE = _AP.exe('asset_npc.exe', EXE)
ARENA_EXE = _AP.exe('arena_view.exe', EXE)
BLENDER = _AP.fix(r'<BLENDER>')
PY = _AP.fix('<PYTHON>')
BG = (0x30, 0x2b, 0x25)

# ------------------------------------------------------------------------------------------------ subjects
# real bosses: (key, npc id, label, year, archetype)  archetype: 'drake' | 'humanoid' | 'beast' | 'abomination'
REAL = [
    ('vorkath', 8061, 'Vorkath', 2018, 'drake'), ('sol', 12821, 'Sol Heredit', 2024, 'humanoid'),
    ('yama', 14176, 'Yama', 2025, 'humanoid'), ('araxxor', 13668, 'Araxxor', 2024, 'beast'),
    ('verzik2', 8372, 'Verzik P2', 2018, 'humanoid'), ('verzik3', 8374, 'Verzik P3', 2018, 'beast'),
    ('branda', 12596, 'Branda (Royal Titans)', 2025, 'humanoid'), ('nex', 11278, 'Nex', 2022, 'humanoid'),
    ('doom', 14707, 'Doom of Mokhaiotl', 2025, 'abomination'), ('phosani', 9416, "Phosani's Nightmare", 2021, 'humanoid'),
    ('whisperer', 12204, 'The Whisperer', 2023, 'abomination'), ('vardorvis', 12223, 'Vardorvis', 2023, 'humanoid'),
    ('duke', 12191, 'Duke Sucellus', 2023, 'abomination'), ('zebak', 11730, 'Zebak', 2022, 'beast'),
    ('akkha', 11790, 'Akkha', 2022, 'humanoid'), ('baba', 11778, 'Ba-Ba', 2022, 'beast'),
    ('leviathan', 12214, 'The Leviathan', 2023, 'beast'), ('tekton', 7541, 'Tekton', 2017, 'humanoid'),
    ('hydra', 8615, 'Alchemical Hydra', 2019, 'drake'), ('kephri', 11719, 'Kephri', 2022, 'beast'),
    ('eldric', 14147, 'Eldric (Royal Titans)', 2025, 'humanoid'), ('tormented', 13599, 'Tormented Demon', 2024, 'beast'),
    ('amox', 13685, 'Amoxliatl', 2024, 'beast'), ('nylo', 8355, 'Nylocas Vasilias', 2018, 'beast'),
]
# our owner-graded builds. grade = ordinal (Rework 0, Clearly below 1, Usable 2, Close 3, Strong 4)
GRADE = {'Rework': 0, 'Clearly below': 1, 'Usable': 2, 'Close': 3, 'Strong': 4}
OURS = {
    'kragox':   dict(label='Kragox', verdict='Strong', sitting='2026-11-30-h', arch='beast',
                     bin=B / 'boss-kragox/kragox-final.bin', scale=(128, 128), size=5, amb=0, con=0,
                     stand=('classic', B / 'boss-kragox/seq_stand', 28270)),
    'hound3':   dict(label='Star Hound 3', verdict='Strong', sitting='2026-11-28-a', arch='beast',
                     bin=B / 'creature-star-hound-3/creature-star-hound-3.bin', scale=(102, 102), size=2, amb=16, con=25,
                     stand=('cache', None, 9091)),
    'watcher4': dict(label='Stone Watcher 4', verdict='Strong', sitting='2026-11-30-a (later Close, 30-e)', arch='beast',
                     bin=B / 'creature-stone-watcher-4/creature-stone-watcher-4.bin', scale=(128, 128), size=3, amb=12, con=22,
                     stand=('cache', None, 10840)),
    'kaelith2': dict(label='Kaelith v2', verdict='Close', sitting='2026-11-30-h', arch='humanoid',
                     bin=B / 'boss-eclipse-archon-b-v2/eclipse-archon-v2-final.bin', scale=(128, 128), size=3, amb=0, con=0,
                     stand=('classic', B / 'boss-eclipse-archon-b-v2/seq_stand', 28260)),
    'kaelith1': dict(label='Kaelith v1 (Arm B)', verdict='Usable', sitting='2026-11-30-g', arch='humanoid',
                     bin=B / 'boss-eclipse-archon-b/eclipse-archon-final.bin', scale=(128, 128), size=3, amb=0, con=0,
                     stand=('classic', B / 'boss-eclipse-archon-b/seq_stand', 28250)),
    'kaelith3': dict(label='Kaelith v3', verdict='Usable', sitting='2026-11-30-i', arch='humanoid',
                     bin=B / 'boss-eclipse-archon-v3/work/fig/export/part-0.bin', scale=(212, 212), size=3, amb=0, con=0,
                     stand=('weighted', B / 'boss-eclipse-archon-v3/work/fig/export/anim_stand.dat',
                            B / 'boss-eclipse-archon-v3/work/fig/export/base_12760.dat')),
    'vaelgor2': dict(label='Vaelgor v2', verdict='Usable', sitting='2026-11-30-j', arch='drake',
                     bin=B / 'val-v6-vaelgor-v2/vaelgor-v2-painted.bin', scale=(128, 128), size=5, amb=0, con=0,
                     stand=('classic', B / 'val-v6-vaelgor-v2/seq_stand', 28560)),
    'watcher1': dict(label='Stone Watcher 1', verdict='Rework', sitting='2026-11-28-b', arch='beast',
                     bin=B / 'creature-stone-watcher/creature-stone-watcher.bin', scale=(128, 128), size=3, amb=15, con=22,
                     stand=('cache', None, 10840)),
    'archonA':  dict(label='Kaelith Arm A', verdict='Clearly below', sitting='2026-11-30-g', arch='humanoid',
                     bin=B / 'boss-eclipse-archon-a/eclipse-archon-final.bin', scale=(128, 128), size=3, amb=0, con=0,
                     stand=('classic', B / 'boss-eclipse-archon-a/seq_stand', 21200)),
    'vaelgor1': dict(label='Vaelgor v1', verdict='Clearly below', sitting='2026-11-30-i', arch='drake',
                     bin=B / 'boss-vaelgor/vaelgor-final.bin', scale=(128, 128), size=5, amb=0, con=0,
                     stand=('classic', B / 'boss-vaelgor/seq_stand', 28280)),
    'kaelith4': dict(label='Kaelith v4', verdict='Clearly below', sitting='2026-11-30-j', arch='humanoid',
                     bin=B / 'val-v7a-kaelith-v4/work/fig/export/part-0.bin', scale=(212, 212), size=3, amb=0, con=0,
                     stand=('weighted', B / 'val-v7a-kaelith-v4/work/fig/export/anim_stand.dat',
                            B / 'val-v7a-kaelith-v4/work/fig/export/base_12770.dat')),
    'vaelgor3': dict(label='Vaelgor v3', verdict='Clearly below', sitting='2026-11-30-k', arch='drake',
                     bin=B / 'w1-proof-vaelgor-v3/vaelgor-v3-painted.bin', scale=(128, 128), size=5, amb=0, con=0,
                     stand=('classic', B / 'w1-proof-vaelgor-v3/seq_stand', 28680)),
    'kaelith5': dict(label='Kaelith v5', verdict='Clearly below', sitting='2026-11-30-k', arch='humanoid',
                     bin=B / 'w1-proof-kaelith-v5/work/fig/export/part-0.bin', scale=(212, 212), size=3, amb=0, con=0,
                     stand=('weighted', B / 'w1-proof-kaelith-v5/work/fig/export/anim_stand.dat',
                            B / 'w1-proof-kaelith-v5/work/fig/export/base_12950.dat')),
    'unsetB':   dict(label='The Unsetting B', verdict='Clearly below', sitting='2026-11-30-f', arch='abomination',
                     cache=str(TF / 'render/boss-unsetting-b-cache/delivery'), npc=29231, stand=('cache', None, 29431)),
}


def subjects():
    out = []
    for k, i, lab, y, a in REAL:
        out.append(dict(key=k, npc=i, label=lab, year=y, arch=a, grp='real', verdict='REAL', grade=None))
    for k, o in OURS.items():
        out.append(dict(key=k, label='OURS ' + o['label'], arch=o['arch'], grp='ours', verdict=o['verdict'],
                        grade=GRADE[o['verdict']], sitting=o['sitting']))
    return out


SUBJ = {s['key']: s for s in subjects()}
REAL_KEYS = [r[0] for r in REAL]
OURS_KEYS = list(OURS)


def npcdef(npc, cache=CACHE):
    tag = hashlib.md5(str(cache).encode()).hexdigest()[:6] if str(cache) != str(CACHE) else ''
    p = DATA / f'npc-{npc}{("-" + tag) if tag else ""}.npcdef.json'
    if p.exists():
        return json.loads(p.read_text())
    with tempfile.TemporaryDirectory(dir=WORK) as t:
        subprocess.run([str(NPC_EXE), str(cache), 'dump', str(npc), t], capture_output=True, text=True, check=True)
        d = {}
        for line in (Path(t) / f'npc-{npc}.npcdef').read_text().splitlines():
            if '=' in line and not line.startswith('#'):
                k, _, v = line.partition('='); d[k.strip()] = v.strip()
    p.write_text(json.dumps(d))
    return d


# ------------------------------------------------------------------------------------------------ posing
def _ours_def(key):
    o = OURS[key]
    d = WORK / 'defs' / key; d.mkdir(parents=True, exist_ok=True)
    f = d / 'rest.def'
    f.write_text('\n'.join([f'name={key}', 'models=' + Path(o['bin']).as_posix(), f'ambient={o["amb"]}',
                            f'contrast={o["con"]}', f'scale={o["scale"][0]},{o["scale"][1]}', f'size={o["size"]}',
                            'zbuffer=1']) + '\n')
    return f


_posed = {}


def posed(key):
    """dict(V (nv,3) float (x,h,z) scaled, Vs stored (pre-scale, y down) int, F, C, PR, A, T, FL, L, drawn, scale, size,
    stand, label, amb, con).  Pose = stand sequence, first displayed pose."""
    if key in _posed:
        return _posed[key]
    s = SUBJ[key]
    if s['grp'] == 'real':
        d = npcdef(s['npc'])
        m = M.load_entry(CACHE, s['npc'], 'w3-' + key)
        sid = int(d.get('stand', -1)); src = None; amb, con = int(d.get('ambient', 0)), int(d.get('contrast', 0))
    else:
        o = OURS[key]
        if 'cache' in o:
            m = M.load_entry(o['cache'], o['npc'], 'w3-' + key); d = npcdef(o['npc'], o['cache'])
            sid = o['stand'][2]; src = None; amb, con = int(d.get('ambient', 0)), int(d.get('contrast', 0))
        else:
            m = M.load_entry(CACHE, None, 'w3-' + key, npcdef=_ours_def(key), refresh=True)
            amb, con = o['amb'], o['con']
            kind = o['stand'][0]
            if kind == 'classic':
                src = M.Loose(o['stand'][1]); sid = o['stand'][2]
            elif kind == 'weighted':
                src = M.Loose(o['stand'][1], o['stand'][2]); sid = -1
            else:
                src = None; sid = o['stand'][2]
    r = None
    if sid is not None and (sid >= 0 or src is not None):
        sq = M.seq_of(m, sid, src)
        r = M.weighted_poses(m, sid, src) if sq['cached_animation'] is not None else M.classic_poses(m, sid, src)
        Vs = np.rint(np.asarray(r['poses'][r['order'][0]], float)).astype(np.int64)
    else:
        Vs = m['V'].copy()
    sc = m['scale']
    V = Vs.astype(float).copy()
    V[:, 0] *= sc[0] / 128; V[:, 2] *= sc[0] / 128; V[:, 1] *= sc[1] / 128
    V[:, 1] *= -1
    out = dict(key=key, V=V, Vs=Vs, Vrest=m['V'], F=m['F'], C=m['C'], T=m['T'], A=m['A'], FL=m['FL'], L=m['L'],
               drawn=m['drawn'], form=(m['T'] < 2) & (m['A'] == 0), scale=sc, size=m['size'], stand=sid, amb=amb, con=con, label=s['label'],
               weighted=m['weighted'], posed_ok=r is not None)
    _posed[key] = out
    return out


# ------------------------------------------------------------------------------------------------ rendering
def static_def(key, colours=None, tag='stand'):
    """the stand pose as a static model (+ def) for asset_npc.  colours: optional per-face HSL16 override."""
    p = posed(key)
    d = WORK / 'static' / key; d.mkdir(parents=True, exist_ok=True)
    nf = len(p['F'])
    F = p['F']
    keep = np.ones(nf, bool)
    g = dict(vertices=[list(map(int, v)) for v in p['Vs']], faces=[tuple(map(int, f)) for f in F],
             colors=[int(c) & 0xffff for c in (p['C'] if colours is None else colours)], priority=0)
    mtxt = sorted((WORK / 'merged').glob(f'w3-{key}.txt'))
    pri, rt, al = _face_cols(mtxt[0]) if mtxt else (None, None, None)
    if pri is not None:
        g['priorities'] = [min(int(x), 11) for x in pri]
    rtypes = [1 if int(t) == 1 else 0 for t in p['T']]
    hidden = [int(t) >= 2 for t in p['T']]
    alpha = [int(a) for a in p['A']]
    for i, h in enumerate(hidden):
        if h: alpha[i] = 255
    if any(rtypes): g['render_types'] = rtypes
    if any(alpha): g['alpha'] = alpha
    (d / f'{tag}.bin').write_bytes(native_codec.model(g))
    f = d / f'{tag}.def'
    sc = p['scale']
    f.write_text('\n'.join([f'name={key}', 'models=' + (d / f'{tag}.bin').as_posix(), f'ambient={p["amb"]}',
                            f'contrast={p["con"]}', f'scale={sc[0]},{sc[1]}', 'zbuffer=1']) + '\n')
    return f


def _face_cols(txt):
    pri, rt, al = [], [], []
    for line in Path(txt).read_text().splitlines():
        q = line.split()
        if q and q[0] == 'f':
            pri.append(int(q[5])); rt.append(int(q[6])); al.append(int(q[8]))
    return pri, rt, al


# our builds drawn by the client's own NPC path (stand frame 0, lit in rest pose as the client does): classic rigs from
# this track's packed cache (pack_cache.py audit), weighted rigs from their own proof caches (read only)
CLIENT = {
    'kaelith5': (str(B / 'w1-proof-kaelith-v5/work/fig/cache-kaelith'), 16650, 21550),
    'kaelith4': (str(B / 'val-v7a-kaelith-v4/work/fig/cache-final'), 16460, 21260),
    'kaelith3': (str(B / 'boss-eclipse-archon-v3/work/fig/cache-final'), 16450, 21250),
    'unsetB': (str(TF / 'render/boss-unsetting-b-cache/delivery'), 29231, 29431),
}
_ids = DATA / 'npc-ids.json'
if _ids.exists():
    for _k, _v in json.loads(_ids.read_text()).get('audit', {}).items():
        CLIENT.setdefault(_k, (_v['cache'], _v['npc'], _v['stand']))


def entry(key, colours=None, tag='stand'):
    """(entry string, row, cache) for draw().  colours given -> the posed static path (false-colour masks etc.)."""
    s = SUBJ[key]
    if colours is None:
        if s['grp'] == 'real':
            d = npcdef(s['npc'])
            st = int(d.get('stand', -1))
            return f'npc:{s["npc"]}', (f'seq:{st}:0' if st >= 0 else 'bind'), CACHE
        if key in CLIENT:
            c, n, st = CLIENT[key]
            return f'npc:{n}', f'seq:{st}:0', c
    return 'def:' + static_def(key, colours, tag).as_posix(), 'bind', CACHE


def draw_raw(entries, rows, yaw=1700, pitch=128, zoom=900, cell=(400, 400), cache=CACHE, extra=('aim=own',)):
    with tempfile.TemporaryDirectory(dir=WORK) as t:
        out = Path(t) / 'o.bmp'
        args = [str(NPC_EXE), str(cache), 'draw', str(out), f'zoom={zoom}', f'yaw={yaw}', f'pitch={pitch}',
                f'cell={cell[0]}x{cell[1]}', 'rows=' + ','.join(rows), *extra, *entries]
        r = subprocess.run(args, capture_output=True, text=True)
        if r.returncode or 'NOT APPLIED' in r.stdout:
            raise RuntimeError('asset_npc failed\n' + ' '.join(args) + '\n' + r.stdout[-2000:] + r.stderr[-2000:])
        im = Image.open(out).convert('RGB'); im.load()
    W, H = cell
    return [[im.crop((k * W, j * H, (k + 1) * W, (j + 1) * H)) for j in range(len(rows))] for k in range(len(entries))]


def draw(key, yaw=1700, pitch=128, zoom=900, cell=(400, 400), colours=None, tag='stand'):
    e, row, c = entry(key, colours, tag)
    return draw_raw([e], [row], yaw, pitch, zoom, cell, cache=c)[0][0]


def mask_of(im, bg=BG):
    a = np.asarray(im).astype(int)
    return np.abs(a - np.array(bg)).sum(2) > 0


def bbox(im, bg=BG):
    m = mask_of(im, bg)
    ys, xs = np.nonzero(m)
    if not len(xs): return None
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]


def fit_zoom(key, yaw, pitch, cell=(600, 600), frac=0.86, z0=900, colours=None, tag='stand'):
    """zoom so the drawn box's larger side fills `frac` of the cell (size ~ 1/zoom). High resolution = small zoom."""
    z = z0
    for _ in range(8):
        im = draw(key, yaw, pitch, z, cell, colours, tag)
        b = bbox(im)
        if b is None: return z
        w, h = b[2] - b[0], b[3] - b[1]
        clipped = b[0] <= 0 or b[1] <= 0 or b[2] >= cell[0] or b[3] >= cell[1]
        if clipped:
            z = int(z * 1.6); continue
        r = max(w / cell[0], h / cell[1])
        if abs(r - frac) < 0.03: break
        z = max(20, int(z * r / frac))
    return z


def hsl_rgb(c):
    return tuple(int(round(255 * (max(v, 0.0) ** 0.8))) for v in OC.hsl_to_rgb(int(c)))


def jdump(path, obj):
    Path(path).write_text(json.dumps(obj, indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o)),
                          encoding='utf-8')


def font(n, bold=False):
    from PIL import ImageFont
    return ImageFont.truetype(_AP.fix('<FONT_DIR>/') + ('segoeuib.ttf' if bold else 'segoeui.ttf'), n)


# ------------------------------------------------------------------------------------------------ heads
# head spheres placed by eye on work/grid-*.png (front x | height | side z as fractions of the opaque posed bbox,
# radius as a fraction of height).  Real bosses with hand-written region rules (research-boss-anatomy/regions.json,
# read only, via bmlib.regions_of) use those instead.
HEAD_SPHERE = {
    'kragox': (0.5, 0.45, 0.20, 0.16), 'hound3': (0.5, 0.75, 0.10, 0.22), 'watcher1': (0.5, 0.88, 0.35, 0.09),
    'watcher4': (0.5, 0.84, 0.40, 0.11), 'kaelith1': (0.62, 0.84, 0.56, 0.09), 'kaelith2': (0.62, 0.84, 0.56, 0.09),
    'kaelith3': (0.30, 0.82, 0.50, 0.09), 'kaelith4': (0.30, 0.82, 0.55, 0.09), 'kaelith5': (0.30, 0.84, 0.55, 0.09),
    'archonA': (0.45, 0.85, 0.50, 0.09), 'vaelgor1': (0.5, 0.65, 0.10, 0.18), 'vaelgor2': (0.5, 0.60, 0.08, 0.20),
    'vaelgor3': (0.5, 0.75, 0.10, 0.18), 'tekton': (0.5, 0.88, 0.55, 0.07), 'whisperer': (0.5, 0.93, 0.35, 0.05),
    'verzik2': (0.5, 0.60, 0.55, 0.08), 'zebak': (0.45, 0.80, 0.10, 0.15), 'baba': (0.47, 0.85, 0.15, 0.12),
    'leviathan': (0.5, 0.75, 0.20, 0.13),
}
REGION_KEY = {'branda': 'branda', 'sol': 'sol', 'nex': 'nex', 'phosani': 'nightmare', 'vardorvis': 'vardorvis',
              'akkha': 'akkha', 'araxxor': 'araxxor', 'yama': 'yama', 'doom': 'doom', 'vorkath': 'vorkath'}


def head_mask(key):
    """(nv,) bool head vertices, method string; None when not placed."""
    p = posed(key)
    if key in REGION_KEY:
        s = SUBJ[key]; d = npcdef(s['npc'])
        k2 = 'w3-' + key
        if k2 not in M.SUBJECTS:
            M._s(k2, s['npc'], s['label'], 'w3', [('stand', int(d.get('stand', -1)), 'stand')])
            M.SUBJECTS[k2]['regions_key'] = REGION_KEY[key]
        reg, how = M.regions_of(k2)
        return np.array([r == 'head' for r in reg]), 'regions.json:' + REGION_KEY[key]
    if key in HEAD_SPHERE:
        fx, fh, fz, fr = HEAD_SPHERE[key]
        V = p['V']; used = np.unique(p['F'][p['form']]); U = V[used]
        lo, hi = U.min(0), U.max(0)
        c = np.array([lo[0] + fx * (hi[0] - lo[0]), lo[1] + fh * (hi[1] - lo[1]), lo[2] + fz * (hi[2] - lo[2])])
        r = fr * (hi[1] - lo[1])
        return np.linalg.norm(V - c, axis=1) <= r, 'sphere %s' % (HEAD_SPHERE[key],)
    return None, None


def draw_fit(key, yaw, pitch, target=480, out=560, colours=None, tag='stand', entry_override=None, cache=None):
    """native render where the object's larger side is `target` px, cropped (never resampled) to an out x out canvas
    centred on its box.  Probe at a wide zoom, then one render on a cell big enough for the aim offset."""
    def rd(z, cell):
        if entry_override:
            return draw_raw([entry_override[0]], [entry_override[1]], yaw, pitch, z, (cell, cell), cache=cache or CACHE)[0][0]
        return draw(key, yaw, pitch, z, (cell, cell), colours, tag)
    z, cell = 3000, 700
    for _ in range(12):
        im = rd(z, cell); b = bbox(im)
        if b is None or max(b[2] - b[0], b[3] - b[1]) <= 20:
            z = max(int(z / 1.8), 10); continue                       # too small (or empty): come closer
        if b[0] > 0 and b[1] > 0 and b[2] < cell and b[3] < cell: break
        z = int(z * 1.8)                                              # clipped: move away
    for _ in range(3):
        size = max(b[2] - b[0], b[3] - b[1]); k = size / target
        z2 = max(int(z * k), 10)
        cx, cy = (b[0] + b[2]) / 2 - cell / 2, (b[1] + b[3]) / 2 - cell / 2
        need = int(2 * (max(abs(cx), abs(cy)) / k) + target * 1.8 + 60)
        cell2 = max(out, need + need % 2)
        im = rd(z2, cell2); b = bbox(im); z, cell = z2, cell2
        if abs(max(b[2] - b[0], b[3] - b[1]) - target) <= 0.04 * target: break
    mx, my = (b[0] + b[2]) // 2, (b[1] + b[3]) // 2
    can = Image.new('RGB', (out, out), BG)
    x0, y0 = mx - out // 2, my - out // 2                     # paste only the part inside the rendered cell
    sx0, sy0 = max(x0, 0), max(y0, 0); sx1, sy1 = min(x0 + out, im.width), min(y0 + out, im.height)
    can.paste(im.crop((sx0, sy0, sx1, sy1)), (sx0 - x0, sy0 - y0))
    return can, z2
