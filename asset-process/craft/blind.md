# The blind line-up: does it pass for Jagex's?

Ours among three real ones, no names: same place, light, view, size on the sheet and kind of pose. A judge says which of the four was not made by Jagex. "Found 3 of 8" means that three of eight judges picked ours; chance is two. **A pass means "ready to be shown". Only the owner accepts.**

If you cannot start judges (fresh AI agents that see nothing but the picture), draw the sheets all the same and look at them yourself, and write in your notes that nobody was asked.

> **26 December: this line-up cannot see MOVEMENT.** Four real attacks spoilt so that any player would laugh (one even speed, gliding, one stiff block, run backwards) were found on 5 of 16 sheets, by Opus on none of 8. **Every count of a movement in this kit that came from it has fallen,** low ones and high ones alike (stage 5 below, all "found N of M" in `craft/motion.md`, `craft/player-motion.md` and `trials/` that speak of an attack, walk, death or special). What was measured on real clips stands. Whether it sees faults of STANDING bodies is being asked now.
> **What sees:** two clips on ONE body, one above the other, sixteen moments each with its cycle under it, "which one was animated by the game's artists?", both ways round, asked of Opus (Fable says "the second" from habit): 14 of 16 found, Opus 8 of 8.
> **And for every question, also your own: put something plainly spoilt among the sheets. If the judges do not find that, their other answers mean nothing.** Three questions of ours were blind before anybody asked this.

## The order of work

| Stage | What is asked | Command | Judges | Go on when |
| --- | --- | --- | --- | --- |
| 1. Blockouts that are level to your eye | Which four of these twelve could you still describe in a week, in five words each? | `osrs.py lineup --memory A,B,C OUT --seed 1` | 5, a seed each | one version leads |
| 2. The best one or two of them | Which of the four is not Jagex's? | `osrs.py lineup A OUT --bare --seed 1` | 8 each | found less than half the time; else draw it once more, then drop it |
| 3. The finished piece, standing, and again after every round of finishing | the same | `osrs.py lineup A OUT --seed 1` | 8 sheets, each to Opus and to Fable | both kinds of judge find it about as often as a real one in its place |
| 4. A real one in its place (the control) | the same | `osrs.py lineup A OUT --seed 1 --swap ID` | as many | only the DIFFERENCE between 3 and 4 counts |
| ~~5.~~ FALLEN, see above; until the pair is a command look at it yourself (`motion --big`) beside a real one: length, rest after the blow, speed. The attack; for a boss each special too, then walk and death | Whose movement is not by Jagex's? | `osrs.py lineup A OUT --attack` (`--walk`, `--death`, `--special --clip warn,slam`; `--swap turn` for the control) | 8 | as in 3 |

Stage 1: give each version its own paint; four of ours in one scheme "blurred into one" and nobody remembered any. Do not take the bare test for the memory test: it takes eyes and lights away and makes real models ragged, so ideas that live in an eye or a light score alike. For stage 3 use another seed for each sheet: another seed brings other real ones.

## The commands

    osrs.py lineup FOLDER OUT --seed 1        OUT.png, OUT-walk.png, the answer in OUT.key.json
    osrs.py lineup FOLDER OUT --seed 1 --swap 14176      a real one in the place of ours, among the same others (a room: X,Y,PLANE; a set: HELM,BODY,LEGS). --swap turn, everywhere: the next one of the same company
    osrs.py lineup FOLDER OUT --real 4        only real ones
    osrs.py lineup FOLDER OUT --bare --seed 1            a blockout (no clips needed): everybody equally bare. Loose thin pieces fall apart in it: not a fair test for those, nor for glass
    osrs.py lineup FOLDER OUT --attack | --walk | --death [--clip a,b] [--swap ID]   a MOVEMENT: eight moments each, from the side and as a player sees it; prints the question
    osrs.py lineup FOLDER OUT --special --clip warn,slam   clips a server plays one after another, as one, beside whole real specials; of a warning over 60 cycles only the first 40 and last 8 show, no seconds: length alone named ours
    osrs.py lineup --memory A,B,C OUT --seed 1 [--bare]  a dozen at play size, all as large, ours among real ones
    osrs.py lineup WEAPONFOLDER OUT --special | --attack      a PLAYER's movement: ours among three real ones of the same hold, all in the same clothes (`craft/player-motion.md`)
    osrs.py lineup FOLDER OUT --as icon|head|person|thing|held|worn|fight [--part impact]     what is no creature (a lair, effect or interface: without `--as`; an effect shows its first part, `--part` the others)

