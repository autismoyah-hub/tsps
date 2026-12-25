"""A saddle-backed tapir on the boar's skeleton (npc 11066). Places are (x, up, back); the head points to minus back."""
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
from osrskit import skeleton
BLACK, COAL, LIT = h(6, 1, 20), h(6, 1, 14), h(6, 1, 27)
WHITE, CREAM, SHADE = h(7, 1, 68), h(8, 1, 78), h(7, 1, 55)
NOSE, EAR, EYE = h(3, 2, 26), h(4, 2, 36), h(6, 4, 46)
s = Skin()


def cut(back, half): return s.cut([(x, up, back) for x, up in half])


black = [LIT, BLACK, BLACK, BLACK, COAL]
white = [CREAM, WHITE, WHITE, SHADE, COAL]
s.part('body')
A = cut(-27, [(0, 76), (10, 73), (17, 63), (18, 50), (12, 38), (0, 33)])
B = cut(-14, [(0, 85), (14, 80), (23, 67), (23, 49), (15, 33), (0, 29)])
C = cut(0, [(0, 83), (15, 79), (23, 65), (23, 46), (16, 31), (0, 27)])
D = cut(14, [(0, 85), (16, 80), (25, 65), (25, 45), (17, 28), (0, 24)])
E = cut(31, [(0, 89), (15, 84), (24, 69), (24, 50), (14, 34), (0, 30)])
F = cut(46, [(0, 85), (14, 79), (22, 64), (20, 47), (11, 36), (0, 34)])
G = cut(56, [(0, 70), (8, 67), (12, 58), (11, 48), (6, 43), (0, 42)])
s.between(A, B, black, skip=(3,)); s.between(B, C, black, skip=(3,)); s.between(C, D, white); s.between(D, E, white)
s.between(E, F, white, skip=(3,)); s.between(F, G, [CREAM, WHITE, SHADE, COAL, COAL])
s.fan(G, (0, 58, 61), COAL)
s.part('tail'); s.limb([((0, 64, 58), 3, 3), ((0, 55, 65), 1, 1)], BLACK, sides=4, start=s.hole((0, 58, 61), 3), end='cap')

s.part('head')
H = [cut(-38, [(0, 77), (9, 74), (15, 64), (15, 50), (10, 39), (0, 36)]),
     cut(-49, [(0, 75), (9, 73), (14, 63), (11, 52), (6, 46), (0, 45)]),
     cut(-59, [(0, 65), (5, 63), (8, 57), (7, 51), (4, 48), (0, 48)])]
s.between(A, H[0], black); s.between(H[0], H[1], [LIT, BLACK, BLACK, COAL, COAL]); s.between(H[1], H[2], [LIT, BLACK, COAL, COAL, COAL])
# the short trunk, hanging from the nose
s.limb([((0, 55, -64), 7, 7), ((0, 50, -69), 5.5, 5.5), ((0, 42, -73), 4.5, 4.5), ((0, 34, -72), 4, 3)], [BLACK, BLACK, NOSE], ridge=(0, 1, -1), sides=6, stagger=False, start=H[2], end='cap')
for side in (1, -1):
    s.part('ear'); s.limb([((side * 11, 78, -42), 7, 3), ((side * 14, 84, -40), 5, 2.5), ((side * 14, 88, -39), 2, 2)], [EAR, CREAM], ridge=(0, 0, 1), sides=4, start=s.hole((side * 9, 73, -40), 6), end='cap')
    s.part('head'); s.decal([(side * 12.6, 66, -51), (side * 11.6, 69, -47), (side * 12.8, 66, -43), (side * 12, 64, -47)], CREAM, (side, .35, -.45), .8)
    s.decal([(side * 12.8, 66.5, -49), (side * 12.4, 68, -47), (side * 13, 66.5, -45), (side * 12.6, 65, -47)], COAL, (side, .35, -.45), 1.8)

s.part('jaw')
R = [s.ring((0, 44, -60), 3, 2, 6, axis='back'), s.ring((0, 43, -51), 5, 3, 6, axis='back'), s.ring((0, 42, -40), 7, 4, 6, axis='back')]; s.tube(R, [NOSE, COAL]); s.cap(R[0][::-1], NOSE)

for side in (1, -1):
    for cuts, back, x, hind in (((A, B, C), -13, 19, False), ((E, F), 43, 16, True)):
        s.part('legH' if hind else 'legF')
        s.leg('hoof', (side * 17, 47 if hind else 52, 42 if hind else -13), (side * x, 0, back), start=s.opening(side, list(cuts), 3), hind=hind, thick=1.4 if hind else 1.7,
              col=BLACK, foot=COAL, bends=(.54, .33) if hind else (.37, .17))

skeleton.wear(s, 11066, {'jaw': [23]})
m = s.finish(); skeleton.face_labels(m, 11066); m.save('model.bin'); print(len(s.F), 'triangles')
