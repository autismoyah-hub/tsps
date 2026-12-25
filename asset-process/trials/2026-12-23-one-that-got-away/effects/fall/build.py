"""THE FALL. As it stands on its tail, water runs out over the boards in its own shape, full length, on every tile it will fall on; then it falls. Answer: step out of the water (six ticks).
Four of each: south, west, north and east of him; on the tile of his middle."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *
BIG = pathlib.Path.cwd().name == 'fall-low'; AHEAD = 7 if BIG else 5; TEN = 'boss/low' if BIG else 'boss'
FIN = 4 if BIG else 3          # so far out his fins reach, two tiles to each side; the bill goes on alone, one tile to each side
PR = [(.25,166),(1.1,182),(1.9,184),(2.36,192),(2.6,262),(2.9,314),(3.2,320)]+([(3.75,322)] if BIG else [])+[(FIN+.44,314),(FIN+.55,292),(FIN+.63,190),(AHEAD-.35,186),(AHEAD+.1,172),(AHEAD+.45,118)]
for d in range(4):
    rnd = random.Random(7); rot = ROT[d]; f, g = new(f'water{d}'); N = 0
    def P(x, z, y): X, Z = rot(x, z); return f.v(X, y, Z, new=True)
    zs = [-z*128 for z, _ in PR]; N = len(PR)-1; ws = [w+(rnd.uniform(-6,3) if 0 < i < N else 0) for i, (_, w) in enumerate(PR)]; wl = [w+(rnd.uniform(-6,3) if 0 < i < N else 0) for i, (_, w) in enumerate(PR)]; END = -zs[-1]
    for i in range(N):
        j = min(AHEAD-1, int((PR[i][0]+PR[i+1][0])/2)); f.part('film','floor').glow(f'a{j}', 250); a, b = zs[i], zs[i+1]
        for (u, v), c in (((-1,-.34),SEA),((-.34,.34),SEA2 if i % 3 else SEA),((.34,1),SEA)):
            q = [P(u*(wl if u < 0 else ws)[i], a, 5), P(v*(wl if v < 0 else ws)[i], a, 5), P(v*(wl if v < 0 else ws)[i+1], b, 5), P(u*(wl if u < 0 else ws)[i+1], b, 5)]; up(f, q[0], q[1], q[2], c); up(f, q[0], q[2], q[3], c)
        f.part('rim','floor').glow(f'r{j}', 250)
        for s, w in ((-1,wl),(1,ws)): e0, e1 = rnd.uniform(12,20), rnd.uniform(12,20); q = [P(s*w[i],a,10), P(s*(w[i]-e0),a,10), P(s*(w[i+1]-e1),b,10), P(s*w[i+1],b,10)]; up(f, q[0], q[1], q[2], FOAM); up(f, q[0], q[2], q[3], FOAM)
        f.part('scale','floor').glow(f's{j}', 250)          # light on the water, laid as scales are
        for m in range(-4,5):
            x = m*62+(31 if i % 2 else 0)
            if abs(x) < min(ws[i], wl[i])-34: z = (a+b)/2; q = [P(x-15,z+4,9), P(x,z-9,9), P(x+15,z+4,9), P(x,z-3,9)]; up(f, q[0], q[1], q[3], SEAL); up(f, q[1], q[2], q[3], SEAL)
    f.part('rim','floor').glow(f'r{AHEAD-1}', 250); q = [P(-wl[N],-END,10), P(ws[N],-END,10), P(ws[N]-8,-END+18,10), P(-wl[N]+8,-END+18,10)]; up(f, q[0], q[1], q[2], FOAM); up(f, q[0], q[2], q[3], FOAM)
    LIFE = 190
    def pose(t):
        p = {}
        for j in range(AHEAD): p[f'a{j}.fade'] = curve((0,0),(2+3*j,0),(12+3*j,-.42),(90,-.52),(120,-.6),(150,-.72),(182,-.8),(190,0))(t); p[f'r{j}.fade'] = curve((0,0),(3*j,0),(6+3*j,-1),(184,-1),(190,0))(t); p[f's{j}.fade'] = 0 if t < 30+3*j or t > 186 else -.9 if (t-4*j) % 30 < 15 else -.3
        return p
    finish(f, g, f'water{d}', pose, LIFE, 2)
    # the blow: the boards on both sides of him jump, and the water with them
    f, g = new(f'crash{d}'); J = []; R = random.Random(3)
    for i in range(AHEAD):
        for s in (-1,1):
            z = -(i+1)*128+R.uniform(-20,20); x = s*R.uniform(120,150); X, Z = rot(x, z); n = f'p{i}{"ab"[s > 0]}'; g.joint(n,'floor',(X,8,Z)); f.part('plank', n).glow('wood', 10); L_, w = R.uniform(74,112), R.uniform(20,30); tx, tz = rot(0,1); f.beam((X-tx*L_/2,8,Z-tz*L_/2),(X+tx*L_/2,8,Z+tz*L_/2),w if tx == 0 else w, 6, (OAK,OAKL,OAK2)[(i+(s > 0)) % 3], chamfer=1.5); J.append((n, s, R.uniform(60,120), R.uniform(150,330)*s, R.uniform(26,34), R.uniform(30,64)))
            m = f'w{i}{"ab"[s > 0]}'; X, Z = rot(s*104, z); g.joint(m,'floor',(X,0,Z)); f.part('spray', m).glow('spray', 70)
            for q in range(4): o = R.uniform(-54,54); hi = R.uniform(60,130); A, B = rot(s*(100+R.uniform(0,20)), z+o), rot(s*(150+hi*.5), z+o*1.3); f.tongue((A[0],0,A[1]),(B[0],hi,B[1]), R.uniform(13,22), [SEA3,SEAL,FOAM], n=5, belly=.35, bend=(0,18,0))
    def pose(t):
        p = {}
        for n, s, hi, spin, T, out in J: u = min(1, t/T); X, Z = rot(s*out*u, 0); b = 1 if u < 1 else 0; ax = rot(0,1); p[n+'.move'] = (X, hi*4*u*(1-u)-3*(1-b), Z); a_ = (spin/abs(spin))*180*u; p[n] = (0,0,-a_) if d in (0,2) else (a_,0,0); p[n] = tuple(v*(1 if d in (0,1) else -1) for v in p[n])
        for i in range(AHEAD):
            for c in 'ab': v = t-1.2*i; k = .02 if v < 0 else curve((0,.35),(6,1.1),(14,.9),(28,.25),(34,.02))(v); p[f'w{i}{c}.scale'] = (1, k, 1) if k > .03 else (.02,.02,.02)
        p['wood.fade'] = curve((0,0),(48,0),(66,1))(t); p['spray.fade'] = curve((0,0),(16,0),(34,1))(t); return p
    finish(f, g, f'crash{d}', pose, 68, 2)
asset('Full length', {**{f'water{d}': dict(peers=[1446,2335,3416], contrast=0, area=True) for d in range(4)}, **{f'crash{d}': dict(peers=[3255,1600,1556], area=True) for d in range(4)}}, dict(caster='../../'+TEN, seq=[['fall_warn',0],['fall',180]], distance=3, play=[['water0',0,'caster'],['crash0',187,'caster']], land=188, dist=2000))
