"""p1_metrics.py -- honest measurements for every candidate, the N7/N9 baselines and real bosses.  Writes metrics.json.
None of these numbers is acceptance; the sawtooth index in particular did NOT separate real Jagex from N7 (calib)."""
import sys, json, subprocess
from pathlib import Path
import numpy as np
from ai3d_crisp_osrs import *
sys.path[:0] = [str(B / x) for x in ('research-jagex-craft', 'research-boss-motion-v2', 'research-animation', 'research-clean', 'research-bosses')]
sys.path.insert(0, str(B.parent / 'tools'))
import bonecodec as codec, cleancheck as CC, osrscache as OC
import inscene_boss as I

THICK = r'''
import sys, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
src, dst = sys.argv[sys.argv.index('--')+1:]
d=np.load(src); V=d['V']; F=d['F']; C=d['C']; N=d['N']
tree=BVHTree.FromPolygons(V.tolist(), F.tolist(), all_triangles=True)
out=np.full(len(C), np.nan)
for i,(c,n) in enumerate(zip(C,N)):
    loc,_,idx,dist=tree.ray_cast(Vector(c-n*1e-3), Vector(-n), 200.0)
    if loc is not None: out[i]=dist+1e-3
np.save(dst, out)
'''


def wing_thickness(V, F, tag, keep=None):
    """median local thickness (game units, ray along -normal) of helm-wing faces in the shared N7 frame: z above 80 %
    of the body height, 22 < |x| < 100 u, |y| < 70 u.  keep: per-face mask excluding glaive/buckler faces (by joint label)."""
    c, n, a = face_geom(V, F)
    zt = np.percentile(V[:, 2] if keep is None else V[np.unique(F[keep])][:, 2], 99.5)
    sel = (c[:, 2] > 0.80 * zt) & (np.abs(c[:, 0]) > 22) & (np.abs(c[:, 0]) < 100) & (np.abs(c[:, 1]) < 70)
    if keep is not None: sel &= keep
    if sel.sum() < 4: return None
    tmp = HERE / 'work' / f'thick-{tag}.npz'; np.savez(tmp, V=V, F=F, C=c[sel], N=n[sel])
    sc = HERE / 'work' / 'thick.py'; sc.write_text(THICK)
    out = HERE / 'work' / f'thick-{tag}.npy'
    subprocess.run([BLENDER, '-b', '--python-exit-code', '1', '-P', str(sc), '--', str(tmp), str(out)], capture_output=True, check=True)
    t = np.load(out); t = t[np.isfinite(t)]
    return dict(faces=int(sel.sum()), median=float(np.median(t)), p25=float(np.percentile(t, 25)), p75=float(np.percentile(t, 75)))


def measure(tag, V, F, col, m=None, keep=None):
    V = np.asarray(V, float); F = np.asarray(F); col = np.asarray(col)
    h, s, l = (col >> 10) & 63, (col >> 7) & 7, col & 127
    c, n, a = face_geom(V, F); w = a / a.sum()
    sun = n @ (np.array([-.44, -.48, .76]) / np.linalg.norm([-.44, -.48, .76]))   # N7 finish.py light, z-up frame
    corr = float(np.corrcoef(sun, l)[0, 1]) if l.std() > 0 else 0.0
    _, lab = np.unique(col, return_inverse=True)
    t = lib.topo(V, F)
    out = dict(tag=tag, tris=int(len(F)), verts=t['verts'], colours=int(len(np.unique(col))), open_edges=t['open_edges'],
               nonmanifold_edges=t['nonmanifold_edges'], shells=t['shells'], sliver_share=t['sliver_share'],
               L_le12_area=float(w[l <= 12].sum()), blue_hue_area=float(w[(h >= 30) & (h <= 46) & (s >= 1)].sum()),
               painted_light_corr=corr, **sawtooth(V, F, lab))
    if m is not None:
        mm = dict(m)
        for k in ['alpha', 'priorities', 'depth', 'render_types', 'face_skins']: mm[k] = mm.get(k) or [0] * len(mm['faces'])
        st, off = CC.measure(CC.cl.from_mesh(mm, tag)); outside, lines = CC.report(tag, st, CC.bands(), quiet=True)
        out['cleancheck_inside'] = 7 - len(outside); out['cleancheck_outside'] = list(outside); out['splotch'] = float(st['splotch'])
    out['wing_thickness'] = wing_thickness(V, F, tag.replace(' ', '_'), keep) if keep is not None else None
    return out


def from_bin(path):
    m = codec.decode_model(Path(path).read_bytes()); v = np.array(m['vertices'], float)
    return np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1), np.array(m['faces']), np.array(m['colors']), m


if __name__ == '__main__':
    res = []
    for tag, p in [('N7 baseline', B / 'w3-boss-valkyrion-ai-n7' / 'valkyrion.bin'), ('N9', B / 'w3-boss-valkyrion-n9-hybrid' / 'valkyrion.bin'),
                   ('P1-B', HERE / 'P1-B' / 'valkyrion.bin'), ('P1-C', HERE / 'P1-C' / 'valkyrion.bin'), ('P1-D', HERE / 'P1-D' / 'valkyrion.bin')]:
        if p.exists():
            V, F, col, m = from_bin(p)
            names = [j['name'] for j in json.loads((p.parent / 'skeleton.json' if (p.parent / 'skeleton.json').exists() else B / 'w3-boss-valkyrion-ai-n7' / 'skeleton.json').read_text())['joints']]
            sk = np.array([names[i] for i in m['vertex_skins']]); prop = np.isin(sk, ['glaive', 'buckler'])
            res.append(measure(tag, V, F, col, m, keep=~prop[F].any(1))); log(res[-1])
    for npc in [12821, 14176, 7541]:
        d = I.Q.L.npc_def(npc); V = []; F = []; C = []
        for mid in d['models']:
            mm = OC.model(mid); F += [[q + len(V) for q in f] for f in mm['faces']]; C += list(mm['colors']); V += list(mm['vertices'])
        v = np.array(V, float); res.append(measure(f"{d['name']} ({npc})", np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1), F, C)); log(res[-1])
    red = {}
    for f in sorted((HERE / 'work').glob('*-low*.json')):
        red[f.stem] = json.loads(f.read_text())
    lines = []
    for r in res:
        wt = r['wing_thickness']
        lines.append(f"{r['tag']:<22} tris {r['tris']:>5}  colours {r['colours']:>3}  open {r['open_edges']:>4}  non-manifold {r['nonmanifold_edges']:>3}  shells {r['shells']:>3}  "
                     f"slivers {100 * r['sliver_share']:5.1f}%  L<=12 {100 * r['L_le12_area']:5.1f}%  blue-hue {100 * r['blue_hue_area']:4.1f}%  light-corr {r['painted_light_corr']:+.2f}  "
                     f"seam-zigzag {100 * r['sawtooth_share']:4.1f}%  " + (f"cleancheck {r['cleancheck_inside']}/7  splotch {100 * r['splotch']:.1f}%  " if 'splotch' in r else '')
                     + (f"top-wing thickness median {wt['median']:.1f} u" if wt else ''))
    (HERE / 'metrics.json').write_text(json.dumps(dict(models=res, reduce=red, board_lines=lines), indent=1, default=float))
    print('\n'.join(lines))
