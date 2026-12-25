# Attack effects

Read `METHOD.md` first. An attack has up to four parts: the **mark** on the ground, the **thing in flight**, the **hit**, and what **stays**. A cast or a hold on somebody's body is a fifth.

*Counted for this page: 245 effects of 2021 and later, 50 of them marks; looked at one by one, six moments each (`trials/2026-12-23-effects/study`).*

## The order of work

1. **One sentence, one stuff.** What is thrown, and what becomes of the same thing: "Half a bottle, still hot, end over end; it breaks into the pieces it is made of." If the hit needs a second stuff (a flash, a puff, a star), the sentence is not good yet.
2. **Which tiles are struck, and how many ticks has the player?** (`craft/encounter.md`, step 3.)
3. **Three real ones of the same job:** `osrs.py find TEXT spot`, `osrs.py effect study ID,ID [--as flight]`. Look at them moving.
4. **Build** at the size and fineness of the table, from the stock (`osrskit.fxstock`).
5. **`osrs.py effect look X`, `effect film X`, `effect check X`;** then in the fight: `osrs.py encounter film EXPORT right --stills 440,480,..`.
6. Freeze, line-up (`craft/blind.md`), and ask as well: which would you rather have, which tells you better **where**, which better **when**. The answers differ.
7. **Film again whenever a clip of the caster changes.** `effect check` names the clips that did.

    osrs.py effect study ID,ID [OUT] [--as flight]       real ones on one clock, light and dark floor, with numbers
    osrs.py effect look FOLDER [PART] [--versus OLD]     ours over its peers
    osrs.py effect film FOLDER [--view behind] [--dark]  caster, flight, target; --zoom 1 is what a player sees
    osrs.py effect check FOLDER

Worked examples: `trials/2026-12-23-effects/pieces/`: `bottle` (flight and hit), `melt` (mark and blow), `blown` (on a body). Older: `examples/pelagios/effects`, `trials/2026-12-22-whole-toothwalker/effects/lib.py`.

## The numbers (a tenth / the middle / nine tenths)

| | In flight, 60 | Hit, 45 | Cast, on a body, 45 | Mark, 50 | Burst, 45 |
| --- | --- | --- | --- | --- | --- |
| **Width, tiles** (128 units) | .4 / **.7** / 1.5 | .5 / **.9** / 1.4 | .5 / **1.0** / 2.5 | .7 / **.9** / 1.8 | .6 / **1.0** / 3.4 |
| Height, players (190) | .1 / .2 / .8 | .2 / .8 / 2.3 | 0 / .6 / 1.9 | 0 / .4 / 1.5 | .3 / .9 / 2.7 |
| Faces | 60 / 400 / 1190 | 280 / 720 / 1880 | 80 / 420 / 1140 | 180 / 610 / 1290 | 200 / 780 / 2420 |
| **Edge of a face, units** | 7 / **12** / 29 | 6 / **14** / 21 | 6 / 18 / 44 | 6 / **14** / 28 | 5 / 16 / 25 |
| Parts that count | 1 / 3 / 22 | 2 / 9 / 22 | 1 / 4 / 19 | 1 / 7 / 23 | 1 / 11 / 39 |
| **Paints; that cover 90%** | 4; **3** | 3; **2** | 3; **2** | 4; **2** | 3; **2** |
| See-through, of its surface | 2% | 30% | 59% | 5% | 8% |
| Life, cycles (50 a second, 30 a tick) | 22 / 36 / 94 | 24 / 42 / 120 | 35 / 67 / 147 | 30 / 62 / 213 | 30 / 60 / 154 |
| At its end | loops | 68% fade, 46% shrink | 51% fade, 57% shrink | **60% simply stop** | 50% fade, 52% shrink |
| Has a piece that other effects have too | 58% | 82% | 69% | 82% | 69% |

Ours before, the middle one: in flight 1.8 tiles wide, edges 28, 5 paints; hits 1.8 tiles, edges 28, 6 paints; marks one sheet 6.8 tiles wide, edges 43. So: half as large, half as coarse, half the paints.

## The stock

Effects are put together like people: from a few pieces, painted once. `from osrskit.fxstock import *`

| Theirs | Ours | Used as |
| --- | --- | --- |
| a ball of 48 faces, in 83 models | `ball`, `puff(f, g, 'smoke', at, r, col)` gives back its pose | all dust and smoke: 5 balls, ONE paint, grow by three quarters in 30 cycles, solid for ten, then dissolve |
| a flat disc of 70 to 200, rim dissolving in rings | `soft(f, name, r, col)` | shadow, pool, light |
| a star of 80 | `star` | a flash of ten cycles |
| eight chips of 20 to 26 | `chip` | stones, splinters |
| a drop of 46 | `drop` | spit, splash |
| | `shell(f, profile, a0, a1, col)` | a piece of something turned that broke |

**The stock is words, not a sentence:** flash and shards and puff together were found 3 of 4 as "a stock recipe"; the thing alone, breaking, 1 of 8.

## In flight

**A thing, not a ball with a tail.** Theirs are a horn, a shell, a rock, a toad, a cherry bomb; small, finely made, one of them, turning end over end (75% turn) once a tick. Centred on 0, nose toward minus back, so what trails lies toward PLUS back, looping. A ball with cones behind it was found 10 of 10 (two bosses), a flickering rag 3 of 8, the bottle 2 of 8. *Against:* a bright comet is seen sooner.

## Hit and body

