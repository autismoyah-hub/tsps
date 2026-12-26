# Holdfast: an island where the wind has never once stopped

An island of 64 x 64 tiles in its own sea, for one visitor or many. No fight. It takes a visitor who knows nothing about a quarter of an hour; whoever knows it, five and a half minutes.

## What it is, and where everything stands (tiles of the island: x east, y north)

- **The wind** blows from the west, every 16 ticks (9.6 s). Three ticks before, there is a sign: first the flame in one's own hands lies flat and its glow shrinks, then the grass within sight goes down, then a hum. Whoever then stands in the open west of the long wall slides two tiles east, and a light in the hands goes out. **Behind anything solid, to the east of it, nothing happens:** stone, thorn, wall, beast, islander, another visitor. In the village (east of the wall) it never does.
- **The eight lamps.** Two in the village, **always lit**, which Ragna keeps: beside her at (49, 34), and in the gap of the wall at (44, 31). **Six out west, all dark:** (39, 31), (32, 41), (27, 34), (22, 19), (17, 24), (12, 36). They are hollow stones whose hollow looks EAST, away from the wind, so one stands sheltered while lighting them. Each burns a quarter of an hour (1500 ticks).
- **The ninth** stands behind the mill at (4, 39), and looks WEST, into the wind. It has always been dark and goes out with the next gust. Everybody on the island says there are eight. Ragna: "My mother said nine, but she never could count."
- **If all eight burn and somebody lights the ninth, the wind stops** for 240 ticks (about two and a half minutes). The mill runs out and stands, the fish fall and hang, the grass stands up, the cow comes down, everybody who has leaned on the wind all their life falls over. Then they say what they never could. One can run with the light. Then it blows again, and all lamps but Ragna's two go out.
- **What one keeps:** the Storm hood from Ragna once the sixth lamp has burned (running west costs double without it, east is free for all), the Foothold from Orm after the still (the wind does not move whoever wields it, and it shelters two tiles behind). Both can be had again if lost. What one has done is kept in the account (`holdfast:done`), for each by themselves.

**One visitor alone can do all of it.** On paper 43 s from Ragna to the ninth lamp for perfect feet; live by mouse 72 s for the six lamps, 5.5 minutes for the whole with all talks.

## The people and beasts

Ragna (keeps the lamps), Orm (carries a stone so as not to blow away), Tove (a child on a rope, who picks hats off the net), Ulla (the mill): from own paintings, by hand, with talking heads. The Cowherd and four beasts are the other maker's (`trials/2026-12-26-holdfast/creatures`); the cow on the ground is mine (`creatures/cowherd-down`). The tortoise's slow walk and the beasts' own way of standing in the still were not there yet; the place is left in `world/make_world.py` (`beast(.., still=)`).

## How it is made

`world/island.py` lays it (shape and lamps from `paint/island-2.png`, everything else by `craft/laying.md`), `world/make_world.py` writes it for a server (twelve object numbers with the two signposts), `world/Holdfast.plugin.js` is the whole of the game in it, `world/talks.json` every word. No code of the server is changed. `things/` the pieces, `people/`, `creatures/`. `world/through.py` walks all of it by mouse, `world/walker.py` goes from shelter to shelter.

New for the wind, after one painting each: `things/sward` (long grass combed flat, 2 x 2), `things/thorn` (bent thorn, one shelters behind it), `things/bank` (turf blown against a wall).

## What was checked, and how
**Live in the client, by mouse and keys, first in a world of its own, then in the gallery (26 December):**
- The whole round, landing to last word, six times: 5.5 to 6.5 minutes with all talks (once nine, while my walking script still had a fault); six lamps in 60 to 93 s for feet that know the way, with none to two lights lost. The film of the last one, in the gallery: `world/holdfast.mp4` (6 min 39 s).
- Two walks of one visitor alone lit all eight and the ninth and stopped the wind. What one has done and what one wears is still there after the server was stopped and started.
- Clicks made before or in a push of the wind: 39 of 39 on open ground, 40 of 40 on lamps kept.
- Hood: twelve tiles west cost 3.1 percent of running strength, the plain cost elsewhere; without it twice that (by the code; not measured side by side). East next to nothing. Foothold: not moved by the gust that moved the same visitor a tile without it.
- The calm: mill, fish, grass, cow, hat, stone, and back again, filmed in three places (`E:/unified-scratch/area/holdfast/w/shots/`: `stop3`, `mill1`, `mill2`).
- Signpost out and back, boat back to the plaza, the entry in "Something to do".
- The gallery before and after: nothing gone (40,823 files compared); changed are the seven squares of the isle (a signpost, and the plants round it fall otherwise), the lists and the pack.

