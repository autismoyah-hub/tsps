# Rimeglass with another body: an old tortoise whose shell is windows
Round four, 23 December 2026, about 05:00 to 07:30 (clock). **Ready to be shown, not accepted: only the owner accepts.** The old Rimeglass is untouched and stands beside the new one in PIC-old-new.png.

**The idea, kept:** stained glass and frost, light that comes on in windows. **The body:** the plates of a tortoise's shell ARE the panes; the window is his own form, nothing is hung on. He lies down, and the light comes on in him from behind forward, a row a tick.

## What he does (size 5, 1,938 faces, 21 joints)
| move | clip, cycles | warning | answer |
| --- | --- | --- | --- |
| idle, walk, flinch, death | 132, 72, 52, 182 | | |
| bite (plain) | `attack` 72, hit at 31 | sits back on his haunches | Protect from Melee |
| **the light** (the one move on the idea) | `light_warning` 120, `light` 66 | lies down, four rows of windows come on, a row a tick | Protect from Magic; damage on tick 5 |
| the ice | `ice_warning` 150, `ice` 68 | stands on his toes, stamps; nine tiles freeze under you | step off (two steps always do, from every place he can stand); damage on tick 5 |
| the change, once, at half | `half` 90 | he drops, the light races through the rows and comes back the colour of fire; he strikes nobody for 3 ticks | |
| below half his health | the same clips | the panes and the light are amber: the light another colour, no other stuff | |

## Counts (blind line-ups, one of four; 25 % is a guess)
Found = the judge picked ours. "Real" = a real boss put in our place on the same sheets, picked just as wrongly.
| last version | opus | fable | real: opus | real: fable |
| --- | --- | --- | --- | --- |
| standing | 4 of 8 | 0 of 8 | 3 of 8 | 2 of 8 |
| second form | 4 of 6 | 0 of 6 | 2 of 3 | 0 of 3 |
| bite (3rd drawing) | **5 of 6** | 0 of 4 | 2 of 3 | 1 of 3 |
| the light (3rd) | 1 of 4 | 1 of 2 | 2 of 2 | 1 of 1 |
| the ice (3rd) | **3 of 4** | 0 of 2 | the same sheet | |

Earlier drawings after the freeze, not hidden: bite 1st 3 of 3 and 2 of 3, 2nd 2 of 2 and 0 of 2 (both stopped early); light 1st 2 of 4 and 0 of 3, 2nd 2 of 2 and 1 of 1 (stopped); ice 1st 3 of 4 and 1 of 2, 2nd 1 of 2 and 1 of 1 (stopped). The standing form never changed after the freeze. The controls for light and ice are one sheet only.
**What I expected** (expected.txt, before each question): standing 5 and 1, second form 4 and 1, bite 3 and 1 (wrong for opus), light 2 and 1, ice 2 and 1.
Memory of the blockouts: lizard 4 of 5, owl 3, elephant 3, snail 1 (giraffe and peacock dropped by eye); second round frog 3 of 3, tortoise 2, worm 0. The lizard was built whole, found by 6 of 7 and dropped.
Judges: 153 of 170 (8 of them memory). Until 05:49 the path of the picture held the word "rime"; the lizard's counts and the tortoise's first pilot are therefore not blind.

## What is weak
1. **The bite before opus:** "crouch, rear, lunge, settle, like a textbook; the shell one rigid block." Three drawings did not cure it. I would try a blow of one fore leg with the shell still.
2. **Opus standing** names each time: pale patches on the panes that do not follow the plate, the plain brown skirt under the shell, lumpy fore feet beside a smooth hind leg.
3. **`check` says BAD** (work/check-rt.txt): 224 open edges (the sheets of light), parts pass through each other in walk, warnings, flinch and death (up to about 1,000 faces, real ones up to 350), the bite "one block" (0.12, real ones over 0.22). Legs are asked to reach up to 1.47 of their length in some keys and fall short there.
4. **The second form's own effects are not wired.** fight.json has one graphic an attack, so below half he throws blue light and blue ice from amber windows. `export/ice-low` and `export/light-low` lie ready; the films show them.
5. The clock of the ice: his neck falls across the frozen tiles and hides a few of the breaking slabs.

## Not done, not known
`half` was drawn after the judging; it is a field of the kit of today, older ones pass over it and change him in silence. Nothing was tried on a server or in the gallery; `encounter check` says "it can be played" and the stand-in fight ran. Nobody has listened to the sounds (numbers from the list). The walk, flinch and death were looked at by me only. The final bosses were not asked for memory. The effects were measured and looked at, not judged blind; the ice slabs and the flare were made larger after the judging (the judges never saw effects).
One thing lay outside my folder: copies of the sheets in this session's own temp folder, because of the leak.

## The folders
| folder | what |
| --- | --- |
| `rt/`, `rl/` | **the boss**, first and second form: build.py, rigdef.py, clips.py, model.bin, clips, `effects/ice`, `effects/light` (films and strips in them) |
| `export/` | for the server: `fight.json` (written by make_fight.py), boss, boss-low, ice, light, ice-low, light-low, lair, fight_walks.txt (the stand-in's fight) |
| `films/` | fight-right.mp4, fight-wrong.mp4 and their stills |
| `lair/` | the place, a sketch: the inner yard of the game's snow-bound fortress, two of the game's own boulders moved; nothing of ours but him |
| `PIC-*.png` | PIC-old-new (old, new, below half, three real ones), PIC-moves, PIC-walk-death, PIC-blockouts |
| `answers.csv`, `mem.csv`, `keys.json`, `ask/`, `expected.txt` | every answer, the truth, the sheets, what I expected and when |
| `lessons.md` | eight, each with what speaks against it |
| `fz/` | every frozen version (the last count of each is on: standing `final`, `low`; bite `final4`; light and ice `final5`; `rt` and `rl` are final5 and low5 plus the clip `half`) |
| `rg/`, `bl/`, `look/`, `work/`, `scratch/` | the dropped lizard, the blockouts, working pictures, tools, rubbish |
| `U/` | my copy of the kit as it was at the start, unchanged; the tree has moved on since. `encounter check` passes with both |