The same seed gives the same sheet. `"lineup": [npc ids]` in `asset.json` names the real ones, chosen by eye (gear: `{"name": [helm, body, legs]}`; `--as icon --part body` takes the bodies out of them). Without it `"style": "magic"` brings robes and staves; a set that has a weapon is shown without it.

**Look at the sheet before you ask anybody:** is every one on it of the same kind as yours? The kit put people beside an animal on two legs and beside a giant's pet, and loose wheels beside a machine that works. Then name the company yourself (`--swap`, `--versus`, `"lineup"` in asset.json, `--as pet`, `--among benches`). An effect as large as the arena, drawn round HIM, is shown round a player here: judge it from stills of the fight film.

## Asking

- **A fresh agent for each sheet, and the desk work to the kit** (everybody wrote it anew, ten minutes each time, and twice judges were sent to nothing or to the wrong sheet):

      osrs.py judge deal ROOM SHEETS.. --what frozen     a copy a judge under a code; ROOM-key/tasks.md: model and words for each, the answers in ROOM-key too
      osrs.py judge answer ROOM "kfmtw | 3 | 55 | the hind knee" ..     or a file with their whole replies
      osrs.py judge count ROOM       found, by model, beside the real one in its place; whom they picked instead; who is missing
- The question: "Three of these four were made by Jagex, one was not. Which one, how sure are you (0 to 100), and what gives it away? Never answer from recognising a creature."
- **Judges are Opus and Fable, both.** Standing still they pick ours equally often, but each always finds a piece the other misses: the Knell, Fable 7 of 8, Opus 5 of 19; the Gaffer, Opus 8 of 8, Fable 0 of 3. Write down which model gave each count. Opus picks plain things, Fable forgives them.
- **Sonnet and Haiku are no judges:** Sonnet found our machines on 2 of 24 sheets where Opus found them on 13 of 18. What Sonnet does find is real: it may throw out, never pass. Counts given by it are void.
- Eight sheets decide only 0, 1 or 7, 8; the same blockout got 1 of 6, then 4 of 6. Under eight only "none" or "all" says anything. Chance alone gives 3 or more of 8 in one test of three.
- **Sureness decides sooner than the count.** Sure 61 or more: ours on 56 of 56 sheets with ours, a real one on 3 of 102. Under 51 it is a guess.
- Do not ask "as somebody who has played for fifteen years": it finds ours less (6 of 33) and real ones more (12 of 33). If you change the question, ask the controls again: it changes how hard judges look.

## Counting, and counting again after a mending

- **Freeze first, then count.** The maker stops when the number is good, and a chosen number flatters: two creatures stood at 0 of 4 when their maker stopped, and at 2 of 6 before new judges with new company (`trials/2026-12-23-three/table.md`). Copy the folder, change nothing more in it, and say which count is which.
- **When judges name the same THING six times, change that thing,** not what lies round it. Six rounds went on a ram's wool; it was the turf on his back. *Against:* the turf is his idea, and it stays: found 4 of 8, a real one 1 of 5, and 4 of 5 would rather have him than a real boss (`trials/2026-12-23-unshorn`).
- **Ask what it IS before you count whether it is found:** "what kind of creature, what place, what has happened here, what is made worst". A fish was called a crocodile while its stripes were being mended; four lines from three viewers told more than twelve line-ups. After the third mending of one place stop, and spend the judges on "which would you rather have" (`trials/2026-12-23-one-that-got-away`: Opus found its skin 33 times of 33, whatever was done). *Against:* something is always worst, mostly what stands in the middle.
- **Before you mend a movement a third time, put the game's own beast of that build in its place.** Opus found our tortoise's blow 18 times of 19 ("one rigid block, hind feet planted") and Jagex's own tortoise with her own attack 4 of 4, in the same words (`trials/2026-12-23-rimeglass-again`). Such a body cannot pass that question; stop. Against: four sheets.
- The path of a picture talks too (".../rime/..." hinted at ice): ROOM is a word that says nothing.
- **With few judges, spend them so:** a third while you mend, 16 on the frozen piece (eight fresh sheets, each to Opus and to Fable). A control already asked with the same company serves again.
- **While you mend:** gather the PLACES that several judges name, mend all of them in one go, look yourself, then ask four NEW sheets (two to each model) one thing only: is that place still named? The count of these is no result. A mending can harm: collar, warts and bars took the frog from 1 of 4 to 3 of 4; then go back to the copy.
- **Count who was picked, not only whether ours was.** Two real ones that everybody picks make any version look good: 2 of 8 with the Dire Wolf Alpha and the Balance Elemental on the sheets was 4 of 6 without them. Against: without them the company is milder than the game is.

