# stumbles

- 01:10 reading START/METHOD. No issue yet.
- 01:15 wanted to know how to put labels on a new skin for a real skeleton without labelling each ring by hand (motion.md says "put your skin's labels where the real one has them"). The chapter does not say how to assign them for a whole body; skeleton.py has pins() but no nearest-label helper. Opened kit/osrskit/skeleton.py (4 min). Will write my own nearest-label function.
- 01:18 probe script: `from osrskit.game import game` fails (game() lives in osrskit.asset). No chapter says how to read a real model from a script (1 min).
- 01:20 first real-skeleton labelling: motion.md "put your labels where the real one has them" + pins() "visible rings may carry any label of the joint except pivot labels". Following that, the mid trunk had no usable label (joints 94/96 have ONLY pivot labels as visible ones), and check showed the skin opening 31% of the body between labels 46 and 89. Fix: carry pivot labels on symmetric rings at the pivot places. The text does not say this; the joints table had to be read by hand (8 min).
- 01:22 `reel` with 2 views ran past the 2-minute limit although START says all-in-one is 2-4 min and single pictures 5-15 s; went to background.
- 01:23 check: no chapter says what "faces fold over" at labels 54/56 means for a jaw on a real skeleton, or what value is acceptable for a skin with separate teeth.
- 01:26 `lineup` default company was 8 of 12 older than model 49000 and included scorpions and a sabre-toothed kyatt for a lizard; blind.md says "the kit takes models from 49000 up" but it only warns. Chose a company by hand with `find "" --size 2` (names only, no filter for legs or build) (5 min).
- 01:33 judges round 1 (4 sheets): the see-through ground disc was named twice as our tell; creature.md says add it "only when at least one peer has it" -- I had one peer with it (Sulphur Lizard) and followed the rule; the judged sheets' peers had none.
- 01:35 each lineup sheet takes about 70 s to draw; 16 sheets plus controls is 18 min of the night with nothing else drawable. START's "a picture takes 5 to 15 seconds" does not hold for lineup.
- 01:49 `close --zoom 9` refused ("1 to 8") after a full start; the help line does not give the range (1 min).
- 01:50 blind.md gives no way to re-judge after a change at smaller cost: an 8-sheets-to-two-models round plus controls is 32 judges, and a budget of 40 allows about one such round.
- 02:01 `group --at X,Y,Z` for a picture on game ground: no list of open places beyond the board spots (arena, grass, sand ..., listed only in stage.py and the help line); the first coordinate hid every creature behind a hut, the player was the only thing seen; three tries (4 min). Opened kit/osrskit/stage.py for SPOTS.
- 02:02 the group picture draws creatures very small beside the 2x zoom the text promises; cropped and enlarged by hand with PIL.
- 02:05 the film: `all` gives reel.webp at 316x114 and `motion` gives 218-276 px wide films, too small to judge a creature by; no option for size is named. Upscaled and joined them into film.webp with a script of my own (mkfilm.py) (6 min).
- 02:08 `check` BAD "faces fold over" rose from 41 to 85 after grain rings were added to the sawn face (all one rigid label); no chapter says what a fold within one rigid part means or whether it shows. Left it.
