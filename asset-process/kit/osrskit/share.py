"""How far the BODY goes in a clip: hips, chest and feet, in shares of the shoulder's height. For ours and for the game's alike.

What made three old attacks of ours better 24 times of 24, and then ten of fourteen more (26 December, craft/motion.md, "Mending an old attack") was this and nothing `pace` can see: "the arm does the work, hips and feet barely contribute".
A skin has no hips; a skeleton has. `parts` finds them in any skeleton, the game's classic and weighted ones and ours, by one rule, and `share` then measures them on the SKIN, as the client draws it:
    a leg     the largest one-sided part that stands on the ground, with a twin on the other side      hips   the smallest joint that carries the hind pair (both legs of a biped)
    chest     the smallest joint that carries the fore pair, or both arms; without either, the smallest that carries seven tenths of what is no leg
    no legs   (a fish, a dough, a sun): hips = what stands nearest the ground of the trunk, chest = as above; `build` says 'none'"""
import json, math, re
from functools import lru_cache
from pathlib import Path
import numpy as np

WORDS = dict(up='hips up and down', fwd='hips forward and back', side='hips to the side', turn='hips turn', chest='chest turns', twist='chest against hips', cup='chest up and down', cfwd='chest forward and back', stride='a foot goes', lift='a foot is lifted')
DEG = ('turn', 'chest', 'twist')


def joints(m, clip):
    """[(parent, vertices carried by it and all under it)] of the skeleton this clip moves the model with, largest first."""
    if clip.get('bones') is not None:
        par = clip['bones'].parent; W = m.d.get('bone_weights') or []; own = np.array([max(w, key=lambda x: x[1])[0] if w else -1 for w in W]); sets = [set(np.flatnonzero(own == i).tolist()) for i in range(len(par))]; full = [set(s) for s in sets]
        for i in range(len(par)):
            k = par[i]
            while k >= 0: full[k] |= sets[i]; k = par[k]
        S = [frozenset(s) for s in full]
    else:
        base = clip['frames'][0][1]; T, Ls = base['types'], base['labels']; S = []; g = set()
        for t, l in list(zip(T, Ls)) + [(0, ())]:
            if t == 0:
                if g: S.append(frozenset(np.flatnonzero(np.isin(m.L, sorted(g))).tolist()))
                g = set()
            elif t in (1, 2): g |= set(l)
    u = set(np.unique(m.F[m.solid()]).tolist()); return sorted({frozenset(s & u) for s in S} - {frozenset()}, key=len, reverse=True)


