"""What a body does when it throws something that is not its own fist: spells, breath, spit, roars. 21 real ones on four legs and 13 on two, by kind (craft/motion.md).

Not a blow: it gathers, lets go, and STAYS in the pose while the thing leaves it; the feet hardly move. Rows at (gather, out). move: the hips, (forward, up) in shares of the back's (shoulders') height; hips, spine, neck, face: pitch, + leans back;
hand, elbow: directions from the shoulder in arm lengths (out, up, forward). out: when it leaves; stay: how long the pose is held, both shares of the length."""
import math
import numpy as np

CASTS = dict(
    spit=dict(legs=4, length=70, out=.52, stay=.14, move=((-.17, -.10), (.12, -.08)), hips=(2, -3), spine=(16, -15), neck=(38, -18), face=(-16, 14)),            # one ball: drawn back like a bow, then neck and shoulders shoot forward, low
    breath=dict(legs=4, length=112, out=.30, stay=.45, move=((-.15, -.09), (.10, -.09)), hips=(2, -3), spine=(15, -13), neck=(36, -14), face=(-14, 12)),       # the same and it pours; sweep=30 swings it across
    roar=dict(legs=4, length=96, out=.30, stay=.45, move=((-.03, -.10), (-.05, -.04)), hips=(-4, 5), spine=(-12, 14), neck=(-16, 24), face=(-8, 22)),          # down first, then the head goes up and stays: a howl, a call, a spell from the sky
    rear=dict(legs=4, length=130, out=.26, stay=.50, move=((-.03, -.12), (-.06, .06)), hips=(-3, 46), spine=(-8, 18), neck=(-8, -18), face=(8, -22)),          # up on the hind legs and stays there (the Jads); comes down hard
    lift=dict(legs=2, length=74, out=.34, stay=.32, move=((-.02, -.08), (0, .01)), hips=(-2, 4), spine=(-7, 15), neck=(-6, 9), face=(-4, 9), hand=((.38, -.25, .50), (.40, .88, .14)), elbow=((.8, -.5, -.2), (.9, -.1, .3))),       # the hands go up and stay
    push=dict(legs=2, length=60, out=.45, stay=.20, move=((-.10, -.07), (.10, -.08)), hips=(4, -4), spine=(11, -14), neck=(4, 4), face=(4, 4), hand=((.34, -.30, -.12), (.10, .05, .97)), elbow=((.6, -.3, -.8), (.8, -.5, 0))))      # from the ribs, palms out ahead


