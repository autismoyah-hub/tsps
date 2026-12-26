# Rimeglass finished: the blow of one fore leg, amber effects, legs, pet, drop
23 December 2026, 07:24 to 07:46 and 09:13 to 10:05 (clock). Kit v43 for drawing, the tree of 11abf4c9c for the patch. **Ready to be shown, not accepted: only the owner accepts.**

**As he is played (live since 23 December, `E:/osrs-gallery`), and as he is filed now:** the ice comes a tick later (`ice_warning` 180 cycles, frost with it): of those who walk 14 of 16 get out, before 4 of 17. The fight has 147 tiles of floor, not 172 (25 lie under boxes, boulders and the gate), and he stands on 41 places, not 72: from each the ice is left in two steps. The paw has no line: it lands a tick after its sign, one keeps Protect from Melee on. The unlit panes of the second form are half as light, or lit and unlit are one. `bash make_all.sh export` makes all of it. The films are older.

## What is new
1. **The basic attack is another.** He turns his head away and lifts his left fore foot beside it, holds it (cycles 22 to 32), brings it down across at 36, rakes the floor, gathers his feet. Under it lies the whole of a real blow (the Maxilla beast's swipe, `strike(.., 'swipe')`, turned down to 36 %, so the shell hardly turns). 72 cycles, in fight.json it is called `paw`.
2. **The second form throws its own colours.** `"forms": [.., {"from": 0.5, "npc": 50201, "graphics": {"frost": "frost-low", ..}}]` in form, `check`, `begin`, `adopt`, plugin, stand-ins and film, with a test. The patch is `kit.patch`; the kit's whole offline test run passes with it (54).
3. **Legs.** Hips and shoulders lie deep under the shell; nothing is asked for more than its length now (it was 1.47), in any clip. What stands draws the shell to it, the shell never goes into the floor. All four legs are of one making, with claws; the rim plates have seams and a pale lower edge. **The panes are the old ones:** two cures of the patches were counted and were worse.
4. **Skylight, his pet:** his own model at 23/128, his walk in six tenths of the time; once in each breath-round the light comes on in him, row by row. Item: all of him, lit. "Nobody is home, but they left it on."
5. **The drop, Rimeglass pane:** a shield that is one pane of his shell with the three rim plates it grew on. "Somebody used to look out of this."

## Every count (90 judges; found = ours picked, one of four)
| | opus | fable | a real one in our place: opus | fable |
| --- | --- | --- | --- | --- |
| standing, handed over (c) | **6 of 8** | 0 of 8 | 4 of 8 | 2 of 8 |
| standing, even patches (a), stopped | 3 of 4 | 1 of 4 | | |
| standing, one tone a pane (b), stopped | 3 of 3 | 0 of 3 | | |
| second form | 3 of 6 | 0 of 6 | 2 of 4 | 2 of 4 |
| the blow of the fore leg | **8 of 8** | 0 of 8 | | |
| **the game's own tortoise with her own attack, in our place** | **4 of 4** | 2 of 4 | | |

Filed this morning: standing 4 and 0 of 8, second form 4 and 0 of 6, bite 5 of 6 and 0 of 4.
Expected (expected.txt): standing 4 and 0, second form 4 and 0, blow 4 and 1 (**wrong**), the real tortoise 3 and 1.
**I froze three times, not once:** twice the standing count was stopped and the panes changed; those answers are in the table.

## What it says
- **The blow is not cured for opus, and cannot be measured this way.** He says of ours "the shell tips as one rigid block, hind feet planted, tail barely reacts", and of Jagex's own tortoise the same words, 4 of 4. A body in a rigid shell is picked whoever draws it. Fable never picked ours. By my eye it is the best of the four: from the side the lifted foot says what comes.
- **The standing form is not better than the filed one** (6 of 8 against 4 of 8, too few to call it worse). Named: the patches (every version of them), "even plates", a brown body plainer than the shell. It is his idea that is named; I would leave him.

## Weak, not done, not known
- When he comes down his fore legs fold in under the rim; one judge says rightly that nothing catches the weight.
- One judge saw specks under the neck and at the rim: single pixels at the lining of the front arch. Not mended.
- The blow lands a tick after its sign, as basic blows do: `encounter film` says it cannot be answered in two ticks. Pray melee by habit and change for the light.
- `check` still says BAD (work/check-rt.txt, shorter than before: open edges 188 for 224, crossings 874 for 994): the blow "one block" and "too little is seen of it". `gear check` says the shield passes through itself where the straps lie, and through head and body in the block (work/check-drop.txt); real shields less.
- Pet and drop were looked at beside real ones by me and asked of nobody. The pet's item has 1,950 faces (real ones about 700).
- **Found on the way and in the patch:** the filed lair could not be adopted (65 tiles wide, one too many): it is 63 now, and `one_square` no longer refuses a room in which nothing changes. `check` broke down on a field written into the row itself.
- **He struck the way he had walked.** Seen in the film: after a step the blow began before he had turned. New and only for who asks for it: `"place": {"walks": true, "turns": true}`, two ticks to turn after a step, with a test. The film's recorder also told him to look at his visitor only once and he forgot it; now each tick, so other bosses' films may show them turned better than before.
- 14 fights (every fight.json in the trials, right and wrong) are row for row the same under the old and the new plugin with one recorder; four of these are of the oldest form and neither plays them.

## These replace the filed ones (trials/2026-12-23-rimeglass-again)
| folder | what |
| --- | --- |
| `rt/`, `rl/` | the boss and his second form, with `effects/` (unchanged) |
| `export/` | all of it: fight.json, boss, boss-low, ice, light, ice-low, light-low, lair, **pet, drop** (new) |
| `lair/` | two tiles narrower at the edges |
| `films/` | fight-right, fight-wrong, fight-below-half: from fight.json by `encounter film`; lair/film.py is no longer needed |
New beside them: `pet/`, `drop/`, `kit.patch` (against 11abf4c9c, `git apply -p1` in `unified/`), `PIC-*.png`, `answers.csv`, `keys.json`, `ask/`, `expected.txt`, `lessons.md`. Not to be filed: `fz/`, `K/` (the patched kit), `U/`, `bt/`, `look/`, `work/`, `scratch/`.
