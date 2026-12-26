# The Grasping Sun (boss-i)

**Brief.** The stone sun from a buried jungle temple, whose rays are arms: it walks by turning like a wheel, hand after hand, falls face down on whoever stands before it, and lies down at last as the carved floor it once was. Five tiles.
The one strange thing: the rays of the sun are ARMS, and the wheel really turns when it walks.

Three sentences tried:
1. (B) A starved giant carries his own jade death mask before him like a door; round the back you find how small he is.
2. (A) The temple itself gets up: a stepped pyramid on two long arms whose stairway is its tongue.
3. (C) The sun above. It has its own way of moving, its own fall, its own death, and a second face behind.

**Peers looked at** (study/a.png, b.png), newer models first
- Ba-Ba 11778: hunched, wedge, skeleton rear. Dark/ochre big fields; tiny pale face in dark brow. Head a third of the front view. Paws far ahead. Rear changes material (bones).
- Doom of Mokhaiotl 14707: two giant half-faces for arms. Few planes, eye one pale slit in a dark red mask, mouth a third of the face, teeth few and large. Closest to a "big face" in the game: my face must not be a red demon mask.
- Elidinis' Warden 11761: stone + gold + red, zigzag trim along edges, broken hull; one bright red heart.
- Sotetseg 8387: 13 colours do everything, red only at tips (claws, thorns).
- Muspah 12077: arms as props, long, elbow high; see-through blue crystal over pale body.
- Callisto 6609: 936 faces, calm planes.
Forgotten otherwise: claws and hands are BIG (a fifth of the arm and more); the bright colour sits at the tips; nothing stands square.

**Blockouts** (block/board.png). C wins at first glance: "a sun whose rays are arms" is readable in the front, front three-quarter, rear and even top row, and no peer has a radial outline. B is a good second (very clear face) but is a man with a thing, near Doom of Mokhaiotl's faces and near Akkha's shield. A reads as a house with arms: a joke.
Wrong with C: spidery (thin long arms, small disc), 941 wide against 450 to 850 for peers, flat from the side, rear is an empty plate, face like a smiley. So: disc bigger, arms shorter and thicker, a second face behind (the moon, asleep), roots torn from the wall trailing behind for length, no cartoon brows.
Never bend all arms the same way round: a pinwheel of bent arms is a symbol nobody wants. Elbows mirror or go fore and aft.

| round | changed | picture showed | worst now |
|---|---|---|---|
| block | three ideas, 300 to 1,500 faces | above | above |
| 1 | whole boss: wheel, face, eight identical arms, moon face, roots; rest pose = the stance, baked (2,951) | reads as a sun with arms at once, beside peers | jazz hands (wrists droop), grin, rear dull |
| 2 | upper arms up and open like rays; mouth turned down | sunburst outline holds in all views | teeth not drawn (loose sheets wound by chance) |
| 3 | `decal`: teeth, two red bars under each eye, zigzag in the band, one crack over the left eye; roots uneven | the face can be read at play size and holds beside Doom and Ba-Ba at x5 | rear an unlit grey plate |
| 4 | moon in silver with turquoise lids, red band behind it, roots with side shoots (3,178) | gold sun before, silver moon asleep behind: the rear is a find | does not move yet |

Plan of motion: ring turns 45 degrees a step, so arm k ends where arm k+1 began and the loop closes (all arms and points of the ring must stay identical; damage only on the hub). Big attack: eight lights go on round the ring, one every half tick (the clock of the warning), then he falls face down on the tile. Death: spins down like a coin and lies face up as the carved floor.
| 5 | light 35/70 (an arm that turned a place on carried its dark side with it and popped at the loop); band of the ring repeats every 45 degrees; walk (one step 44), idle, attack, warning, fall, death | the wheel turns as he walks; the fall like a door shows the moon; the death spins down like a coin | roots 100 to 280 under the floor, hands short of their mark, shadow left behind in the leap |
| 6 | shadow on its own joint; roots laid along the floor in every pose; hands planted 5 higher; strike nearer; end of the death flat with arms sideways | see reel | arms at the end of the death still 20 to 45 in the floor; no effects yet |
| 7 | big attack as one picture ("a sun sets on your tile"): `noon` (dark sun on the floor, its eight points light on the clock of his ring, a ring closes), `sunset` (fire pressed out between his hands, slabs), `print` (his face left in the floor, cools). The fall moved into the last 8 cycles of the warning so that he lands on tick 4 | reads from both cameras and on both floors; the print is seen only when he lifts | white specks through the gap round the hub when he lies face down; warning's face chopped by its own dark disc |
| 8 | hub got a side wall; dark disc cut into rings, face 14 up | fixed | arms: is the paint too even? |
| 9 | arms darker (oxblood 15 to 19, saturation 4), stone darker, moss on the crown where the gilding is gone, a sprig out of the crack | heavier, nearer to Yama's weight; face stays brightest | hands |
| 10 | fingers in two joints with dark nails (they were white feathers); arms kept out of the floor in the death; fewer keys in idle and death | hands read at play size like Ba-Ba's paws | see below |

