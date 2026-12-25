"""New movements for the player's body (players, townspeople, and everything they wear): the game's one human skeleton with named joints and the comforts of Rig.

    R = Player('weapon-m.bin', ref=28338)               # a bare man holding it: poses are solved on him. ref: the real weapon ours is held like
    p = R.pose(10169)                                    # a key of a real clip as a pose: start from it, add to it (`more`)
    R.grip(p, (-24, 118, -30), along=(0, .8, -.6), edge=(0, -.6, -.8), left=-36)       # right fist, where the shaft points, the left fist 36 below it
    R.stand(p, R.soles(R.pose(10169)))                   # the feet stay there (or step) whatever the hips do
    R.clip('special', 60, {0: p, ...}, hold=[...], ease='hold', priority=6); R.write('clips')

Read craft/player-motion.md first. `python kit/osrs.py player` prints the commands."""
import json, math
from collections import Counter
from functools import lru_cache
from pathlib import Path
import numpy as np
from .asset import game, read_clip
from .codec import animlib as A
from .model import Model
from .rig import Rig, STEP, euler, key, more, rot

BASE = 0                                                   # the frame base every person plays on: 245 groups, two complete sets of joints. We write the child-first set (turns local to the parent, as in Rig)
# joint: parent, origin group, turn group, translate group (or None), pivot labels, a label that shows how it turns in ANY real clip
TREE = dict(root=(None, 208, 209, 210, (29, 86), 41), torso=('root', 204, 206, None, (29,), 8), head=('torso', 200, 202, None, (3, 2), 1),
            shoulderR=('torso', 164, 166, 29, (21,), 20), elbowR=('shoulderR', 161, 163, None, (17,), 19), handR=('elbowR', 159, 160, None, (207, 27, 203), 27), heldR=('handR', 155, 156, 158, (27,), 50),
            shoulderL=('torso', 138, 140, 21, (25,), 26), elbowL=('shoulderL', 135, 137, None, (23,), 22), handL=('elbowL', 133, 134, None, (198, 204, 28), 28), heldL=('handL', 128, 129, 131, (28,), 161),
            hipR=('root', 182, 184, None, (42, 39), 34), kneeR=('hipR', 179, 181, None, (34, 31), 32), ankleR=('kneeR', 176, 178, None, (48,), 45),
            hipL=('root', 173, 175, None, (40, 39), 35), kneeL=('hipL', 170, 172, None, (35, 37), 38), ankleL=('kneeL', 167, 169, None, (47,), 46),
            cape=('torso', 193, 195, None, (10,), 11), cape2=('cape', 190, 192, None, (9,), 16), cape3=('cape2', 187, 189, None, (14,), 15), cape4=('cape3', 185, 186, None, (13,), 12))
REST = dict(cape=(0, 155, 9), cape2=(0, 120, 14), cape3=(0, 80, 17), cape4=(0, 40, 20))          # turning points a bare man has no vertex for: about where real capes have them
ARM = {'R': ('shoulderR', 'elbowR', 'handR'), 'L': ('shoulderL', 'elbowL', 'handL')}; LEG = {'R': ('hipR', 'kneeR', 'ankleR'), 'L': ('hipL', 'kneeL', 'ankleL')}
HEIGHT = 197                                               # of a bare man, soles to crown


def turns(frame, base, labels):
    """{label: its world turn (3x3, author space)} in a frame: every turn group that carries it, in order. Independent of the outfit."""
    M = {l: np.eye(3) for l in labels}
    for g, v in A.transforms(frame, base):
        if base['types'][g] == 2:
            R = rot(*(-STEP * x for x in v))
            for l in set(base['labels'][g]) & set(M): M[l] = R @ M[l]
    return M


def _bent(M, most):
    """A wrist turn that bends no more than `most` degrees from the forearm's line; twisting about that line is the forearm's own and is free."""
    b = M[:, 1]; a = math.degrees(math.acos(max(-1, min(1, b[1]))))
    if a <= most: return M
    v = np.array((b[2], 0., -b[0])); n = np.linalg.norm(v); v = v / n if n > 1e-6 else np.array((1., 0, 0)); K = np.array(((0, -v[2], v[1]), (v[2], 0, -v[0]), (-v[1], v[0], 0))); T = lambda d: np.eye(3) + math.sin(math.radians(d)) * K + (1 - math.cos(math.radians(d))) * K @ K
    return T(most) @ T(a).T @ M


