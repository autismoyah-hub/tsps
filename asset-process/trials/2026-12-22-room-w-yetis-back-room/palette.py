"""One set of paints: the yeti hide in three steps, its bare skin, dark lining, and the brown of the viking furniture it stands among."""
from osrskit.colour import hsl as h
HIDE, HIDE2, HIDE3 = h(9,0,96), h(9,0,82), h(8,1,68)        # the game's yeti is lightness 117 in the open; indoors it is the brightest thing even at 96
SKIN, SKIN2 = h(5,2,74), h(5,2,54)                           # palms, soles, the face
LINING, LACE, DARK = h(3,3,22), h(5,3,46), h(0,0,12)
WOOD, WOOD2, WOOD3 = h(5,5,40), h(5,4,32), h(5,5,24)         # as the viking table 4372: 5,5,39 / 5,4,47
IRON = h(0,0,30)
