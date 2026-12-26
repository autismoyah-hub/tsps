# The asset process

**Version 1, 25 December 2026.** What three months of trials taught, in one place; tried by an agent on another machine that had nothing but this (`trials/2026-12-25-msi-corner`: all twelve kinds of asset in four hours).

Everything needed to make an original Old School RuneScape style asset and see it in the real game client beside Jagex's own: one method, one chapter per kind of asset, one tool.

1. Needs 64-bit Windows, Python 3.11+, Node.js for fights. Here: `python -m venv ../osrs-venv`, `../osrs-venv/Scripts/activate`, `pip install -r kit/requirements.txt`, `python kit/osrs.py game C:/osrs/cache239` (gets the game's files ready, below), then `python kit/osrs.py doctor`.
2. Read `METHOD.md`, then **`craft/painting.md`** (every asset begins with one painting since 26 December), then the chapters for your kind of asset, in the order of the table below.
3. Open the worked example, look at its pictures and read its `build.py`. Copy its layout, not its design.
4. Make a folder of your own outside this one and start at step 1 of the method.

**How to read these pages.**
- `osrs.py X` in a chapter stands for `python kit/osrs.py X`, run from this folder; nothing is written into it (pictures without a whole path go to the scratch folder, `out/`, and it says so), so make yours elsewhere. The chapters for gear, objects, effects and interfaces shorten it further: `gear study` is `python kit/osrs.py gear study`. `python kit/osrs.py help` lists every command; **`osrs.py calls` is one page with the arguments of everything a script of yours may call** (55 KB: `calls skin`, `rig`, `motion`, `effect`, `lair`, `gear`, `window`, `film` are its parts, `calls plant` all about one). A script of your own that imports `osrskit` is started with `osrs.py run SCRIPT.py` and runs in ITS folder.
- **"Found 3 of 8", "passes", "not told from a real one"** in chapters, examples and trials: AI judges were shown four creatures, one of them ours. **On 26 December 2026 that question was found BLIND:** real ones with their knees at their ankles went through it unseen. Low counts prove nothing; how to ask now: `craft/blind.md`. No judge accepts anything; **only the owner accepts an asset**, and so far has accepted none made by this process.
- `trials/` and `archaeology/` hold the evidence: every test, every verdict of the owner (`W1`), and what was measured of form (`W2`), motion (`W3`), figures and gear (`W4`), scenery, effects and interfaces (`W5`). Open them to check a rule, not to begin. `archaeology/` is not in a copy made to be pulled. A copy made by `freeze` carries only the trials that a chapter names, without their films and exports; every rule stands in the chapter itself.

| Kind | Read, in this order | Worked example, and what to take from it |
| --- | --- | --- |
| Not yet decided what to make | `craft/ideas.md` | |
| Creature | `craft/ideas.md`, `craft/creature.md`, `craft/motion.md`, `craft/blind.md` | `examples/first-blockout`: 30 lines to begin from. `examples/knellkeeper`: the design to copy from, the idea is his body (found 1 of 8, a real one in his place 3 of 8). `examples/cairnback`: the plainest code for a four-legged beast. `examples/kype`: goes on its arms. `examples/wickstalker`: only for its coat, it was always found. `examples/sedgeback`: short, but its legs are pipes |
| A body from a drawing of all its sides, or a real body to learn from | `craft/sheet.md`, then as a creature | `osrs.py sheet read`, `beside`, `make` |
| Boss | the four above, then `craft/boss.md`; `craft/sculpt.md` only if you have or can get a sculpt | `examples/ferryman`: the one to copy from (3 of 16). `examples/grasping-sun`: the other one by hand (2 of 16). `examples/pelagios`: only for the way from a sculpt (9 of 16). `examples/rimeglass`: only for how armour and wings are built (always found) |
| **A whole encounter** (boss, place, fight, files) | `craft/encounter.md` first: it says when to read the others | To be BELIEVED: `trials/2026-12-24-gravel` (believed.md first), then `trials/2026-12-24-hasp` (believed2.md). To be liked best: `trials/2026-12-24-old-leaven`, made from these pages alone; `examples/ferryman` with `examples/lair-ferryman` |
| **A place where one works** (person, trade, thing, window, reward) | `craft/place.md` first: it says when to read the others | `trials/2026-12-23-fresh-place`: its layout; `server/work.json` there |
| **A whole corner:** boss, place, person, trade, things worn and won | `craft/encounter.md`, "A whole corner"; `craft/place.md` | `trials/2026-12-25-msi-corner`: from these pages alone, on another machine |
| Human figure | `craft/figure.md` | `examples/salt-raker`, all from the game's own parts. `examples/widow-hesper`: only for the talking head and the idle |
| Armour, helm, weapon, icon | `craft/gear.md` | `examples/gear-stagshell`, `examples/weapon-gaolkey` |
| A mage's or ranger's set: robe, hood, capelet, cape | `craft/gear.md`, `craft/robe.md` | `examples/gear-robe`: the cloth. `trials/2026-12-24-fresh-mage`: a whole set, the best so far (found 2 of 16) |
| New movement for a player or townsperson | `craft/player-motion.md` | `examples/weapon-gaolkey/moves.py`, `examples/salt-raker/moves.py` |
| Object, machine, wall | `craft/object.md` | `examples/scenery-chandlery`: for the code; its machines were found |
| Room, village, any piece of land | `craft/laying.md` first, then `craft/object.md`, `craft/room.md` | `examples/room-figurehead`: for the code; the room that passes is `trials/2026-12-22-room-w-yetis-back-room` |
| Lair, arena | `craft/laying.md`, `craft/room.md`, "Lairs" | `examples/lair-ferryman`; the lair that passes is `trials/2026-12-22-kinds/second/last-landing-3` |
| Interface, boss display | `craft/interface.md` | `examples/ui-tidetown` (window), `examples/ui-lampwatch` (boss bar): for the code, both were found |
| Projectile, hit, floor mark | `craft/effect.md` | `examples/effect-coronation`: for the code, all its parts were found; those that pass are named in the chapter |
| Putting any of it into a server | `craft/server.md` | |

**Time and machine.** `build` and `find` take seconds, most pictures and `check` 20 to 40, `board`, `walk` and a line-up sheet a minute, `reel` two, `all` four to six (`osrs.py help`, last lines), more when others draw too: run the long ones in the background if your tool calls end after two minutes. A good piece took 8 to 14 rounds of building and looking. Pictures are made in a scratch folder that `doctor` names; `OSRSKIT_SCRATCH` moves it. It may grow to 3 GB: `osrs.py tidy` frees it. **Never empty it by hand: the game's cache may lie inside** (`doctor` says so). When memory is short the kit waits for its turn; `OSRSKIT_LIMIT=1` keeps each command to one drawing at a time, and on a shared machine run at most two commands at once.

**The game's own files** (cache revision 239: `main_file_cache.dat2` and its `.idx` files) are not in this folder, unless it has a `game/` (then `osrs.py game FOLDER` unpacks them from there, and nothing is fetched). Else `osrs.py game FOLDER` fetches them from the public OpenRS2 archive (190 MB) and writes them anew: a copy from there as it is will not do, the client refuses it ("cache group version mismatch"). You have them already: write `{"cache239": "C:/its/folder"}` in `kit/osrskit/config.local.json`. Tried on 24 December from an empty folder.

**Which maker?** Given only these pages, Claude Sonnet 5.6 (high) made most of the good pieces here; Opus 5.6 makes the better boss and place. The cheapest model (Haiku 5.5) did not get there: a barrel body, ears in the air, done after 25 minutes.

**When it is done:** `osrs.py export FOLDER DEST` turns an asset into files a server can take and says if one is over its limits. `osrs.py freeze DEST` makes a fixed copy of all this for one maker or another machine; its file VERSION names the state it was taken from.
