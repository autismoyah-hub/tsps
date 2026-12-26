# From a sheet to a body

A sheet is one body drawn from several sides, all in one stance. Five makers built one creature from such a sheet by five ways (`Skin` by hand, the same fused, clay, `pull`, Blender), in half an hour to an hour: all came near, the outlines sharing .89 to .92 with the real one from the sides they were shown and .89 to .90 from sides they were not. So do not spend your hour on choosing a way. Spend it on reading. (A sixth, with this page and an exact sheet of another beast: .97 from sides not shown, in 29 minutes; one without the page .96 in 37.)

## How a design BEGINS, before there is a sheet
**From one good picture, by two makers who do not see each other, and the better body is taken.** Tried on three designs of our own (a troll with turf and a sheep on his back, a pelican with somebody in its bill, a creature under a bell) with 24 bodies, 120 answers of two bodies side by side (`archaeology/W11-construction/origin`; the judges found a spoilt copy 12 times of 12):

| The maker had | Won against the single picture | Minutes | |
| --- | --- | --- | --- |
| the single picture | | 17 | back, underside, far side are the maker's own |
| and four more pictures by the picture tool | 15 of 24 | 15 | they contradict each other (feet above the fists, the rim at two heights, the sheep from the side in every one) |
| and a sculpt, drawn from many sides, to measure on | 14 of 24 | 15 | cannot contradict itself; brings its own faults (a closed floor under the bell, a slit for an eye, feet in the air) |
| that sculpt reduced by a machine, to be mended | (9 of 24 against the sculpt as a measure, 10 of 24 against the four pictures) | 12 | |

- **None is told apart from the next.** Two makers with the SAME picture lay further apart than any two ways: one pelican won 7 of 8, its twin 0 of 8. So a second maker buys more than a second drawing: `osrs.py pair A B OUT --same`.
- **Four pictures only where the one hides most of the body.** On the troll (all back and turf) both makers with four pictures won 11 of 12, both with one picture lost (0 and 2 of 8). On pelican and bell nothing of the kind. *Against:* one design.
- **A sculpt is a ruler, no body.** Bare and reduced it lost 6 of 6; six makers told to mend it kept 0 to 21 % of its faces (hands, feet, forearms) and drew the rest anew, in more pieces than anybody else. What touches in the painting is one skin in it and smears when it bends; painted once more in an open stance it bends, and both makers threw nearly all of it away all the same.
- **The picture is right about face, eye and paint; the sculpt about depth, back and where the feet stand.** Write down each place where you overrule one by the other.
- **One picture stands in perspective:** nothing read off it straight on is true. Nearly every maker who had only it wrote a camera first, from places it shows on both sides (fists, eyes, elbows, toes), and then a pixel and one known number gave the other two. `kit/extra/one_picture.py` does it (`fit`, `at`, `over`, `turn`): on invented cases 2 to 3 units off with marks 1.5 pixels wrong. *Against:* tried on one painting by rough marks, six degrees off; a painting is not quite symmetrical, so mark five pairs and more and look which one it throws out.

## A good sheet
Front, side, back and three quarters, all in the same stance, on one plain ground no paint of the body comes near, standing clear of each other, each as tall as the next, seen straight on and not from above. Flat facets, few paints. The arms away from the body: what covers and what is covered cannot both be read. For what the views hide, ask for one more view, not for a prettier one. `osrs.py sheet make ID OUT.png` draws such a sheet of any body of the game: look at one before you order or draw yours.

## Read first, build second
1. `osrs.py sheet read PICTURE OUT --views 4 --high H`. Settle H first (a player is about 190); everything hangs on it.
2. Look at `all.png` and follow the lines from view to view: feet, knee, hip, belt, hand, shoulder, chin, crown, tail. Write each down as (x, up, back): x and up from the front, back and up from the side. **That table is the work.**
3. Read what it says about views that disagree. Drawn sheets do: on one the tail hung lower from behind than from the side, and the arms reached forward in the side view and not in the three quarters. Take front and side as the truth, use the three quarters to see which corner joins which, and write down what you overruled. The program compares outlines: it cannot see a contradiction inside one, or an arm that could stand either way.
4. Then the near crops, and `--part side:-40,200,60,330` for head, hand and foot: in one maker's script hands and head were half of all lines. Read corners, not curves: a point where the outline breaks, a point where two planes meet.
5. What two views show, the third gives. A corner seen in the side view and in the three quarters has its x from them: x = (across in the three quarters - back * sin t) / cos t, with t the turn `read` found (35 degrees: sin .574, cos .819; 0 as in the grids, so check it on one corner you know). That is how you get at everything the front view hides behind the head.
6. The paints: hue and saturation come out right; the lightness lies somewhere between a lit and a shaded facet. Take the middle tone, draw, compare, and correct once.

