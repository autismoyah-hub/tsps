# From a sculpt to a game model

`craft/boss.md`, `craft/creature.md` and `craft/motion.md` all apply. This chapter is the other way to get the body: concept picture, detailed sculpt, reduced to a game model, thin parts made again by hand, joints, clips. **Order:** decide which of the two ways below; concept picture; sculpt; look at it from every side and restand it; `shape.py` (reduce); `build.py` (thin parts by hand); joints and clips; look. Worked example with every file: `examples/pelagios` (`concept.jpg`, `raw.glb`, `shape.py`, `build.py`, `clips.py`).

**Use it for a boss or a rich, organic, layered creature.** It gave the owner's gold standard (Kairos, December) and ten of fourteen "Strong" that month. For a plain animal, a small creature, a figure or armour, the hand-built skin is cleaner. You need a sculpt: a `.glb` with a colour texture, from image-to-3D or from a sculpting program. No image maker and no sculpt at hand? Then build by hand.

> **26 December 2026:** a sculpt made from a painting in flat facets survives even the plainest reduction (`archaeology/W11-construction/facet`), and looks like a body two minutes after the painting. Judged side by side it still lost to a body built by hand from the same painting 6 of 6, and those who were told to mend it built it anew (`craft/sheet.md`, the top). For an ordinary creature build from the painting; the building takes 10 to 24 minutes.

## Two ways to use a sculpt

- **It becomes the mesh** when the creature is mostly bare flesh or thick plates grown into it (Pelagios). Sections 2 to 5.
- **It is a measured drawing** when it is armoured, thin, robed or winged (`examples/rimeglass`: read `measure.py`, `body.py`, `wing.py`). There is no body under the armour of a sculpt: lift the armour off and the reducer returns cushions. Draw the body by hand as in `craft/creature.md`, with sections taken from the sculpt: `S.section((60, 200, -10), 'up', 8, reach=45)` returns the outline of the thigh there as eight points for `s.pts`. Where cloak, chain and body overlap a section cuts all three: keep them apart with `where=`, or take only widths and heights from it. Trace armour and wings the same way.

**Judge it as a drawing first.** `S.view('x.png')` draws it solid from four sides; `box=(-60, 60, 560, 680)` looks at the head; `clay=True` shows form without colour. Then fix what no reduction can: **how it stands and its proportions.** Sculpts stand like dolls: straight legs, arms at 45 degrees, wings a flat board, head and hands too small to read. No real boss stands straight: knees bent, head in front of the chest, one foot ahead. `S.restand(R, limbs, {'hip': (-12,0,0), 'tL': (34,0,0), 'head.scale': (1.35,1.35,1.35), ...})` gives the dense sculpt a new stance and size of parts (joints and limbs as for `bind`; give wings joints of their own) and returns where the joints went. Block it out in two or three stances and compare on the board before you go on.

## 1. The concept picture

It decides more than anything later. One creature on a white ground, front three-quarter, whole body, **limbs apart from the body and from each other** (what touches in the picture is fused in the sculpt), both feet or all four seen, mouth open if it will bite. Thick simple forms, four or five materials in big separate fields, no thin cloth, hair or chains, no cast shadow, no text. Attach pictures of three real peers from `study`. Make several and choose by the black shape and the one odd idea, as in METHOD step 3. If an arm or weapon has to be thin, leave it out of the picture and make it by hand.

`kit/extra/sculpt_from_picture.py concept.jpg raw.glb --send` makes the sculpt (about a minute, free daily quota). It sends the picture to an outside service: ask the owner first. Look at the sculpt from every side before going on. A wrong back or a melted hand is cured by another picture or seed, not by work.

## 2. shape.py: sculpt to low model (two minutes, run seldom)

```python
S = Sculpt('raw.glb', 560)          # height in units. Finds the outside, throws the inner walls away
S.drop(coral | teeth | lamps, 2)    # masks over faces, made from colour and place
S.materials({...})                  # 4 to 6 materials: seed colours read off the sculpt, a ramp of 2 to 4 game colours each
S.reduce(4500, weight=...)          # 2 to 3 times as fine at the head, a little finer at hands
S.cull(); S.save('low.pkl')         # 40% of the faces of Pelagios could not be seen from anywhere
```

