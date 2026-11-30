"""p1_build.py VARIANT -- paint the seam-locked low parts, mount them in N7's exact hero pose, encode and pack.
VARIANT: P1-B (procedural tone paint, ~4k), P1-C (TRELLIS texture remap, ~4k), P1-D (better paint at ~5.8k).
Pose/mounts are N7's (w3-boss-valkyrion-ai-n7/assemble.py + mounts.json + joint-labels via nearest vertex), so only
mesh + paint differ from the owner's N7.  Static Stage 3: N7's skeleton and stand sequence are reused read-only."""
import sys, json, colorsys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from ai3d_crisp_osrs import *
import valkyrion_config as K

W = HERE / 'work'
N7 = B / 'w3-boss-valkyrion-ai-n7'
sys.path[:0] = [str(B / x) for x in ('research-jagex-craft', 'research-boss-motion-v2', 'research-animation', 'research-clean', 'research-bosses')]
import bonecodec as codec

VARIANTS = {'P1-B': dict(tag='low', paint='proc'), 'P1-C': dict(tag='low', paint='tex'), 'P1-D': dict(tag='lowd', paint='proc')}

# ------------------------------------------------------------------ palette (Pitch A + real-boss calibration)
# (hue, sat, [L per tone light->dark])  hue on the client's 0..63 wheel; no blue hue anywhere
PAL = {
    # calibrated in-client: OSRS sat 1 already renders ~19 % saturation (olive at hue 8), so neutral metals use sat 0
    # (as N9's charcoal and Tekton's plate do); L steps follow N9 / Tekton / Sol measured ranges (calib-real.json)
    'plate': (30, 0, [26, 18, 12]),          # neutral charcoal-gunmetal: lit bevel / plate / recess
    'gold': (7, 5, [49, 38]),               # warm burnished antique gold: crest / shadowed
    'cloth': (0, 6, [31, 24, 17]),          # deep crimson: raised fold / cape / crease
    'wing': (30, 0, [56, 41, 27]),           # steel wings: tip pale -> root dark (tone 0 = farthest from the helm)
    'glow': (6, 7, [66]),                   # glowing amber visor / crystals
    'visor': (0, 0, [3]),                   # pure-black recessed slit walls
    'under': (2, 2, [10]),                  # deep recessed inner mail / joints
    'blade': (30, 0, [19, 12]),              # glaive blade steel
    'core': (30, 0, [26]),                   # buckler diamond boss
}
# texture-remap ranges for P1-C: (hue, sat, Lmin, Lmax)
TEXR = {'plate': (30, 0, 11, 28), 'gold': (7, 5, 35, 57), 'cloth': (0, 6, 15, 32), 'wing': (30, 0, 26, 58),
        'glow': (6, 7, 60, 72), 'visor': (0, 0, 2, 6), 'under': (2, 2, 8, 13), 'blade': (30, 0, 9, 22), 'core': (30, 0, 18, 32)}


