"""What a clip keeps to, by measure, beside the game's own since 2019: how long it lasts, how long it lies still, how fast it goes, where the blow lies, what the feet do. `check` and `motion` print it by themselves.

pace.json: 564 real clips of 119 creatures (205 attacks, 57 specials that go from the stand to the stand, 166 walks, 136 deaths; at most three of one kind a creature; people, pets and effects out), measured by `read`. Small: up to two tiles, large: three, bosses: four and more; beside
its own size when there are forty of it, else beside all.

WHAT IT CAN AND CANNOT SAY (26 December)
    Outside nine in ten on ONE measure is nothing: half of the real ones are, somewhere. In four measures at once: one real one in ten or fewer.
    IN JERKS is the only line that has told ours from theirs: much rest AND most of the way in a few cycles, both beyond nine real attacks in ten. 8 of 100 real attacks are so, the four of ours that judges found 16 times of 16, and a third of all our hand-made ones; none carried over from a real one.
    It is a SIGN, NOT THE CAUSE. The same poses with the time spread as real ones spread it were liked LESS, 0 of 12: the blow goes soft ("no snap"). And a real one with OUR spread was turned down 12 of 12. What a jerky clip lacks is something that goes on while he waits: more poses, not other times.
    Cured and asked (three of ours, 8 judges each): own poses, dead time out, the blow swinging on: still 0 of 24 beside a real one. The same with a real one's share of hips, step and turn: 24 of 24 beside the old one, 8 of 24 beside the real. This table does NOT measure hips and turn, a skin has no joints: do that on your rig.
    It does not see a clip run backwards, nor a body that slides; a clip inside everything may still be bad. Two versions of one creature: `osrs.py pair`."""
import json, math
from functools import lru_cache
from pathlib import Path
import numpy as np

WORDS = dict(cycles='length', start='dead start', rest='longest rest', still='share of it at rest', burst='way done in its fastest tenth', speed='speed, mean', fastest='speed, fastest', blow='the blow lies at', feet='a foot goes', lift='a foot is lifted', skate='standing feet slide', step='from moment to moment', bend='change of shape')
NOT = dict(walk=('start', 'rest', 'blow', 'skate'), death=('lift', 'skate'), attack=(), special=())          # what says nothing of that kind


def weights(m):
    """(points of the solid body, how much skin each carries)"""
    f = m.F[m.solid()]; a = np.linalg.norm(np.cross(m.V[f[:, 1]] - m.V[f[:, 0]], m.V[f[:, 2]] - m.V[f[:, 0]]), axis=1); w = np.zeros(len(m.V)); [np.add.at(w, f[:, i], a / 3) for i in range(3)]; u = w > 0; return u, w[u] / w[u].sum()


def soles(m, at=None):
    """The feet, joined as in check.legs, those that reach the ground."""
    from .check import legs
    return [g for g, *_ in legs(m, at)]


def read(m, clip, scale=(128, 128), at=None):
    """The measures of one clip. Lengths are shares of the body's own spread (half of a dog's length, about), so that a rat and a boss can be compared; times are cycles of 20 ms."""
    from .check import poses
    u, w = weights(m); s = np.array([scale[0], scale[1], scale[0]]) / 128 * [1, -1, 1]; L = np.array([max(1, int(x)) for x in clip['lengths']]); T = int(L.sum()); K = [np.asarray(p, float) * s for p in poses(m, clip)]; A = np.array([k[u] for k in K]); c = A[0] - w @ A[0]; G = math.sqrt(float(w @ (c ** 2).sum(1)))
    key = np.repeat(np.arange(len(L)), L); lo, hi = np.maximum(0, np.arange(T) - 2), np.minimum(T - 1, np.arange(T) + 2); pair = {}; v = np.zeros(T); tip = np.zeros(T)
    for t in range(T):
        q = (key[lo[t]], key[hi[t]])
        if q not in pair: d = np.linalg.norm(A[q[1]] - A[q[0]], axis=1); pair[q] = (float(w @ d) / G, float(np.quantile(d, .98)) / G)
        v[t], tip[t] = (x / max(1, hi[t] - lo[t]) for x in pair[q])
    far = np.array([float(w @ np.linalg.norm(a - A[0], axis=1)) for a in A])[key] / G; begin = int(np.argmax(far > .15 * far.max())); still = v < .15 * v.max(); rest = best = 0
    for t in range(T): rest = rest + 1 if still[t] and begin < t < T - 3 else 0; best = max(best, rest)
    out = dict(cycles=T, start=begin, rest=best, still=float(still.mean()), speed=float(v.mean()), fastest=float(v.max()), blow=int(np.argmax(tip)) / max(1, T - 1), far=float(far.max()), home=float(far[-1] / max(1e-9, far.max())), burst=float(np.sort(v)[::-1][:max(1, round(T / 10))].sum() / max(1e-9, v.sum()))); F = soles(m, at)
    if F:
        go, up, skate = [], [], []
        for g in F:
            P = np.array([k[g].mean(0) for k in K]); y = np.array([k[g][:, 1].min() for k in K]); go.append(np.linalg.norm(P - P[0], axis=1).max()); up.append((y - y[0]).max()); down = y <= y.min() + .04 * G; d = np.linalg.norm(np.diff(P[:, (0, 2)], axis=0), axis=1); skate.append(d[down[:-1] & down[1:]].sum())
        out.update(feet=float(max(go)) / G, lift=float(max(up)) / G, skate=float(np.median(skate)) / G)
    return out


