"""What a model's paint is made of, apart from its shape: fields, their tones, the way from the body's colour to the accent. Numbers for every kind of model (craft/blind.md, "Is it our paint?").
And `wear(m, donor)`: the donor's paint on another shape, field for field and tone for tone, the test that tells shape and paint apart."""
import re
from collections import Counter, defaultdict
import numpy as np
from . import colour
from .model import Model
from .stroke import families
from .tells import _roots

HARD = 45          # rgb distance of two faces that touch: a border that is seen


def _mesh(m):
    d = m.solid(); V = m.V; F = m.F[d]; C = m.C[d]; T = V[F]; A = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; k = A > 1e-6; F, C, A = F[k], C[k], A[k]; key = {}; W = np.array([key.setdefault(tuple(v), len(key)) for v in V.tolist()]); E = defaultdict(list)
    for i, f in enumerate(W[F]):
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if f[a] != f[b]: E[min(f[a], f[b]), max(f[a], f[b])].append(i)
    P = np.array(list(key), float); N = [(x[0], j, float(np.linalg.norm(P[a] - P[b]))) for (a, b), x in E.items() for j in x[1:]]; return V, F, C, A, N, W


def rgb(C): return np.array([colour.rgb(int(c)) for c in C], float).reshape(-1, 3) * (255 if max(colour.rgb(127)) <= 1.01 else 1)


def facts(m):
    V, F, C, A, N, W = _mesh(m); S = A.sum(); a = A / S; H, s, L = C >> 10, C >> 7 & 7, (C & 127).astype(float); fam = families(C, A); n = fam.max() + 1; sh = np.array([a[fam == i].sum() for i in range(n)]); R = rgb(C)
    I = np.array([(i, j) for i, j, _ in N], int).reshape(-1, 2); w = np.array([x for *_, x in N]); D = np.linalg.norm(R[I[:, 0]] - R[I[:, 1]], axis=1) if len(I) else np.zeros(0); same = fam[I[:, 0]] == fam[I[:, 1]] if len(I) else np.zeros(0, bool)
    step = float(np.mean(np.abs(L[I[same, 0]] - L[I[same, 1]]))) if same.any() else 0.
    # the accent: the field of 0.4 to 20% that stands out most from the body's own colour in rgb; the leap: the largest single jump on the easiest way to it over faces that touch
    mean = np.array([np.average(R[fam == i], axis=0, weights=a[fam == i]) for i in range(n)]); big = int(sh.argmax()); cand = [i for i in range(n) if i != big and .004 < sh[i] <= .2]; acc = max(cand, key=lambda i: np.linalg.norm(mean[i] - mean[big])) if cand else big; far = float(np.linalg.norm(mean[acc] - mean[big]))
    par = list(range(len(F))); has = {i: {int(fam[i])} for i in range(len(F))}
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    leap = far
    for q in np.argsort(D):
        x, y = find(I[q, 0]), find(I[q, 1])
        if x == y: continue
        u = has[x] | has[y]
        if big in u and acc in u and big != acc: leap = float(D[q]); break
        par[y] = x; has[x] = u
    pc = _roots(len(F), [(i, j) for i, j in I if fam[i] == fam[j]]); fl = Counter()
    for k, x in zip(pc, a): fl[k] += x
    hs = lambda i: (float(np.average(H[fam == i], weights=a[fam == i])), float(np.average(s[fam == i], weights=a[fam == i]))); (h0, s0), (h1, s1) = hs(big), hs(acc); dh = min(abs(h0 - h1), 64 - abs(h0 - h1)) if min(s0, s1) >= .5 else 0.
    lm = float(L @ a)
    return dict(mud=round(float(a[(s == 1) & (H >= 3) & (H <= 12)].sum()), 2), grey=round(float(a[s == 0].sum()), 2), sat=round(float(s @ a), 1), vivid=round(float(a[(s >= 5) & (L >= 30)].sum()), 2), light=round(lm), spread=round(float(np.sqrt(((L - lm) ** 2) @ a)), 1), pale=round(float(a[L > 60].sum()), 2), dark=round(float(a[L < 15].sum()), 2),
                step=round(step, 1), paints=int((sh > .03).sum()), main=round(float(sh.max()), 2), tones=len(set(C.tolist())), fields=sum(x > .005 for x in fl.values()), specks=round(sum(x for x in fl.values() if x < .005), 2), borders=round(float(w[D > HARD].sum() / S ** .5), 1), hard=round(float(w[D > HARD].sum() / max(1e-9, w.sum())), 3), jump=round(float((w * D).sum() / max(1e-9, w.sum())), 1),
                far=round(far), leap=round(leap), turn=round(dh), rise=round(s1 - s0, 1), accent=round(float(sh[acc]) if acc != big else 0., 3))


