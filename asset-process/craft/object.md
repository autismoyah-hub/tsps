# Objects: stations, machines, shrines, furniture, landmarks

Read `METHOD.md` first. Rooms: `craft/room.md`. "Found 3 of 8" is explained in `START.md`.

    osrs.py scenery look FOLDER [--versus OLD] [--peers ID,ID|none]     every side x3, and at play size with a player on a light and a dark floor
    osrs.py scenery film FOLDER idle PEER          osrs.py scenery check FOLDER          osrs.py pair OLD NEW OUT

FOLDER is ONE piece with its `asset.json`. Worked examples in `trials/2026-12-23-things/pieces/`: `jar` (plain), `smoker` (a station: three states, moves), `head` (for a boss's hall), `wheel` (a machine).

## The order of work

**Since 26 December: begin with one painting (`craft/painting.md`).** Ten things of ten were good in 3 to 14 minutes. It takes the place of steps 2 to 4 below.

1. **Is there one in the game already?** `osrs.py find TEXT obj`. Plain furniture is taken from there, not made.
2. **What it is, in one line, and the one thing a player will remember.** One oddity, no second. "The fish is too long for the stump: his tail stands out of the top."
3. **Three real peers** of the same size and use: `osrs.py study ID,ID --obj`. Names lie: open the picture.
4. **The body first.** One closed, uneven mass that holds half of all the surface: `Mass.body`. Look at it alone, in the four play views: it must be worth looking at with nothing on it.
5. **The parts that ARE the idea** (wheel, candles, fire; fish; water), each touching the body. Then stop. Take away whatever only holds, covers, explains or adds a second story: a lid, a door, pegs, a patch, a spill. Never what the idea stands on.
6. **One paint to a part,** and one bright or pale thing. `scenery look`.
7. **States, then movement.** A state is another outline. `scenery film`.
8. `scenery check` (it also prints the parts, beside the peers'), then this round against the one before (`craft/blind.md`). It judges the number of faces by the peers YOU named: a pier five tiles long beside a crate is BAD for nothing.

## The numbers (198 things a player uses and 60 round bosses, of 2021 and later, by lot; a tenth / the middle / nine tenths)

| | Stations, 62 | Containers, 40 | Shrines, 22 | Crops and rocks, 30 | Round bosses, 60 |
| --- | --- | --- | --- | --- | --- |
| Faces | 190 / 1030 / 2360 | 170 / 560 / 1700 | 280 / 840 / 1970 | 200 / 450 / 1630 | 30 / 180 / 700 |
| **Parts that count** | 1 / 5 / 12 | 1 / 4 / 15 | 1 / 2 / 5 | 2 / 6 / 21 | 1 / 2 / 11 |
| **Largest part, of all surface** | 26 / 55 / 100% | 25 / 68 / 100% | 39 / 76 / 100% | 27 / 42 / 87% | 25 / 83 / 100% |
| **Three largest together** | 49 / 91 / 100% | 59 / 92 / 100% | 86 / 99 / 100% | 44 / 75 / 100% | 55 / 100 / 100% |
| Edge of a face | 6 / 14 / 29 | 8 / 15 / 26 | 11 / 16 / 40 | 7 / 17 / 36 | 9 / 31 / 96 |
| Height, players | 0.5 / 1.0 / 2.7 | 0.2 / 0.7 / 1.4 | 0.6 / 1.4 / 3.4 | 0.3 / 1.1 / 2.7 | 0.1 / 1.1 / 3.0 |
| Tones | 4 / 11 / 22 | 4 / 9 / 19 | 5 / 10 / 21 | 2 / 6 / 19 | 1 / 3 / 11 |
| Moves by itself | 26% | 8% | 27% | 17% | 12% |
| Has another state | 47% | 45% | 32% | 53% | |

"Parts that count" hold a hundredth of the surface or more. A player is 190 high, a tile 128 wide.

**What the table says**

- **One body, many small faces.** A real station has as many faces as ours had, but on one closed body. Our found machines: 18 to 30 parts, the largest 20 to 30%.
- A table or a rack may repeat its own parts; a station or shrine does not.
- **It need not explain itself.** Shown 62 real stations with no name, two viewers named the right use of 12 and of 10. Told by: form (29 and 36 of 62), what lies in it (12, 9), colour (6, 8), a sign (1, 0).
- **What shows a use is what lies, burns or stands in it:** molten gold in a stone mouth, red coals, green brew.
- In the middle of all classes: nothing thinner than 10 units, no part three times, 1.5 tiles wide, lightness 32 to 51.
- Few parts is not the aim, one body is: a wheel without spokes was no longer a wheel.

## Build

`from osrskit.mass import Mass` (a `Piece` with three calls more). Axes: x across, up, back; minus back is the front.

| Call | For |
| --- | --- |
| `R = b.body(at, [(height, radius), ..], n, col, wobble, ridges, lean=, rise=)` | the body: rows go up outside and down inside; 10 to 18 sides, 8 to 12 rows. `ridges(row, side)` a factor (roots, a sag, a hole two thirds deep), `rise(row, side)` a broken rim, `col(row, side)`; `axis='back'` a wheel, `'x'` a log |
| `b.lump(at, (rx, up, rz), n, col)` | stones, embers |
| `b.patch(R, [(side, row), ..], col, rim)` | an eye, a mouth, a burn: lies on the body and bends with it. As a mended hole or a spill it was named each time. `b.on(R, side, row, out)` gives a point there |
| `board` `beam` `turned` `panelled` `solid` `cloth` `rope` | the two or three other parts, plain furniture, props |
| `wall` `coursed` | walls (below) |

- **Wobble 0 for what is made (wheel, plank, candle), .5 to 1 for stone, 2 to 4 for bark and slag.** More, or on small parts, reads as "a reduced sculpt".
- **Smooth shading,** no flat faces. An edge comes from a row close to the next (2 to 3 units), or `chamfer`.
- **One tone to a part.** Tones scattered over the faces read as a chessboard at once. A second tone for a whole band (foot, rim, wet side), never face by face.
- One pale or bright thing carries the reading, against dark wood or stone. Under 3 units nothing shows.
- Wood hue 5 to 6, saturation 2 to 3, lightness 24 to 44; stone 9 to 10, 0 to 1, 18 to 40; clay 5, 2, 40 to 54.
- Glass: `alpha` 60 to 72, one tone, something dark in it; what is painted on it a part of its own with priority 2.
- Light: `ambient` and `contrast` 15 / 15 for a body (real 0 to 30 each). Objects are lit from the side: +x and the back go dark. Cure a black side with this, not with paint.

## States and movement

- States are other models: `"states": {"smoking": {"models": ["smoking.bin"], "clips": {"idle": ".."}}}`, all made by one function so that they line up. **They differ in outline:** empty, a tail out of the top, a face in the hole. Look at all of them side by side at play size.
- One thing moves, by itself, and rests between: three flaps of the tail in 72 cycles, 48 of rest. A wheel that never stops: once round in 480.
- `Rig` as for a creature; an object's idle plays for ever and needs a perfect loop. Hanging things: a child joint turned back by the wheel's turn (`euler(W.T @ rot(0, 0, sway))` if the wheel lies aslant, see `wheel`), 5 degrees of sway.
- A TSPS server does not play weighted clips on objects: use classic ones (`g.sampled(name, f, cycles, step)`).
- The client starts an animated object at a random frame; films here pin it.

## A thing players work at

- The edge of the thing is 64 in front of the middle of the player's tile; a bare fist reaches 57. **What the hands touch lies at 96 high or more,** or the player bends.
- The whole of it, from the hand to the reward: `craft/place.md`. The player's clip: `osrs.py work hands` or `craft/player-motion.md`; both hands by `reach` to points ON the thing, 90 to 150 cycles, `weapon=0, shield=0`. Look at it on plate, robe and bare.

## Where it sits

| Shape | Rule |
| --- | --- |
| 10 standing | centred, base at 0, inside its tiles in every pose; rotation 0 faces south, 1 west, 2 north, 3 east |
| 0 wall, 2 corner | the west edge, x -64 to -48, 238 to 240 high, the full 128 long; one model serves both |
| 4 or 5 on a wall | against the plane x = -64, front toward +x, 9 to 40 thick, hung 56 to 128 up. **5 inside a room**; 4 on the far side of a wall that belongs to the next tile |
| 22 on the floor | surface 2 to 8 high; at 0 it is not drawn |

## Walls

- What looks like texture on a real wall is made of faces: a dark core, plates 2 units proud of it with 2 between, 200 to 500 faces a tile, 5 to 9 paints. `coursed` does this and runs on into the next tile.
- **One paint a course, never one a block:** grey-green at the foot, warm or dark at the top; or one throughout. Boards may mix two (`mix=.35`).

## Judged, and what speaks against it

Opus, one of ours among three real; a real one in the same place in brackets.

| | Found | Rather have, beside the older version |
| --- | --- | --- |
| Jar: one form, lip worn down | 3 of 13 (2 of 8) | 4 of 4, and clearer |
| The same with patch, stave, stones, ladle | 6 of 9 | |
| First head | 1 of 8 (0 of 5) | |
| Smoke stump at work | 4 of 8 (2 of 8) | 4 of 4, and clearer |
| The same with lid and door | 3 of 4 | |
| Dipping wheel, few parts, star for a wheel | 6 of 8 | **0 of 4** |
| Dipping wheel, 13 parts, a round wheel, a fire | 6 of 6 | 2 of 4; clearer 3 of 4 |
| The game's stove, by us: 29 parts / one body / as it is | 3 / 1 / 1 of 4 | |

- **Against it:** a machine that shows how it works is found whatever its parts ("one neat self-explaining idea"), and is what people like and understand. Do not blunt a good one for the count.
- **Real ones that are nearly always picked shield ours:** 45379, 49544, 58647. Count how often each real one is picked, and leave these out.
- A flat orange face for a fire is named every time: billets on embers, inside a real hole.

## What was disliked, and the cure

- "Maybe too blocky": every face flat. Shade smoothly.
- "Sharp red color", "less embedded emblem", "sharp black left edge": the peers' saturation; lay it in; set `ambient`.
- "Uninteresting", "not a cool asset" (a landmark): stripped to the average. Keep the unusual outline.
- "Can improve geometry and texturing substantially": shallow carving, grey stone. A worked body, tinted stone.

## Traps

- Two solids at the same whole-unit points share an edge and confuse the check: move one by a unit.
- A splayed beam's foot dips under the floor: `level=True`.
- A painted patch made of whole faces of the body shows their squares: use `patch`.
- The inside floor of a hollow body comes through a hole in its side: end it above the hole.
