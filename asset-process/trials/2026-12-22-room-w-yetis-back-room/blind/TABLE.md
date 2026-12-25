# Blind line-ups (craft/blind.md): 18 fresh Opus judges, one sheet each

"Ours" sheet: our room among three real ones. "Control" sheet: the same seed, the same three others in the same places, and a
real mountain-village room where ours stood (mkcontrols.py). "Picked" = the judge chose that place. Sheets are in this folder,
judge replies (short) in key.txt. Sheets show the diagonal view only, in the kit's one field: no snow, no prints, no player.

| Stage | Seed | Ours picked? (sure of the pick made) | Control room | Control picked? (sure) |
| --- | --- | --- | --- | --- |
| blockout | 1 | no (55) | Burthorpe 2920,3560 | no (60) |
| blockout | 2 | no (45) | Rellekka 2633,3659 | no (45) |
| middle | 3 | no (55) | Burthorpe 2920,3560 | no (60) |
| middle | 4 | no (55) | Burthorpe 2907,3530 | no (50) |
| middle | 5 | no (60) | Rellekka 2633,3659 | **yes** (45) |
| end | 6 | no (60) | Burthorpe 2920,3560 | no (45) |
| end | 7 | no (60) | Rellekka 2633,3659 | no (45) |
| end | 8 | no (45) | Burthorpe 2907,3530 | no (60) |
| end | 9 | no (65) | Burthorpe 2920,3560 | no (55) |
| **all** | | **0 of 9** (end: 0 of 4) | | **1 of 9** (end: 0 of 4) |

**Read this with care.** In 17 of the 18 sheets the judge picked one of the three SHARED real rooms, nearly always for pale,
smooth walls or washed-out furniture (real rooms from the kit's default list). With such a room on the sheet the fourth place is
hardly ever looked at, ours or control. So this shows that our room is not odder than those, and was never once named; it does
not show that it would hold up against three stone or timber houses of its own kind. The default list was kept for all stages so
that they can be compared; a harder list (`"lineup": [[x,y,plane], ...]` in ensemble.json) is the next test to run.
