# R3 report — Endgame armour & fashionscape structural teardown

Heavy Research Track R3, 2026-11-28. Research only. **Nothing here is accepted; every rule, builder and the proof
helm are UNTESTED** until the owner judges them. Private cache-derived material stays in this folder and in
`render/research-r3-armour-anatomy/` (not committed, not uploaded).

## Deliverables

| file | what |
|---|---|
| `ARMOUR-ANATOMY-V2.md` | the anatomy guide: helms (H1–H7), back gear, body/legs, kit notes — all UNTESTED |
| `armour_kit.py` | Blender 5.2 layered-armour builders (shell rings, flange, trim band, conformed bevelled plate, profile fin, hexagon blade, conformed strap, mirror, checks) |
| `kit_selftest.py` → `data/kit-selftest.json` | 9/9 geometry self-tests PASS in Blender 5.2.2 |
| `proof_helm.py` → `proof/` | Eclipse Warhelm **Layered Research Proof v3** (`proof-worn.bin` labelled, `proof-ground.bin`, `.blend`, `SHA256.txt`; rebuild is byte-identical) |
| `proof-v2a/b/c-internal/` | rejected internal iterations, kept as evidence (v2c = stacked plates, fit 0/9) |
| `extract.py`, `anatomy.py`, `silhouette.py`, `parts.py`, `tables.py` | measurement pipeline → `data/*.json`, `data/tables.md` |
| `bl_render.py`, `boards.py`, `preview.py` | Blender dissection renderer, board compositor, quick client preview |
| `render/research-r3-armour-anatomy/board-01-helm-layers.png` | 8 helms × (client 3/4, Blender front/side/rear-3/4 planes+wire, sagittal cut, horizontal cuts, front depth map, plate map, numbers) + crest/horn root close-ups + chathead/icon |
| `.../board-02-quiver-and-body-layers.png` | Dizana / Ava / Infernal / Masori assembler vs Quiver v4; Torva / Justiciar / Oathplate body+legs vs Meridian v5 |
| `.../board-03-layered-helm-proof.png` | Warhelm (Rework) / Proof v3 (UNTESTED) / Torva 26382 / Justiciar 22326 at 3× close-up, 1× + same-pixels 3×, wireframe, planes, plate map, sections, ground drop |

Versions: Blender 5.2.2 LTS; Python 3.13.17 (venv), numpy 2.5.5, scipy 1.18.1, Pillow 13.0.0. Client pictures:
`research-jagex-craft/craft_pose.exe` (actor draw) and `live_ground.exe` via `equip_board.py`, read-only.

## Findings (short; detail and numbers in ARMOUR-ANATOMY-V2.md and data/tables.md)

1. **No single number separates good from bad helms** (data/tables.md). Confirmed again; the differences are in how
   the design is organised, seen in the dissections.
2. **Why the Warhelm looks like a thin painted eggshell** (structural autopsy):
   - *Egg volume*: it follows the skull and pinches to the chin (w170/w182 0.76; Torva 1.13, Justiciar 0.92) and
     closes its depth early at the crown (d194/dmax 0.62; Justiciar 0.99, Torva 0.84).
   - *Small facets, no dominant planes*: mean near-planar facet 18.6 u², top-5 facets 11 % of the surface (Torva 23.5 u²
     / 19 %, Justiciar 24.6 / 20 %, Masori 26.8 / 20 %); horizontal cuts: 40 short segments vs Torva's 22 long ones.
   - *Face = proud mask outlined in strips*: its T + gold frame stand 2 u in front of the shell (visor "recess"
     −2.0 u) and the gold is thin saturated strips round a 70 u² black area (Torva 132 u², flush, framed by a light plate).
   - *Horns as sticks*: root 3.2 × 5.8 u where they cross y197 (Masori wings 16 × 23, Neitiznot 11 × 20.5, Justiciar's
     crown is the wall itself); Torva's fins are triangles planted along the wall below the crown.
   - *25 colours* vs Torva 10 / Justiciar 9.
   - *Complete item*: chathead with a detached gold sliver and spikes; icon with three competing ideas.
3. **Two brief premises are contradicted by the cache** (reported, not hidden):
   - Real visors are *not* deep cavities: Torva +0.21 u, Justiciar −0.11 u (flush, L=0 paint); the deepest cavity
     measured is Umbral C (+7.8 u), which failed. Brows step only 0.9–1.8 u on the good helms.
   - Dizana's sun emblem is *painted flush*, not embossed.