class Player(Rig):
    def __init__(self, weapon=None, ref=None, sex='m', wear=None, name='player', figure=None):
        """weapon: a model file, a Model, an item id or None. ref: the real weapon it is held like (default: itself when an item). wear: {slot number: item id} to solve on another body than a bare one.
        figure: a townsperson instead (an NPC id, or the folder of a figure of ours): an idle, a stoop, a trade of their own."""
        super().__init__(name)
        from . import gear
        w = dict(wear or {}); self.sex = sex; ref = ref or (weapon if isinstance(weapon, int) else None)
        if weapon is not None: w[3] = weapon if isinstance(weapon, (int, Model)) else Model.load(weapon)
        if isinstance(w.get(3), Model): w[3] = (w[3], [k for k in gear.item(ref)['wear_positions'][1:] if k >= 0] if ref else [])
        if figure is not None:
            from .asset import Asset
            self.body, self.owner = game().body(figure) if isinstance(figure, int) else Asset(figure).body(), None
        else: self.body, self.owner = gear.figure(w, sex)
        V = gear.up(self.body.V); L = self.body.L
        for j, (up, _, _, _, piv, _) in TREE.items():
            on = np.isin(L, piv); self.joint(j, up, V[on].mean(0) if on.any() else REST.get(j, (0, 0, 0)))
        self.V, self.L = V, L; self.shaft = self.edge = None
        if ref: c, U = gear._axes(gear.up(gear.worn(ref, sex).V)); self.shaft, self.edge = U[:, 0], U[:, 1]          # toward the head, toward the edge, when the hand hangs at rest
        self.foot = {s: self._sole(s) for s in 'RL'}

    def _sole(self, s):
        on = np.isin(self.L, (45, 48, 32) if s == 'R' else (46, 47, 38)); P = self.V[on]; P = P[P[:, 1] < P[:, 1].min() + 4]; return P.mean(0)

    # ---- real clips as poses
    def pose(self, seq, k=0, held=True):
        """Key k of a real sequence (or of a compiled clip folder) as a pose of this rig. Turns are exact; where a real clip shifts a limb out of its joint, that shift is kept for the root and the shoulders and lost elsewhere (`loss`)."""
        c = _clip(seq if isinstance(seq, int) else str(seq)); f, b = c['frames'][k]
        if b is None: raise SystemExit(f'sequence {seq} is weighted: its bones are not these joints')
        T = turns(f, b, {t[5] for t in TREE.values()}); P = np.asarray(self.body.posed(f, b), float) * [1, -1, 1]; p = {}; at = lambda ls: P[np.isin(self.L, ls)].mean(0) if np.isin(self.L, ls).any() else None
        for j, (up, _, _, mv, piv, l) in TREE.items():
            if j.startswith('held') and not held: continue
            M = T[l]; A_ = T[TREE[up][5]] if up else np.eye(3); e = euler(A_.T @ M); p[j] = tuple(0. if abs(x) < 1e-6 else x for x in e)
            if j == 'root': o = np.array(self.J[j]['pivot'], float); r = at((41,)); r0 = self.V[self.L == 41].mean(0); p['root.move'] = tuple(r - (M @ (r0 - o) + o))
            elif mv and at(piv) is not None:
                q = np.array(at(piv)) - self.world(p, j)
                if np.linalg.norm(q) > 1.5: F = self.frame(p, up)[0]; p[j + '.move'] = tuple(F.T @ q)
        return p

    def keys(self, seq):
        """[(cycle, hold, pose)] of every key of a real clip."""
        c = _clip(seq if isinstance(seq, int) else str(seq)); t = 0; out = []
        for k, h in enumerate(c['lengths']): out.append((t, h, self.pose(seq, k))); t += h
        return out

    def loss(self, seq, k=0):
        """How far the pose puts what the real key moves (units): {joint: distance}."""
        c = _clip(seq); f, b = c['frames'][k]; P = np.asarray(self.body.posed(f, b), float) * [1, -1, 1]; p = self.pose(seq, k); out = {}
        for j, t in TREE.items():
            on = self.L == t[5]
            if on.any(): M, s = self.frame(p, j); out[j] = round(float(np.linalg.norm(self.V[on] @ M.T + s - P[on], axis=1).max()), 1)
        return out

    # ---- hands
    def fist(self, pose, s='R'): return self.world(pose, 'hand' + s)

    def grip(self, pose, at, along, edge=None, left=None, pole=None, poleL=None, under=None, bend=55., side=(0., 0., 0.)):
        """Hold the weapon in the world: the right fist at `at`, the shaft pointing `along` (toward the head), the blade's edge toward `edge` (None: as it was); left: where the left fist takes the shaft,
        in units from the right one (plus toward the head), None: the left arm is not touched; side: the left fist off the shaft by this much, for a ring or a guard. pole, poleL: where the elbows point
        (None: as they did). under: True: the right thumb toward the butt, as one holds what points down; None: whichever bends the wrist less. bend: the wrist's limit; what is left the weapon turns in the fist, as real ones do.
        Returns (reach right, reach left): over 1 the arm is too short; bring `at` nearer the chest or the chest nearer `at`."""
        a = np.array(along, float); a /= np.linalg.norm(a); s, e0 = self.shaft, self.edge; E = np.array(edge if edge is not None else self.frame(pose, 'heldR')[0] @ e0, float); E = E - a * (E @ a)
        if np.linalg.norm(E) < 1e-3: E = np.cross(a, (1., 0, 0))
        E /= np.linalg.norm(E); e = e0 - s * (e0 @ s); e /= np.linalg.norm(e); W = np.column_stack((a, E, np.cross(a, E))) @ np.column_stack((s, e, np.cross(s, e))).T
        r = self.reach(pose, ARM['R'], at, pole or self._pole(pose, 'R'), (0, 0, 0)); F = self.frame(pose, 'elbowR')[0]
        ways = [np.eye(3), 2 * np.outer(e, e) - np.eye(3)]; H = min(ways, key=lambda h: -(F.T @ W @ h.T)[1, 1]) if under is None else ways[bool(under)]; want = F.T @ W @ H.T; hand = _bent(want, bend); pose['handR'] = euler(hand); pose['heldR'] = euler(hand.T @ want @ H); pose['heldR.move'] = (0., 0., 0.)
        if left is None: return r, 0.
        q = np.array(at, float) + a * left + np.array(side, float); l = self.reach(pose, ARM['L'], q, poleL or self._pole(pose, 'L'), (0, 0, 0)); self.clasp(pose, a, bend); return r, l

    def clasp(self, pose, along, bend=55.):
        """Close the left hand round something that runs `along`: the hole of its fist laid on it, by the smaller of the two ways, no further than the wrist bends."""
        F = self.frame(pose, 'elbowL')[0]; a = F.T @ (np.array(along, float) / np.linalg.norm(along)); a = a if a[2] > 0 else -a; v = np.cross((0., 0, 1), a); c = a[2]; K = np.array(((0, -v[2], v[1]), (v[2], 0, -v[0]), (-v[1], v[0], 0)))
        pose['handL'] = euler(_bent(np.eye(3) + K + K @ K / (1 + c), bend)); return pose

    def unhold(self, pose, points, joint='heldR'):
        """Points (x, up, back) of a thing drawn where it is seen in this pose, carried back to where they must lie in the still model: draw the lamp in the posed fist, then unhold it and label it 50."""
        M, t = self.frame(pose, joint); return (np.asarray(points, float) - t) @ M

    def touch(self, pose, s, joint, point, along=None, pole=None):
        """A hand on the body: the fist `s` goes to `point` (as the still body has it) of what `joint` carries, wherever that is in this pose. A hand over the eyes, on the hip, on a wound. along: what the hole of the fist lies on."""
        M, t = self.frame(pose, joint); r = self.reach(pose, ARM[s], M @ np.array(point, float) + t, pole or self._pole(pose, s), (0, 0, 0))
        if along is not None and s == 'L': self.clasp(pose, along)
        return r

    def _pole(self, pose, s):
        """Where this elbow points now."""
        S, E, H = (self.world(pose, j) for j in ARM[s]); z = H - S; q = (E - S) - z * ((E - S) @ z) / (z @ z); return tuple(q) if np.linalg.norm(q) > 2 else self.elbow(pose, ARM[s])

    def off_shaft(self, pose):
        """(distance of the left fist's middle from the shaft's line, its place along it from the right fist)."""
        a = self.frame(pose, 'heldR')[0] @ self.shaft; d = self.fist(pose, 'L') - self.fist(pose, 'R'); return float(np.linalg.norm(d - a * (d @ a))), float(d @ a)

    # ---- feet
    def soles(self, pose):
        """{'R': (point, (pitch, yaw, roll) of the foot)}: where each sole is."""
        return {s: (self.world(pose, 'ankle' + s, self.foot[s]), euler(self.frame(pose, 'ankle' + s)[0])) for s in 'RL'}

    def stand(self, pose, soles, poles=None, tip=None):
        """Put the soles where `soles` says (from `soles(..)`, changed as you like) whatever the hips do. tip: {'R': degrees up on the toes}. Returns the worst reach: over 1 the hips are too high."""
        far = 0
        for s, (at, turn) in soles.items():
            ank = 'ankle' + s; M = rot(*turn)
            if tip and tip.get(s): M = M @ rot(-tip[s], 0, 0)
            C = np.array(self.J[ank]['pivot'], float); wrist = np.array(at, float) + M @ (C - self.foot[s]) + (0, .12 * (tip or {}).get(s, 0), 0)
            pole = (poles or {}).get(s) or tuple(rot(0, turn[1], 0) @ np.array((0., 0, -1.)))
            far = max(far, self.reach(pose, LEG[s], wrist, pole)); F = self.frame(pose, 'knee' + s)[0]; pose[ank] = euler(F.T @ M)
        return far

    def drape(self, pose, lift=0.):
        """The cape after the trunk is posed, as real specials have it: leaning back it falls free of the back; leaning forward it lies ON the back and only what is below the hip hangs. lift: degrees it flies up behind (a leap, a blow, one key late)."""
        w = euler(self.frame(pose, 'torso')[0])[0]; return more(pose, {'cape': (-1.2 * w - lift if w > 0 else -lift, 0, 0), 'cape2': (max(0., -.35 * w) - .3 * lift, 0, 0), 'cape3': (max(0., -.45 * w), 0, 0), 'cape4': (max(0., -.3 * w), 0, 0)})

    # ---- out
    def numbers(self): raise SystemExit('a player clip has no labels of its own: the mesh keeps the game\'s')

    def _skeleton(self, out, base_id):
        raw = game().c.file(1, BASE, 0); out.mkdir(parents=True, exist_ok=True); [f.unlink() for f in out.glob('base_*.dat')]; (out / f'base_{BASE}.dat').write_bytes(raw)
        J = {j: dict(parent=t[0], origin=t[1], pivot_labels=list(t[4]), own_labels=[], channels={'turn': dict(group=t[2], kind='turn'), **({'move': dict(group=t[3], kind='move')} if t[3] else {})}) for j, t in TREE.items()}
        (out / 'rig.json').write_text(json.dumps(dict(name=self.name, base_id=BASE, joints=J, labels={}), indent=1)); return []

    def write(self, out):
        """The clips, compiled on the game's own skeleton: they play on every outfit, and a server needs no new one."""
        for c in self.clips.values():
            lost = {k for p in c['keys'].values() for k, v in p.items() if k.endswith('.move') and not TREE[k[:-5]][3] and max(map(abs, v)) > .5}
            if lost: raise SystemExit(f'{sorted(lost)}: this skeleton cannot shift that joint; only root, shoulderR, shoulderL, heldR and heldL can')
            c['keys'] = {t: {k: v for k, v in p.items() if not k.endswith('.move') or TREE[k[:-5]][3]} for t, p in c['keys'].items()}
        super().write(out, base_id=BASE)


