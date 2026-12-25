# River-cave boss (boss-aa): notes

## Step 2, real bosses looked at (look/study1..3.png)
- Doom 14707: two half-face masks for arms; red/brown; tiny gold face. Taken: half faces.
- Gemstone crab 14779: one mossy hump, crystals. Shellbane gryphon 14860: 4 paint fields, pale mask face.
- Muspah 12077: dark blue hood-head over pale grub, stands on two long arms. Two colours. Duke 12166: slug that is one mouth.
- Leviathan 12591: angler fish. Kraken 15208: a blue bag. Callisto 6609: 936 faces, 4 tones. Tortoise 12465, Nylocas queen 15967, Yama, Amoxliatl.
- What I would have forgotten: the newest are ASYMMETRIC in paint size, have one tiny bright face in a very big calm mass; 1 to 4 shells; pale and dark halves meet at a clear line.

## Step 1, six sentences
A. THE STANDING RAY: a river stingray big as a barn that has learned to stand: its white belly, with the sad ghost's face every ray wears there, looks down at you from under its own black cloak; its real eyes are on the back. It falls flat on you.
B. THE MOUTHWALKER: a headless hump on four eel necks: it walks on its mouths, every step a bite.
C. THE SWILL: a cave toad that has drunk the river: its throat is a bag of water bigger than itself.
D. THE GILLWALKER: a blind white cave newt that walks on its own red gills, grown to six branching legs.
E. THE BACKBITER: a river turtle whose shell is the jaws: it opens along the rim, the whole body is the mouth.
(dropped: a pike on heron's legs = kype's sentence 2; ribs that walk = skeleton boss, many parts.)

## Step 3 blockouts
- block1.png (five ideas). A read at once ("a ghost under its own cloak"), B second (elephant with mouths for feet, face missing), C a frog, D a spider, E a joke hamburger. A flat from the side.
- block2.png three stances of A. A1 on its wings = best front; A3's raised tail = best side. All 30% too big beside Muspah/Doom. -> A4 = A1 hood and arms + A3 tail, 0.8 size.
- `--spot dungeon` hides the piece behind a ladder/stalagmite again: use arena.
- block4.png: A4 at .7 size, marks projected on the skin. CHOSEN. Clear as a black shape: cowl + two pillars + question-mark tail; nobody else's.
- BLIND, blockout, 6 opus judges, same company, control = Muspah in our place: OURS picked 0 of 3 (picked: Chasm Crawler 45, Tormented demon 45, burrowed Doom 50; ours called "very economical, simple placed markings", ranked 3rd, 3rd, last), CONTROL picked 2 of 3 (50, 58; the third Elder aquanite 42). Lesson: stay economical, large shapes, few marks.

## Step 4 plan (part list)
One skin, row by row nose to tail root, each row spine -> wing edge -> belly. Hood peak; two false eyes (nostrils) and mouth cut in; gills slit; arms = thick leading edge of the wing, elbow out; scalloped hem; real eyes on knobs on the back; few big spots; tail with one bone barb; two small fin feet.

## Step 4 rounds
- r1 (rounds/r1.png): build.py, rows nose to tail, 1,350 faces. Reads better than the blockout. Worst: orange stripe inside the wing, mouth too weak.
- r2: bone spike for the barb, bigger eye knobs, false eyes drooping. close.png: the face is the find of the piece. Worst: brown dull.
- hides (look/hides.png): river brown, ink, teal, rust, moss. INK chosen: black cloak, bone-white face = greatest contrast, no Muspah teal, no Leviathan red.
- clips.py first pass: weighted skin; idle, walk, slap, sting, warn+slam (special), block, death. The fallen pose found by a search of its own (diag.py): turned as one block it stood 150 in the floor.
- NAME AND ONE SENTENCE: **The Ferryman**: the hooded man who waits at the end of the river is no man, he is a river ray as big as a barge standing on its wings: its white belly wears the face, its back is the cloak, and the real eyes are on the other side.
- r3 (motion, reels): found while animating: when it bows, the ghost is gone and a black toad with yellow eyes looks at you; when it stands (warn) the whole outline turns from black to white. Attack = black side, special = white side: that is how a player reads it.
  Worst: the fall is a crouch, not a fall; tail stays up in death; wrists came off the wing (weights); tail did not reach over. Fixed: hand joints rigid, tail angles worked out link by link, new flat pose further forward.
