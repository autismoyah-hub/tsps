# Part two: the Last Canary, the Sand Warden, and three sets of effects (22 December, 15:00 to about 17:35)
Kit v31, no Blender, no picture generator. 150 judges (100 sonnet, 50 opus), one sheet each, at most four at once; every answer in answers.csv, every expectation in expected.txt, written before the answers. Seen only by me and the judges: **ready to be shown, not accepted.** Both held, so both are finished.

## Result: how often the judges found ours (chance is 1 in 4)
| | old one | version 1 | version 2 | version 3 | **version 4, handed over** |
| --- | --- | --- | --- | --- | --- |
| **Last Canary**, sonnet | 8 of 16 | 2 of 8 | not asked | 4 of 8 | **0 of 3** |
| a real one in his place | | 2 of 8 | | 2 of 4 | not run |
| Last Canary, opus | | 3 of 4 | 4 of 8 (real 1 of 4) | 3 of 5 | not asked |
| **Sand Warden**, sonnet | 14 of 24 | 3 of 8 | not asked | 3 of 8 | **0 of 3** |
| a real one in his place | | 4 of 8 | | 2 of 4 | not run |
| Sand Warden, opus | | 3 of 4 | 6 of 8 (real 3 of 4) | 4 of 5 | not asked |
| small patches, `check`: Canary / Warden | | 17 / 13% | 11 / 13% | 13 / 11% | 18 / 19% |
**Read version 4 with care.** Each version was drawn after the answers to the one before, in the places the judges had named; only six judges were left for the last. Six misses in a row happen to a guesser about one time in six. Over all versions sonnet found the Canary 6 of 19, the Warden 6 of 19, real ones in their places 10 of 24.
Expected and got: version 1 Canary 3, Warden 2 (got 2 and 3); version 3 sonnet 2 and 2 (got 4 and 3), opus 2 and 3 of 5 (got 3 and 4); version 4 one each (got none). The share of small patches foretold nothing here: the two highest were found least.

Walks, version 1 only, a real walk in the same place on the same sheets: Canary 1 of 4 (real 0 of 4), Warden 1 of 4 (real 2 of 4). The Downcast's walk from part one, 2 of 4: real ones on his sheets also 2 of 4, so he is no worse than they are.
Remembered, version 1: Canary 3 of 3, but as "golden spider" or "crab", never as a bird; Warden 2 of 3.

## Is opus a stronger judge?
It finds more: Canary and Warden 23 of 34, sonnet 12 of 32 before version 4. It names places I could use ("rear sleeve ends in a blank flap", "belly a plain egg"), where sonnet says "smooth" and "uniform" of anything. But it also picked real ones 4 of 8, and on part one's fresh sheets it found Pelagios 1 of 4 and the pale Downcast 0 of 4: those two stand up to it, versions 1 to 3 of these two did not. Version 4 was not shown to it.

## What was drawn
- **Canary.** One idea out of two: the wings are a hoop, ten flight feathers hang from it as bars, the held breath sits inside. In the song the cage flies open and its inside is red and gold: the side nobody has seen. Dead, the bars lie open like a hand. NEW clips `attack2` (sets the cage over you) and `defend`.
- **Warden.** Two hands, four fingers each, two joints a finger, round a flame with a face; its light is painted on breast, hood and the inner side of the fingers. He opens them and it is out; he turns them over and they are shut on you. NEW clip `defend`.
- **Redrawn for version 4:** Canary: feathers amber at the root and dark at the tip instead of dark all over, uneven ragged edge, throat gathered under the chin, thicker shanks. Warden: short cuffed sleeves and bare forearms, lit inner fingers, a cord round the waist, unequal folds, nothing under the floor in the death.
- **After the last judge** only motion changed: the lock-up reaches 50 units further, so that it shuts on the tile two away.

## Effects (films looked at as strips, on sand and on dark)
- **Pelagios** `jaws`, `lamps`: his own shell with his own lip comes up and shuts. Old names, lengths and hit.
- **Downcast** `shadow`, `feet`: two soles grow under him for five ticks; dust in the shape of two feet.
- **Sand Warden** `mark`, `cell` (not asked for; without them nothing on the floor said where the hands come down): shadows of two hands close on your tile; sand flies from under them.

## Still weak
1. **He misses at range.** The Warden's hands reach two tiles; the old cell came down anywhere. The server must hold him to that, or the fight changes.
2. The Canary reads more as a bird now and less as a cage; nobody was asked whether they see a cage.
3. Version 4 has no walk, no memory and no opus test, and no real ones beside it.
4. The Warden's painted light stays when the fire is gone.
5. Canary `check`: 675 faces cross at rest (real at most 63), more in attacks and death. Warden: waist to arm opens 22% in the lock-up. No flicker seen in strips; nothing was played on a server.
6. The dust of the Downcast is lumpy.

## Where
`pieces/LastCanary`, `pieces/SandWarden` (notes.md, reels, boards on sand, dark and arena, check.txt), `pieces/*/effects`, `PIC-canary.png`, `PIC-warden.png` (old, new, three real ones), sheets in `judge/`, keys.json, tools in `lib/`, earlier versions in `bl/`.
