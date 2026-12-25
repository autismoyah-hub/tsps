# Process notes (creature-v, one-tile creature)
1. METHOD step 3 says show the chosen blockout blind with `osrs.py lineup`. A blockout has no clips, and `lineup` dies with `KeyError: 'idle'` (asset.clip). Did instead: gave the blockout a one-joint-per-part rig with an empty idle clip.
2. `s.graft('fin', onto=('arm',))`, where the arm is a limb grown out of an opening in the head, dies with `IndexError: too many indices for array` in sculpt.py `inside`: `onto` picks whole welded pieces by the part of their first face, so a grown limb cannot be named and nothing says so. Did instead: left `onto` out (the biggest piece).
3. A limb whose first ring lies partly inside the body comes out INSIDE OUT (dark, shows its far side), and build, `faults()` and `check` all pass it in silence; on a small creature the opening is only a dozen units across so this happens easily. Did instead: wrote src/inside.py, which steps half a unit along every face normal and asks by winding number whether it is inside its own shell.
4. creature.md / METHOD budgets and `check` thresholds were written on bigger creatures. For one tile: budget line says middle 1,010 tris but the real one-tile creatures of the same job have 260-720.
5. `check` on a creature with TWO limbs (two fins) runs the four-leg footfall rule ("each fore foot leaves the floor 0.12 of a stride after the hind foot of its side", BAD) and compares weight with "half of the real ones with four legs" (old form: "with many legs"). Meaningless here; ignored.
6. `walk` filmed a one-tile creature from so far off that it is ~15 px in the PNG strip (default zoom); `motion CLIP PEER SEQ` was far more use. motion.md's walk, attack and death numbers are all from two tiles and up; for stride and cycle I used the toad beside it instead.
7. `lineup` needs idle AND walk (the second KeyError after note 1). With only one-tile peers to hand, judges mostly guessed
   the Rock Crab; naming peers in "lineup" by eye mattered (blind.md says so) and the first list I gave (from the kit's
   "nearest") was crabs, a mole-rat and a hand: poor foils.
8. No tool for a group on its own ground with a player, which this brief (and METHOD "Showing") wants for something met by the
   dozen. Did instead: src/group.py with stage.Scene. `board --spot` choices are few and none is a harbour, cellar or tide
   step; Scene takes any (x, y, plane) tile, which no page says. Used (3028,3217) quay, (3237,9867) sewer, (2852,3428) beach.
9. "Play size" is nowhere given in pixels. At the client's 512x334 view a creature 82 units high is ~20 px; the brief's 40 px
   is that at double size. The play board's thumbnail is too small to judge a face on a one-tile creature.
10. Words that did not fit a small creature: "the head takes 16% of the faces" (here the whole body is the head); skeleton
    "about 25 joints for one tile" (15 live joints were plenty); ground shadow is said for two tiles and up (none used);
    `close` default zoom 6 shows a one-tile head at ~100 px, `--zoom` stops at 8.
11. `s.graft` welded thin ribs and fin plates into non-manifold edges (3-4 faces to an edge); dropped. Drawing them out of
    openings (skip + bridge) worked. A flat fin out of an opening (bridge to a two-sided outline loop) is a pattern
    creature.md could show: webbed foot, crest, tail fin were all made that way.
12. `bridge` twists a limb inside out when the first ring stands edge-on to its opening (limb starting up-and-out from an
    opening that faces down). Cure: first segment straight out of the opening, then turn. See note 3.

## What in the process helped
- Step 3 (several different blockouts on one board) and the blind sheet on the blockout: chose the design in the first hour.
- "Odd in the body itself", "say it in five words".
- creature.md "one skin" plus `check`'s loose-pieces line: took loose faces from 60% to under 20%.
- `close`, `board --versus` for before/after, `motion` beside a real clip (it showed the walk and attack were timid).
- sculpt's cut / between(skip) / opening / limb / bridge; rig's reach, put, low, gait. `check`'s floor and crossing lines.
