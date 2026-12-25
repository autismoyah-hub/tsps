"""Trunkless: two stone legs broken off at the knee, and nothing above. One stone, few planes; the break and the cracks are cut as form. The right one is cracked through."""
import math, sys
sys.path.insert(0, '.')
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
import rig as RIG
A, B, C, D = h(12,0,48), h(12,0,43), h(12,0,53), h(12,0,37); K = h(12,0,23); F = h(12,0,62)      # stone: ground tone, two near it, its shade; the bottom of a crack; the fresh break
s = Skin(); s.glow('stone', 0); X = RIG.X
# ---- column: level sections, ten points from the shin's edge round the outside to the calf and back along the inside
ANG = [0,34,72,108,144,180,216,252,288,326]
def ring(q, u, out, inn, f, b, z, lab, d=0, x=0):
    P = []
    for i, a in enumerate(ANG):
        t = math.radians(a); w = out if a < 180 else inn; e = f if (a < 90 or a > 270) else b; k = [1.1,.93,1,.99,.93,1.03,.94,1,.98,.9][i]
        P.append(s.v(q*(X + x + w*math.sin(t)*k), u[i] if isinstance(u, (list, tuple)) else u + d*math.cos(t), z - e*math.cos(t)*k, lab))
    return P
def skin(q, a, b, col, turn=None): s.between(a, b, (lambda k: col[k % len(col)]) if isinstance(col, (list, tuple)) else col, both=False, turn=turn) if q > 0 else s.between(a[::-1], b[::-1], (lambda k: col[(8-k) % len(col)]) if isinstance(col, (list, tuple)) else col, both=False, turn=turn)
def shut(q, loop, tip, col): s.fan(loop if q > 0 else loop[::-1], tip, col)
for q, N in ((1,'L'),(-1,'R')):
    s.part('column','shin'+N); lab = 'shin'+N
    L = [ring(q,62,50,48,46,54,16,lab), ring(q,112,49,51,46,50,16,lab,6), ring(q,150,45,45,44,46,18,lab), ring(q,236,58,54,50,66,22,lab,-8)]
    W = [[A,A,B,B,A,A,B,B,A,A],[A,A,A,B,B,B,B,A,A,A],[A,A,A,A,B,A,A,A,A,C]]
    for a, b, c in zip(L, L[1:], W): skin(q, a, b, c)
    if q > 0:                                             # the whole one: calf, hollow under the knee, half the knee; broken off slanting to the back
        M = [ring(q,318,76,68,56,92,24,lab,-6), ring(q,398,66,62,62,70,20,lab,4), ring(q,[446,440,436,428,430,424,430,440,446,450],74,68,80,64,14,lab)]
        skin(q, L[-1], M[0], [A,A,B,A,A,A,B,A,A,A]); skin(q, M[0], M[1], [A,C,A,B,B,A,B,A,A,A]); skin(q, M[1], M[2], [C,A,A,B,D,B,B,A,A,A])
        T = ring(q,[498,512,476,446,452,434,462,470,512,520],68,60,72,58,14,lab); skin(q, M[2], T, [A,A,A,B,B,B,B,A,C,C])
        for i, c in ((1,F),(4,F)): pass
        s.part('break',lab); I = [s.v(q*(X+dx), u, z, lab) for dx, u, z in ((26,470,-22),(30,440,22),(-8,430,38),(-34,462,16),(-24,492,-26))]; at = [0,2,4,6,8]
        for k in range(5):
            a, b, c = T[at[k]], T[at[k]+1], T[(at[k]+2) % 10]; i, j = I[k], I[(k+1) % 5]; tri = [(a,b,i),(b,j,i),(b,c,j)]; [s.tri(*(t), [F,C,F,A,C][k] if n else F) for n, t in enumerate(tri)]
        s.tri(I[0],I[1],I[2],A); s.tri(I[0],I[2],I[3],C); s.tri(I[0],I[3],I[4],A)
    else:                                                 # the cracked one: the crack goes right round; what is over it can come off
        z0 = [300,322,296,318,338,306,290,322,334,312]; M = ring(q,z0,75,67,56,90,24,lab); skin(q, L[-1], M, [A,A,B,A,A,A,B,A,A,A]); s.part('inside',lab); shut(q, M, (-X,306,26), h(12,0,41))
        lab = 'topR'; s.part('column',lab); g = 7; Q = [ring(q,[u+g for u in z0],73,66,55,88,25,lab), ring(q,380,69,65,60,74,21,lab,4), ring(q,[424,418,414,410,402,406,412,418,430,428],75,69,78,64,15,lab), ring(q,[452,438,400+30,424,424,430,446,462,476,470],70,60,74,58,15,lab)]
        s.part('inside',lab); shut(q, Q[0][::-1], (-X,322,26), h(12,0,41)); s.part('column',lab)
        skin(q, Q[0], Q[1], [A,A,A,B,A,B,B,A,A,C]); skin(q, Q[1], Q[2], [A,A,B,B,D,B,A,A,A,A]); skin(q, Q[2], Q[3], [C,A,A,B,B,B,A,A,A,C])
        s.part('break',lab); T = Q[3]; I = [s.v(q*(X+dx), u, z, lab) for dx, u, z in ((22,430,-24),(26,414,20),(-10,428,36),(-34,452,14),(-20,456,-26))]; at = [0,2,4,6,8]
        for k in range(5):
            a, b, c = T[at[k]], T[at[k]+1], T[(at[k]+2) % 10]; i, j = I[k], I[(k+1) % 5]; tri = [(a,i,b),(b,i,j),(b,j,c)]; [s.tri(*(t), [C,F,F,C,A][k] if n else F) for n, t in enumerate(tri)]
        s.tri(I[0],I[2],I[1],C); s.tri(I[0],I[3],I[2],A); s.tri(I[0],I[4],I[3],F)
    # ---- foot: sections from the heel to the ball; seven points: ridge, outside, sole, inside
    s.part('foot','foot'+N); lab = 'foot'+N
    def ft(z, top, w, hi, r=0, x=0, in_=1.): P = [(r,top),(w*.62,top*.80),(w,hi),(w*.96,0),(-w*.9*in_,0),(-w*in_,hi),(-w*.6*in_,top*.84)]; P = [s.v(q*(X+x+a), u, z, lab) for a, u in P]; return P if q > 0 else P[::-1]
    S = [ft(84,52,34,22), ft(58,88,54,30), ft(-6,116,58,34), ft(-62,104,60,30,-6), ft(-104,68,68,26,-12), ft(-134,46,76,22,-16)]
    cc = lambda c: (lambda k: (c if q > 0 else c[5::-1]+c[6:])[k])
    for a, b, c in zip(S, S[1:], [[A,B,B,D,B,B,A],[A,B,B,D,B,A,A],[A,A,B,D,B,A,A],[C,A,B,D,B,A,C],[C,A,B,D,B,A,C]]): s.between(a, b, cc(c), both=False)
    s.cap(S[0][::-1], B); s.cap(S[-1], D)
    s.part('toe','toes'+N)
    for i, (x, w, ln, u) in enumerate(((-54,21,58,40),(-19,14,50,33),(9,13,44,30),(35,12,36,27),(58,13,27,25))):          # great toe on the inside
        def tr(z, w, t): P = [(0,t),(w*.85,t*.72),(w,0),(-w,0),(-w*.85,t*.76)]; return [s.v(q*(X+x+a), v, z, 'toes'+N, new=False) for a, v in (P if q > 0 else P[::-1])]
        a, b, c = tr(-124+abs(x)*.1, w*.95, u), tr(-134-ln*.55, w, u*.98), tr(-134-ln, w*.72, u*.55); k = [C,A,A,C,A][i]
        s.between(a, b, [k,B,D,B,k][0:5] and (lambda j, k=k: [k,B,D,B,k][j]), both=False); s.between(b, c, (lambda j, k=k: [k,B,D,B,k][j]), both=False); s.cap(c, B)
