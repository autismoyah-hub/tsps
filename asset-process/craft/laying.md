# Laying a place: read this before the first tile

A place of ours is told from a real one by how it is LAID, not by its things. Three trials on 26 December 2026 (`archaeology/W11-construction/places2`, `places3`, `dense`), fourteen real places since 2019 that nobody could name; every maker had one sentence, the kit and about twenty minutes:

| given on top of the sentence | the real one was picked over it | against the page alone |
| --- | --- | --- |
| nothing (first trial) | 47 of 48 | lost 16 of 18 |
| the measure, lay again until it is met (first) | 46 of 48 | |
| drawings of two other real places (first) | 43 of 48 | |
| **the page**, places its writer had seen (first) | **18 of 24** | |
| **the page**, places its writer had NOT seen (second) | **17 of 32** | |
| a painting of the place, the page in the painter's prompt (second) | 29 of 32 | lost 30 of 32 |
| that painting and the page in the maker's hand (second) | 30 of 32 | lost 31 of 32 |
| a painting from a mended prompt (second) | 47 of 48 | lost 30 of 32 |
| **this page, whole, with its + lines: four places with HOUSES CLOSE TOGETHER (third)** | **60 of 64** | |
| the page without its + lines (third) | 15 of 16 | lost 15 of 16 |
| this page and three lines for streets: never one house, no wall of one piece, one big thing free in a room (third) | 62 of 64 | lost 26 of 32 |
| the page without + and "put in half of it" (third) | 16 of 16 | lost 16 of 16 |

*What it does not say:* four new places, two makers each. In three of them the judges could not tell ours from the real one (9 of 24 picked the real); the tailor's shop still lost 8 of 8, as the hamlet and the shop did in the first trial. **Houses close together are not solved:** the third trial was nothing but such places, and the real one was picked over this page 60 of 64. Three attempts to add a line for them made it worse. Do not add one without a trial.

## The page: before you begin, and again line by line before you end

Lines 1 to 6 are the tried page; a few of its numbers were widened to fit the four new places. What is marked + was added after the second trial. It has been tried since: with the + lines the same places were picked over those without in 15 of 16. It stays.

1. **House outlines are crooked, not boxes.** Cut corners (a wall laid along the diagonal of a tile: shape 9, in `bigplace` `P.slant`), one or two a house, no more; a wing, a notch, a door in a slanting wall, or houses that lean on one another.
2. **Bare ground is left bare,** and lies together, on one side: in a village about a quarter of the tiles, in open land a fifth to a half, in a room with its surroundings an eighth or less. + **Bare means that nothing STANDS there; it is not a lawn.** Two or three paints run into each other, tufts, weeds, leaves and stones lie over it unevenly, its border is ragged and stragglers stand in it.
3. **Few kinds, used again.** The three commonest things make up a third to a half of all that stands; one kind in three or fewer is there a single time. Not one of everything that would suit, and no little story in every corner. + **Few KINDS, not few things:** outdoors 13 to 21 standing things on 100 tiles, in a furnished room about 25. Our best places still had only two thirds of the real ones' small growth and litter (30 to 58 of 100 land tiles against 42 to 77).
4. **In clumps, not in a ring and not evenly:** things crowd in two or three spots of different size, close or overlapping, off the middle. No well, fire or bridge in the centre with everything laid round it.
5. **It is a slice of something larger:** houses, fences, water and paths are cut by the edge in the middle of a run, and not everything the sentence names is there whole and in full view. + A piece of a neighbouring building may come in.
6. **Rooms are plain:** a few worn pieces, along the walls, where they are used; walls mostly without decoration. + One use a room; finish the house (trim, windows, hung doors); drapes beside windows, not on blank wall.
7. + **The land rises and falls, but gently:** the outdoor real places rose 3 to 6 tiles from lowest to highest, ours 4 to 11; a house stands on level ground. Land falls to the water over two or three tiles, no straight band of cliff.
8. + **Paths** fork and go to every door, step and slope, or pass the house by.

## Do not lay after a painting