def plan(m):
    """The paint as a plan, biggest field first: [(share of the surface, [(colour, share of the field), .. dark to light])]. A field is one paint as a player sees it (stroke.families: hue within 3, saturation within 2)."""
    V, F, C, A, N, W = _mesh(m); fam = families(C, A); out = []
    for i in range(fam.max() + 1):
        k = fam == i; c = Counter()
        for x, a in zip(C[k].tolist(), A[k]): c[x] += a
        t = sum(c.values()); out.append((float(t / A.sum()), sorted(((x, a / t) for x, a in c.items()), key=lambda q: (q[0] & 127, q[0]))))
    return sorted(out, key=lambda q: -q[0])


def match(mine, theirs, least=.01):
    """Which of their fields each of ours takes: the biggest the biggest, the second the second; what we have more than they goes to the field of theirs nearest in lightness (so a dark crease stays dark)."""
    lt = lambda f: sum((c & 127) * a for c, a in f[1]); big = [i for i, f in enumerate(theirs) if f[0] >= least] or [0]; out = []
    for i, f in enumerate(mine): out.append(big[i] if i < len(big) and f[0] >= least else min(big, key=lambda j: abs(lt(theirs[j]) - lt(f))))
    return out


def table(m, donor):
    """{colour of m: colour of the donor}: field for field (match), and inside a field step for step: the darkest tenth of ours takes the tone of their darkest tenth. donor: a Model or a plan()."""
    P = plan(m); D = donor if isinstance(donor, list) else plan(donor); T = {}
    for f, j in zip(P, match(P, D)):
        q = np.cumsum([a for _, a in D[j][1]]); at = 0.
        for c, a in f[1]: T[c] = D[j][1][min(int(np.searchsorted(q, at + a / 2)), len(q) - 1)][0]; at += a
    return T


def wear(m, donor, keep=()):
    """A copy of m in the donor's paint, its shape and its fields untouched: only which colour each field has. keep: colours left as they are. The cross of craft/blind.md:
    wear(real, ours) is the real shape in our paint, wear(ours, real) our shape in the real paint. A colour table, so it is also a `recolor` list for a server."""
    T = {c: x for c, x in table(m, donor).items() if c not in keep}; n = m.copy(); k = m.solid(); n.d['colors'] = [T.get(int(c), int(c)) if s else int(c) for c, s in zip(m.d['colors'], k)]; return n


HELP = """Shape or paint? Cross a piece of yours with a real one.
    python osrs.py cross FOLDER REAL OUT [--other REAL2] [--mine FOLDER2]
REAL: an npc (creature), an object, or for gear HELM,BODY,LEGS or one item of the slot. Writes folders that every other command takes (lineup, board, build no more):
    OUT/oo  your shape, your paint          OUT/or  your shape, the real one's paint
    OUT/ro  the REAL shape, your paint      OUT/rr  the real one as it is
    OUT/rx  the real shape in the paint of ANOTHER real one (--other)          OUT/ox  your shape in another paint of YOURS (--mine)
rx and ox are not decoration: without them a strange paint is taken for a bad one (craft/blind.md). The paint goes over as a table of colours, field for field by size and tone for tone inside a field; where each
field lies stays with the shape. The light of the surface (ambient, contrast) goes with the paint. Same name, same "lineup": the same company and places for all, if you name four real ones or more in asset.json."""


def _whole(parts): return Model.combine(list(parts))


