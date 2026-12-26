"""`lean`: how one stands on Holdfast. One looks south; the wind comes from the right (west); the whole body lies on it from the ankles, the head upright again, the arm on the wind's side held in, the other out. It gives and takes a little, never evenly. On the player's own skeleton, for all four."""
import math
import numpy as np
from osrskit.player import Player
from osrskit.rig import more
R = Player(figure='.', name='lean'); A = R.pose(808); feet = R.soles(A); s = math.sin; tau = math.tau; T = 160
def pose(t):
    p = dict(A); w = 1 + .16 * s(tau * t / T) + .10 * s(tau * 3 * t / T + 1) + .05 * s(tau * 8 * t / T)          # how hard it blows
    more(p, {'root.move': (-18 * w, -2 - 1.6 * w, 1), 'root': (0, 0, SIGN * 9 * w), 'torso': (-3, 6, SIGN * 6 * w), 'head': (1, -4, -SIGN * 9 * w), 'shoulderR': (4, 0, SIGN * -5), 'shoulderL': (-6, 0, SIGN * (-13 - 3 * s(tau * 5 * t / T))), 'elbowL': (-10 - 3 * s(tau * 5 * t / T + 1), 0, 0)}); R.stand(p, feet); return p
import os; SIGN = float(os.environ.get('SIGN', 1))
R.sampled('lean', pose, T, 8); R.write('clips')
# the wind is gone and one falls over: the game's own fall (11441), lying as long again, and getting up as one who does not trust it
K = R.keys(11441); t, out, H_ = 0, {}, []; big = max(range(len(K)), key=lambda i: K[i][1])          # the key in which one lies is the longest
for i, (c, h, q) in enumerate(K):
    h = 110 if i == big else h * (2.4 if i > big else 1.2); out[round(t)] = q; H_.append(max(1, round(h))); t += round(h) if round(h) else 1
at = [sum(H_[:i]) for i in range(len(H_))]; R.clip('fall', sum(H_), {a: q for a, q in zip(at, out.values())}, loop=False, hold=H_, ease='hold'); print('fall', sum(H_), 'cycles'); R.write('clips')
