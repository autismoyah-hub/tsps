# Creature K: notes

## Step 1: brief (three written, one kept)
1. KEPT: "A three-tile moor beast, huge in the shoulder and low in the head, that wears on its antlers the lanterns of everyone it has run down: it has come for yours."
2. "A four-tile moth-bear that opens eye-spotted wings to blind the lamp it wants." (an animal plus a trick; reads as a big insect)
3. "A dead tree on four legs hung with a shaggy hide." (describes as scenery, no face)

Five words: beast wearing its victims' lanterns.

## Step 2: the real things (pictures in look/)
- Dark beast 4005 (lvl 182, 3 tiles): silhouette "hunched horned barrel"; near-black hide, pale claws/horn/teeth are the only lights; head low, sunk in a ring of spikes; legs are thick, leave from under a big shoulder dome. Forgotten thing: red-brown cuffs at every ankle.
- Dire Wolf Alpha 13812: "long low wolf"; 5 near greys, facet strokes make the coat; head small, flat brow; legs step hard at hock. Forgotten: the coat is nothing but value changes, no tufts.
- Mammoth 6604: "domed hill, trunk"; one brown 84%; head hangs below the shoulder; legs columns. Forgotten: tiny pale tuft on the brow, white tusks carry the face.
- Dire gryphon 14859 (newest standard): "bird, wing shield"; big crisp fields (white breast, black hood, orange rump), black-tipped feathers in three sizes; hooked beak with planes; saturated feet. Forgotten: the ringed tail hook.

## Step 3: blockout (look/blockouts.png, blockouts-play.png; blk.py)
A hyena-stag (huge shoulder, low head, rack), B knuckle-walker, C stilt-legged strider, D low mound with a tree. Chose A: air under the belly, face framed by the rack, lamps read at play size. B and D bury the face; C reads as a deer with decorations. No image generator: the concept is blockout A plus the part list in build.py.

## Step 4/5 rounds
- r1: first full build (look/r1.png). Identity reads. Worst: lantern 1 covered the face, eyes faced sideways and were tiny, head small, coat locks were equal strap-like leaves.
- r2: head x1.13, wide brow section over a narrow eye section (eye faces forward, bigger), L1 moved out along the beam. Coat hue: olive chosen over moss and grey (grey came out teal) (look/r2.png).
- r3: locks replaced by pointed wide-rooted tufts, long and short by turns (look/r3.png). Worst now: legs thin under the mass.
- r4: capped tufts, clips written (idle, walk, attack = rack sweep, special = rear and slam, death = spill). Floor faults read out of clips.py's own printout and fixed (paw sole rings tilted under floor; death drop too deep).
- r5: rear-up raised from 36 to 52 degrees (read as a small hop before). Death head rolls onto its side, eyes go out after the last flame, lantern cap closed.
- r6: walk bounce, shoulder roll and lantern swing roughly doubled (the body looked rigid beside dark beast 2729).
- r7: lantern 1 moved off the ear (xr.py counts crossings by part), rack sprawls to one side in death, coat laid closer and hem raised to show the elbows, idle head turn made smaller (it moved 53 units between keys).
- r8: death rack laid flatter by searching the end pose (rack top 287 -> 225; death now ends at 74% of standing height, was 94%), tail and beard kept off the floor. Then `osrs.py all`.
- r9: from the -x side the mantle was one smooth green ball (look/r9.png, lower row). Added a second, upper layer of larger locks in three sizes and a stronger grain on the moss only.
- r10: fewer paints (grain weaker, one hide tone less): table colours_90 14 -> 11, the hide stopped looking patchy at play size (look/r10.png, top row is the kept one). Final `osrs.py all`.
- r11: the 93-degree head roll that got the death down to 74% of standing height made the face unreadable in the picture (a jumble of brow, jaw and foreleg). Went back to about 65 degrees with the muzzle raised: the white face and one eye read, the rack lies across. The number is worse; the picture is better.

