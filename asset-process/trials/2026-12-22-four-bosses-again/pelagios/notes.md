# Pelagios (made again, 22 December, four2)
He is a giant clam that got up: his two shells are his back and his jaws. **What he does with it: he shuts himself, on you or against you.**
Build: `osrs.py build .` (build.py; rigdef.py the skeleton, clips.py the motion). Needs kit v30: with v29 the eyes stand wrong in `call`, no Blender, no picture generator. 1,761 faces, 19 joints, classic skin, ambient 25 / contrast 25, five tiles.
| clip | cycles | what |
| --- | --- | --- |
| idle | 120 | the shell breathes, each eye looks about by itself, once he half shuts |
| walk | 64 | |
| attack | 72 (was 100) | shuts and crouches over one shoulder; the right fist goes up, the left after it, the shell gaping askew; both come down one behind the other, the shell claps, the rump is thrown up; he drags them home one by one. **Blow at 37 (was 45): start `wave` there** |
| attack2 | 74 (was 78) | the bite: coils over one hip, throws himself out right fist first, shuts, worries it to both sides, hauls himself home. Blow at 33 |
| call | 120 | four ticks: wide open, the two eyes rise and go round each other; `lamps` and `jaws` follow (effects/) |
| defend | 52 | NEW: shut, eyes in; one eye looks out again |
| death | 216 | shuts, sinks, rocks, lies still; then comes open by itself and the eyes fall out over the lip; fades |
Skeleton: the four legs keep names and nearly the places of the old one; neck, head, jaw and tail are gone, so the old clips do not fit and all are new.
Gone from the old: cream plates, coral hands, fin, lures, barnacles, teeth, tail, ground disc.
Judged, fresh: 1 of 8 (real ones in his place 4 of 8). Walk 0 of 4. Remembered 3 of 3.
Worse than real ones: arms and legs are one blue with little in them; the eye is a ball with a band of yellow; the lips pass through each other where he shuts (`check`: BAD in attack, attack2, defend, death; no flicker seen in the strips, films not played); fingertips 27 under the floor for one key of the bite. Judges who found him: "ribs evenly sliced", "clean teal rim", "legs simple blobs".
**Effects, part two:** the mouth that comes through the floor is now his own: `jaws` two ribbed shells with his turquoise lip that shut on the tile at 5 and sink, `lamps` shows that lip opening under the two lights. Names, lengths and hit unchanged (120, 48, 40), so nothing changes for the server; `wave` is the old one. `effect check`: BAD jaws 2,146 pixels, peers up to 807 (it holds the player: the chapter gives 1,300 to 2,300 for that); BAD more than one family of hues (his shell, his lip, the lamps); `wave` as before. While it is shut only your head looks out.
**Round three (attacks drawn again by hand, kit v34):** attack 0 of 5 before opus, 0 of 5 before fable; attack2 0 of 2 each. Built with v34 the skin has 1,780 faces (1,761 before: the kit joins the legs better).
Not accepted by anybody: ready to be shown.
