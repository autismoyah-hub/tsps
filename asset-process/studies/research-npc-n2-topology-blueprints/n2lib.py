"""n2lib.py: shared helpers for research track N2 (Jagex boss anatomical and polygon-level topology blueprints).

STATUS: every rule, threshold and blueprint derived with this module is UNTESTED until the owner judges an asset built
from it.  Private: everything computed here is revision-239-cache-derived and stays on this machine.

Run with  <PYTHON> -I -B  from this folder.

What it reuses (READ ONLY, work/data paths redirected into this folder):
  research-w3a-npc-anatomy-sculpt/w3lib.py      subject posing (stand frame 0, the client's own deformers), client draws
  research-w3a-npc-anatomy-sculpt/npc_form_audit construction / fold / silhouette / head metrics
  research-boss-motion/bmlib.py                  assembled rest mesh (asset_bone merged), classic + weighted posing
What it adds:
  SUBJECTS     the three boss families of the N2 brief (+ our own graded builds as contrast)
  parts(key)   atomic parts: classic vertex label, or the heaviest bone of a weighted vertex
  frame(key)   normalised body frame: f (0 tail/back .. 1 snout/front), hn (0 ground .. 1 top), xn (-1 .. 1 across)
  regions(key) the hand-written region map of this track (regions_n2.json, rules on part centroids, checked on the
               part maps in work/partmaps/ and the region maps on the boards)
"""
import json, math, sys, hashlib, colorsys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
B = TF / 'builds'
WORK = HERE / 'work'; WORK.mkdir(exist_ok=True)
DATA = HERE / 'data'; DATA.mkdir(exist_ok=True)
RENDER = TF / 'render/research-npc-n2-topology-blueprints'; RENDER.mkdir(parents=True, exist_ok=True)
W3 = B / 'research-w3a-npc-anatomy-sculpt'
sys.dont_write_bytecode = True
sys.path[:0] = [str(W3)]
import w3lib as W            # noqa: E402  read-only: posing + client draw
import npc_form_audit as FA  # noqa: E402  read-only: metrics
M = W.M
# redirect every write of the imported modules into this folder
W.WORK = WORK; W.DATA = DATA; M.WORK = WORK; M.DATA = DATA
W.RENDER = RENDER
CACHE = W.CACHE
BG = W.BG

# ------------------------------------------------------------------------------------------------ subjects
# fam: 'dragon' (board 1, Pitch B Ignithrax), 'monster' (board 2, Pitch C Charybdon), 'humanoid' (board 3, Pitch A)
# src: 'npc' = a cache NPC posed in its own stand frame 0; 'loc' = the Great Olm head object (a loc: drawn through the
#      NPC harness as a def of the same model list and the object's own stand sequence); 'ours' = our graded build.
SUBJECTS = {
    # ---- dragons
    'vorkath':   dict(fam='dragon', src='npc', npc=8061, label='Vorkath', year=2018),
    'galvek':    dict(fam='dragon', src='npc', npc=8095, label='Galvek', year=2018),
    'olm':       dict(fam='dragon', src='loc', npc=None, label='Great Olm (head)', year=2017,
                      models='cache:32523|cache:32522', stand=7336),
    'huey':      dict(fam='dragon', src='npc', npc=14009, label='The Hueycoatl (head)', year=2024),
    'kbd':       dict(fam='dragon', src='npc', npc=239, label='King Black Dragon', year=2001),
    'adamant':   dict(fam='dragon', src='npc', npc=8030, label='Adamant dragon', year=2018),
    'rune':      dict(fam='dragon', src='npc', npc=8031, label='Rune dragon', year=2018),
    'vaelgor3':  dict(fam='dragon', src='ours', label='OURS Vaelgor v3', verdict='Clearly below'),
    # ---- heavy monstrous bosses
    'tekton':    dict(fam='monster', src='npc', npc=7541, label='Tekton', year=2017),
    'yama':      dict(fam='monster', src='npc', npc=14176, label='Yama', year=2025),
    'kragox':    dict(fam='monster', src='ours', label='OURS Kragox', verdict='Strong'),
    'araxxor':   dict(fam='monster', src='npc', npc=13668, label='Araxxor', year=2024),
    'baba':      dict(fam='monster', src='npc', npc=11778, label='Ba-Ba', year=2022),
    'duke':      dict(fam='monster', src='npc', npc=12191, label='Duke Sucellus', year=2023),
    'leviathan': dict(fam='monster', src='npc', npc=12214, label='The Leviathan', year=2023),
    # ---- armoured humanoid bosses
    'sol':       dict(fam='humanoid', src='npc', npc=12821, label='Sol Heredit', year=2024),
    'vardorvis': dict(fam='humanoid', src='npc', npc=12223, label='Vardorvis', year=2023),
    'verzik2':   dict(fam='humanoid', src='npc', npc=8372, label='Verzik P2', year=2018),
    'nex':       dict(fam='humanoid', src='npc', npc=11278, label='Nex', year=2022),
    'branda':    dict(fam='humanoid', src='npc', npc=12596, label='Branda', year=2025),
    'akkha':     dict(fam='humanoid', src='npc', npc=11790, label='Akkha', year=2022),
    'kaelith5':  dict(fam='humanoid', src='ours', label='OURS Kaelith v5', verdict='Clearly below'),
}
FAMS = {f: [k for k, s in SUBJECTS.items() if s['fam'] == f] for f in ('dragon', 'monster', 'humanoid')}
REAL = [k for k, s in SUBJECTS.items() if s['src'] != 'ours']


