# The minute without wind (26 December 2026, 03:45 to 04:20; no judges, as asked)

**Look at** `minute.webp` (the wind stops for all five and comes again; `minute.png` twelve moments of it), `lee.webp` (a player close behind the slow tortoise), `creatures/cowherd/film-lull-calm-lift.webp` (near to).

| | `lull`, once | then | back |
|---|---|---|---|
| **Cowherd and cow, one model** | 130: the flutter dies, he waves once and **sits down hard**, she sinks, hesitates, drops on four hooves (86) | `calm`, loop of 384: looks at her hoof, left, right, four small steps aside and back, chews at him; he tilts his head and tugs the slack rope once | `lift`, 124: two puffs, the gust, she goes up, the rope snaps straight (76) and pulls him to his feet |
| goose | 170: falls on its bill, neck up, looks left and right | `still`, 240 | idle |
| tortoise | 200: head in, the lip bites the ground, gets up slowly, head out | `still`, 300 | idle |
| porcupine | 180: falls on its chin, the quills fly up for the first time in their lives and settle | `still`, 240 | idle |
| alpaca | 210: sits down backward, shakes the wool out of its eyes | `still`, 280 | idle |

**Tortoise:** `crawl`, 64 cycles at 2 units a cycle: the client's own crawl, one tile in two ticks. Tried in the client with that speed and a player behind it. Its lee is the two tiles east of it.

**One model and not two for the cow:** then the way down and up again joins without a seam (0.0 between the clips). A cow that walks away from him would need a model of her own; her body is in `creatures/cowherd/b/cow.bin`.

**How to play it**
- Change the npc for the minute to one whose stand is `calm` or `still` (same model), at the same tick as `lull` begins. A clip played once falls back to the npc's stand: with the old stand she would be in the air again at cycle 130.
- `lull` joins idle's first key exactly. In the middle of the Cowherd's gust it can jump by up to 58 units: begin it when his idle comes round (every 200 cycles), or let the last gust be the reason. The animals jump by little.
- The ground under him and three tiles before him must be level (shadow, hooves, the rope on the floor).
- Let them not all fall in the same cycle: 10 to 40 cycles between them, as in the film.

**Still wrong:** his feet slide 2 to 4 units in the one key they leave the floor; the lying rope has corners; the porcupine's fall is small, it has only six units to fall. The turf goes on lying flat: it cannot stand up in that minute unless it gets a clip of its own.
