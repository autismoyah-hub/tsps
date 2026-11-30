"""Valkyrion (Pitch A) configuration for ai3d_crisp_osrs.py.  Everything boss-specific lives here: material classes,
the unary (data) costs from TRELLIS.2 texture + baked geometry + spatial priors, tonal steps, and the Jagex HSL palette.
Coordinates are the native frame of prepare.py (x right, y back(+)/front(-), z up), master scaled to height 1."""
import numpy as np
from ai3d_crisp_osrs import face_adjacency as face_adj

RAW = 'research-ai3d-hybrid-ab/raw-n7/valkyrion-{part}-trellis2.glb'

# material ids are global so every part shares one palette
MAT = dict(plate=0, gold=1, wing=2, glow=3, cloth=4, visor=5, under=6, blade=7, core=8)
NAMES = {v: k for k, v in MAT.items()}

PARTS = {
    # name: dense mode, AO radius, convexity radius (native units, master height 1), QEM budget (~4k total), budget (~5.8k)
    'apose-body': dict(mode='closed', ao=0.05, conv=0.0065, budget=3050, budget_d=4400, materials=['plate', 'gold', 'wing', 'glow', 'cloth', 'visor', 'under']),
    'glaive': dict(mode='closed', ao=0.03, conv=0.0065, budget=600, budget_d=880, materials=['blade', 'gold', 'glow']),
    'buckler': dict(mode='voxel', min_shell=800, pitch=0.004, dense_target=60000, ao=0.10, conv=0.02, budget=350, budget_d=520, materials=['plate', 'gold', 'core']),
}


def sig(x):
    return 1 / (1 + np.exp(-np.clip(x, -30, 30)))


def cape(x, y, z):            # N7 reduce.py prior (rear cloth volume)
    return (z < .248) & (y > np.maximum(.019, .039 - .19 * z)) & (np.abs(x) < .158 - .22 * z)


def unary(part, c, n, lab, ao, k1, k2):
    """per-face cost (F, len(PARTS[part]['materials'])), lower = better. lab = CIE Lab of the TRELLIS baseColor."""
    L, A, Bb = lab.T
    C = np.hypot(A, Bb); H = np.degrees(np.arctan2(Bb, A)) % 360
    x, y, z = c.T
    mats = PARTS[part]['materials']; U = np.zeros((len(c), len(mats)))
    big = 50.0
    def col(m): return mats.index(m)
    if part == 'apose-body':
        warm = sig((C - 6.0) / 1.4) * sig((L - 22.5) / 2.5) * ((H > 45) & (H < 115))
        ridge = sig((k1 - 0.06) / 0.05)          # raised trim bands are convex ridges
        pg = np.clip(0.75 * warm + 0.35 * ridge * sig((L - 19) / 2.5) * sig((C - 3) / 1.5), 0, 1)
        red = sig((C - 7.0) / 1.8) * ((H < 58) | (H > 345)) * sig((24 - L) / 3)
        U[:, col('plate')] = 2.2 * pg + 2.0 * red
        U[:, col('gold')] = 2.2 * (1 - pg) + 0.8
        U[:, col('under')] = 2.6 * (1 - red) + 0.4
        U[:, col('cloth')] = big
        U[:, col('wing')] = big; U[:, col('glow')] = big; U[:, col('visor')] = big
        head = (z > .239) & ((np.abs(x) < .077) | (z > .326))
        wing = head & (np.abs(x) > .047) & (z > .344)
        U[wing] = big; U[wing, col('wing')] = 0
        visor = head & (y < -.070) & (z > .25) & (z < .33) & (np.abs(x) < .045)
        orange = sig((C - 22) / 4) * ((H > 35) & (H < 80))
        dark = sig((16 - L) / 2.5)
        U[visor, col('glow')] = 2.5 * (1 - orange[visor])
        U[visor, col('visor')] = 2.5 * (1 - dark[visor]) + 0.6 * orange[visor] * 2
        # cloth: rear cape volume + front tabard; trim inside cloth stays gold (the hem)
        cl = cape(x, y, z) & ~head
        tab = (z < -.055) & (np.abs(x) < .068) & (y < 0) & (z > -.30)
        U[cl, col('cloth')] = 2.2 * pg[cl]
        U[cl, col('plate')] = big; U[cl, col('under')] = big
        U[tab, col('cloth')] = 2.6 * (1 - red[tab]) + 0.2
        U[tab, col('under')] = big
        U[~(cl | tab), col('cloth')] = big
    elif part == 'glaive':
        glow = sig((C - 40) / 6) * ((H > 95) & (H < 130))
        gold = sig((C - 15) / 4) * sig((L - 30) / 4) * (1 - glow)
        U[:, col('blade')] = 3 * (gold + glow)
        U[:, col('gold')] = 3 * (1 - gold) + 0.3
        U[:, col('glow')] = 3 * (1 - glow) + 0.2
    else:  # buckler
        gold = sig((C - 9) / 2.5) * sig((L - 24) / 3)
        boss = (np.abs(x) + np.abs(z) < .25) & (y < -0.02)       # diamond boss on the face
        U[:, col('plate')] = 3 * gold
        U[:, col('gold')] = 3 * (1 - gold) + 0.2
        U[:, col('core')] = big
        U[boss, col('core')] = 3 * gold[boss] + 0.1
        U[boss, col('plate')] = big
    return U


