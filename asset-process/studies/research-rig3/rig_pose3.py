"""Blender: posing a weighted HUMANOID boss (research-rig3). Built on rig_pose2 (whole-body named poses, layers, follow,
CCD holds; read its docstring), adding what a biped needs:

    import rig_pose3 as P3
    rig = P3.load('boss.blend'); H = P3.Humanoid(rig)                       # the template's bone names (or a map of your own)
    a = P3.Anim3(rig, 'walk', 40, stance=('stand', 0), step=2)
    a.plant(H.foot_L, P3.stride(40, 94, 14, duty=0.55, phase=0.0))           # the foot follows a path: planted, then swung
    a.plant(H.foot_R, P3.stride(40, 94, 14, duty=0.55, phase=0.5))
    a.plant(H.foot_L)                                                        # (no path: the foot stays where the stance has it)
    a.layer(P3.breathing(H, 1.2, 60))                                        # layered breathing (chest, shoulders, head)
    a.pose(0, []); a.pose(20, a.mix(('lunge', 1.0))); a.pose(40, []); a.build(); P3.save('out.blend')

plant(foot, path=None, pole=None, keep=True, when=None)
    TWO-BONE IK on the foot's parent (shin) and grandparent (thigh), solved exactly (law of cosines) after every pose and
    every baked frame: the foot's joint is put at the stance position + path(t) (game units, armature axes: x right,
    y BACK, z up). The knee bends toward `pole` (default: where the stance's knee already points, i.e. the drawn bend).
    keep=True keeps the foot's world rotation as in the stance (a flat, planted sole); keep=(axis, fn) adds a roll.
    when(t) -> False releases the foot at cycle t (a falling body). Beyond reach the leg straightens toward the target.
stride(length, step, lift, duty, phase)    a walk-in-place foot path: planted for `duty` of the cycle, sliding back by
    `step` units at the speed the ground passes (step / (duty x length) units a cycle), then swung forward on an eased arc
    `lift` units high. The client moves a walking NPC 128 units per 30 cycles (4.27 a cycle): choose step = 4.27 x duty x
    length for feet that do not slide on the ground.
breathing(H, degrees, period)   chest and spine2 about X, the clavicles shrug, the head counters: a layer.
With any plant the action is BAKED (a key every `step` cycles), which is what rig_export writes.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bpy
import numpy as np
from mathutils import Matrix, Vector
import rig_blender as RB
import rig_pose2 as P2
from rig_pose import load, save
from rig_pose2 import curl, spread, wave, scale, breath, sway, windowed, bob
RM = RB.RM


class Humanoid:
    """Bone names of the template (template/humanoid_weighted_template.py); pass names={...} to map another armature."""
    DEFAULT = dict(root='root', pelvis='pelvis', spine1='spine1', spine2='spine2', chest='chest', neck='neck', head='head', weapon='weapon', shield='shield',
                   cape=['cape1', 'cape2', 'cape3'], tabard=['tabard1', 'tabard2'])
    def __init__(self, rig, names=None):
        n = dict(self.DEFAULT, **(names or {}))
        for k, v in n.items(): setattr(self, k, v)
        for s in 'LR':
            for part in ('clav', 'upperarm', 'forearm', 'hand', 'thigh', 'shin', 'foot', 'toe'):
                setattr(self, f'{part}_{s}', n.get(f'{part}_{s}', f'{part}_{s}'))
        self.spine = [self.spine1, self.spine2, self.chest]


def stride(length, step, lift, duty=0.55, phase=0.0):
    def f(t):
        u = ((t / length) + phase) % 1.0
        if u < duty: y = -step / 2 + step * (u / duty); z = 0.0                          # planted: the ground carries it back
        else:
            v = (u - duty) / (1 - duty); e = v * v * (3 - 2 * v); y = step / 2 - step * e; z = lift * math.sin(math.pi * v)
        return (0.0, y, z)
    return f


def breathing(H, degrees=1.2, period=60, phase=0.0):
    def f(t):
        s = math.sin(2 * math.pi * (t / period - phase)); c = math.sin(2 * math.pi * (t / period - phase - 0.12))
        return [(H.spine2, 'X', -0.5 * degrees * s), (H.chest, 'X', -degrees * s), (H.neck, 'X', 0.6 * degrees * c),
                (H.clav_L, 'Y', 0.8 * degrees * s), (H.clav_R, 'Y', -0.8 * degrees * s)]
    return f


class Anim3(P2.Anim2):
    def __init__(self, rig, name, length, stance=None, step=3):
        super().__init__(rig, name, length, stance, step); self.plants = []; self._t = None; self.ik_gap = 0.0
        self.stance_mat = {pb.name: pb.matrix.copy() for pb in rig.pose.bones}
    def plant(self, foot, path=None, pole=None, keep=True, when=None):
        f = self.rig.pose.bones[foot]; shin = f.parent; thigh = shin.parent
        while thigh is not None and thigh.bone.get('osrs_helper') is not None: thigh = thigh.parent
        h, k, e = (self.stance_mat[b.name].translation for b in (thigh, shin, f))
        if pole is None:
            d = (e - h).normalized(); p = (k - h) - d * (k - h).dot(d)
            pole = p.normalized() if p.length > 1e-6 else Vector((0, -1, 0))
        self.plants.append(dict(foot=foot, shin=shin.name, thigh=thigh.name, path=path, pole=Vector(pole).normalized(), keep=keep, when=when))
    @staticmethod
    def _turn(pb, piv, v1, v2):
        if v1.length < 1e-9 or v2.length < 1e-9: return
        R = v1.rotation_difference(v2).to_matrix().to_4x4()
        pb.matrix = Matrix.Translation(piv) @ R @ Matrix.Translation(-piv) @ pb.matrix
    def _ik(self):
        for p in self.plants:
            t = self._t
            if p['when'] is not None and not p['when'](t): continue
            F, S, T = (self.rig.pose.bones[p[x]] for x in ('foot', 'shin', 'thigh'))
            off = p['path'](t) if (p['path'] is not None and t is not None) else (0.0, 0.0, 0.0)
            target = self.stance_mat[p['foot']].translation + Vector(off) / RM.UNIT
            h = T.matrix.translation.copy(); k = S.matrix.translation.copy(); e = F.matrix.translation.copy()
            a = (k - h).length; b = (e - k).length; dv = target - h; d = min(max(dv.length, abs(a - b) + 1e-5), a + b - 1e-5)
            dirv = dv.normalized(); pole = p['pole'] - dirv * p['pole'].dot(dirv)
            pole = pole.normalized() if pole.length > 1e-6 else Vector((0, -1, 0))
            ca = max(-1.0, min(1.0, (a * a + d * d - b * b) / (2 * a * d))); K = h + (dirv * ca + pole * math.sqrt(1 - ca * ca)) * a
            self._turn(T, h, k - h, K - h); bpy.context.view_layer.update()
            k2 = S.matrix.translation.copy(); e2 = F.matrix.translation.copy(); self._turn(S, k2, e2 - k2, target - k2); bpy.context.view_layer.update()
            if p['keep']:
                R = self.stance_mat[p['foot']].to_3x3().normalized().to_4x4()
                if isinstance(p['keep'], tuple): ax, fn = p['keep']; R = Matrix.Rotation(math.radians(fn(t or 0)), 4, ax) @ R
                F.matrix = Matrix.Translation(F.matrix.translation) @ R; bpy.context.view_layer.update()
            self.ik_gap = max(self.ik_gap, (F.matrix.translation - target).length * RM.UNIT)
    def _apply(self, turns, base=None):
        touched = super()._apply(turns, base)
        if self.plants and self._t is not None: self._ik()          # IK on BAKED frames only (keys are interpolated first)
        return touched
    def build(self, interpolation='BEZIER'):
        if not self.layers and not self.holds and not self.plants: return super().build(interpolation)
        act = P2.RP.Anim.build(self, interpolation)
        times = sorted(set(range(0, self.length + 1, self.step)) | {self.length}); n = len(self.pbs)
        loc = np.zeros((len(times), n, 3)); quat = np.zeros((len(times), n, 4)); sc = np.ones((len(times), n, 3)); scn = bpy.context.scene
        RB.fcurve_bag(self.rig, act); bases = []
        for t in times:
            scn.frame_set(int(t)); bpy.context.view_layer.update(); bases.append([pb.matrix_basis.copy() for pb in self.pbs])
        self.rig.animation_data.action = None
        for k, t in enumerate(times):
            self._t = t if t < self.length else 0
            turns = []
            for fn in self.layers: turns += self._flat(fn(self._t))
            self._apply(turns, base=bases[k])
            for i, pb in enumerate(self.pbs):
                l, q, s = pb.matrix_basis.decompose(); loc[k, i] = l; quat[k, i] = (q.w, q.x, q.y, q.z); sc[k, i] = s
        self._t = None
        props = {k: act[k] for k in act.keys()}; bpy.data.actions.remove(act)
        act, bag = RB.write_action(self.rig, self.name, times, loc, quat, sc, self.form.names, 'LINEAR')
        for k, v in props.items(): act[k] = v
        act.use_frame_range = True; act.frame_start = 0; act.frame_end = self.length
        print(f'{self.name}: baked {len(times)} keys, {len(self.layers)} layers, {len(self.holds)} holds, {len(self.plants)} planted feet (largest IK gap {self.ik_gap:.1f} units)')
        self.action = act; return act
