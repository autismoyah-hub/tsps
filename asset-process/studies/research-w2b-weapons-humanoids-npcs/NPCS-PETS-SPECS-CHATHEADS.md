# Modern NPC faces, boss pets, player specials and talking chatheads (D7.1, D7.2, D8.1, D8.3)

Wave 2, track W2-B, 2026-11-28. **Every rule here is UNTESTED until the owner judges an asset built from it.**

Boards:
- `render/research-w2b-weapons-humanoids-npcs/board-03-modern-npcs-and-boss-pets.png`
- `render/research-w2b-weapons-humanoids-npcs/board-04-player-specs-and-talking-heads.png`

Data: `data/npc-faces.json`, `data/pets.json`, `data/specs.json`, `data/chatheads.json`.
Scripts: `w2_npcs_pets.py`, `w2_specs_chat.py`.

## D7.1 Modern humanoid NPC faces (and the Stone Watcher "stuck-on" question)

Subjects:
- Ennius Tullus, Furia Tullus, Metzli, Cuali and the Knight of Varlamore (Varlamore 2024);
- Kasonde (DT2 2023);
- Eyatlalli (Perilous Moons 2024);
- Akrisae;
- Huntmaster Gilman and Guild Hunter Wolf (Hunter Guild 2024).

Each is measured on its chathead model (the head alone) and on the top 16 % of its body model. The references are the
Colosseum Minotaur and Tekton, which the owner named as the Watcher's references, and our Stone Watcher III ("eyes,
nostrils and horns still read as stuck on: YES") and IV.

| subject | head faces | shells (after welding) | minor-shell area | eye/brow paint in the main shell | feature bump ratio (median) | feature-to-ring paint step (HSL L) |
|---|---:|---:|---:|---:|---:|---:|
| 10 modern NPC chatheads | 362–531 | 3–5 | 0.000–0.031 | 0.82–1.0 (Cuali 0.06, Knight 0.0: helmeted) | 0.17–0.40 | 0–76 |
| 10 modern NPC body heads | 94–502 | 1–4 | – | 0.0–1.0 | 0.0–0.63 | 0–51 |
| Minotaur head zone | 533 | 6 | 0.001 | 0.99 | 0.19 (max 0.35) | 25 |
| Tekton head zone | 238 | 1 | 0 | 1.00 | 0.18 (max 0.23) | 10 |
| **Watcher III** | 561 | 3 | 0.0001 | **1.00** | **0.08** (max 0.60) | **36** |
| **Watcher IV** | 589 | 3 | 0.0001 | 1.00 | 0.07 (max 0.39) | 20 |

Definitions:
- **shells:** pieces connected after welding equal positions.
- **minor-shell area:** the area share of shells under 5 % of the head.
- **eye/brow paint in the main shell:** the darkest 8 % of paint plus small saturated off-skin faces, as a share inside
  the main skin shell.
- **bump ratio:** a feature patch's protrusion over the plane of the faces ringing it, divided by the patch diameter.

**Finding F1 (negative): the Watcher's features are not topologically stuck on.**
- Its eyes and nostrils are welded into one skin shell (eye paint 100 % in the main shell), as the real faces are.
- They protrude *less* than real features: bump median 0.07–0.08 against 0.17–0.40.
- Real faces' 3–5 shells are tiny pieces of 0.1 % of the area (teeth, eye glints), not lumps.

**Finding F2: what does differ is the paint step and the hue at the feature boundary.**
- Watcher III's features change by a median 36 L from the skin around them, in a different hue: yellow eyes and a
  tan snout on a blue-grey head (board 03).
- The Minotaur's step is 25, within one brown family with darker recesses around the eye. Tekton's is 10, with orange
  slits inside a dark visor.
- Watcher IV halved the step (20) and the owner graded it higher, but [quoted words withheld] was asked on III.
- Hypothesis (UNTESTED): **"playdough" is a light, saturated, off-hue feature with a hard edge on a flat surface.**
  Real faces cut the feature with a *darker* recess ring first (socket, brow shadow, nostril cavity). Then a small
  bright core (eye glint) sits inside, painted into the same skin topology.
  - That is the same rule as W1-A's [quoted words withheld] and the clash rule.
  - Test: on frozen Watcher IV geometry, (a) paint a dark socket ring (L −15 to −25 from skin, same hue) around each
    eye and nostril, and (b) bring the eye and snout hue within 6 steps of the skin. One variable each.
- **F3. Chatheads are faces built for dialogue.**
  - The NPC chathead is 2.8–4.5× the width of the body's own head (Ennius 4.0, Furia 4.5, Kasonde 2.8), the "4×"
    frame.
  - It has its own 360–530 triangles. The body head has only 94–500, often with no separate eye faces at all
    (Cuali 0.0, Gilman 0.0 in the body).
  - Rule: **the body head is simplified; expression lives in the chathead.**

## D7.2 Boss pets at 1×

18 boss/pet pairs. "exag" = (pet height ÷ boss height) ÷ (pet tiles ÷ boss tiles); 1.0 means the pet is the boss
shrunk to its new tile size.