def post(part, V, F, c, n, lab, ao, fdist):
    """rules applied to the MRF labels on the dense mesh (surface distances, not voxels)."""
    mats = PARTS[part]['materials']; col = mats.index
    if part == 'apose-body':
        x, y, z = c.T
        # pure-black recess walls around the visor slit: faces next to the glow that face sideways/inward (slit walls)
        glow = lab == col('glow')
        d = fdist(glow, allowed=(lab == col('plate')) | (lab == col('gold')), maxd=0.008)
        wall = (~glow) & (d > 0) & (d < 0.0075) & (n[:, 1] > -0.62)
        lab[wall] = col('visor')
        # gold hem along the free side edges of the rear cape: per height slice, back-sheet cloth faces within
        # 0.011 of the slice's outermost cloth x (Pitch A rear: crimson cape with a gold border)
        cloth = lab == col('cloth')
        back = cloth & (n[:, 1] > 0.05) & (y > 0.0)
        zs = np.arange(-0.40, 0.25, 0.01); los = []; his = []; zk = []
        for z0 in zs:
            m = back & (np.abs(z - z0) < 0.006)
            if m.sum() < 5: continue
            zk.append(z0); los.append(x[m].min()); his.append(x[m].max())
        k = np.ones(5) / 5
        sm = lambda a: np.convolve(np.pad(a, 2, mode='edge'), k, mode='valid')
        lo = np.interp(z, zk, sm(np.array(los))); hi = np.interp(z, zk, sm(np.array(his)))
        hem = back & ((x < lo + 0.012) | (x > hi - 0.012))
        hem &= (z > -0.36)
        lab[hem] = col('gold')
    return lab


# ------------------------------------------------------------------ tonal sub-regions (locked seams, painted as steps)
def tone_field(part, mat, c, n, ao, k1, k2):
    """(levels, field) per material; field is low->high = light->dark order is decided by paint().  None = single tone."""
    x, y, z = c.T
    def nz(a):
        lo, hi = np.percentile(a, [5, 95]); return np.clip((a - lo) / max(hi - lo, 1e-9), 0, 1)
    if part == 'buckler' and mat == 'plate':      # 0 open face, 1 rim-shadowed ring next to the raised gold rim
        return 2, np.hypot(x, z)
    if part == 'buckler' and mat == 'gold':
        return None
    if mat == 'plate':            # 0 lit bevel ridge, 1 base plate, 2 recess
        return 3, 0.65 * nz(ao) - 0.35 * nz(k2)
    if mat == 'cloth':            # 0 raised fold, 1 base, 2 fold crease / shadowed under-cape
        return 3, 0.7 * nz(ao) - 0.3 * nz(k2)
    if mat == 'gold':             # 0 crest gleam, 1 shadowed gold
        return 2, 0.6 * nz(ao) - 0.4 * nz(k1)
    if mat == 'wing':             # 0 root (dark steel) .. 2 tip (pale): distance from the helm
        r = np.hypot(np.abs(x) - 0.047, z - 0.344)
        return 3, -r
    if mat == 'blade':
        return 2, 0.6 * nz(ao) - 0.4 * nz(k1)
    return None


def tone_splits(part, mat):
    """quantile cut points of the field inside each material (share of area per step, light->dark)."""
    if part == 'buckler' and mat == 'plate':
        return [0.62]
    return {'plate': [0.20, 0.78], 'cloth': [0.22, 0.75], 'gold': [0.55], 'wing': [0.35, 0.72], 'blade': [0.5]}[mat]
