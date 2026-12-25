"""The attack: rears and comes down on you with both fore hooves (the whole of a real attack carried over). Everything else is the game's own for hoofed beasts."""
import sys; sys.path.insert(0, 'E:/unified-scratch/night/ideas/plain/lib'); 
import numpy as np
from types import SimpleNamespace
from osrskit.asset import Asset
from osrskit.rig import strike, more, key
from own import first
import rig as RIG
R = RIG.rig(); m = Asset('.').body(); LEGS = RIG.LEGS; stand = first(R, m, 6374)
FT = [tuple(R.world(stand, l[0][2], l[1]) - np.array(l[1])) for l in LEGS]; print('feet of the idle against rest', [tuple(round(float(x)) for x in f) for f in FT])
import os
KIND = os.environ.get('KIND', 'maul'); FX = float(os.environ.get('FLEX', 2.3))
a = strike(R, LEGS, RIG.BACK, KIND, k=float(os.environ.get('KK', .62)), flex=FX, step=float(os.environ.get('STEP', .25)), both=True, between=['loin'], stand=stand, stance=[(x, max(0, u), b) for x, u, b in FT], neck=['neck'], head='head', tail=['tail1', 'tail2', 'tail3'])
print('gather', a.gather, 'top', a.top, 'hit', a.hit, 'length', a.length)
b = strike(R, LEGS, RIG.BACK, KIND, k=.3, flex=FX, step=float(os.environ.get('STEP', .25)), both=True, between=['loin'], stand=stand, stance=[(x, max(0, u), b) for x, u, b in FT], neck=['neck'], head='head', tail=['tail1', 'tail2', 'tail3'])
from osrskit.rig import between
def go(t): w = key(t, (0, 0), (a.hit - 4, 0), (a.hit + 5, 1), (a.length, 1)); return a(t) if w == 0 else between(a(t), b(t), w)          # a bear lies down on what it hit, a donkey does not
LEN = 50
def attack(t):
    e = key(t, (0, 0), (5, 34), (24, 40), (36, 46), (LEN, 0)); p = more(go(key(t, (0, 0), (5, 1), (24, a.top), (31, a.hit), (40, a.length - 6), (LEN, a.length), f=lambda x: x)),          # stands a moment, and comes down in half the bear's time
         earL=(e, 0, 0), earR=(e, 0, 0)); return p
R.clip('attack', LEN, {t: attack(t) for t in range(0, LEN + 1, 2)}, hold=[2] * 25, ease='hold', priority=6); print('reach', a.reach)
R.write('clips')
