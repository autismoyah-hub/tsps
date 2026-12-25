"""Use a real skeleton for a new skin. describe(npc) prints what the skeleton needs from your mesh, in author space (x, up, back):
every label with where the real body carries it, what it turns about and what moves it; and draws the real joints turned one by one.
seat(asset) compares the turning points on your mesh with the real one's: a joint in the wrong place bends in the wrong place."""
from pathlib import Path
import numpy as np
from .asset import Asset, game, read_clip


def tree(base):
    """[(origin group, pivot labels, [transform groups], labels moved)] in stored order; parent = the smallest joint that also moves all of it."""
    T, Ls = base['types'], base['labels']; J = []; i = 0
    while i < len(T):
        if T[i] != 0: i += 1; continue
        j = i + 1; g = []
        while j < len(T) and T[j] != 0: g.append(j); j += 1
        moved = set().union(*[set(Ls[k]) for k in g if T[k] in (1, 2, 3)]) if g else set()
        J.append(dict(origin=i, pivot=list(Ls[i]), groups=g, moved=moved)); i = j
    for a in J:
        up = [b for b in J if b is not a and a['moved'] and a['moved'] < b['moved']]
        a['parent'] = min(up, key=lambda b: len(b['moved']))['origin'] if up else None
    return J


def spots(m):
    """{label: (centre, half extent, count)} in author space over drawn vertices, falling back to all."""
    V = m.V * [1, -1, 1]; L = m.L; out = {}
    for l in sorted(set(L.tolist())):
        P = V[L == l]; out[l] = (P.mean(0).round(1), (np.ptp(P, axis=0) / 2).round(1), len(P))
    return out


def used(seqs):
    """Groups any of these clips really move: the only joints that matter for them."""
    g = set()
    for q in seqs:
        for f, b in read_clip(q)['frames']:
            if not b: raise SystemExit(f'sequence {q} is a weighted clip: its bones are not labels. A new skin on a weighted skeleton is not supported; make your own')
            g |= {k for k, v in f['groups'].items() if any(x != (128 if b['types'][k] == 3 else 0) for x in v)}
    return g


def chart(m, out, scale=None):
    """Where every label lies: the body from the side, front and top as a flat drawing, one colour and one number a label."""
    import colorsys
    from collections import Counter
    from PIL import Image, ImageDraw
    A = m.V * [1, -1, 1]; F = m.F[m.solid()]; L = m.L; size = np.ptp(A, axis=0).max(); S = scale or 620 / size; ims = []
    hue = lambda l: tuple(int(255 * c) for c in colorsys.hsv_to_rgb(l * .137 % 1, .85, .75))
    for ax, ay, deep, sg in ((2, 1, 0, 1), (0, 1, 2, -1), (0, 2, 1, 1)):
        fy = 1 if ay == 1 else -1; X, Y = A[:, ax] * S, -A[:, ay] * S * fy; ox, oy = 24 - X.min(), 24 - Y.min()
        im = Image.new('RGB', (int(np.ptp(X)) + 48, int(np.ptp(Y)) + 48), (240, 240, 240)); d = ImageDraw.Draw(im); lab = np.array([Counter(L[f].tolist()).most_common(1)[0][0] for f in F])
        for i in np.argsort(sg * A[F][:, :, deep].mean(1)):
            c = hue(int(lab[i])); d.polygon([(ox + X[v], oy + Y[v]) for v in F[i]], fill=tuple(int(k * .35 + 165) for k in c), outline=c)
        for l in sorted(set(L[np.unique(F)].tolist())): P = np.isin(np.arange(len(L)), F) & (L == l); d.text((ox + X[P].mean() - 5, oy + Y[P].mean() - 5), str(l), fill=(0, 0, 0))
        ims.append(im)
    from . import stage
    stage.grid([ims], out, None, ['side (head left)', 'front', 'top (head up)']); print('picture:', out)