A maker copies a painting tile for tile, and with it the painter's laying: one whole house in full view, upper left, an empty lawn before it, no heights; told to fill it, the painter sprinkles evenly. The page alone beat a painting in 91 of 96. The page in the hand as well did not help: the picture wins over the words.
*Against:* on Holdfast (40x40 tiles, one pair, the new page for both) the hamlet built with a painting was picked 4 of 6 over the one without; its maker also worked half as long again. So the rule stands for small pieces and is not settled for a whole hamlet.
- A painting is good for the IDEA of a place that does not exist (which way the wind bends everything, what a house of these people looks like) and for the drawings of its single things. Look at it, put it away, then lay by the page.
- A drawing of a real place is another matter: that is copied well, because the laying in it is right.

## The files

`ensemble.json` (every field at the top of `Room` in `kit/osrskit/scenery.py`; example `trials/2026-12-26-tallwater/tallwater-ford`):

    {"name": "..", "kind": "village", "room": [26, 20], "land": "land.py",
     "pieces": [{"use": "../patient-ferry", "at": [12, 9], "rot": 1}, {"use": 1276, "at": [3, 15]}, {"use": 23994, "at": [5, 5], "shape": 9, "rot": 0}],
     "actors": [{"use": "../wading-hog", "at": [6, 13], "angle": 400, "clip": "idle"}], "players": [{"at": [14, 9], "angle": 1100, "wear": "../ferrymans-quant"}], "look_at": [13, 9]}

`land.py` has one function, `tile(x, y)` -> `{"under": paint, "over": floor or water, "shape": 0, "turn": 0, "high": units}`, asked for every tile, also far outside the piece. `osrs.py scenery grounds` and `floors` show the numbers. A LARGE place with houses, roofs and storeys: `osrskit.bigplace`. `osrs.py scenery ensemble FOLDER` draws it, `--near X,Y` one tile from four sides.
- **The edge of a floor or pool is cut along the tile, and in the cut shows the paint UNDER it:** give the tiles round it the same ground paint, and let `ground.coast` choose shape and turn, or it gets square steps.
- **What falls away:** a ground paint is blended over ten tiles, so a small patch of another paint only tints; a sharp patch is an `over`.
- Some of the game's rocks bring their own ring of water (5605, 5606): look at a thing alone (`study ID --obj`) before you strew it.
- Water lies level: lower the land to it over two or three tiles.

## How to work

1. Twenty minutes of laying, seventy to a hundred looks. Makers stop after ten to fourteen by themselves; send them back once. Waiting does not count.
2. If you do not know what such a place looks like: `osrs.py scenery like WORDS` finds and draws two real ones. For what stands there, not to learn laying.
3. The measure LAST and once, `osrs.py scenery placing FOLDER`, against gross slips only (everything turned one way, things that never touch, no bare ground). **Never "until it is met":** a place that met all fourteen rows lost every time, and it pulls a rich place down to the average.
4. Side by side with a real one of its kind and size (`craft/blind.md`). The mark is 53 of 100 for the real one, over four places in the open, and 94 where houses stand close together; one place alone says little (it went from 2 of 8 to 8 of 8).
5. **Do not write a rule out of the judges' reasons.** They say what the loser looks like, not why it lost: places too full were "packed", the same places laid at half were "sparse, props standing alone on bare ground", and lost worse. Try it, or leave it.

## A paved square or street in a town (counted and used once, on Sanctevere)

In a town the paving is made of whole tiles with corners cut at forty-five degrees, runs up to every door, and has a KERB of flat pieces all round (shape 22). Civitas: cobble overlay 328; straight kerb 52335 on the unpaved tile beside it (paving to the north: turn 3, east 0, south 1, west 2); 52343 on a half-paved corner tile; 52344 on an unpaved tile with paving on two sides. `own3.pave(P, tiles, paint)` in `out/dense/sanctevere` lays all of it. The town laid anew was picked over the old one 6 of 6; what the kerb alone did of that is not known, and beside real towns it still lost 12 of 12.
