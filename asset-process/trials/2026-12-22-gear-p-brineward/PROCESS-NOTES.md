# Process notes (frozen v8, VERSION 2026-12-22 00:08 73a9336fed79)

Written as things happened. Times are local, 22 December 2026.

## 00:30 start
- `doctor`: everything found. Note: it points at files outside the frozen copy (cache239, cache242, ui_states, server_items, venv),
  which is what START.md says for a configured machine. Nothing changed by hand.

## 00:55 blockouts
- `gear new` writes "inventory": "*-i.bin" into asset.json. A blockout build that saves only male/female models then makes
  `gear board` crash with a raw FileNotFoundError traceback (blk/A/head-i.bin). Neither gear.md nor the help says the icon model
  must exist before the first board. Instead: removed the "inventory" keys from the blockouts' asset.json.
- `gear new` puts only the donor set into "peers"; gear.md step 4 says to name two or three peers (done by hand).
- 01:10 my mistake, not the kit's: `--out` is relative to the current directory, so `--out ../r1.png` run from my folder wrote
  r1.png and r1-play.png one level up (E:/unified-scratch/night/). Moved them into rounds/ at once; nothing else was touched.
- 01:25 `gear board` has no `--views` (METHOD.md step 5 and `help` speak of `board --views other`; that is the general `board`,
  which refuses a gear folder). To see the back larger: `gear board --zoom 9` and crop the PNG.
- 01:25 `gear check` prints more than 60 lines; the helm-fit table for the male scrolls off. Ran `--sexes m` again for it.
- 01:50 `gear motion` plays 808,819,824,390,7045 even when asset.json "anims" names a weapon's stand/run/attack: the help's example
  ("anims": {...}) reads as if it chose what is played. Passed the sequences on the command line instead (`gear motion F 8057,819,824,8056`).
  gear.md's step list also never says to put a weapon in the hand for the motion of an armour set; added one in a second folder
  (swing-scythe, swing-axe: asset.json with "wear": {"weapon": id}, pieces pointing at ../set/*.bin).
- 02:05 `gear check` helm "chin" and "neck" are measured on a side outline of head + OUR BODY. Body parts that reach neck height
  (my shoulder and back crystals) turn the helm BAD although the helm itself is inside the range: chin 3.0 / neck 1.26 with our
  body, 10.5 / 0.73 with the donor body (study/q4.py, calls osrskit.gear.fit). The check does not say this; I measured it myself.
- `gear board --spot dungeon` stands the figures among posts and a wall: several views of ours and of the peers are hidden
  behind them (rounds/r11p.png). `help` calls every spot "open ground". Used arena, grass and snow instead.
- The times written above for 00:55-02:05 were my estimates, not clock readings (the clock said 00:59 at round 8). The order is right.
- `gear motion` films only the walk and the sword slash by default, never the run (824) or the 2h slash (7045); gear.md step 6 does
  not say so. Passing exactly two sequences films both (read in gear.py motion()). Did that for the run.
- Only the default views show the wearer's left side and back (`side`, `rear34`). The other side (sideb, rear34b, front34b) is not
  in `gear board` and there is no `--views` there; to see a one-sided design from both sides I called osrskit.gear.board(views=...)
  from a script (study/q10.py). For an asymmetric set this is not optional.

## Also found (collected)
- `gear motion` uses asset.json "anims" only when the asset itself has a weapon piece (read in gear.py). For armour the key does
  nothing; the help's example does not say so. (This corrects the 01:50 line above.)
- gear.md "Body, legs, helm: d.save_inventory(path) lays ours the way the donor's own inventory model lies": for a lopsided helm it
  laid it so that the icon showed no face, and the legs came out as a diagonal sleeve. Nothing says what to do then. Saved the worn
  mesh centred on the origin as the inventory model and chose angles (xan about 40 to 100) myself. `gear turns` only offers weapon
  angles (xan 400 to 624) from the command line, and renders blank cells when the model is not centred; called osrskit.gear.turns
  with other angles from a script.
- gear.md says nothing about capes. A melee set's back is usually under one; a second asset.json with "wear": {"cape": id} shows it.
- `d.mark` is expensive: one outline can add 150 to 300 faces, and that decides what a set can afford. `d.hem` on Justiciar's skirt
  painted nothing and said nothing (no lined cloth there, I assume).
- `gear check` cannot be told that a part is meant to cross another (grown crystals) or is an open sheet, so those lines stay BAD
  and have to be argued in the notes.
- The scratch folder reached 3 GB at one point (START.md says about 1 GB).
- One command of mine (a wildcard removal of my own old pictures) was refused by the harness's safety check. Not needed: the renders
  overwrite the same names.

## What helped
- The donor route: fit, female mesh, labels and motion came for nothing; I never had to fix a tear in the walk.
- Blockouts first: two bad crystal forms (pipes, crates) were thrown out in minutes.
- Boards with real peers and the play-size sheet; `gear check`'s helm table against named good helms.
- gear.md's lines: backs need paler paint and pale edges; accent at the eyes repeated once (that became the breast stone);
  one thing uneven (ranged section) suited a plate set too.
- `export` as a last limits test.

## Missing or wrong, in short
No board of the other side; no run film by default; helm check polluted by body parts; icon route fails for lopsided pieces; board
crashes on missing inventory files; nothing on capes, on asymmetric designs, or on what face budget paint cuts may cost; the worked
example shows only one donor pairing (Justiciar), which pulls a new maker to the same one.