def parts(m, clip, posed=False):
    """dict(build 'two' | 'four' | 'none', hips, chest: vertices of their own skin, feet: [vertices], H: the shoulder's height)"""
    from .pace import weights
    from .check import poses
    B = np.asarray(poses(m, dict(clip, lengths=clip['lengths'][:1], frames=clip['frames'][:1]))[0], float) * [1, -1, 1]; A = np.asarray(m.V, float) * [1, -1, 1] if not posed else B; u, w_ = weights(m)          # B: as he stands when the clip begins; the parts are looked for in the model itself, which is even on both sides
    w = np.zeros(len(A)); w[u] = w_; ids = np.flatnonzero(u); floor = np.quantile(A[ids, 1], .002); tall = np.ptp(A[ids, 1]); wide = np.ptp(A[ids, 0]); S = joints(m, clip); area = lambda s: w[list(s)].sum()
    P = {s: A[list(s)] for s in S}; sided = lambda s: (lambda x: (np.quantile(x, .04) > -.02 * wide and x.mean() > .03 * wide) or (np.quantile(x, .96) < .02 * wide and x.mean() < -.03 * wide))(P[s][:, 0]); big = []
    for s in S:                                                                    # the largest one-sided parts: legs, arms, wings
        if sided(s) and area(s) > .008 and not any(s < b for b in big): big.append(s)
    pairs = []; left = list(big)
    while left:
        a = left.pop(0); c = P[a].mean(0); q = [b for b in left if (P[b].mean(0)[0] > 0) != (c[0] > 0) and .4 < area(b) / area(a) < 2.5 and np.linalg.norm(P[b].mean(0) - c * [-1, 1, 1]) < .22 * max(tall, wide)]
        if q: b = min(q, key=lambda b: np.linalg.norm(P[b].mean(0) - c * [-1, 1, 1])); left.remove(b); pairs.append((a, b))
    ground = lambda s: P[s][:, 1].min() < floor + .06 * tall and np.ptp(P[s][:, 1]) > .1 * tall; stand = sorted([p for p in pairs if ground(p[0]) and ground(p[1])], key=lambda p: -np.mean([P[s][P[s][:, 1] < floor + .1 * tall][:, 2].mean() if (P[s][:, 1] < floor + .1 * tall).any() else 0 for s in p]))
    both = lambda p: min((s for s in S if p[0] | p[1] <= s), key=len, default=frozenset(ids.tolist())); legs = [s for p in stand for s in p]; arms = sorted([p for p in pairs if p not in stand], key=lambda p: -area(p[0]) - area(p[1])); rest = frozenset(ids.tolist()) - frozenset().union(*legs) if legs else frozenset(ids.tolist())
    trunk = min((s for s in S if area(s & rest) > .7 * area(rest) and not any(l <= s for l in legs[:2])), key=len, default=None)

    def own(s, not_=()):
        """its own skin: without what joints under it carry; if that is next to nothing, the nearest it has"""
        kids = [k for k in S if k < s]; o = s - frozenset().union(*kids, *not_) if kids or not_ else s
        if area(o) > .012 or not kids: return sorted(o or s)
        c = [k for k in kids if not sided(k) and not any(k & l for l in legs)]; return own(max(c, key=area)) if c else sorted(s)
    if not stand and not posed: return parts(m, clip, True)                                                   # some models are stored lying or spread out
    if len(stand) >= 2: build, hip, che = 'four', both(stand[0]), both(stand[-1])
    elif stand: build, hip, che = 'two', both(stand[0]), both(arms[0]) if arms and not any(l <= both(arms[0]) for l in legs) else trunk or both(stand[0])
    else: build, hip, che = 'none', max(S, key=len), both(arms[0]) if arms else trunk or max(S, key=len)
    if build == 'four' and any(l <= che for l in stand[0]): che = trunk or che                             # both pairs hang from one joint
    hv, cv = own(hip), own(che); feet = []; c = B[u] - w_ @ B[u]; low = np.quantile(B[ids, 1], .002); spread = math.sqrt(float(w_ @ (c ** 2).sum(1)))          # a flat or a flying body: half its length, about, in the place of a height that says nothing
    for s in legs:
        y = A[list(s), 1]; v = np.array(list(s)); feet.append(v[y < floor + max(.1 * tall, .12 * np.ptp(y))])
    return dict(build=build, hips=np.array(hv), chest=np.array(cv), feet=[f for f in feet if len(f)], H=float(max(np.quantile(B[cv, 1], .8) - low, spread)), one=bool(set(hv) & set(cv)))


NAMED = dict(hips=['pelvis', 'hips', 'hip', 'base', 'root', 'body'], chest=['chest', 'thorax', 'ring', 'mid', 'c2'], feet=r'^(foot|ft|paw|hoof)_?[LRlr]\d?$|^[FH][LR]2$|^[fh]p[LR]$')


def named(J, what): return next((n for n in NAMED[what] if n in J), None)


