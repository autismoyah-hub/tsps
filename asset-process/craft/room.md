# Rooms and lairs

Read `METHOD.md` and `craft/object.md` first. For a boss's place go to "Lairs and arenas" after "Tone"; `ensemble.json`, tone and traps are the same for both. "Found 3 of 8" is explained in `START.md`.

    osrs.py scenery where lathe,workbench,anvil       real places that have these things together; or where one object stands
    osrs.py scenery real X,Y,PLANE [OUT.png]          a real place in the four play views, and what stands in it; --near: close by, from four sides
    osrs.py scenery ensemble FOLDER [--big diagonal] [--film]     your room, from its ensemble.json
    osrs.py scenery ensemble FOLDER --near 4,3        one tile of our room and what is round it, large, from four sides
    osrs.py scenery grounds [OUT.png] [5a4a30]        the game's ground paints with their numbers; the ten nearest to a colour. floors: the same for textures
    osrs.py build FOLDER                              runs its build.py (a room or lair has no asset.json)

## The order of work for a furnished room

1. **A real place with the same job, first.** Find it with `where` (name the tools of the trade), look at all four views and at `--near`, count what is there. For a chandlery that was the candle maker's cottage: timber frame, dark board floor, three walls of things.
2. **One hero, and the rest stock.** The hero (the one piece a visitor remembers) is ours; everything else is the game's own furniture of mixed origin, 6 to 10 kinds, used again.
3. **The whole room in blockout** from real ids and rough pieces, judged beside the real place. A piece judged alone says nothing about the room.
4. **Then our own pieces, one at a time,** each to the standard of `craft/object.md`. "Each crafted one at a time to create a perfect scene." (The owner.)
5. **Then the room again**, with a player in it, from all four views. Expect to change wall and floor tones here, not before.
6. **Beside a real one of its kind and size,** side by side, a strewn one among them (`craft/blind.md`).

**What is known.** The owner graded furnished rooms Strong (scribes' hall, observatory, armoury at the second try). In line-ups **stock furniture put there by somebody careless, with one odd thing in it, passes** (the Yeti's back room 2 of 7, a real one 2 of 7: `trials/2026-12-22-room-w-yetis-back-room`); the two rooms in which every piece belongs to one trade, `examples/scenery-chandlery` and `examples/room-figurehead`, were found 8 of 8. Use those two for their code.

## ensemble.json

- `room` [w, d] in tiles; its south-west tile is 0,0. `at` of a piece is ITS south-west tile, after rotation. `"shape"` and `"rot"` in a row stand one of the game's walls or corners: `craft/object.md`, "Where it sits"; 0 west, 1 north, 2 east, 3 south.
- `floor`: our own ground: `rgb` (blended by the client over ten tiles), `overlay` (a real floor id, sharp at tile edges: 4 = dark boards), `outside`. Or `"at": [x, y, plane]` to stand the pieces on a real map spot.
- `walls`: `use` one wall folder or id, `sides` "wnes", `doors` with a real door id (1535; for a place one works in or a fight leave the doorway open: `work check` and a server that does not know this door take it for a wall), `swap` to put a window or a braced variant at [x, y, rotation]. Corners come by themselves.
- Pieces outside 0..w, 0..d are allowed (trees, bushes) and not counted.
- Real objects cost nothing: barrels 362, sacks 365, crates 354 / 355, stool 1102, candles 202, shelves 1016 (`osrs.py study ID,ID --obj` shows them; a shelf turned the wrong way is two posts).
- **What hangs on a wall of the room's own has `"shape": 5`;** with 4 a window or net lies inside the wall, and a whole count was run on a room without its windows. It says IN THE WALL now and does not count them.
- It prints CLASH when two things share a slot. A tile holds one wall, one wall piece, one floor piece and one standing piece; the game keeps the last.

## Furnished rooms: the numbers (2,074 real rooms)

