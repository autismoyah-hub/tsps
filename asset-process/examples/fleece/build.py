"""A shaggy fleece the way the game's own shaggy sheep (2788), ram (1265) and yak (5816) have it: craft/creature.md, "Coat". Take the coat, not the animal: head and legs are only there to hold it up.
1 the body itself is the coat: no ball, a curtain that falls straight from the edge of the back to the knees, closed underneath a little higher and dark;
2 one paint a height, palest on the back, 8 to 14 steps darker each time, darkest under the hem; every other section stands a little lower, so no border between two tones is a straight line;
3 three rows of locks, one face each, in the tone ABOVE them (`s.shag`), unequal, some left out; 4 a ragged hem of the same locks, dark behind."""
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
W = [h(7, 1, 86), h(8, 1, 74), h(8, 1, 62), h(7, 1, 50), h(7, 1, 30)]          # the five tones, from the back down to the shadow under the hem
FACE, HORN, HOOF = h(8, 2, 26), h(8, 3, 30), h(7, 1, 10)
s = Skin(); s.part('fleece')
#        back  ridge  half as wide  where the hem hangs
ROWS = [(-112, 178, 42, 90), (-94, 196, 64, 64), (-60, 204, 78, 48), (-24, 192, 80, 54), (12, 186, 78, 44), (48, 198, 82, 52), (84, 208, 80, 42), (114, 194, 64, 56), (134, 170, 38, 78)]
T = []
for i, (z, top, w, hem) in enumerate(ROWS):
    d, j, H = (8, -8)[i % 2], (0, 9, -5, 6, -8, 3, 8, -6, 0)[i], top - hem
    T.append(s.cut([(0, top, z), (w * .62, top - 7 + j * .4, z), (w * .98, top - .24 * H - d, z + j * .5), (w * 1.02, top - .54 * H + d, z), (w * .98, hem - d, z - j * .5), (w * .62, hem + 16, z), (0, hem + 22, z)]))
for i in range(8): s.between(T[i], T[i + 1], [W[0], W[0] if i % 3 == 1 else W[1], W[2], W[3], W[4], W[4]], skip=(5,) if i in (1, 6) else ())          # strip 5 stays open where a leg comes out
s.fan(T[-1], (0, 130, 144), W[2]); n = len(T[0])
for q in (1, -1):
    row = lambda k: [t[k if q > 0 else n - k] for t in T]          # one height of every section, front to rear
    s.shag(row(1), [30, 0, 46, 20, 0, 40, 26, 34], W[0], out=.16)
    s.shag(row(2), [38, 52, 0, 46, 30, 0, 50, 34], [W[0], W[1], W[1]], out=.12)
    s.shag(row(3), [0, 34, 48, 28, 0, 44, 32, 40], [W[2], W[1], W[2]], out=.08)
    s.shag(row(4), [28, 36, 22, 42, 30, 18, 38, 26], [W[2], W[3], W[3]], out=.02, lining=W[4])          # the hem
    side = lambda t: [t[k if q > 0 else n - k] for k in range(1, 5)]
    s.shag(side(T[0]), [22, 34, 26], [W[0], W[1], W[2]], out=.12); s.shag(side(T[-1]), [28, 40, 30], [W[1], W[1], W[2]], out=.12)
s.part('head')
N = [s.cut([(0, 184, -126), (22, 176, -126), (28, 148, -128), (18, 118, -126), (0, 110, -124)]), s.cut([(0, 190, -146), (17, 186, -148), (22, 164, -148), (14, 142, -146), (0, 136, -144)]), s.cut([(0, 178, -170), (12, 174, -171), (15, 158, -170), (11, 142, -166), (0, 139, -164)]), s.cut([(0, 158, -192), (9, 155, -192), (10, 146, -190), (7, 138, -186), (0, 137, -184)])]
s.bridge(T[0], N[0], W[1]); s.between(N[0], N[1], [W[1], FACE, FACE, FACE]); s.between(N[1], N[2], FACE); s.between(N[2], N[3], FACE); s.fan(N[3], (0, 146, -197), HOOF)
for q in (1, -1):
    s.part('horn'); s.limb([((q * 18, 184, -146), 9, 10), ((q * 38, 200, -130), 9, 10), ((q * 54, 180, -114), 8, 9), ((q * 53, 152, -122), 6, 7), ((q * 50, 142, -146), 4, 5), ((q * 57, 151, -164), 1, 1)], HORN, sides=5, start=s.hole((q * 17, 186, -148), 9))
    for i, z, hind in ((1, -76, False), (6, 98, True)): s.part('leg'); s.leg('hoof', (q * 34, 62, z), (q * 34, 0, z), start=s.opening(q, T[i:i + 2], 5), hind=hind, col=FACE, foot=HOOF, thick=1.5)
m = s.finish(); m.save('model.bin'); print(len(s.F), 'triangles')