## What spoils a sheet (all proved on Jagex's own work)

- **Older company, or another kind.** The real Minotaur of 2024 among older models was picked 8 of 8; among ones of its own years 1 of 6. The kit takes creatures of our years (models from 49000 up) AND of our kind (as high and as wide for their length, on feet or not), none less than half or more than twice as large, first of its own footprint, then of the next; it prints them, and says so when it had to take others. Read that line: an odd one among them (three sharks beside a badger, until 23 December) hides ours or gives it away. **When too few real ones are left** (of new ones there are about 70 of two tiles, 32 of three, 5 of four, 2 of five): from four tiles up the kit adds bosses that were picked no oftener than chance beside ours: tortoise, Shellbane gryphon, Venenatis, Gemstone Crab, Frost dragon, Araxxor; Graardor, Cerberus, Yama, K'ril, Duke Sucellus, Bryophyta, Sarachnis, Obor (3 to 6 times on 16 to 28 sheets), the nearest in build first. Dire Wolf Alpha is a shield (6 of 9). Better for small ones: `osrs.py find "" --size 2`, look at the newest with `study`, and name the right ones in `"lineup"`; four right ones on every sheet are better than twelve with odd ones among them. With fewer than three, run the control (stage 4) on every sheet and read only the difference.
- **A dark see-through disc on ours and on nobody else** names ours. `lineup` prints who has one: put at least one of them on the sheet, or take the disc off.
- **Another setting or pose.** A real hut stood in our bare field was picked 4 of 4; a resting shape among idles 4 of 6. The kit moves every room into one field and stands all in their idle. All with a tool or none.
- **Plain among patterned.** Opus picks the plainest animal on the sheet, whoever made it: our donkey 9 of 12 beside spotted cats and a crystal wolf, Jagex's buffalo in its place 3 of 3. Among plain real ones the same donkey 0 of 12 (both models). Give a plain animal plain company. That hides no fault: the capybara was found there too, by its feet and its eye.
- **Shields:** real pieces that are picked whatever stands beside them, so that ours goes unseen (found 91 of 177 without one on the sheet, 28 of 93 with). JalTok-Jad was picked 39 of 42. The kit leaves the known ones out and warns. Before you use a new company ask 20 judges on sheets with only real ones in it, look at every real clip whole, and keep counting each one's picks. Set the limit before you ask (three in four, or six in ten by one model) and throw those sheets away.
- **Other walls.** Beside a pale plastered room nobody looks at the rest: 17 of 18 judges picked one. The kit takes a room's company from 570 furnished rooms of the map by wall colour, size and number of things (first call: a minute).
- **The company decides as much as the piece:** Jagex's own nameless cave beside famous lairs was picked 7 of 8. Read only the difference between ours and a real one in its place.

## Is the whole of it believed?

Him in his place, a player before him. The line-up asks of a body on sand; this asks of the encounter, and it is where everything we had failed (`trials/2026-12-24-gravel/believed.md`).

    osrs.py judge believed ROOM LAIR --opus 8 --fable 8       six to a sheet: ours, four real ones hardly anybody names, one real one of the last years. `--instead 926,4120`: a real one in HIS place
    osrs.py judge believed ROOM --hear FILE | --count

