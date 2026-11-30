"""research-boss-anatomy shared library. Private to this machine (cache-derived).

Everything is read from the revision 239 cache through the client's own harness:
  asset_bone.exe CACHE merged ENTRY OUT.txt   the assembled rest (classic) / bind (weighted) mesh exactly as
                                              npc_model::mesh builds it: models combined, recolours applied,
                                              vertex labels AND bone weights per vertex.
Bases are decoded with research-bosses/bonecodec.py (proven byte-identical on all 2,673 bases).
Coordinates are the cache's: x across, y DOWN, z along the body. Nothing outside this folder is written.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, pathlib, json, subprocess, collections, math, hashlib
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
B = HERE.parent
sys.path[:0] = [str(B / 'research-bosses'), str(B / 'research-npc'), str(B / 'research-creatures'), _AP.fix(r'<ROOT>\author-pack\tools')]
import bonecodec, gamecol
DATA = HERE / 'data'; DATA.mkdir(exist_ok=True)
RENDER = pathlib.Path(_AP.fix(r'<ROOT>\render\research-boss-anatomy-boards'))
BONE_EXE = _AP.fix(r'<CLIENT_BIN>\asset_bone.exe')
NPC_EXE = _AP.fix(r'<CLIENT_BIN>\asset_npc.exe')
CACHE = _AP.fix(r'<OSRS_CACHE_239>')
TABLE = gamecol.table()
BG = np.array([0x30, 0x2b, 0x25], np.uint8)

# The ten bosses of the brief (+ Vorkath as the classic beast control). Family A = Track 1, B = Track 2.
BOSSES = {
    'branda':    dict(npc=12596, fam='A', name='Branda the Fire Queen'),
    'sol':       dict(npc=12821, fam='A', name='Sol Heredit'),
    'nex':       dict(npc=11278, fam='A', name='Nex'),
    'nightmare': dict(npc=9425,  fam='A', name='The Nightmare'),
    'vardorvis': dict(npc=12223, fam='A', name='Vardorvis'),
    'akkha':     dict(npc=11789, fam='A', name='Akkha'),
    'araxxor':   dict(npc=13668, fam='B', name='Araxxor'),
    'yama':      dict(npc=14176, fam='B', name='Yama'),
    'doom':      dict(npc=14707, fam='B', name='Doom of Mokhaiotl'),
    'maggot':    dict(npc=15742, fam='B', name='Maggot King'),
    'vorkath':   dict(npc=8061,  fam='B', name='Vorkath'),
}
# Our own builds the owner judged (for question 2's contrast). JSON definitions next to their models.
OURS = {
    'wg3':      dict(path=B / 'boss-warden-general-3' / 'boss-warden-general-3.json', name='Warden-General III', verdict='not graded alone; IV preferred'),
    'wg4':      dict(path=B / 'boss-warden-general-4' / 'boss-warden-general-4.json', name='Warden-General IV', verdict='Close'),
    'watcher4': dict(path=B / 'creature-stone-watcher-4' / 'creature-stone-watcher-4.json', name='Stone Watcher IV', verdict='Close'),
    'unset_a':  dict(path=B / 'boss-unsetting-a' / 'submission.json', name='Unsetting A', verdict='Clearly below'),
    'unset_b':  dict(path=B / 'boss-unsetting-b' / 'submission.json', name='Unsetting B', verdict='Clearly below'),
}
REGIONS = ['head', 'torso', 'arms', 'legs', 'props', 'vfx', 'ground']
REGION_NAME = dict(head='head / crown / face / jaw', torso='torso / chest / carapace / abdomen', arms='arms / wings / claws / fore-limbs',
                   legs='legs / lower body / tail', props='weapon / shield / props / armour shells', vfx='translucent VFX / flares / veils',
                   ground='ground decal / pool')
REGION_RGB = dict(head=(235, 75, 70), torso=(70, 140, 235), arms=(70, 200, 110), legs=(235, 200, 60), props=(200, 90, 220),
                  vfx=(90, 225, 230), ground=(150, 150, 150), none=(60, 60, 60))

def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode: raise SystemExit('FAILED: ' + ' '.join(str(c) for c in cmd) + '\n' + r.stdout[-2000:] + r.stderr[-2000:])
    return r.stdout

def entry_of(key):
    if key in BOSSES: return f"npc:{BOSSES[key]['npc']}"
    import npc as npcmod
    d = DATA / 'defs'; d.mkdir(exist_ok=True)
    return 'def:' + str(npcmod.to_npcdef(pathlib.Path(OURS[key]['path']), d))

def load(key, refresh=False):
    """Assembled mesh: V (n,3) float, L labels, W [[(bone, weight)]], F, C colours, P, T render types, D depth, A alpha, FL face labels."""
    out = DATA / 'merged' / f'{key}.txt'; out.parent.mkdir(exist_ok=True)
    if refresh or not out.exists(): run([BONE_EXE, CACHE, 'merged', entry_of(key), out])
    V, L, W, F, C, P, T, D, Al, FL = [], [], [], [], [], [], [], [], [], []
    head = ''
    for line in out.read_text().splitlines():
        p = line.split()
        if not p: continue
        if p[0] == '#': head = line; continue
        if p[0] == 'v':
            V.append((int(p[1]), int(p[2]), int(p[3]))); L.append(int(p[4])); n = int(p[5]) if len(p) > 5 else 0
            W.append([(int(p[6 + 2 * k]), int(p[7 + 2 * k])) for k in range(n)])
        elif p[0] == 'f':
            F.append((int(p[1]), int(p[2]), int(p[3]))); C.append(int(p[4])); P.append(int(p[5])); T.append(int(p[6])); D.append(int(p[7])); Al.append(int(p[8])); FL.append(int(p[9]))
    m = dict(V=np.array(V, float).reshape(-1, 3), L=np.array(L, int), W=W, F=np.array(F, int).reshape(-1, 3), C=np.array(C, int), P=np.array(P, int),
             T=np.array(T, int), D=np.array(D, int), A=np.array(Al, int), FL=np.array(FL, int), head=head, key=key)
    m['weighted'] = any(len(w) for w in W)
    return m

def hsl(c): return (int(c) >> 10) & 63, (int(c) >> 7) & 7, int(c) & 127
def rgb(c): return tuple(int(x) for x in TABLE[int(c)])

def face_geometry(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    n = np.cross(b - a, c - a); area = np.linalg.norm(n, axis=1) / 2
    unit = n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    return area, unit, (a + b + c) / 3

def classes(m):
    """drawn: not undrawn (alpha 255) and render type < 2; trans: drawn with ordinary alpha 1..253; special: alpha 254."""
    drawn = (m['A'] != 255) & (m['T'] < 2)
    trans = drawn & (m['A'] > 0) & (m['A'] < 254)
    special = drawn & (m['A'] == 254)
    return drawn, trans, special

# ------------------------------------------------------------------ parts: label (classic) or heaviest bone (weighted)
def vertex_parts(m):
    if m['weighted']:
        return np.array([max(w, key=lambda t: t[1])[0] if w else -1 for w in m['W']], int)
    return m['L'].copy()

def face_parts(m, vp=None):
    vp = vertex_parts(m) if vp is None else vp
    fp = vp[m['F']]
    out = fp[:, 0].copy()
    two = (fp[:, 1] == fp[:, 2]); out[two] = fp[two, 1]       # majority of three
    return out

def base_id(key):
    if key not in BOSSES: return None
    bj = json.loads((B / 'research-bosses' / 'data' / 'bosses.json').read_text())
    return bj[str(BOSSES[key]['npc'])]['skeleton']

def boss_def(key):
    bj = json.loads((B / 'research-bosses' / 'data' / 'bosses.json').read_text())
    return bj[str(BOSSES[key]['npc'])]

def bones(key):
    """Weighted bases: per bone parent and REST position in model coordinates (y down), from the global rest matrix."""
    bid = base_id(key)
    import bonelib
    b = bonecodec.decode_base(bonelib.base_bytes(bid))
    n = len(b['bones'])
    loc = [np.array(bb['matrices'][0], float).reshape(4, 4).T for bb in b['bones']]   # column-major -> row-major
    glob = [None] * n
    def g(i):
        if glob[i] is None:
            p = b['bones'][i]['parent']
            glob[i] = loc[i] if p < 0 else g(p) @ loc[i]
        return glob[i]
    pos = np.array([g(i)[:3, 3] for i in range(n)]) * np.array([1, -1, -1])     # skinning flips y, z
    parent = [bb['parent'] for bb in b['bones']]
    return dict(parent=parent, pos=pos, n=n, base=b)

def subtree(parent, root):
    kids = collections.defaultdict(list)
    for i, p in enumerate(parent): kids[p].append(i)
    out, st = [], [root]
    while st:
        i = st.pop(); out.append(i); st.extend(kids[i])
    return out

# ------------------------------------------------------------------ a small orthographic painter (no lighting model of the client)
VIEWS = dict(front=((0, 1), 2), side=((2, 1), 0), top=((0, 2), 1), back=((0, 1), 2))
def ortho(V, F, face_rgb, view='front', px=2.0, lo=None, hi=None, pad=8, shade=True, flip=False):
    """Painter's-algorithm orthographic picture. front: x across, height up, looking along +z (nearest = smallest z);
    side: z across. Returns (image, (lo, hi, px)). Faces lit by a fixed head-light for shape only."""
    import cv2
    (ax, ay), az = VIEWS[view]
    lo = V.min(0) if lo is None else lo; hi = V.max(0) if hi is None else hi
    w = int((hi[ax] - lo[ax]) * px) + 2 * pad; h = int((hi[ay] - lo[ay]) * px) + 2 * pad
    im = np.zeros((h, w, 3), np.uint8); im[:] = BG
    area, unit, cen = face_geometry(V, F)
    depth = cen[:, az]
    sgn = -1 if (view == 'back') != flip else 1
    order = np.argsort(-sgn * depth)          # far first
    xs = (V[:, ax] - lo[ax]) * px + pad
    if view == 'back': xs = w - xs
    ys = (V[:, ay] - lo[ay]) * px + pad
    pts = np.stack([xs, ys], 1)
    vdir = np.zeros(3); vdir[az] = -sgn
    for i in order:
        c = np.array(face_rgb[i], float)
        if shade:
            k = abs(float(unit[i] @ vdir)); c = c * (0.45 + 0.55 * k)
        cv2.fillConvexPoly(im, np.round(pts[F[i]] * 16).astype(np.int32), tuple(int(x) for x in c[::-1][::-1]), lineType=cv2.LINE_AA, shift=4)
    return im, (lo, hi, px)

def font(size=14):
    from PIL import ImageFont
    for f in (_AP.fix(r'<FONT_DIR>\segoeui.ttf'), _AP.fix(r'<FONT_DIR>\arial.ttf')):
        try: return ImageFont.truetype(f, size)
        except OSError: pass
    return ImageFont.load_default()

def jdump(path, obj):
    pathlib.Path(path).write_text(json.dumps(obj, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o)), encoding='utf-8')
