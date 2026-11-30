# CONCEPT-RULES: hero concepts that read OSRS (answering sitting 2026-11-30-h)

The owner on Quiver v3: **[quoted words withheld]** (design itself [quoted words withheld]). Every rule here is **UNTESTED**:
none has produced a concept the owner has judged. Image generation is used only when a brief says so (AGENTS.md
rule 7); the private renders named below go only to the image service the method already uses (rule 6).

## 1. Why the Quiver v3 concept did not read OSRS (looked at side by side with Dizana's quiver 28951)

`render/hd-original-meridian-quiver-v3-stage1/hero-concept.png` against the client render of 28951
(`render/tools-blender-craft-proof/quiver-v3-paint-ab.png`, row H):

| the concept had | OSRS (client render of 28951) has |
|---|---|
| soft studio lighting: ambient occlusion in every corner, a soft shadow under each collar, a lit gradient across each facet | one near-horizontal light, no shadows, no AO; tone changes are PAINTED face colours (PAINT-STUDY 2.0) |
| a bulky plate-armoured knight with a faceted helm: not the game's player | the standard player figure: small blocky head, stubby limbs, red shirt in the review rig |
| charcoal on charcoal on gunmetal, one gold accent, everything dark (our build: 41% of the area under L 20) | a saturated mid-value field (blue, HSL 36, 4, 33), a red and gold sun emblem, gold trim; dark under 2% of area |
| abstract modern geometry: a diamond in a V, crisp machined bevels, perfect symmetry | a readable MOTIF (a sun) painted across the main surface; the shape is a simple tapered tube |
| detail at a scale the game cannot draw (thin collar lips, 1-unit chamfers) | few, chunky forms; the emblem is a few large faces |
| the quiver nearly a third of the figure's height, sticking above the head | a quiver tucked to the back, fletching just over the shoulder |

In short: it was a **generic stylised low-poly render**, a different art style with different light, a different body
and no OSRS motif. Each row is a fixable instruction (below), not a matter of taste.

## 2. Rules (UNTESTED)

C1 **Start from a client render, not from text.** Attach, in this order: (a) the client render of the STANDARD
player at the review camera (craft_pose, pitch 128, distance 984, 3x lens, the hero yaw) wearing a real item of the
same function (for a quiver: Dizana's quiver 28951 and Ava's assembler 22109), (b) the same pose with nothing in the
slot, (c) the 1x game-zoom render of (a). Make the concept by EDITING image (b) ("images/edits" with (b) as the base),
so the body, camera, light and pixel scale are the game's. Text-to-image concepts are not used for equipment.

C2 **Give every attachment a role in the prompt**, as the best study did: "Image 1 is genuine OSRS client render of
<item>: STYLE AND SCALE EVIDENCE ONLY, not a design to copy. Image 2 is the base to paint the new item onto. Image 3
shows the size it must read at."

C3 **Name the game's look in the prompt**: "one flat colour per face, no gradients inside a face, no shadows, no
ambient occlusion, no specular highlights, no rim light, no texture noise; chunky planar forms of 4 to 12 faces per
part; shading is painted as darker and lighter flat faces; old 3D game, 2004-era low-poly; the item must be readable
as the same silhouette when shrunk to the size of image 3."

C4 **Forbid what failed, by name** (the best study's "forbidden" list): "no knight armour on the body, no helmet, no
change to the player; no glossy or brushed metal; no charcoal-on-charcoal; no thin trims under one finger-width at
this scale; no perfect machined symmetry; no modern stylised (Synty-style) low-poly look".

C5 **Palette and value from the measured band, written into the prompt as words**: one saturated MID-VALUE main
colour field (not black), one or two accent colours, metal neutral; dark areas small. Equipment medians to aim at
(PAINT-STUDY 2.1, JAGEX-CRAFT P4): main material mid-value, at most two hue families plus neutral metal.

C6 **One motif.** Real top gear carries an emblem or painted motif across the main surface (Dizana's sun, Justiciar's
star, Torva's chevrons). The concept must show the motif as a few LARGE faces of a contrasting colour, big enough to
read at 1x (a 3 x 3 native-pixel patch, JAGEX-CRAFT P5).

C7 **Scale and fit in the concept itself.** The new item occupies about the same screen area as the real one in
image (a) (+- 25%), sits where it sits (back, hip, shoulder) and keeps the head and fletching relationship.

C8 **Check before freezing** (look, then measure): place the concept beside image (a) at 100% and shrunk to the 1x
footprint; a reviewer who did not make it answers three questions in words: (1) could this be a screenshot of the
game? (2) is it the standard player? (3) does the item read at 1x? Any "no" = regenerate with that row of section 1
fixed. Record prompt, attachments and hashes in a receipt. One candidate is frozen as the authority; no AI turnaround
sheets (method rule: every other view comes from the Blender model).

C9 **Bosses**: the same, with the client NPC render in its arena (`research-jagex-craft/inscene_boss.py`) of two real
bosses of the same body plan as image 1, a player for scale, and the arena empty as the base. Kragox (graded Strong)
was built from a concept that already read as a game creature; keep that.

## 3. Copy-paste prompt skeleton (equipment)

```
Image 1: genuine Old School RuneScape client render of the standard male player wearing <REAL ITEM, ID> at the
review camera. STYLE AND SCALE EVIDENCE ONLY - do not copy its design.
Image 2: the same player and camera with the <SLOT> slot empty. EDIT THIS IMAGE: add the new item to the player.
Image 3: Image 1 at the game's default zoom: the new item must still read as one clear shape at this size.
Design: <one paragraph from the brief: function, structure, the motif, where it sits>.
Look: exactly the game's engine - one flat colour per face, no gradients inside faces, no shadows, no ambient
occlusion, no specular or rim light, no texture noise; 4-12 chunky planar faces per part; shading is painted as
darker and lighter flat faces. Palette: one saturated mid-value main colour, <accent> accents, neutral metal; small
dark areas only. The motif is a few large faces in a contrasting colour.
Forbidden: changing the player; armour or helmets on the player; glossy, brushed or PBR metal; charcoal-on-charcoal;
trims thinner than a finger at this scale; machined perfect symmetry; modern stylised low-poly looks.
Output: the edited Image 2 only, same size and camera.
```

## 4. Limits

- One judged concept (Quiver v3) and one comparison item; the diagnosis in section 1 is mine, from looking, and has
  not been confirmed by the owner beyond their one sentence.
- Whether image-edit concepts on a client render come out cleaner than text-to-image ones is untested here: no image
  was generated in this work (no brief authorised it).
