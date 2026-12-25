"""One set of paints: cold wet stone in one hue, turquoise water, a little old gold. The sun himself is the only warm thing here."""
from osrskit.colour import hsl as h
# stone: hue 27 to 30 (green blue), saturation 1. K = joints and shadow
K = h(31, 1, 17)
FLOOR = [h(31, 1, 34), h(31, 1, 35), h(30, 1, 35), h(30, 1, 36)]
SIDE = h(32, 1, 26)
MOULD, MOULDD = h(33, 1, 22), h(33, 2, 17)
RIM = [h(30, 1, 25), h(30, 1, 28), h(29, 1, 31)]
HAND = [h(33, 1, 55), h(34, 1, 47), h(35, 1, 35), h(36, 1, 22)]                       # back, corners, sides, under
NAIL = h(33, 1, 66)
FACE = [h(36, 1, 66), h(37, 1, 56), h(38, 1, 46), h(38, 1, 35), h(39, 1, 20)]
LID, LIDD = h(29, 4, 44), h(29, 4, 32)
WALL = [h(32, 1, 11), h(31, 1, 16), h(31, 1, 20), h(30, 1, 22), h(29, 1, 27), h(29, 1, 29)]
CARVE = [h(31, 1, 34), h(33, 1, 40), h(30, 1, 28)]                                       # what is carved on the frieze: her hands, her phases, worn
SUNW = h(8, 2, 29)                                                                  # the sun there, once gilded
K2 = h(31, 1, 10)
EARTH = [h(14, 1, 9), h(14, 1, 10), h(16, 1, 11)]
WATER = [h(29, 5, 29), h(29, 5, 24), h(30, 5, 19), h(30, 5, 15), h(31, 4, 12), h(31, 4, 10), h(32, 3, 7), h(32, 3, 6), h(32, 2, 5)]
GOLD, GOLDL, GOLDD = h(8, 5, 52), h(8, 5, 68), h(7, 5, 36)
MOSS = [h(20, 2, 20), h(19, 3, 23), h(18, 3, 28)]
ROOT = [h(9, 2, 11), h(9, 2, 15), h(10, 2, 20)]
LEAF = [h(20, 3, 10), h(19, 3, 14), h(18, 3, 19)]
BURN, BURND = h(6, 1, 13), h(6, 1, 8)
EYE = h(32, 3, 104)