| | Real |
| --- | --- |
| Standing pieces per 10 tiles | workshop 1.1 to 2.8, library 2.2 to 4.1, kitchen 2.0 to 2.7, bedroom 1.7 to 3.3, temple 0.6 to 1.2 |
| Floor under furniture | 0.20 or more, well furnished 0.35 |
| Wall edges with something | 0.28 or more, middle 0.42 |
| **Different** standing things in a house of 30 to 80 tiles | 6 to 10, middle 7; 12 in one of ten (282 rooms) |
| Longest bare wall | 4 tiles |
| Things on the wall per 10 edges | 1.0 or more |

They ring an alarm for bareness and grade nothing: two rooms graded Strong miss half of them.

**What gives ours away: the furniture, not the walls.** Few kinds, used again, none finer than the hero (in seven real rooms at most 2 things over 400 faces, the largest 536; the Chandlery 3, the Figurehead 11, up to 2,012). The Yeti's room taken from 17 kinds to 9 (crates and barrels in threes, two like chairs, no lonely rug) went from 8 of 8 to 5 of 8 among the same rooms, and to 2 of 8 among plain boxes like itself (a real one 1 of 8). Still named: everything pushed along the walls, and a mask too big for its table. A plain box is 27 of 100 real rooms this size; bending the Chandlery's walls changed nothing.

- **Real walls to build with:** `scenery walls fence` (brick, drystone, railing ..) lists them by the game's own names, `study ID --obj` shows one; `scenery real X,Y,PLANE` lists the ids of a house you like; window and door pieces of the same set stand beside them. A rug is laid from half tiles whose turns follow no rule: copy a real one off that list.
- **A small thing on a table** (mask, lamp, tool) cannot be a piece of its own, a tile keeps one standing piece: put the game's own table into your model, `Model.combine([mine, scenery.real_body(ID)[0]])`. Tip a face or mask back to look at the camera, or it is a white lump from above.
- **Something comes again 4 to 6 times,** in pairs or along the walls. A room the owner had called sparse was graded Strong once one signature piece was repeated so. Judges name just that as ours when the piece is of our making and of the room's one trade (the Chandlery's four drying horses). Repeating plain stock (crates in threes, two like chairs) serves both.
- **Read `craft/laying.md` before the first piece.** A place is known by how it is laid. In short: things touch and lie in heaps, turned (`osrs.py scenery placing FOLDER` measures yours beside 200 real pieces and real cities; last and once): four of five things touch another, seven of ten stand in heaps of three or more against a wall or corner, clear floor lies BETWEEN the heaps, and no more than about 40% are turned the same way (our own five rooms: 57 to 81%). Out of doors the cities since 2019 have 16 things on 100 tiles, the old cities 9, one in ten set at 45 degrees (shape 11). Paths bend, floors and houses have cut corners, trees and rubble stand in clumps, never in a ring round a middle. The heaps stand at walls and in yards; a square has ONE knot of stalls and is else empty, a wood has clumps and clearings. **The measure only keeps you from being thin and stiff:** a town of ours filled until every number was right was still told from a real one by six judges of six, for things spread over its square. The surest heaps are the game's own, lifted whole with their turning.
- **The hero stands on the line from the door,** with a clear way round it. 69% of furniture touches a wall. Storage in heaps of two or three.
- **Leave the middle of one side open.** A path two tiles wide to every piece.
- 6 to 9 tiles a side is a house. 11 x 8 is a hall.

## Tone

- **Decide what is the brightest thing in the room, then take that brightness away from the walls and the floor.** Pale plaster swallowed pale candles; the same plaster smoked down from lightness 58 to 41 made them shine.
- Dark floor, middle walls, dark wall plate and footing. Texture on the floor comes from the client's own overlays: `scenery floors out.png` shows all 85 with their ids (4 boards, 51 polished boards, 11 cobble, 173 flags, 337 and 338 long slabs, 5 and 444 up water).
- Three or four wall variants, mixed. The same brace on every tile reads as wallpaper.
- Marks on the floor: small, near the floor's own tone, where the work happens. Big pale ones read as rugs.

