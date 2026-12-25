# Process notes, second round

- The brief names E:/unified-scratch/frozen/v28; at 12:09 there is no such folder (newest is v27). Started on v27 and look again.
- v28 appeared at 12:12, after I had started; switched to it at 12:30.
- `.even(3)` on three flat tones: looks the same (boss/even-compare.png), and `check` then says "81% of the surface in patches too small to be a field" (30% without):
  tells.py counts a field as one colour NUMBER, lightness included, so every evened model reads as patchy. Left it off; `EVEN=1` turns it on.
- Two forms of one npc (a phase) have the same display name, so `export` writes both npc rows to the same file (plugins/world/data/unified/the_gaffer.json) and the second
  install removes the first. The CLI has no --name; boss/export_worn.py calls export.main(..., name=...) and drops the second copy of the clips.
- v28 lineup: a creature shrunk to fit is cut from a picture smaller than the window, leaving a black strip under it (a judge named it). blind/framed2.py renders it with a
  wider view instead. His column also keeps another background than the rest: nothing to do about it while he is taller than the company.
- `board` still cuts the top off a tall boss (v28 mends line-ups and reels). boss/every_side.py makes the every-side sheet.
- `lineup --swap X` refuses when X is in "lineup": the control needs the company list edited.
- A part hidden at alpha 250 shows as a speck in every clip that does not use it (told by the lead mid-round; no chapter says it). Cure: fade, .02 scale, inside the body.
- A phase that swaps the model: `glow` alpha decides what shows at rest, clips add to it. So one clip set serves both forms only if the resting form's part rides its own
  joint where the normal one is shrunk away (`manworn`). No chapter has phases.
- Light is baked at rest: under sides painted dark are black when the arms are raised overhead (the slam). Painted under sides of arms LIGHT instead.
- Scattered lair pieces are named by map cell, so any change of shape renames them; a second version that must keep names needs its own scatter (lair/build.py scatter_as).
