from osrskit.colour import hsl as h
HIDE, BACK, FOLD, DARK = h(33, 2, 36), h(33, 2, 30), h(33, 2, 24), h(33, 2, 14)
BELLY, MUZZLE, MUZZLE2 = h(7, 2, 52), h(3, 2, 52), h(3, 2, 42)
GUM, MAW = h(1, 4, 40), h(0, 5, 22)
IVORY, IVORY2, STAIN = h(8, 1, 92), h(7, 2, 78), h(6, 3, 56)
EYE, PUPIL, NAIL = h(8, 3, 74), h(0, 0, 4), h(7, 1, 58)
SAC, SAC2 = h(1, 5, 50), h(1, 5, 38)

PORE = h(3, 2, 22)
#          lit,           side,          shade,         belly,         under the belly
PAINTS = {'teal':  (h(33, 3, 38), h(33, 3, 32), h(34, 3, 25), h(7, 2, 52), h(7, 2, 42)),
          'slate': (h(36, 1, 44), h(36, 1, 40), h(36, 1, 25), h(7, 1, 62), h(7, 1, 48)),
          'rufous': (h(4, 3, 36), h(4, 3, 30), h(3, 3, 23), h(6, 2, 52), h(5, 2, 42)),
          'coal':  (h(34, 1, 28), h(34, 1, 22), h(34, 1, 16), h(6, 1, 46), h(6, 1, 34)),
          'dusk':  (h(34, 2, 31), h(34, 2, 25), h(35, 2, 18), h(6, 1, 50), h(6, 1, 36))}
PAINT_DEFAULT = 'slate'
HORN, HORN2 = h(6, 2, 50), h(5, 2, 34)
SHELL, BRISTLE = h(7, 1, 70), h(7, 2, 66)
PIT = h(6, 2, 40)
HALVE_DEFAULT, TWO_DEFAULT, LOWER_DEFAULT = '0', '0', '1'
