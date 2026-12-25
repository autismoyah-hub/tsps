# Process notes (boss-g trial). Process: E:/unified-scratch/frozen/v3, VERSION 2026-12-21 18:35 7b4ddecdead9
Written as things happen. Each: what, what I did instead.

- craft/sculpt.md points measured drawings at `trials/` (Rimeglass). The frozen copy has no trials/ and no example of a measured
  drawing or of an armoured humanoid boss. I drew by hand with creature.md sections and Skin (sculpt.py read for the calls).
- The sculpt route text says "S.section" gives outlines for measuring; on a robed, armoured sculpt a section cuts cloak, chain and
  body together. I used a small slice-extent script (measure.py) for proportions and designed the sections myself.
- `osrs.py close`: peers' heads are mostly out of frame (Yama and Sol show horns/shield, not face), so "head beside peers at the
  same enlargement" does not hold for tall or hunched peers. I used --at / full board for the comparison as well.
- `osrs.py reel` with exactly two clips writes reel.png, with one or three+ it writes reel-<clip>.png: the old per-clip sheets stay and
  look current (I read a stale one once). The help does not say which files a call writes.
- `python - <<EOF` heredoc with the system python hung my shell call (my own mistake, not the kit's); stopped it and used the venv.
- A thing thrown or slammed in front of a 5-tile creature falls outside the reel/motion frame (the camera is fitted to the standing
  body), so the impact of the big attack cannot be judged from reel; I used the side view and a film of my own frames.
- Options must be given as `--at x,up,back` (space). `--at=x,up,back` and `--zoom=5` are silently ignored: the parser takes "at=..." as
  an unknown option, swallows the NEXT argument as its value, and `close` quietly shows the head instead. No error.
- `effect film` plays ONE caster sequence, but craft/motion.md asks for warning, impact and recovery as separate clips. I added a clip
  `lockup_full` that is the three joined, only for filming with the effects.
- `effect check` sizes (warning 210-1000, impact 170-810 pixels) have no line for a thing that must hold a player (a cage). Mine are
  over (mark about 1,500, cell about 2,300) because a cell has to be taller and wider than the player it closes on; effect.md
  mentions one such hold (Nex's ice 1,300).
- Correction to the reel note above: one OR two clips write reel.png; three or more write reel-<clip>.png.
- `__pycache__` folders (cpython-313) appeared under frozen/v3/kit from 18:47 on. My calls that imported the kit after my first
  doctor/help run set PYTHONDONTWRITEBYTECODE=1, and another process was running the same frozen kit at the time (seen in the
  process list), so I believe they are not mine but cannot prove it. I deleted nothing there. START.md does not say that running
  the kit writes into the kit folder, which matters for a "fixed copy".
- craft/motion.md wants the first pose of an action near the idle's. `R.reach` with any pole other than the elbow's own rest
  direction swivels the elbow at cycle 0 (my first poses were 74 to 91 units off). I computed the rest pole per arm and eased from
  it. The text on `reach` could say so.
- `R.world` ignores 'joint.scale', and nothing says how a scale combines with `R.put`; a scaled hanging cell was placed by eye.
- `check`'s "faces pass through each other" and "skin opens" BAD lines cannot tell an intended layered piece or a scaled part from a
  fault; craft/creature.md says the count means nothing for layered bodies but `check` still prints BAD.
- craft/boss.md "one welded skin for the body" has no help for an armoured body: no worked example, and Skin has no way to weld a
  limb into a torso built from rows except opening/bridge. Mine ended as many closed pieces.
- The motion tools do not take "warning, hit, recovery" as a chain; nothing films a charge of clips in order.
- What the process did not say and I had to work out: how far a held thing may go above the head before the play camera loses it
  (the reel cropped it; a cell held overhead would not have been seen).
