"""What a weapon is made of from hand to tip, in numbers: ours against real ones of 2022 and later (craft/gear.md, Weapons).
All of it is read off the worn male model, laid along its own long axis (butt 0, tip 1), seen on its broad side."""
from collections import Counter, defaultdict
import numpy as np
from PIL import Image, ImageDraw
from .tells import _roots


def lie(m, grip=None):
    """The weapon laid down: (points: along, across, thick; faces; colours). along runs from the end nearer the hand to the other."""
    from . import gear
    d = m.solid(); V = gear.up(m.V); F = m.F[d]; C = m.C[d]; T = V[F]; A = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; k = A > 1e-6; F, C, T, A = F[k], C[k], T[k], A[k]
    P = T.mean(1); c = (P * A[:, None]).sum(0) / A.sum(); X = V[np.unique(F)] - c; w, U = np.linalg.eigh(np.cov((P - c).T, aweights=A)); U = U[:, ::-1].copy()
    Q = (V - c) @ U; used = np.unique(F); h = float(((gear.HAND if grip is None else np.array(grip)) - c) @ U[:, 0]); lo, hi = Q[used, 0].min(), Q[used, 0].max()
    if h - lo > hi - h: Q[:, 0] *= -1; h, lo, hi = -h, -hi, -lo
    Q[:, 0] -= lo; Q[:, 1] -= Q[used, 1].mean(); return Q, F, C, A, (h - lo) / (hi - lo), hi - lo


def paint(c): return c >> 10, min(c >> 7 & 7, 7)


def families(C, A):
    """Paints that a player tells apart: colours within 3 hues and 2 steps of saturation (greys: any hue) are one. -> family of every face, biggest first"""
    cs = Counter()
    for c, a in zip(C.tolist(), A): cs[c >> 7] += a
    fam, seeds = {}, []
    for q, _ in cs.most_common():
        h, s = q >> 3, q & 7
        for i, (H, S) in enumerate(seeds):
            if (s <= 1 and S <= 1) or (min(abs(h - H), 64 - abs(h - H)) <= 3 and abs(s - S) <= 2 and (s <= 1) == (S <= 1)): fam[q] = i; break
        else: fam[q] = len(seeds); seeds.append((h, s))
    return np.array([fam[c >> 7] for c in C.tolist()])


