# Humanoid boss craft: face, crown, armour, cape, weapon and windup (D3.1–D3.3)

Wave 2, track W2-B, 2026-11-28. **Every rule here is UNTESTED until the owner judges an asset built from it.** The
numbers describe the revision-239 cache and our three Kaelith builds. They are not pass/fail bounds.

Board: `render/research-w2b-weapons-humanoids-npcs/board-01-humanoid-boss-craft.png`. Data: `data/bosses.json`,
`data/windup.json`, `data/boss-annotations.json` (hand annotations), `data/boss-weapon-seg.json`. Scripts:
`w2_bosses.py`, `w2_bosses_measure.py`, `w2_bosses_windup.py`, `w2_annot_sheets.py`.

## Subjects and method

| key | NPC | why |
|---|---|---|
| Sol Heredit | 12821 | owner's named benchmark; 4 parts: body 52580, spear 52582, shield 52578, 52585 |
| Nex | 11278 | unarmed demi-humanoid, cast/melee/smash |
| Akkha | 11790 | ToA; 3 parts: body 46360, spear + shield 46356, ground shadow 46357 |
| Vardorvis | 12223 | DT2; tendril "crown", bowed head, axes only in attacks |
| Yama | 14176 | 2025; dark crimson demon with a glaive |
| Branda the Fire Queen | 12596 | Royal Titans; staff on a chain of bones |
| Eldric the Ice King | 14147 | Royal Titans; translucent ice (weapon segmentation low-confidence) |
| Vanstrom Klause | 9567 | Sins of the Father (2019) boss form, unarmed (the old 3737 form is a 2006 model) |
| Kaelith v2 / v3 / v4 | 16420 / 16450 / 16460 | each drawn from the private cache it was judged in |

- Every picture is the game's renderer (`asset_npc draw`), stand sequence cycle 0.
- Each subject has front, 3/4 (yaw 1792, pitch 150) and back views fitted to its own cell ("3×"), plus 3/4 and front
  views at one shared played camera (zoom 2150, about 0.26 px per unit, the W1 convention). Relative sizes at 1× are
  therefore true.
- Skull top, eye line, chin, crown top and the face's column span were annotated **by hand** on 2× head crops with a
  2.5 % height grid. Reading accuracy is about ±1.5 height points and ±0.02 of the cell width.
- The weapon was segmented by model part (Sol, Akkha) or by the bone/label group under the annotated weapon pixels,
  read from an unlit ID-map render. Branda's and Eldric's staffs are chains of bones, so a box rule adds the groups
  lying ≥ 80 % inside an annotated box. Eldric's translucent body confuses the ID map, so his weapon numbers are
  low-confidence.

## D3.1 Head, crown and face

| boss | head/body | crown/head | crown px ÷ face px | face L* − frame L* | face chroma | crown chroma | eye chroma p95 | face height at 1× |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Sol | 0.10 | **2.6** | **6.5** | +7 | **38** | 12 | 55 | 14 px |
| Nex | 0.11 | 0.2 | 0.2 | +7 | 18 | 25 | 22 | 8 px |
| Akkha | 0.11 | 1.7 | 1.7 | +8 | 13 | 5 | 28 | 12 px |
| Vardorvis | 0.09 | 2.5 | 1.3 | +26 | 14 | 27 | 41 | 4 px |
| Yama | 0.19 | 0.4 | 1.4 | +5 | 37 | 19 | 61 | 28 px |
| Branda | 0.13 | 1.9 | 1.7 | −7 | 14 | 21 | 49 (lit eyes) | 14 px |
| Eldric | 0.10 | 1.2 | 0.7 | −13 | 17 | 21 | 30 | 10 px |
| Vanstrom | 0.12 | 0.2 | 0.1 | +31 | 5 | 9 | 73 (red goggles) | 5 px |
| **Kaelith v2** | 0.16 | 1.0 | 1.1 | −13 (black visor) | 6 | 21 | 18 | 20 px |
| **Kaelith v3** | 0.13 | 1.9 | 2.4 | **+1** | 3 | 7 | 3 | 16 px |
| **Kaelith v4** | 0.12 | 1.7 | 1.7 | **+1** | 24 | 21 | 44 | 15 px |