def face_labels(m, npc):
    """Give a new skin the real body's FACE labels, so that clips which fade or hide faces (most deaths) work on it: each face takes the
    face label of the nearest real face that moves with the same label. Call it on the finished model, before save."""
    from collections import Counter
    r = game().body(npc); top = lambda x: np.array([Counter(x.L[f].tolist()).most_common(1)[0][0] for f in x.F]); lm, lr = top(m), top(r); a, b = m.V[m.F].mean(1), r.V[r.F].mean(1)
    fr = np.array(r.d['face_skins'] if r.d['face_skins'] is not None else [0] * len(b)); out = []
    for c, l in zip(a, lm):
        k = np.nonzero(lr == l)[0]; k = k if len(k) else np.arange(len(b)); out.append(int(fr[k[np.linalg.norm(b[k] - c, axis=1).argmin()]]))
    m.d['face_skins'] = out; return m


def pins(skin, npc, seqs=None):
    """The older way, by hand; `wear` does all of it. Hidden turning points for a skin on a real skeleton, exactly where the real body has them. Then your visible rings may carry any label
    of the joint EXCEPT the pivot labels printed here, and no joint is out of place. Call it before finish(). -> the pivot labels taken"""
    g = game(); d = g.npc(npc); b = g.seq_base(d['animations'][0]); r = g.body(npc); A = r.V * [1, -1, 1]; J = tree(g.base(b)); U = used(seqs or list(g.same_skeleton(b))[:16])
    use = [j for j in J if any(k in U for k in j['groups']) and np.isin(r.L, j['pivot']).any()]; ls = sorted({l for j in use for l in j['pivot'] if (r.L == l).any()})
    C = np.array([A[r.L == l].mean(0) for l in ls]); W = np.array([[1 / sum(x in ls for x in j['pivot']) if l in j['pivot'] else 0 for l in ls] for j in use])
    T = np.array([A[np.isin(r.L, j['pivot'])].mean(0) for j in use]); C += np.linalg.lstsq(W, T - W @ C, rcond=None)[0]          # every joint's mean lands on the real turning point
    done = dict(zip(ls, C))
    for l, p in done.items(): skin.pin(int(l), *p)
    print('pivot labels taken by hidden pins; do not use them on visible vertices:', sorted(int(x) for x in done)); return done


