"""An old attack given a body: HIS poses, HIS hit, HIS length; the dead time filled, hips, step and turn as far as real ones go, every part a little after what carries it, and the blow swings on.

What it is made of was asked (26 December). Three on two legs: taken 24 times of 24 beside the old clip, 8 of 24 beside a real one. Then fourteen more, this file as it stands: ten taken (six 8 of 8; a fish 8 of 8; Wrecker 14, Warden 13 of 16; a sun of hands 7 of 8), on two legs, on four and without legs;
four not (5 of 8, or 10 to 12 of 16), three of them on four legs, and all four had feet and body in the OLD clip already, as `was` in what it prints says (so had Knellkeeper and the fish, which were taken). There ask, or keep the old one. A death it cannot do.
Of a warning and its blow (`warn+hit`, 26 December, the last make of eight): four taken (Gravel's swipe, the Tea giant's slap, the Hasp's pound 15 of 16 each, the Tea giant's dregs 12 of 12), four not (3, 4, 5 and 5 of 8): there ask EVERY one, a brother made the same way proves nothing. What moved in the wait was a fault each time (0 of 9). See craft/motion.md, "Mending an old attack"; where he stands beside the real ones `osrs.py motion` says (osrskit/share.py).

    osrs.py struck PIECE swipe_warn+swipe --out DIR [--join 24]         what a fight plays: a warning and its blow made again as ONE movement, written apart under their old names; both lengths and the hit stay. --join: only the joint, for clips that need no more
    osrs.py struck PIECE [CLIP] --out DIR [--hit 34] [--after 32] [--cut 0] [--body 1.] [--blow 7] [--as NAME]      a finished piece: DIR is a copy with the clip made again under its old name; look with  osrs.py pair PIECE DIR OUT --clip attack
    from osrskit.struck import struck;  struck(R, 'attack', hit=45)                              in your clips.py, after R.clip('attack', ..) and before R.write

hit: the cycle in which the blow is down (default: the end of the fastest movement). It stays where it is, because a fight is written after it, and so does the length.
after: cycles from the hit to the end instead of the old ones (31 in those that were asked): nothing in a fight hears of it, he stands idle sooner. cut: so many cycles of the wait before the blow taken out; then the hit comes earlier: tell the fight.
body: how much of what is missing to a real one's share is given; 0 leaves hips and feet alone. parts: joints by name when it guesses wrong, dict(hips=, chest=, head=, feet=[], step=the foot that steps, strike=the arm that strikes, stay=[loose things that stay where they lie])."""
import json, math, re, shutil
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from .rig import Rig, STEP, between, more, rot, euler, _bent
from .share import NAMED, named

# what half to three in four of the real blows reach, in shares of the shoulder's height and degrees (share.json); the three that were taken 24 of 24 lay here
GOAL = dict(two=dict(up=.28, fwd=.36, turn=28, chest=85, stride=.40, lift=.25), four=dict(up=.2, fwd=.42, turn=32, chest=68, stride=.45, lift=.35), none=dict(up=.24, fwd=.42, turn=36, chest=45))
TRAIL = dict(two=1., four=.8, none=.5)          # how much of the lag of tails, beards and free arms: on four legs and without legs the judges took a long trail for a fault (26 December)
FIRM = re.compile(r'jaw|tongue|bill|beak|lid|eye|brow|cheek|flame|steam|splash|lamp|shade|shadow')          # goes with what carries it, not after it
sm = lambda x: (lambda x: x * x * (3 - 2 * x))(min(1., max(0., x)))


