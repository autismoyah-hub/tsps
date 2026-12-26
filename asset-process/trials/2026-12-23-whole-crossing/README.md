# The Old Crossing

A stone troll on hands and feet whose flat back has been the river bridge for years. You walk over him before you know it. Four attacks, a second form below half health, the place asleep and awake, and one stone of him as a shield.

**Look first:** `films/getting-up.mp4` (over the bridge, and it gets up), then `films/fight-right.mp4` (answered right) and `films/fight-wrong.mp4`, then `films/tells.png` and `boss/every-side.png` and `boss/low/every-side.png`.
Ready to be shown; nothing here is accepted. **Played live since 23 December** (`E:/osrs-gallery`).

## The fight

| Attack | Sign | Answer | From first sign to blow |
| --- | --- | --- | --- |
| The torn-up bank | digs a hand in beside him, stands up with a lump of river bank over his shoulder, throws it | Protect from Missiles | 4 ticks |
| The slap (only when you are close) | one hand goes up, flat, over you | Protect from Melee | 4 |
| The road comes loose (his own) | goes down on his elbows, shakes himself like a wet dog, bucks; a shadow lies on every tile where a slab will land, nine of them | stand on a tile without one | 5 |
| The whole weight (his own) | stands the road on end; under so much stone the river comes up through the meadow, one sheet, its edge a tile's edge | get back out of the wet | 7 |

Order: bank, slap, road, bank, slap, weight. He walks to whoever he fights and turns to them; bank and road he starts from range.
**Asleep** he is the bridge and nothing else is odd: the boss's own mesh in his sleeping pose, cut into 20 floor pieces. Nothing else of ours lies in the place. Two tiles past him he gets up (nine ticks).
**As he gets up he makes his arena.** From where he comes over the bank the ground breaks open outward, a wave a tick for five ticks, until all of it is bare mud; with his roar the old road comes up on end round it, 50 slabs in a ring that crosses the river. The slabs that stand in the river dam it: inside, its bed runs dry, and he stands before the trench he lay in. Low on the side the camera looks in from; a gap where the path went. When he sleeps again all of it goes, and the game's own grass comes back.
**Below half health** (npc 50201, same clips) the road is gone from end to end, and the back it kept flat stands up: high over the shoulders, a keel of unequal knuckles, his own stone, dark because it has not seen the sun. Nothing else on him changes. He still shakes stones off: the ones on his limbs.
**He dies** by sinking on his belly. That is all.

## Numbers

| | |
| --- | --- |
| Boss | 5 x 5 tiles (seven left the picture when he rears), back 370 high (1.9 players), reared about 3.2; 3,075 faces, 30 joints; below half 2,977 |
| Clips | idle 150, walk 88, plain attack 90, bank 90 + 60, slap 120 + 84, road 150 + 60, weight 210 + 102, flinch 48, death 150, asleep, getting up 270 cycles |
| Effects | bank (lump and break), slap, road (shadows and slabs), weight (wet ground and burst) |
| Place | donor: map 1721,3501, plane 0, a nameless path bridge in the woods; river bank 176 above the water; of ours: asleep only him (20 pieces); awake the ground (527 tiles, from some 250 pieces) and 50 slabs; all else is the game's. 614 things change on the server when he gets up |
| Fight data | `export/fight.json`: `encounter check` quiet; played by two stand-ins, never by a server: `kit/tests/fight_steps.cjs`, and `export/fight_walks.cjs`, which walks over the bridge and answers (68 attacks answered after 2 ticks and 68 after 3: hurt by none; without answers by all 69); 106 places he may stand; 211 tiles of floor (20 of the ring lie under things). `"reward"`: he leaves himself as an arch, seven stones to pull; its window `trials/2026-12-23-screens/ui-crossing` must be installed with him, or take the field out. That the Keystone comes one time in a hundred is my number, nobody has decided it |
| Drop | `weapon/`: the Keystone, a shield, 162 faces, one wedge of the old road, worn hollow by the wheels, its crack held by an iron cramp |

## What the judges said (253 in two nights, Opus and Fable; all in `BLIND-TESTS.md`)

| Asked | Ours found | A real one in his place |
| --- | --- | --- |
| Standing, whole (first night) | 0 of 4 (the version before: 3 of 8) | 0 of 5 |
| Below half, frozen, new judges | 6 of 16 (Opus 5 of 8) | 4 of 16 |
| The whole weight, frozen, new judges | 5 of 16 | 8 of 16 |
| The other attacks (first night) | 0 of 3 | 0 of 3, all attacks |
| Walk (first night) | 1 of 4 | 2 of 2 in an earlier round |
| The place with him asleep in it (first night) | 0 of 7 | 0 of 7 |
| Awake, beside another open-air boss place: more like a place to fight in | 4 of 8 (the meadow as it was: 0 of 4) | 3 of 8 |
| the same: an ordinary spot of country | 2 of 8 (as it was: 4 of 4) | 5 of 8 |
| Who will be struck | right 36 of 36 | |

## What is weak

1. **Below half health Opus still finds him.** No longer by his back but by the square stones on his limbs, "loose tiles". The whole form carries the same stones.
2. **The arena is plain:** one mud from wall to wall, no mark in the middle. Beside places that Jagex carved it loses.
3. The player stands half hidden under his head when he steps aside close by.
4. His hind feet are plain from behind, and his masses large and smooth where no stone lies.
5. 614 things change within nine ticks when he gets up: live, each wave stood within half a second (`server-notes.md`). For a day he never took a step, the bank he lay in refused him; mended in the plugin. You can walk through the slabs (they block nothing, so that nobody is shut in or stuck when they come up), and over the dry river bed only where the map lets you walk already.
6. `osrs check boss` still lists open edges (slabs) and parts that pass through each other when he folds: `boss/check.txt`, first night. `gear check` the same for the shield (`weapon/check.txt`).
7. The shield, three of the effects, the films and the sounds were judged by nobody but me.

## Where things are

| What | Where |
| --- | --- |
| Boss | `boss/build.py`, `parts.py`, `rig_crossing.py`, `clips.py`; below half `boss/low/`; `boss/nobody/` stands there while he sleeps |
| Effects | `effects/*/build.py`, each filmed on a bare floor as `attack-diagonal.webp` |
| Lair | `lair/world.py`, `build.py`, `land.py`, `film.py`; `ensemble.json` asleep, `awake.json` awake, `changes.json` what gives way to what (read by `export/make_fight.py` and `film.py`); `lair/asleep-x2.png`, `lair/awake-x2.png` |
| Shield | `weapon/build.py`, `board.png`, `icons.png` |
| Server | `export/fight.json`, `export/PLUGIN.md`, `export/plugin/Encounter.plugin.js`, `export/<piece>/` |
| Record | `notes.md`, `BLIND-TESTS.md`, `answers.csv`, `PROCESS-NOTES.md`, `lessons.md` |
| Rebuild all | `bash make_all.sh export` (three minutes), then `osrs run film.py right`, `wrong`, `wake` in `lair/` |
| Kit | the changes he needed (bridge flag, sleeping form) are in the kit since 23 December |
| Real second forms beside mine | `second-forms/`: `real1.png` to `real3.png`, shares in `pairs.txt`, my variants in `versus.png`, his body in seven real places in `places.png` |
| What changed tonight | `CHANGED-FILES.md` |
