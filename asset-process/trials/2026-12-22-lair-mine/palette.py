"""One hue for the mine (green-grey rock salt, hue 28 to 31), one vivid thing (his brine, cyan), one warm thing that is not him (the lamps).
The plum hide, the rose salt and the white tears are his; rose and his mouth's red appear only where the place is him or was cut from him: the tubs, the seam in the rock, the hands and mouths on the wall."""
from osrskit.colour import hsl as h

# the floor: a salt pan. All within three steps of lightness
CELL = [h(30, 0, 36), h(30, 0, 37), h(31, 0, 35), h(29, 0, 36)]           # dry crust, out where the floods end
TRACK = [h(32, 0, 30), h(32, 0, 31)]                          # the ring his knuckles have polished
RIDGE = [h(30, 0, 39), h(30, 0, 40)]
CELL_WET = [h(31, 0, 33), h(31, 0, 34)]
WORN, WORN2 = h(32, 1, 23), h(32, 1, 20)                      # his knuckle ring and the stain where he weeps
TIDE = h(30, 0, 40)
RUN = h(33, 4, 29)                                           # wet: the floor seen through brine
LIP = h(30, 0, 43)                                            # salt pushed up round a print
EDGE = [h(30, 0, 56), h(30, 0, 48)]
CRACK = h(31, 0, 27)
# the salt shelf round it
CRUST, CRUSTL = h(30, 0, 36), h(30, 0, 46)
SHELF = [h(30, 1, 22), h(30, 1, 17), h(31, 1, 12)]
ICE = [h(30, 0, 62), h(31, 1, 50), h(32, 2, 38)]              # salt stalactites over the brine
CRY = [h(30, 0, 70), h(31, 0, 56), h(32, 1, 42)]
# the rock of the mine
ROCKDD, ROCKD, ROCK, ROCKL, ROCKLL = h(31, 1, 8), h(31, 1, 11), h(30, 1, 15), h(30, 1, 20), h(29, 1, 25)
SEAM, SEAMD = h(28, 1, 46), h(29, 1, 34)
VEIN, VEIND = h(2, 3, 46), h(2, 3, 32)                        # his salt still in the rock: the seam the hall is cut for
# brine, from the foot of the salt outward
BRINE = [h(33, 4, 52), h(33, 4, 35), h(33, 4, 24), h(33, 3, 17), h(33, 3, 13), h(33, 3, 10), h(33, 2, 8)]
FOAM = h(32, 2, 54)
GLINT = h(33, 3, 100)
# timber, iron, rope
WOOD = [h(6, 2, 11), h(6, 2, 15), h(6, 2, 21), h(6, 2, 28), h(7, 2, 36)]
IRON, IRONL = h(32, 1, 12), h(32, 1, 20)
ROPE = h(7, 3, 30)
RIM_WOOD = [h(7, 3, 48), h(7, 3, 44)]                        # the great wheels' felloes: the palest timber, so that the circle reads
# the lamps
GLASS, GLASSL, GLASSD = h(8, 6, 74), h(10, 7, 98), h(7, 6, 40)
UNLIT, UNLITL = h(31, 1, 12), h(31, 1, 20)
POOL = h(8, 6, 52)
POOLF = h(6, 3, 80)                                           # the same light on the salt: warmer, or it reads as moss
# what was cut from him
ROSE, ROSEL, ROSED = h(2, 2, 66), h(3, 2, 80), h(1, 3, 50)
DARK = h(0, 0, 3)
# the weeping faces: the mask darker, the hands the palest thing on the wall
MASKC = [h(31, 1, 32), h(31, 1, 24), h(30, 1, 44)]
HANDC = [h(4, 1, 80), h(4, 1, 68), h(3, 1, 54)]
EYEG = [h(33, 1, 120), h(33, 4, 90), h(33, 4, 62)]          # the light of his open eyes, on the walls as on him
GUM = h(0, 4, 26)                                             # the red of his own mouth
SHADE_GLASS = [h(7, 5, 40), h(7, 4, 32)]                     # the sides of a great lamp turned from the floor: smoked, not black
POOLW = h(32, 2, 27)                                          # the pool: the floor seen through his tears
