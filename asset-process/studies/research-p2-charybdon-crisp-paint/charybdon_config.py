"""Charybdon (Pitch C) configuration for P1's ai3d_crisp_osrs.py stages (imported read-only from
research-p1-crisp-ai3d-paint).  Native frame of the raw master: x right, y back(+)/front(-), z up; height 0.913
(z -0.457..0.456); 1 native unit = 476.26 game units (N5v2 height match, 435 u).  One welded part 'body'.

Materials (Pitch C + the brief): obsidian plate (hue 30 sat 0, multi-step bevels), warm bronze/stone trim bands,
ivory bone (horns, shoulder/gauntlet/dorsal spikes, tusks), glow (furnace core + ember fringe, eyes, talon tips, back
lava), visor (= black recess: eye sockets / mouth; named 'visor' so P1's stage_segment keeps rule-drawn thin walls),
under (deep warm-black recess: inter-rib channels, joint creases, membrane-filled openings)."""
import os
import numpy as np
from pathlib import Path

RAW = 'research-ai3d-hybrid-ab/raw-n7/charybdon-clearlimb-trellis2.glb'
MAT = dict(plate=0, trim=1, bone=2, glow=3, visor=5, under=6)
NAMES = {v: k for k, v in MAT.items()}
PARTS = {'body': dict(mode='closed', ao=0.05, conv=0.0065, budget=4000,
                      materials=['plate', 'trim', 'bone', 'glow', 'visor', 'under'])}
_W = Path(os.environ.get('P1_WORK', Path(__file__).resolve().parent / 'work'))


def sig(x):
    return 1 / (1 + np.exp(-np.clip(x, -30, 30)))


def _extra(nF):
    """thickness (ray along -normal) and large-scale convexity K3 from stage_extra.py, plus the membrane mask."""
    ex = np.load(_W / 'body-extra.npz'); d = np.load(_W / 'body-dense.npz')
    F = d['F']; assert len(F) == nF
    return ex['TH'], ex['K3'][F].mean(1), d['CAP']


# ------------------------------------------------------------------ spatial priors (native frame)
def head(x, y, z):  return (z > 0.19) & (np.abs(x) < 0.14) & (y < 0.03)
def chest(x, y, z): return (np.abs(x) < 0.20) & (y < -0.04) & (z > -0.13) & (z < 0.20) & ~head(x, y, z)
def core(x, y, z):  return (np.abs(x) < 0.06) & (y < -0.05) & (z > -0.10) & (z < 0.09)
def talon(x, y, z): return (np.abs(np.abs(x) - 0.207) < 0.035) & (y < -0.22) & (z > -0.215) & (z < -0.13)
def backlava(x, y, z): return (y > 0.04) & (z > 0.24) & (np.abs(x) < 0.14)
def horn_tip(x, y, z): return (z > 0.37) & head(x, y, z)


def unary(part, c, n, lab, ao, k1, k2):
    L, A, Bb = lab.T; C = np.hypot(A, Bb)
    x, y, z = c.T
    th, k3, cap = _extra(len(c))
    mats = PARTS[part]['materials']; col = mats.index; U = np.zeros((len(c), len(mats))); big = 50.0
    tanv = sig((L - 19) / 2.5) * sig((24 - C) / 3)                    # bronze / stone / ivory texture
    glowv = sig((C - 20) / 3) * sig((L - 33) / 3)                     # hot yellow-orange texture
    spike = sig((0.035 - th) / 0.008) * sig((k3 - 0.08) / 0.05)       # thin convex protrusion (horn, spike, tusk)
    dark = sig((17 - L) / 2.5)
    deep = sig((ao - 0.55) / 0.08) * dark                             # occluded dark crease
    hd, ch, co, ta, bl = head(x, y, z), chest(x, y, z), core(x, y, z), talon(x, y, z), backlava(x, y, z)
    U[:, col('plate')] = 2.2 * tanv + 2.5 * glowv + 1.2 * deep
    U[:, col('trim')] = 2.2 * (1 - tanv) + 1.6 * spike + 0.3
    U[:, col('bone')] = 2.2 * (1 - tanv) + 2.0 * (1 - spike) + 0.3
    U[:, col('glow')] = 3.0 * (1 - glowv) + 0.2
    U[:, col('under')] = 2.6 * (1 - deep) + 0.5
    U[:, col('visor')] = big
    # glow only where Pitch C has it: furnace core, eyes (head), inner talon tips, upper-back lava; never horn tips
    U[~(co | hd | ta | bl) | horn_tip(x, y, z), col('glow')] = big
    # chest: ribs are trim (Pitch C), the channels between them are recess; no bone among the ribs
    U[ch, col('bone')] = big
    U[ch, col('under')] = 2.4 * tanv[ch] + 1.6 * glowv[ch] + 0.15
    U[ch, col('plate')] += 0.6
    # head: very dark occluded faces are the black eye sockets / mouth
    vis = hd & (L < 9) & (ao > 0.35)
    U[hd, col('visor')] = 2.5 * (1 - (sig((8 - L[hd]) / 2) * sig((ao[hd] - 0.35) / 0.08))) + 0.4
    # membrane-filled openings: recess
    U[cap, col('under')] = 0.0; U[cap, col('plate')] = 1.0; U[cap, col('trim')] = big; U[cap, col('bone')] = big; U[cap, col('glow')] = big
    return U


