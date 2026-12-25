# Process notes (frozen v13, VERSION "2026-12-22 02:20 d56259abd3b0"). Nothing under it was changed.

1. craft/blind.md and room.md ask for "a real room in the place of ours" as the control, but no command does it.
   `lineup --real 4` draws four real ones by seed, none of them "in our place". Did: mkcontrols.py, which writes a
   real room (lineup.field(lineup.moved(x,y,z))) as an ensemble.json that carries OUR room's name; `lineup` on that
   folder with the same seed then draws the same three others and puts it in the same place as ours.
2. lineup.moved() fails with "no closed room round X,Y,Z" on rooms with rounded stone walls or some houses
   (Tenzing the sherpa's hut 2818,3556 and Burthorpe 2933,3538, the two nearest "like job" houses). The text does
   not say which rooms can be used. Did: tried 18 spots by script (ref/try_moved.py).
3. `scenery ensemble` on a moved room crashes after saving the picture: measures() does d.get('walls', {}).get but
   walls is None (AttributeError). Picture is written; ignored the trace.
4. room.md names "walls: use - one wall folder or id" but does not say how to find a real house's wall ids or the
   window pieces that go with them; `scenery real` lists them as "null". Did: read ids off the list and `study --obj`.
5. `scenery ensemble --views wide,wide-diagonal` (room.md names them under "Lairs") crashes with KeyError 'wide' when
   ensemble.json has "real": real_views looks only in PLAY. Did: rendered the four play views only.
6. Rug pieces (937-939 and the like) are half tiles: which rotation goes where is written nowhere, and two guesses drew
   a scatter of red squares. Did: read a real placement off the map (ref/rug.py) and copied its rotations.
7. **The blind test for rooms is weak with the kit's default list.** In 17 of 18 sheets the judge picked one of the three
   shared real rooms (pale plaster walls). blind.md says rooms in one field score real 36 to 50 sure, ours 66 to 88, but not
   that the default six rooms contain ones that draw every pick. The chapter should say how to choose the company for a room
   (same wall kind, same years) as it does for creatures, and a `lineup` entry for rooms should be named there (it is only
   in lineup.py's docstring, under lairs). I kept the default for all three stages.
8. blind.md asks for six seeds or more; my brief capped judges at 18, so: 2+2, 3+3, 4+4.
9. Nothing in the text warns that judge agents can read the .key.json beside the sheet. Did: blind.sh copies each sheet
   to judge/ under a random name and the judge is told to read that one file.
10. A head or mask on furniture: a tile holds one standing piece, so it cannot be set on a table. Did: imported the game's
    table model into my piece (Model.combine with scenery.real_body). Worked well; object.md does not mention it.
11. The craft text does not say that a head must be tipped back to show its face to the camera for small pieces (room.md
    says so only for the focal piece of a lair). It was the difference between a white lump and a mask.

## What helped
- room.md "What gives ours away blind": one hero, the rest plain stock of mixed origin. Taking walls, door, windows and
  nearly all furniture from the game is why no judge ever named our room.
- "Block out the whole room before the pieces" and "choose the outline at play size": the three hero blockouts settled it
  in one picture.
- `scenery real`, `--near`, `scenery where`, `study --obj`, `ensemble --stand`: all worked first time.
- The kit is quick: a room renders in seconds with OSRSKIT_LIMIT=1; no memory failure.
