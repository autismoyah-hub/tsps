# Process notes (written as things happen)

1. `osrs.py study 4005,13812,6604 out.png --spot grass` (METHOD step 2 command, plus the listed spot): the camera frames scenery. Creatures are hidden behind a building, fences and a tree and the crops are useless (look/study-a.png). Did instead: ran study without --spot.

2. `osrs.py joints FOLDER` with `"clips": {}` in asset.json (a model built, not yet animated) dies with a bare StopIteration from joints' `a.clip(next(iter(a.d['clips'])))`. motion.md says to look at joints BEFORE animating. Did instead: wrote the clips first.
3. `osrs.py board FOLDER --spot grass` (and study --spot grass) puts the creature behind a grey stone building: front34, front and play views are mostly wall (look/grass.png). Only side and rear34 are usable. Did instead: used the arena default and tried `--spot dungeon`.

4. Scratch folder: `doctor` names D:\work\_kit-scratch and every picture command writes there. The brief said to work only in my folder; START.md does mention `OSRSKIT_SCRATCH` but I noticed late, so the runs before this note used the default scratch. Nothing was written under the frozen copy (checked: no file there is newer than VERSION).
5. Keeping "the last version" for `board X --versus LAST` (METHOD step 5) is not explained. Copying model.bin + asset.json to another folder fails with FileNotFoundError on clips/idle/seq.dat as soon as asset.json names clips. Did instead: set "clips": {} in the copy. A `board --versus-last` or a note would help.
6. `check` calls crossings BAD above the peers' count (ours 1100 at rest, peers 80), craft/creature.md says for layered bodies the number means nothing, METHOD step 7 says fix every BAD. The three disagree. It also names JOINT LABELS only ("head and head near (0,204,-111)") and averages the two mirrored sides, so the place shown is in mid-air between them. Did instead: wrote xr.py, which counts crossings by PART, at rest and posed. That showed (a) lantern into ear (fixed), (b) most of the motion increase is each rigid lantern crossing ITSELF: bars lying flush on a cap nick each other once posed points are rounded. A rigid single-label piece cannot collide with itself, so `check` could leave those out.
7. Fur / shaggy coat: the brief asks for a coat; creature.md offers only `s.blade` (narrow root, broad middle). Rows of blades read as leaves or bananas. Did instead: own `tuft()` in build.py (wide root, pointed tip, one bend). A fur section with a real furry peer's cut, and saying how much is paint (grain) and how much outline geometry, was what I missed most.
8. `s.limb` sets the last ring square to the path, so a paw whose path still moves back ends with a tilted sole, 8 units under the floor in idle and walk. Did instead: made the last two path points share x and back.
9. A closing disc made as `s.cap(s.ring(...))` on its own ring is drawn from one side only (my lantern caps vanished from above when the flame faded). Closing the same ring (`s.fan` + `s.cap` on it) is right. sculpt.py's `sheet` says so for tri/quad; `cap` does not.
10. `R.plant` returns the reach, but nothing reports it for hand-written clips; over 1 the foot just hangs. Did instead: collected it per clip in clips.py. A line in `check` would save that.
11. Death height: `check` compares with peers (0%, 34%, 74%) but the antler top is what counts for ours; I had to write a search over neck/head angles to lay the rack down. `R.settle` minimises height but was not obviously usable with a two-joint head with a minimum on the muzzle (not tried).
12. `motion`, `walk` and `reel` give strips and webp films; an agent can read only the strips. METHOD says "open the strip AND step through the film": I could not check real speed. A contact sheet at every key, or a note for makers who cannot play video, would help.
13. Housekeeping: the scratch folder reached 1.1 GB (I set OSRSKIT_SCRATCH inside my folder for the later runs and deleted it at the end). The earlier runs' pictures are still in D:\work\_kit-scratch.

## What in the process helped
- METHOD step 3: four blockouts on one board over a peer. The choice took one look and was never revisited.
- "The idea and the face decide", "say it in five words": led to the lanterns before any modelling.
- study / mesh of real peers; `close` beside their heads.
- sculpt.py: cut / between / opening / limb gave one welded body on the first build; `shadow`, `glow` + `R.fade` (flames and eyes going out).
- rig.py: `plant`, `gait`, `put` with parent None (hanging lanterns), `low` (floor contact). The clips were mostly right first time.
- `check`'s floor, join, strike and death-height lines.
- creature.md's light numbers (ambient/contrast) and "three tones by part".