- r4 (look/r4.png): grain in the hides, almond eyes, spots in three sizes; the arms turned the right way (elbow leads, black side up) and the flat pose solved again with a price on stretched skin: the fall is now a manta ray seen from above. That was the biggest step of the motion.
- BLIND, middle (build r4, stills, 6 opus judges, control Muspah in our place): OURS 0 of 3, ranked LAST (most Jagex-like) of four by all three: "one strong idea, clean colour blocks, purposeful spots, excellent silhouette". They picked Elder aquanite 45, Leviathan 50, Leviathan 40. CONTROL (Muspah) 3 of 3 (60, 60, 45). 12 judges used, 12 left.
  Reading: do not add detail to the still. What is left goes into motion.
- r5: clips start from and return to the idle's first pose (`out_of`), hem kept out of the floor (`clear`); effects/: `shade` (his own outline lies on the floor for four ticks, a pale edge closes in once a tick) and `wash` (water thrown out along the same outline). effect film (effects/attack-behind.png) = the whole special with a player who steps out: black man in a cloak -> white ghost with wings -> shadow -> manta ray on the floor. Mark moved a tile nearer so that body and shadow agree. Worst: water reads as ice.
- BLIND, end, WALK sheets (3 judges on ours): OURS 0 of 3, ranked 4th, 4th, 2nd of four ("weight over the planted limb", "a real arm reach"; against: "small, barely moving hind leg"). Picked: Leviathan 45, Chasm Crawler 60, Mutated tortoise 45.
- BLIND, end, STILLS (3 judges on ours, build r6): OURS 1 of 3 (picked at 45: "clawed hands stuck on the corners, hind legs like an afterthought, uneven facets that do not follow the form"; the other two ranked it 3rd and LAST). Others picked: tortoise 40, Leviathan 45. True faults, so mended: hands and feet welded into the skin, grain calmer (r7).
- water of the special: spikes read as ice, then as a sun; now one torn wall that runs out: reads as water.
- BLIND, last build but one (r7: welded hands and legs, calmer grain), stills: OURS 1 of 2 (40, "a weak lean": empty surfaces, spots that do not follow the form, small hands on a cloak-like sheet; the other ranked it 3rd). CONTROL stills 2 of 2 (45, 62), CONTROL walk 1 of 2 (45). All 24 judges used.
  Whole table: ours 2 of 14, the real Muspah in the same places 8 of 10.
- r8 (after the last judge, NOT judged blind): what those two said: hands a third bigger, spots in two rows along the arm and beside the spine, falling in size; the lowest gill slit gone.
- r9: idle's tail calmer (actions cut in from any moment), floor cleared in the slap by hem AND wing sheet, wing no longer turns over early in the death.

# The Ferryman: hand-over
**Idea:** the hooded man who waits at the end of the river is no man: a river ray as big as a barge stands on its wings, its white belly wears the face, its back is the cloak, and its real eyes are on the other side.
**Status: ready to show, not accepted.** One maker. Five tiles; 1,432 triangles, 24 colours, own weighted skeleton of 24 joints.

