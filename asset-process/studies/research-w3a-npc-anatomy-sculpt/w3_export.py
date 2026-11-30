"""w3_export.py: posed opaque meshes -> work/posed/<key>.npz for Blender (V game units (x,h,z), F, rgb per face,
shell label per face, slit flag per face, head flag per face).  PRIVATE (cache-derived)."""
import sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import w3lib as W, npc_form_audit as A
from scipy.spatial import cKDTree
out = HERE / 'work/posed'; out.mkdir(parents=True, exist_ok=True)
keys = sys.argv[1:] or (W.REAL_KEYS + W.OURS_KEYS)
for k in keys:
    if k == 'eldric': continue
    p = W.posed(k); F = p['F'][p['form']]; V = p['V']
    _, _, _, _, area = A.tri_geom(V, F); ok = area > 1e-9; F = F[ok]; area = area[ok]
    C = p['C'][p['form']][ok]
    rgb = np.array([W.hsl_rgb(c) for c in C], float) / 255
    H = float(np.ptp(V[np.unique(F), 1]))
    Fw = A.weld(V, F); lab = A.shells_of(Fw, Fw.max() + 1)
    # per-face slit: face centroid distance to nearest OTHER shell sample
    pts, fidx = A.sample_points(V, F, area, 30000)
    tree = cKDTree(pts); plab = lab[fidx]
    cen = V[F].mean(1)
    d, j = tree.query(cen, k=64)
    dn = np.where(plab[j] != lab[:, None], d, np.inf).min(1)
    touch = max(1.5, 0.004 * H) + 0.75 * np.sqrt(area.sum() / len(pts))
    slit = (dn > touch) & (dn <= 0.025 * H + 0.75 * np.sqrt(area.sum() / len(pts)))
    h, _ = W.head_mask(k)
    head = (h[F].sum(1) >= 2) if h is not None else np.zeros(len(F), bool)
    np.savez(out / f'{k}.npz', V=V, F=F, rgb=rgb, shell=lab, slit=slit, head=head, H=H)
    print(k, len(F), 'shells', lab.max() + 1, 'slit faces', int(slit.sum()))
