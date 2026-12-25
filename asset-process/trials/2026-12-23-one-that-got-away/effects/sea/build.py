"""THE SEA. He beats the boards with his tail; the water comes in between them from all four edges, a step nearer with every beat, and stops where his weight keeps the floor up. Then the sea comes over the floor, and stops at the same line. Answer: in close to him (six ticks)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *
SEA2B, SEA3B = h(35,3,38), h(35,3,43); IN = 4.36*128; EX, EZ = 8.5*128-6, 7.5*128-6; N = 44
def edge(k, u):
    """round the floor: k of N, u 0 at the safe line, 1 at the edge of the boards"""
    a = tau*k/N; s, c = sin(a), cos(a); o = min(EX/max(abs(s),1e-6), EZ/max(abs(c),1e-6)); return (IN*(1-u)+o*u)*s, (IN*(1-u)+o*u)*c
f, g = new('seep'); R = random.Random(5); B = [1., .74, .5, .24, 0.]; J = {(i,k): (0 if i in (0,4) else R.uniform(-.035,.035)) for i in range(5) for k in range(N)}
P = lambda i, k, y, du=0.: f.v(edge(k % N, B[i]+J[i,k % N]+du)[0], y, edge(k % N, B[i]+J[i,k % N]+du)[1], new=True)
for i in range(4):
    f.part('film','floor').glow(f'a{i}', 250)
    for k in range(N): q = [P(i,k,5),P(i,k+1,5),P(i+1,k+1,5),P(i+1,k,5)]; c = (SEA2B,SEA2B,SEA3B,SEA3B)[i]; up(f,q[0],q[1],q[2],c); up(f,q[0],q[2],q[3],c)
    f.part('foam','floor').glow(f'r{i}', 250)
    # its front: no even ring, or the dry floor looks like the mark (one of two readers took it so): foam that runs out behind the front in tongues, and gaps in it
    for k in range(N):
        if (k*7+i*3) % 5 == 4: continue
        L0, L1 = .03+.10*((k*13+i*5) % 7)/6, .03+.10*((k*13+13+i*5) % 7)/6; m = .05+.08*((k*11+i) % 5)/4; q = [P(i+1,k,10,.004),P(i+1,k+1,10,.004),P(i+1,k+1,10,L1*.5+.02)]; mid = [(P(i+1,k,10,m)),(P(i+1,k,10,L0*.5+.02))]; c = FOAM if (k+i) % 3 else FOAM2; up(f,q[0],q[1],q[2],c); up(f,q[0],q[2],mid[1],c); up(f,mid[1],q[2],mid[0],FOAM2)
    f.part('light','floor').glow(f's{i}', 250)
    for r_ in (.3,.78):          # and seas behind it, one after another, that run the same way
        u = B[i]*(1-r_)+B[i+1]*r_
        for k in range(N):
            if (k*5+int(r_*20)+i) % 3 == 0: continue
            a0, a1 = edge(k+.08,u+.012*math.sin(k)), edge(k+.92,u+.012*math.sin(k+1)); b0, b1 = edge(k+.2,u+.035+.01*math.sin(k*2)), edge(k+.8,u+.035); q = [f.v(a0[0],9,a0[1]),f.v(a1[0],9,a1[1]),f.v(b1[0],9,b1[1]),f.v(b0[0],9,b0[1])]; up(f,q[0],q[1],q[2],SEAL); up(f,q[0],q[2],q[3],SEAL)
BEAT = (30,66,102,138)
def pose(t):
    p = {}
    for i, b in enumerate(BEAT): p[f'a{i}.fade'] = curve((0,0),(b,0),(b+8,-.75),(b+22,-.6),(182,-.78),(190,0))(t); n = BEAT[i+1] if i < 3 else 182; p[f'r{i}.fade'] = curve((0,0),(b,0),(b+4,-1),(n,-1),(n+6,0))(t); p[f's{i}.fade'] = 0 if t < b+6 or t > 184 else -.9 if (t+9*i) % 36 < 18 else -.35
    return p
finish(f, g, 'seep', pose, 190, 2)
# the blow: one great curling sheet from every side; it is as wide as the inn and closes to the line
f, g = new('wave', ('ring',(0,0,0)), ('fall',(0,0,0))); M = 48; prof = [(1.34,0,SEA),(1.24,54,SEA2),(1.14,104,SEA3),(1.06,132,SEAL),(1.,128,FOAM),(.985,104,FOAM2)]          # (how far out against the line, height)
rr = random.Random(8); jag = [1+.09*sin(3*tau*k/M)+.07*sin(5*tau*k/M+1) for k in range(M)]; f.part('sheet','ring').glow('sheet', 60); f.apart = True
G = [[f.v(IN*q*sin(tau*k/M)*1.02, y*(jag[k] if j > 1 else 1), IN*q*cos(tau*k/M)*1.02) for k in range(M)] for j, (q, y, c) in enumerate(prof)]; G2 = [[f.v(f.P[i][0]*.975, f.P[i][1]-2, f.P[i][2]*.975, new=True) for i in r] for r in G]; f.apart = False
for j in range(len(prof)-1):
    for k in range(M): n = (k+1) % M; f.quad(G[j][k],G[j][n],G[j+1][n],G[j+1][k],prof[j+1][2],0); f.quad(G2[j][k],G2[j+1][k],G2[j+1][n],G2[j][n],prof[max(1,j)][2],0)
f.__dict__.setdefault('_up', set()).update(range(len(f.F)))
D = []
for k in range(28): a = tau*k/28+rr.uniform(-.08,.08); r = IN*1.04; c = (r*sin(a),110,r*cos(a)); g.joint(f'd{k}','floor',c); f.part('drops',f'd{k}').glow('drops',40); s = rr.uniform(7,15); drop(f,(c[0],c[1]-s*1.5,c[2]),(c[0],c[1]+s,c[2]),s,(FOAM2,SEAL,FOAM)[k % 3],n=5); D.append((a,rr.uniform(20,70),rr.uniform(40,120),rr.uniform(20,30)))
f.part('wash','floor').glow('wash', 250)          # what lies on the boards behind it, and runs off again
Q = lambda k, u, y: f.v(edge(k % N,u)[0],y,edge(k % N,u)[1],new=True)
for k in range(N):
    for u0, u1, c in ((1.,.55,SEA2),(.55,.05,SEA3)): q = [Q(k,u0,6),Q(k+1,u0,6),Q(k+1,u1,6),Q(k,u1,6)]; up(f,q[0],q[1],q[2],c); up(f,q[0],q[2],q[3],c)
def pose(t):
    s = curve((0,1.86),(16,1.0),(24,1.02),(60,1.5), ease='sine')(t); y = curve((0,.35),(6,1.15),(14,1.2),(20,.75),(30,.18),(44,.04))(t); p = {'ring.scale': (s, y, s*.94 if s > 1.1 else s), 'sheet.fade': curve((0,0),(20,0),(42,1))(t), 'wash.fade': curve((0,0),(8,-.8),(26,-.75),(62,0))(t), 'drops.fade': curve((0,0),(34,0),(48,1))(t)}
    for k, (a, d, v, T) in enumerate(D): u = min(1,max(0,t-13)/T); p[f'd{k}.move'] = (-d*u*sin(a), v*4*u*(1-u)-106*u, -d*u*cos(a)); q = .02 if t < 13 or u >= 1 else 1; p[f'd{k}.scale'] = (q,q,q)
    return p
finish(f, g, 'wave', pose, 64, 2)
asset('The sea', {'seep': dict(peers=[1446,2335,3416], contrast=0, area=True), 'wave': dict(peers=[1600,3255,1556], area=True, contrast=30)}, dict(caster='../../boss/low', seq=[['swell_warn',0],['swell',180]], distance=3, play=[['seep',0,'caster'],['wave',180,'caster']], land=192, dist=2600))
