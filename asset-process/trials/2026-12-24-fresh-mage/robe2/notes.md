# The second robe (24 December, the editor)

The stranger's candle mage (`../outfit`) with ONE thing changed: the robe below the belt, made with `gear.skirt` after measuring real robes. Hat, top and staff are byte for byte his. Beside his, not in its place.

## The two side by side

| | his | second |
| --- | --- | --- |
| faces | 608, 584 | 388, 388 |
| made as | a cone of 24 points with a lining behind it | one skin of 20 points, shut below, eight rows, folds |
| faces before what covers them, legs alone, man / woman | 34 / 57 | 7 / 9 (Virtus 0 / 0, Infinity 2 / 7, Ahrim 14 / 3) |
| the same after `export`, legs, man / woman | 30 / 32 | 11 / 6 |
| cuts itself in the run (`gear check`) | 277 / 225 | 58 / 52: the wax drops, which are meant to sit in the cloth |
| edge growth in the run | 114 / 100 | 84 / 89 (Virtus 87 / 89, Infinity 119 / 102) |
| found by judges, same sheets, same places | 2 of 16 (Opus 2 of 8, Fable 0 of 8) | **8 of 16 (Opus 8 of 8, Fable 0 of 8)** |

**So: better built, moves like Virtus's, and found more often.** I had expected 2 to 5 of 16 (`expect.md`). Opus named the collar every time (ragged, with dark flecks: it is the same collar in both) and mostly the pale hem ("jagged", "splintered"). To see whether today's Opus is only sharper, four more got his own sheets: 1 of 4, for the collar, and "the skirt below a plain, flat-panelled cone". What I think: the paler, busier hem draws the eye to all the wax. What speaks against that: on his sheets the arm is raised as if it held the staff, on mine both arms hang (a set is now shown without its weapon and in the plain stand). Not tried: a quiet hem, and the sleeve pushed down under the collar, which cured the same flecks in `examples/gear-robe`.

Nobody has accepted either.

## Thirteen real robes (`study/robes.py`)

Mystic 4093, Dagon'hai 24294, Elder chaos 20520, Infinity 6924, Virtus 26245, Ancestral 21024, Darkness 20137, 3rd age 10340, Ruin 27432, the Eye 26854, Witch 27477, Ahrim 4714, Priest gown 428.

- No face of any of them lies on another face the other way round: no lining. The only holes are the two ankles, at (6 to 12, 18 to 19, -4 to 6), 8 edges; the lid from the hem to them has about 18 faces, priority 0, mostly near black. Ancestral is trousers under a coat.
- The Priest gown is the whole plan in 88 faces: rows at 114, 110, 97, 60, 47, 18.
- Labels per row are in `craft/robe.md`. 41 is found only at 97 to 115 up.
- Movement of the hem from its rest, middle of four robes: stand and casts 26, walk 41, run 68. Hip 5, 9, 21.

## Lent labels (`study/borrow.py`)

Each of the 13 moved through eight clips by its own labels and by those of the nearest point of another robe, same side of the body; mean distance in units, by lender: Virtus 1.2 to 3.9, Mystic 0.5 to 7.1, Priest gown 0.5 to 11.1, Infinity 1.7 to 6.6, Dagon'hai 0.8 to 11.0, Darkness 1.2 to 6.8. The worst single point is 6 to 40 off with Virtus. For capelets Virtus's mantle, without its sleeves, gave the least growth in the barrage: 20, real tops 16 to 25.
