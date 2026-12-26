# A whole encounter: boss, place, fight

The other chapters are written piece by piece; this one says in what ORDER they come, and what lies between them.

Copy the first one's layout:
- **Old Leaven** (`trials/2026-12-24-old-leaven`): by a stranger of the cheaper kind, from these pages alone, in three hours and twenty minutes. A sourdough nobody ever baked: you feed him flour, he climbs out, at half health the oven bakes him. Standing found 4 of 8, a real one in his place 2 of 8; his yard 3 of 4.
- **The Ferryman** (`examples/ferryman`, `examples/lair-ferryman`): fought in a live client.
- **The Gaffer** (`trials/2026-12-22-whole-gaffer`): one maker, two rounds. Fought live from his data alone (`craft/server.md`). Found 2 of 8, a real boss in his place 2 of 8.
- **The Toothwalker** (`trials/2026-12-22-whole-toothwalker`): for a place OUTDOORS and a boss that walks. Fought live.

## The order

1. **One sentence that holds all of it** (`craft/ideas.md`, `craft/boss.md`, and `craft/room.md`, "Lairs"): who he is, what the place did to him or for him (seen ON him: Old Brock dug into a king's grave and bore no trace of it), which side of him nobody sees until the special, what the place does then and when he dies. "The last glass-blower never stopped blowing: his breath is a living flame in a glass bulb, and it keeps the furnaces burning." If one of the four does not follow from the sentence, change the sentence.
   - **A daily act that turns out to be the boss must happen on the screen, by the player's own hand:** "one walks up to a hill and it stands up" was remembered by 0 of 4 beside the bridge that gets up, "you set your shears to the white hill; it is wool" by 4 of 4 (`trials/2026-12-23-unshorn`). Feed a trough, shear a hill, or click "continue" while an old man's fish grows with each lie: 19 of 19 would rather have that last fight than a real one in its lair (`trials/2026-12-23-one-that-got-away`).
   - **What the visitor began by hand they may have to finish by hand.** Old Leaven is fed; at half health "the dough closes behind your blow" and he loses no more until somebody turns the wheel of the oven behind him, 5 to 7 seconds later (`"hand"` in `"half"`, `kit/osrskit/encounter.py`; `"wears"`: so many ticks later one sees him in his second form, behind the flames): the change to the second form becomes an act, and the thing at the rim that everybody looks at gets a reason (`trials/2026-12-24-old-leaven`, second round). Say it in the line that is read when his health stops, and again. **Give everything that is done by hand its tile and its direction** (`"at"`, `"face"`, for feeding and wheel alike), or the film shows flour tipped into a trough from the middle of the yard. **Name the thing in the FIRST line, and let the thing itself call.** With "He will have to be baked!" a fresh player clicked the oven's doors and knew only nine seconds later. Now the line ends in blue where every other is red ("Turn the wheel, open the oven!"), the game's yellow arrow hangs over the wheel (`"arrow"`), the wheel glows and jerks (`"scene"`), and blows on him count nought. Let the room open as it is done, not as he changes (`"opens"`). **Give him his moment:** Tannin could be struck while he had his first sip; `"peace"` in `"asleep"` lets nobody strike him until he has said his line, and whoever tries reads "Let him finish his tea." What is poured or opened for him begins BEFORE he gets up (`"opens"`, `"wait"` in `"act"`): the client is up to a second late with the room.
   - **One sentence that rules everything** makes the work fast: "it is exactly as big as he says it was"; "dough rises, is knocked back, is baked" gave the attacks, the second form, the place and the drop.
2. **The attacks as a table, before anything is modelled:** the sign (place and shape, seen for half a second), the answer, what strikes. Three attacks, three DIFFERENT answers: pray, step out, run in under him. Two that are both "step aside" are one attack.
   - **One sign, one meaning, in the whole fight.** Where a white line is what will be struck, the one mark in which it meant "safe" was read the wrong way round. **Play it wrong, too, and count:** right answers unhurt prove half; a run that struck behind him had passed every check. A second form that has LOST something needs attacks that belong to it alone.
3. **Is it fair, before anything is modelled?** This decides the ticks of each warning and where he may stand. Write the fight as numbers now: copy `trials/2026-12-24-old-leaven/export/fight.json`, put in your floor, places and attacks (a clip is only a name and a length yet), and `osrs.py encounter rehearse FIGHT.json` plays it, no piece need exist: beside him, at his corner, from the farthest tile. **Every maker so far counted this last** and then had to move clips and effects. A tick is 0.6 s, 30 client cycles. **Count from the first sign to the blow: a prayer needs FOUR ticks, a blow one must leave on foot (two steps) FIVE,** because a middling player reacts in 0.8 to 1.3 s, a click acts a tick later, and one walks one tile a tick (runs two). "Get IN to him" on a large floor is up to twelve steps: a longer warning, or fewer places to stand on (`osrs.py calls fair`, `calls inside` choose them; 86 became 31, 181 became 81).
4. **Boss and place blocked out together,** him in the room with a player, from the play cameras, and `osrs.py scenery ensemble LAIR --beside`. His height is decided here (`craft/boss.md`, "How tall").
5. **The boss** (`craft/boss.md`, and with it `craft/creature.md` and `craft/motion.md`): body, then clips. Warnings in whole ticks, each a clip of its own, then the impact. One clip is called `attack`: a whole plain blow that begins and ends in the idle, not one of the strokes that follow a warning (`check` calls such a stroke BAD, a server without `attack` gives him a person's punch). What grows on him before a throw is part of HIS model.
6. **Effects** (`craft/effect.md`), each filmed on bare ground with him, again after every change of a clip. Read the end of what `build` prints: when it fails, what the last build made stays in the folder. Every command says OLD then, and `export` refuses.
7. **The place** (`craft/room.md`, "Lairs"), its states with it: what changes at the special and at the death, written once as `"when"` in ensemble.json (`craft/server.md`, "What the room does, and when"): the film, the export and the plugin read the same list. Real objects go in with `Lair.save(more=[{use, at, rot, shape}])`. `Lair.put` lowers a piece by the ground height under it: draw your own geometry AT ground height.
8. **The whole fight as a film,** after the exports and fight.json of step 10: `osrs.py encounter film EXPORT right`, then `wrong` (two minutes each, eight when others draw; `--stills 100,250` one). The plugin itself plays fight.json: every attack, both forms, the death, what the player does and prays, hits and health, the room's changes. It names the attack that strikes in spite of the right answer. He looks at the visitor as a live client makes him; an attack that follows a step begins while he still turns, unless the place says `"turns": true`. `effect film` shows one attack only.
9. **Blind** (`craft/blind.md`; `osrs.py judge` deals the sheets and counts). At least: five judges for the idea (memory), eight sheets for the finished one, eight for a real one in his place, eight for his attacks and eight walking; the rest where something is in doubt. Company as tall as he is, or the frame gives him away. Meant to be BELIEVED: him in his place, `judge believed` (`craft/blind.md`). A thing made of glass cannot be judged `--bare`.
10. **Out, in this order,** all of it in one script, for it is run again after every change (`trials/2026-12-24-gravel/export.sh`, `films.sh`):

        osrs.py export boss EXPORT/boss --npc 50200 --seq 50200 --model 1005000          each piece numbers of its own; the second form with --name, each effect with --spot, drop and pet with --item
        osrs.py export lair EXPORT/lair --states --object 63400 --model 1008000 --seq 50500          after osrs.py build lair
        osrs.py encounter begin EXPORT          once: fight.json with every number that is known
        osrs.py run export_src/make_fight.py          yours: fills it in, and is run again after every export, for lengths change
        osrs.py encounter check EXPORT          then rehearse EXPORT, node kit/tests/fight.cjs EXPORT/fight.json, film EXPORT right, wrong, adopt EXPORT DEST

    - **`fight.json`: what happens when, all of it as data.** The form is at the top of `kit/osrskit/encounter.py` (place, forms, clips, graphics, order, and for each attack `style`, `max`, `pray`, `who`, `tell` and a timeline of rows). A sentence in a value is a thing missing. A boss that walks needs `"walks": true`, and `"afar": true` on whatever he begins from a distance, or he never does it. The clip he plays as he changes to his second form goes into `"half"`. **Effects of the second form's own** (the light another colour): export them from folders named `ice-low` beside `ice`, and the form says which stands for which, `"forms": [.., {"from": 0.5, "npc": .., "graphics": {"ice": "ice-low"}}]`; `begin` writes that by itself. The attacks stay one list.
    - `osrs.py encounter check EXPORT` names every place a server would have to guess, and LOST, a graphic that another on the same actor wipes out (warnings on him, bursts on the ground).
    - **`osrs.py encounter rehearse EXPORT`: the fight tried from everywhere, in seconds, before anybody sees it.** Each attack wrong (it must hurt) and right (it must not), beside him, at his corner, far off and from the farthest tile, running and walking, 0.8 and 1.3 s; his steps; clips cut off; the line against what happened; the place tile by tile afterwards; the edge of a mark against the edge of the blow. Worst first: mend all that is BROKEN, answer for the rest. It sees 27 of the 37 faults a live client had shown (`server.md`, "What breaks first"). It does not know whether a sign READS.
    - `node kit/tests/fight.cjs` plays it through for two visitors without a server: any floor, a boss who walks, one who has to be woken; it says when he NEVER WOKE. `adopt` then writes the server's files with free numbers.
    - Without a place of his own: an open pen and a fight in names, `trials/2026-12-22-four-bosses-again/pen/pen.py`.
    - **A boss who sleeps as part of the place:** `"asleep": {"npc", "ticks", "clear", "timeline"}` in fight.json: what stands there meanwhile (a body of empty faces), how far past him a visitor must be, and what happens when he gets up; when all have left he sleeps again (`trials/2026-12-23-whole-crossing`). Played live.
    - **A boss who has to be told of first:** `"talk"` in `"asleep"` with one of the `"others"`: people of ours who are about all the while and strike nobody. Each line waits for the visitor's "Click here to continue", may change the room (`"scene"`) and move the teller (`"clip"`); who walks off has heard nothing. In the fight a row `{"do": "say", "who": .., "text": .., "clip": ..}` is a line over a head: whoever is about calls every attack. The film draws box, heads and lines (`trials/2026-12-23-one-that-got-away`). Not yet played live.
11. **Fight it** in a live client as a middling player (0.8 to 1.3 s), twenty specials, and give the wrong answer and the lazy one too. Of four fights three were not fair as built, and no picture showed it: the Gaffer's fists came after three ticks and hit three of four; his gob of glass after two and hit six of six.

## What a whole encounter hands over

| Folder | In it |
| --- | --- |
| `boss/`, `boss/low/` | `build.py`, `clips.py`, `asset.json`, `model.bin`, `clips/`, the boards and reels; `low`: the second form, on the same skeleton and clips. The fight plays the clips of `boss/`, whichever body he wears, so a clip of the second form is made and listed there too; `check boss` then measures it against the FIRST form's idle and may say "he JUMPS". List it in `low/asset.json` as well, with the second form's idle, and believe `check boss/low` for it |
| `effects/NAME/` | one folder an attack: `build.py`, `asset.json` with its parts (`warning`, `impact`, `projectile`) |
| `lair/` | `build.py`, `land.py`, `ensemble.json`, `pieces/`, `room.png` |
| `drop/`, `pet/` | what he leaves (`craft/gear.md`), the small one (`craft/creature.md`, "Pets") |
| `export/` | only what the kit wrote: `boss`, `boss-low`, one folder an effect, `lair`, `drop`, `pet`, and `fight.json` |
| `export_src/` | `make_fight.py`, which fills in fight.json, and the count of what is fair, so that all of it can be made again |
| beside them | `README.md` (what to look at first, the attacks as a table, what is weak, what was not checked), `right.mp4`, `wrong.mp4`, him beside real bosses, `judges.csv`, `notes.md` |


## What the chat says in a fight

**Almost nothing.** Read on 24 December in the server's scripts of 47 real bosses and on the wiki:

| Real boss | In the chat | Over the head |
| --- | --- | --- |
| Giant Mole, Kalphite Queen, Scurrius, Dagannoth Kings, Zulrah | nothing of any attack | |
| General Graardor and the other generals | nothing; K'ril's slam alone: what it did to you, "slams through your protection prayer" | battle cries by chance; K'ril's special "YARRRRRRR!" |
| Crazy and deranged archaeologist | nothing | mad lines at every blow; the special has its own: "Rain of knowledge!", "Learn to Read!" |
| Cerberus | nothing | "Aaarrrooooooo" for the souls, "Grrrrrrrrrrrrrr" for the lava |
| Vorkath, King Black Dragon | what was done to you: "Your prayers have been disabled!", which breath has burnt you | |
| Sarachnis, Abyssal Sire, Alchemical Hydra | a state, not a blow: "webbed you in place!", "disorientated", "The chemicals neutralise.." | |
| Hespori (2019) | "entangles you in some vines!", in red | |
| Duke Sucellus, Vardorvis, the Leviathan, the Whisperer (2023) | the special only: "turns his gaze upon you..." in purple (`a53fff`) or pink (`ff289d`); hurt in red (`ff3045`), got away in green (`229628`) | |
| Brutus (2026) | nothing | "\*growls\*" before the charge, "\*snorts\*" before the stamp |
| Amoxliatl, the Shellbane gryphon (2024, 2025) | the special only, one line, red or light blue | "Euat!" as she rises |

1. **A plain blow is never told; a special in one line, and hardly before 2019; the older ones shout, or say nothing.** No line says which prayer or where to go. *Against it: a fifth of ours are learned by dying then.*
2. **"Your prayer turns it aside" and "It misses you" stand nowhere:** the blue nought says it. *Against it: a step in time shows nothing at all, and whoever learns would like to know that it was right.*
3. So `"tell"` is said the first time a visitor meets it in a visit, and never again (`::tells on`, `off`, `first`; a world for judging starts with `ENCOUNTER_TELLS=off`). What holds the fight up until it is done ("Turn the wheel!") is always said. *Against it: a first visit still sounds like ours.*
4. **Every sign must do without its line.** Look at each `_warn` clip from the play camera, small. Of 35 looked at two failed (the others have a mark on the floor): Old Brock's scraping and the Unshorn's pawing looked like standing still. Earth flies there now (a graphic `"at": {"before": 3}`, the clod's own burst). *Against it: I looked at the clips; no stranger has fought them in silence.*
5. **The order by lot** (`"chance": true`): the real ones draw each attack, weighted; never the same special twice running. *Against it: three alike in a row happen; "come in close" after "get away" may come too soon after each other: rehearse knows each attack alone, not the pairs.*
6. **His level in the menu** ("Attack Gravel (level-168)"). None of ours had one, and a judge saw it. `adopt` writes it now. *Against it: above the visitor's level "Attack" goes behind the right button (varp 1306 = 2 brings it back).*
7. **Taking the chat away was not enough.** Gravel, twenty seconds of play, six judges each time, 0 to 100: told **15**; silent and by lot **23**; with "Boss" for his name and his level shown **39**. A name nobody knows is read as "not real": take the names out of both pictures. What was named then: the Zs over a troll who stands and strikes (6 of 6), and the smooth dark ring on the floor (6 of 6), "a modern telegraph on an old-style troll". *Against it: a ring is what makes Pound fair; an old place asks for a mark made of its own ground.*

## A whole corner: boss, place, people, trade, things worn and won

`trials/2026-12-25-msi-corner`, twelve kinds of piece in four hours by the cheaper maker, on another machine with nothing but these pages. What it did that no page had asked for:

- **All twelve stood, rough, after 45 minutes;** only then was any of them made better, the worst first. Nothing was finished beside something not begun.
- **One thing goes through all of it:** the eel trap is on the boss, in his throw, on the ground, by the weir, on his health bar; the trade next door smokes what he guards.
- One Opus and one Fable a piece while it could still be mended, then a frozen copy, the expectation written down, and the count. What was mended after the count says so.

What it left out: three blockouts for anything but the boss (the otter was found 4 of 6, the gleave 3 of 6), the look from the edge of the lair (its floor stayed "smooth and empty"), and the question what each thing IS before it is counted: the trap was a horn, then a bell. Open work of thin rings in one paint closes into a solid at play size.

## The second round

**Plan two rounds from the start;** the first proves the fight, the second makes the picture: limbs with ledges, one body paint in three tones laid by plane, a head that reads from behind. Keep every clip, part and piece name, so that whoever puts it on a server has nothing to do again.

## What the first two were worst at

Too bright beyond the floor; a middle of the floor that is bare; small weak legs under a big upper body; one paint to a shard.

**Sound** goes into the clip: `R.clip(name, length, keys, sound=[(36, 3879, 14, 5)])`; `craft/server.md`, "Sound", lists what was used and how to find one. A bell, a clap, a splash at the moment of the blow, the game's own.

**A special answered by coming IN** reads when the dry ground close to him is the one thing not covered: 11 of 12 judges went there (the Toothwalker's flood).
