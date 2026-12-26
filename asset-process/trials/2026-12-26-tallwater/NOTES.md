# Tallwater Ford

**The place.** The river has left its bed, and everything still stands at the height of the water. One rule can be seen on every piece: what stood in the river is dark up to one level line (104 units over the bed).

| folder | what | state |
|---|---|---|
| `wading-hog/` | A plain pig on wader's legs, two tiles, 914 faces. Idle 120 cycles, walk 44, attack 62 (rears and stamps, hits at cycle 43) | `check`: a player would see nothing wrong |
| `patient-ferry/` | The boat still lies where the water carried it, now on its four mooring trunks; the bell stirs. 594 faces | `scenery check`: no fault found |
| `ferrymans-quant/` | A ferry pole whose iron shoe is a duck's foot; the wood is dark as far as it stood in the water. 284 faces, both bodies, with icon | `gear check`: no fault found |
| `tallwater-ford/` | 26 x 20 tiles: the silt bed, one last pool, reeds where the shore was, ferry, three hogs; `landing/` is a pier that ends in the air | stands in the client; `scenery placing` read once |

Rebuild: `./o build FOLDER`; land: `./o run tallwater-ford/room.py`, then `./o scenery ensemble tallwater-ford`; `all.png`: `./o run all.py`. Paintings (5 of 15 used) and their words: `paint/`.

## What is weak
- **Nobody but me judged it.** No blind test, no second maker. "No fault found" says nothing about whether it is good.
- **Hog:** from the game's own high camera the legs foreshorten, and the one idea (too tall) gets weak; it then reads as a pink pig in dark stockings. 16 faces fold at the joints in the walk (real peers at most 10). It holds still for .76 of the attack (real .03 to .71). The build reports open edges at snout and tail; I see no hole.
- **Quant:** seen from the front the foot is a narrow line. The blow is a stock one (440, the scythe sweep), not a ferryman's push.
- **Ferry:** from far off the trunks look like the boat's own legs. That is half the joke, but not everybody will see that they are mooring posts.
- **Land:** the pool's edge is jagged, with square notches and hairline cracks. The south bank is very dark under the landing. Things stand thinner than in a real village (7 on 100 tiles, real 9 to 19), nearer to a ruin. All plants, trees and stones are the game's own.
- **Landing:** 436 faces is a lot for a pier; `scenery check` marks it BAD for that and I left it.

## The five worst places in the instructions, in order
1. **The order of work contradicts itself.** `craft/painting.md` and START: one painting first. `craft/creature.md` step 3: two to four blockouts; `craft/gear.md` step 3: three variants; METHOD step 3: either. And `creature.md`, `gear.md`, `object.md` end in line-ups, which `craft/blind.md` says not to use.
2. **What the chapters lean on is not in the folder.** `archaeology/...` is cited as evidence in five chapters. The newest creatures (`trials/2026-12-26-holdfast/creatures`) import `scripts/facet.py`, which is missing: the worked creatures made from a painting cannot be run.
3. **The main building tools are not on the page of calls.** `calls Mass` answers with a muscle (`Skin.mass`); `Mass` and `Piece`, which `object.md` tells you to use, are not there. `crisp`, which does the "keep the planes" of `painting.md`, is not in the kit at all, only copied by hand in trial builds.
4. **Making a piece of land has no page of its own.** The format is spread over `room.md` and docstrings in `scenery.py`. Not said anywhere I looked: that a cut floor shows the under paint (square steps round a pool), that rocks 5605/5606 bring water rings, how a player in your land holds your own weapon.
5. **No short road, and failures that do not say why.** About 200 KB to read before the first command, and START's table has no row for a small mixed job. `close` dies with "camera direction" (nan) when a peer has no head label, though the kit's own `find` offered that peer; `gear find a,b` finds nothing and says nothing, while `find a,b` works.

**What worked at once:** setup (46 s), `sheet read`, `gait` / `strut` / `strike`, `scenery ensemble`, and the checks that name the cycle and the joint.
