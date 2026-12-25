"""Find tail angles that put the palm on a target without the tail going through the trunk or head."""
import numpy as np, math
src = open('build.py', encoding='utf8').read().replace("m.save('model.bin')", "")
exec(src)
TL = {'tail0','tail1','tail2','tail3','tail4','tail5','thand','grip'}
PT = [(np.array(p, float), l) for p, l in zip(s.P, s.L) if l in TL]
def pts(p):
    out = []
    for j in TL:
        P = np.array([q for q, l in PT if l == j]); M, t = R.frame(p, j); out.append(P @ M.T + t)
    return np.concatenate(out)
def solve(basep, target, x0, bounds, yawv=True, rounds=6000, tilt=0, seed=1):
    rng = np.random.default_rng(seed); x0 = np.array(x0, float)
    lo, hi = np.array([b[0] for b in bounds], float), np.array([b[1] for b in bounds], float)
    def pose(x):
        p = dict(basep)
        for i, j in enumerate(TAILS): p[j] = (x[i], x[5 + i], 0)
        p = root_of(p)
        level(p, tilt=x[10])
        return p
    def f(x):
        p = pose(x); w = R.world(p, 'thand', PALM)
        Q = pts(p)
        head = R.world(p, 'head', (0, 200, -125))
        M, tr = R.frame(p, 'loin'); L = (Q - tr) @ M
        inbody = ((np.abs(L[:, 0]) < 30) & (L[:, 2] > -50) & (L[:, 2] < 62) & (L[:, 1] < 188) & (L[:, 1] > 90)).sum()
        inhead = (np.linalg.norm(Q - head, axis=1) < 42).sum()
        floor = max(0, -Q[:, 1].min())
        return np.linalg.norm(w - target) + inbody * 3 + inhead * 4 + floor * 3 + .06 * np.abs(x - x0).sum() + .1 * np.abs(np.diff(x[:5])).sum()
    best = (f(x0), np.array(x0, float))
    for k in range(rounds):
        w = 1. if k < rounds * .4 else .3 if k < rounds * .75 else .08
        x = np.clip(best[1] + rng.normal(size=len(x0)) * (hi - lo) * w * .12 * (rng.random(len(x0)) < .5), lo, hi)
        v = f(x)
        if v < best[0]: best = (v, x)
    p = pose(best[1])
    print('target', target, 'got', [int(v) for v in R.world(p, 'thand', PALM)], 'score', int(best[0]))
    print('pitch', [int(round(v)) for v in best[1][:5]], 'yaw', [int(round(v)) for v in best[1][5:10]], 'tilt', int(round(best[1][10])))
B = [(-110, 30)] + [(-50, 50)]*4 + [(-30, 30)]*5 + [(-60, 60)]
def strip(p):
    return {k: v for k, v in p.items() if k not in TAILS + ['tail0', 'thand', 'crown', 'grip']}
B = [(-120, 30)] + [(-60, 60)]*4 + [(-70, 70)]*5 + [(-60, 60)]
B = [(-120, 30)] + [(-60, 60)]*4 + [(-40, 40)]*5 + [(-60, 60)]
def cur(P): return [P['tail1'][0]*2 if 'tail0' not in P else P['tail1'][0]*2] + [P[j][0] for j in TAILS[1:]]
B = [(-130, 30)] + [(-60, 60)]*4 + [(-70, 70)]*5 + [(-60, 60)]
B = [(-130, 30)] + [(-60, 60)]*4 + [(-75, 75)]*5 + [(-60, 60)]
for t in ([-95., 60, -215], [-110., 75, -190]):
    for sd in (1, 2):
        solve(strip(F3), np.array(t), [-125, -40, 30, 40, 40, -69, 13, 8, 8, -1, -30], B, seed=sd, rounds=9000)
