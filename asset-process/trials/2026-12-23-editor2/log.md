# Log of the second edit, 23 December, from 02:10

The fourteen stumbles of the fresh maker (`E:/unified-scratch/night/fresh/stumbles.md`), what was done for each, and what is not. "Kit" means the tool was changed so that the text need not apologise. Nothing here says that a piece is accepted.

| # | Stumble (minutes lost) | Done |
| --- | --- | --- |
| 1, 3 | labels for a new skin on a real skeleton, by hand (4 + 8) | **Kit:** `skeleton.wear(skin, npc, {'jaw': [53, 54]})`, one call before `finish`. Numbers below. motion.md, "A new skin on a real skeleton", is written round it |
| 2 | no word on how a script reads a real model (1) | motion.md step 2, one line |
| 4, 9 | `reel` past two minutes; a line-up sheet takes 70 s, not 5 to 15 | true times in START and at the end of `osrs.py help` (measured: `times.txt`) |
| 5, 14 | what "faces fold over" means, and what may be left | **Kit:** `check` counts a fold only where two joints meet and both faces are large enough to be seen (16 square units, half a pixel in the game); inside one stiff part it was rounding to whole units. A clip of the game is now held against its real owner in the very same clip, not only against the peers' walk. motion.md, "Look", says what a fold is, where it shows, how many may stay |
| 6 | company of older models, scorpions, a big cat (5) | **Kit:** `lineup` takes creatures of our years AND of our kind, prints whom and why. blind.md says what to do when too few are left |
| 7, 8 | the see-through disc: one peer had it, nobody on the sheet | creature.md, blind.md: only when the real one it is made after has it AND one on the sheet; `lineup` prints who on the sheet's company has one |
| 10 | `--zoom 9` refused after a full start (1) | **Kit:** refused before anything is loaded, in every command; the range is in the help |
| 11 | no cheaper way to judge again | blind.md, "Counting, and counting again after a mending" |
| 12 | no list of places for `--at` (4) | **Kit:** a wrong name lists all of them; the help names them |
| 13 | group picture small | **Kit:** `group --zoom` |
| 13b | films 218 to 316 pixels wide (6) | **Kit:** `reel X --big`, `motion X CLIP PEER SEQ --big`: about 640 pixels a creature, from the client itself, on `--spot` |

## 1. `wear` against labels by hand

How it chooses: a piece that spans the middle takes only labels on the middle line, a piece on one side those of the limb it lies on; every ring that `cut`, `ring`, `limb` or `leg` made goes with one joint (the skin now remembers its rings); where two neighbouring rings would leave out a joint between them, the nearer takes it; what lies on no limb is one stiff lump. Then hidden pins move the centre of all vertices with a pivot label, ours and theirs together, onto the real turning point, so the rule "no visible vertex may carry a pivot label" is gone.

Widest opening of the skin, as a share of the body, and edges stretched over twice:

| Rotwood lizard on 13029 | idle | walk | attack | death |
| --- | --- | --- | --- | --- |
| the maker's first labels (his keepA) | .082, 28 | .151, 69 | .294, 137 | .177, 124 |
| his labels by hand at the end | .053, 8 | .054, 25 | .119, 75 | .122, 47 |
| nearest label, no pins (what one would write first) | .077, 17 | .114, 49 | .212, 175 | .151, 168 |
| **`wear`** | .057, 8 | .063, 18 | .115, 87 | .113, 61 |
| the real Grimy Lizard, the same clips | .041, 5 | .060, 21 | .146, 111 | .118, 62 |

| Donkey on 2837 | idle | walk | defend | death |
| --- | --- | --- | --- | --- |
| by hand | .032, 0 | .068, 11 | .082, 10 | .098, 18 |
| **`wear`** | .039, 0 | .073, 9 | .085, 9 | .095, 20 |

