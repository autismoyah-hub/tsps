"""The fish's effects: sea water, and what he had swallowed. Times in client cycles (30 a tick), a tile is 128."""
import math, random, json, sys, pathlib
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
from osrskit.fxstock import drop, ball, chip
sin, cos, tau = math.sin, math.cos, math.tau
SEA, SEA2, SEA3, SEAL, FOAM, FOAM2 = h(36,3,27), h(36,3,34), h(35,2,45), h(34,2,66), h(34,1,92), h(34,1,80)
OAK, OAK2, OAKL = h(5,4,24), h(5,4,18), h(6,4,33); WEED, WEED2 = h(15,4,26), h(16,4,34); LEA, LEA2, SOLE, LINE = h(4,4,20), h(4,4,27), h(5,3,11), h(7,2,46)
def new(name, *joints):
    f, g = Fx(), Rig(name); g.joint('floor', None, (0,0,0))
    for j, p in joints: g.joint(j, 'floor', p)
    return f, g
def finish(f, g, name, pose, T, hold=2, loop=False, **seq): g.sampled(name, pose, T, hold, loop=loop, **seq); m = f.done(g); m.save(name+'.bin'); g.write('clips/'+name); print(name, len(m.F), 'faces')
def up(f, a, b, c, col, alpha=0): A, B, C = (f.P[i] for i in (a,b,c)); f.tri(a,b,c,col) if (B[2]-A[2])*(C[0]-A[0])-(B[0]-A[0])*(C[2]-A[2]) > 0 else f.tri(a,c,b,col)
def both(f, a, b, c, col): f.tri(a,b,c,col); A = [f.v(*f.P[i], new=True) for i in (a,b,c)]; f.tri(A[0],A[2],A[1],col)
ROT = [lambda x, z: (x,z), lambda x, z: (z,-x), lambda x, z: (-x,-z), lambda x, z: (-z,x)]          # drawn before him while he looks south; then west, north, east
def asset(name, parts, attack): json.dump(dict(name=name, kind='effect', build='build.py', parts={n: dict(dict(model=n+'.bin', clip=f'clips/{n}/{n}', ambient=40, contrast=20), **p) for n, p in parts.items()}, attack=attack), open('asset.json','w'), indent=0)
def boot(f, k=1.):
    """an old sea boot, sole down, its toe to minus z, about the middle of its shaft's foot; weed hangs out of it"""
    P = lambda *q: [(x*k, u*k, z*k) for x, u, z in q]; f.part('boot','thing').glow()
    ring = lambda u, z, rx, rz: [f.v(rx*k*sin(tau*i/8), u*k, (z+rz*cos(tau*i/8))*k) for i in range(8)]
    f.apart = True; S = [ring(-24,2,13,16), ring(-12,3,12,15), ring(8,5,12,14), ring(30,6,15,17), ring(32,6,16,18)]; f.apart = False
    for i, (a, b) in enumerate(zip(S, S[1:])): f.between(a, b, [LEA,LEA2,LEA,LINE][i], both=False)
    f.fan(S[-1], (0,14*k,6*k), SOLE); foot = lambda z, w, u0, u1: [f.v(x*k,u*k,z*k) for x, u in ((-w,u0),(-w*.9,(u0+u1)*.55),(-w*.4,u1),(w*.4,u1),(w*.9,(u0+u1)*.55),(w,u0))]
    f.apart = True; T = [foot(18,13,-34,-10), foot(-8,14,-34,-8), foot(-28,15,-34,-14), foot(-44,13,-34,-20), foot(-52,7,-33,-26)]; f.apart = False
    for a, b in zip(T, T[1:]): f.between(a, b, LEA, both=False)
    f.cap(T[0], LEA); f.cap(T[-1][::-1], LEA2); f.part('sole','thing'); f.board((0,-41*k,-16*k),(29*k,7*k,72*k),SOLE,chamfer=2*k); f.board((0,-49*k,10*k),(25*k,9*k,20*k),SOLE,chamfer=2*k)
    f.part('weed','thing')
    for a, b, bend, c in (((-6,28,8),(-30,-2,26),(-14,10,0),WEED2),((8,28,2),(26,6,-14),(10,14,0),WEED),((0,28,14),(6,-10,40),(0,12,8),WEED2)): f.tongue(tuple(k*q for q in a), tuple(k*q for q in b), 4.5*k, c, n=4, bend=tuple(k*q for q in bend))
def anchor(f, k=1.):
    """the inn's own kind of anchor, small, a rag of weed on it; its stock to plus z"""
    I, I2 = h(0,0,20), h(0,0,30); f.part('iron','thing').glow(); f.beam((0,0,46*k),(0,0,-44*k),9*k,9*k,I,chamfer=2*k); f.beam((-34*k,0,34*k),(34*k,0,34*k),8*k,8*k,OAK,chamfer=2*k)
    for q in (-1,1): f.beam((0,0,-44*k),(q*30*k,0,-34*k),9*k,8*k,I,taper=.8); f.beam((q*28*k,0,-36*k),(q*42*k,0,-10*k),8*k,7*k,I,taper=.5); f.beam((q*32*k,0,-18*k),(q*48*k,0,-22*k),15*k,4*k,I2,taper=.5)
    f.rope([(9*k*sin(tau*i/8),0,(54+9*cos(tau*i/8))*k) for i in range(9)], 2.4*k, I2); f.part('weed','thing')
    for a, b, bend, c in (((0,4,-30),(-26,-14,-4),(-8,16,0),WEED2),((4,2,0),(24,-20,22),(8,12,0),WEED),((-20,3,34),(-34,-26,48),(-6,8,0),WEED2)): f.tongue(tuple(k*q for q in a), tuple(k*q for q in b), 4*k, c, n=4, bend=tuple(k*q for q in bend))
def spray(f, g, name, n, r0, r1, hi, seed, size=(4,9), y0=40):
    """n drops, each on a joint of its own; -> pose(t)"""
    R = random.Random(seed); C = []
    for i in range(n):
        a = tau*i/n+R.uniform(-.25,.25); c = (r0*sin(a), y0+R.uniform(-30,40), r0*cos(a)); g.joint(f'{name}{i}','floor',c); s = R.uniform(*size); f.part(name, f'{name}{i}').glow(name, 40); drop(f, (c[0],c[1]-s*1.4,c[2]), (c[0],c[1]+s*1.1,c[2]), s, (SEAL,FOAM2,SEA3)[i % 3], n=5); C.append((a, R.uniform(.55,1)*r1, R.uniform(.5,1.1)*hi, R.uniform(18,28), c[1]))
    def pose(t):
        p = {}
        for i, (a, d, v, T, y) in enumerate(C): u = min(1.25, max(0, t)/T); w = 1-(1-min(1,u))**1.6; p[f'{name}{i}.move'] = (d*w*sin(a), max(-y+4, v*4*u*(1-u)*.9-y*u*.8), d*w*cos(a)); s = .02 if t < 0 or u >= 1.25 else 1 if u < 1 else .5; p[f'{name}{i}.scale'] = (s,s,s)
        return p
    return pose