def opened(folder):
    """A finished piece as a Rig: its joints, its skin, and R.pose(clip folder, k) for the k-th key of a clip. Classic and weighted; what R.write leaves can take the place of the old clips."""
    from .asset import Asset, read_clip
    a = Asset(folder); m = a.body(); src = a.dir / 'clips/_rig'; V = m.V * [1, -1, 1]; d = m.solid(); keep = np.zeros(len(V), bool); keep[np.unique(m.F[d])] = True; soft = not (src / 'rig.json').exists()

    class Opened(Rig):
        def _skeleton(self, out, base_id):
            if Path(out).resolve() != src.resolve(): shutil.copytree(src, out, dirs_exist_ok=True)
            return []

        def write(self, out, **how): super().write(out, **{**({'weighted': True} if soft else {}), **how})

        def pose(self, clip, k=0):
            f = clip['frames'][k][0]; p = {}
            if not soft:
                f = f['groups']
                for j, e in self.of.items():
                    for n, c in e['channels'].items():
                        if c['group'] not in f: continue
                        x = f[c['group']]
                        if c['kind'] == 'turn': p[j] = tuple(-STEP * v for v in x)
                        elif c['kind'] == 'move': p[j + '.move'] = (float(x[0]), float(-x[1]), float(x[2]))
                        elif c['kind'] == 'scale': p[j + '.scale'] = tuple(v / 128 for v in x)
                        elif c['kind'] == 'alpha': p[n[5:] + '.fade'] = x[0] * 8 / 255
                return p
            s = np.diag([1., 1., -1.])                                                  # bones live in (x, up, -back)
            for i, j in enumerate(self.J): self.put(p, j, tuple(s @ f[i][:3, :3] @ s @ np.array(self.J[j]['pivot'], float) + s @ f[i][:3, 3]), s @ f[i][:3, :3] @ s)
            return p
    R = Opened(a.d.get('name') or a.dir.name); lab = {}
    if soft:
        J = json.loads((src / 'weighted.json').read_text(encoding='utf8')); names = list(J); [R.joint(j, e['parent'], tuple(e['pivot'])) for j, e in J.items()]; L = [names[max(w, key=lambda x: x[1])[0]] if w and k and max(w, key=lambda x: x[1])[0] < len(names) else '' for w, k in zip(m.d.get('bone_weights') or [[]] * len(V), keep)]
    else:
        J = json.loads((src / 'rig.json').read_text(encoding='utf8'))['joints']; R.of = J; todo = dict(J); lab = {l: j for j, e in J.items() for l in e['own_labels']}
        while todo:
            for j in [j for j in todo if todo[j]['parent'] is None or todo[j]['parent'] in R.J]: e = todo.pop(j); R.joint(j, e['parent'], tuple(V[np.isin(m.L, e['pivot_labels'])].mean(0)))
        R.fades = {n[5:]: [] for e in J.values() for n, c in e['channels'].items() if c['kind'] == 'alpha'}; L = [lab.get(int(l), '') if k else '' for l, k in zip(m.L, keep)]
    R.skin = SimpleNamespace(P=[tuple(v) for v in V.tolist()], L=L, F=[tuple(f) for f in m.F[d].tolist()]); R.asset = a
    for n in a.d['clips']:
        if isinstance(a.d['clips'][n], str): c = read_clip(a.dir / a.d['clips'][n]); H = [int(x) for x in c['lengths']]; t = np.cumsum([0] + H[:-1]).tolist(); s = {k: v for k, v in c['seq'].items() if k in ('priority', 'precedence', 'priority_moving', 'sounds')}; R.clips[n] = dict(length=sum(H), keys={x: R.pose(c, i) for i, x in enumerate(t)}, loop=False, holds=H, ease='hold', seq=s)
    return R


def roles(R, parts=None):
    """Which joint is what, by its name and by what it hangs from: hips, trunk (hips to chest, without the hips), chest, neck (chest to head), legs [(upper, .., foot)], arms [[joints]], hang {joint: how deep}, loose [joints with no parent that go along]."""
    q = dict(parts or {}); J = R.J; up = {j: d['parent'] for j, d in J.items()}; kids = lambda j: [k for k in J if up[k] == j]; hips = q.get('hips') or named(J, 'hips') or next(j for j in J if up[j] is None and kids(j)); chest = q.get('chest') or next((n for n in [named({j: 0 for j in J if hips in R.chain(j)}, 'chest')] if n), hips)
    line = lambda a, b: (lambda c: list(reversed(c[:c.index(a)])) if a in c else [])(R.chain(b)); trunk = line(hips, chest); head = q.get('head') or next((j for j in ('head', 'skull', 'crown') if j in J), None); neck = line(chest, head) if head else []; core = {hips, *trunk, *neck}
    under = lambda j: [j] + [x for k in kids(j) for x in under(k)]; feet = q['feet'] if 'feet' in q else [j for j in J if re.search(NAMED['feet'], j)]; legs = []
    for f in feet:
        c = R.chain(f); i = next((i for i, j in enumerate(c) if j in core), None)
        if i is not None and i >= 3: legs.append(tuple(reversed(c[:i])))
    inleg = {j for l in legs for j in under(l[0])}; arms = []; hang = {}
    for j in J:
        if up[j] in core and j not in core and j not in inleg:
            u = under(j); far = max(u, key=lambda k: len(R.chain(k)))
            if re.search(r'hand|claw|fist|wing|fore|peel', ' '.join(u)) or q.get('strike') in u: arms.append(list(reversed(R.chain(far)))[len(R.chain(j)) - 1:] + [k for k in u if k not in R.chain(far)])
            else: hang.update({k: len(R.chain(k)) - len(R.chain(j)) for k in u})
    loose = [j for j in J if j != R.chain(hips)[-1] and R.chain(j)[-1] != R.chain(hips)[-1]]
    return SimpleNamespace(hips=hips, trunk=trunk or ([chest] if chest != hips else []), chest=chest, neck=neck, head=head, legs=legs, arms=arms, hang=hang, loose=loose, build='four' if len(legs) >= 4 else 'two' if len(legs) >= 2 else 'none', inleg=inleg)


