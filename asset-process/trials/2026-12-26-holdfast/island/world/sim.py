"""sim.py [BEAT ..]: the walk with the light on the island as it is laid: can it be done, how long at best, how often is one caught who minds nothing; every slide's end; the whole round alone (lamps, and the ninth in one quiet)"""
import sys; sys.path.insert(0, 'D:/work/_area/holdfast/world')
from island import *
WEST = lambda x, y: (x, y) in EDGE          # a wall between it and the tile to its west
def step(p, i, j):
    x, y = p; q = (x + i, y + j)
    if not ok(*q): return None
    if i and not j: return None if (WEST(*p) if i < 0 else WEST(*q)) else q
    if j and not i: return q
    a, b = step(p, i, 0), step(p, 0, j); return q if a and b and step(a, 0, j) and step(b, i, 0) else None
near = lambda p, g: p == (g[0] + (-1 if tuple(g) == tuple(NINTH['at']) else 1), g[1])          # one lights it from its lee
def leg(starts, goal, B, minds=True, cap=400):
    D = {}; Q = []; import heapq
    for (p, f), t in starts.items(): D[p, f] = (t, None); heapq.heappush(Q, (t, p, f))
    out = {}; best = None
    while Q:
        t, p, f = heapq.heappop(Q)
        if D[p, f][0] < t: continue
        if best is not None and t > best + B: break
        if near(p, goal): out.setdefault((p, f), t); best = best or t
        for i in (0, -1, 1):
            for j in (0, -1, 1):
                q = step(p, i, j) if i or j else p; g = (f + 1) % B
                if q is None or minds and (g == 0 or g >= B - SLOW) and q in OPEN and q not in LEE: continue
                if (q, g) not in D or D[q, g][0] > t + 1: D[q, g] = (t + 1, (p, f)); heapq.heappush(Q, (t + 1, q, g))
        if t > cap: break
    return best, out, D
START = (45, 33); SLOW = 0          # SLOW: how many ticks before the blow one wants to be in already (a hand and a line are late)
if __name__ == '__main__':
    print('open', len(OPEN - LEE), 'lee in the west', len(OPEN & LEE), 'grass', len(GRASS), 'things', len(P.rows))
    for B in map(int, sys.argv[1:] or [12, 14, 16]):
        prev, tot, legs = {(START, 0): 0}, 0, []
        for l in LAMPS[2:] + [NINTH]:
            b, out, _ = leg(prev, l['at'], B)
            if b is None: legs.append('NO WAY to %s' % (l['at'],)); break
            legs.append(b - tot); tot = b; prev = out
        caught = []
        for f0 in range(B):
            f, cur, n = f0, START, 0
            for l in LAMPS[2:]:
                b, out, D = leg({(cur, 0): 0}, l['at'], B, False); e = min(out, key=out.get); path = [e]
                while D[path[-1]][1]: path.append(D[path[-1]][1])
                for q, _ in path[::-1][1:]: f = (f + 1) % B; n += f == 0 and q in OPEN and q not in LEE
                cur = e[0]
            caught.append(n)
        print('beat', B, 'legs in ticks', legs, 'all', tot, f'{tot * .6:.0f} s; who minds nothing is caught', min(caught), 'to', max(caught))
    bad = []
    for x, y in OPEN - LEE:
        a = x
        while (q := step((a, y), 1, 0)) and a - x < 60:
            a += 1
            if q in LEE or q not in OPEN: break
        else:
            if not ((a, y) in LEE or (a, y) not in OPEN): bad.append((x, y, a))
    print('slides that end in no lee', len(bad), bad[:8])