def of(a, clip):
    """`parts` of a piece of ours: hips, chest and feet by the names of its joints (clips/_rig), or as asset.json says: "body": {"hips": "root", "chest": "c2", "feet": []}. By the rule of the real ones when it has no such names."""
    m, r = a.body(), a.dir / 'clips/_rig'; say = a.d.get('body') if isinstance(a.d.get('body'), dict) else {}; clip = a.clip(clip) if isinstance(clip, str) else clip
    if (r / 'rig.json').exists():
        J = json.loads((r / 'rig.json').read_text(encoding='utf8'))['joints']; skin = {j: np.flatnonzero(np.isin(m.L, e['own_labels'])) for j, e in J.items()}; up = {j: e['parent'] for j, e in J.items()}
    elif (r / 'weighted.json').exists():
        J = json.loads((r / 'weighted.json').read_text(encoding='utf8')); W = np.array([max(w, key=lambda x: x[1])[0] if w else -1 for w in m.d.get('bone_weights') or [[]] * len(m.V)]); skin = {j: np.flatnonzero(W == i) for i, j in enumerate(J)}; up = {j: e['parent'] for j, e in J.items()}
    else: return parts(m, clip)
    u = set(np.unique(m.F[m.solid()]).tolist()); skin = {j: np.array([i for i in v if i in u], int) for j, v in skin.items()}; pick = lambda k: say[k] if k in say else named(up, k); h, c = pick('hips'), pick('chest')
    if h is None or c is None: return parts(m, clip)
    def near(j):
        """its own skin, or that of the first joint under it which has some"""
        q = [j]
        while q:
            x = q.pop(0)
            if len(skin[x]) >= 4: return skin[x]
            q += [k for k in up if up[k] == x]
        return parts(m, clip)['hips']
    from .check import poses
    from .pace import weights
    B = np.asarray(poses(m, dict(clip, lengths=clip['lengths'][:1], frames=clip['frames'][:1]))[0], float) * [1, -1, 1]; k, w = weights(m); d = B[k] - w @ B[k]; hv, cv = near(h), near(c); F = [f for f in (say['feet'] if 'feet' in say else [j for j in up if re.search(NAMED['feet'], j)]) if len(skin[f])]
    return dict(build='four' if len(F) >= 4 else 'two' if len(F) >= 2 else 'none', hips=hv, chest=cv, feet=[skin[f] for f in F], H=float(max(np.quantile(B[cv, 1], .8) - np.quantile(B[k, 1], .002), math.sqrt(float(w @ (d ** 2).sum(1))))), one=h == c or bool(set(hv) & set(cv)))


def rigid(P, Q):
    """The turn that takes the points P onto Q best."""
    a, b = P - P.mean(0), Q - Q.mean(0); U, _, V = np.linalg.svd(a.T @ b); return V.T @ np.diag([1, 1, np.sign(np.linalg.det(V.T @ U.T))]) @ U.T


def angle(R): return math.degrees(math.acos(max(-1., min(1., (np.trace(R) - 1) / 2))))


def track(m, clip, p=None):
    """How each part goes, a row a cycle: hips, chest (n, 3) as (x, up, back) from where they stand at first; Rh, Rc their turns; feet [(n, 3)]; blow: the cycle in which the body is fastest."""
    from .check import poses
    p = p or parts(m, clip); L = [max(1, int(x)) for x in clip['lengths']]; K = [np.asarray(q, float) * [1, -1, 1] for q in poses(m, clip)]; key = np.repeat(np.arange(len(L)), L); mid = lambda i: np.array([k[i].mean(0) for k in K]); u = np.unique(m.F[m.solid()])
    h, c = mid(p['hips']), mid(p['chest']); F = [np.array([k[f].mean(0) for k in K]) for f in p['feet']]; low = [np.array([k[f][:, 1].min() for k in K]) for f in p['feet']]; d = np.array([0] + [np.linalg.norm(b[u] - a[u], axis=1).mean() for a, b in zip(K, K[1:])])
    return dict(hips=(h - h[0])[key], chest=(c - c[0])[key], Rh=np.array([rigid(K[0][p['hips']], k[p['hips']]) for k in K])[key], Rc=np.array([rigid(K[0][p['chest']], k[p['chest']]) for k in K])[key], feet=[(f - f[0])[key] for f in F], low=[(y - y[0])[key] for y in low], moved=d[key], H=p['H'], parts=p)


