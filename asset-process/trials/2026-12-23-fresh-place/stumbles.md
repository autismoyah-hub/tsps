# Stumbles

Times are Pacific, 23 Dec 2026, to within a few minutes; minutes lost are estimates. Start 16:10, handed over about 17:25.

| Time | Trying to | What the text said or did not say | Did instead | Minutes lost |
|---|---|---|---|---|
| 16:10 | find where to begin for a whole place (person + station + room + effect + window + reward) | START's table has a row for a creature, boss, "whole encounter" with a fight, and each kind alone; none for a skilling place without a fight | read ideas, figure, object, room, effect, interface, gear, player-motion chapters one by one and put it together myself | 3 |
| 16:11 | check the idea is new | ideas.md question 9 says `find "word" obj`; it worked (charcoal found taken at once) | dropped the idea | 0 |
| 16:13 | close a tube of iron hoop with Mass.body | object.md lists body() without saying `top=None` crashes (top=False leaves open); traceback was from deep in sculpt.py | top=False and a row back to the start | 2 |
| 16:14 | own mistake: called bare `python` (not the one given) for an edit; it hung | - | stopped it, used the given python | 2 |
| 16:17 | show the founder saying his own line (figure.md step 1: "one line he says") | `head` has no argument for the line; calls lists none; every head picture says "Thirty years of tides..." | opened kit code (osrskit/talk.py) and call talk.box(text=) from a script of my own | 2 |
| 16:24 | put our own item in a window slot | interface.md says `Slot` takes a folder of ours; does not say the path must be absolute (a relative one is read from the kit's folder: FileNotFoundError); `Icon(folder)` fails with KeyError | absolute path, Slot | 2 |
| 16:24 | choose the ground behind the window | asset.json "spot": the chapter's example says "dungeon"; "dirt" is a KeyError with no list of names | used "arena" | 1 |
| 16:33 | line up the founder as `--as person` / `--as head` | blind.md says the kit picks company itself and lists `--as person`; it stops with "no company \"people\"" and a list of names that includes "people"; no townsperson company ships, and no page says which real townspeople to name | took the seven ids from examples/widow-hesper/asset.json, not knowing who they are | 4 |
| 16:40 | line up the yard | a yard with `land` and no walls is taken for a lair (it says so, and offers `--as room`); room.md does not say outdoor yards are either | `--as room` | 2 |
| 16:40 | line up the window | interface lineup picked three boss HUDs to stand beside a window, although asset.json "peers" were windows; the count would have been void | added "lineup": [window ids] to asset.json | 3 |
| 16:42 | tip the icon's bell over | Model.V has no setter and `calls` has no page for Model or for the inventory picture's lie; upright items look like helm icons | rebuilt with Model.new (signature read from drawn.py) | 4 |
| 17:05 | mend what judges named ("dark bands as detached strips"): laid the hoops on the clay | blind.md is right that a mending can harm: 3 of 8 became 3 of 4 ("lathe-perfect") | went back to the judged copy | 5 |
| 17:25 | film the work with the game's smithing clip (898) | the kit's client draws no hammer in the hand for 898 (a worn warhammer even vanishes during it); no page says which clips hide or replace what is held | filmed with a bronze warhammer and the crush clip 401; the plugin still plays 898 | 6 |

Entries written after the fact (same day; minutes are estimates):

| Time | Trying to | What the text said or did not say | Did instead | Minutes lost |
|---|---|---|---|---|
| 16:21 | make the clay burst from the stock pieces | effect.md names chip/puff/shell but gives no arguments; `osrs.py calls` has Fx but not fxstock | **opened kit code** osrskit/fxstock.py | 2 |
| 16:23 | draw the window's picture | interface.md points to drawn.py's Plate (block, face, dome, ring) without arguments; not in `calls` | **opened kit code** osrskit/drawn.py and ui-crossing/arch.py | 3 |
| 16:26 | film the work: a player, a thing changing state, a graphic on it | no command and no page films work at an object; room.md gives `"when"` only for fights, and `calls film` does not say how a room gets an effect of ours or a player with a clip | **opened kit code** scenery.py (Room, turns) and stage.py (Scene), wrote yard/film.py | 8 |
| 16:26 | dress the film's player with a hammer | a player line with item 2347 stops the client: "item declares no wear position" (no page says which items a player line takes) | left it out, later 1337 | 2 |
| 16:28 | give the yard mottled ground and a path | `land.py` is only described in the class (room.md names it for outdoors, without the form) | **opened kit code** scenery.py class Land and an example land.py | 4 |
| 16:28 | stand walls and fences one by one | ids for a plain fence or stone wall are not findable by `find` (no names); no corner guidance for a walled yard with fence on two sides | copied ids from `scenery real` of the Lumbridge smithy, fixed CLASH by trial | 5 |
| 16:45 | give the founder a clip and the player the same as an emote | player-motion.md is about weapons and townspeople; nothing on an emote a held item gives | reused the townsperson way | 3 |
| 17:05 | get files a server needs for a skilling place | server.md covers creatures, items, rooms, effects, interfaces and boss encounters; nothing on an object worked by a player (click, states, window buttons, giving a reward) | grepped kit/extra/Encounter.plugin.js and wrote a plugin with guessed calls | 6 |
| 17:15 | `gear board` with a tankard as a peer | fails late with "item 1919 declares no wear position" | removed it | 1 |
| 17:18 | export again after a change | `export` refuses a folder that is not empty | removed my own export folders and exported again | 1 |
| all day | stay inside the frozen folder | `doctor` shows the kit's config reading the game cache, a server's item table and interface states from folders elsewhere on this PC; START mentions only the cache | let the kit read them; did not open them myself | 0 |

What could not be done as asked: nothing was refused by the kit, but **no single kit command films the work**; `work.webp` comes from my own yard/film.py.