- **The same stuff goes on.** The pieces fly from where they were in the whole (speed times time minus .34 times time squared), some large, most small, fall, lie, go out one after the other. A bubble that turned into hard bright shards: 3 of 3; the bubble that breaks into itself: 1 of 8.
- It is a hit on the first cycle. The player stays visible.
- On the body: whole from feet to head, 1.2 players high, a stuff one sees through (alpha 150 to 170, both sides, each with corners of its own or it goes flat).

## Mark

How the game says it:
- **Here:** one graphic to each struck tile, .9 of it wide, there at once. 40 of 50 lie inside one tile; none of the 50 is a frame round many tiles.
- **When:** by its LENGTH. The falling-stone shadow exists 26 times, in lengths of 30 to 300 cycles, a tick apart, light and dark: it grows for the first two ticks (the shortest to its end), stands, and is gone when the stone is there. None counts.
- **How far:** as many as tiles.

What we do, and what was said of it:
- **Never a clock.** A ring that fills was found 4 of 4 although every ring of it was made like theirs.
- **States of one stuff,** a new one with each tick: drops all over the tile; a pool; the tile filled to its edge; white and boiling. Found 2 of 6, put in the order of time with 1 wrong pair of 40 (the framed square 10: one reader had it backwards). Three stuffs on a tile (cracks, dust, glow): 4 of 4. A solid thing there from the first moment: 4 of 4.
- **Fill the tile, nearly square,** and make the last state far from the one before: round pools that only grew were liked better than the framed square 1 of 4, these 4 of 4.
- **One great sheet with a bright edge is no lookalike and yet what people want:** our three best fights beside the game's own shadows on the same tiles: rather have ours 11 of 12, better on when 11 of 12, on where 9 of 12; more at home 0 of 12. Keep them for a boss's one great blow; single tiles for the rest. *Against:* no player has died in either.
- **A mark that leaves one place dry can be read inside out:** a clean white ring round the dry floor was taken for the mark by one of two. Foam in tongues, the seas running on behind it, two moments instead of one: 12 of 12 (`trials/2026-12-23-one-that-got-away`).
- A closed frame is still the clearest edge (8 of 8), and never at home (0 of 8).
- One to a tile is a `field` in fight.json: what is drawn and what is struck are one list. It draws none under his body, though that ground is struck too: say it another way.
- Flat, 2 to 14 above the ground; the game's own lie at 1 and vanish on a floor of ours: give them `"height": 14`. Dark on dark vanishes; molten or pale does not.

## What stays

Spreads in 14 cycles, starts under the hit 6 to 10 cycles after landing, one small thing alive in it, fades over its last 24. What must stay, block or be clicked is an animated object (`craft/object.md`).

## Paint and light

One hue, saturation 6 to 7, from the cold rim to the hot middle in up to six steps (27 / 38 / 45 / 52 / 58 / 66): two flat tones were named each time. Ambient 30 to 60, contrast 60 for what glows or shines, 0 for flat marks. Colour cannot change: grow a hotter piece out of the middle, or fade one over another.

## Building

`Fx` is `Piece` plus face labels: `part(name, joint)` moves together, `glow(name, alpha)` fades together, `done(rig)` gives the model. `Rig.sampled(name, f, length, hold)` with `curve((0, 0), (12, 1), (40, 0))`; keys `'j'`: (pitch, yaw, roll), `'j.move'`, `'j.scale'`, `'name.fade'`: 1 adds full transparency, -1 removes it (build at `glow(name, 250)` to fade in). Hold 2 cycles, 3 for marks. All arguments: `osrs.py calls`.

`attack` in asset.json (fields: `osrs.py effect`): release when hand or mouth is highest, `from` = that height, `ahead` = how far in front of his middle, both measured again after every new clip; 40 cycles of flight for five tiles; landing is cycle 0 of the hit. `"homing": true` puts the hit on the player. `"play": [["warn", 0, "caster"]]` lays a mark under him, `"area": true` a large one. A part that flies is named `projectile`, what it becomes `impact`.

## Traps

- `glow(name, alpha)` stays on after `part()`: say it anew. Alpha 254 smears; a face at 255 at rest is never drawn; never scale to 0 (.02).
- A flat face wound downward is not drawn: `disc`, `mark`, `soft` face up. Two sides that share corners go dark and flat: give each side its own.
- A joint that bends needs its root INSIDE the next piece, or a gap shows.
- Layers a unit apart flicker with one priority for all: give each its own.
- The client pitches a thing along its arc; an upright flat shape loses a third of its height: lean it back 38 degrees.
- An actor carries ONE effect at a time: marks on him, bursts on the ground. A mark on him turns with him.
- One mesh, one skeleton, one clip; it plays once. Under 60,000 bytes (ours 3,000 to 10,000). A base holds 255 groups, four to a joint.

## A weapon's shot

`effect mouth WEAPONFOLDER` prints where the business end is in every key: `up` and `ahead` at the release go into `"shot"`; `effect shot FOLDER` films hold, cast, flight and hit over a real weapon's (example: the Fathom glass). **Cast** plays on the player, gathers before the release, is gone within 10 cycles after; its height is `cast_up`. **Hit** stands on the side toward the shooter. Smaller and shorter than a boss's: 35 to 132 pixels in flight, the hit 35 cycles.

## What was disliked, and the cure

"Telegraph needs some work": a thin mark, and warning and hit the same object. "May need to be reigned in": 63% white, one slab. "The vfx need a lot of work": hairlines and splinters.
