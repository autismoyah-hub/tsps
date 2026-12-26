# The Warden under the sand (working notes, boss-g)

## Brief (METHOD step 1): three sentences, one kept
1. KEPT: "A prison warden under the desert whose head is a locked iron cage with something burning inside; he swings an iron cell
   on a chain and drops it over you." (5 tiles; melee swing, and a warned slam that cages a tile; the one strange thing: HIS HEAD IS THE CELL.)
2. A warden who carries the cell door itself and slams it on people. (door = flat slab, weak from the side)
3. A warden who wears his prisoners' cages on his back. (detail on a plain knight; the idea is not in the face)

## Judge the sculpt as a drawing
Keep: caged helm and burning eyes (the strange thing), spiked pauldrons, dark iron, sand wrappings, red torn cloth with ochre hem, chains.
Wrong in the game: doll stance, arms at 45 degrees; head tiny (about 0.14 of height, bosses 0.29 to 0.34) and the eyes are only paint;
thin chains and tatters would reduce to rags; cloak a flat board with nothing on it; hands thin and empty; rear is one red sheet.
Armoured and robed -> craft/sculpt.md says: measured drawing.

## Peers (METHOD step 2): study.png
- 2215 Graardor (4 t, 484 high, 1,898 f): block / hunched / wide. Light: pale spikes, shoulder plate, loin flap; dark belt. Head small and
  low between shoulders, tusks. Legs short from under a skirt. Forgotten by me: one-sided big pauldron, a painted mark on the front cloth.
- 12821 Sol (5 t, 844 high, 3,860 f, amb 25/20): tall / crouched / long spear. One paint 63%. Head deep in helm, shade under brim.
  Legs bent, one well ahead. Forgotten: the second shield behind the head makes the rear and top silhouette.
