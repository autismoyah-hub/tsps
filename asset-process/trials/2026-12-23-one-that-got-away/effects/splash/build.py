"""IT IS GONE. Where it went through the boards the water stands up once, and falls back."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *
f, g = new('impact', ('in',(0,0,0)), ('out',(0,0,0))); R = random.Random(4)
for lay, n, r0, r1, hi, w in (('in',9,30,70,(230,330),(22,34)),('out',16,80,190,(110,210),(20,32))):
    f.part(lay,lay).glow(lay,50)
    for i in range(n): a = tau*i/n+R.uniform(-.2,.2); q = R.uniform(.85,1.15); f.tongue((r0*sin(a),0,r0*cos(a)),(r1*q*sin(a),R.uniform(*hi),r1*q*cos(a)),R.uniform(*w),[SEA3,SEAL,FOAM],n=5,belly=.3,bend=(0,26,0))
sp = spray(f, g, 'd', 22, 60, 250, 220, 3, (7,15), 60); f.part('ring','floor').glow('ring',250); f.disc(150,176,FOAM,n=20,y=6,wobble=lambda k: 1+.05*sin(k*2.1)); f.disc(196,212,FOAM2,n=20,y=6,wobble=lambda k: 1+.06*sin(k*1.7+1))
def pose(t):
    a = curve((0,.2),(9,1.1),(18,1),(36,.2),(46,.04))(t); b = curve((0,.3),(7,1.1),(14,.9),(30,.15),(38,.04))(t); return {**sp(t-2), 'in.scale': (1,a,1), 'out.scale': (curve((0,.7),(20,1.15))(t),b,curve((0,.7),(20,1.15))(t)), 'in.fade': curve((0,0),(26,0),(44,1))(t), 'out.fade': curve((0,0),(20,0),(36,1))(t), 'ring.fade': curve((0,0),(14,0),(22,-.9),(50,-.7),(72,0))(t)}
finish(f, g, 'impact', pose, 74, 2); asset('It is gone', {'impact': dict(peers=[1600,3255,1556], area=True)}, dict(caster='../../boss/low', seq=[['death',0]], distance=3, play=[['impact',118,'caster']], land=118, dist=2200))
