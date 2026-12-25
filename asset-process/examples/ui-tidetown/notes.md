# Drowned town window: notes (one line per round)
Start 00:23. Deadline ~05:00.

## Step 1: brief (three written, one kept)
1. A harbourmaster's ledger where salvage is sold and each sale moves a flood mark.   (ledger + bar: a job plus adjectives)
2. A salvage counter under a map of the drowned town whose quarters light up.        (map needs art the game has not got)
3. KEPT: **The town itself stands in the window, cut through, under water; what you hand in pushes the water down and the next house comes up.**
Player must know: what is wanted now, what they carry, what it pays, how far the water has dropped, what surfaces next.

## Step 2: real ones (look/*.png)
| id | silhouette | light/dark | what I would have forgotten |
| 670 Death's Coffer (saved from game, exact) | two columns | plain well, one bevel panel right | quantity buttons 1/5/X/All; a greyed "---" button when nothing chosen; "Coffer: Empty" line |
| 685 Ramarno shard exchange | 3x2 cards | cards raised, title orange | cost and state inside each card; one total line at the foot |
| 673 Mahogany Homes shop | list + foot | grey unaffordable text | greyed Confirm; points at bottom left |
| 753/819 foundry/omnishop | dark panes | black see-through 200 boxes | points in a black box, script contents missing in study |
| 943 sailing cargo hold (2025) | grid + button row | very dark | "nothing to show here" sentence in the empty state; quantity buttons row |

## Parts looked at
map icons 1448-1538 (15x15), bevel sets 913/921/929 (normal/pressed/hover), casket 405, coral 31481/31484/31487, seaweed 401, broken compass 32866, rusty coin 32867, bottle 31992, salvage piles 32847-32855.

## Step 3: blockouts (blk/blockouts.png, chosen at play size)
| a | town cut through, five houses on stone steps under a water line, five goods cards | CHOSEN: reads with all words covered; nothing real looks like it |
| b | tide post on the left, rows of goods | reads as a form with a gauge; the town is five words |
| c | item grid + detail pane with a bar (coffer/shop build) | a stock shop with a new title |
First looks at A: steps look like five big buttons; houses all one cottage; items not centred; selection nearly invisible.

## Rounds (folder tidetown; pictures are states.png / board*.png)
| r | changed | picture showed | worst then |
| 1 | houses of five kinds, masonry quays, cards with tick boxes, menu options | reads at once; town is the progress | the next house (smithy) vanishes: stone on stone under water |
| 2 | smithy redrawn (brick chimney, red roof), quays darker, one lighter water band | smithy reads | water fall after a hand-in is 4 px: hardly seen |
| 3 | town 6 px deeper (18 px a house), cards shorter, line where the water stood; all 10 states; ui check 0 BAD | beside 670/685/673 it sits well | busier than the real ones: boxed footer, fish sign floats, flat water |
| 4 | fish stall sign on a post, ripple surface, footer unboxed, "48 more goods raise the Smithy", second pay state, Clear all | cleaner; the next house is named twice (orange, count) | flat roofs; water dull |
| 5 | weed on the walls, fish, shade under eaves, slate chapel, smoke | the underwater half has life | the town's edge is ragged; the new house is quiet |
| 6 | two-tone edge round the town, sparkle at the new house, unused button hidden | a picture window; the raising reads | brown "sky": reads as the inside of a box |
| 7 | stone grain in the roofs (lining under see-through colour) | small gain at x3 | same |
| 8 | dusk sky (see-through teal/deep teal), gulls | reads as open air by the sea: the biggest single gain | gulls were chevrons, like arrows |
| 9 | gulls with arched wings; every changing text named | export replays 16 steps at 0 px difference | see below |

`ui check`: 17 states, 0 BAD, one note (room round the contents 10 40 10 10, as real). `ui board`: 8 to 29% the same picture as the real ones.

## What it is (final)
488x320 window, 17 pictured states: open, empty (nothing to hand in), one, ticked, hover, press, fall, paid (reward), after, all, filled, last, lastpress, drain, drained, risen (next step), chapel.
Flow: choose cards (or Tick all) -> the dashed line shows where the water will fall -> Hand in -> coins and the water drops -> at 66/66 the Smithy comes up lit, and the Chapel's list begins.

## Worse than the real ones, by part
- Busy. 1,106 components and about fifteen lines of p11; the real windows beside it are mostly empty stone.
- The town is painted with rectangles. Jagex draws such pictures as sprites; ours is flatter and harder-edged, the roofs most, and at x2 it looks more like an indie pixel town than theirs.
- One hand-in moves the water only about 5 px (18 px a house). The dashes and the count carry the news; the fall alone is weak.
- Only five houses, and the Counting house step has no list. After all five the window has no design.
- Hover and press are pictures only: nothing exported makes them happen.
- The five goods are borrowed icons; big oyster pearls read as a tan lump at play size.
- At play size the fish and weed are specks, and the fish stall reads less as a building than the other four.
- Footer text floats in the space left of the buttons; the reward panel leaves its right third bare.

## Not done
Never opened in a TSPS client, never driven by a server, never clicked, never seen by the owner. Whether filling a house's list is fun is unknown.

Tools: Python venv D:\work\adapter-step0 (numpy 2.5.5, Pillow 13.0.0), cache 242 sprites and fonts, cache 239 item icons. No Blender, no image service, no other agent.

## Files
| what | where |
| --- | --- |
| sources | tidetown/build.py, town.py, lib.py, asset.json |
| all states, real size / x2 | final/all-states-1x.png, final/all-states-2x.png (also tidetown/states.png) |
| beside real 670, 685, 673, 849 | final/beside-real-1x.png, final/beside-real-2x.png, tidetown/board*.png |
| film (24 s, tick steps) | tidetown/film.webp, film.png |
| server | tidetown/tsps/30900.json, 30900-states.json, tidetown/interface.json, server.md |
| blockouts | blk/blockouts.png |
| sheet and replay scripts | final.py, sheet.py, replay.py, replay.txt (run with `osrs.py run`; drive paths are fixed to this folder) |