- **Each is judged alone:** his name or "no", how sure from 0 to 100 that he is from the game, what decided it; the judge is told that none to six may be real. **Read ours against the real ones NOBODY NAMED:** 42 (135 answers). Named ones get 82 to 85 and say nothing.
- **Do not ask "which of the two looks as if it had always been in the game?"** of anything new: among real bosses only, the famous one won 2 of 6 and the older, plainer one all that memory left open. It asks for memory and for 2007.
- **It does not see how a place is LAID** (69 judges, 25 December): a real place and the same place with its shelves strewn over the road got 54 and 50. For a place lay two views side by side, ours and a real one of the same kind and size that nobody can name, sides balanced: "which one did the game's artists lay out?". The strewn one was found 28 times of 30 that way. Put one such pair among them as a check that your judges can see.
- Counted on 24 December: our eight best encounters 22 (0 of 44 at 50 or more); the jokes 8 and 10; Gravel, a plain troll who fights asleep, 56 (13 of 17), and awake he was taken for the game's own troll boss five times in eight.
- **It is the body first:** our bodies stay at 28 in real places and 32 in Gravel's; he keeps 58 in places that do not suit him. **A composed place spoils a real body too** (41 at home, 28 with us).
- "Staged", "arranged", "ring", "props" stand in two of three reasons against ours; "bare" is said of the real ones more often than of ours. *Against:* judges are models; six real ones came again and again; words counted by a list of the maker's.
- **He is his own by his STANCE, not his shape** (`trials/2026-12-24-hasp/believed2.md`, `stance.png`): one body, skin and pair of doors, holding them with his feet: taken for another boss by 1 of 24; standing upright before them by 3 of 8. Never let him be seen merely standing, in any form, and ask the question of EVERY form. *Against:* all three names came from Opus.
- **A name comes from a WORD the picture makes one say:** no head, "Headless Beast"; large in a gateway, "Ancient Guardian"; a brute at a gate, "Obor". Say in three words what your blockout shows; if a boss of the game is called that, change what is shown, not the paint. *Against:* read out of the answers afterwards.
- **How strange may he be** (`ladder.png`): plain 46, no head but eyes in the chest 53, neither face nor legs 40, real ones 40. None fell below them; the name went first (3 of 8). *Against:* eight viewers a step.
- **Eight paints or fewer for nine tenths of him:** of sixteen real bosses those stand at 38 to 52, those with 11 to 25 paints at 31 to 37 (`osrs.py table`, colours_90). *Against:* nine of the sixteen stood in places not their own.
- **Then ask in so many words "does anything here look as if it mocked a person or a people?"**, of every form. It cost Hasp eight points to be repainted, and that was right.

## What an answer is worth

- **It finds the odd one, not the false one.** On the owner's 28 line-ups the judges caught ours 16 times (the owner 19, chance 7), but not the same ones: 11 of the owner's 19, 5 of the other 9.
- **A reason that names a PLACE is worth looking at** ("the hind knee turns inside out", "lumpy lip", "cracks at the feet"): it was true every time. Mend that place and nothing else.
- **A reason that names a manner is mostly habit:** "stiff", "smooth", "even", "too regular" are said of real ones as often. What is said of ours and hardly of real ones, in 100 answers: of creatures too many parts (44 against 10), things set on (41 against 5), hard even facets (56 against 27); of everything else a theme or a story it tells (32 against 8), too much at once (41 against 16), clean and textbook (46 against 21), while "stuck on" is said there of both alike.
- **Passing is not being better.** Old and new side by side, told nothing: 24 of 24 judges said the one that passes looks as if it had always been in the game, 23 of 24 would rather have the other, and they chose our old lair over Jagex's own 6 of 6. Ask that second question of every piece made plainer for the test, and tell the owner. Which of the two counts is the owner's to say (still open).
- When each cure is followed by another reason for the same part, the part is the idea: take another idea.

## Where our pieces stand

Every piece with its count and that of a real one in its place: `trials/2026-12-22-ledger/where-they-stand.md` (22 December), later ones in `craft/ideas.md`, "Built, and what came of it". In short, of creatures standing: not told from real ones the Windfall, Grasping Sun, Ferryman, Weeping Seam and, given another body, the Knellkeeper and the Conehide; always found the old Rimeglass and Wickstalker. The ATTACK gave ours away (43 of 96, real ones 11 of 48), walk and death did not (`craft/motion.md`, rule 4). Of the rest weapons in the hand, their icons and lairs begun on a real place passed; modelled lairs, benches, comet projectiles, ring warnings and our interfaces were found.

**The one reason behind it: ours MEAN more** than Jagex's do. What passed was put together from the game's own work with one part of ours in it, or is one object with one idea.

## What the tests taught about making

**Our making does not show; our designs do.** Three real creatures rebuilt by us from pictures alone were picked 18 of 30, the real ones in the very same places 21 of 30. Spend the effort on the idea, the outline and what is left out, and test the blockout.

**The idea as the body's own form is the largest change measured** (24 of 24, then 4 of 22): `craft/creature.md`; and a found boss got better by ANOTHER BODY, not by curing the old one: `craft/boss.md`.

**Found less and forgotten is no gain.** The Knellkeeper, who does something with what he is, is remembered by 6 of 6 judges, the Conehide by 1 of 7.

**A softer lip its maker liked better took Weirmaw from 1 of 8 to 4 of 6:** test again after every round.

**Even paint** (`m.even()`, `craft/creature.md`), one thing changed, the same line-ups: Downcast without his things 16 of 16, then 3 of 8; Conehide 15 of 16, 4 of 8; Cairnback 11 of 16, 2 of 8; Pelagios 7 of 8, 2 of 8; no help for Kype, Warden, Weirmaw, Canary, Rimeglass. It takes one complaint away, and the judge then names what was there all along; where that is too many parts, more painting is wasted.