**By strangers** (fresh Opus agents with a screen, a mouse and no word of explanation): two on the island itself, one before on the bare field.
- Both on the island found everything by themselves, the ninth lamp too, in 127 and 121 actions; both got both gifts. Both named the same best things: the wind stopping, the cow coming down, Ulla's spoon.
- What annoyed the first is mended (list under "For the chapters", 2). The second still found: a light lost without a word after the first time (now it says "Your light is out." every time: **that departs from the director's "one line, the first time only", because of this answer**; to undo, one word in `drop`, Holdfast.plugin.js); the calm still too short (then 114 s, now 144 s); knocking in the calm (now has its own line); a grey wedge of sky over the sea (now sea-coloured). After these last changes no stranger played again; I walked the whole round once more.
- Not mended: the ninth lamp cost the second stranger three tries and the walk back each time ("close to tedious"); one can knock at a house from behind; a burning lamp seen from its back is only a stone with a faint light on the ground; the gifts explain themselves only in their examine text and in one sentence each; the shore's edge is hard.

**One question** ("does anything mock a person or a people?"): no, 88 of 100 sure; weakest is Ulla's smock.

## What stands against it
- **It has been seen by two strangers (fresh Opus agents) and by me, by nobody else.** Whether it is good only the owner can say.
- The first quarter minute asks to be read: whoever skips Ragna still finds the lamps, but not why.
- Seen from the mill's side the ninth lamp is a plain stone; that is meant, and one stranger nearly missed it.
- The hood and the Foothold are of use only on this island, and the light needs both hands: one cannot carry it and lean on the Foothold.
- The houses cannot be entered (one knocks). The jetty cannot be walked on; the boat is reached from the shore.
- Two visitors at once have not been tried live (the rule is one window at a time). The lamps, the wind and the still belong to all; what one has earned to each.
- Chairs, table, nets and jetty stand as creatures nobody can click, because the gallery had only twelve object numbers left: they come into sight at about fifteen tiles, not from afar.
- The beasts do nothing of their own in the still.

## For the chapters
1. **A rule of a place is taught by what one holds in one's own hands.** Both strangers understood the wind from the flame, one after two gusts, one after one and a glance at the grass. The one line in the chat came after the light was out, never before.
2. **Give a stranger mouse and keys and nothing else, then fix what annoyed them.** Two of them found: a walk to a lamp broken by a gust said "I can't reach that!"; the calm was over before one was back in the village; the lamps went out without a word; the boat could not be reached; the way of the world ended in a brown band behind the mill. None of it stood in any check of mine.
3. **Keep every click.** A push of the wind eats the walk one had begun. `player:world-input` sees each click, `core.dispatchClientMessages` says it again when one stands: 79 of 79 kept.
4. **A push must be short and end in the lee.** Three tiles felt like being robbed of the game, two like wind.
5. **An object can have two lives without a second number:** a clip sent with `sendObjectAnimation` that has `loop_frames=1` and so holds its last frame until another clip is sent (fish hanging, mill standing, grass upright). Without it the client puts the thing back after at most some ten seconds. The client forgets what is far off: tell each visitor when they come within 22 tiles.
6. **A thing can stand as a creature nobody can click** (`isInteractable: false`, `drawMapDot: false`): no object number, and it comes and goes with `spawnNpc`/`removeNpc`.
7. **Sea all round, two squares of it, painted by hand:** `bigplace.cut` paints no farther than 52 tiles from the middle; beyond it the bottom lies bare, and from a cape one sees it.
8. **Teeth on paths and shores** go when `cut` weighs its neighbours 3 instead of .9 (`island.py`, the two lines under the import). For the kit: a proposal.
9. The painting gave the island's shape, and an empty lawn. Laid again by `craft/laying.md` with three things the wind has made (combed grass, bent thorn, blown turf) the wind can be read from every tile, also while it does not blow.
10. Items made on a base of the game keep its requirements: the Foothold asked for 75 Attack until `itemDef.requirements` was given.
