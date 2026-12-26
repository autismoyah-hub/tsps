# Worn gear: armour, helms, weapons, icons

Read `METHOD.md` first. Worked examples with full source: `examples/gear-stagshell/` (helm authored, body and legs on a real set, male and female) and `examples/weapon-gaolkey/` (a weapon authored whole). Read the `build.py` nearest to your job before you write yours. **Robes, hoods, capes: `craft/robe.md` too.** Help: `python kit/osrs.py gear`.


**One object with one idea passes; a set is one outline in two or three paints.** Our three weapons were found 1 of 12 (real ones 1 of 12), Stonebough with its one bough 1 of 6, the plate set Clinker 2 of 8 (donor body and legs, one thing off the outline, two paints and a dark for the seams); the Orrery with three things standing off it 4 of 6, Brineward with pale trim on every plate 4 of 4. Of 21 real light sets none has more standing off the body than a hat or a crest (`trials/2026-12-22-kinds`). `examples/gear-stagshell`: 3 of 8.

## The route

In order: choose the donor or the stance, study it, three blockouts, build, look in motion, icon ("Steps"). For a weapon read "Weapons" in place of steps 2 and 4. `gear X` stands for `python kit/osrs.py gear X`.

- **Armour: start on a real set's meshes. Author the helm and one other thing.** The only set of ours graded Strong was made this way. Own-geometry sets got Mid at best, one, near-black with flat faces, "Unusable". Use full-plate donors (Torva 26382/26384/26386, Justiciar 22326/22327/22328, Oathplate 30750/30753/30756). The donor brings the fit, the labels, the priorities, the seams, and a real female mesh.
- **Weapons: author from nothing, but choose the design in the hand.** The one that failed never was.
- **A donor repainted is not a design.** By the end a player must not be able to name the donor: new helm, new outline at the shoulder or back, its emblem gone, its cloth changed.

## Steps

**Since 26 December: one painting in place of three blockouts in words (`craft/painting.md`),** the thing alone, a weapon flat from the side with its shaft upright. A held thing is painted too thick: a staff of 14 units hides both hands, 8 to 9 is right, and cut away under the right fist. Doubling the points at an edge does nothing on worn things, the client welds them again: for hard planes flat faces, each quad laid nearly plane. A crown drawn up and bent straight back is a cone from the front; bent to one side it reads from everywhere.

1. `gear find TEXT`, then `gear study SET,SET,SET` (a set is ids joined by +). Look at the front, the rear and the play-size sheet.
2. `gear atlas ITEM` for each donor. It shows which label and which priority covers what. Edit nothing you have not found on it.
3. Blockouts: three variants, 200 to 350 faces of new geometry each, in folders of their own. `gear board A --versus B,C --sexes m`. Pick the helm on its own black shape and the body on its own. The best body may carry the worst helm.
4. `gear new FOLDER ids`, name two or three peers in `asset.json`, write `build.py`, `osrs.py build`.
5. `gear board FOLDER --zoom 6 --peers none` while you work. With the peers every second round.
6. `gear motion` from round three, both sexes, front34 and rear34; it films walk, run, the slash with one hand and with two. `gear board FOLDER --views other` shows the wearer's right side: no option for a set that is not the same on both. `gear check` before you call a helm good. `gear icon --fit`. Then round again.

## The design

- One sentence, one strange thing. "A knight wearing a stag beetle", "a prison key as big as an axe" say what every part must be.
- **One value family owns the figure, a second is one big block, one saturated accent.** Accent at the eyes, repeated at most once or twice.
- **One ladder of colours for helm, body and legs**, as constants at the top of `build.py`. Real sets share a third to half of their exact colours between helm and body.
- **Outline: inverted triangle over a base.** Shoulders 73 to 90 wide, rising at the outer end; waist narrowest; then mass again (skirt, tassets, cloth). Bare plate legs lost every comparison.
- **Lines run together**: collar, brow and belly lines point at one place.
- **Give the back a design.** Players look at backs. The rear keeps about a quarter of its paint, so a dark back is a black lump: put pale edge lines there and paint that area 10 to 15 lighter than the front.
- Saturation 1 to 2 for metal, 3 at most. Teal at 3 looked like a cheap metal tier; at 2 it sat with Torva.
- Budgets, male faces: helm 210 to 420, body 630 to 1,250, legs 300 to 800, weapon 260 to 860. 9 to 18 colours a piece. No flat faces, except glow and crystal.

## Ranged and magic sets

