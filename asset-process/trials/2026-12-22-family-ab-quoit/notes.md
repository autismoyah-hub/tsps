# Quoit: one kind in three forms (young 1 tile, grown 2, old 3). Trial of frozen v15.

## Step 1. Brief
Candidates:
1. **Quoit** (kept): a moor beast whose tail grows forward into its own shoulders and closes into a ring you can see the sky through; in the old ones the growth comes out again as two scythes of horn that frame the face. Young: the tail is still free, curled over its back.
2. Tuskwalker: a peat grazer that goes on its two lower tusks as forelegs.
3. Forkskull: a digger whose skull splits into two long blades it snaps like shears.
Kept 1: five words "beast whose tail becomes a ring"; the strange thing is the body; growth gives each form its own outline (hook / ring / ring + scythes).

## Step 2. How the game makes a family (ref/fam-*.png, studied with `osrs.py study`)
- Kalphite larva/worker/soldier/guardian: ONE skeleton (1422), shared idle/walk; each rank gets a different outline by what is ADDED (antennae, tilted abdomen, crown of spikes, pointed tail), same paints.
- Gryphon / Dire gryphon / Shellbane: one skeleton (2533), walk shared by the first two; growth adds wing, crest, hooked beak; scale 64 -> 84.
- Wyrmling / Wyrm / Shadow Wyrm: one skeleton, one clip, scale 70/120/170, horns longer: the weakest split at play size (mostly size and colour).
- Baby / adult dragon: one skeleton, different clips, the young's head bigger for its body.
So: one skeleton, shared poses where the proportions are the same, and an ADDED shape per form, not only scale.

## Real peers (ref/peers-*.png)
Young: 13028 Moss Lizard, 12980 Fennec fox, 12977 Jaguar cub. Grown: 13004 Buffalo, 16233 Maxilla beast, 3426 Dire Wolf. Old: 4005 Dark beast, 15625 Bull, 13812 Dire Wolf Alpha.

## Rounds
- r0 blockouts of the grown (block/blockouts*.png): A upright hoop, B low forward hoop, C high-shoulder tall hoop; D leaning, E flat ribbon, F bowed, G twisted (kept: only one that shows a ring from the FRONT too). block/family0.png: hook / ring / ring+scythes already tell apart in black.
  Blind judge on blockout G (1 judge, Opus): picked ours at 80; design complaints: no focal feature, body evenly thick, tail-out-of-back does not add up, a brown smudge at play size.
- r1 full build of all three (common/quoit.py, one builder + one skeleton). Family reads at once. Worst: jaw a flat plank, ears read as horns, head paint patchy.
- r2 jaw tapered and hide-sided, ears broad, calmer head, tail-tip tuft moved to the shoulders on grown/old, old throat hem. Worst: motion unseen.
- r3 clips (common/clips.py): old plays the grown's idle/walk poses held longer. Rear-slam (grown), leap with tail whip (young), lunge with scythes opening/shutting (old). Deaths sank upright, ring barely fell -> r4 roll 30 deg, feet by reach. Old blow: body now rises and drops with the scythes.
- r5 check-driven: young slipped (gait travel must be 4*128/scale: 4.92); heads through the floor at the hits -> neck lifts; claws and tufts drawn out of the skin (spike), crossings at rest 214->144; thinner hind thighs; old's blow is now a pounce (all four off the floor, scythes spread then shut), was a lunge with little body in it.
- r6 scales to fit (grown 116, old 160: walk travel = 4*128/scale; slip now 3.9-4.0 = client). Old: scythes flared so the face shows, horn knuckles on ring and spine (age), young check ok.
- r7 blind stills (1 judge each, Opus): old 0/1 (picked the real Bull, 60), young 0/1 (picked a real Tapir, 60), grown 1/1 (45): smooth tail on a faceted body, spikes by rule, many claws. Tail recut in stepped planes, 4 unequal tufts, claws dark, less grain.
- r8 claws shorter; together/build.py puts all three at game size in one scene (family.png, family-play.png); motion beside the Dire Wolf and a client walk (grown/walking.png).
- r9/r10 from 3 rounds of blind judges. Grown stills picked 3/3 (45, 45, 60; a REAL Dire Wolf in the same place was picked at 70); old stills 0/2, young stills 0/1 (walk sheets: young and old both picked, 55: "feet barely move, tail frozen" = my lowered foot lift). Tail ledges read as flat-lit cardboard -> removed. Walks: lift and bob back up, young tail swings. Back stripe narrower, grown nubs in hide colour, two tufts, young ears rounder.
- r11 young walk: more lift (16, toes 30), body bob/pitch/nod, flatter ears, jaw closed up. Old's join tuft in hide colour. Neither walk judged after r9/r10 changes.