@lru_cache(1)
def table():
    d = json.loads(Path(__file__).with_name('pace.json').read_text(encoding='utf8')); return [dict(zip(d['cols'], r)) for r in d['rows']]


def kind_of(clip):
    """attack, walk, death or special from a clip's name; None for what has no real ones here (idle, block, warnings, the parts of a longer one)."""
    n = clip.lower()
    if '+' in n: return 'special'          # a warning and its blow: from the stand to the stand, like the 57 real specials
    if any(w in n for w in ('warn', 'idle', 'stand', 'loop', 'block', 'hit', 'recover', 'asleep', 'wake', 'full')): return None
    return next((k for k in ('walk', 'death', 'attack', 'special') if n.startswith(k)), 'walk' if n.startswith('run') else None)


def group(size): return 'small' if size < 3 else 'large' if size == 3 else 'boss'


def beside(r, kind, size):
    """r: what `read` gave. -> dict(name of the group, n, rows {measure: (ours, lowest twentieth, middle, highest twentieth of the real ones, outside?)}, out, as_odd: share of the real ones outside in as many, jerks: both over nine in ten, jerky: share of the real ones that are)"""
    A = [x for x in table() if x['kind'] == kind]; B = [x for x in A if group(x['size']) == group(size)]; own = len(B) >= 40; X = B if own else A; rows = {}; n = np.zeros(len(X), int)
    for k in WORDS:
        v = np.array([math.nan if x[k] is None else x[k] for x in X], float)
        if k in NOT[kind] or k not in r or np.isnan(v).all(): continue
        lo, mid, hi = np.nanpercentile(v, (5, 50, 95)); n += (v < lo) | (v > hi); rows[k] = (r[k], float(lo), float(mid), float(hi), bool(r[k] < lo - 1e-9 or r[k] > hi + 1e-9))
    top = {k: np.percentile([x[k] for x in A], 90) for k in ('still', 'burst')}; out = [k for k, q in rows.items() if q[4]]          # rest and burst hardly differ with the size: beside all of them
    return dict(group=dict(small='of one and two tiles', large='of three tiles', boss='of four tiles and more')[group(size)] if own else 'of every size', n=len(X), rows=rows, out=out, as_odd=float((n >= max(1, len(out))).mean()), jerks=all(r[k] >= top[k] for k in top), jerky=float(np.mean([all(x[k] >= top[k] for k in top) for x in A])))


