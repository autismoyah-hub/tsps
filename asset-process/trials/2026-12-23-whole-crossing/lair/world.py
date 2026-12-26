"""The place: the game's own path bridge in the woods (map 1721,3501, plane 0) without its bridge. Room tiles: the donor's 1721,3501 is 13,13."""
import math
AT = (1721, 3501, 0); C = 13
WATER = 5; H = 176                                                  # the bank above the river, units
FIGHT = (15.5, 9.8); RAD = 8.6                                       # the meadow where he is fought (tiles)
X = (12, 13); Y0, Y1 = 20, 24                                        # the river under the path: tiles 20 to 23, its corners at 20 and 24
MID = (13.0, 21.4)                                                   # the middle of the crossing
SPAWN = (11, 15)                                                     # his south-west tile when he has got up