4. **Layering must fit inside the ~2 u envelope**: stacking plates on a full shell (proof v2) failed `fit.py` 9/9
   core lines and looked like a bin. This matches the earlier PLAYER-GEAR [quoted words withheld] failure.
5. **Quiver v4 vs Dizana**: v4's emblem panel is 1.5× wider and wraps the barrel with no dark border; one welded
   508-tri mesh with solid oversized arrow heads vs Dizana's slim barrel + 16 flat 8-tri cards; 46 ramp colours vs
   20 flat part tones; 26 % hard folds vs Dizana's mostly smooth barrel (74 % soft).
6. **Body/legs**: real bodies are a torso shell + separate pauldron and arm shells (Justiciar pauldrons y142–172,
   to x ±41; shoulder 81 u vs waist 67–68 u); Oathplate adds a separate flat chest emblem plate; Justiciar legs
   add a separate tasset bell (y55–114); knee fronts stand 7–8 u ahead of the shin.

## The proof (board 03) — what I made, checked, and think is wrong

Built only from `armour_kit.py` (`proof_helm.py`): a chamfered-box shell pulled inside the hidden head, a black T
inlay, one light-steel frame (overlapping bars of one tone), a 3 u gold brow chevron over a 2 u frame (a 1 u step
over the eye slot), orange eye glows, cheek guards on the side walls, a flared gold collar lip, a side-broad crest
wedge and hexagon-section horns in gold boss plates. 522 tris, 11 colours, priority 6, 0 textures, labelled
with `label_armour.py --template 26382`.

Checked: kit self-tests 9/9; rebuild byte-identical (SHA256 in `proof/SHA256.txt`); `fit.py` 6 of 9 core lines
pass (`data/proof-fit.txt`); rendered in the client at 3×, 1× and on the ground beside Torva and Justiciar, and
looked at by me (not the owner).

**Better than the Warhelm (my inspection):** straight-walled volume with full crown depth (no egg pinch); the face
reads as ONE figure — light frame round a black T with eye glows — on the ground and at 3×; the layers are real and
visible in the sagittal cut and plate map; size is back in the real band (30 × 46 × 31 u; Torva 30 × 41 × 31);
horns grow out of boss plates instead of being stuck into a dome.

**Still clearly short of Torva / Justiciar:**
- The top half is a tall plain dark box — big blank side and back walls with no plane breaks; Torva's walls carry
  cheek wings, temple fins and a central fin that break the dark mass.
- Horns and crest still read as thin vertical sticks from the front.
- The frame made of overlapping bars looks blocky and noisy at 3× (bar joins, dark bevel walls); Torva's frame is one
  sculpted plate with a few big planes. The gold brow reads as a strip.
- Plates are crisp in Blender but soft in the client (smooth shading across the bevels).
- The face is now slightly narrow (20 u at y182 vs 24 on Torva/Justiciar), so the T reads cramped at 1×.
- 522 tris (real 214–402). `fit.py` still FAILS stand-off median 3.1 u (0.3–2.3), cheeks 3.3 (−1.1–2.1), crown 4.3 (0.2–3.0).

**Not done / not checked:** no Hero Concept stage (this is a structural proof, not an asset — a departure from the
staged method, deliberate for a research proof); no female model, chathead, icon or animation; no paint recipe pass
(`osrs_paint.py`); `armourcheck.py` not run (by the brief: no metric bounds); the owner has not seen it.

## Departures from the written method
- Research proof built without the Stage 1 Hero Concept and without the staged Teacher gates (it is not an asset).
- New measurements (`anatomy.py` etc.) are descriptive only; no thresholds were added to any checker.
- Earlier tooling (`research-armour-craft/armlib.py`, `research-jagex-craft/equip_board.py`, `research-fit/fit.py`,
  `tools/blender_export.py`, `tools/label_armour.py`) was imported or run read-only; nothing outside the two R3
  folders was edited.

## Suggested next step (for the Teacher to decide)
Show board 03 to the owner as an explicitly UNTESTED structural proof, asking only "is the volume/face organisation
closer to Torva than the Warhelm?" Before any rebuild, a Hero Concept should fix the wall plane-breaks and a broad,
triangular crest/horn silhouette — the two things the proof shows layering alone does not solve.
