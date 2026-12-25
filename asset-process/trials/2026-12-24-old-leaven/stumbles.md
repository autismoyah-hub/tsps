# Stumbles

Times are Pacific, night of 23-24 Dec. "Lost" = minutes.

| time | trying to | what the text said or did not say | did instead | lost |
|---|---|---|---|---|
| 23:36 | draw a paddle handle with s.bar | s.bar(path, w, col) takes a LIST of points; not in the printed `calls` excerpt I searched, creature.md names it without arguments | read kit/osrskit/sculpt.py | 2
| 23:31 | (my own slip, not the folder's) a stray `python -` waited on stdin and held the build | - | stopped my process 16344 | 10
| 23:44 | build the lair | craft/encounter.md lists lair/build.py and `osrs.py build FOLDER` for assets; `build` wants asset.json (a lair has none); `run SCRIPT.py` runs in the CALLER's folder, so the script's relative 'pieces/' and ensemble.json were written into the frozen kit folder (I removed both; nothing else there was touched) | chdir to the script's folder at the top of build.py | 3 |
| 23:46 | fill in fight.json | encounter.py's header says the room's 'when' is 'usually left to the lair's own when in ensemble.json, which export puts into room.json'; `check` then says '"when" has no wake' until it is copied into fight.json | copied room.json's when into fight.json | 1 |
| 23:58 | draw the peel's blade with gear.plate | `calls` has no page for osrskit.gear (plate, decal, ladder, bind_like); gear.md names `plate` without saying its points are (up, back) while Skin.pts takes (x, up, back). Nothing fails: the blade is simply drawn elsewhere | read examples/weapon-gaolkey/build.py, then looked at the board | 3 |
| 00:28 | board ours against two real ids | `help` shows `board FOLDER --versus F,F,F` (folders only); ids must go in "peers" | put them in asset.json | 1 |
| 02:15 | health over many pieces | `help` writes `health FOLDER,.. `; a comma list was taken as ONE folder name ('NOT LOOKED AT ... FileNotFoundError') | gave the folders as separate words | 1 |
| 02:29 | is the fight fair? | `encounter rehearse` said 0 broken, 0 not fair, while my own count (craft/encounter.md step 3) found 39 of 75 places of his from which the farthest floor tile is 9 to 11 tiles from safety with 4 ticks to move (8 tiles running). rehearse's 'far off' is not the farthest tile | counted myself; two ticks more warning | 4 |
| 02:45 | shrink the pet by editing its asset.json | `osrs.py pet` rewrites asset.json (spread over lines, with the item's frame), so an edit by pattern silently did nothing an hour earlier | edited it as JSON | 0 |
| 23:31-02:50 | judges | blind.md says start a fresh agent per sheet and "give it a copy under a name that says nothing": no command makes such copies or collects the answers into a csv; written by hand | copied sheets to md5 names; typed the answers into export_src/judges.py | 10 |
| 00:17 | choose company for a four-tile boss | the kit's own company was "too few are left" with a Gemstone crab and three older ones; blind.md says name the right ones in "lineup" but gives no list of safe four-tile bosses | tried three lists, looking at each sheet | 8 |
| 00:05 | arms and body that squash | nothing says that '<joint>.scale' on a parent scales every child too (arms doubled in the death) | gave the arms a counter-scale; saw it only in the reel | 6 |
| 01:47 | a floor that does not look flat | land tiles' underlays blend, overlays make a hard chequer; no chapter shows a paved outdoor yard (room.md says "the safest is the game's own ground tiles", which judges called one flat brown) | drew the floor as pieces with L.scatter | 15 |
