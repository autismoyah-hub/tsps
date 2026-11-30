"""bones.py KEY: per dominant bone (weighted) or label (classic): vertex count, centroid, extent, mean colour L (to find weapon parts)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, r4lib as R
key = sys.argv[1]; m = R.M.load(key); P, _ = R.pose(key, R.stand_sid(key), 0)
dom = np.array([max(w, key=lambda t: t[1])[0] if w else -1 for w in m['W']]) if m['weighted'] else m['L']
for b in np.unique(dom):
    s = dom == b; Q = P[s]
    print(b, int(s.sum()), np.round(Q.mean(0)).astype(int).tolist(), np.round(np.ptp(Q, 0)).astype(int).tolist())
