"""An idle of his own for one townsperson (craft/figure.md): the pick stands on its head, he leans on it with a sore back, wipes his brow, and presses the small of his back. On the game's human skeleton, so nothing is drawn anew."""
import numpy as np
from osrskit.player import Player
from osrskit.rig import key, more

R = Player(figure='.', name='raker'); R.shaft, R.edge = np.array((0, .1, -.995)), np.array((0, .995, .1))          # his pick at rest: the haft points forward, one of its two spikes up
A = R.pose(808); feet = R.soles(A); hang = tuple(R.fist(A, 'L')); HEAD = np.array((-30, 6, -40)); d = np.array((.03, -1, -.10)); d /= np.linalg.norm(d); FIST = HEAD - 72 * d
BROW, BACK = (6, 189, -25), (12, 112, 16)                              # points of the still body: on the forehead, on the small of the back
def rest(t):
    k = lambda *q: key(t, *q); p = dict(A); wipe, press = k((40, 0), (56, 1), (96, 1), (112, 0)), k((126, 0), (142, 1), (190, 1), (206, 0)); breath = k((0, 0), (25, 1), (50, 0), (75, 1), (100, 0), (165, 1), (215, 0), (240, 0))
    more(p, {'root.move': (-4, -10 - 2 * press, 0), 'torso': (-26 + 8 * press + 2 * breath, -4 - 6 * wipe, -5), 'head': (10 - 6 * wipe + 10 * press, 6 + 10 * wipe, 4)}); R.stand(p, feet)
    R.grip(p, tuple(FIST), tuple(d), (0, 0, -1), pole=(-1, -.2, .5))
    M, m = R.frame(p, 'head'); T, n = R.frame(p, 'torso'); at = np.array(hang) + (0, -8, -14)
    at = at * (1 - wipe) + (M @ (np.array(BROW) + (k((60, 6), (72, -8), (82, 6), (94, -8)), 0, 0)) + m) * wipe; at = at * (1 - press) + (T @ np.array(BACK) + n) * press
    R.reach(p, ('shoulderL', 'elbowL', 'handL'), tuple(at), (1, -.4 + .3 * wipe, .5 - .7 * wipe + .5 * press)); return p
hold = [10] * 4 + [4] * 18 + [7] * 2 + [4] * 4 + [8] * 4 + [8] * 2 + [4] * 4 + [10] * 3 + [4]; T = [sum(hold[:i]) for i in range(len(hold))]
R.clip('rest', sum(hold), {t: rest(t) for t in T}, loop=True, hold=hold, ease='hold'); R.write('clips')