def _register():
    """make w3lib aware of the subjects it does not list (read-only module; registry extended in memory only)."""
    for k, s in SUBJECTS.items():
        if k in W.SUBJ:
            continue
        if s['src'] == 'npc':
            W.SUBJ[k] = dict(key=k, npc=s['npc'], label=s['label'], year=s['year'], arch=s['fam'], grp='real',
                             verdict='REAL', grade=None)
        elif s['src'] == 'loc':
            W.OURS[k] = dict(label=s['label'], verdict='REAL', sitting='-', arch='drake', bin=s['models'],
                             scale=(128, 128), size=5, amb=0, con=0, stand=('cache', None, s['stand']))
            W.SUBJ[k] = dict(key=k, label=s['label'], arch='drake', grp='ours', verdict='REAL', grade=None)


_register()


def posed(key):
    return W.posed(key)


def entry(key, colours=None, tag='stand'):
    return W.entry(key, colours, tag)


# ------------------------------------------------------------------------------------------------ parts / frame
def parts(key):
    """(nv,) int part id per vertex: classic vertex label, or heaviest bone (weighted)."""
    p = posed(key)
    m = M._meshes.get(key)
    txt = WORK / 'merged' / f'w3-{key}.txt'
    Wt = []
    for line in txt.read_text().splitlines():
        q = line.split()
        if q and q[0] == 'v':
            n = int(q[5]) if len(q) > 5 else 0
            Wt.append([(int(q[6 + 2 * j]), int(q[7 + 2 * j])) for j in range(n)])
    if p['weighted']:
        return np.array([max(w, key=lambda t: t[1])[0] if w else -1 for w in Wt], int)
    return np.asarray(p['L'], int).copy()


def form_faces(key):
    """faces that read as body: drawn, not translucent (alpha 0 or near-opaque body paint 1..29)."""
    p = posed(key)
    A = np.asarray(p['A']); T = np.asarray(p['T'])
    return (T < 2) & ((A == 0) | ((A >= 1) & (A <= 29)))


FORWARD = {}   # key -> +1 when the model faces +z (default: OSRS models face -z)


def frame(key):
    """dict(V, f, hn, xn, H, L, W): normalised body coordinates of every vertex over the opaque form."""
    p = posed(key)
    V = np.asarray(p['V'], float)
    ff = form_faces(key)
    used = np.unique(p['F'][ff])
    U = V[used]
    lo, hi = U.min(0), U.max(0)
    s = FORWARD.get(key, -1)
    f = (V[:, 2] - lo[2]) / max(hi[2] - lo[2], 1e-9)
    if s < 0: f = 1 - f                                   # 1 = front (most -z)
    hn = (V[:, 1] - lo[1]) / max(hi[1] - lo[1], 1e-9)
    cx = (lo[0] + hi[0]) / 2
    xn = (V[:, 0] - cx) / max((hi[0] - lo[0]) / 2, 1e-9)
    return dict(V=V, f=f, hn=hn, xn=xn, H=float(hi[1] - lo[1]), L=float(hi[2] - lo[2]), W=float(hi[0] - lo[0]),
                lo=lo, hi=hi, used=used)


