# The yeti's back room

Ready to show. Nothing here is accepted: only the owner accepts.

## Brief (three written, one kept)
1. A cobbler's back room with one boot the size of a bed. (dropped: a job plus a big thing)
2. A man from the glacier thawing by the hearth in a block of ice. (dropped: rests on see-through faces)
3. **KEPT: the village yeti is a man on stilts, and this is where he keeps it.** 8 x 7 tiles behind a mountain
   house. Strange thing: an empty yeti, unlaced, hung up to air; the stilts that end in great feet; the head on the
   table half mended. The rest is furnished as the game furnishes a house, out of the game's own pieces.

## Rounds
| Round | Changed | What the picture showed, and the worst thing left |
| --- | --- | --- |
| look | Real rooms: Tenzing's hut 2818,3556 (the like job), Burthorpe 2933,3538, Rellekka 2666,3695; yeti 2847 | game houses: little furniture, plain, brown; the yeti is one white skin in two paints |
| hero blockouts | a hung by the shoulders on a frame, b arms spread on a pole, c slumped on a stool | a reads as a thing hung up; b a scarecrow; c a headless beast (_blockout/) |
| suit 1 | 1048 faces down to 524; fewer locks, five-sided paws | same outline |
| room 1 | blockout of the whole room, real walls 1902, window 1821, door 1535 | story reads at once; west wall bare, things spread evenly. Blind: not picked (0 of 2) |
| room 2 | grouped by use: work (north-east), sleep (south-west), stores (east); fireplace for the campfire | spinning wheel on the table, three loose hides looked like stains |
| room 3 | one tasselled rug as a real room lays it; declutter | rug pieces first drew as scattered squares (rotations) |
| room 4 | snow, snowy trees, mountain behind, prints of the great foot to the door | first prints were bright blue paws. Blind (middle): not picked (0 of 3), control 1 of 3 |
| suit 2 | the front open in a V with flaps and crossed lace | the parallel bars had read as a necktie |
| stilts 2 | bigger feet and toes, longer shag, a strap at the shin | |
| head 1 to 6 | radial spikes (read as a mace); long hair (an old man); swept locks (still spikes); the game's own yeti head (a severed old man's head on a table); a hollow mask, square eye holes and fangs, tipped 36 degrees to the camera | the last reads as a mask at play size |

## Pieces
| Folder | What | Faces |
| --- | --- | --- |
| suit | the empty hide on its frame (2 x 1) | 536 |
| mask | hollow head on a block on the game's table 4372, thread and shears | 588 with the table (224) |
| stilts | two stilts ending in great feet (1 x 1) | 240 |
| print | one footprint in the snow (floor piece, outside only) | 88 |

Shared: `palette.py`, `parts.py`. Ground for the showing: `land.py`. Layout: `ensemble.json`. Everything else is the
game's: walls 1902, window 1821, door 1535, bed 4288, fireplace 24969, chest 4252, candles 202, spinning wheel 4309,
chair 4271, barrels 362, boxes 3685-3687, crate 4300, rope 3692, rug 937-939, shelves 4367-4371, bull's head 4182,
snowy trees 1318-1332, snow 559-561.

Rebuild: `. ./env.sh; for p in suit mask stilts print; do python $K build $p; done; python $K scenery ensemble .`
Blind sheets: `python $K run mkcontrols.py`, then `sh blind.sh STAGE SEED [rellekka|burthorpe|burthorpe2]`.
Cache revision 239. Blender was not used.

## What to look at
| Asked for | File |
| --- | --- |
| Room, four play views, over the like real house | room.png |
| Enlarged, each view | views/room-behind, -high, -diagonal, -side .png |
| Close by from four sides | views/room-near-work.png, views/room-near-living.png; the real one: views/real-near.png |
| Beside the real one with a like job (the sherpa's hut) | views/beside-real.png, views/real-*.png |
| Is a player lost anywhere (four places, both ways) | edge.png |
| Own pieces beside real peers | suit/look.png, mask/look.png, stilts/look.png, print/look.png (and look-play.png) |
| Blockouts | _blockout/ab.png, ca.png (and -play), heads-play.png |
| Blind tests | blind/TABLE.md, blind/*.png |

## Checks (`scenery check`)
suit, mask, stilts, print: no fault found. Not flagged but high against the peers: crossing faces (suit 773 against 26, mask 337
against 0 to 66, stilts 454 against 26): locks and limbs pass through one another. I saw no flicker in the kit's renders.
Faces: suit 536 (the largest thing in seven real rooms was 536), mask 588 of which the game's table is 224.
Not checked: which tiles block walking; the official client; the room on a real map square; no film (only the game's own fire
and candles move, and I did not look at them moving).

## Worse than the real rooms
- **Outside.** A flat pale sheet of snow with trees set round it. The sherpa's hut has rock, a fence, a garden and a path; the
  mountain behind ours hardly reads in the play views.
- **Footprints.** Flat, clean, evenly spaced blue-grey shapes; they read as stickers or paws more than as stilt tracks, and they
  lie on the snow instead of in it.
- **The rug** is the strongest colour in the room and competes with the suit, which should be what the eye finds first.
- **The head.** From behind or from the side it is a white lump, and beside the chair it can pass for somebody sitting. Only from
  the door side is it plainly a mask.
- **The suit** is thin seen from the side, its locks are single spikes and its cuffs bells; the game's own yeti has a surer outline.
- **The stilts**: smooth feet with round toes; step and strap are too small to see at play size, so a player may read two
  club-footed poles until the suit explains them.
- **The house** is a plain box with straight walls, the stores are one kind of box repeated, two shelves are empty, and the
  fireplace is a black slab from the west.
