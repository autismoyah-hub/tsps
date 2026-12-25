# Townsperson for a ferry town: working notes

Start 02:53 local, hand-over due ~05:30. One line per round.

Brief (three tried): A "an old ferrywoman who still keeps watch for her son's boat: a sou'wester wider than her shoulders and his
boathook, which she holds while she shades her eyes and looks over the water"  <- kept (two outline things, one gesture)
B "the ferry reckoner with a bundle of tally sticks on their back" (many small parts)  C "a deaf ferryman with the bell-rope
coiled across him" (keep as a rival blockout). Size 1, stands in a ferry-town street, gives the long quest.
Peers: 15802 15801 (old townswomen), 4298 ferrywoman, 1882 ferry woman, 5069 sailor with an oar, 14891 netmaster.

r0 (03:0x): studied peers; wrote src/chathead.py (chat box head by the client camera, interface 231). Real heads come out right.
r1 blockouts A (cloak) B (coat, no cloak) C (no hat): hat from B + cloak from A kept. Worst: hat read as a straw sun hat.
r2 sou'wester redrawn (short front, long falling tail), dull oilskin paints: reads at play size. Kept A.
r3 hesper/: own idle (lean on hook, hand to brim, search left and right, sigh) and own stooped walk from 1146, arm solved so the
   hook stays planted (src/anim.py). Worst: cloak stands out behind like a wing (it turned with the stoop).
r4 cloak pulled in (idle 37:-5, walk -9): no longer a wing. Walk carries the hook like the real staff walk.
r5 chat head: game head 103 + sou'wester at chat size + grey locks; bun tucked under the crown. Worst: face reads younger than
   "widow"; grey locks are flat strips.
r6 chat brim front raised, head set higher: eyes, mouth and chin now inside the box in every step of neutral/sad/happy.
r7 check: BAD "copy of 15802" (70% of their vertices are ours: shared game parts, the figure route) and BAD "14 faces fold, peers 7"
   (12-13 now: ~6 on the left arm/elbows, rest rounding on the thin boathook). World locks were seen as studs on the hat: lowered.
   Elbow of the gesture lowered and nearer the body.
r8 11 blind sheets (blind/TABLE.md): hers found 1 of 6, control 0 of 5. The one find and one runner-up named the boathook: too long,
   thin, even. Shortened (236 to 228), thickened (w 2.8), rope wrap at the grip.
r9 search turn widened (chest and head), the wrist taken out of the solver (it pulled the hand off the arm), forearms skin.
r10 final pictures and films in show/; one walking blind sheet of the final figure: not picked.

## Who she is
Widow Hesper keeps watch at the ferry steps: an old woman in her son's sou'wester, leaning on his boathook. She lifts her hand to
the brim, searches the water one way and then the other, lets the hand fall and looks down. (Quest giver; the lines in the pictures
are placeholders.)

## What is in the folder
- hesper/  sources: asset.json, build.py (hat, boathook, idle and walk clips), head.py (chat head), the built models and clips
- src/     kitbits.py (hat, hook, locks), anim.py (clips on the human skeleton), chathead.py (chat box head), street.py, films.py,
           head_films.py, heads_view.py, folds.py, make_blk.py (blockouts)
- show/    all-sides.png, all-sides-play.png (beside six real townspeople); street-x3/play/shapes; head-beside-real.png,
           head-close-world.png; head-{neutral,sad,happy}.mp4/.webp and strips; idle.mp4, walk.mp4, idle-strip.png, street-idle.mp4,
           walk-turn-in-client.webp, walk-beside-real.png/.webp; concept-blockouts.png
- blk/     the three blockouts;  blind/  line-ups, keys, TABLE.md
Rebuild: set OSRSKIT_SCRATCH, then `python <frozen>/kit/osrs.py build hesper` (about a minute). Blender is not used.
Kit: frozen v14 (VERSION 61981ecb5511), cache 239, NumPy 2.5.5, SciPy 1.18.1, Pillow 13.0.0.

## Game parts used (only the choice and colours are ours)
head 378, body 15939, arms 3848, hands 353, skirt 14421, boots 358, cloak 479; chat head 103 (hair tucked in, cheeks one step darker).
Ours: sou'wester (both sizes), grey locks, boathook, the idle, the stoop on the game's walk 1146.

## What is worse than the real ones
- Chat head: the face is the game's young-ish woman; age rests on grey hair, brows and cheeks. The locks are two flat strips, plainer
  than the Netmaster's hair. The hat is a big smooth mass, with fewer cuts than a real hat of the newest heads.
- Boathook: a plain thin stick next to Holgart's oar blade; at play size the hook is a few pixels and the grip wrap is hardly seen.
- Raised arm: the forearm is thin and dark on its inner side (light is baked at rest), and from the front quarter the gesture is
  much weaker than from the front. Under the brim her head turn is hard to see at play size; the chest and hand carry it.
- The walk is the game's staff walk with a stoop: nothing of her own in it. The hook's foot dips up to 8 units into the floor at
  some keys. No turn, run or talking-to-player clips; turning uses the walk.
- Outline from straight in front: hat and hook; the body itself is an ordinary woman's. The stoop reads mainly from the side.
- `check`: BAD "copy of 15802" (70% of 15802's vertices are hers: both use the game's arms, hands and skirt, which is the chapter's
  route). BAD "idle: 14 faces fold, peers 7": without the boathook it is 7; the rest is whole-unit rounding on the thin hook.
- Not checked: in a running server, on real town ground with scenery, a second sex/variant. `export` takes the body and both clips;
  it does NOT take the chat head (no head_models in the kit): a server needs hesper/head_base.bin + head_hat.bin as the NPC's
  head models with the same recolour.
- Nobody but the maker (and blind judges, on "which is not Jagex's" only) has looked. Only the owner accepts.