def stroke(m, grip=None, n=48):
    Q, F, C, A, hand, L = lie(m, grip); V = m.V; key = {}; W = np.array([key.setdefault(tuple(v), len(key)) for v in V.tolist()]); at = {}; S = A.sum()
    r = _roots(len(F), [(i, at.setdefault(int(v), i)) for i, f in enumerate(W[F]) for v in f]); sh = defaultdict(float)
    for k, a in zip(r, A): sh[k] += a / S
    N = np.cross(Q[F[:, 1]] - Q[F[:, 0]], Q[F[:, 2]] - Q[F[:, 0]]); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; E = defaultdict(list)
    for i, f in enumerate(W[F]):
        for a, b in ((0, 1), (1, 2), (2, 0)): E[min(f[a], f[b]), max(f[a], f[b])].append(i)
    nb = [(x[0], j) for x in E.values() for j in x[1:]]; pl = Counter(); pr = _roots(len(F), [(i, j) for i, j in nb if N[i] @ N[j] > np.cos(np.radians(10))])
    for k, a in zip(pr, A): pl[k] += a / S
    fam = families(C, A); fs = np.array([A[fam == i].sum() / S for i in range(fam.max() + 1)]); li = (C & 127).astype(float)
    pc = _roots(len(F), [(i, j) for i, j in nb if fam[i] == fam[j]]); fields = Counter()
    for k, a in zip(pc, A): fields[k] += a / S
    # the black shape on its broad side, one unit a pixel, scaled to 240 along
    z = 240 / L; w = int(np.ptp(Q[np.unique(F), 1]) * z) + 9; y0 = Q[np.unique(F), 1].min(); im = Image.new('L', (250, w), 0); d = ImageDraw.Draw(im); pt = lambda v: (4 + Q[v, 0] * z, 4 + (Q[v, 1] - y0) * z)
    for f in F: d.polygon([pt(v) for v in f], fill=255)
    B = np.asarray(im) > 0; wid = B.sum(0)[4:245].astype(float) / z; sp = np.array([np.ptp(np.where(c)[0]) + 1 if c.any() else 0 for c in B.T])[4:245] / z; x = np.linspace(0, 1, len(sp)); mid = np.array([np.where(c)[0].mean() if c.any() else np.nan for c in B.T])[4:245] / z
    g = min(int(hand * 240), 239); haft = float(np.median(sp[max(0, g - 12):g + 13])) or 1.; up_ = sp[g:]; wide = float(np.argmax(np.convolve(up_, np.ones(7) / 7, 'same')) / max(1, len(up_) - 1)); mx = float(np.percentile(sp, 98))
    # turns: how often the outline swells and pinches again (by more than an eighth of its greatest width), smoothed over 2% of the length
    s2 = np.convolve(np.pad(sp, 3, 'edge'), np.ones(7) / 7, 'valid'); turns, last, way = 0, s2[0], 0; lo = hi = s2[0]
    for v in s2:
        lo, hi = min(lo, v), max(hi, v)
        if way >= 0 and hi - v > mx / 8: turns += way > 0; way = -1; lo = hi = v
        elif way <= 0 and v - lo > mx / 8: turns += way < 0; way = 1; lo = hi = v
        elif way == 0: pass
    # bands: how often the main paint changes on the way from end to end
    P = Q[F].mean(1)[:, 0] / L; vis = A * (.25 + np.abs(N[:, 2])); run, prev = [], None
    for i in range(n):
        a, b = i / n, (i + 1) / n; t = Q[F][:, :, 0] / L; ov = np.clip(np.minimum(t.max(1), b) - np.maximum(t.min(1), a), 0, None) / (np.ptp(t, axis=1) + 1e-9); c = np.bincount(fam, ov * vis)
        if c.sum() > 0: run.append(int(c.argmax()))
    bands = 1 + sum(a != b for a, b in zip(run, run[1:]))
    # joints: places along the length where one closed piece ends and another begins, 3% apart at least
    ends = []
    for k in {k for k, a in sh.items() if a > .01}:
        q = Q[F[np.array(r) == k]].reshape(-1, 3)[:, 0] / L; ends += [q.min(), q.max()]
    # above the fist: closed pieces of more than 1% of what lies there; and is the skin cut away under the hand?
    rr = np.array(r); cen = Q[F].mean(1)[:, 0] / L; ab = cen > hand; Sa = A[ab].sum(); above = sorted((A[ab & (rr == k)].sum() / Sa for k in set(rr[ab].tolist())), reverse=True)
    ts = Q[F][:, :, 0] / L; cover = np.zeros(400, bool)
    for a_, b_ in zip(ts.min(1), ts.max(1)): cover[int(a_ * 399):int(b_ * 399) + 1] = True
    gap = (~cover).sum() / 400 * L
    ends = sorted(e for e in ends if .02 < e < .98); joints = sum(1 for i, e in enumerate(ends) if i == 0 or e - ends[i - 1] > .03)
    # one side and the other of the long axis through the hand: how much of the black shape has no partner across it
    hd = mid[max(0, g - 12):g + 13]; ax = float(np.nanmedian(hd)) * z; Y, X = np.where(B); mir = np.rint(2 * ax - Y).astype(int); ok = (mir >= 0) & (mir < B.shape[0]); both = np.zeros(len(Y), bool); both[ok] = B[mir[ok], X[ok]]
    head = P > hand + (1 - hand) * .5; adj = [abs(li[i] - li[j]) for i, j in nb if fam[i] == fam[j]]
    ed = [np.degrees(np.arccos(np.clip(N[i] @ N[j], -1, 1))) for i, j in nb]
    th = np.ptp(Q[F[head]].reshape(-1, 3)[:, 2]) if head.any() else 0; hw = np.ptp(Q[F[head]].reshape(-1, 3)[:, 1]) if head.any() else 1
    H_, S_ = C >> 10, C >> 7 & 7; mud = float(A[(S_ == 1) & (H_ >= 3) & (H_ <= 12)].sum() / S)
    return dict(faces=len(F), mud=round(mud, 2), length=round(L), hand=round(hand, 2), shells=sum(a > .01 for a in sh.values()), largest=round(max(sh.values()), 2), joints=joints, above=sum(a > .01 for a in above), topmost=round(float(above[0]), 2), gap=round(float(gap)), colours=len(set(C.tolist())), paints=int((fs > .03).sum()), main=round(float(fs.max()), 2), bands=bands, fields=sum(a > .01 for a in fields.values()),
                specks=round(sum(a for a in fields.values() if a < .01), 2), turns=turns, wide=round(wide, 2), ratio=round(mx / haft, 1), slim=round(mx / L, 2), onesided=round(float(1 - both.mean()), 2), headfaces=round(float(head.mean()), 2), headarea=round(float(A[head].sum() / S), 2), planes=sum(a > .005 for a in pl.values()), perplane=round(len(F) / max(1, len(pl)), 2),
                bigplane=round(max(pl.values()), 2), flat=round(float(th / hw), 2), step=round(float(np.mean(adj)) if adj else 0, 1), light=round(float((li * A).sum() / S)), spread=round(float(np.sqrt(np.average((li - np.average(li, weights=A)) ** 2, weights=A)))), sat=round(float(np.average(C >> 7 & 7, weights=A)), 1), edge=round(float(np.median(ed)), 0), small=round(float(np.mean(A < 6)), 2), area=round(float(np.median(A)), 1))


# tenth, middle and ninetieth of 44 real weapons made in 2022 and later (bows and crossbows among them); what a high or a low number means
REAL = dict(above=(1, 1, 2), step=(.8, 2.1, 5.5), joints=(0, 2, 4), faces=(125, 218, 468), turns=(2, 3, 7))
SAY = dict(above='closed pieces above the fist: 37 real ones in 44 are ONE skin there. Ours that judges found were 4 to 10: grow head, neck and shaft out of one tube, press a hollow into it, pull a spike out of it',
           joints='places along the length where one piece ends and another begins (pommel, wrap, collar, shaft): paint them on the one skin',
           step='lightness jump from face to face inside one paint: the client lights the planes, do not paint the light a second time',
           faces='faces', turns='times the outline swells and pinches again from end to end: once or never is a pipe with a lump on it')


def report(m, peers=()):
    """-> lines for `gear check`. A number outside is a question to a picture, not a fault: one real weapon in ten lies outside each line too."""
    t = stroke(m); P = [(n, stroke(p)) for n, p in peers]; out = ['-- one stroke from hand to tip? against 44 real weapons of 2022 and later (craft/gear.md, Weapons):']
    for k, (lo, mid, hi) in REAL.items():
        bad = t[k] > hi or (k == 'turns' and t[k] < lo); out.append(f'   {"LOOK" if bad else "ok  "} {k:7s}{t[k]:>6}   real {lo} to {hi}, the middle one {mid}' + (f'; {", ".join(f"{n[:16]} {q[k]}" for n, q in P)}' if P else '') + (f'\n        {SAY[k]}' if bad else ''))
    out.append(f'   under the fist: {"cut away" if t["gap"] > 1 else "the shaft runs on through the hand"} (cut away on 31 of the 44)'); return out