## Build in this order
Trunk, legs, arms, neck and head as plain blocks with a ring at every joint; `sheet beside`; put right what is more than a few units off; only then hands, feet, face, horns, fur; paint last. Compare after every part, not at the end. The outline comes right first and then stands still; from there on go by `inside` and the lowest row of the picture: they show the wrong planes, the wrong cut of a quad and the wrong paint. If the sheet is exact (drawn from a mesh), move corners by one unit, turn cuts and change paints by a small search against the picture: both who tried did, and it was worth its five to fifteen minutes. If it was drawn by hand, stop where its views disagree.

**`osrskit.pull`** when the body is one skin and you are reading places off a picture: it stays closed, a joint is a fold, every number is a place on the sheet. **`osrskit.sculpt.Skin`** when limbs are regular or taken from its stock (`leg`, `blade`, `mass`), or many loose plates make the body. If the sheet shows every facet, a third way was quickest: name the corners, list the faces between them, mirror, `finish`. Two classes, one name: import one. All calls: `osrs.py calls skin`.
```python
from osrskit.pull import Skin, ring
from osrskit.colour import hsl
HIDE, HORN = hsl(5, 4, 40), hsl(9, 2, 80)
s = Skin([(0, 60, -20), (18, 60, -16), (22, 60, 8), (0, 60, 18)], [(0, 130, -16), (26, 130, -12), (24, 130, 10), (0, 130, 14)], paint=HIDE, joint='hips')   # half a trunk, x >= 0
s.split(s.at((12, 60, 0), (0, -1, 0)), (8, 60, -18), (8, 60, 14))                                                  # a leg needs a face beside the middle line
s.limb(s.at((16, 60, 0), (0, -1, 0)), [(ring((18, 34, -8), 9, 10, 5), dict(joint='shin')), (ring((18, 0, -4), 8, 14, 5), dict(joint='foot'))])
h = s.pull(s.at((10, 130, 0), (0, 1, 0)), to=[(0, 150, -34), (12, 150, -30), (12, 150, -4), (0, 150, 0)], joint='head', name='neck')
h = s.pull(h, to=[(0, 176, -38), (9, 176, -32), (9, 176, -8), (0, 176, -4)], name='skull')
s.tip(s['skull.1'], (26, 190, -16), paint=HORN); s.mirror(); print(s.through()); s.save('model.bin', ['hips', 'shin', 'foot', 'head'])
```

## Where all have stumbled
- `at(place)` takes the nearest face, not the one you mean. Name what you pull (`name='jaw'`) and call its walls `jaw.0`, `jaw.end`.
- One skin can pass through itself and stay closed: ask `through()` after every limb, tuft and wing.
- A mouth: pull upper and lower jaw as two, or sink the hollow, BEFORE you round the head. A program that fuses pieces sews it shut.
- Pieces grafted on leave slivers. Fuse closed pieces before a graft, never both; better, pull them out of the skin.
- Loose single faces (teeth, blades) are seen from one side only, and `finish` turns them by chance: look at each from the side it is to be seen from. A face whose corners fall together is dropped without a word.
- Toes and fingers: which tip stands how far forward cannot be told from one view. Hold front, side and three quarters together, tip by tip; it is the slowest part of the reading.
- Tidying and clay melt what is small: fingers become wedges, teeth go. Make claws, teeth and ear tips last, and look at them after every pass over the whole skin.
- How a four-cornered face is cut decides between a plane and a shard: `fold` in `pull`.
- Fur and feathers sink into the skin beneath: stand them off it.
- Both halves alike is a tell: the real ones are not. After `mirror()` move a few points of one side.
- Every face marked flat gives a body away at once, however near its form (8 of 8 judges, 4 of 8 with the mark off; another such body beside the real one 12 of 12). `check` says so.
- Small bright things on a belt turn to clutter at the size one plays at. Look there before you spend an hour on them.

## What a sheet cannot tell
**Before you hand over, look where the sheet does not:** `osrs.py sheet make model.bin above.png --tilt 40`, and `--tilt -40` for below. Every leg, toe and finger must stand free there as it does on a real one. The sixth maker's beast shared .97 of the outline and was still picked out as the copy by 12 of 12 judges of one kind: skin was stretched between its feet and the belly, in a place where all four views were silent. He had written "what lies behind the feet: decided without the drawing" and not looked. If you order the sheet, ask for one view from above.

Nor does it tell the inside of the mouth, the armpit, what lies behind the arm, and how the body moves: whether the stance is the one the clips begin from, and where the skin must give. Decide these yourself, plainly, and say that you did. Then `craft/creature.md` for the skeleton and `craft/motion.md`. That a body lies well over its sheet says it is a good COPY of the sheet; whether it passes among the game's is another question: `craft/blind.md`.
