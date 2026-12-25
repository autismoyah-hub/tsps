# Is it our paint everywhere? (23 December 2026)

**No.** Shape finds us; the paint makes the judge sure, because it says what the thing is.

## 1. Measured before any judge (`paint.csv`, `src/table.py`, `kit/osrskit/paint.py`)

22 numbers of the paint: 35 creatures, 5 sets, 7 objects of ours; 764 creatures (models from 49000 up), 13 plate and 16 light sets, 220 objects of the game.

| | Real, tenth / middle / ninetieth | Ours, middle | One of ours above a real one |
| --- | --- | --- | --- |
| Warm grey, creatures | 0 / 0 / .28 | .02 | 56 in 100 |
| Warm grey, plate; objects | 0 / 0 / .30; 0 / 0 / .37 | 0; .01 | 56; 60 |
| Lightness jump inside one paint, creatures | .3 / 1.6 / 3.7 | 1.7 | 59 |
| the same, plate | 1.2 / 2.8 / 4.0 | 5.3 | **95** |
| Length of hard borders for the surface, plate | 8 / 12 / 17 | 40 (24, 40, 43) | **100** |
| the same, light sets; creatures; objects | 5/10/15; 2/7/14; 0/3/11 | 20; 6.5; 4 | 78; 52; 52 |
| From the body to the accent: distance, largest single jump, turn of hue, rise of saturation (creatures) | 129, 95, 3, 1.2 in the middle | 119, 100, 6, 1.1 | 49, 51, 59, 51 |
| Tones, creatures | 8 / 14 / 29 | 42 | **80** |
| Separate fields, objects | 2 / 10 / 24 | 22 | **81** |

So in creatures and objects our paint is made like the game's; in armour it has far more hard edges.

**The old record asked again** (`src/retro.py`, 1,161 standing line-ups of 22 December): warm grey against being picked, over 43 real ones -0.13, over 26 of ours -0.38: the wrong way round. What little there is: plain, unsaturated, few-toned ones are picked (spread -0.40, saturation -0.36, tones -0.37 over real ones; 22 tried).

**Condemned by the numbers beforehand:** Brineward, Stagshell, Clinker, Orrery (borders), Rimeglass (jumps, borders), Heartwood, Warden, giant (warm grey). **Not condemned:** Wickstalker, Conehide, Knellkeeper, first wheel, bench. Judges find Brineward, Rimeglass, Wickstalker, wheel; not Clinker, Stagshell, giant, and this time not Orrery. The numbers are no judge.

## 2. The crosses (Opus, four sheets a corner, the same three others and place in a pair; sureness in brackets)

| | our shape, our paint | our shape, real paint | our shape, another of OURS | real shape, our paint | real shape, another REAL one's | real as it is |
| --- | --- | --- | --- | --- | --- | --- |
| Expected | 4 3 4 4 4 | 3 3 4 3 3 | 2 (Wickstalker), 3 (Brineward) | 2 1 1 2 1 | 1 | 1 |
| Brineward / Justiciar | 4 of 4 (62) | 2 of 4 (44) | 2 of 4 (46) | 2 of 4 (52) | | 3 of 4 (48) |
| Orrery / Virtus | 1 of 4 (46) | 1 of 4 (40) | | 0 of 3 (41) | | 0 of 3 (44) |
| Wickstalker / Dire gryphon | 4 of 4 (70) | 1 of 4 (42) | 1 of 4 (40) | 0 of 4 (45) | | 0 of 4 (42) |
| Rimeglass / Yama | 4 of 4 (80) | 4 of 4 (49) | | 2 of 4 (45) | 2 of 4 (49) | 0 of 4 (44) |
| Dipping wheel / grindstone | 4 of 4 (70) | 4 of 4 (63) | | 0 of 4 (49) | | 0 of 4 (50) |
| **Together** | **17 of 20** (65) | **12 of 20** (48) | 3 of 8 (43) | **4 of 19** (47) | 2 of 4 | **3 of 19** (46) |
| Heartwood / Inquisitor's mace (before: `2026-12-23-weapons`) | 2 of 3 | 1 of 4 | | 4 of 4 | **Barronite 4 of 4 (42), Warped 1 of 4 (42)** | 1 of 4 |

The last line takes back what the weapons round gave out: another real weapon's paint does the same harm.

How: `paint.wear`. The two paints are split into fields (hue within 3, saturation within 2); the biggest takes the biggest, the second the second; inside a field tone for tone. Where each field lies stays with the shape.

## 3. The two that gained most, painted again (`pieces/`, frozen, new seeds, new judges)

| | New | Old, same sheets | Real ones, same places | Expected (new) | Which would you rather have? | Which was always in the game? |
| --- | --- | --- | --- | --- | --- | --- |
| Wickstalker: slate and rust, lanterns out | 4 of 8 (48) | 8 of 8 (64) | 2 of 8 (48) | 2 | old 4 of 4 | **old 4 of 4** |
| Brineward: one slate, the growth pale steel | 2 of 8 (47) | 5 of 8 (53) | 1 of 6 (50) | 4 | old 4 of 4 | new 2 (Opus), old 2 (Fable) |

## Against it

- Four sheets a corner, one partner a piece. Justiciar is picked 3 of 4 himself, so Brineward's right half says little. Orrery was not found this time (4 of 6 on the 22nd).
- "Paint" here is which colours, not where they lie. The mace of the weapons round had both exchanged.
- Company once more: the Wickstalker's seven others were chosen from the ledger's fair ones, Rimeglass's eight too.
- Rx was asked only where our paint seemed to harm a real shape, ox only for the two that were freed.
