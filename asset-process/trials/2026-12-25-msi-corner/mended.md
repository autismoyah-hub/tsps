# The eighth round: what a stranger on another machine stumbled over (25 December, from 02:56)

Base: the live tree at 1d86c89f3. 20 judges (10 Opus, 10 Fable). Nothing written outside this folder.

## Every row of `stumbles.md`

| Row | What was done |
| --- | --- |
| Player's movement cannot be judged (18 min) | `lineup WEAPONFOLDER OUT --special`, `--attack`, `--swap turn`: eight moments among three real ones of the same hold, same clothes, on the same tile. 29 real specials looked at whole. `craft/player-motion.md`, "What real specials do, and ours do not" |
| Wall things with shape 4 (10 min) | `ensemble` says IN THE WALL and does not count them. Not a guess: of 2,562 wall things of the game 1,014 of 1,024 of shape 5 have a wall of their own tile, of shape 4 only 136, and those reach out beyond the wall; only what does not is called |
| Server tests (10 min) | one `fight.cjs` for all: floors of tiles, bosses that walk, sleepers (touched, told of, or come near enough), the hand of the second half, what he shouts. Run on the 19 recorded fights: all play. `fight_steps.cjs` was an older copy and is gone |
| Hole in the haft (8 min) | **It is not the length.** The client rounds each corner to a pixel; a face whose corners then lie on one line is not drawn. The same haft cut or not cut has holes at other zooms. `gear icon` says IN 2 PIECES, `--fit` avoids it, gear.md says what helps |
| Skin in the bag (4 min) | `save_inventory` leaves out face, arms, beard and eyes of a donor; 129 of 135 real pieces do. `skin=True` keeps them |
| "head_models" (6 min) | the message names the chat heads that go with his head and beard, counted from the real people who wear them; figure.md says the form; `examples/salt-raker` has one line of it and no code |
| `--swap turn` (6 min) | for rooms, lairs, creatures, objects, gear and movements: same company, same places, the next one in ours' place |
| "4 game creatures" | the key says what is shown; a room is "rooms", a boss in his place "bosses, each in the place where he is fought"; a test over all kinds |
| Ground (17 min) | `scenery grounds [RRGGBB]`: 91 paints (99 of 100 tiles of the map) as the client lays them, and the ten nearest to a colour, 12 seconds; keys of a tile, blending and missing 'high' in room.md |
| Order of the export (4 min), a lair's build.py (2) | encounter.md, step 10, as five commands; `osrs.py build LAIR` runs a folder without asset.json |
| 'pelvis', `fall` on four legs, `bend` | the message says pelvis='hips'; d.up, d.down, d.rest; `calls fall4`; bend goes by where YOUR middle joint points, not by fore and hind (cairnback and pelagios have it the other way round) |
| no "clips" | says so, and names what is compiled |
| `quicker`, `--zoom 2.5`, `lay_flat`, moves.py | on the page; a clear stop; the broad side is found by itself; one line in player-motion.md |
| two venvs, "First try", scratch folder | one name; `C:/osrs/work`; the README sets the scratch folder first |
| +z in flight | effect.md: what trails lies toward PLUS back |
| `--part` of an effect | said; **and mended: without it a thing in flight was lined up among hits** |
| reel, `gear turns` | `reel-all.png`, a row a clip; `--xan`, `--yan` |

Not mended: a lair piece (`Big`) still has no `lump`: it could only be had with another `finish`, which would change lairs that stand; `gear icon --fit` still writes asset.json anew in its own layout; no better shelf than 1016 was looked for, it is a matter of its turn (said in room.md).

## The light copy, its README followed

In an empty folder of mine, every line as it stands, with `C:/osrs` read as a folder of mine (no such folder is on this PC, and I write nowhere else): twice, 2:17 for the setting up with the 190 MB fetched, then the whole of it with the files already there, 2:36. `doctor` clean, the board drawn. What it showed:

- **I deleted 1.14 GB that was not mine.** `osrs.py game` cleared the DEFAULT scratch folder, `~/osrskit-scratch`, at 03:47: the contents of `overlays`, `cells` and `ui-views`, drawings the kit makes again by itself, left there on the evening of 24 December by somebody's trial of a fresh pull. Nothing else in it was touched. It cannot be brought back; the kit draws it anew when it is wanted. Cause: the scratch line stood after `game` in the README, and `game` cleared whatever folder it found. Both mended: the README names the scratch folder first, `game` clears nothing (test).
- `--attack` of a player's weapon needed a server's table that a stranger has not got (and that says nothing of most weapons here either): 27 plain blows by the clips' own names are in the kit now.

## Found besides

- His special, 12 of 12 on his own sheets, is 2 of 4 in the new line-up. Ours together 7 of 14, real ones in their place 1 of 6. I had expected 8 to 10 of 14.
- What it is: in ours hips and legs go to extremes together (31 to 62 units in one key, real ones 13), the weapon does not go back first and hardly turns.

## Read as a whole

Contradictions put right: boss.md and ideas.md sent a plain body back to step 1, METHOD's first road wants one; encounter.md's blind step did not know `judge believed`; server.md told the order of the export a second way. Said twice and gone: the commands of a fight, ticks to pray, clashing numbers, the tortoise, the light baked once (three places), leading colours, rooms in blind.md's table, two real bosses in the chat table.

## Numbers

- Tests: 218 OK, 3 skipped, on the state of the patch (trials away, as always; the one test that needs them, the light copy's, run apart in `whole/`: OK).
- `editor8.patch`: 63 files, one of them deleted, LF; laid on copies of the live files (HEAD 85a54c5d4, none of mine moved since 1d86c89f3) it gives this tree file for file.
- START, METHOD and chapters: 52,402 words before, 52,622 now, with three new sections (specials, a whole corner, the order of the export).
- `light/`: 344 MB, version in its VERSION. `pull/`: the copy the README was followed in.
