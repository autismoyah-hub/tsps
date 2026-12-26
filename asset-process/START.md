# The asset process

**Version 2, 26 December 2026.** Everything needed to make an original Old School RuneScape style asset and see it in the real game client beside Jagex's own: one method, one chapter per kind of asset, one tool. Tried by newcomers who had nothing but this folder: a whole corner of the game in four hours (`trials/2026-12-25-msi-corner`); a creature, a thing, a weapon and the land they belong to in half an hour (`trials/2026-12-26-tallwater`, whose diary mended this page).

## The short road: one or a few pieces, half an hour to two hours

1. **Set up** (a minute). Needs 64-bit Windows, Python 3.11+, Node.js only for fights.
   `python -m venv ../osrs-venv`, `../osrs-venv/Scripts/activate`, `pip install -r kit/requirements.txt`, `python kit/osrs.py game C:/osrs/cache239` (gets the game's files ready, see "The game's own files"), `python kit/osrs.py doctor`.
2. **Read four pages:** `METHOD.md`, `craft/painting.md`, `craft/laying.md` if there is land or a room in it, and the FIRST screen of the chapter for your kind (table below; the rest of a chapter is for looking things up when you are there).
3. **One sentence for the whole job,** and for each piece what that one cause did to it.
4. **A painting for each piece,** then build:
   - creature: `craft/sheet.md` (`osrs.py sheet read PICTURE OUT --high H` gives sizes and paints), body with `Skin` (`osrs.py calls skin`), then `gait`, `strut`, `strike` (`osrs.py calls motion`)
   - thing: `Mass`, `Piece` and `.crisp()` (`osrs.py calls thing`), then `osrs.py scenery look`, `scenery check`
   - weapon or helm: `craft/gear.md`, "Weapons", `osrs.py gear board`, `gear check`
   - person: `craft/figure.md`: dressed from the player's own kit, not modelled
   - land or room: `ensemble.json` and `land.py` (`craft/laying.md`, "The files"), `osrs.py scenery ensemble`
5. **Look at each piece from every side beside real ones, mend the worst, three to eight times.** `check`. Then all of it together in one picture, and say in writing what is weak.

A copy to look into: `trials/2026-12-26-tallwater` (small and whole), `trials/2026-12-26-holdfast` (ten things, five creatures, each with its painting).

## How to read these pages

- Make a folder of your own outside this one. `osrs.py X` stands for `python kit/osrs.py X`, run from this folder; nothing is written into it (pictures without a whole path go to the scratch folder, `out/`, and it says so). The chapters for gear, objects, effects and interfaces shorten it further: `gear study` is `python kit/osrs.py gear study`. `python kit/osrs.py help` lists every command; **`osrs.py calls` is one page with the arguments of everything a script of yours may call** (57 KB: `calls thing`, `skin`, `rig`, `motion`, `effect`, `lair`, `gear`, `window`, `film` are its parts, `calls plant` all about one). A script of your own that imports `osrskit` is started with `osrs.py run SCRIPT.py` and runs in ITS folder.
- **"Found 3 of 8", "passes", "not told from a real one"** in chapters, examples and trials: AI judges were shown four creatures, one of them ours. **On 26 December 2026 that question was found BLIND:** real ones with their knees at their ankles went through it unseen. Such counts prove nothing, and an example praised by one is praised for nothing: choose what to copy by looking at it. How to ask now: `craft/blind.md`. No judge accepts anything; **only the owner accepts an asset**, and so far has accepted none made by this process.
- `trials/` holds worked pieces and tests. `archaeology/` (the evidence behind the rules: every test, every verdict of the owner, what was measured) is NOT in a copy made to be pulled: where a chapter cites it, the rule itself stands in the chapter.

## Kinds

| Kind | Read, in this order | Worked example, and what to take from it |
| --- | --- | --- |
| Several small pieces for one place | the short road above | `trials/2026-12-26-tallwater`, `trials/2026-12-26-holdfast` |
| Creature | `craft/ideas.md`, `craft/painting.md`, `craft/sheet.md`, `craft/creature.md`, `craft/motion.md` | `trials/2026-12-26-three-creatures`: troll, pelican, ringer, the best so far, each with its painting, five clips and critics. `trials/2026-12-26-holdfast/creatures`: five from paintings, body by hand in `body_build.py`, skeleton and clips in `build.py`. `examples/cairnback`: the plainest code for a four-legged beast. `examples/knellkeeper`: two legs, the idea is his body. `examples/kype`: goes on its arms. `examples/wickstalker`: its coat. `examples/first-blockout`: 30 lines to begin from without a painting |
| A body from a drawing of all its sides, or a real body to learn from | `craft/sheet.md`, then as a creature | `osrs.py sheet read`, `beside`, `make` |
| Boss | the four above, then `craft/boss.md`; `craft/sculpt.md` only if you have or can get a sculpt | `examples/ferryman`: the one to copy from. `examples/grasping-sun`: the other one by hand. `examples/pelagios`: the way from a sculpt. `examples/rimeglass`: how armour and wings are built |
| **A whole encounter** (boss, place, fight, files) | `craft/encounter.md` first: it says when to read the others | To be BELIEVED: `trials/2026-12-24-gravel` (believed.md first), then `trials/2026-12-24-hasp` (believed2.md). To be liked best: `trials/2026-12-24-old-leaven`, made from these pages alone; `examples/ferryman` with `examples/lair-ferryman` |
| **A place where one works** (person, trade, thing, window, reward) | `craft/place.md` first: it says when to read the others | `trials/2026-12-23-fresh-place`: its layout; `server/work.json` there |
| **A whole corner:** boss, place, person, trade, things worn and won | `craft/encounter.md`, "A whole corner"; `craft/place.md` | `trials/2026-12-25-msi-corner`: from these pages alone, on another machine |
| Human figure | `craft/figure.md`, `craft/painting.md` | `examples/salt-raker`, all from the game's own parts. `examples/widow-hesper`: only for the talking head and the idle |
| Armour, helm, weapon, icon | `craft/painting.md`, `craft/gear.md` | `examples/gear-stagshell`, `examples/weapon-gaolkey`; from a painting: `foothold`, `hood` in `trials/2026-12-26-holdfast/things` |
| A mage's or ranger's set: robe, hood, capelet, cape | `craft/gear.md`, `craft/robe.md` | `examples/gear-robe`: the cloth. `trials/2026-12-24-fresh-mage`: a whole set, the best so far |
| New movement for a player or townsperson | `craft/player-motion.md` | `examples/weapon-gaolkey/moves.py`, `examples/salt-raker/moves.py` |
| Object, machine, house, wall | `craft/painting.md`, `craft/object.md` | `trials/2026-12-26-holdfast/things`: ten, each with its painting |
| Room, village, any piece of land | `craft/laying.md` first, then `craft/object.md`, `craft/room.md` | `trials/2026-12-26-tallwater/tallwater-ford`: land, small and whole. `trials/2026-12-22-room-w-yetis-back-room`, `examples/room-figurehead`: rooms |
| Lair, arena | `craft/laying.md`, `craft/room.md`, "Lairs" | `examples/lair-ferryman`, `trials/2026-12-22-kinds/second/last-landing-3` |
| Interface, boss display | `craft/interface.md` | `examples/ui-tidetown` (window), `examples/ui-lampwatch` (boss bar) |
| Projectile, hit, floor mark | `craft/effect.md` | `examples/effect-coronation` |
| Putting any of it into a server | `craft/server.md` | |

**Time and machine.** `build` and `find` take seconds, most pictures and `check` 20 to 40, `board`, `walk` and a line-up sheet a minute, `reel` two, `all` four to six (`osrs.py help`, last lines), more when others draw too: run the long ones in the background if your tool calls end after two minutes. Pictures are made in a scratch folder that `doctor` names; `OSRSKIT_SCRATCH` moves it. It may grow to 3 GB: `osrs.py tidy` frees it. **Never empty it by hand: the game's cache may lie inside** (`doctor` says so). When memory is short the kit waits for its turn; `OSRSKIT_LIMIT=1` keeps each command to one drawing at a time, and on a shared machine run at most two commands at once.

**The game's own files** (cache revision 239: `main_file_cache.dat2` and its `.idx` files) are not in this folder, unless it has a `game/` (then `osrs.py game FOLDER` unpacks them from there, and nothing is fetched). Else `osrs.py game FOLDER` fetches them from the public OpenRS2 archive (190 MB) and writes them anew: a copy from there as it is will not do, the client refuses it ("cache group version mismatch"). You have them already: write `{"cache239": "C:/its/folder"}` in `kit/osrskit/config.local.json`. Tried on 24 December from an empty folder.

**Which maker?** Given only these pages, Claude Sonnet 5.6 (high) made most of the good pieces here; Opus 5.6 makes the better boss and place. The cheapest model (Haiku 5.5) did not get there: a barrel body, ears in the air, done after 25 minutes.

**When it is done:** `osrs.py export FOLDER DEST` turns an asset into files a server can take and says if one is over its limits. `osrs.py freeze DEST` makes a fixed copy of all this for one maker or another machine; its file VERSION names the state it was taken from.