## The family, as it stands
Kind: the **Quoit**. In one sentence: a moor beast whose tail grows forward into its own shoulders and closes into a ring you can see the sky through; in the old, horn scythes come out of the shoulders where it went in.
| | young "Quoit pup" | grown "Quoit" | old "Old Quoit" |
|---|---|---|---|
| tiles / definition scale | 1 / 104 | 2 / 116 | 3 / 144 |
| outline | open hook: tail free over the back | closed ring | ring crowned with horn knuckles + two scythes round the face |
| attack | hops up and lands as the hook slaps down flat along its back | rears, slams down | pounces off all four, scythes open then shut |
| faces | 980 | 1076 | 1182 |

## What is shared
- Code: `common/quoit.py` is ONE builder; a form is a table of numbers (trunk rows, head sections, ring path, leg rings). `common/clips.py` is one set of clip functions.
- Skeleton: the same 27 joints, names, parents and label numbers in all three (one framemap's worth). Grown and old have their leg, trunk, neck and jaw pivots in the SAME places (tail, ear and scythe pivots follow their own skin).
- Clips: the old plays the grown's idle and walk POSES with longer key holds (walk 40 -> 50 cycles, idle 96 -> 120), so the client's 4 units a cycle fit both sizes. Compiled twice by the kit; on a server the frames could be one set. Attack and death are each form's own; death is one function with numbers.
- Skin: same sections, openings, head and paint scheme; the old is thicker with more added (scythes, knuckles, back spines, throat hem); the young has its own numbers (short legs, half-body head, free tail).

## Worse than the real ones (maker's view; only the owner accepts)
- **Motion is the weak side.** Walking line-ups: 3 of 3 picked (both walks changed since, unjudged). The trunk is stiff next to a jaguar or a wolf; the ring barely lags, so it reads as a rigid hoop bolted on. The young's walk is now bouncy.
- **The ring** is an even swept tube. Real tails and horns vary more along their length. From straight behind it becomes one pale strap. At the shoulders it goes into the body with no muscle round the join.
- **Hind legs** fold through themselves in walk and death (thigh into pastern), and fore and hind feet touch under the belly. `check` calls folded faces and crossing faces BAD in every walk and death (grown walk 226 crossing against 132 at rest; peers 35), and on the young and grown attacks.
- **Surface**: fewer decided planes than the Bull or the bear; flank is a broad brown field; the head is busy at the muzzle and jaw (teeth, tusks, pale blaze, dark mouth in a small space); the lower jaw still reads as a separate bar.
- **Old**: 1182 faces, below the three-tile middle (1830); knuckles are flat pale wedges that read like a paper crown from the front; scythes cross the face from some angles; the attack's weight is 0.26 of its (ring-inflated) height, just under the real middle half; chest and hind toes dip 18 to 21 units under the floor in two keys; at 342 high with the ring it still stands well over the Bull (267) and Dark beast (191).
- **Young**: ears are still cones; claws left off; it stands taller than the one-tile peers because of the tail. Its attack was meant as a scorpion strike over the head and reads as the tail slapping back: the weakest of the three.
- **Deaths**: all three sink on their brisket, roll and fade; the ring stays up too long and too whole (ends 70 to 77% of standing height against the real middle 61%).
- Claws and tusks are small pale shapes that turn to speckle at play size.

## Not checked
Films were judged from their strips, not watched at speed. No turn clips. Not exported (step 9 is after acceptance), not tried on a server. No concept image (no generator: blockouts in block/ stand for it). No second maker.
- r12 (last): old scale 160 -> 144 (length 413 against the Bull's 400; walk 50 cycles). After every blind test on it.

## Where the files are
- All three together: family.png (enlarged), family-play.png (play size). Built by together/build.py.
- Each beside real peers: young/, grown/, old/: board.png, board-play.png, board-other.png, board-other-play.png, close.png.
- Films: <form>/reel.webp (all four clips) with reel-<clip>.png strips; walking.webp (in the client); motion-*.webp beside a real one (young: walk, attack; grown and old: walk, attack).
- Source: common/quoit.py, common/clips.py, <form>/build.py and asset.json; `osrs.py build <form>`.
- block/ blockouts (in place of a concept), ref/ the game's families and peers, rounds/ one picture a round, blind/ sheets and keys, BLIND.md, check-<form>.txt, PROCESS-NOTES.md.