def cross(folder, real, out, other=None, mine=None):
    """-> the folders written. See HELP."""
    import json, shutil
    from pathlib import Path
    from .asset import Asset, game
    from . import gear
    folder, out = Path(folder), Path(out); d = json.loads((folder / 'asset.json').read_text(encoding='utf8')); kind = d.get('kind', 'creature'); made = []

    def side(w):
        """One side: its models {file: Model}, the light of each, and what asset.json needs besides."""
        if kind == 'gear':
            if isinstance(w, Path):
                g = gear.Gear(w); P = {f'{s}-{x}.bin': g.models(x)[gear.SLOTS[s]][0] for s in g.pieces for x in 'mf'}; it = {s: gear.item(p['donor']) if p.get('donor') else {} for s, p in g.pieces.items()}
                return P, {s: [g.pieces[s].get(k, it[s].get(k, 0)) for k in ('ambient', 'contrast')] for s in g.pieces}, dict(pieces={s: dict(donor=g.pieces[s].get('donor'), male=f'{s}-m.bin', female=f'{s}-f.bin') for s in g.pieces})
            ids = {gear.NAME[gear.slot_of(i)]: i for i in w}; return {f'{s}-{x}.bin': gear.worn(i, x) for s, i in ids.items() for x in 'mf'}, {s: [gear.item(i).get(k, 0) for k in ('ambient', 'contrast')] for s, i in ids.items()}, dict(pieces={s: dict(donor=i, male=f'{s}-m.bin', female=f'{s}-f.bin') for s, i in ids.items()})
        if isinstance(w, Path): a = Asset(w); return {'model.bin': a.body()}, {'': [a.d.get('ambient', 0), a.d.get('contrast', 0)]}, {k: a.d[k] for k in ('size', 'scale', 'clips', 'merge_normals') if k in a.d}
        q = (game().npc if kind == 'creature' else game().obj)(w[0]); an = q['animations'] if kind == 'creature' else None
        m = game().body(w[0]) if kind == 'creature' else _whole(game().model(k) for k in q['models']).recolour(q.get('recolor')); say = dict(size=q['size'], scale=list(q['scale']), clips={k: an[i] for k, i in (('idle', 0), ('walk', 3)) if an[i] != -1}) if an else dict(size=list(q['size']), merge_normals=bool(q.get('merge_normals')), clips={'idle': q['anim']} if q.get('anim', -1) not in (-1, None) else {})
        return {'model.bin': m}, {'': [q.get('ambient', 0), q.get('contrast', 0)]}, say
    S = dict(o=side(folder), r=side(real)); S.update({k: side(w) for k, w in (('x', other), ('m', mine)) if w})
    coat = lambda s: _whole(m for f, m in s[0].items() if not f.endswith('-f.bin'))
    for name, a, b in (('oo', 'o', 'o'), ('or', 'o', 'r'), ('ro', 'r', 'o'), ('rr', 'r', 'r')) + ((('rx', 'r', 'x'),) if other else ()) + ((('ox', 'o', 'm'),) if mine else ()):
        q = out / name; shutil.rmtree(q, ignore_errors=True); q.mkdir(parents=True); T = {} if a == b else table(coat(S[a]), coat(S[b])); near = lambda c: T[c] if c in T else T[min(T, key=lambda x: abs((x >> 7) - (c >> 7)) * 200 + abs((x & 127) - (c & 127)))]
        for f, m in S[a][0].items(): m = m.copy(); k = m.solid(); m.d['colors'] = [near(int(c)) if T and s else int(c) for c, s in zip(m.d['colors'], k)]; m.save(q / f)
        e = {k: d[k] for k in ('name', 'kind', 'wear', 'slot', 'lineup', 'spot') if k in d and k != 'slot'}; e.setdefault('name', folder.name); e['kind'] = kind; e.update(json.loads(json.dumps(S[a][2]))); lt = S[b][1]
        if kind == 'gear': [p.update(ambient=lt.get(s, [0, 0])[0], contrast=lt.get(s, [0, 0])[1]) for s, p in e['pieces'].items()]; e['peers'] = {'the real one': list(real)}
        else: e.update(models=['model.bin'], ambient=lt[''][0], contrast=lt[''][1], peers=[real[0]])
        if a == 'o' and kind != 'gear': [shutil.copytree(folder / c, q / c, dirs_exist_ok=True) for c in {c for c in e.get('clips', {}).values() if isinstance(c, str)} if (folder / c).is_dir()]
        (q / 'asset.json').write_text(json.dumps(e, indent=1), encoding='utf8'); made.append(q)
    return made


def main(argv):
    from pathlib import Path
    from .options import split
    a, o = split(list(argv), ('other', 'mine'), ())
    if len(a) != 3: print(HELP); return 0
    n = lambda s: [int(x) for x in re.split(r'[,+]', s)]
    for p in cross(a[0], n(a[1]), a[2], n(o['other']) if 'other' in o else None, Path(o['mine']) if 'mine' in o else None): print('written', p)
    print('Now the same three others and the same place for each: craft/blind.md, "Shape or paint?"'); return 0
