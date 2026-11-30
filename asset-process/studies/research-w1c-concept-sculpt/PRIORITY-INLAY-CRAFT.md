# PRIORITY-INLAY-CRAFT · how real Jagex meshes make crisp inlays (W1-C, map topic D0.5)

**Status: every rule here is UNTESTED until the owner judges an asset built with it.** The measurements are
facts about revision-239 cache bytes; the rules drawn from them are proposals. Board:
`render/research-w1c-concept-sculpt/board-02-priority-inlay-craft.png`. Data (PRIVATE, cache-derived, stays on this
machine): `data/priority-inlay.json`, `data/inlay-rebuild.json`. Scripts: `pr_forensics.py`, `pr_rebuild.py`,
`pr_common.py`, `board02.py`, `scripts/pr_groups.py`, `scripts/pr_falsecolour.py`.

## Sample

83 real models, decoded from the cache (worn male models as the client assembles them, recolours applied; NPCs as
their combined models + recolours):

| family | n | examples |
|---|---|---|
| shields / off-hands | 13 | Avernic, Elidinis' ward (f), Dragonfire shield + ward, Ancient wyvern, Twisted buckler, Spectral / Arcane / Elysian, Malediction, Crystal, Toktz-ket-xil, Dragon defender |
| helms | 14 | Torva, Justiciar, Oathplate, Radiant oathplate, Inquisitor, Masori (f), Virtus, Ancestral, Neitiznot faceguard, Serpentine, Crystal, Armadyl, Slayer, Rune full helm |
| bodies | 9 | Torva, Oathplate, Justiciar, Bandos, Armadyl, Masori (f), Inquisitor, Virtus, Ancestral |
| back | 7 | Dizana's quiver, Infernal, Fire, Max, Ava's assembler, Mythical, Imbued saradomin |
| weapons | 12 | Twisted bow, Scythe, Shadow, Fang, Zaryte crossbow, Saeldor, Voidwaker, Soulreaper, Elder maul, Emberlight, Sunlight spear, Dual macuahuitl |
| bosses | 28 | Sol Heredit, Vorkath, Araxxor, Kree'arra, Vardorvis, Duke, Leviathan, Whisperer, Nex, Zebak, Akkha, Kephri, Ba-Ba, Muspah, Yama, Corp, Zulrah, Tekton, Amoxliatl, Scurrius, Doom, Tumeken's Warden, Branda, Hydra, Vet'ion, Graardor, Cerberus, Sire |

An **accent** is an edge-connected cluster of faces painted far brighter (L >= body median + 25 and >= 62) or more
saturated (S >= 5 and L >= body + 10) than the model's body: emblems, eyes, gems, glow cores, trim. 911 clusters.
Caveat: Infernal and Fire cape carry textured faces whose HSL is not what is drawn; their colour numbers are unreliable.

## What the cache shows

### 1. Accents are a split of the one skin, not a separate part (91%)

| family | flush inlay (< 8 deg) | bevel inlay (welded fold 8-60 deg+) | decal shell (<= 1.5 u off) | proud shell (> 1.5 u) |
|---|---|---|---|---|
| shields | 15% | 85% | 0 | 0 |
| helms | 2% | 85% | 10% | 2% |
| bodies | 4% | 94% | 0 | 1% |
| back | 52% | 46% | 1% | 0 |
| weapons | 24% | 76% | 0 | 0 |
| bosses | 11% | 78% | 3% | 8% |
| **all** | **14%** | **77%** | **3%** | **6%** |

Welded accents sit nearly flush: relief median 0.2-0.7 u on gear (p90 1.1-4.5 u), 1.4 u on bosses (p90 8.3 u).
"Bevel" here mostly means the accent sits on a small fold of the same skin (a gem facet, a trim edge), not a raised
boss. Separate shells are rare on gear and are things that really are separate (Serpentine's fangs, Inquisitor's
crest, boss teeth/eyes on Scurrius, Hydra, Amoxliatl).

### 2. Priority does not separate an emblem from its plate (96% equal)

An accent cluster carries the **same** priority as its bordering faces in 96% of clusters (shields and weapons 100%,
bosses 99%, helms 85%, bodies 81%, back 83%: the non-equal ones straddle two parts). Priority's real jobs:

