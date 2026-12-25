# Process notes (written as things happen)

- 04:53 START.md says nothing about where a maker should work; the brief did. doctor ran clean.
- Writing times in notes from memory went wrong (I had run 11 minutes, not 45); the process asks for one line per round, so rounds are numbered.
- gear motion uses the server table's clips for peers; the Inquisitor's mace and abyssal dagger have no attack there (only stand/walk/run/block), so I looked up the seq names with 'find' and put them in peer_anims.
- Which face of a horn()/tube the camera sees is not written anywhere; I coloured the six needle faces apart and looked (two builds lost guessing where the pale strip went).
- player-motion.md has no numbers or words for holding a weapon point-down (reverse grip); `grip(along=...)` takes the direction toward the REAL reference weapon's head, so with a sting that hangs below the fist `along` is the way to the sac, not the point. Not written anywhere; found by reading player.py.
- player-motion.md gives no sign table for torso/root angles (which pitch leans forward, which yaw brings the right shoulder back). Read it out of the example's numbers.
- A pose's arm that is asked past its reach is reported; an elbow left bent because the body moved forward with the lunge is not. Printing fist against shoulder (`R.world`) found it.
- The kit has no way to hide or leave behind the held weapon in a clip (no scale on heldR), so "the sting stays in them" is told by the effect only.
- craft/gear.md step 8 says `gear turns` then `--fit`; for a long curved thing the camera angles foreshorten it. Turning the inventory mesh itself in its plane gave the diagonal.
- craft/effect.md: the shot film's "real" row needs ids that must be hunted (spot names by `find X spot`; `find` takes a comma list, `a\|b` finds nothing). 
- `gear motion` without --zoom/--still after an earlier run overwrites pictures of the same name; I cleared them before the last round.
- craft/gear.md speaks of `effect check`, `gear check` for BAD lines but gives no peer for a one-handed thing whose bulk sits at the wrist.
- The last round (boards, icons, 5 clips from 3 views, woman and outfit films, 2 shots, export) ran about 13 minutes, past the 10-minute limit of a foreground tool call; START.md's timings cover one command, not a whole showing of a weapon.
- `export` wrote no export of the barb effect from the weapon folder, and the SpecialAttack example it writes does not know the effect folder beside it (not tried further).
- 'run SCRIPT' keeps the caller's folder, while 'build' runs in the asset's: running a copy of build.py with 'run' dropped three model files in the folder above (deleted).