@lru_cache(maxsize=256)
def _clip(q): return read_clip(q if isinstance(q, int) else Path(q))


# ---- what real clips do
@lru_cache(maxsize=2)
def _man(sex='m'): return Player(28338, sex=sex)


def facts(seq, rig=None):
    """One clip in numbers, on a bare man (units: he is 197 tall; forward is plus here)."""
    R = rig or _man(); c = _clip(seq if isinstance(seq, int) else str(seq)); K = R.keys(seq); T = sum(c['lengths']); H = list(c['lengths']); P = [p for *_, p in K]; t = np.array([k[0] for k in K]); F = lambda a: np.array(a, float)
    head = F([R.frame(p, 'heldR')[0] @ R.shaft for p in P]); fr, fl = F([R.fist(p, 'R') for p in P]), F([R.fist(p, 'L') for p in P]); tip = fr + 60 * head; hip = F([R.world(p, 'root') for p in P]); chest = F([R.world(p, 'torso', (0, 145, 0)) for p in P]); crown = F([R.world(p, 'head', (0, 190, -8)) for p in P])
    S = {s: F([R.soles(p)[s][0] for p in P]) for s in 'RL'}; off = F([R.off_shaft(p) for p in P]); tq = F([euler(R.frame(p, 'torso')[0]) for p in P]); rq = F([euler(R.frame(p, 'root')[0]) for p in P]); unwrap = lambda a: np.degrees(np.unwrap(np.radians(a)))
    step = np.linalg.norm(np.diff(tip, axis=0), axis=1) if len(P) > 1 else np.zeros(1); step = np.maximum(step, np.linalg.norm(np.diff(fr, axis=0), axis=1)) if len(P) > 1 else step; k = int(step.argmax()); rng = lambda a: float(np.ptp(a)); two = off[:, 0] < 16; away = lambda a: float(np.linalg.norm(a - a[0], axis=1).max())
    b = c['frames'][0][1]; g = set().union(*(set(f['groups']) for f, _ in c['frames'])); low = min(S['R'][:, 1].min(), S['L'][:, 1].min()); air = float(np.minimum(S['R'][:, 1], S['L'][:, 1]).max() - S['R'][0, 1])
    return dict(cycles=T, keys=len(P), hold=float(np.median(H)), hold_blow=min(H[max(0, k - 1):k + 2]), hit=round(float(t[min(k + 1, len(t) - 1)] / max(T, 1)), 2), hit_at=int(t[min(k + 1, len(t) - 1)]), hold_hit=H[min(k + 1, len(H) - 1)], tip_step=round(float(step.max())), tip_path=round(float(step.sum())), one_key=round(float(step.max() / max(step.sum(), 1)), 2),
                hips=(round(rng(hip[:, 0])), round(rng(hip[:, 1])), round(rng(hip[:, 2]))), hips_low=round(float(hip[:, 1].min() - 110)), chest=round(away(chest)), crown=round(away(crown)), foot=round(max(away(S['R']), away(S['L']))), foot2=round(min(away(S['R']), away(S['L']))), air=round(air),
                yaw=round(rng(unwrap(tq[:, 1]))), pitch=(round(float(tq[:, 0].min())), round(float(tq[:, 0].max()))), hip_yaw=round(rng(unwrap(rq[:, 1]))), both=round(float(np.average(two, weights=H)), 2), slide=round(rng(off[two, 1])) if two.any() else None, off=round(float(np.median(off[two, 0]))) if two.any() else None,
                stance=(round(float(abs(S['R'][0, 0] - S['L'][0, 0]))), round(float(S['R'][0, 2] - S['L'][0, 2]))), shaft=tuple(round(float(x), 2) for x in head[0]), fist=tuple(round(float(x)) for x in fr[0]), fistL=tuple(round(float(x)) for x in fl[0]), old=min(g, default=0) < 128 and not any(160 <= x for x in g), scale=any(b['types'][x] == 3 for x in g), alpha=any(b['types'][x] == 5 for x in g), priority=c['seq'].get('priority', 5), moving=c['seq'].get('precedence'))


