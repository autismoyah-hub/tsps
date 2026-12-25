# Bosses

`METHOD.md`, `craft/ideas.md`, `craft/creature.md`, `craft/motion.md` and `craft/blind.md` all apply. This is what is different. With a place and a fight begin at `craft/encounter.md`: it says when to come here.

## The order of work

1. **Look at the real bosses,** then write the sentence ("The idea is the boss").
2. **Write what he IS, what he DOES with it, and a list of everything else that is on him.** Strike the list out, **and with it his size, claws, teeth and rage: every boss has those. If a plain animal is left, go back to 1 now** (unless he is to be BELIEVED: then the body stays plain and what he DOES is strange, METHOD step 1): "a badger the size of a cottage" leaves a badger, and Old Brock, built from it, came out sound and plain. What was done to him must show in his black shape. The old Pelagios and Downcast had ten to seventeen things on it, the ones that replaced them none.
3. **Three blockouts** of really different FORM (METHOD step 3), 300 to 900 triangles, all at the final height ("How tall", below), beside three real bosses of the same footprint (`osrs.py board A --versus B,C,2215`). The idea must survive in the shape: a hand that reads as a spider is not a hand. **Draw for the play camera, not the side:** the same handstand with folded legs was remembered by none of three judges, with the legs up in a V by three of three.
4. **Choose by eye;** between two that are level by memory, then bare (`craft/blind.md`, stages 1 and 2).
5. **Choose the way to make it.** By hand from sections (`craft/creature.md`), or rich and organic from a sculpt, reduced (`craft/sculpt.md`): the owner's favourite boss was made so.
6. **Body, light, then head.** Then try **five hides** on the finished form (`board A --versus B,C,D,E`, the same model repainted): the best decision of the Weeping Seam came from that sheet. Loud paint is part of being remembered: the same giant in dull green one of three, pale with red trousers two of three, and found no more often.
7. **The set of clips** (`craft/motion.md`, "A boss's set"), with an attack taken whole from a real one and another blow for each.
8. **Warnings and effects** (`craft/effect.md`), the attacks told apart by place and shape.
9. **Prove the fight, not the clips:** `osrs.py effect film` with idle, warning, hit and idle one after another, the mark on the floor and a player who steps out of it. It is the only picture that shows whether the special can be read in time. A boss is not finished as a still.

**Worked examples by hand:** `examples/ferryman` (the one to copy from: strange in the body, few parts) and `examples/grasping-sun` (a stone sun whose rays are arms, by a maker who had only these pages: read its `notes.md`).

## The idea is the boss

The ones the owner liked: a crab wearing a shipwreck, a severed hand with an eye in it, a hooded cobra with sickle arms, a crowned dark king with a halo. The disliked ones of the same week, made with the same skill and the same code: a boar with spikes, a raptor with stripes, a wyvern. If the sentence is an animal plus decoration, throw it away. Do not reuse the last boss's plan, palette or glowing chest.

**Or your best idea will be one of theirs:** an angler with a lure is the Leviathan, a crocodile in a cloth Zebak, a beetle on a ball Kephri, a hunched pale-haired sleeper the Nightmare, two half faces the Doom.

What worked for ours: something that is DONE to him or that he does all the time (a blind giant who hides his face behind two small hands; a gaoler whose closed hands are the cell; a bat-eared warden who is his own bell and rings himself). Choose the form that can do its thing without help, and then hold back: **ONE move belongs to the idea, usually the special; the others are those of any beast** (breathe, bite, fall over). `craft/ideas.md` has forty ideas told twice, and the telling in which every move plays on the idea reads as fan art. Against it: the clam that shuts on you when he bites, shuts when he is hit and falls open when he dies has every move on the idea, and was found 3 of 7 and 0 of 3.

**What the liked ones share:**
- A face or eye that is the brightest, most contrasted thing on the model, seen from the play camera and from above. Nothing arches over it. (Real creatures have their loudest spot in the eyes only 9 times in 100, ours 38: not the same yellow slit again. `craft/creature.md`, "Head, eye, mouth".)
- Two or three masses of clearly different size, shape and value. One of them leaves the body by more than the body's width: tail, hood, wing, claw, weapon, halo.
- A wide stance, air between limbs and body, weight low.
- Large calm dark areas; detail gathered at head, chest and weapon; one trim colour, even in width, along the edges of the two or three plates that matter, elsewhere only a tone 5 steps off (trim on every plate gave Rimeglass away); one small bright accent repeated at two or three places.
- **The rear has its own big shape with something on it.** Yama's ribbed wings, Sol's second shield, the cobra's hood with two painted eyes.