# ---- chips: a corner struck off flat
for at, d in (((X+58,236,22),(-9,0,0)), ((X+74,318,24),(-11,6,0)), ((-X-50,112,16),(8,0,0)), ((X-60,398,20),(12,-8,0)), ((-X+58,236,22),(-9,4,0))):
    v = min(range(len(s.P)), key=lambda i: math.dist(s.P[i], at)); s.move(v, *d)
def spall(at, d, col):
    v = min(range(len(s.P)), key=lambda i: math.dist(s.P[i], at)); s.move(v, *d)
    for i, f in enumerate(s.F):
        if v in f and s.part_of[i] == 'column': s.C[i] = col
spall((X+4,236,-31), (4,-4,17), C); spall((-X-70,380,30), (15,8,-4), C); spall((X-46,150,20), (10,0,4), C)
# ---- cracks: laid along the planes
s.part('crack','shinL'); s.crack([((X+46,486,-36),19),((X+56,440,-32),9),((X+48,424,-38),12),((X+52,366,-32),6),((X+44,346,-38),7),((X+48,262,-30),2)], K, (.75,.1,-.65), lift=2.5)
s.crack([((X+50,424,-36),8),((X+66,398,-20),5),((X+70,360,-8),2)], K, (.85,.1,-.5), lift=1.8)
s.part('crack','shinR'); s.crack([((-X+34,304,-22),11),((-X+36,276,-14),6),((-X+28,250,-20),7),((-X+32,214,-10),2)], K, (.7,0,-.7), lift=1.6)
R = RIG.rig(); R.pins(s); m = s.finish(R.numbers()); m.save('model.bin'); print(len(s.F))
