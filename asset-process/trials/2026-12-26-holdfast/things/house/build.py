"""A small low house on a bare windy northern island: a wedge of turf that comes down to the ground on the right and behind, a front of field stones
with one deep dark doorway, four boulders on the edge of the roof, a stone chimney. After picture.png."""
import math
import numpy as np
from osrskit.mass import Mass
from osrskit.colour import hsl as h
GRASS, GRASS2 = h(12, 3, 35), h(12, 3, 29)                   # the roof; its front bank, a tone darker
SOD, EARTH, DARK = h(5, 3, 26), h(5, 3, 18), h(6, 1, 3)      # the cut edge of the turf; the wall of earth under it; the doorway
STONE, STONE2, SIDE, JAMB = h(6, 0, 50), h(6, 0, 54), h(6, 0, 40), h(6, 0, 24)
p = Mass(4)
X = lambda x: -281 + (x + 281) * .88                          # the front was drawn 12% too wide for the slope beside it

# ---------------------------------------------------------------- the wedge: one closed skin, from the ground up
# upper edge of the turf all round (x, up, back); 0 to 3 lie over the doorway, 9 to 14 on the ground
S = [(X(-105), 253, -290), (X(-70), 254, -292), (X(-10), 253, -292), (X(30), 252, -290), (88, 247, -286), (134, 200, -258), (182, 132, -180), (222, 76, -84), (254, 32, 12),
     (280, 3, 98), (278, 3, 262), (176, 3, 308), (30, 3, 310), (-120, 3, 304), (-226, 3, 262), (-262, 52, 150), (-270, 130, 20), (-272, 205, -140), (-272, 245, -276), (-196, 254, -290)]
N = len(S); GROUND = range(9, 15)
low = lambda k: (S[k][0], 0, S[k][2]) if k in GROUND else (S[k][0] * 1.01, max(0, S[k][1] - 39), S[k][2] - (3 if k < 5 or k > 17 else 0))
# the wall of earth under it, set back; between 0 and 3 it goes in: that is the doorway
WALL = {0: (X(-104), -236), 1: (X(-92), -96), 2: (X(11), -96), 3: (X(23), -236), 4: (100, -240), 5: (126, -214), 6: (166, -144), 7: (206, -50), 8: (240, 40), 15: (-246, 146), 16: (-252, 20), 17: (-252, -136), 18: (-252, -236), 19: (-190, -240)}
p.part('turf')
foot = [p.v(WALL[k][0], 0, WALL[k][1]) if k in WALL else p.v(*low(k)) for k in range(N)]
under = [p.v(WALL[k][0], low(k)[1] + 6 if low(k)[1] > 6 else 0, WALL[k][1]) if k in WALL else p.v(*low(k)) for k in range(N)]
lip, edge = [p.v(*low(k)) for k in range(N)], [p.v(*q) for q in S]
for k in range(N):
    j = (k + 1) % N; inside = k in (0, 1, 2)
    p.quad(foot[k], foot[j], under[j], under[k], DARK if inside else EARTH, inside); p.quad(under[k], under[j], lip[j], lip[k], EARTH); p.quad(lip[k], lip[j], edge[j], edge[k], SOD, k % 2)
# the bank: from the edge to the break of the slope
B = [(-196, 280, -206), (-100, 289, -200), (0, 288, -196), (76, 282, -196), (122, 240, -148), (166, 180, -66), (204, 122, 26), (238, 66, 118), (254, 32, 216),
     (178, 62, 246), (60, 104, 220), (-70, 128, 196), (-176, 130, 130), (-226, 188, 10), (-238, 250, -128)]
brk = [p.v(*q) for q in B]
# the ridge: from the crown down to the far corner on the right
R = [(-150, 332, -92), (-104, 340, -84), (-48, 338, -70), (40, 304, -12), (122, 248, 70), (186, 178, 140), (224, 104, 200)]
rid = [p.v(*q) for q in R]
def stitch(A, C, col):
    """Two open strips of points, any count each, joined along the shortest way across."""
    P = np.array(p.P, float); i = j = 0
    while i < len(A) - 1 or j < len(C) - 1:
        a = np.linalg.norm(P[A[i + 1]] - P[C[j]]) if i < len(A) - 1 else 1e9; c = np.linalg.norm(P[A[i]] - P[C[j + 1]]) if j < len(C) - 1 else 1e9
        if a <= c: p.tri(A[i], A[i + 1], C[j], col); i += 1
        else: p.tri(A[i], C[j + 1], C[j], col); j += 1
