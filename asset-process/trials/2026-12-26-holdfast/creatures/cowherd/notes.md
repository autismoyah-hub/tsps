# Cowherd: notes

2,154 faces with rope and shadows, 1,082 points, 73 joints, weighted. **Bodies:** the second maker's giant and cow (`b/giant.bin`, `b/cow.bin`, copies of `h/cowherd-b`; their scripts beside them). `body.py` blows them about, bends him into his stance, makes that the resting shape, adds rope and shadows; `build.py` holds `stance()`, `clips.py` the three clips. My own two bodies, with the wind, lie complete in `own-bodies/`.

| What had to be mended | minutes |
| --- | --- |
| First version with my own bodies, clips, lean, patches (02:20 to 02:52) | 31 |
| Wind on my own bodies: tail, ears, legs, beard, skirt, quick beat (02:55 to 02:58) | 3 |
| Their bodies read and joined by their labels, more joints for beard, hair, skirt, tail, hooves (02:58 to 03:00) | 2.5 |
| Fists rolled onto the rope, fingers closed on it; shoulder caps to the arms, girth given back where the bend pinched (03:00 to 03:03) | 3 |
| Measured: one fore hoof hung 7 units off the floor at the hit, rope too shallow; both mended (03:04 to 03:06) | 2 |
| Pictures, every clip looked at again, notes | 3 |

**Changed on their bodies:** beard about 1.4 times as long, lower hair and ears laid with the wind, skirt points in front streamed ahead and those behind drawn close, tail level and 1.4 times as long, his arms 15% longer (two big fists before a belly that leans away). Paints untouched.

**The wind:** beard, hair, skirt, tail and hooves beat every 6 to 10 cycles, small, growing to the tips, up to 1.8 times as strong in the gust, never still. `idle` therefore has 100 keys of 2 cycles; at 4 a key the beat was lost.

**Measured.** Lean, heels to crown: 14.1 to 16.7 degrees in the quiet, up to 18.7 in the gust. Rope off its straight line: 10 to 14 units in the quiet, under 2 in the gust (the first notes said 11; square to the line it was nearer 8). Cow's nose up at most 5 degrees in the gust. Fists exactly on the rope's line in every key; beard never nearer to them than 12. `walk` 54 cycles. `attack` 60: all four hooves on the floor from 30 to 36, off at 38.

**The weight of the hit (03:30 to 03:37):** nine tenths of her fall now lie in its last 6 cycles; at 32 her trunk is 17 lower and .85 high by 1.08 wide (three joints stand round it and squash it, weighted clips know no scale), it springs back 8, head nods, tail and ears whip up, then the wind has her.
He hauls some 10 units lower, folds over his knees until 34 (crown 224 up) and is jerked upright by 43 (291). No viewer has judged this version yet.

**Still wrong**
- `check`: too little is seen of the attack (.16 a moment, real ones over .25; it measures him and her together). Viewers read the wind in the idle; none has seen the heavier hit. In his deepest crouch (cycle 32 to 34) skirt and shins pass through each other.
- 9 faces fold in the idle (ankle, hip, cow's neck), the peers 1. In the walk his hind ankle and the skirt pass through each other a little; nothing of it scores over 1.1 for a player's eye.
- She lands nearer two tiles before him than one and a half: nearer, her nose is in his beard.
- Her white rump is on both sides and larger than the "small patch at the rump" asked of my cow: it is theirs, and I left it.
- 16 tones in all. From straight ahead she hides him. `strut` is not used: it moves the chest after the hands are solved.

**What the tool should do by itself**
1. Bend a body into a stance and make that the resting shape, weights and all (`R.bake`: hard labels only), and give back the girth a bend takes.
2. A wind: joints, direction, beat; and a warning when keys are too long for the beat.
3. A rope as one skin over many joints, with sag and wave; a fist that knows the line it holds.
4. Scale for weighted clips: her shadow grows and shrinks by four joints round it.
5. Numbered points and a depth buffer in `B.look`.

## The minute without wind: `lull`, `calm`, `lift` (03:48 to 04:16, about 28 minutes)

1. `still.py` makes the three on the same model and skeleton; run it after `build.py`. `idle`, `walk`, `attack` and `model.bin` are byte for byte what they were (sha256 before and after). `meas.py` prints the numbers below.
2. Joins, furthest point of the whole body: idle's first key to `lull` 0.0, `lull` to `calm` 0.0, `calm` round to itself 0.5, `calm` to `lift` 0.0, `lift` to idle's first key 0.0. Begin `lull` when the idle comes round to its first key: from the middle of the idle it is up to 58 units.
3. `lull`, 130 cycles, 58 keys: flutter dead at 20, arms wave once (20 to 46), he **sits** down hard at 57, she sinks, stops a hand over the floor and drops at 86, knees give, both still from 105. Sitting was clean, so no staggering back.
4. `calm`, 384 cycles, 96 keys: looks at her fore hoof (36 to 102), left, right (114 to 190), four hooves 22 units to the side and back (198 to 292), looks up at him and chews (294 to 331), he tilts his head and tugs once (332 to 374).
5. `lift`, 124 cycles, 58 keys: two small puffs, then the gust; fore hooves off at 45, hind at 56; at 76 the rope is dead straight, and only then does he leave the ground; in his lean from 114.
6. The rope keeps its length (.99 to 1.01) and is hung by calculation: what is too much lies on the floor. Nothing of either body is under the floor in any key; no hoof or foot slides in `calm`.
7. Her fore hooves stand 1.8 tiles before his middle, the middle of her trunk 2.1; nearer, her nose is on his soles.
8. Still wrong: his feet slide 2 to 4 units in the one key in which they leave or meet the floor (`lull` 42, `lift` 74 to 82); at the top of his wave the fore fist is 11 units short of its mark; the rope lies in ten straight pieces, so on the floor it shows corners.
9. In `calm` 44 faces fold where her legs enter the trunk (her legs were drawn tucked, not standing); looked at close by, no hole shows. `check` names nothing in the three that a player would see.
10. No viewer has seen them yet. Pictures: `reel-lull.png`, `reel-calm.png`, `reel-lift.png`, and `film-lull-calm-lift.webp`, the three one after the other.
