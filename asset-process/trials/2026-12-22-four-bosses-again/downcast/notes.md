# The Downcast (made again, 22 December, four2)
A giant who was thrown down the shaft head first and has walked on his hands ever since. **What he does with it: his feet are his fists; and once a fight he comes down the right way up, does not know how to stand, and falls back onto his hands.**
Build: `osrs.py build .` (build.py; rigdef.py, clips.py). v30 kit, no Blender. 1,858 faces, 21 joints, classic skin, ambient 25 / contrast 25, five tiles, 820 high.
| clip | cycles | what |
| --- | --- | --- |
| idle | 120 | balances, legs like a tightrope walker's pole |
| walk | 60 | hand before hand, the legs pedal |
| attack | 68 (was 84) | drops on his elbows and winds his hips, rears with the legs scissored, one hand set forward; the right heel comes over his head at 31, the left behind it, harder, at 37 (was one blow at 35); the right swings home round the side, the left after it |
| whirl | 90 | in place of `spit`: legs flat, once round himself on his hands; passes every side between 24 and 62 |
| warn | 150 | five ticks: sinks, is pressed down three times, throws himself up and turns over; the fall is the last 14 cycles |
| slam | 100 (was 60) | from the damage tick: lands on his FEET, looks round, two steps, cartwheel back |
| defend | 48 | NEW |
| death | 205 | one arm gives, he goes over backward and lies on his back, the right way round at last; fades |
Skeleton new: his root is the chest, he stands on the arms. The old one (a man under a frame) does not fit.
Gone: wheel, frame, chain, lamp, bell, salt cubes, beard, ragged white patches, shackles, disc. **The old effects (winding, spit) belong to the frame and are NOT taken over.** New ones, part two (`effects/`, on the tile under his middle): `shadow` 150 with `warn`, two dark soles that grow for five ticks while a bright edge closes on them; `feet` 48 with `slam`, dust in the shape of two feet, stones, a low ring. `effect check`: no BAD. Weak: the dust stands in lumps like popcorn; for the first ticks he sits on his own shadow and only its edge shows. The server must know: `spit` is now `whirl` (melee, all sides), `slam` is 40 cycles longer.
Judged, fresh: 2 of 8 in green (real 2 of 8); then only repainted salt-pale and red and asked in new line-ups: 1 of 8 (real 1 of 8). Remembered 1 of 3 green, 2 of 3 pale.
Weak: **the walk: found 4 of 8** (part two: real walks in his place on the same sheets were also picked 2 of 4, so it is no worse than theirs) (2 of 4, made livelier, again 2 of 4): from the exact side he is taken for an upright man with flailing arms. The face is low and turned over: from the play camera it is small. Cuffs and trousers are plain. Hair up to 19 under the floor on single keys; feet 12 under it in two keys of the landing; shoulders stretch when the arms cross over his head (slam 71).
**Round three:** the new attack 0 of 5 before opus, 0 of 5 before fable. Built with v34: 1,879 faces.
Not accepted by anybody: ready to be shown.