## Hand-over (step 8). Wickstalker, three tiles, own 30-joint skeleton, idle, walk, rack sweep, rear and slam, death
Idea: a shaggy moor beast that wears on its antlers the lanterns of those it has run down, and has come for yours.
Sources: build.py (skin, skeleton), clips.py (all five clips), blk.py (blockouts = the concept), xr.py (crossings by part).
Pictures: board*.png, close.png, reel*.png/.webp, walking.*, motion-*.png/.webp beside Dark beast 4005.
Size: 319 high (shoulder about 220), 321 across the rack, 391 long; 2104 triangles. Peers: 166-215 high, 570-1020 triangles.

### Not checked
- The films were judged as PNG strips only; I did not watch the webp files play.
- Never seen in the dark or on moor ground (the grass spot is blocked by a building). Dungeon spot seen once, before r9.
- No one but the maker has judged it. It is ready to show, not accepted.

### Worse than the real ones
- Form: 121 closed pieces against 1-5; the coat is some forty separate locks and the outline is busy. The mantle hides the shoulders, so the forelegs read weaker than the Dark beast's. Hindquarter is plain next to the Dire Wolf's facets. Much taller and twice the triangles of its peers: it may read as four tiles.
- Head: from the side the eye is small and lantern 1 crowds the cheek; brows and ears merge into dark flaps at play size. A pale face under antlers is a familiar horror-art image; the lanterns are what set it apart.
- Paint: 11 paints cover 90% (peers 2-5). The mantle reads as thatch or leaves more than wet fur. The lantern yellow is brighter than anything on a peer.
- Idle: quiet; only head, jaw, tail, ears and one guttering flame.
- Walk: the trunk bounds less than the Dark beast's; reads heavy but a little stiff.
- Attack: feet never leave the ground; more bite than gore, the rack does little; in the gather the face is turned away from half the viewers.
- Rear and slam: hind legs stay rigid, the forepaws paddle evenly, the slam has no impact accent.
- Death: ends at 95% of standing height (one antler stands); peers 0-74%. From some sides the rolled head and the forelegs run together. Lanterns glide to the floor instead of dropping.

### The BAD lines of `check`, and why they are left
- 288 open edges: ends of lantern bars, bases of claws and teeth, the lit-eye sheet, brow roots. All buried.
- Crossing faces 1168 at rest (peers 80): locks rooted in the skin, tines into beams, lantern frames on their caps. The rise in motion is mostly each rigid lantern nicking ITSELF after rounding (xr.py), then locks over moving legs.
- Death folds 27 faces (peers 18): the legs fold under the body.

## After the trial (the director)
- **The mantle.** The maker's 24 locks in two layers (`as-made.png`) read as leaves or thatch. Real coats are one calm sheet whose edge ends in uneven points (yak, Ba-Ba, gryphon breast). The locks on the dome were taken away and two `s.hem` edges put in their place: 230 faces fewer, and the lantern no longer swings through the coat in the attack. Nothing else was changed.
- Look at it on `--spot dark` too (`board-dark.png`): it was made for a moor at night.
- Still worse than the real ones: one antler stands up when it lies dead (95% of standing height); twice the faces of its peers; 319 high against their 166 to 215.

## Walk and attack made again (22 December, the study behind `craft/motion.md`)
- **Walk.** Real footfalls (`gait` with phases None) and `carriage` with a big bounce (`bob=.075`, the Dark beast's). The fore and hind foot of a side now meet under the body and part again, as the Dark beast's do.
- **Attack.** `strike(..., 'lunge')` under the old neck and head: it sinks back, shoots out low over a fore foot, a hind leg trails. The head turns 40 degrees at the hit in place of 60, or the rack went through its own haunch now that the body is low.
- Left: the lamp on the near side still swings through the shoulder in the return.

**26 December 2026: the attack was made again after the build** (`archaeology/W11-construction/strike`): `osrs.py struck examples/wickstalker attack --after 34 --out examples/wickstalker`, once. Whoever builds this piece anew brings the old attack back and must run it again, once.
