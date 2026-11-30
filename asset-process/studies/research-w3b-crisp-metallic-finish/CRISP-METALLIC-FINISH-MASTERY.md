# Crisp metallic finish: why our armour reads matte, and what to change

Research track W3-B, 2026-11-29. Triggered by Sitting `2026-11-30-l`, where the owner graded Obsidian Eclipse Plate **Close** ([quoted words withheld]), its fashionscape pitch **No** ([quoted words withheld]), the Eclipse Claymore **Usable** ([quoted words withheld]) and the Eclipse Aegis **Usable** ([quoted words withheld]).

**Every rule below is UNTESTED.** No asset built from it has been shown to the owner. The numbers describe real Jagex models and our own models as the revision-239 client draws them. They are not pass marks.

Boards: `{ROOT}/render/research-w3b-crisp-metallic-finish/`

- `board-01-matte-vs-metallic-autopsy.png`: lit, clay and albedo passes plus a thin-line map for ours and nine real sets, with eight measured charts.
- `board-02-controlled-antimatte-ablation.png`: one variable per column (A, B, B2, B3, C, D) beside Torva, Oathplate and Justiciar.
- `board-03-weapon-shield-defect-and-finish.png`: the Claymore junction at 496 px in lit, clay, intersection, wireframe and fixed views, and the Aegis beside Elidinis' ward (f) and Dragonfire ward.

## How the client makes "crisp" on worn gear

The renderer's code settles most of the question.

1. **A worn player model is always combined, and the combine welds.** `player_model.rs` calls `Model::combine` on every equipped part. `model_merge.rs` gives every equal integer coordinate one vertex index, across parts and within a part. Lighting (`model_light.rs`) accumulates vertex normals by index, so a same-position split vertex cannot survive onto a player. Measured: variant B splits every edge of 35° or more and adds 1,157 vertices, yet its worn render differs from the shipped set by **0 pixels**. Drawn through the single-part NPC path, which does not combine, the same files differ by 24,340 px and look crisply faceted (board 02). This replicates R2's finding in `HEAVY-RESEARCH-SYNTHESIS.md` and the method's rule 2.
2. **Real endgame sets do not use split or flat normals either.** Torva, Oathplate, Justiciar, Inquisitor, Masori (f), Bandos and Crystal store **0** split vertices. They use 0–1.6% flat faces and shade only 0–4.2% of their sharp-edge length as hard. Their Gouraud [quoted words withheld] (30–41°) matches ours (31°).
3. **What they have instead is narrow strips at the breaks.** Faces at most 3 units across beside a break of 30° or more cover 0.069–0.142 of their area. Ours cover 0.031, the lowest of any plate set; only the cloth robes, Virtus and Ancestral, are as low. A narrow strip confines the welded normal-averaging to a band 1–3 units wide, so a plate break reads as a line, not a soft pillow. The clay pass shows it: thin bright lines made by geometry alone cover 0.048–0.083 of the real plate sets and 0.036 of ours, below every one.
4. **They also have crevices.** Concave breaks of 35° or more make up 0.048–0.108 of edge length on the real sets and 0.033–0.036 on ours, again the lowest. A crevice holds a dark line beside each glint.

## Why ours reads "inconsistent"

5. **Our paint copies the sun.** Within the main field, painted lightness correlates **+0.35–0.37** with the client sun's Lambert term. Torva, Oathplate and Justiciar sit at 0.06–0.13, and the plate-set maximum is Masori at 0.28. Every plate carries a per-face ramp (the [quoted words withheld]) baked for one light direction. From the front it fights the real light; from the rear it is wrong, and the plate breaks into patches (board 02, rear row).
6. **Half the armour is painted too dark to light.** Lighting multiplies the painted L, so at L ≤ 12 the whole light range moves the shown value by only a few steps. Ours has **43–47%** of its area there; the real sets have 0–37% and Torva 19%. The figure becomes black blocks with a few slate plates.
7. **Face-to-face noise is not the fault.** Small same-hue steps on one plane cover 0.047–0.052 of ours, against 0.025–0.088 on the real sets (Torva 0.080). Isolated off-colour faces are 0.3%, inside the real band. The inconsistency is structural (items 5 and 6), not speckle.
8. **Overall range is not the fault either.** Our lit p95−p10 luma is 71, inside the real band of 65–121 (Oathplate 66, Inquisitor 65). Two differences remain. Our shadows lose saturation (0.15, lowest of all) where every real set's shadows are *more* saturated than its lights (Torva 0.11 → 0.35, Justiciar 0.22 → 0.44). And ours lacks bright thin lines: lit glint-line share is 0.081 against 0.120–0.174 for Torva, Oathplate and Bandos.
9. **Headers do not apply.** Worn models carry no ambient or contrast; the player light is fixed at 64/850 with the sun at (−30, −50, −30). An item's ambient/contrast (Torva legs 30/100, Oathplate helm 10/75) lights only its ground drop and icon.
10. **Shallower dihedrals are a minor factor.** Our median dihedral is 17.5° against 18–30° on the real sets, and our share of edges of 35° or more is 0.29 against 0.27–0.41. Convex sharp edges match the real band. The deficit is in strips and crevices, not in plate angles.