class _Old:
    """The old clip as a way: at(u) between its keys, how fast it is, and its moments (dead, top, hit, held)."""
    def __init__(s, R, clip, hit=None, late=0):
        # late: the blow is looked for from this cycle on (a warning may hold a faster movement than its blow)
        s.c, s.H = clip, list(clip['holds']); s.T = sum(s.H); t = np.cumsum([0] + s.H[:-1]).tolist()
        if clip['ease'] != 'hold':
            from .codec.weighted import sample
            s.K = [sample(dict(clip, at=None), x) for x in t]
        else: s.K = [clip['keys'][x] for x in t]
        s.t = np.array(t + [s.T]); P = np.array(R.skin.P, float); L = np.array(R.skin.L); s.J = [j for j in R.J if (L == j).sum()]; s.at_ = [P[L == j] for j in s.J]; S = [s.skin(R, k) for k in s.K]; far = lambda a, b: float(np.mean(np.linalg.norm(np.concatenate(a) - np.concatenate(b), axis=1)))
        s.low = [{j: q[:, 1].min() for j, q in zip(s.J, x)} for x in S]; go = np.array([0.] + [far(a, b) for a, b in zip(S, S[1:])]); v = go / np.array([1.] + [min(x, 5) for x in s.H[:-1]]); off = np.array([far(x, S[0]) for x in S]); n = len(s.K)
        i = int(np.argmax(np.where(s.t[:-1] >= late, v, 0))) or int(np.argmax(v)); j = i
        if hit is not None: j = i = max(1, int(np.searchsorted(s.t[:-1], hit + 1e-6, side='right') - 1)); near = [k for k in range(max(1, j - 3), j + 1)]; i = max(near, key=lambda k: v[k])
        while hit is None and j + 1 < n and v[j + 1] > .25 * v[i]: j += 1
        a = i
        while a > 1 and v[a - 1] > .45 * v[i]: a -= 1
        s.top, s.hit = int(s.t[a - 1]), int(s.t[j]); s.dead = int(s.t[max(0, next((k for k in range(n) if off[k] > .12 * off.max()), 1) - 1)]); s.dead = min(s.dead, max(0, s.top - 6)); s.top = max(s.top, 3); k = j
        while k + 1 < n and far(S[k + 1], S[j]) < .14 * off.max(): k += 1
        near = np.maximum.accumulate(off[:max(1, a)]); s.set = int(s.t[int(np.argmax(near >= .85 * near.max()))]) if a > 1 else 0          # when he has wound up; from here to `top` he only waits
        s.held = int(min(s.t[k + 1] if k + 1 < n else s.T, s.T)); s.off = off

    def skin(s, R, p): F = [R.frame(p, j) for j in s.J]; return [q @ M.T + t for q, (M, t) in zip(s.at_, F)]

    def __call__(s, u):
        u = min(max(u, 0), s.T); i = min(int(np.searchsorted(s.t, u, side='right') - 1), len(s.K) - 1); return between(s.K[i], s.K[i + 1] if i + 1 < len(s.K) else s.K[0], (u - s.t[i]) / s.H[i])


def joined(R, name):
    """The clips of `warn+hit` as one, and the cycles where they meet."""
    K, H, at = {}, [], [0]
    for n in name.split('+'): c = R.clips[n]; K.update({t + at[-1]: p for t, p in c['keys'].items()}); H += list(c['holds']); at.append(at[-1] + c['length'])
    return dict(length=at[-1], keys=K, loop=False, holds=H, ease='hold', seq={}), at


