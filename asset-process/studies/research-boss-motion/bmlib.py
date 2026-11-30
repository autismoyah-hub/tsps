"""research-boss-motion shared library. Private to this machine (cache-derived). Read-only on every other folder.

What it does
  load(subject)            the NPC's assembled rest mesh exactly as the client builds it (asset_bone.exe merged:
                           models combined, recolours, vertex labels, bone weights, face alpha / labels) and its
                           definition scale (asset_npc.exe dump).
  track(subject, sid)      every displayed pose of a sequence as posed vertices, one array per DISTINCT pose plus the
                           playback timeline (pose index and hold, in 20 ms client cycles):
                             classic  = research-animation/animlib.apply_frame (integer port of deform.rs, proven
                                        0-pixel on walk 819 / slash 390) + face alpha from type-5 groups
                             weighted = research-rig2/rigmath channel_table + skin_fast (float64 port of skeletal.rs,
                                        proven against asset_bone boxes), sampled at clock.frame = 0..count-1 as
                                        animation_runtime.rs cached_pass does
                           then the definition scale (npc_model::resize after animation).
  project(P, yaw, focal)   the review camera of tools-render-quality (faithful 1x: pitch 128, distance 984, focal
                           256, aim 50; focal 768 = 3x) - interface_model::vertices + Camera::look_at.
  masks(...)               silhouette of the drawn faces at that camera (own rasteriser; checked against the client's
                           own pictures by bm_verify.py).
Coordinates: stored model space is x across, y DOWN, z; everything returned here is (x, h, z) with h = -y (up).
Run every script with  <PYTHON> -I -B  (-B: no bytecode written into the
folders this imports from).
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, pathlib, subprocess, math, hashlib, collections
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
B = HERE.parent
sys.path[1:1] = [str(B / 'research-animation'), str(B / 'research-bosses'), str(B / 'research-rig2')]
import animlib as A          # classic codec + deformer (read only)
import bonecodec as BC       # weighted model / base / keyframe codec (read only)
import rigmath as RM         # skeletal pose + skin (read only)

DATA = HERE / 'data'; WORK = HERE / 'work'
DATA.mkdir(exist_ok=True); WORK.mkdir(exist_ok=True)
BOARDS = pathlib.Path(_AP.fix(r'<ROOT>\render\research-boss-motion-boards'))
EXE_DIR = pathlib.Path(_AP.fix(r'<CLIENT_BIN>'))
NPC_EXE = _AP.exe('asset_npc.exe', EXE_DIR)
BONE_EXE = _AP.exe('asset_bone.exe', EXE_DIR)
QNPC_EXE = B / 'tools-render-quality' / 'quality_npc.exe'
CACHE = str(A.CACHE)
TICK = 0.02            # one client cycle
SERVER_TICK = 30       # cycles per 600 ms server tick

# faithful review camera (tools-render-quality/quality.py)
PITCH, DISTANCE, FOCAL1, AIM = 128, 600 + 3 * 128, 256, 50
BG = (0x30, 0x2b, 0x25)

# ------------------------------------------------------------------------------------------------------ subjects
# role: stand / walk / melee / ranged / magic / special / death. Sequence ids and roles come from the owner's TSPS
# server (read only) unless marked: research-fights/measure/*.json 'tell' lines, RoyalTitans Shared.js,
# SolHeredit.Colosseum.js, Akkha.TombsOfAmascut.js, data/definitions/npc-combat-defs.json.
OURS_CACHES = {
    'sentinel': _AP.fix(r'<ROOT>\studies\research-skeleton\cache-packed-r8'),
    'ray': _AP.fix(r'<ROOT>\studies\research-rig2\ray\work\cache-packed'),
    'unset_a': _AP.fix(r'<ROOT>\render\boss-unsetting-a-cache\final'),
    'unset_b': _AP.fix(r'<ROOT>\render\boss-unsetting-b-cache\delivery'),
}
SUBJECTS = collections.OrderedDict()
def _s(key, npc, name, group, seqs, cache=CACHE, verdict=None, note=''):
    SUBJECTS[key] = dict(key=key, npc=npc, name=name, group=group, cache=cache, verdict=verdict, note=note,
                         seqs=[dict(role=r, sid=s, what=w) for r, s, w in seqs])
_s('branda', 12596, 'Branda the Fire Queen', 'classic', [
    ('stand', 11970, 'idle'), ('walk', 11972, 'walk'), ('melee', 11974, 'melee'), ('special', 11976, 'row (fire row special)'),
    ('special', 11978, 'minions summon'), ('magic', 11981, 'blast charge'), ('magic', 11982, 'blast fire'), ('death', 11992, 'death')])
_s('nex', 11278, 'Nex', 'classic', [
    ('stand', 9177, 'idle'), ('walk', 9175, 'walk'), ('melee', 9180, 'melee auto'), ('magic', 9189, 'smoke/shadow/zaros auto (cast)'),
    ('magic', 9188, 'blood/ice auto, virus, ice prison (cast)'), ('special', 9186, 'shadow smash / containment'), ('death', 9184, 'death (also Wrath)')])
_s('nightmare', 9425, 'The Nightmare', 'classic', [
    ('stand', 8593, 'idle'), ('walk', 8592, 'walk'), ('melee', 8594, 'melee auto'), ('magic', 8595, 'magic auto'),
    ('ranged', 8596, 'ranged auto'), ('special', 8598, 'grasping claws'), ('death', 8612, 'death (nightmare.json deathAnim)')])
_s('tekton', 7541, 'Tekton', 'classic', [
    ('stand', 7476, 'idle'), ('walk', 7477, 'walk'), ('melee', 7482, 'swing (stab)'), ('melee', 7483, 'swing (slash)'),
    ('melee', 7484, 'swing (crush)'), ('death', 7495, 'death')])
_s('araxxor', 13668, 'Araxxor', 'classic', [
    ('stand', 11473, 'idle'), ('walk', 11474, 'walk'), ('melee', 11480, 'melee jab'), ('ranged', 11493, 'acid shot'),
    ('magic', 11479, 'magic shot'), ('special', 11476, 'acid ball special'), ('special', 11487, 'enraged cleave'), ('death', 11481, 'death')])
_s('vorkath', 8061, 'Vorkath', 'classic', [
    ('stand', 7948, 'idle'), ('walk', 7947, 'walk'), ('melee', 7951, 'claw swipe'), ('ranged', 7952, 'breath / ranged / magic auto'),
    ('special', 7960, 'fireball / spawn'), ('special', 7957, 'acid pools'), ('death', 7949, 'death')])
_s('sol', 12821, 'Sol Heredit', 'weighted', [
    ('stand', 10874, 'idle'), ('walk', 10878, 'walk'), ('melee', 10883, 'spear'), ('melee', 10885, 'shield bash'),
    ('special', 10884, 'grapple'), ('special', 10887, 'triple (short)'), ('death', 10888, 'death')])
_s('akkha', 11789, 'Akkha', 'weighted', [
    ('stand', 9760, 'idle'), ('walk', 9764, 'walk'), ('melee', 9770, 'melee'), ('ranged', 9772, 'ranged'),
    ('magic', 9774, 'magic'), ('special', 9776, 'detonation'), ('death', 9792, 'death (SHADOW_DEATH on Akkha)')])
_s('vardorvis', 12223, 'Vardorvis', 'weighted', [
    ('stand', 10337, 'idle'), ('walk', 10338, 'walk'), ('melee', 10340, 'slash auto'), ('special', 10341, 'dash'),
    ('special', 10342, 'strangle'), ('death', 10346, 'death')])
_s('sentinel', 16360, 'Armillary sentinel (ours)', 'ours', [
    ('stand', 20100, 'stand'), ('walk', 20101, 'float (walk)'), ('melee', 20102, 'clamp attack'), ('death', 20104, 'death')],
   cache=OURS_CACHES['sentinel'], verdict='Strong!')
_s('ray', 16390, 'Zodiac ray (ours)', 'ours', [
    ('stand', 21210, 'stand'), ('walk', 21211, 'move'), ('melee', 21212, 'attack'), ('death', 21214, 'death')],
   cache=OURS_CACHES['ray'], verdict='Strong ("[quoted words withheld]"; author noted 1/4 real speed)')
_s('unset_a', 16380, 'Unsetting A (ours)', 'ours', [
    ('stand', 20120, 'hover'), ('melee', 20121, 'bite')], cache=OURS_CACHES['unset_a'], verdict='"Neither" on motion (FINDINGS 109)')
_s('unset_b', 29231, 'Unsetting B (ours)', 'ours', [
    ('stand', 29431, 'hover'), ('melee', 29432, 'bite')], cache=OURS_CACHES['unset_b'], verdict='"Neither" on motion (FINDINGS 109)')
ATTACK_ROLES = ('melee', 'ranged', 'magic', 'special')
REAL = [k for k, s in SUBJECTS.items() if s['group'] != 'ours']
OURS = [k for k, s in SUBJECTS.items() if s['group'] == 'ours']


def run(cmd, env=None):
    import os
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, env=None if env is None else {**os.environ, **env})
    if r.returncode: raise SystemExit('FAILED: ' + ' '.join(str(c) for c in cmd) + '\n' + r.stdout[-3000:] + r.stderr[-3000:])
    return r.stdout


def jdump(path, obj):
    pathlib.Path(path).write_text(json.dumps(obj, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else (o.tolist() if hasattr(o, 'tolist') else str(o))), encoding='utf-8')


# ------------------------------------------------------------------------------------------------------- caches
_caches = {}
def cache_of(root):
    root = str(root)
    if root not in _caches: _caches[root] = A.Cache(root)
    return _caches[root]

_seqtab = {}
def seq_def(root, sid):
    root = str(root)
    if root not in _seqtab: _seqtab[root] = cache_of(root).files(2, 12)
    return A.decode_sequence(_seqtab[root][sid])


# --------------------------------------------------------------------------------------------------------- mesh
def entry_key(root, npc):
    return hashlib.md5(f'{root}|{npc}'.encode()).hexdigest()[:10]


def load_entry(root, npc, label=None, npcdef=None, refresh=False):
    """Assembled rest mesh + definition. Cached in work/ (private). npcdef: a text definition (def: entry) instead
    of a cache NPC (our loose submissions); its scale / size are read from that file."""
    root = str(root); k = label or entry_key(root, npc)
    txt = WORK / 'merged' / f'{k}.txt'; txt.parent.mkdir(exist_ok=True)
    if refresh or not txt.exists(): run([BONE_EXE, root, 'merged', f'def:{npcdef}' if npcdef else f'npc:{npc}', txt])
    if npcdef:
        dfile = pathlib.Path(npcdef)
    else:
        ddir = WORK / 'dump' / k
        if not (ddir / f'npc-{npc}.npcdef').exists():
            ddir.mkdir(parents=True, exist_ok=True); run([NPC_EXE, root, 'dump', npc, ddir])
        dfile = ddir / f'npc-{npc}.npcdef'
    kv = {}
    for line in dfile.read_text().splitlines():
        if '=' in line and not line.startswith('#'):
            a, _, b = line.partition('='); kv[a.strip()] = b.strip()
    V, L, W, F, C, P, T, D, Al, FL = [], [], [], [], [], [], [], [], [], []
    for line in txt.read_text().splitlines():
        p = line.split()
        if not p or p[0] == '#': continue
        if p[0] == 'v':
            V.append((int(p[1]), int(p[2]), int(p[3]))); L.append(int(p[4])); n = int(p[5]) if len(p) > 5 else 0
            W.append([(int(p[6 + 2 * j]), int(p[7 + 2 * j])) for j in range(n)])
        elif p[0] == 'f':
            F.append((int(p[1]), int(p[2]), int(p[3]))); C.append(int(p[4])); P.append(int(p[5])); T.append(int(p[6]))
            D.append(int(p[7])); Al.append(int(p[8])); FL.append(int(p[9]))
    sc = [int(x) for x in kv.get('scale', '128,128').split(',')]
    m = dict(V=np.array(V, np.int64).reshape(-1, 3), L=np.array(L, int), W=W, F=np.array(F, int).reshape(-1, 3), C=np.array(C, int),
             T=np.array(T, int), A=np.array(Al, int), FL=np.array(FL, int), scale=sc, size=int(kv.get('size', 1)),
             name=kv.get('name', str(npc)), root=root, npc=npc, kv=kv)
    m['weighted'] = any(len(w) for w in W)
    m['drawn'] = (m['A'] != 255) & (m['T'] < 2)
    return m


_meshes = {}
def load(key):
    if key not in _meshes:
        s = SUBJECTS[key]; _meshes[key] = load_entry(s['cache'], s['npc'], key, npcdef=s.get('npcdef'), refresh=bool(s.get('npcdef') or s.get('refresh')))
    return _meshes[key]


# ------------------------------------------------------------------------------------------------------ posing
def _scale(Pst, sc):
    """npc_model::resize: x, z by scale[0] / 128, y by scale[1] / 128 (after animation)."""
    out = Pst.astype(float).copy()
    out[..., 0] *= sc[0] / 128.0; out[..., 2] *= sc[0] / 128.0; out[..., 1] *= sc[1] / 128.0
    return out


class Loose:
    """a sequence written as loose files: a classic directory (seq.dat, frame_G_F.dat, base_B.dat: skelanim.py /
    research-animation author.py output) or a keyframe file (+ its base file) for a weighted build"""
    def __init__(self, path, base=None):
        self.path = pathlib.Path(path)
        if self.path.is_dir():
            self.kind = 'classic'
            self.seq = A.decode_sequence((self.path / 'seq.dat').read_bytes())
            self.frames = {}
            for f in self.path.glob('frame_*_*.dat'):
                _, g, i = f.stem.split('_'); self.frames[(int(g) << 16) | int(i)] = f.read_bytes()
            self.bases = {int(f.stem.split('_')[1]): f.read_bytes() for f in self.path.glob('base_*.dat')}
        else:
            self.kind = 'weighted'
            self.anim = BC.decode_anim(self.path.read_bytes())
            bp = pathlib.Path(base) if base else next(self.path.parent.glob('base_*.dat'))
            self.base_bytes = bp.read_bytes()
            rg = self.anim['range']
            self.seq = dict(A.SEQ_DEFAULTS, frames=[], lengths=[], cached_animation=-1, cached_range=(rg[0], rg[1]))


def seq_of(m, sid, src=None):
    return src.seq if src is not None else seq_def(m['root'], sid)


def classic_poses(m, sid, src=None):
    """distinct frames posed (stored coords, before scale), face alpha per frame, timeline."""
    c = cache_of(m['root']); s = seq_of(m, sid, src)
    if not s['frames']: raise ValueError(f'sequence {sid} has no classic frames')
    groups = {}; base = None; bid = None
    by_fl = collections.defaultdict(list)
    for i, l in enumerate(m['FL']): by_fl[int(l)].append(i)
    uniq = []; index = {}; seq_index = []; frames = []
    for fid in s['frames']:
        if fid not in index:
            g = fid >> 16
            if src is not None: data = src.frames[fid]
            else:
                if g not in groups: groups[g] = c.files(0, g)
                data = groups[g][fid & 0xffff]
            if base is None:
                bid = int.from_bytes(data[:2], 'big')
                base = A.decode_base(src.bases[bid] if src is not None and bid in src.bases else c.file(1, bid, 0))
            index[fid] = len(uniq); uniq.append(fid); frames.append(A.decode_frame(data, base))
        seq_index.append(index[fid])
    rest = [list(map(int, v)) for v in m['V']]
    labels = [int(l) for l in m['L']]
    poses, alphas = [], []
    for fr in frames:
        v = [list(x) for x in rest]
        A.apply_frame(v, labels, fr, base)
        poses.append(np.array(v, np.int64))
        al = m['A'].copy()
        for g, vals in A.transforms(fr, base):
            if base['types'][g] == 5:
                idx = [i for l in base['labels'][g] for i in by_fl.get(l, ())]
                if idx: al[idx] = np.clip(al[idx] + 8 * vals[0], 0, 255)
        alphas.append(al)
    return dict(kind='classic', poses=np.array(poses), alphas=alphas, order=seq_index, lengths=list(s['lengths']),
                base=bid, base_def=base, frames=frames, frame_ids=uniq, seq=s)


_skel = {}
def weighted_poses(m, sid, src=None):
    c = cache_of(m['root']); s = seq_of(m, sid, src)
    aid = s['cached_animation']
    if aid is None: raise ValueError(f'sequence {sid} is not a cached animation')
    an = src.anim if src is not None else BC.decode_anim(c.file(22, aid >> 16, aid & 0xffff))
    bid = an['base']; kk = (m['root'], bid, None if src is None else str(src.path))
    if kk not in _skel: _skel[kk] = RM.Skeleton(BC.decode_base(src.base_bytes if src is not None else c.file(1, bid, 0)))
    sk = _skel[kk]
    count = s['cached_range'][1] - s['cached_range'][0]
    times = list(range(count))
    tb = RM.channel_table(an, sk, times)
    K = sk.skin_matrices(tb)
    W = RM.weight_matrix(m['W'], sk.n)
    P = RM.skin_fast(m['V'].astype(float), W, K)
    return dict(kind='weighted', poses=P, alphas=[m['A']] * count, order=list(range(count)), lengths=[1] * count,
                base=bid, anim=aid, seq=s, skeleton=sk, channels=tb)


_tracks = {}
def track(key, sid):
    """Posed and scaled. Returns dict with:
       poses (n_distinct, nv, 3) in (x, h, z) after scale; order/lengths = playback; t0 = start cycle per entry;
       total cycles; alphas per distinct pose."""
    if (key, sid) in _tracks: return _tracks[(key, sid)]
    m = load(key)
    src = next((q.get('src') for q in SUBJECTS[key]['seqs'] if q['sid'] == sid and q.get('src') is not None), None)
    s = seq_of(m, sid, src)
    r = weighted_poses(m, sid, src) if s['cached_animation'] is not None else classic_poses(m, sid, src)
    P = _scale(r['poses'], m['scale'])
    P[..., 1] *= -1                                              # h up
    r['stored'] = r['poses']; r['poses'] = P
    r['t0'] = np.concatenate([[0], np.cumsum(r['lengths'])[:-1]]).astype(int).tolist()
    r['total'] = int(sum(r['lengths']))
    r['key'] = key; r['sid'] = sid
    _tracks[(key, sid)] = r
    return r


def per_cycle(r):
    """pose index displayed at every cycle 0..total-1 (step display: a classic pose is held for its length)."""
    out = []
    for k, n in zip(r['order'], r['lengths']): out += [k] * n
    return np.array(out, int)


# ------------------------------------------------------------------------------------------------------ camera
def _trig(a):
    v = a * 0.0030679615
    return int(math.sin(v) * 65536.0) / 65536.0, int(math.cos(v) * 65536.0) / 65536.0


def project(P, yaw=192, focal=FOCAL1, pitch=PITCH, zoom=DISTANCE, aim=AIM):
    """(…, nv, 3) in (x, h, z) -> (…, nv, 2) screen offsets from the cell centre, and depth.
    interface_model::vertices on stored coords (y down) shifted by +aim, then Camera::look_at(focal)."""
    x = P[..., 0]; y = -P[..., 1] + aim; z = P[..., 2]
    sy, cy = _trig(yaw); sx, cx = _trig(pitch)
    x2 = z * sy + x * cy; z2 = z * cy - x * sy
    ty = sx * zoom; tz = cx * zoom
    y2 = y + ty; z2 = z2 + tz
    ny = y2 * cx - z2 * sx; nz = y2 * sx + z2 * cx
    nz = np.maximum(nz, 1.0)
    return np.stack([x2 * focal / nz, ny * focal / nz], -1), nz


SS = 4
def masks(key, r, yaw=192, focal=FOCAL1, pad=6, poses=None, ground=True, fade=False, lo=None, hi=None):
    """Silhouette of painted faces for every distinct pose, on one shared canvas. Returns (masks bool (n,H,W), origin).
    Painted = drawn and stored alpha < 254 (254 = special faces the client does not paint: bm_verify.py).
    ground=True: geometry below the floor (h < 0) is clamped to it, as terrain would hide it (sinking deaths).
    fade=True: also drop faces whose ANIMATED alpha reaches >= 224 (under 1/8 opacity); default off, the fade is
    reported separately (opacity curve)."""
    import cv2
    m = load(key)
    PP = (r['poses'] if poses is None else poses).copy()
    if ground: PP[..., 1] = np.maximum(PP[..., 1], 0)
    S, _ = project(PP, yaw, focal)
    if lo is None:
        lo = np.floor(S.reshape(-1, 2).min(0)) - pad; hi = np.ceil(S.reshape(-1, 2).max(0)) + pad
    w, h = int(hi[0] - lo[0]) + 1, int(hi[1] - lo[1]) + 1
    out = np.zeros((len(S), h, w), np.uint8)
    base_vis = m['drawn'] & (m['A'] < 254)
    for k in range(len(S)):
        vis = base_vis
        if fade and poses is None: vis = base_vis & (r['alphas'][k] < 224)
        # supersample 4x4 and keep the sample at each pixel's centre: the client fills a pixel when its centre is
        # inside the triangle; a plain fill also takes every pixel an edge touches (6-23 % fatter, bm_verify.py)
        tri = np.round(((S[k][m['F'][vis]] - lo) * SS + (SS - 1) / 2.0) * 16).astype(np.int32)
        big = np.zeros((h * SS, w * SS), np.uint8)
        for t in tri: cv2.fillConvexPoly(big, t, 1, lineType=cv2.LINE_8, shift=4)
        out[k] = big[SS // 2::SS, SS // 2::SS]
    return out.astype(bool), lo


def opacity(key, r):
    """mean opacity (1 - alpha/255) of the painted faces, per distinct pose (classic alpha groups only)."""
    m = load(key); vis = m['drawn'] & (m['A'] < 254)
    return [float((1 - np.asarray(a)[vis] / 255.0).mean()) for a in r['alphas']]


def iou(a, b):
    u = np.logical_or(a, b).sum()
    return float(np.logical_and(a, b).sum() / u) if u else 1.0


# Regions this study adds (Tekton is not in research-boss-anatomy/regions.json). Label lists read off Tekton's joint
# tree (work/tree-tekton.txt): arms = shoulder/elbow/hand blocks j10 j9 j8 j12 j11; legs = hip/thigh/shin/foot blocks;
# head = j7; vfx = the flame chain j2-j6.
EXTRA_REGIONS = {'tekton': [['vfx', '2-7'], ['head', '8-10'], ['arms', '11-15,17-20,22-23'],
                            ['legs', '36-45,47-50,53,59-66,68-72,80']]}


def regions_of(key):
    """anatomical region per vertex from research-boss-anatomy/regions.json (read only), by the same rules
    (label ranges, subtree of a bone, expressions on the rest part centroid). Subjects not in the file: heuristic
    by height (legs < 30% height, head > 85%, arms = |x| beyond 60% of half width)."""
    m = load(key)
    rules = json.loads((B / 'research-boss-anatomy' / 'regions.json').read_text())
    vp = np.array([max(w, key=lambda t: t[1])[0] if w else -1 for w in m['W']], int) if m['weighted'] else m['L'].copy()
    V = m['V'].astype(float)
    info = {}
    for p in set(vp.tolist()):
        sel = vp == p; info[p] = dict(c=V[sel].mean(0), nv=int(sel.sum()))
    parent = None
    if m['weighted']:
        parent = list(track(key, SUBJECTS[key]['seqs'][0]['sid'])['skeleton'].parent)
    def subtree(root):
        kids = collections.defaultdict(list)
        for i, pp in enumerate(parent): kids[pp].append(i)
        out, st = set(), [root]
        while st:
            i = st.pop(); out.add(i); st.extend(kids[i])
        return out
    sub = {}
    def match(spec, p):
        if spec.startswith('subtree:'):
            if parent is None: return False
            rr = int(spec.split(':')[1])
            if rr not in sub: sub[rr] = subtree(rr)
            return p in sub[rr]
        if spec.startswith('expr:'):
            c = info[p]['c']; env = dict(x=c[0], h=-c[1], z=c[2], ax=abs(c[0]), nv=info[p]['nv'], p=p)
            return bool(eval(spec[5:], {}, env))
        for part in spec.split(','):
            a, _, b = part.partition('-')
            if int(a) <= p <= int(b or a): return True
        return False
    rules = dict(rules, **EXTRA_REGIONS)
    rk = SUBJECTS[key].get('regions_key', key)
    if rk in rules:
        reg = {}
        for p in info:
            r = 'torso'
            for name, spec in rules[rk]:
                if match(spec, p): r = name; break
            reg[p] = r
        return np.array([reg[int(p)] for p in vp], dtype=object), 'regions.json'
    # heuristic for subjects without hand-written regions (Tekton, our builds)
    h = -V[:, 1]; H0, H1 = h.min(), h.max(); hn = (h - H0) / max(H1 - H0, 1)
    ax = np.abs(V[:, 0]); halfw = max(ax.max(), 1)
    out = np.array(['torso'] * len(V), dtype=object)
    out[hn < 0.30] = 'legs'; out[(ax > 0.6 * halfw) & (hn >= 0.30)] = 'arms'; out[hn > 0.85] = 'head'
    return out, 'heuristic (height / width bands)'