def part_table(key):
    p = posed(key); fr = frame(key); pid = parts(key)
    F = p['F']; ff = form_faces(key)
    fp = pid[F[:, 0]]
    rows = []
    for q in sorted(set(pid.tolist())):
        sel = pid == q
        nf = int(((fp == q) & ff).sum())
        c = fr['V'][sel].mean(0)
        rows.append(dict(part=int(q), nv=int(sel.sum()), nf=nf, x=float(c[0]), h=float(c[1]), z=float(c[2]), ax=float(abs(c[0])),
                         f=float(fr['f'][sel].mean()), hn=float(fr['hn'][sel].mean()),
                         xn=float(fr['xn'][sel].mean()), axn=float(np.abs(fr['xn'][sel]).mean()),
                         f_lo=float(fr['f'][sel].min()), f_hi=float(fr['f'][sel].max()),
                         h_lo=float(fr['hn'][sel].min()), h_hi=float(fr['hn'][sel].max())))
    return rows


# ------------------------------------------------------------------------------------------------ regions
RULES_FILE = HERE / 'regions_n2.json'
REGION_ORDER = {
    'dragon': ['skull', 'jaw', 'horns', 'neck', 'torso', 'foreleg', 'hindleg', 'wing', 'tail', 'other'],
    'monster': ['head', 'jaw', 'torso', 'shoulder', 'arm', 'fist', 'leg', 'carapace', 'tail', 'other'],
    'humanoid': ['head', 'torso', 'pauldron', 'arm', 'hand', 'leg', 'weapon', 'cape', 'wing', 'other'],
}
REGION_COL = {
    'skull': (235, 70, 60), 'head': (235, 70, 60), 'jaw': (255, 150, 40), 'horns': (255, 235, 70),
    'neck': (150, 90, 230), 'torso': (60, 150, 235), 'shoulder': (120, 220, 255), 'pauldron': (120, 220, 255),
    'foreleg': (70, 200, 110), 'arm': (70, 200, 110), 'hand': (190, 240, 90), 'fist': (190, 240, 90),
    'hindleg': (20, 130, 80), 'leg': (20, 130, 80), 'wing': (230, 110, 200), 'tail': (150, 120, 90),
    'carapace': (230, 110, 200), 'weapon': (250, 250, 250), 'cape': (150, 120, 90), 'other': (90, 90, 90),
}


_parents = {}


def bone_parents(key):
    """parent bone per bone of a weighted subject's stand skeleton (bmlib's float64 port of skeletal.rs)."""
    if key in _parents: return _parents[key]
    p = posed(key)
    s = SUBJECTS[key]
    if not p['weighted']: return None
    if s['src'] == 'npc':
        m = M.load_entry(CACHE, s['npc'], 'w3-' + key); sid = int(W.npcdef(s['npc']).get('stand', -1)); src = None
    else:
        o = W.OURS[key]; m = M.load_entry(CACHE, None, 'w3-' + key, npcdef=W._ours_def(key))
        src = M.Loose(o['stand'][1], o['stand'][2]); sid = -1
    r = M.weighted_poses(m, sid, src)
    _parents[key] = list(r['skeleton'].parent)
    return _parents[key]


def subtree(key, root):
    par = bone_parents(key)
    out, st = set(), [root]
    while st:
        i = st.pop(); out.add(i); st.extend(j for j, q in enumerate(par) if q == i)
    return out