The outline rules above are for plate. For a hunter's or a mage's set:
- **Donors:** Masori 27226 / 27229 / 27232, Armadyl 11826 / 11828 / 11830, Crystal 23971 / 23975 / 23979, Morrigan's for ranged; Ancestral 21018 / 21021 / 21024, Virtus, Ahrim's for magic. Slots may mix donors (a Torva body over Masori's coat held up well).
- **Outline:** lean, longer than wide. One big thin shape beside or behind the head (ring, hood, wing) does what the shoulders do on plate, and one thing uneven: a single pauldron, a coat longer on one side. Cloth carries the lower half.
- **Head:** hood or mask with cut eyes; a dome helm looked like a diver's at once. Sun masks and eagle heads are taken.
- **Paint on cloth:** `d.mark(outline, colour, mask, facing='back')` cuts a rune of a few corners INTO the cloth. The rest: `craft/robe.md`.
- `"style": "ranged"` or `"magic"` in asset.json makes `gear motion` play bow, crossbow and blowpipe, or a cast and a barrage.
- Two were made: the Orrery (`trials/2026-12-22-gear-e-orrery`), busier and darker than any real set (count the ideas and drop one), and Vigil, a candle worn as robes (`trials/2026-12-24-fresh-mage`), found 2 of 16.

## The helm

- **It is the head, not a pot round it.** Shell half-width 11 to 12, front no further than -21, crown 198. Size comes from horns and fins. `gear check` prints the stand-off beside five helms the owner named (a hat beside eight hats, a hood beside seven). A helm's median must be 0.3 to 2.3. Every helm of ours that the owner rejected ("pretty goofy", "not well fitted to the head") was 4 to 7.
- **It has a face**: a dark slot of a designed shape on a lighter plate, slanted eyes in it, a nose line. Cut the eyes: skip a strip in `between`, take `opening`, bridge to a small ring 3 units inside, close with one bright and one very bright triangle.
- Horns are tapered and curve in depth, rooted 2 units inside the shell. A single horn on the middle line is a thin line from the front. Swept antennae vanish against the shoulders. A pair that leaves the brow sideways reads from the front, the back and at play size.
- Start from the donor's own neck ring: `(7,164,-8) (7,165,4) (-7,165,4) (-7,164,-8)` on label 2, everything above on label 1. Then the collar cannot open.
- `Donor(26382, sex).clear()` then `add(helm, 'own', priority=6)`. Female: scale the shell about (0, 178, -5) by (.93, .93, .86) after the carry, then check her numbers.

## Working on a donor

| You want | Do |
| --- | --- |
| its paint on your ladder | `d.families()`, then `d.ramp(test, LADDER)` per family. Take the masks for all families first, then ramp: a ramped face may match the next test |
| its emblem gone | paint it in the shell's colour. The relief that is left does not show |
| a clean painted line | `d.band(point, normal, width, colour, mask)`. 2 units wide shows at play size, 1 does not. Slanted lines come out a little uneven (whole units) |
| a shape gone | `d.shave` pulls vertices onto an ellipsoid. Do not delete faces on a shoulder: holes |
| a new outline | `d.move` the outermost vertices: spurs on the lames, knee cops, a pointed hem. Clean in every pose, because labels do not change |
| a plate lying on it | author it flat, `d.add(skin, seat='front', lift=1)`; one rigid label per plate |
| a sheet (wing-case, tail, cape; not a robe) | `d.add(sheet, 8, priority=3, lining=(DARK, 0))`. Without the lining its inside is not there |

- **Rigid plates over hip, waist or knee always cut.** Keep new plates to the head, the chest label (8) and one low one per shoulder (21 / 25).

## A set that is not the same on both sides

`trials/2026-12-22-gear-p-brineward` (a knight left in a salt mine until rose crystals grew out of one shoulder) is the most recognisable set made here, though found 4 of 4 for its pale trim: ONE growth, one direction (temple, far shoulder, down the back to the hip), one strange colour against a dull plate, and the other side almost plain. What it took: six to nine large crystals and small ones only at their feet; the growth on one rigid label at a time, never across a joint (low crystals on the shoulder, 21 or 25, and on the head; what stands tall goes on the chest, 8: see the last lines of this chapter); a look at two-handed swings (`gear motion FOLDER 7045,8056`).

**Its paint told the story louder than its shape** (`trials/2026-12-23-paint`): in rose, trim on every edge, found 9 of 12; the same crystals in pale steel with quiet trim 2 of 8, real sets 1 of 6. **But all four asked which they would rather have chose the rose one.** Do not repaint for the test; show the owner both. *Against:* the crystals are still named in every hit.

A melee set is mostly seen under a cape: make a second `asset.json` with `"wear": {"cape": id}` and look at what is left of the back. `gear check` measures chin and neck on the outline of head AND body: with something tall on the shoulder judge the helm on a bare body.

## What a boss drops

Counted on 80 finished uniques of real bosses, sorted by sight by two viewers (`trials/2026-12-23-drops/study/study.md`):

- **A part of the boss 1 or 2 in 10** (tentacle, paw, hooves), a thing he uses 1 in 20, only his stuff or colours 3 or 4 in 10, **nothing of him 3 or 4 in 10**. Plain, an ordinary one of its class: about 3 in 10. A set of drops where every piece tells the boss is not how the game does it. *Against:* the two viewers agree on 59 of 80; finished pieces only, not the hilts and vestiges.
- **Why our Heartwood weapons were found is open** (`trials/2026-12-23-weapons`, `trials/2026-12-23-paint`). Not their parts: two maces of one skin, 5 of 6. A strange paint is looked at on a real shape too (`craft/blind.md`); ours in the Inquisitor's dark paint 1 of 4, in our own 5 of 6. *Against:* four sheets each.
- **No paint in the hue of the ground it is seen on:** a tan blade and a brown lining were gone on sand, twice in one night.

## Priorities: the player has no depth test

(In the real client. A TSPS client does the opposite inside a worn item: `craft/server.md`. Keep a covered layer truly beneath its cover where you can.)

Boots 0, legs 1 to 2, torso 3, chest emblem 4, helm 5 to 6, arms, gloves and every weapon face 10, glow or inlay on a weapon 11. Cape outside 3 to 5, lining 0. What has a higher number is painted over what has a lower one, even from behind. A new plate takes the number of what it lies on. A weapon left at 0 has the body painted over it (`bind_like` sets 10).

## Weapons

1. **Choose the stance first**, from `gear study` of real weapons. It decides what is seen. Upright like a scythe: the head shows from the side and is a line from the front. Over the shoulder like the Soulreaper axe: head and butt both show from the front quarter. One-hand stance hangs it at the hip, where it is hardly seen.
2. One stroke and one mass. The mass stands clear of the body with air in it. Gaps under 8 units close at play size, and a bevel eats 2 to 4 of them. Outline asymmetric.
3. Author it up the shaft: hand at (0,0,0), head up, cutting edge toward the front (-back). Shapes: `plate` (blade, bit, axe head, any outline), `horn`, `decal` (rune, keyhole, scratch on both faces), and `Skin.tube` for the shaft at radius 3 to 4.
4. `bind_like(model, REF, (0,0,0), sex, axes=((0,1,0),(0,0,-1)))` holds it exactly as the real one is held, male and female. Never place a weapon by hand. Then look at the ATTACK (`gear motion`): only there it shows when the front points backward; `turn_over=True` cures it. A weapon from nothing needs no `gear new`: write its asset.json like `examples/weapon-gaolkey`.
5. Give it the real one's stand, walk, run, attack and block (`study` prints them). With other numbers it hangs in the air. A weapon that matters gets a stand and a special of its own: `craft/player-motion.md`.
6. **Mass behind the hand sweeps through the chest in the wind-up.** The real axe has 52 units there. My ring at 78 cut the chest four times as much as the axe does.
7. Value: a dark weapon on dark armour disappears in the swing. Edges at lightness 60 to 75.

### How a real weapon is built, and painted

44 real ones of 2022 and later against eleven of ours (`trials/2026-12-23-weapons/study/study.md`); `gear check` prints the numbers for yours.

- **One skin.** Above the fist 37 of 44 are one closed piece, ours had 2 to 19 (in the middle 5). Pommel, wrap, collar and neck are pinched and painted into the same tube; a hollow is pressed into it, a spine is a point of the ridge drawn out. **Under the fist nothing:** 31 of 44 have the mesh cut away for about 5 units where the hand covers it; on the ground and in the inventory none of them has the cut, so the inventory model needs the grip put back. *Against:* judges do not see it: gaolkey, fathom and sting passed with 5 to 19 pieces.
- **Do not paint the light.** From face to face inside one paint real ones jump 2 steps of lightness, ours 4 to 7. The client lights the planes. *Against:* the ranges overlap (real 0.8 to 5.5), and the three that passed jump as much.
- **Neutral grey for iron and stone,** because the game does: hue 3 to 12 at saturation 1 is rare on new weapons (nine in ten have less than a quarter). It does not foretell who is picked.
- **The accent belongs to the rest.** The Inquisitor's mace goes from a neutral haft to a red core in ONE hue whose saturation grows: 0, 1, 2, 3. A flat bright orange spike in grey stone was "stuck in, not tied to anything"; with one hue growing toward the core the same shape went from 5 of 6 to 3 of 6, the real one 2 of 6. *Against:* it may be how dark and quiet the paint is as much as its plan.
- **The head says what it does.** A leaning burl on a crooked root, however well skinned: "a vague swollen lump, no made hilt". Straight haft, pinched collar, bound grip; a bow has a grip, a riser, an elbow, limbs that change in thickness, not an even tube with equal fins (3 of 4).
- **To begin on a real one:** `w = Held(24417)` lays its mesh up its own shaft, hand at 0; bend, cut and paint `w.model`, then `w.put(m, 'm' / 'f')` puts it back in the hand exactly, both sexes. Also the surest way to hold a new one (`bind_like` guesses). Copy the donor's PLAN of paint, not its colours. Bending a fine mesh far makes slivers (the dark bow's claws). (a) on a real mesh and (b) new came out alike: 3 of 6 and 3 of 6.