**Numbers** (raid-class bosses): body 1,500 to 3,900 triangles, 2,600 in the middle; 19 to 66 colours, 15 of them cover 90% (the newest raid bosses 41 to 101, and 15 to 35; their main hide alone runs through 15 to 36 close tones, ours through 4 to 11: use `s.grain`, but not on one big smooth hump, see `craft/creature.md`, "Paint"); main family 42 to 77% of the surface, second family 9 to 46%, pale third 1 to 10%, accent under 1%. Head with crest or horns 0.29 to 0.34 of an upright boss's height, shoulders 0.22 to 0.35. Limbs draw most of the outline.

**How tall** (129 real ones in their stand, `trials/2026-12-23-heights`; the middle half, in units above the ground; a player is 190):

| Tiles | Longer than high (beasts on four legs and more) | their length | Higher than long |
| --- | --- | --- | --- |
| 3 | 220 to 330 | 355 to 440 | 320 to 495 |
| 4 | 245 to 320 | 480 to 595 | 500 to 600 |
| 5 | 290 to 420 | 495 to 640 | 530 to 740 |
| 6 and more | 450 to 520 | 705 to 810 | 565 to 865 |

So a beast stands one and a half to two players high, who stands upright three; the tallest nearly five (Duke, Verzik). Over about three his head leaves the player's picture from close by. `check` says where yours lies.

**Light it before you paint.** `ambient` 20 to 30 and `contrast` 20 to 30 as stored; about 70 when parts turn far round (a wheel, a rolling body), or each part carries its dark side with it and pops at the loop. Every boss of ours that was judged in December stood at 0 / 0 with a black back; nearly all real ones of that size do not.

**Shells.** One welded skin for the body. Where the idea is a thing and a body together (a bird in its cage, a crab in a wreck) the thing is separate pieces, and the body under it is still one skin; the idea goes before the rule. Armour and weapons are their own pieces, each following ONE joint, open where they sink in, sitting on the plane beneath them and not hovering.

**What he carries is his own colour, has no frame and runs out over him.** The road on his back between kerbs was "a tray set into the body" (9 of 13), flush in his own grey 4 of 6, running on over shoulders and haunches 3 of 8, with tufts and green hands besides 0 of 4. Against: four judges only for the last.

