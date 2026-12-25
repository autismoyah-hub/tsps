"""Legs that cannot bend: teeth, horns, stilts, blades, crutches. The kit's `plant` needs a knee; a peg has none, so the body has to go where the peg lets it.

    from osrskit.pegs import Pegs
    w = Pegs(R, s, {'tuskL': (88, 0, -196), 'tuskR': (-93, 0, -188)}, root='pelvis', slide=66)      # each peg's joint (its pivot is the socket) and the point of it that stands, at rest
    w.stand(p, {'tuskL': tip_l, 'tuskR': (tip_r, .4)})      # their points here now; .4: only that much, the rest of it hangs and swings. Moves the root, aims each peg, slides it in its socket by what is missing
    [plant the legs that do bend]                           # after it: the root has moved
A step: the peg that carries keeps weight 1; the other goes to 0 and back while its place moves on, up in an arc, and the BODY must lift it clear: roll over the one that carries (w.clear says by how much it misses)."""
import math
import numpy as np
from .rig import between, _known


def steps(start, *moves):
    """Where a foot or a peg is at cycle c: f(c) -> (x, up, back). moves: (from cycle, to cycle, (x, back) after it, how high it goes). Between two moves it stands still.
    A blow of a beast on pegs is told by these: one lifted and set out, a hind foot brought up under him, the other carried across, the weight thrown from the one that stood onto the one that lands. Without them it was
    called one block over dead feet (3 of 6), with them 0 of 12 (the Toothwalker, trials/2026-12-22-whole-toothwalker/boss/clips.py `stepped`)."""
    def f(c):
        at = np.array(start, float)
        for a, b, to, h in moves:
            if c <= a: break
            e = min(1., (c - a) / (b - a)); at = at + (np.array((to[0], 0., to[1]), float) - at) * (e * e * (3 - 2 * e)) + np.array((0., h * math.sin(math.pi * e) ** .8 if e < 1 else 0., 0.))
        return at
    return f


class Pegs:
    """rest: {joint: point that stands, (x, up, back) at rest}. root: the joint that is moved so that they reach. slide: how far a peg may go in and out of its socket (hidden by gum, sleeve or strap; 0: not at all,
    and then the body alone gives way, hip-high goblins on stilts). low: the root never sinks deeper than that. w.miss: {joint: what was left, in units}: over `slide`, the pose asks too much."""
    def __init__(s, rig, skin, rest, root='pelvis', slide=0., low=96., limit=260.):
        _known(rig, dict.fromkeys([root, *rest])); s.R, s.skin, s.root, s.slide, s.low, s.limit = rig, skin, root, slide, low, limit; s.rest = {j: np.array(v, float) for j, v in rest.items()}; s.sock = {j: np.array(rig.J[j]['pivot'], float) for j in rest}
        s.long = {j: float(np.linalg.norm(s.rest[j] - s.sock[j])) for j in rest}; s.miss = {}

    def _split(s, where): return [(j, np.array(v[0] if len(v) == 2 else v, float), float(v[1]) if len(v) == 2 else 1.) for j, v in where.items()]

    def settle(s, p, where, rounds=6):
        """Move the root until the sockets are as far from the points as the pegs are long. Two pegs that stand share what is missing."""
        W = s._split(where); top = max([w for *_, w in W] + [0.]); base = np.array(p.get(s.root + '.move', (0, 0, 0)), float); move = np.zeros(3)
        if top <= 0: return p
        for _ in range(rounds):
            p[s.root + '.move'] = tuple(base + move); got, n = np.zeros(3), 0.
            for j, at, w in W:
                if w > 0: d = at - s.R.world(p, j); l = np.linalg.norm(d); got += w * d / max(l, 1e-6) * (l - s.long[j]); n += w
            move += got / n; l = np.linalg.norm(move); move *= min(1., s.limit / max(l, 1e-6)); move[1] = max(move[1], -s.low)
        p[s.root + '.move'] = tuple(base + move * min(1., top)); return p

    def point(s, p, j, at, w=1., swing=(0, 0, 0)):
        """Aim one peg at a point and slide it there. w under 1: so much of it, the rest hangs from the body, turned by `swing`."""
        q = dict(p); q.pop(j, None); q.pop(j + '.move', None); P = s.R.world(q, j); at = np.array(at, float); s.R.aim(q, j, tuple(s.rest[j] - s.sock[j]), tuple(at - P)); M, t = s.R.frame(q, j); gone = at - (M @ s.rest[j] + t); d = float(np.linalg.norm(gone))
        if w >= .5: s.miss[j] = max(s.miss.get(j, 0.), d)
        s.R.put(q, j, tuple(P + gone * min(1., s.slide / max(d, 1e-6))), M); own = {j: q[j], j + '.move': q[j + '.move']}; p.update(own if w >= 1 else between({j: tuple(swing), j + '.move': (0., 0., 0.)}, own, max(0., w))); return p

    def dry(s, p, j, deep=0.):
        """A peg that still goes into the ground slides up into its socket by as much, as far as `slide` allows. deep: how far its point may stick in."""
        lo = s.R.low(p, s.skin, [j])
        if lo < -deep and s.slide: up = s.R.J[j]['parent']; A = s.R.frame(p, up)[0] if up else np.eye(3); p[j + '.move'] = tuple(np.array(p.get(j + '.move', (0, 0, 0)), float) + A.T @ np.array((0., min(s.slide, -deep - lo), 0.)))
        return p

    def stand(s, p, where, swing=None, deep=0.):
        """where: {joint: (x, up, back)} or {joint: ((x, up, back), weight)}. swing: {joint: (pitch, yaw, roll)} of a peg that hangs."""
        s.settle(p, where)
        for j, at, w in s._split(where): s.point(p, j, at, w, (swing or {}).get(j, (0, 0, 0))); s.dry(p, j, deep)
        return p

    def clear(s, p): return {j: round(s.R.low(p, s.skin, [j]), 1) for j in s.rest}
