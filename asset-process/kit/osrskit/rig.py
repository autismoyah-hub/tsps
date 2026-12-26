"""A new skeleton and its clips, compiled to the game's classic format.

    R = Rig('boar')
    R.joint('hip', None, (0, 88, 60)); R.joint('chest', 'hip', (0, 92, -20)); R.joint('neck', 'chest', (0, 100, -60)) ...
    R.pins(skin)                       # hidden pivot triangles, one per joint, into the Skin before finish()
    model = skin.finish(R.numbers())   # vertices labelled 'hip', 'chest' ... move with that joint
    R.clip('idle', 60, {0: {}, 30: {'neck': (3, 0, 0), 'chest.move': (0, 2, 0)}}, loop=True)
    R.write('clips')                   # clips/idle, clips/walk ... named in asset.json

ANGLES are degrees (pitch, yaw, roll) and mean the same on every joint: pitch + lifts the front end and swings a hanging leg
FORWARD; yaw + turns the front end toward +x; roll + leans the top toward +x. They are local to the parent. MOVES are
(x, up, back) in model units. Time is client cycles, 50 to a second, 30 to a game tick. The client does not blend between
keys: each key is held, then the next one snaps in, so the number and length of keys IS the smoothness.
The format keeps angles in steps of 1.4 degrees, and the error adds up along a chain of joints. What must stay put in the world
(a planted prop, a hanging chain, a part that has fallen) gets parent None and `put`, or stands at the end of a short chain.
Also 'joint.scale': (x, up, back) factors about the joint's pivot (which goes along with its '.move' and `put`), for the joint AND all that hangs on it (`R.spare` keeps a child out of it), and 'name.fade' (see Rig.fade)."""
import json, math, shutil, contextlib, io
from pathlib import Path
import numpy as np
from .codec import animlib as A, skelc, skelanim
from .model import Model

STEP = 360 / 256


def rot(p, y, r):
    """Rotation matrix in author space (x, up, back) for pitch, yaw, roll in degrees: roll first, then pitch, then yaw (the client's order)."""
    p, y, r = (math.radians(a) for a in (p, y, r))
    R = np.array([[math.cos(r), math.sin(r), 0], [-math.sin(r), math.cos(r), 0], [0, 0, 1]])
    P = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]])
    Y = np.array([[math.cos(y), 0, -math.sin(y)], [0, 1, 0], [math.sin(y), 0, math.cos(y)]])
    return Y @ P @ R


def euler(M):
    """(pitch, yaw, roll) in degrees of a rotation matrix made like rot()."""
    g = math.degrees; return g(-math.asin(max(-1, min(1, M[1, 2])))), g(math.atan2(-M[0, 2], M[2, 2])), g(math.atan2(-M[1, 0], M[1, 1]))


def ease(e): e = max(0., min(1., e)); return e * e * (3 - 2 * e)


def key(t, *points, f=ease):
    """The value at time t of a curve through (time, value) points, eased between them; values may be numbers or tuples."""
    if t <= points[0][0]: return points[0][1]
    for (a, x), (b, y) in zip(points, points[1:]):
        if t <= b: w = f((t - a) / (b - a)); return tuple(p + (q - p) * w for p, q in zip(x, y)) if isinstance(x, (tuple, list)) else x + (y - x) * w
    return points[-1][1]


def longer(L, long):
    """Lengths of keys over `long` cycles instead of their own; {"before": 36, "to": 120}: only those before cycle 36, a warning made longer and the blow as quick as it was."""
    n, to = len(L), long
    if isinstance(long, dict):
        n, to = 0, long['to']
        while n < len(L) and sum(L[:n]) < long['before']: n += 1
    at = done = 0; new = []; k = to / sum(L[:n])
    for c in L[:n]: at += c * k; new.append(max(1, round(at) - done)); done += new[-1]
    if n == len(L): new[-1] += to - sum(new)
    return new + list(L[n:])


