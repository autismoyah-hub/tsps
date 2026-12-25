# Room J: the figurehead carver

Ready to show. Nothing here is accepted: only the owner accepts.

## Brief (three written, one kept)
1. A sailmaker who sews pictures into sails. (dropped: "a job plus an adjective")
2. A lighthouse-lens grinder's shed with a great glass beehive on a wet wheel. (dropped: glass will not read at play size)
3. **KEPT: a figurehead carver's shed on the quay, 8 x 8 tiles, where ships are given their faces: the newest
   figurehead is rocked on a mock bow, as at sea, before she ever touches water, while her sisters wait on the walls.**

Strange thing: a ship's bow on rockers, indoors, pitching on a dry floor with a figurehead under its bowsprit.

## What to look at
| Asked for | File |
| --- | --- |
| Room, four play views, beside a real one | room.png (Varrock workshop, 3227,3440) |
| Same from closer, ours and real | beside-real.png |
| Enlarged, each view | views/room-behind, -high, -diagonal, -side .png; views/room-all.png |
| Other states in the room (hero unpainted, log uncarved) | views/states-*.png |
| Pieces beside real peers | pieces-beside-peers-1..4.png; each folder's look.png and look-play.png |
| Film of what moves | film-room-near.webp, film-room-play.webp, cradle/film-idle.webp (beside the rat wheel 9332) |
| Can a player be lost behind the hero | views/hidden-all.png (three players round it) |
| Hero's blockouts | _blockout/three-heroes.png |

## Pieces
| Folder | What | States / motion |
| --- | --- | --- |
| cradle | mock bow on two rockers, figurehead under the bowsprit, stern lantern, pennant | moves (200 cycles); painted / bare |
| trestle | the work in hand on two horses | rough log with chalk marks / dragon half out of it |
| wallbeasts/dragon, ram, swan, seahorse | finished figureheads waiting for ships | |
| carvebench | vise with a small maiden, gouge rack, mallet, drawing | |
| paints | tubs, brushes, a trial ram head | |
| wall | lapped harbour boards, stone footing: plain, knee, porthole, rope coil | |
| chalk | the next commission drawn full size on the boards (4 floor tiles) | |
| shavings | curls, two drifts | |
| bollard | mooring post on the quay | |

Ground: land.py (stone quay 337, sea 447, cobbled path 11, floor 4). Real pieces: tool board 3042, barrels 362, candles
202, stool 1102, logs 57185, planks 57190, sawdust 57192, rope 227, crates 354/355, anchor 271, row boats 2515/9538,
trees 1276, bushes 1124. The figurehead's hair, brows, body, sleeves and hands are player parts 382, 437, 15939, 487, 353.

Rebuild: `osrs.py build FOLDER` for each, then `osrs.py scenery ensemble .`, `osrs.py run views.py . room`,
`osrs.py run views.py ensemble-other-states.json states`, `osrs.py run beside.py`, `osrs.py run films.py`,
`python sheets.py`. One at a time (OSRSKIT_LIMIT=1). Shared code: palette.py, parts.py, heads.py, bow.py.
Python 3.13.17, NumPy 2.5.5, SciPy 1.18.1, Pillow 13.0.0, cache revision 239. Blender was not used.

## References looked at (ref/)
- Real figureheads 260, 221, 59905, 59940, 59965: small pale women on a planked bow. I found no carver's workshop in
  the game (objects named figurehead are ship parts, some of them Sailing boat fittings).
- Varrock workshop with lathe (3227,3438), the like job: benches round a bare floor. Varlamore sawmill (1394,3370).
  Catherby candle maker (2799,3439).
- Mounted heads 903, 904, 906 (found late, after the wall beasts were built).

## Rounds
- Hero blockouts: a = mock bow on rockers, b = figurehead slung in sheer-legs (read as a swing), c = lady on a turning
  drum (read as a shop dummy). Chose a.
- Room 1: teal wall brightest; hero far too small; wall beasts not drawn (shape 4/5 trap).
- cradle 1: 3x3 tiles, turned 40 degrees, weighted bones: reads at once; gold everywhere. 2: turned 55, rails to timber.
  3: chin up, less lean, lantern astern (it hid her face). 4: bowsprit raised; rocking widened to 8.5 degrees.
- Room 3-5: bigger wall beasts and a swan; own carving bench (the real workbench was a smith's); quay and sea.
- Room 6-8: mooring posts, deck lighter than floor, dragon on the trestle turned to profile, chalk drawing.
- Room 9-11: stone quay and cobbles; saturation down one step; dragon given dark mouth, longer gape, no cheek horns.
- After the crash: barrels out from under the wall dragon (it seemed to rise from them); the sawdust heap and the
  offcuts moved or removed (pale blob behind the dragon; a broken chair); boards broken into lengths and shaded flat;
  the door sign dropped (at play camera it leaned and read as a fallen stick; it is in _blockout/rejected-sign).

## Checks (`scenery check`), every BAD line and why it stays
- cradle: 13 edges shared by more than two faces (rope coils and the game's own parts touching); nothing shows.
- trestle carved 856 faces against 342-396: the dragon head is the content.
- paints 1024 and carvebench 1280 against 152-396: tubs, brushes, gouges, a maiden, things a player counts. Still too many.
- carvebench, wall porthole: 10 to 13 shared edges; nothing shows.
- wall 240-428 against 10-102: six lapped boards a tile. Real walls get their detail from texture; we have none.
- wall coil runs to x -35: the coil hangs proud on its peg, on purpose.
- shavings, chalk: open edges are the undersides, never seen; face counts against a 77-face sawdust piece.
- wall beasts 388-592 faces (real mounted heads about 260); no other line.
Not checked: which tiles block walking; the official client (only the kit's); the room on a real map square.

## Worse than the real rooms
- **Whole room:** more colour and more small things than any real workshop; pieces look placed to be seen. Walls are one
  flat teal with no texture, beside textured stone. No town round it: flat grass, one path, sea and quay. Nothing
  burns or smokes; the only movement is the cradle.
- **Cradle:** from above her hair covers much of her face; from the play camera the hull is mostly brown deck and the
  painted strakes are a thin line; in the side view she almost vanishes behind the stem. She wears player clothes, so
  she can read as a person in the boat rather than carved wood. Two players high, taller than the walls, more than any
  indoor piece I looked at. It slides a little as it rocks (0.45 of a true roll, to stay inside 3 x 3).
- **Trestle:** the log is plain ten-sided bark beside the game's knotted logs; the carving is one pale tone and merges
  at distance.
- **Wall ram:** at play size a yellow and cream ball; the weakest of the four. **Swan:** reads as a goose or duck.
  **Sea-horse and dragon:** thin when seen edge on. All four are brighter and bigger than real mounted heads.
- **Paint table:** pots and brushes are clutter at play size; half behind the hero from the door.
- **Carving bench:** the maiden is a pale lump at play size; the drawing is a blue squiggle.
- **Chalk drawing:** brighter than room.md asks ("near the floor's own tone"): a second thing the eye goes to, with
  even lines that can look like a decal.
- **Shavings:** speckles; the real sawdust heaps say "wood shop" better.
- **Mooring post:** small and plain; no peer of the same job was compared.

## After the trial (the director)
- The maker's walls were lapped boards without joints (`room-as-made.png`). They were rebuilt with the new `Piece.coursed`; nothing else was changed. The pictures `room*.png` show the rebuilt walls.
- References of the real game (`ref/`), blockouts and extra views stayed in the scratch folder.
