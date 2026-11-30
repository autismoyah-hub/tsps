"""Blender: the PROOF sequences of rig_motion.py on the research-rig3 30-bone template (with the test halberd and
buckler of make_template.py), authored for NPC scale SCALE so the walk does not slide.
    blender -b --python-exit-code 1 -P anim_proof.py -- WEIGHTED.blend OUT.blend REPORT.json [--scale 240]
stand    90 cycles loop   humanoid_idle: guard, breath, weight shift, halberd aim drawing a small loop
walk     60 cycles loop   humanoid_walk: two steps, heel-strike / toe-off roll, pelvis drop / sway / yaw / roll,
                          chest counter-twist, damped halberd lag, buckler swing
melee    60 cycles        humanoid_attack: DIAGONAL CLEAVE from over the right shoulder to the low front-left, both
                          feet IK-planted; coil 0-14 (weight back), creep 14-18, snap 18-26 (8
                          cycles), follow to 30, impact hold to 38, recoil / settle to 60
special  90 cycles        humanoid_attack: OVERHEAD SLAM with a step: rise and step 0-30, creep 30-36, slam 36-44,
                          overshoot 47, impact hold to 62, step back and recover to 90
death   150 cycles        humanoid_death: struck, stumble, lurch, knee buckle, halberd release, prone collapse
Every sequence but walk starts (and attacks end) on the guard = stand frame 0. Every rule is UNTESTED."""
import sys, json, pathlib
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import rig_motion as RMo
a = sys.argv[sys.argv.index('--') + 1:]
SCALE = int(a[a.index('--scale') + 1]) if '--scale' in a else 240
rig = RMo.load(a[0]); H = RMo.Humanoid(rig); HT = RMo.figure_height(rig)
G, GA, GF = RMo.guard_pose(H)
rep = dict(scale=SCALE, height_model_units=HT, sequences={})

def keep(an): rep['sequences'][an.name] = {k: v for k, v in an.report.items()}

keep(RMo.humanoid_idle(rig, H, 'stand', 90, height=HT, scale=SCALE))
keep(RMo.humanoid_walk(rig, H, 'walk', 60, scale=SCALE, height=HT))

# ---------------------------------------------------------------------------------------------- melee: diagonal cleave
def T(extra): return G + extra
DL = {H.head: 2.0, H.neck: 1.0, H.chest: 1.0, H.spine2: 0.5, H.clav_L: 1.0, H.clav_R: 1.0, H.cape[0]: 3.0, H.cape[1]: 5.0, H.cape[2]: 7.0,
      H.tabard[0]: 2.0, H.tabard[1]: 4.0, 'R_aim': 1.0, 'L': 2.0}
coil = [(H.pelvis, 'MOVE', (6, 22, -18)), (H.pelvis, 'Z', 18), (H.spine1, 'Z', 6), (H.spine2, 'Z', 10), (H.chest, 'Z', 14), (H.chest, 'X', -8), (H.spine2, 'X', -3),
        (H.head, 'Z', -22), (H.head, 'X', 2), (H.clav_R, 'Y', -6), (H.cape[0], 'X', -10)]
impact = [(H.pelvis, 'MOVE', (-8, -30, -28)), (H.pelvis, 'Z', -22), (H.spine1, 'Z', -6), (H.spine2, 'Z', -10), (H.chest, 'Z', -14), (H.chest, 'X', 16), (H.spine2, 'X', 8),
          (H.head, 'Z', 16), (H.head, 'X', -10), (H.clav_R, 'Y', 4), (H.cape[0], 'X', 8)]
follow = [(H.pelvis, 'MOVE', (-10, -34, -31)), (H.pelvis, 'Z', -26), (H.spine1, 'Z', -8), (H.spine2, 'Z', -12), (H.chest, 'Z', -18), (H.chest, 'X', 19), (H.spine2, 'X', 9),
          (H.head, 'Z', 20), (H.head, 'X', -12), (H.clav_R, 'Y', 6), (H.cape[0], 'X', 12)]
def sc(turns, k): return [(b, ax, tuple(x * k for x in v) if ax == 'MOVE' else v * k) for b, ax, v in turns]
melee = [
    (0, dict(turns=T([]))),
    (8, dict(turns=T(sc(coil, 0.6)), R=dict(pos=(0, 10, 70), aim=(0.15, 0.10, 0.98), edge=(0, -1, 0)), L=dict(pos=(18, -46, 52), aim=(-0.6, -0.8, 0.05), edge=(0, 0, 1)))),
    (14, dict(turns=T(coil), R=dict(pos=(6, 26, 128), aim=(0.30, 0.50, 0.81), edge=(0, -1, 0.1)), L=dict(pos=(14, -52, 46), aim=(-0.55, -0.83, 0.1), edge=(0, 0, 1)))),
    (18, dict(turns=T(sc(coil, 1.06)), R=dict(pos=(8, 30, 132), aim=(0.32, 0.55, 0.77), edge=(0, -1, 0.1)), L=dict(pos=(14, -54, 46), aim=(-0.55, -0.83, 0.1), edge=(0, 0, 1)))),
    (22, dict(turns=T([(H.pelvis, 'MOVE', (0, -8, -20)), (H.pelvis, 'Z', -4), (H.chest, 'Z', -6), (H.chest, 'X', 4), (H.head, 'Z', -4)]),
              R=dict(pos=(-8, -46, 118), aim=(0.05, -0.80, 0.60), edge=(0, -0.6, -0.8)), L=dict(pos=(20, -30, 36), aim=(-0.7, -0.6, 0.0), edge=(0, 0, 1)))),
    (26, dict(turns=T(impact), R=dict(pos=(-50, -60, 28), aim=(-0.45, -0.60, -0.66), edge=(-0.7, 0, -0.7)), L=dict(pos=(30, 6, 20), aim=(-0.7, 0.3, -0.3), edge=(0, 0, 1)))),
    (30, dict(turns=T(follow), R=dict(pos=(-62, -40, 24), aim=(-0.80, -0.20, -0.56), edge=(-0.4, 0.6, -0.7)), L=dict(pos=(38, 16, 16), aim=(-0.7, 0.4, -0.3), edge=(0, 0, 1)))),
    (38, dict(turns=T(sc(follow, 0.95)), R=dict(pos=(-60, -40, 26), aim=(-0.78, -0.22, -0.58), edge=(-0.4, 0.6, -0.7)), L=dict(pos=(36, 14, 18), aim=(-0.7, 0.4, -0.3), edge=(0, 0, 1)))),
    (47, dict(turns=T(sc(follow, 0.40)), R=dict(pos=(-36, -40, 30), aim=(-0.35, -0.50, 0.40), edge=(0, -1, 0)), L=dict(pos=(28, -20, 40), aim=(-0.65, -0.7, 0.0), edge=(0, 0, 1)))),
    (60, dict(turns=T([]))),
]
keep(RMo.humanoid_attack(rig, H, 'melee', 60, melee, delays=DL, height=HT, scale=SCALE))                   # both feet IK-planted (the special steps)

