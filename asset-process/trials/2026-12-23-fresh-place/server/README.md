# Server files (never installed or run)

Ids used: npc 50200; item 50200; objects 63400 mould, 63401 beam, 63402 trough, 63403 crown off, 63404 waist off, 63405 bare, 63406 cracked; graphics 50200 crown, 50201 waist, 50202 lip; player clip "ring" 50210; window group 30980; drawing models 1111000 on.

1. In each of `founder/`, `handbell/`, `burst/`, `window/` and each folder under `yard/pieces/`: `node .../install.cjs PATH/TO/server` (each folder's README.md says what it holds and what a server refuses).
2. `yard/room.json`: place with `osrskit.mapout.Map`, then set `AT` in the plugin to the mould's south-west tile.
3. `BellFounder.plugin.js` into the server's `plugins/world`, with `data/30980-states.json` beside it. Read its head first: some calls are guessed.

**Added later the same day by the editor of the process:** `work.json` (written by `osrs.py work begin` and `make_work.py`) says all this as data; `osrs.py work check`, `film` and `adopt` take this folder. `BellFounder.plugin.js` with its guessed calls is no longer needed: `kit/extra/Work.plugin.js` plays it. The window was exported anew, and again on 23 December with the crack that runs on (`make_work.py`, `window/build.py`).
