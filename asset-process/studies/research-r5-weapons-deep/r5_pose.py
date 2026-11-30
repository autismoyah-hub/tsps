"""Part B combat-pose orientation: bind-pose axes + what leads in the real attack/block (posed by the client).
Writes data/pose.json. UNTESTED rules are derived from it in WEAPONS-ANATOMY-V2.md."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json
from pathlib import Path
import numpy as np
R5 = Path(__file__).resolve().parent
sys.path[:0] = [str(R5), _AP.fix(r'<ROOT>\tools'), str(R5.parent / 'research-weapons-craft')]
import wlib as W
from posedump import dump, locate
from r5_measure import ITEMS, load
from autopsy import CAL

HAND27 = np.array([-30.8, 96.3, 0.7]); HAND28 = np.array([30.8, 96.3, 0.7])
FL = np.array([1, -1, 1])


def bind_axes(V, cls):
    c, vec, lo, hi = W.pca(V)
    ax, br, th = vec[:, 0], vec[:, 1], vec[:, 2]
    hand = HAND28 if cls == 'shield' else HAND27
    P = (V - c) @ ax
    far = V[np.argmax(np.abs(P))]
    # head = the end farther from the hand along the axis
    if (far - hand) @ ax < 0 and abs((V[np.argmax(P)] - hand) @ ax) < abs((V[np.argmin(P)] - hand) @ ax):
        ax = -ax
    ends = [V[np.argmax((V - c) @ ax)], V[np.argmin((V - c) @ ax)]]
    head = ends[0] if np.linalg.norm(ends[0] - hand) > np.linalg.norm(ends[1] - hand) else ends[1]
    if (head - c) @ ax < 0: ax = -ax
    return dict(c=c, ax=ax, br=br, th=th, head=head)


def name_dir(v):
    i = int(np.argmax(np.abs(v)))
    return ('+' if v[i] > 0 else '-') + 'xyz'[i] + f' ({abs(v[i]):.2f})'


def main():
    out = {}
    from r5_measure import FIX
    for key, label, cls, src in ITEMS + [('calderafix', 'Caldera R5 fix copy (UNTESTED)', 'bow', FIX)]:
        m, A, keep = load(src)
        V = A['V']
        b = bind_axes(V, cls)
        rec = dict(label=label, cls=cls, head_dir=name_dir(b['ax']), broad_dir=name_dir(b['br']), thin_dir=name_dir(b['th']),
                   head=b['head'].round(1).tolist())
        if key.startswith('caldera'):
            seqs = dict(attack=426)
        elif cls == 'shield':
            seqs = dict(block=1156)
        else:
            iid = src
            an = W.anims(iid)
            seqs = dict(attack=W.BY_ID[iid]['attack'])
        spec = f'model:{src}@weapon' if isinstance(src, Path) else (f'item:{src}')
        Vc = np.array(m['vertices'], float); Fc = np.array(m['faces'])
        for nm, seq in seqs.items():
            import subprocess, ast, re
            sys.path.insert(0, str(R5.parent / 'research-jagex-craft'))
            import equip_board as E
            info = subprocess.check_output([E.POSE, E.CACHE, 'info', str(seq)], text=True)
            n = len(ast.literal_eval(re.search(r'lengths=(\[[^\]]+\])', info)[1]))
            d = dump([spec], seq, list(range(n)))
            nf = len(Fc)
            tips, brs, ths, axs, nrm = [], [], [], [], []
            for f in range(n):
                Vp, Fp = d[0][f]
                s, r = locate(Vp, Fp, m)
                assert r < 2.5, (key, f, s, r)
                wt = Vp[Fp[s:s + nf]]
                T = np.linalg.lstsq(np.c_[Vc[Fc].reshape(-1, 3), np.ones(nf * 3)], wt.reshape(-1, 3), rcond=None)[0]
                L3 = T[:3]                                   # linear part, client coords
                tipc = np.r_[b['head'] * FL, 1] @ T
                tips.append(tipc * FL)
                for lst, v in ((brs, b['br']), (ths, b['th']), (axs, b['ax'])):
                    w = (v * FL) @ L3; w = w / np.linalg.norm(w); lst.append(w * FL)
            tips = np.array(tips); brs = np.array(brs); ths = np.array(ths); axs = np.array(axs)
            vel = np.diff(np.r_[tips, tips[:1]], axis=0)       # loop
            sp = np.linalg.norm(vel, axis=1)
            u = vel / np.maximum(sp, 1e-9)[:, None]
            wgt = sp / max(sp.sum(), 1e-9)
            lead = dict(broad=float((np.abs((u * brs).sum(1)) * wgt).sum()), thin=float((np.abs((u * ths).sum(1)) * wgt).sum()),
                        axis=float((np.abs((u * axs).sum(1)) * wgt).sum()))
            rec[nm] = dict(seq=seq, frames=n, tip_path=tips.round(1).tolist(), tip_speed=sp.round(1).tolist(),
                           lead={k: round(v, 2) for k, v in lead.items()},
                           thin_vs_front=[round(float(-t[2]), 2) for t in ths],     # plate normal . (-z) facing
                           thin_vs_out=[round(float(t[0]), 2) for t in ths])
        out[key] = rec
        lr = {k: v.get('lead') for k, v in rec.items() if isinstance(v, dict) and 'lead' in v}
        print(f'{key:10s} head {rec["head_dir"]:12s} broad {rec["broad_dir"]:12s} thin {rec["thin_dir"]:12s} lead {lr}')
    (R5 / 'data/pose.json').write_text(json.dumps(out, indent=1, default=float))


if __name__ == '__main__':
    main()
