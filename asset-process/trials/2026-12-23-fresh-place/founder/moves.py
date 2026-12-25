"""Osric tries his little bell: he stands as anybody does, and now and then lifts it beside his ear, gives it three shakes, listens and lets it down.
On the game's human skeleton; the same clip is the player's when they ring theirs."""
import math
import numpy as np
from osrskit.player import Player
from osrskit.rig import key, more

R = Player(figure='.', name='osric')
A = R.pose(808); feet = R.soles(A); hang = np.array(R.fist(A, 'R')); UP = np.array((-52, 168, -16))
LEN = 300


def ring(t):
    k = lambda *q: key(t, *q)
    w = k((150, 0), (176, 1), (236, 1), (262, 0))          # up and down again
    s = math.sin((t - 180) * math.tau / 16) * k((176, 0), (182, 1), (222, 1), (230, 0))          # three shakes
    p = dict(A)
    more(p, {'torso': (-3 * w, -4 * w, 3 * w), 'head': (-2 * w, -12 * w, -7 * w)}); R.stand(p, feet)
    at = hang * (1 - w) + UP * w + np.array((7 * s, 3 * abs(s), 0)) * 1.0
    R.reach(p, ('shoulderR', 'elbowR', 'handR'), tuple(at), (-1, -.5 * w, .4))
    if w > .001: R.aim(p, 'handR', (0, -1, 0), (.45 * s, -1, .1 * w))          # the bell hangs from the fist, mouth down, and swings
    return p


hold = [30] * 5 + [4] * 30
T = [sum(hold[:i]) for i in range(len(hold))]
R.clip('ring', sum(hold), {t: ring(t) for t in T}, loop=True, hold=hold, ease='hold')
R.clip('emote', 132, {t: ring(150 + t) for t in range(0, 132, 4)}, hold=4, ease='hold', priority=6)
R.write('clips')