## What moved the needle (board 02, single variables)

| Variant | Change | Effect on the player | Verdict on the data |
|---|---|---|---|
| B | split normals at ≥ 35° | 0 px | No use on worn gear |
| B3 | flat shading on faces touching ≥ 35° edges (74% of faces) | faceted, concept-like planes; clay glint 0.036 → 0.065 | Works, but far outside Jagex armour practice (0–1.6% flat). Kragox uses 10.7%, Colossal blade 29% |
| B2 | 1.5 u Blender bevel on plate borders and convex folds ≥ 40° | clay glint 0.036 → 0.065; strip area 0.030 → 0.105 (into the real band) | The right mechanism; on its own the dark baked paint still reads matte |
| C | role paint only: one field per plate, lit under-layer, no baked ramp | dark-dead 0.43 → 0.17; median luma 39 → 48; rear matches front | Fixes the inconsistency but has *fewer* glints (0.078): coherent paint alone reads flatter |
| D | B2 + C, strips painted by what they separate (plate edge → gold, plate seam or fold → steel, helm blades → gold) | lit glint 0.081 → 0.222; edge share 0.053 → 0.143 | The only column that reaches the real sets' material league, but it **overshoots** them (glint maximum 0.174, edge maximum 0.108) at 2.3× the faces |

## Rules to try (UNTESTED; build one asset, show the owner)

1. **Do not split vertices on worn gear.** It cannot reach the screen. Splits do survive on single-part NPCs and ground drops, but a drop should look like the worn item, so prefer rule 2 there too.
2. **Make every plate break a line.** Author a ridge or support loop at the break, a narrow strip about 1.5–3 u wide, and one at each plate border. Aim for the real band: bevel-strip area share 0.07–0.14, clay glint 0.05–0.08. Prefer loops authored in the cage (W1-C: ridge loops ≥ 2.5 u, Workflow B) to an automated Blender bevel. B2 and D used the automated bevel here, which departs from the method (rule 2 says [quoted words withheld]). Face count must stay near the real sets' 800–2,000 for helm, body and legs.
3. **Paint by role, never by facing.** Use one value per plate field: plate, minor plate, under-layer, crevice, rim, gold. Target painted-light correlation ≤ 0.15 (Torva 0.06), and check the rear three-quarter view, where a baked ramp shows.
4. **Give the light room.** Keep painted L ≤ 12 to at most about 20–35% of the area, and only for real crevices and voids. The obsidian under-layer at L 14 and the plate field at L 22–30 still read black-blue at game scale.
5. **Paint the strips.** A plate's outer edge gets the concept's gold edging; a plate-to-plate seam or fold gets a steel glint (hue 40, s 1, L 46–52). Aim for lit glint-line share 0.10–0.17 and edge share at or below 0.11. Torva's light trim outlining every plate is the model.
6. **Add crevices.** Bring concave breaks of 35° or more to at least 0.05 of edge length. Undercut plate overlaps so a dark line sits beside each glint.
7. **No interpenetrating shells at the same priority.** A priority-10 model is depth-sorted by face centre with no depth buffer. Shells that pass through each other tear. Seat parts on shared edges or union them. Check with `crisp_finish_audit.py --intersections`: real weapons score 0.
8. **Shields need relief and value, not only paint.** Dragonfire's relief depth is 0.43 of its width and its steel highlights reach L 76–101. Elidinis' ward (f) puts 72% of its area in saturated, translucent (alpha 100–130) energy. The Aegis has relief 0.25, a top value of L 56 and 2% translucency. Raise the rim, recess the field and make the boss proud before repainting. A translucent core over a dark recess reads *darker* (measured; board 03).

## Using the audit tool

```
python -I crisp_finish_audit.py --bin male-helm.bin@head+hair+jaw --bin male-platebody.bin@body+arms \
    --bin male-platelegs.bin@legs --label [quoted words withheld]
python -I crisp_finish_audit.py --bin ground-claymore.bin --ground --intersections
```

It prints the four groups the brief asks for, each placed in the band of the seven real plate sets:

1. **Crease:** split and flat coverage, and bevel strips.
2. **Range:** lit luma p05–p99, p95−p10, saturation and hue in lit vs shadow.
3. **Noise:** per-plate L s.d., coplanar small steps, speckle, painted-light correlation, field coherence and dark-dead area.
4. **Bevel:** lit and clay glint lines, seam lines, edge share, and convex and concave breaks.

It lists any measure that falls on the matte side of every real set. Weapons are compared against armour-set bands, so read their flags with care.
