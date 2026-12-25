# Offcut: notes (creature-v)
## Brief (three written, one kept)
1. KEPT: "A filleted fish (head, backbone and tail) that has got up on its two side fins and haunts the cellar steps, snapping at ankles." Five words: fish head walking on fins. One tile, lvl ~20 (Offcut) and ~45 (Old Offcut).
2. "A mussel on bird legs whose two shells are its jaws."
3. "A lamprey that stands up like an inchworm, round mouth forward."
## Real peers looked at (look/study.png, study-new.png)
Rockslug 421, rock crab 100, crawling hand 448, pyrefiend 433, cave slime 480, grub, giant toad 15425, red crab, mantis, gull.
Seen: 260-720 tris, welded, 3-5 main paints, one strong silhouette, height 25-170; newer ones ambient 15-30 contrast 20-30.
## Blockouts (look/blk.png, blk2.png; blk/blk.py)
A walking mussel (distinct, weak face), B fish head on fins (face reads in all views), C standing lamprey (muddle), D walking barnacle (generic).
B2 = B with the filleted spine, ribs and tail: chosen. B3 = broad flat head: kept as the base of the old one.
Blind (look/sheet1, sheet2; Opus): judge 1 picked the real Rockslug (ours passed); judge 2 picked ours at 60.
Tells: walk static (blockout), identical pyramid spikes / repeated bones, hard paint bands, eye too loud.
## Rounds
- r1 first full build (src/body.py, own sculpt; look/r1.png). Identity reads in every view. Worst: too big beside real one-tile ones (108 high, toad 52), smooth dome from the front, 19 paints, 10 loose pieces, old one had a hook reading as a stick.
- r2 scaled (common .82, old .98), fewer paints, wider jaw, fewer teeth, no hook, ribs/crest grafted: graft made bad edges -> dropped. Ribs drawn out of openings in the backbone instead: welded, but merged into a furry wedge (look/r2.png).
- r3 backbone redone: short knobs, long bare waists, three thin rib pairs. Reads as bone (look/r3.png).
- r4 joints checked; clips written (src/clips.py): idle, walk (two fins alternating), attack (rear, gape, snap), defend, death. Tail went through floor (pitch sign backwards for joints that trail) -> off_floor() in every clip.
- r5 death on its side did not read as dead (round head): now belly up, gaping, fins limp in the air, spine flat. Attack lunge longer.
- r6 one skin: backbone out of the cut, tail fin out of the backbone, webbed feet out of the wrists, crest and lure out of the skull (loose faces 60% -> 20%, 18 -> 12 pieces). Arms had been INSIDE OUT since r1 (first ring inside the skull): found on the old one's dark feet; src/inside.py now tests it.
- r7 gill covers were invisible: pushed off the cheek, pale free edge. Lure bulb quieter.
- r8 group picture (src/group.py): at 512x334 common ~20 px, at a double-size client ~40 px (half a player). From the play camera the tall crest read as a hedgehog and hid the face: crest lowered and darkened, eyes tipped up, backbone a little stouter (look/group1 -> group2).
- Blind, full models (Opus, look/s3-s8): common passed 4 of 4 sheets (judges picked rock crab, rock crab, pyrefiend, rockslug), old passed 1 of 1 (picked crawling hand); rock crab is a weak foil, later sheets use harder peers. A miss proves nothing (blind.md).
- Blind, all sheets so far (look/s3-s8): common passed 4 of 4, old 2 of 2 (judges picked real crabs, pyrefiend, crawling hand, rockslug).
- r9 motion beside the giant toad: walk barely changed outline and attack never left the floor. Walk now bounces and rolls, fins lift higher; attack is crouch, rear and gape, pounce, snap on landing, hop back. Gills flare in the walk, one less tooth pair on the old one (16 -> 14 pieces).
- r10 backbone thicker (1.3 merged the ribs into fur again; 1.12 kept).
- r11 common snout longer and sloping: side view reads as a fish head now, was a ball with an eye.
- r12 paints merged to the peers' count (17/23 -> 12/13; pictures the same), old shrunk .98 -> .92 (160 -> 150 wide), death kept on the floor, leap made higher.
- Blind on final-shape models (look/s10-s12): 3 of 3 passed (judges picked pyrefiend, rockslug, pyrefiend). Totals: common 6 of 6, old 4 of 4 sheets where ours was not picked. Judges used: 11 of 12.
- r13 gill covers removed: invisible, one stray pale triangle, their flare never showed, and they caused the walk crossing. Gill line painted on the edge ring behind the cheek instead (common pale; on the old one pale read as a hoop -> fin red). Meat in the cut pale pink: the rear says "filleted" now.
- r14 death: elbow tied to the body's frame and the head rides up over its arm (nothing under the floor); old one's lure light gutters and goes out. r15 lure from emerald green to a pale yellow-green: reads as a light, not a gem.

