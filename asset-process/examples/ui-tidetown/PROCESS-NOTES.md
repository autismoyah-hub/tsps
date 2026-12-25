# PROCESS-NOTES (written as it happens)
Frozen copy: E:/unified-scratch/frozen/v8, VERSION 2026-12-22 00:08 73a9336fed79

## Setup
- `doctor` works first time. It names cache242, ui_states, client; all found. To not write into the frozen copy I set PYTHONDONTWRITEBYTECODE=1 (the text does not say to; a plain run would leave __pycache__ in the copy).
- START.md step 3 says open the worked example and read build.py: it is a boss HUD. There is no worked example of a WINDOW with clicks, item slots, hover or a reward, which is most of this job.
- `ui find` has no words for "what a window does": finding the real turn-in windows took about 15 guesses (coffer, exchange, shop, task board...). A short list in interface.md of real windows by job (shop, hand-in, reward, board) would save that.
- `ui study` on 941/942 (port task board) draws only a close button / two wells; 753/819 miss their contents. Several of the recent windows are therefore poor references. The text warns of this.
- `find "salvage" item` prints ids and internal names with an EMPTY display-name column for every item, so a player-facing name has to be guessed from the internal name.

## Found while making it
1. `osrs.py export FOLDER DEST` (START "export FOLDER DEST", METHOD step 9) refuses an interface ("has its own command") and still leaves DEST behind with empty game/ and tsps/ folders. Did: `ui export`, deleted the empty DEST. The text in METHOD should say `ui export` for interfaces.
2. Pointed-at and pressed: nothing in the kit or the chapter. Parts carry one action and no listeners; "a server can send four things" leaves no way to show hover. Did: a Swap of four looks per button, shown as states; said in server.md that it needs a client script.
3. A button or card with several menu options: `Box`/`Button` take one action, and the `flags` bit rule is not documented. Did: own node (lib.Zone), flags = sum(2 << i). Untested in a client. The exported widgets have no name (opbase), so a menu would presumably show "Choose" without the item's name.
4. A single item slot at a chosen place: `Items` is a grid only. Did: own node (lib.Slot) appending to the kit's internal k.grids / k.items.
5. Exported files list the item grids but not which item goes in which slot per state. Did: a table in server.md.
6. Exported `steps` run only between neighbouring states in save order; nothing checks that they reproduce the pictures. Did: replay.py (apply the calls, compare pixels). Worth putting into `ui check`.
7. `ui build` does not refresh `tsps/`. After adding parts, the old export replayed onto the new states differed by thousands of pixels (component numbers had shifted). I only noticed because of my replay. `ui export` should be part of a build, or `check` should say the export is older.
8. The preview draws item icons above everything. In the client they lie in their layer, so a panel placed over a slot would look wrong here and right there, or the other way round. Did: kept everything off the slots and emptied them when the cards are hidden. An item also cannot be dimmed or hidden by name.
9. Pictures inside a window: the chapter says parts are "the game's" and "nothing here can look half drawn", and says nothing about drawing an illustration. The game's sprite set has no buildings or water; `ui sprites wall,roof,water` lists the texture NAMES but draws only a few (no data behind most), with no word that the others were skipped. Did: drew the town from wells and rects, and judged it at play size.
10. See-through rectangles: `ui check` calls a large opaque-enough rect BAD but passes see-through 200. Water and sky here are stacked rects at 200-225. That passes the check by the letter; whether real windows ever stack them I did not verify. The rule should say what a large see-through tint may be used for.
11. `ui study`/`ui board` draw 943 (sailing cargo hold, 2025) with no frame or backing, so its items float on the game. Left it off the board. 941/942 come out nearly empty, 753/819/935 without contents: for "windows of the last years" the usable references are few.
12. `ui draw` of 17 states makes a picture too large to read in one look. Did: sheet.py (chosen states, chosen zoom, chosen crop). A `--zoom 1 --cols N` would do.
13. `over` needs a creature (`npc` or `asset`); for a window with none I used a Sailor npc on sand.

## What helped
- The grammar table in craft/interface.md (window margins, fonts, colour names, bevel families, 25-30 high buttons): the first build already sat like a real window.
- Parts that refuse to be too small or cut, with the exact size needed; `ui check` found two clipped icons.
- Blockouts chosen at play size (`ui board A --versus B,C`): it settled the design in a few minutes.
- `ui board` beside real ones over the same game picture, `ui sprites`, `ui find`, the drivable-states rule.
- METHOD's "name the single worst thing" after each look.
