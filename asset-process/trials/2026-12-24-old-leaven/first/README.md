# Old Leaven

A sourdough starter nobody ever baked. You tip a pot of flour into the proving trough before the great oven, it climbs out, and at half health the oven roars and bakes him.

**Ready to be shown, not accepted.** Only the owner accepts. The judges were small AI agents (opus and fable).

## Look first

1. `right.mp4`, the whole fight answered right (from the feeding to the death).
2. `beside-real-bosses.png`, him (raw and baked) beside General Graardor, K'ril, Bryophyta and the Shellbane gryphon, with a player.
3. `wrong.mp4`, the same fight answered wrong: every attack hurts.
4. `boss/board.png`, `lair/room.png`, `drop/board.png` and `drop/icons.png`, `pet/pet.png`.

## The fight

Before it: **Feed** the trough (needs a pot of flour, item 1933). The dough climbs out (clip `rise`, 7 ticks).

| Attack | Warning | Answer | Ticks, sign to blow | Max |
| --- | --- | --- | --- | --- |
| Floury fist | draws back a paw | pray melee | 4 | 18 |
| Lump | pinches a ball off himself and holds it high | pray missiles | 5 | 24 |
| Knead | kneads the air; flour and swelling dough on the 3 by 3 round you | step off it | 6 | 34 |
| Prove | knots down, swells; dough balls rise over the yard from 3.7 tiles out | get in beside him | 8 | 50 |
| Steam (below half only) | draws tight and rattles; the floor round him cracks and glows | get away from him | 7 | 50 |

At half health (`half`) the oven flares and he becomes the baked form: crust brown, ember eyes, the proving cloth charred. He dies sagging into a flat loaf. Hitpoints 500, level 230.

**Drop:** the Baker's peel (the paddle left in his head), a two-handed weapon held and swung as a godsword is. **Pet:** Little Leaven.

## His numbers beside real ones

| | Old Leaven | Real ones |
| --- | --- | --- |
| Footprint | 4 tiles | Graardor 4, K'ril 5 |
| Height to the crown (a player is 190) | about 490 units | 500 to 600 for upright 4-tile bosses (craft/boss.md) |
| Triangles | 1,721 | 4-tile creatures: 1,190 / 2,150 / 2,810 (10th, middle, 90th; craft/creature.md) |
| Hitpoints, level, max hit | 500, 230, 50 | from memory, **not checked**: Sarachnis 400 hp, Scurrius 500 hp |

## What the judges said

"Found" = picked ours as the one not made by Jagex, among three real ones. Chance is 1 in 4. All 93 answers are in `judges.csv`.

| Asked | Ours found | Note |
| --- | --- | --- |
| Standing, frozen version | **4 of 8** (opus 3 of 4, fable 1 of 4) | a real Minotaur in our places: 2 of 8 |
| Same, earlier versions | smooth blob 6/6, with tub 5/6, with cloth 0/6 | the count moves with the company drawn |
| Second (baked) form | 1 of 4 | |
| Plain blow | 1 of 4 | |
| Walk, knead, death | 0 of 2 each | |
| Prove (the special) | 2 of 2, then 1 of 4 after mending | |
| The place | 3 of 4 | **his weakest part** |
| Weapon icon / in hand / pet | 0 of 2 / 1 of 1 / 0 of 1 | |
| Which four of twelve would you remember | 5 of 5 early, 2 of 3 final (chance 1 in 3) | |

## What `rehearse` and `health` say at the end

`encounter check`: "it can be played". `encounter rehearse` (`rehearse.txt`): **0 broken, 0 not fair or not as told**, 2 to look at: the clip `attack` is played by nothing in the fight (it is there for a server's plain blow), and 3 of 513 struck tiles lie on the very edge of the prove mark. "Asks nothing" (standing beside him through Prove) is that attack's answer.

`health` (`health.md`): boss, baked form and pet, **0 lines over 3**; the worst is 2.7 (skin drawn out at his chest during `prove_warn`). `health` could not look at gear, effects or the lair (KeyError / no asset.json), so those have no such line.

## What is weak

- **The place** is found: a flat green beyond the wall, stock props round the rim, and a floor of our own that judges see is not the tile grid. Plainer ground was found as often.
- **The paddle reads as a cleaver or club** at thumbnail size ("fat ogre with a cleaver" in the memory test), and one of two "what is it" judges said ogre chef, not dough.
- **His face** is the thing both named as worst made.
- He is soft and pale beside real bosses; "reduced sculpt" is what finds him.
- **Prove, walking:** from the worst floor tile it is up to 11 tiles to safety and there are 6 ticks to move: enough running (12), not walking. `export_src/fair.py` counts it.
- Arms are asked to reach further than they are long in several clips (they stretch); `check` lists skin drawn thin on the specials.
- The second form's attacks look like the first's but for Steam.
- The knead mark is flour blots with gaps, not a filled square.

## Not checked

- **Nothing in a live client or server.** The films are the kit's own plugin without a server; `encounter adopt` was not run.
- The trough's "Feed" click, the flour requirement, the drop and pet in play.
- Sounds: the game's numbers, never heard.
- The judges did not see the films; two saw a storyboard before the last mends to the floor effect.
- Whether the owner likes it.

## Folders

`boss/` (and `boss/low/`), `effects/` (knead, lob, prove, steam, gush), `lair/`, `drop/`, `pet/`, `export/` (with `fight.json`), `export_src/`. `export.sh` writes `export/` again; `mk.sh FOLDER..` rebuilds, exports and checks. `beside/`, `judge/`, `hides/`, `scratch/` are working material. See `stumbles.md` and `ideas.md`.
