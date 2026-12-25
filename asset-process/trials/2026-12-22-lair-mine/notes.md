# The lair of the Weeping Seam (night of 2026-12-22)

**Idea:** the miners keep him lit: a pan of salt standing in his own brine, ringed by great lamps on winding wheels, while the salt running out of the walls has taken his shape, hands over its eyes.

What follows from the sentence
- **lamps:** the lantern and hoist on his back, again and far bigger: four on half-drowned wheels, the mother lamp on a headframe in the mouth of the old working. They go out when he means to weep.
- **his likeness:** eight faces of salt in the wall. Their hands part and their eyes come on with his warning; when he dies their hands drop, their eyes shut and their brine stops.
- **floor:** the pool he has wept, under him, and five runs from it to the brine (the brine is his tears); round them the ring his knuckles have worn crawling blind.
- **the miners:** rails and tubs of the rose salt cut from him, their plank walk, old timber with lamps far off in the dark, a timbered gallery to come in by.
- **death:** what is left is a hill of the salt benches from his back, the hoist fallen across it, two small hands of salt.

## Hand-over
| File | What |
| --- | --- |
| `beside.png` | ours over Eclipse Moon, Kephri, Nightmare, Sol Heredit, Zebak: same boss, player, six cameras |
| `edge-beside.png` | the player's eye at the edge (looking in and out), over four real rooms |
| `edge.png` | `--stand`: a player at four points of the edge |
| `room.png`, `room-x2.png` | the six cameras, and behind at x2 |
| `all-round.png` | the game's camera at eight turns |
| `near.png`, `faces-states.png` | close looks; one face shut, open, at rest |
| `fight.mp4`, `fight.webp`, `fight-moments.png` | walk in, warning, flood, salt, sweep, flung tears, death, the hall going to rest |
| `rings.txt`, `rings-top.png` | rings beside 22 real rooms |
| `block/three-places.png`, `block/A,B,C` | the three blockouts |
| `rounds/` | one or more pictures of the rounds |

**Sources:** `parts.py` (everything, drawn where it stands), `build.py` (cuts it into `pieces/`, writes `ensemble.json`), `palette.py`, `land.py`, `film.py`. Pictures: `see.py`, `round.py`, `beside.py`, `beside_edge.py`, `wallsee.py`, `states.py`, `sortsee.py`, `light.py`. Run with `python <frozen>/kit/osrs.py run build.py` from this folder. `boss/` is a copy of the given boss (the original was not touched).

**In numbers:** 447 pieces placed, 417 models, about 76,400 faces, largest model 2,216 faces. Not placed, for a server or the film: `pieces/scar` (the salt the flood leaves) and `pieces/remains` (spawn rows in ensemble.json). States: `open` and `rest` on the faces, `dark` on the lamps. Flood effect lifted 6. Boss against floor, median light: 49 to 53 against 66 (the chapter asks 13 or more apart; from the diagonal 17, from behind 13).

## Rings, ours beside the real
```
                      middle      in 3-4    last two       out 1     out 2-3     out 4-6     out 7-9
light   ours              66          71          83        79 >          56          43        37 >
        real              61          62          57          42          35          27          20
spread  ours              25        25 >          25        99 >          62        83 >          52
        real              24          16          22          57          56          45          33
faces   ours              15          20          36          89          67       135 >          29
        real              10          10          22         104          93          41          29
faces in all: 76414 (22 real rooms: 44,000 to 385,000 in 53 x 53 tiles, middle 92,000).  < > : outside the middle half of the real ones
```
Outside the middle half of the real ones, and why: beyond the floor's edge the hall is lighter, more contrasted and busier than theirs (the vivid brine, the faces, the timber). The world beyond is not dark enough and carries too many faces at 4 to 6 tiles out.