def wear(skin, npc, parts=None, seqs=None):
    """A new skin on a real skeleton in ONE call, the last thing before `finish`: every vertex gets the label of the real body's flesh it lies on, and hidden pins bring every joint's turning point
    to where the real one has it. Pivot labels may lie on your rings like all others: the pins make up for it (`balance`).

        s.part('body'); ...; s.part('leg'); ...; s.part('jaw'); ...
        skeleton.wear(s, 13029, {'jaw': [53, 54]}); m = s.finish(); skeleton.face_labels(m, 13029)

    What must be true of the skin: back line, hips, knees, hocks and paws within a few units of the real ones (it may be fatter); legs, arms, wings, ears, jaw each made under a `s.part` of its own, not the trunk's.
    How it chooses: a piece that spans the middle (trunk, neck, head, tail) takes only labels that lie on the middle line, a piece on one side those of the limb it lies on; each ring that `cut`, `ring`, `limb`
    or `leg` made goes with ONE joint. What lies on no limb (a stub, a horn, a tooth) is one stiff lump with the label it grows from.
    parts: {part name: label, or [labels] to choose from, or 'rigid'}, where you know better: a lower jaw with its teeth; a hump that shall not bend. It overrules numbers given with s.part(name, 42).
    -> {vertex: label}. Then `osrs.py check`: "skin opens" names the two labels of what is still wrong."""
    from collections import defaultdict
    parts = {k: [v] if isinstance(v, (int, np.integer, str)) else list(v) for k, v in (parts or {}).items()}; g = game(); d = g.npc(npc); b = g.seq_base(d['animations'][0]); r = g.body(npc); J = tree(g.base(b)); by = {j['origin']: j for j in J}
    u = np.unique(r.F[r.solid()]); A = (r.V * [1, -1, 1])[u].astype(float); L = r.L[u]; long = np.ptp(A, axis=0).max(); own = {}
    for j in J:
        for l in j['moved']:
            if l not in own or len(j['moved']) < len(by[own[l]]['moved']): own[l] = j['origin']
    lie = {o: A[np.isin(L, list(by[o]['moved']))][:, 0] for o in set(own.values())}; middle = {o for o, x in lie.items() if len(x) and (np.abs(x).max() < .02 * long or abs(x.mean()) < .03 * long and np.ptp(x) > .02 * long)}
    mine = np.array([own.get(int(l), -1) for l in L]); mid = np.isin(mine, list(middle)); P = np.array(skin.P, float); link = defaultdict(set); out = {}; pieces = []
    [link[p].update({(f[0], f[1]), (f[1], f[2])}) for f, p in zip(skin.F, skin.part_of) if p != 'pin']; edges = [e for E in link.values() for e in E]; dist = lambda V, use: np.linalg.norm(V[:, None] - A[use][None], axis=2)
    for p, E in link.items():          # the pieces of each part, joined where faces join
        up = {}
        def top(x):
            while up.setdefault(x, x) != x: x = up[x]
            return x
        for i, k in E: up[top(i)] = top(k)
        q = defaultdict(list); [q[top(x)].append(x) for x in up]; pieces += [(p, sorted(x)) for x in q.values()]
    pieces.sort(key=lambda x: -int(P[x[1]][:, 0].min() < 0 < P[x[1]][:, 0].max()) * np.ptp(P[x[1]], axis=0).max())          # the trunk first: a leg's root ring belongs to it

    def way(a, c):
        """The joints between two, by way of the one that carries both."""
        up = lambda o: [] if o is None else [o] + up(by[o]['parent']); x, y = up(a), up(c); m = next((o for o in x if o in y), None); return [] if m is None else [o for o in x[:x.index(m)] + y[:y.index(m)] + [m] if o not in (a, c)]

    def rings(vs, use):
        """Each ring with one joint, that of the nearest flesh. Where two neighbouring rings would leave out a joint between them, the nearer one takes it, so that the bend is spread as on the real body."""
        left = set(vs); R = []; Lb, mb = L[use], mine[use]
        for q in getattr(skin, 'loops', ()):
            x = [v for v in dict.fromkeys(q) if v in left]
            if len(x) < 4: continue
            n = dist(P[x], use); far = {o: n[:, mb == o].min(1).mean() for o in set(mb.tolist()) if o >= 0}
            if far: R.append([x, n, far, min(far, key=far.get)]); left -= set(x)
        at = {v: i for i, r in enumerate(R) for v in r[0]}; pairs = {tuple(sorted((at[a], at[c]))) for a, c in edges if a in at and c in at and at[a] != at[c]}
        while True:
            now = [r[3] for r in R]; todo = [(R[x][2][o], o, x) for y in pairs for o in way(now[y[0]], now[y[1]]) if o not in now for x in y if R[x][2].get(o, 1e9) < .04 * long and now.count(now[x]) > 1]
            if not todo: break
            _, o, x = min(todo); R[x][3] = o
        for x, n, _, o in R: l = min(sorted(set(Lb[mb == o].tolist())), key=lambda l: n[:, Lb == l].min(1).mean()); out.update({v: int(l) for v in x})
        for v in sorted(left):          # a point between two rings goes with one of its neighbours
            o = {own[out[k]] for e in edges if v in e for k in e if k in at}; ok = use & np.isin(mine, list(o)); ok = ok if ok.any() else use; out[v] = int(L[ok][dist(P[v][None], ok).argmin()])

    def lump(vs, new):
        old = [v for v in vs if v in out] or [v for v in out if v not in vs]; l = out[old[np.linalg.norm(P[old][:, None] - P[new][None], axis=2).min(1).argmin()]] if old else int(L[mid][dist(P[new], mid).mean(0).argmin()]); out.update({v: l for v in new})
    for p, vs in pieces:
        new = [v for v in vs if v not in out]; V = P[vs]; x0, x1 = V[:, 0].min(), V[:, 0].max()
        if not new: continue
        if parts.get(p) == ['rigid']: lump(vs, new); continue
        if p in parts: use = np.isin(L, parts[p]); assert use.any(), f'{p}: the real body has none of the labels {parts[p]}'; out.update({v: int(L[use][i]) for v, i in zip(new, dist(P[new], use).argmin(1))}); continue
        if x1 - x0 < 4 and abs(x0 + x1) < 4 or x0 < -1 and x1 > 1 and abs(x0 + x1) < .35 * (x1 - x0):          # it spans the middle
            lump(vs, new) if np.ptp(V, axis=0).max() < .25 * long and dist(V, mid).min(1).mean() > .035 * long else rings(new, mid); continue
        side = ~mid & (np.sign(A[:, 0]) == np.sign(V[:, 0].mean())); rings(new, side) if side.any() and dist(V, side).min(1).mean() <= dist(V, mid).min(1).mean() else lump(vs, new)
    for v, l in out.items(): out[v] = int(skin.L[v]) if isinstance(skin.L[v], (int, np.integer)) and not any(v in vs for p, vs in pieces if p in parts) else l
    for v, l in out.items(): skin.L[v] = l
    print(f'{len(out)} vertices on {len({own.get(l) for l in out.values()})} joints of skeleton {b}'); balance(skin, npc, seqs); return out