## Icon

**A long staff or spear gets an inventory model of its own,** shorter, thicker, with a larger head: real ones do, and the worn one laid flat makes a thin line 18 pixels wide.

- Body, legs, helm: `d.save_inventory(path)` lays ours the way the donor's own inventory model lies. `without=('case',)` leaves out what hangs behind; otherwise it shows under the body as a black robe. The wearer's face and arms that a donor brings stay out by themselves. Where something of ours stands at priority 10 it puts all on one, or a collar sinks into the chest. For a lopsided helm or a wide skirt the donor's lie shows the wrong side: save the worn mesh centred on its middle as the inventory model and find the angles with `gear turns` (a worn helm wants xan 40 to 100).
- Weapon: `lay_flat(model)` (broad side up), then `gear turns FOLDER weapon` and pick the angles. A diagonal at xan 512, yan 1792 or 1280 is right for most.
- **A helm is turned, a body is not.** 22 of 29 real helms stand 66 to 200 (of 2048) off the front, in the middle xan 150, yan 150; all 29 bodies lie straight (yan 0). Our two helms at yan 2047 were found 4 of 4: "dead front-on, mirror-symmetric". Turned (150, 150): Clinker 0 of 2, Stagshell still 2 of 2, for its many small facets. *Against:* two answers each.
- What judges named in our icons, 32 answers: the turn (helms 4 of 4) and a neck so thin that head and haft come apart at 36 x 32. Weapons 4 of 12, bodies 1 of 4, pets 2 of 6, cape 1 of 6; real ones 4 of 12. Outline, filling, tilt and number of tones do not part them.
- `gear icon FOLDER --fit` sets zoom and offset, all pieces in one go, in under a minute. IN PIECES: a haft narrower than a pixel is left out, however long its faces; make it twice as thick in the inventory model. Judge at x1 in the grid beside the peers: does it say what it is? Look at it early, because it finds weak designs.