def meet(R, name, over=20):
    """Only the joint of `warn+hit` made good, for clips that need no more: over the last `over` cycles of the one he goes, faster and faster, into the first pose of the next. Lengths, blow and the rest stay."""
    ns = name.split('+'); did = []
    for a, b in zip(ns, ns[1:]):
        c = R.clips[a]; T = c['length']; o = _Old(R, c); to = R.clips[b]['keys'][0]; g = max(0, T - over); old = np.cumsum([0] + o.H).tolist()
        ts = sorted({*[t for t in old[:-1] if t <= g], *range(g, T - 1, 2)}); new = [o(t) if t <= g else between(o(t), to, ((t - g) / (T - g)) ** 1.6) for t in ts]
        seq = dict(c['seq']); snd = seq.pop('sounds', None)
        if snd: seq['sounds'] = [(max(i for i, x in enumerate(ts) if x <= old[min(k, len(o.H) - 1)]), *w) for k, *w in snd]
        R.clip(a, T, dict(zip(ts, new)), hold=[y - x for x, y in zip(ts, ts[1:] + [T])], ease='hold', **seq); did.append(dict(clip=a, over=T - g))
    return dict(clip=name, joined=did)


def struck(R, name='attack', hit=None, after=None, cut=0, body=1., on=8., parts=None, goal=None, way=None, settle=9, blow=0, to=None):
    """Makes the clip `name` of the rig R again (as `to`, or in its place) and returns what it did: dict(length, hit, was: his measures before, given: what was added). See the top of the file.
    name `warn+hit`: the clips a fight plays one after the other, made again as ONE movement and written apart; the lengths and the hit stay, `after` alone may shorten the last.
    on: how far the trunk swings on after the hit, degrees. settle: how long he stays down after it. blow: the least cycles the fall may take. Leave it: a fall of 4 stretched to 7 is no longer JERKS to osrs.py motion, but the judges took it for slow and without weight (3 of 8 twice, 26 December). goal: other shares than GOAL. way: [(old cycle, new cycle), ..] when you want to lay the time yourself."""
    whole, at_ = joined(R, name) if '+' in name else (R.clips[name], None); chain = at_ is not None
    if chain and cut: raise SystemExit('cut: in a warning and its blow every cycle up to the hit belongs to the fight')
    o = _Old(R, whole, hit, late=at_[-2] - 6 if chain and len(at_) == 3 else at_[1] - 6 if chain else 0); r = roles(R, parts); J = R.J; Z = (0, 0, 0); S0 = o.K[0]; G = {**GOAL[r.build], **(goal or {})}; hit0, top0 = o.hit, o.top; P = np.array(R.skin.P, float); stood = dict(zip(o.J, o.skin(R, S0))); every = np.concatenate(list(stood.values())); c0 = stood.get(r.chest, every); H = float(max(np.quantile(c0[:, 1], .8) - every[:, 1].min(), .8 * np.sqrt(((every - every.mean(0)) ** 2).sum(1).mean())))          # the shoulder's height as share.py takes it
    dead = o.dead if chain else min(o.dead, 4); hit = hit0 - cut; T = hit + (after or o.T - hit0); top = max(hit - max(hit0 - top0, blow), 1); held = min(o.held if chain else hit + min(settle, max(3, o.held - hit0)), T - 8); W = way or [(0, 0), *([(at_[1], at_[1])] if chain and at_[1] < top else []), (o.dead, dead), (top0, top), (hit0, hit), (max(o.held, hit0 + 1), held), (o.T, T - 2)]; W = sorted(W); W = [w for i, w in enumerate(W) if not i or (w[0] > W[i - 1][0] and w[1] > W[i - 1][1])]; U, N = zip(*W); at = lambda t: float(np.interp(t, N, U))
    # what he does already, and what is missing
    hp = np.array([R.world(k, r.hips) for k in o.K]); ang = lambda A, B: math.degrees(math.acos(max(-1, min(1, (np.trace(A @ B.T) - 1) / 2)))); F = lambda j: [R.frame(k, j)[0] for k in o.K]; Mh, Mc = F(r.hips), F(r.chest); was = dict(up=np.ptp(hp[:, 1]) / H, fwd=np.ptp(hp[:, 2]) / H, turn=max(ang(m, Mh[0]) for m in Mh), chest=max(ang(m, Mc[0]) for m in Mc)); ft = [np.array([R.world(k, l[-1]) for k in o.K]) for l in r.legs]
    if ft: go = [np.linalg.norm((f - f[0])[:, (0, 2)], axis=1).max() / H for f in ft]; li = [(f[:, 1] - f[0, 1]).max() / H for f in ft]; was.update(stride=max(go), lift=max(li))
    need = {k: max(0., G[k] - was[k]) * body for k in G if k in was}; kt = 1 + (min(1.4, max(1., G['chest'] / max(was['chest'], 1))) - 1) * min(1, body); kh = 1 + (min(1.35 if chain else 1.6, max(1., G['turn'] / max(was['turn'], 1))) - 1) * min(1, body)
    ends = lambda a: R.world(o(hit0), a[0]) * 0 + 1; speed = [max(np.linalg.norm(np.diff([R.world(o(u), j) for u in np.linspace(top0, hit0, 5)], axis=0), axis=1).sum() for j in a) for a in r.arms]; q = parts or {}; main = next((i for i, a in enumerate(r.arms) if q.get('strike') in a), int(np.argmax(speed)) if speed else None); firm = {j for i, a in enumerate(r.arms) if i == main or speed[i] > (.7 if r.build == 'two' else 0) * speed[main] for j in a}          # who has more than two arms lands them together
    lag = {**{j: 1.5 + 1.4 * min(k, 3) for j, k in r.hang.items() if not FIRM.search(j)}, **{j: 2. + 1.5 * min(k, 3) for a in r.arms for k, j in enumerate(a) if j not in firm}, **{j: .5 for j in r.neck}}; lag = {j: l * TRAIL[r.build] for j, l in lag.items()}
    stands = []                                                                        # arms that stand on the ground the whole time (a disc on eight hands) stay where they stand, as feet do
    for a in r.arms if r.build == 'none' or chain else []:
        w = np.array([R.world(k, a[2]) for k in o.K]) if len(a) >= 3 and a[2] in J and J[a[2]]['parent'] == a[1] and J[a[1]]['parent'] == a[0] else None
        if w is not None and min(o.low[0].get(j, 1e9) for j in a) < every[:, 1].min() + .06 * H and np.ptp(w, 0).max() < .2 * H: stands.append(tuple(a[:3]))
    stepper = None
    if r.legs:
        ids = [l[-1] for l in r.legs]; stepper = ids.index(q['step']) if q.get('step') in ids else int(np.argmax(go)) if max(go) > .06 else None
        if stepper is None:                                                              # nobody steps yet: the foot in front, away from the arm that strikes
            x = np.sign(R.world(o(hit0), r.arms[main][-1])[0] or 1) if main is not None else 1; stepper = min(range(len(ids)), key=lambda i: (ft[i][0][2] > np.mean([f[0][2] for f in ft]) + .1 * H, ft[i][0][0] * x))
    wait = chain and top - dead > 30                                                  # a long warning: he gathers and rises with his own wind-up, then stands dead still until the blow and stays down after it as long as he did: whatever moved in the wait (creeping back, breathing, a foot that peels off) the judges took for a fault, 0 of 9; body and step come in the fall alone
    if wait: ready = min(max(o.set, dead + 12), top - 6); tm = (0, max(dead + 1, round(dead + (ready - dead) * .5)), ready, top, hit, held, min(T - 4, held + 24)); cu, cf = (0, -.15, 0, 0, -.65, -.70, 0), (0, -.05, -.10, -.10, .60, .60, 0)
    else: tm = (0, max(dead + 1, round(dead + (top - dead) * .45)), top, hit, held, T - 4); cu, cf = (0, -.35, .25, -.65, -.70, 0), (0, -.20, -.35, .60, .65, 0)

    def curve(t, c): i = min(max(int(np.searchsorted(tm, t, side='right') - 1), 0), len(tm) - 2); e = min(1., (t - tm[i]) / max(1, tm[i + 1] - tm[i])); e = e * e if tm[i] == top else sm(e); return c[i] + (c[i + 1] - c[i]) * e

    def step(t):
        g = max(tm[1], top - 4) if wait else tm[1]; fw, up = need.get('stride', 0), need.get('lift', 0)
        if t < g: return 0., 0.
        if t < top: return 0., up * sm((t - g) / (top - g))
        if t < hit: e = (t - top) / (hit - top); return fw * sm(e), up * (1 - (e ** 4 if chain else e * e))          # in a blow after a long wait the foot is seen in the air: low over the ground it was taken for a slide
        if t < held: return fw, 0.
        e = min(1., max(0., t - held - (4 if chain else 0)) / max(1, min(18, T - 9 - held) if chain else T - 5 - held)); return fw * (1 - sm(e)), min(.18 if chain else .1, .45 * fw if chain else .4 * fw) * math.sin(math.pi * e)
    keeps = {}                                                                         # what has no parent goes with the joint it stays nearest to all along (a cage with the hand, a lamp with the horn), or stands where it stands
    for j in r.loose:
        X = [R.world(k, j) for k in o.K]
        if np.ptp(np.array(X), 0).max() < .02 * H and J[j]['parent'] is None: continue
        def var(k): Y = np.array([R.frame(p, k)[0].T @ (x - R.world(p, k)) for p, x in zip(o.K, X)]); return np.ptp(Y, 0).max()
        if J[j]['parent'] is None and j not in q.get('stay', ()) and not re.search('shade|shadow', j): keeps[j] = min((k for k in J if k not in r.loose and k not in r.inleg), key=var)
    for j, k in list(keeps.items()):                                                   # one rope, one hand: of two joints of one limb the inner one
        for k2 in set(keeps.values()):
            if k2 != k and k2 in R.chain(k) and k2 not in (r.hips, r.chest, *r.trunk): keeps[j] = k2
    row = {}                                                                           # chain1, chain2, chain3 are one chain and hang where the first one hangs
    for j in keeps: row.setdefault(re.sub(r'\d+$', '', j), []).append(j)
    for js in row.values():
        for j in js[1:]: keeps[j] = keeps[js[0]]
    ropes = {k: [j for j in keeps if keeps[j] == k] for k in set(keeps.values())}; big = {j: len(q) > .02 * len(R.skin.L) for j, q in zip(o.J, o.at_)}; miss, sunk, deep = [0.], [0.], {}

    def pose(t, f=1.):
        u = at(t); base = o(u); p = dict(base); env = min(1., t / 6, max(0, T - 2 - t) / 8); quick = .3 if top <= t <= hit + 2 else 1.          # in the blow nothing trails: it must be sharp
        for j, l in lag.items(): p[j] = o(at(max(0, t - l * env * quick))).get(j, Z)
        x = o(at(min(T, t + 1.2 * env))); p[r.hips] = x.get(r.hips, Z); p[r.hips + '.move'] = x.get(r.hips + '.move', Z)
        e = t - hit; ring = f * math.exp(-e / 7) * math.sin(2 * math.pi * e / 17) * env if e > 0 else 0.; soft = (0. if wait and t < hit else math.sin(4 * math.pi * t / max(T, 40))) * env; more_ = 1 if not wait or t >= hit else max(0., t - top) / (hit - top)          # the long warning stays as deep as it was; only the blow goes further
        for j, w in [(r.hips, kh)] + [(j, kt) for j in r.trunk]: p[j] = between({j: S0.get(j, Z)}, {j: p.get(j, Z)}, 1 + (w - 1) * f * more_)[j]
        for j in r.trunk: a, b, c = p.get(j, Z); p[j] = (a + (soft - on * ring) / len(r.trunk), b, c)
        a, b, c = p.get(r.hips, Z); p[r.hips] = (a - .3 * on * ring, b, c)
        if r.head and r.head != r.chest: a, b, c = p.get(r.head, Z); p[r.head] = (a + .55 * on * ring - soft, b, c)
        x = list(p[r.hips + '.move']); x[1] += (curve(t, cu) * need['up'] * f - .012 * ring) * H; x[2] -= curve(t, cf) * need['fwd'] * (.5 + .5 * f) * H; free = dict(p); fw, up = step(t)

        def limbs(x):
            p.clear(); p.update(free); p[r.hips + '.move'] = tuple(x)
            for i, l in enumerate(r.legs + stands):
                leg = (l[0], l[1], l[-1]) if len(l) == 3 else (l[0], l[-2], l[-1]); to, M = np.array(R.world(base, l[-1]), float), R.frame(base, l[-1])[0]
                if i == stepper: to = to + (0, up * H, -fw * H); M = rot(-60 * up, 0, 0) @ M
                A = R.world(p, l[0]); piv = [np.array(J[k]['pivot'], float) for k in l]; long = sum(np.linalg.norm(b - a) for a, b in zip(piv, piv[1:])); d = np.linalg.norm(to - A) / long
                if d > .995: z = (d - .985) * long; to = to + (0, z, -.6 * z); M = rot(-min(38, z / long * 170), 0, 0) @ M                                   # a foot left behind goes up on its toes
                if len(l) != 3: continue
                R.reach(p, leg, tuple(to), _bent(R, base, leg, (0, 0, -1))); g = R.world(p, l[-1]); miss.append(float(np.linalg.norm(np.array(g) - to))); R.put(p, l[-1], g, M); p.pop(l[-1] + '.move', None)
                if chain and l[-1] in o.J:                                             # short legs near full stretch: the foot tips, and its toes went through the floor (the Tea giant, 36 deep). Then the whole foot goes up by as much
                    k = o.J.index(l[-1]); q, w = R.frame(p, l[-1]); bad = min(o.low[min(int(np.searchsorted(o.t, u, side='right') - 1), len(o.K) - 1)][l[-1]], 0) - (o.at_[k] @ q.T + w)[:, 1].min()
                    if bad > .04 * H: R.reach(p, leg, tuple(np.array(to) + (0, bad, 0)), _bent(R, base, leg, (0, 0, -1))); R.put(p, l[-1], R.world(p, l[-1]), M); p.pop(l[-1] + '.move', None)
            i = min(int(np.searchsorted(o.t, u, side='right') - 1), len(o.K) - 1); low = o.low[i]
            for k in range(3):                                                         # he sinks deeper than before; his hands and what they hold do not go into the ground
                Q = dict(zip(o.J, o.skin(R, p))); now = {j: q[:, 1].min() for j, q in Q.items()}
                for a in [a for a in r.arms if tuple(a[:3]) not in stands]:
                    bad = min([now[j] - min(low[j], 1) for j in a if j in now] or [0])
                    if bad < -1:
                        w = min((j for j in a if j in now), key=lambda j: now[j] - min(low[j], 1)); s0, h = R.world(p, a[0]), Q[w][np.argmin(Q[w][:, 1])]; d = h - s0;          # the point that would go in is lifted straight away from him: a hanging arm has no direction of its own, and flew backwards
                        ax = np.cross(d, (0, 1., 0)); n = np.linalg.norm(ax)
                        if n < 1e-6: continue
                        ax /= n; g = min(.35, -bad / max(n, .2 * np.linalg.norm(d))); K = np.array(((0, -ax[2], ax[1]), (ax[2], 0, -ax[0]), (-ax[1], ax[0], 0))); M = R.frame(p, a[0])[0]; keep = p.get(a[0] + '.move'); R.put(p, a[0], s0, (np.eye(3) + math.sin(g) * K + (1 - math.cos(g)) * K @ K) @ M); p.pop(a[0] + '.move', None)
                        if keep is not None: p[a[0] + '.move'] = keep
            for j in r.hang:                                                           # a beard or a tail does not swing into the ground: there it goes with the old clip
                if j in now and now[j] < min(low[j], 0) - .03 * H and j in p: p[j] = base.get(j, Z)
            own = [now[j] - min(low[j], 0) for j in now if big[j] and j not in r.inleg and j not in r.loose and not any(j in a for a in r.arms)]; return min(own or [0])
        lo = limbs(x); deep[t] = lo
        if f == 0 and lo < -.03 * H: x[1] -= lo + 1; sunk.append(-lo); limbs(x)
        for k, js in ropes.items():
            A0, a0 = R.frame(base, k)[0], R.world(base, k); A1, a1 = R.frame(p, k)[0], R.world(p, k); rope = len(js) >= 3; D = np.eye(3) if rope else A1 @ A0.T; X = {j: (R.world(base, j), R.frame(base, j)[0]) for j in js}; g = 20 * math.exp(-e / 18) * math.sin(2 * math.pi * e / 30) * env if rope and e > 0 else 0.
            def swing(q):
                for j, (w, M) in X.items(): R.put(p, j, a1 + q @ (w - a0), q @ M)
                y = [(s_ @ R.frame(p, j)[0].T + R.frame(p, j)[1])[:, 1].min() for s_, j in zip(o.at_, o.J) if j in js]; return min(y or [0])
            for z in (sorted(range(-72, 73, 3), key=abs) if rope else [0]):
                if swing(rot(g + z, 0, .5 * g) @ D) >= -2: break
        return {k: v for k, v in p.items() if not (k.endswith('.move') and max(map(abs, v)) < 1e-6)}
    ts, t = [], 0; slow = 3 if T <= 110 else 4
    while t < T: ts.append(t); s = 2 if top - 1 <= t < hit + 3 else slow; t += min([s] + [m - t for m in (top, hit, *(at_ or ())[1:-1]) if t < m < t + s])
    if T - ts[-1] < 2: ts.pop()
    full = []                                      # where his head or his belly would go into the ground he leans and sinks less, and the keys beside it a little less too
    for t in ts:
        for f in (1., .75, .5, .25, 0.):
            pose(t, f)
            if deep[t] >= -.03 * H: break
        full.append(f)
    miss[:], sunk[:] = [0.], [0.]; low = [min(full[max(0, i - 1):i + 2]) for i in range(len(full))]; give = [min(full[i], float(np.mean(low[max(0, i - 1):i + 2]))) for i in range(len(full))]; new = [pose(t, f) for t, f in zip(ts, give)]; names = {k for p in new for k in p}; new = [{k: p.get(k, 1. if k.endswith('.scale') and False else ((1, 1, 1) if k.endswith('.scale') else 0. if k.endswith('.fade') else Z)) for k in names} for p in new]; H_ = [b - a for a, b in zip(ts, ts[1:] + [T])]
    if chain:          # apart again where they met: the last pose of the one is the first of the other but for one step
        if T <= at_[-2] + 6: raise SystemExit('after: the last clip would be gone')
        E = [*at_[:-1], T]
        for i, n in enumerate(name.split('+')):
            I = [k for k, x in enumerate(ts) if E[i] <= x < E[i + 1]]; q = dict(R.clips[n]['seq']); snd = q.pop('sounds', None); b = np.cumsum([0] + list(R.clips[n]['holds'])).tolist(); mine = [ts[k] - E[i] for k in I]; hs = [H_[k] for k in I]
            if snd: q['sounds'] = [(max(k for k, x in enumerate(mine) if x <= round(float(np.interp(b[min(k0, len(b) - 2)] + E[i], U, N))) - E[i] or k == 0), *w) for k0, *w in snd]
            R.clip(n, E[i + 1] - E[i], {ts[k] - E[i]: new[k] for k in I}, hold=hs, ease='hold', **q)
    seq = dict(R.clips[name]['seq']) if not chain else {}; snd = seq.pop('sounds', None)
    if snd: old = np.cumsum([0] + o.H).tolist(); seq['sounds'] = [(max(i for i, x in enumerate(ts) if x <= round(float(np.interp(old[min(k, len(o.H) - 1)], U, N)))), *w) for k, *w in snd]
    if not chain: R.clip(to or name, T, dict(zip(ts, new)), hold=H_, ease='hold', **seq)
    return dict(clip=to or name, build=r.build, length=T, hit=hit, **(dict(parts=at_) if chain else {}), old=dict(length=o.T, dead=o.dead, set=o.set, top=top0, hit=hit0, held=o.held), was={k: round(float(v), 2) for k, v in was.items()}, given={k: round(float(v), 2) for k, v in need.items() if k in ('up', 'fwd', 'stride', 'lift')}, turned=(round(kt, 2), round(kh, 2)), step=r.legs[stepper][-1] if stepper is not None else None, strike=r.arms[main][-1] if main is not None else None, missed=round(max(miss), 1), raised=round(max(sunk), 1), least=round(min(give), 2), stands=[l[-1] for l in stands], loose={k: v for k, v in ropes.items()})


