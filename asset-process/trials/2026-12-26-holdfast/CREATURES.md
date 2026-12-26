# Holdfast, stage 2: five creatures, one piece of land (26 December 2026, 01:31 to 03:45)

**Look first:** `five.png`, `five.webp` (15 s: all five in the gale; he hauls her down; they walk), `questions/belief-ours.png` (left the painting, right the model). `creatures/NAME/`: finished folders (`osrs.py build` and `check` run from here; no check finds a fault a player would see). `land/`: the ground, looked at beside Waterbirth. All answers: `answers.csv` (177, all Opus, one picture each). Expected beforehand: `expected.md`.

| | faces | clips (cycles) | first maker | second maker, by hand | taken |
|---|---|---|---|---|---|
| grapple goose | 1,026 | idle 100, walk 24 | reduced, mended, 13 min | 15 min | hand |
| prow tortoise | 812 | idle 110, walk 32 | "mended", in truth redrawn, 16 | 25 | hand |
| swept porcupine | 912 | idle 100, walk 20 | reduced, mended, 42; hood by hand, 10 | 12 | hand |
| lee alpaca | 1,102 | idle 120, walk 36 | wool kept, the rest by hand, 18 | 20 | hand |
| Cowherd, cow, rope | 2,154 | idle 200, walk 54, attack 60 | mended, with clips, 31 | bodies only, 18 | his clips, the hand bodies |

**1. Reduced against drawn by hand: hand, 20 of 20** (goose and tortoise 8 of 8, porcupine 2, alpaca 4, giant 4, cow 2; both ways round, with the painting beside and without). I had expected reduced to win 6 of 8 with the painting. Mended beats unmended 4 of 4, spoilt lost 4 of 4. *Against:* the second makers also hit the paints better (named in half the answers), and the first porcupine had its hood drawn by hand. What a reduced body always lacks: eye and brow, toes, rings at the joints, a half that can be mirrored, and it is lopsided. A reduced body does BEND before any mending.

**2. The question of the stage, belief 0 to 100** (three judges each, mean of five creatures):

| | painting | model |
|---|---|---|
| ours | **34** | **68** |
| real, 2019 and later | **49** | **74** |

Goose 56 to 71, tortoise 40 to 77, porcupine 27 to 72, alpaca 22 to 72, Cowherd 26 to 48. Spoilt models 22. **But the number does not say what we hoped.** I put three unmended bodies into the same light: goose and tortoise WITHOUT EYES 67 and 65, and your creature under a bell, no quiet animal, 65. So the client's light alone is worth some 25 to 35 points, and among models this question no longer tells good from middling, only whole from broken. What it does say: "too clean, too generic" is said of our paintings and of paintings of real ones alike; it is the painting's fault, not the idea's. **Do not judge designs by painted sheets against models, and do not use this question on models.**

**3. So I asked the harder one:** three real ones and ours, same light, which is not Jagex's? (chance 25%)
- As built: **14 of 20** found (tortoise 4 of 4, porcupine and alpaca 3, goose and Cowherd 2). Named most: "perfectly symmetrical rest stance, the others look posed", "uniform bevelled edges" (tortoise, 6 of 6), "evenly fanned strips".
- Then three things changed: **idle with the feet not level and the head a little aside**; the tortoise's plates with corners of their own and no inner rim; quills of unlike length. **The four animals: 12 of 16 before, 7 of 17 after** (tortoise 1 of 4). In between, with only the feet moved, tortoise and porcupine were still found 4 of 4: there it was the shell and the quills. *Against:* p about .08, the same six real ones as company, the Cowherd not asked again. The first change costs one line a leg and should go into the kit; `plate` from the tortoise should NOT be taken over.
- Still named: the goose's stub wings and huge feet, the alpaca's mane that ends all at once. Both are the design.

**4. The Cowherd is read.** Three crude idles, five judges each, no words: a kite named by all 15, a strong wind by 11; best was the gust (wind 5 of 5, sure 8). The first finished one LOST the wind ("weightless, by magic", 2 of 2): tail hanging in long waves, legs dangling, short beard. With tail level, legs tucked, beard longer, everything beating in 6 to 10 cycles: **5 of 5 "very strong wind", sure 8.** A dead straight rope is taken for a pole; it hangs through 10 to 14 units and draws straight in the gust. Attack: 6 of 6 "she comes down on you, the shadow marks the spot"; three of them miss an impact: it wants a small effect at cycle 30 (dust). `check` still says too little is seen of it (.16 against .25), because it measures him and her together.

**What cannot be told:** all judges are one model and no person has looked. Belief was asked of the bodies as built, before the changes under 3. The walks of goose and porcupine patter (24 and 20 cycles): at 4 units a cycle short legs reach no further. The shadows lie flat, so she must hang over level ground. The land has only 8% of its tiles with something on them, real places 13 and more: bare on purpose.

**For the kit, wished for by every mender:** mirror the better half; point numbers in the picture and dark paint drawn bright; a ring round a limb; sections of the sculpt in units; heels to the foot in `bind`. In `scripts/facet.py` is what I had. New and useful: weights shared by corners that lie on one spot (`together` in the alpaca's build), or locks part when they move; labels of a hand-drawn body carried onto a finished skeleton, so that a second maker's body takes over the first one's clips in minutes.