class Rig:
    def __init__(self, name):
        self.name, self.J, self.clips, self.fades, self.far, self.legs, self.worst, self.floor = name, {}, {}, {}, {}, {}, {}, {}          # floor: how far each leg was asked to reach for a place ON the floor since the last clip; a paw in the air may be aimed anywhere

    def joint(self, name, parent, pivot, own=None):
        """pivot (x, up, back). own: labels it carries (default: its own name). List a parent before its children."""
        assert parent is None or parent in self.J, f'{name}: parent {parent} is not defined yet'
        self.J[name] = dict(parent=parent, pivot=tuple(pivot), own=list(own or [name])); return name

    def fade(self, name, face_labels):
        """An alpha channel: faces with these FACE label numbers (Skin.glow gives them). Key 'name.fade': 1 adds full transparency, -1 takes it away. For effects,
        and for a creature whose light comes on, whose shell goes, whose ghost shows. Classic clips only, not weighted ones."""
        self.fades[name] = list(face_labels)

    def numbers(self):
        n = {}
        for j, d in self.J.items():
            for l in d['own'] + ['@' + j]:
                n.setdefault(l, len(n) + 1)
        assert len(n) < 255
        return n

    def pins(self, skin):
        """The joints' turning points into the Skin, as hidden triangles: before `finish`."""
        self.skin = skin                                       # `strike` and `blow` keep the body itself out of the floor by it
        for j, d in self.J.items(): skin.pin('@' + j, *d['pivot'])

    def desc(self, base_id=9000):
        return dict(name=self.name, base_id=base_id, order='child-first', labels=self.numbers(),
                    joints=[dict(name=j, parent=d['parent'], pivot=['@' + j], own=d['own'] + ['@' + j], channels=['turn'] + ['scale'] * bool(self.scaled(j)) + ['move'] + (          # scale BEFORE move: the client scales about where the pivot rested, so a part moved first was pulled back as it shrank (until 22 December, 13:50)
                        [dict(kind='alpha', name='fade_' + f, faces=ls) for f, ls in self.fades.items()] if d['parent'] is None else [])) for j, d in self.J.items()])

    def scaled(self, j): return any(k == j + '.scale' for c in self.clips.values() for p in c['keys'].values() for k in p)

    # ---- where things go
    def chain(self, j):
        out = []
        while j: out.append(j); j = self.J[j]['parent']
        return out

    def world(self, pose, j, p=None):
        """Where a point that moves with joint j is in this pose (author space). p defaults to the joint's own pivot."""
        p = np.array(self.J[j]['pivot'] if p is None else p, float)
        for k in self.chain(j):
            o = np.array(self.J[k]['pivot'], float); p = rot(*pose.get(k, (0, 0, 0))) @ (p - o) + o + np.array(pose.get(k + '.move', (0, 0, 0)), float)
        return p

    def _into(self, pose, j, p):
        """The rest-space point that joint j's parents carry to world point p."""
        p = np.array(p, float)
        for k in reversed(self.chain(self.J[j]['parent'])):
            o = np.array(self.J[k]['pivot'], float); p = rot(*pose.get(k, (0, 0, 0))).T @ (p - np.array(pose.get(k + '.move', (0, 0, 0)), float) - o) + o
        return p

    def share(self, pose, joint, helper, w=.5):
        """A shoulder or hip that turns far tears the seam between the body and the first ring of the limb. Give the rig a helper joint at the same place, between the two (parent the
        body; the first ring of the limb and the edge of the opening on it) and call this when the limb is posed: the helper takes the share w of the limb's turn."""
        M = rot(*pose.get(joint, (0, 0, 0))); c = max(-1, min(1, (np.trace(M) - 1) / 2)); a = math.acos(c); v = np.array((M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1])); l = np.linalg.norm(v)
        if l < 1e-6: pose[helper] = (0, 0, 0); return pose
        v /= l; K = np.array(((0, -v[2], v[1]), (v[2], 0, -v[0]), (-v[1], v[0], 0))); pose[helper] = tuple(float(x) for x in euler(np.eye(3) + math.sin(a * w) * K + (1 - math.cos(a * w)) * K @ K)); return pose

    def spare(self, pose, joint, *children):
        """'<joint>.scale' takes EVERYTHING that hangs on the joint with it: a belly that swells to twice its size gives him arms twice as thick. Best is a joint for the belly alone from which nothing hangs. Else call this last:
        the children named keep the size they are drawn in, where the swollen body carries them. Exact for an even scale; for a squash (1.2, .7, 1.2) while the joint is not turned much."""
        k = pose.get(joint + '.scale', (1, 1, 1))
        for c in children: assert self.J[c]['parent'] == joint, f'{c} does not hang on {joint}'; v = pose.get(c + '.scale', (1, 1, 1)); pose[c + '.scale'] = tuple(a / max(b, .01) for a, b in zip(v, k))
        return pose

    def plumb(self, pose, joint, swing=(0, 0, 0)):
        """A lantern, bell, ladder or chain hangs from the WORLD, whatever the back it is fixed to does: upright, turned with its parent, swung by `swing` (pitch, yaw, roll).
        Call it last. It gives a body more life than any other single change."""
        at = self.world(pose, joint); up = self.J[joint]['parent']; yaw = euler(self.frame(pose, up)[0])[1] if up else 0; self.put(pose, joint, at, (swing[0], yaw + swing[1], swing[2])); return pose

    def plant(self, pose, leg, foot, target, bend=1, flat=True, tip=0.):
        """Bend a leg (upper, lower, foot joint names) so the rest point `foot` lands on `target` (x, up, back), and keep the sole flat
        (plus `tip` degrees, toes up). bend 1: the middle joint points BACKWARD (a hock, an elbow); -1: FORWARD (a knee, a stifle): the way it
        points in the model at rest. THE LEG MUST REST BENT, hip to foot at most .95 of thigh and shin laid end to end: a straight one has nothing left to step with.
        Returns the reach used: above 1.0 the target is further than the leg is long and the foot hangs in the air; `write` then prints a FAULT with the name of the leg."""
        up, low, ft = leg; A0, B0, C0 = (np.array(self.J[j]['pivot'], float) for j in leg)
        F0 = np.array(foot, float); pitch0 = self._pitch(pose, self.J[up]['parent'])
        # ankle target: the foot keeps its attitude, so the ankle sits at target + (ankle - foot) turned by tip
        d = rot(tip, 0, 0) @ (C0 - F0) if flat else C0 - F0
        T = self._into(pose, up, np.array(target, float) + d); dx = T[0] - A0[0]
        a = (B0 - A0)[1:]; b = (C0 - B0)[1:]; t = (T - A0)[1:]; la, lb, lt = np.linalg.norm(a), np.linalg.norm(b), np.linalg.norm(t)
        reach = lt / (la + lb); lt = min(lt, (la + lb) * .9995); lt = max(lt, abs(la - lb) + .01)
        self.far[leg[0]] = max(self.far.get(leg[0], 0), reach); self.floor[leg[0]] = max(self.floor.get(leg[0], 0), reach if target[1] - foot[1] < .15 * (la + lb) else 0); q = B0 - A0; z = C0 - A0; self.legs[leg[0]] = (low, bend, float((q - z * (q @ z) / max(1e-9, z @ z))[2]), float(np.linalg.norm(z) / (la + lb)), la + lb)
        ang = lambda v: math.degrees(math.atan2(-v[1], -v[0]))                # forward swing of a hanging bone, from straight down
        k = math.degrees(math.acos(max(-1, min(1, (la * la + lt * lt - lb * lb) / (2 * la * lt)))))
        h = ang(t) - bend * k - ang(a); kn = math.degrees(math.acos(max(-1, min(1, (la * la + lb * lb - lt * lt) / (2 * la * lb)))))
        r2 = ang(b) - ang(a); e = bend * (180 - kn) - r2
        pose[up] = (h, *pose.get(up, (0, 0, 0))[1:]); pose[low] = (e, 0, 0)
        if flat: pose[ft] = (tip - pitch0 - h - e, 0, 0)
        return reach

    def limbs(self):
        """What is wrong with the legs that were planted and the arms that reached, by name. `write` prints it."""
        for j, (mid, bend, back, rest, long) in self.legs.items():
            if abs(back) > .03 * long and (back > 0) != (bend > 0): print(f'FAULT leg {j}: {mid} points {"backward" if back > 0 else "forward"} at rest and bend={bend:g} folds it {"backward" if bend > 0 else "forward"}, which tears the skin there: bend={-bend:g}')
            v, clip = self.worst.get(j, (0, ''))
            if v > 1.06: print(f'FAULT leg {j}: asked in {clip} for a place {v:.2f} times as far as it is long; the foot hangs in the air there. ' + (f'It rests nearly straight ({rest:.2f} of its length): let it rest BENT, .95 or less' if rest > .96 else 'Lower the hips, a shorter step (travel, duty, k), or do not plant it while he rears'))
        far = {j: round(float(v), 2) for j, v in self.far.items() if v > 1.06 and j not in self.legs}
        if far: print('arms asked to reach further than they are long (the hand stays short of its mark there):', far)

    def _pitch(self, pose, j):
        return sum(pose.get(k, (0, 0, 0))[0] for k in self.chain(j))

    # ---- joints set in the world, whatever their parents do
    def frame(self, pose, j):
        """(M, t): a rest point p that moves with joint j is at M @ p + t in this pose."""
        M, t = np.eye(3), np.zeros(3)
        for k in (self.chain(j) if j else []):
            o = np.array(self.J[k]['pivot'], float); A = rot(*pose.get(k, (0, 0, 0))); t = A @ (t - o) + o + np.array(pose.get(k + '.move', (0, 0, 0)), float); M = A @ M
        return M, t

    def put(self, pose, j, at=None, turn=(0, 0, 0)):
        """Stand joint j in the world: its pivot at `at` (x, up, back; default where it rests) with world turn `turn` (degrees, or a 3x3 matrix),
        whatever its parents do. For a foot or a held thing that stays while the body moves, and for a part that falls and lies."""
        A, t = self.frame(pose, self.J[j]['parent']); o = np.array(self.J[j]['pivot'], float); M = np.array(turn, float) if np.ndim(turn) == 2 else rot(*turn)
        pose[j] = euler(A.T @ M); pose[j + '.move'] = tuple(A.T @ (np.array(o if at is None else at, float) - t) - o); return pose

    def bake(self, skin, pose):
        """Make `pose` the resting shape: points and pivots move there, and from now on {} IS that stance. Build limbs straight, where they are easy to draw, then
        bake the idle stance before `pins` and `finish`. The game lights a creature once, at rest: a body that rests far from how it stands is lit wrongly in every clip."""
        F = {j: self.frame(pose, j) for j in self.J}; of = {l: j for j, d in self.J.items() for l in d['own']}; J = {j: tuple(np.round(self.world(pose, j), 2).tolist()) for j in self.J}
        for i, (p, l) in enumerate(zip(skin.P, skin.L)):
            if l in of: M, t = F[of[l]]; skin.P[i] = tuple(int(round(x)) for x in M @ np.array(p, float) + t)
        skin._at = {}; [skin._at.setdefault(p, i) for i, p in enumerate(skin.P)]
        for j, p in J.items(): self.J[j]['pivot'] = p
        return self

    def reach(self, pose, arm, hand, pole=None, wrist=(0, 0, 0)):
        """An arm by its hand: arm = (upper, fore, hand joint names); the wrist goes to world point `hand`, the elbow toward `pole` (a direction). None: where it
        points at rest, carried along by the shoulder; any other pole swings the elbow at once, so ease to it: `key(t, (0, rest), (12, pole))` with rest =
        R.elbow(pose, arm). For every reach, slam, catch and two-handed hold. Returns the reach used: above 1 the arm is too short and stays stretched."""
        A0, B0, C0 = (np.array(self.J[j]['pivot'], float) for j in arm); S = self.world(pose, arm[0]); shift = pose.get(arm[0] + '.move', (0, 0, 0));          # a shoulder that is shifted stays shifted
        la, lb = np.linalg.norm(B0 - A0), np.linalg.norm(C0 - B0); d = np.array(hand, float) - S; L = np.linalg.norm(d); l = min(max(L, abs(la - lb) + 1), (la + lb) * .985); d /= max(L, 1e-9)
        q = np.array(self.elbow(pose, arm) if pole is None else pole, float); q -= d * (q @ d); q /= np.linalg.norm(q); c = (la * la + l * l - lb * lb) / (2 * la * l); E = S + d * la * c + q * la * math.sqrt(max(0, 1 - c * c)); H = S + d * l
        def fr(u, w): u = u / np.linalg.norm(u); w = w - u * (w @ u); w = w / np.linalg.norm(w); return np.stack((u, np.cross(w, u), w), 1)          # w, the hinge, from the line to the hand: from the bone itself it turned over when a long forearm folded in
        z = C0 - A0; q0 = (B0 - A0) - z * ((B0 - A0) @ z) / (z @ z); q0 = q0 if np.linalg.norm(q0) > .5 else np.cross(z, (1., 0, 0)); n0, n = np.cross(z, q0), np.cross(d, q); self.put(pose, arm[0], S, fr(E - S, n) @ fr(B0 - A0, n0).T); pose[arm[0] + '.move'] = tuple(shift)
        self.put(pose, arm[1], E, fr(H - E, n) @ fr(C0 - B0, n0).T); pose[arm[1] + '.move'] = (0, 0, 0); pose[arm[2]] = tuple(wrist); self.far[arm[0]] = max(self.far.get(arm[0], 0), L / (la + lb)); return L / (la + lb)

    def aim(self, pose, joint, rest, want, twist=0.):
        """Point a held thing: turn the joint in the world so that what looks along `rest` (x, up, back) in the still model looks along `want`. After `reach`, for the club, spear,
        lamp or torch in the hand; then `low` tells whether it is in the floor. twist: degrees about its own length."""
        a, b = (np.array(v, float) / np.linalg.norm(v) for v in (rest, want)); v = np.cross(a, b); c = float(a @ b)
        if c < -.9999: v = np.cross(a, (1., 0, 0) if abs(a[0]) < .9 else (0, 1., 0)); v /= np.linalg.norm(v); M = 2 * np.outer(v, v) - np.eye(3)
        else: K = np.array(((0, -v[2], v[1]), (v[2], 0, -v[0]), (-v[1], v[0], 0))); M = np.eye(3) + K + K @ K / (1 + c)
        if twist: t = math.radians(twist); K = np.array(((0, -b[2], b[1]), (b[2], 0, -b[0]), (-b[1], b[0], 0))); M = (np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K) @ M
        self.put(pose, joint, self.world(pose, joint), M); return pose

    def elbow(self, pose, arm):
        """The direction an arm's elbow points in this pose before it is bent: its rest direction, turned with the shoulder's parent."""
        A, B, C = (np.array(self.J[j]['pivot'], float) for j in arm); z = C - A; q = (B - A) - z * ((B - A) @ z) / (z @ z); q = q if np.linalg.norm(q) > .5 else np.array([0, -.2, 1.])
        q = self.frame(pose, self.J[arm[0]]['parent'])[0] @ (q / np.linalg.norm(q)); return tuple(q.tolist())

    def settle(self, pose, skin, limits, rounds=2500, floor=0, seed=3):
        """Lay a part down, quickly and only by its height; `lay` does it better (stretched skin and crossings count too). limits: {joint: (pitch, yaw, roll) it may turn by}. Searches the turns that leave these joints lying
        lowest without going under the floor, and as near the given pose as that allows. Changes the pose; returns (lowest, highest)."""
        J = list(limits); B = np.array([limits[j] for j in J], float); X0 = np.array([pose.get(j, (0, 0, 0)) for j in J], float); Q = {j: np.array([p for p, l in zip(skin.P, skin.L) if l in set(self.J[j]['own'])], float) for j in J}; Q = {j: q for j, q in Q.items() if len(q)}; rng = np.random.default_rng(seed)
        def f(X):
            q = dict(pose); q.update({j: tuple(x) for j, x in zip(J, X)}); lo, hi = 1e9, -1e9
            for j, P in Q.items(): M, t = self.frame(q, j); y = (P @ M.T + t)[:, 1]; lo, hi = min(lo, y.min()), max(hi, y.max())
            return max(0, floor - lo) * 3 + hi + .1 * abs(X - X0).sum(), lo, hi
        best = (f(X0), X0)
        for k in range(rounds):
            w = 1. if k < rounds * .3 else .3 if k < rounds * .7 else .08; X = np.clip((X0 if k < rounds * .3 else best[1]) + rng.normal(size=B.shape) * B * w * .6, X0 - B, X0 + B); v = f(X)
            if v[0] < best[0][0]: best = (v, X)
        pose.update({j: tuple(float(y) for y in x) for j, x in zip(J, best[1])}); return tuple(round(float(x), 1) for x in best[0][1:])

    def lash(self, pose, skin, links, end, at, clear=(), bend=(60, 45), gap=4, floor=2, rounds=3000, seed=3):
        """Put the END of a long chain (tail, tentacle, neck, trunk) on a world point: finds the pitch and yaw of `links` (joints in order from the root) that bring
        `end` = (joint, rest point) or a joint to `at`, in one even curve, not through the parts named in `clear` nor the floor. Starts from the angles in `pose`,
        so give it the bend you want to see: over the back or round the side. bend: how far each link may turn from there. Solve the two or three key poses once,
        print them and ease between them; do not call it in every key (10 s each). Changes the pose; returns (how far it misses, how deep it still cuts, how far the
        point is as a share of the chain's length: above 0.95 lean the body toward it first)."""
        ej, ep = (end, self.J[end]['pivot']) if isinstance(end, str) else end; ep = np.array(ep, float); at = np.array(at, float); rng = np.random.default_rng(seed); n = len(links)
        path = self.chain(ej)[::-1]; path = path[path.index(links[0]):]; own = {j: {str(l) for l in self.J[j]['own']} for j in self.J}; P = np.array(skin.P, float); L = [str(l) for l in skin.L]
        Q = {j: P[[i for i, l in enumerate(L) if l in own[j]]] for j in path[1:]}; tails = {j for j in self.J if links[0] in self.chain(j)}
        Q.update({j: P[[i for i, l in enumerate(L) if l in own[j]]] for j in tails - set(path)}); hang = [j for j in self.J if j in tails and j not in path]
        W = P.copy()
        for j in clear:
            I = [i for i, l in enumerate(L) if l in own[j]]; M, t = self.frame(pose, j); W[I] = P[I] @ M.T + t
        bad = set().union(*(own[j] for j in clear)) if clear else set(); F = np.array([f[:3] for f in skin.F if all(L[v] in bad for v in f)], int).reshape(-1, 3); C = N = None
        if len(F):
            T = W[F]; C = T.mean(1); N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A = np.linalg.norm(N, axis=1); ok = A > 1e-6; T, C, N = T[ok], C[ok], N[ok] / A[ok, None]; N = N if ((C - C.mean(0)) * N * A[ok, None]).sum() > 0 else -N; far = np.linalg.norm(T - C[:, None], axis=2).max(1) * 1.3 + gap
        B = self.frame(pose, self.J[links[0]]['parent']); X0 = np.array([pose.get(j, (0, 0, 0))[:2] for j in links], float); lim = np.array([bend] * n, float)
        def f(X):
            q = dict(pose); q.update({j: (x[0], x[1], pose.get(j, (0, 0, 0))[2]) for j, x in zip(links, X)}); fr = {self.J[links[0]]['parent']: B}; deep = 0.
            for j in path + hang:
                M, t = fr[self.J[j]['parent']]; o = np.array(self.J[j]['pivot'], float); R_ = rot(*q.get(j, (0, 0, 0))); fr[j] = (M @ R_, M @ (o - R_ @ o + np.array(q.get(j + '.move', (0, 0, 0)), float)) + t)
            pts = [Q[j] @ fr[j][0].T + fr[j][1] for j in Q if len(Q[j])]; w = np.concatenate(pts) if pts else np.zeros((0, 3))
            if len(w):
                deep = max(0., floor - w[:, 1].min())
                if C is not None:
                    D = w[:, None] - C[None]; d = np.linalg.norm(D, axis=2); k = d.argmin(1); r = np.arange(len(w)); s = (D[r, k] * N[k]).sum(1); hit = (d[r, k] < far[k]) & (s < gap); deep = max(deep, float((gap - s[hit]).max())) if hit.any() else deep
            miss = float(np.linalg.norm(fr[ej][0] @ ep + fr[ej][1] - at)); return miss + 4 * deep + .04 * abs(X - X0).sum() + .12 * abs(np.diff(X, axis=0)).sum(), miss, deep
        best = (f(X0), X0)
        for k in range(rounds):
            w = .5 if k < rounds * .4 else .15 if k < rounds * .75 else .04; X = np.clip(best[1] + rng.normal(size=lim.shape) * lim * w * (rng.random(lim.shape) < .5), X0 - lim, X0 + lim); v = f(X)
            if v[0] < best[0][0]: best = (v, X)
        pose.update({j: (round(float(x[0]), 1), round(float(x[1]), 1), pose.get(j, (0, 0, 0))[2]) for j, x in zip(links, best[1])})
        O = [np.array(self.J[j]['pivot'], float) for j in path] + [ep]; o = B[0] @ O[0] + B[1]; return tuple(round(float(x), 2) for x in (*best[0][1:], np.linalg.norm(at - o) / sum(np.linalg.norm(y - x) for x, y in zip(O, O[1:]))))

    def hang(self, pose, links, end, start=None):
        """A chain, rope or cord between two ends that move: `links` are joints IN ORDER, each with parent None. The first link's pivot follows the
        joint `start` (None: stays), the last goes to world point `end`; those between keep their share of the way and turn to follow the line.
        Give links parent None: under one another, the 1.4 degree steps of the format add up along the chain and it shakes."""
        O = [np.array(self.J[n]['pivot'], float) for n in links]; a = (self.world(pose, start, O[0]) if start else O[0]) - O[0]; b = np.array(end, float) - O[-1]
        cum = np.r_[0, np.cumsum([np.linalg.norm(y - x) for x, y in zip(O, O[1:])])]; Q = [o + a * (1 - s) + b * s for o, s in zip(O, cum / cum[-1])]
        for i, n in enumerate(links):
            k = min(i, len(links) - 2); u, v = O[k + 1] - O[k], Q[k + 1] - Q[k]; u, v = u / np.linalg.norm(u), v / max(1e-9, np.linalg.norm(v)); w = np.cross(u, v)
            S = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]]); self.put(pose, n, Q[i], np.eye(3) + S + S @ S / max(1e-6, 1 + u @ v))
        return pose

    def low(self, pose, skin, joints=None):
        """The lowest point (up) of what these joints carry (default: all) in this pose. skin: the sculpt.Skin with its named labels.
        Under 0 it is in the floor. Use it to lay a body down or to trail a tail: change the angle until it is 0."""
        w = joints or list(self.J); lo = 1e9
        for j in [w] if isinstance(w, str) else w:
            own = set(self.J[j]['own']); P = np.array([p for p, l in zip(skin.P, skin.L) if l in own], float)
            if len(P): M, t = self.frame(pose, j); lo = min(lo, float((P @ M.T + t)[:, 1].min()))
        return lo

    def lay(self, pose, skin, turn, down=None, root=None, **how):
        """Lay a body, or a part of one, on the floor: the floor, stretched seams and parts that go into each other all counted at once. See osrskit.down.lay."""
        from .down import lay; return lay(self, pose, skin, turn, down, root, **how)

    # ---- clips
    def clip(self, name, length, keys, loop=False, hold=3, ease='sine', **seq):
        """keys: {cycle: pose}; the kit samples them every `hold` cycles (or give hold=[...] for uneven keys). A loop returns to key 0.
        ease between keys: linear | in | out | inout | sine | hold (see codec/skelanim). seq: sequence fields, e.g. priority=6, precedence=0,
        priority_moving=0. sound=[(cycle, id, far, near)]: sounds of the game that go with it, heard `far` tiles away and in full up to `near` (a boss 15 and 7): on the key that is
        showing at that cycle. A sound has a run-up of its own: put it so much earlier. A weighted clip cannot carry any: there the server sends it (craft/server.md)."""
        holds = list(hold) if isinstance(hold, (list, tuple)) else [hold] * (length // hold) + ([length % hold] if length % hold else [])
        assert sum(holds) == length, f'{name}: holds add to {sum(holds)}, not {length}'
        if 'sound' in seq:
            said = seq.pop('sound'); begins = [sum(holds[:i]) for i in range(len(holds))]; assert all(0 <= t < length for t, *_ in said), f'{name}: a sound lies after its end'
            seq['sounds'] = [(max(i for i, b in enumerate(begins) if b <= t), n, 100, 1, far, near) for t, n, far, near in sorted(said)]
        for j, v in self.floor.items():
            if name != 'death' and v > self.worst.get(j, (0, ''))[0]: self.worst[j] = (v, name)          # a body that falls lets go of the floor
        self.floor = {}
        last = keys[max(keys)]
        for k, v in last.items():
            if not loop and k.endswith('.fade') and .5 < v < .995: print(f'{name}: {k} ends at {v:.2f}, not 1: a faint ghost stays on the ground')
        self.clips[name] = dict(length=length, keys={int(t): dict(p) for t, p in sorted(keys.items())}, loop=loop, holds=holds, ease=ease, seq=seq)

    def longer(self, name, to, before=None):
        """A warning that proved too short, held longer: the same keys in the same order over `to` cycles; with before=36 only what comes before that cycle, for a clip that is sign and blow in one. What fight.json's
        "stretch" does on the server, done here: whoever takes the piece has it. Say it last (after `follow`), and move the rows of the fight that come after it."""
        c = self.clips[name]; L = c['holds']; new = longer(L, dict(before=before, to=to) if before else to); at = lambda H: [sum(H[:i]) for i in range(len(H) + 1)]; a, b = at(L), at(new)
        c.update(holds=new, length=sum(new), keys={round(float(np.interp(t, a, b))): p for t, p in c['keys'].items()})

    def sampled(self, name, f, length, hold=3, loop=True, **seq):
        """A clip from a function: f(cycle) -> pose. Best for walks, where every key is solved."""
        self.clip(name, length, {t: f(t) for t in range(0, length, hold)}, loop, hold, 'hold', **seq)

    def soften(self, model, rounds=3, rigid=()):
        """Weights for a weighted skin from the labels of a finished model: at every border between joints the skin is shared over `rounds` edges on
        each side. Separate pieces stay whole. rigid: joints whose vertices are never shared (plates, a jaw of teeth)."""
        from .codec.weighted import weights, bones, FLOOR
        N = bones(self); num = self.numbers(); of = {num[l]: N.index(j) for j, d in self.J.items() for l in d['own'] + ['@' + j]}; own = np.array([of.get(int(l), N.index(FLOOR)) for l in model.L]); F = model.F[model.solid()]
        r = [N.index(j) for j in rigid] + [N.index(FLOOR)]; model.d['bone_weights'] = weights(F, own, len(N), rounds, np.isin(own, r)); return model

    def follow(self, clips, chain, **how):
        """Springs under a chain of joints, over clips that are already made: chest, neck, head and what hangs on come behind the hips and go on after them; names, lengths, holds, hit cycle and feet stay.
        clips: 'walk' or ['butt_warn', 'butt']; chain: from the hips outward. lag, over, soft, bend, hit, feet, hang: see `follow` in osrskit/springs.py (osrs.py calls motion)."""
        from .springs import follow; return follow(self, clips, chain, **how)

    def _skeleton(self, out, base_id): return skelc.write(self.desc(base_id), out)[2]          # osrskit.player writes the game's own instead

    def write(self, out, base_id=9000, weighted=False, smooth=False):
        """The clips, compiled. weighted: for a model that went through `soften` (all of its clips must then be weighted). smooth: a weighted clip that
        glides between keys instead of holding each; most real weighted bosses hold theirs 3 to 5 cycles."""
        if weighted:
            from .codec import weighted as wt
            for n, c in self.clips.items():
                if c['seq'].pop('sounds', None): print(f'{n}: a weighted clip carries no sound; the server must send it')
            self.limbs()
            wt.write(self, out, base_id, smooth); print(f'rig {self.name}: {len(self.J)} bones, weighted; clips', {n: f"{c['length']} cycles, {len(c['holds'])} keys" for n, c in self.clips.items()}); return
        out = Path(out); log = io.StringIO(); [shutil.rmtree(out / n, ignore_errors=True) for n in self.clips]          # the old ones go first: a skeleton that is refused must not leave them looking like new
        with contextlib.redirect_stdout(log):
            warn = self._skeleton(out / '_rig', base_id)
            if warn: raise SystemExit(f'rig: {warn}')
            for n, c in self.clips.items():
                root = next(j for j, d in self.J.items() if d['parent'] is None)
                pin = lambda p: {f'{root}.fade_{k[:-5]}' if k.endswith('.fade') else k if '.' in k else k + '.turn':
                                 [round(v * 255 / 8), 0, 0] if k.endswith('.fade') else [round(128 * a) for a in v] if k.endswith('.scale') else [v[0], -v[1], v[2]] if k.endswith('.move') else [-a / STEP for a in v] for k, v in p.items()}
                names = sorted({k for p in c['keys'].values() for k in p})
                full = lambda p: pin({k: p.get(k, 0 if k.endswith('.fade') else (1, 1, 1) if k.endswith('.scale') else (0, 0, 0)) for k in names})
                keys = [dict(t=t, pose=full(p), ease=c['ease']) for t, p in c['keys'].items()]
                if c['loop']: keys.append(dict(t=c['length'], pose=keys[0]['pose'], ease=c['ease']))
                spec = dict(name=n, id=1, frame_group=1, rig='_rig/rig.json', lengths=c['holds'], keys=keys, loop=c['loop'])
                spec['sequence'] = dict(c['seq']); spec['sequence'].setdefault('priority', 5)
                if c['loop']: spec['sequence'].setdefault('loop_frames', len(c['holds']))
                (out / f'{n}.anim.json').write_text(json.dumps(spec)); shutil.rmtree(out / n, ignore_errors=True)
                skelanim.write(out / f'{n}.anim.json', out / n)
        (out / 'compile.log').write_text(log.getvalue(), encoding='utf8')
        bad = [l for l in log.getvalue().splitlines() if 'BROKEN' in l]; self.limbs()
        print(f'rig {self.name}: {len(self.J)} joints; clips', {n: f"{c['length']} cycles, {len(c['holds'])} keys" for n, c in self.clips.items()}, *bad)


def gait(rig, legs, cycle, travel=4.0, duty=.6, lift=14, body=None, tip=18, lead=0.):
    """A walk whose planted feet do not slip. legs: [(joint names (upper, lower, foot), foot rest point (x, up, back), phase, bend)]. phase None: real footfalls (see
    `footfalls`); a number 0..1 only for a gait of its own. bend: 1 where YOUR middle joint points backward at rest (an elbow, a hock), -1 forward (a knee, a stifle), as in `plant`, or a direction (x, up, back) for the elbow of a limb that goes out to the side (a crawl on arms, a crab).
    travel: model units the client carries the creature per cycle (walk 4, run 8; divide by the definition scale/128).
    cycle: cycles per full stride. duty: share of it a foot is down. body(t in 0..1) -> pose of the trunk, made before the legs are solved: `carriage` gives a real one.
    lead: where the stance is centred (minus = further forward): one number, or {upper joint name: number}; a squat animal needs its hind feet further back, or thigh folds into shin. Returns f(cycle) -> pose for Rig.sampled, with f.reach = worst leg stretch."""
    half = travel * cycle * duty / 2; legs = footfalls(legs); _known(rig, body(0) if body else {})
    def f(t):
        u = (t / cycle) % 1; pose = dict(body(u)) if body else {}
        for leg, foot, ph, bend in legs:
            w = (u + ph) % 1; side = isinstance(bend, (tuple, list)); ahead = lead.get(leg[0], 0.) if isinstance(lead, dict) else lead
            if w < duty: b, up, tp = -half + 2 * half * w / duty, 0, 0                                # down: carried back at exactly the travel speed
            else:
                s = (w - duty) / (1 - duty); e = s * s * (3 - 2 * s); b, up = half - 2 * half * e, lift * math.sin(math.pi * s) ** .8
                tp = -tip * math.sin(math.pi * min(1, s * 1.6)) if s < .62 else tip * .5 * math.sin(math.pi * (s - .62) / .38)
            if side:                                             # a limb out to the side: the wrist goes where the hand's ground point asks, the hand stays flat
                C = np.array(rig.J[leg[2]]['pivot'], float) - np.array(foot, float); d = rot(tp, 0, 0) @ C; at = (foot[0] + d[0], foot[1] + up + d[1], foot[2] + b + ahead + d[2])
                f.reach = max(f.reach, rig.reach(pose, leg, at, bend)); rig.put(pose, leg[2], at, (tp, 0, 0)); pose[leg[2] + '.move'] = (0, 0, 0); continue
            f.reach = max(f.reach, rig.plant(pose, leg, foot, (foot[0], foot[1] + up, foot[2] + b + ahead), bend, tip=tp))
        return pose
    f.reach = 0; f.half = half
    return f


# ---- how real bodies carry themselves: 34 four-legged and 25 two-legged creatures of two tiles and up, walk and attack, measured by region (craft/motion.md)
FORE_LAG = .42                                             # a fore foot leaves the floor this share of a stride after the hind foot of its side (19 of 21 real ones 0.22 to 0.64: between a walk and a trot)
#             bob, side: shares of the back's height; the rest degrees, all from one end to the other
CARRY = dict(heavy=dict(bob=.035, side=.03, hips=5, shoulders=9, roll=2, nod=5), light=dict(bob=.05, side=.035, hips=6, shoulders=9, roll=2, nod=8),
             biped=dict(bob=.045, side=.05, hips=12, shoulders=20, roll=5, nod=5))


def corners(legs):
    """Which leg is which, from where the feet stand: 'HL' 'HR' 'FL' 'FR' (L = +x) for four legs or two; for more, (place from the rear, side)."""
    z = [l[1][2] for l in legs]; mid = (min(z) + max(z)) / 2; side = ['L' if l[1][0] > 0 else 'R' for l in legs]
    if len(legs) <= 4: return [('F' if len(legs) > 2 and b < mid else 'H') + s for b, s in zip(z, side)]
    return [(sorted((-y for y, q in zip(z, side) if q == s)).index(-b), s) for b, s in zip(z, side)]


def footfalls(legs):
    """The legs with every phase None filled in: opposite feet half a stride apart, each fore foot FORE_LAG after the hind foot of its side; six legs and more in alternating threes."""
    ph = lambda c: (.5 * (c[1] == 'R') - FORE_LAG * (c[0] == 'F')) % 1 if isinstance(c, str) else (.5 * (c[1] == 'R') + .5 * (c[0] % 2)) % 1
    return [(l[0], l[1], ph(c) if l[2] is None else l[2], l[3]) for l, c in zip(legs, corners(legs))]


def carriage(legs, back, kind='heavy', pelvis='pelvis', between=(), chest='chest', neck=(), head=None, tail=(), duty=.6, low=.05, k=1., **own):
    """The trunk of a real walk, for gait(body=...): the body rises as the standing feet pass under it and sways over the foot that lands; the hips turn WITH the
    hind legs (a hip goes back with its foot) and the shoulders with the forelegs; on two legs the chest turns against the hips; neck, head and tail follow late.
    back: height of the back (of the shoulders on two legs) in units; kind: heavy | light | biped; between, neck, tail: joint names in order; low: how far
    the body stays lowered, so that the legs reach. k scales it all; own: numbers of CARRY of your own (bob=.07). Returns body(u); add your own on top: body=lambda u: more(base(u), {'jaw': ...}, tail1=...)."""
    c = {**CARRY[kind], **own}; legs = footfalls(legs); C = corners(legs); last = max((c[0] for c in C if not isinstance(c, str)), default=0)
    ph = {c if isinstance(c, str) else ('H' if c[0] == 0 else 'F' if c[0] == last else 'M') + c[1]: l[2] for c, l in zip(C, legs)}; cs = lambda x: math.cos(math.tau * x); n = len(between) + 1
    two = kind == 'biped' or not {'FL', 'FR'} & set(ph); of = lambda e: next((ph[e + s] + .5 * (s == 'R') for s in 'LR' if e + s in ph), 0.); h, f = of('H'), of('F') if not two else of('H') + .5
    def body(u):
        a, b = u + h - duty, u + f - duty                                      # 0 when the left hind (fore) foot leaves the floor behind
        hips, sh = c['hips'] / 2 * k * cs(a), c['shoulders'] / 2 * k * cs(b); side = c['side'] / 2 * back * k * cs(a - (.6 if two else .52)); roll = -c['roll'] / 2 * k * cs(a - .6)
        up = lambda x: cs(2 * (x - .26)); p = {pelvis + '.move': (side, (c['bob'] / 2 * k * up(a) - low) * back, 0), pelvis: (c['nod'] / 5 * k * up(a - .1), hips, roll)}
        for j in between: p[j] = (-c['nod'] / 6 / n * k * up(a - .1), (sh - hips) / n, -roll / n)
        p[chest] = (-c['nod'] / 4 * k * up(b - .08), (sh - hips) / n, -1.4 * roll / n if not two else -2 * roll / n)
        for i, j in enumerate(neck): p[j] = (c['nod'] / 2 / len(neck) * k * up(b - .2 - .05 * i), -.45 * sh / len(neck), 0)
        if head: p[head] = (-c['nod'] / 2 * k * up(b - .32), -.45 * cs(b - .08) * c['shoulders'] / 2 * k, 0)
        for i, j in enumerate(tail): p[j] = (3 * k * up(a - .15 * (i + 1)), -(9 + 2 * i) * k * cs(a - .13 * (i + 1)), 0)
        return p
    return body


def _known(rig, pose):
    lost = {k.split('.')[0] for k in pose} - set(rig.J) - set(rig.fades); root = next((j for j, q in rig.J.items() if not q['parent']), None); assert not lost, f'no joint called {sorted(lost)} in this rig; it has {list(rig.J)}' + (f'. Its root is called {root}: say pelvis={root!r} to carriage, strike, blow and fall' if 'pelvis' in lost else '')


def more(pose, extra=None, **joints):
    """A pose with other turns ADDED to it, joint by joint: more(p, {'neck': (4, 0, 0), 'chest.move': (0, 3, 0)}, jaw=(-9, 0, 0))."""
    for j, v in {**(extra or {}), **joints}.items(): pose[j] = tuple(a + b for a, b in zip(pose.get(j, (0, 0, 0)), v)) if isinstance(v, (tuple, list)) else pose.get(j, 0) + v
    return pose


def between(p, q, w):
    """The pose w of the way from p to q: every joint turns the short way round (angles written side by side may not), moves and fades go straight. To leave a stand for a real clip's key and come back."""
    out = {}
    for j in {**p, **q}:
        if '.' in j: a, b = p.get(j, q.get(j) if j.endswith('.scale') else None), q.get(j); z = (1, 1, 1) if j.endswith('.scale') else 0. if j.endswith('.fade') else (0., 0., 0.); a, b = z if a is None else a, z if b is None else b; out[j] = a + (b - a) * w if j.endswith('.fade') else tuple(x + (y - x) * w for x, y in zip(a, b)); continue
        A_, B = rot(*p.get(j, (0, 0, 0))), rot(*q.get(j, (0, 0, 0))); M = B @ A_.T; a = math.acos(max(-1, min(1, (np.trace(M) - 1) / 2))); v = np.array((M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1])); l = np.linalg.norm(v)
        if l < 1e-6: v = np.array((1., 0, 0)) if a < 1 else np.linalg.eigh((M + M.T) / 2)[1][:, -1]; l = 1.
        v = v / l; K = np.array(((0, -v[2], v[1]), (v[2], 0, -v[0]), (-v[1], v[0], 0))); out[j] = euler((np.eye(3) + math.sin(a * w) * K + (1 - math.cos(a * w)) * K @ K) @ A_)
    return out