def post(part, V, F, c, n, lab, ao, fdist):
    mats = PARTS[part]['materials']; col = mats.index
    x, y, z = c.T
    # ember fringe: recess faces of the furnace channel within 0.035 of the hot core (surface distance), front chest
    glow = (lab == col('glow')) & core(x, y, z)
    if glow.any():
        d = fdist(glow, allowed=(lab == col('under')) | (lab == col('plate')), maxd=0.035)
        lab[(d > 0) & (d < 0.035) & chest(x, y, z) & (lab != col('trim'))] = col('glow')
    # black eye sockets: non-trim faces within 0.006 of the eye glow on the head
    eye = (lab == col('glow')) & head(x, y, z)
    if eye.any():
        d = fdist(eye, allowed=(lab == col('plate')) | (lab == col('under')), maxd=0.006)
        lab[(d > 0) & (d < 0.006) & head(x, y, z)] = col('visor')
    return lab


# ------------------------------------------------------------------ tonal sub-regions (locked seams, painted as steps)
_LK = {}
def _lookup(c):
    """per-face K3 (large-scale convexity) and texture lightness for the faces whose centroids are c (tone_field only
    receives centroids, so they are matched back to the dense faces)."""
    if not _LK:
        from scipy.spatial import cKDTree
        import sys
        sys.path.insert(0, r'D:/work/teacher-fable/builds/research-p1-crisp-ai3d-paint')
        from ai3d_crisp_osrs import face_geom, srgb_lab
        d = np.load(_W / 'body-dense.npz'); cc, _, _ = face_geom(d['V'], d['F'])
        _LK.update(tree=cKDTree(cc), k3=np.load(_W / 'body-extra.npz')['K3'][d['F']].mean(1), L=srgb_lab(d['C'])[:, 0])
    i = _LK['tree'].query(c)[1]
    return _LK['k3'][i], _LK['L'][i]


def tone_field(part, mat, c, n, ao, k1, k2):
    def nz(a):
        lo, hi = np.percentile(a, [5, 95]); return np.clip((a - lo) / max(hi - lo, 1e-9), 0, 1)
    k3, tl = _lookup(c)
    if mat == 'plate':    # 0 lit bevel (raised plate edges, knuckles, ridges), 1 base plate, 2 crease / occluded
        return 3, -0.65 * nz(k3) + 0.35 * nz(ao)
    if mat == 'trim':     # 0 crest, 1 shadowed band
        return 2, -0.6 * nz(k3) + 0.4 * nz(ao)
    if mat == 'bone':     # 0 pale tip, 1 warm root (occluded)
        return 2, 0.6 * nz(ao) - 0.4 * nz(k3)
    if mat == 'glow':     # 0 hot amber (bright texture), 1 ember rim
        return 2, -tl
    return None


def tone_splits(part, mat):
    return {'plate': [0.16, 0.84], 'trim': [0.55], 'bone': [0.5], 'glow': [0.55]}[mat]
