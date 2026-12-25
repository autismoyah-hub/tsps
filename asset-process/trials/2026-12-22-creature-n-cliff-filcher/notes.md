# Cliff Filcher: notes

## Step 1: brief (three written, one kept)
1. KEPT: "A lean cliff stalker that robs you with a hand on the end of its tail while its face never leaves yours." Five words: beast with a thieving tail-hand. Steals shiny things (holds up the last one it took).
2. "A salt-bleached lizard that wears every hat it has stolen in one tall leaning stack." (hats read as noise small; comic)
3. "A gaunt runner bristling with stolen blades down its spine." (animal plus a decoration)
Two tiles, lvl ~110 slayer, sun-bleached cliffs over a salt lake, pale ground.

## Step 2: real peers (look/peers.png, look/mesh-*.png)
- Gryphon 14857 (2 tiles, newest slayer): "white bird-lion". Big crisp fields: white head/breast, ochre haunch, grey wing; head = hooked beak cut in planes, eye a dark slot under a brow; thick thigh then thin saturated shin. Forgettable: tuft on the tail end. 1864 tris.
- Venator 15765 (2 tiles): "folded black wings". Blue-black, 4 paints = 90%; pale claw and spur tips are the only punctuation; red eyes. Forgettable: a pale spur at every joint. 1754 tris.
- Elder custodian stalker 14704 (slim): "antlered skinny biped". Head hung in front of the shoulders, long forearms, big dark hands with separate claws. Forgettable: hands and feet darker/redder than the body. 1684 tris.
- Basilisk 417 (2 tiles, old): "low spiked sprawl". 3 paints, 497 tris.

## Rounds
- blk (look/blockouts.png): A long-legged jackal, B upright runner, C knuckle ape, D sprawled lizard. All read as "beast with a hand on its tail" at play size; the ink hide is strong on sand. B/C best: ground under the belly and the face framed. D hides its face; A is a dog with a trick.
- blk2 (look/blockouts2.png): runner level (e), upright (f), crouched with hood (g), against C. CHOSEN: g's forward crouch (a sneak's posture), arms tucked at the chest, digitigrade bird legs, tail over the back. Changed: the straw-long claws read as stilts/chopsticks -> short dark hands; only the tail hand is pale, so it is THE hand. Hood as a dark sheet read as a blob -> a ragged frill lined rust.
- No image generator: concept = blockout g + part list in build.py.
- Part list: ink-blue lean biped, two tiles; long bandit-masked muzzle, amber slit eyes, tall ears rust inside, rust-lined cheek frill; short arms with clawed hands (one stolen bangle); bird legs; a long tail arching over the back ending in a pale man-like hand holding a stolen crown, gold bangle at its wrist.
- r1 first build (one welded skin, own 40-odd joints): reads at once as intended. Worst: ears two red sticks, eyes invisible from front, face paint patchy.
- r2: ears broad leaves; brow section wide over a narrow eye section (eyes face forward); one bandit band from nose to ear; deeper chest, bigger thighs; ringed tail.
- r3: crown bigger, jaw dark inside/pale chin, tail tapers. Hand colour tried pale/rust/flesh on sand and snow: rust and flesh melt into the crown; kept pale, dark nails added.
- r4: knit 24 faces; frill closed (no open sheets), fingers thicker so the hand reads as a hand.
- r5 motion (clips.py): idle, walk, attack, filch, death written. First strike/dart curled the hand under or only reached its own face. ik.py now searches tail angles for a palm target with the body/head as obstacles; strike = bowed body, hand lashing past the muzzle; filch = crown tossed, empty hand darts, coins (hidden faces faded in) come back in the fist, crown caught.
- r6 check.py pass: eye ring recessed (was outside the skin), arm roll had the sign that drove hands into the chest, the dead legs went 40 under the floor (now swung out until above it), tail root bend split over two joints, ears flat under the passing hand. Death ends at 43% of standing height (peers 29-47%).
- r7 head: loose rust shards at the cheeks dropped (v-nofrill cleanest), shorter snout, bigger eyes, dark lower jaw with two real fangs, head scaled 1.12 about the poll. Hand: it was a flat tray hidden under the crown; baked raised 45 degrees with lower fingers it reads as a man's hand holding a crown from every view (the biggest single gain). Crown 23 wide. Strikes re-solved for the split tail root; near ear folds in at the hit.
- r8 paint by form (ridge dark, shoulder and haunch lit as whole masses, shade under) replaces random facet streaks; tail darkens toward the hand with one band. A pied (magpie) shoulder patch was tried and dropped: it fought the face. Front hands and forearms made bigger.
- r9 walk: a creeping quick step (lower, head forward, more bounce), hand and tail calmed so idle->walk does not jump; nose tip one dark field, loose nostril triangles gone.
- r10 idle 120 cycles, the crown tossed twice in the palm (the spinning juggle stayed for filch only: it made 90-unit jumps when an action cut in); ears fold aside at the strike; coins bigger and brighter. export runs: 1,923 faces, all clips far under limits.
- r11 the attack's hit was a lump (body bowed, hand on its own face; the outline shrank). New strike: hips swing 52 degrees so it stands broadside, the hand jabs out on one side and the face watches on the other; feet solved in the world (R.reach + R.put). The snatch is its mirror, crouched low. Biggest gain of the motion.
- r12 dead arms lie flat ahead instead of standing in the air, nothing under the floor; shanks thicker; fuller waist; ears deeper so they are not slivers from the side.

