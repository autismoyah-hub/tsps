# REPORT: N2 — Jagex boss anatomical and polygon-level topology blueprints

2026-11-29. Research sub-agent, NPC sprint track N2 (Tri-Model Iterative Review: Neon, Opus, Astra).

- Code, blueprints, data: `{ROOT}/studies/research-npc-n2-topology-blueprints/`
- Boards (native, never upscaled): `{ROOT}/render/research-npc-n2-topology-blueprints/`

**Every rule, range, station table and blueprint here is UNTESTED.** No asset built from them has been judged by the
owner. [quoted words withheld] means [quoted words withheld], not "good"; nothing here is acceptance
(AGENTS.md rule 1). All numbers are revision-239-cache-derived and PRIVATE: they stay on this machine.

## Environment

- Revision-239 cache; the game's own painter (`asset_npc.exe draw`) for every lit tile; `asset_bone.exe merged` for the
  assembled meshes.
- Pose: each boss's stand sequence, frame 0, through the W3-A / boss-motion posing code (integer port of the classic
  deformer, float64 port of the skeletal skinning), imported read only with work/data paths redirected here.
- Python 3.13.17, NumPy 2.5.5, SciPy 1.18.1, Pillow 13.0.0, OpenCV 5.1.0 (venv `{ADAPTER_DIR}`). No Blender
  was needed. No paid API, no image generation, no GPU rental; nothing left the machine.
- Nothing written outside the two N2 folders: checked by listing every file newer than `n2lib.py` in the imported
  modules' folders and `tools/` (0 files). The Ignithrax and Charybdon stage-2 files were copied, never written; their
  folders do change during this run, but only by their own builders.

## Deliverables

