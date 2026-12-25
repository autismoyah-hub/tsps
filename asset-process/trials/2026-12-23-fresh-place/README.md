# Osric's bell yard: knock a new bell out of its clay

**Nothing here is accepted.** A judge's pass means "ready to be shown"; only the owner accepts.

## Look at these, in this order
1. `place.png`: the whole place from where a player stands.
2. `work.webp` (strip: `work-strip.png`): in by the gate, three blows, the clay bursts off, the bell stands bare.
3. `mould/look.png`: the thing worked, in its five states.
4. `founder/lines.png`, `founder/reel-idle.webp`: Osric, his five lines, and him trying his handbell.
5. `window/states.png`, `window/film.webp`: the window.
6. `handbell/board.png`, `handbell/icons.png`, `handbell/special-front34.webp`: what one earns, worn, as an icon, and rung.

## What one does there
The bell stands mouth down on brick in its coat of loam. A few seconds after a player opens it the clay cracks, and **the crack runs on**: crown, waist, lip, and then into the bell. Whoever strikes the lowest place it has reached takes off all above it in one blow. So: strike now and be sure, or let it run and have more. One blow counts three bells, two count two, three count one; let it run too far and the bell rings flat and goes back in the pot. A blow on sound clay costs one of three "soundness". (As first made one waited and clicked the only crack there was: nothing to decide. Changed after the live round of 23 December, `E:/osrs-gallery`; there the handbell comes after three.) Reckoned with a visitor of 0.8 to 1.3 s: strike at once 2.1 a minute, wait for two bands 5.6 with 8 in 100 spoilt, to the lip 6.7 with a third spoilt. Twenty earn the **Founder's handbell** (weapon hand; "Ring" plays a shake of it).

## Folders
| Folder | What | Made of |
|---|---|---|
| `founder/` | Osric, talking head, idle with the bell | the game's player parts, our bell |
| `mould/` | the worked thing: whole, crown off, waist off, bare, cracked | ours |
| `beam/`, `trough/` | three finished bells on a beam; the loam trough with a spade | ours |
| `yard/` | the walled yard: furnace, anvil, bench, barrels, crates, fences, trees are the game's | `make.py`, `land.py` |
| `burst/` | the clay coming off (one graphic for each band) | ours |
| `window/` | "The Bell Mould" | the game's frame and letters, our drawing |
| `handbell/` | the reward: worn (male, female), icon, ring clip | ours |
| `server/` | exports and a plugin | see `server/README.md` |
| `judges.csv` | all 110 answers | |
| `stumbles.md`, `ideas.md` | | |

Rebuild: `osrs.py build <folder>` (handbell before founder), `osrs.py ui build window`, `osrs.py run yard/film.py [still]`. Checked from a copy of this folder: all build.

## The judges
Each saw one sheet: one piece among three real ones, and named the one not made by Jagex. **Chance is 1 in 4.** "Real in its place" is the same kind of sheet with a real piece where ours stood.

| Part | Ours found | Real in its place | Mean sureness, ours / real | Judged form differs from what is handed over |
|---|---|---|---|---|
| Founder, standing | 2 of 8 | 1 of 4 | 38 / 37 | bell in his hand since made a little smaller; new idle |
| Talking head | 1 of 4 | 2 of 4 | 53 / 49 | no |
| Mould | 3 of 8 (Fable 3 of 4, Opus 0 of 4) | 0 of 4 | 54 / 48 | fallen shards drawn in by a few units |
| Bell beam | 2 of 3 | not asked | 53 | feet raised 7 units |
| Loam trough | 1 of 3 | not asked | 46 | no |
| Yard | 2 of 8 | 0 of 4 | 51 / 59 | ground and things outside the fence added |
| Clay burst | 0 of 4 | 1 of 3 | 56 / 41 | no |
| Window | 3 of 8 | 0 of 3 | 47 / 48 | made 30 narrower, 20 shorter; "waiting" states added |
| Handbell icon | 0 of 4 | 0 of 3 | 48 / 50 | no |
| Handbell held | 0 of 4 | 0 of 3 | 48 / 55 | worn bell .86 the size, female one moved into her fist |

Earlier forms that were found, and why they were changed: mould 4 of 4 ("smooth, even, lathe-turned"), yard 2 of 4 ("props scattered"), window 4 of 4 ("flat dots, thin inset border, smooth vector bell"). The counts after a mending are the fresh ones above, but they are small: eight sheets decide little, three or four decide nothing.

## What is weak
- The mould is the piece a visitor looks at most, and Fable finds it: "smooth, even, lathe-turned bell with uniform dark bands". One try at tidier bands made it worse (3 of 4) and was taken back.
- Beam and trough read as too regular and one-toned ("too clean, single-tone wood").
- The blow is the game's: no clip or tool of ours. The plugin plays smithing (898); the kit's client draws no hammer for it, so the film uses a warhammer and the crush clip (401).
- The handbell's handle runs through the fist (`gear check`: 110 against at most 47 for real held things).
- The burst is small and soft at the far camera; its company on the sheets was other small effects.
- The mould's and beam's face counts are above their (small) peers in `scenery check`.

## Not checked
Played live since (work.json, `kit/extra/Work.plugin.js`); there is no sound. The walk of Osric was not looked at with `walk`. The yard was not tried on a real map spot. The owner has seen nothing.
