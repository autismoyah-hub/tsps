# boss-ac notes

Start 04:15 local, deadline 05:50.
- 04:18 studied 13685/7221/8195/8583/7416 (study/peers.png). Peers: 2-3 big paint families, 900-3400 tris, 236-710 high.
- r0 blockouts block/: apple-with-bite, living skep, bee too fat to fly, core grub (450-600 faces). Board block/block.png. Memory test of 12 at play size (ask/sheet_k3.png), 3 Opus judges: apple first 3/3, skep+bee 3/3 in top four, grub 0. Chosen: apple.
- r1 first build (~1,700 faces): apple, bite mouth, grub tongue+tail, root limbs. Read at once. Worst: blush = beach-ball quarters, pumpkin eyes, thin robot arms, legs hidden.
- r2 pale crazed eyes (round pupils, unequal), thicker gnarled arms, apple raised 40, longer fangs. Blush painted by place = star shards.
- r3 blush dropped (3 areas: red, cream, bark), rot hole round the tail, rot bruise one side. Clips written (idle walk attack warn slam block death): mouth = hinged top half.
- r4 hanging arms overhead; check: feet/hands 21-25 under floor (tilted last ring), grub through upper jaw when shut, death top 67 under floor. Fixed.
- r5 board beside Amoxliatl/Bryophyta/Obor (r5.png): ours far wider, grub head read as a clown nose. r6: grub lolls out of one mouth corner, ragged rot, scale 100 in the end.
- blind 1 (finished body, seeds 1-3): picked 1 of 3 (60 sure): "small uneven triangles lit flat, eyes and teeth look stuck on, arms plain brown boxes". r7: less grain, grain on limbs, brow ledge over the eyes, grub eyes cut flat.
- tried dark vertical apple streaks: read as pumpkin ribs, out. r8 check: BADs left = mouth skin opening (it is a mouth), open edges (sheets/tube ends hidden in the body).
- blind 2 (seeds 4-6): ours picked 0 of 3. group.png taken by the Catherby beehives (2757,3443).
- blind control (14176 in our place, seeds 4-6): 0 of 3; judges picked Basilisk 9258 twice and Gryphon once.
- effects/: shade (dark patch + gold ring closing to the rim, 120) and splat (cider wall, pulp chunks).
- effects filmed (diagonal, behind): ring closes, shadow grows, cider burst; first burst was solid gold, recoloured amber.
- r9 rear and top: a plain red pot. r10 burst collar (torn flesh, the teeth's zigzag) where the grub comes out: a regular star, read as a sticker; r11 irregular. Elbow twig stubs.
- blind 3 (final body, seeds 8,9, company without the Basilisk): 1 of 2 (55): "very evenly divided smooth sphere, face laid on it, legs uniform brown, leaf bright, fills more of the frame". Judges used up (16), so nothing about the model changed after this.
- films: death floated on its arms and the grub flew; arms lowered, lies on its top, grub climbs down the lip.
- r12 collar seated closer; bite at the hit pitched back up (the face vanished from the play camera); death arms and grub fixed. group.png = Catherby beehives and trees (group-among-hives.png: nearer, a hive in front).

## The idea, in one sentence
A great fallen apple that went bad and got up: the bite out of it is its mouth, the grub that lived in it lolls out as its tongue and out of a torn hole behind, and it walks on its own roots. Three tiles, level 60, small groups. Special "Windfall": it hauls itself back up, hangs while a ring closes, and drops.

Size: 395 high (about two players), 490 wide across the arms (3.8 tiles; the apple itself about 2.3), 398 long. 1,240 triangles. Scale 100.
Clips: idle 96, walk 60, attack 66 (snap at cycle 30), warn 120 (four ticks; falls in the last 12), slam 48 (starts on the damage tick), block 48, death 180. Effects: effects/shade (with warn), effects/splat (at cycle 120).

## Blind tests (fresh Opus, one sheet each; 16 judges in all)
Memory, 12 creatures at play size with our four blockouts in it (ask/sheet_k3.png), 3 judges: apple 1st, 1st, 1st; skep and bee in every top four; grub in none.

| stage | sheets (ask/) | ours picked | how sure | said |
| --- | --- | --- | --- | --- |
| apple blockout, 544 faces | a, b | 0 of 2 | - | - |
| first finished (r6) | c1-c3 | 1 of 3 | 60 | small uneven triangles lit flat; eyes, teeth stuck on; arms brown boxes |
| after r7-r8 | c4-c6 | 0 of 3 | - | - |
| control: real 14176 (Yama) in our place, same company | k4-k6 | 0 of 3 | - | - |
| final (r11 collar, twigs) | c8, c9 | 1 of 2 | 55 | very even smooth sphere; face laid on it; legs one brown; fills more of the frame |

So: finished body 2 of 8, control 0 of 3. blind.md: under eight sheets a stage only "none" or "all" says anything, so read this as "has not failed", not as a pass. In c4, c5, k4, k5 judges picked the Basilisk Sentinel, which hid ours as much as ours hid itself (PROCESS-NOTES).
Clip changes after the last sheets (bite, death) were not blind tested; no sheet showed motion to a judge.

## Worse than the real ones
- Apple: sixteen-sided rings, too even; from behind and above it is a plain red dome. Judged "a primitive shape".
- Paint: three flat families. The red has few close tones and the speckle reads as random shards up close; the cream is yellow and flat, so the mouth can read as a painted grin, not as bitten flesh.
- Face: eyes are flat plates in shallow sockets under a weak brow.
- Pieces: 28 shells (10 over 1%) against 1 or 2. Arms, legs, claws, toes and twigs are sunk in, not grown from the skin; claws and toes would not graft. Up close the limb rings read as pegs; the twig stubs as thorns.
- Legs are short and mostly hidden behind arms and apple.
- Rear collar: reads as a flat gold star more than torn flesh; edge-on it stands off the skin.
- Grub: its eyes vanish at play size; it passes through the lip and teeth.
- Motion: the walk is carried by the arms, the waddle is mild; the bite's travel reads short and the mouth half hides from above as it shuts; idle to walk cuts 85-120 units (advice 35); legs are asked further than they reach in attack or death (1.69); death folds 23 faces (peers 17).
- check BAD left: the mouth's inner skin opens 16-17% (peers 9) because it is a mouth; 146 open edges (leaf, pupils, tube ends inside the body).
- Bigger on screen than real three-tile bosses.
- Missing: run, stagger, second phase, second attack style, sounds, its own ground, export, a try in a server.

## Files
boss/build.py, boss/clips.py, boss/effects/build.py (sources); boss/board.png, board-play.png, board-other*.png (beside Amoxliatl, Bryophyta, Obor); boss/close.png (head); group.png; boss/reel*.png and reel.webp (all clips), walking.webp, motion-walk/attack-side.webp (beside Obor), effects/attack-*.webp (the special); block/ (four blockouts); rounds/ (earlier boards); ask/, judge/ (line-ups and keys). Pictures only by the maker's and the judges' eyes: the owner has not seen it.