| Clip | Cycles | What the player sees |
|---|---|---|
| `idle` 128 | breathes, looks along the floor, tail sways | a cloaked figure with a sad white face |
| `walk` 72 | hand over hand on its wings, small feet pattering under the skirt | sways |
| `slap` 70, lands at 35 | one wing thrown out and up, brought down across the front | the outline doubles on one side for 20 cycles |
| `sting` 68, lands at 36 | bows; the ghost is gone and a black toad with yellow eyes looks at you; the tail comes over its head | bow = tail |
| `warn` 120 + `slam` 78 | THE SPECIAL: stands up, wings wide, all white, mouth open, for three ticks; falls flat in the last 8 cycles; lies there a manta ray; heaves itself up | black turns white; its shadow lies on the floor |
| `block` 48 | knocked up and back, one hand steps back | |
| `death` 144 | stands up once more as if to fall on you, the wings give way, it falls the same way, and this time it stays; the tail comes down last | |

**Files:** `build.py` (body), `paint.py` (hides), `clips.py` (motion), `flat.json` + `diag.py` (the solved flat pose), `effects/` (shadow and water of the special), `asset.json`. Build: `python E:/unified-scratch/frozen/v15/kit/osrs.py build .` then `build effects`.
**Pictures:** `board.png`, `board-play.png`, `board-other*.png` (beside Muspah, Doom, Leviathan), `close.png` (heads), `reel-*.png`, `reel.webp` (all clips), `walking.webp`, `motion-*.webp` (beside real ones), `effects/attack-*.webp` (the special with a player; behind on sand, diagonal on dark), `joints.png`, `look/block1.png` (five ideas), `look/block2.png` (three stances), `look/hides.png`, `rounds/`, `blind/`. Blind table: `BLIND-TESTS.md`.

## Worse than the real ones (maker's view; nobody but blind judges has seen it)
- **Surface.** 1,432 triangles and 24 colours against 2,400 to 3,800 and 31 to 64 of Muspah, Doom and Leviathan. The back is one navy sheet with dots, the inside of the wing one flat pink panel. Doom's masks have five planes where this has one.
- **Hands and feet.** The hands are three fingers put on the corner of a sheet: no palm, no knuckles; two of six fingers only sunk in. The feet are blunt paddles on bent sticks; one judge called an earlier version of them an afterthought.
- **Face.** The mouth has no teeth and is a red trapezium from the front; the false eyes are plain holes. It is sad and a little comic, not frightening, until it stands up. From the front three-quarter one eye is hidden by the fold of the body.
- **Side view:** a black hump with an eye on top; the face cannot be seen there.
- **Slap:** the weakest attack. From the front quarter the raised wing is half hidden behind the hood, and the blow lands as a step rather than a crash. Which side it comes from is always the same.
- **Sting:** the barb passes over the hood and stops above the player's head, it does not go into him.
- **Walk:** the hind feet patter without weight. Idle to walk jumps up to 125 units (check).
- **Fall:** stretches the skin 16 to 20% of the body length at the wrists (real ones 7%), seen as long thin triangles if you stop the film.
- **Death** has no shiver after the fall and does not fade (a weighted skin cannot).
- **Special:** the pale line on the floor is a plain sign; from the diagonal its outline is hardly a ray. Water is one tone of teal.
- Size: wider than Muspah and taller than Doom; it fills the screen in a small room.

## check, what is left and why
- "skin opens", slap, warn, slam, death: the wing sheet between wrist and hip, above. "Parts pass through each other": fingers of one hand sunk in one another and the hem folding over the leg, looked at in the reels.
- "under the floor" in the death: hood 17, one arm 9, pressed into the ground.
- Open edges: eyes, two fingers and the barb's root.

## Not checked
`export` runs clean (model 17 KB, 465 KB sent at login, 11% of the budget) but was not tried on a server. Films judged from their strips. Never seen on wet cave rock (only sand and the dark floor of the effect film). No sounds, no projectile, no phase change, no lair. The clips and the special were seen by no judge except the walk.

**22 December, evening.** A real creature laid under the special (warn, slam) and the sting (`osrskit.onto`, last lines of the script); names, lengths and hits as they were. The pictures and reels here still show the old movement. `trials/2026-12-22-moves2`