# Each kind of strike as keys at (gather, top, hit, held); it starts and ends at nothing. Forward and up in shares of the back's height, turns in degrees. Trunk turns are the whole of pelvis to chest.
STRIKES = dict(
    leap=dict(length=48, hit=.42, fwd=(-.14, -.02, .46, .40), up=(-.12, .06, -.03, -.08), hips=(-3, 18, -7, -4), spine=(6, 10, -10, -6)),
    rear=dict(length=66, hit=.55, fwd=(-.14, -.10, .24, .22), up=(-.10, -.02, -.12, -.10), hips=(-4, 40, -7, -5), spine=(-6, 30, -12, -8)),
    lunge=dict(length=66, hit=.44, fwd=(-.22, -.26, .38, .36), up=(-.12, -.15, -.08, -.10), hips=(5, 7, -6, -5), spine=(4, 6, -6, -4)))


# The same as real ones do them, key by key, read off their own trunks (22 December: ours made with STRIKES were found 19 times of 20, "a single pose that pops up").
# Rows: (cycles the key is held, pitch of the front of the trunk, pitch of its rear, how far the rear has gone forward, up), degrees nose up, shares of the back's height.
# The rear LEADS on the way up by four to eight cycles, the climb takes 15 to 25, no key stands still, and the way back is part of the blow.
def strike(rig, legs, back, kind='maul', length=None, hit=None, pelvis='pelvis', between=(), chest='chest', stand=None, stance=None, k=1., neck=(), head=None, tail=(), side=1, **own):
    """An attack for four legs that goes the way a real one goes, the whole of it: hips, chest and head as they turn, every foot, key by key, carried over to your body (osrskit/follow.py, moves.json).
      maul   sinks, heaves up on the hind legs, one paw high, falls on you, lies low (Callisto): the least found of all      stamp   the same for a barrel on short legs (hippo)
      chop4  rears, drives it into the ground, holds, heaves once more (a bear without a head)      swipe   up and round with one paw (Maxilla beast)      swat   low, throws its head up, one paw across, drops (Callisto)
      gore   sinks and roots, then tosses its head (Callisto's roar)      pounce   crouches, rears, both paws (ocelot)      snap   all four off the ground (stray dog)      vault   a high leap (mandrill)
      charge   thrusts forward with head up and stays there (terror dog)      ram   runs in half its length, head tossing (yak)      hop   (giant toad)      sit   head back, throws itself flat (dark beast)
    legs: as for `gait`. Two arms and a tail on the floor: give the arms, names=['FL', 'FR']. Forelegs that cannot bend (tusks, stilts): legs = the hind ones, names=['HL', 'HR'], pegs=(Pegs(...), {'FL': 'tuskL', 'FR': 'tuskR'}). A body that hangs from its chest: pelvis='chest', chest=None.
    neck, head, tail: names of those joints, they go too. Yours on top with `more`: jaw, load; and what hangs on comes late by itself: more(p, ear=a.drag(t, 'head', period=14)).
    stand: the idle's first pose, from which it starts; stance: where its feet stand then, one (x, up, back) a leg from the rest point. length, hit: cycles, the real keys are stretched to them.
    k: how far it goes. flex: how much more hips, chest and head turn AGAINST each other than the real one's (1, as he does it; a stiff barrel 1.5 to 1.7, and give it a loin joint): bodies that turn as one block are found.
    drive: how far the whole beast throws itself forward with the blow, in shares of its back's height, and walks back. side: -1 mirrors it. loose, nod, fold, reach: see Follow.
      a = strike(R, LEGS, 250, 'maul', between=['loin'], stand=idle(0), neck=['neck'], head='head', tail=['tail'])
      R.clip('attack', a.length, {t: more(a(t), jaw=(key(t, (0, 0), (a.top, -25), (a.hit, 0), (a.length, 0)), 0, 0)) for t in a.times}, hold=a.hold, ease='hold', priority=6)
    a.gather, a.top, a.hit, a.held: the cycles of its moments. a.reach over 1.03 or a.slid over .3 after a run: a leg is too short somewhere, lower k. The kinds of before 22 December ('rear', 'leap', 'lunge') still work, for pieces built with them."""
    if kind in STRIKES: return _strike1(rig, legs, back, kind, length, hit, pelvis, between, chest, stand, stance, k, own.get('paws', (.42, -.66, -42)))
    from .follow import Follow; own.pop('paws', None); return Follow(rig, legs, [], back, kind, side, length, hit, k, pelvis=pelvis, between=between, chest=chest, neck=neck, head=head, tail=tail, stand=stand, stance=stance, **own)


