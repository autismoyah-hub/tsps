# The Toothwalker, on the Gnawed Head

An old sea beast whose two teeth grew down to the ground, and he walks on them. A headland above the sea in daylight. Four attacks, a second form below half health, blowholes that answer him, and his tooth as a great weapon.

**Since the first filing (night of 22 December):** gore, stake, vault and plain attack got new clips (`trials/2026-12-22-moves3`: same names, lengths and hits; picked 10 of 20 before, 5 of 36 now), and the effects, the export and the films were brought to them. The special was first a handstand; that is kept in `boss/handstand/`.

**Look first:** `films/fight-right.mp4` (answered right) and `films/fight-wrong.mp4`, then `films/tells.png` and `boss/every-side.png`.
Ready to be shown; nothing here is accepted. **Played live since 22 December** (`E:/osrs-gallery`); the numbers that changed there stand here and in `export/fight.json`.

## The fight

| Attack | Sign | Answer | From first sign to blow |
| --- | --- | --- | --- |
| Brine | rocks up off the ground, mouth open, teeth in the air; a gob of seawater from his mouth | Protect from Missiles | 4 ticks |
| Stake | steps, rears and hauls one tooth high; one tile of ground splits under you; his ivory comes up there as he lands | step off the tile | 5 |
| Gore | steps and cocks head and teeth to his own left; the ground ahead and to that side is scored; scythes across (only when you are close) | get to his side or behind | 6 |
| The vault (special) | heaves himself up on his hind feet in two pulls, a tooth stamping down between them, throat blown; water creeps over the headland except round him; he falls flat | get in under him (within 3.9 tiles of his middle) | 8 |

Order: brine, stake, gore, brine, stake, vault. He walks to whoever he fights and turns to them; brine, stake and vault he starts from range.
**Below half health** (npc 50201, same clips) the lower jaw hangs with a second row of teeth and a red pleated throat that nobody has seen.
**The place:** the three blowholes spout when he falls flat out of the vault; at his death they throw up all they have twice, then lie still.

## Numbers

| | |
| --- | --- |
| Boss | 4 x 4 tiles, 608 long, 542 high (2.9 players), 1,108 faces, 16 colours, 21 joints; below half 1,244 faces, 18 colours |
| Clips | idle 160, walk 68, brine 90 + 60, stake 150 + 60, gore 180 + 60, vault 240 + 60, flinch 56, death 200 cycles |
| Effects | spit (gob and splash), stake (warning and teeth), gore (warning and torn earth), vault (flood and jets) |
| Place | 27 x 27 tiles on the game's own ground; three blowholes are the only pieces of our own, the rest are real objects |
| Weapon | `weapon/`: the Toothwalker's tusk, 170 faces, 10 colours, held and swung as the Soulreaper axe is, icon fits |
| Fight data | `export/fight.json`: `encounter check` quiet, adopts, plays in `fight.cjs` (which walks him now) and in the longer `fight_walks.cjs`; 49 places he may stand, the middle of the headland (119 until 24 December: from 70 of them whoever was on the farthest tile when the flood began came too late, running; `make_fight.py`, `steps_in`); 223 tiles of floor (70 of the ring lie under things or outside: nobody can stand there); he turns for two ticks after a step, or a throw went off behind him |

## Where things are

| What | Where |
| --- | --- |
| Boss | `boss/build.py`, `parts.py`, `rig_toothwalker.py`, `clips.py`; below half `boss/low/`; `boss/walking.webp`, `boss/reel-*.png`, `boss/check.txt` |
| Effects | `effects/*/build.py`, filmed `effects/*/attack-diagonal.webp` |
| Lair | `lair/world.py`, `land.py`, `build.py`, `film.py`; `lair/room-x2.png` |
| Weapon | `weapon/build.py`, `board.png`, `icons.png`, `motion-m-front34.png` |
| Server | `export/fight.json`, `export/PLUGIN.md`, `export/<piece>/` |
| Record | `notes.md`, `BLIND-TESTS.md`, `answers.csv`, `PROCESS-NOTES.md`, `lessons.md` |
| Rebuild all | `bash make_all.sh` (about two minutes), then `osrs run film.py right` and `wrong` in `lair/` |
| Ideas passed over | not filed: blockouts and hides are in the maker's night folder (`night/whole3`) |

## What is weak

1. **The skin is bare.** Found 2 of 6 standing (a real one in his place 0 of 3): "flat single grey, little colour variation". Everything added to cure that (knobs, barnacles, lit and shaded tones) made it worse.
2. **Half health is small from the play camera:** a red throat beside the neck. It reads from the front, the side and when he rears.
3. **The special's sign** was read right by 11 of 12 judges, but from eight stills seen together and with nothing else going on. A player sees it once and moving.
4. **The gore's mark and the brine are judged by nobody** since they changed. In the film the player who gets "to his side" stands right beside the cocked tooth: safe by the outline, close to the eye.
5. **The motion** counts are of the clips as strips (`moves3`), not of the fight with its effects. The brine's clip was not touched.
6. Faces under the boss chapter's usual count (1,108 against 1,500 to 3,900).
7. Sounds are chosen from the list by number and timed on paper; nobody has heard them.
8. Seen live since: walking, `afar`, the outline, the second form, the blowholes. He had stood still for a day: tufts of grass refused him every step (mended in the plugin).
9. The headland's and the stake's counts in `BLIND-TESTS.md` are of what was there before the floor was made flat and the mark got its chips.