## Worse than the real ones (only the maker has judged this)
- **The floor figure is thin beside theirs.** The pool and five runs can be drawn from memory, but the salt round them is a fine grey net with a ring of faint prints: busier in line than Zebak's sand or Sol's, and weaker in colour than the Eclipse sun or the Nightmare's inlay. He covers much of the pool.
- **The edge is crowded.** Faces, wheels, lamps, posts, walk and crystals within a few tiles. Real rooms repeat two or three heavy masses. At play size the far wall is a tangle between the faces.
- **Colour is thinner.** Grey floor, teal, brown. The real rooms' accents (lava, green inlay, painted columns) are stronger and larger.
- **The faces are one face eight times** (two leans), a smooth bulb with square stick fingers. No Jagex statue is that plain close by, and from far off they can be read as pale sea creatures before they are read as him.
- **The near side.** The two winders and faces next to the camera fill the lower corners with dark timber, lamp backs and pale fingers. Standing on the last tile of a diagonal with the camera straight outside it, a winder's mast covers the player's legs.
- **The mother lamp** is not commanding enough from due south: he stands in front of it and only its upper half shows.
- **The rock** behind the walk is random dark lumps; the cut courses can read as brick strips. The real walls (Eclipse) are one crafted surface.
- **The film:** the camera is scripted; his walk is three tiles; the dark at the warning is read on the lamps and faces but the floor itself barely dims (the game's objects cannot dim the ground).

## Not done or not checked
Not seen by the owner. Not tried on a server or the official client; blocked tiles not set; the floor is made of standing objects (in a map it should lie one plane below the fighters). State swaps, despawns and timings exist only in the film script. 447 placements and 417 models are several times what a real arena uses (stones are cut per place instead of turned). No sounds.

## Blockouts (block/three-places.png, sources block/A, B, C)
A lamps (ring of great hoist lanterns), B wheel (brine works), C benches (terraced quarry like his back).
Chosen A: known in the first second from all four views and the idea is his (his lantern, his dark). B's troughs read as a fence; C was one ring three times over. From B the great wheel, put behind each great lamp.

## Rounds
| | changed | picture showed | worst then |
|---|---|---|---|
| block | three places | A | flat one-green everything |
| 1 | whole hall: 50k faces, salt-pan cells, handprint ring, shelf with rails, brine bands, wall, four winders, lamps | idea reads at once from six cameras | floor too light (80 against 61), far brine hidden by the shelf, tubs' heaps read as faces |
| 2 | floor two steps darker, water 76 instead of 128 under the floor, wall back to 15.5, tubs refilled, rock in the dark | brine is now the vivid seam all round; boss stands off the floor | wall is stacked dull blocks; floor hexagons read as tiles or scales, not salt |
| 3 | floor redrawn as a salt pan (irregular cells, raised pale ridges), fatter hand prints, eight weeping seams with sliding drops, thinner wheel, thicker strata; scar and remains pieces for the fight | floor now reads as cracked salt at once; seams read as water in the wall; lamps dark at the warning reads from everywhere | palms and fingers apart (splats), wall from wide a ring of equal blocks, figure in the floor weak beside Eclipse/Nightmare |
| 3b | fingers joined to palms, lamps less white; first board beside five real rooms (rounds/r03-beside.png) | in their company: same camera framing, boss parts from floor; ours has the most light on water | rings: floor 69 (real 61), out 1 light 69 (42) and spread 111 (57): brine too bright; no big figure |
| 4 | miners' walk along the face with rail, ladders, small lamps; rose vein in the rock; a worn ring in the floor; wet centre / worn ring / dry crust | a mine, not a cave; the ring figure barely read, prints vanished into it | prints weak; tubs' rose heaps read as pigs' heads |
| 5 | prints darker, floor zones further apart, tubs heaped with many small lumps, drowned tubs (black squares) gone | prints read as huge hands from every play view: the blind crawl is told by the floor | wall tops from wide: flat lids, a heap of boxes |
| 6 | pointed crooked crowns on every buttress, rose-red crystals on some, denser rock beyond; floor contrast back to 24 (real 16-24) | wide view is a cavern | — |
| 7 | salt rubble flat-shaded; what is left of him rebuilt as the benches of salt from his back with hoist, lamp and two hands; the way in carried on as a timbered gallery | the remains read as HIM; no void under the camera on the way in | lamps plain close by |
| 8 | lamps and wheels a sixth bigger, roof ridges and finials; tubs all loaded; salt pushed up before each palm and finger | prints pressed in, lamps carry the far corners | prints read as paws |
| 9 | fingers a third longer and spread, loose strokes replaced by three knuckle furrows behind each hand | hands again | — |
| 10 | a white salt lip round the floor, rails darker, inner brine brighter | floor edge framed | floor the same teal as the water, and close to the moon hall's stone |
| 11 | three other salts tried on one board (scratch: neutral, blue, ivory); neutral pale salt taken | boss and rose salt stand off it furthest, the brine is now the one vivid thing, nothing like the moon hall's palette | — |
| 12 | floor salt one step down, winders' braces and thick legs thinned | five real rooms on one board: ours holds its own at play size | the floor has a ring of prints but no whole figure |
| 13 | five wet runnels from where he weeps to the brine: the brine is his tears | one figure as large as the room, and the idea is in the floor | — |
| 14 | the seams and drips run dry when he dies; player at four edges: never hidden; near lamps too bright, west post in the middle of the view: glass two steps down, side posts lowered | lamps still the brightest thing, no longer the only one | — |
| 15 | first full film of the fight | (see below) | |
| 16 | boss crawls out to meet the player; remains stand up as he fades | the film has walk, warning, flood, death | — |
| 17-18 | great rose crystals growing from the seam, away from the adit | the wall belongs to him too; warmth in a cold wall | two crystal clumps by the adit read as tongues (moved) |
| 19 | a timber portal where one comes in | the way in has a mouth from inside | — |
| 20-22 | each great lamp throws its light on the salt's edge, gone when the lamp is; three tries at the tone (olive, rust, soft steps) | at the warning the floor's four warm patches die with the lamps: the whole hall darkens | — |
| 23 | the four wheels made colossal (7 tiles across), half sunk in the brine, turning with troughs that spill; what dips under is faded out | huge, but a brown heap lost against the gallery | rim, troughs and spokes in one tone |
| 24 | one bold pale felloe, heavy dark troughs every thirty degrees, spokes between | four great circles round the hall, known from every camera: the one thing far bigger than him | — |
| 25 | the track kept only where tubs still stand, fewer and bigger clumps of crystal, half the chips, ridges one step quieter | rim calmer, more brine showing | — |
| 26-27 | player and boss put against the diagonal pieces from eight sides: hidden behind jibs and lamps; wheel a tenth smaller and further out, lamp lower and further from the edge, jib below the line of sight | seen from all eight; from straight outside a diagonal, standing on the last tile, the legs go behind the mast top | — |
| 28 | salt on walls and ledges from teal to white | the curtains read as salt that has run, not as waterfalls; the brine is the one vivid thing again | — |
| 29 | lantern flames drawn as two-colour flames (they read as a UI arrow) | — | — |
| 30 | two lamps at the mouth of the old working | the axis ends in light when he steps aside | — |
| 31-32 | great lamps a little bigger, glass brighter, flame soft | lamps the brightest thing again | a strong orange flame read as a water drop |
| 33-35 | the lamplight on the salt made its own object (the lamp model reached four tiles past its square); as floor decoration it was hidden by the salt pieces, as a standing piece it shows | gone with the lamps at the warning, back after | — |
| 36 | player's-eye board beside four real rooms; the great lamps shaded to the outside, inner brine one step down | near lamps no longer the brightest thing in the player's eye | near-camera lamps and wheels are still big brown-and-amber blocks in the lower corners |
| 37-39 | the face of the mine behind the walk recut as courses of hewn salt with a rose seam through them; the rough rock moved back | the wall is built now, and the seam of his salt runs unbroken round the hall | — |
| 40 | runnels in the brine's own colour; lamplight on the salt paler | the floor has one figure that says the idea: five runs from where he stands to the brine | — |
| 41-42 | old timber with a few lamps high in the dark, stood on ledges; rock carried out beside the way in | the mine goes on; frames with nothing under them read as floating signs (fixed) | — |
| 43-44 | film camera raised for the walk in | — | — |
| 45-47 | THE MOTHER LAMP: on the axis, a lantern wider than two thirds of him on a headframe with its wheel, over the old working's mouth; dark last of all at the warning | the hall has its one far thing; from the diagonal it is the first thing seen after him | from straight south he stands before it and only its upper half shows |
| 48 | the mother lamp stood on the last tile's doorstep and hid the north edge: moved from 11.5 to 13.75 tiles into the mouth of the old working, smaller, stair removed; adit unlit behind it | player seen at all four edges; lamp shines out of the black mouth | — |
| 49 | drowned posts, most floes and half the glints taken out of the brine | calmer water | — |
| 50-52 | THE WEEPING FACES: the eight salt curtains replaced by the salt run into his own likeness: a wailing mouth, two small hands over the eyes, brine welling from under them; made a sixth bigger; the walk and the props go between and round them | the biggest step of the night: his own picture eight times round the hall, read from every camera and from the edge | the two nearest the camera show their fingers in the lower corners |
| 53 | finger sides and backs shaded | fingers part from each other; corners quieter | — |
| 54-56 | the faces do as he does: at the warning their hands part and their eyes come on with torrents, in the dark; after the flood they cover again; when he dies the hands come down, the eyes shut, the mouth closes, and their brine stops | the warning is now read on every wall; the death has a second picture of the whole hall | — |
| 57-58 | the winders' outward faces and the great lamps' backs and sides darkened, lamp ambient 62 to 44 with paler glass | the near side is a dark frame, the far side glows: the camera reads it the way it reads a real room's near wall | — |
| 59 | floor ridges, lips and tide lines brought down to near the cell tone (three strengths compared with the warning on the floor) | warning marks are now the only bright lines on the floor | — |
| 60 | the faces' mouths in the red of his own | each face is plainly him: red wail, two pale hands, blue tears | — |
| 61 | timber a step greyer and darker, the walk's thin rail and braces taken away, the wheels' felloes kept pale (three tried on one board) | the faces and the four circles stand out of the wall; less tangle | — |
| 62 | the great lamps' outward sides smoked amber instead of near black (they were two black boxes in the corners of the player's picture) | lamps turned away, still lamps | — |
| 63 | one figure in the floor: the ragged pool he has wept, under him, and the five runs twice as broad from it to the brine (two strengths tried with the warning on the floor; the darker taken, the brighter swallowed the warning) | a shape one can draw from memory, and it says the idea | — |
