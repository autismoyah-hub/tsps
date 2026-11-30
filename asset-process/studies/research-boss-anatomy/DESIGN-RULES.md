# Design-choice playbook for original OSRS endgame bosses (Track 1 and Track 2)

**Every rule here is UNTESTED.** Each is derived from the measured construction of eleven real bosses (`ANATOMY.md`,
`data/tables.md`) and from where our five judged builds sit outside them. None has yet been tied to an owner verdict. The
owner's judgement of the render stays the only acceptance (AGENTS.md rule 1). Numbers are the real bosses' range, with
the median in brackets. "Family A" = Branda, Sol Heredit, Nex, the Nightmare, Vardorvis, Akkha. "Family B" = Araxxor,
Yama, Doom of Mokhaiotl, Maggot King, Vorkath.

The protocol follows the Teacher's four stages (DECISIONS A-034: Concept → Grey-Mesh Gate → Paint/Texture Gate →
In-Scene Final) and AUTHORSHIP.md's package order (theme, then the fight, then the body).

## Stage 1 · Concept: eight decisions written down before any mesh

**D1. Choose an archetype that exists in the sample, and name its nearest real boss.** That boss is the construction
reference beside the model all the way through (AGENTS.md rule 2). Every real boss here has a head unit and at least one
class of appendage that draws its outline. A shape with neither, such as the Unsetting's crescent, has no precedent.

| archetype | real references | what draws the outline | H/W in stand |
|---|---|---|---|
| A1 armoured / elemental biped with a held prop | Branda, Sol, Akkha | prop + limbs + head unit (torso ≤ 10%) | 2.0-3.4 |
| A2 winged or clawed humanoid | Nex, the Nightmare, Vardorvis | wings / claws / blade-arm + legs | 1.4-1.9 |
| B1 many-legged ground beast | Araxxor | legs 70-79% | ~0.4 |
| B2 winged quadruped / demon | Vorkath, Yama | wings 30-53%, legs | 0.7-0.9 |
| B3 face-as-body | Doom | the mask 62-65% | ~0.6 |
| B4 parasite / host composite | Maggot King | wings 58-67% | ~1.35 |

