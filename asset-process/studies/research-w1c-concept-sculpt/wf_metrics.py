"""wf_metrics.py: construction + render measures for the D0.6 shootout -> data/workflow-metrics.json.  P -I wf_metrics.py

Mesh (from the exported .bin, as the client reads it):
  tris, vertices, flat-shaded share, colours, PLATES (edge-connected regions of one colour),
  slivers (longest edge / height over it > 6), size hierarchy (triangle area p95/p5),
  REGULARITY = coefficient of variation of edge length (low = uniform tube-like spacing),
  folds: share of interior edges whose dihedral is 35-60 deg (hard-read bevelled folds) and > 60 deg.
Render (3x client crops, the same lens for every subject): edge density (|grad L| > 6) and flat-patch count per
10k px inside the subject, measured exactly as concept_check's DETAIL axis. Real Vorkath head / Kragox head and
Torva / Oathplate bodies are measured the same way (head crops: the subject's front-most 22% box).
"""
import json, math, sys, collections
from pathlib import Path
import numpy as np
from PIL import Image
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[1] / 'tools'))
import osrscache as OC
import concept_check as CC
import pr_forensics as PF

WF = HERE / 'work/wf'; RN = WF / 'render'


def mesh_measures(V, F, colors, rtypes=None):
    V = np.asarray(V, float); F = np.asarray(F, int)
    N, area = PF.tri_normals(V, F)
    e = np.stack([np.linalg.norm(V[F[:, 1]] - V[F[:, 0]], axis=1), np.linalg.norm(V[F[:, 2]] - V[F[:, 1]], axis=1),
                  np.linalg.norm(V[F[:, 0]] - V[F[:, 2]], axis=1)], 1)
    longest = e.max(1); height = 2 * area / np.maximum(longest, 1e-9)
    sliver = (longest / np.maximum(height, 1e-9)) > 6
    adj = PF.face_adjacency(F)
    dih = []; same = collections.defaultdict(list)
    for (u, v), fl in adj.items():
        if len(fl) == 2:
            a, b = fl
            dih.append(math.degrees(math.acos(float(np.clip(N[a] @ N[b], -1, 1)))))
            if colors[a] == colors[b]:
                same[a].append(b); same[b].append(a)
    dih = np.array(dih)
    seen = np.zeros(len(F), bool); plates = 0
    for i in range(len(F)):
        if seen[i]: continue
        plates += 1; st = [i]; seen[i] = True
        while st:
            k = st.pop()
            for j in same[k]:
                if not seen[j]: seen[j] = True; st.append(j)
    el = e.ravel()
    ok = area > 1e-6
    return dict(tris=int(len(F)), vertices=int(len(V)), colours=len(set(colors)), plates=plates,
                flat_share=round(float(np.mean([r == 1 for r in rtypes])) if rtypes else 0.0, 3),
                sliver_share=round(float(sliver[ok].mean()), 3),
                area_p95_p5=round(float(np.percentile(area[ok], 95) / max(np.percentile(area[ok], 5), 1e-6)), 1),
                edge_cv=round(float(el.std() / el.mean()), 3),
                fold_35_60=round(float(((dih >= 35) & (dih <= 60)).mean()), 3), fold_gt60=round(float((dih > 60).mean()), 3),
                fold_lt10=round(float((dih < 10).mean()), 3))


def bin_measures(path):
    m = OC.decode_model(Path(path).read_bytes())
    return mesh_measures(m['vertices'], m['faces'], m['colors'], m['render_types'])


def real_measures(kind, i):
    if kind == 'npc':
        d, g, _ = PF.npc_mesh(i)
    else:
        d, g, _ = PF.item_mesh(i)
    return g


def head_region(g, frac=0.22, front=-1):
    """faces of the front-most part (the head) of a real creature: front = -1 means -z end."""
    V = np.asarray(g['vertices'], float); F = np.asarray(g['faces'], int)
    c = V[F].mean(1); z = c[:, 2] * (1 if front < 0 else -1)
    centre_x = np.abs(c[:, 0]) < 0.35 * (V[:, 0].max() - V[:, 0].min()) / 2 + 60
    sel = (z <= z.min() + frac * (z.max() - z.min())) & centre_x
    return V, F[sel], [g['colors'][i] for i in np.nonzero(sel)[0]]


def render_detail(path, bg=None):
    im = np.asarray(Image.open(path).convert('RGB'))
    bgc = np.array(bg) if bg is not None else im[0, 0]
    m = (im != bgc).any(2)
    ic, kc = CC.crop_scaled(im, m, 300)
    g, hf, inner = CC.detail_maps(ic, kc)
    return dict(edge_density=round(float((g[inner] > 6).mean()), 3), patches_per_10k=round(CC.patch_count(ic, inner), 1))


def main():
    out = {}
    for w in 'ABC':
        out[f'{w}-head'] = bin_measures(WF / f'{w}-head.bin')
        out[f'{w}-cuirass'] = bin_measures(WF / f'{w}-cuirass-labelled.bin')
    for name, kind, i, crop in [('vorkath-head', 'npc', 8061, 'head'), ('torva-body', 'item', 26384, None), ('oathplate-body', 'item', 30753, None)]:
        g = real_measures(kind, i)
        if crop:
            V, F, cols = head_region(g)
            out[name] = mesh_measures(V, F, cols)
        else:
            out[name] = mesh_measures(g['vertices'], g['faces'], g['colors'], g['render_types'])
    m = OC.decode_model((HERE.parents[0] / 'boss-kragox/kragox-final.bin').read_bytes())
    g = dict(vertices=m['vertices'], faces=m['faces'], colors=m['colors'])
    V, F, cols = head_region(g)
    out['kragox-head'] = mesh_measures(V, F, cols)
    # render crispness (3x front 3/4 crops made by board03.py)
    for f in sorted((RN / 'crops').glob('*.png')) if (RN / 'crops').is_dir() else []:
        out.setdefault('render', {})[f.stem] = render_detail(f)
    (HERE / 'data/workflow-metrics.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    for k, v in out.items():
        print(k, v)


if __name__ == '__main__':
    main()
