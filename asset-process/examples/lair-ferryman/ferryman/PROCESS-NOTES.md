# Process notes (frozen v15), maker of boss-aa

Nothing under `frozen/` was changed. Written as it happened, tidied at the end.

## Faults in the tools

1. **`board --spot dungeon` hides the piece** behind a ladder and a stalagmite in both front views. (kype's own notes already say so; the chapter does not.) Did instead: `arena`, which is a dry sand floor: this boss was never seen on wet dark rock except in the effect film `--dark`.
2. **`lineup --swap 14707` dies with `KeyError: -1`**: a real one without a walk cannot be the control. Most of the newest bosses stand still (Doom, Gemstone crab, Duke, Hueycoatl), so "beside the game's own newest bosses" cannot be controlled with them. Did instead: `--swap 12077` (Muspah, model 47149, a little older than the "49000 up" of blind.md, but the same build). A still sheet needs no walk: skip the walk picture and it would work.
3. **`graft` says "could not reach the skin" and nothing more**: it named 2 of 6 fingers and both legs. For the legs the cause was that the root ring was wider than the thin body there and stuck out on both sides. Did instead: `s.hole(...)` in the belly and the leg drawn out of it. Two of the six fingers are still only sunk in.
4. **`check` calls the tooth, eye and finger sheets open edges** (as others have written before). Nothing done.
5. `settle` only turns joints and only looks at the highest point. For "lie flat on your face" I had to write a search of my own (`diag.py`): hips, loin, chest, hood, the hand's place, wing and hem joints together, floor, mean height, AND **how far the skin is stretched between joints**. Without that last term the lowest pose was a crumpled one. This would be worth having in the kit: every flat thing (wing, cloak, ray, tail fin) needs it.
6. The clip films have no way to put keys of several clips on one sheet; I made `strip.sh` and `look.sh` for it (one look instead of four).

## Where the text was missing or unclear

1. **Lineup and rest.** METHOD 3 says to show the blockout blind; the lineup wants an idle; it worked with one-key idle and walk clips on a one-joint rig, but nothing tells you. (Found in kype's notes, not in the chapter.)
2. **`reach` and which side of a limb is up.** The pole is described as "where the elbow points". For a wing, a flat arm or anything with two different sides it also decides which SIDE of the limb is up. I first pointed the elbows back; the wings lay on the floor pink side up and torn. With the elbow leading (forward when they lie, up when they are spread) everything fell into place. One sentence in motion.md would have saved three rounds.
3. **`soften` and separate pieces**: a hand made of its own pieces stays whole while the end of the arm is softened away from it, so the wrist comes off. `rigid=['handL', 'handR']` cures it; the text gives `rigid` only for a jaw.
4. **How a player reads a special**: boss.md speaks of lights, wings, warnings. What worked best here is not in it: the creature shows a DIFFERENT SIDE of itself, in the other colour (black all fight long, white for the special). It costs no faces.
5. Two attacks and a special that comes down on the player: nothing says how far a body may leave its tile. I took 120 units and put the mark a tile nearer than the target.
6. No numbers for how big a five-tile body should stand beside real ones in units; the first blockouts were 30% too high. `study` prints heights before scale, which misleads (Muspah 411 at scale 112).
7. effect.md: no example of a mark in the shape of the caster. `disc(..., wobble=lambda k: W[k])` with the radii of any outline does it in one line.

## What helped, most first

1. The sentence rules (boss.md: look at the real bosses first; blind.md: "let the body be the idea", few parts, no trim). The table of real peers ruled out fish with lures, slugs with mouths and half faces before I drew any.
2. **Five rough bodies on one sheet**, then three stances of the one chosen. The choice took one look and was never doubted. The final stance is stance 1 with the tail of stance 3.
3. **The blind test of the blockout**: 0 of 3 on 490 faces told me not to add anything. Most of what I might have added stayed out.
4. "Try five hides on the finished form": black came from that sheet.
5. Weighted skins for a sheet-like body; `share` for the half-way joint of the wing.
6. `effect film` with idle, warning, hit, idle and a player: the only place where the special could be judged.
7. A shared machine: tool calls end after two minutes and a build took 15 to 60 seconds. Anything longer has to go in the background; START.md says so and is right.

## Where I left the method

- No concept picture (no generator). The chosen blockout and the part list in `notes.md` stand for it.
- `joints` was made at the end, not before the clips; `mesh --part arm` was not used.
- One maker, no second attempt.
- The control was not made for the last two sheets (judges used up).
- The last change (hands, spots) came after the last judge.
