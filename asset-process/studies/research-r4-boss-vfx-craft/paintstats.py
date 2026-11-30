"""paintstats.py KEY..: whole-mesh paint structure (data/paintstats.json): alpha use, colour families, lightness ladder
(HSL16 L of the top colours by area), hue count, sliver share (triangles aspect > 6) - the numbers quoted in BOSS-ANATOMY-V2."""
import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, r4lib as R
out = {}
for key in sys.argv[1:]:
    m = R.M.load(key); P, al = R.pose(key, R.stand_sid(key), 0)
    F = m['F']; V = P
    e = np.stack([np.linalg.norm(V[F[:, i]] - V[F[:, (i + 1) % 3]], axis=1) for i in range(3)], 1)
    area = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    asp = e.max(1) ** 2 / np.maximum(2 * area, 1e-6)          # longest edge / height
    drawn = (m['A'] < 254) & (m['T'] < 2)
    C = m['C'] & 0xffff; h, s, l = (C >> 10) & 63, (C >> 7) & 7, C & 127
    A = np.asarray(m['A'])
    w = area * drawn
    tot = w.sum()
    cols = {}
    for c in np.unique(C[drawn]): cols[int(c)] = float(w[C == c].sum() / tot)
    top = sorted(cols.items(), key=lambda t: -t[1])[:8]
    trans = drawn & (A > 0)
    L = l[drawn]; ww = w[drawn] / tot
    def wq(q):
        o = np.argsort(L); cw = np.cumsum(ww[o]); return int(L[o][np.searchsorted(cw, q)])
    out[key] = dict(faces=int(drawn.sum()), translucent_faces=int(trans.sum()), translucent_area=round(float(w[trans].sum() / tot), 3),
                    alpha_values=sorted(set(int(a) for a in A[trans]))[:12],
                    colours_area_90=int(np.searchsorted(np.cumsum(sorted(cols.values(), reverse=True)), 0.9) + 1),
                    hues_area_5pct=len({int((c >> 10) & 63) // 4 for c, f in cols.items() if f >= 0.05}),
                    L_p10_p50_p90=[wq(.1), wq(.5), wq(.9)], L_span_10_90=wq(.9) - wq(.1),
                    sat_median=int(np.median(s[drawn])),
                    top=[(f'h{(c >> 10) & 63} s{(c >> 7) & 7} l{c & 127}', round(f, 3)) for c, f in top],
                    sliver_share=round(float((w * (asp > 6)).sum() / tot), 3), sliver_faces=int((drawn & (asp > 6)).sum()))
    print(key, json.dumps(out[key]))
R.jdump(R.DATA / 'paintstats.json', out)
