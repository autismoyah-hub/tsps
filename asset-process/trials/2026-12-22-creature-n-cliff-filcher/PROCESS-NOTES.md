# Process notes (frozen copy 73a9336fed79), written from what happened

## Wrong or missing in the tools
1. `osrs.py close FOLDER --versus A,B` draws only FOLDER: `--versus` is silently ignored (tried to compare four heads). Did instead: `close` on each variant folder and stacked the close.png files with PIL.
2. `osrs.py mesh 15765,14857 --part head` showed the whole body of both, not the head (look/mesh-head.png). `--part arm` on the Venator showed its wing sheets. Did instead: used `close` for heads.
3. There is no tool to put the end of a long chain (tail, tentacle, neck) on a target. `R.reach` is for three-joint arms, `R.plant` for legs. A five-joint tail that has to come over the back without cutting through head and trunk is guesswork by hand: the first strike curled under its own belly, the second ended at its own chin. Did instead: wrote ik.py (random search, body and head as obstacles). This cost the most time and gave the biggest gains; a `R.aim(pose, chain, point, avoid=...)` would help.
4. motion.md gives pitch/yaw/roll for a body facing forward. For a limb that points up or back the meaning of each sign is not obvious, and roll on a hanging arm moves the hand the other way: my arms were driven into the chest for two rounds. A sentence or a one-joint picture would do.
5. `R.plant` ignores x, so it cannot keep feet where they are when the hips turn (yaw). Did instead: `R.reach` on the leg plus `R.put` on the foot (clips.py `planted`). motion.md could say this; it names reach for arms only.
6. `check` counts a thing held in a hand (crown in fingers) and knees folding as BAD against peers that hold nothing; there is no way to mark a pair as meant. Its walk line also counts the thighs into shins of a bird leg.
7. `board --spot snow` (the nearest to a salt flat) shows a black sky and a white wall behind the creature; the ground renders pinkish grey. There is no salt or white open ground. Used sand (start of the job) and snow (extra).

## Missing from the text
8. How to choose peers by level: the need was "combat level about 110" and `find` has no combat level. Guessed slayer monsters by name and age.
9. Nothing about holding an object, or a hand that must read as a hand. The hand was built flat (easy numbers) and was invisible under what it held in every view until it was turned 45 degrees at rest. A line: "a held thing hides a flat palm; rest the hand upright and look from the front".
10. Nothing in craft/ about faces that appear only in a clip (the coins). Found in the docstring of `Skin.glow`, and it works well.
11. METHOD step 5 says `board X --versus LAST` but not how to keep LAST. I copied model.bin and asset.json to a folder with "clips": {} (a trick found in the wickstalker's process notes).
12. METHOD says to step through the films at real speed; an agent can only read the strips. Poses that read well in a strip could still snap.
13. Nothing on where the strongest frame of an attack should be judged from. From the front quarter my hit frame shrank into a lump although the side view looked good; "look at the hit key from front, side and front34 with `board --clip attack --key N`" would have caught it rounds earlier.

## What helped
- METHOD step 1 (five words) and step 3 (blockouts over play size): the idea and the body were settled in two boards and never reopened.
- creature.md: one welded skin from `cut`/`between`/`opening`/`limb`; fingers drawn from a row of quads; unequal eye/brow sections; ambient/contrast numbers. The first full build already had no holes.
- `board --spot sand`, the play-size board, `close` beside real heads, `reel` with `--views`, `walk` in the client, `board --clip --key` for single poses.
- `check`: floor faults (found the death 40 units under), eye ring outside the skin, join distances (found a crown toss that jumped 90 units).
- rig.py: `gait`, `plant`, `put` (crown in the air, coins), `settle` (tail on the ground), `fade`.
- The wickstalker example's process notes saved a repeat of two of its problems.

## Other
14. Scratch grew to 1.1 GB, as START.md says; OSRSKIT_SCRATCH inside my folder was honoured and it is deleted. Nothing under frozen/ was changed (no file there is newer than VERSION; osrs.py itself stops bytecode).