def share(m, clip, p=None):
    """The measures of WORDS for one clip; ways in shares of the shoulder's height, turns in degrees; and `build`."""
    t = track(m, clip, p); H = t['H']; g = lambda x: float(np.ptp(x)) / H; Z = lambda R: max(angle(r) for r in R[::1])
    o = dict(build=t['parts']['build'], H=H, up=g(t['hips'][:, 1]), fwd=g(t['hips'][:, 2]), side=g(t['hips'][:, 0]), turn=Z(t['Rh']), chest=Z(t['Rc']), twist=0. if t['parts']['one'] else Z(np.einsum('nij,nik->njk', t['Rh'], t['Rc'])), cup=g(t['chest'][:, 1]), cfwd=g(t['chest'][:, 2]))
    if t['feet']: o.update(stride=max(float(np.linalg.norm(f[:, (0, 2)], axis=1).max()) for f in t['feet']) / H, lift=max(float(y.max()) for y in t['low']) / H)
    return o


SIX = ('up', 'fwd', 'turn', 'chest', 'stride', 'lift')


def table():
    """262 attacks and specials of the game's creatures since 2019, measured by `share`; hit: 1 where the name of the clip says no arrow, spell or roar."""
    d = json.loads(Path(__file__).with_name('share.json').read_text(encoding='utf8')); return [dict(zip(d['cols'], r)) for r in d['rows']]


def beside(s):
    """s: what `share` gave. -> dict(n, rows {measure: (ours, a twentieth, a quarter, the middle, nineteen twentieths of the real hits of that build)}, short: [those of SIX under the lowest quarter], as_short: share of the real ones with as many)"""
    X = [x for x in table() if x['hit'] and x['kind'] == 'attack' and x['build'] == s['build']]; rows = {}; n = np.zeros(len(X), int)
    for k in WORDS:
        if s.get(k) is None: continue
        v = np.array([math.nan if x[k] is None else x[k] for x in X], float)
        if np.isnan(v).all(): continue
        q = [float(y) for y in np.nanpercentile(v, (5, 25, 50, 95))]; rows[k] = (s[k], *q)
        if k in SIX: n += v < q[1]
    short = [k for k in SIX if k in rows and rows[k][0] < rows[k][2]]; return dict(n=len(X), rows=rows, short=short, as_short=float((n >= max(1, len(short))).mean()))


def lines(a, clip, whole=False):
    """What `motion` (whole) and `check` say of the body in an attack. check speaks when three or more of SIX lie under the lowest quarter. So it did for six of fourteen old attacks of ours, and in all six the one with more body was taken (8 of 8 four times, 14 and 13 of 16; 26 December);
    of the eight it was silent about, four had a better one too: silence is no praise. And of the real ones 6 to 32 in a hundred do as little, by kind of body: a sign, no fault."""
    from .pace import kind_of
    if a.d['kind'] != 'creature' or kind_of(clip) not in ('attack', 'special') or any(n.split(':')[0] not in a.d['clips'] for n in clip.split('+')) or len(a.clip(clip)['lengths']) < 3: return []
    c = a.clip(clip); s = share(a.body(), c, of(a, c)); b = beside(s); f = lambda k, v: f'{v:.0f}' if k in DEG else f'{v:.2f}'; build = dict(two='on two legs', four='on four legs', none='without legs')[s['build']]; out = []
    if whole: out += [f'{clip}, the BODY beside {b["n"]} real hits {build} (nine in ten lie between; ways in shares of the shoulder\'s height, turns in degrees):'] + ['   {} {} (real {} to {}, middle {}){}'.format(WORDS[k], *(f(k, b['rows'][k][i]) for i in (0, 1, 4, 3)), ' <- in the lowest quarter' if k in b['short'] else '') for k in b['rows']]
    if len(b['short']) >= 3: out.append(f'{clip}: THE BODY HARDLY TAKES PART: ' + ', '.join(f'{WORDS[k]} {f(k, b["rows"][k][0])} (middle {f(k, b["rows"][k][3])})' for k in b['short']) + f'; {b["as_short"]:.0%} of real hits {build} do as little. osrs.py struck FOLDER {clip} --out DIR gives it a body and keeps poses and hit (craft/motion.md, `Mending an old attack`)')
    return out