| file | what |
|---|---|
| `render/.../board-01-dragon-anatomy-blueprint.png` (2640x3949) | 8 dragons lit native; Vorkath skull label by label: native close-ups (profile, 3/4, face-on), labelled part maps with tooth / spike tips, crease wires, the parts table, skull/jaw stations; Vorkath regions, crease wire, body stations, hind-limb girth; all dragons' region budgets; the proportion & budget table; rules D1-D11 |
| `render/.../board-02-monstrous-titan-blueprint.png` (2640x3537) | 7 monsters lit native; region budgets; head-proud silhouettes (side, 3/4); arm girth profiles; Tekton / Yama / Kragox crease wires; dorsal ridge peaks; height stations; accent recess table; checks table; rules M1-M7 |
| `render/.../board-03-humanoid-boss-blueprint.png` (2640x3107) | 7 humanoids lit native; skin maps (1-9 skins vs Kaelith v5's 74); weapon vs face silhouettes (front, 3/4); arm girth profiles; Sol vs Kaelith v5 crease wires; Sol upper body native; height stations; checks table; rules H1-H8 |
| `render/.../board-04-blueprint-check-kit.png` (2640x2993) | how to run the kit; self-test; Ignithrax and Charybdon stage-2 checked against their blueprints; auto-segmentation agreement |
| `dragon_blueprint.json` | Ignithrax (Pitch B): rules, 40 checks (primary, real span, values for every reference), budget per region, Vorkath skull + collar dissection, head stations, 20 body stations (Vorkath and 4-dragon median), limb girth profiles, folds and loop estimates per region, neck, wings, accents |
| `monstrous_blueprint.json` | Charybdon (Pitch C): rules, 26 checks, budget, body + height stations, arm / leg girth profiles, folds, loops, accents |
| `humanoid_blueprint.json` | Valkyrion (Pitch A): rules, 27 checks, budget, height stations, limb profiles, folds, loops, accents |
| `blueprint_check.py` | the check kit (below) |
| `n2anat.py` | all measures (one code path for the references and for prototypes) |
| `n2lib.py`, `regions_n2.json`, `n2seg.py` | subjects, posing, parts, region rules; the auto region template |
| `n2_measure.py`, `n2_extract.py`, `n2_segcheck.py`, `n2_blueprints.py`, `n2_tables.py` | pipeline |
| `partmaps.py`, `headzoom.py`, `partsview.py`, `regionmaps.py` | the looking tools used to write the region rules |
| `boardparts.py`, `boardkit.py`, `board01-04.py`, `cropview.py` | boards and full-resolution inspection tiles |
| `data/measure/*.json`, `data/extract.json`, `data/tables.md`, `data/blueprint-checks.md`, `data/seg-agreement.json` | all numbers (PRIVATE) |
| `reproduce.ps1` | regeneration order |

Subjects (NPC ids checked in the census): Vorkath 8061, Galvek 8095, the Great Olm head (loc 29881: models 32523 +
32522, stand 7336, drawn through the NPC harness), the Hueycoatl head 14009, King Black Dragon 239, Adamant dragon 8030,
Rune dragon 8031; Tekton 7541, Yama 14176, Araxxor 13668, Ba-Ba 11778, Duke Sucellus 12191, the Leviathan 12214;
Sol Heredit 12821, Vardorvis 12223, Verzik P2 8372, Nex 11278, Branda 12596, Akkha 11790. Our builds: Vaelgor v3
(Clearly below), Kragox (Strong), Kaelith v5 (Clearly below).

## The answer

### Blueprint 1, winged dragons (Ignithrax)

- **Vorkath's head is 518 of 2,881 triangles (18 %) at 3.3x the body's density.** W3-A's 531 used a z cut; this count
  uses the cache's own label groups.
- **The skull is built as**:
  - one welded cranium + snout + brow block carrying the upper fang row (label 160: 215 tris, 42 % of the head);
  - a separate lower-jaw block with its own tooth row (158: 100 tris), spanning the front 65 % of the head and hinged
    under the eye;
  - a mouth-floor plate (157: 22 tris);
  - separate brow horns (147 / 149: 30 / 27) with separate horn-base blocks (146 / 148: 24 / 23), sitting 40 % from the
    back of the head and 70 % up;
  - cheek spikes (150-155) lower and further out, the sharpest parts of the head (internal crease 63-68 deg vs 32 for
    the cranium).

  Tip vertices: 8 upper and 10 lower teeth of about 0.027 H. One skin, no air slit.
- **What winged quadrupeds share** (Vorkath, KBD, Adamant, Rune; all UNTESTED as design rules):
  - The head is carried LOW and FORWARD: head centroid 0.01-0.12 H below the body centroid, reaching 0.38-0.39 L ahead
    of it, on a neck rising 3-45 deg.
  - The wings rise 0.27-0.48 Hb above the head and never cover it (0 % at front and 3/4).
  - The thighs are 0.52-0.74x the torso girth and taper to 0.52-0.71 at the shin.
  - The chest is the big end of the torso (1.18-1.48x the pelvis).
  - Median crease 37-41 deg; 15-19 % of edge length is hard (over 75 deg).
  - Wings carry 4-10 trailing-edge notches and 6-10 tips.
- **Vaelgor v3 (Clearly below) is outside on exactly those points:**
  - head lifted +0.30 H on a 73 deg neck;
  - wings 0.22 Hb *below* the head;
  - thigh 0.35x torso;
  - median crease 32 deg;
  - 3 notches and 2 tips.

  This is one post-hoc contrast, a lead, not proof.
- Galvek (wingless in this model) and the serpentine Hueycoatl head carry the head high (+0.38 / +0.31). The low-head
  rule is for winged quadrupeds only.

### Blueprint 2, monstrous titans (Charybdon)

- **The head stays proud.** In side view it breaks the body outline on 79-83 % of its silhouette (Tekton, Yama, Ba-Ba).
  The body hides 1-8 % of it at 3/4. Arms top out 0.03-0.18 Hb below the head top; only Yama's wings rise above it.
- **Pillar arms are Tekton's alone.** Its fist end is as heavy as the upper arm (taper 1.06). Yama and Ba-Ba put the
  mass in huge shoulders and taper to ~0.55 at the hand. My first draft said the opposite for Yama because its arm and
  wing bones were swapped in my rules; caught on the board and fixed (see "corrections").
- **Detail and plates.** The head carries 11-16 % of triangles at 1.1-3.3x density. There are 2-6 dorsal peaks, each
  5-16 % of H proud. Torso plates: crisp 23-37 % and hard 8-18 % of edge length.
- **No rule on recessed chest cores.** Accents are recessed in Yama (76 %) and Kragox (67 %), but not in Tekton (34 %)
  or Ba-Ba (35 %).
- **Kragox (owner: Strong) breaks M1 in side view.** Head free only 0.11, claws above the head. M1 is a tendency.

### Blueprint 3, armoured humanoids (Valkyrion)

- **One dominant skin.**
  - Real bosses have 1-9 skins, and the largest is 40-100 % of the surface.
  - Air slits are not zero in real armour (Sol 15 %, Akkha 20 %).
  - Kaelith v5: 74 skins, largest 8 %, slit 36 %.
- **Kaelith v5 sits inside most proportion spans.** It is outside on construction and on plane changes:
  - hard edges 6.7 % vs real 13-19 %;
  - arm girth jumps 2.0 vs 0.5-1.5.

  Proportion was not its problem.
- **Head, stance, arms, weapon.**
  - Head unit 0.22-0.32 Hb (Vardorvis' buried head aside).
  - Shoulder span 0.34-0.54 Hb.
  - Feet 0.21-0.32 Hb apart and staggered 0.19-0.47 Hb.
  - Weapon 0.10-0.14 Hb clear of the face from the front in Sol, Vardorvis and Branda.
  - **Akkha's shield covers 25 % of its face from the front and 52 % at 3/4**: [quoted words withheld] is not universal.

### Blueprint 4, the check kit

```
python -I -B blueprint_check.py MODEL --family dragon|monster|humanoid [--regions R.json] [--forward=-z|+z|auto] [--axes X,Z,Y] [--out DIR]
```

- **Input.** It reads OSRS `.bin`, sculptkit JSON, or a build script's raw `{v, f}` dump. It segments with:
  - a per-face region list, or
  - region rules (expressions on face centroids, or material tags).

  It then measures with the same `n2anat.measure` that built the ranges.
- **Output.**
  - `report.md`: every check's value, the real span, the primary, inside / BELOW / ABOVE with its distance in
    span-widths, and its rule;
  - `report.json`: every measure;
  - `regions.png`.
- **Self-test.** Vorkath, Tekton and Sol exported as prototype files reproduce their blueprint primaries on 40 / 40,
  26 / 26 and 27 / 27 checks (max relative difference 0.4 %).
- **Auto regions** (when no region file is given):
  - fair on winged quadrupeds (agreement 0.69-0.80);
  - not reliable on monsters (median 0.43) or humanoids (0.57).

  The kit prints a warning.

**First runs on the live stage-2 prototypes** (copies hash-identical to the builders' files at 12:21; region rules
written by me, in `work/candidates/`):

- **Ignithrax.** 22 of 40 checks outside.
  - Wings: total height 1.78x body height (real 1.06-1.37), 46 % of triangles (11-28 %), span = body length.
  - Head: 10 % of triangles (18-37 %) at Vorkath-like density.
  - Neck rises 60 deg; gape 23 deg.
  - Crisp edges 29 % (37-39 %).
  - Inside: thigh / torso, wing notches and tips, no head occlusion, one skin.

  Some of this may be the owner-approved concept; the jury should weigh it against the turnaround.
- **Charybdon.** 13 of 26 checks outside.
  - Arms 49 % of triangles; upper arm 0.27 Hb; fist end 0.32 Hb (real 0.10-0.13).
  - Head 8 % of triangles but very proud (free 0.97 side).
  - Back plates in a tight comb (spacing 0.019 L vs 0.044-0.55).
  - Hard edges 8.5 % (13-31 %); 1 spike tip.

## What I checked

- **Every board at full resolution**, in 1320-px tiles (`work/inspect/`), after each rebuild. Each number quoted in the
  board text was re-read from the data.
- **Corrections made after looking or re-checking:**
  - **Yama arm / wing subtrees were swapped** in my first region rules (the region tile showed the wings in arm colour).
    Fixed, then re-measured and regenerated; rules M1 and M2 rewritten to the new evidence.
  - **H normalisation was inflated by wings and weapons:** Ignithrax's fore-limb looked thin only because its wings
    double H. Added the body height Hb (form without wings, weapons, capes) and moved every size check to Hb.
  - **Gape.** The first PCA measure gave Vorkath 4 deg; by eye the mouth is open. Replaced it with a hinge-angle
    estimate (12.7 deg). By eye on the close-up it is ~15-19 deg, so the measure reads a little low; reported as an
    estimate.
  - **Teeth.** The tip detector at 2.5 % H missed small teeth; head tips now use 0.8 % H.
  - **Board text corrections:**
    - jaw hinge ([quoted words withheld] was wrong: it is under the eye);
    - [quoted words withheld] on the metal dragons (unsupported: only [quoted words withheld]);
    - the widest skull station (cheek spikes, not horn bases);
    - shoulder span (0.34-0.54 once Vardorvis is set aside);
    - Yama's wing height (+0.13, not +0.11).
  - **Range set.** The monster range set was narrowed to Tekton, Yama, Araxxor and Ba-Ba. Duke Sucellus and the
    Leviathan (face-as-body) had stretched every span.
- **Region rules.** Written by looking at labelled part maps (`work/partmaps/`) and checked on region sheets
  (`work/regionmaps/`). Araxxor's head reuses the earlier anatomy study's rule; after the fix it gives 10 % of
  triangles, as that study found.

## What I did not check, departures, limits

- **No owner verdict on anything.** The rules are post-hoc and come from 4-6 references per family. Ours are one
  graded build each.
- **Wireframes are this track's orthographic rasteriser**, with crease colouring by dihedral angle, not Blender
  wireframes. Blender was not needed. Lit tiles are the game's painter.
- **"Loop counts" are estimates:** vertex rings clustered along each region's main axis. Classic models carry no edge
  loops to count; treat them as station counts, not topology.
- **Vorkath's right forelimb** is not a separate leg in the model; the folded right wing (labels 26-51) reaches the
  ground there. Its foreleg metrics are one side only.
- **Olm** is a loc. It was posed with its object stand sequence through the NPC harness, and the static close-ups are
  lit on posed normals.
- **Not measured:**
  - Hueycoatl's body segments (separate NPCs: only the head NPC was used);
  - KBD's three heads, which count as one "skull" (its skull charts are left out);
  - [quoted words withheld] as bones (wing tips are counted as tip vertices instead);
  - the jagged membrane edge as anything more than outline notches deeper than 2 % H.
- **Accents** use cache colours, so they cannot be run on grey prototypes.
- **Brief items answered by measure rather than by the brief's premise:**
  - [quoted words withheld] holds for Tekton only;
  - [quoted words withheld] fails for Akkha;
  - [quoted words withheld] fails for our Strong Kragox in side view.

## Worse than the reference, said plainly

- **The blueprints describe construction, not design quality.** Kaelith v5 is inside most proportion spans and was
  still Clearly below. A builder can hit every span and still make an ugly boss.
- **Both live prototypes are far outside the dragon / monster spans on their signature features:** Ignithrax's wings,
  Charybdon's arms. Whether that is a fault or the approved concept is for the owner and the jury, not this kit.

## Suggested questions for the jury, then the owner

1. Board 01, D5 / D6:
   - Ask: should Ignithrax keep its head low and forward under wings that rise above it (every real winged quadruped),
     or is the approved concept's high head and giant wing deliberate?
   - Prediction: the owner prefers the Vorkath carriage if shown side by side.
2. Board 03, H1 / H7:
   - Ask: is [quoted words withheld] the construction fix for Valkyrion?
   - Prediction: yes.
3. Board 02, M2:
   - Ask: should Charybdon's four arms be Tekton pillars (current build) or Yama / Ba-Ba shoulder-heavy?
   - Prediction: pillars, with the fist mass reduced toward Tekton's.