- 14176 Yama (5 t, 792 high, 2,982 f): wide / heavy / winged. Dark mass, red limbs, pale horns frame the face. Axe held across leaves the body.
- 3129 K'ril (5 t, 723 high, 2,726 f): hunched / spread / spiked. Pale spikes repeated, two blades, ground shadow.
All: ground shadow (Graardor, K'ril), weapon far out of the body, bent legs, head forward.

## Rounds
| round | changed | picture showed | worst then |
|---|---|---|---|
| test | straight reduction of the sculpt (test_low.png) | crumpled mush: armour and cloth, as craft/sculpt.md says | went measured drawing |
| 1 (blk/A-D) | four ideas: cage+dark skull+cell flail, cage+bone skull, cage+ball, plain helm+man-catcher (blk.png) | A/B: the burning cage head is a boss at once; D (the sculpt's helm) is a plain knight; C's ball is generic | squat; olive-brown; face a pumpkin; cell a lantern; back emblem a barcode |
| 2 (r2) | longer legs and lean, narrow eyes, taller fire, smaller pauldrons, keyhole on the cloak, bigger cell, 4,700 -> 4,100 faces | keyhole reads at play size; fire reads | iron went navy blue; cell still a lantern |
| 3 (r3) | neutral iron, square barred cell with a skull in it, charred skull head with planes (pale brow, black sockets, ember cheeks,
          teeth, bridge), curved fire tongues | cell reads as a lock-up, face is a skull and not a pumpkin | side view is one pauldron ball; body dull |
| 4 | pauldrons shallower, pale spikes, brighter trim, elbows back | see r5.png | |
| 4b (r4/r5) | pauldrons shallower, pale spikes | side view less of a ball | |
| 5 motion | 36 joints (42 with the 6 chain links), classic skin. idle 120 (scans left and right), walk 72 (cell carried low, swinging late),
     attack 80 (cell swung across), lockup warn 120 = 4 ticks / hit 30 / recover 70, death 183 (lock breaks, fire leaves, he slumps) | reel: cell overhead was off screen in the warning; chain parted when stretched; cloak stood up in the slam | |
| 6 | cell held high and OUT to his right (visible), 1.55x, 6 links, cloak counters the lean, pauldrons ride the arms, elbows start at
     their resting direction (first pose 74-91 -> 22 units from idle), death cloth laid on the floor | walk slip 4.25/3.75 for 4 | |
| 7 | skeleton in the cell; slam moved beside his foot so the falling cell stands alone; floor mark and falling cell effects; squared,
     thicker chain links; breast lip and second scarf roll removed; darker chest | see front.png | |
| 8 | death laid flat (trunk level, legs behind, chin up); pads and elbows; see reel-death.png | end height about 0.3 | |
| 9 | wavier, split fire tongues; final boards, films, joints.png looked at (no stray labels) | ready to show, not accepted | |

## The boss as handed over
The Sand Warden, 5 tiles, 4,177 faces, 835 high (to the fire), 29 colours, ambient 25 / contrast 25, classic skin, 37 joints.
The one strange thing: HIS HEAD IS A LOCKED CELL with the prisoner burning in it. Everything else repeats it: the cell he swings
(with the last prisoner in it), the padlock at his throat, the keyhole on his cloak and on your tile.
Kept from the sculpt: pauldrons with spikes, sand wraps, dark iron, torn red cloth with ochre hem, chains. Changed: head (hand-made
cage and skull, twice the size), stance (knees bent, one foot ahead, leaning), arms down, cloak one bent panel with a mark, all of
it drawn by hand (measured drawing). Verdict is the owner's; nothing here has been shown.

Clips: idle 120 (watchman looks left and right), walk 72 (cell carried low, swinging late), attack 80 (side sweep, lands at 33),
lockup_warn 120 (4 ticks) + lockup_hit 30 (hit at 4) + lockup_recover 70, death 183 (lock breaks and drops, fire leaves, falls
face down). lockup_full is the three joined, ONLY for filming with the effects. effects/: mark (floor keyhole, 120) and cell (the
cell that drops on the marked tile, 54).
Rebuild: python <kit>/osrs.py build .  (body.py, clips.py) and  build effects  (OSRSKIT_LIMIT=1).

## Worse than the real peers, by part
- Build: 145 loose closed pieces (peers 2 to 5); plates and cloth are not one welded skin. 4,186 faces pass through each other at
  rest (peers at most 629): the client sorts by depth, so flicker is a risk at head, chest and shoulders. Faces are larger (median
  edge 42 against 17 to 31).
- Torso: stacked dark bands with lock, chain and two cloth strips on top; no calm, decided breast plate as Sol or Graardor have.
- Legs: short stacks of similar grey blocks; the knees barely read; from behind the cloak hides them.
- Arms: the sand wraps read as sausage rings; fists are blocks.
- Side view: pauldron and gauntlet cover the trunk, one round mass.
- Head: fire is still angular and can read as orange horns in a still; from the side the skull is mostly behind bars.
- Weapon: the cell lid is a flat dark square; the skeleton inside is hard to see at play size; a stretched chain reads as a bar.
- Values: darker and murkier overall than Sol; the iron is nearly one family.
- Motion: idle very slight, walk has little weight shift; motion was judged from frame strips, the .webp films were not played; the warning holds one body pose for 3 of its 4 seconds (only the cell and
  fire change); the kneel in the death hardly reads before he drops.
- Big attack: two cells are on screen at the hit (his own, then the one on the tile); no sound.

## check (check.txt): the BAD lines and why they stand
- 311 open edges: cone bases, blade and tube ends rooted inside other pieces. Not seen as holes in any view; not proven one by one.
- lockup_*: "skin opens 16%" at labels 73 = the cell, which is scaled up 1.55 on purpose.
- lockup_recover / lockup_full: about 1,100 more faces cross than at rest (cell passing close to body and chain). Not fixed.
- effects: mark about 1,500 and cell about 2,300 pixels against 172 to 998: a cage must be bigger than the player it closes on.

**26 December 2026: the attack was made again after the build** (`archaeology/W11-construction/strike`): `osrs.py struck trials/2026-12-22-boss-g-warden attack --hit 38 --after 31 --out trials/2026-12-22-boss-g-warden`, once. Whoever builds this piece anew brings the old attack back and must run it again, once.