def study(seqs, rig=None, names=True):
    """Lines of numbers, and the middle half of them all."""
    n = game().names('seq'); keys = ('cycles', 'keys', 'hold', 'hit', 'hold_hit', 'tip_step', 'one_key', 'hips', 'hips_low', 'chest', 'crown', 'foot', 'foot2', 'air', 'yaw', 'pitch', 'hip_yaw', 'both', 'off', 'slide'); rows = []
    print('seq'.ljust(34) + ' '.join(k.rjust(9) for k in keys))
    for q in seqs:
        f = facts(q, rig); rows.append(f); print(f'{q} {n.get(q, "")[:27]}'.ljust(34) + ' '.join(str(f[k]).replace(' ', '').rjust(9) for k in keys))
    out = {}
    for k in keys:
        v = [r[k] for r in rows if r[k] is not None and not isinstance(r[k], tuple)]
        if v: out[k] = tuple(round(float(x), 2) for x in np.percentile(v, (25, 50, 75)))
    if len(rows) > 2: print('  middle half: ' + ', '.join(f'{k} {a:g}..{c:g} ({b:g})' for k, (a, b, c) in out.items()))
    return rows, out


def fit(folder, name='special', like=None, with_=()):
    """One clip of a weapon of ours on every outfit of gear.OUTFITS (and the gear folders `with_`), beside a real clip `like` on its own weapon: how far the left fist leaves the shaft where the pose means it to hold,
    how far the lowest foot goes under the floor or over it, how low the weapon goes. The turning points of an outfit are its own vertices, so every clip, real or ours, drifts a little from body to body."""
    from . import gear
    g = gear.Gear(folder); ref = next(iter(g.pieces.values())).get('donor'); like = like or {'special': 10173, 'stand': 10169, 'walk': 10170, 'run': 11170, 'attack': 10171}.get(name, 390); rows = {}
    for who, q, weapon, donor in (('OURS', g.anims[name], None, ref), ('real', like, 28338, 28338)):
        R = Player(g.models('m')[3][0] if weapon is None else weapon, donor); K = R.keys(q); hold = [k for k, (_, _, p) in enumerate(K) if R.off_shaft(p)[0] < 14]; c = _clip(q if isinstance(q, int) else str(q))
        outfits = dict(gear.OUTFITS); outfits.update({f'{Path(f).name} {sx}': ({k: v for k, v in gear.Gear(f).outfit(gear.Gear(f).models(sx)).items()}, sx) for f in with_ for sx in 'mf'})
        for o, (w, sx) in outfits.items():
            m, own = gear.figure({**w, 3: g.models(sx)[3] if weapon is None else weapon}, sx); L = m.L; F = m.F; fo = np.zeros(len(L), object); fo[F.ravel()] = np.repeat(own, 3); held = fo == 'weapon'; a0 = gear._axes(gear.up(gear.worn(donor, sx).V))[1][:, 0]
            V = gear.up(m.V); ax = [V[held][(V[held] @ a0).argmin()], V[held][(V[held] @ a0).argmax()]]; far = []; low = []; tip = []
            i0, i1 = (int(np.where(held)[0][(V[held] @ a0).argmin()]), int(np.where(held)[0][(V[held] @ a0).argmax()])); body = np.isin(L, (45, 46, 47, 48)) & ~held; rest = (np.array(R.J['handR']['pivot']) * 0 + V[(L == 27) & ~held].mean(0))
            for k, (f, b) in enumerate(c['frames']):
                P = m.posed(f, b).astype(float) * [1, -1, 1]; low.append(P[body][:, 1].min()); tip.append(P[held][:, 1].min())
                if k in hold: S_ = _rigid(V[held], P[held]); d = S_ @ a0; r = P[(L == 27) & ~held].mean(0); l = P[(L == 28) & ~held].mean(0) - r; far.append(float(np.linalg.norm(l - d * (l @ d))))
            rows[who, o] = (round(max(far), 1) if far else None, round(float(np.median(far)), 1) if far else None, round(min(low)), round(max(low)), round(min(tip)))
    print(f'{name}: ours, then the real {like}'); print('outfit'.ljust(18) + 'left fist off the shaft, worst (middle)   lowest foot point, least..most   weapon lowest')
    for o in dict.fromkeys(k[1] for k in rows): print(o.ljust(18) + '   |   '.join(f'{a} ({b})  {c}..{d}  {e}' for a, b, c, d, e in (rows[w, o] for w in ('OURS', 'real') if (w, o) in rows)))
    return rows


