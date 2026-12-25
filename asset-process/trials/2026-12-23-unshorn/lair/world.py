"""The place: the sheep field everybody shears in (map 3203,3266, plane 0). Room tiles: the donor's 3203,3266 is 13,13; the fence stands round tiles 4 to 22."""
import math
AT = (3203, 3266, 0); C = 13
H = 216                                                              # the field inside the fence, units: the middle of its own heights
FIGHT = (13.5, 13.5); RAD = 8.4                                      # where he is fought (tiles)
SPAWN = (11, 12)                                                     # his south-west tile, asleep and up
FLOCK = [(2786, 10, 11), (2787, 11, 11), (2693, 10, 12), (2788, 9, 16), (2694, 18, 8)]          # the game's own sheep about him while he sleeps, creature and tile: the server lets one shear them, with the same motion and the same shears (live, 23 December). Before, five of ours that nobody could touch
S = 100 / 128                                                        # his size in the definition
