# Creatures (and the body of any boss)

Read `METHOD.md` and `craft/ideas.md` first. Numbers are from real models unless said; "found 3 of 8" is explained in `START.md`. Lengths are game units: a player is about 190 high, a tile 128. Places are written (x, up, back): the head points toward minus back, plus x is the creature's own left. `s` is the skin you draw (`Skin` in `osrskit.sculpt`), `R` its skeleton (`Rig` in `osrskit.rig`), `m` the finished model.

## The order of work

1. **Idea or plain?** One strange thing in the body itself, or a plain animal, plain all through (METHOD step 1).
2. **Size, budget, skeleton** ("Decide first").
3. **One painting** (`craft/painting.md`), read with `osrs.py sheet read` (`craft/sheet.md`): sizes, places and paints in the game's own numbers. Without a picture tool two to four blockouts, chosen by black shape at play size: copy `examples/first-blockout` (a `build.py` of 30 lines and its `asset.json`) and change its numbers.
4. **The trunk** in cross-sections, with openings left for the legs. Then **legs** by name (`s.leg`), **neck, arms, tail** (`s.limb`), all out of the same skin. Look at the black outline from every side. From the front and from the play camera (`osrs.py board X` draws both) the face must show over or before the back.
5. **The idea as the body's own form**, still without paint detail.
6. **The head**, beside the peers' heads (`osrs.py close X`). It takes the most faces.
7. **Paint** in few big fields, borders on edges of the form; set `ambient` and `contrast` in `asset.json` before you judge any paint.
8. **`s.knit`**, then the stance (`R.bake`, `R.pins`), `s.finish`, and try `.even(3)`.
9. **Motion** (`craft/motion.md`), `osrs.py check X`, then each round against the one before: `osrs.py pair OLD NEW OUT` (`craft/blind.md`).

**Where a call is explained:** `osrs.py calls`, one page; `osrs.py calls leg` for all about `s.leg`. Colours are `hsl(hue 0 to 63, saturation 0 to 7, lightness 0 to 127)` from `osrskit.colour`; `study` prints a real animal's paints in the same three numbers. The fields of `asset.json` stand at the top of `kit/osrskit/asset.py`.

Worked examples: `examples/cairnback/build.py` (whole source of a four-legged beast: own skeleton, limbs, paint, a death that fades; its notes say what was wrong at first and why) and `examples/knellkeeper/build.py` (the idea as body; on two legs).

**From a newcomer's diary (26 December):** a paint that must end at one HEIGHT on all legs (a water line, a stocking) cannot be had from `s.leg`: give the leg's rings yourself, starting from the table in `kit/osrskit/legs.py`. Legs longer than the trunk is deep run into each other in a walk of ordinary stride: shorten the stride (44 cycles where the table says 60), set the feet wider, and accept that `check` still names some crossing faces.

## Decide first

- **Own skeleton or a real one?** An ordinary creature may use a real skeleton and its animations when a real animal of that build exists: put your skin's labels where the real one has them (`craft/motion.md`, "A new skin on a real skeleton"). A boss, or a build the game does not have, gets its own skeleton.
- **Budget by tiles**, in triangles (newer real models, 10th / middle / 90th in a hundred): 1 tile 340 / 1,010 / 1,660 (people are in that; small animals 260 to 720, about 15 joints, and most of what one sees is the head); 2 tiles 690 / 1,080 / 1,870; 3 tiles 790 / 1,830 / 4,150; 4 tiles 1,190 / 2,150 / 2,810; 5 tiles 1,420 / 3,130 / 4,210. The count does not decide quality. Stay near your peers.
- **Size.** Bosses: the table in `craft/boss.md`, "How tall". Set the size with the model, keep `scale` at 128 unless you have a reason.

## The trunk

Closed cross-sections (`Skin.cut`) along the body, joined by `between`, with openings left for the limbs (`skip`, `opening`) and limbs drawn out of them (`leg`, `limb`, `bridge`, `ring`, `tube`). The whole body is then one welded skin by construction. That is how the bodies that were liked were made.