**Tells that are true**

| Tell | Real | Ours | Do |
| --- | --- | --- | --- |
| Many small separate parts, spikes, props | 68 of 110 creatures are ONE piece, nine in ten 15 or fewer | 8 to 137 | fewer; weld the rest (`s.graft`) |
| Trim along every plate | line length 4.9 (sets), 6.4 (bosses) | 12.5 to 18.7 | two or three plates |

Of rooms and lairs: `craft/room.md`. Not true: "too fine a mesh".

- **A part that hides for one attack must hide.** A chain nearly clear but standing in the air was named by three judges of three on sand. How: `craft/boss.md`, "Lights that go out". Look at each boss once on sand.
- **Our pieces have a family look:** judges pair ours rightly 21 of 36 times (chance 12), and then call OURS the Jagex pair 14 times: large clean planes, few colours, yellow slit eyes, pale claws. Not a fault yet; do not give the next one the same eyes.
- **Small patches of paint: a clue, not a law.** `check` prints the share of the surface in fields of one paint too small to be a field; nine in ten real creatures stay under 21% (79 measured, the middle one 6%). Of our nine over that line seven were found half the time or more, of the twenty under it three.
- Cures from this list made pieces quieter and hid none. Calming what was already calm made Dredgemaw worse.
- **Fable does not find pets, worn or held things:** 1 of 30 on seven pieces of ours, 0 of 8 on a set of robes that Opus found 8 of 8 on the same sheets. It names the most ornate thing on the sheet, and that is Jagex's. Icons it finds nearly as often (5 of 16, 9 of 20). On gear count Opus. (`trials/2026-12-23-weapons`, `trials/2026-12-24-fresh-mage/robe2`)
- **Who stands beside decides:** in the company `onehand` the keris partisans (long, gold) are picked whenever ours is not worse (20 of 35 sheets with a mace), and without one on the sheet any mace is, the real one too (2 of 3). Only the same real thing in the same places tells: put a real mace where our mace stood (`--swap`), not a sword.
- **Shape or paint? Cross them, WITH the two controls:** `osrs.py cross FOLDER REAL OUT --other REAL2 --mine FOLDER2`, four sheets each, the same company and places. Without rx and ox you take a strange paint for a bad one, as was done here on 23 December.

**It is not our paint. It is our shapes, and paint that says what they are** (`trials/2026-12-23-paint`; five crosses, 78 Opus judges, sureness in brackets)

| | our shape, our paint | our shape, REAL paint | REAL shape, our paint | REAL as it is |
| --- | --- | --- | --- | --- |
| Wickstalker / Dire gryphon | **4 of 4** (70) | 1 of 4 (42) | 0 of 4 | 0 of 4 |
| Brineward / Justiciar | **4 of 4** (62) | 2 of 4 (44) | 2 of 4 | 3 of 4 |
| Rimeglass / Yama | **4 of 4** (80) | **4 of 4** (49) | 2 of 4 | 0 of 4 |
| Dipping wheel / grindstone | **4 of 4** (70) | **4 of 4** (63) | 0 of 4 | 0 of 4 |
| Orrery / Virtus (not found this time) | 1 of 4 | 1 of 4 | 0 of 3 | 0 of 3 |
| **Together** | **17 of 20** (65) | 12 of 20 (48) | **4 of 19** (47) | **3 of 19** (46) |

- Our paint on a real shape does no more harm than another real one's: Yama in ours 2 of 4, in Skotizo's 2 of 4; the Inquisitor's mace (not in the table) in ours 4 of 4, in the Barronite mace's 4 of 4, as it is 1 of 4. A machine and a body hung with spikes are found in any paint: mend the shape.
- Another paint makes judges unsure of ours, 65 to 48, **even one of our own** (the Wickstalker in our Cairnback's, 1 of 4). What goes is not a bad mixture but the caption: lit yellow lanterns, a white skull, green moss, rose salt. (Our reading, not a count.)
- **Do not cure that by repainting.** A Wickstalker made so was found 4 of 8, the old one 8 of 8; side by side eight of eight judges would rather have the OLD one of both pieces, and all four called the old Wickstalker the more native.
- **No number of the paint condemns a piece.** 22 were tried on 47 pieces: of the five outside the real range judges find two, and three they always find lie inside it.
- *Against all of it:* four sheets a corner; the paint goes over field by field, so WHERE each colour lies stayed with the shape; one partner each, and Justiciar is itself picked 3 of 4.
