# Vigil: a candle mage

A mage who is a candle: a fat candle on the hat, its wax run down over the shoulders and pooled at the hem of a night-blue robe, and a church candlestick for a staff.
Judges' counts mean "ready to be shown". Nothing here is accepted: only the owner can do that.

## Look at these first
1. `hand/pictures/front-rear.png` (and `front-rear-play.png`, the size a player sees): both bodies, front and behind, beside Ancestral, Virtus, Infinity and Ahrim.
2. `hand/films/`: `motion-m-front34.png` and `motion-f-front34.png` are strips of stand (813), walk (1205), run (1210), wave cast (1167) and barrage cast (1979) beside Ancestral; the `.webp` files are films of walk, run and wave cast (no film of stand or barrage).
3. `hand/pictures/icons.png`: the four inventory pictures beside real ones.
4. `hand/pictures/all-sides.png`: every side.

`outfit/` is the folder as the method describes it (`asset.json`, `build.py`, `staff.py`, `paints.py`, `notes.md`; build with `python kit/osrs.py build outfit`, kit v50). `hand/export/` is what `osrs.py export` wrote (read `hand/export.log`). `blk/blocks.png` shows the three blockouts; `ideas.md` why this one.

## The judges (fresh Opus and Fable agents, one sheet each, 80 in all; every answer in `judges.csv`)
Each sheet holds one of ours among three real ones; chance picks ours 1 time in 4.

| what | picked ours | expected beforehand |
|---|---|---|
| worn set, first freeze | 4 of 16 | 6 to 10 (of 16) |
| worn set, collar and hem mended, new sheets | 2 of 16 | 3 to 6 |
| control: a real set (Mystic) in our place | 1 of 8 | 1 to 3 |
| worn set, final | 2 of 16 (Opus 2 of 8, Fable 0 of 8) | 2 to 6 |
| staff in the hand, among staves | 0 of 8 | 2 to 4 |
| inventory pictures (hat, top, bottom, staff) | 2 of 8, both of them the staff | 2 to 4 |
| staff picture, simplified | 2 of 4 | - |
| staff picture, final | 0 of 4 | - |

The worn sheets show the clothes without the staff. The first expectation was written as a rate per model; `expect.md` has the words. What judges named when they did pick ours: the wax as "pasted on" triangles, the pale collar as ragged, the hem as a separate fringe, the skirt as one stiff cone in the run.

## Numbers beside real sets (male faces)
| | ours | Ancestral | Virtus | Infinity | Ahrim |
|---|---|---|---|---|---|
| hat | 326 | 331 | 176 | 182 | 128 |
| top | 378 | 414 | 336 | 210 | 541 |
| bottom | 576 (female 556) | 381 | 232 | 196 | 430 |
| staff / wand | 442 | Sanguinesti staff 768 | | | |

The method's budgets are for plate: helm 210 to 420, legs 300 to 800, weapon 260 to 860. All within.

## What is weak
- A TSPS client ignores priorities inside a worn item: `export` left about 30 faces of the skirt per sex poking up to 14 units in front (`hand/export.log`). Not seen in a running client.
- The bottom is plain below the belt: a blue cone with wax at its edge. It has 576 faces, half of them the lining.
- The wax runs on the skirt are flat wedges with a small raised drop; at player size they can read as ribbons or an apron.
- Hat candle and staff candle are much alike and stand side by side: "two candles".
- The hat's wax on the brim has a spiky, star-like edge from behind.
- The robe's back below the collar is nearly all one dark blue.
- The skirt's run and walk are the donor's (Virtus) cloth labels: in the run it flies out behind as one pointed sheet, as Virtus's does.
- The top's chest is Infinity's plain mesh repainted; only the wax capelet is new. Drops cross the capelet (`gear check`: more pass-through than real sets; it does not show in the pictures).
- The staff's mesh is 7 closed pieces above the fist where real ones have 1 or 2, and its outline is a pipe with a head (`outfit/check.txt`).
- The bottom's inventory picture is a slim dark cone and says least.
- `gear check` reports the hat far "outside" every helm measure; those are full helms. I did not run a real hat through the same check.

## Not checked
Sitting (the text gives no clip; the two sequences I tried drew unreadably for real sets too). Hair and beard styles under the hat (it hides none, so long or tall hair will probably poke through). With a cape. In a running server or the live client. Block, melee and death movements. Grounds other than the sand of the pictures. The female in line-ups (the kit's sheets show both, but no separate count for her). Whether the owner likes it.
