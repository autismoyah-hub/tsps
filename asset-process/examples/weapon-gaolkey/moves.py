"""The Gaolkey's own way of standing, walking, running and striking, on the game's human skeleton (craft/player-motion.md). Stand: the key stands on its bit, too heavy to carry for nothing, and he leans on it with both fists.
Special, "turn the lock": he heaves it up, drives it into the floor and turns the floor's lock with his whole weight; the cell that shuts round the target is examples/weapon-gaolkey/cell."""
import math
import numpy as np
from osrskit.player import Player
from osrskit.rig import between, key, more, rot

R = Player('weapon-m.bin', ref=28338, name='gaolkey'); STAND = 10169; LONG = 122                 # units from the right fist to the end of the barrel
feet = R.soles(R.pose(STAND)); REST = {s: np.array(p) for s, (p, _) in feet.items()}
teeth = lambda deg: (-math.sin(math.radians(deg)), 0, -math.cos(math.radians(deg)))                 # which way the bit looks: 0 at the target, 90 to his right
unit = lambda v: np.array(v, float) / np.linalg.norm(v)
ELBOW, ELBOWL = (-1, -.5, .3), (.7, -1, 0)

# ---- the stand: the real one's legs and breath, our arms and weight
FLOOR = np.array((-26, 3, -64)); DOWN = unit((.02, -1, -.12)); AT = FLOOR - LONG * DOWN; TURN = 25
BODY = {'root.move': (-3, -4, -5), 'root': (0, -4, 0), 'torso': (-11, -6, -4), 'head': (7, 8, 3)}
def stand(p): more(p, BODY); R.stand(p, feet); R.grip(p, AT, DOWN, teeth(TURN), left=-17, under=True, pole=ELBOW, poleL=ELBOWL); return p
K = R.keys(STAND); R.clip('stand', 252, {t: stand(p) for t, h, p in K}, loop=True, hold=[h for _, h, _ in K], ease='hold')

# ---- walk and run: the real legs and trunk; the right hand drags the key behind him, the barrel's end on the floor, teeth up and out
def drag(seq, name, back, up, bump, lean):
    K = R.keys(seq); N = len(K); C = sum(h for _, h, _ in K)
    def f(t, p):
        u = math.tau * t / C; more(p, lean); at = np.array((-41 - 1.5 * math.cos(u), up + 1.5 * math.cos(2 * u), back + 5 * math.cos(u))); S = R.world(p, 'shoulderR'); w = at - S; at = S + w * min(1, 54 / np.linalg.norm(w)); tip = 2 + bump * abs(math.sin(u + .6)); r = math.sqrt(LONG ** 2 - (at[1] - tip) ** 2)
        d = np.array((.03 * r, tip - at[1], .9995 * r)) / LONG; R.grip(p, tuple(at), tuple(d), (-.25, .9, .4), pole=(-.4, -.2, 1)); return p
    R.clip(name, C, {t: f(t, p) for t, h, p in K}, loop=True, hold=[h for _, h, _ in K], ease='hold')
drag(819, 'walk', 12, 97, 3, {'torso': (-7, 7, 4), 'head': (5, -6, -2)}); drag(824, 'run', 6, 100, 9, {'torso': (-4, 7, 4), 'head': (4, -6, -2)})

# ---- the attack: the key is low already, so it goes back and up as the Soulreaper axe's slash does (its keys 2 to 7), and is set down again
def attack():
    A = R.keys(10171); a = stand(R.pose(STAND, 0)); keys, hold, t = {}, [], 0
    up = A[7][2]; seq = [(a, 3), (between(a, A[2][2], .4), 3), (A[2][2], 5), *((p, 2) for _, _, p in A[3:7]), (up, 4), (between(up, a, .35), 3), (between(up, a, .7), 3), (between(up, a, .9), 4)]
    for p, h in seq: keys[t] = p; hold.append(h); t += h
    R.clip('attack', t, keys, hold=hold, ease='hold', priority=6)
attack()

