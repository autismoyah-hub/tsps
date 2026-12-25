# Cloth: robes, capelets, hoods, capes

Read "The route" and "Steps" of `craft/gear.md` first; this is what differs for cloth. **`examples/gear-robe/build.py` is all of it in 40 lines** (robe and capelet, man and woman, built in five seconds): begin from it. Measured on 13 real robes and 152 real hats and hoods (`trials/2026-12-24-fresh-mage/robe2`).

## The robe below the belt

    s = skirt(ROWS, paint, points=16, dark=DARK)                    # ROWS: (up, half width, front, back) from the belt down
    d = Donor(26245, sex).clear(); d.add(s, priority='own', like='skirt')

- **One skin, shut below, no lining.** Not one of the 13 has a second sheet behind the first, and all but Ancestral (a coat over trousers) are shut: from the hem a dark lid of 18 faces goes in to two holes round the ankles, where the boots begin. `skirt` makes it. A lined cone has two sheets in one place, and a TSPS client, which goes by distance, shows the inner one: 34 and 57 faces came through (man, woman), of the shut one 7 and 9, of real ones 0 to 14.
- **Six rows are enough:** 114 (under the top), 108, 97, 60, 47, the hem. It bends at 60 and 47, so rows must stand there. The hem lies at 12 to 18 and shows the boots, or at -6 and hides them.
- **Labels are lent, not thought out:** `like='skirt'` gives each point the label of the nearest point of Virtus's robe on its own side. Real robes moved by lent labels stand 1 to 4 units from where their own put them. What they are, his right | his left: hip 42 | 40 (79 and 41 between), thigh 34 80 | 81 35, knee 31 83 | 82 37, hem 32 77 | 76 38.
- **No point on the middle line below the hip:** it must go with one leg, and the hem saw-tooths. Real ones leave a flat panel 6 to 12 wide there. If a cut puts one there, label 41.
- **It flies, and that is right.** The hem follows the feet: 41 units from rest in the walk, 68 in the run, no further than the stand in a cast. Between the legs an edge grows by 82 to 123 in the run on every real robe.
- **Folds:** every other point out, by .8 at the thigh and 1.6 at the hem, its two sides in two tones. Without them: "a plain, flat-panelled cone".
- **Paint that is an edge is a row.** A border, a belt, a run of wax: give the row one height a point. `d.mark` cuts every corner of its outline through all the cloth near it: four corners add 14 to 52 faces, a star of ten 80 to 184, a wavy border up to 459, a third of them slivers; it says so. `d.hem(mask, 3, colour)` runs a strip along the hem of a lined real cloth. A `band` on folded cloth gives slivers, a decal one unit proud breaks up in motion.
- **A border is clean.** The candle mage's first robe, a cone with flat wax, was found 2 of 16; the second, shut, folded, better in every number above but with a ragged pale hem, 8 of 16: Opus 8 of 8 ("jagged", "splintered", and dark flecks in the collar, which was the same on both), Fable 0 of 8. *Against:* the first stood in a staff's pose, the second with its arms down.

## On the shoulders and the head

- **Capelet:** four rings from the neck out (up 164, 160, 152, 145) and a lip turned in under the edge; `priority=10` like the sleeves, `like='capelet'`. Sleeves puffed to within a unit of it come through as dark flecks: move those points down by 6 first, do not delete them.
- **Hood:** 70 of 152 real hats and hoods are all on the head (1), most others give 4 to 8 points at the neck to 2 and 3; `like='hood'`.
- **Half of the real hats bring a head of their own** and hide the wearer's (8): clear such a donor and the face is gone. The kit says so. Infinity's (6918) and Mystic's (4089) hide nothing.
- **A cape** (`trials/2026-12-23-drops/ferryman-shroud`): keep a real cape's collar and lay your own sheet under it, a lattice of 9 columns whose spots are cut round lattice points with edge points SHARED by both quads (else specks of ground show). Label by height alone; `lining=(DARK, 0)`; carry the whole sheet to the woman by her cape's box (`warp=False`), or the pattern bends. Marks in two files beside the spine read as a hide, strewn as blobs. Found 2 of 6.

## Look at it

`gear motion FOLDER 819,824,1979 --view side`, beside a real robe. **What else people do in clothes:** 4103 sits down on a chair (none is drawn), 4111 brings its throne, 10061 sits on the ground, 645 prays, 866 dances.