The starter blockout, merely stretched to their length, width and height, on goat, cow, alpaca, unicorn, iguana, bear and graahk: between .06 and .16 in idle and walk where the real ones are .04 to .21; the unicorn .21 and .25 (its legs are not where the blockout's are). Not tried: a biped, a bird, weighted skeletons (refused as before).

## 2. Whom `lineup` takes now

For the lizard, before: 8 of 12 older than model 49000, giant scorpions, a sabre-toothed kyatt. Now: Pygmy hippo, Blood jaguar, Jaguar, Grimy Lizard, Maxilla beast, Strangled Lynx, Venator, Iguana. For the donkey: Oryx, Sunlight antelope, Alpaca, Impaler deer, Gryphon first. One body in several paints counts once; townspeople are out, animals that cannot be fought are in. **The same seed gives the same sheet, but seeds of before give other sheets now**; counts made with the old company stay what they were, of that company. Not judged: no judge was asked whether the new company is fairer.

## 3. The helper (Claude Sonnet 5.6, 02:36 to 02:45)

Told only to follow START, put a new skin on a real animal's skeleton of its choice, look at it moving in one large film and draw one line-up sheet. In nine minutes: a saddle-backed tapir on the boar (11066), 668 triangles, `trial/tapir`. `wear` was right at the first call: its skin opens .086 in the idle and .098 in the walk, the real boar in the same clips .070 and .098; in the attack .192 against .142, in the death .167 against .120. The large film was made and used. Nobody was asked about it. (The game has a tapir already, 14562: `find "tapir"` would have said so.)

| Where it stumbled (minutes, its estimate) | Done |
| --- | --- |
| "FAULT open edges" counted its eye decals (1) | **Kit:** decals and sheets are no longer counted |
| jaw and snout inside out, and `build` said nothing (0.5) | **Kit:** `build` says it now as `check` does. Not seen working on its own case: that version was not kept |
| `limb(end='fan')` left the end open without a word (0.5) | **Kit:** says so |
| could not see a .webp (0.5) | **Kit:** `--big` also writes twelve moments of the film as a .png |
| `peers` missing in the steps, `board` stopped with a KeyError (0.3) | step 4 names them; **Kit:** without them the owner of the skeleton is taken, or it says what is missing |
| `close` showed whole bodies of small animals (0.3) | **Kit:** it comes nearer to small ones; looked at on the tapir |
| BAD for the boar's forelock and tail tip, which a tapir has not | **Kit:** for a joint that moves three labels or fewer it is a remark, not a BAD |
| `moves` wrote its picture into the folder it was called from (0.5) | left: every command does, and all take a path |

Its line-up sheet had two dogs or foxes and a **leech**: for one-tile creatures the kind is judged by outline alone, and an odd one still slips in. blind.md tells the maker to read the line that names the company.

## 4. Where tonight's additions went

"Freeze first" and "count who was picked" stand together under "Counting" in blind.md; the three odd creatures and the Rotwood lizard under "Built" in ideas.md, no longer after what speaks against it all; "what he carries" beside "Shells" in boss.md; the sleeping boss as part of step 10 in encounter.md; "stretch the wait" with the specials and "read `check` first" with "Look" in motion.md; stale exports at the head of server.md. Nothing of them was taken out.

## Open

1. A biped, a bird, a snake under `wear`: not tried. Its two wrong ways known: a piece drawn under the trunk's part name takes the trunk's labels; legs that do not stand where the real ones do open (.25 on the unicorn).
2. No judge has seen the new company at work.
3. The plan for few judges (5, 8, 11, 16) is a reckoning, not a finding.
4. Counts of the Rotwood lizard come from a company chosen by hand, with real ones that drew most picks.
5. Real attacks fold up to 95 faces by the old count; with splinters and stiff parts left out it would be a little lower. The limit was left, so `check` is milder on attacks than before by that little.

## Tests

`python -m unittest discover -s kit/tests` (all of them): 99 run, OK, one skipped, 473 s (`tests.txt`); `fight.cjs` plays the Toothwalker's fight through (`fight.txt`). New: a skin dressed for a real goat; a company of our years and kind, the same for the same seed; folds that cannot be seen; zoom and places say what they take. **Two patches, both -p1.** `editor2.patch` is against the tree copied at 02:12. The live tree has gained pets, drops and weapons since, and two of its files (creature.md, cli.py) changed beside my lines, so there the first patch is refused; `editor2-live.patch` is the same work merged three ways, without a conflict, against the live tree as it stood at 03:02. Its tests: `tests-live.txt`.
Ran 103 tests in 318.846s, OK (one skipped).
