# The seventh round: cloth (24 December, 14:27 to 15:30)

Base: the live tree at 5d63c9ee9. 20 judges used (12 Opus, 8 Fable), no game window, nothing written outside this folder.

## What was asked, what came of it

1. **FACING. The capelet was never inside out.** I built his rounds 2, 4, 5 and 9 again: given either way round, the faces that came out are the same to the last corner, 98 to 100 of 100 parts of the area outward, because `finish` turns every connected piece outward by its bulge. What he saw (an icon without a capelet) was point 4, the priorities. The real gap was a page that did not say so, and he turned his faces for 12 minutes for nothing. Mended: the page says it in its first line; and where the bulge IS wrong (an open sheet that curls away from the body: a flared cape, a collar) `d.add` now asks the bare body under it, turns the sheet and says so. Two-sided sheets and closed pieces are left alone. Eight gear pieces from the record built with the old and new kit: every worn model the same byte for byte.
2. **CLOTH.** Thirteen robes measured (not ten), 152 hats and hoods. The find: **real robes have no lining, they are shut below** with a lid and two holes for the ankles. That is why they never poke through in TSPS. `gear.skirt(rows, paint)` makes such a skin, `d.add(.., like='skirt' | 'capelet' | 'hood' | ITEM)` lends the labels (his trick; it holds: 1 to 4 units off on the average with Virtus). `d.mark` says when it splinters. `craft/robe.md` (new), `examples/gear-robe` (new, 40 lines, 5 seconds).
3. **HATS.** Clearing a donor hat that hides the head says so; `gear check` calls it BAD when a piece hides the head and brings no face; it holds a hat against eight hats, a hood against seven, a helm against the five ("fit" in asset.json overrules). His hat: eleven BAD lines (man and woman together) became three (too much air under the crown).
4. **ICONS.** `save_inventory` puts all on one priority when something of ours stands at 10 or 11. `--as icon --part body` takes the bodies out of the documented form. A set with a weapon is shown without it for `--as worn`; staves stand among staves, robes among robes (`"style": "magic"`, new company "magic": nine sets; the two that judges picked half the time, Elder chaos and Bloodbark, are left out so that ours does not look good by them). `gear icon --fit`: 3:47 to 0:47, the same numbers.
5. **SITTING:** 4103, 4111 (with throne), 10061, 645, 866, seen on ours beside Infinity. One line in robe.md.
6. **`calls`:** `Model.load(..)` as it is called, the donor's arrays, `s.v tri quad sheet`, `skirt`; 50 KB in START and in `help`, and a test that fails when the number is wrong again.
7. **The second robe**, `trials/2026-12-24-fresh-mage/robe2`: poking faces after export 30 and 32 to 11 and 6; moves like Virtus's. **But found 8 of 16 where his was 2 of 16.** I expected 2 to 5 and was wrong. All in its notes.md, against and for.

## Not mended, and why

- **Whether his set or mine is the better one is open.** Judges were used up (16 on mine, 4 on his own sheets again: 1 of 4). To try: a quiet hem in one tone, and `body.move` the sleeve's top down under the collar (it cured the same flecks in the example). Then his collar, which Opus named every time, is the thing to work on, not the robe.
- A flat open sheet on a CREATURE still has no bulge, and `finish` guesses. The page says "sheet"; `faults` does not name it.
- No company for bows and crossbows in `--as held`.
- `gear check` still prints "open rims: a hole, unless you added open sheets" for a capelet: it cannot tell a rim from a hole.
- The hood recipe is measured but no hood was built.
- The chapters grew by some 300 words (49,581 to 49,888): robe.md is 826, gear.md lost 565.

## Numbers

Tests: 194 OK, 2 skipped (176 before), run twice, the second time on the state of the patch. The patch (53 files) laid on copies of the live files of 15:20 (HEAD 38bce20bb, none of them moved) gives this tree file for file. Memory never under 15 GB free.
