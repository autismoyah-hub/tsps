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
EDGE = [h(30, 0, 30), h(30, 0, 25)]
CRACK = h(31, 0, 27)
# the salt shelf round it
CRUST, CRUSTL = h(30, 0, 36), h(30, 0, 46)
SHELF = [h(30, 0, 17), h(30, 0, 11), h(31, 0, 8)]
ICE = [h(30, 0, 62), h(31, 1, 50), h(32, 2, 38)]              # salt stalactites over the brine
CRY = [h(30, 0, 70), h(31, 0, 56), h(32, 1, 42)]
# the rock of the mine
ROCKDD, ROCKD, ROCK, ROCKL, ROCKLL = h(31, 1, 8), h(31, 1, 11), h(30, 1, 15), h(30, 1, 20), h(29, 1, 25)
SEAM, SEAMD = h(28, 1, 32), h(29, 1, 24)                  # his salt still in the rock
VEIN, VEIND = h(2, 3, 32), h(2, 3, 23)                        # his salt still in the rock: the seam the hall is cut for
# brine, from the foot of the salt outward
BRINE = [h(33, 4, 29), h(33, 4, 20), h(33, 4, 15), h(33, 3, 11), h(33, 3, 9), h(33, 3, 7), h(33, 2, 5)]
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
MASKC = [h(30, 1, 29), h(31, 1, 19), h(30, 1, 39)]
HANDC = [h(4, 1, 49), h(4, 1, 39), h(3, 1, 30)]
EYEG = [h(33, 1, 120), h(33, 4, 90), h(33, 4, 62)]          # the light of his open eyes, on the walls as on him
GUM = h(0, 4, 26)                                             # the red of his own mouth
SHADE_GLASS = [h(7, 5, 40), h(7, 4, 32)]                     # the sides of a great lamp turned from the floor: smoked, not black
POOLW = h(32, 2, 27)                                          # the pool: the floor seen through his tears
FLOORA = [h(30, 0, 30), h(30, 0, 31), h(31, 0, 29)]             # the ground: one step
FIG = h(33, 2, 29)                                             # the figure: wet, catching the lamps
FIGR = h(33, 2, 11)                                            # the shadow of the cut
SLAB = [h(30, 0, 20), h(30, 0, 21), h(31, 0, 22), h(29, 0, 23)]      # large stones under the figure, each within a step or two of the next
JOINT = h(31, 0, 18)
CRUSTF = [h(30, 0, 24), h(30, 0, 27), h(30, 0, 31), h(30, 0, 36)]     # salt scabs at the rim: paler toward the edge
