# The Gaffer, second round (before: ../whole)

Look first: `films/fight-right.mp4`, `films/fight-wrong.mp4`, `films/tell-half-second.png`, `boss/every-side.png`.

**Since 23 December this folder holds him as he is played** (`E:/osrs-gallery`, rounds 5 to 16; nothing is accepted): one `fight.json` in today's form, the new glass (bottle, melt, blown; `trials/2026-12-23-effects` made them), the signs long enough to answer. The films are older.

| Attack | Sign | Answer | From sign to blow |
| --- | --- | --- | --- |
| Gather (max 38) | a gob of glass grows before the bulb | Protect from Missiles | 4 ticks |
| Cullet (45) | both fists go up, nine tiles of floor melt under you | step off | 5 |
| The full breath (70) | the bulb swells three times and somebody shows in it | get in under him, within 4.8 tiles of his middle | 7 (6 until 24 December: live, a walker from the farthest corner made the first breath of a fight and not the next two) |

480 hit points, level 417. Order: gather, gather, cullet, gather, cullet, breath. He stands on sixteen places and does not walk. His health is a bar of glass (`"bar"`): the interface `trials/2026-12-23-screens/ui-gaffer` must be installed with him, or take the field out.

| What | Where |
| --- | --- |
| Boss | `boss/build.py`, `parts.py`, `cracks.py`, `paint.py`, `clips.py`; `boss/low/` = below half health (`model_low.bin`, `boss/low/board-below-half.png`) |
| Beside real ones | `boss/every-side.png`, `board.png`, `board-all.png`, `walking.webp`, `reel-*.png` |
| Effects | `effects/{bottle,melt,blown,breath}/build.py`; `gather` and `slam` are the old glass and the old square, played by nothing now |
| Lair | `lair/build.py`, `beside.png`, `edge.png` (= --stand), `room.png`, `rings.txt`, `fair.py` |
| Server | `export/fight.json` (`make_fight.py` writes it), one folder a piece; `osrs.py encounter adopt export DEST` |
| Rebuild all | `bash make_all.sh export` |
| Record | `notes.md` (rounds, what is worse), `BLIND-TESTS.md`, `PROCESS-NOTES.md`; `*-round1.md` are the first round's |

Clip, part and piece names and the ids are round one's; npc 50201 (model 1005001) plays the same clips.
Kit: `E:/unified-scratch/frozen/v28` (`source env.sh`).
