"""The board over the hearth, small, at the end of his bar, and on it the fish: the boss himself, laid flat and seen from the side, in the size of the story. 4 units to a pixel."""
import sys, math, json, numpy as np; from pathlib import Path
from osrskit.drawn import Plate; from osrskit.model import Model; from osrskit.colour import hsl as h
from osrskit.asset import read_clip
from osrskit.codec import animlib as A
B = Path(__file__).resolve().parent.parent/'boss'; K = 4; BLACK = h(0,0,5); OAK, OAK2, OAKL, BRASS, BRASS2 = h(5,4,26), h(5,4,17), h(6,4,38), h(7,6,60), h(7,6,42)
OUT = [(-29,0),(-26,-8),(-19,-13),(-7,-12),(7,-12),(19,-13),(26,-8),(29,0),(26,8),(19,13),(7,12),(-7,12),(-19,13),(-26,8)]
def board(p):
    p.face([(x*1.05,y*1.09) for x, y in OUT], BLACK, z=0); p.block(OUT, OAKL, edge=2.2, up=3, z=1, side=OAK2); p.face([(x*.84,y*.78) for x, y in OUT], OAK, z=4.4, tip=0)
    p.block([(-8,6.2),(8,6.2),(8,9.8),(-8,9.8)], BRASS, edge=.8, up=1.2, z=4.6, side=BRASS2); [p.face([(q*12-1,-1),(q*12+1,-1),(q*12+1,1.4),(q*12-1,1.4)], h(0,0,34), z=5) for q in (-1,1)]
def fish(long, key=20):
    """so many pixels from the bill to the tail"""
    m = Model.load(B/'model.bin'); c = read_clip(B/'clips/fall'); V = np.array(m.posed(*c['frames'][key]), float); F = m.F; al = np.array(m.d['alpha'] or [0]*len(F)); keep = np.array([al[i] < 200 for i in range(len(F))]); C = np.array(m.C)
    use = np.unique(F[keep]); lo, hi = V[use].min(0), V[use].max(0); s = long/(hi[2]-lo[2]); mid = (lo+hi)/2; Q = np.stack(((V[:,2]-mid[2])*s, (V[:,1]-mid[1])*s-1.5, V[:,0]*s), 1); Q[:,0] -= max(0, long-62)*.55; return Q, F[keep], C[keep], s
def make(name, long):
    p = Plate(soft=True); board(p); base = Model.new(p.V, p.F, p.C, [0]*len(p.V), flat=p.flat)
    if long:
        Q, F, C, s = fish(long); near = 9+Q[:,2].max()*0
        # a dark edge round it, as the game's round signs have: the same shape, black, a pixel larger all round, behind it
        area = [abs((Q[b][0]-Q[a][0])*(Q[c_][1]-Q[a][1])-(Q[b][1]-Q[a][1])*(Q[c_][0]-Q[a][0]))/2 for a, b, c_ in F]; big = F[np.array(area) > max(.25, .0009*long*long)]; V2, F2, C2 = [], [], []
        for dx, dy in ((1.1,0),(-1.1,0),(0,1.1),(0,-1.1)):
            n = len(V2); V2 += [(round((x+dx)*K), round((y+dy)*K), round(-(7+(z+30*s*0)*.02)*K)) for x, y, z in Q]; F2 += [(a+n,b+n,c+n) for a, b, c in big]; C2 += [BLACK]*len(big)
        seen = np.array(area) > .02; top = Model.new([(round(x*K), round(y*K), round(-(10+z)*K)) for x, y, z in Q], [tuple(f) for f in F[seen]], [int(c) for c in C[seen]], [0]*len(Q)); rim = Model.new(V2, F2, C2, [0]*len(V2), flat=[1]*len(F2)); base = Model.combine([base, rim, top])
    base.d['face_skins'] = None; base.save(name+'.bin'); print(name, len(base.F))
def snapped():
    """he got away: the board as it was, and a line that ends in the air"""
    p = Plate(soft=True); board(p); P_ = [(-12,-1),(-9,4),(-3,2),(2,-4),(7,-3)]
    for (a, b), (c, d) in zip(P_, P_[1:]): n = np.array((-(d-b), c-a), float); n /= np.linalg.norm(n); p.face([(a+n[0]*.6,b+n[1]*.6),(c+n[0]*.6,d+n[1]*.6),(c-n[0]*.6,d-n[1]*.6),(a-n[0]*.6,b-n[1]*.6)], h(8,1,88), z=7)
    p.save('gone.bin')
SIZES = [('fish0',13),('fish1',26),('fish2',40),('fish3',40),('fish4',13),('fish5',62),('fish6',78)]          # the last grows to the left: at 84 across the bar it hid his health when that was lowest (four of four judges)
if __name__ == '__main__':
    for n, l in SIZES: make(n, l)
    snapped()
