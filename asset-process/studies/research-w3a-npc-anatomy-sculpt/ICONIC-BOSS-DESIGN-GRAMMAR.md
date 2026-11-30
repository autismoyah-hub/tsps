# Iconic OSRS boss design grammar (W3-A, Sub-Study 3)

2026-11-29. Board: `render/research-w3a-npc-anatomy-sculpt/board-03-cool-boss-design-grammar.png`.
Data: `data/grammar.json`, `data/grammar-corr.json`, `data/form-audit.json`. Scripts: `w3_grammar.py`,
`w3_grammar_corr.py`, `board03.py`.

**These are design hypotheses, drawn post hoc from 20 real bosses (23 measured) and our 14 owner-graded builds. All are
UNTESTED until the owner judges an asset designed to them.**

## What was measured

All measures are taken on native hero renders (yaw 1850, pitch 110, object 480 px) and on the posed meshes.

| measure | definition | relation to the owner's grade |
|---|---|---|
| detail concentration | share of interior edges in the densest 20 % of 16 px cells | humanoids ρ +0.68 (n = 6), pooled +0.46 (n = 14); both not significant |
| interior edge density | inner Canny edges / figure pixels | humanoids ρ −0.52, pooled −0.35; not significant |
| head clear of outline | Board 01 | side view ρ +0.93 within humanoids |
| head hidden | Board 01 | front and side views ρ −0.93 within humanoids; 3/4 view −0.46 |
| head contrast | L* step between the head and a 12 px ring around it | humanoids ρ +0.62 (n.s.); real humanoid median 11 L* (n = 8); Kaelith v5 0, v2 35 |
| accent clusters, hook dominance | chroma > 30 or L* > 72 blobs | **no relation** (ρ −0.28 to +0.37, n.s.): a null result |

Real ranges (p10 / p50 / p90):

- Detail concentration: 0.39 / 0.48 / 0.57 (all bosses); 0.39 / 0.43 / 0.54 (humanoids).
- Edge density: 0.062 / 0.084 / 0.112.

Kaelith v3, v4, v5 and Arm A sit at 0.32–0.38 concentration, with edge density up to 0.129. Kaelith v1 and v2 sit at
0.48–0.51.

## OSRS boss concept and silhouette design laws (UNTESTED)

### L1. One idea, one hook

Every real boss reads as one sentence:

- a scorpion with a tail arc;
- an armoured gladiator with spear and shield;
- a hooded fire queen;
- a leviathan rising from the water.

Kaelith v5 carries horns, crown, pauldrons, cape, halberd and chest gem: six ideas, none of them dominant.

The hook is a **shape**, not a colour. Accent count and accent dominance did not relate to the owner's grades.

### L2. The head is the focal point, and it breaks the outline

For humanoids:

- Never cover the head with a weapon, collar, crown or pauldron.
- Give it a clear brow, jaw and eye silhouette, and a value step to its surround (real median about 11 L*).

For creatures:

- Carry the head out of the mass on a neck. Vorkath's reach is 0.39 of its length; Vaelgor v3's is 0.30, and its head is
  walled in by wing slabs.

Exceptions exist (Yama, Tekton), so this is a strong default, not an absolute.

### L3. Focus the detail and leave rest zones

- Detail sits in 2–3 zones (head, hook, weapon), with quiet dark planes between them.
- Busy uniform detail everywhere is the signature of our Clearly-below humanoids (concentration 0.32–0.38 against a real
  p10 of 0.39).

### L4. A commanding, open stance with a ground anchor

- Weight low and wide.
- Weapon held to the flank or planted, never diagonally across the body or face. Kaelith v4 and v5's retained guard
  crosses the face in profile.
- An asymmetric hero line.
- Negative space between limbs and body that reads at 1× (see-through holes, side view: ρ +0.83 within humanoids).

### L5. One continuous sculpted body, with armour fitted into it

- Real bosses: median 2 skins; main skin median 99 % (humanoids 94 %); air slit at or below 21 %.
- Use P4 (Board 02).

### L6. Proportion before polygons

Length/height, neck reach, wing fold and head size are concept decisions. No audit number or surface pass rescues a
squat, neckless mass.

## Owner Concept Gate (proposed checklist, UNTESTED)

Pass it **before** any 3D polygon is made. The owner signs [quoted words withheld].

1. **Identity.** Name the one-sentence identity and the ONE silhouette hook.
2. **Turnaround.** Lock front, side and 3/4 drawings at one scale, with a player figure for size. Write the front, side
   and top extents as numbers: they become the P3 cage lock.
3. **1× silhouette test.** Black-fill the silhouette at about 1× (in-game size). The hook and the head should read with
   no colour, and a stranger should be able to name the creature type.
4. **Head plan.** Draw the brow, jaw and eye shapes. The head breaks the outline in 3/4 and in profile, and nothing
   crosses it in the idle pose.
5. **Stance.** Draw the idle pose: weapon to the flank or planted, ground contact wide, negative space between limbs and
   body visible at 1×.
6. **Focal map.** Mark the head, the hook and one secondary accent. Everything else is a quiet dark rest zone. Name the
   W1-A archetype.
7. **Construction plan.** Decide which parts are one continuous skin and which plates are welded on (P4); nothing floats.
   Set a triangle budget per region, with the head at 2–4× body density.
8. **Real-boss line-up.** Show the concept beside at least 3 real bosses of the same archetype, at 1× and 3×.

## Not established

- Whether the owner agrees that these laws describe "cool" versus "ugly". The evidence is correlational and small.
- Colour and palette laws: W1-A covers these. Here, accent metrics showed nothing.
- Motion: already graded Yes on all three bosses.