| family | how priority is used |
|---|---|
| helms | interior / underside / dark slit 5 (drawn first), outer shell 6, face frame 7. Torva 5:22 6:192: its black slit is the priority-5 part. |
| bodies | torso skin 3 (+ neck and hem 2), outer plates and arms 10 (Torva 3:248 10:380, Oathplate 3:214 10:492). |
| capes | the two coincident sides of one sheet: inside 0/1 (normals away from the viewer), outside 5/6 (Infernal 0:217 5:216, Mythical 0:228 6:216, Max 1/4/5). |
| weapons, shields | one global priority 10 on 21 of 25; the other four add 11 (Malediction ward, Toktz-ket-xil, Tumeken's shadow glow) or 4 (Saeldor's translucent blade). |
| bosses | one global priority on 14 of 28 (4 typical; Kree'arra and Corp 0, Cerberus 8); the rest split body parts. NPCs are drawn with a depth buffer, so inside one NPC priority hardly matters. |

Decal pairs (a small part's face within 1 u of, and parallel to, another part's face): 1,505 on 24 models. Of these,
86% are EQUAL priority (the depth sort decides), 24% carry a per-face depth offset and 5% a higher priority.

### 3. Per-face depth offsets are rare on gear

35 of 83 models carry any (`decode_model` `depth_bias`; our encoder writes `face_flags = bias / 2`). Gear uses
0-13 faces, values 2 or 4 (Rune full helm's 8 visor faces, Oathplate chest 13, Dragon defender 12). Effect-heavy
bosses use them in bulk: Akkha 256 (layered 4 / 8 / 12), Tekton 99, Tumeken's shadow 38. They are a scenery / layered
glow tool, not how emblems are made. On a player, priority and the painter's order decide (STATE.md, 2026-11-26).

### 4. The dark collar ring is real on helms and back pieces, absent on bodies and shields

Share of an accent's bordering faces darker than the body (L <= body - 12), against the same share over the whole
model (baseline):

| family | border darker than body | baseline | lift |
|---|---|---|---|
| helms | 42% | 30% | 1.4x |
| back | 26% | 10% | 2.6x |
| bosses | 22% | 14% | 1.5x |
| shields | 22% | 26% | none |
| weapons | 21% | 25% | none |
| bodies | 10% | 26% | below |

So the brief's "1-face dark outline ring around bright emblems/eyes" holds where the accent is an eye, visor or
painted emblem on fabric/leather (helm eye slits, Dizana's sun rays), not as a universal rule. On plate bodies the
gem sits directly on body-toned steel (Torva's border is body tone).

## The rebuild proofs (pixel-checked)

Two real inlaid features, re-authored on the real mesh through **our** encoder with every technique our kit has used,
drawn by the client's own priority painter (craft_pose, standard male figure) and diffed against the real item.
Views: three 3x close views, 1x game, and walk 819 frames 0-5.

| technique | Torva platebody chest gem (16 faces, p3) | Dizana's quiver sun (26 faces, p10) |
|---|---|---|
| **inlay** (coplanar split, painted; = the real construction) | **0 px** still / **0 px** walk | **0 px** / **0 px** |
| blank (feature repainted to its border colour) | 362 / 833 | 604 / 1,526 |
| decal 1 u off the skin, same priority | 316 / 794 | 570 / 1,485 |
| decal 1 u, priority + 1 | 318 / 803 | 570 / 1,485 |
| coplanar duplicate, priority + 1 | 292 / 670 | 275 / 741 |
| proud 2 u boss with side walls | 1,772 / 4,176 | 2,088 / 5,229 |
| inlay with its border repainted to body colour | 143 / 364 | 549 / 1,501 |

Read:
- The real features are pure geometry + paint: re-encoded through our pipeline they match to the pixel.
- A floating decal 1 u off is nearly as wrong as no emblem: its own normals shade it differently and it shifts.
  0.5 u is not possible at all: coordinates are integers, the offset collapses onto the skin.
- Priority + 1 on the decal changes nothing (on a player the decal already wins the depth order).
- A raised 2 u boss is the worst by 3-5x: a raised emblem is a different object, not a crisper inlay.
- Dizana's sun owes as much to its darker red ray ring as to its gold core (no-collar costs 1,501 px walk, the same
  as deleting the sun); Torva's gem has no dark ring (364 px).

## Rules for authors (UNTESTED)

1. **Inlay = split the skin.** Cut the emblem / eye / gem outline into the plate's own faces (Blender: `inset_region`
   with depth 0, or knife the outline) and paint the inner faces. Same priority as the plate. Relief |0-1| u.
2. **No floating decals, no priority overlays** for emblems. If a shape must stand proud, it is a part: model it as
   a real step of 5-6 u (R1) with its own walls, not a 1-2 u plate.
3. **Dark ring only where the design has one.** Eyes in sockets, visor slits, painted emblems on cloth or leather:
   give the accent a 1-face ring darker than the body. Gems on plate: sit them on body tone.
4. **Priority by part, by slot.** Helms: interior / slit 5, shell 6, frame 7. Bodies: torso 3, outer plates / arms 10.
   Capes: inside 0-1, outside 5-6 (two coincident sides). Weapons / shields: 10 for every face. Bosses: one global
   priority (4) unless a part must sort under another.
5. **Depth offsets are for scenery and layered glow**, not for inlays on worn gear.

## What I did not check

- Female models, chatheads and ground models (male worn only).
- Only two features were rebuilt; both are flush inlays. A bevel-inlay rebuild (e.g. Elidinis' ward crest) was not
  done.
- The rebuild re-authors the feature on the real mesh; it does not cut a new outline into a blank plate from a
  drawing. That step (knife-cut from a concept outline) is untested.
- Inside NPCs (depth-buffered) the decal results may differ; the proofs are on worn gear only.
- Accent detection is a threshold rule; dark emblems on light plate (rare) are not counted as accents.