## Hand-over

**The idea in one sentence:** the Cliff Filcher, a lean ink-blue stalker of the salt-lake cliffs whose tail ends in a man's hand that holds up the last thing it stole (a crown) while the other end of it watches your face.

Two tiles, own 31-joint skeleton, 1,804 triangles, ambient 20 / contrast 25. Clips: idle 120 cycles (looks about, ears, rubs its hands, tosses the crown twice), walk 28 (quick creeping step), attack 74 (rears back, swings broadside, jabs with the tail hand, holds, returns), filch 97 (looks away, flips the crown up, drops low and takes with the empty hand, rears up with a fist of coins, catches the crown), death 156 (shriek, crown flies off and rolls, sinks on its side, hand falls open, fades; ends at 42% of standing height).

**Files.** build.py (skin and skeleton), clips.py (motion; run by build.py), asset.json, model.bin, clips/. blk.py and blk2.py are the blockouts (`osrs.py run`), pictures in look/blockouts*.png; they are the concept, no image generator was used. ik.py is the throwaway search that found the tail angles now written in clips.py. check.txt. Pictures: board*.png (board-sand, board-salt = the ground it is for; board-sand-attack = the hit), close.png, reel*.png/.webp, walking.*, motion-* (beside the gryphon).

## Worse than the real ones (my own view; nobody else has seen it)
- Form: the tail is a six-sided hose for most of its length, with no ledge or swell. Limbs are wiry beside the gryphon's. The back is a saw of small humps, and from the side the trunk reads more lizard than beast. The real models have calmer, bigger planes.
- Head: a familiar animal (fennec or badger) until you see the tail. The mask's pale and dark blocks look patchy from the side; the lower jaw reads as a separate bar; the teeth are plain pyramids; side on, the ears are narrow blades.
- Paint: one hue covers most of it and is more saturated than the hides of real slayer beasts (Venator's are near grey). The lit shoulder and haunch read as patches in some views.
- Size: the raised hand makes it 340 high (gryphon 209, venator 285). Its head is about a player's height. Beside real two-tile things it may look larger than its footprint.
- Idle: quiet but for the crown; the fingers pass through the crown's wall during the toss.
- Walk: the trunk and hand move little beside the gryphon's; the feet slip a little (planted 4.4-4.6 against travel 4).
- Attack: the body turns 52 degrees in very few keys and may snap at real speed; the blow lands low (about a player's hip); the crown stays stuck to the fingers while it punches; from one side the hand covers the chest.
- Filch: the crown leaves the creature's outline at the top of its arc; the coins are small flat hexagons, yellow specks at play size; nothing shows what was taken. It needs the fight to trigger it.
- Death: the thighs cut into the shins while it folds; the rest pose is flat and crowded from the front quarter.

## `check` lines left, and why
- BAD idle (+31 faces): finger tips through the crown wall during the toss.
- BAD walk, attack, filch (about +40 over rest): knees and elbows folding, and the crown seated in the fingers. The real peers' counts (at most 29) are for models with nothing held.
- BAD death: leg through its own shin in the collapse (key 21); it fades afterwards.
- 32 open edges: teeth (open pyramids) and the two flat red stones on the crown.

## Not checked
Films judged from their strips, not watched at real speed. Not tried in a running server (`export` was run once to see the sizes: far under every limit; its files were deleted with the scratch folder). Not looked at on dark ground. Never seen moving beside a player. No second opinion.