## Hand-over: Offcut (lvl ~20) and Old Offcut (lvl ~45), one tile
Idea: a gutted and filleted fish (head, backbone, tail) that got up on its two side fins and snaps at ankles on the tide steps.
Old one: same 15 joints and clips, another body: broad angler head, underbite with long fangs, lure light that dies with it,
ragged sail, two barnacles, dark slate and fin-red.

### What is where
- src/body.py (both skins + skeleton), src/clips.py (all five clips), src/make.py (size per form: .82 / .92)
- src/group.py (the group picture), src/inside.py (limbs that came out inside out)
- common/, old/: asset.json, build.py, model.bin, clips/ (idle walk attack defend death), everything `osrs.py all` makes,
  and motion-* films beside the Giant toad. `.webp` are the films, `.png` the strips.
- group.png: five and a player on a quay, a cellar floor and a beach, at double and at true 512x334 size
- blockouts/: round 1 (mussel A, fish head B, standing lamprey C, barnacle D), round 2 (fish head B2 chosen, B3); blk/blk.py
- look/: rounds r1-r16, studies of real ones, blind sheets s3-s12 and final (answers in *.key.json), check outputs
Rebuild: `python osrs.py build common` (and old).

### Numbers (look/all-*.txt)
common 738 tris, 82 high, 120 wide, 140 long, 10 pieces, 12 colours | old 864 tris, 114 high, 150 wide, 169 long, 11 pieces, 13
Real one-tile peers: 297-607 tris, 44-112 high, 1-2 pieces (rock crab 12), 5-12 colours.
`check` BAD left: death only. 40 / 37 faces fold over (peers 32); 282 / 414 crossing faces in the roll (peers 99):
the limp fins pass through head and jaw while it rolls onto its back.

### Blind test (Opus, craft/blind.md)
Ours was not picked on any of the sheets after the blockout: common 6 sheets (s3, s4, s6, s8, s10, final), old 4 (s5, s7, s11, s12). On the blockout: picked
once of two (at 60). The later sheets use harder peers. Judges picked the rockslug, pyrefiend, crabs and crawling hand.
A miss passes nothing (blind.md). NOT run: an all-real control sheet (s13 is made, never judged; s9 too).
The last change (the old one's lure colour) came after its sheets.

### Worse than the real ones
- Form: still 10-11 pieces against the toad's 2 (jaw, teeth, brows apart). The backbone is a thin tube with prongs: from
  straight behind and at small size it turns feathery; on a pale backdrop the old one's nearly fades. Old is 150 wide on a
  128 tile, so two side by side overlap fins. Upper arm and elbow are lumpy, less clean than the toad's leg.
- Head: round; a fish profile only since the longer snout, and mostly from the side. Eyes are big flat rings, more comic
  than real OSRS eyes. From the play camera the common one's face is half hidden by its own forehead and crest.
  Gill is only a painted line. The old one's two barnacles read as pale pebbles.
- Paint: two-tone crest and grain make the common one busier than the toad or rockslug; old one has five colour families
  (slate, red, bone, green-yellow light, yellow eye) where real ones have two or three.
- Idle: gulp and one tail slap; the trunk barely moves between them.
- Walk: alternate fins with bounce and roll, but no squash or stretch like the toad's hop; the backbone sways as one stiff rod
  and the arms move at the same angle for long stretches. Footfall rule in `check` does not apply to two limbs.
- Attack: the leap is small beside the toad's; feet reach is over length for two keys (fin stops short); head stays level
  in outline, so at play size the jaw does most of the work.
- Being hit: a recoil on the spot, modest; the two forms look the same doing it.
- Death: the roll reads as tumbling rather than a flop with weight; fins pass through head and jaw; the belly-up end is a busy
  shape and the eyes stay bright until the fade.

### Not checked
- No film was watched playing: strips only. Real speed and smoothness are unjudged.
- Not put in a server; `export` not run. Turns seen only as `walk`'s small strip.
- Nobody but the maker and blind still-picture judges has seen it. Ready to show, not accepted.