def _match(spec, row, key=None):
    if isinstance(spec, str) and spec.startswith('subtree:'):
        return row['part'] in subtree(key, int(spec.split(':')[1]))
    if isinstance(spec, list):
        return row['part'] in spec
    if isinstance(spec, str) and spec.startswith('expr:'):
        env = dict(row); env['p'] = row['part']
        return bool(eval(spec[5:], {'abs': abs}, env))
    out = False
    import re
    for part in str(spec).split(','):
        m = re.fullmatch(r'\s*(-?\d+)\s*(?:-\s*(-?\d+))?\s*', part)
        a = int(m.group(1)); b = int(m.group(2)) if m.group(2) is not None else a
        if a <= row['part'] <= b: out = True
    return out


def regions(key):
    """(nv,) object region per vertex, (nf,) region per face (majority of its vertices; ties -> first vertex)."""
    rules = json.loads(RULES_FILE.read_text())
    s = SUBJECTS[key]
    rr = rules.get(key)
    if rr is None:
        raise KeyError(f'no region rules for {key} in regions_n2.json')
    rows = part_table(key)
    pid = parts(key)
    reg = {}
    for row in rows:
        r = rr.get('default', 'torso')
        for name, spec in rr['rules']:
            if _match(spec, row, key): r = name; break
        reg[row['part']] = r
    vr = np.array([reg[int(q)] for q in pid], dtype=object)
    F = posed(key)['F']
    a, b, c = vr[F[:, 0]], vr[F[:, 1]], vr[F[:, 2]]
    fr = np.where(b == c, b, a)
    fr = np.where(a == b, a, fr)
    return vr, fr


# ------------------------------------------------------------------------------------------------ orthographic maps
def part_colours(ids, seed=7):
    out = {}
    for i, q in enumerate(sorted(set(int(x) for x in ids))):
        h = ((q * 0.61803398875) + seed * 0.1) % 1.0
        r, g, b = colorsys.hsv_to_rgb(h, 0.55 + 0.4 * ((q * 7) % 3) / 2, 0.65 + 0.35 * ((q * 13) % 2))
        out[q] = (int(r * 255), int(g * 255), int(b * 255))
    return out


VIEW_DEG = {'side': (90.0, 0.0), 'front': (0.0, 0.0), 'top': (0.0, 90.0), 'q34': (-45.0, 20.0),
            'side_r': (-90.0, 0.0), 'back': (180.0, 0.0)}


def view_box(U, v):
    P = U @ FA.rot(*v).T
    return (P[:, 0].min(), -P[:, 1].max(), P[:, 0].max(), -P[:, 1].min())


def ortho_map(V, F, face_rgb, view, cell=520, labels=None, shade=True, box=None):
    """orthographic z-buffered map (own rasteriser from npc_form_audit, front looks at the -z face), each face its own
    colour, lambert-shaded; labels: {text: (nv,) bool vertex mask} drawn at the mean of their visible pixels."""
    v = VIEW_DEG[view] if isinstance(view, str) else view
    if box is None:
        box = view_box(V[np.unique(F)], v)
    fid, s = FA.zraster(V, F, v, cell, box=box)
    _, _, _, n, _ = FA.tri_geom(V, F)
    nn = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    R = FA.rot(*v)
    nv = nn @ R.T
    lam = np.clip(0.35 + 0.65 * np.abs(nv[:, 2]), 0, 1) if shade else np.ones(len(F))
    rgb = np.asarray(face_rgb, float)
    img = np.zeros((cell, cell, 3), np.uint8); img[:] = (20, 20, 24)
    m = fid >= 0
    img[m] = np.clip(rgb[fid[m]] * lam[fid[m], None], 0, 255).astype(np.uint8)
    im = Image.fromarray(img)
    if labels:
        d = ImageDraw.Draw(im)
        from boardkit import font
        f = font(11)
        for txt, fmask in labels.items():
            sel = m & fmask[np.maximum(fid, 0)]
            if sel.sum() < 6: continue
            ys, xs = np.nonzero(sel)
            x, y = int(np.median(xs)), int(np.median(ys))
            d.text((x - 6, y - 6), str(txt), fill=(255, 255, 255), font=f, stroke_width=2, stroke_fill=(0, 0, 0))
    return im, fid


def jdump(path, obj):
    Path(path).write_text(json.dumps(obj, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else (
        o.tolist() if hasattr(o, 'tolist') else str(o))), encoding='utf-8')