## What `gear check` means

It runs ours and the real sets through the same poses. *Pass through* is the length of line along which pieces cut each other; Justiciar has 766 in its own legs, so compare, do not aim for zero. *Open up* is how far a point leaves what it touched. *Open rims* longer than the donor's are holes. Fix a BAD line or write why the peer does it too. It cannot see looks.

## What was disliked, and the cure

| Owner said | It was | Do |
| --- | --- | --- |
| "helmets appear better as ground objects than worn" | crest swept back collapses seen level | identity in the front and side outline |
| "clear distortions and defects make it weak" | stretch and piercing on an edited donor | `motion` both sexes, front and back, before showing |
| "very mat finish and inconsistent texturing" | no narrow strips, no creases, paint following the light | keep the donor's own plate edges (without them it is "lumps of one grey"); a brass or steel strip 1.5 to 3 wide with a dark line beside it on the two or three plates that matter, not on every one; paint by part |
| "crispness in detail could use improvement" | dull flat planes | bevels (`inset`), ward cuts, one lighter strip on every horn |
| "noticable defects around where the hilt and blade meet" | two shells cutting each other | cover the join with a collar |
| "see the front of the helmet" | not shown | the board's helm close-ups go with every showing |

## Traps

- **A mask does not survive a cut.** `slice`, `band`, `mark` and `hem` renumber the faces: take every other mask again after them.
- A thin silver ring on tan ground looks absent in the reduced board. Look at `--zoom 6 --peers none` before you judge a thin part.
- Teeth or fingers that spread read as a hand. Parallel and square reads as a tool.
- A glow with thickness shows as a coloured block edge on. Use `decal`.
- `Skin.part(name)` makes the name the label. Give the number: `s.part('bit', 50)`.
- Rounding to whole units ruins anything under 3 units wide. Draw eyes, slots and bevels on whole numbers yourself.
- The client draws one player per tile; the kit spreads them. In your own scenes do the same.
- The female is not a smaller male: check her in every picture, and give her her own numbers where the carry is off.

**A thing that grows out of the shoulder or the back** (`trials/2026-12-22-gear-ah-stonebough`: a dead stone bough forks up over one shoulder): put it on the CHEST label (8). On a shoulder or arm label it swings off as a loose lump in the bow draw, and `check` says nothing: look at the attack with a weapon in the hand (`"wear": {"weapon": 861}` in a second asset.json) at `--zoom 6`. Dark blockouts were mixed up by every judge.
