# The bridge and the meadow in a server

Stood in `craft/server.md` until 23 December; moved here whole.

- **A bridge one can walk, and a boss who is the bridge** (the Old Crossing, 23 December, `trials/2026-12-23-whole-crossing`; live): map flag 2 on storey 1 holds, for the server's steps and for the client's picture; floor pieces (shape 22) on it are drawn, walked over and swapped by a scene, the server naming them one storey lower. They become the troll in the same tick in which the npc takes his form. Two conditions:
  - **The storey needs a floor of its own**, be it the invisible one (overlay 42): this client takes a floor piece over nothing for debris and draws nothing, with no word of it. `mapout.Map.write` puts it under every bridge tile now.
  - What stands there while he sleeps must have no name and no options, or the mouse says "Attack Old bridge" over a bridge. `adopt` takes them away.
- **A whole meadow that gives way in nine ticks** (the same troll, second night, 23 December, live): 614 changes on 594 tiles of one map square, up to 170 in a tick. The client had each wave built within half a second of its tick (read out tile by tile), the last two came together, no picture waited longer than 0.1 s (headless, WebGPU). All of it went back when he slept again. What it needs:
  - **Equal pieces share one number.** The server takes object numbers below 65535 only, for all lairs together, and with one too high it drops that file and every file after it. `export` of a room now gives pieces with the same name, bytes and clips one number (626 names, 313 numbers: half were one empty mesh). Turned copies are not looked for: counted in eight lairs, it would have saved 9 pieces of 1,700.
  - **What has changed is remembered by place, never by number,** and a place that changes twice goes back to what it was FIRST (the plugin does both now).
  - **`when` in fight.json goes before the lair's own `when`** of the same name (`adopt`).
  - A slab that is not `solid` stops nobody. Whether anybody is shut in is a matter of the map's `block` alone: print it and look.