Definitions:
- **head/body:** skull top minus chin, over skull-top height.
- **crown/head:** the height of everything above the skull top (crest, horns, crown, tendrils), over the head height.
- **face − frame:** median L* of the face box minus the median L* of the silhouette within two face-widths around it.
- **chroma:** CIE Lab chroma of the lit render.

**Finding H1 (contradicts the brief's premise): crown size is not why Kaelith's face loses.** Sol's crest is 2.6 head
heights tall and covers 6.5× the face's pixels. Kaelith v4's crown is 1.7 and 1.7×. Real crowns run from 0.2 (Nex,
Vanstrom) to 2.6 (Sol). Kaelith's crown sits inside that range.

**Finding H2: every real boss separates its face from the frame around it by at least 5 L\*; Kaelith v3 and v4 do not.**
- The eight real bosses measure +7, +7, +8, +26, +5, −7, −13 and +31. The face is either lighter than a darker helm
  or collar (Sol, Akkha, Vanstrom, Vardorvis) or darker than a lighter frame (Branda's dark face in an orange crown;
  Eldric's face inside bright ice).
- Kaelith v3 and v4 measure +1: the face mask is the same value as the helm, pauldrons and collar around it.
- Kaelith v2's black visor (−13) does separate, but it is a closed visor with no eyes (eye chroma 18).

**Finding H3: a big crown works when it is quieter than the face.**
- Sol's crest is desaturated (chroma 12: dark disc, thin red star, white rim). His face is the most saturated warm
  patch on the head (38), framed by a dark helm and fur collar.
- Kaelith v4's crown (tan horns + gold flame) has the same value as the face and nearly the same chroma (crown 27/21,
  face 31/24). It also carries the brightest gold on the figure, so the eye goes to the crown.
- Kaelith v2: the crown (chroma 21) is louder than the black visor (6).
- Branda breaks the [quoted words withheld] pattern (crown chroma 21 > face 14), but her eyes and mouth are lit (eye chroma 49)
  on a dark face (L* 11). That is the other real solution: **emissive features in a dark face.**

**Finding H4: face size at 1× is not the gap.**
- Kaelith's face is 15–20 px tall at the played camera.
- Sol's is 14 px, Branda's 14 px; Nex, Vanstrom and Vardorvis are 4–8 px and still read, by contrast alone.
- Head/body 0.12–0.16 is at the high end of the real 0.09–0.19.

## D3.2 Armour depth, dark recesses, cloth and capes

Paint from `surface_audit` on the packed meshes; image values from the lit 3× renders:

| boss | colours | tones/family | main ramp tones | micro share | clash | painted L ≤ 15 | 16–32 | torso L* p10–p90 | back-panel hue families |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|
| Sol | 65 | 16.5 | 22 | 0.44 | 0.04 | 0.03 | 0.37 | 25–80 | 1 |
| Nex | 41 | 10.2 | 14 | 0.40 | 0.00 | 0.00 | 0.00 | 24–60 | 3 |
| Akkha | 185 | 20.5 | 18 | 0.25 | 0.00 | 0.05 | 0.15 | 30–69 | 2 |
| Vardorvis | 41 | 8.8 | 11 | 0.56 | 0.00 | 0.02 | 0.72 | 4–43 | 2 |
| Yama | 29 | 7.1 | 4 | 0.59 | 0.00 | 0.57 | 0.37 | 3–23 | 2 |
| Branda | 40 | 14.7 | 17 | 0.40 | 0.00 | 0.25 | 0.54 | 9–45 | 2 |
| Eldric | 12 | 4.3 | 3 | 0.00 | 0.05 | 0.00 | 0.06 | 29–65 | 1 |
| Vanstrom | 8 | 3.3 | 4 | 0.52 | 0.00 | 0.90 | 0.04 | 2–13 | 1 |
| **Kaelith v2** | 19 | 5.3 | 7 | 0.14 | 0.00 | 0.34 | 0.26 | 4–45 | 0 |
| **Kaelith v3** | 19 | 11.7 | 13 | 0.21 | 0.00 | 0.14 | 0.31 | 5–50 | 0 |
| **Kaelith v4** | 17 | **4.0** | **4** | **0.02** | **0.19** | **0.00** | 0.28 | 12–53 | **3** |

These agree with W1-A §2 and extend it to the humanoid set.
- **A1: the dark anchor lives in the armour's recesses and under-suit.** Seven of the eight real bosses carry 15–94 %
  of their paint at L ≤ 32. Nex is the exception: an unarmoured, mid-value skin creature.
  - Kaelith v4 has 0 % at L ≤ 15. v2 had 34 % and v3 14 %.
  - The lit torso shows the same: v4's darkest torso decile is L* 12, against 4–5 for v2/v3, 3 for Yama and 2 for
    Vanstrom. The plates have no dark gaps between them, which reads as the [quoted words withheld] the owner saw.
- **A2: one long hero ramp.** Sol's bronze runs 22 tones, Akkha's 18 and Branda's 17. Kaelith v4's longest ramp is
  4 tones, at 4.0 tones per family, and its micro share is 0.02 against the real 0.25–0.59. Eldric and Vanstrom are
  low too, but they are an ice sculpture and a black cloak, not plate armour.
- **A3: the cape and back read as one or two hue families.**
  - Real back panels hold 1–3 chromatic 30° hue bins (Nex 3, the rest 1–2).
  - Kaelith v4's back holds 3: magenta cape, navy plate and tan horns. Together with the clash mass of 0.19 (W1-A), it
    is the one humanoid whose cape fights its armour.
  - Sol's cloth is a deep red under-cape with the bronze ramp running across it. Yama's and Vanstrom's are near-black
    with crimson linings.
- **A4: what the stripe and anisotropy numbers did not show.**
  - The "stripes" number (strongest regular column rhythm) is 0.5–0.9 on every subject, so it does not separate
    pleated cloth from plate. It is reported, not used.
  - Kaelith v4's tabard pleat fault is visible on board 01 row A: a flat magenta panel with equal-width vertical bands.
    I did not find a metric that isolates it. The visual rule: **break the cloth into weighted panels with a trim
    edge and a dark inner fold, not equal stripes.** Compare Sol's fringe of separate straps and Akkha's patterned
    kilt. UNTESTED.

## D3.3 Weapon-vs-body contrast and early windup

**Weapon separation at the 3/4 view.** Weapon is the median of the weapon faces; ring is the body pixels within
10 px. Front view in brackets.

| boss | weapon L* p10–p90 | dL* | dE (3/4) | dE (front) | weapon pixels on background |
|---|---|---:|---:|---:|---:|
| Sol (spear + shield) | 23–80 | −12 | **26** | 44 | 0.33 |
| Akkha (spear + shield) | 37–70 | +57* | **59** | 33 | 0.02 |
| Branda (staff) | 2–20 | −18 | **25** | 33 | 0.22 |
| Yama (glaive) | 5–35 | +4 | 4 | 4 | 0.26 |
| Eldric (staff, low conf.) | 18–66 | −2 | 2 | 18 | 0.03 |
| **Kaelith v2** | 6–50 | −1 | 4 | 3 | 0.20 |
| **Kaelith v3** | 2–39 | −33 | **33** | 31 | 0.30 |
| **Kaelith v4** | 5–38 | −10 | **11** | 10 | 0.39 |

\* Akkha's ring includes his black shield rim and ground-shadow disc, which inflates dL*.

- **W1: weapons that read sit 25–60 dE from the body behind them** (Sol, Akkha, Branda). Kaelith v3's black halberd
  on grey plate had it (33). v4 repainted the halberd navy on navy armour (11), and v2 was black on black (4).
- Yama is the exception (4). The glaive shares his crimson and black, but the pale twin-axe head and the long shaft
  read against the wings and the background. Silhouette carries it there.
- **W2: either value contrast ≥ 25 dE, or (Yama) a silhouette that mostly crosses the background.** v4 has neither
  strongly: 39 % of the weapon is on the background, but its colour is the body's.

**Early windup readability.** 1 − IoU of the 3/4 silhouette at twice played size, cycles 0–14:

| boss | attacks | leaves stand (1−IoU ≥ 0.25) at cycle | all pairs distinct from cycle |
|---|---|---|---:|
| Sol | melee 10882, grapple 10884, shield slam 10885 | 4 / 1 / 7 | 4 |
| Nex | 9180 / 9186 / 9189 | 0 / 0 / 2 | 1 |
| Akkha | melee 9770, ranged 9772, magic 9774 | 3 / 4 / 4 | **never** |
| Vardorvis | melee 10340, dash 10341, scream 10348 | 13 / 1 / 0 | 1 |
| Yama | melee 12146, magic 12144, stomp 12148 | 1 / – / 6 | 6 |
| Branda | 11974 / 11976 / 11981 | 0 / 0 / 5 | 0 |
| Eldric | 11973 / 11975 / 11977 | 0 / 0 / 0 | 0 |
| Vanstrom | 8720 / 8721 / 8719 | 5 / 9 / 8 | 8 |
| Kaelith v2 | cleave 28262, nova 28263 | 2 / 1 | 1 |
| Kaelith v3 | 21252 / 21253 | 3 / 7 | 4 |
| Kaelith v4 | 21262 / 21263 | 2 / 2 | 3 |

- **T1: real bosses separate their attacks within 0–8 cycles (median 2–4).** Kaelith v4's 3 is inside that range.
  This agrees with the owner's "Yes" on v4 motion. **Keep it.**
- **T2: Akkha's ranged and magic attacks are the same body animation.** The silhouette distance is 0.00 at every
  cycle. The telegraph there is the projectile and its colour, not the body. Jagex does not always telegraph through
  the body; when two attacks share a pose, the VFX must differ.
- **T3: Sol's three attacks start from the same guard,** and his grapple leaves it first (cycle 1). The shield slam is
  held longest (cycle 7), so the late leaver is the heavy one. Vardorvis does the reverse: his melee waits 13 cycles
  while the dash leaves at once.

## Blueprint for Kaelith v5 (UNTESTED; keep v4's motion rig)

Keep: v4's 30-bone weighted rig, the five sequences 21260–21264 (re-baked only if the mesh changes the bone
assignment), its cycle-3 attack separation, its 15 px face at 1×, and the crown's height (1.5–2.0 head heights is
inside the real range).