**Wings** (half of the great bosses have them; what Rimeglass taught):
- A flat wing vanishes from the side. Bend it: the root goes back, the outer edge comes round to the front. Real ones fall DOWN past the body as a cloak (Yama, Kree'arra, Graardor's guards) or stand up as a fan (K'ril, Skotizo); they never stick out level.
- Big clean panes between three or four bones, one or two paints, often see-through (alpha 60). Bones thick at the root, with a knuckle and a change of width at each joint. Even pipes look cheap.
- Joints: root, then for each finger a base and an outer one. The outer ones follow 6 to 18 cycles late. Stand the root in the world with `R.put`, so that a bent back does not swing the wings.
- An attack on the wing's side hides behind it: throw that wing back in the gather.
- In the death they lie flat to each side. By hand that fails (200 units through the floor); `R.lay(pose, s, {'w1L': (50, 50, 50), ...}, pair=True)` finds the turns that do it.
- Idle and walk must hold them nearly alike, or the cut from one to the other jumps at the tips.

**Lights that go out** make the best warning in a dark room: a dark thing behind bright faces made under `s.glow('lamp', 0)`, and `'lamp.fade': 1`. Something that waits unseen (water, flame, a rope, the gob he will throw) still shows as a faint ghost at alpha 250, and judges on bright sand name it: give it a joint of its own and in every clip that does not use it hold `'joint.scale': (.02, .02, .02)` with a `put` to a point INSIDE the body (last lines of `trials/2026-12-22-boss-l-downcast/clips.py`). `check` finds those that stand in the open.

**Light that comes on.** A second sheet of bright faces one unit proud of the dark ones, made under `s.glow('light')`, unseen until a clip keys `'light.fade': -1` (`R.fade('light', [s.glows['light']])`). Rimeglass's windows fill with light in his warning: readable from any side, and it cost 128 faces. Classic clips only.

**Armoured humanoids are the hardest** and have failed most often when built from rings. Keep the core slim, the head unit big, the weapon large and simple, one skin under the plates; look at Graardor, Branda, Sol from the side before you start. Worked example for how plates, wings and window panes are built: `examples/rimeglass`. As a design he was found every time, twice made: wings hung on a man.
- **The armour is in the skin, not on it.** Graardor, Sol and Yama are 2 to 5 pieces in all. Give the body's own sections the steps of the armour: the lip of the gorget, the edge of the breastplate, the belt, the flare of the skirt, the cuff of the boot, each a pair of rings a few units apart with the trim colour between. Only pauldrons, crest, weapon and spikes are pieces of their own. A cheap maker's Warden (`trials/2026-12-22-boss-g-warden`) had 145 pieces: grey stacks for legs, sausages for arms.
- **Bare limbs with `s.limb`** (`craft/creature.md`, "Arms, necks, tails").
- **Legs carry a third to nearly half of the height,** with a knee that breaks the line. Short even stacks were the weakest part of both cold armoured bosses.
- **One calm plate the size of the chest.** Straps, chain, cloth and lock all on the breast is noise.
- **A thing swung or held overhead** leaves the picture when it is more than about half a body above the head. Look at it in `osrs.py effect film`, which has the play camera.

**Tell the attacks apart by PLACE and SHAPE, not by colour.** Each starts somewhere else and looks like something else: a square at your feet (step out), one thing growing in front of him (it follows you: pray), lines out from him (stand between), something laid over him (a phase, no danger). All of them out of the one thing he is: this sun does everything with hands. Two warnings of one boss also cock his body to different sides. Prove it in one picture: every attack half a second after it begins, side by side at play size (`trials/2026-12-22-effect-y-sun-hands/tell-24.png`). Give each its own body pose too, or only the effect tells them apart.

**Another side of itself** (`examples/ferryman`): black all fight long, and for the special he stands up and is WHITE, the face of the belly over you, while his shadow lies on the floor in his own outline; then he falls flat into it. It costs no faces, reads from any side, and no other boss can do it. Ask of every body: which side has nobody seen yet?

**Repeated parts** (folds, plates, feathers) of unequal width, depth and wear, or a judge says "near-identical ribs". A robe wants one break across it (a cord at the waist).

**When a boss is found, give him another body;** do not cure the old one. A clam on four legs for Pelagios and a giant who walks on his hands for the Downcast keep name, place and fight and nothing else (`trials/2026-12-22-four-bosses-again`). In his special the giant lands on his FEET, does not know how to stand, and cartwheels back; a body that turns over whole is a risk (`craft/motion.md`); this one was asked on two sheets only, found 0 of 2.

**Half health** (`trials/2026-12-22-whole-gaffer/boss/low`): a second npc with another model on the SAME skeleton and clips, swapped by the server. Show what was inside him all along (his flame wears thin and a man is in it), not more spikes. A clip ADDS to what the model's alpha shows at rest: a part the first form hides and the second wears needs two copies on two joints. Export it with `--name`.

**Change ONE place at half health and leave the rest of him alone** (`trials/2026-12-23-whole-crossing`, the bridge that is a troll): four versions that changed his limbs too, or laid a neat inset on his back, were found 14 of 18; the same creature with only the middle of the road torn open 2 of 4. **No second form of the game's has a patch of another material** (ten real pairs side by side, `second-forms/` there): the whole body goes to another tone (Maiden, Hydra, Muspah), what glows changes its colour (Dusk, Tekton), or a part is GONE (Hydra's heads); in five of ten the mesh is the same and only the stand is another. So take the part away and let the body's own form show under it in the body's own stuff: frozen, 6 of 16, real ones in his place 4 of 16. Have the second form judged as early as the first. Against: Opus still finds him 5 times of 8, by the square stones on his limbs; ten pairs, picked by one maker.

**Light is baked at rest.** The under sides of arms are black once he raises them over his head: paint them a tone LIGHTER than the rest, and look at the raised pose from the play camera.

**A body that comes apart** is the strongest special made here (`trials/2026-12-22-boss-u-heartwood`: a split trunk parts into two one-armed halves, stands either side of you and claps shut; the mark on the floor is a mouth whose teeth close). A joint a half under one root, a leg and an arm under each, what hangs between them on its own joint; `legs` gets the half's own move added to the foot's target. The special is then the boss's own shape used as the weapon, and no player needs telling where not to stand.
