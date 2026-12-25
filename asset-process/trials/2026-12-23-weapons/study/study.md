# What makes a real weapon one stroke (23 December 2026)

44 real weapons of 2022 and later (ids 26219 up, one-piece things only, no claws or pairs; 8 bows and crossbows) against eleven of ours. All read off the worn male model laid along its own axis: `kit/osrskit/stroke.py`, table `weapons.csv`, 32 numbers each (`src/measure.py`).
Passed: gaolkey, fathom, sting, falchion ("plain"). Found: two maces, the cudgel, three axes of the Heartwood. The tusk is in neither group (no count of it in the hand at hand).

## The three numbers that part OURS from THEIRS

| | Real, tenth / middle / ninetieth | Ours, middle (all eleven) | A random one of ours lies above a random real one |
| --- | --- | --- | --- |
| **Closed pieces above the fist** | 1 / 1 / 2 (37 of 44 are one) | 5 (2 to 19) | 97 in 100 |
| **Joints along the length** (where a piece ends and another begins) | 0 / 2 / 4 | 6 | 91 |
| **Lightness jump from face to face in one paint** | 0.8 / 2.1 / 5.5 | 4.7 | 82 |

And one that is yes or no: 31 of 44 real ones are **cut away under the fist** (about 5 units), none of ours; none of those 31 has the cut in its inventory model.

| Asked for too | Real | Ours | Says |
| --- | --- | --- | --- |
| faces | 125 / 218 / 468 | 380 | half again as many |
| planes, planes over 0.5% | 25 / 47 / 80 | 48 | alike |
| tones (colours) | 4 / 10 / 15 | 10 | alike |
| paints over 3% | 2 / 3 / 4 | 3 | alike |
| widest place, hand 0 to tip 1 | .07 / .67 / .84 | .66 | alike, and anywhere |
| share of the surface in the far half | .26 / .48 / .68 | .68 | ours top-heavy, all but the sting and falchion |
| times the outline swells and pinches | 2 / 3 / 7 | 3; passed 5 to 7, found 1 to 3 | see below |

## But those are not what the judges found

- Our three that passed on 22 December have the very faults of the six that were found (5 to 19 pieces, jumps of 5). Two maces drawn by the numbers, one skin, still: **found 5 of 6**.
- What parts our FOUND from our PASSED is the paint: **share of warm grey** (hue 3 to 12, saturation 1). Found 41 to 88%, passed 0 to 4%, real new weapons 0 in the middle, nine in ten under a quarter.
- **The cross** (`src/make.py maces2 ours 113-116`; one real mace, the same three others, the same place, four Opus each):

| | real paint | our paint (warm grey, flat orange) |
| --- | --- | --- |
| **real shape** | 1 of 4 (42) | **4 of 4** (41) |
| **our shape** | 1 of 4 (40) | 2 of 3 (41), seeds 111 to 113 |

- Then our two shapes in better paint: stone neutral, the orange as it was: 3 of 3 and 3 of 6; one hue growing in saturation from haft to core, as on the real one: 3 of 6 and 3 of 6. The real mace in the same six places: 2 of 6.

## What speaks against it

- Eleven of ours, six of them of ONE boss in ONE paint: warm grey and "Heartwood" cannot be told apart in the old answers. Only the cross (one real mace, 4 sheets) and the redrawings speak for the paint itself.
- 32 numbers were tried on 11 pieces; some would part them by luck. The pieces-above-the-fist line is too wide for luck, the third number is not.
- The cross changed two things at once, grey and accent. Neutral grey alone helped (b) and not (a).
- Judges were 40 sure, near guessing, all through; the keris partisans on the sheet decide much (picked on 20 of 35 sheets they stood on with a mace).
- 26 real worn weapons out of about 970 have more than 40% of warm grey: bone clubs, a rope, Sulphur blades, Colossal blade.

# Icons (32 answers on twelve of ours, 12 on real ones in the same places)

| Kind | Found, Opus | Found, Fable | Together | A real one there |
| --- | --- | --- | --- | --- |
| Weapons: tusk 1 of 3, mace 2 of 3, falchion 1 of 3, sting 0 of 3 | 4 of 8 | 0 of 4 | **4 of 12** | 1 of 4 |
| Armour: helms (Stagshell, Clinker) 4 of 4, bodies (Clinker, Stonebough) 1 of 4 | 2 of 4 | 3 of 4 | **5 of 8** | 1 of 4 |
| Pets: Upton 0 of 2, Cheep 1 of 2, Boohoo 1 of 2 | 1 of 3 | 1 of 3 | **2 of 6** | 1 of 2 |
| Cape: shroud | 1 of 3 | 0 of 3 | **1 of 6** | 1 of 2 |
| **All** | 8 of 18 | 4 of 14 | **12 of 32** | 4 of 12 |

Measured on the 36 x 32 picture (`icons-ours.csv`; 14 numbers: outline, filling, tilt, light, tones, raggedness): ours lie outside the real tenth-to-ninetieth range in 24 of 168 numbers, 1 in 7; real ones by the same rule 1 in 5. So no number of these parts ours from theirs as a whole. Farthest out: the Clinker body (7 of 14: 15 high where real ones have 20 to 27; found 1 of 2), Cheep (3: light, vivid, smooth edge; 1 of 2), the cape (3: five tones, real 6 to 16; 1 of 6), the tusk (3: narrow, pale; 1 of 3), the Stagshell helm (light jumps 22 from pixel to pixel, real 5 to 18; 2 of 2).
**What parted them was the TURN of the helms:** 22 of 29 real helms stand 66 to 200 of 2048 off the front, middle 150, tipped 150; ours 1, tipped 34. All 29 real bodies lie straight. Turned (150, 150), same company: Clinker 2 of 2, then **0 of 2**; Stagshell 2 of 2, then 2 of 2.
