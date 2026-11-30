"""rig_motion.py: an EXPRESSIVE motion layer for weighted humanoid bosses, on top of research-rig3/rig_pose3.py
(read only: imported, never edited). Every authoring default below is UNTESTED (no owner verdict); the numbers come
from data/humanoid-table.txt (study_humanoid.py on Sol 12821, Akkha 11789, Vardorvis 12223, Branda 12596 and Kaelith v2).

TWO LAYERS
1. Curves and timing (plain Python + numpy, importable outside Blender):
     smoothstep / smootherstep / ease(u, 'in'|'out'|'inout', p)   hermite(p0, p1, m0, m1, u)
     Track(keys, loop=None, mode='mono'|'cr'|'flat')  keyed scalar OR vector curve, cubic Hermite between keys:
         'mono' = Fritsch-Carlson monotone tangents (no overshoot you did not key), 'cr' = Catmull-Rom (smooth through
         every key: curved arcs), 'flat' = zero tangents (ease in and out of every key). A key may carry its own mode:
         (t, v, 'flat'). loop=L wraps (periodic tangents). track.at(t) for any real t (fractional lags are exact).
     anticipate_snap_settle(t, ...)   the beat profile of a hit as one 0..1 progress curve (see its docstring)
     spring(drive, freq_hz, zeta, loop=True)   damped follower of a sampled signal (secondary motion), 20 ms cycles;
         a loop is integrated over several periods and the last one kept, so it wraps without a seam
     lag(x, cycles, loop)   fractional delay;  loop_check(curve)   seam step / median step and the velocity jump
     ground_speed(scale)   model units a cycle the NPC's walk moves the ground: 4.27 x 128 / scale
     Every sequence is sampled on EXACT integer cycles 0..L (one key a cycle, step=1): no integer-step stutter, no
     holds you did not author.
2. Blender (needs bpy; uses rig_pose3):
     Motion(rig, H, name, length, loop=..., scale=...)   an rig_pose3.Anim3 that bakes EVERY cycle from drive
         functions, with: turns sorted parents-first; two-bone ARM IK whose hand targets live in the CHEST's frame
         (so the body's twist carries the weapon); AIM of a held prop (its shaft along a direction, its 'edge' side
         toward another: the blade leads the cut); floor clamp of props; prop DROP (release, fall, strike, bounce,
         lie); timed IK foot release with no pop (the leg keeps its last solved shape); loop seam report.
     humanoid_walk / humanoid_idle / humanoid_attack / humanoid_death   whole sequences (docstrings below)
     guard_pose(...)   the shared start / end pose of stand, attacks and death.

Axes (rig_pose): x = the boss's right, y = BACK, z = up, game units. Turns are about the armature's axes through the
bone's joint: +X leans an upright part's top FORWARD; +Z turns its front toward +x (the boss's right); +Y leans the
top toward +x. Blender frame = client cycle (20 ms).
"""
import sys, math, pathlib
import numpy as np
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
RIG3 = HERE.parent / 'research-rig3'
if str(RIG3) not in sys.path: sys.path.insert(0, str(RIG3))
CYCLE = 0.02


# =============================================================================================== curves (no bpy)
def clamp01(u): return 0.0 if u <= 0 else 1.0 if u >= 1 else float(u)
def smoothstep(u): u = clamp01(u); return u * u * (3 - 2 * u)
def smootherstep(u): u = clamp01(u); return u * u * u * (u * (6 * u - 15) + 10)


def ease(u, kind='inout', p=2.0):
    u = clamp01(u)
    if kind == 'in': return u ** p
    if kind == 'out': return 1 - (1 - u) ** p
    if kind == 'linear': return u
    return 0.5 * (2 * u) ** p if u < 0.5 else 1 - 0.5 * (2 * (1 - u)) ** p


def hermite(p0, p1, m0, m1, u):
    u2 = u * u; u3 = u2 * u
    return (2 * u3 - 3 * u2 + 1) * p0 + (u3 - 2 * u2 + u) * m0 + (-2 * u3 + 3 * u2) * p1 + (u3 - u2) * m1


class Track:
    """keys: [(t, v)] or [(t, v, mode)]; v a number or a vector. Tangents (per unit t) by `mode` (default for the track,
    overridable per key). loop=L: periodic over L (a key at t=0 is repeated at L)."""
    def __init__(self, keys, loop=None, mode='mono'):
        ks = sorted(keys, key=lambda k: k[0])
        self.loop = loop; self.mode = mode
        self.t = np.array([float(k[0]) for k in ks]); self.v = [np.atleast_1d(np.asarray(k[1], float)) for k in ks]
        self.km = [k[2] if len(k) > 2 else mode for k in ks]
        self.scalar = np.ndim(ks[0][1]) == 0
        if loop is not None:
            if self.t[0] != 0: raise ValueError('a looping track needs a key at t=0')
            if abs(self.t[-1] - loop) < 1e-9: self.t = self.t[:-1]; self.v = self.v[:-1]; self.km = self.km[:-1]
        self._tangents()
    def _nb(self, i):
        n = len(self.t)
        if self.loop is None:
            return (self.t[i - 1], self.v[i - 1]) if i > 0 else None, (self.t[i + 1], self.v[i + 1]) if i < n - 1 else None
        p = (self.t[i - 1] - (self.loop if i == 0 else 0), self.v[i - 1]); q = (self.t[(i + 1) % n] + (self.loop if i == n - 1 else 0), self.v[(i + 1) % n])
        return p, q
    def _tangents(self):
        n = len(self.t); self.m = []
        for i in range(n):
            p, q = self._nb(i); mode = self.km[i]; v = self.v[i]
            if mode == 'flat' or (p is None and q is None): self.m.append(np.zeros_like(v)); continue
            if isinstance(mode, (int, float, np.ndarray, list, tuple)) and not isinstance(mode, str):
                self.m.append(np.atleast_1d(np.asarray(mode, float)) * np.ones_like(v)); continue
            if p is None: d = (q[1] - v) / (q[0] - self.t[i]); self.m.append(d if mode == 'cr' else np.zeros_like(v) if mode == 'mono' else d); continue
            if q is None: d = (v - p[1]) / (self.t[i] - p[0]); self.m.append(d if mode == 'cr' else np.zeros_like(v) if mode == 'mono' else d); continue
            d0 = (v - p[1]) / (self.t[i] - p[0]); d1 = (q[1] - v) / (q[0] - self.t[i])
            if mode == 'cr':
                self.m.append((q[1] - p[1]) / (q[0] - p[0]))
            else:                                                   # Fritsch-Carlson: 0 at a turning point, harmonic mean otherwise
                m = np.where(d0 * d1 <= 0, 0.0, 2 * d0 * d1 / np.where(np.abs(d0 + d1) < 1e-12, 1e-12, d0 + d1))
                self.m.append(m)
    def at(self, t):
        t = float(t); n = len(self.t)
        if self.loop is not None:
            t = t % self.loop
            if n == 1: return self._out(self.v[0])
            i = int(np.searchsorted(self.t, t, side='right')) - 1
            if i < 0: i = n - 1; t0 = self.t[-1] - self.loop
            else: t0 = self.t[i]
            j = (i + 1) % n; t1 = self.t[j] + (self.loop if j <= i else 0)
        else:
            if t <= self.t[0]: return self._out(self.v[0])
            if t >= self.t[-1]: return self._out(self.v[-1])
            i = int(np.searchsorted(self.t, t, side='right')) - 1; j = i + 1; t0, t1 = self.t[i], self.t[j]
        h = t1 - t0; u = (t - t0) / h
        return self._out(hermite(self.v[i], self.v[j], self.m[i] * h, self.m[j] * h, u))
    def _out(self, v): return float(v[0]) if self.scalar else np.array(v)
    __call__ = at


