"""roles_v2.py: N5-v2 concept-driven semantic roles (UNTESTED).

N5 classified roles from TRELLIS albedo colour alone and painted them with the pure-Blender swatches; the dark, muddled
albedo (bone read as tan trim, eyes as smears) erased the face.  N5-v2 decides every role from ANATOMY first (head /
wing / chest / back / limb masks in game units, normals, position along the body) and uses the albedo only as a local
cue INSIDE an anatomical mask (pale = bone, chroma = glow, dark stripe = crevice).  Each role's HSL swatch is the
approved concept palette written in the brief (Jagex N4 packed HSL: h 0..63, s 0..7, L 0..127).

assign(boss, feat) -> per-face role ids.  feat: dict of per-face arrays on the repaired master:
  x y z (centroid, game units: x across, y depth with the front at -y, z up), nx ny nz (unit normal), L C H (albedo
  CIE Lab lightness, chroma, hue angle in degrees), head (bool, the HEAD_REGION), concave (signed groove depth, + = in a
  crevice).
SWATCH[boss][role] = (hue, sat, L_lo, L_hi).  STEP[boss][role] = per-part value offsets used by the paint (see v2 paint)."""
import numpy as np

ROLES = {
    'ignithrax': ['hide', 'membrane', 'spar', 'ivory', 'eye', 'mouth', 'ember', 'belly', 'crack', 'seam'],
    'charybdon': ['obsidian', 'rib', 'bronze', 'ivory', 'eye', 'socket', 'core', 'ember', 'fissure', 'talon', 'horntip'],
}
SWATCH = {
    'ignithrax': dict(hide=(5, 0, 13, 19), membrane=(0, 4, 18, 24), spar=(5, 1, 60, 68), ivory=(6, 1, 84, 88),
                      eye=(8, 7, 86, 88), mouth=(0, 3, 9, 12), ember=(3, 7, 52, 60), belly=(5, 3, 26, 34),
                      crack=(4, 7, 52, 58), seam=(3, 7, 50, 58)),
    'charybdon': dict(obsidian=(0, 0, 13, 22), rib=(0, 1, 18, 24), bronze=(5, 3, 30, 42), ivory=(6, 1, 82, 88),
                      eye=(7, 7, 80, 86), socket=(0, 1, 9, 11), core=(7, 7, 72, 80), ember=(4, 7, 50, 58),
                      fissure=(4, 7, 50, 56), talon=(5, 7, 60, 68), horntip=(4, 7, 54, 62)),
}
# roles allowed to keep small islands (eyes, fangs, cracks are small on purpose)
SMALL = {'ignithrax': ('ivory', 'eye', 'ember', 'crack', 'seam', 'mouth'),
         'charybdon': ('ivory', 'eye', 'socket', 'core', 'ember', 'fissure', 'talon', 'horntip')}
RESTORE = {'ignithrax': (), 'charybdon': ('talon',)}   # tiny roles QEM may collapse away: voted back from the master
HOT = {'ignithrax': ('eye', 'ember', 'crack', 'seam'), 'charybdon': ('eye', 'core', 'ember', 'fissure', 'talon', 'horntip')}


def head_mask(boss, x, y, z):
    if boss == 'ignithrax':      # oblique neck plane behind the jaw hinge; keeps the swept-back horns with the head
        return (y < -345 + 0.75 * (z - 300)) & (z > 200) & (np.abs(x) < 120)
    return (y < -40) & (z > 296) & (np.abs(x) < 84)      # charybdon: skull, jaw, crown horns, inner horn ring


def assign(boss, f):
    R = ROLES[boss]; r = lambda k: R.index(k)
    x, y, z, nz, L, C, H, head = f['x'], f['y'], f['z'], f['nz'], f['L'], f['C'], f['H'], f['head']
    pale = (L > 42) & (C < 16)
    warm = (C >= 18) & (L > 20) & (H > 40) & (H < 100)
    if boss == 'ignithrax':
        lab = np.full(len(x), r('hide'))
        wing = (np.abs(x) > 105) & (z > 230) & ~head
        lab[wing & ((C >= 6.5) | (L >= 15))] = r('membrane')
        lab[wing & (L >= 25) & (C < 8.5)] = r('spar')                      # the pale low-chroma finger bones
        # molten inner leading-edge seam and belly cracks are thin lines: painted on the FINAL low-poly faces
        # (post_roles), never locked into the collapse (as master roles they pinned ~730 tiny faces and starved the body)
        # belly / chest / throat plates: the pale-tan underside of neck and chest, ahead of the hips (concept: tail dark)
        bel = ~head & ~wing & (y < 120) & (z > 95) & (L > 22) & (C < 16) & (nz < 0.35)
        lab[bel] = r('belly')
        lab[~head & ~wing & pale & (z < 70)] = r('ivory')                  # claws
        # head: mouth cavern = faces inside the gape (between the jaws, facing into it), teeth / horn tips = pale
        mouth = head & f['in_gape']
        lab[mouth] = r('mouth')
        lab[mouth & (f['gape_depth'] > 0.72)] = r('ember')                 # throat depth glows
        lab[head & pale] = r('ivory')                                        # fangs + horn tips
        lab[head & warm & (z > 330)] = r('eye')
        return lab
    lab = np.full(len(x), r('obsidian'))
    tan = (L > 18) & (C > 5) & (H > 55) & (H < 105)
    back = (y > 10) & (z > 160) & (np.abs(x) < 125) & ~head
    chest = (y < -20) & (np.abs(x) < 92) & (z > 175) & (z < 300) & ~head
    lab[tan & ~back & ~chest & ~head] = r('bronze')                         # cuffs, pauldron rims, ankle bands, belt
    spike = tan & ~head & (((np.abs(x) > 140) & (z > 335)) | ((np.abs(x) > 212) & (z > 140) & (z < 300)))
    lab[spike] = r('ivory')
    lab[spike & (f['tip'] > 0.55)] = r('horntip')
    # ribcage: tan ribs -> dark obsidian ribs; dark gaps in the centre -> molten; the albedo glow -> furnace core
    lab[chest & tan] = r('rib')
    lab[chest & ~tan & (np.abs(x) < 58) & (L < 16) & (z > 185) & (z < 275)] = r('ember')
    lab[chest & warm] = r('core')
    # back carapace: TRELLIS invented a gold shell; the concept has obsidian slabs with molten fissures in the crevices
    lab[back] = r('obsidian')
    lab[back & (f['groove_rel'] < -5) & (z > 185)] = r('fissure')
    # inner talons: the glow on the small forward claws
    lab[~head & ~back & ~chest & warm & (z < 250) & (y < 40) & (np.abs(x) > 50)] = r('talon')
    lab[~head & ~back & warm & (z > 120) & (z < 250) & (y < 0) & (np.abs(x) <= 50)] = r('ember')   # furnace crack below the core
    # head: eyes (glow), sockets (ring round the eyes), fangs / tusks (tan, low), crown horn tips (top)
    lab[head & tan & (z < 360)] = r('ivory')
    lab[head & (z > 395) & (f['tip'] > 0.5)] = r('horntip')
    lab[head & warm & (z > 330) & (z < 395)] = r('eye')
    lab[head & f['near_eye'] & (lab == r('obsidian'))] = r('socket')
    return lab


