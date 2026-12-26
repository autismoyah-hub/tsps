# Notes on the process (for whoever keeps the kit and the chapters)

**To take over: `kit-changes/for-the-tree-of-1200.patch`** (`patch -p0` above `kit/`), my changes laid by hand onto the tree as it stood at 11:57. It was tried on a copy: the offline tests pass (52 skipped, they need the game), and the 48 fights come out the same with that kit. The tree itself I did not touch.
`kit-changes/kit.patch` is what he was made and judged with, against the tree of 07:14; it does not fit the tree of today, which had mended 1, 2 and 4 below in its own way meanwhile. Where it had, the tree's way was kept.
Each change has a test in `kit/tests/test_kit.py` unless said otherwise. The films, the line-ups and the exports here were made with the older kit; nobody has filmed him with the merged one.

**Three silent faults that can have spoiled an earlier fight on a live server:**
1. **The plugin changed only the first of many equal tiles.** `become()` kept its book of what stands where by the NUMBER of the thing that stood there. Many tiles with the same grass that become the same mud: the first changed, the rest were taken for done. It is kept by place now. *Whose fight this touches:* the Old Crossing (whole5), whose meadow has shared floor pieces.
2. **`encounter adopt` and `encounter film` threw away fight.json's own changes** when the room has a moment of the same name (`{**mine, **room}`): the Old Crossing's `wake` lost every tile of grass that gives way. Both lists count now (`mapout.both`).
3. **The film's client cannot swap a thing of the game,** nor put one where nothing stands: it drew the unchanged field and said nothing. `fightfilm.swappable` puts a twin of the game's piece, or an empty piece, wherever the fight will change something. (whole5's `film.py` did that by hand.)

**And:**
4. The film turned his back to the visitor after each step (found by the maker of `fresh3`; their cure said it again every 15 cycles from outside). The recorder now says "face" again with every step. Seen failing with the old recorder.
5. `encounter film` fell over the empty body that stands there while he sleeps (`np.ptp` of nothing). No test of its own; the films are the proof.
6. New in fight.json: **`"above"` / `"below"`** on an attack (a share of his health): it belongs to one form only. Needed as soon as a second form has LOST what an attack comes from. The film waits until the late ones have been seen.
7. New: **a ring that ends,** `{"beyond": 4.3, "within": 8.4}`. With `"beyond"` alone he struck the whole floor, also where nothing was drawn.
8. New in `"asleep"`: **`"act": {"seq", "ticks", "tell", "then"}`**: what the visitor does to him before he gets up (here the game's own shearing motion, 893). On a server the click on the hill ("Shear") would be the better cause than standing beside it; I could not try that here.
9. New in `"asleep"`: **`"near": 2`** (he sleeps on until somebody is as near as that; before, whoever set foot on the floor woke him) and **`"face": [x, y]`** (which way he lies; he had turned to the gate, and jumped when he got up).
10. `encounter begin` was not used: with six effects and two forms I wrote `make_fight.py` from the last one. `encounter check` was right every time.

**What `encounter check` cannot see, and what found it.** The run struck BEHIND him: my outline lay the wrong way round. Check, both films and every picture were content; "answered right" of course hurt nobody. `export/many_fights.py` plays 48 fights from places all over his ground, with a visitor who begins far off (he walked 198 steps; in the films he had never taken one), and counts BOTH ways: right answers must be hurt by nothing, **wrong ones by everything**. The second half found it in one go. Ten lines of it belong into `kit/tests` or `encounter check`.

**The two stand-ins in the kit do not wake a sleeper with `"near"`:** their visitors stand too far off (`export/fight_steps.txt`: he sleeps through).

**How tall is a boss?** Measured: all 266 different npcs of three tiles or more and level 200 or more, first frame of the idle, definition scale on, unseen faces out (`questions/size.py`). In players of 190 units, a tenth / the middle / nine tenths:

| Tiles | How many | Height |
| --- | --- | --- |
| 3 | 96 | 1.0 / 1.8 / 3.1 |
| 4 | 36 | 1.2 / 1.4 / 3.1 |
| 5 | 99 | 1.4 / 3.1 / 4.1 |
| 6 | 18 | 2.6 / 3.4 / 3.9 |
| 7 | 16 | 2.5 / 3.5 / 4.3 |

`boss.md`'s "3 to 6 players" is too high: nine in ten five-tile bosses are under 4.1. The other maker's "a player and a half" is the long, low ones (bears, dragons, spiders) that happened to stand beside him. Four-footed ones that carry themselves high: Cerberus 2.4, Ba-Ba 2.5, king kurask 2.7, Jad 2.8. (The editor measured 129 the same morning and says the same, `craft/boss.md`: beasts one and a half to two, upright ones about three. Mine is 2.9 in his wool, 2.3 shorn without the shears: for a beast he is high, and I left him so because he is a hill.) **Write: about 3, long low beasts 1.5, nobody over 4 without a reason.** `creature.md` says the same "3 to 6".

**The chapters**
- `creature.md` could say what fur is: rows close together, every second one a ridge, ends of unequal length, tone by lock from root to tip (king kurask's back). I had three coats before I looked at him again.
- `blind.md`: when judges name the same THING six times, change or drop that thing first. I mended round it.
- When the definition scale is changed after the walk is made, `gait(travel=...)` must be changed with it; `osrs check` could compare the two.
- **`s.shag` and `examples/fleece` (tree of 10:35) were what I had lacked:** three coats of my own in two hours, the editor's way in ten minutes. First judged here: of the wool itself they said less than before, of the green on it the same. Locks as joints of their own (their tips in the rig) let the whole coat stand on end.
- A new company for `company.json`, only in `kit.patch`: `fields`, six real pastures.
- **The same sign must not mean two things in one fight.** A white line round the struck ground for one attack, round the safe ground for another: one of three judges read the second the wrong way round, six of six. No chapter says it.
- A line-up sheet failed once without a word (one of 64: only a line of the renderer's); I drew it again.
