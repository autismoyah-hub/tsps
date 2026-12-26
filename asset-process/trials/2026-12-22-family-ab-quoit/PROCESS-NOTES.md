# Process notes: frozen v15 (2026-12-22 03:31, dff1ccc244f9), used for a family of three

Nothing under E:/unified-scratch/frozen was changed.

## Missing
1. **Nothing about a family** (several forms of one kind): no word on sharing skeleton, skin or clips between asset folders, on what each form should add to its outline, or on showing them together. What I did: studied the game's families with `study` (kalphites, gryphons, wyrms, dragons: that was enough to decide), one builder module and one clip module outside the asset folders, and `together/build.py`, which merges the three models at their scales into a fourth folder so `board` can draw them in one scene.
2. **No way to reuse a clip** with other key lengths or for another folder. The old one's idle and walk are recomputed from the grown one's rig and written through its own.
3. **`strike` takes no numbers of your own.** For the old one's pounce I overwrote `rig.STRIKES['leap']` for one call and put it back.
4. **`strike` does not know the floor:** chins went 40 to 63 units under it at the hit. I wrote `keep_up` (lift the neck until `R.low` is above -2). motion.md only says "look that the chin stays out of the floor".

## Unclear or easy to get wrong
5. **A scaled creature and `gait`.** motion.md does say "Divide by scale/128", in a bullet under "The tools for the rest", far from the twenty-line recipe that passes 4.0. My young (scale 104) slid: planted feet 2.9 to 3.3 against 4. `check` holds that number in a `slip` entry inside a long dictionary and raises no BAD line for it.
6. **`check`'s BAD lines can push the wrong way.** "Faces fold over / parts pass through" fired on every walk, so I lowered the foot lift. All three walking line-ups (young twice, old once) then picked ours ("feet barely move, body stays fixed"). The walks were never judged before the lowering, so how much it cost is not known. Nothing in the method says which BAD lines to leave alone for the sake of the picture, beyond "a BAD that the picture excuses may stay". The final files still carry these BAD lines (see notes.md).
7. **`check`'s weight of an attack** is a share of body height, and a tall ring or horns raise that height: the old one reads 0.26 against "0.29 to 0.61" with a pounce that leaves the floor.
8. blind.md's judge question speaks of "which one"; the walking sheet numbers ROWS, the stills COLUMNS. Judges given "columns" for a walking sheet had to reinterpret it. Say which in the file.
9. blind.md asks for six seeds or more; with twelve judges for three forms and a control that is not possible. One judge per sheet here.
10. `lineup`'s default company brought models older than 49000 and warned. Choosing newer company means knowing model ids, which `find` does not print (`study` does).
11. `board --versus` takes our folders only (game ids go in asset.json `peers`); clear after one failed try.
12. Coat: `s.lock` tufts came out as separate pieces that cut into the shoulders (crossing faces at rest 214 -> 144 once I drew the tufts out of the tail's own skin with `s.spike`). creature.md's order (hem, then a few locks) could say to try `spike` first where the skin is already there.

## What helped most
- METHOD step 3 (blockouts that differ in shape, judged by the black shape): it showed at once that a ring is invisible from the front, and the twisted version that fixed it.
- "Let the strange thing be the body itself", and the budget, paint and light numbers: the first full build was already readable.
- motion.md's recipe (`carriage` + `gait` + `strike`): four clips for three forms inside an hour, with `plant` keeping the feet down.
- `check`'s slip, floor and crossing places; `joints`; `reel`.
- The blind line-up found two faults I had not seen (static walks; a tail cut unlike its body).