def _strike1(rig, legs, back, kind='rear', length=None, hit=None, pelvis='pelvis', between=(), chest='chest', stand=None, stance=None, k=1., paws=(.42, -.66, -42)):
    """An attack for four legs that carries weight, as real ones do: the body draws back and down, goes over the feet in ONE or two keys, stops dead, and walks back. The feet go with it.
      leap   all four leave the floor and it lands ahead (bull, wolf)           rear   up on the hind legs and down on you (bear, hippo, big cat)
      lunge  sinks back, shoots out over a fore foot, one hind leg trails (dark beast)
    Trunk and legs only: neck, head, jaw, tail and arms are yours. stand: the idle's first pose, which it starts from and returns to; stance: where its feet stand then, one (x, up, back) a leg from the rest point. k: how far it goes.
    paws: where the fore feet hang in the air, (forward, up, toes) from the shoulder in leg lengths: hooves hang as they are; claws reach out, (.8, -.15, 45).
      a = strike(R, LEGS, 250, 'rear', between=['loin'], stand=idle(0))
      R.clip('attack', a.length, {t: more(a(t), neck=(key(t, (0, 0), (a.top, 20), (a.hit, -30), (a.length, 0)), 0, 0)) for t in a.times}, hold=a.hold, ease='hold', priority=6)
    a.gather, a.top, a.hit, a.held: the cycles of its moments. a.reach over 1.03 after a run: a leg is too short somewhere, lower k."""
    S = STRIKES[kind]; T = length or S['length']; H = max(12, round(T * (hit or S['hit']))); assert len(legs) == 4 and T - H >= 20, 'strike is for four legs, and wants 20 cycles or more after the hit'; blow = [3, 2]; pre = H - sum(blow); hold = [4] * (pre // 4); hold[-1] += pre % 4
    if hold[-1] > 5: hold[-1:] = [hold[-1] - 3, 3]
    rest = T - H; tail = [3] * min(4, rest // 3); rest -= sum(tail); q = max(1, round(rest / 4.5)); tail += [rest // q + (i >= q - rest % q) for i in range(q)] if rest else []; hold += blow + tail; hold = [x for x in hold if x]
    top, held = H - sum(blow), H + 9; G = round(top * (.45 if kind in ('rear', 'leap') else .6)); tm = (G, top, H, held); base = dict(stand or {}); n = len(between) + 1
    v = lambda t, name: key(t, (0, 0.), *((x, y * k) for x, y in zip(tm, S[name])), (T - 4, 0.), (T, 0.)); B = back * k; away = stance or [(0, 0, 0)] * len(legs)
    long = lambda leg: sum(math.dist(rig.J[a]['pivot'], rig.J[b]['pivot']) for a, b in zip(leg, leg[1:])) + rig.J[leg[2]]['pivot'][1]; O = (0., 0., 0.)

    def foot(end, first):
        """One foot's way as (time, (forward, up, toes)), and for a fore foot in the air (starts, hangs, falls, lands). `first`: the left one, which lands first and steps back first."""
        lands = H + (0 if first else 2); off = held + (T - held) * (.05 if first else .27); on = off + (T - held) * .30
        home = lambda x: ((off, (x, 0., 0.)), ((off + on) / 2, (x * .5, .09, -14.)), (on, O), (T, O))
        if end == 'F' and kind == 'lunge': x = .46 if first else .30; return ((0, O), (top - 1, O), (H - 3, (x * .5, .12, -20.)), (lands, (x, 0., 0.)), *home(x)), None
        if end == 'F': x = .52 if kind == 'leap' else .34; g = G - (4 if kind == 'rear' else 2); late = 0 if first else 2; return ((0, O), (lands - 1, (x, 0., 0.)), *home(x)), (g + late, (G + 5 if kind == 'rear' else top) + late, top, lands)
        if kind == 'leap': return ((0, O), (top + 1, O), (H, (.16, .20 if first else .15, -48.)), (H + 7, (.34, 0., 0.)), *home(.34)), None
        if kind == 'rear' and first: return ((0, O), (top, O), (H, (.08, .10, -20.)), (H + 3, (.2, 0., 0.)), *home(.2)), None
        if kind == 'rear': return ((0, O), (H - 2, O), (H + 1, (0., .03, -22.)), (held + 4, (0., .03, -20.)), (held + 12, O), (T, O)), None
        return ((0, O), (T, O)) if first else ((0, O), (top + 2, O), (H, (-.12, .16, -50.)), (held, (-.16, .20, -58.)), (held + (T - held) * .45, O), (T, O)), None
    F = [foot(c[0], c[1] == 'L') for c in corners(legs)]
    def f(t):
        p = {j: tuple(x) if isinstance(x, (tuple, list)) else x for j, x in base.items()}; sp = v(t, 'spine')
        more(p, {pelvis + '.move': (0, v(t, 'up') * back, -v(t, 'fwd') * back), **{j: (sp / n, 0, 0) for j in [*between, chest]}, pelvis: (v(t, 'hips'), 0, 0)})
        for (leg, at, _, bend), (path, air), o in zip(legs, F, away):
            fw, up, tip = key(t, *path); w = key(t, (air[0], 0), (air[1], 1), (air[2], 1), (air[3], 0)) if air and air[0] < t < air[3] else 0; to = np.array((at[0] + o[0], at[1] + o[1] + up * B, at[2] + o[2] - fw * B))
            if w > 0: L = long(leg); s = rig.world(p, leg[0]); to = to * (1 - w) + np.array((at[0] * 1.06, s[1] + L * (paws[1] - .1 * (at[0] < 0)), s[2] - L * (paws[0] - .16 * (at[0] < 0)))) * w; tip = tip * (1 - w) + paws[2] * w
            if isinstance(bend, (tuple, list)): wrist = tuple(to + np.array(rig.J[leg[2]]['pivot'], float) - np.array(at, float)); r = rig.reach(p, leg, wrist, bend); rig.put(p, leg[2], wrist, (tip, 0, 0)); p[leg[2] + '.move'] = (0, 0, 0)
            else:
                r = rig.plant(p, leg, at, tuple(to), bend, tip=tip)
                while r > 1. and not w and up < .02 and tip > -45: tip -= 9; r = rig.plant(p, leg, at, tuple(to), bend, tip=tip)      # a foot left behind goes up on its toes
            if r > f.reach and not w: f.reach, f.worst = r, (leg[0], t)
        return p
    _known(rig, dict.fromkeys([pelvis, *between, chest])); f.reach, f.worst = 0, None; f.length, f.hold, f.times, f.gather, f.top, f.hit, f.held = T, hold, [sum(hold[:i]) for i in range(len(hold))], G, top, H, held; assert sum(hold) == T, (hold, T)
    return f


# ---- two legs: where feet and hands are, for `blow`, `fall` and `cast`
def _slerp(a, b, w):
    """Between two directions with lengths, along the arc."""
    a, b = np.array(a, float), np.array(b, float); la, lb = max(1e-6, np.linalg.norm(a)), max(1e-6, np.linalg.norm(b)); u, v = a / la, b / lb; g = math.acos(max(-1, min(1, float(u @ v)))); l = la + (lb - la) * w
    return (u * (1 - w) + v * w) * l if g < .02 else (u * math.sin((1 - w) * g) + v * math.sin(w * g)) / math.sin(min(g, 3.1)) * l


def _bent(rig, pose, limb, else_):
    """Where the elbow or knee of a limb points in this pose; else_ when it is straight."""
    A, B, C = (rig.world(pose, j) for j in limb); z = C - A; q = (B - A) - z * ((B - A) @ z) / max(1e-9, z @ z); n = np.linalg.norm(q); return q / n if n > .04 * np.linalg.norm(z) else np.array(else_, float)


class _Two:
    """Feet and hands of a two-legged body for `blow` and `fall`: where they are in the stance, and how they are put elsewhere."""
    def __init__(s, rig, skin, legs, arms, base):
        s.R, s.base = rig, base; _known(rig, base); s.legs = sorted(legs, key=lambda l: -l[1][0]); s.arms = sorted(arms, key=lambda a: -rig.J[a[0]]['pivot'][0]); assert len(s.legs) == 2 and len(s.arms) in (0, 2), 'two legs, and two arms or none: arms=[(upper, fore, hand), (...)]'
        D = lambda a, b: math.dist(rig.J[a]['pivot'], rig.J[b]['pivot']); s.long = [D(a[0], a[1]) + D(a[1], a[2]) for a in s.arms]; s.leg = [D(l[0][0], l[0][1]) + D(l[0][1], l[0][2]) for l in s.legs]; s.reach, s.worst = 0, None
        s.at = [rig.world(base, l[0][2], l[1]) for l in s.legs]; s.knee = [_bent(rig, base, l[0], (0, 0, l[3]) if not isinstance(l[3], (tuple, list)) else l[3]) for l in s.legs]
        s.hand0 = [(rig.world(base, a[2]) - rig.world(base, a[0])) / n for a, n in zip(s.arms, s.long)]; s.elbow0 = [_bent(rig, base, a, rig.elbow(base, a)) for a in s.arms]
        P = np.array(skin.P, float); of = {}; [of.setdefault(str(l), []).append(i) for i, l in enumerate(skin.L)]; s.skin = {j: P[sum((of.get(str(l), []) for l in d['own']), [])] for j, d in rig.J.items()}
        s.sole = [s.low(base, [l[0][2]]) for l in s.legs]

    def low(s, p, joints):
        """The lowest point of what these joints carry."""
        lo = 1e9
        for j in joints:
            if len(s.skin[j]): M, t = s.R.frame(p, j); lo = min(lo, float((s.skin[j] @ M[1] + t[1]).min()))
        return lo

    def ankle(s, i, way):
        leg, F0 = s.legs[i][:2]; return s.at[i] + np.array((way[3] if len(way) > 3 else 0, way[1], -way[0])) + rot(way[2], 0, 0) @ (np.array(s.R.J[leg[2]]['pivot'], float) - np.array(F0, float))

    def stand(s, p, pelvis, ways):
        """Lower the pelvis to where the legs that carry it reach the floor."""
        for i, w in enumerate(ways):
            if w[1] > .01: continue
            A, at, L = s.R.world(p, s.legs[i][0][0]), s.ankle(i, w), .985 * s.leg[i]; d = math.hypot(at[0] - A[0], at[2] - A[2]); drop = A[1] - at[1] - math.sqrt(max(0, L * L - d * d))
            if drop > 0 and d < L: x, u, z = p[pelvis + '.move']; p[pelvis + '.move'] = (x, u - drop, z)

    def foot(s, p, i, way, t=0):
        leg = s.legs[i][0]; A = s.R.world(p, leg[0]); way = list(way)
        for _ in range(7):                                                         # a foot left behind goes up on its toes
            at = s.ankle(i, way); r = np.linalg.norm(at - A) / s.leg[i]
            if r <= .99 or way[1] > .01: break
            way[2] -= 7
        for _ in range(2):
            s.R.reach(p, leg, at, s.knee[i]); s.R.put(p, leg[2], at, (way[2], 0, 0)); lo = s.low(p, [leg[2]]) - min(0, s.sole[i])
            if way[2] >= 0 or -1 < lo < 1 or way[1] > .01: break
            at = at - (0, lo, 0)
        if r > s.reach and way[1] < .01: s.reach, s.worst = float(r), (leg[0], t)

    def hand(s, p, i, way, elbow, floor):
        a = s.arms[i]; at = s.R.world(p, a[0]) + np.array(way) * s.long[i]; at[1] = max(at[1], floor); s.R.reach(p, a, at, elbow, s.base.get(a[2], (0, 0, 0)))
        lo = s.low(p, [a[2]]) - .025 * s.long[i]                                  # a hair above the floor: the steps of 1.4 degrees add up along an arm
        if lo < 0: at[1] -= lo; s.R.reach(p, a, at, elbow, s.base.get(a[2], (0, 0, 0)))


def blow(rig, skin, legs, arms, back, kind='swing', side=1, both=False, length=None, hit=None, pelvis='pelvis', between=(), chest='chest', neck=(), head=None, stand=None, k=1., step=1., floor=None, **own):
    """An attack on two legs that goes the way a real one goes, the whole of it, key by key (osrskit/follow.py, moves.json): the wind-up turns him AWAY and is seen, then hips, chest, arm; the free arm swings against it; he goes past and comes back.
      slam   wide round and down with both (Ancient Guardian)      smash   turns right away, then down, stays bent over it (Nex)      chop   overhead (Minotaur)
      swing   across with a step (Vet'ion)      rake   one claw across (Tormented Demon)      rising   ducks, and up from below (Zilyana)      thrust   a long low lunge behind the point (Javelin Colossus)
      stomp   a foot (Ancient Custodian)      throw   (Jal-Xil)      jump   both fists, off the floor (Black demon)
    skin: the Skin with its named labels; legs: as for `gait`, [(joints, foot at rest, None, bend)]; arms: [(upper, fore, hand), (...)] or []; back: height of the shoulders; side +1: the arm (stomp: the foot) at +x strikes. both: the two hands together.
    stand: the idle's first pose, which it starts from and returns to. k: how far the body goes; step: how far the feet go, 0 = planted. floor: how low a wrist may come. flex, drive, loose, nod: as in `strike`. hands, tails: how far the hand turns in the wrist and the tail goes as his do (1.; 0 = as before).
    A move belongs to a body: three of ours given `rake` and `chop` were taken 2 of 15 beside their own OLD attacks (26 December): the trunk turned too far, he showed his back. b.crease, the degrees each joint of the trunk has to turn: over 45 take another kind, more joints, or turn=.6.
      b = blow(R, s, LEGS, ARMS, 330, 'swing', side=-1, between=['waist'], neck=['neck'], head='head', stand=idle(0))
      R.clip('attack', b.length, {t: more(b(t), jaw=(key(t, (0, 0), (b.top, -20), (b.length, 0)), 0, 0)) for t in b.times}, hold=b.hold, ease='hold', priority=6)
    Then the thing in the hand (`aim`); cloth, tail, chains with b.drag. b.gather, b.top, b.hit, b.held: its moments; b.reach over 1.03: a leg is too short there, lower k or step."""
    from .follow import Follow; return Follow(rig, legs, arms, back, kind, side, length, hit, k, step, pelvis=pelvis, between=between, chest=chest, neck=neck, head=head, stand=stand, skin=skin, floor=floor or 0, both=both, **own)


# A death on two legs at (arch, reel, knees, sway, down, bounce, rest). hips, spine: (pitch, yaw, roll) of the pelvis, and of all joints from it to the chest together; hand and elbow: directions from the shoulder in arm lengths (out, up, forward); head: pitch, yaw, roll on top of the spine;
# leg: thigh and shin against straight down (+ = its end forward), and the foot's toes; the first two poses stand. move: forward of the stance.
FALLS = dict(
    kneel=dict(move=(-.08, -.10, -.06, -.02, -.02, -.02, -.02), hips=((8, 0, 0), (6, 4, 2), (6, 3, 2), (-2, 2, 2), (-34, 4, 3), (-31, 4, 3), (-35, 4, 3)), spine=((24, 0, 0), (28, 6, 4), (6, 4, 4), (-14, 3, 3), (-56, 8, 6), (-49, 8, 6), (-55, 9, 7)),
               head=((18, 0, 0), (22, 8, 6), (4, 6, 6), (-14, 4, 6), (-16, 10, 8), (-24, 10, 8), (-18, 12, 10)), leg=(None, None, (12, -84, -118), (22, -86, -122), (66, -88, -128), (62, -88, -128), (67, -88, -128)),
               hand=((.60, .55, .45), (.62, .70, .20), (.55, -.10, .55), (.40, -.60, .45), (.30, -.80, .50), (.32, -.78, .48), (.36, -.80, .46)), elbow=((.8, -.3, -.3), (.8, -.2, -.3), (.8, -.3, -.4), (.8, 0, -.5), (.9, .3, -.2), (.9, .3, -.2), (.9, .3, -.2))),
    back=dict(move=(-.10, -.16, -.40, -.62, -.64, -.64, -.65), hips=((12, 0, 0), (18, 4, 2), (56, 4, 2), (86, 3, 2), (92, 3, 1), (88, 3, 1), (91, 3, 1)), spine=((20, 0, 0), (22, 6, 3), (6, 4, 2), (-8, 3, 2), (-3, 3, 2), (-6, 3, 2), (-2, 3, 2)),
              head=((16, 0, 0), (18, 8, 5), (-6, 5, 4), (-20, 3, 3), (4, 8, 5), (-4, 8, 5), (6, 14, 8)), leg=(None, None, (66, 54, 40), (138, 104, 90), (90, 80, 78), (93, 78, 78), (87, 84, 80)),
              hand=((.55, .65, .45), (.50, .85, .15), (.45, .70, .52), (.55, .80, .10), (.80, .05, -.52), (.80, .12, -.50), (.82, -.05, -.50)), elbow=((.8, -.3, -.3), (.8, -.2, -.3), (.8, -.3, -.2), (.8, -.2, .2), (.7, .3, .5), (.7, .3, .5), (.7, .3, .5)),
              runs=((3, 3, 4, 4, 4), (5, 5), (4, 3, 3), (2, 2), (3, 3, 3), (2, 2), (3, 3)), fast=(3, 4)),
    flat=dict(move=(-.08, -.10, -.08, -.04, .10, .10, .11), hips=((8, 0, 0), (6, 4, 2), (6, 3, 2), (-6, 2, 2), (-76, 4, 2), (-73, 4, 2), (-80, 4, 2)), spine=((24, 0, 0), (28, 6, 4), (6, 4, 4), (-12, 3, 3), (-10, 5, 3), (-2, 5, 3), (-8, 5, 3)),
              head=((18, 0, 0), (22, 8, 6), (4, 6, 6), (-14, 4, 6), (12, 14, 8), (4, 20, 10), (8, 26, 12)), leg=(None, None, (12, -84, -118), (18, -86, -122), (-74, -88, -140), (-72, -80, -140), (-82, -88, -142)),
              hand=((.60, .55, .45), (.62, .70, .20), (.55, -.10, .55), (.45, -.30, .70), (.62, -.25, .62), (.62, -.25, .62), (.70, -.25, .60)), elbow=((.8, -.3, -.3), (.8, -.2, -.3), (.8, -.3, -.4), (.8, -.2, -.3), (.9, .3, -.2), (.9, .3, -.2), (.9, .3, -.2))))


def fall(rig, skin, legs, arms, back, kind='kneel', side=1, length=None, pace=1., pelvis='pelvis', between=(), chest='chest', neck=(), head=None, stand=None, k=1., also=(), **own):
    """A death on two legs, as most real ones go: struck, he arches back with his arms thrown up; the knees give and he drops onto them where he stands; then trunk and arms fold down in three keys, a small rebound, still.
      kneel   ends in a heap on knees and hands (Minotaur, Golem, Custodian, Tormented demon)      flat   from the knees down on his face (Nex, Sol, Vardorvis)
      back    over his heels, legs and arms in the air, then they flop (the Troll)
    FOUR legs (arms []): kind side | sink | fore | hind | back: `osrs.py calls fall4`.
    Arguments as for `blow`. pace 1.3 to 2 for a heavy boss (length is the whole clip, pace included). also: joints that must not go under the floor besides trunk, head and legs (a pack, a beard). side: which way he twists.
      d = fall(R, s, LEGS, ARMS, 330, 'kneel', stand=idle(0), neck=['neck'], head='head')
      R.clip('death', d.length, {t: more(d(t), {'body.fade': key(t, (d.rest + 12, 0), (d.length - 4, 1))}) for t in d.times}, hold=d.hold, ease='hold', priority=10, loop_frames=1)
    What he carried falls by itself (`put`), cloth and tail are laid down with `low` or `settle`. d.arch, d.knees, d.down, d.rest: its moments; on four legs d.up, d.down, d.rest."""
    if len(legs) == 4:
        from .down import fall4; assert not arms, 'four legs and arms: give the arms after the fall'; return fall4(rig, skin, legs, back, kind if kind != 'kneel' else 'side', side, length=length or 150, pace=pace, pelvis=pelvis, between=between, chest=chest, neck=neck, head=head, stand=stand, k=k, also=also, **own)
    length = length or 120; S = {**FALLS[kind], **own}; W = _Two(rig, skin, legs, arms, dict(stand or {})); s = 1 if side > 0 else -1; n = len(between) + 1; O = (0., 0., 0.); up = [*neck, *([head] if head else [])]
    runs = S.get('runs') or ((3, 3, 4, 4, 4), (5, 5), (4, 4, 3, 3), (3, 3), (3, 3, 2, 2), (2, 2), (3, 3)); hold, tm = [], [0]
    for r in runs: q = [max(2, round(x * pace)) for x in r]; hold += q; tm.append(sum(hold))
    left = length - tm[-1]; assert left >= 12, f'this fall takes {tm[-1]} cycles; give it a length of {tm[-1] + 12} or more'; m = max(1, round(left / 5)); hold += [left // m + (i >= m - left % m) for i in range(m)]
    row = lambda name, first: list(zip(tm, [first, *S[name]])); quick = lambda e: e * e if e < 1 else 1.
    def run(t, pts):
        for i, ((a, x), (b, y)) in enumerate(zip(pts, pts[1:])):
            if t <= b: w = (quick if (b in [tm[j] for j in S['fast']] if 'fast' in S else i in (2, 4)) else ease)((t - a) / (b - a)); return np.array(x, float) + (np.array(y, float) - np.array(x, float)) * w
        return np.array(pts[-1][1], float)
    bones = [j for j in [pelvis, *between, chest, *up, *also] if len(W.skin[j])] + [j for l in W.legs for j in l[0]]; P = lambda j: np.array(rig.J[j]['pivot'], float)

    def limbs(p, t):
        """Legs: planted while he stands, then thigh and shin at the angles of the pose. Returns how much of the way to the knees is done."""
        L = [(a, x) for a, x in row('leg', None) if x is not None]; w = quick(max(0, min(1, (t - tm[2]) / (tm[3] - tm[2])))); a, b, tip = run(t, [(0, L[0][1]), (tm[2], L[0][1]), *L])
        for i, (leg, _, _, _) in enumerate(W.legs):
            A = rig.world(p, leg[0]); u, v = np.linalg.norm(P(leg[1]) - P(leg[0])), np.linalg.norm(P(leg[2]) - P(leg[1])); q = 1 if i == 0 else -1; o = math.radians(7 + 5 * (i == (s > 0))); d = lambda g: np.array((q * math.sin(o), -math.cos(math.radians(g)) * math.cos(o), -math.sin(math.radians(g)) * math.cos(o)))
            knee = A + u * d(a + 5 * q * s); to = knee + v * d(b); foot = W.ankle(i, (0, 0, -30 * w)); at = foot + (to - foot) * w; pole = _slerp(W.knee[i], knee - (A + to) / 2, w) if w else W.knee[i]
            if w == 0: W.foot(p, i, (0, 0, 0), t); continue
            rig.reach(p, leg, at, pole); rig.put(p, leg[2], rig.world(p, leg[2]), (-30 * w + (tip + 30) * w * w, q * -6 * w, 0))
        return w

    def f(t):
        p = {j: tuple(x) if isinstance(x, (tuple, list)) else x for j, x in W.base.items()}
        if t <= 0: return p
        mul = np.array((k, s, s)); fw = float(run(t, row('move', 0.))) * back; hp, sp, hd = (run(t, row(x, O)) * mul for x in ('hips', 'spine', 'head')); bend = .05 * back * ease((t - tm[1]) / (tm[2] - tm[1]))
        more(p, {pelvis + '.move': (0, -bend, -fw), pelvis: tuple(hp), **{j: tuple(sp / n) for j in [*between, chest]}, **{j: tuple(hd / len(up)) for j in up}}); y0 = p[pelvis + '.move'][1]; W.stand(p, pelvis, [(0, 0, 0)] * 2 if t <= tm[2] else [])
        w = limbs(p, t)
        if w > 0:                                                              # he rests on what is lowest, from the moment the knees are down
            lo = W.low(p, bones) - .008 * back; x, y, z = p[pelvis + '.move']; hop = .02 * back * (tm[5] < t < tm[6]); p[pelvis + '.move'] = (x, y - lo * (min(1, 4 * w) if lo > 0 else 1) + hop, z); limbs(p, t); f.lowest = min(f.lowest, W.low(p, bones))
        for i in range(len(W.arms)):
            q = np.array((1 if i == 0 else -1, 1, -1.)); lag = 0 if i == (0 if s > 0 else 1) else 2 * pace; u = max(0, t - lag); h = [(0, W.hand0[i]), *((a, np.array(x) * q) for a, x in zip(tm[1:], S['hand']))]; g = [(0, W.elbow0[i]), *((a, np.array(x, float) * q) for a, x in zip(tm[1:], S['elbow']))]
            for (a, x), (b, y), (_, e), (_, e2) in zip(h, h[1:], g, g[1:]):
                if u <= b: v = ease((u - a) / (b - a)); way, el = _slerp(x, y, v), _slerp(e, e2, v); break
            else: way, el = h[-1][1], g[-1][1]
            W.hand(p, i, way, el, 0)
        return p
    _known(rig, dict.fromkeys([pelvis, *between, chest, *up])); f.lowest = 0; f.length, f.hold, f.times = length, hold, [sum(hold[:i]) for i in range(len(hold))]; f.arch, f.reel, f.knees, f.sway, f.down, f.bounce, f.rest = tm[1:]; return f


from .casting import cast, CASTS                          # noqa: E402  spells, breath, spit, roars
