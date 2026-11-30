# STAGED-WORKFLOW: four Teacher checkpoints for every original boss and piece of equipment

Status 2026-11-28, UNTESTED (no asset has yet been made this way; FINDINGS 109 mandates it). Replaces "one 12 to 18
round authoring run from brief straight to a sitting". Folder: `{ROOT}/studies/research-jagex-craft/`.
`P` = `{PYTHON} -I`. Evidence for the rules: `JAGEX-CRAFT.md` (sections in brackets).

## Why

Sitting 2026-11-30-f: the Unsetting went from an abstract pitch to two finished, rigged, textured bosses before anyone
looked at a grey shape in a real scene ("Clearly below", wrong archetype); the Astrolabe Pack's boxy primitive form went
to the owner with textures already on ([quoted words withheld]; ground [quoted words withheld]). Both faults were
visible at the grey-mesh stage. The cheapest place to catch form is before paint; the cheapest place to catch the
archetype is before Blender.

## How a stage works (the mechanics)

- Each stage is a SEPARATE author run (`delegate_task` or a continued thread). The author ends the run by writing
  `builds/NAME/STAGE-n.md` (what was made, the pictures, the author's own answers to the stage's questions, and what the
  author thinks is weakest) and STOPS. It does not start the next stage.
- The Teacher looks at the pictures (at 100%, beside the references), answers the stage's checklist in
  `builds/NAME/STAGE-n-TEACHER.md`, and writes one verdict: **GO** (next stage may start), **RETURN** (numbered changes;
  the same stage again) or **DROP** (the idea does not work; say why). A RETURN names what must change, not how.
- Round limits: Stage 1 at most 2 returns, Stage 2 at most 3, Stage 3 at most 2, Stage 4 at most 1. Past the limit the
  Teacher decides DROP or a re-brief; no silent extra rounds.
- Nothing from a later stage is allowed early: no paint in Stage 2, no rig or motion before Stage 3 is GO, no sitting
  page before Stage 4 is GO.
- The Teacher records every verdict as one line in FINDINGS with the stage and the picture path.

## Stage 1: Reference & Concept Pack (before Blender opens)