Track 1 picks A1 (Branda's construction, which the owner accepted in Phase 2) or A2. Track 2 picks a B archetype and
starts from a Phase 2 blind rebuild of that archetype's reference (TRACK2-TARGET.md).

**D2. Focal hierarchy at 1x, in three reads.** (1) PRIMARY: the head unit, with crest, crown, hood, horns or plume. For
A, make it 0.29-0.34 of the standing height ([0.31]; Nex 0.21). For B, it is the face, cut finest even when small. In B3
the primary read IS the body. (2) SECONDARY: the outline-drawing appendage or prop: staff, spear and shield, wings, legs,
claws. Give it 25-50% of the front outline. (3) TERTIARY: inlaid marks and the accent. Write all three down. The torso is
never a primary read: it owns 1-9% of the front outline on five of six family-A bosses.

**D3. Proportion targets (A, stand pose, front, props hidden).** Shoulder span 0.22-0.35 of height [0.25]. Shoulder/hip
0.7-1.6 [1.16]. H/W 1.4-3.4 [1.95]. Front solidity 0.45-0.64 [0.48]. Side solidity 0.33-0.69 [0.45]. 5-8 notches deeper
than 4% of the height in each view. Our Warden-Generals were at shoulder span 0.46-0.53, shoulder/hip 2.0-2.4 and
solidity 0.65 / 0.73-0.75 ("Close"). Do not repeat that: build a slim core with big things leaving it, not a broad box.
For B, set H/W from the reference archetype (0.39-1.35) and give the locomotion or display appendage 58-79% of the
outline.

**D4. A committed stance.** Every real humanoid's stand frame is weighted and asymmetric: knees bent, a crouch or a lean,
one hand on the prop or out (board 3). Sketch the stand pose as part of the concept. A straight symmetric "rest" stance
is a missing decision. The Warden-Generals stand in Tekton's borrowed stand.

**D5. Colour triad, as surface shares of the opaque body.** Quiet MASS 0.37-0.83 (one or two hue families in many tones;
AUTHORSHIP.md main-family share 0.41-0.99). DARK ANCHOR (painted lightness < 20 of 127) 0.34-0.57 on six of eleven real
bosses [0.34]. ACCENT (saturated, lighter, another hue) 0.04-0.17 [0.06], Akkha's 0.32 being the outlier. Our five judged
builds have dark 0.03-0.12: decide the dark anchor on purpose (the [quoted words withheld] remark, FINDINGS 104). Where the accent
sits varies in the sample (props, head, legs); state where yours sits and why.

**D6. Mechanics → body (AUTHORSHIP.md step 2).** Every attack style, state and tell names the part that performs it.
That part goes in the region budget (D7). One effect per tell is built in the boss's colour sectors. If the effect lives
inside the NPC model (the Nightmare's ring and motes, Araxxor's spiral and dome, Branda's flame layers), it gets a budget
line of its own (D7).

**D7. The face budget, by the measured law.** A region's face share ≈ 0.56 × (its surface share)^0.59 (R² 0.72 over 48
real regions), then × 1.2-1.3 for the head and × 0.7 for props, normalised. Plan the surface split first, then derive the
faces:

| region | Track 1 (A) target, % of opaque body faces | density | Track 2 (B) target | density |
|---|---|---|---|---|
| head unit (with crest / crown / horns) | 16-20 | 1.8-2.5 | 12-18 (B3: the face IS the body, 45-50% at 0.7) | 2.2-3.8 |
| torso / carapace / abdomen | 20-25 | 1.0-1.3 | 25-30 | 0.8-1.3 |
| arms / wings / claws | 18-24 | 0.9-1.1 | 25-50 when they draw the outline | 0.6-1.0 |
| legs / tail | 22-28 (surface ≤ 30%) | 0.9-1.1 | 15-55 (B1 legs 55-60) | 0.8-1.0 |
| props (weapon, shield, held book) | 12-20, on 15-35% of the surface | 0.5-0.8 | 0-10 | - |
| in-model effects (translucent / alpha-254) | 0-12% of all faces | | 0-18% of all faces | |

Totals: 2,500-4,100 faces in one model; more only by more models (BOSSES.md).

**D8. Translucency is layered, in bands.** Real bosses use a handful of alpha steps. Branda has a 120 band across the
breastplate, brow and book, plus a 140-220 staircase in her crown flame. Araxxor has 25/50/75 on the spiral and 100/150/200
on the acid pool. Name each band and what it covers before modelling.

## Stage 2 · Grey-Mesh Gate: measure, then look

Run, from this folder:
```
P greycheck.py NAME DEF.json RULES.json A|B          # RULES = this mesh's region rules in regions.json's form
```
It prints every line against the real family's band and writes `data/greycheck-NAME.json` and `render/.../work/coded-NAME.png`.
Look at the coded picture first: the regions must be right. Then hold the grey render beside the reference boss at 1x and
3x from four yaws. The checker only points at where to look. It is not a verdict.

**Anti-patterns to stop at Stage 2.** Each is measured or seen on real-versus-ours, and each says what to look for.
1. **Primitive boxes and cylinders.** Long sliver triangles and evenly stacked rings. Real median triangle aspect is
   2.0-2.1 on heads and 2.0-2.3 elsewhere; our heads were 2.73-3.04. Real limbs carry 8-13 edges around a segment and
   4-10 vertices at the joint; ours carried 19-20 around each arm segment. Look at the wireframe (board 5): real limbs are
   few, uneven sections with long diagonals, and the joint ring is narrower than the segment ring.
2. **Uniform repeated segments.** Identical spikes, scutes or bands at equal spacing. The Unsetting's spikes are repeated
   small parts, 8-10 notches all of one kind. Real repeats, as seen on board 1 (not measured), change size along a chain (the Maggot King's segments,
   Araxxor's leg spines) or are grouped by function (eight legs in four pairs). Ask whether the repeats grade.
3. **Featureless backs and a profile that loses the prop.** Check the side and back yaws. Our Warden-General's weapon owns
   0-1% of the profile outline; Branda's staff owns 23%, Akkha's props 48%, Sol's 36%. The head unit must stay at least
   ~15% of the figure from the worst yaw (Branda 19%, Sol 15%, Akkha 17%; ours 11%).
4. **Over-symmetric lofts and a straight stance.** Mirror-perfect rest and stand poses. Real stand frames are
   asymmetric, and real meshes are less mirror-symmetric than ours (GAP.md wrong-way finding).
5. **A broad box body.** Shoulder span over 0.35 of the height, shoulder/hip over 1.7, or front solidity over 0.64 on a
   humanoid. Rule D3.
6. **Regions that meet without a decision.** Neck, shoulder and hip seams with no paint change and no fold. Real seams
   change paint along ~20-45% of their length (median neck 31%, shoulder 32%, hip 27%). The Warden-Generals were at 0% on
   all three. Each seam needs a collar, band, cuff, belt or crease, or a deliberate smooth skin as on Nex's neck.
7. **Plates that do not follow what they cover.** A plate laid on a limb must ride the same label or bone as the skin
   under it, and sit within ~0-3 units of it. Sol's chest plate is 0.4 units from the chest, with 82% of its vertices on
   the same bone. Ours were 0-36% on the same part, which means sliding in motion ([quoted words withheld]). Check
   `regions.json → pieces.list` for "same_part" and "closest_any".
8. **Small, finely cut props.** Real props are big and coarse (density 0.52-0.80) and committed: 2-6% of prop edge
   length in uncommitted 30-50° folds, 29-47% hard. Ours were density 1.2-1.4, with 9-16% firm folds. A weapon is a few
   large decided planes with hard edges.
9. **Uncommitted firm folds and gentle "carving" everywhere.** Keep in-paint concave folds near the real band (~3-5% of a
   region's edge length; GAP.md's whole-mesh 0.050-0.075). Warden-General IV's torso at 7.5% and legs at 6.5% are above the
   real medians (torso: A 3.2%, B 4.7%; legs: 1.9-2.2%), though Yama's torso reaches 10% (hound IV's lesson, FINDINGS 104).
10. **Tiny detail noise.** No real boss has more than 5% of its painted marks under 2 px at game size, and ours did not
    either. The measured risk is the other way: fewer, bigger marks. Check marks at 1x in the game camera, not in close-ups.

## Stage 3 · Paint / Material Gate (pointers only; PAINT.md and CLEAN.md hold the paint method)

- Dark anchor, mass and accent shares as in D5, measured by `colour_plan.py` (via greycheck).
- Paint changes on region seams (anti-pattern 6) are a paint decision as much as a mesh one: put them in the plan.
- Translucent bands as written in D8. Alpha 1-29 is near-opaque, used for Araxxor's 162 bristle cards at alpha 10.
  Alpha 254 is a refraction volume, not a visible material: the client shifts the pixels behind it one pixel left.

## Stage 4 · In-Scene and Motion (unchanged: FINDINGS 109's in-scene renders with a player yardstick)

Add: check the stand frame from eight yaws at the game camera (`proportions.py` writes `coded-yaws-NAME.png`), and check
that no yaw loses the head unit or the secondary read.

## What these rules do NOT cover

- Animation choreography, effects outside the model, arenas, sound: AUTHORSHIP.md, FIGHTS.md, EFFECTS*.md.
- Whether meeting these bands makes a boss good. They come from eleven real bosses and five of ours. The first boss built
  to them, judged by the owner, is the test.
