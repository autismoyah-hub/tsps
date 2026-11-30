# PREREG: research-armour-craft, helm measures fixed before measuring

Written 2026-11-28 before any number of this study was computed on any helm. Read before writing: HELM2.md, HELM3.md
(and its PREREG), PLAYER-GEAR.md, ITEMS.md, PAINT-STUDY.md. Nothing below may change after the computation; anything
added later is reported as POST-HOC and cannot count.

## Why these measures

HELM2 (713 measures) found one clean family (hard-fold share, > 45 degrees); Umbral C was built inside it and still
failed. HELM3 pre-registered 17 measures of the owner's words; 0 survived. HELM3's by-eye notes on C named things no
measure had looked at: an UNPAIRED, unrooted crest; a face with NO lit frame round the dark; a patchwork of small
planes; thin unrecessed eye slits. HELM3 asked that a future study pre-register face-construction measures. These are
those, plus three craft numbers the brief asks for that neither study tested (concave folds, paint change inside flat
areas, cavity darkening of the metal).

**Honest limit, written now:** the pairing and framing ideas came from looking at C. Testing them on C is therefore
not independent evidence; a pass here only says the idea is measurable and consistent with the verdicts, and the real
test is the next helm the owner judges.

## Groups (same as HELM3, so results are comparable)

- ACCEPTED (6): Torva 26382, Oathplate 30750, Justiciar faceguard 22326, Neitiznot faceguard 24271, Serpentine 12931,
  Meridian helm v5 (astra).
- REJECTED (8): Umbral A, B, C; Meridian v4-a, v4-b, v4-c; v3-a; v2-a.
- Unjudged real helms (Inquisitor 24419, Masori (f) 27235, Virtus 26241, Ancestral hat 21018, Armadyl 11826) are
  printed for reference and used for the descriptive bands, never for the test.

## Common definitions

- Worn male mesh, bind pose, y up (`craftgeo.from_cache` winding, outward normals). Shell = drawn opaque faces that
  are not the wearer (`fitlib.wearer_face`). Bare head = hair + jaw kits; head centre (0, 182, -8).
- Raster: orthographic, 4 pixels per unit, nearest face wins. Front = seen from -z; side = seen from +x.
- Lit = painted lightness at or above the shell's area-weighted median lightness. Dark = painted lightness <= 12.
- Face zone (front): |x| <= 10, height 168..192. Void = dark shell pixels in the face zone, components of at least 1
  square unit.
- Protrusion = shell face whose centroid lies more than max(3.5, median stand-off + 3) units outside the bare head
  along the ray from the head centre. Protrusion components = protrusion faces joined by shared welded vertices.

## The measures and predicted direction (ACC vs REJ)

| # | id | definition | ACC predicted |
|---|---|---|---|
| N1 | `sig_paired` | share of protrusion area in components that are mirror-paired (another component whose mirrored centroid is within 2.5 units and area within x0.6..x1.67) or self-symmetric (the component's own mirrored samples lie within 1.0 unit of it on average, relative to its width under 0.15). Helms with no protrusion score 1 | higher |
| N2 | `visor_framed` | share of void boundary pixels (4-neighbour outside the void) that are lit helm pixels | higher |
| N3 | `visor_recess` | median depth of void pixels minus median depth of the lit ring 1.5 units around the void (units; + = the dark lies behind its frame) | higher |
| N4 | `visor_rim_contrast` | median painted L of the ring minus median painted L of the void | higher |
| N5 | `void_straight` | share of the largest void's outline (cv2 contour, polygon approximation at 0.5 unit) in straight segments at least 2 units long | higher |
| N6 | `fold_concave` | share of shell two-face edge length with signed dihedral <= -30 degrees (concave creases) | higher |
| N7 | `flat_paint_change` | `osrs_paint.diagnose` flat_change_share on the shell (paint change inside areas folding < 8 degrees, same material family) | higher |
| N8 | `cavity_dL` | on the shell's largest material family: area-weighted mean L of the most open quartile of faces minus the least open quartile (`craftgeo.cavity`, 48 rays) | higher |
| N9 | `plate_big_share` | plates = shell faces joined across welded edges folded < 20 degrees; share of shell area in plates each holding at least 4 % of the shell area | higher |

## Test (identical to HELM3's)

Direction must match; leave-one-out single-cut classifier on the 14 helms must get at least 12 of 14 AND call Umbral
C rejected. Exact chance by enumerating all 3003 labellings. With 9 measures, the chance expectation of a survivor is
about 9/17 of HELM3's 0.08, i.e. about 0.04.

Everything else in this study (envelope, crest ratios and widths, fold bands, polygon budgets, paint ramps, armour
pieces, female/ground/chathead/icon) is DESCRIPTIVE: bands of real items, no test against verdicts.

## Amendments made before the 14-helm test was run

- **A1 (2026-11-28, before any group statistic).** The shell rule `fitlib.wearer_face` treats colour 0 (h0 s0 l0) as
  the wearer's eye black and drops it. Rendering the front lightness map of the references showed that Torva's black T
  and Justiciar's slits ARE colour 0: the rule deleted every real visor void. Colour 0 faces are now kept as helm faces
  (skin hue 4 / sat 3 and the hair colours 6798 / 4550 are still the wearer). Seen on references only; no rejected helm's
  number had been compared with any accepted helm's when this was changed.