def balance(skin, npc, seqs=None):
    """Hidden pins that put the centre of ALL vertices with a joint's pivot labels, yours and the pins together, on the real turning point. `pins` is the older way: there no visible vertex may carry a pivot label."""
    g = game(); d = g.npc(npc); b = g.seq_base(d['animations'][0]); r = g.body(npc); A = r.V * [1, -1, 1]; U = used(seqs or list(g.same_skeleton(b))[:16]); seen = {i for f in skin.F for i in f}; P, L = np.array(skin.P, float), skin.L
    use = [j for j in tree(g.base(b)) if any(k in U for k in j['groups']) and np.isin(r.L, j['pivot']).any()]; ls = sorted({l for j in use for l in j['pivot'] if (r.L == l).any()}); C = np.array([A[r.L == l].mean(0) for l in ls]); T = np.array([A[np.isin(r.L, j['pivot'])].mean(0) for j in use])
    on = [[i for i in seen if L[i] == l] for l in ls]; S = np.array([P[i].sum(0) if i else np.zeros(3) for i in on]); n = np.array([len(i) for i in on], float); k = np.ones(len(ls)); has = np.array([[l in j['pivot'] for l in ls] for j in use], float)
    for _ in range(60):          # few pins stand far out to outweigh many vertices: more of them, nearer
        W = has * (3 * k); X = C + np.linalg.lstsq(W, (has @ (n + 3 * k))[:, None] * T - has @ S - W @ C, rcond=None)[0]; far = np.linalg.norm(X - C, axis=1); more = np.where(k < 8, far, 0)
        if more.max() < .25 * np.ptp(A, axis=0).max(): break
        k[more.argmax()] += 1
    for l, x, c in zip(ls, X, k.astype(int)):
        left = x * c
        for i in range(c): q = np.round(left / (c - i)); skin.pin(int(l), *q); left = left - q
    P = np.array(skin.P, float); seen = sorted({i for f in skin.F for i in f}); La = np.array([skin.L[i] if isinstance(skin.L[i], (int, np.integer)) else -1 for i in seen]); off = [float(np.linalg.norm(P[seen][np.isin(La, j['pivot'])].mean(0) - t)) for j, t in zip(use, T)]
    print(f'{int(k.sum())} hidden pins; the turning points of {len(use)} joints lie at most {max(off):.1f} units from the real ones'); return {j['origin']: o for j, o in zip(use, off)}


