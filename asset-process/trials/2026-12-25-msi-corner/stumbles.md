# Stumbles
Times are this PC's clock (Pacific, 24-25 Dec 2026). "Lost" is a guess in minutes.

## The setting up, in short
From the start of the clone (22:55:10) to the first picture of the game: 6 to 7 minutes. `doctor` was clean at 22:59, four minutes after the clone. Nothing failed to install. What did not go as the README says is in the table below (two venv names, the default scratch folder, the first example writing into the game folder).

## Setting up
| time | doing | what the text said or did not say | what I did | lost |
|---|---|---|---|---|
| 22:55:10-22:55:43 | clone | 19185 files; README says "about 2 GB of disk", clone itself took 33 s | nothing | 0 |
| 22:56 | first read | README.md and START.md name two different venvs (`../osrs-venv` against `../venv` + activate) | used README's `../osrs-venv` | 1 |

## Making
| time | doing | what the text said or did not say | what I did | lost |
|---|---|---|---|---|
| 23:07 | otter's death with `fall` on four legs | `calls fall` names d.arch, d.knees, d.down, d.rest; on four legs there is no d.arch or d.knees (it has up, down, rest), and it does not say so | opened kit/osrskit/down.py | 2 |
| 23:07 | otter's clips | `carriage`, `strike`, `fall` assume a root joint called 'pelvis'; a rig whose root is 'hips' fails only when the pose is made | passed pelvis='hips' | 1 |
| 22:58 | first picture | `game` reported the kit's default scratch as a folder in the user's home; README does not say scratch goes outside the work folder, nor to set OSRSKIT_SCRATCH before the first command | set OSRSKIT_SCRATCH to a folder of the work folder | 2 |
| 22:58 | README "First try" | its example writes pictures into the game-files folder (the README's game folder), mixing our output with the game's cache | wrote elsewhere | 0 |
| 23:08 | otter leg bend | nothing says which sign of `bend` a fore leg and a hind leg of a four-legged beast want | tried both: fore 1, hind -1 | 3 |
| 23:09 | `reel` | KeyError 'idle' when asset.json has no "clips" table; the message does not say the table is missing | listed every clip in asset.json | 2 |
| 23:10 | pet | `osrs.py calls quicker`: "nothing called quicker on the page", though craft/creature.md tells you to use `pets.quicker` | read the text's example instead | 1 |
| 23:20 | leather inventory pictures | a donor piece (coif 1169, snakeskin body) brings the wearer's skin with it into `save_inventory`: the bag shows a face and arms. gear.md does not warn | deleted skin-coloured faces before save_inventory | 4 |
| 23:26 | robe hat on donor 1169 | the NOTE that a donor hides the head is printed at build only, not by `gear new`/asset.json docs | `"hides": []` on the head piece | 3 |
| 23:27 | edit asset.json after `gear icon --fit` | --fit rewrites asset.json and reformats it, so a text replacement planned on the old layout silently did nothing | edited with python json | 2 |
| 23:31 | weapon icon | `lay_flat(model)` with the example's default laid the flat fork edge-on; the text does not say which argument turns the broad side to the camera | `lay_flat(m, edge=(1,0,0))` | 3 |
| 23:32 | player clip script | examples/weapon-gaolkey/moves.py cannot be run by itself (ModuleNotFoundError osrskit); player-motion.md does not say it is run by `osrs.py build` via asset.json "build" | listed moves.py in "build" | 2 |
| 23:33 | `gear motion --zoom 2.5` | zoom must be a whole number; a traceback says so | 3 | 0 |
| 23:36 | room shelves | stock id 1016 ("Shelves") stands as two thin posts from the room views; the text gives ids without pictures | to be replaced | 2 |
| 23:40 | boss strips | reel puts 10 frames of 23 clips far apart; no one sheet of all clips | stacked them with python | 3 |
| 23:45 | the lair script | craft/room.md says how to call `ground.place` but not that a lair's build.py is run by plain python with PYTHONPATH=kit/kit, not by `osrs.py build` (no asset.json); learnt from the failure | ran it with PYTHONPATH | 2 |
| 23:45 | a basket of eels in the lair | a lair's piece ('Big') has `rope` and `turned` but no `lump`, unlike Piece/Mass | `turned` | 1 |
| 23:45 | ground under the fight | nothing says which keys a tile dict has ('over' is water) or that 'high' can be missing on water; copied the fill loop of the gravel trial | read lair/build.py of a trial | 5 |
| 23:47 | fight.json | the order (export, make_fight.py, begin, check) is only in a trial's export.sh; the encounter text itself is in `osrs.py encounter` and was enough for the fields | copied the trial's layout | 4 |
| 00:21 | Put the player's special blind beside real ones | README/blind.md give `lineup --special` for bosses only; on a player movement's folder it dies with `KeyError: 'size'`; `craft/player-motion.md` says nothing about judges | opened kit/osrskit/moments.py (traceback); will make my own sheet of strips beside real specials | 3 |
| 01:20 | Inventory picture of a pole weapon | `craft/gear.md` / `gear icon` say nothing of it: faces about 54 units long on the haft were simply not drawn (a hole in the middle of the shaft), no warning | cut the haft's rings every 40 units | 8 |
| 01:25 | Try the exported fight with the kit's server test | `tests/fight_steps.cjs` crashes on a floor that is a list of real tiles; `tests/fight.cjs` never takes the object that wakes him (so nothing plays and it prints only "left alone: health 108 of 240") and its stand-in has no `forceChat`, so every "say" row throws; no text mentions either | copied fight.cjs, made it take the catch first and speak | 10 |
| 23:45-00:15 | (my own fault, not the kit's) a heredoc of mine hung in a background shell | - | stopped it, wrote the file with the file tool | 30 |
| 00:21 | Effect beside real ones | `lineup FOLDER OUT` on the effect's folder looks for `FOLDER/projectile/asset.json`; that `--part` is needed for each of the three is easy to miss | `--part projectile/impact/warning` | 2 |
| 00:27 | Talking head for a person | `head` needs "head_models" in asset.json ("no \"head_models\"" and no more); craft/person.md does not say how to make a head model of one's own | read kit/osrskit/talk.py | 6 |
| 01:12 | The trap on the pet and in the sheets | a shape of rings reads as a brass horn at pet size; nothing in the text warns that thin open work of one paint turns into a solid | opened staves | 5 |
| 01:40 | Control sheet for a room (`--swap turn`) | blind.md: put a real one in ours' place with `--swap turn`; for a room it dies with `ValueError: invalid literal for int() with base 10: 'turn'` | `--swap X,Y,PLANE`; the first room I picked gave "no closed room", a second worked | 6 |
| 01:44 | What the judges are asked | a room's sheet and the boss's standing sheet are asked about as "4 game creatures" (the key has no kind); judges answered "these are buildings, not creatures" | left as the kit writes it; it may have cost or given finds | 0 |
| 01:45 | Player movement in the count | no `lineup` for a player's movement, so no control with a real one in ours' place | own sheets of eight moments beside real specials; counted apart | 15 |
| 02:11 | `gear turns` pictures | the default camera tilt is far too high to read a held pole weapon | called gear.turns() with my own tilt | 3 |
| 01:59 | Spray behind the thrown sinker | nothing says which way +z runs for a projectile in flight; my spray flew ahead of the weight and only the judges showed it | turned the sign | 5 |
| 02:03 | Ground for the lair | underlay numbers are given no colours anywhere; 47 and 49 are bright green | tried until a mud brown (62, 93) | 6 |
| 02:25 | Why the smokehouse looked bare | things on a wall of the room's own tile need shape 5, with 4 they sit inside the wall; `scenery ensemble` still counts them ("things on the wall per 10 edges 4.2, ok") and nothing warns. The rule is one line in `scenery`'s help. My room was judged with no windows | shape 5 | 10, and 2 of 6 finds perhaps |
| 02:27 | Mud patches on the lair floor | nothing says underlays blend over several tiles, so a patch of 2-3 tiles vanishes | an overlay (boards) | 6 |

## The ten worst, by minutes and by how likely the next agent hits them
1. Wall things with shape 4 vanish into a room's own walls while the numbers count them as there (the whole judged count ran on a room without its windows).
2. A player movement cannot be judged by the kit at all: `lineup --special` dies with `KeyError: 'size'`, and player-motion.md says nothing about judges (about 18 min).
3. The server tests of an exported fight do not take a fight built as the text says: `fight_steps.cjs` crashes on a real-tile floor, `fight.cjs` never wakes the boss and lacks `forceChat` (10 min).
4. The inventory renderer silently drops long faces: a hole in the haft of a pole weapon (8 min).
5. A talking head of one's own: what "head_models" wants is only in the code (6 min).
6. `--swap turn` fails for rooms, so the control blind.md asks for cannot be drawn as written (6 min).
7. Ground: no list of underlay colours; no word on the keys of a tile dict or that 'high' is missing on water (11 min for both).
8. A donor piece brings the wearer's face and arms into the inventory picture; gear.md does not warn (4 min).
9. How a lair's build.py is run, and the order of export, make_fight, begin and check, are only in a trial's export.sh (6 min).
10. Room and boss sheets ask judges about "game creatures"; and `calls quicker` finds nothing though creature.md tells you to use `pets.quicker`, `calls fall` names fields a four-legged rig does not have; a missing "clips" table is only `KeyError: 'idle'` (5 min for the three).
