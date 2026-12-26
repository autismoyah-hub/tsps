"""Where he may stand so that every blow can be left.  python osrs.py run fair.py  -> fair.json
lair.fair (the kit's) takes a mark fixed to the boss and convex. Two of ours are not of that kind: the SLAM lies on the player's own tile and the
FULL BREATH strikes everything OUTSIDE a circle. So the same question is asked here, with the same walking rules (eight ways, never through him, no corner cutting).
Distances in tiles. A middling player reacts in 1.2 s (2 ticks) and then runs 2 tiles a tick."""
import json, math, sys, pathlib
from collections import deque
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import land
from osrskit.lair import fair

SIZE = 4
SAFE = 600 / 128          # the full breath spares tiles whose middle is within this of his middle
WARN = dict(breath=5, slam=3)
REACT = 2
M = land.MID
# the fight is the round floor: the way in is closed behind the players (server data), so nothing is asked of its tiles
floor = {(x, y) for x in range(land.ROOM) for y in range(land.ROOM) if math.hypot(x + .5 - M, y + .5 - M) < land.FLOOR_R}


def bfs(start, goal, body):
    seen = {start: 0}; Q = deque([start])
    while Q:
        q = Q.popleft()
        if goal(q): return seen[q]
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                n = q[0] + a, q[1] + b
                if n in floor and n not in seen and n not in body and (n[0], q[1]) in floor and (q[0], n[1]) in floor:
                    seen[n] = seen[q] + 1; Q.append(n)
    return 99


def body(p): return {(p[0] + a, p[1] + b) for a in range(SIZE) for b in range(SIZE)}


def worst(p):
    B = body(p); cx, cy = p[0] + SIZE / 2, p[1] + SIZE / 2
    br, sl = 0, 0
    for t in floor - B:
        br = max(br, bfs(t, lambda q: math.hypot(q[0] + .5 - cx, q[1] + .5 - cy) <= SAFE, B))
        if br > 12: break
    for t in floor - B:                                     # out of the 3 x 3 square laid on the tile you stand on
        sl = max(sl, bfs(t, lambda q, t=t: max(abs(q[0] - t[0]), abs(q[1] - t[1])) > 1, B))
    return br, sl


spots = [(x, y) for x in range(land.ROOM) for y in range(land.ROOM)
         if body((x, y)) <= floor and math.hypot(x + 2 - M, y + 2 - M) <= 4.0]
table = {p: worst(p) for p in spots}
run = {k: 2 * (v - REACT) for k, v in WARN.items()}          # tiles a player can still run
ok = sorted(p for p, (br, sl) in table.items() if br <= run['breath'] and sl <= run['slam'])
print('places looked at', len(spots), ' fair', len(ok), ' steps allowed', run)
print('at his spawn', (int(M) - 2, int(M) - 2), table[(int(M) - 2, int(M) - 2)])
hist = {}
for br, sl in table.values(): hist[br] = hist.get(br, 0) + 1
print('breath: worst steps -> places', dict(sorted(hist.items())), ' slam worst', max(sl for br, sl in table.values()))
# and the kit's own lair.fair, where its shape of question fits: the slam's square for a target that stands 3 to 8 tiles off him (mark in tiles round its middle, ahead = that far)
square = [(-1.5, -1.5), (1.5, -1.5), (1.5, 1.5), (-1.5, 1.5)]
kit = {ahead: max(fair(ok, floor, SIZE, square, ahead).values()) for ahead in range(3, 9)}
print('lair.fair, slam square, most steps by distance of the target:', kit)
pathlib.Path('fair.json').write_text(json.dumps(dict(boss_size=SIZE, safe_radius_units=600, warn_ticks=WARN, react_ticks=REACT,
    stands_south_west_tiles=ok, spawn=[int(M) - 2, int(M) - 2], kit_lair_fair_slam={str(k): v for k, v in kit.items()}, worst_at_spawn=dict(breath=table[(int(M) - 2, int(M) - 2)][0], slam=table[(int(M) - 2, int(M) - 2)][1]))))
for y in range(int(M) + 3, int(M) - 8, -1):
    print(''.join('o' if (x, y) in ok else ('x' if (x, y) in table else '.') for x in range(int(M) - 7, int(M) + 4)))