def _rigid(A_, B):
    """The turn that carries points A onto B."""
    U, _, Vt = np.linalg.svd((A_ - A_.mean(0)).T @ (B - B.mean(0))); D = np.diag((1, 1, np.sign(np.linalg.det(Vt.T @ U.T)))); return Vt.T @ D @ U.T


def main(argv):
    from .options import split
    a, opt = split(argv, ('with', 'like')); c = a[0] if a else 'help'
    if c == 'study': study([int(q) if q.isdigit() else q for q in a[1].split(',')])
    elif c == 'fit': fit(a[1], a[2] if len(a) > 2 else 'special', int(opt['like']) if 'like' in opt else None, opt['with'].split(',') if 'with' in opt else ())
    elif c == 'joints':
        R = _man()
        for j, t in TREE.items(): print(f'{j:10s} parent {str(t[0]):10s} at {tuple(round(float(x)) for x in R.J[j]["pivot"])}  pivot labels {t[4]}  {"turns and shifts" if t[3] else "turns"}')
    else: print(HELP)
    return 0


HELP = """player joints                                   the joints of the human skeleton and where they turn
player study SEQ,FOLDER,..                      clips in numbers: length, keys, how far hips, chest, feet and weapon go (find them: osrs.py find TEXT seq)
player fit FOLDER CLIP [--with GEAR,..] [--like SEQ]      a clip of ours on bare, plate, robe and cape, both sexes, beside a real one: does the left hand hold, do the feet stand
gear motion FOLDER CLIP [--views front34,side,rear34] [--on outfits --with GEAR,..] [--at 0,20,..] [--still] [--zoom 3]      strips and films beside the peers' own clip"""
