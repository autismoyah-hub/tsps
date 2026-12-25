# Notes, gear-ah (ranged set, level 75, petrified-forest boss)
Start 05:12, deadline 06:40.

## Refs
Studied Masori, Eclipse moon, Armadyl, Crystal, Hueycoatl (ref/study*.png). Real ones that carry at play size own the figure with ONE light or saturated colour; dark ones blur.
## Round 1: four blockouts (blk/, shots/blk.png), same paint and hood, different big shape
rings (a saw-cut trunk slice behind the head), stump (broken hollow trunk as collar), shelf (three stone bracket fungi on one shoulder), bough (one forked stone branch out of the back).
Memory test (tests/mem1-3, 3 Opus judges, 4 ours among 8 real ranged/new sets, play size): bough picked in top four by 1, "nearly" by 2; shelf nearly by 2; rings nearly by 1; stump never. Real BlueMoon/Crystal/Sunfire/Eclipse won: large light or saturated areas. Judges: our dark bodies "I would mix them up".
Black shapes: bough and rings the most distinct; rings reads as an archery target (bad on a ranged set); shelf reads as plates of food.
CHOSEN: bough. Fix colour: agate red coat+hood = big block, bleached stone torso = second, charcoal only legs/sleeves. Bough thicker, broken (not three fingers), one cut end showing rings.
## Round 2 (stonebough/, shots/r2.png): bough chosen, repainted (agate hood+coat, stone torso/mantle/bough, charcoal arms/legs)
Huge gain over blockout: reads at once, both sexes. Worst: the ring face on the sawn stub too small to read; bough smooth, can read as a stone arm; coat dark from behind.
Blockout blind (tests/blk-s1..3, `lineup`, real: Hueycoatl, Eclipse/Blue/Blood moon, Sunfire, Oathplate): caught 0 of 3 (judges picked Hueycoatl 60, Sunfire 50, Blood moon 40). 3 sheets only say "not failed yet".
## Rounds 3-6 (shots/r3, r5, board-three-sets)
r3: sawn face moved to the left shoulder and enlarged (reads now); furrowed uneven limbs; coat rear one step lighter. Worst: the bough read as a raised pale ARM (front and motion strips).
r5: bough starts in the middle of the back, forks high (two broken limbs, no fingers), torso darkened so bone colour is bough/mask/stub only. Cured: reads as a dead stone tree.
r6: helm seated (gear check), limb ends capped (rims), icons (body = chest piece with the stub, legs = centred worn mesh), stub from arm label 25 to chest 8 (it swung off as a loose block in the bow draw), stub shrunk.
## Final (stonebough/), tested as built
Idea: a hunter the petrified forest has started to grow out of: one dead stone bough from the back, forking over the left shoulder, with a sawn stub on that
shoulder showing its agate rings. Three areas: bone stone (bough, mask, stub), agate red (hood, mantle, long coat), charcoal (arms, torso, legs).
Donors: body Masori 27229, legs Masori 27232 (meshes, labels, seams kept; repainted, bough and stub added); helm authored whole. No gloves or boots (peers and ours wear 7462 + 11836).
Regenerate: `python <kit>/osrs.py build stonebough` (env.sh sets the scratch and limit; Blender not used).
Faces male/female: head 176/176, body see build log (about 920), legs 672/662.
Tests: TESTS.md.

## What is worse than the real ones
- Body: the torso under the mantle is one flat dark brown field with nothing made on it; Masori and Crystal have a designed chest. From the front it is the weakest part.
- The mantle and the long coat are Masori's shapes: someone who knows Masori can find them.
- The bough is six-sided tubes: smoother and more even than Jagex's carved forms, and from straight in front it crosses the left of the figure and at a glance can still suggest a raised stone arm.
- The bough is very large (top about 30 units over the crown). No real armour of the set here is that tall; a cape or a ceiling was not tried with it.
- In the bow draw the drawing hand passes into the stub for a few frames (front34); in the walk the bough is dead rigid.
- Bough and coat from behind: fine at play size, but the coat is one plain field.
- Icons: body icon is a sleeveless chest piece without the bough (it will not fit a slot), its rings barely read; legs icon is a narrow side view; all three are dimmer in the grid than the helm suggests.
- Female: same design, judged only by eye; blind tests are male only (the kit's line-up draws males).
- `gear check` BAD lines left (shots/check.txt): body/body pass-through 338 vs 138 (bough and stub are rooted inside the torso by design);
  helm chin 7.8 vs 8.5 (male) and neck 1.3-1.4 (the outline includes the bough; on a bare body neck passes, chin 6.8); female head rim 53 vs 34 (her neck ring is wider than Torva's).
- Not tested: with a cape on (the bough stands where a cape hangs), chat head, block/death, in a running server, `export`.

## Where things are
- stonebough/ sources, bins, icons.png (beside Masori, Eclipse moon, Hueycoatl)
- shots/board-three-sets(.png, -play.png): every side, enlarged and play size, male and female, beside three real sets; board-other-side*: the other side
- films/ stand, walk, attack (magic shortbow) from six sides, male and female; films/*-every-side.png are the strips; films/beside-masori/
- blk/ the four blockouts (rings, stump, shelf, bough) and bough2 (first repaint); shots/blk.png
- ref/ the real sets studied; tests/ all sheets and keys; control/; scripts/; prev/ earlier builds
