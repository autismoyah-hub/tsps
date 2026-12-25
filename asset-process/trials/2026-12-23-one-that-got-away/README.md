# The One That Got Away

**The one that got away is exactly as big as he says it was.** You sit down in the inn at the end of the pier, an old man tells you about a fish, and you click "Click here to continue". With every click the fish on the table is larger. With the last one it is in the room.

**Look first:** `films/the-act.mp4` (20 seconds), then `films/right.mp4` (answered right) and `films/wrong.mp4`; then `films/half-health.mp4` (the inn comes down) and `films/the-end.mp4`; `films/right.png` has their moments. The place in both forms: `lair/in-the-inn.png`, `lair/at-sea.png`. Beside real bosses: `boss/beside-real.png`, `boss/low/beside-real.png`; all movements: `boss/reel.webp`. The bar: `ui/states.png`.
Ready to be shown; nothing here is accepted. No server was started, and nobody has listened to the sounds.

## The fight

| | |
| --- | --- |
| **The act** | Talk to Old Dabb, who stands on a stool by the hearth. "Did I ever tell you about the one that got away? / As long as my arm, it was." (a small fish flops on the table) "Is that all? / As long as this table, then." (it is) "I've caught bigger. / Have you now. It filled the room." The table breaks, the fish grows by three jerks, the floor gives way under it. Whoever walks off in the middle has heard nothing: the table is bare again |
| **All through it** | what he says, is so. He calls every blow with a line over his head and shows with his hands how big it was |
| **Half health** | "No. No, it was bigger than that. It never fitted in here." The four walls go over outward like cards and drift away; what is left is the floor of the inn on the open sea, hearth and bar still on it, and the fish four tenths larger |
| **The end** | nobody kills it. It coils, leaps, and goes head first down through its hole. "And then the line broke." |

| Attack | Sign (and what he says) | Answer | From sign to blow |
| --- | --- | --- | --- |
| The snap | draws back into an S along the floor and is dead still, as a pike does. "It had a mouth on it like a cellar door!" | Protect from Melee | 4 ticks |
| What it had swallowed | head up; a lump goes up its throat in three heaves; an old sea boot, later an anchor. "And the things it had swallowed!" | Protect from Missiles | 5 |
| The fall | stands up on its tail; water runs out over the boards in its shape, fins and all. "Then it jumped." | step out of the water | 6 |
| The sea (second form only) | beats the boards with its tail; with each beat the water comes nearer from all four sides. "There was a sea running that night. Hold on to something!" | come in close to it, where the floor stays dry | 6 |

Order: snap, spit, fall; below half health snap, spit, fall, sea. It never leaves its place. Its bar (`ui/`) is the empty trophy board that hangs over the hearth: the fish on it is a size longer after every blow; when it no longer fits, the sea comes; at the end a snapped line.

**Drop:** the empty trophy board, as a shield ("A brass plate with nothing on it. You will have to tell them."). **Pet:** the Tiddler, the fish as it was ("It was never any bigger than this.").

It differs from the two before it in five of the things asked: indoors, funny, a talk, a person in the middle of it, no part of the ground.

## Whose is what

- **The game's:** all wall pieces, windows, stuffed swordfish and wheels (put together by me to panels that can fall), all furniture, boards and water, rocks, wrecks and weed; Old Dabb's body, clothes and heads; his stool; the sounds.
- **The kit's:** export, films, rehearsal, line-ups; the way to hang a shield comes from the Keystone (`trials/2026-12-23-whole-crossing/weapon`), the bar that counts his blows from the Gaffer's bulb (`trials/2026-12-23-screens/ui-gaffer`).
- **Mine:** the idea (one of twenty, five judges), the fish and its fifteen clips, Dabb's nine gestures, the hearth and its board, the table, the hole, the waves, the seven effects, bar, drop, pet, and in the kit the talk, the lines over a head, people who are about, and a film of all that.

## Numbers

| | |
| --- | --- |
| Boss | five by five tiles; first form 354 above the floor (a third as much of him lies in the hole), 770 long (2,418 faces), second 540 above the floor, 1,061 long (2,672); 24 joints, one skeleton and one set of clips |
| Clips (cycles) | idle 150, snap 120 + 84, spit 120 + 78, fall 180 + 120, sea 180 + 84, plain bite 96 (not used), flinch 48, half health 156, growing 240, the end 174 |
| Room | 17 by 15 boards, 211 tiles one can stand on; 117 pieces laid, 98 object numbers of ours with their states |
| Fight | `export/fight.json`: `encounter check` says it can be played. `encounter rehearse`: 0 broken. Played by the plugin from sixteen places (`export/many_fights.txt`): right answers after 2 and 3 ticks hurt by nothing in 206 attacks, wrong ones by all |

