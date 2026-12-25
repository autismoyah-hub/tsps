"""Which tiles the fall strikes, seen from the tile the mark is put on: every tile of which he covers 45 of 100 parts or more as he will lie (the outline of his old shadow). A server puts one seep on each."""
OUT = [(0, -250), (84, -232), (170, -196), (300, -128), (352, -50), (318, 30), (190, 78), (86, 128), (36, 190), (0, 210)]; OUT = OUT + [(-x, b) for x, b in OUT[-2:0:-1]]
def inside(x, y):
    r = False
    for (a, b), (c, d) in zip(OUT, OUT[1:] + OUT[:1]):
        if (b > y) != (d > y) and x < (c - a) * (y - b) / (d - b) + a: r = not r
    return r
part = lambda i, j: sum(inside((i + a / 8) * 128, (j + b / 8) * 128) for a in range(-3, 4) for b in range(-3, 4)) / 49
TILES = [(i, j + 1) for j in range(-3, 4) for i in range(-3, 4) if part(i, j) >= .45]
if __name__ == '__main__':
    for j in range(4, -4, -1): print(''.join('#' if (i, j) in TILES else '.' for i in range(-4, 5)))
    print(len(TILES))