| pair | relation | triangles boss → pet | scale | tiles | exag | pet height at 1× |
|---|---|---|---|---|---:|---:|
| Vorkath / Vorki | **same models** | 2901 → 2901 | 104 → 16 | 7 → 1 | 1.08 | 11 px |
| Sol / Smol Heredit | subset (drops 52585) | 3872 → 3860 | 300 → 50 | 5 → 1 | 0.83 | 37 px |
| Araxxor / Nid | subset | 3730 → 3350 | 128 → 25 | 7 → 1 | 1.37 | 65 px |
| Phantom Muspah / Muphin | same | 2435 → 2435 | 112 → 25 | 5 → 1 | 1.12 | 28 px |
| Tumeken's Warden P3 / Tumeken's Guardian | the P1–P2 warden model | 3543 → 4309 | 300 → 65 | 5 → 1 | 1.08 | 49 px |
| Verzik P3 / Lil' Zik | same | 4096 → 4096 | 128 → 20 | 7 → 1 | 1.09 | 42 px |
| Great Olm (loc 29881) / Olmlet | own model | 2170 → 1770 | 128 → 64 | 5 → 1 | 0.84 | 36 px |
| Nex / Nexling | same | 3080 → 3080 | 128 → 48 | 3 → 1 | 1.12 | 31 px |
| Duke Sucellus / Baron | **own model** | 2440 → **730** | 128 → 128 | 7 → 1 | 0.49 | 17 px |
| Vardorvis / Butch | subset (no axe) | 1995 → 1855 | 128 → 60 | 2 → 1 | 0.94 | 33 px |
| Leviathan / Lil'viathan | partly shared | 2599 → 2829 | 128 → 20 | 7 → 1 | 1.16 | 50 px |
| Whisperer / Wisp | subset | 4421 → 4409 | 150 → 40 | 3 → 1 | 0.31 | 14 px |
| Hueycoatl / Huberte | own model | 4003 → 2454 | 128 → 100 | 7 → 1 | 0.98 | 20 px |
| Amoxliatl / Moxi | same | 1886 → 1886 | 100 → 32 | 3 → 1 | 0.96 | 43 px |
| Royal Titans / Bran | same | 2510 → 2510 | 120 → 26 | 3 → 1 | 0.65 | 33 px |
| Doom of Mokhaiotl / Dom | own model | 3810 → **1400** | 90 → 128 | 5 → 1 | 1.00 | 15 px |
| Yama / Yami | own model | 3070 → 2982 | 160 → 30 | 5 → 1 | 0.94 | 39 px |
| Scurrius / Scurry | subset | 3402 → 2990 | 90 → 28 | 3 → 1 | 0.48 | 19 px |