## Look

Four play views: `behind`, `high`, `diagonal`, `side`. The diagonal is where rooms failed. Then ask:
1. Where does the eye go first, and is that the hero?
2. Does the near wall hide a tile you need? It hides about one row, as in every real house.
3. Is there a world outside? Never a floor in a void.
4. Is any corner cut off, any wall bare without a reason?

## Lairs and arenas

**There are two ways, and which one counts is the owner's to say (still open).** Until then: new lairs the first way; those that stand stay.

| | A. A real place, changed | B. A place composed by us |
| --- | --- | --- |
| What it is | a nameless place of the game with its own ground, cliffs and dressing, cleared in the middle, two or three things of ours in it | one great idea built from the floor up: a disc held by stone hands, the back of a giant ray |
| In line-ups | found 1 of 8 and 1 of 8 (a real one 6 of 18) | five of five found, 10 of 10; eleven more composed of the game's own paints and pieces 56 of 69 |
| Side by side, "which would you rather have" | 0 of 16 judges | 16 of 16, and over Jagex's own 6 of 6; yet all said A looks as if it had always been in the game |
| Against it | nine tenths of what is judged is Jagex's own work; it needs a nameless place that fits the boss | it is seen at once to be ours |
| Examples | `trials/2026-12-22-kinds/second/last-landing-3`, `.../mother-furnace-2`; in the open `trials/2026-12-22-whole-toothwalker/lair` | `examples/lair-ferryman` (the one to copy from), `examples/lair-sun`, `examples/lair-pelagios` |

The owner has judged none of them (of three earlier ones: "not bad think we could do much better").

    osrs.py scenery ensemble FOLDER --views behind,high,diagonal,side,wide,wide-diagonal
    osrs.py scenery ensemble FOLDER --stand      a player at eight points of the edge, looking in and out
    osrs.py scenery ensemble FOLDER --beside     ours over five real boss rooms, the same boss and cameras: look at this one first and last
    osrs.py scenery rings FOLDER                 light, contrast and faces a tile, ring by ring, beside the real ones
    real boss rooms, for `"real"` and `scenery real`: Eclipse Moon 1488,9632,0; Kephri 3551,5408,0; Nightmare 3872,9951,3; Sol 1825,3107,0; Zebak 3930,5408,0

### Way A, in order

1. **The sentence** ("1" under Way B): what the place did to him, and what it does at his special and at his death.
2. **Find the donor:** a nameless place with an open middle and a floor and stuff that fit him. Look at several with `scenery real`, and at the game's natural lairs (Zebak, Kraken, Scurrius, Obor): an empty ground of one hue, one kind of thing growing, one repeated wall.
3. **Bring it:** `T, U, L = ground.place((x, y, plane), 27)` (the middle tile and how far round it) gives ground, upper storey and everything that stands there, a row each: id, dx, dy, shape, turn, storey. Clear the middle BY NAME (`game().names('obj')`), not by radius alone: wall pieces, roots and cliffs reach into it and leave black holes. Take away what tells another story. `build.py` of `last-landing-3` shows all of it. A tile is `{'under': 62, 'over': 26, 'shape': 0, 'turn': 0, 'high': 104}`, every key may be missing; the map often gives no `high` (mostly under water): fill it from its neighbours before you reckon with it.
   **Ground paints blend over five tiles to every side:** a patch of mud two or three tiles wide is gone. What must have an edge is an `over`.
