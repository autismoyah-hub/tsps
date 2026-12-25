"""Game colours: one 16-bit number = hue 0-63, saturation 0-7, lightness 0-127."""
import colorsys
import numpy as np


def hsl(h, s, l):
    """hue 0-63, saturation 0-7, lightness 0-127. Saturation 0 is NOT grey: it keeps a tint of its hue. 5 to 14 at 0 is stone, 0 pink, 16 to 28 greenish, from 30 on blue; hue 34 at saturation 1 is sky blue."""
    return (int(h) & 63) << 10 | (int(s) & 7) << 7 | (int(l) & 127)


def split(c):
    c = np.asarray(c, dtype=int)
    return c >> 10 & 63, c >> 7 & 7, c & 127


def lighter(c, d):
    """The same paint d steps lighter (minus: darker)."""
    h, s, l = (int(x) for x in split(c))
    return hsl(h, s, max(0, min(126, l + d)))


def rgb(c):
    """Unlit colour on screen, 0-255 (the client's 0.8 brightness curve)."""
    h, s, l = (int(x) for x in split(c))
    return tuple(int(round(255 * max(0, v) ** .8)) for v in colorsys.hls_to_rgb(h / 64 + 1 / 128, l / 128, s / 8 + 1 / 16))


def nearest(r, g, b):
    """The game colour whose unlit screen colour is nearest to an 8-bit RGB (for reading a concept picture)."""
    global _T
    if _T is None:
        _T = np.array([rgb(c) for c in range(65536)], float)
    return int(((_T - (r, g, b)) ** 2).sum(1).argmin())


_T = None