Change, in this order. Each step is one variable, judged against Sol and Branda before the next.

1. **Value anchor (W1-A §2, A1).** Bring painted L ≤ 15 to 15–35 % and L ≤ 32 to at least 50 %. Put it in the
   under-suit, the gaps between plates, the inner cape and the visor slits, not across the plate faces. Target: torso
   L* p10 ≤ 6, as on v2 and v3.
2. **Face separation (H2, H3).** Choose one of the two real solutions.
   - **Sol's:** an open, lit face (skin or polished bronze mask), at least 8 L* lighter and clearly more saturated
     than a dark helm and collar.
   - **Branda's:** a dark face (L* ≤ 15) with two lit eye slits (amber, chroma ≥ 45). This fits the eclipse theme and
     v4's existing amber eye paint.
   - Either way the face must differ from its frame by at least 8 L*. The crown must then be lower in chroma than the
     face or the eyes: the crown's gold becomes a darker bronze ramp (A3 archetype, h4–h6 s3–s5, L 20–45), and the
     only gold at L > 60 sits in the eyes and one crown tip.
3. **One hero ramp (A2).** Re-ramp the armour metal as one 14–22-tone family (W1-A archetype A4 astral body h42 s1–s2,
   or A3 bronze), with micro share ≥ 0.25. Do not strip colours; expect 35–60 colours.
4. **Cape and cloth (A3, A4).**
   - Replace the s5 magenta tabard and cape with a family inside 6 hue steps of the armour, or a near-black cloak with
     a desaturated crimson or indigo lining (Vanstrom, Yama). Clash mass must be 0.
   - Break the front tabard into 3–5 weighted straps or panels with a trim band and dark inner folds, as Sol's fringe
     and Akkha's kilt are built. No equal-width pleat stripes.
5. **Weapon separation (W1, W2).** Halberd body ≥ 25 dE from the armour at the 3/4 view: a dark shaft (L* ≤ 15)
   against mid armour, or a pale steel head (L 70–90) against dark armour. Keep v3's black-on-grey logic, which
   measured 33. One gold inlay only.
6. **Check at played size.** Shared 1× camera beside Sol, Branda and v3, at front and 3/4. Then the 3× detail crops.
   Do not hand over before the face reads at 1×.

Not checked: female forms (not relevant); live TSPS; death and walk silhouettes of real bosses (v4's were judged
already); per-plate geometry depth (W1-A covered relief).
