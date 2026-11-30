"""sided.py KEY..: share of drawn face area that has a back-to-back twin (same three positions, opposite winding):
the client culls back faces, so a single-sided sheet vanishes when seen from behind."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, r4lib as R
for key in sys.argv[1:]:
    m = R.M.load(key); V = m['V']; F = m['F']; drawn = (m['A'] < 254) & (m['T'] < 2)
    pos = [tuple(V[i]) for i in range(len(V))]
    area = 0.5 * np.linalg.norm(np.cross((V[F[:, 1]] - V[F[:, 0]]).astype(float), (V[F[:, 2]] - V[F[:, 0]]).astype(float)), axis=1)
    keys = {}
    for i, f in enumerate(F):
        if not drawn[i]: continue
        a = [pos[j] for j in f]
        k = frozenset(a)
        n = np.cross(np.subtract(a[1], a[0]), np.subtract(a[2], a[0]))
        keys.setdefault(k, []).append((i, n))
    twin = np.zeros(len(F), bool)
    for k, L in keys.items():
        for x in range(len(L)):
            for y in range(x + 1, len(L)):
                if np.dot(L[x][1], L[y][1]) < 0: twin[L[x][0]] = twin[L[y][0]] = True
    # thin sheets: faces whose centroid has another face's centroid within 2 units with opposite normal (offset shells)
    tot = area[drawn].sum()
    print(f'{key:10s} back-to-back twin area {area[twin].sum() / tot:.3f}  faces {int(twin.sum())}/{int(drawn.sum())}')