def paint_proc(part, V, F, L):
    mats = K.PARTS[part]['materials']; out = np.zeros(len(F), int)
    for i, (m, t) in enumerate(zip(L // 8, L % 8)):
        h, s, ls = PAL[mats[m]]
        out[i] = pack(h, s, ls[min(t, len(ls) - 1)])
    return out


def paint_tex(part, V, F, L):
    d = np.load(W / f'{part}-dense.npz')
    dl = np.load(W / f'{part}-tone.npz')['L']
    # per low face: area-weighted texture colour of the dense faces of the SAME seam-locked label
    (col,) = dense_to_low(d['V'], d['F'], [d['C']], V, F, low_lab=L, dense_lab=dl, k=10)
    lum = srgb_lab(col)[:, 0]
    mats = K.PARTS[part]['materials']; mat = L // 8
    # smooth over same-label low neighbours (2 passes) so the texture reads as broad shading, not speckle
    fa, fb, _, _ = face_adjacency(F); same = L[fa] == L[fb]
    for _ in range(2):
        acc = lum.copy(); cnt = np.ones(len(F))
        np.add.at(acc, fa[same], lum[fb[same]]); np.add.at(cnt, fa[same], 1)
        np.add.at(acc, fb[same], lum[fa[same]]); np.add.at(cnt, fb[same], 1)
        lum = acc / cnt
    out = np.zeros(len(F), int)
    for i, m in enumerate(mats):
        sel = mat == i
        if not sel.any(): continue
        h, s, lo, hi = TEXR[m]
        p5, p95 = np.percentile(lum[sel], [5, 95]) if sel.sum() > 8 else (lum[sel].min(), lum[sel].max() + 1e-6)
        t = np.clip((lum[sel] - p5) / max(p95 - p5, 1e-6), 0, 1)
        l = lo + t * (hi - lo)
        step = 4 if hi - lo > 12 else 3
        l = lo + np.round((l - lo) / step) * step
        out[sel] = pack(h, s, np.round(l).astype(int))
    return out


# ------------------------------------------------------------------ N7 hero pose (copied from N7 assemble.py)
def native(v): return np.array(v)[..., [0, 2, 1]] * [1, -1, 1]
def scaled(v): return (np.array(v) + [0, 0, .502]) * 462
def arm(p, s):
    elbow = np.array([s * .22, -.052, .095]); r = Rotation.from_euler('x', -48, degrees=True)
    return elbow + r.apply(p - elbow)
J = dict(glaive=arm(np.array([-.322, -.113, -.013]), -1), buckler=arm(np.array([.263, -.114, .053]), 1))


def group(p):
    x, y, z = p; a = abs(x); s = 'R' if x < 0 else 'L'
    if z > .239 and (a < .077 or z > .326): return 'greathelm'
    if z < .248 and y > max(.019, .039 - .19 * z) and (a < .17 - .25 * z or z < -.09): return 'cape1' if z > .01 else 'cape2' if z > -.20 else 'cape3'
    if z > -.085 and a > max(.087, .10 + (.202 - z) * .64):
        return s + ('shoulder' if z > .173 else 'upper' if a < .215 else 'forearm' if a < .275 else 'hand')
    if z < -.074:
        if a < .048 and z > -.29 and y < -.061: return 'tabard'
        return s + ('hip' if z > -.255 else 'knee' if z > -.422 else 'plant')
    return 'neck' if z > .218 else 'cuirass' if z > .010 else 'pelvis'


def snap(V, F):
    scope = {'np': np, 'N': lib}
    src = (B / 'research-npc-n5-ai3d-to-osrs' / 'trellis_to_osrs.py').read_text()
    exec(src[src.index('def snap('):src.index('def encode(')], scope)
    return scope['snap'](V, F)


def build(variant):
    cfg = VARIANTS[variant]; out = HERE / variant; out.mkdir(exist_ok=True)
    verts, faces, colors, parts, skins, labs = [], [], [], [], [], []
    for part in K.PARTS:
        d = np.load(W / f'{part}-{cfg["tag"]}.npz'); v = d['V'].copy(); f = d['F']; L = d['L']
        col = paint_proc(part, v, f, L) if cfg['paint'] == 'proc' else paint_tex(part, v, f, L)
        if part == 'apose-body':
            g = [group(p) for p in v]
            for i, p in enumerate(v):
                if g[i].startswith('cape'): v[i, 1] += .15 * min(.5, max(0, .20 - p[2]))
                if g[i].endswith(('forearm', 'hand')): v[i] = arm(p, np.sign(p[0]))
            sk = ['body'] * len(v)
        elif part == 'glaive':
            v = Rotation.from_euler('y', -19, degrees=True).apply(v) + J['glaive']; sk = ['glaive'] * len(v)
        else:
            v = Rotation.from_euler('z', 39, degrees=True).apply(v * .263) + J['buckler'] + [.055, -.109, 0]; sk = ['buckler'] * len(v)
        faces.extend((f + len(verts)).tolist()); verts.extend(scaled(v)); colors.extend(col.tolist())
        parts.extend([part] * len(f)); skins.extend(sk); labs.extend((L + 100 * list(K.PARTS).index(part)).tolist())
    V = np.array(verts); F = np.array(faces); skins = np.array(skins, dtype=object)
    V, moved = snap(V, F); V = V.astype(int)
    V[:, 2] -= V[skins == 'body', 2].min()
    mounts = json.loads((N7 / 'mounts.json').read_text())
    for name, delta in mounts.items():
        V[skins == name] += delta
    # joint labels: nearest N7 final vertex of the body (N7 mesh.json is in this same scaled frame)
    n7 = json.loads((N7 / 'mesh.json').read_text()); n7v = np.array(n7['V']); n7s = np.array(json.loads((N7 / 'joint-labels.json').read_text()))
    body = ~np.isin(n7s, ['glaive', 'buckler'])
    idx = cKDTree(n7v[body]).query(V[skins == 'body'])[1]
    skins[skins == 'body'] = n7s[body][idx]
    names = [j['name'] for j in json.loads((N7 / 'skeleton.json').read_text())['joints']]
    model = dict(vertices=native(V).tolist(), faces=F.tolist(), colors=[int(c) for c in colors],
                 vertex_skins=[names.index(s) for s in skins], priority=0)
    raw = codec.encode_model(model, hints=False); back = codec.decode_model(raw)
    for k in model: assert np.array_equal(back[k], model[k]), k
    (out / 'valkyrion.bin').write_bytes(raw)
    np.savez(out / 'mesh.npz', V=V, F=F, C=np.array(colors), L=np.array(labs), parts=np.array(parts))
    sub = dict(name=f'Valkyrion {variant}', size=3, scale=[128, 128], models=['valkyrion.bin'], ambient=0, contrast=0, zbuffer=True,
               stand=29780, walk=29781, bases={'2977': str(N7 / 'skeleton' / 'base_2977.dat')},
               sequences={'29780': str(N7 / 'seq_stand'), '29781': str(N7 / 'seq_walk')})
    (out / 'submission.json').write_text(json.dumps(sub, indent=1))
    log(variant, 'tris', len(F), 'colours', len(set(colors)), 'snap moved', moved, lib.topo(V.astype(float), F))
    return out


if __name__ == '__main__':
    for v in (sys.argv[1:] or VARIANTS):
        build(v)
