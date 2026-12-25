"""What the pieces of the chandlery share."""
from palette import *


def candle(p, x, y, z, l=43, r=7.5, tip=4):
    """A dipped candle hanging from (x, y, z): a little fatter at the foot, blunt, its wick over the rod. 12 faces."""
    p.apart = True; a, b = p.ring((x, y - l + tip, z), r, r, 4), p.ring((x, y - 5, z), r * .62, r * .62, 4); q, t = p.v(x, y - l, z), p.v(x, y + 2, z); p.apart = False
    p.between(a, b, TALLOW, both=False); p.fan(a, q, TALLOW2); p.fan(b, t, TALLOW2)
