# Process notes (frozen v27), one maker doing boss, effects, lair, server, blind alone
Written as it happened.

- effect.md gives `tongue(a, b, r, cols, ...)` but not that `cols` needs THREE entries: with two, the build dies with `IndexError` in effects.py (cap). Added a third.
- server.md says `lair.fair(stands, ground, size, mark, ahead)` for where the boss may stand. It only takes a CONVEX mark fixed to the boss (its test is "inside every edge").
  Two of my three blows are not that: a square on the player's own tile, and a blow that strikes everything OUTSIDE a circle. No chapter says what to do then. I wrote
  lair/fair.py with the same walking rules (8 ways, not through him, no corner cutting) and the chapter's 0.8-1.3 s reaction. It moved my timing too: with four ticks no
  place was fair, so the special's warning went to five ticks and he is kept to 16 central places.
- effect.md never says which way a ground effect's +x/+back lie on the map, nor that a spot under a boss of EVEN size sits half a tile off his middle (size 4).
- boss.md asks for 15 to 36 close tones through the hide "use s.grain"; `check` then says "46% of the surface in patches of paint too small to be a field". Grain gives tones by
  making small patches, so the two pull against each other; no chapter says how far to go. Settled at check's figure near the peers'.
- blind.md/lineup: with a boss taller than the company the sheet frames ours further off (arena walls in our column, none behind the small ones): the column itself tells.
  Cured only by choosing company as big as he is. `"spot"` in asset.json does not move the lineup off the arena.
- lineup.py crops a BIG boss: `fill = max(1, min(6, ...))` never shrinks a creature that does not fit its window at game scale, so his column/row is cut off and has
  another background than the others. blind.md does not warn of it. Seen on still sheets and walk sheets. blind/framed.py is the kit's own function with `max(.3, ...)`; used for the last 13 sheets.
- lineup also gives walk sheets only when every companion has a walk; with blind.md's "real ones from 49000 up" several bosses have none (-1), so most seeds gave no walk sheet
  until the company was cut to walkers by hand.
- blind.md counts judges per sheet and stage but the brief's limit of forty is tight for: idea (memory), blockout, middle, final, controls, walks. No chapter says which to drop.
- `lineup --bare` removes see-through faces: an idea made of glass is judged as something else (an orange knob on a pipe). The chapter warns only of thin loose pieces.
- server.md: "`states=True` exports the forms a plugin swaps in". The command line has no such switch (`export` calls mapout.main without it), so the states of my room
  (fire roar/dying/out, bellows, cold channel) were silently left out; the log does not say so. Wrote lair/export_states.py calling mapout.main(..., states=True).
- `glow(name, alpha)` with a face that is given its own alpha in `tri()` silently leaves that face OUT of the glow group (creature.md, effect.md say nothing). My glass
  never faded until I passed no alpha and set it afterwards.
- `reel`, `walk`, `board` frame a tall boss cut off at the top (reel, walk) just as the line-up does.
- export names only `attack`, `block`, `death` in the server row. A boss whose attacks have their own names (motion.md: "warning, impact and recovery") gets
  attackAnim -1, a person's punch. Added a clip `attack` pointing at the throw.

## Where one chapter does not fit the next
1. boss.md → effect.md → room.md: nothing says how to film a WHOLE fight in the lair (several attacks, player moving, states swapping). `effect film` is one attack on bare
   ground; `ensemble` cannot script; only examples/lair-ferryman/film.py shows it, and no chapter points to it. Wrote lair/film.py from it.
2. motion.md (clips on ticks) → effect.md (`attack`, cycles) → server.md: no chapter gives a form for "what happens when", and server.md does not say how a plugin sends a
   projectile (height units, delay, slope) or where a ground graphic lands relative to a size-4 npc. export/fight.json is my own form.
3. craft/boss.md (the special) → craft/server.md (fair play): fairness is only met in server.md, after clips and effects are built; my timing had to be changed (four
   ticks -> five). It belongs beside boss.md's "Prove the fight".
4. room.md's floor advice pulls three ways (flat ground with marks / slabs under a figure / ground, outline and figure in ONE model a cell) and `scatter` groups by each
   shell's middle, so marks and slabs land in different objects and fight. Made the floor one welded sheet with the figure and joints in it (lair/build.py floor_mesh).
5. room.md "real objects cost nothing" but not HOW in a lair: `Lair.save(more=[{use, at, rot}])`, found in the code; then my own film.py tripped on the integer ids.
6. creature.md/effect.md: a gob that GROWS on the caster before a throw has no home (effect.md's cast graphic is on the player's side). Put it in the boss model.

## What helped
boss.md (look at the real bosses first; a side nobody has seen; the room is his outline; tell attacks by place and shape), METHOD step 3 (blockouts on one board over
real peers: they killed a beetle-on-a-ball and a jack-o'-lantern head), motion.md's timings and `reach`/`plant`/`share`, effect.md's pixel ranges and traps,
room.md's `--beside`, `--stand` and `rings`, `check`'s BAD lines.
