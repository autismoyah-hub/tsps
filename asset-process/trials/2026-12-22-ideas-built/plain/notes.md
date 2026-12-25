# Plain animals and their legs: notes (22 December 2026, Pacific time)
20:47 start. Own copy of kit and craft in U/ (local git only to make the patch).
20:50-21:00 Measured the legs (lib/legs.py, now U/kit/osrskit/legread.py): finds every foot of one side, walks up the leg along the skin, cuts it square to its own line at twelve heights between sole and belly. 46 real animals of one and two tiles kept after looking at every leg line in look/verify.png (hoof 13, paw 12, claw 7, insect 7, bird 7), 23 of ours (examples/, trials/; look/verify2.png). Left out by eye: a cockroach's feeler, the iguana's tail edge, a crab's claw.
FOUND (table.md, PIC-cuts.png): the number of corners. Real legs have 4 to 7 corners from foot to belly (middle 5.9), ours 8 to 10. The two longest sides of a cut take .41 of the round, ours .31. Points in rings: real .08, ours .46. NOT different: faces, number of tones, height of the root on the flank, how unlike fore and hind are, how alike left and right are.
The donkey's shank was also half as thick as a real hoofed one, the woodlouse's twice as thick as a real insect's and of one tone where theirs have three.
21:00 The trunk, second suspect: corners 12 against 11, fill .74 against .73: the same. Real ones have a keel (39 degrees at the bottom, ours 20) and one longer flat side (.09 of the round against .07). Small.
21:00-21:10 `s.leg(kind, ...)` and `osrs.py legs`, a line in `check`, two tests. Donkey and woodlouse got legs from it.
21:06-21:16 Two new animals: giant capybara (two tiles, short paws, a barrel), grey crane (one tile, nearly all leg). All five clips each.
21:16 Company of the attacks: 17 plain animals with their own attack added to `moments.REAL`, each looked at whole (look/real1.png, real2.png): all complete, all come back. 11697 and 15500 taken out (they drew the picks last round).
## The question put so that it can be answered
Every sheet twice: the SAME animal, seed, company and place, once with legs by `leg` and once as before (donkey and woodlouse as they were; capybara and crane on eight-sided pipes of the same widths, old/). Company: plain real animals only (asset.json "lineup"), so that a spotted cat does not make us look bare. Controls: a plain real one in our place.
## Expected, written before the first judge (21:22)
Standing: old legs found Opus 60%, Fable 30%; new legs Opus 40%, Fable 25%; real ones in our place 30%. Crane: greatest difference (it is all leg). Woodlouse: least (small legs under a shell). Attack: no difference by legs, about 30%.
If the difference is under 10 points of a hundred, legs are not what does it.
21:25 Donkey among plain real animals only: found 0 of 12, with the old legs and with the new ones alike. So in plain company it passes whatever its legs are, and the question of the legs cannot be asked there. From here the company is the one of last round (whoever is nearest in outline: spotted cats, crystal wolf, unicow), same seeds 3 to 6.
21:36 Same company, new legs: donkey Opus 3 of 4, Fable 0 of 4 (old legs: 3 of 4, 0 of 4). Woodlouse Opus 3 of 4, Fable 3 of 4 (old legs: 2 and 2). LEGS ARE NOT WHAT DOES IT. I expected 60% -> 40%.
Said of the donkey: "smooth plain grey body", "soft, tube-like", as before; of its legs once "evenly ringed joints". The mended legs are right against the real ones, they are only not the tell.
21:37 The body, measured between the legs (lib/body.py): corners, creases, share of one tone, size of facets: all within the real ones. Newest real plain ones spend 390 to 520 faces there, ours 120; older real ones 100 to 260.
21:43 THE HEAD (lib/head.py): 21 plain real animals spend 25% of their faces on the head (it is 9% of the skin): its net is 3.9 times finer than the trunk's, and it carries 9 tones (the newest 7 to 16). Our donkey and capybara: 14%, 4 or 5 tones. We had left the head as plain as the body. In the meshes beside each other it is plain to see: a real one has a brow over the eye, a lid, a mouth that opens, a lip, nostrils that are holes, an ear with an inside.
Three versions now, on the same seeds: `pieces` (new legs), `mass` (muscles raised under the hide, s.mass), `head` (a head with those things, body untouched). And real plain ones in the same place: alpaca, buffalo, small scarab.
## Expected (21:48)
Alpaca and buffalo in the donkey's place: Opus 3 of 7. Scarab in the woodlouse's: 2 of 8.
`mass`: no change (Opus 3 of 4). `head`: donkey Opus 1 of 4, Fable 0 of 4; capybara Opus 2 of 4.
21:56 Crane with plain wing plates among birds: found 4 of 4, all by "a flat folded wing panel". Not one by its legs, and it is nearly all leg. `head/crane` has the wing in three layers with long feathers, and a head with an eye in a socket, a bill of two halves, crown, cheek and throat.
22:18 A real plain one in our place, Opus: buffalo 3 of 3, alpaca 1 of 3, scarab 0 of 2; Fable scarab 1 of 1. Every reason is the one it gives for ours: "one large, smoothly blended dark mass, no planned colour breaks".
22:28 "Flat slab feet" was said of the capybara by 6 judges: true, and a fault of the TOOL: the paw's heel stuck out behind the leg and its ring was joined one corner off. Real soles lie forward under the leg. Mended in legs.py (paw), test passes; capybara shown again (`paw`).
22:30 Crane, wing grown out of the breast: "stray slits where the surfaces cut through each other": true again; mended (wing lies clear of the back). NOT judged after that. Its company are all birds in flight; it is the only one that stands: "partly by elimination".
## Attack, expected (22:36, before asking): 12 sheets of ours, 8 with a real one in our place. Ours Opus 5 of 12, Fable 4 of 12; real 2 of 8 each. Worst woodlouse (changes shape least, .16), best crane.
22:43 Capybara with mended paws among plain ones: Opus 3 of 3, Fable 2 of 3. No longer the feet or the body: MY NEW FACE: eye and nostrils square dark patches, cheek in blocks. Right again, beside the hippo it is plain. Made again: an almond that slants to the nose with a lit lid under it, cheek and brow two steps apart instead of eight. Same seeds. Expected Opus 1 of 3, Fable 1 of 3.
22:33-22:40 Attack: ours 9 of 24 (Opus 4 of 12, Fable 5 of 12), real ones in our places 3 of 12. Expected 5 and 4; real 2 of 8 each. "Legs do not matter in the attack" can not be said: no old legs were shown there.
139 judges in all (75 Opus, 64 Fable). Two of my controls were asked of one model only, to keep under 140.
## The answer
LEGS ARE NOT WHAT DOES IT. The difference is there, large, and is mended (kit: `s.leg`, `osrs.py legs`, a line in `check`); the judges find the animals as often as before. I had said they would fall from 60 to 40.
What does it: (1) being the plainest on the sheet, which is no fault of the hand: the real buffalo is picked for the very same words; (2) single places that are truly wrong (heel, eye, wing's edge), found one after another.
The second suspect, the round body: number of corners, creases, facets and tones are as in real ones; one corner is not as sharp (72 against 49 degrees). Raised muscles (`s.mass`) are built and tested (on the capybara the sharpest corner went from 48 to 69 degrees: mass/capybara), never judged: the sheets were left out for want of time and judges.
## Wrong on the way
- The first two donkeys with new legs had the hock torn open (the skeleton bends higher up than the profile). Two sheets of it were seen by nobody.
- First deal in plain company: 12 judges, nothing found, so nothing learned about legs. Then the company was changed.
- Twice I ran two drawing queues at once; they waited for each other. Killed by their own names only.
- `judge/q/still.txt` names no company; the judges' own words show they know several real ones ("the wolf", "the donkey").
## Not done
Nothing tried in the game or on a server. The capybara's nails and muzzle and the crane's last wing were not judged. The dragonfly was left, as said.
## Pictures and files
PIC-legs.png: six real legs, six of ours before, six by `s.leg`, one size, four cuts under each seen from above (forward up). The crane in the row "before" is the same crane on eight-sided pipes, made for the comparison (old/crane), not an older piece. The capybara's leg is drawn there without its nails: the reader starts at the lowest far point, and with nails that is a nail (Conehide too). `check` may then speak of the nail.
pieces/: the four pieces with boards on grass and dark, reels, walk, check. legs.patch fits the state I copied at 20:49; legs-on-today.patch fits the repository of 22:45 (one line of cli.py had moved; tests of legs run there: 9 of 9).
lib/: legs.py (measure), stats_.py, trunk.py, trunk2.py, body.py, head.py, tones.py, table.py, picture.py. real.json, ours.json: every cut of every leg.
23:03 Whole test_kit.py on my copy: 71 tests, 70 OK; the one error was an example I had not copied (scenery-chandlery); with it there that one is OK too. test_ui not run (nothing of it touched).
Seen in the last reels, not mended: at the top of the donkey's attack (cycle 24) the neck folds far back; it was shown to the judges like that (2 of 6). The donkey's clips.py and rig.py need lib/own.py from this folder.
`check` still says: woodlouse legs run through its plates (277 faces at rest), capybara's knees fold more than its peers' in walk and death.
23:05 end.
steps/: head, wing, mass, old, plainco: the versions in between, as they were shown.
