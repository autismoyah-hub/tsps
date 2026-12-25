# The Kype (creature T)

**Idea:** a spawned-out salmon that would not die, which hauls itself up a cold river gorge on two long arms grown from its fins and bites with hooked jaws. Three tiles, combat about 140. Five words: giant red salmon with arms.

Status: **ready to show, not accepted.** One maker; only the owner accepts.

## What is here

| File | What |
| --- | --- |
| `build.py`, `clips.py`, `asset.json` | source. `python <frozen>/kit/osrs.py build .` rebuilds model and clips (same bytes each time) |
| `model.bin`, `clips/` | the model and idle, walk, attack, block (being hit), death |
| `board.png`, `board-play.png` | **on snow, the ground it is made for**, over three peers; `board-other*.png` the other side and rear |
| `close.png` | head beside the peers' |
| `reel-*.png`, `reel.webp` | each clip |
| `walking.*` | walking and turning in the client beside an Elder aquanite |
| `motion-*.png/.webp` | walk and attack beside real ones |
| `joints.png` | every joint turned alone |
| `check.txt` | the last `check` |
| `blockouts-1..3.png`, `blk/` | the blockouts chosen from (A B C D, then E F G, then H), their sources, and every earlier `build.py`/`clips.py` |
| `look/` | peer studies, round pictures (r1...), blind sheets `s1 s2 L1..L10` with `.key.json` |
| `PROCESS-NOTES.md` | what was wrong or missing in the process |

## Step 1: brief (three written, one kept)
1. KEPT: the Kype, above.
2. A pike's head as big as a boat on two heron legs that stands stock still in the shallows, then snaps.
3. A river ape whose back is a frozen waterfall of icicles (an animal plus adjectives: dropped).

## Step 2: the real things (`look/study1.png`, `study2.png`)
- Elder aquanite 15502 (3 tiles, newest water slayer): frog, spines, lure; dark violet, pale only at teeth and lure; thin legs, splayed toes; translucent sail. So: no violet, no lure, no spines.
- Insatiable bloodveld 7397 (3): hump, tongues, stubs; one hue in four tones; no eyes.
- Kurask 410: wide shoulders, horns; olive, pale horns, red eye under a brow; forearms thicker than upper arms.
- Lobstrosity 7796 (thin black legs), Crocodile 11513 (long flat green: what mine must not read as), Basilisk sentinel 9258 (pale shell over black arms), Gryphon 14857 (big crisp paint fields, saturated feet).

## Step 3: blockouts
A hauler, B rearer, C four-limbed, D low crawler: C and D read as lizard or crocodile, thin head everywhere. E hauler with a deep salmon head, F rearer, G short body on huge arms. Chosen: **H** = G's hump, head and arms with E's long dragging tail and raised tail fin: the hooked jaws read as salmon, the hump and arms as one mass, air under the chest. Two blind judges did not pick the blockout.

## Rounds (worst thing, then what was done)
- r1 first welded build: no eyes from the front, spiky star fins.
- r2-r4: broader brow, forward eyes, taller chin hook, simple sails, rounded pale-rimmed gill cover, upper arms red so the green head stands alone, elbows raised (the arm read as a straight stick from the side).
- r5-r6 motion first pass. Death poses flew the hands through the floor: arms are now solved in every key.
- r7: thicker arms, broader head, bigger dorsal.
- r8-r9: a judge called it a "crocodile-headed lizard-fish": shorter deeper snout, **round lidless eye with a big black pupil** (did the most of any change), red runs onto the gill cover.
- Shoulder tear in walk, attack and death turned out to be the kit's `reach()` (PROCESS-NOTES 6). Fixed in `clips.py`.
- r10: the alternating haul was caught blind ("a moving pose, no weight"): replaced by a **two-arm crutch**: the front vaults over both hands, the belly flops, the arms swing forward wide of the flank, the tail beats. Scaled to .84.
- r12-r14: underbite so the mouth shows from the front, black spawner's spots (welded into the hide) on a rear that was one red wedge, brighter red.
- r21: the arm was a pipe (`mesh --part arm`): two rings at elbow and wrist, forearm swell with a ledge, bigger claws.
- last: the spiky fin-remnants on the forearms removed (clutter at every angle), walk calmer (longer swing, lower lift, quieter head and tail).