# ---------------------------------------------------------------------------------------------- special: overhead slam
top = [(H.pelvis, 'MOVE', (0, 2, -6)), (H.chest, 'X', -16), (H.spine2, 'X', -8), (H.spine1, 'X', -4), (H.head, 'X', 10), (H.clav_R, 'Y', -8), (H.clav_L, 'Y', 8), (H.cape[0], 'X', -12)]
slam = [(H.pelvis, 'MOVE', (0, -34, -44)), (H.pelvis, 'X', 10), (H.spine2, 'X', 14), (H.chest, 'X', 28), (H.head, 'X', -16), (H.clav_R, 'Y', 6), (H.cape[0], 'X', 14)]
special = [
    (0, dict(turns=T([]))),
    (14, dict(turns=T([(H.pelvis, 'MOVE', (0, 16, -8)), (H.pelvis, 'Z', 6), (H.chest, 'X', -10), (H.spine2, 'X', -6), (H.head, 'X', 6), (H.cape[0], 'X', -8)]),
              R=dict(pos=(-30, 8, 150), aim=(0.0, 0.62, 0.78), edge=(0, -1, 0)), L=dict(pos=(24, -30, 80), aim=(-0.6, -0.8, 0.2), edge=(0, 0, 1)))),
    (30, dict(turns=T(top), R=dict(pos=(-36, 14, 158), aim=(0.05, 0.72, 0.69), edge=(0, -1, 0)), L=dict(pos=(30, -20, 100), aim=(-0.6, -0.8, 0.2), edge=(0, 0, 1)))),
    (36, dict(turns=T(sc(top, 1.1)), R=dict(pos=(-36, 16, 160), aim=(0.05, 0.75, 0.66), edge=(0, -1, 0)), L=dict(pos=(30, -22, 102), aim=(-0.6, -0.8, 0.2), edge=(0, 0, 1)))),
    (40, dict(turns=T([(H.pelvis, 'MOVE', (0, -14, -10)), (H.chest, 'X', 2)]), R=dict(pos=(-34, -30, 150), aim=(0.0, -0.30, 0.95), edge=(0, -1, -0.2)), L=dict(pos=(34, -10, 60), aim=(-0.7, -0.6, 0.0), edge=(0, 0, 1)))),
    (44, dict(turns=T(slam), R=dict(pos=(-34, -62, 52), aim=(0.0, -0.62, -0.78), edge=(0, -0.78, 0.62)), L=dict(pos=(40, 10, 10), aim=(-0.8, 0.4, -0.3), edge=(0, 0, 1)))),
    (47, dict(turns=T(sc(slam, 1.12)), R=dict(pos=(-34, -60, 46), aim=(0.0, -0.55, -0.83), edge=(0, -0.83, 0.55)), L=dict(pos=(42, 14, 6), aim=(-0.8, 0.4, -0.3), edge=(0, 0, 1)))),
    (50, dict(turns=T(sc(slam, 1.0)), R=dict(pos=(-34, -60, 50), aim=(0.0, -0.58, -0.81), edge=(0, -0.81, 0.58)), L=dict(pos=(40, 12, 8), aim=(-0.8, 0.4, -0.3), edge=(0, 0, 1)))),
    (62, dict(turns=T(sc(slam, 0.97)), R=dict(pos=(-34, -58, 52), aim=(0.0, -0.60, -0.80), edge=(0, -0.80, 0.6)), L=dict(pos=(38, 10, 12), aim=(-0.8, 0.4, -0.3), edge=(0, 0, 1)))),
    (74, dict(turns=T(sc(slam, 0.35)), R=dict(pos=(-26, -46, 40), aim=(-0.1, -0.45, 0.50), edge=(0, -1, 0)), L=dict(pos=(30, -20, 40), aim=(-0.65, -0.7, 0.0), edge=(0, 0, 1)))),
    (90, dict(turns=T([]))),
]
keep(RMo.humanoid_attack(rig, H, 'special', 90, special, delays=DL, steps={'L': [(20, 32, (0, -30, 0)), (66, 80, (0, 30, 0))]}, height=HT, scale=SCALE))

keep(RMo.humanoid_death(rig, H, 'death', 150, height=HT, scale=SCALE))
RMo.save(a[1])
pathlib.Path(a[2]).write_text(json.dumps(rep, indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o)))
print('anim_proof: saved', a[1])
