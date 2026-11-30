"""tipcurve.py KEY SID [BONES]: per cycle, tip (longest-path vertex) height and vertical speed, and (weighted, with BONES = weapon bones)
body participation = mean displacement from idle of non-weapon vertices / of weapon vertices at the apex."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, r4lib as R
key, sid = sys.argv[1], int(sys.argv[2])
r = R.M.track(key, sid); pc = R.M.per_cycle(r); Ps = np.array([r['poses'][k] for k in pc])
P0, _ = R.pose(key, R.stand_sid(key), 0); top = P0[:, 1].max()
tip = int(np.argmax(np.linalg.norm(np.diff(Ps, axis=0), axis=2).sum(0)))
h = Ps[:, tip, 1] / top * 100; v = np.r_[0, np.diff(h)]
sp = np.r_[0, np.linalg.norm(np.diff(Ps[:, tip], axis=0), axis=1)]; apex = int(np.argmax(sp))
print(f'{key} {sid} tip v{tip} apex c{apex} | tip height % top (every 2nd cycle):', ' '.join(f'{x:.0f}' for x in h[::2]))
print('   fastest DOWN step %.1f%%/c at c%d, fastest UP step %.1f%%/c at c%d' % (v.min(), int(np.argmin(v)), v.max(), int(np.argmax(v))))
if len(sys.argv) > 3:
    m = R.M.load(key); dom = np.array([max(w, key=lambda t: t[1])[0] if w else -1 for w in m['W']])
    wv = np.isin(dom, [int(b) for b in sys.argv[3].split(',')])
    d = np.linalg.norm(Ps - P0[None], axis=2)
    print('   body participation at apex %.2f, mean over attack %.2f' % (d[apex, ~wv].mean() / d[apex, wv].mean(), (d[:, ~wv].mean(1) / np.maximum(d[:, wv].mean(1), 1e-6)).mean()))