def lines(a, clip, whole=False):
    """What `check` (whole: `motion`) says of one clip of the piece a: a list of lines, empty when it has nothing to say."""
    from .moments import shown
    kind = kind_of(clip)
    if a.d['kind'] != 'creature' or not kind or any(n.split(':')[0] not in a.d['clips'] for n in clip.split('+')): return []
    m, c = a.body(), a.clip(clip)
    if len(c['lengths']) < 3: return []
    r = read(m, c, a.d['scale'], a.d.get('feet')); s = shown(m, c); r.update(step=s['step'], bend=s['bend']); b = beside(r, kind, a.d.get('size', 1)); f = lambda k, v: f'{v:.0f}' if k in ('cycles', 'start', 'rest') else f'{v:.3f}' if k in ('speed', 'fastest') else f'{v:.2f}'
    say = lambda k: '{} {} (real {} to {}, middle {})'.format(WORDS[k], *(f(k, b['rows'][k][i]) for i in (0, 1, 3, 2))); out = []; head = f'{clip}, beside {b["n"]} real {kind}s {b["group"]} since 2019'
    if whole: out += [head + ' (nine in ten lie between; times in cycles, ways in shares of the body\'s spread):'] + ['   ' + say(k) + (' <- outside' if k in b['out'] else '') for k in b['rows']]
    if b['out']:
        far = f'outside in {len(b["out"])} of {len(b["rows"])}; so are {b["as_odd"]:.0%} of the real ones' + (': RARE, look at it' if b['as_odd'] <= .1 else '')
        out.append('   ' + far if whole else f'{head}, outside nine in ten: ' + '; '.join(map(say, b['out'])) + f' ({far})')
    if '+' in clip: out = [l for l in out if whole] + seams(a, clip, whole)          # how long a warning lasts and rests is the fight's own: only told when asked
    if kind == 'attack' and b['jerks']: out.append(f'{clip} GOES IN JERKS: at rest for {r["still"]:.0%} of its time, {r["burst"]:.0%} of its way in the fastest tenth; {b["jerky"]:.0%} of real attacks do both, and the old ones of ours that every judge found. Do not spread the time (0 of 12: the blow goes soft): keep his own poses and the pace of the blow, take the dead time out before and after, let hips, step and turn go as far as real ones do (craft/motion.md, `Mending an old attack`)')
    return out


def seams(a, clip, whole=False):
    """Where the parts of `warn+hit` meet: how far the body jumps from the last pose of the one to the first of the other, beside its largest step from key to key within half a second around it. Shares of the body's spread."""
    from .check import poses
    m, c = a.body(), a.clip(clip); u, w = weights(m); K = [np.asarray(p, float)[u] for p in poses(m, c)]; G = math.sqrt(float(w @ ((K[0] - w @ K[0]) ** 2).sum(1))); go = np.array([0.] + [float(w @ np.linalg.norm(b - a_, axis=1)) / G for a_, b in zip(K, K[1:])]); t = np.cumsum([0, *c['lengths'][:-1]]); out = []
    for j, (x, y) in zip(c['joints'], zip(c['parts'], c['parts'][1:])):
        i = int(np.searchsorted(t, j)); near = [go[k] for k in range(1, len(go)) if k != i and abs(t[k] - j) <= 25]; jump, most = float(go[i]), max(near or [0.]); bad = jump > .05 and jump > 1.5 * most
        if bad or whole: out.append(f'{clip}: where {x} ends and {y} begins (cycle {j}) he goes {jump:.2f} of his spread from one key to the next, the largest step near it {most:.2f}' + (': THE JOINT SHOWS, if a fight plays these two one after the other (which it plays: "chains" in asset.json). The last pose of the one is the first of the other: osrs.py struck X a+b --join 24' if bad else ''))
    return out


def tones(m):
    """Tones in effect: how many equally large ones the paint of the solid body amounts to (e to the entropy of its area)."""
    f = m.solid(); F = m.F[f]; a = np.linalg.norm(np.cross(m.V[F[:, 1]] - m.V[F[:, 0]], m.V[F[:, 2]] - m.V[F[:, 0]]), axis=1); p = np.bincount(np.unique(m.C[f], return_inverse=True)[1].ravel(), weights=a); p = p[p > 0] / p.sum(); return math.exp(-float((p * np.log(p)).sum()))


def tones_line(m):
    """579 real fighting bodies drawn for Old School (model 36000 and up, 700 to 4000 faces): tenth 4.6, middle 8.9, ninetieth 15.9."""
    t = tones(m); return f'paint: {t:.0f} tones in effect; the game\'s own bodies carry about nine, six in seven of them fifteen or fewer. Fewer, larger patches of ONE tone (by measure; judges have not been seen to mind it)' if t > 15 else None


def said(a):
    """What `check` says of movement and paint."""
    from . import share
    from .asset import chains; out = [l for n in [*a.d['clips'], *(chains(a) if a.d['kind'] == 'creature' else [])] for l in lines(a, n) + share.lines(a, n)]; t = tones_line(a.body()) if a.d['kind'] == 'creature' else None; return out + ([t] if t else [])