def cast(rig, skin, legs, arms, back, kind, side=1, both=True, length=None, out=None, stay=None, pelvis='pelvis', between=(), chest='chest', neck=(), head=None, stand=None, k=1., sweep=0., shake=1., **own):
    """A cast, a spit, a breath, a roar. kind on four legs: spit | breath | roar | rear; on two: lift | push. Arguments as for `strike` and `blow`; arms=[] on four legs. both=False: only the arm on `side`, the other balances.
    sweep: degrees the head swings from one side to the other while it pours. shake: how much it trembles meanwhile. stay: longer for a beam, a storm, a summoning (it is a share of the length: give both).
      c = cast(R, s, LEGS, [], 249, 'breath', between=['loin'], neck=['neck'], head='head', stand=idle(0), sweep=30)
      R.clip('breath', c.length, {t: more(c(t), jaw=(key(t, (0, 0), (c.gather, -8), (c.out, -38), (c.until, -34), (c.length, 0)), 0, 0)) for t in c.times}, hold=c.hold, ease='hold', priority=6)
    c.gather, c.out (the projectile starts here), c.until: its moments. The light in the hands or the throat comes on from c.gather (`fade`), an effect of its own does the rest."""
    from .rig import more, ease, key, _slerp, _Two, _known, _bent; from .down import planted, hanging, carried
    S = {**CASTS[kind], **own}; assert len(legs) == S['legs'], f'{kind} is for {S["legs"]} legs'; s = 1 if side > 0 else -1; base = dict(stand or {}); T = length or S['length']; H = max(14, round(T * (out or S['out']))); U = min(T - 12, H + round(T * (stay or S['stay']))); rest = T - U; up = [*neck, *([head] if head else [])]; n = len(between) + 1; high = kind == 'rear'
    _known(rig, dict.fromkeys([*base, pelvis, *between, chest, *up])); W = _Two(rig, skin, legs, arms, base) if len(legs) == 2 else None; go = [3, 2] if not high else [3, 3, 3, 2]; pre = H - sum(go); hold = [4] * (pre // 4); hold[-1] += pre % 4
    if hold[-1] > 5: hold[-1:] = [hold[-1] - 3, 3]
    long = lambda x, q: [x // q + (i >= q - x % q) for i in range(q)]; hold = hold + go + long(U - H, max(1, round((U - H) / 4))) + long(rest, max(1, round(rest / 4))); G = round((H - sum(go)) * .72); top = H - sum(go); zs = [l[1][2] for l in legs]; front = [len(legs) == 4 and z < (min(zs) + max(zs)) / 2 for z in zs]
    down = U + max(6, round(rest * .3)); far = dict(rig.far)

    def run(t, a, b):
        """A number on its way: gather, creep a little further, out in two keys, hold, back. A rearing one drops first and hard."""
        a, b = np.array(a, float), np.array(b, float); z = 0 * a
        pts = ((0, z), (G, a), (top, a * 1.07), (H, b), (U, b * .96), *(((down, a * .8),) if high else ()), (T - 2, z), (T, z)); i = next(i for i in range(1, len(pts)) if t <= pts[i][0]); (x, p), (y, q) = pts[i - 1], pts[i]; e = (t - x) / max(1, y - x)
        w = e ** .8 if (x, y) == (top, H) else e * e if high and x == U else ease(e); return p + (q - p) * w

    def f(t):
        p = {j: tuple(v) if isinstance(v, (tuple, list)) else v for j, v in base.items()}
        if t <= 0 or t >= T: return p
        mv = run(t, *S['move']) * back * k; hp, sp, nk, fc = (float(run(t, *S[x])) * k for x in ('hips', 'spine', 'neck', 'face')); w = float(run(t, 0, 1)); tr = math.sin(math.tau * t / 7) * max(0, w) * (H <= t <= U) * shake; yaw = sweep / 2 * float(key(t, (0, 0), (top, -.6), (H, -1), (U, 1), (T, 0))) if sweep else 0.
        turn = 0 if both or not W else -16 * s * w + 12 * s * float(run(t, 1, 0)); lean = {j: (sp / n + .5 * tr, turn / n + yaw * .12, 0) for j in [*between, chest]}; more(p, {pelvis + '.move': (0, mv[1], -mv[0]), pelvis: (hp, turn * .4, 0), **lean}); m = len(neck)
        for j in neck: more(p, {j: (nk / m + .8 * tr, yaw * .42 / m - turn * .5 / m, 0)})
        if head: more(p, {head: (fc + (0 if m else nk) + tr, yaw * .46 - turn * .5, 0)})
        if W:
            W.stand(p, pelvis, [(0, 0, 0)] * 2); [W.foot(p, i, (0, 0, 0), t) for i in (0, 1)]
            for i in range(len(W.arms)):
                q = np.array((1 if i == 0 else -1, 1, -1.)); mine = both or i == (0 if s > 0 else 1); A, B = (np.array(x, float) * q for x in (S['hand'] if mine else ((.35, -.55, .35), (.55, -.55, -.05)))); a, b = (np.array(x, float) * q for x in S['elbow']); back_ = U + round(rest * .8)
                P = ((0, W.hand0[i], W.elbow0[i]), (G, A, a), (top, A * 1.02, a), (H, B, b), (U, B, b), (back_, W.hand0[i], W.elbow0[i]), (T, W.hand0[i], W.elbow0[i])); j = next(j for j in range(1, len(P)) if t <= P[j][0]); (x, h0, e0), (y, h1, e1) = P[j - 1], P[j]; e = ease((t - x) / max(1, y - x)); W.hand(p, i, _slerp(h0, h1, e) + np.array((0, .012 * tr, 0)), _slerp(e0, e1, e), 0)
        else:
            air = float(np.clip((hp - 9) / 18, 0, 1)) if high else 0.
            carried(rig, p, [l for i, l in enumerate(legs) if not (air and front[i])], base, pelvis, .3 * back)
            for i, l in enumerate(legs):
                planted(rig, p, l, base)
                if air and front[i]: hanging(rig, p, l, base, back, air)
        rig.far = dict(far); return p
    f.length, f.hold, f.times, f.gather, f.out, f.until = T, hold, [sum(hold[:i]) for i in range(len(hold))], G, H, U; assert sum(hold) == T, (hold, T); return f