## The judges

167 answers by fresh Opus and Fable viewers, one sheet each, no hint; every one in `judges.csv`. A pass means "ready to be shown".

| Asked | Ours | What a real one did in the same place | Expected beforehand |
| --- | --- | --- | --- |
| **Which fight would you rather have?** beside a real boss in his own lair (Scurrius, Obor, Bryophyta, Sarachnis, Zebak, Araxxor, Vorkath, Zulrah) | **19 of 19**, sure 68 to 88; remembered 19 of 19 (while I was still building: 2 of 3) | 0 of 19 | nearly all |
| Which looks as if it had always been in the game? | 2 of 19 | 17 of 19 | less than half |
| More a place to fight in? (the same fish in both) | 3 of 8; rather fight him there 5 of 8; the last two 1 and 2 of 2 | 5 of 8 (Scurrius 2, Obor 2, Araxxor 1) | half |
| Standing, found among three real ones, the last body | 3 of 6: Opus 3 of 3 (sure 40 to 42), Fable 0 of 3 | the real Cerberus in its place: 0 of 2 | 3 of 6 |
| The same over all versions | Opus 33 of 33, Fable 9 of 19 | | |
| The blows (snap, spit, fall), found by their movement, clips as they are | 1 of 10 | real ones drew the other nine | first 6 of 8, later 1 of 4 |
| The sea, by its movement | 2 of 2 | | |
| What is it, what has happened here? (last eighteen) | 18 of 18 a giant fish or sea serpent; all of the last ten tell the story right | | |
| What is made worst? (last ten) | the hole 9 of 10, the sea 1 | | 6 |
| Can one read where to stand? | the fall 12 of 12, in the second form 4 of 6; the sea 12 of 12 after its front was made anew (before: one of two read it inside out) | | |
| The bar, beside the stock one | rather ours 4 of 4; "always there" 0 of 4 | | |
| The act, four stills with their lines | against the Unshorn remembered 4 of 4; against the Old Crossing 0 of 2 | | 3 of 4; not asked |
| Old Dabb among real people / his head / the pet | found 0 of 3 / 0 of 2 / 1 of 1 | | |

The stills of the snap and the fall, the bar, Dabb and the marks were judged before the last changes, which touched only the stripes on his skin and the hole.

## Weak

- **The hole is the worst thing in the picture** for 9 of the last 10 who were asked, through four rebuildings: black, larger, with water, with pieces of the floor heaved up: "the body seems set on top of the floor". What lies under a floor does not show in this client, so there is no real depth to give it.
- **Opus finds its skin every time,** whatever I did (nine versions): lately for "near-identical pale wedges", "the round eye, the hook and the float look stuck on". Fable no longer finds it.
- **It does not look as if it had always been in the game:** 2 of 19 said so.
- **As a place to fight in** it loses to a real pit about every second time (3 of 8): it is an inn he broke into, and looks it.
- In the fight the fish's breast fins hang over the water of the hole rather than stand on boards; at play size it reads as paddling.
- Whoever stands far off on a diagonal is never under the fall (7 of 11 such places); the spit and the sea still find him.
- The walk to Old Dabb and the talk come before every fight; there is no short way round them.
- Beside the Old Crossing the act was remembered by 0 of 2: "the bridge gets up" needs no words.

## Not checked

Played live on 23 December (`trials/2026-12-23-gallery-seventeenth`), and what that mended is in the sources since 24 December: the walls change in ONE change and wait inside their clips (six changes a tick apart were never seen), half health lasts eight ticks, the fall lies along the corners too (`"eighths"`) with its water on him, and at the end one reads "The line broke. It got away." The films here are from before. Nobody has listened to the sounds. The drop was looked at beside real shields, not judged (the kit's sheet stood it among weapons). The clip `attack` is there and unused.

## Files

`boss/`, `boss/low/` the fish; `dabb/` the old man (`fig/`: he without his stool); `effects/`; `lair/`; `ui/`; `drop/`, `pet/`; `export/` with `fight.json`; `export_src/make_fight.py`, `many_fights.py`; `make_all.sh` makes everything again (`make_all.sh export` the exports). `kit.patch`: against the tree's commit d97f76941; `kit-on-todays-tree.patch`: the same on the tree as it lay at 18:02 with its unfiled changes to `fightfilm.py` (take one of the two; this second one was compiled and applies, the tests ran on the first) (craft/encounter.md, the plugin, its stand-ins, `encounter`, `rehearse`, the film; one test). `lessons.md`, `notes.md`, `judges.csv`. `U/`, `look/`, `old/`, `merge/`, `judge/`, `scratch/` are my workshop and need not be filed.
