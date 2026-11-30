# UI-GENERALIZATION-REPORT: osrs_ui.py on three unseen revision-239 interfaces (R6 Part B)

2026-11-28. **UNTESTED.** No owner judgment exists for any of this. A 0-pixel rebuild of a real panel means the builder
can express that panel. It does not mean an interface authored with it is good.

Script: `ui/heldout.py`. Extension: `ui/osrs_ui_ext.py`. Outputs: `ui/out/*.json` and `ui/out/results.json`.
Board: `render/research-r6-scenery-ui-mastery/board-03-ui-heldout-proof.png`.

osrs_ui.py was imported read-only from `studies/research-interfaces-craft/`; nothing there was edited.

## Held-out choice

The panels are taken from the 969 rev-239 census states, `research-interfaces/state/<g>.jsonl`. Each one is **outside
all of these sets:**
- R4's 18-panel study set;
- its v2 held-out rebuilds (156, 206, 302, 4, 422, 868);
- the 28-panel exact pool that uicheck was calibrated on;
- 303, 413 and 596 (the HUD references osrs_ui's BossHud and meter were built from).

| group | what | why it tests generalization |
|---|---|---|
| **481 TOA_HUD** | modern raid HUD (ToA 2022) | No frame at all. Sprite badges (4660, 4635–4638), white p12 text, and a 2×4 party-orb grid (2138 + 1059) at a 35 px pitch. |
| **775 TOA_SCOREBOARD** | tabbed modal (ToA 2022) | Steel window, raid-era three-slice tabs, underlines, a two-tone frame, a **scrolling** table with translucent black stripes, column rules and a scrollbar. |
| **968 MYQ6_INTEGRITY_BAR** | compact status widget | Two boxes in the 303 grammar, but with a p12 title, health red/green (not hud red/green), a "0%" value and a second timer box. |

## Method

- **Reference.** The census state is drawn by iface.py on the **revision-239** cache. In this process ifref's cache
  is pointed at 239; no file is changed. The rebuild is drawn by the same renderer and cache in a pane of the same
  size: 765×503 for the HUDs, 512×334 for the modal.
- **Pixel diff.** A pixel differs if the two drawings differ on either of two backgrounds. The area is the union of the
  pixels either drawing covers. This is ifgate's convention, re-implemented, because ifgate's targets require the
  TSPS-exact pool.
- **Pass A.** osrs_ui public widgets only. Where no widget exists, the nearest one is used or the part is left out,
  and the gap is logged.
- **Pass B.** Pass A plus the seven primitives in `osrs_ui_ext.py`.
- **Not blind.** Both passes were written **with the real component dump open**. This measures what the builder can
  *express* on panels it was not designed on. It does **not** test whether an author can reach those panels blind
  from a rules sheet. That test still needs a separate author.

## Results

| panel | pass A: osrs_ui only | pass B: + osrs_ui_ext | uicheck: real / A / B |
|---|---|---|---|
| 481 TOA_HUD | **0 of 9,148 px** | 0 of 9,148 px | 0F 1W / 0F 2W / 0F 1W |
| 775 TOA_SCOREBOARD | **103,940 of 147,136 px (70.6%)** | **0 of 147,136 px** | 1F 5W / 0F 0W / 1F 5W |
| 968 MYQ6_INTEGRITY_BAR | **742 of 10,318 px (7.2%)** | **0 of 10,318 px** | 0F 0W / 0F 2W / 0F 0W |

**Plain reading:**
- osrs_ui as it stands reproduces one of three unseen panels exactly. 481 is entirely sprites and text, which Place,
  Grid, Icon and Label cover.
- It misses the compact widget by its frame.
- It cannot express the modern tabbed scrolling modal at all: 71% of the pixels differ. Most of the area is the
  missing translucent stripes; the tabs, underlines, rules and scrollbar make up the rest.
- With seven small primitives, all three are pixel-exact.
- **Generalization of the shipped builder to unseen panels: 1 of 3.**

## Every gap found (pass A), and the primitive that closed it (pass B)

1. **No translucent filled rectangle (775).** Its 13 black stripes, at transparency 200 and 220 alternately, are
   kind-3 rects. osrs_ui's Table stripes are light-well *sprites*, a different construction. This gap alone is most of
   the 70.6%. → `Shade`.
2. **No line primitive (775).** It has two tab underlines (383023 over 5d5848) and four 494034 column rules, two of
   them starting at the "Best Times" row. → `Rule`.
3. **Tabs are the wrong family (775).** TabBar draws 383's grey tiles (1141–1149). ToA uses the raid-era three-slice
   tabs: a 20 px cap, a tiled middle and a flipped right cap, with sprites 2566/2567 inactive and 2564/2565 active.
   TabBar also makes the active label **white**. The real active label is **amber ffa82f**, which settles R4's
   [quoted words withheld] default as wrong for this family. → `ModernTabBar`.
4. **No scroll container or scrollbar (775).** R4 already listed the scrollbar as missing. The construction is:
   - a 16 px bar: 773 up, 788 down, 792 track, 790 thumb, 789/791 caps;
   - a thumb of floor(track × view / content), 192 × 224 / 299 = 143;
   - a layer with `scroll_size` whose content (299 px) overflows the 224 px view.

   Without it, Place refuses every row that crosses the view (4–8 Players). → `Scroll`.
5. **No 191511-outline box outside BossHud (968).** The 303 box grammar (1 px frame-black outline plus a dark well)
   exists only inside BossHud. BossHud hard-codes the p11 name, 40 px blocks, hud red/green and a "cur / max" value.
   968 uses all four differently. → `HudBox`.
6. **StatBar only prints "cur / max" (968).** 968 shows "0%". → `ValueBar`, a free string with base and fill by
   palette name.
7. **No overlay root except BossHud (481, 968).** A Place root draws the same pixels, but uicheck WARNs "overlay root
   does not fill its pane", correctly. → `Overlay`.

## Builder rules that real panels break

- **The no-overlap rule refuses real Jagex layouts.**
  - In 775 the text boxes are 24 px tall at a 23 px row pitch, so they overlap by 1 px.
  - In 968 the title box (y 1–24) overlaps the bar (y 22–43) by 2 px.
  - Place needs `allow_overlap=True` for both.
  - The rule is good for authoring but has to be relaxable for text boxes, whose drawn letters do not overlap.
- **The no-clipping rule refuses real Jagex layouts.** In 968, "Time Left: 5:00" sits in a 125 px box that runs 5 px
  past its 156 px parent and is clipped. osrs_ui refuses that, so I gave it 118 px. The pixels are identical because
  the text is left-aligned and short.
- **Palette: no gap.** Every colour used by the three panels is already in INTERFACES.md 12: health red cc0000,
  health green 00cc00, amber ffa82f, brown bevel dark 383023, olive grey 5d5848, 494034, and black at transparency.
- **Fonts: no gap.** p11, p12 and b12 only.

## uicheck on unseen real panels: two false alarms

- **481 real: WARN [quoted words withheld].** The ToA HUD has no frame by design, so uicheck's HUD
  rule is wrong for frameless sprite HUDs. On the rebuild this WARN is inherited, not a defect.
- **775 real: FAIL clipped-text.**
  - "5 Players" is 17 px cut, and four lines are each 28 px cut. That is what a scroll view is for. uicheck treats
    scroll-clipped content as a defect, so **uicheck FAILs a real Jagex panel**, and FAILs our exact rebuild with it.
  - Its "frame-recipe" WARN (sprite pieces outside the measured families) is the raid-era tab family, which is not in
    R4's family list.
  - **Fix suggested, not done:** exempt descendants of a layer with `scroll_size` from the clip checks, add the
    2564–2567 family, and make the frame rule apply to boxes rather than to whole HUDs.

## What I checked, and what I did not

**Checked:**
- 0-pixel diffs on both backgrounds for all three pass-B rebuilds;
- uicheck on all six builds and the three real panels;
- the board, by eye (below);
- that no file in `research-interfaces/` or `research-interfaces-craft/` changed.

**Not checked:**
- **Blind authoring.** Both passes were written from the dump.
- The **242/TSPS** form of these panels. They are not in TSPS's exact pool, so they have no TSPS capture.
- Scripted states such as hover, live HP, scroll positions other than 0, or tab switching.
- `to_tsps` conversion of the ext primitives. `scroll_size` and kind-9 lines are untested through to_tsps.
- Whether the census "0%" state with a full green bar is a real in-game state. It is what the census client drew
  before any server update.

## Visual inspection of board-03

- **Diff columns.**
  - 481: the pass A and B diffs are empty.
  - 775 pass A: the whole table body is magenta (the stripes), and so are the tab strip and both underline runs. The
    title, frame and close are clean.
  - 968 pass A: only the two frame outlines are magenta.
  - Every pass B diff is empty.
- **Pass A beside the real panels.**
  - In 775 the grey-tile tabs are visibly the wrong family: rounded grey pills instead of flat bronze tabs.
  - The 775 table is lighter, because it has no black stripes.
  - There is no scrollbar, and the table ends at "4 Players".
- **What is worse than the reference:** nothing in pass B, at pixel level.
- **Remaining gaps:**
  - the builder needed seven new primitives for three panels, so a fourth unseen panel will probably need more;
  - two uicheck rules fire wrongly on real panels;
  - none of this has been tried blind.