def anticipate_snap_settle(t, start=0, coil=12, hold=18, snap=23, settle=32, end=60, antic=-0.18, overshoot=0.10, creep=0.04, rebound=0.35):
    """The progress (0 = rest, 1 = the blow landed) of a hit, one curve through its beats:
        start..coil   slow-in ANTICIPATION backward to `antic` (ease in-out)
        coil..hold    held tension that still CREEPS a further `creep` (never a frozen frame)
        hold..snap    the SNAP: accelerating (ease-in, p 2.4) through 0 to 1 + overshoot (most travel in the last cycles)
        snap..settle  OVERSHOOT settles back to 1 with one damped rebound of `rebound` x overshoot
        settle..end   recovery to 0 (ease in-out)
    Measured on real attacks (study_humanoid.py): tip onset 25-62 % of the length, the snap 3-12 cycles at >= half the
    peak tip speed (median 6; Kaelith v2: 3), anticipation tip speed ~0.03-0.25 of the peak. UNTESTED as a rule."""
    if t <= start: return 0.0
    if t <= coil: return antic * ease((t - start) / (coil - start), 'inout', 2)
    if t <= hold: return antic * (1 + creep * ease((t - coil) / max(hold - coil, 1e-9), 'inout'))
    a0 = antic * (1 + creep)
    if t <= snap: return a0 + (1 + overshoot - a0) * ease((t - hold) / (snap - hold), 'in', 2.4)
    if t <= settle:
        u = (t - snap) / (settle - snap)
        # from 1 + overshoot back to 1 through one damped rebound below 1 (its depth grows with `rebound`)
        return 1 + overshoot * (1 - u) * math.exp(-1.5 * u) * math.cos(math.pi * u * (1 + 2 * rebound))
    if t <= end: return 1 - ease((t - settle) / (end - settle), 'inout', 2)
    return 0.0


def spring(drive, freq_hz=2.0, zeta=0.45, loop=True, gain=1.0, sub=8):
    """damped second-order follower of `drive` (a sampled array, one value a cycle). freq_hz = natural frequency,
    zeta = damping ratio (< 1 overshoots: cloth, a heavy weapon head). Returns the follower's DISPLACEMENT FROM the
    drive's static response (x - drive) * gain: add it to the driven channel as the lag / swing it adds."""
    d = np.asarray(drive, float); n = len(d); w = 2 * math.pi * freq_hz; dt = CYCLE / sub
    reps = 6 if loop else 1
    x = d[0]; v = 0.0; out = np.zeros(n)
    for r in range(reps):
        for k in range(n):
            tgt0 = d[k]; tgt1 = d[(k + 1) % n] if loop else d[min(k + 1, n - 1)]
            if r == reps - 1: out[k] = x
            for s in range(sub):
                tgt = tgt0 + (tgt1 - tgt0) * s / sub
                a = w * w * (tgt - x) - 2 * zeta * w * v; v += a * dt; x += v * dt
    return (out - d) * gain


def lag(x, cycles, loop=True):
    x = np.asarray(x, float); n = len(x); t = np.arange(n) - cycles
    if loop: return np.interp(t % n, np.arange(n + 1), np.r_[x, x[:1]])
    return np.interp(np.clip(t, 0, n - 1), np.arange(n), x)


def loop_check(curve):
    """curve: (L+1, ...) samples at cycles 0..L of a loop (L == 0 repeated). Seam step (L-1 -> 0) / median step, and
    the jump in velocity across the seam relative to the median step (0 = smooth)."""
    c = np.asarray(curve, float).reshape(len(curve), -1); L = len(c) - 1
    st = np.linalg.norm(np.diff(c[:L + 1], axis=0), axis=1); med = float(np.median(st[st > 1e-12])) if (st > 1e-12).any() else 1e-12
    seam = float(np.linalg.norm(c[0] - c[L - 1])); dup = float(np.linalg.norm(c[L] - c[0]))
    v_in = c[0] - c[L - 1]; v_out = c[1] - c[0]
    return dict(seam_ratio=seam / med, end_equals_start=dup, vel_jump=float(np.linalg.norm(v_out - v_in) / med))


def ground_speed(scale=128): return 4.27 * 128.0 / scale


def phase_key_loop(pairs, L, mode='cr'):
    """a looping Track from (phase 0..1, value) pairs"""
    return Track([(p * L, v) for p, v in pairs], loop=L, mode=mode)


def unit(v):
    v = np.asarray(v, float); n = np.linalg.norm(v); return v / n if n > 1e-12 else v


# =============================================================================================== foot paths
class Foot:
    """A walking foot's path WITH heel-strike / toe-off roll, as a rig_pose3 plant path + keep-roll function.
    u = phase in the loop (0 = this foot's heel contact).  Stance [0, duty): the ankle slides back at exactly the ground
    speed (planted); the first `flat` share of the stance the toe comes down from `heel_strike` deg (toe up); from
    `heel_off` the heel lifts about the ball of the foot to `toe_off` deg (the ankle rises and moves forward as the
    real foot pivots). Swing: toe-off -> next contact, forward on a smootherstep, lift peaking at `lift_peak` of the
    swing, the toe dorsiflexes early for clearance and ends toe-up for the next heel strike.
    ball = (distance ankle -> ball of the foot along the floor, ankle height above the floor), game units."""
    def __init__(self, length, step, lift, duty=0.6, phase=0.0, heel_strike=18.0, toe_off=26.0, flat=0.16, heel_off=0.68,
                 sole=None, lift_peak=0.38, out=(0.0, 0.0)):
        self.L, self.S, self.lift, self.duty, self.phase = length, step, lift, duty, phase
        self.hs, self.to, self.flat, self.ho, self.lp, self.out = heel_strike, toe_off, flat, heel_off, lift_peak, out
        # sole = [(y, z)] of the foot's vertices relative to the ankle at rest (game units, y back): the foot then turns
        # about its LOWEST point (the heel at heel strike, the ball at toe-off) instead of the ankle: the ankle is raised
        # by the depth the rolled foot would sink. Without it: a heel 20 back and 16 down, a ball 24 forward and 16 down.
        self.sole = np.asarray(sole if sole is not None else [(20.0, -16.0), (-24.0, -16.0), (0.0, -18.0)], float)
        self.y_end, self.z_end = 0.0, self._raise(-self.to)
    def _raise(self, toe_up):
        th = math.radians(toe_up); y, z = self.sole[:, 0], self.sole[:, 1]
        return max(0.0, float(z.min() - (-y * math.sin(th) + z * math.cos(th)).min()))   # never below the stance height (the planted ankle stays put)
    def state(self, t):
        u = ((t / self.L) + self.phase) % 1.0; S = self.S
        if u < self.duty:
            s = u / self.duty; y = -S / 2 + S * s; z = 0.0; roll = 0.0
            if s < self.flat: roll = self.hs * (1 - smoothstep(s / self.flat))
            if s > self.ho:
                k = smoothstep((s - self.ho) / (1 - self.ho)); roll = -self.to * k
            return y, z + self._raise(roll), roll, (-roll if roll < 0 else 0.0)
        v = (u - self.duty) / (1 - self.duty)
        y0 = S / 2 + self.y_end; y1 = -S / 2
        y = y0 + (y1 - y0) * smootherstep(v)
        lift = self.lift * (math.sin(math.pi * min(1.0, v / (2 * self.lp))) if v < self.lp else math.sin(math.pi * (0.5 + 0.5 * (v - self.lp) / (1 - self.lp))))
        roll = -self.to + (self.to + self.hs) * smoothstep(v / 0.85)
        z = lift + self._raise(roll)
        return y, z, roll, (self.to * (1 - smoothstep(v / 0.25)))
    def path(self, t):
        y, z, _, _ = self.state(t); return (self.out[0], y + self.out[1], z)
    def roll(self, t): return self.state(t)[2]            # toe up +
    def toe(self, t): return self.state(t)[3]             # toe bend (toe stays on the floor at toe-off)


# =============================================================================================== Blender layer
try:
    import bpy
    from mathutils import Matrix, Vector, Quaternion
    import rig_pose3 as P3
    import rig_blender as RB
    RM = RB.RM
    BLENDER = True
except ImportError:                                          # curves only
    BLENDER = False

