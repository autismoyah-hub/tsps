# Into a server

This comes after the owner has accepted a piece, or to try a fight. **Order:** `export` (each piece, side by side), read `DEST/README.md`, `install.cjs`, restart, look at each thing in the client, then for a boss `encounter check`, `fight.cjs`, `encounter adopt`, and fight it. TSPS is the owner's own game server; `osrs-gallery`, not in this copy, is a world in which every piece stands.

    osrs.py export FOLDER DEST [--npc 50200 --object 63400 --item 50200 --model 1005000 --seq 50200 --spot 50200]
    node DEST/tsps/install.cjs PATH/TO/server          then restart the server

Tried in a running TSPS server (main of 27 November 2026 or later) and its browser client with five creatures and bosses, a worn set, a weapon, a turning object, nine effects and a boss display: everything arrived, clips to the cycle. `DEST/README.md` says what each file is, what it costs at login, and what will be refused. The other half, `DEST/game/`, is for a server that packs its own cache and has not been tried.

**An export goes stale without a word:** the Gaffer's lay there with his old attacks for half a day. `export` writes `made_from.json`, and `osrs.py encounter check` names each piece whose model or clips were changed since.

## What a maker must know, because this client differs from the real one

| There | So |
| --- | --- |
| Inside a worn item face priorities count for nothing; the nearer face shows. The game's own sets have such layers too (Bandos body 84 faces) | `export` pushes them under in the server's copy. Look at waist, belt and apron from the front and behind |
| Points of a creature that share a place become one point, with the first one's label; a pivot made of few points then moves | `export` sets them a unit apart. Do not put a pivot's points on top of other points |
| Flat layers one unit apart flicker, and lose pieces on slopes | one priority a layer, rising (`effect.md`) |
| What an effect hides below the floor is drawn over the floor | hide nothing down there: shrink it to nothing or fade it |
| A creature without an attack or death of its own gets a person's, and folds up | give every creature `attack` and `death` |
| Weighted clips go as sampled poses, on creatures only, and cost 13 to 52 times the bytes (Pelagios 1.1 MB of the 4 MB a login may be) | a boss by hand on a frame skeleton is far cheaper (the Grasping Sun 31 KB) |
| All colours a little lighter (brightness curve 0.75, ours 0.8), edges smoothed | nothing |
| A body that has faded whole leaves a trace a few steps of brightness strong until it is taken away | nothing |
| A creature does not turn while a clip plays, and a face order equal to the last one is not sent | turn it first (`forcePositionToFace`), start the clip two ticks later |
| A sampled clip does not hold its last key | `export` lets a sampled death lie 120 cycles longer; take the body away before that ends |
| A weighted clip on an OBJECT does not play | use a classic one; in a room `export` makes that piece a creature that stands still on blocked ground (the carver's cradle) |

## Rooms and lairs

    osrs.py export examples/lair-pelagios DEST --object 63560 --model 1012100 --seq 50640
    node DEST/tsps/install.cjs PATH/TO/server

and then a few lines of Python with `osrskit.mapout.Map` that put `DEST/room.json` on map squares and write `server/data/regions/NUMBER.pack`. Tried in squares the game does not have (x 71 to 79, y 71 to 73): all looked as in our own pictures, walls and furniture block.

- A server takes no floor colour of ours. `rgb` becomes the nearest of the game's underlays (at most 14 of 255 off in these three).
- Ground without paint under a floor of our own cannot be clicked, so nobody can walk there. `export` lays the game's invisible floor (overlay 42) on it.
- `solid` pieces block their whole footprint. Water, slopes and the world outside block only when the tile says so: give `land.py` a function `walk(x, y)`.
- The sea walls and the lair's ground reach 44 tiles out: keep 64 tiles between a lair and anything else.
- A lair cut into hundreds of pieces that all say `solid` (`floor_tiles` in ensemble.json, the Sun's lair: 433 objects, 1.1 MB of models) blocks by `walk` alone. `states=True` exports the forms a plugin swaps in: her eyes, her hands, the print. All of it plays there.
- Many assets in one server: give the kit a list of skeleton numbers (`export.skeleton`), two of our skeletons met on one number made from their bytes. `osrs-gallery/gallery.py` does it for a whole world. That list counts up from 30000, a maker's export takes the checksum of the bytes: they can meet too, and the server then throws ALL custom animations away. `gallery.py` compares the bytes at every build and says which number to change (Old Leaven's flames and the setting sun, 24 December).
- An object number of ours starts at 63400: below it they are the game's.
- Kill a boss in the middle of his special and he finishes that clip, then stands: play his death over it.
- A cast graphic stands on the caster's floor unless its height is sent with it (`cast_up`, or `up`).
- The client draws 25 tiles; a lair wants 60 (its GPU plugin's draw distance).

A weapon's own stand, walk, attack and special: `craft/player-motion.md`. Its clips use the game's skeleton, the stance goes into the item's row, the special needs a plugin (`tsps/SpecialAttack.example.js`). All of it plays there as in our own pictures.

- `MeleeCombatMethod` shows the damage as the wind-up begins. Let the plugin's `hits` give it a delay of HIT / 30 ticks, so that it comes with the blow. The effect with `Graphic.delayed(spot, 36)` comes on the right cycle.

## Someone who talks

`export` writes `chatheadModelIds`; `kit/extra/Work.plugin.js` speaks for anybody who has a `work.json`. By hand: `chain.add(new NpcDialogue(i, npcId, "The line.", "Widow Hesper", 589))` for each line (589 neutral, 611 sad, 568 happy), `EndDialogue` last, `player.getDialogueManager().startDialogues(chain)`. The npc's row needs an action (`"Talk-to"`) that the plugin answers. This client draws the head otherwise than the real one, and `export` corrects for it: it puts a head by its own zero, not by its height, and cuts off what is over 73 units above it (the game's tall hats too), so ours is set lower; and it paints by priority alone, so the inside of a hat's back lay over the face: such faces go under everything.

## An effect that points

An effect on the ground does not turn with its caster. Give it four definitions with `rotation` 0, 90, 180, 270 over one model and one clip (the game's own means): south, west, north, east.

Not tried: more than two players at once, a remote connection.

## A whole encounter

`examples/lair-ferryman` with `examples/ferryman`, fought ten times in a live client. What it took beyond the export (`kit/extra/Encounter.plugin.js` now does most of it, next section):

- **Say when the room changes, as data** (`"when"`, below): which piece takes which state, at which moment of which clip (white: lamps sink, eyes open; fall: back; death: eyes look once more, close, lamps drift out). Every swapped piece on one map square, none sharing a tile; every swapped clip begins at its beginning.
- **Fair play.** `lair.fair(stands, ground, size, mark, ahead)` says from which places his blow can always be left. Seven of 34 falls hit a middling player before he was kept to 31 of his 86 places; none of 24 after. Mend it by where he stands first, then by timing, then by closing tiles. The blow must strike exactly the outline that is drawn, turned as the boss is turned.
- Between player and camera he covers the way out and the click lands on him: let him not follow round.
- **A hit must not cut off his own clip,** or he stands in the special for a part of its time.
- He must be reachable from where players shoot at him, or let the shooter walk up first.
- Black sky for a cave; the rock behind the entrance low enough for the zoomed-out camera; a way in and out large enough to click; marks lie a few units above a modelled floor.
- Numbers: 185 objects, 3.5 MB at login for the whole gallery, 0.2 more for the lair; 32 frames a second on this PC.

## What breaks first when a boss goes live

From the notes of fourteen rounds with some twenty bosses: how many of them had it (one may stand in several lines), and whether `encounter check` sees it. **`osrs.py encounter rehearse EXPORT [--world SERVER]` tries the fight and sees 27 of these 37**: nine in the fights as they were filed, eight with the plugin of that day, ten with the fault put back. Of the other ten six belong to fights that were never written as fight.json or to an older engine; it does not see a step back that his ground forbids (Warden), object numbers a plugin takes while the world runs, the server's own fighting, or lamps that come back after he does.

1. **A clip is cut off, does not hold, or nobody plays it: 7** (the dead stood up again: Pelagios, Windfall, Heartwood, Downcast; Ferryman's special cut by his flinch; Brock's change; one killed in the middle of his special). The unplayed one is seen; the ends are mended by `export` and `adopt`, the cutting by the plugin.
2. **What strikes is not what is drawn, or strikes nobody: 6** (Ferryman, Windfall, Knell, Warden, Toothwalker, Unshorn: whoever struck him from his corner stood beside every run). `check` sees one case (a lane narrower than he is, and he does not step before them first), `rehearse` the rest, and the edge of the mark against the edge of the blow. Answer each attack wrong on purpose, from beside him, at his corner and from afar: it must hurt every time.
3. **The right step cannot be taken, by the visitor or by him: 5** (Ferryman's dead ends, Warden's back edge, Toothwalker refused at a rock for ever, Rimeglass's boulders, the Unshorn shut in by his own hill). The floor is seen now, a round one too; HIS steps by `rehearse`, and a click that lands on his body because he stands between visitor and camera.
4. **Numbers or names that clash, or too many of them: 5** (Ferryman's landing, Crossing, Brock's cub, Rimeglass, Unshorn). `rehearse --world` compares and says where there is room; `gallery.py` stops. Else the server drops that file and all after it in the alphabet, or, when two assets have one name, ALL animations, with one line in its log; the client says nothing.
5. **The answer comes too late: 4** (Gaffer: 0 of 6, Knell: 4 of 25, Brock, Rimeglass). **Seen now** for attacks that have a line: four ticks for a prayer, five on foot, six when it takes two steps. One without a "tell" is taken for a plain blow, so ask yourself.
6. **He turns his back: 4** (Ferryman with every blow he took, Downcast, Warden, Brock at half his health). The plugin turns him now; `check` names the one cause it knows (`walks` without `turns`).
7. **A line that lies, or is missing: 3** (Gaffer's fight half in words, Crossing's "beside you" to one who was hit, Rimeglass's red line for a blow nobody can answer). Missing is seen by `check`, lying by `rehearse`.
8. **The place does not change, or not back: 2** (Crossing, Ferryman), and each time several causes. `rehearse` leaves the fight and kills him; live, too, leave the fight in the middle, and look at every tile after his death.
9. **What stands guard for the visitor kills them: 1** (Toothwalker: led out from under him into the flood). While a blow on the ground is still to come nobody is led out now.
10. What found them: a player of 0.8 to 1.3 s who answers from the fight's own file, ten fights from ten places, three of them walking, each attack wrong once, and the film of the first fight looked at.

**What a visitor needs, from 1,000 answers of that player:** one step out of four ticks 17 of 17; two steps, walking, out of five 64 of 65, out of four 1 of 6; a prayer within two ticks 0 of 6. But every sixth click for two steps lands one tile short, and then a walker needs six. **Where he can stand say his own `stands`** (since 23 December: a tuft of grass, the bank he lay in, his own hill had refused the Toothwalker and the Old Crossing every step of 153 attacks, and nobody had noticed); do not list places inside a boulder.

## Any encounter, from its data

A boss with attacks, a place and a half-health form needs no plugin of his own. `kit/extra/Encounter.plugin.js` plays every `data/encounters/*.json`; the form is written at the top of `kit/osrskit/encounter.py`.

The commands and their order: `craft/encounter.md`, step 10. Here besides:

    osrs.py encounter adopt EXPORT DEST [--add ADD.json]   ids that are free here, squares that are free here, every place moved with them, server files written
    osrs.py encounter rehearse EXPORT [--world SERVER]     its numbers against that server's
    osrs.py encounter same FILED PLAYED [--with ADD.json]  what two fights differ in, in words

Tried with the Gaffer: **no code of his own**; a middling player answered 406 of 411 attacks in time and won ten of ten.

**Whoever mends live brings it back the same day.** An `--add` file or a `"stretch"` (a clip or mark played slower) mends one server; whoever takes the filed piece takes the fault with it. After sixteen rounds seven of our thirteen fights and yards were played otherwise than filed, five were filed nowhere (`trials/2026-12-23-one-truth/table.md`). Rows go into make_fight.py; a longer sign is `R.longer('slam_warn', 150)` in clips.py and the mark's build.py, and the rows after it move; `make_all.sh export`; then `same` until it says "one truth" or names only what is that world's.

**What only the maker knows:** hitpoints; for every attack `pray` (or `null`: nothing helps), `who` and `tell`, one line without brackets or formulas; how far before his middle a projectile leaves (`ahead`); the way out, at a place one can stand beside; the sky. How one gets in belongs to the world. Write no plugin code with numbers in it: `adopt` moves them.

**What a live client added, the same for every boss** (the plugin and `export` do all of it now; single bosses: `trials/*/server-notes.md`):

- The prayer is looked at when the blow LANDS.
- The server lets nobody strike a creature from under it, and would step HIM aside. Where the answer is "in under him" the plugin walks the visitor out to his feet and strikes from there.
- The server's own combat must not steer him: `fightsBack: false`, no attack clip, no turning; whom he faces, when he strikes and what it costs is decided a tick at a time from the file.
- An object of the game used as a door keeps the game's rule from which side it can be used (the small furnace: one side only, and that was the fence). Give the copy `clipMask: 0`.
- **A boss who walks** (four of them, the evening of the same day, 41 to 132 s, 25 of 25 won, `trials/2026-12-22-four-bosses-again`):
  - **This client turns nobody who walks or plays a clip.** The Sand Warden stepped back to have room for his hands and shut them behind himself, away from the shadow on the floor. After a step: turn, wait two ticks, then the clip. (`"before"` does it.)
  - When he steps back, the visitor's own attack follows him in the same tick and stands under his arms again: break it off (`getCombat().reset()`).
  - At the edge of his ground he cannot step back: let him walk round (`before` looks up to six steps far), and give him one row more.
  - **Try the wrong answer too, and the lazy one.** Whoever just clicked "attack" again walked in under the Warden's arms and was safe. A mark must take in the tile a visitor comes back to by himself: three by three, drawn so large (`"scale"` of the part in asset.json), two steps, five ticks. After that 12 of 12 right, 19 of 99 health when wrong.
  - **A tile he is told to look at is reckoned from the middle of his SOUTH-WEST tile, not from his own.** Three by three, told of a tile two steps off, he looked 26 degrees past it, and the great pot poured beside the mug he held out (Tannin, live, 24 December). The plugin tells him of one forty tiles off the same way (`turnTo`), and the stand-ins of `rehearse` and the film reckon as the client does. **When his form changes he stands the way he stood at first** unless he is told again in the same tick (`"wears"`, waking), and whoever comes in later sees him so: a sleeper who holds something out is told every five ticks.
  - **A body this client draws for the first time stands for about a second as it was built, bolt upright,** and only then moves; once per kind of creature and visit. Gravel lay asleep as a creature of his own, stood up straight, lay down again and got up. A sleeper one can SEE gets up in the body he lay in, and is himself when he stands (`"wears"` in `"asleep"`); a change of form is worn at the end of its clip (`"wears"` in `"half"`), when he stands anyhow. At the very first arrival of a visit he still stands about two seconds before he lies: not mended (24 December).
  - **A fight in the game's own place** (Gravel, Troll Stronghold): take the game's map square out of the cache as it is, change only the heights of the floor one fights on, put your own things among its own, and give the pack the square's own archive numbers (`1, square, square, x, y`): with -1 the server says "do not match the active cache" once and quietly uses the old square. The game's creatures come with the place: those of the floor itself are kept away (`onCanSpawnNpc`). `gallery.py`, `real_square`. Where a thing of yours stands for one of the game's (Hasp's two leaves for the great doors), take the game's out of the square (`"without": [18413]`), or both are drawn in one place. **The floor of the fight must hold every tile beside him and under him:** the server steps a visitor there by itself; with nobody on the floor he forgets the fight and begins anew with all his health (Hasp, at his doors). And let a test player count a win only when he has said that he falls: mine took his going for one.
  - **The chat gives a fight away,** and it is quiet now: `craft/encounter.md`, "What the chat says in a fight". `::tells on | off | first` for a visitor, `ENCOUNTER_TELLS=off` for a world in which a fight is judged. *Against it: whoever has just died has nothing to read up.*
  - **A level makes "Attack" move.** With `combatLevel` in the definition a boss above the visitor's level is struck by the right button only; a left click walks. Send varp 1306 = 2 at every login (the client forgets it), not only at the chest: a test player walked round him for a minute. *Against it: a visitor's own choice is overwritten if it was "Depends on combat levels".*
  - **A copied place** (an instance) is drawn at the original's tiles but its people are counted in the copy's: a click reckoned from their tiles goes beside.
  - Between two blows a five-tile boss turned away from a visitor to his north or east: the server measures from his south-west corner and lets go of whom he faces. `npc.setFlag("interaction:keep", true)`, again after each respawn.
  - A mark under a boss must be wider than he is: the Downcast's two soles were 2.6 tiles, his body 2.5. Drawn 1.4 times as wide it is the clearest warning of the four.
  - A basic blow with a reach of one tile and a prayer that stops most of it (16, through the prayer 5) keeps the time between two specials alive; with nothing let through the visitor stood there unhurt for 69 s.
- **A bridge one can walk and a meadow that gives way in nine ticks** (the Old Crossing, live; whole in `trials/2026-12-23-whole-crossing/server-notes.md`): map flag 2 on storey 1 holds; the storey needs a floor of its own (`mapout` lays it). 614 changes, 170 in a tick, came within half a second. **Object numbers go up to 65534 only, for everything in a world together:** one too high, and that file and every file after it is dropped; `export` gives equal pieces one number. What has changed is remembered by place, never by number. What stands there while he sleeps has no name, or the mouse says "Attack Old bridge".
- **A room that comes down: everything in ONE change** (the One That Got Away, live, 23 December). This client builds a map square's objects anew at every change, and a change that comes before that is done throws the build away. Light pieces take 0.3 to 0.5 s; fourteen wall panels with a clip of falling took 2 s, and with a change a tick for six ticks nothing was seen for five seconds, then walls lying on the water. So: all that falls in one change at the very start of the half (it is seen 2.5 s later, with the second line spoken), the ORDER of the walls inside their clips (a first key 25 or 55 cycles longer), and what they turn into in one more change, 330 cycles on. `encounter check` says HURRY where it sees this.
- **A story that wakes a boss** ("talk", live): each click on "continue" shows its change within half a second. A second visitor who asks meanwhile reads "He is telling it to somebody else"; who walks off closes the box, and the table is bare again; the second can then hear it. Put the teller on the SOUTH side, by the door: told in the far corner, the boss stands between the visitor and the camera from the first blow, and covers the ways out of his own mark.
- **A place need not have squares of its own.** The inn stands on the sea of an isle that was there, at the end of a pier one walks (bridge tiles on storey 1, his own pier under them), and the piece of wall with the door in it is the door: `mapout.Map.stamp` with only the tiles of the house. All that changes must still lie on one map square.
- **Object numbers are the first thing a world runs out of** (24 December, twelve places and 1,750 of 2,135 numbers). Lay the places of the fights one after another by the number they really need, not in blocks; export a lair again with today's kit before you count (equal pieces share a number: the Unshorn's field went from 316 to 157, the Old Crossing from 626 to 313). The two largest that are really different: the lair of the Grasping Sun 433, the Gaffer's hall 311.
- **What a blow strikes, one can see; what is seen need not all strike.** Where a mark and its blow differ, the BLOW goes back to what is drawn (decided 24 December), unless that is played worse. Then rehearse whoever does nothing: between the two soles of the Downcast lies a tile that is not drawn, and it is the one straight before him; without it nobody who stood still there was ever hurt. Such a tile stays, and is named. **And play the smaller blow before you keep it:** with the Sand Warden three tiles instead of nine made right answers worse, 24 of 30 unhurt for 17 of 17, because what was safe now lay right beside his hands, and a click there hits HIM. There the blow stayed and the mark grew: two fingers that go round all nine tiles.
- **Our own interfaces in a fight, models and all** (23 December, live: the Gaffer's bulb, the Old Crossing's arch, `trials/2026-12-23-screens`). A drawing of ours is a model in the asset store; the client shows it in a window and in a display at the first try. `kit/extra/EncounterScreens.plugin.js` plays both from two fields of fight.json, "bar" and "reward" (written at its top); Encounter.plugin.js tells it when a blow begins, lands, when he falls.
  - A display of ours stands in place 161:92 (`sendSubInterface`), the game's own boss bar (303) in 161:2 from the login on: hide 303:0 while ours shows and show it again afterwards, or the two lie on each other.
  - **An item place must be a picture (type 5), not a layer:** in a layer the client draws the bare model, a note is blank paper and no number stands beside it. `ui export` sees to it, for places of one item.
  - **The cross of a window does nothing by itself.** `ui export` gives it "Close" and names it `close`; the server answers with `sendInterfaceRemoval()`. Clicks come through `onInterfaceActionButton(ids, ({player, buttonId, action}))`, action 1 for the first word, 2 for the second.
  - What belongs to one visitor (what lies behind the stones) is kept by name on the server and drawn whole every time the window opens: shut and opened again it is as it was, and two visitors have two.
- **What stands on the floor of a fight is no floor** (Rimeglass's yard, 23 December, live): boxes and boulders of the game close their tiles whatever fight.json says, a visitor stops before them, and ways out of a blow reckoned through them are none; he was wedged between the boss and the wall. `encounter check` counts such tiles now (`encounter.shut`): take them out of `place.floor` and reckon `place.stands` again.
- **A blow that lands a tick after its sign gets no "tell"**: the answer is always late (12 of 12). Say in "idea" which prayer to keep on.
- **A clip for the change to the second form** ("half"): played live with Old Brock. Whoever is told to look at nobody (`setMobileInteraction(null)`) turns back to how he stood at first; he must be told where to look in the same breath.
- **A blow whose sign is in the same clip** cannot be answered when it lands a tick later. `R.longer('attack', 120, before=36)` gives the sign four ticks and leaves the blow as quick as it was; move its rows and write a "tell".
- **Pets are the server's own** (`plugins/npcs/Pets.plugin.js`: drop, walk behind, "Pick-up", back after a login). It asks once for more, `pets:extensions`, before anything in `plugins/world` is loaded; so `export` of a creature with an "item" writes `plugins/imported/UnifiedPets.plugin.js` and a row {petId, itemId}. A word in a custom item's "itemDef" (its name, its examine text) stops the server's whole item list: numbers only there, the words go into "objType".
- **Is the world you look at the one you built?** A world that was started twice is not stopped by the number in its file; the old one goes on serving the old map. Ask the server for the file (`/regions/NUMBER.pack`) and compare.
- **A step that is refused** (a rock's edge) shows in no win-count: "won in 97 s, two attacks". Count attacks, not only wins. Refused three times he fights from where he stands.
- An attack that points one of four ways (`ahead`, `outline`, `field`): when the visitor does not stand straight before him he turns first and begins two ticks later (the plugin does it).
- **A field of tiles** (`"fields": {"fall": [[-1, 0], [0, 0]]}`): one mark on each struck tile and the same list as `where`. What is drawn and what is struck cannot differ.
- Map squares east of about x 100 never load in this client ("Loading - please wait" for ever). There is room at y 76 and up.
- A respawn puts another body in his place: look for it, or he stands there and does nothing.

## Sound

Tried in the live client with four creatures. Only the game's own sounds, by number.

**Three ways, best first**

1. **In the clip.** `r.clip('toll', 120, keys, sound=[(36, 3879, 14, 5)])`: cycle, sound, tiles it is heard, tiles at full volume. It lies in the sequence itself (frame sounds, opcode 14), so it plays wherever the clip plays, for everybody near, with no plugin. Asked by the client at cycle 35.5 for a wanted 36. Real bosses use 15 tiles and 5 to 7 at full.
2. **From the server**, for weighted clips (they go as sampled poses and have no frames to carry it): `player.getPacketSender().sendAreaSound(id, x, y, level, 1, cycle, far, near)` in the tick the clip begins, to every player near. `cycle` is the delay in client cycles. Radius 0 is dropped.
3. `sendSoundEffect(id, 1, cycle, 0)`: to one player alone, without a place. For what only they should hear.

**What to know**

- **A sound has a run-up.** The clap 7951 is loudest 0.2 s (10 cycles) after its start, the splash 9203 after 0.12 s. Start it so much earlier: clap at 140 for a blow at 150, splash at 114 for a fall at 120. A bell is loudest at once.
- **The first time it is late**, a third of a second: the client fetches a sound when it is first asked for. Ask for each once at login where nobody can hear it (`sendAreaSound(id, x + 2, y + 2, 0, 1, 0, 1, 0)`): it is loaded and makes no sound.
- **Not on the first cycle.** A sound on a clip's very first key is never asked for (two of the Gaffer's were silent): put it at cycle 1, with a key of its own before it.
- **A browser holds back all sound until the first click** into the page.
- A clip that is cut off (a flinch, a death over it) loses the sounds that had not come yet; one sent by the server with a delay still comes. (Read from the client's code, not tried.)
- **Which one:** a table of ten that were used (bell 3879, clap 7951, breath 11267, spit 10768, stomp 3905, splash 9203 ..), what each is in numbers and how to find another: `trials/2026-12-23-sounds/sounds.md`. Nobody has listened to them; an ear has to judge.


## A place where one works

`osrs.py work adopt EXPORT DEST`, `node DEST/install.cjs SERVER`, restart. `kit/extra/Work.plugin.js` plays every `data/works/*.json`: clicks, stages, window, talk, reward, one visitor at a time. It uses only calls seen to work live in the gallery (the smoke stump, the arch, the talkers) or in the server's own plugins (`persistAttribute`, `addExperiences`, `onItemAction`); its stand-in names any other. *Against:* the whole of it has not been in a world yet. Not known: whether the reward's own word works while it is worn.

## Several visitors at one boss

- In a multi-combat area the server turns a creature to **whoever struck it last, with every blow**. Two visitors, and ours hit nobody for seven seconds and was turned from his own mark. Set `npc.setFlag("combat:no-retaliate", true)` while he has somebody, and choose yourself: one visitor for a round (three blows and the special), then whoever else has struck him; at once when his own dies or leaves.
- The mark strikes everybody who stands in it; warn everybody in the fight, not only the one he faces.
- Objects swapped with `ObjectManager.register(object, true)` change for all; both windows showed the same object at the same time.
- **`attackSpeed` is read before `start`.** A pause set inside `start` goes to the next blow. Let `attackSpeed` say what the coming attack needs.
- A creature that may only stand in some places: `attackDistance` large, no blow unless the visitor is beside it, and `npc.setScriptedMovement(true)` in every tick in which the plugin walks it. Otherwise the server's own pursuit walks it anywhere.

- **Other fights were not fair either:** the blow of the Windfall counted 3.5 tiles where 2.6 are drawn; the Knell, as made, let a middling player out of its ring 4 times in 25. Mended by a ring of the size that is drawn, two tiles from the fence, and one more tick of warning: 19 of 21, then 9 of 9.
- The server steps a large creature aside when somebody stands under it, to any side. Let the plugin do that too, onto a place it may stand on.
- A hoop cannot be struck through its hole: the click falls on the ground behind.

## What the room does, and when

`"when"` in ensemble.json, read by `osrskit.lair.when`: `"special": [[0, "pieces/lamps*", "low"], [30, "pieces/eyes", "open"], [210, "pieces/lamps*", null]]`. Cycle from the first clip of that moment, piece (a `*` takes several), state (`null`: as it stands). A fourth word `"mark"` lays a piece where the blow fell.

- **Film:** `play = R.turns({'special': 240, 'death': 590}, mark=(x, y)); s = R.scene(); play(s)`.
- **Server:** the export writes it into room.json with object numbers. `at = mapout.one_square(room, (83, 72))` puts all of it on one map square, `mapout.swaps(room, at)` gives `{moment: [[cycle, object there, object it becomes, x, y, shape, rotation, laid on the mark]]}` in world tiles. The plugin does `ObjectManager.register(new GameObject(id, new Location(x, y, 0), shape, rotation, null), true)` at tick `cycle / 30`, ends a scene when the next begins, and puts everything back when he stands again.
- It refuses what goes wrong without a word: no such piece or state, two things at once, a piece that shares its tile (the client hides both). The export makes every swapped clip begin at its first frame (`seqRandomStart: false`); the Sun's hands and eyes lacked that.
