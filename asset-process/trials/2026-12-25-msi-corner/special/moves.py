"""'Haul': the eel gleave's special attack, on the game's human skeleton. He dips, raises the gleave over his head with the tines down and poises
on one leg as a gleaver waits over the mud, springs, comes down on one knee with the tines driven into the ground, holds it, and draws it home."""
import math
import numpy as np
from osrskit.player import Player
from osrskit.rig import between, key, more

R = Player('../weapon/weapon-m.bin', ref=1249, name='eelgleave'); STAND = 813; TIP = 150     # units from the right fist to the points
unit = lambda v: np.array(v, float) / np.linalg.norm(v)
still = R.pose(STAND, 0); feet = R.soles(still); REST = {s: np.array(p) for s, (p, _) in feet.items()}
FIST0 = np.array(R.world(still, 'handR'), float); UP = (0, 1, 0)
ELBOW, ELBOWL = (-1, -.5, .3), (.7, -1, 0)
HOLE = np.array((-8, -8, -138)); STAB = unit((0, -.8, -.6)); AT = HOLE - TIP * STAB
#      raise        poise (held)   strike    impact (held)   home
HOLD = [4, 4, 4] + [4] * 6 + [2, 2, 2] + [2] + [4, 4, 4, 4, 4, 2] + [4, 4, 4, 6]


def special(t):
    k = lambda *pts: key(t, *pts); p = dict(still)
    p['root.move'] = tuple(np.array(still.get('root.move', (0, 0, 0))) + k((0, (0, 0, 0)), (6, (0, -20, 6)), (12, (0, -5, 5)), (22, (0, 0, 9)), (34, (0, 7, 15)), (36, (0, 30, -10)), (38, (0, 44, -28)), (40, (0, 10, -40)),
                                                                                  (42, (0, -52, -42)), (46, (0, -36, -39)), (54, (0, -42, -40)), (66, (0, -47, -41)), (72, (0, -12, -16)), (78, (0, -2, -2)), (84, (0, 0, 0))))
    p['root'] = k((0, (0, 0, 0)), (12, (0, -16, 0)), (34, (0, -18, 0)), (42, (-6, 6, 0)), (66, (-6, 6, 0)), (78, (0, 0, 0)), (84, (0, 0, 0)))
    p['torso'] = k((0, (0, 0, 0)), (6, (-18, -16, 0)), (12, (13, -9, 0)), (22, (19, -13, 0)), (34, (29, -19, 0)), (38, (22, -6, 0)), (40, (-10, 0, 0)), (42, (-50, 9, 0)), (46, (-34, 8, 2)), (54, (-39, 8, 0)), (66, (-44, 6, -2)), (72, (-12, 2, 0)), (84, (0, 0, 0)))
    p['head'] = k((0, (0, 0, 0)), (12, (-14, 10, 0)), (34, (-24, 18, 0)), (42, (32, -8, 0)), (46, (20, -6, 0)), (54, (27, -8, 0)), (66, (34, -4, 0)), (78, (0, 0, 0)), (84, (0, 0, 0)))
    at = np.array(k((0, tuple(FIST0)), (6, (-30, 112, -8)), (12, (-12, 184, 4)), (22, (-12, 190, 9)), (34, (-13, 198, 18)), (38, (-10, 222, -10)), (40, (-9, 188, -48)), (42, tuple(AT)), (46, tuple(AT + np.array((0, 14, 6)))), (54, tuple(AT + np.array((0, 3, 1)))), (66, tuple(AT + np.array((0, -3, -1)))),
                    (72, (-20, 112, -40)), (84, tuple(FIST0))), float)
    d = unit(k((0, UP), (6, (0, .75, -.65)), (12, (0, -.35, -.94)), (34, (0, -.4, -.92)), (38, (0, -.2, -1)), (40, (0, -.6, -.8)), (42, tuple(STAB)), (66, tuple(STAB)), (72, (0, .1, -1)), (78, (0, .85, -.5)), (84, UP)))
    edge = unit(k((0, (0, 0, -1)), (6, (1, 0, 0)), (72, (1, 0, 0)), (84, (0, 0, -1))))
    r = REST['R'] + np.array(k((0, (0, 0, 0)), (6, (0, 0, 0)), (12, (-4, 28, -22)), (22, (-4, 36, -26)), (34, (-4, 46, -22)), (38, (-4, 58, -40)), (42, (-4, 0, -62)), (66, (-4, 0, -62)), (72, (-2, 14, -30)), (78, (0, 0, 0)), (84, (0, 0, 0))))
    l = REST['L'] + np.array(k((0, (0, 0, 0)), (6, (4, 0, 10)), (34, (4, 0, 10)), (36, (4, 22, 10)), (38, (4, 52, 14)), (40, (4, 24, 14)), (42, (4, 0, 14)), (66, (4, 0, 14)), (72, (2, 8, 6)), (78, (0, 0, 0)), (84, (0, 0, 0))))
    heelL = k((0, 0.), (12, 12.), (34, 14.), (38, 34.), (42, 36.), (66, 34.), (72, 12.), (78, 0.))
    heelR = k((0, 0.), (12, 22.), (34, 24.), (38, 30.), (42, 0.))
    special.legs = max(special.legs, R.stand(p, {'R': (tuple(r), feet['R'][1]), 'L': (tuple(l), feet['L'][1])}, tip={'R': heelR, 'L': heelL}))
    if 4 < t < 74:
        special.arms = max(special.arms, *R.grip(p, tuple(at), tuple(d), tuple(edge), left=-17, pole=ELBOW, poleL=ELBOWL))
    R.drape(p, k((0, 0.), (34, 0.), (38, 20.), (42, 36.), (48, 10.), (60, 0.)))
    return p


special.legs = special.arms = 0
T = [sum(HOLD[:i]) for i in range(len(HOLD))]
keys = {t: special(t) for t in T}
for t in T:                                                        # out of the stance and back into it
    w = min(1., t / 8) if t < 40 else min(1., (sum(HOLD) - t) / 14)
    if w < 1: keys[t] = between(still, keys[t], w)
R.clip('special', sum(HOLD), keys, hold=HOLD, ease='hold', priority=6)
print('cycles', sum(HOLD), 'reach: legs', round(float(special.legs), 2), 'arms', round(float(special.arms), 2))
R.write('clips')
