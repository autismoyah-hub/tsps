# Process notes, round two (frozen v19)

1. `Skin.graft` (kit v11 and v19, sculpt.py) evaluates `self._oriented()` once PER FACE of the body inside a list
   comprehension: each of our two grafts took about two minutes, a build 250 s (timed; 99% of it). Cached around the
   call in build.py (`memo = s._oriented(); s._oriented = lambda: memo`). One line in the kit would fix it for everyone.
2. Line-up, five tiles: the default company is 12 of 12 older than model 49000 (it warns). craft/blind.md's "use models
   from 49000 up" leaves few creatures of this height. Picking modern ones by `"lineup"`: the first try put the one
   large thing (ours) on a sheet with small ones, so it showed bigger in the play row and arena wall behind it alone.
   Took [15696, 14707, 14779, 11778] (Ba-Ba is just older) and swap 14176. The kit frames by true size, so "same size
   on the sheet" holds only if the company is as tall.
3. **Doom of Mokhaiotl (14707) is a shield** the kit does not know: picked on 10 of the 14 sheets it was on (both arms
   of the round). Add it to the list in lineup.py. With five-tile modern company so small it spoils most of a round.
4. v23 `lineup` writes no `-walk.png` for this boss where v11 did (judges saw stills only). Not looked into.
5. `.even()` on a finished model is applied before `save`; `lineup`, `board --versus` and clips all take it without change.
6. craft/blind.md's sixteen judges are all spent by 8 + 8 (swap); there is none left to test an even-paint control.
