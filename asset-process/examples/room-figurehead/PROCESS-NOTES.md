# Process notes (frozen v5, cold trial)

Frozen copy: VERSION "2026-12-21 20:41 ea6412bac1a4". Nothing under it was changed.

## What helped
- START.md, METHOD.md, craft/room.md and craft/object.md were enough to find the order of work and the commands.
  `doctor` ran first time with nothing to set up.
- "Whole room in blockout before the pieces" (room.md) paid at once: the first render showed the hero far too small and
  the wall the brightest thing, before any piece was finished.
- "Choose the outline at play size" with three blockouts that differ in what they ARE: the sheer-legs and turning-drum
  versions looked fine on paper and failed in one picture.
- "Real pieces / the game's own parts" (figure.md): the hero's lady is the game's own hair, body, sleeves and hands,
  painted. It is the best thing in the room.
- `scenery ensemble` beside a real place, with the bareness numbers; `Piece`, `Rig` (weighted, smooth), `Land`.

## What was missing, unclear or wrong (in the order met)
1. `scenery real X,Y,PLANE` draws the four views from play distance only: for learning how a place is furnished the
   furniture is a few pixels high. The function has a `dist` argument; the command line does not pass it. Did:
   ref/near.py.
2. room.md says "A real place with the same job, first. Find it", but no command finds places. `find` searches objects,
   not where they stand. Did: ref/where.py (map squares, index 5). A `scenery where ID` would save every room maker.
3. **TRAP, not in the text:** a wall decoration's asset.json must say "shape": 4 even when the room places it with shape 5.
   With "shape": 5 in asset.json the piece is simply not drawn, with no warning from build, look or ensemble, and the
   measures still count it as "something on the wall". object.md's table says "4 or 5 on a wall", which reads as if
   either may be declared. The chandlery does it right without saying why.
4. No command for a near view of part of a room. Did: ref/closeroom.py (Room.aim with at= and dist=). Most faults in
   this room were found in those views; it should be a flag of `scenery ensemble`.
5. METHOD.md step 7 says `osrs.py check X`. For an object that is the creature check: it looks peers up as NPC ids and
   crashed (KeyError: 57184) on an object with states. The one for objects is `scenery check X`.
6. "Fix every BAD line or write why the peer does the same": for floor pieces and walls the peers cannot do the same
   (a flat sawdust piece has 77 faces; a real wall is 10 to 102 and textured). The check has no class for decoration
   that carries content (a tool rack, a drawing), so its face-count line fires on every such piece.
7. Nothing says how to find the game's floor textures or what overlay ids look like (room.md names only 4). Did:
   ref/swatch.py, which draws every textured overlay with its own id order. A water id and a quay stone id (447, 337,
   cobble 11) made more difference outside than any piece. Textures on OUR models are not mentioned anywhere, so our
   wall is flat colour beside textured real walls.
8. The text does not say that animated objects can use weighted (bone) clips. object.md only shows `Rig` classic
   clips, whose 1.4 degree steps would make a slow rock jerky. Found by reading rig.py. It works for objects:
   soften(model, rounds=0), write(weighted=True, smooth=True). `scenery check` then skips the loop and poses silently
   for part of its tests.
9. `scenery ensemble --film` films 200 cycles with no way to set the length; a loop of another length jumps. Did:
   films.py, and a 200-cycle loop.
10. craft/object.md gives a brazier or chest budgets but nothing for a room's hero of 3 x 3 tiles, nor how tall it may
    be in a house (room.md gives a height rule only for lairs).
11. The real peers for a mounted head (904, 903, 906) I found late: `find` knows them as "mounted", which nothing in the
    text suggests. A list of "real things by job" would help the step "look at the real thing".
12. The machine, not the process: at about 21:35 another program used up memory; the client "refused the scene"
    (allocation failed) in two renders. OSRSKIT_LIMIT=1 was set. The files were whole afterwards.
