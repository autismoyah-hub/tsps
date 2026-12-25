"""The smallest file that gives a whole animal: a hoofed one on four legs, one tile, three paints, 468 triangles. Not a good design: copy the folder, change the numbers.
osrs.py build FOLDER, then osrs.py board FOLDER. Places are (x, up, back): the head points to minus back, a player is 190 high, a tile 128."""
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h                      # hue 0 to 63, saturation 0 to 7, lightness 0 to 127
HIDE, DARK, PALE = h(5, 3, 34), h(5, 2, 14), h(6, 2, 50)
s = Skin()


def cut(back, half): return s.cut([(x, up, back) for x, up in half])      # half a section from the ridge to the keel; the other half is mirrored


s.part('body')
T = [cut(-34, [(0, 82), (9, 79), (14, 66), (11, 49), (0, 43)]), cut(-16, [(0, 86), (11, 82), (17, 64), (12, 45), (0, 40)]),
     cut(8, [(0, 80), (9, 77), (14, 62), (12, 44), (0, 39)]), cut(26, [(0, 84), (11, 80), (15, 65), (10, 49), (0, 45)]), cut(44, [(0, 76), (7, 73), (10, 63), (7, 54), (0, 51)])]
hide = [HIDE, HIDE, HIDE, PALE]                            # one colour a strip, from the ridge down
s.between(T[0], T[1], hide, skip=(2,)); s.between(T[1], T[2], hide); s.between(T[2], T[3], hide); s.between(T[3], T[4], hide, skip=(2,))      # strip 2 stays open where a leg comes out
s.fan(T[4], (0, 68, 50), HIDE)
s.part('head')
H = [cut(-50, [(0, 104), (6, 101), (8, 90), (6, 78), (0, 73)]), cut(-60, [(0, 112), (8, 109), (9, 98), (6, 87), (0, 85)]), cut(-80, [(0, 100), (5, 98), (6, 91), (4, 85), (0, 84)])]
s.between(T[0], H[0], hide); s.between(H[0], H[1], HIDE); s.between(H[1], H[2], HIDE); s.fan(H[2], (0, 92, -84), DARK)
for side in (1, -1):
    s.part('ear'); s.limb([((side * 12, 113, -57), 4, 2), ((side * 19, 118, -54), 2, 1)], DARK, ridge=(0, 0, -1), sides=4, start=s.hole((side * 8, 109, -60), 3))
    for cuts, back, hind in ((T[0:2], -26, False), (T[3:5], 34, True)):
        s.part('leg'); s.leg('hoof', (side * 9, 46, back), (side * 8, 0, back), start=s.opening(side, cuts, 2), hind=hind, col=HIDE, foot=DARK)
m = s.finish(); m.save('model.bin'); print(len(s.F), 'triangles')
