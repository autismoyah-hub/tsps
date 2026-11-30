"""research-boss-motion-v2 shared library (walk / death / idle craft study). Private to this machine (cache-derived).

Reuses, READ ONLY, the validated posing of research-boss-motion/bmlib.py (classic integer port of deform.rs, weighted
float64 port of skeletal.rs; bounding boxes equal to the client's on 191 of 192 checked frames) and the in-scene stage of
research-jagex-craft/inscene_boss.py. Nothing is written into those folders:
  * bmlib's WORK / DATA are redirected to this folder before anything is loaded (merged meshes, npc dumps);
  * inscene_boss.CACHES is redirected to this folder's caches/ before our build is packed;
  * every script runs with  <PYTHON> -I -B  (no bytecode next to the imports).

Subjects added here (on top of bmlib.SUBJECTS):
  archon_b   Kaelith the Eclipse Archon, Arm B (builds/boss-eclipse-archon-b/submission.json), packed once by
             inscene_boss.pack_submission (research-effects2/fxpack.py: ids checked free, read back byte for byte) into
             caches/<sha256 of the seq_*/*.dat files>/<inscene digest>/ and posed from that cache like a real NPC.
"""
import sys, json, hashlib, pathlib, math, collections
import numpy as np

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
B = HERE.parent
TF = B.parent
sys.path.insert(0, str(B / 'research-boss-motion'))
sys.path.insert(0, str(B / 'research-jagex-craft'))
import bmlib as M                      # read only
M.WORK = HERE / 'work'; M.DATA = HERE / 'data'
M.WORK.mkdir(exist_ok=True); M.DATA.mkdir(exist_ok=True)

DATA = HERE / 'data'; WORK = HERE / 'work'; BOARDS = HERE / 'boards'
PROOF = TF / 'render' / 'research-boss-motion-v2-proof'
ARCHON = B / 'boss-eclipse-archon-b'
REAL7 = ['branda', 'tekton', 'sol', 'akkha', 'vardorvis', 'nex', 'araxxor']
NPC_OF = {'branda': 12596, 'tekton': 7541, 'sol': 12821, 'akkha': 11789, 'vardorvis': 12223, 'nex': 11278, 'araxxor': 13668}
BEAST = {'araxxor'}          # B1 (multi-legged) rig; everything else here is a biped / humanoid A1 rig


def seq_digest(build=ARCHON):
    d = hashlib.sha256()
    for p in sorted(pathlib.Path(build).glob('seq_*/*.dat')): d.update(p.read_bytes())
    return d.hexdigest()[:16]


def inscene():
    """inscene_boss with its pack cache redirected here (never research-jagex-craft/caches)."""
    import inscene_boss as I
    I.CACHES = HERE / 'caches' / seq_digest()
    return I


def pack_archon():
    """pack Arm B's submission (idempotent); returns dict(cache, npc, ...)"""
    I = inscene()
    return I.pack_submission(ARCHON / 'submission.json')


def register_archon():
    if 'archon_b' in M.SUBJECTS: return
    p = pack_archon()
    M._s('archon_b', p['npc'], 'Kaelith the Eclipse Archon, Arm B (ours)', 'ours', [
        ('stand', 28250, 'idle'), ('walk', 28251, 'walk'), ('melee', 28252, 'Eclipse Cleave'),
        ('special', 28253, 'Solar Nova'), ('death', 28254, 'death')],
         cache=str(p['cache']), verdict='Usable (model); motion "No" (sitting 2026-11-30-g)')
    rules = json.loads((ARCHON / 'regions-rules.json').read_text())
    M.EXTRA_REGIONS['archon_b'] = rules


register_archon()
SUBJECTS = M.SUBJECTS
ALL = REAL7 + ['archon_b']


def seq_of_role(key, role, n=0):
    q = [s for s in M.SUBJECTS[key]['seqs'] if s['role'] == role]
    return q[n] if len(q) > n else None


def jdump(path, obj): M.jdump(path, obj)


# ------------------------------------------------------------------------------------------- geometry helpers
def body_mask(key):
    """painted, opaque, not ground / vfx  (as bm_measure.body_vertices)"""
    m = M.load(key)
    reg, src = M.regions_of(key)
    painted = m['drawn'] & (m['A'] < 254)
    vf = np.zeros(len(m['V']), bool); vf[m['F'][painted].ravel()] = True
    opaque = np.zeros(len(m['V']), bool); opaque[m['F'][painted & (m['A'] < 30)].ravel()] = True
    return vf & opaque & ~np.isin(reg, ['ground', 'vfx']), reg, src


def kabsch(Pa, Pb):
    """best rigid transform taking Pa to Pb (both (n,3)); returns (R, t, rms residual)"""
    ca, cb = Pa.mean(0), Pb.mean(0)
    A0, B0 = Pa - ca, Pb - cb
    U, S, Vt = np.linalg.svd(A0.T @ B0)
    d = np.sign(np.linalg.det(U @ Vt))
    D = np.diag([1, 1, d])
    R = (U @ D @ Vt).T
    res = (R @ A0.T).T - B0
    return R, cb - R @ ca, float(np.sqrt((res ** 2).sum(1).mean()))


def rot_angle(R):
    return math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(R) - 1) / 2))))


def yaw_of(P0, P1):
    a = P0[:, [0, 2]] - P0[:, [0, 2]].mean(0); b = P1[:, [0, 2]] - P1[:, [0, 2]].mean(0)
    s = (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum(); c = (a * b).sum()
    return math.degrees(math.atan2(s, c))


def box(x, w=4):
    x = np.asarray(x, float)
    if len(x) == 0: return x
    k = np.ones(w) / w
    pad = np.concatenate([np.repeat(x[:1], w), x, np.repeat(x[-1:], w)])
    return np.convolve(pad, k, mode='same')[w:-w]


def cyc_box(x, w=4):
    """circular box filter (looping sequences)"""
    x = np.asarray(x, float); n = len(x)
    out = np.zeros(n)
    for k in range(-(w // 2), w - w // 2): out += np.roll(x, k)
    return out / w
