# OSRS interfaces: forensic diagnosis and craft study (research track #4)

Private to this machine. Every rule here is **UNTESTED** until the owner judges an interface built by it. Numbers
come from `ui_study.py` (`study/study.json`, `study/STUDY-TABLES.md`, boards `study/board-study-a.png`, `-b.png`),
`uicheck.py --calibrate` (`calibration/CALIBRATION.md`) and the existing harness in `studies/research-interfaces/`
(read only; nothing there was changed).

What was measured, exactly:
- **Per panel:** 18 curated real interfaces, drawn by the existing exact renderer (`iface.py`, a port of the
  tooling client's software path) on cache 242 (what TSPS runs) with TSPS's blend. All 17 modal panels are in the
  pool of 28 whose drawn state equals the TSPS client's own capture pixel for pixel
  (`research-interfaces/tsps/modal/compare.json`). The HUD is HPBAR_HUD 303 in its live 242 state, captured from TSPS.
- **Census:** all 973 drawn states of revision 239 (`state/*.jsonl`, the tooling client's state after onLoad):
  9,277 visible texts and every sprite, rectangle and item slot.
- **Static only:** INFERNO_HP_HUD 596 and NIGHTMARE_TOTEMS 413, in their cache-239 state with onLoad not run.
  These two are not TSPS-verified.

## 1. Forensic diagnosis: why the blind rebuilds failed

There were two rounds of blind rebuilds (`builds/iface-rebuild-*`). The v1 round rebuilt 648, 383 and 303 from
INTERFACES.md v1 and failed all three. The v2 round rebuilt six held-out panels from INTERFACES.md v2. Its
outcomes: 156, 302 and 4 PASS at 0 pixels; 206 and 868 FAIL with 0 pixels wrong outside the icons; 422 BORDERLINE.
The causes below are traced from each `REPORT.md` and from `research-interfaces/CHANGES.md`, then re-checked by
running `uicheck.py` on the returned JSON.

| Panel (round) | Gate result | Exact defect | Category (the brief's list) | Root cause |
|---|---|---|---|---|
| 648 TARGET_STREAKS (v1) | FAIL, 10,599 px (20.97%) | Thin-box edges placed at (32,-13)/(-13,32). The real ones sit at (16,-13)/(-14,16) and run under the corners. | 9-slice frame offsets | Rule silent: v1 said "3px strips at 13/17 offset" and gave no rectangles. |
| 648 (v1) | (same) | Translucent light well drawn after the thin frame, covering 1px of each edge strip | Parent/child draw order | Rule silent on draw order. The real panel draws contents before the frame pieces. |
| 648 (v1) | (same) | Well transparency guessed. The real value is exactly 125. | Palette/translucency | Rule wrong: v1 said [quoted words withheld]. The real rule is opaque unless stated. |
| 648 (v1) | (same) | "Total:" should be light orange ffb83f on an orange label | Colour palette | Neither rule nor sheet named emphasis colours. |
| 383 GE_HISTORY (v1) | FAIL: borders 10/19, 957 px | The "Exchange" tab was guessed as a medium-bevel box over a 297 backing. The real tab is the grey tile family 1141-1149. | Sprite IDs / 9-slice family | The family was missing from v1 (the census later found it on 72 boxes in 32 groups). |
| 383 (v1) | (same) | Tab label in p12 white; the real label is p11 orange | Font ID / colour | Rule wrong: v1's [quoted words withheld] holds for script 3746's buttons only (10 uses). |
| 303 HPBAR_HUD (v1) | FAIL, 1,253 px (21.17%) | Bar green 009500 (the 239 colour); TSPS's 242 scripts set 00c800 | Colour palette (revision) | v1 gave the 239 colours; the live HUD runs 242 run-time colours. |
| 303 (v1) | (same) | Name and value text boxes 1-2px off; value shadow unknown | Anchors / text shadow | Rule silent on text boxes and on the value's shadow. |
| 206, 868 (v2) | FAIL, but 0 px outside icons | Icon pictures (lettered on the sheet) not identifiable | Sprite identity | Undecidable by design: a rules sheet names icons only by letter. |
| 422 POH_VIEWER (v2) | BORDERLINE, 1,624 px outside icons in round 1, 0 in round 2 | A nested titled box shares the outer frame's edges. The sheet's single draw rank could not say which drew on top. | Parent/child anchors | The sheet format cannot express [quoted words withheld] for nested frames. |
| all of v1 | - | The gate scored a rectangle wholly covered by another; per-region failures were not attributed | Tooling | Fixed in gate v2. |

**Diagnosis in one line.** The blind rebuilds did not fail on taste. They failed because the rules gave
*conventions* (fonts, colours, families in words) where the authors needed *constructions* (each piece's sprite,
rectangle, tiling and draw order). Where a construction was missing (thin-box offsets, the tab family, draw
order, emphasis colours, run-time HUD colours), each author guessed and missed by a few pixels or one colour,
and a pixel gate turns that into a FAIL. When v2 wrote every construction as a verified recipe, the held-out
rebuilds came back exact everywhere except icon identity, which no rules sheet can carry.

None of the brief's other suspects caused a failure. Scrollbars, close buttons, item-slot grids and the main font
choice were right in every blind rebuild (font by letter size was exact for 26 of 26 strings).

**What this means for authoring.** The fix is not more prose rules. It is to never let an author write raw
coordinates: authors compose recipes that are already verified (`osrs_ui.py`), and a checker catches the exact
classes of miss above (`uicheck.py`). Section 6 shows that uicheck flags each v1 defect on the v1 JSON.

## 2. Frame and border sprite vocabulary (measured)

- **The modal frame is the titled steel border, not "stone".** 26 of the 28 TSPS-exact panels use steel; one uses
  stone 2.3 and one has neither (468). The pieces, in draw order: backing 297 at (1,1,W-2,H-2) tiled; corners
  310/311/312/313 (25x30); edges 172 left (-15,30,36,H-60), 315 right (W-21,30,36,H-60), 314 top
  (25,-15,W-50,36), 173 bottom (25,H-21,W-50,36); divider 2546 at (5,14,W-10,26); close 535 at (W-29,6,26,23).
  INTERFACES.md 2.1 verifies this on 245 boxes in 220 groups. The study pool agrees: the close button is at
  (W-29, 6, 26, 23) in 25 of 28 panels, which is an inset of 3px from the right edge and 6px from the top.
- **Inner boxes in the exact pool:** light bevel 929-936 with a 1040 backing (18), grey tile 1141-1149 (9), steel
  inner 2.2 (5), red tile (1), thin 991-994 (1).
- **Reward chests** (ToB 23, CoX 539, ToA 771, Colosseum 246) share one pattern. The panel is a steel window
  (240x220, 260x220 or 300x274); the chest model and the server-filled item layer sit in the body. Along the
  bottom are three icon buttons: slot back 170 (36x36) carrying a 29x22 icon, 1235 bin at (+3,+7), 1227 coins at
  (+4,+7) and 1226 sack at (+2,+7). The bin is flush left at content x 0; the other two are flush right with a 4px
  gap, in the bottom 36px of the content box. Moons 868 uses back 761 (40x40) with the icon at (+5,+9).
- **Wells:** 297 backing, 1040 light, 897 dark, 1545 beige; always tiled from their own corner. Across all states,
  sprite transparency is 0 for 17,557 uses. Translucent wells use 100, 120, 125 or 150.
- **Never hand-drawn:** in 26 of the 28 exact panels, opaque flat fills cover 0% of the panel. Bodies are tiled
  backings, never flat rectangles. Flat filled rectangles appear only as bars (9-21px tall) and as highlights at
  transparency of 200 or more.

## 3. Typography and colour (measured)

- **Fonts:** p12_full 495 (5,683), p11_full 494 (1,705), b12_full 496 (1,224), q8_full 497 (546). Together these
  four are **98.7%** of visible text; the remaining 1.3% are 645, 764, 5608, 5676 and others.
- **Font roles:** steel titles are b12 ff981f with shadow, centred both ways in (6,6,W-12,24): 24 of 26 titled
  panels in the pool. Button labels in the pool: p12 orange shadowed, centred (7) or centred-top (6); p11 orange
  centred-bottom (6) or centred (2); p12 7f7f7f (5, a disabled state). HUD name and value are p11. Dialogue is q8.
- **Shadow (1px black, down-right).** Light text almost always has it:

  | Colour | Share with shadow |
  |---|---|
  | orange ff981f | 98.7% (2,623 of 2,658) |
  | white ffffff | 99.8% |
  | red ff0000 | 99.9% |
  | grey 9f9f9f | 99.3% |
  | yellow ffff00 | 100% |
  | gold ffcc33 | 100% |
  | parchment ebd5b2 | 100% |

  Dark text has none: 403020 is 0 of 38. Black 000000 is mixed (31%, depending on whether it sits on parchment or
  on stone).
- **Palette constants:** orange ff981f (title and default label), white ffffff, red ff0000, yellow ffff00,
  light orange ffb83f (emphasis), off-white eaeaea (HUD values), grey 9f9f9f, 7f7f7f (disabled button label),
  parchment text ebd5b2.
- **Correction to the brief:** **c8aa64 is not an OSRS interface colour.** It appears in no drawn text,
  rectangle or line of the 973 states. Parchment in interfaces is ebd5b2, as text. `osrs_ui` refuses c8aa64 and
  uicheck FAILs it.
- **The named palette:** 127 colours, each used in at least two drawn groups (`ifpalette.py`, INTERFACES.md 12),
  plus two NIGHTMARE_TOTEMS meter colours added here (2d2b00, dbd300).
- **Text alignment over all states:** left-centre 3,928; centre-centre 2,827; left-top 1,182; centre-top 952.

## 4. Spatial rhythm and alignment (measured)

- **Title bar:** the title box is (6,6,W-12,24); the divider band 2546 is at y 14 to 40; content starts at y 40.
- **Content margins:** (10,40,10,10) exactly in 4 of 28 exact panels, and in 38 of 73 measured panels overall
  (INTERFACES.md 14). Chests use 9-10 left/right and 10 bottom. The others vary with content: lists at 5-7, a
  confirm panel centred.
- **Buttons:** the measured sizes are light bevel 130x28, 140x30, 120x30, 105x20; grey tile 80x25, 89x25, 36x36,
  57x20 (a tab). A label fills its button box (0,0,W,H), centred.
- **Item grids:** slots are 36x32 and placed by the inv_init rule (first slot flush top-left, last flush
  bottom-right). Pitch measured over 31 grids: **42x36 in 9** (inventory 149, 4x7), then 43x39 (2), 48x36 (bank),
  51x38, 53x43 (Moons, 3x2 in 143x75), 45x42.
- **Pixel snapping:** every real rectangle is whole pixels; centring rounds down (`(space - size) / 2`).

## 5. HUD overlay grammar (measured)

- **HPBAR_HUD 303** (live 242, TSPS-exact). A fill-parent root holds a 150x42 box layer at (2,25). Inside the box,
  in draw order:
  1. a 1px unfilled 191511 rectangle at (1,1,148,40);
  2. dark well 897 tiled at (2,2,146,38), **opaque**;
  3. the name, p11 ff981f with shadow, centred in (8,2,134,19);
  4. a bar layer at (3,18,144,21) holding a 191511 rim (1,1,142,19) and an inner (2,2,140,17) layer, which holds
     the c80000 red under the 00c800 green, each drawn at (0,-2,F,21) and clipped by the inner layer;
  5. the value, p11 eaeaea with shadow, centred in (0,1,144,21).
- **There is no semi-transparent backdrop in the measured boss HUDs.** 303 and 596 are opaque. 413 holds
  transparency 255 until a script fades it in. A translucent [quoted words withheld] is not the measured grammar; the crisp
  look comes from the 1px 191511 frame around an opaque 897 well.
- **Secondary meters** (NIGHTMARE_TOTEMS 413): 63x11 with a 191511 rim around a 61x9 bar, 2d2b00 base under a
  dbd300 fill. Bar heights in HUDs are 9-21px.
- **INFERNO_HP_HUD 596:** 300 wide; name p11 orange; a 16px bar cc0000 under 00cc00; value p11 black, no shadow.

## 6. What uicheck catches, calibrated

The full table is in `calibration/CALIBRATION.md`.

**Real panels.** Over the 28 TSPS-exact modal panels plus 303, uicheck gives **0 FAIL**. Seven have WARNs, each
a real exception:
- 148: inner boxes cover the frame and content starts at y 30;
- 383: the tab sits in the title bar;
- 422: backing to the edges; nested titled box;
- 92: empty title, filled by the server;
- 2: a hand-placed edge piece;
- 468: its own frame art;
- 549: title box (60,0,352,36).

**Prior failed rebuilds.** uicheck FAILs each v1 failure on its own defect:
- **648 v1, 2 FAIL:** thin-box edge pieces at the wrong offsets, and the well drawn over the frame.
- **383 v1, 1 FAIL:** the guessed tab's medium-bevel box backed by 297 instead of its family's 897.
- **303 v1, 1 FAIL:** bar colour 009500 outside the measured palette.

**What uicheck cannot catch.** The 648 emphasis colour and the 383 label style are legitimate choices in other
panels, so uicheck does not flag them. Only the pixel gate against the real panel catches those.

**Other sets:**
- The v2 held-out rebuilds give 0 FAIL, which is correct: their gate failures were icon identity, which a lint
  cannot know.
- The five O1 HUD states give 0 FAIL.
- The synthetic anti-patterns are caught: the flat-box chest gets 10 FAIL (flat body and title bar, outline
  frame, missing shadow, overlapping labels, clipped text, off-palette c8aa64/ffd700, broken sprite 99999); the
  nudged steel frame with a well drawn over a thin box gets 2 FAIL.
