# What was wrong, unclear or missing in the process (v10)

## Blind test (craft/blind.md, osrs.py lineup)
1. **Some real creatures are decoys and shield ours.** Over the first 217 sheets the Warped Tortoise (12490), Shaikahan (4708), Cave crawler (406), Mammoth (6604), Hopeless creature (1072) and Brawler (1734) were picked 40 to 80% of the time they appeared. Ours was caught 91 of 177 on sheets without one, 28 of 93 with one. A count from sheets with decoys flatters. (The six were named after the counting, and a sheet where the decoy is picked cannot be a catch, so the gap is partly by construction; the later strict sheets were dealt without them beforehand.) Safe the other way, picked 0 to 1 time in 11 to 31: 16233, 1362, 1042, 143, 4821, 13029, 9294, 8614. The kit should leave the six out and print each real one's own rate. The counts in blind.md may be off for this reason.
2. **Six sheets are too few.** The same blockout got 1 of 6, then 4 of 6. Eight to ten strict sheets a stage; under that, only 0 or all of them says anything.
3. **`lineup` cannot test a blockout:** it needs idle and walk clips, and the real ones are never bared. bare.py and sheets.py here do it; worth taking into the kit.
4. **Bare means the same for both sides:** first idle key, at most 520 faces (codec/seamqem), three main paints, light 15/15, no disc, no more than 250 high. Models of loose thin pieces do not survive the reducer (Wickstalker's lanterns hung in the air): not a fair test for those.
5. **'arena' is not neutral** for anything over 300 high: a pillar shows behind it, and a judge said so. 'sand' slopes and swallows feet.
6. **The play row is at one scale:** a creature bigger than its fellows is found by size. Set `scale` before testing.
7. **The kit names no way to test memory.** Twelve creatures at play size, all equally big, "which four would you still describe in a week, five words each". Five sheets were enough: the winner was first in every one.
8. Judges say how many they recognise: with 3 known they caught ours no more often (9 of 25) than with none (34 of 75), counted over the first 217 sheets.
9. "Stiff body" is said of every walk. Measured (trunk.py): the upper body of 16 real ones moves 0.02 to 0.36 of its height, middle 0.08; ours 0.10. Do not act on it. A reason that names a PLACE ("hind knee turns inside out", "cracks at the feet", "lumpy lip") was true each time I looked; a reason that names a manner was mostly not.

## Making (creature.md, sculpt, rig)
10. **`gait` has one `lead` for all legs.** A squat animal needs the hind feet further back than the fore feet, or the thigh folds into the shin. Moving the rest point does nothing, it cancels. Wanted: a lead a leg.
11. **`check` counts folded faces but not where.** The knee stood in "folded_over 27" and I passed over it. Print the joint.
12. **Small steps between tones** (4 to 7) is in the chapter and `table` does not show it; mine was 12 and it was seen.
13. **`median_edge` in `table`** (mine 34, peers 13 to 19) is the best single number for "hard patchy facets". smooth.py halves long edges along the curve of the skin without T-joints. Good on back, belly and legs. On the lip, already dense and shaped by hand, it made lumps: caught 4 of 6 where it had been 1 of 8. I had liked it better.
14. `s.graft` cannot weld toes that only just meet a foot. A foot drawn on from the leg's own last ring is welded by construction (`foot` in body.py). Its top must not be stretched over a star-shaped outline: faces turn away and the ground shows through.
15. `s.grain` on a plain hide read as "patchy": the chapter does say a plain animal has none.
16. A mouth as the whole body: two hinges a jaw, half the turn in the brow, half in the lip (`mouth` in motion.py). No example has an opening mouth of that size.
17. There is no strike helper for a bite; `lunge` with the mouth on top works.
18. The environment: numpy is not in the plain `python`; everything of one's own must go through `osrs.py run`. Said for `doctor`, not for scripts.

## How I would write the blockout step into METHOD.md, step 3
> Block out four to six ideas that differ in the BODY. Draw them with heavy, uneven masses, big hands and feet and a decided stance: a thin even one is caught for its drawing, not its idea. Ask first which one stays in the mind (`memory`, five sheets). Test the best two or three blind and bare (`lineup --bare`, ten sheets without decoys). **Caught half the time or more: draw it once more with more care, test again, and drop it if it is still over half: finishing will not save it. Under a third: go on, but it has only not failed.** Test again when it stands finished and when it walks, and after every finishing round: finishing loses what the blockout had more easily than it wins anything.
