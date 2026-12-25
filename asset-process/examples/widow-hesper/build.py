"""Widow Hesper, who keeps watch at the ferry steps. Game parts, a sou'wester and a boathook of our own, and two clips of her own."""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import anim as N
from kitbits import *
from osrskit.asset import game, read_clip
from osrskit.model import Model

A = json.loads(Path('asset.json').read_text())
g = game()
PARTS = [g.model(m) for m in A['models'] if isinstance(m, int)]
f813, base = read_clip(813)['frames'][0]
G0 = f813['groups']
STOOP = {N.CHEST: [7, 0, 0], N.HEAD: [-5, 0, 0], 37: [-5, 0, 0]}        # 37: the cloak still hangs
B = N.add(G0, STOOP)                                                    # the pose she stands in
frame = lambda G: ({'groups': G, 'count': 57, 'base': 0, 'masks': {}}, base)

# ---- hat
s = Skin(); sowester(s); locks(s, 1, 9.8, 180, 164, -7, 4.5); s.finish({'hat': 1, 'locks': 1}, quiet=True).save('hat.bin')
# ---- boathook, upright in the hand in HER standing pose
body = Model.combine(PARTS)
ib = {k: [int(round(c)) for c in v] for k, v in B.items()}
held_pole(body, frame(ib), 'pole.bin', height=228., size=1.3, w=2.8)
pole = Model.load('pole.bin')
whole = Model.combine(PARTS + [Model.load('hat.bin'), pole])
V, L = whole.V, whole.L
P0 = N.tf(V, L, base, B)
ip = np.flatnonzero(L == 50); order = np.argsort(P0[ip, 1])
probe = ip[np.r_[order[:4], order[-12::3], order[len(order) // 3:len(order) // 3 + 4]]]          # foot, hook, grip
hand_r = np.flatnonzero(L == 27); head = np.flatnonzero(L == 1)


def head_target(P, rest):
    """A point given on the resting head, carried to where the head is now."""
    X = np.c_[V[head], np.ones(len(head))]; S = np.linalg.lstsq(X, P[head], rcond=None)[0]
    return np.r_[rest, 1] @ S


def plant_pole(G, ref=None, start=None):
    """Turn her right arm so that the boathook stays where it stood (or where the real clip had it)."""
    ref = P0[probe] if ref is None else ref
    G2, _ = N.solve(V, L, base, G, [N.RSH, N.REL, N.RWR], lambda P: (P[probe] - ref).ravel() / 3, start=start, reg=.08)
    return G2


def left_hand(G, hand, elbow, start, on_head=True):
    """hand, elbow: (x, up, back) on the resting figure; carried with the head (hand) and as they stand (elbow)."""
    P = N.tf(V, L, base, G)
    h = head_target(P, np.array([hand[0], -hand[1], hand[2]])) if on_head else np.array([hand[0], -hand[1], hand[2]])
    e = np.array([elbow[0], -elbow[1], elbow[2]], float)
    res = lambda Q: np.r_[(Q[L == 28].mean(0) - h), (Q[L == 23].mean(0) - e) * .35]
    G2, r = N.solve(V, L, base, G, [N.LSH, N.LEL], res, start=start, reg=.04)      # no wrist: it turns about the hand's own middle and pulls it off the arm
    G2[N.LWR] = list(G.get(N.LWR, [0, 0, 0]))
    miss = np.linalg.norm(N.tf(V, L, base, G2)[L == 28].mean(0) - h)
    return {j: G2[j] for j in (N.LSH, N.LEL, N.LWR)}, miss


# ---- the idle: she leans on the hook, lifts her hand to her brim, searches the water one way and the other, lets it fall, looks down
def trunk(cp=0, cy=0, hp=0, hy=0, breath=0):
    G = N.add(B, {N.CHEST: [cp, cy, 0], N.HEAD: [hp, hy, 0], N.CHEST_MOVE: [0, -breath, 0]})
    return G


T = dict(rest=trunk(), peer=trunk(3, 0, -2, 0), left=trunk(3, -14, -3, -11), right=trunk(3, 14, -3, 11), sigh=trunk(3, 0, 11, 0, -1), inh=trunk(-1, 0, -1, 0, 1), mid=trunk(1))
down = {j: B.get(j, [0, 0, 0]) for j in (N.LSH, N.LEL, N.LWR)}
seed = {N.LSH: [-60, 0, -10], N.LEL: [-90, 0, 0], N.LWR: [0, 0, 0]}
arm = dict(down=down)
arm['mid'], m1 = left_hand(T['mid'], (22, 140, -26), (34, 122, 0), {N.LSH: [-30, 0, 8], N.LEL: [-50, 0, 0], N.LWR: [0, 0, 0]}, on_head=False)
for k in ('peer', 'left', 'right'):
    arm[k], m = left_hand(T[k], (12, 187, -22), (33, 146, -12), seed)
    seed = arm[k]
    print(f'hand to brim ({k}): {m:.1f} units short')
# (cycle, trunk, left arm)
KEYS = [(0, 'rest', 'down'), (32, 'inh', 'down'), (60, 'rest', 'down'), (74, 'mid', 'mid'), (90, 'peer', 'peer'), (114, 'peer', 'peer'),
        (138, 'left', 'left'), (184, 'left', 'left'), (214, 'right', 'right'), (254, 'right', 'right'), (270, 'peer', 'peer'), (282, 'mid', 'mid'),
        (296, 'rest', 'down'), (316, 'sigh', 'down'), (352, 'sigh', 'down'), (372, 'rest', 'down')]
LEN = 384
KEYS.append((LEN, 'rest', 'down'))


def pose(t):
    for (a, ta, aa), (b, tb, ab) in zip(KEYS, KEYS[1:]):
        if a <= t < b or (t == b == LEN):
            u = (t - a) / (b - a); u = u * u * (3 - 2 * u)
            lerp = lambda x, y: [p + (q - p) * u for p, q in zip(x, y)]
            keys = set(T[ta]) | set(T[tb])
            G = {k: lerp(T[ta].get(k, [0, 0, 0]), T[tb].get(k, [0, 0, 0])) for k in keys}
            for j in (N.LSH, N.LEL, N.LWR): G[j] = lerp(arm[aa][j], arm[ab][j])
            return G


frames, lengths, last, cache = [], [], None, {}
start = {j: B.get(j, [0, 0, 0]) for j in (N.RSH, N.REL, N.RWR)}
for t in range(0, LEN, 4):
    G = pose(t)
    key = str({k: [int(round(c)) for c in v] for k, v in G.items() if k not in (N.RSH, N.REL, N.RWR, N.LSH, N.LEL, N.LWR)})
    if key not in cache:
        S = plant_pole(G, start=start); cache[key] = {j: S[j] for j in (N.RSH, N.REL, N.RWR)}
    start = cache[key]
    G.update(start)
    G = {k: [int(round(c)) for c in v] for k, v in G.items()}
    if G == last: lengths[-1] += 4
    else: frames.append(G); lengths.append(4); last = G
N.write('idle', frames, lengths, 1, loop_frames=len(frames))
print('idle', sum(lengths), 'cycles,', len(frames), 'keys')

# ---- the walk: the game's own walk with a staff (1146), the same stoop, the hook where the real walk carries it. 37: the cloak hangs back from her stoop, else the skirt comes out through it at every step (-9 did; seen in the client, 23 December, late)
w = read_clip(1146)
frames = []
for f, _ in w['frames']:
    ref = N.tf(V, L, base, f['groups'])[probe]
    G = N.add(f['groups'], {N.CHEST: [6, 0, 0], N.HEAD: [-4, 0, 0], 37: [-2, 0, 0]})
    ref = ref + (N.tf(V, L, base, G)[hand_r].mean(0) - N.tf(V, L, base, f['groups'])[hand_r].mean(0))
    ref[:, 1] = N.tf(V, L, base, f['groups'])[probe][:, 1]
    frames.append(plant_pole(G, ref=ref))
N.write('walk', frames, w['lengths'], 2, loop_frames=len(frames), stretch=True)
P = [N.tf(V, L, base, f) for f in frames]
print('walk', sum(w['lengths']), 'cycles; lowest point of the hook per key (game y, + is under the floor):', [int(p[L == 50, 1].max()) for p in P])
