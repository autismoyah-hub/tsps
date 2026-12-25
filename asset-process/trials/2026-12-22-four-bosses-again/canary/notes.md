# The Last Canary (made again, 22 December, four2 part two)
The mine's canary, grown. He has caged himself: **the bars are his own flight feathers, his wings are the hoop they hang from, and what sits in the cage is his throat, swollen with a breath he has held since the mine went silent.** When he sings the cage flies open and shows its inside, red and gold, which nobody has seen before.
Build: `osrs.py build .` (build.py; rigdef.py the skeleton, clips.py the motion). Kit v34, no Blender, no picture generator. 3,058 faces, 32 joints, classic skin, ambient 25 / contrast 25, five tiles.
| clip | cycles | what |
| --- | --- | --- |
| idle | 96 | the breath rises and is held; the bars shift one by one |
| walk | 60 | bent, the bars swing after him |
| attack | 66 (was 90) | ducks, opens one wing, then the other, rears with his bill wide, strikes across to the floor with the wings flung up behind him, tears loose, shakes, shuts himself in. Blow at 34 (was 30) |
| attack2 | 76 (was 88) | turns his side to you, one wing goes up, the other over it; both are set round you a beat apart; looks in from both sides, tears the bars out one wing after the other. Blow at 38 |
| song_warning | 120 | four ticks: the throat fills and lights up, the bars are pushed apart |
| song | 90 | from the damage tick: the cage bursts open, the breath goes out, then he shuts himself in again |
| defend | 48 | NEW: draws the bars together |
| death | 185 | the throat empties, he sinks; the bars fall open on the floor like a hand; fades |
Glows: `body`, `song` (inside of the wings), `lit` (the throat). Clip names of the old one are kept; skeleton and all clips are new, the old ones do not fit. He has no effects, as before.
Gone from the old: iron cage, lamp, perch, chain, disc.
**Version nine (round three).** Breast of fourteen tufts instead of an orange ball; every covert a feather of its own that begins on top of the arm; a mantle from neck to shoulder; quills in gold-brown, brown and near-black that overlap at the root; lemon head in three tones with a nape; small dull eye under the brow; thicker, paler legs. The wing stands 13% nearer the body and falls to the front.
Judged standing, eight fresh line-ups: opus 5 of 8, fable 0 of 8; a real one in his place on four of them: opus 3 of 4, fable 2 of 4. (Version four: 4 and 5 of 8.) Attack: opus 1 of 5, fable 0 of 5. Attack2: opus 1 of 2, fable 0 of 2.
**What opus says each time he is found is the idea itself:** "a hollow barrel that stands off the shoulders", "a stiff cloak". A bird that folds his wings at rest and makes the cage only when he holds his breath would cure it; that is another idea and was not done.
Worse than real ones: that opening; dark quill tips run together with the legs; he reads as a bird first, as a cage second. `check`: small patches 39% (limit 21%; every loose feather counts as one), 1,714 faces cross at rest (real at most 63), neck to wing opens 22% in the death, thigh 9% short in one key. Nothing tried on a server; no flicker seen in strips, films not played.
Not accepted by anybody: ready to be shown.
