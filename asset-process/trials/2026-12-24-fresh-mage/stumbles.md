# Stumbles (time, trying, what the text said or did not, what I did, minutes lost)

- 10:45 reading START.md: the reading table has no row for "a worn set for a mage"; "Armour, helm, weapon, icon -> craft/gear.md" covers it. gear.md is written for plate: cloth/robe advice is 8 lines ("Ranged and magic sets") and 3 table rows. Read on. 0 min
- 10:47 `osrs.py calls` is said to be one page of 35 KB (START.md), help says 40 KB, it prints 48 KB. Trivial. 0 min
- 10:49 first hats: the face was gone and the hat floated. asset.json "hides" is listed in `gear` help as "[slot numbers]" without saying which number is what; gear.md never says a hat donor can take the whole head with it (21018 hides 8). Found it by reading `gear study` output (hides [8] / []) and guessing that 8 is the head. ~4 min
- 10:56 a command of mine hung on a stray 'python -' waiting for input (my fault, not the text's). 2 min
- 10:55-11:02 wax on the skirt: gear.md and `calls gear` say d.mark "moves, bends and sorts as the cloth does". On a long skirt of a few big faces (Infinity bottoms) four marks made splinters, lost whole lobes on the female and added 900 faces (budget 300-800). Nothing says marks need a flat, dense place. Threw the donor's mesh away and authored the skirt with labels copied from the donor vertex by nearest vertex (my own trick; the text has no recipe for authored cloth: it says edit donors). ~10 min
- 10:49 how to get vertices of a Donor: `calls gear` lists d.near/d.cen/d.L (L not listed as vertex labels vs face); no d.P / d.F / d.C named anywhere. Found by printing vars(d). ~2 min
- 11:05 "sitting down": no chapter says which sequence a player sits with. `find sit seq` shows 1137/1351 etc. with internal names only. ~2 min
- cloth/robe: gear.md gives no word on skirt labels (only "middle on label 41"), on what a robe's hem does in the walk, or on capes/collars over moving arms (priority 10 guessed from Virtus's atlas).
- 11:08 sitting: the text offers no sitting clip (player-motion.md names none). Tried 1352 and 1137 through gear motion: the pictures are unreadable for the real Ancestral set too (side-on figure, a grey ball, 1137 looks like standing). Left sitting out. 3 min
- 11:08 `gear check` holds a brimmed hat against five full helms (8 lines "OUTSIDE": so_med 9.9, width 52, above 46). gear.md says nothing about hats, which most mage sets wear. Could not tell which lines mean a fault. ~3 min
- 11:10 `gear icon --fit` takes over two minutes; START.md's table of times does not list it (help says 20-40 s for check/study, nothing for icon). Lost one run to my timeout. ~3 min
- 11:15 calls page writes 'm.load(path)' under 'from osrskit.model import Model'; it is Model.load(path) (Model() wants an argument). 1 min
- 11:14 gear icon: the capelet (added with d.add) vanished in the inventory body on every angle: save_inventory lays by the donor's model and buried it. Text says only 'd.save_inventory(path) lays ours the way the donor's lies'. Saved the worn mesh centred as inventory model instead. 3 min

## PAUSED at 11:16:38 PST Dec 24 (asked by the parent thread; about 2 h 14 min were left until 13:30)
Where I am (all in vigil/; blockouts in blk/, choice recorded in ideas.md):
- Idea: "Vigil", a candle mage. Hat with candle, night-blue robe with wax capelet (body), authored skirt with pooled wax (legs), candlestick staff. Both sexes build: osrs.py build vigil (build.py, staff.py, paints.py, asset.json).
- Done: blockouts and choice; rounds to r6.png (r4p.png beside real sets, made before the authored skirt); male motion beside Ancestral and Virtus (films/ and motion-m-front34*, the png was overwritten by later runs); gear check (check.txt, made before the last paint and staff changes); icons.png (hat good; body, legs, staff icons weak).
- Just did: body-i.bin and legs-i.bin are now the worn mesh centred (end of build.py); staff.py makes a short stout inventory staff; turns.png shows the new body seen with angles like xan 400, yan 0 lies flat and squat: the worn-mesh lie needs other xan (try 0-300) or a tilt before saving.
Next, in order:
1. Body and legs icon angles (gear turns, or rotate the model about x before saving as -i), set pieces.*.icon in asset.json, gear icon . --fit (takes ~3.5 min, run in background), look.
2. Female motion (gear motion . --sex f) and rear34; gear board vigil beside peers both sexes (r7); gear check again.
3. Freeze a copy, write expectation, lineup --as worn (and held/icon) sheets, judge deal/answer/count with opus and fable agents (none asked yet: 0 of 80 used).
4. Hand-over: export/asset folder, pictures, films, icons beside real ones, judges csv, README.md, last message under 300 words.
## RESUMED 13:46:35, ends 16:00 (2 h 14 min)
- 13:54 calls page does not say which way round s.quad/s.tri face, and faces are one-sided: my capelet was inside out for six rounds and still looked plausible (the far side's inside showed). Found only because the inventory icon had no capelet. ~12 min
- 13:55-14:00 inventory body: with torso faces at priority 3, sleeves at 10 and my capelet at 10, the icon showed no capelet on top; removing priorities (depth sorting) showed it. gear.md's priority section speaks of the worn model only. ~6 min
- 14:14 lineup --as icon: blind.md says "lineup" for gear is {name: [helm, body, legs]}; for icons it must be plain item numbers, else 'ParseIntError { kind: InvalidDigit }'. Read kinds.py and gear.py to see. ~3 min
- 14:11 lineup --as held on a staff picked axes, a spear and claws as company (nothing magic); had to name staves in "lineup". The text does not say what --as held takes. 2 min
- 14:16 judges at chance on the worn set (2 of 16) after only two places mended; blind.md says nothing about what to work on once a piece is at chance, so the remaining time went on my own eye. 0 min
- 14:23 export: says faces poke through in a TSPS client (skirt lining); gear.md's cloth advice does not mention what a lined authored skirt does there. Left as is. 0 min

## The five worst
1. Faces are one-sided and the calls page does not say which way round quad/tri face: the capelet was inside out for six rounds (~12 min, and six rounds judged on a wrong picture).
2. No recipe for cloth: gear.md is about plate; nothing on authoring a skirt or capelet and giving it labels, and d.mark ("moves as the cloth does") splinters on a big-faced skirt (~10 min).
3. Inventory models: save_inventory follows the donor's lie and, with mixed priorities, buried the capelet; four or five three-minute icon fits to find it (~15 min).
4. Line-ups: --as icon needs plain item numbers (the text gives the gear form [h,b,l]) and dies with "ParseIntError"; --as held chose axes and claws as company for a staff (~5 min).
5. Hats: a donor hat can take the whole face (hides [8]) without the text saying so, and gear check holds every hat against full helms (~7 min).
