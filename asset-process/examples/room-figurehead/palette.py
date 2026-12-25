"""One set of paints for the whole carver's shed. Warm ship timber, fresh pale oak, and the four ship paints."""
from osrskit.colour import hsl as h

# ship timber and tar
TAR, TAR2, OAKD, OAK, OAKL, END = h(6, 2, 20), h(6, 2, 26), h(6, 3, 30), h(6, 3, 36), h(6, 3, 43), h(6, 2, 52)
# fresh carved wood: the pale thing that is not yet painted
PALE, PALE2, PALED, BARK, BARKD = h(7, 3, 62), h(7, 3, 53), h(7, 3, 42), h(5, 3, 24), h(5, 3, 18)
# the carver's paints: gold, ship red, sea blue, bone white, flesh
GOLD, GOLD2, GOLDD = h(8, 4, 52), h(7, 4, 44), h(6, 3, 32)
RED, REDD = h(0, 4, 34), h(0, 4, 27)
SEA, SEAL, SEAD = h(33, 3, 36), h(33, 3, 48), h(34, 3, 26)
BONE, BONE2 = h(7, 2, 86), h(7, 2, 70)
FLESH = h(4, 3, 78)
IRON, IRONL, ROPE, ROPE2 = h(0, 0, 22), h(0, 0, 38), h(7, 3, 46), h(7, 3, 36)
BLACK = h(0, 0, 8)