- **Lift the thin parts out first.** Teeth, spikes, claws, coral, antenna bulbs, eyes come out of a reducer as rags. `S.groups(mask)` prints where each patch is, its root and its tip: write those numbers down, `drop` the patch, and make it again by hand in step 3. This was the largest single gain in the example.
- **`S.planes(28)` after `cull`** (or on the loaded `low.pkl`, as the example does) draws neighbouring facets into common planes and keeps the sharp edges. On Pelagios the back plates and thighs became decided planes and the face kept its lines. Compare with `board X --versus OLD` and lower the angle if a feature went soft.
- **Materials by seed colour and by place.** Read true colours from `S.rgb` (the texture is much darker than the concept). `where` keeps a material in its region: no shell on the face, no mouth red outside the mouth. `S.look('x.png')` draws the result without the game. Every material's share is printed: a wrong one shows as a wrong share.
- **Ramp.** Game colours, not the picture's: hide at saturation 2 to 4 and lightness 9 to 24, pale plates 33 to 64, accents saturation 6. A hide at saturation 4 and lightness 29 looked like a toy; at 3 and 24 it looked like Jagex.
- **Count.** Real raid bosses have 1,500 to 3,900 faces, 2,600 in the middle (`craft/boss.md`); a reduced sculpt wants the upper end. Of 3,700, 2,700 for the reduced body and 1,000 for the hand-made parts is a good split. Because `cull` removes 35 to 45%, ask `reduce` for about 1.7 times what you want to keep. Look at the board, then change the number; more faces is not better.

## 3. build.py: thin parts by hand

All in the same author space, in a `Skin` that `S.finish(R, s)` welds in.

- `s.teeth(gum line, direction, sizes, colour)`: unequal sizes, two fangs a row, upper row on `head`, lower on `jaw`. Also spikes and claws, one at a time.
- `s.bar(points, width, colours)`: coral, branches, antennae, bone. One stem and four or five unequal branches. `s.cup(place, direction, radius, height, colours, inside)`: barnacle, crater, socket. `S.at(point, facing)` gives a place on the skin and its direction to seat things on.
- **Eyes** as two bright faces on a slanted almond standing 2 or 3 units proud, with the skin round them painted the darkest tone (`S.pick`, then `S.tone[i] = 0`). Then `osrs.py close`: the face is what the owner sees first.
- Label each part with the joint it sits on: `S.joint` of the nearest vertex (see `follow` in the example).
- Paint what the reducer lost, by place: the ribs of the fin are bands of tone across it.

## 4. Joints

`S.bind(R, limbs)`: a limb is a line from joint to joint and a thickness; each vertex goes to the limb it is nearest to, measured in thicknesses. Put the pivots inside the flesh, at half the thickness. Then `osrs.py joints`. A blot of chest that goes with the arm: make the arm thinner or give the chest a second line. **Use a weighted skin** (`R.soften(m, 3)`, `R.write('clips', weighted=True)`): a sculpt has no rings at the bends, and one joint a vertex tears it.

## 5. Look, as always

`board`, `board --views other`, `close`, `reel`, `walk`, `check`. In `check` a sculpt always shows open edges and crossings at rest (plates over skin); what matters is that they do not grow in motion and that nothing can be seen through.

## What is still worse than a real one (Pelagios)

- `planes` helps the big plates; shoulder and forearm plates are still more triangles than Jagex would draw.
- The hide is nearly one colour from behind; a real boss has a second shape or mark there.
- Judges found him 9 of 16, a body that carries its idea (cream plates, coral hands set on); as a clam with another body, 3 of 7 and 0 of 3 (`trials/2026-12-22-four-bosses-again/pelagios`). Choose a concept in which the strange thing IS the body.
- Only the owner can say whether the whole is good.