4. **Water:** set the land a step above it (`ground.bank`, 104 units over a tile and a half); the client's light draws the shore. The same room flat was found 4 of 8, with it 1 of 8.
5. **At most two or three things of yours, one idea.** Dark water with lamps as its only light was not named; candles, lilies, a boat, mushrooms and a bridge, one of each, were named by all.
6. **No figure of ours on the floor.** A half worked one is worse than none (paving in his outline 8 of 8, his sign in stone 6 of 6).
7. **The room sleeps as the game's and wakes as yours:** whatever is large and strange lies hidden until the special or the death. The river opens two eyes; the furnace's fire stands up out of the lava.
8. **Outdoors** (found 1 of 4, before 4 of 4; stone underfoot: "A paved yard", below): mottled ground with a worn path, rocks in clusters, other land in sight, heaving ground OUTSIDE the fight. A blue `rgb` under water bleeds into the grass beside it: the ground colours blend over ten tiles.
9. **The floor under the FIGHT stays flat to the unit:** a heaving one buried every mark on it, and nothing reported it. Film each warning in the place before calling it done.
10. `--beside`, `--stand`, `lair.fair` (`craft/encounter.md`, step 3), then blind, beside natural lairs if yours is a cave.

**A paved yard.** Fifteen real ones counted (`trials/2026-12-24-paving`, `compare.png`): ONE plain paint without a texture on 52 to 100% of the stone, middle 69 (505050 in eight of them; 787060, 746949); a second paint is another road or a house floor (the grey chequer lies INSIDE banks), never flags. Half the edge tiles are cut along the tile. What makes it old are pieces of worn earth lying on it (one tile in seven inside, in patches, one in four along the edge); what makes the green a meadow are tufts on two tiles of five, over two or three grass paints that blend. Less than one thing stands on ten tiles. Our two mistakes, both found (Old Leaven's yard 3 of 4): a green with nothing on it, and a modelled floor of our own flags.

    tile, rows = ground.yard(paved, stone='grey')     paved(x, y): is this tile stone. grey falador pale varrock sand brown; `osrs.py calls yard`
    L.save('Yard', land='land.py', more=rows)         the pieces; `tile` goes into land.py

Let the grass come INSIDE the wall, between roads three tiles wide: the cut edge must run through the picture (`yard.py` there). No judge has seen it yet.

**The creature as part of the place** (`trials/2026-12-23-whole-crossing`): his sleeping pose cut into floor pieces on plane 1 under the map's bridge flag (`flags` in `Land`), each piece carrying its neighbours' faces unseen so that the light runs across the cuts. Asleep the place was found 0 of 7 (its donor 0 of 7); beside five real lairs 4 of 5 judges would rather have it, and all five said that awake it was no arena. **An arena is one ground from wall to wall AND an edge that closes behind the boss:** bare ground alone 1 of 6, ground and ring with the river running through 1 of 6, both together 4 of 8 (a real open-air place 3 of 8); a tall single thing is not needed. **Asleep the game's, awake ours, by swapping:** the server changes the game's own grass into our ground and back (`lair/changes.json`), outward a wave a tick, the wall with the roar. Ask that early. 50 tiles of land all round, or the far camera sees a black edge. Walked on live (`craft/server.md`). Against: nine tenths of the place is Jagex's.

**The floor of an arena says what happened to it** (`trials/2026-12-23-unshorn`): scrapes toward him where the turf was dragged off, rags of his wool, the field rolled up like a carpet round the edge. "Bare brown floor" was the worst of it for four of five judges, after it for three. *Against:* one judge.

**A hole in a floor is a picture of a hole:** this client does not draw what lies under a floor. Best so far: water of the sea's own colour, black only at the edge, wide enough to be seen on every side of him, whole pieces of the floor pushed up on their outer edge. Still named the worst thing in the picture by 9 of 10 (`trials/2026-12-23-one-that-got-away`). Let him come from where there is a real drop: a quay, a stair, a well with a wall.

### Way B: a place of our own

In this order; each number is explained below: the sentence (1), three blockouts of one giant thing (2), light and detail by rings (3), the floor (4), the edge (5), wall and carving (6, 7), what moves and changes (8), the way in (9). Numbers marked M are measured on real boss rooms, 22 of them ring by ring; the rest is what worked in these lairs. What gave all five away: one round modelled disc for a floor that ignores the square tiles, with the same big thing set evenly round the rim (`trials/2026-12-22-kinds/pictures/all-lair.png`). Let the game's tiles show, and make the edge crooked.

**1. Say what the place DID to this boss, or for it.** "A round hall with pillars" is a floor plan. "The drowned moon still holds, in eight stone hands, the disc on which the sun was kept; he has torn himself out" gives the edge (hands), the focal piece (her face), the floor (the mould he left), the damage (fingers torn off, old burns), the end (she opens her eyes). What does not follow from the sentence stays out. **The boss's own outline used once more, by the building, is the strongest link there is: show it in the first blockout.** In the Ferryman's place (`examples/lair-ferryman`) the island where people waited for him is the back of a far greater ray, asleep; its tail is the way in, two mounds behind him are its eyes, and they open when he stands up. Sentence and outline together, in the first quarter of an hour. Another maker came to it after fifty rounds of lamps and wheels (salt faces in the wall, hands over their eyes, that open them at his warning), and it changed the place more than all the rest.

**2. One thing far bigger than the boss, seen from every side.** Block out three places whole, with him and a player in them. Of six blockouts the two chosen were known in the first second from ALL four play views; those with one fine wall lost, because two views do not have it and the boss stands before it in the third.

**3. The rings (M).** Distance in tiles from the edge of the fighting floor; middle of 22 rooms, their middle half in brackets.

| | middle | last two of the floor | first beyond | 2 to 3 out | 4 to 6 out | 7 to 9 out |
| --- | --- | --- | --- | --- | --- | --- |
| Light (0 to 255) | 61 (37-92) | 57 | 42 (34-60) | 35 | 27 | 20 |
| Contrast (p90 less p10) | 24 | 22 | 57 | 56 | 45 | 33 |
| Faces a tile | 10 | 22 | **104** (43-296) | **93** (37-140) | 41 | 29 |

- **Light falls outward, detail peaks at the rim.** A calm lit floor, a rich darker rim, then the dark. The whole place takes 85,000 to 124,000 faces in 53 x 53 tiles; Pelagios' lair had 19,000 and looks thin beside them.
- **One hue fills 61 to 87% of the picture.** The boss is the second colour: take the ground's hue from across the wheel (red and gold on blue green).
- **The one vivid colour lies in the seam** where floor meets wall, a band 1 to 3 tiles wide, and is a liquid or a growth: lava, blood, slime, ice. Paint it as 6 to 8 thin bands, each a step darker outward from whatever stands in it: that is what makes it glow.
- Litter thickens over the last two floor tiles (94 to 113 faces a tile in the Moons' rooms), hardly any in the middle.
- Size: short side 3 to 4.7 boss widths, 16 to 24 tiles; symmetric; nothing standing inside; the way in on the axis; boss and floor 13 or more apart in light.
- **Paint that fall of light in rings:** each course of the floor 1 to 3 steps darker than the one inside it (37 in the middle, 31 at the edge), the rim 28. Floor pieces with `contrast` 70 (a high number flattens the light), not 10: every stone then has the same tone. But keep the giant thing at the rim 20 steps lighter than the floor: darkened to the rule it was lost.
- The world beyond is darkness, or ground 25 to 40 tiles deep. Tree tops as one dark roof of domes; single palms on bare ground look poor.

**4. The floor.** The safest is the game's own ground tiles, out of doors laid as above. A floor of our own is ONE welded sheet of ground and figure, the joints cut or painted in it: `scatter` sorts pieces by their middles, and marks and slabs that land in different objects eat one another. (Slabs cut one by one gave the Lair of the Sun away 6 of 6.) A figure must be worked like the real ones, in two or three tones with a rim and wear, or be left out. Put it beside the five real rooms above: their figure is read in one second (a sun, a star, a plain court), because nothing else is on it. A net of joints or cells over the figure drowns it. One figure as large as the room, two or three steps darker than the stone and sunk 13 units; the middle under the boss is part of it. Large stones (1.5 to 2 tiles), joints 1 unit, all paints within 3 steps of lightness: every lit edge counts as noise where a warning must be read. One stone in fourteen broken. Moss runs ALONG the joints; round tufts look like fallen leaves. Leave the ground under your own floor unpainted.

- **Figure and one mass first, the numbers after.** One hall twice (`trials/2026-12-22-lair-mine`, 447 pieces, a net of cells over the figure; `trials/2026-12-22-lair-ae-salt-hall`, 163, five rivers, eight large faces): the second reads at once. It lacked stone: a figure on nothing looks like a sticker, slabs belong UNDER it, within 3 steps, and detail at the rim. On a darker floor a dark boss needs 13 steps from it; look from behind him.
- Hide, cave wall, flesh: `p.skin(rows, col, away=...)` is one smooth sheet; `plate` and `stone` are for masonry. The ground's own slope looks out under a floor that is not round: pull the raised part .85 tile in.
- A state that a film or a server swaps in needs its line to end in ` - sync`, or its clip begins at a random frame. Look at three moments of every state.
- `rings` and `--stand` measure on a circle: on a floor of another shape read them loosely.
- Ground, outline and figure go into ONE model a cell with face priorities 1, 2, 3; as separate objects they eat one another.

- **The floor's outline decides whether the fight is fair:** wing tips three tiles wide and a fall that covers five and a half: `lair.fair` (`craft/server.md`, "A whole encounter") before the edge is finished.

**5. The edge.** Something giant that reaches over the rim beats a wall of props. A change of level (128 is enough; it hides one tile of what lies behind it on the far side) and the wall well back.
- A thing may be **60 + 128 high for each tile between it and the last tile a player can stand on.** In a round lair the camera turns: the rule holds all round. At the far side only the lowest 350 to 500 are in the picture: put the face or lamp there.
- **Lean the focal piece back 45 degrees.** The camera looks down 45: a leaning face meets it squarely, an upright one shows its brow.
- On the camera's side of the way in nothing taller than ferns for 8 tiles outside the wall, or the player walks in behind a tree.
- A lamp at the rim is bright from behind too and becomes the brightest thing on the camera's side: glass on the inner side only, smoked outward.
- Two or three heavy masses repeated make an edge; faces, wheels, lamps AND timber make a crowd.
- Shade is paint: a dark see-through patch under what is heavy (alpha 150 on stone, 206 on water).

**6. The wall tells it again, small.** Looked at beside the Eclipse Moon's and Amoxliatl's at one enlargement; 98 tiles round took 54,000 faces with piers, niches, falls, roots and ferns.
- From the water up: a plinth in the colour of the seam (the liquid lights the foot of the wall), a course, a ledge, a **frieze** 1.1 tiles high, a ledge, three courses, a broken top. Four pictures repeated (hand, sun, hand, moon), one to a tile, 8 to 12 out of a sunk slab, one paint 8 to 14 steps lighter than it. Every fourth one gilded, every twentieth slab fallen out.
- **Stones stand upright**: half a tile wide, 90 high, widths 0.6 to 1.5, the lower edge 6 to 14 further out than the upper (shingles), joints 1 unit on a core only 6 to 10 darker. Lying bricks a tile long look like a garden wall.
- Depth of three kinds: piers 118 deep every 45 degrees, niches 0.85 tile deep with one pale thing in them, and two or three places where it has fallen in: earth behind, a heap whose stones LIE ON a slope (make the slope first), roots down through the gap, ferns.
- **Half of a round wall is black** because the game's light comes from one side. Give each eighth its own `ambient` (0 north to 40 south-west, `sided` in the example) and hide the change behind the piers. Aim at a median of 35 to 45 all round. The same for giant hands.
- Carve a frieze in the plane of each slab, not round the ring: at a corner of the wall half a moon sinks into its own slab.
- Close the top of the wall to the ground behind: from the way in the camera looks down behind it.

**7. Colossal carving.** Hands and arms: rows of hewn blocks (`stone`), three to a finger, 60 faces each. Then what makes them carved and not bars: bones of two stones with the joints out of line, knuckles, a ring on one finger, one sign cut into the back, a cuff with a band of teeth, courses with a stone gone and a dark core behind. A face: ONE smooth mask in one paint, and eyes, brow, nose, lips as carved pieces laid on it. Painting a grid by its slope gives a mosaic. A sleeping eye is an arc that hangs down with a dark lash line; an almond of colour is an open eye.

**8. It lives, and the fight changes it.** Three or four slow things at the edge (tears, rings on the water, lights; 128 to 240 cycles), one of them on the focal piece. Attacks leave a lasting mark: an animated object that takes over from the effect while that still glows (effects cannot loop), then a cold one. A second state for the death, and as a MOVEMENT: `put(.., rig=, states={'waking': 'waking'})` with a clip that stays in its last pose (`loop_frames=1`).
- Eyes: a lid folds away by a scale of up AND back about the crease, whatever way the face leans. 140 cycles, with a tremble and a stop half way.
- Something very large moves once in 20 seconds and for 2: four fingers one after another.
- A cold mark: thin lines (brow, slit eyes, teeth) in a ring with rays, soot at alpha 180, cracks, moss. Filled dark eye holes make a skull of any face. Upright for the camera that looks north.

**9. A way in that is part of the idea.** Walk it with the camera on the player.

**Building it.** `osrskit.lair` (`osrs.py calls lair`): draw everything in one space, in units **from the MIDDLE of the room** (what you place by tiles counts from its south-west corner), `scatter` cuts thousands of stones into pieces of 3 to 5 tiles, `put` places whole ones, `state` writes another form. `plate` is a stone on any plane, `stone` a hewn block, `pane` a flat shape that faces where you say.
- Two flat paints in one model lie edge to edge, never one on the other: which one is seen is chance.
- An actor that plays an idle as an action does not walk. Leave it out before a walk.
- No face longer than a tile under or behind small ones: from near by the huge face is painted over the stones that lie on it.
- The client keeps five standing pieces on a tile and finds a piece by the tile it STARTS on: two that start together swap animations. `Lair` sees to both.
- A steep step in the ground is ugly and black: cover it. Colour a tall smooth surface in tongues, not in cells.

**Not proven:** how a large relief floor sorts under actors in the official client (the Nightmare's lies one plane below the fighters: do that in a map). Nothing here sets which tiles are blocked.

## What was disliked, and the cure

| Said | Was | Do |
| --- | --- | --- |
| "Very sparsely decorated and object placement seems without reason" | too few, no groups | the table above; next try was "About right" |
| "Each crafted one at a time to create a perfect scene" | one block of scenery in a void | a kit of pieces, a world beyond |
| "halls especially and flooring in general could use improvemnt" | flat corridors | give the floor a pass of its own: slabs of three sizes, sunk joints |
| "not bad think we could do much better" (three lairs) | no more was said | likely: a flat disc in the middle, repeated panels, no focal piece |
| "Concept not shown" | a render alone | show the blockout or concept and the real place beside it |

## Traps

- A map square needs free squares round it; the kit finds one. The ground darkens within ten tiles of the square's edge: a room bigger than about 40 tiles needs a second square.
- A piece placed with a shape it has no model for is not drawn; `ensemble` says NOT DRAWN.
- Pieces within 3 tiles of the camera lean and grow. Keep them low.
- Floors made of floor pieces lie 12 to 22 above the ground: effects must be lifted (`"height"` in `craft/effect.md`).