## Blind (12 opus judges, all the allowance)
- **Stills: 0 of 9 picked ours** (2 on the blockout, 7 on builds r7 to r9; they picked the bloodveld, dire wolf, dark beast, aquanite, kurask). The last two ranked ours third and last of four.
- **Walk sheets: 2 of 3 picked ours.** The alternating walk (55 sure), and the first crutch walk with ringed arms (45 sure: "limbs look attached, the arm jumps between frames, head and tail swing with no weight, busy"). One picked a lobstrosity and ranked ours third.
- **The final model and walk have not been judged** (arm fins removed, walk calmed after the last judge).
- A missed still has passed nothing (`craft/blind.md`). The one judge asked about ours anyway said the red reads as a separate jacket.

## Worse than the real ones (maker's view)
- **Form:** 1,146 triangles and fewer decided planes than the aquanite or dark beast. The trunk behind the gills and the tail are smooth wedges; no shoulder-blade, belly fold or tail-stock edge. Upper arms leave the flank as short red tubes, so the arms can read as added on. From straight behind it is a flat arrowhead. The skin is still a lattice (`check`: six-valent 0.45, real 0.27 to 0.41).
- **Head:** the top is one broad dark-green plane; from dead ahead the snout hides most of the mouth; the teeth are thin needles, busy in side view; the hook at the chin is a thin point, weaker than the idea deserves.
- **Paint:** red body and olive head and arms meet at two hard borders (gill, shoulder) like a jacket; the pale belly hardly shows except when it rears; the black spots are same-shaped diamonds in rows.
- **Idle:** quiet at play size: gill covers, jaw, a small look, one tail flick. The hands never move.
- **Walk:** the weakest clip. The crutch reads, but the hands stay mostly ahead of the shoulders, the swing changes a lot in few keys, and the body rises and falls more like a rocking toy than a heavy animal pulling itself. Tail tip dips about 10 units into the floor at one key.
- **Attack:** the rear-up with jaws gaping is the best moment in the set; the slam lands in a pose too near the stand, with little sense of impact, and the snap is hard to see at play size. The only attack.
- **Being hit:** head and chest jerk back and one hand steps; arms otherwise do not react.
- **Death** (made again with `lay` and `course`): rears gasping, slams down on its belly, bucks, leaps, lands on its back with the maw open; one more slap of the tail; fades. Tried first and left: on its side, and half over (the face turned away). The tail lies a little stiff.
- **Size:** 473 long, 318 wide, 328 high: longer and wider than its three-tile peers. It may look too big at combat 140.

## check: what is left and why
- `BAD 86 open edges`: teeth, finger roots, eye pupils and nostril marks are open pieces sunk in or laid on the skin.
- `BAD death: 54 faces fold over (peers 49)`: the arms folded under the half-rolled body. Kept: the pose that cleared it hid the face.
- Crossing faces at rest are mostly teeth sunk into jaws.

## Where the method was not followed
- `joints` and `mesh --part arm` were run late, not before and in the middle of the work.
- No concept image (no generator); the blockout and the part list in `build.py` stand for it.
- The walk is written by hand (not `gait`), the attack too (`strike` is for four legs).
- `Rig.reach` is replaced in `clips.py`; the frozen copy was not touched.
- One maker, no second independent attempt.

## Not checked
Not exported or tried on a server. Films were judged from their strips, not watched at speed. Seen on snow and dungeon only, not on wet rock or water. No sound, no projectiles. Nobody but the maker and blind judges has seen it.

**22 December, evening: the attack is new** (`strike`/`blow` after the whole of a real one, `osrskit/follow.py`; `trials/2026-12-22-blows`). The old one was found by judges; `reel-attack.png` is redrawn, other pictures of the attack in this folder still show the old one.