1. **Rows of numbers you can read.** One line per section, points from ridge to keel, 6 to 8 points a side. Put sections where the form changes, not at even distances: neck root, front and back of the shoulder, the valley behind it, the barrel, the flank, front and back of the haunch, rump.
2. **Make it swell and pinch.** The shoulder is wider than the ribs behind it; the flank tucks up before the haunch; the neck enters lower and wider than you think. A body whose sections all have the same width is a barrel, and a barrel is what the disliked ones had. Valleys lie BETWEEN masses and never as grooves along a trim line. `osrs.py table X` shows `inward`: real animals 0.015 to 0.14, middle 0.064.
3. **It is not round.** A real plain trunk has as many corners as ours (11 against 12), but unequal ones: one is sharp (72 degrees in the middle animal, ours 49), usually the keel or the widest line, and its two longest sides take a fifth of the way round (ours 15%). A ridge, one long flat flank and a keel, not eight soft turns and a tub below. `s.mass(at, up, dip)` raises a muscle at shoulder or haunch without a line of paint (it took our capybara from 48 to 69 degrees). Measured only; no judge has been asked about it. In creases, size of the facets and share of one tone our plain trunks are as the real ones.
4. **Unequal parts.** Something leads (jaw, tusk, claw), something trails (tail), ground shows between the legs. Hip, stifle and hock at real heights: hold the side view against a peer.
5. **Legs start high.** The opening for a leg reaches up the flank, and its first ring is a big flattened oval lying on the body, so shoulder and thigh are masses of the trunk and not posts under it. That first ring must lie clear of the body: about as far out as the opening's outer edge and as low as its lower edge. Too high or too deep and its skin cuts back through the flank (`check` names the labels where faces cross).
6. **Break the lattice.** Sections and rings run right round the body, so a row the shoulder needs is cut through the ridge and the belly too. Give a mass its row only where it ends; let it die out in ONE vertex at both ends. When form and paint stand (before `grain`) call `s.knit(('body', 'leg'), 1.5)`: it takes out the points a flat flank does not need, both sides alike, and never at a joint or where the paint changes (so paint the hide in fields, not a tone a strip). It saves 5 to 13% of the faces at no loss to the eye: spend them on the head.
7. **Smooth shading everywhere** (the default). Flat only for ice, crystal and glow. Where planes look hard and patchy (`table`: `median_edge` well over the peers'), `s.halve(40, .7, spare=('eye', 'lip'))` turns them softly. Never a lip you shaped by hand: it got lumpy and was found more often; on the Toothwalker's big smooth body it read as lumpy too.
8. **Weld by position.** Same place, same vertex. Two points that must move apart must not share a place.
9. **Bake the stance.** Draw limbs straight, where numbers are easy, then `R.bake(s, IDLE)` before `R.pins(s)`: the idle stance becomes the resting shape. The game lights a creature once, at rest: one that rests as a doll and stands hunched, or lies all the time (Hasp's back half was black: `lying()` in `trials/2026-12-24-hasp/boss/build.py`), is lit wrongly in every clip.

## Legs: name the kind

`s.leg('hoof', (24,98,-55), (20,0,-58), start=s.opening(q, cuts, 2, 2), hind=False, thick=1.3, col=HIDE, back=SHADE, foot=HORN, labels=(thigh, shank, foot))`: where it leaves the belly, where it stands. Kinds: hoof, paw, claw, insect, bird; insect and claw need hip, KNEE, foot. `thick` 1 is a deer or a cat, 1.3 a donkey, 1.7 a capybara. On a skeleton of the game add `bends=(knee, ankle)`: the leg must bend where that skeleton does, or the hock tears open and `check` does not say so.

- **What it does, measured on 48 plain animals of one and two tiles:** 4 to 7 corners all the way up, the middle one 5.5 (ours before: 8). The two longest sides take four tenths of the round (ours three): ONE plane runs from joint to joint. Points stand in a ring at one height once in twelve (ours every second), because the kneecap stands higher than the hollow behind it. Knee, hock and fetlock are WIDER than the bone. Three or four tones on a whole leg (ours six). In cross-section: a diamond with a corner forward (cow, alpaca, goat, unicorn, fox), a square with a flat front (deer, antelope), five or six corners for a cat's arm, a triangle with its edge on top for scarab, mantis, roach and crow. (A hexagon as wide and deep as the diamond has half as much again inside, and the body looks stuffed.) In number of faces, and in how fore and hind legs differ, ours were right already.
- A leg made so has about 75 triangles. In a blockout of 300 use `s.limb` with four sides, and `s.leg` when you build.
- `osrs.py legs X` and `check` say when a leg is a pipe.
- **Do not expect it to hide a plain animal.** The same animals on the same sheets were found 7 of 16 with pipes for legs and 9 of 16 with these. Use the better leg because it is the real one.
- **A paw's sole lies forward under the leg,** never behind it, and carries toes or nails (hippo, bear) or two or three planes (cats): `s.leg('paw', ..., toes=(-14,0,14))`. "Slab feet" was said by eight judges, and was true.

## Arms, necks, tails, and legs no animal has: `limb`

`s.limb([((21,82,-28),12,18), ((22,58,-27),13,11,6), ((21,40,-28),8,8), ((21,12,-30),7,8)], col, ridge=(0,0,-1), sides=[6,6,4,4], stagger=False, start=opening)`: for each ring its place, half width as the FRONT sees it, half depth as the SIDE sees it, and where wanted the ledge (below). `col` as `f(segment, k)` gives the tones, k counted from the crest, mirrored on the other side.

Look before you build: `osrs.py mesh 410,140,14176 out.png --part arm`, and `osrs.py mesh YOURFOLDER,410 out.png --part arm` puts yours over a real one. (`craft/rebuild.png`: three real creatures rebuilt by us from pictures alone, beside the real ones.)

- **A limb is not a pipe.** Rings only where the form changes, never at even distances: root, thick of the muscle a third of the way down, above the joint, the joint, thick of the next part, wrist. Between them long planes.
- **On muscle a mass ends in a ledge:** the edge, and 5 to 12 units under it a second row drawn in and a step darker (deltoid, breast, ribs, thigh over the knee, fetlock). One step (8 to 11) darker is a form, near black is a pen line. Never all the way round a trunk, or it is a stack of hoops. A smooth, fat or furry body has hardly any.
- **One crest runs down the limb** (shin, outside of the forearm, back of the thigh), a lit and a shaded side, two or three tones 4 to 7 steps apart by side of it. Tones want straight rings (`stagger=False`): on staggered ones the border is a sawtooth.
- **Point every ring the same way along the limb** (`axis`), and lead the first segment straight out of its hole before it turns. A ring against the others twists the skin inside out: dark, hollow, pinched. `build` prints TWISTED, `check` names the part. With a slanted axis say `across`, or width and depth may change places.
- **A hand that holds something** stands upright at rest, about 45 degrees, fingers round the thing: flat, the thing hides it in every view. Look at it from the front. Fingers: end the hand in a row of quads and draw a finger from each, four-sided, thinner at the tip.

## One skin

68 of 110 recent real creatures are ONE piece, nine in ten have 15 or fewer: horns, ears, fingers, spikes, tentacles, even a nose ring are drawn out of the body. Ours had 6 to 90% of their faces in loose pieces, and "stuck on" is what is said of them.

- `s.hole(place, size)` opens the skin and gives the loop for a horn or ear; `s.spike(edge, tip)` pulls a point out (mane, spur, ragged hem); `s.slit(a, b, width, colour)` cuts a wound or a mouth line in. A `decal` on a swelling body sinks in and breaks up; on a big hard form use `s.crack`.
- Or make them as pieces and weld them: `s.graft('horn', 'fin', ...)` as the last thing before `R.pins(s)`. Where `graft` cannot reach the skin, the root ring is wider than the body there: cut a `s.hole` and draw the limb out of it.
- Look at every graft from below and behind, on sand: toes grafted onto a small foot ate half of it, and two judges saw the gap before its maker did.
- A mane is the neck's own skin with a pointed lower row. Teeth, a weapon and what must fall off in a clip stay separate.

## The idea is the body's own form

The largest change measured here. Three creatures every judge had found (24 of 24) were made again so that the idea IS the body, and were found 4 of 22 (flattered: the maker had read the answers; two of them in fresh line-ups 1 and 0 of 8, real ones there 3 of 8).

- The pine cone's scales became lips of the bear's own skin that run out into its fur; the bell became the keeper's trunk and his fist the clapper; the antlers burn at their ends instead of carrying lanterns. Two big fields of colour, no trim, no extras (`trials/2026-12-22-four-again/PIC-*.png`).
- **Taking things away is not enough:** bared, they lost the idea and were found all the same (a plain bell, an all-brown beast). What helped was a second big field that ends on an edge of the form.
- The fourth, a winged ice king, stayed a man with wings hung on him and was found every time.
- **Let it DO something with what it is,** in one move. Of the two that hold only the bell-man is remembered: he rings himself, a hand over his ear (`examples/knellkeeper/PIC2-toll.png`).
- **A thing carried on the back** (cairn, lanterns, bell) is named by judges more than anything else; taken off, two of four were found half as often. Against it: the Weeping Seam carries a hut and passes, the old Conehide carried nothing and was found.

## A plain animal is plain on its body, not in its face

Measured on 21 plain four-legged animals of one and two tiles (`osrs.py legs X` prints it for yours): the head is 9% of the skin and has **25% of the faces** (15 to 30), a net **3.9 times finer** than the trunk's (2.4 to 5.2) and **9 tones** (the newest: 7 to 16), while the trunk may be one paint from neck to tail (deer 96%, camel 100%). Ours had 14%, four or five tones, an eye laid on as a black square. Against it: a donkey with such a head was found as often as before (3 of 7, before 3 of 8).

- **There on every one:** a brow that stands over the eye (the ridge point 3 to 5 units further out than the point under it), the eye set IN, in dark lids; a cheek with its own edge; a mouth that is open as form, with a lower jaw of its own and a dark inside; a lip a step lighter; nostrils cut dark on the side of the nose; an ear with an inside of another tone.
- **A bird's folded wing** the same: shoulder, coverts, and long feathers one over the other with their edges showing. One flat plate was named by all 6 who found our crane; three layers were still found 7 of 12, twice for faults that were there (a dark line round the wing, slits where it cut the back).
- Plain animals of ours are still found more often than those with an idea. Mend the PLACE a judge names, and ask in plain company (`craft/blind.md`).

## Head, eye, mouth

`osrs.py close X` puts the head beside the peers' heads at the same enlargement. Do this in the round the head is made. (If it looks at the wrong place, say where the head is in asset.json: `"head": [x, up, back]`.) A creature with a character of its own spends about 16% of the faces on the 8% of the surface that is head; a small plain one 25%.

- **Decided planes:** sections at the poll, brow, eye, muzzle and nose; brow, cheek, bridge, lip. A smooth ball with a good eye still loses. End a muzzle in planes round one middle point; `cap` leaves a ladder of strips across the nose.
- **The brow is wider than the eye section below it,** so the eye sits in shade. A fish, frog or squid has no brow: a round lidless eye, big pupil, pale ring. The slanted wedge made a salmon a crocodile.
- **Choose the eye; do not draw the same one again.** Ours is always the same yellow slit, and the loudest spot four times as often as in the game (`craft/ideas.md`). Against it: loud eyes were not found more often, and the owner's favourite bosses have a face that is the brightest thing on them.
  - *Plain animal:* an almond that slants to the nose, dark, with a lit lid under it. A square hole was named by four judges of six.
  - *Beast or boss:* two or three faces of the head's own skin, a slanted wedge, one saturated colour (saturation 6 to 7, lightness 58 to 80) against the darkest tone of the head, under a brow. Open a gap below the brow, bridge it to a small ring set a little INTO the skull, close it with one bright and one dark triangle; keep the bridge in the head's own tone, or the eye wears a frame as big as the strip.
  - *Comic creature:* big round eyes; they are then the design. Never a ball stuck on.
- **Both eyes must show from the front and one from the front three-quarter at play size.** Look.
- **Mouth:** a dark strip along the muzzle, or a real opening with a dark inside. Teeth are pale open pyramids. Nostril: one or two dark faces. A mouth that opens is one skin with a lined inside, the hinge half in the brow and half in the lip (`trials/2026-12-22-boss-ac-windfall`, `trials/2026-12-22-creature-s-weirmaw`). `check` will say the skin opens; that BAD may stay.
- **Ear, horn:** drawn out of the skull through an opening, 4 to 6 sides, dark or pink inside, meeting the head at a clear angle.

## Coat: fur, mane, moss, feathers

**A real coat is a calm body with a ragged edge,** all of it smooth-shaded, in one hue. Sixteen measured (`trials/2026-12-23-heights/coats.txt`); look at `osrs.py mesh 1265,1262,5816,11778 out.png` and choose ONE of five ways:

| Coat | How | Real ones |
| --- | --- | --- |
| **long wool** | **a curtain, no ball:** falls straight from the edge of the back to the knees. Five tones, each 8 to 20 darker than the one above it, darkest under the hem. Three rows of locks, ONE face each, in the tone above them, unequal, some left out | shaggy sheep 2788, ram 1265 |
| short wool | two masses with a dip behind the withers; so pale (lightness 90 to 127) that its facets drown in the light, grey only below | sheep 2693, ram 1262, alpaca |
| skirt | one closed shell, dark, 4 steps between the tones; only its hem is cut into points | yak 5816 |
| mane | big smooth fields that end in a few points | Ba-Ba, Growler, gryphon's breast |
| fur | nothing but tones, chosen by part | wolf, goat, Callisto |

1. The body itself is the coat: the curtain, the mantle, the skirt is its own skin, never a thing hung over it.
2. Long wool: `s.shag(row, lengths, tone)`, once for each row and for the hem. **`examples/fleece/build.py` is the whole of it in 40 lines: take it.** A five-tile ram without it was "a featureless blob" smooth and "a decimated sculpt" faceted, four bodies long. *Against:* the example was held beside the real ram by eye only, no judge has seen it.
3. Other hems: `s.hem(path, fall, lengths, colours, lining)`, 5 to 9 points a side, unequal; single locks at throat, elbow, tail: `s.lock`. Closed tufts in rows read as leaves, shingles, thatch (`examples/wickstalker`: `as-made.png`; `board.png` has the hem).

## Layered parts: feathers, scales, plates, chains

- **A regular pattern reads as a machine's work** ("shingles", "too busy"). Few and large, in three sizes, longest at the trailing edge, unequal in width, depth and wear, a third to a half of the body bare. Jagex paints most feathers and draws only the outline ones: wing tips, tail, crest, ruff. A long feather takes its colour from what it grows out of and darkens to the tip; dark from the root it is a spike stuck on.
- **Scales, cones and studs that cover a back: one welded skin with a raised lip per cell,** not fifty closed pieces. Fifty pieces cut each other in a thousand places, and cuts flicker.
- `s.blade(root, tip, width, face, colour, edge)` is a feather, leaf, fin or scale: closed where both sides are seen, `close=False` for half the faces. `s.bar` is a cage bar, branch or bone; `s.cube`, `s.link` crystal and chain; `s.sheet` a flag or torn cloth seen from both sides, with `labels=` one that hangs over several joints (two faces laid back to back by hand lose one side, a third of a towel at a time: judges called it "slivers", "jagged shell", "clipping" for three rounds; `build` names it now); `s.decal` a mark on a FLAT skin. A layered wing: bone as a bar, then two or three rows of blades on the joints they follow.
- Crossings at rest are allowed where a piece is meant to sink in. What counts is how many MORE appear in motion: `check` calls that BAD and names the pairs. Look at each in the film; a hoof folded under a knee is no fault, a lantern swinging through a shoulder is. With many layers or see-through panes the number means nothing: step through the film.

## Paint

**Which paint, by the kind of body:**

| Body | Paint |
| --- | --- |
| Plain animal | One paint over most of the trunk (the real Bull 82%), no strokes; the tones are in the head |
| Ordinary hide | Two or three tones of one hue, 4 to 7 lightness steps apart, chosen by PART and form (mane, shoulder, saddle, stripe), not by which way a face looks: the game adds that light |
| Bare muscle, scale, plate, rock | The planes are paint: one tone to a plane, the border on its edge, tops 8 steps above undersides. The real Minotaur in one skin tone is a balloon (Sol Heredit, Zebak, Cerberus and the frost dragon do the same). Leave `even` out |
| Shaggy fur, a boss's muscle or stone | `s.grain(part, along=direction or f(place), share=.35, step=4)`: runs of 2 to 4 long faces one small step up or down, the same on both sides (it gave the Grasping Sun's arms their muscle). Leave the hue alone (one step of hue turned a brown hide blotchy green) |
| One big smooth hump (a four-tile beast) | Clean fields along its sections and nothing else: saddle, hide, belly. Strokes, tones laid face by face, `halve` and stuck-on knobs were called "a reduced sculpt" and "stuck on" (the Toothwalker 4 of 4 with them, 2 of 6 clean). Against it: one body, small sheets, and clean it is still called "one flat grey" |

- **Shares:** main hide 40 to 80% of the surface. A second family 10 to 40%, at least 15 lighter or darker. A pale third under 10% (muzzle, socks, tusk). One accent under 1%. Few paints, but not stripped bare: a body reduced to two flat colours was "far worse" to the owner.
- **A border between paints lies on an edge ring of the form,** and it runs across a limb (sock, cuff) or along the body (saddle), clean, never sawtoothed.
- **Not bands from top to bottom.** On 394 real hides, height and facing explain 43% of where a tone lies (raid bosses 26 to 36%); on Cairnback 73%, and it reads as a painted barrel. Creases alone are not painted dark.
- **Lightness.** The middle real step between neighbouring faces of one paint is 6; ours were 7 to 10 and looked cut out. Dark hides get rich from saturation (5 to 7 at lightness 12 to 30), not from lightness. Keep ordinary skin under lightness 65: above that it burns white. Dark yellow is olive: yellow wants 46 and more. Grey keeps the tint of its hue even at saturation 0: `hsl(12,0,48)` is stone, `hsl(0,0,48)` pink flesh, from hue 30 on it is blue (34 at saturation 1: sky).
- Marks have two or more faces and a name. One lone odd triangle reads as a fault. A mark meant to be seen needs 4 to 6 pixels at play size.
- **Hips of a squat beast lie deep in the body.** At the rim of the shell each leg was asked for 1.47 of its length; 40 units further in nothing falls short.
- **Light on the crest, dark at the foot.** The other way round a hump is read as a hollow ("a sagging dish").
- Mirror the paint. Allow one named difference between the sides.

**Try the paint evened out before you save: `m = s.finish(R.numbers()).even(3)`,** and look at both. Each face takes the mean lightness of its neighbours of the same paint; borders stay. A small gain for one line (`craft/blind.md`, "Even paint"; before and after: `examples/cairnback/board-even-before.png`, `examples/kype/before-after.png`).
- Three rounds to begin with, eight for a patchwork, ONE where facets are the idea (cones, scales), none where the jump is about 1.0 already (`check` prints it) or where you laid the tones by plane: it mixes those into patches.
- **First list the small second tones** (socket, nostril, ring, fold, rib, fleck, crystal) and hold them: `hold=[(hue, sat, light)]`, `at=[labels]`, `spare=[labels]`; within 2 hues and 20 steps they melt otherwise. If a mane or a brow is gone with it, bring it back as a broad tone or leave it.
- Then `.flecks()`: single faces a step of hue or saturation off come out otherwise.

## Light and ground shadow

The game lights a creature once, standing still, from the front, above and its -x side, and the light then travels with it. With `ambient` 0 and `contrast` 0 the rear and the +x side keep only 22% of their paint and the underside 3%, which is why our bosses had black backs. **Set ambient 10 to 30 and contrast 15 to 30 (as `study` prints them for the peers) in `asset.json` before you touch the paint, and look at the rear.** At 30 / 30 the rear keeps 50%. Painting the rear lighter does nothing useful.

More than a third of the real creatures of two tiles and up (giants, demons, dragons, bears, Graardor, Kril, Callisto) stand on a dark see-through disc a little larger than the stance. `s.shadow(half width, half length)` makes it. **Only when the real one it is made after has it AND at least one of the company it is judged beside** (`osrs.py lineup` prints who does; name one in `"lineup"`): beside others that have none it is named at once. In doubt leave it off.

## Pets

A boss's pet is the cheapest thing a boss can give and the one players keep (51 real ones measured: `trials/2026-12-23-drops/study/study.md`).

- **Half are the boss's own model, untouched, only smaller** (31 of 51 with those that leave out a weapon or a load); 9 are him in another state; 11 are a young or plain ANIMAL modelled anew with a quarter to a half of the faces. Scale 10 to 47% of his, in the middle 23%: about 150 units wide and 120 high, one tile, up to the player's waist.
- **Only two clips.** The stand is his (33 of 51). **The walk is another, shorter one (35 of 51),** in the middle 60 cycles for his 90: at that size his stride would slide. `pets.quicker(clip, dst, .6)`.
- **Its `"scale"`** in asset.json is his, times that share. **The item has a model of its own** (39 of 51, about 700 faces): head or bust from the front, sometimes all of him. `pets.cut(model, labels)`, `"item"` in asset.json, `python kit/osrs.py pet FOLDER` frames it and puts the pet beside real ones.
- **A boss who passes for Jagex's passes small, one who does not is found small too:** the Downcast 1 of 8 (as a boss 1 of 10), the Gaffer 5 of 8 ("two ideas that do not belong together": that is he himself). *Against:* Pelagios (as a boss 3 of 10) was found small 9 of 12.
- **At a tile's width hard planes are a chequer.** Take away what is loose and small, let the planes run into one another (`model.even`), let no gap show the ground through. *Against:* tried on two.
- **A new young animal wants planned blocks with clean edges and ONE skin from tail to crown:** a ball on an egg 2 of 2, streaked and dappled paint 4 of 7, the same bird in four blocks of colour 2 of 7. A clam of ribs and rings stayed "a turned dome", 3 of 3: what is regular by nature is a bad subject.
- The examine text is a small joke about the size or the name, never an explanation.

## One kind in several forms

Young, grown and old, or common and great (`trials/2026-12-22-family-ab-quoit`, `trials/2026-12-22-creature-v-offcut`). As the game does it:

- **One builder, a table of numbers a form; one skeleton with the same joint names; one clip module.** The great one walks the common one's walk with longer holds. The attack is its own.
- **Each form adds something to the OUTLINE,** not only size and colour: a tail that is still an open hook, then a closed ring, then a ring with horn on it and two scythes at the face. The young have big heads and short legs.
- Look at them as black shapes, then all together on one ground (`osrs.py group young*3,grown,old`).

## Look at it like this

1. Play-size board: can you say what it is and where its face is, in all five views? For anything unlike on its two sides, `osrs.py board X --views other` as well. `"spot": "dark"` in asset.json makes every board stand on the ground it is made for.
2. Black outline: does it have a shape none of the peers has, and air between the parts?
3. x3 board, part by part against the nearest peer, head to tail. Which part is least decided? That one is next.
4. Rear and top: is there a shape and a light part there, or a dark lump?

## What was disliked, and what it was

| Said by the owner | What the mesh was | Do this |
| --- | --- | --- |
| "a bunch of blobs stuck together" | egg shapes for shoulder, belly, thigh, each closed | one skin, valleys between masses |
| "playdough features stuck on" | eyes and nostrils as small closed lumps | cut them into the skin, socket and brow first |
| "splotchy" | near-equal tones changing from triangle to triangle | one tone per plane or part |
| "the legs look a bit messed up; especially the back leg" | hip, stifle and hock at wrong heights | place them against a peer standing AND walking |
| "short and stubby", "chunky" | everything as wide as it is long | longer limbs, more air |
| "an ugly npc with a bad design" | no neck, head behind the wings | a new design, not a new surface |
| "colors look dull" | mid-grey body, weak accent | darker body or lighter body, and one real accent |
