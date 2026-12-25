# The lair of the Grasping Sun

**The stone moon, drowned and asleep, still holds up in her eight hands the disc on which the sun was kept; he has torn himself out of it.** The owner has not judged it.

What follows from the sentence: her face in the water on the axis behind him, weeping in her sleep; eight hands over the rim, two with fingers torn off, each with one of her phases cut into its back; the mould he left in the floor, a disc and eight channels, each ending in the print of a hand under one of hers; his face burnt into the stone where he fell before; round the shaft a frieze of her hands holding the sun; the moon he carries on his back is asleep as she is; when he dies he lies face up in his own mould, she takes hold again, and opens her eyes.

`parts.py` draws everything where it stands, `build.py` cuts it into pieces and writes `ensemble.json`, `palette.py` the paints, `land.py` the ground, `film.py` the fight. Built with `osrskit.lair`.
Tiles from the middle: floor to 8.4, rim to 9.7, water 128 lower, hands 8.2 to 13.7, face 11.5 to 15, wall 14.9 to 16.4, jungle beyond. 112,500 faces, 424 models, the largest 38 KB.
Effects lie 6 above the ground (`"height": 6`): the stones stand 2.
**States a server swaps in:** `eyes` waking (140 cycles, stays open), `hand0` to `hand7` grip (80 cycles, stays closed). `spawn` in ensemble.json is the glowing print: put it where he fell when the effect cools (130 cycles after the blow), change it for a `scar` later. By themselves: tears, ripples, lights, the lids tremble once in 13 seconds, two hands (`hand1`, `hand7`) shift their grip once in 22.

## Pictures
`lair.png` six cameras. `beside.png` ours over the Wardens, the Eclipse Moon, Kephri and Amoxliatl, same boss, same cameras. `before-after.png` first showing against now. `wall-beside-real.png` the wall round the compass over the Eclipse Moon's and Amoxliatl's. `her-moves.png` eyes, grip, shift. `edge.png` the player at the edge. `near.png` close. `fight.mp4`, `fight.png` the fight. `three-places.png` the blockouts.

## Rounds
| | changed | picture showed |
| --- | --- | --- |
| block | wall he tore out of; stepped well; eight hands | hands known from all four sides; the wall only from one, and its gold light lay where gold warnings must be read |
| 1 to 4 | whole; water that follows what stands in it; shaft, jungle; her face as one mask with carved pieces | the idea reads at once; the face is the best thing in the place |
| 5 to 10 | hanging lids, causeway, burns, tears, larger stones, shade, cornices | first showing (68,000 faces) |
| 11 | wall rebuilt and moved in 0.8 tile: frieze, upright leaning stones, niches, paired piers, three falls; an ambient for each eighth | a wall with a story, stone in shadow on the south and west: 37 of 255, before 23 |
| 12 | floor a step darker each course, flat light, darker kerb and water; burns as thin lines | light falls outward; the warning stands harder; his face, no skull |
| 13 | hands carved and jointed, eyes their own piece | they move; darkened to the rule the hands were lost, so lighter again |
| 14 | film with grip and eyes; top of the wall closed | nothing I can name at play size |

## Worse than the real ones
- **The floor is still busier in numbers**: contrast 44 / 33 / 41 (middle, 3 to 4 in, edge) against 24 / 16 / 22. The dark mould is most of it, and the mould is the idea.
- **The rim is not darker than the floor** (59 against 58 to 65; real 42 against 57 to 62): her hands.
- Many small things at the edge: litter 65 faces a tile on the last two tiles (real 22), and the wall far richer than most real ones. It may be too much; the owner's eye decides.
- The crescent behind her is a flat plate; her face has no wear but one crack.
- From due south at the usual distance he stands in front of her.
- Pier moons on the near side are seen from above as slabs. The gate has no carving. The ground beyond the gate is plain.
- The mouth of the burn is a grin when seen from the east or west.
- The hands' shadow is painted and stays where it is when they move.
- Not tried on a server; blocked tiles are not set; hand clips have not been checked against a server's limits.
