"""THE SNAP. The jaws shut on you: water is pressed out between the teeth on both sides. Answer: Protect from Melee."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *
f, g = new('impact', ('a',(0,90,0))); sp = spray(f, g, 'd', 14, 16, 96, 40, 9, (4,10), 96); R = random.Random(2)
for i in range(10): a = tau*i/10+R.uniform(-.2,.2); f.part('press','a').glow('press', 60); hi = R.uniform(-26,34); f.tongue((14*sin(a),90+hi*.3,14*cos(a)),(R.uniform(52,84)*sin(a),90+hi,R.uniform(52,84)*cos(a)),R.uniform(6,10),[SEA3,SEAL,FOAM],n=4)
def pose(t): s = curve((0,.4),(5,1.1),(16,1.25))(t); return {**sp(t), 'a.scale': (s,s,s), 'press.fade': curve((0,0),(5,0),(18,1))(t)}
finish(f, g, 'impact', pose, 40, 2); asset('The snap', {'impact': dict(peers=[1466,2310,305])}, dict(caster='../../boss', seq=[['snap_warn',0],['snap',120]], distance=3, homing=True, land=128, play=[]))
