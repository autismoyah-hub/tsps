"""Weirmaw: a slayer beast of the cold gorge, a mouth on four legs. Three tiles, own skeleton. `python kit/osrs.py build .`"""
import sys; sys.path.insert(0, '.')
from body import build, rig
R, LEGS = rig(); s = build(R)
# the mouth opens on two hinges: what lies above the corner of the lips goes with the upper, what lies below with the lower
for i, l in enumerate(s.L):
    if l in ('lip', 'brow'):
        x, u, b = s.P[i]; at = 132 if l == 'lip' else 145
        s.L[i] = 'chest' if abs(u - at) < 12 and abs(x) > 90 else {'lip': 'lip', 'brow': 'brow'}[l] + ('U' if u > at else 'D')
from motion import make
make(R, LEGS, s)