def describe(npc, out='skeleton.png', seqs=None):
    g = game(); d = g.npc(npc); m = g.body(npc); q = d['animations'][0]; b = g.seq_base(q); base = g.base(b); S = spots(m); names = g.names('seq')
    fam = g.same_skeleton(b); seqs = seqs or ([s for s in (d['animations'][0], d['animations'][3]) if s != -1] + [i for i, n in fam.items() if any(w in n for w in ('attack', 'death', 'defend', 'block'))][:10]); U = used(seqs); J = tree(base)
    print(f'{npc} {d["name"]}: skeleton {b}, size {d["size"]}, scale {d["scale"]}. Coordinates are the model\'s own (before scale): x across, up, back (head at negative back).')
    print('clips on this skeleton:', '; '.join(f'{i} {n}' for i, n in fam.items())); print('used below:', seqs)
    print('\nLABELS of the real body (give the same number to the vertices of yours that must move like it)')
    own = {}
    for j in J:
        for l in j['moved']:
            if l not in own or len(j['moved']) < len(own[l]['moved']): own[l] = j
    for l, (c, e, n) in S.items():
        j = own.get(l); live = j and any(k in U for k in j['groups'])
        print(f'  {l:3d}  centre ({c[0]:.0f}, {c[1]:.0f}, {c[2]:.0f})  half size ({e[0]:.0f}, {e[1]:.0f}, {e[2]:.0f})  {n:3d} vertices  last moved by joint {j["origin"] if j else "-"}{"" if live else "  (still in these clips)"}')
    print('\nJOINTS (the turning point is the centre of ALL your vertices that carry the pivot labels: keep them as a ring round the bend)')
    lab = m.L; V = m.V * [1, -1, 1]
    for j in J:
        if not any(k in U for k in j['groups']): continue
        p = V[np.isin(lab, j['pivot'])]; c = p.mean(0).round(0) if len(p) else None
        kinds = ''.join({1: 'M', 2: 'T', 3: 'S', 5: 'A'}[base['types'][k]] for k in j['groups'])
        print(f'  joint {j["origin"]:3d} parent {str(j["parent"]):4s} {kinds:3s} pivot labels {j["pivot"]} at {tuple(int(x) for x in c) if c is not None else "no vertex"}  moves {sorted(j["moved"] & set(S))}')
    missing = [j['pivot'] for j in J if any(k in U for k in j['groups']) and j['pivot'] and not np.isin(lab, j['pivot']).any()]
    if missing: print('pivots with no vertex even on the real body:', missing)
    chart(m, Path(out).with_name(Path(out).stem + '-labels.png'))
    fades = [q for q in seqs if any(b['types'][k] == 5 and any(v) for f, b in read_clip(q)['frames'] if b for k, v in f['groups'].items())]
    if fades: print('these clips fade faces by FACE label (give yours with skeleton.face_labels(model, npc)):', fades)
    # picture: the real body with its joints turned alone
    from . import look
    a = Asset.__new__(Asset); a.dir = Path('.').resolve(); a.d = dict(kind='creature', models=list(d['models']), recolor=d['recolor'], size=d['size'], scale=d['scale'], clips={'idle': q}, peers=[]); a.name = d['name']
    look.joints(a, out=out, only=[k for j in J for k in j['groups'] if base['types'][k] == 2 and k in U])
    return b


def seat(a, seqs=None):
    """Our turning points against the real owner of the skeleton. a.d['skeleton_of'] = the real NPC id."""
    g = game(); r = a.d.get('skeleton_of'); d = g.npc(r); R = g.body(r); m = a.body(); seqs = seqs or [c for c in a.d['clips'].values() if isinstance(c, int)]; bad = []
    base = g.base(g.seq_base(seqs[0])); U = used(seqs); A = lambda x: x.V * [1, -1, 1]; size = np.ptp(A(m), axis=0).max()
    have = set(m.L.tolist())
    for j in tree(base):
        if not any(k in U for k in j['groups']): continue
        o, t = np.isin(m.L, j['pivot']), np.isin(R.L, j['pivot'])
        if t.any() and not o.any(): bad.append(f'joint {j["origin"]}: no vertex carries its pivot labels {j["pivot"]}: it turns about the middle of the world'); continue
        need = j['moved'] & set(R.L.tolist())
        if need and not need & have: (bad.append if len(need) > 3 else lambda t: print('  ' + t + ' (right, if your animal has no such part: a forelock, a tail tuft, an eyelid)'))(f'joint {j["origin"]}: nothing of yours carries any of {sorted(need)}: that part will not move')
        if t.any():
            p, q = A(m)[o].mean(0), A(R)[t].mean(0); print(f'  joint {j["origin"]:3d} pivot {j["pivot"]}: ours ({p[0]:.0f}, {p[1]:.0f}, {p[2]:.0f})  real ({q[0]:.0f}, {q[1]:.0f}, {q[2]:.0f})  {np.linalg.norm(p - q):.0f} apart')
    unknown = have - {l for x in base['labels'] for l in x} - {0, 255}
    if unknown: bad.append(f'labels {sorted(unknown)} do not exist on this skeleton: those vertices never move')
    return bad


