# One truth: what our fights say when they are played, and what the filed ones said (23 December, night)

Made with `osrs.py encounter same FILED PLAYED`. A: filed at 21:40. B: what `E:/osrs-gallery` plays since the sixteenth round. Reasons: `E:/osrs-gallery/notes.md`.
**Belongs to:** PIECE: it is in the source now and in the export; WORLD: stays in the gallery.
Of thirteen, seven were played otherwise than filed, five were filed nowhere with a fight, one (Longbeard) was the same.

| Fight | The played one says beyond the filed one | Why | Belongs to |
| --- | --- | --- | --- |
| **The Gaffer** | the whole fight as data (his file of 22 December said 17 things in words only; `trials/2026-12-23-effects` had a second one) | a plugin reads values, not sentences | PIECE: `make_fight.py` written anew |
| | gather: sign 3 ticks for 2, blow at 4; cullet 5 for 3 | a middling visitor needs four ticks to pray, five to walk | PIECE: `boss/build.py` (`R.longer`) |
| | the breath 6 for 5, his ring with it | 19 of 100 who walk from the far corner did not get in | PIECE: clip and ring |
| | the new glass: bottle, melt, bubble; the melt lies and strikes under him too | the old was the weakest of all our bosses; three of nine struck tiles had no mark | PIECE: `effects/{bottle,melt,blown}` |
| | the breath spares 4.8 tiles, not 4.69 | eight tiles lie on the very edge of the ring that is drawn | PIECE |
| | a bar of glass for his health; 480 hit points for 700 | seen in the client; a minute and a half a fight | PIECE |
| | the furnace as a way in, the first head beside it | | WORLD |
| **The Toothwalker** | the two far corners of the torn ground are spared | one tile there looks safe and was struck | PIECE: `make_fight.py` |
| | `"turns"`: two ticks to turn after a step | he walks now, and a throw went off behind him | PIECE |
| | the flood strikes beyond 3.9 (was in the file already, README said 3.6) | eight tiles at 3.8 looked dry | PIECE: README, PLUGIN.md |
| **The Old Crossing** | he leaves himself as an arch of seven stones (`"reward"`) | `trials/2026-12-23-screens/ui-crossing`, played live | PIECE: `make_fight.py` |
| | the Keystone one time in three | so that the owner sees it | WORLD. Filed: one in a hundred, **my number, nobody has decided it** |
| | the arch can be opened again at a stone, item 50580, the way in | | WORLD |
| | (his place: equal pieces share a number) | with 626 numbers the server refused the file | PIECE: exported anew, 313 |
| **The Unshorn** | he steps until they stand three tiles before him, then runs | the run went by whoever stood at his corner, 6 of 6 | PIECE: `"before"` |
| | the run's sign 6 ticks for 5, the lane with it | the lane is two steps deep then | PIECE: clips.py, rush/build.py |
| | a click on the hill, "Shear", with shears, wakes him; the hill is solid | standing beside it woke him; one walked through it | PIECE |
| | the five sheep are the game's own | nobody could touch the maker's | PIECE: out of the lair, `FLOCK` in world.py |
| | "You have been given shears" and the pair on the signpost | the gallery's door gives them | WORLD. Filed: "Bring shears" |
| | *A has more:* clips mended this evening (fleece, butt) | the health round | the gallery still plays the old ones |
| **Rimeglass** | the paw has no line; "keep Protect from Melee on" | the blow lands a tick after its sign, no answer helped (12 of 12) | PIECE |
| | 147 tiles of floor for 172, 41 places for 72 | 25 tiles lie under boxes, boulders, the gate; he shut visitors in | PIECE: `make_fight.py` reckons it with `encounter.shut` |
| | the ice 6 ticks for 5, frost with it | walkers got out 14 of 16, before 4 of 17 | PIECE: clips, `effects/ice` of both forms |
| | the unlit panes of the second form at half their light | lit and unlit amber were one | PIECE: `build.py` (was a repainted row) |
| **Old Brock** | the swipe's sign takes 4 ticks for 1, and has a line | sign and blow were one clip: no prayer in time | PIECE: clips.py (`before=36`) |
| | he bristles at half health | the clip lay there and nothing played it | PIECE: `"half"` |
| | *A has more:* his head out of the ground when he digs | the health round | the gallery still plays the old clips |
| **Canary, Downcast, Warden, Pelagios** | the whole fight, sounds | no export, no fight.json in `trials/` | PIECE: `BOSS/fight.json`, `BOSS/export` |
| | the Warden's sign 5 ticks for 4, his mark and the Downcast's 1.4 times as wide, the Warden's turned his way | the lazy visitor stood safe; the body hid the soles | PIECE: clips.py, `"scale"`, `export --turned` |
| | the pen in the avenue | | the same pen goes with them (`pen/`) until they have places |
| **The Ferryman, quiet landing** | everything: place, fight, places | it stood in the gallery only | PIECE: `trials/2026-12-23-quiet-ferryman` |
| | a lamp to touch, lamps beside the old landing | | WORLD |
| **Longbeard** | nothing (his file stood without numbers) | | PIECE: `export` with his pen |
| **Osric's yard** | the crack runs on, one decides when to strike; 3, 2 or 1 bells a blow; what he says to it | one waited and clicked the only crack there was | PIECE: `make_work.py`, `window/build.py` |
| | the window stands 121 to the left | it lay over the mould and every blow | PIECE |
| | the handbell after three bells | for a visitor of ten minutes | WORLD. Filed: twenty |

## Now

All thirteen come out of their sources with one command, `encounter check` says "it can be played" of each (Osric: `work check`), each was adopted into an empty folder and compared with itself there: one truth.
Compared once more with what the gallery plays, what is left is in the table: WORLD, *A has more*, and tiles of floor on which nobody can stand anyway (Toothwalker 70, Crossing 20, Brock 31, quiet landing 11 with 7 of its 121 places), taken out here.

| `encounter rehearse` of the filed one now | broken | not fair | |
| --- | --- | --- | --- |
| Gaffer | 0 | 1 | who walks and takes 1.3 s to see the breath is late from the far corner (88 of 1,888) |
| Toothwalker, Unshorn, Rimeglass, Brock, Canary, Pelagios, Longbeard, quiet Ferryman | 0 | 0 | |
| Old Crossing | 0 | 1 | four tiles under his shadows look struck and are safe (known, he is played so) |
| Downcast | 0 | 1 | 14 tiles round his soles are struck and look safe: **seen for the first time**, he had no export to measure |
| Warden | 0 | 1 | 5 tiles beside the hands are struck and look safe, 2 the other way: the same |

The three marks were left as they are played: whether the mark grows or the blow shrinks is a decision about the fight.
