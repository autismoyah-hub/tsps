# Process notes (problems with the frozen copy)

- kit: `lineup` dies with a bare `KeyError: -1` when an id in asset.json "lineup" has no usable entry (13013 or 14707 in my list); it does not say which. I took both out.
- craft/blind.md, shields: 9258 (Basilisk Sentinel, taken from the kype example's "lineup") behaves as a shield: judges picked it on 4 of the 5 sheets it stood on (two of ours, two controls, all the ones where it was not ours being caught). The kit warns only that it is older than 49000, not that it is picked. I removed it for the last check.
- `build` on a folder without asset.json ends in a raw FileNotFoundError traceback. I wrote the asset.json first.
- METHOD/blind.md ask for a memory test ("a dozen creatures at play size") but the kit has no command for that sheet. I cropped the play column of a `board` with 8 peers into a grid (ask/sheet.py).
- blind.md wants eight to ten sheets a stage; with sixteen judges for everything, no stage could have that. Numbers in notes.md are correspondingly weak.
- blind.md shows `--swap 14176` as "a real one in the place of ours". 14176 is Yama, not one of the same kind as most creatures, and the kit itself warns it is older than 49000. I used it for the control as written.
- `Skin.graft` could not weld claws or toes ("could not reach the skin") and, with toes, left edges shared by three faces. I left them as sunk separate pieces.
- craft/motion.md says nothing about `joint.scale` in a creature clip (only effect.md lists it) or whether child joints follow. They seem to: a squash on `body` pushed the hands 20 units into the floor.
- A mouth that opens as a hinged half with a lined inside (one skin) is always BAD in `check` ("skin opens 17% ... peers 9%"). No text covers opening mouths; I kept it.
- `reel X CLIP` for one clip overwrites reel.webp with only that clip; I re-filmed all at the end.
- `lineup` draws no frame of the fight: nothing in the blind test judges motion beyond one walk sheet, and the judges here saw stills only.
- Running the kit writes __pycache__ (*.pyc) into the frozen copy (kit/osrskit), so "do not change anything under frozen" cannot be kept by anyone who runs it. PYTHONDONTWRITEBYTECODE=1 in doctor's advice would fix it. I left the files.
