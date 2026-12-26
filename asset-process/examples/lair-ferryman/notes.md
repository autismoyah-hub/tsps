# The last landing: the lair of the Ferryman

## Step 1: three sentences (what the place did to him, or for him)
A. **The landing where they waited is the back of a far greater ray.** It has lain at the end of the river so long that they took it for an island: its tail is the way in, his own spots are on it, and the little lamps they set afloat for their dead came this far and no further: they lie all along its edge. Round it in the black water stand those who waited, gone to dripstone under their hoods. When he stands up white, the lamps go down and the island opens its eyes. When he dies it shuts them, and the lamps drift away over the river.
B. The quay: a square stone quay under three colossal hooded men of stone, as tall as the cave; he grew up in their shape.
C. The ferry: the real ferry lies here, sunk to the deck; you fight on it between its ribs.
Outline of the boss used again: A = the ground itself (and the hoods round it), B = the building, C = not at all.
Tone: he is black (20), white (180), pink. Ground 60, grey-green stone; one vivid colour, lamp amber, in the seam; everything beyond falls to black.

## Step 2: three places blocked out (three-places.png, block/A B C)
- **A chosen.** Two boulders behind him that are eyes: seen from all four play views; the amber seam draws the outline; the hoods are his cloak again. B is grand only from far (the colossi are cut off by the picture at play distance), C's planks drown him and the ribs stand in the way.
- Wrong with A: outline reads as a plectrum, not a ray (tips too round, trailing edge too straight, nose blunt); green too green; eyes open all the time (nothing left for the special).

## Rounds
- r1 (look/r1.png): whole: greater ray with sharper wings, sleeping eyes with lids, 206 lamps on amber water, 25 who waited, flowstone cave. 43,000 faces. Too green; the spine was a row of sleepers; terrain stood in front of the wall; tail did not taper.
- r2 (look/stills-r2.png, first film stills): greyer (hue 14), keel unbroken, floor darker, tail tapers, wall behind the ground's edge; states: `eyes` open / shut, `lamps*` and `glow` low / away. Eyes open behind him when he stands up white and the seam goes dark: the place answers. Worst: black slivers along the hem (faces wound wrong), sawtooth in the amber, he stands up again after his death in the film (no clip that stays).
- r3 (beside.png first): holds beside the five: outline, spots, seam, one big thing. Worst: the two mounds are crumpled paper (every face on its own) and their skirts hang over the water; ground pokes through the hide as dark dots (no depth buffer: hide lifted 3); a pale patch inside the hoods; the wall is stripes.
- r4 (look/near2.png, stills): mounds, eyeballs, lids and cave wall each one smooth skin; flanks of the mounds go down into the water; dripstone fringes; 300 lamps; heaps of coin ("fares nobody took") along the hem; keel lowered so that the mark lies over it. 60,400 faces.
- r5 (edge.png): the eight points: he, the floor and the seam are readable from all; the player is hidden at none; from the north the two mounds stand in front but not over the player. Worst: black notches where the ground's slope looks out under the hem; amber too yellow and wide in tone (spread 90, real 57).
- r6 (room-x2 now): the hide is a skin over strewn points (no net, no spokes toward the middle), a shade darker outward; keel only a breath; ground pulled .85 tile in under the hem: no more black notches; amber two steps down.
- r7 (look/near3.png, near4.png): the way in has its river, walls, a landing of planks and the first four who waited; brims of the hoods closed from behind; dripstone fringes thrown out (bunches of sticks); state clips pinned to their first frame: the lamps now leave slowly, all together. 59,100 faces.
- r8 (look/near5.png): coins gathered into four heaps at the way in; along the edge they read as fallen leaves.
- r9: amber two steps darker and narrower; twelve who came first, twice as tall, half grown into the wall (it was only folds): the cave is made of those who waited. 63,800 faces.

# The last landing: hand-over
**Idea:** the island where people waited for a ferryman is the back of a far greater ray, asleep: its tail is the way in, the lamps they set afloat for their dead lie all along its edge, and those who waited stand round it in the black water, gone to stone under hoods like his.
**Status: ready to show; the owner has seen neither him nor this.** One maker, no blind test (no judges this time).

**What it does**
| Moment | Pieces that change | Clip |
|---|---|---|
| always | 301 lamps ride and flicker; the lids of the two mounds stir once in 16 seconds | `idle`, `asleep` |
| his special (warn, tick 0) | the lamps sink and the light on the water goes; half a second later the two mounds behind him open: they are eyes | `lamps*`, `glow` state `low`; `eyes` state `open` |
| after it | lamps back to `idle`; the eyes stay on you | |
| his death | the eyes narrow, stop twice, shut (240 cycles); then the lamps let go of the edge and drift out between those who waited, and go out (520) | `eyes` state `shut`; `lamps*`, `glow` state `away` |

A server swaps these 10 objects at those cycles (`film.py` has the times). `walk(x, y)` in land.py says where a player may go.

**Files:** `world.py` (outline and its offsets), `palette.py`, `land.py`, `parts.py`, `build.py`, `film.py`, `beside.py`; `ferryman/` = a copy of the boss with one clip more (`dead`, for the film). Build: `osrs.py run build.py`.
**Pictures:** `three-places.png` (A, B, C blocked out whole; sources in `block/`), `beside.png` (over Eclipse Moon, Kephri, Nightmare, Sol, Zebak; same boss, player, cameras), `edge.png` (eight points), `top.png`, `room.png` (six cameras), `room-x2.png`, `fight.mp4` (512 x 334, 26 s), `fight.png`, `look/` (rounds, near views).

## Worse than the real rooms
- **The seam is strong.** Light spreads 69 in the first ring beyond the floor (real 57, their middle half 43 to 75), and its light is 58 against 42: the amber does not let the light fall outward at once. It is the brightest thing in the picture after him. From the south, on the north side of the floor, on the other hand, hardly any of it is seen.
- **The wall is plain** between the twelve figures in it: folds and tongues of one hue; the Moons' walls have stones, ledges, stairs, broken places.
- **The floor in the middle** has almost no contrast (8, real 24): calm, but bare beside the Moon's sun or the Nightmare's star. The figure is only his spots; from close by you do not see that you stand on an animal, only from the eyes, from far off, or on the map.
- **Those who waited are one figure 41 times,** in different sizes; hands and sleeves are blocks, the hoods angular from the side.
- **The eyes shut look like two boulders with a slit;** the lids are bands of two tones, no wrinkles, no wet. Open, the pupil is a hard black bar.
- **Narrow places:** the wing tips and the root of the tail are 3 to 5 tiles wide; his fall covers 5.5 tiles. Fair play there has not been tried.
- 63,800 faces in all; real rooms have 92,000 in the middle.
- The mark of the special stands on the keel as if there were none; the wash is his old teal, the only cold blue in the room.
- The lamps are lit by nothing but paint: nobody and nothing near them is any warmer.

## Not checked
Not tried on a server or in a live client. States only seen in film.py. No sounds. Not looked at in fixed window size with the interface over it.
