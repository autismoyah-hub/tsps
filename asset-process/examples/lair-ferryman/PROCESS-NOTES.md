# Process notes (frozen v22), lair-aj
1. **An object that changes state in a film starts at a RANDOM frame** (`loc ID X Y 10 ROT START` in film.py; the client does it to every animated object). The lamps that should have drifted off slowly were half way out in the first picture, each eighth at another moment. `craft/object.md` says "Films here pin it to frame 0", but only the standing pieces are pinned; a `loc` line of one's own needs ` - sync` at its end. examples/lair-sun/film.py lacks it too: its eyes and hands start anywhere.
   A state looks right in a single still. Look at three moments of every state.
2. **`Lair.scatter` cuts by whole pieces, so a smooth skin cannot go through it**: either every face stands alone (`pane`: crumpled paper on anything round) or the whole floor is one model. Missing: a welded skin with a point it is seen from, and a cut that keeps shared points. Did instead: `skin()` in parts.py (rows of points, one smooth sheet) and a cut by faces for the hide in build.py. For organic lairs (caves, hide, flesh) this is the first thing wanted; `plate` and `stone` are for masonry.
3. **`band(look=up)` winds overhanging and upright faces by chance** (their turn toward the look is about nothing): black holes along the hem. Give such faces a look of their own, outward.
4. **The ground's own slope looks out from under a floor with a free outline.** One tile of slope outside the last raised corner: pull the raised part .85 tile in. room.md speaks only of round discs. And the ground at 128 shows through a floor that lies less than about 8 above it where the floor has any relief.
5. **No tool to set one boss into the five real rooms at the same cameras.** `"real"` in ensemble.json shows a real place without him, and one place only. Wrote `beside.py` (30 lines: an ensemble with `at` and no pieces). Belongs in the kit: `ensemble --beside`.
6. `ensemble --stand` puts its players on a circle; on a floor that is not round some stand nearer the edge than others.
7. `rings` measures from a circle too: for a ray-shaped floor its "last two tiles" mix floor, amber and water. The numbers for the edge are therefore worse than the edge is, and cannot be compared well.
8. `export` of a folder with ensemble.json: `states=True` is reachable only from Python (`mapout.main(.., states=True)`), the command has no switch for it (none found in its help).

## What helped, most first
1. "Say what the place DID to this boss" and "the boss's own outline once more, in the first blockout". The whole lair fell out of the two together in the first quarter of an hour.
2. Three places blocked out whole, on one sheet, from four cameras: B, which I liked best as a sentence, was cut off by the picture in every play view.
3. Lamps in the seam (the vivid colour where floor meets wall) and "6 to 8 thin bands, each a step darker": worked at the first try and draws the outline.
4. "Floor calm, one figure": kept me from cutting slabs; his own spots are the figure.
5. `--stand` and `--near`: every fault of round 3 to 7 was found in one of them.
6. examples/lair-sun/film.py: the scene with states swapped in at cycles. `Lair.put(states=)`.
7. "Light falls outward" with numbers to hold it against.

## What was unclear
- Chapter 3 wants the seam vivid AND the first ring beyond the floor darker than the floor (42 against 57). With lamps on the water both cannot be had by paint; I took the seam.
- How big "short side 16 to 24 tiles" is for a floor that is not a rectangle. Mine is 27 x 21 over all, 14 deep where he stands, 6 at the root of the tail.
- What may stand on the floor: the mounds stand inside it at its far edge. I took them out of `walk`.

## Housekeeping
- Calling `mapout.main` straight from Python (point 8) wrote `__pycache__` folders into the frozen copy; I removed them again. Nothing else there was touched. Scratch deleted.
- In `edge.png` the players at the south-west and south-east points stand in the floor to the knees or waist: those tiles lie on the hem, where the ground slopes, and are closed by `walk`.