def main(a):
    a = list(a); opt = {}
    for k in ('--out', '--hit', '--after', '--cut', '--body', '--as', '--on', '--settle', '--blow', '--parts', '--goal', '--join'):
        if k in a: i = a.index(k); opt[k[2:]] = a[i + 1]; del a[i:i + 2]
    if not a or 'out' not in opt: raise SystemExit(__doc__)
    src, name, out = Path(a[0]), a[1] if len(a) > 1 else 'attack', Path(opt['out']); R = opened(src); d = R.asset.d; num = lambda k, f: f(opt[k]) if k in opt else None
    how = {k: v for k, v in dict(hit=num('hit', int), after=num('after', int), cut=num('cut', int), body=num('body', float), on=num('on', float), settle=num('settle', int), blow=num('blow', int), goal=json.loads(opt['goal']) if 'goal' in opt else None, parts=json.loads(opt['parts']) if 'parts' in opt else None, to=opt.get('as')).items() if v is not None}; did = meet(R, name, num('join', int)) if 'join' in opt else struck(R, name, **how); to = did['clip']; made = name.split('+') if '+' in name else [to]
    if out.resolve() != src.resolve():
        out.mkdir(parents=True, exist_ok=True); [shutil.copy(R.asset.dir / m, out / Path(m).name) for m in d['models'] if isinstance(m, str)]; (out / 'clips').mkdir(exist_ok=True)
        for n, c in d['clips'].items():
            if isinstance(c, str): shutil.rmtree(out / 'clips' / n, ignore_errors=True); shutil.copytree(R.asset.dir / c, out / 'clips' / n)
        shutil.copytree(R.asset.dir / 'clips/_rig', out / 'clips/_rig', dirs_exist_ok=True); e = {k: v for k, v in d.items() if k != 'build'}; e['models'] = [Path(m).name if isinstance(m, str) else m for m in d['models']]; e['clips'] = {**{n: f'clips/{n}' if isinstance(c, str) else c for n, c in d['clips'].items()}, **{n: f'clips/{n}' for n in made}}; (out / 'asset.json').write_text(json.dumps(e, indent=1), encoding='utf8')
    R.clips = {n: R.clips[n] for n in made}; R.write(out / 'clips'); print(json.dumps(did)); return did