Author delivers (`STAGE-1.md` + `render/NAME-stage1/`):
1. The body plan, named against a PROVEN real archetype of the same function (FINDINGS 109: a raids/endgame boss body
   plan the owner accepted, e.g. Branda's biped with a prop; for equipment, the real slot pieces). Abstract or novel
   body plans need the Teacher's explicit yes here.
2. Real cache renders of 3 references at 3x and in scene: `inscene_boss.py` with the references (bosses) or
   `equip_board.py` with two real items standing in for ours (equipment).
3. Targets written as numbers and words: height in tiles beside the player (from the in-scene board), the three named
   silhouette features and where it tapers (JAGEX-CRAFT F1 to F3), the focus (F4), the palette plan as
   base / body / ONE accent with L* and share targets inside the real band (P1 to P4), polygon budget from the references.
4. A paper silhouette: a black 2D shape at game size (drawn in any tool from the references, NOT traced).

Teacher checks: Is the archetype proven, and is it the right one for the fight? Can I name the three silhouette features
and the focus? Is the palette plan a dark base with one small accent (not all-saturated, not all-grey)? Would this
stand beside the references in `inscene-boss-proof.png` without looking like a different game?

Commands:
```
P studies/research-jagex-craft/inscene_boss.py render/NAME-stage1/scene npc:REF1 npc:REF2 npc:REF3 --board render/NAME-stage1/refs-in-scene.png
P studies/research-jagex-craft/equip_board.py render/NAME-stage1/refs.png --slot SLOT --ours item:REF0 --refs item:REF1 item:REF2 --ground-ours GROUND.bin --ground-refs ID ID
```

## Stage 2: Unpainted Grey-Mesh Gate (before any paint, texture, rig or motion)

Author delivers: the mesh exported GREY (every face one mid-grey HSL, e.g. 0/0/64, no texture, no alpha), a
`grey.json` NPC definition (or a grey worn/ground model), and:
- `grey_gate.py` sheet: ours grey at 3x (front 3/4, side, rear 3/4) beside the references, and the black silhouettes at
  1x (`render/NAME-stage2/grey-gate.png`);
- the in-scene scale check with the grey mesh: `inscene_boss.py ... submission:grey.json npc:REF` (bosses) or
  `equip_board.py --ours model:GREY.bin@SLOT` (equipment; its ground row with the grey ground model);
- for equipment: `form_study.py`'s `numbers()` on the worn and ground models (axis-aligned and flat-top area).

Teacher REJECTS (RETURN) when any of these is seen, whatever the numbers say:
- a box, slab or plain cylinder left as a primitive; bevelled boxes in place of decided planes (F5);
- a silhouette without taper or with no daylight between limbs and body; no long diagonal; mirror symmetry (F1 to F3);
- a focus that is not the most carved form (F4); features that would exist only as paint (GAP.md question 1);
- a ground item that is a dropped box rather than a settled object; a worn back piece upright and standing clear of
  the body (F6, F7); for equipment, axis-aligned or flat-top area above about 0.15 (real back pieces 0.01 to 0.14);
- the wrong size beside the player in the real arena.
Also run the existing form checker where it applies: `P studies/research-gap/gapcheck.py grey.json` (concave band).

Commands:
```
P studies/research-jagex-craft/grey_gate.py render/NAME-stage2/grey-gate.png builds/NAME/grey.json REF1 REF2 REF3
P studies/research-jagex-craft/inscene_boss.py render/NAME-stage2/scene submission:builds/NAME/grey.json=OURS-grey npc:REF1 --board render/NAME-stage2/scene.png
```

## Stage 3: Material / Paint / Texture Gate (before rigging and final motion)

Author delivers: the painted (and, for HD-technique equipment, textured) model; the paint plan as regions named by part
or material; the textured-vs-HSL control on the same mesh where textures are used; and:
- the 3x and faithful 1x views (`equip_board.py` sections A to C for equipment; `inscene_boss.py` for bosses);
- the palette numbers of `palette_study.py`'s `measures()` on its own 3x pictures beside the real band in
  JAGEX-CRAFT 1.2 (base cluster L*, chroma median and p95, vivid share): a value outside the band is a question the
  author must answer in words, not an automatic fail.

Teacher checks: dark base, one body hue, ONE small strong accent at the focus (P1 to P4); every accent at least 3 x 3
native pixels and value-separated at 1x (P5); paint follows form (GAP question 2); no patchwork of near-equal tones;
textures help at 1x (the owner's [quoted words withheld] applies to HD-technique equipment only); the piece still reads
in the real arena / on the figure beside the real references.

## Stage 4: In-Scene & Motion Final Gate (before a sitting is built)

Author delivers: the finished, rigged asset; and
- the full `inscene_boss.py` board (bosses: the asset beside 2 real bosses in one real plane-0 arena, faithful 1x and
  3x, `verify_inscene.py` passing) or the full `equip_board.py` board (equipment: close-ups, faithful 2x, 1x strip,
  ground row; `verify_equip.py` passing);
- lossless animated WebP motion (`quality.save_motion`, PRESETS.md), every sequence, 1x and 2x or 3x;
- every checker the asset's brief names, with its output pasted.

Teacher checks: the Stage 2 and 3 answers still hold in motion (no gap, tear or show-through); the board is the one
the owner will see (clear, at 100%, labelled, real and ours in the same scene); the Teacher's own prediction for each
sitting question is written BEFORE the sitting (FINDINGS 109: predictions matched 2 of 9; keep the record).

---

## Brief additions (copy-paste; UNTESTED)

### For `author-pack/BRIEF-original-creature.md` (add as a new top section; it overrides anything it contradicts)

```markdown
# Additions of 2026-11-28 (research-jagex-craft, FINDINGS 109): STAGED WORK WITH TEACHER CHECKPOINTS (UNTESTED)

You will NOT make the whole creature in one run. Work in four stages; end each stage by writing
`builds/NAME/STAGE-n.md` and STOP. The Teacher answers GO, RETURN or DROP in `STAGE-n-TEACHER.md`; start the next
stage only after GO. Method: `{ROOT}/studies/research-jagex-craft/STAGED-WORKFLOW.md`; evidence:
`JAGEX-CRAFT.md` in the same folder.

Stage 1 (no Blender): name the proven real body plan you build on (a biped with a prop, like Branda, unless the Teacher
has said otherwise); render your three references in a real arena with `inscene_boss.py`; write your targets: height in
tiles beside the player, the narrow end and the wide end of the silhouette, three silhouette features, one long diagonal,
the focus, and a palette plan as dark base / body hue / ONE accent.

Stage 2 (grey only): export every face one mid-grey, no paint. Deliver `grey_gate.py` and `inscene_boss.py` boards
(commands in STAGED-WORKFLOW.md). The Teacher returns the stage for: bevelled boxes or primitives left as primitives;
no taper; no daylight between limbs and body; mirror symmetry; a focus that is not the most carved form; the wrong size
beside the player.

Stage 3 (paint): value first. The largest paint group is dark (L* about 5 to 15 on the lit 3x render), one body hue a
step lighter, ONE accent family on 2 to 15% of the drawn pixels, strong (C* >= 40), at the focus. Do not saturate the
whole body (median chroma about 4 to 28) and do not leave it all mid-grey. Every accent is at least 3 x 3 pixels at 1x.

Stage 4 (rig, motion, final boards): `inscene_boss.py` + `verify_inscene.py`, lossless WebP motion, every checker.
```

### For `author-pack/BRIEF-original-armour.md` (add as a new top section; also for back pieces, packs and capes with volume)

```markdown
# Additions of 2026-11-28 (research-jagex-craft, FINDINGS 109): STAGED WORK WITH TEACHER CHECKPOINTS (UNTESTED)

Work in four stages; end each with `builds/NAME/STAGE-n.md` and STOP until the Teacher writes GO
(`STAGED-WORKFLOW.md`, `JAGEX-CRAFT.md` in `{ROOT}/studies/research-jagex-craft/`).
Every review picture comes from `equip_board.py` (close-ups at 3x and faithful 2x, a spaced 1x strip, the ground row
beside two real ground items), never a grid of whole figures.

Stage 1: two real best-in-class pieces of your slot on the board (as `--refs`), their ground items (`--ground-refs`),
and your targets: silhouette taper, the one asymmetric feature, the focus, at most two hue families plus metal.

Stage 2 (grey only): worn AND ground models exported grey. The Teacher returns the stage for any box, slab or straight
cylinder left as a primitive: lids bulge or sag, edges are uneven, tubes bend or taper, straps wrap and press into the
form. Under about 0.15 of the surface square to the model's own axes and under about 0.15 facing straight up
(`form_study.py` numbers(); the diving apparatus and Ava's devices: 0.01 to 0.14). A back piece leans with the back and
sits close to it, no strap standing clear of the shirt. The GROUND model is the object dropped and settled: slumped
under its weight, straps and hoses fallen across it, a rounded underside, no straight edge longer than a third of its
length. Turning a box on the tile is not staging.

Stage 3 (paint and textures): median chroma under about 13 (real endgame gear 2 to 13), at most two hue families plus
metal neutrals, ONE accent at the focus. HD 242 textures are welcome on equipment (owner: [quoted words withheld]);
show the textured-vs-HSL control.

Stage 4: the full `equip_board.py` board + `verify_equip.py`, lossless WebP motion, every checker.
```
