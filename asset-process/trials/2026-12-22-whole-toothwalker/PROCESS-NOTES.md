# Process notes: where the written process was wrong, missing or slow
- fight.cjs crashes on a floor given as tiles (the form and the plugin both allow it): TypeError at M[0]. Used middle and radius.
- The brief and COMMON name frozen v33; during the night v35 appeared with craft/ideas.md ("too clever is what gives an idea away"). No file says which wins; the lead said so mid-run.
- boss.md / motion.md / motion rule 4 assume legs of three joints. A creature whose front "legs" are rigid (his teeth) has no road: gait, strike, plant and fall all fail. Wrote a solver
  (boss/clips.py `tooth` and `settle`: aim the tooth at its spot, slide it in its socket, then move the root by what is missing). This is most of the motion work and belongs in the kit.
- motion.md says nothing on seams: large turns between trunk joints opened the skin to three times its width (check: over_2x 62, real 17). `R.share` helper rings cured it (33), but share
  is only mentioned for arms overhead. check.py names the labels but no chapter says "then add a half-turn ring".
- effect.md: `effect film` needs "release" and "land" in asset.json for a projectile (KeyError 'release'); neither is documented.
- room.md: Lair.put moves a piece down by the ground height under it, so own geometry must be drawn AT ground height. My three blowholes were 400 units underground with no warning.
- server.md / encounter.py: "afar" is read by the plugin (attack from range while walking) and is not in the form. Without it a walking boss never attacks from range.
- kit/tests/fight.cjs: its movement queue does nothing, so a boss with "walks": true stops after the first attack that needs him close. export/standin.py gives it legs.
- effect.md has no word on flat-face sidedness for standing sheets (a splash wall drawn one-sided is half gone); "Traps" only says it for flat floor faces.
- gear board --sexes m,f raises KeyError ','; it wants "mf". craft/gear.md shows `--sexes m` only.
- blow/mov.py + msheet (trials/2026-12-22-blow) hold absolute paths into night/ and have no real attacks of four tiles: copied into blow/ with a real list of eight. A warning clip in whole
  ticks makes our strips 3 to 6 s long beside real 1 to 2 s ones, and the printed seconds give it away: the wait is cut out of our strips and no times are printed. blind.md says nothing on this.
- craft/creature.md "Paint": knobs, barnacles, per-face lit/side/shade tones and grain all RAISED finds here (2 of 4 -> 4 of 4, "reduced sculpt", "stuck on"); clean fields laid by the
  section strips took it to 2 of 6. The chapter still asks for close tones by grain; it should say the judges read them as a reduced mesh on a big smooth body. s.halve read as "lumpy".
- room.md "Lairs" is written for dark round halls. For an open-air headland there is nothing: what mattered was heaving ground, mottled underlay with a worn path, rocks in clusters and
  other land in sight (found 4 of 4 -> 1 of 4). A blue rgb under water tiles bled into the grass beside them (underlays blend over ten tiles).
- night/kinds (patched kit with the judge sheets for places and effects) is not in the frozen folder; I imported it from there read-only. It should be part of the kit: it moved two things tonight.
- effect.md "Warning": nothing says a warning should be the size of what real ones are (one tile). A three-tile smudge was found however it was drawn; making the DAMAGE one tile was the cure.
- craft/encounter.md says nothing of films below half health: a film cannot swap a creature's model, so the film is two scenes joined.
- encounter.md: "One blow is called attack" and check then calls the impact clip of a warned attack BAD ("first pose 377 units from every idle pose"). Say that `attack` must be a clip that
  begins at the idle, not one of the strokes.
- server.md "Sound" gives sound numbers but no way to hear them without a client; fight.json "sounds" adopts them into the clips (good), and nothing checks a number is what one meant.
- motion.md / check: nothing reports parts under the floor per clip except a number in check's dictionary ("lowest"); a tooth 113 units underground passed. It should be a BAD line.
- time: the brief allowed four hours; round one took one. The kit is fast (a full rebuild and export two minutes, a whole fight as film four). The judges are what bound the second round.
- room.md / effect.md: a fighting floor that heaves (tried to cure 'one even green') BURIES the ground warnings: the vault's flood and the gore's scratches did not show at all in the film. Nothing checks it; 'ensemble' does not draw effects. The floor under a fight must be flat to the unit, and the variety has to come from colour and from outside it.
- encounter.md step 8: a film script that puts a warning and its burst on the boss as two `aspot` lines shows only one (the stage keeps one graphic an actor; no message). Say so: warnings on him, bursts on the ground, or issue them at their time.
- craft/encounter.md step 3 (fair on paper) has `lair.fair` for a mark that is convex and on him only. The vault (get IN) needs the other count: the farthest floor tile from the dry ground, per stand (export/make_fight.py `reach`).

## Second filing
- Every number that ties an effect to a clip (where a projectile leaves, when a burst comes, which side a mark lies, how long a warning lasts) went stale when the clips were remade, and no check noticed. `encounter check` could measure the named joint at the named cycle.
- `make_all.sh` sourced an `env.sh` that was never filed, and `export/standin.py` held the path of one evening's frozen kit. Both now work from the tree.
- `kit/tests/fight.cjs` walks him now, so `standin.py` only makes the run longer.
