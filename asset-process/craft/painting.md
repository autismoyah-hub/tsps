# Begin with one painting

**The largest gain of the whole work, and the simplest** (26 December 2026, `archaeology/W11-CONSTRUCTION.md` 9, 13, 15, 20, 22): somebody thinks, a picture tool paints ONE clear picture in flat facets, and a maker builds that. Twenty-six bodies of three creatures and ten things for one island stood so, 3 to 24 minutes each, true to the painting; from words alone the same kit took 8 to 14 rounds and more. What was tried beside it bought nothing sure: four views instead of one, a sculpt to measure on, a sculpt reduced by a machine (it lost to the hand 6 of 6 and 98 of 115).

No picture tool? Draw three blockouts (METHOD step 3) and choose; the rest of this page holds all the same.

**Bodies, things, people: yes. A whole PLACE: no,** it is laid by `craft/laying.md`; a painting of it did harm 91 times of 96 (it is good for the idea and for the drawings of its single things).

## 1. Think, before anybody paints

- **For one area, twenty places in a line each, choose one. For one creature or thing, twenty scenes in a line each, choose one.** That is what made the difference among four ways of beginning, not the prompt.
- **Quiet or a scene: decide which this is.** Judges believed plain animals 47 of 100, the same with a quiet change in their OWN hide, horn, foot and outline 48, with a second bright stuff laid on (honeycomb, pearls) 16. Wanted were scenes and never once a real creature. So an area gets about four quiet ones and one with a scene (`trials/2026-12-26-holdfast`).
- **One cause for the whole area, and ask of each thing: what did it DO to this one?** An island where the west wind never stops: the porcupine's quills lie combed flat, the goose has no wings and huge feet, the alpaca wears all its wool in front, the house is a wedge of turf, the table has a rim. Say what the cause did, never what style it has.
- **Few things on it.** When Jagex draws a creature of the later game anew for Old School about half of what it wears goes, and at most one loud colour stays. About eight tones carry a body; ours had twenty-four.
- One oddity, no second. If it needs a story to be understood, it is not in the picture.

## 2. The words

What it is, how large, how it stands; then part by part what its form is and which plain paint it has ("dark umber hide, slate-brown quills, dull bone at the tips only"); then what it is NOT ("no cloth, no hood, no cape"), for the tool adds. Sizes as comparisons ("a body's length past the tail"). Six to eight dull paints in big fields.

**The tool paints your comparison, not your meaning** (two newcomers' diaries): "long shallow trough, square ends" for a boat came out as a sink on table legs; "legs as long as a heron's" as a pig in boots. Say the OUTLINE from the side ("a boat's hull, pointed in front, cut off behind"), sizes as shares of the whole ("the legs are half of its height"), and what it must not look like. When two paintings are each half right, do not ask for a third that is both: build from the one with the right outline and take head, paint or planes from the other.

## 3. The painting

    python kit/extra/paint.py thing    WORDS.txt OUT.png -i GUIDE.png        one view, three quarters, from a little above
    python kit/extra/paint.py creature SHEET-WORDS.txt SHEET.png -i GUIDE.png        four sides in a row, to choose by; then cut out the three-quarter view and
    python kit/extra/paint.py again    WORDS.txt ONE.png -i GUIDE.png -i VIEW.png    have it painted once more, large and sharp

GUIDE.png is a sheet of four to seven PLAIN real pieces: it sets how plain, not what. The texts are in `kit/extra/paint/`; what they insist on, and why: **large flat facets, each one tone** (a maker can read corners and planes off them), nothing thinner than a tenth of the whole, no ropes, twigs, patterns, parts that are not joined standing apart, no ground, no shadow, grey behind. A weapon flat from the side with its shaft upright, a hood as if worn, a person on the player's stance.

Look at it before it goes to a maker: could you describe it in five words tomorrow? Is there one thing on it you would take away? Take it away and paint again; it costs a minute.

## 4. The building

- **Two makers who do not see each other, and the better one is taken.** Two with the same picture lay further apart than any two methods (7 of 8 against 0 of 8). `osrs.py pair A B OUT --same` when your eye is not sure.
- Creature or person: `craft/sheet.md`. The painting stands in perspective; `kit/extra/one_picture.py` finds the camera and then a pixel and one known number give the other two. Thing: `craft/object.md` with `Mass` and `Piece`; tell the maker what is level and the sizes in units, for a level beam rises in the picture. Worn and held things: `craft/gear.md`.
- **The picture is right about face, eye, paint and outline; back, underside and far side are the maker's own,** plainly.
- **Paints: read them off, then a shade duller** for what stands on real ground.
- **Look from above and below** before handing over: skin stretched between feet and belly gave an otherwise perfect body away.
- Keep the planes: smooth light melts laid stones into dough. `m.crisp()` gives each plane corners of its own (not on worn things: there flat faces), smooth ones on turf and cloth.

**What came of it:** an island where the west wind never stops, ten things and five creatures, each with its painting and its build script: `trials/2026-12-26-holdfast`.

*Against all this:* the judges are AI models and see mess rather than the hand of the game; makers and judges are one kind of model; the owner has not said a word on any of these pieces yet.
