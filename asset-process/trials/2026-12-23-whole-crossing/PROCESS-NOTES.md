# Process notes: where the written process or the kit was wrong, missing or slow
- **scenery.standing_at** (so `ground.place`) looks only at the map squares of the two ends of its reach: from 33 tiles on, the squares between are left out and the MIDDLE of the donor comes without a blade of grass. No message. Cured in my copy (kit/osrskit/scenery.py: a range instead of a set of two). Two judges had already named the bare lawn.
- **No bridge in the kit's ground.** The client shows a storey one lower where the map says flag 2 on plane 1; `ground.place` throws the flags away, `Land` and `mapout.Map.write` cannot write them, and both give every upper storey 240. Added: `flags` and an own `high` on plane 1 (counted from the ground BELOW it, not from zero: my first deck floated).
- **The form has no sleeping boss.** fight.json knows no "nothing happens until somebody comes". Added `"asleep": {"npc", "ticks", "clear", "timeline"}` to the plugin in my copy (18 lines) and three empty faces as the npc that stands there meanwhile. The kit's own plugin passes the field over and plays the rest; there the crossing vanishes with his first attack.
- The same plugin says "It misses you" once for every damage row: a blow of nine tiles is nine rows and nine lines. My copy says a line once a tick.
- `where` cannot name tiles about a mark ("these nine"): nine rows with an outline of one tile each. A list of tiles would say it in one.
- A frame base holds 255 groups, four to a joint: an effect with a joint for each of 64 tiles is refused (at write, after the clip is made). effect.md does not say it; fades instead of joints are the way.
- `Model.new` takes labels per vertex; a wrong count is found only at save.
- `lineup --as lair` centres on `look_at`; the empty edge of our own land (34 tiles) stood black in the far camera and would have named us alone. Say in room.md: 50 tiles of land.
- Three of nine real crossings were picked every time they stood on a sheet (2562,3254; 1311,3516; 2991,3384). Company for a kind nobody asked before needs a round of its own.
- `ps`/`kill` by a word that another worker's scripts share is dangerous on this PC: name your own folder in every command line you may have to stop.
- `reel`, `lineup` and `board` take 20 to 60 seconds each when three others draw: two judges' sheets a minute is the real speed of the second round.
- creature.md's limb with even rings of one count (`stagger=False`) was named by three judges of six as "ringed tubes"; staggered rings of seven, only where the form changes, were not (see BLIND-TESTS). The chapter offers both and does not say which is found.
- `tests/fight.cjs` stands every boss still: its `getMovementQueue()` answers with nothing. A boss that `walks` and whose next attack has a `reach` then waits for ever and the log ends after one line, which looks like a broken fight. With four words more (`kit/tests/fight_steps.cjs`: a step moves him) both forms and all four attacks play.
- `export` refuses a folder that is not empty and still ends quietly: after a small change the old export stays, and `encounter check` is content with it. Delete first (make_all.sh does).
- The kit copy differs from v36 in `scenery.py`, `mapout.py`, `encounter.py` (adopt moves the sleeper's npc number too), `company.json` (rivers), `extra/Encounter.plugin.js`, and one new test.
- At about 22:08 I stopped jobs of mine by the words `judge/q` and `make_sheets`: those words could have fitted another worker's scripts on this PC. Nothing showed that they did; if somebody's sheets broke off then, that was me.
- What I left for last was the worst: the form below half stood unjudged until 23:50 and was a pink carpet. "Everything exists by 22:45" should say "and everything has been looked at beside real ones once".

## Second night
- `lineup --special --swap 6609` ends with one quiet line and no picture when no special is known for that id; the loop goes on. Eight sheets were missing before I looked.
- The kit's `fight.cjs` changed (a boss that steps, `near`), so a trial's own `standin.py` that patches it by exact text broke three times. It would be better in the kit, as an option.
- `when` in ensemble.json cannot swap a piece of the game's (only ours). For the server it is easy (`changes.json`), for the film I had to make copies in the scratch folder (`what_gives_way` in lair/film.py). A row "the game's object at x,y becomes ours" would serve both.
- `when` goes by the piece's name: two tiles with one piece change together. Name shared pieces by their wave.
- Pieces that stand on one tile and change hide each other: the check says it only when the scene is drawn.
- `Scene(overlay)` wants `overlay.build()`; given the overlay itself the client only says "syntax incorrect (os error 123)".