# ---- the special: gather 0-10, swing it up over the right shoulder to 24, hang to 32, all of it down into the floor at 36, lean over it to 54, turn to 62, hold, draw it out by 92
HOLD = [4] * 8 + [2] * 2 + [6] + [4] * 3 + [2] * 4 + [6] + [4] * 6; HOLE = np.array((-4, 8, -122)); still = R.pose(STAND, 0)
def shaft(lift, side): return rot(lift, 0, side) @ np.array((0., -1, 0)), lambda deg: rot(lift, 0, side) @ np.array(teeth(deg))          # lift: 0 the bit hangs, 90 it points at the target, 180 up; side: + the bit out to his right
def special(at_):
    t = at_ if at_ <= 24 else 24 + (at_ - 24) / 2 if at_ < 32 else at_ - 4                                    # the hang at the top lasts twice as long as it is written: the numbers below are without that
    k = lambda *pts: key(t, *pts); p = dict(still); S = BODY
    p['root.move'] = tuple(np.array(still['root.move']) + k((0, S['root.move']), (10, (0, -20, 6)), (24, (0, 13, 4)), (28, (0, 17, -4)), (32, (-2, -40, -26)), (38, (-2, -36, -24)), (50, (-15, -30, -27)), (58, (18, -33, -20)), (64, (17, -30, -19)), (76, (0, -12, -10)), (88, S['root.move'])))
    p['root'] = k((0, S['root']), (10, (-4, -14, 0)), (24, (3, -12, 0)), (28, (5, -14, 0)), (32, (-14, 6, 0)), (50, (-8, -26, 6)), (58, (-12, 30, -6)), (64, (-11, 27, -5)), (76, (-4, 0, 0)), (88, S['root']))
    p['torso'] = k((0, S['torso']), (10, (-17, -12, 6)), (24, (15, -18, 0)), (28, (24, -20, 0)), (32, (-34, 6, 0)), (38, (-29, 4, 0)), (50, (-15, -24, 9)), (58, (-13, 32, -10)), (64, (-11, 29, -9)), (76, (-9, -4, 2)), (88, S["torso"]))
    p['head'] = k((0, S['head']), (10, (16, 14, 0)), (24, (-6, 24, 0)), (28, (-12, 28, 0)), (32, (26, -8, 0)), (50, (14, 40, -8)), (58, (20, -46, 8)), (64, (20, -44, 8)), (76, (14, 0, 0)), (88, S['head']))
    lift = k((0, 7), (10, 4), (16, 80), (24, 205), (28, 228), (32, 23), (50, 20), (64, 20), (76, 5), (88, 7)); side = k((0, 1.), (10, 0.), (24, 14.), (28, 16.), (32, 0.), (38, 0.), (50, -18.), (58, 23.), (64, 22.), (76, 0.), (88, 1.))
    if 28 < t < 32: lift = 128                                                                   # the one key between: the key stands straight out
    turn = k((0, TURN), (28, 60), (32, 100), (50, 115), (58, -95), (64, -92), (76, -20), (88, TURN)); d, bit = shaft(lift, side); down = tuple(HOLE - LONG * shaft(23, 0)[0])
    if 32 <= t <= 64: at = HOLE - LONG * d
    else: at = np.array(k((0, tuple(AT)), (10, (-26, 110, -50)), (16, (-22, 136, -52)), (24, (-16, 197, -6)), (28, (-16, 202, 4)), (30, (-10, 164, -58)), (32, down), (64, tuple(HOLE - LONG * shaft(20, 22)[0])), (76, (-14, 134, -66)), (88, tuple(AT))))
    # the feet: up on the toes with the swing, the right one lands ahead with the blow, the left one comes round with the turn
    hop = k((14, 0.), (24, 3.), (28, 7.), (32, 0.)); toe = k((8, 0.), (22, 34.), (28, 40.), (32, 0.))
    r = REST['R'] + k((26, (0, 0, 0)), (32, (-4, 0, -48)), (72, (-4, 0, -48)), (82, (0, 0, 0))) + (0, hop + k((70, 0.), (76, 7.), (82, 0.)), 0)
    l = REST['L'] + k((50, (0, 0, 0)), (57, (22, 0, -34)), (64, (22, 0, -34)), (74, (0, 0, 0))) + (0, hop + k((50, 0.), (54, 9.), (57, 0.)) + k((64, 0.), (69, 7.), (74, 0.)), 0)
    lt = toe + k((30, 0.), (33, 34.), (52, 34.), (57, 0.))
    special.legs = max(special.legs, R.stand(p, {'R': (tuple(r), feet['R'][1]), 'L': (tuple(l), feet['L'][1])}, tip={'R': toe, 'L': lt}))
    special.arms = max(special.arms, *R.grip(p, tuple(at), tuple(d), bit(turn), left=-17, pole=ELBOW, poleL=ELBOWL)); R.drape(p, k((26, 0.), (31, 0.), (32, 16.), (38, 5.), (46, 0.), (54, 0.), (57, 12.), (66, 0.))); return p
special.legs = special.arms = 0; T = [sum(HOLD[:i]) for i in range(len(HOLD))]
R.clip('special', sum(HOLD), {t: special(t) for t in T}, hold=HOLD, ease='hold', priority=6); print('reach: legs', round(float(special.legs), 2), 'arms', round(float(special.arms), 2))
R.write('clips')
