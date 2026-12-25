# Process notes (frozen v10, VERSION 2026-12-22 00:59 812b127c78da)

Written by the maker of creature T. Nothing under `frozen/` was changed.

## Faults

**1. Bug in the kit: `Rig.reach` turns the upper arm over by 180 degrees** whenever the hand comes closer to the shoulder than sqrt(forearm² − upper²), that is, any arm with a forearm longer than its upper arm reaching in close. The elbow angle passes 90 degrees (`c < 0`), and `fr(E - S, q)` takes its normal from `cross(E-S, q) = c·cross(d, q)`, so the sign flips. Seen as a dark torn seam at the shoulder in walk, attack and death, and as crossing faces in `check`, which names the labels but not the cause. Found by printing joint angles (`blk/diag.py`: armR 174°, foreR 180° in an ordinary walk). I spent several rounds on the shoulder rings and `share` first. **Instead:** `clips.py` replaces `R.reach` with the same function taking the normal from `cross(d, q)`. `gait` with a bend direction calls it too, so any crawler or crab made with the kit can have this.

**2. `lineup` dies on a blockout** (`KeyError: 'idle'`, asset.py `clip()`), although METHOD step 3 says to show the chosen blockout blind with it. **Instead:** a one-joint rig with a one-key idle and walk (`blk/blk3.py`).

**3. The being-hit clip has no name.** motion.md gives numbers for "Being hit" but not what to call the clip; `export.py` expects `block`. Found only in kit source. No creature example has such a clip and there is no recipe or helper beyond one table row, though a creature brief asks for it.

**4. Test spots hide the creature.** `board --spot dungeon` stands a ladder in front of every front and front-quarter cell. (The wickstalker's notes report a building on `grass`; not fixed.)

**5. Nothing for a body that goes on arms.** `carriage` and `strike` assume legs (`strike` four). `gait` with a bend direction works but moves the hand only up and forward: a forearm then swings through the flank and the pole cannot change during the swing. **Instead:** walk and attack written by hand.

**6. `graft` can cut the trunk.** Grafting the tail fin left a slit (6 open edges on the centre line of the tail root) without a word. Grafting a sail sunk in the back says "could not reach the skin" with no hint why. **Instead:** left those pieces only sunk in.

**7. `knit` did nothing** (`knit 0`) on a body where `check` still says "a lattice: knit" (six-valent 0.45 to 0.50): neighbouring strips carry different paints, as chosen by part and form. The line asks for something the tool cannot do here.

**8. `check`'s BAD lines and METHOD step 7.** Open tooth pyramids and laid-on marks are reported BAD ("unless they are meant sheets"). The same `s.teeth` the kit provides makes them, so every toothed creature has a BAD to explain.

## Where the text misled or was silent

- **The eye rule** (creature.md: a slanted wedge, under a brow) is a mammal's or reptile's eye. On a fish head it read as a crocodile, to me and to a blind judge. A round lidless eye with a big pupil fixed it at once. The rule allows round eyes only for "a comic creature".
- METHOD step 5 says `board X --versus LAST` but not how to keep LAST (copy `model.bin` and `asset.json` with `clips: {}` and no `build`).
- Nothing says how to judge a walk from a strip when the far limb is hidden in the side view; the walk was where both the blind judges and I were weakest. A walk line-up from the front quarter as well would help.

## What helped, most first

- **The blockout board** (step 3): seven shapes on two sheets and the choice was never revisited.
- **Blind judges' free descriptions** ("crocodile-headed lizard-fish", "a moving pose, no weight"): the two most useful outside reads; their picks alone told little (0 of 9 on stills).
- **The walk line-up sheet** found the weak clip when stills did not.
- `board`, `close`, `motion` beside a real one; `mesh --part arm` (showed at once that the forearm was a pipe).
- `check`: floor contacts with joint names, crossing pairs, the strike numbers.
- sculpt.py: `cut`/`between`/`opening`/`limb` gave one welded skin on the first build; `glow` + `R.fade` for the death.
- "The idea and the face decide", "odd in the body itself": led to arms grown from fins and not a fish carrying something.

## Housekeeping
The scratch folder (inside my folder, `OSRSKIT_SCRATCH`) reached 1.1 GB and was deleted at the end. No image service, no Codex, nothing sent off the machine. 12 blind judges (opus), one sheet each, the whole allowance.