e = lambda *k: [edge[i % N] for i in k]
stitch(e(18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29), brk[:8], GRASS2)                              # front and right, down to the ground
stitch(e(9, 10), brk[7:9], GRASS); stitch(e(10, 11, 12, 13, 14, 15, 16, 17, 18), brk[8:] + brk[:1], GRASS)
stitch(brk[:9], rid, GRASS); stitch(brk[8:] + brk[:1], rid[::-1], GRASS)

# ---------------------------------------------------------------- the stones of the front
def stone(outline, front, back, cut=11, tilt=(0, 0), col=STONE, soft=.93):
    """A field stone from its outline as one sees it from the front (x, up): back rim, front rim, and a face set in by `cut` that leans by `tilt`."""
    o = np.array([(X(x), u) for x, u in outline], float); c = (o.min(0) + o.max(0)) / 2; base = o[:, 1] < 1
    def ring(f, z, t=0):
        q = c + (o - c) * f; q[base, 1] = 0; d = (o - c) / np.maximum(1, np.ptp(o, axis=0) / 2)
        return [(x, max(0, u), z + t * (dx * tilt[0] + dy * tilt[1])) for (x, u), (dx, dy) in zip(q, d)]
    w = np.ptp(o, axis=0); f = 1 - 2 * cut / w; q = lambda z: [(x, 0 if b else u, y + dx * tilt[0] + dy * tilt[1]) for (x, u), b, (dx, dy), y in zip(c + (o - c) * f, base, (o - c) / (w / 2), [z] * len(o))]
    return p.solid([ring(soft, back), ring(1, front + cut * 1.5), q(front)], [SIDE, col])
p.part('stones', flat=True)
stone([(-281, 0), (-279, 46), (-252, 84), (-176, 88), (-112, 68), (-101, 0)], -309, -206, 13, (2, 7))
stone([(20, 0), (22, 56), (60, 78), (164, 80), (188, 58), (191, 0)], -309, -200, 13, (-2, 7))
stone([(-252, 84), (-268, 112), (-240, 164), (-172, 154), (-155, 124), (-178, 86)], -299, -210, 12, (3, 5))
stone([(-174, 82), (-178, 106), (-150, 141), (-102, 141), (-101, 70), (-126, 68)], -296, -226, 9, (2, 3))
stone([(20, 102), (22, 141), (66, 141), (84, 112), (80, 78), (28, 68)], -296, -226, 9, (-2, 3))
stone([(78, 122), (96, 158), (148, 158), (174, 138), (187, 104), (180, 77), (90, 76)], -299, -206, 12, (-3, 5))
stone([(-168, 146), (-160, 168), (-130, 178), (66, 177), (92, 168), (84, 142), (56, 136), (-146, 136)], -307, -228, 9, (0, -3), STONE2)
stone([(-236, 164), (-226, 194), (-196, 214), (-142, 217), (-124, 184), (-166, 156)], -300, -222, 11, (2, 5))
stone([(-120, 184), (-114, 206), (-66, 224), (10, 221), (34, 200), (24, 178), (-108, 178)], -302, -228, 11, (0, 6))
stone([(34, 186), (40, 206), (74, 218), (128, 206), (150, 180), (146, 158), (98, 160)], -300, -214, 11, (-2, 5))
p.part('door', flat=True); p.board((X(-101), 0, -248), (10, 142, 50), JAMB); p.board((X(20), 0, -248), (10, 142, 50), JAMB); p.board((X(-40), 0, -194), (108, 3, 194), DARK)

# ---------------------------------------------------------------- four boulders on the edge of the roof
p.part('boulders', flat=True)
for i, (x, s) in enumerate([(-204, .86), (-127, .82), (-51, .86), (26, .96)]):
    p.body((x, 246, -250), [(0, 41 * s, 36 * s), (24 * s, 46 * s, 40 * s), (46 * s, 37 * s, 32 * s), (58 * s, 20 * s, 18 * s)], 6, (STONE, STONE, STONE2), 3, turn=(14, 44, 2, 26)[i], lean=((5, 4), (-4, 6), (4, 3), (-4, 5))[i], rise=lambda j, k: -4 * math.cos(k * math.tau / 6 + i * 1.7) * (j > 1), bottom=False)

# ---------------------------------------------------------------- the chimney
p.part('chimney', flat=True); cx, cz = 96, 12
q = lambda r, u: [(cx - r, u, cz - r), (cx + r, u, cz - r), (cx + r, u, cz + r), (cx - r, u, cz + r)]
p.solid([q(50, 196), q(37, 316), q(31, 324), q(18, 324), q(18, 300)], lambda b, k: (STONE, STONE2, STONE2, DARK)[b], bottom=False, top=DARK)
m = p.finish(); m.save('model.bin'); P = np.array(p.P); print(len(m.F), 'faces', P.min(0), P.max(0))