**Finding P1 (contradicts the brief's premise): Jagex pets are mostly the boss at a smaller definition scale.**
- 11 of 18 reuse the boss's models (same, or a subset that drops a weapon, shadow or effect part), at a triangle ratio
  of 0.88–1.00. Pairs that only partly share models, or use another phase's model, do not count as reuse here.
- Median exaggeration is 0.97 (0.31–1.37). There is no 1.3–2.2× head exaggeration; Nid's 1.37 is the largest overall
  scale-up.
- The pet reads at 1× because it is 11–65 px tall and keeps the boss's own silhouette, palette and animations: the
  same stand and walk sequences, the boss's skeleton, and its own chathead model.

**Finding P2: new pet models simplify by 0.30–0.61 in triangles and stay at tile scale** (Baron 0.30, Dom 0.37,
Huberte 0.61). They keep the boss's palette and its most iconic feature, the head and mouth: Baron is Duke's head and
maw alone.

**Rule (UNTESTED) for a Kragox or Vaelgor pet:**
- First try the boss mesh at scale ÷ (boss tiles) × 1.0–1.15, with weapon or effect parts dropped, on the boss's own
  stand and walk sequences.
- Only if that fails at 1× (under about 12 px of readable head), author an own model at 0.3–0.6 of the triangles.
- Keep the head/maw as the silhouette and keep the palette ramps unchanged.

## D8.1 Player special attacks

Sequence numbers come from the cache (RuneLite gameval names; TSPS audit RSProx captures for Voidwaker 11275). The
caster spotanims are the TSPS plugins' graphic ids, all started on the same tick as the animation (delay 0).

| special | player seq | frames / cycles | peak weapon speed (u/cycle) at cycle (% in) | holds < 1 u/c | last frame vs stand (u, hands/weapon) | caster spotanim: model, seq, cycles |
|---|---|---|---|---|---|---|
| Voidwaker: Disrupt | 11275 | 14 / 70 (all frames 5 cycles) | 35 at c30 (43 %) | 0 | 0 / 0 / 0 | 2834: 44174, 11463, 65 (impact 2363, 60 c) |
| Dragon claws: Slice and Dice | 7514 | 42 / 80 (1–3-cycle frames) | **83** at c15 (19 %) | 2 (c70, c76) | 3 / 22 / 4 | 1171: 29207, 7513, **80** |
| Burning claws: Incinerate | 11140 | 34 / 81 | **87** at c59 (73 %) | 0 | 0 / 0 / 0 | 2814: 53324, 11137, **81** |
| Scythe of vitur (3-hit swing, no special) | 8056 | 22 / 77 | 35 at c14 (18 %) | 0 | 15 / 17 / 16 | swing graphics 478/506/1231 by name (DRAGON_HALBERD_SPECIAL_*_RED), pairing inferred, not verified |
| Armadyl godsword: The Judgement | 7644 | 31 / 93 | 30 at c36 (39 %) | **4 (c21–30)** | 2 / 1 / 2 | 1211: 28129, 7062, **93** |
| Elder maul: Pulverize | 11124 | 21 / 89 | 41 at c60 (67 %) | 1 | 1 / 3 / 1 | 2804: 53145, 11125, 97 (impact 2805, 29 c) |
| Soulreaper axe: Behead | 10173 | 15 / 60 | 46 at c36 (60 %) | 2 | 0 / 0 / 0 | 2430: 43249, 10168, **60** (100 % translucent) |
| Zaryte crossbow: Evoke | 9166 | 22 / 90 | 14 at c50 | 1 | 28 / 5 / 39 (ends in the crossbow ready) | projectile 1995: delay 41, speed 75, heights 44 → 36.5 |

**SP1. The caster spotanim is authored as a same-length companion of the player sequence,** started on the same tick.
Its sequence is exactly as long as the player's: claws 80 / 80, burning claws 81 / 81, AGS 93 / 93, soulreaper
60 / 60. Voidwaker 65 / 70 and elder maul 97 / 89 are close. The effect is keyed in the spotanim's own sequence, not
placed by server delays. Our spec should do the same: one spotanim sequence of the player sequence's length, played
at delay 0.

**SP2. Two timing families.**
- Snap-early: the claws peak at 19 %, the scythe at 18 %.
- Hold-then-snap: AGS holds 4 near-still frames at c21–30 and strikes at c36. Burning claws peaks at 73 % and the elder
  maul at 67 %, after long wind-ups.
- Peak weapon-label speed runs 30–46 u/cycle on heavy weapons and 83–87 on claws.

**SP3. Return to stance.** Voidwaker, Burning claws and Soulreaper end exactly on the stand pose (0 u). AGS and the
elder maul end within 3 u. Dragon claws leave the left hand 22 u off, and the crossbow ends in its ready pose. Rule:
**the last frame equals the weapon's stand frame 0**, so the client's switch back to stand does not pop.

**SP4. Frame cadence:** 5-cycle frames on the Voidwaker, 1–3-cycle frames on the claws. Fast specials use short frames
around the peak and longer frames in holds.

## D8.3 Talking dialogue chatheads

- **C1. The talking sequences.**
  - 554–617 run in families of 4: QUIZ, SKULL, BORED, HAP, SHOCK, CON, ENT, NEU, SHIFTY, SCARED, DRUNK, LAUGH, SAD,
    ANG.
  - The suffixes 1–4 are dialogue lengths: 40 frames / 359 cycles, 64 / 575, 74–88 / 665–791, 106 / 953.
  - Every one has 8–9-cycle frames and loops from frame 12.
  - 566, 579, 604 and 609 in that range are not chat sequences (566 is a weapon attack; 604 and 609 are the
    Soulreaper special VFX).
  - CHATNEU1 (588) runs on chathead frame base 82; the others were not checked for their base.
- **C2. Skeleton 82's groups.** Group 1 rotates nearly every label (the whole-head nod and tilt). Groups 3–28 move the
  small label sets: 16/17, 20/21, 22, 25, 26, 5, 14, 13, 23, 10/6/9, 11, 4/29/6/31, 33.
- **C3. NPC chatheads carry about 25 vertex labels** (Ennius, Furia, Kasonde: 0–17, 20–23, 25, 26, 33). The skin is
  label 15 (136–154 vertices). Small groups of 1–15 vertices are the brow, eyelid, mouth and jaw. They blink, frown and
  open the mouth: board 04, the CHATANG frames.
- **C4. Helm chatheads carry three labels:** 0, 15 and 33 (Torva 5/101/7, Justiciar 10/133/15, Masori 28/158/17).
  The helm moves as one rigid head with the nod and tilt; nothing inside it animates.
  - Rule: **a full helm's chathead is labelled 15 (+0, +33) and talks by nodding.**
  - An open-faced NPC or helm must carry the facial labels on the matching vertices, or its face will not move in
    dialogue.
- **C5. Coordinate frame:** NPC chatheads are modelled at 2.8–4.5× the width of the body head (about 4×) and front-on.
  The chathead is a separate, higher-detail model (`heads` / `head_models`), not a crop of the body.

Not checked:
- the exact role of each label (no named rig; roles are inferred from the board);
- the player bare-head chathead assembly from the identity kits;
- spotanim height offsets (none in the plugins);
- live TSPS dialogue.