def Real(asset, npc, names=None):
    """A Rig on a REAL animal's skeleton, for a clip of your own under a skin that was made for it (its other clips stay the game's). asset: the asset's folder, or its model. names: {origin group: your name}; the numbers are what
    `skeleton NPC` prints as joints; the others are called j12 and so on. Only what the real skeleton has: a joint without a move group cannot be shifted.
      R = Real('.', 2838, {77: 'pelvis', 75: 'chest', 0: 'neck', 4: 'head', 16: 'FL0', 19: 'FL1', 22: 'FL2', ...}); s = R.skin
      stand = R.pose(4919); d = fall(R, s, LEGS, [], 118, 'side', stand=stand, ...); R.clip('death', ...); R.write('clips')        # and in asset.json "death": "clips/death" """
    import json
    from types import SimpleNamespace
    from .rig import Rig, STEP
    g = game(); bid = g.seq_base(g.npc(npc)['animations'][0]); base = g.base(bid); m = asset if hasattr(asset, 'L') else Asset(asset).body(); names = names or {}; V = m.V * [1, -1, 1]; T = base['types']; full = {j['origin']: j for j in tree(base)}
    here = {o: j for o, j in full.items() if any(T[k] == 2 for k in j['groups']) and np.isin(m.L, j['pivot']).any()}; lost = set(names) - set(here); assert not lost, f'{sorted(lost)}: no joint of skeleton {bid} turns there; it has {sorted(here)}'

    class OnReal(Rig):
        def _skeleton(self, out, base_id):
            out.mkdir(parents=True, exist_ok=True); [f.unlink() for f in out.glob('base_*.dat')]; (out / f'base_{bid}.dat').write_bytes(g.c.file(1, bid, 0)); (out / 'rig.json').write_text(json.dumps(dict(name=self.name, base_id=bid, joints=self.of, labels={}), indent=1)); return []

        def write(self, out):
            for n, c in self.clips.items():
                stuck = {k for p in c['keys'].values() for k, v in p.items() if k.endswith('.move') and 'move' not in self.of[k[:-5]]['channels'] and max(map(abs, v)) > .5}; assert not stuck, f'{n}: {sorted(stuck)}: the real skeleton cannot shift these joints'
                c['keys'] = {t: {k: v for k, v in p.items() if not k.endswith('.move') or 'move' in self.of[k[:-5]]['channels']} for t, p in c['keys'].items()}
            super().write(out, base_id=bid)

        def pose(self, seq, k=0):
            """A key of a real clip as a pose: the idle to start from. (Second turn groups of a joint, a breath or a mane, are left out.)"""
            f = read_clip(seq)['frames'][k][0]['groups']; p = {}
            for j, e in self.of.items():
                t, v = e['channels']['turn']['group'], e['channels'].get('move')
                if t in f: p[j] = tuple(-STEP * x for x in f[t])
                if v and v['group'] in f: x = f[v['group']]; p[j + '.move'] = (float(x[0]), float(-x[1]), float(x[2]))
            return p
    R = OnReal('real'); call = lambda o: names.get(o, f'j{o}'); R.of = {}; owner = {}
    for o, j in sorted(here.items(), key=lambda x: -len(x[1]['moved'])):
        up = j['parent']
        while up is not None and up not in here: up = full[up]['parent']
        big = lambda kind: max((k for k in j['groups'] if T[k] == kind), key=lambda k: len(base['labels'][k]), default=None); R.joint(call(o), None if up is None else call(up), tuple(V[np.isin(m.L, j['pivot'])].mean(0)), own=[call(o)]); mv = big(1)
        R.of[call(o)] = dict(parent=R.J[call(o)]['parent'], origin=o, pivot_labels=list(j['pivot']), own_labels=[], channels={'turn': dict(group=big(2), kind='turn'), **({'move': dict(group=mv, kind='move')} if mv is not None else {})}); owner.update({l: call(o) for l in j['moved']})
    fade = next((k for k, t in enumerate(T) if t == 5), None)
    if fade is not None: R.fade('body', base['labels'][fade]); R.of[next(j for j, d in R.J.items() if d['parent'] is None)]['channels']['fade_body'] = dict(group=fade, kind='alpha')
    d = m.solid(); keep = np.zeros(len(V), bool); keep[np.unique(m.F[d])] = True; R.skin = SimpleNamespace(P=[tuple(v) for v in V.tolist()], L=[owner.get(int(l), '') if k else '' for l, k in zip(m.L, keep)], F=[tuple(f) for f in m.F[d].tolist()]); return R