def post_roles(boss, V, F, lab, extra, region=None):
    """roles assigned on the DECIMATED mesh (UNTESTED); idempotent (re-running resets them first).
    ignithrax  seam  = THIN membrane triangles (area < 0.6 x median membrane face) sharing an edge with the dark wing
                       arm, front / inner side: a molten line along the leading edge, not shards
               crack = THIN belly triangles on the border between an odd and an even plate segment
    both       eye   = mirrored across x = 0 (faces within 6 u of a mirrored eye face), then grown by one ring of small head faces (the 1-3 face eyes read as a pixel at 600 px)
    charybdon  talon = restored where >= 25% of the nearest master samples are talon (QEM collapsed the tiny islands)
    charybdon  core  = the rib-gap ember faces within 28 u of the centre line (a blazing core, ember towards the sides)"""
    import n5lib as N
    R = ROLES[boss]; lab = lab.copy()
    c, n, ar = N.face_geom(V, F); fa, fb, _, _ = N.face_adjacency(F)
    head = np.ones(len(F), bool) if region is None else region == 1
    if boss == 'ignithrax':
        hide, mem, bel = R.index('hide'), R.index('membrane'), R.index('belly')
        lab[lab == R.index('seam')] = mem; lab[lab == R.index('crack')] = bel
        wing = (np.abs(c[:, 0]) > 105) & (c[:, 2] > 230)
        arm = wing & (lab == hide)
        thin_m = ar < 0.6 * np.median(ar[lab == mem]) if (lab == mem).any() else np.zeros(len(F), bool)
        seam = np.zeros(len(F), bool)
        for a, b in ((fa, fb), (fb, fa)):
            k = (lab[a] == mem) & arm[b] & (n[a, 1] < 0.25) & (c[a, 2] > 300) & thin_m[a]
            seam[a[k]] = True
        lab[seam] = R.index('seam')
        if 'belly_dist' in extra and (lab == bel).any():
            seg = np.floor(extra['belly_dist'] / 26.0).astype(int)
            thin_b = ar < 0.6 * np.median(ar[lab == bel])
            crack = np.zeros(len(F), bool)
            for a, b in ((fa, fb), (fb, fa)):
                k = (lab[a] == bel) & (lab[b] == bel) & (seg[a] % 2 == 1) & (seg[b] == seg[a] - 1) & thin_b[a]
                crack[a[k]] = True
            lab[crack] = R.index('crack')
        base = (hide,)
    else:
        ob = R.index('obsidian'); emb = R.index('ember')
        k = (lab == emb) & (np.abs(c[:, 0]) < 28) & (c[:, 2] > 185) & (c[:, 2] < 275) & (c[:, 1] < 0)
        lab[k] = R.index('core')
        base = (ob, R.index('socket'))
    for role in RESTORE[boss]:
        v = extra.get('vote_' + role)
        if v is not None:
            lab[(v >= 0.25) & np.isin(lab, base + (R.index('bronze'),) if boss == 'charybdon' else base)] = R.index(role)
    eye = R.index('eye')
    if (lab == eye).any():
        # mirror rule: the masters are near-symmetric in the face; an eye lost on one side in decimation is restored
        from scipy.spatial import cKDTree
        mc = c[lab == eye] * np.array([-1, 1, 1])
        dd, _ = cKDTree(mc).query(c, distance_upper_bound=6.0)
        lab[np.isfinite(dd) & head & np.isin(lab, base)] = eye
        lim = 1.5 * np.median(ar[lab == eye]) + 1e-9
        grow = np.zeros(len(F), bool)
        for a, b in ((fa, fb), (fb, fa)):
            kk = (lab[b] == eye) & np.isin(lab[a], base) & head[a] & (ar[a] <= lim)
            grow[a[kk]] = True
        lab[grow] = eye
    return lab
