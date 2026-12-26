"""THE SWALLOWED BOOT. An old sea boot, full of water, end over end; it hits, the water flies out of it, and it lies there a moment. Answer: Protect from Missiles."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *
BIG = pathlib.Path.cwd().name == 'spit-low'; make = anchor if BIG else boot; K = 1.35 if BIG else 1.12; TEN = 'boss/low' if BIG else 'boss'
f, g = new('projectile', ('thing',(0,0,0)), ('wet','floor') and ('wet',(0,0,0))); make(f, K)
for i, (a, r) in enumerate(((.2,30),(2.4,36),(4.3,28))): f.part('drops','wet').glow('drops', 50); drop(f, (r*sin(a),r*cos(a)*.6,52+14*i), (r*sin(a)*.9,r*cos(a)*.55,34+14*i), 5+i, (SEAL,FOAM2,SEA3)[i], n=5)
finish(f, g, 'projectile', lambda t: {'thing': (-12*t, 8*sin(tau*t/30), 0), 'wet': (0,0,6*t)}, 30, 2, loop=True)
f, g = new('impact', ('thing',(0,70,0))); 
n0 = len(f.P); make(f, K)
for i in range(n0, len(f.P)): x, y, z = f.P[i]; f.P[i] = (x, y+70, z)
for n in range(len(f.F)): pass
f.face = [('thing' if q == 'solid' else q) for q in f.face]; sp = spray(f, g, 'd', 16, 14, 88, 62, 5, (4,10), 80)
def pose(t):
    y = curve((0,0),(4,26),(16,-(70-46*K) if not BIG else -58),(20,-(70-54*K) if not BIG else -52),(24,-(70-46*K) if not BIG else -58))(t); w = min(1, t/16); p = {'thing': (-150*w-(30 if not BIG else -240)*0, 40*w, 0), 'thing.move': (52*(1-(1-w)**2), y, 34*(1-(1-w)**2))}; p['thing'] = (-360*w, 60*w, 0); p['thing.fade'] = curve((0,0),(40,0),(54,1))(t); p.update(sp(t)); return p
finish(f, g, 'impact', pose, 56, 2)
asset('What it had swallowed', {'projectile': dict(peers=[1123,1520,335]), 'impact': dict(peers=[1466,2310,305])}, dict(caster='../../'+TEN, seq=[['spit_warn',0],['spit',120]], distance=5, release=127, flight=24, up=350 if BIG else 249, ahead=488 if BIG else 347, to_up=100, slope=6, homing=True))
