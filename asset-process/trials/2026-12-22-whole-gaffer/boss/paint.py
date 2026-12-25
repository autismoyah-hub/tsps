"""The Gaffer's paints: five families. Slate body (most), oxblood leather, brass (the one trim), aqua glass, flame."""
from osrskit.colour import hsl as h

# the body: slate soot, lit planes lighter (the game bakes one light, so the lit side is painted a little too)
DEEP, SOOT, SLATE, SLATE2, SLATE3 = h(42, 1, 9), h(42, 1, 15), h(41, 1, 22), h(40, 1, 29), h(39, 1, 36)
# leather of the bellows
OXD, OX, OX2 = h(1, 4, 16), h(1, 4, 24), h(2, 4, 32)
# wood of the bellows boards
WOOD, WOOD2 = h(5, 3, 20), h(5, 3, 28)
# brass
BRASSD, BRASS, BRASS2 = h(6, 4, 24), h(7, 5, 36), h(8, 5, 52)
EMBER, EMBER2 = h(3, 7, 38), h(5, 7, 52)
# flame, from the root up
FLAME = [h(1, 7, 32), h(2, 7, 42), h(3, 7, 50), h(5, 7, 56), h(6, 7, 62), h(8, 7, 70), h(10, 6, 88)]
FRIM, FDARK, FDARK2, PUP, FMOUTH = h(2, 7, 30), h(1, 6, 7), h(2, 6, 16), h(10, 6, 100), h(3, 7, 40)
# glass
AQUA = [h(32, 4, 44), h(32, 4, 58), h(32, 3, 72), h(32, 3, 88)]
SHINE = h(32, 1, 118)
# the old man inside
BONE, BONE2, BONE3, RAG, RAG2 = h(8, 2, 100), h(8, 2, 82), h(7, 2, 54), h(3, 4, 30), h(3, 4, 40)

HOLE = h(3, 7, 30)
SHADE = h(2, 4, 13)
# second round: three broad tones by form, and fire in the cracks
DARK_, MID, LIT_ = h(40, 0, 10), h(40, 0, 20), h(40, 0, 34)
CRACK_HOT, CRACK, CRACK_DEEP = h(8, 7, 66), h(5, 7, 52), h(2, 7, 34)
BRASSD, BRASS, BRASS2 = h(6, 3, 20), h(7, 4, 29), h(8, 4, 42)