Kept out: a chipped rim or a broken point on the ring (the walk loop closes only if all eight arms and points are the same; damage is on the hub: the crack and what grows from it).

## Files
`shape.py` draws him straight out about the middle of the wheel; `stance.py` bends the arms into the stance and bakes that as the rest shape (so the client lights the stance, not a star); `clips.py` moves him; `build.py` runs them. `effects/build.py` the big attack. `block/` the three blockouts. `strip.py` lays film frames side by side. `rounds/` earlier boards.
`warn` (120) ends in his fall; `slam` starts on the landing, play them back to back. Strike of `attack` at cycle 31. Effects: `noon` at 0, `sunset` at 119, `print` at 121, all on the tile three from his middle.
Joints 44: body, hub (jaw, tongue, three roots of two), ring, eight arms of four, shadow. Fades: eyes, eight ring lights.
| 11 | idle: the four open hands close on nothing, one after another round the wheel (he looked frozen) | he grasps | |

## Worse than the real ones (only the maker has judged this)
- **Cleanliness.** Beside Ba-Ba and Yama he looks new: gold, turquoise, red, white, silver, each flat and pure. They have 25 to 50 tones that run into each other; he has 31 and most fields are one. Moss, crack and sprig help from above, little from the side.
- **Arms.** Decided at elbow and forearm, but the upper arm is still a smooth bar of near-equal darks; no shoulder muscle, it just comes out of a socket. Yama's shoulder has five planes there.
- **Side view.** He is a wheel: from the exact side he is thin, the face shows only nose and brow. Real peers have their best view there.
- **Moon face.** Fewer planes than the sun (about 60 faces); brow and cheeks are big four-sided panels.
- **Roots.** Bent rods; they do not hold the stone, they are stuck to it.
- **Pieces.** About 120 closed or open pieces against 2 to 5 for the newer peers. No flicker seen in the films; not looked for in a live client.
- **Size.** 816 wide with the arms, more than five tiles (640); the disc itself is under three. Muspah is as wide.
- **Walk.** On the spot turn uses the walk and the hands slip then. At each step's end the arms take their first light again: a small change of tone if you look for it.
- **Attack.** The two hands come down close in front of him (about 260 out, fingers 360); a player on the next tile is only just reached.
- **Death.** Thick to the end: he stops at about 38% of his height (peers 14 to 24%), because the moon is under him and the sun on top. The eight arms at the end lie bent alternately, a little like a crab.
- **Effects.** Three times the area of any real peer measured, because the blow covers 3 x 3 tiles; the closing ring is thin. The print's face always reads from one side of the world, whichever way he fell.
- **Idle cuts** into other clips by up to about 60 units at the fingertips (35 is the advice).
- **Export.** Clips take about 40% of a server's login budget. Not tried on a server.
- **Missing:** a second attack style, run, stagger, phase change, sounds, his room. The moon face is asleep: opening its eyes would be the second phase.

**22 December, evening.** A real creature laid under the fall (warn, slam) (`osrskit.onto`, last lines of the script); names, lengths and hits as they were. The pictures and reels here still show the old movement. `trials/2026-12-22-moves2`

**26 December 2026: the attack was made again after the build** (`archaeology/W11-construction/strike`): `osrs.py struck examples/grasping-sun attack --after 44 --on 5 --out examples/grasping-sun`, once. Whoever builds this piece anew brings the old attack back and must run it again, once.
