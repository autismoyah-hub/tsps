# The Sand Warden (made again, 22 December, four2 part two)
The prison went under the sand and he stayed with the last prisoner. **His hands are the cell:** four fingers each, thick, unequal, and between them something burns that has a face and lights him from below. He opens them and it is out; he turns them over and they are shut on YOU.
Build: `osrs.py build .` (build.py; rigdef.py the skeleton, clips.py the motion). Kit v31, no Blender, no picture generator. 2,227 faces, 39 joints (every finger two), classic skin, ambient 25 / contrast 25, five tiles.
| clip | cycles | what |
| --- | --- | --- |
| idle | 120 | looks into his hands; once it leaps and he tightens them finger after finger, then he looks at you |
| walk | 72 | carries the light level before him, it streams behind |
| attack | 68 (was 80) | folds round the cell and winds it to his left hip, swings it up behind his shoulder and squeezes, steps in and hurls it across you: every finger lets go; the far hand runs on, the near one catches it, he gathers it finger after finger. Blow at 33 |
| lockup_warn | 120 | four ticks: the hands come apart, it climbs over his head and grows, the open hands stand either side of you |
| lockup_hit | 30 | both hands turned over and shut on the floor, at 4 |
| lockup_recover | 70 | takes the cell up, turns it, shakes it, looks in |
| defend | 48 | NEW: folds himself round the cell |
| death | 196 | one finger is forced up, then all; it is out and gone; he looks at his empty hands; the robe goes down, the hands lie open; fades |
| lockup_full | 220 | the three in one, only for filming |
Clip names and lengths of the old one are kept; skeleton and clips are new.
Effects (`effects/`, both new; old names and places kept): `mark` 120, the shadows of two hands come in from either side of your tile and shut finger after finger on the last tick; `cell` 40, sand driven out from under the real hands: play it 4 cycles into `lockup_hit` (124 from the start). The keyhole and the iron cage belonged to the iron warden.
**The server must know: he reaches two tiles, no further.** The hands close 4 tiles in front of his middle. The old one's iron cell came down wherever you stood; at range this lock-up misses.
Gone from the old: cage head, iron cell and chain, pauldrons, cloak, disc.
Judged in fresh line-ups, one found him: this version 0 of 3 (sonnet; too few to mean much). The three versions before it, each redrawn after its answers: sonnet 3 of 8, not asked, 3 of 8 (real ones in his place 4 of 8 and 2 of 4); opus 3 of 4, 6 of 8, 4 of 5 (real ones 3 of 4). Walk of the first version 1 of 4 (real ones 2 of 4). Remembered, first version, 2 of 3.
Not judged: this version's walk and memory; the effects; the longer reach of the lock-up, which came after the last judge.
Worse than real ones: his back is three tones of one red and a cord; seen from behind the near sleeve hides its hand; from the front corner eight fingers cross and take a moment to sort out; shut on the floor, the play camera sees mostly the backs of the hands. `check`: fingers pass through each other in defend; feet 26 under the floor on single keys of the walk, 15 in the lock-up. Nothing of it was tried on a server; clips were judged from strips.
**Round three.** The light is now a sheet of its own (glow `light`): it goes out with the fire in the death (42 to 70). The armpit moves half with the arm: the side no longer tears. The new attack: 0 of 5 before opus, 0 of 5 before fable. Standing, version four was found 0 of 8 (opus) and 2 of 8 (fable) by the director's judges; he looks the same now but was not asked again. `check` counts more crossing faces than before (722 at rest): that is the sheet of light lying on the cloth. In the new attack his near hand passes through the edge of the hood at 40. Small patches 17%.
Not accepted by anybody: ready to be shown.