if BLENDER:
    U = RM.UNIT
    load, save = P3.load, P3.save
    Humanoid = P3.Humanoid

    def figure_height(rig):
        zs = [ (ob.matrix_world @ v.co).z for ob in RB.mesh_objects() for v in ob.data.vertices]
        return max(zs) * U if zs else 330.0

    class Motion(P3.Anim3):
        """rig_pose3.Anim3 baked on EVERY cycle from drive functions + chest-frame arm IK, prop aim / drop / floor clamp,
        timed foot release. drive(fn): fn(t) -> turn list (rig_pose turns); arm(side, fn): fn(t) -> dict(pos, aim, edge,
        pole) in the CHEST's stance frame (pos = offset of the hand from its stance position, game units)."""
        def __init__(self, rig, H, name, length, loop=False, scale=128, stance=None, height=None):
            super().__init__(rig, name, length, stance, step=1)
            self.H, self.loop, self.scale = H, bool(loop), scale
            self.height = height or figure_height(rig)
            self.arms = {}; self.drops = []; self.hooks = []; self.floor_props = []; self.releases = {}
            self.depth = {}
            for pb in rig.pose.bones:
                d, q = 0, pb
                while q.parent is not None: q = q.parent; d += 1
                self.depth[pb.name] = d
            self.bind = {b.name: b.matrix_local.copy() for b in rig.data.bones}
            self.keep_scale = False; self.pole_guard = True; self._exp = None
            self.stats = dict(arm_gap=0.0, arm_reach=0.0, leg_reach=0.0, clamps=0, clamp_deg=0.0, pole_nudges=0, pole_worst_after=0.0)
            self._propv = {}
            self.edge_bind = {}
        # ------------------------------------------------------------------ authoring
        def drive(self, fn): self.layers.append(fn); return fn
        def arm(self, side, fn, prop=None, edge_bind=(0, 0, 1)):
            prop = prop or (self.H.weapon if side == 'R' else self.H.shield)
            self.arms[side] = dict(fn=fn, prop=prop); self.edge_bind[prop] = Vector(edge_bind).normalized()
        def drop(self, bone, t0, t1, where, yaw=0.0, flip=False, bounce=4.0, spin=0.0):
            """release `bone` (and what it carries) at t0; it falls under gravity and lies flat on the floor at t1 with its
            shaft along `yaw` degrees (0 = forward, + toward the boss's right), at `where` = (x, y) game units; then one
            bounce of `bounce` units."""
            self.drops.append(dict(bone=bone, t0=t0, t1=t1, where=where, yaw=yaw, flip=flip, bounce=bounce, M0=None, spin=spin))
        def floor_clamp(self, bone, margin=1.0): self.floor_props.append((bone, margin))
        def release(self, foot, at):
            """the planted foot `foot` stops being solved at cycle `at`; from then the leg keeps the shape it had (no pop)
            and follows the pelvis; drive turns on its thigh / shin / foot are added on top."""
            self.releases[foot] = dict(at=at, basis=None)
        # ------------------------------------------------------------------ internals
        def prop_verts(self, bone):
            if bone not in self._propv:
                vs = []
                for ob in RB.mesh_objects():
                    g = ob.vertex_groups.get(bone)
                    if g is None: continue
                    inv = self.bind[bone].inverted()
                    for v in ob.data.vertices:
                        for ge in v.groups:
                            if ge.group == g.index and ge.weight > 0.5: vs.append(inv @ (ob.matrix_world @ v.co))
                self._propv[bone] = vs
            return self._propv[bone]
        def prop_points(self, bone, M=None):
            M = M if M is not None else self.rig.pose.bones[bone].matrix
            return [M @ v for v in self.prop_verts(bone)]
        def _turn_axis(self, pb, ax, deg):
            P = pb.matrix.copy()
            if ax == 'MOVE': pb.matrix = Matrix.Translation(Vector(deg) / U) @ P
            else:
                axis = {'X': Vector((1, 0, 0)), 'Y': Vector((0, 1, 0)), 'Z': Vector((0, 0, 1))}[ax]
                piv = P.translation.copy(); pb.matrix = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-piv) @ P
            bpy.context.view_layer.update()
        def _apply(self, turns, base=None):
            turns = sorted(self._flat(turns), key=lambda x: self.depth.get(x[0] if isinstance(x[0], str) else self.bone(x[0]).name, 0))
            t = self._t
            act_plants = self.plants
            if t is not None and self.releases:                       # released feet: drop their plant after `at`
                keep = []
                for p in self.plants:
                    r = self.releases.get(p['foot'])
                    if r is None or t < r['at']: keep.append(p)
                self.plants = keep
            g_before = self.ik_gap; self.ik_gap = 0.0; a_before = self.stats['arm_gap']; self.stats['arm_gap'] = 0.0
            try: touched = super()._apply(turns, base)
            finally: self.plants = act_plants
            if t is None: return touched
            for foot, r in self.releases.items():
                if t < r['at']: continue
                p = next(q for q in act_plants if q['foot'] == foot)
                bones = [p['thigh'], p['shin'], foot]
                if r['basis'] is None: r['basis'] = {b: self._last_basis[b].copy() for b in bones}
                for b in bones: self.rig.pose.bones[b].matrix_basis = r['basis'][b].copy()
                bpy.context.view_layer.update()
                for b, ax, v in turns:
                    if self.bone(b).name in bones: self._turn_axis(self.bone(b), ax, v)
            for side, a in self.arms.items(): self._arm(side, a, t)
            for d in self.drops: self._drop(d, t)
            for bone, margin in self.floor_props: self._clamp(bone, margin)
            for h in self.hooks: h(self, t)
            if self.pole_guard: self._pole_guard(t)
            self.gap_curve[int(t)] = (self.ik_gap, self.stats['arm_gap'])
            self.ik_gap = max(self.ik_gap, g_before); self.stats['arm_gap'] = max(self.stats['arm_gap'], a_before)
            self._last_basis = {pb.name: pb.matrix_basis.copy() for pb in self.rig.pose.bones}
            return touched
        def _pole_guard(self, t, tol=5e-4):                    # float32 IK noise is ~1e-5..1e-4: leave it; the pole is ~1e-3..1e-2
            """The keyframe format stores a bone's local turn as three angles; within ~0.3 deg of x = +-90 deg (the pole) the
            client folds z into y and the exported pose is off by up to ~1e-2 (rig_export's 'decompose_residual'). Decompose
            this cycle's pose exactly as rig_export does; a bone at the pole is turned by under a degree (about its own
            parent-frame x, then y) until it is clear. Counted in stats['pole_nudges']."""
            if self._exp is None:
                base, sk, A, names, _ = RB.export_base(self.rig); self._exp = (sk, np.linalg.inv(A), names)
            sk, Ai, names = self._exp
            def resid():
                P = np.array([[np.array(self.rig.pose.bones[n].matrix) for n in names]])
                K = RM.from_blender_pose(P, Ai); Lc = sk.locals_from_globals(K @ sk.rest); return RM.decompose(Lc)[3][0]
            r = resid()
            for i in np.nonzero(r > tol)[0]:
                pb = self.rig.pose.bones[names[i]]; M0 = pb.matrix.copy(); best = (r[i], None)
                ax0 = pb.parent.matrix.to_3x3().normalized() if pb.parent else Matrix.Identity(3)
                for k in (0, 2, 1):
                    for deg in (0.4, -0.4, 0.8, -0.8):
                        ax = ax0 @ Vector([1.0 if j == k else 0.0 for j in range(3)]); piv = M0.translation.copy()
                        pb.matrix = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(deg), 4, ax) @ Matrix.Translation(-piv) @ M0
                        bpy.context.view_layer.update(); rr = resid()[i]
                        if rr < best[0]: best = (rr, pb.matrix.copy())
                        if rr <= tol: break
                    if best[0] <= tol: break
                pb.matrix = best[1] if best[1] is not None else M0; bpy.context.view_layer.update()
                self.stats['pole_nudges'] += 1; self.stats['pole_worst_after'] = max(self.stats['pole_worst_after'], float(best[0]))
        def _chest_delta(self):
            c = self.rig.pose.bones[self.H.chest]; return c.matrix @ self.stance_mat[self.H.chest].inverted()
        def _arm(self, side, a, t):
            spec = a['fn'](t)
            if spec is None: return
            H = self.H; hand = self.rig.pose.bones[getattr(H, f'hand_{side}')]; fore = hand.parent; upper = fore.parent
            D = self._chest_delta(); D3 = D.to_3x3()
            if spec.get('pos') is not None:
                tgt = D @ (self.stance_mat[hand.name].translation + Vector(spec['pos']) / U)
                pole = D3 @ Vector(spec.get('pole') or ((0.45 if side == 'R' else -0.45), 0.8, -0.35))
                h = upper.matrix.translation.copy(); k = fore.matrix.translation.copy(); e = hand.matrix.translation.copy()
                A = (k - h).length; Bl = (e - k).length; dv = tgt - h; d = min(max(dv.length, abs(A - Bl) + 1e-5), A + Bl - 1e-5)
                self.stats['arm_reach'] = max(self.stats['arm_reach'], dv.length / (A + Bl))
                dirv = dv.normalized(); pl = pole - dirv * pole.dot(dirv); pl = pl.normalized() if pl.length > 1e-6 else Vector((0, 1, 0))
                ca = max(-1.0, min(1.0, (A * A + d * d - Bl * Bl) / (2 * A * d))); K = h + (dirv * ca + pl * math.sqrt(1 - ca * ca)) * A
                self._rot(upper, h, k - h, K - h); k2 = fore.matrix.translation.copy(); e2 = hand.matrix.translation.copy()
                self._rot(fore, k2, e2 - k2, tgt - k2)
                self.stats['arm_gap'] = max(self.stats['arm_gap'], (hand.matrix.translation - tgt).length * U)
            if spec.get('aim') is not None:
                prop = self.rig.pose.bones[a['prop']]; R0 = prop.matrix.to_3x3().normalized()
                ax_now = (R0 @ Vector((0, 1, 0))).normalized(); dw = (D3 @ Vector(spec['aim'])).normalized()
                R1 = ax_now.rotation_difference(dw).to_matrix()
                R = R1
                if spec.get('edge') is not None:
                    el = self.bind[a['prop']].to_3x3().normalized().inverted() @ self.edge_bind[a['prop']]
                    e_now = (R1 @ (R0 @ el)); e_t = D3 @ Vector(spec['edge'])
                    e_now = (e_now - dw * e_now.dot(dw)); e_t = (e_t - dw * e_t.dot(dw))
                    if e_now.length > 1e-6 and e_t.length > 1e-6:
                        e_now.normalize(); e_t.normalize()
                        ang = math.atan2(dw.dot(e_now.cross(e_t)), e_now.dot(e_t)); R = Matrix.Rotation(ang, 3, dw) @ R1
                hp = hand.matrix.translation.copy()
                hand.matrix = Matrix.Translation(hp) @ R.to_4x4() @ Matrix.Translation(-hp) @ hand.matrix; bpy.context.view_layer.update()
        def _rot(self, pb, piv, v1, v2):
            if v1.length < 1e-9 or v2.length < 1e-9: return
            R = v1.rotation_difference(v2).to_matrix().to_4x4()
            pb.matrix = Matrix.Translation(piv) @ R @ Matrix.Translation(-piv) @ pb.matrix; bpy.context.view_layer.update()
        def _clamp(self, bone, margin):
            pb = self.rig.pose.bones[bone]; low = min(p.z for p in self.prop_points(bone)) * U
            if low >= margin: return
            # turn the carrying hand about its joint, around the horizontal axis across the shaft, until the prop clears
            hand = pb.parent; piv = hand.matrix.translation.copy(); ax = (pb.matrix.to_3x3() @ Vector((0, 1, 0))).cross(Vector((0, 0, 1)))
            if ax.length < 1e-6: return
            ax.normalize(); M0 = hand.matrix.copy()
            def low_at(deg):
                hand.matrix = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(deg), 4, ax) @ Matrix.Translation(-piv) @ M0
                bpy.context.view_layer.update(); return min(p.z for p in self.prop_points(bone)) * U
            sgn = 1.0 if low_at(2.0) > low else -1.0
            lo, hi = 0.0, 75.0
            if low_at(sgn * hi) < margin: deg = hi
            else:
                for _ in range(18):
                    mid = (lo + hi) / 2
                    if low_at(sgn * mid) < margin: lo = mid
                    else: hi = mid
                deg = hi
            low_at(sgn * deg); self.stats['clamps'] += 1; self.stats['clamp_deg'] = max(self.stats['clamp_deg'], deg)
        def _drop(self, d, t):
            pb = self.rig.pose.bones[d['bone']]
            if t < d['t0']: return
            if d['M0'] is None: d['M0'] = pb.matrix.copy()
            if 'M1' not in d:
                yaw = math.radians(d['yaw']); ax = Vector((math.sin(yaw), -math.cos(yaw), 0)).normalized()
                ed = Vector((0, 0, 1)).cross(ax).normalized() * (-1 if d['flip'] else 1)        # edge flat, sideways
                xa = ax.cross(ed).normalized()
                R = Matrix((xa, ax, ed)).transposed()
                low = min((R @ v).z for v in self.prop_verts(d['bone']))
                pos = Vector((d['where'][0] / U, d['where'][1] / U, -low + 0.6 / U))
                d['M1'] = Matrix.Translation(pos) @ R.to_4x4()
            M0, M1 = d['M0'], d['M1']
            s = min(1.0, (t - d['t0']) / max(d['t1'] - d['t0'], 1e-9))
            p0, q0, _ = M0.decompose(); p1, q1, _ = M1.decompose()
            ph = p0.lerp(p1, smoothstep(s)); z = p0.z + (p1.z - p0.z) * s * s                    # gravity: falls faster and faster
            q = q0.slerp(q1, s ** 1.6)
            if t > d['t1'] and d['bounce']:
                k = (t - d['t1']) / 6.0
                if k < 1: z += d['bounce'] / U * math.sin(math.pi * k) * (1 - k)
            M = Matrix.Translation(Vector((ph.x, ph.y, z))) @ q.to_matrix().to_4x4()
            low = min((M @ v).z for v in self.prop_verts(d['bone']))
            if low < 0.4 / U: M = Matrix.Translation(Vector((0, 0, 0.4 / U - low))) @ M               # never through the floor while it turns
            pb.matrix = M; bpy.context.view_layer.update()
        # ------------------------------------------------------------------ bake
        def build(self, interpolation='LINEAR'):
            L = self.length; times = list(range(L + 1)); n = len(self.pbs)
            loc = np.zeros((len(times), n, 3)); quat = np.zeros((len(times), n, 4)); sc = np.ones((len(times), n, 3))
            if self.rig.animation_data: self.rig.animation_data.action = None
            self._last_basis = {pb.name: pb.matrix_basis.copy() for pb in self.rig.pose.bones}
            self.gap_curve = {}
            heads = np.zeros((len(times), n, 3))
            for k, t in enumerate(times):
                self._t = (t % L) if self.loop else t
                turns = []
                for fn in self.layers: turns += list(fn(self._t))
                self._apply(turns, base=self.stance)
                for i, pb in enumerate(self.pbs):
                    l, q, s = pb.matrix_basis.decompose(); q.normalize(); loc[k, i] = l; quat[k, i] = (q.w, q.x, q.y, q.z)
                    if self.keep_scale: sc[k, i] = s                # default: exactly 1 (IK float32 drift is not authored scale: it shows as export residual)
                    heads[k, i] = np.array(pb.matrix.translation) * U
            self._t = None
            if self.name in bpy.data.actions: bpy.data.actions.remove(bpy.data.actions[self.name])
            act, bag = RB.write_action(self.rig, self.name, times, loc, quat, sc, self.form.names, 'LINEAR')
            act['osrs_length'] = L; act['osrs_step'] = 1; act.use_frame_range = True; act.frame_start = 0; act.frame_end = L
            self.action = act; self.heads = heads
            # reports
            speed = np.linalg.norm(np.diff(heads, axis=0), axis=-1).mean(1)
            self.report = dict(name=self.name, cycles=L, keys=len(times), loop=self.loop, leg_ik_gap=self.ik_gap, **self.stats,
                               mean_joint_speed=float(speed.mean()), peak_joint_speed=float(speed.max()), peak_cycle=int(speed.argmax()))
            if self.loop: self.report['seam'] = loop_check(heads.reshape(len(times), -1))
            bad = {t: (round(g[0], 1), round(g[1], 1)) for t, g in sorted(self.gap_curve.items()) if g[0] > 1.0 or g[1] > 1.0}
            self.report['gap_cycles'] = bad
            if bad: print(f'  {self.name}: cycles with an IK gap over 1 unit (legs, arms): {bad}', flush=True)
            print(f"rig_motion {self.name}: {L} cycles, {len(times)} keys (one a cycle), {len(self.layers)} drives, {len(self.plants)} planted feet "
                  f"(leg IK gap {self.ik_gap:.2f}), arms {sorted(self.arms)} (gap {self.stats['arm_gap']:.2f}, reach {self.stats['arm_reach']:.2f}), "
                  f"drops {len(self.drops)}, prop clamps {self.stats['clamps']} (max {self.stats['clamp_deg']:.0f} deg), pole nudges {self.stats['pole_nudges']}"
                  + (f", seam {self.report['seam']['seam_ratio']:.2f} / vel jump {self.report['seam']['vel_jump']:.2f}" if self.loop else ''), flush=True)
            return act

    # ------------------------------------------------------------------------------------------- mesh probes
    def mesh_low(rig, action, times, groups=None):
        """lowest deformed vertex height (game units) at each time, over the vertices whose strongest group is in
        `groups` (all if None)."""
        if rig.animation_data is None: rig.animation_data_create()
        RB.fcurve_bag(rig, action); out = []
        sc = bpy.context.scene
        for t in times:
            sc.frame_set(int(t)); dg = bpy.context.evaluated_depsgraph_get(); lo = 1e9
            for ob in RB.mesh_objects():
                ev = ob.evaluated_get(dg); me = ev.to_mesh(); names = {g.index: g.name for g in ob.vertex_groups}
                for v in me.vertices:
                    if groups is not None:
                        g0 = max(ob.data.vertices[v.index].groups, key=lambda g: g.weight, default=None)
                        if g0 is None or names.get(g0.group) not in groups: continue
                    lo = min(lo, (ob.matrix_world @ v.co).z * U)
                ev.to_mesh_clear()
            out.append(lo)
        rig.animation_data.action = None
        return out

    # ------------------------------------------------------------------------------------------- shared poses
    def guard_pose(H, k=1.0):
        """the combat GUARD (UNTESTED as craft): knees soft, chest a little forward, head level; used as the first and
        last pose of stand, attacks and death. Returns (body turns, arms dict side -> spec, feet offsets)."""
        turns = [(H.pelvis, 'MOVE', (0, 3 * k, -9 * k)), (H.pelvis, 'Z', 6 * k), (H.spine2, 'X', 3 * k), (H.chest, 'X', 3 * k), (H.chest, 'Z', 4 * k),
                 (H.neck, 'X', -3 * k), (H.head, 'X', -3 * k), (H.head, 'Z', -8 * k), (H.cape[0], 'X', -5 * k)]
        arms = dict(R=dict(pos=(-14, -30, 26), aim=(-0.10, -0.42, 0.90), edge=(0.15, -0.95, 0.0)),
                    L=dict(pos=(22, -38, 56), aim=(-0.62, -0.78, 0.05), edge=(0, 0, 1)))
        feet = dict(L=(-4, -16, 0), R=(4, 14, 0))
        return turns, arms, feet

    def _blend(a, b, w):
        if a is None: return b
        if b is None: return a
        return tuple(float(x + (y - x) * w) for x, y in zip(a, b))

    def _plant_feet(an, H, feet, extra=None):
        for side in 'LR':
            off = feet[side]
            f = (lambda o, s: (lambda t: tuple(np.add(o, extra[s](t)) if extra and s in extra else o)))(off, side)
            an.plant(getattr(H, f'foot_{side}'), f)

    # ------------------------------------------------------------------------------------------- WALK
    def humanoid_walk(rig, H, name='walk', length=60, scale=128, duty=0.6, lift_pct=5.0, bob_pct=4.5, low_phase=0.18, high_phase=0.78,
                      sway_pct=2.2, pelvis_yaw=16.0, pelvis_roll=5.0, counter_twist=20.0, twist_lag=3.0, chest_pitch=4.0, head_keep=0.65,
                      heel_strike=18.0, toe_off=26.0, crouch=4.0, weapon_swing=6.0, weapon_lag=3.0, shield_swing=22.0, height=None, carry=None):
        """A weighted, looping walk in place (two steps), every rule UNTESTED; defaults from the real bosses (humanoid-table):
          stride: each foot planted for `duty` of the loop sliding back at the client's ground speed for `scale`
                  (no foot slip), heel-strike `heel_strike` deg toe up -> flat -> heel-off about the ball to `toe_off` deg;
          pelvis: drop/rise `bob_pct` % H peak to peak, LOWEST at `low_phase` of a step after heel contact (weight
                  absorption: the knee dips) and HIGHEST at `high_phase` (Sol 0.20 / 0.82, Akkha 0.13 / 0.73), shaped
                  (not a sine); lateral sway toward the stance leg `sway_pct` % H; yaw `pelvis_yaw` deg (the swinging
                  leg's hip goes forward), roll `pelvis_roll` deg (the swing side drops); `crouch` units lower overall;
          chest:  twists AGAINST the pelvis by `counter_twist` deg relative (shared over spine1 / spine2 / chest), `twist_lag`
                  cycles behind it (Sol 10 deg / 7 c, Akkha 23 deg, Branda 55 deg); pitch `chest_pitch` deg twice a loop;
          head:   counters `head_keep` of the chest's yaw / pitch / roll (stabilised);
          arms:   the buckler hand swings `shield_swing` units against the same-side leg; the weapon hand `weapon_swing`
                  units, and the halberd's aim follows it through a damped spring `weapon_lag` cycles late (heavy head);
          cape and tabard: springs driven by the pelvis.
        Returns the Motion (built)."""
        L = length; Hh = height or figure_height(rig); gs = ground_speed(scale)
        step = gs * duty * L
        an = Motion(rig, H, name, L, loop=True, scale=scale, height=Hh)
        feet = {}
        for side, ph in (('L', 0.0), ('R', 0.5)):
            fb = getattr(H, f'foot_{side}'); a0 = an.bind[fb].translation
            sole = [((v.y - a0.y) * U, (v.z - a0.z) * U) for g in (fb, getattr(H, f'toe_{side}')) for v in [an.bind[g] @ q for q in an.prop_verts(g)]]
            ft = Foot(L, step, lift_pct / 100 * Hh, duty, -ph, heel_strike, toe_off, sole=sole, out=((-3 if side == 'L' else 3), 0))
            feet[side] = ft
            an.plant(getattr(H, f'foot_{side}'), ft.path, keep=('X', (lambda f: (lambda t: -f.roll(t)))(ft)))
        # pelvis bob: keyed per STEP (two steps a loop), lowest after contact, highest before the next contact
        b = bob_pct / 100 * Hh
        bob = Track([(0.0, -0.25 * b), (low_phase, -b), (0.5 * (low_phase + high_phase), -0.45 * b), (high_phase, 0.0)], loop=1.0, mode='cr')   # high-ish at heel contact (leg long), deepest after it (the knee takes the weight)
        tt = np.arange(L)                                                                     # loop arrays: one period, indexed t % L
        ph = lambda t: (t / L) % 1.0
        s2 = lambda t, p=0.0: math.sin(2 * math.pi * (ph(t) - p))
        sw = sway_pct / 100 * Hh / 2
        pel_yaw = np.array([pelvis_yaw / 2 * math.cos(2 * math.pi * ph(t)) for t in tt])          # + at left contact (left hip forward)
        chest_rel = lag(-pel_yaw * (counter_twist / max(pelvis_yaw, 1e-6)), twist_lag)
        roll_c = np.array([pelvis_roll / 2 * math.sin(2 * math.pi * (ph(t) - 0.10)) for t in tt])
        bobv = np.array([bob((t / (L / 2)) % 1.0) for t in tt])
        cape_s = spring(bobv, 2.2, 0.35, gain=0.9)
        hand_y_R = np.array([-weapon_swing * math.cos(2 * math.pi * ph(t)) for t in tt])           # the right hand forward (-y) while the LEFT leg is forward (t = 0)
        aim_lagged = lag(hand_y_R, weapon_lag) + spring(hand_y_R, 1.6, 0.4, gain=1.0)
        C0 = carry or dict(R=dict(pos=(-8, -16, 22), aim=(0.06, -0.20, 0.98), edge=(0, -1, 0)), L=dict(pos=(10, -10, 40), aim=(-0.80, -0.55, 0.10), edge=(0, 0, 1)))
        def body(t):
            i = int(round(t)) % L
            sx = -sw * s2(t, 0.05)                                                              # toward the stance leg: leftmost at the left mid-stance (~0.3)
            z = bobv[i] - crouch
            pitch = chest_pitch / 2 * math.cos(4 * math.pi * (ph(t) - low_phase / 2))
            cy = chest_rel[i]
            out = [(H.pelvis, 'MOVE', (sx, 0, z)), (H.pelvis, 'Z', pel_yaw[i]), (H.pelvis, 'Y', roll_c[i]), (H.pelvis, 'X', 2.0),
                   (H.spine1, 'Z', cy * 0.25), (H.spine2, 'Z', cy * 0.35), (H.chest, 'Z', cy * 0.40), (H.chest, 'Y', -roll_c[i] * 0.7),
                   (H.spine2, 'X', 2 + pitch * 0.5), (H.chest, 'X', 2 + pitch * 0.5),
                   (H.neck, 'Z', -head_keep * 0.5 * (pel_yaw[i] + cy)), (H.head, 'Z', -head_keep * 0.5 * (pel_yaw[i] + cy)),
                   (H.head, 'X', -head_keep * pitch - 2), (H.head, 'Y', head_keep * 0.3 * roll_c[i]),
                   (H.cape[0], 'X', -8 + cape_s[i] * 0.25), (H.cape[1], 'X', -4 + cape_s[i] * 0.35), (H.cape[2], 'X', -2 + cape_s[i] * 0.45),
                   (H.cape[1], 'Z', -0.4 * pel_yaw[i]), (H.tabard[0], 'X', 4 * math.sin(2 * math.pi * (2 * ph(t) - 0.2))), (H.tabard[1], 'X', 6 * math.sin(2 * math.pi * (2 * ph(t) - 0.35)))]
            for side in 'LR':
                f = feet[side]; out.append((getattr(H, f'toe_{side}'), 'X', f.toe(t)))
            return out
        an.drive(body)
        def arm_R(t):
            i = int(round(t)) % L; c = C0['R']; tilt = aim_lagged[i] / 100.0
            return dict(pos=np.add(c['pos'], (0, hand_y_R[i], 0.35 * abs(hand_y_R[i]))), aim=tuple(unit(np.add(c['aim'], (0, tilt * 1.0, 0)))), edge=c['edge'])
        def arm_L(t):
            c = C0['L']; y = shield_swing * math.cos(2 * math.pi * ph(t))                       # back while the left leg is forward, forward with the right
            return dict(pos=np.add(c['pos'], (0, y, 0.25 * max(0, -y))), aim=c['aim'], edge=c['edge'])
        an.arm('R', arm_R); an.arm('L', arm_L); an.floor_clamp(H.weapon)
        an.build()
        an.report.update(step_units=step, ground_speed=gs, duty=duty, feet='Foot path with roll')
        return an

    # ------------------------------------------------------------------------------------------- IDLE
    def humanoid_idle(rig, H, name='stand', length=90, breath_deg=2.2, breath_lift=2.0, shift_units=2.5, head_deg=3.0, tip_drift=0.05, height=None, scale=128):
        """A living combat idle (UNTESTED): the GUARD with chest rise / fall (`breath_deg`, `breath_lift` units), a slow
        side-to-side weight shift of the pelvis (`shift_units`, both feet planted: the knees take it), the head drifting
        against the chest, the halberd's aim drawing a small loop (`tip_drift`, harmonics 1 and 2 of the loop: it never
        stops), the buckler bobbing a cycle behind the chest, cape and tabard on springs. Loops exactly (period = length)."""
        L = length; Hh = height or figure_height(rig)
        an = Motion(rig, H, name, L, loop=True, scale=scale, height=Hh)
        gt, garms, gfeet = guard_pose(H)
        _plant_feet(an, H, gfeet)
        tt = np.arange(L); ph = lambda t: (t / L) % 1.0
        br = np.array([math.sin(2 * math.pi * ph(t) * 2) for t in tt])                            # two breaths a loop
        shift = np.array([math.sin(2 * math.pi * ph(t)) for t in tt])
        cape = spring(shift * 3 + br, 1.4, 0.4)
        def body(t):
            i = int(round(t)) % L; b = br[i]; s = shift[i]
            return gt + [(H.pelvis, 'MOVE', (shift_units * s, 0, -1.2 * abs(s) - 0.6 * b)), (H.pelvis, 'Y', -1.5 * s), (H.pelvis, 'Z', 1.5 * math.sin(2 * math.pi * (ph(t) - 0.15))),
                         (H.spine2, 'X', -0.4 * breath_deg * b), (H.chest, 'X', -breath_deg * b), (H.chest, 'MOVE', (0, 0, breath_lift * (b + 1) / 2)),
                         (H.chest, 'Y', 1.0 * s), (H.clav_L, 'Y', 0.8 * breath_deg * b), (H.clav_R, 'Y', -0.8 * breath_deg * b),
                         (H.neck, 'X', 0.6 * breath_deg * lag(br, 3)[i]), (H.head, 'Z', head_deg * math.sin(2 * math.pi * (ph(t) - 0.3))), (H.head, 'Y', -0.8 * s),
                         (H.cape[0], 'X', cape[i]), (H.cape[1], 'X', 1.5 * cape[i]), (H.cape[2], 'X', 2 * math.sin(2 * math.pi * (2 * ph(t) - 0.3))),
                         (H.tabard[0], 'X', 1.5 * math.sin(2 * math.pi * (ph(t) - 0.2))), (H.tabard[1], 'X', 2.5 * math.sin(2 * math.pi * (ph(t) - 0.35)))]
        an.drive(body)
        def arm_R(t):
            c = garms['R']; a = 2 * math.pi * ph(t)
            a2 = 2 * a                                                                           # the ellipse twice a loop: faster, not wider (outline break)
            d = (tip_drift * math.cos(a2), tip_drift * 0.75 * math.sin(a2), 0.25 * tip_drift * math.sin(a))      # an ellipse: the tip never stops
            return dict(pos=np.add(c['pos'], (1.5 * math.sin(a), 2.0 * math.cos(a), 1.5 * br[int(round(t)) % L])), aim=tuple(unit(np.add(c['aim'], d))), edge=c['edge'])
        def arm_L(t):
            c = garms['L']; i = int(round(t)) % L
            return dict(pos=np.add(c['pos'], (0, 1.5 * math.sin(2 * math.pi * (ph(t) - 0.1)), 2.0 * lag(br, 2)[i])), aim=c['aim'], edge=c['edge'])
        an.arm('R', arm_R); an.arm('L', arm_L); an.floor_clamp(H.weapon)
        an.build(); return an

    # ------------------------------------------------------------------------------------------- ATTACK
    def humanoid_attack(rig, H, name, length, beats, delays=None, feet=None, steps=None, height=None, scale=128, arm_mode='cr', body_mode='mono'):
        """A declarative multi-beat attack (UNTESTED as craft). beats = [(cycle, pose)], a pose = dict(
            turns=[rig_pose turns] (body), R=dict(pos, aim, edge), L=dict(pos, aim, edge)) - missing channels are 0 / the
            guard. The first and last beats should be the guard (the stand's first pose). Interpolation: body channels by
            monotone cubic Hermite (no overshoot you did not key: key the overshoot), arm targets and aims by Catmull-Rom
            through the beats (a CURVED 3D arc for the weapon tip: give it 3+ keys along the cut). Typical beats:
            anticipation -> coil (held tension that creeps) -> snap_arc (3-6 cycles) -> impact (overshoot) -> impact_hold ->
            recoil_settle. delays = {bone or 'R'/'L': cycles}: staggered FOLLOW-THROUGH (each listed channel reaches every
            beat that much later: head 2, clavicles 1, cape 3-6, weapon aim 1). feet: {'L': offset, 'R': offset} planted
            (IK) for the whole attack; steps = {'L': [(t0, t1, (dx, dy, dz)), ...]} moves a foot to a new spot on an eased,
            lifted arc between t0 and t1 (step_to), cumulative."""
        Hh = height or figure_height(rig); delays = delays or {}
        an = Motion(rig, H, name, length, loop=False, scale=scale, height=Hh)
        _, garms, gfeet = guard_pose(H)
        feet = feet or gfeet
        def step_path(side):
            sts = (steps or {}).get(side, [])
            def f(t):
                d = np.zeros(3)
                for t0, t1, dv in sts:
                    s = smootherstep((t - t0) / (t1 - t0)) if t1 > t0 else float(t >= t1)
                    d += np.asarray(dv, float) * s
                    if t0 < t < t1: d[2] += 0.06 * Hh * math.sin(math.pi * (t - t0) / (t1 - t0))
                return d
            return f
        sp = {s: step_path(s) for s in 'LR'}
        _plant_feet(an, H, feet, {s: sp[s] for s in 'LR'})
        # body channels
        chans = {}
        for t, pose in beats:
            for b, ax, v in pose.get('turns', []):
                chans.setdefault((b, ax), [])
        tracks = {}
        for key in chans:
            ks = []
            for t, pose in beats:
                v = None
                for b, ax, val in pose.get('turns', []):
                    if (b, ax) == key: v = (np.asarray(val, float) if ax == 'MOVE' else float(val)) if v is None else v + (np.asarray(val, float) if ax == 'MOVE' else float(val))
                ks.append((t, v if v is not None else (np.zeros(3) if key[1] == 'MOVE' else 0.0)))
            tracks[key] = (Track(ks, mode=body_mode), delays.get(key[0], 0.0))
        def body(t):
            out = []
            for (b, ax), (tr, dl) in tracks.items():
                v = tr.at(t - dl)
                out.append((b, ax, tuple(v) if ax == 'MOVE' else v))
            return out
        an.drive(body)
        for side in 'LR':
            ks = {'pos': [], 'aim': [], 'edge': []}
            for t, pose in beats:
                spec = pose.get(side) or garms[side]
                for k in ks: ks[k].append((t, np.asarray(spec.get(k) if spec.get(k) is not None else garms[side][k], float)))
            trs = {k: Track(v, mode=arm_mode) for k, v in ks.items()}
            dl = delays.get(side, 0.0); dla = delays.get(side + '_aim', dl)
            an.arm(side, (lambda trs, dl, dla: lambda t: dict(pos=trs['pos'].at(t - dl), aim=tuple(unit(trs['aim'].at(t - dla))), edge=tuple(unit(trs['edge'].at(t - dla)))))(trs, dl, dla))
        an.floor_clamp(H.weapon)
        an.build(); return an

    # ------------------------------------------------------------------------------------------- DEATH
    def humanoid_death(rig, H, name='death', length=150, height=None, scale=128, beats=None, release_at=None, drop=None, ground_fit=True):
        """A four-beat weighted death (UNTESTED as craft): STAGGER (struck back, a stumbling step, two lurches: body speed
        over 1 % H a cycle), KNEE BUCKLE onto the knees with the feet planted and the toes curling (a plateau: the
        drop comes in two stages), WEAPON RELEASE (the halberd falls, strikes the floor ahead and bounces once), full
        PRONE collapse forward over the planted feet (the legs extend behind), the IK feet released at `release_at` with
        no pop, an impact bounce, a settle and a long final hold. With ground_fit the build is made twice: the first
        pass measures the fallen trunk's lowest point and the second lowers / raises the collapse so it lies ON the
        floor (gate: trunk within 2 % H)."""
        Hh = height or figure_height(rig); L = length
        gt, garms, gfeet = guard_pose(H)
        B = beats or dict(struck=5, lurch1=12, step=20, lurch2=28, buckle=44, kneel=52, topple=70, land=78, bounce=82, settle=94)
        drop = drop or dict(t0=40, t1=56, where=(-30, -150), yaw=-28)
        release_at = release_at if release_at is not None else B['land'] + 2
        def poses(fix):
            kneel_z = -74; fallen_z = -122 + fix
            P = [
                (0, dict(turns=gt)),
                (B['struck'], dict(turns=gt + [(H.pelvis, 'MOVE', (2, 12, -6)), (H.pelvis, 'X', -6), (H.spine2, 'X', -10), (H.chest, 'X', -16), (H.head, 'X', -22), (H.head, 'Z', 10)],
                                   R=dict(pos=(10, -6, 70), aim=(0.4, 0.1, 0.9), edge=(0, -1, 0)), L=dict(pos=(-14, -10, 70), aim=(-0.9, -0.2, 0.3), edge=(0, 0, 1)))),
                (B['lurch1'], dict(turns=gt + [(H.pelvis, 'MOVE', (10, 18, -16)), (H.pelvis, 'Y', 8), (H.pelvis, 'Z', -10), (H.spine2, 'X', 6), (H.chest, 'X', 14), (H.chest, 'Z', 10), (H.head, 'X', 18), (H.head, 'Y', 8)],
                                   R=dict(pos=(16, -10, 40), aim=(0.5, -0.3, 0.8), edge=(0, -1, 0)), L=dict(pos=(-6, -6, 30), aim=(-0.9, -0.3, 0.0), edge=(0, 0, 1)))),
                (B['step'], dict(turns=gt + [(H.pelvis, 'MOVE', (-4, 30, -12)), (H.pelvis, 'Y', -6), (H.pelvis, 'Z', 8), (H.spine2, 'X', -4), (H.chest, 'X', -10), (H.chest, 'Z', -8), (H.head, 'X', -14), (H.head, 'Y', -6)],
                                 R=dict(pos=(24, 0, 60), aim=(0.7, 0.0, 0.7), edge=(0, -1, 0)), L=dict(pos=(-20, 0, 40), aim=(-0.9, 0.2, 0.3), edge=(0, 0, 1)))),
                (B['lurch2'], dict(turns=gt + [(H.pelvis, 'MOVE', (6, 22, -30)), (H.pelvis, 'Y', 6), (H.pelvis, 'X', 8), (H.spine2, 'X', 12), (H.chest, 'X', 22), (H.chest, 'Z', 6), (H.head, 'X', 24), (H.head, 'Z', -8)],
                                   R=dict(pos=(14, -18, 20), aim=(0.6, -0.5, 0.6), edge=(0, -1, 0)), L=dict(pos=(-4, -16, 18), aim=(-0.8, -0.5, -0.2), edge=(0, 0, 1)))),
                (B['buckle'], dict(turns=gt + [(H.pelvis, 'MOVE', (4, 14, kneel_z + 8)), (H.pelvis, 'X', 12), (H.spine2, 'X', 14), (H.chest, 'X', 18), (H.head, 'X', 20), (H.head, 'Z', 6)],
                                   R=dict(pos=(14, -24, 26), aim=(0.7, -0.6, 0.2), edge=(0, 0, 1)), L=dict(pos=(-6, -24, 26), aim=(-0.6, -0.7, -0.3), edge=(0, 0, 1)))),
                (B['kneel'], dict(turns=gt + [(H.pelvis, 'MOVE', (3, 10, kneel_z)), (H.pelvis, 'X', 8), (H.spine2, 'X', 10), (H.chest, 'X', 12), (H.head, 'X', 26), (H.head, 'Z', 4)],
                                  R=dict(pos=(10, -26, 20), aim=(0.6, -0.7, -0.2), edge=(0, 0, 1)), L=dict(pos=(-6, -26, 20), aim=(-0.5, -0.8, -0.3), edge=(0, 0, 1)))),
                (B['kneel'] + 8, dict(turns=gt + [(H.pelvis, 'MOVE', (2, 6, kneel_z - 2)), (H.pelvis, 'X', 12), (H.spine2, 'X', 14), (H.chest, 'X', 18), (H.head, 'X', 30), (H.head, 'Z', 8)],
                                      R=dict(pos=(10, -28, 16), aim=(0.6, -0.7, -0.2), edge=(0, 0, 1)), L=dict(pos=(-6, -28, 16), aim=(-0.5, -0.8, -0.3), edge=(0, 0, 1)))),
                (B['topple'], dict(turns=gt + [(H.pelvis, 'MOVE', (4, -24, -96 + fix * 0.6)), (H.pelvis, 'X', 52), (H.spine2, 'X', 8), (H.chest, 'X', 8), (H.head, 'X', -10), (H.head, 'Z', 12)],
                                   R=dict(pos=(24, -56, 40), aim=(0.5, -0.8, 0.0), edge=(0, 0, 1)), L=dict(pos=(-24, -56, 40), aim=(-0.6, -0.8, 0.0), edge=(0, 0, 1)))),
                (B['land'], dict(turns=gt + [(H.pelvis, 'MOVE', (6, -44, fallen_z)), (H.pelvis, 'X', 86), (H.spine2, 'X', 2), (H.chest, 'X', 0), (H.head, 'X', -26), (H.head, 'Z', 26)],
                                 R=dict(pos=(46, -6, 54), aim=(0.6, -0.8, 0.0), edge=(0, 0, 1)), L=dict(pos=(-46, -6, 54), aim=(-0.2, -0.98, 0.0), edge=(0, 0, 1)))),
                (B['bounce'], dict(turns=gt + [(H.pelvis, 'MOVE', (6, -46, fallen_z + 7)), (H.pelvis, 'X', 82), (H.spine2, 'X', 4), (H.chest, 'X', 3), (H.head, 'X', -20), (H.head, 'Z', 22)],
                                   R=dict(pos=(46, 0, 56), aim=(0.6, -0.8, 0.0), edge=(0, 0, 1)), L=dict(pos=(-46, 0, 56), aim=(-0.2, -0.98, 0.0), edge=(0, 0, 1)))),
                (B['settle'], dict(turns=gt + [(H.pelvis, 'MOVE', (6, -46, fallen_z)), (H.pelvis, 'X', 88), (H.spine2, 'X', 4), (H.chest, 'X', 4), (H.head, 'X', -22), (H.head, 'Z', 30)],
                                   R=dict(pos=(48, -4, 50), aim=(0.6, -0.8, 0.0), edge=(0, 0, 1)), L=dict(pos=(-48, -4, 50), aim=(-0.2, -0.98, 0.0), edge=(0, 0, 1)))),
                (L, dict(turns=gt + [(H.pelvis, 'MOVE', (6, -46, fallen_z)), (H.pelvis, 'X', 88), (H.spine2, 'X', 4), (H.chest, 'X', 4), (H.head, 'X', -22), (H.head, 'Z', 30)],
                         R=dict(pos=(48, -4, 50), aim=(0.6, -0.8, 0.0), edge=(0, 0, 1)), L=dict(pos=(-48, -4, 50), aim=(-0.2, -0.98, 0.0), edge=(0, 0, 1)))),
            ]
            return P
        # feet: stumble step back with the right foot; at the buckle the heels lift and the toes curl (kneel); in the
        # topple the ankles stay behind (the legs extend), rising a little as the feet tip onto their toes
        def foot_path(side):
            sgn = 1 if side == 'R' else 0.0
            def f(t):
                d = np.array(gfeet[side], float)
                d += np.array([0, 18 * sgn, 0]) * smootherstep((t - B['lurch1']) / (B['step'] - B['lurch1']))
                if B['lurch1'] < t < B['step']: d[2] += 14 * sgn * math.sin(math.pi * (t - B['lurch1']) / (B['step'] - B['lurch1']))
                k = smootherstep((t - B['lurch2']) / (B['kneel'] - B['lurch2'])); d += np.array([0, 30, 9]) * k
                k2 = smootherstep((t - B['kneel'] - 8) / (B['land'] - B['kneel'] - 8)); d += np.array([0, 10, 9]) * k2
                return tuple(d)
            return f
        roll = lambda t: 62 * smootherstep((t - B['lurch2']) / (B['kneel'] - B['lurch2'])) + 6 * smootherstep((t - B['kneel'] - 8) / (B['land'] - B['kneel'] - 8))
        def make(fix):
            an = Motion(rig, H, name, L, loop=False, scale=scale, height=Hh)
            for side in 'LR': an.plant(getattr(H, f'foot_{side}'), foot_path(side), keep=('X', roll))
            for side in 'LR': an.release(getattr(H, f'foot_{side}'), release_at)
            P = poses(fix)
            dl = {H.head: 2.0, H.neck: 1.0, H.cape[0]: 2.0, H.cape[1]: 4.0, H.cape[2]: 6.0, H.tabard[0]: 2.0, H.tabard[1]: 4.0, H.clav_L: 1.0, H.clav_R: 1.0}
            chans = {}
            for t, p in P:
                for b, ax, v in p.get('turns', []): chans.setdefault((b, ax), None)
            tracks = {}
            for key in chans:
                ks = []
                for t, p in P:
                    v = (np.zeros(3) if key[1] == 'MOVE' else 0.0)
                    for b, ax, val in p.get('turns', []):
                        if (b, ax) == key: v = v + (np.asarray(val, float) if ax == 'MOVE' else float(val))
                    ks.append((t, v))
                tracks[key] = (Track(ks, mode='mono'), dl.get(key[0], 0.0))
            def body(t):
                out = [(b, ax, (tuple(tr.at(t - d)) if ax == 'MOVE' else tr.at(t - d))) for (b, ax), (tr, d) in tracks.items()]
                cy = 8 * math.sin(math.pi * min(1, max(0, (t - B['topple']) / 30)))                   # cape flutters up as it falls
                k = smootherstep((t - B['topple'] - 2) / (B['settle'] - B['topple']))                   # the cape drapes over the back and legs once it lies
                return out + [(H.cape[1], 'X', -cy), (H.cape[2], 'X', -1.5 * cy), (H.cape[0], 'X', -36 * k), (H.cape[1], 'X', 8 * k), (H.cape[2], 'X', 10 * k)]
            an.drive(body)
            for side in 'LR':
                ks = {'pos': [], 'aim': [], 'edge': []}
                for t, p in P:
                    spec = p.get(side) or garms[side]
                    for k in ks: ks[k].append((t, np.asarray(spec.get(k) if spec.get(k) is not None else garms[side][k], float)))
                trs = {k: Track(v, mode='mono' if k == 'pos' else 'cr') for k, v in ks.items()}
                an.arm(side, (lambda trs: lambda t: dict(pos=trs['pos'].at(t - 1), aim=tuple(unit(trs['aim'].at(t - 1))), edge=tuple(unit(trs['edge'].at(t - 1)))))(trs))
            an.drop(H.weapon, drop['t0'], drop['t1'], drop['where'], drop['yaw']); an.floor_clamp(H.shield, 1.0)
            an.build(); return an
        an = make(0.0)
        fit = None
        if ground_fit:
            trunk = [H.pelvis, H.spine1, H.spine2, H.chest, H.neck, H.head]
            lows = mesh_low(rig, an.action, [B['settle'], L], trunk)
            fix = -min(lows) + 0.4                                                                # lowest trunk point 0.4 units above the floor
            fit = dict(trunk_low_before=lows, fix_units=fix)
            an = make(fix)
            fit['trunk_low_after'] = mesh_low(rig, an.action, [B['settle'], L], trunk)
            fit['all_low_after'] = mesh_low(rig, an.action, [L], None)
            for nm, gs in (('legs', [H.thigh_L, H.shin_L, H.foot_L, H.toe_L, H.thigh_R, H.shin_R, H.foot_R, H.toe_R]),
                           ('arms', [H.clav_L, H.upperarm_L, H.forearm_L, H.hand_L, H.clav_R, H.upperarm_R, H.forearm_R, H.hand_R]),
                           ('props', [H.weapon, H.shield]), ('cloth', list(H.cape) + list(H.tabard))):
                fit[f'{nm}_low_after'] = mesh_low(rig, an.action, [L], gs)
        an.report.update(ground_fit=fit, beats=B, release_at=release_at, drop=drop)
        print(f'rig_motion {name}: ground fit {fit}', flush=True)
        return an
