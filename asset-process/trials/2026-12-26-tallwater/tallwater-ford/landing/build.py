"""The landing: it still ends at the water, that is, in the air. Its shore end is minus back; the last plank is gone. Posts wet to WATER, like all that stood in the river."""
from osrskit.mass import Mass
from osrskit.colour import hsl as h
WATER = 91                                                      # it stands 13 up the foot of the bank: the same level as 104 in the bed
WET, DRY, TOP, TOP2, SIDE, CUT = h(5, 2, 17), h(5, 3, 28), h(6, 2, 50), h(6, 2, 45), h(6, 2, 34), h(6, 2, 58)
p = Mass(7); p.part('posts')
for x, z, hi, r, lean in ((-58, -250, 126, 11, (1, 0)), (61, -262, 131, 11, (2, 1)), (-60, -120, 134, 11, (2, 0)), (58, -112, 128, 11, (-2, 2)), (-58, 20, 138, 11, (-3, 2)), (62, 28, 170, 12, (3, -2)), (-54, 140, 176, 12, (4, 5)), (57, 150, 120, 11, (-6, 4))):
    k = WATER / hi; p.body((x, 0, z), [(0, r), (WATER, r*.92), (hi, r*.86)], 6, lambda b, j: WET if b == 0 else DRY, .8, lean=lean, top=CUT, turn=20)
p.part('beams')
for z in (-250, -116, 24, 144): p.beam((-66, 100, z), (66, 100 if z < 100 else 97, z + 3), 14, 13, SIDE)
p.part('planks'); z = -319
for k, (w, x, t) in enumerate(((35, -3, -1), (37, 2, 0), (33, 4, 1), (36, 0, 0), (34, 3, 1), (37, -2, -1), (33, 1, 1), (36, 2, 0), (34, -4, -2), (35, 0, 1), (33, 5, 2), (30, -14, -7))):
    if k != 9: p.board((x, 107, z + w/2), (142 if k < 11 else 112, 8, w - 3), SIDE, top=TOP if k % 2 else TOP2, turn=t)
    z += w + 1
m = p.finish(); m.save('model.bin'); print(len(m.F), 'faces', z)
