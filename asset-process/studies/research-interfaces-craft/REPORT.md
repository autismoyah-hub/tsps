# REPORT: research track #4, interfaces and HUD craft (2026-11-28)

**Status: nothing here is accepted.** Every rule and builder default is UNTESTED until the owner judges an
interface built with it. All work is inside `studies/research-interfaces-craft/` and
`render/research-interfaces-craft-proof/`. Checked by file times after the run: no file in `tools/`,
`studies/research-interfaces/`, any `builds/iface-*` folder or `studies/research-items/` was modified.

## What exists now

| File | What it is |
|---|---|
| `ui_study.py` | Measures 18 real panels and runs the census over 973 drawn states. Outputs `study/study.json`, `study/STUDY-TABLES.md` and the boards `study/board-study-a.png`, `-b.png`. |
| `INTERFACES-CRAFT.md` | Forensic diagnosis of the blind-rebuild failures, and the measured vocabulary, typography, rhythm and HUD grammar. |
| `osrs_ui.py` | The composable builder: Window, Inset, Well, Button, IconButton, TabBar, ItemGrid, Table, StatBar, BossHud, Label, VStack/HStack/Grid/Fixed/Place/Spacer/Icon. It emits the component form that iface.py, ifgate.py and to_tsps.py take. |
| `uicheck.py` | The craft and layout checker. `--calibrate` writes `calibration/CALIBRATION.md` and `calibration.json`. `calibration/make_antipatterns.py` makes the two synthetic bad panels. |
| `uilib.py` | Shared plumbing: exact rendering, item icons drawn by the client's own icon function (`research_items.exe icons`, item_icon.rs) with stack numbers drawn as item_icon.rs draws them, the board maker and the TSPS conversion. |
| `proof1_rebuild.py` + `proof1/` | Proof #1. Output board: `render/research-interfaces-craft-proof/proof-rebuild-ab.png` |
| `proof2_eclipse.py` + `proof2/` | Proof #2. Output boards: `render/research-interfaces-craft-proof/proof-eclipse-sanctum-ui.png` and `-1x.png` |
| `selftest_osrs_ui.py` (`.log`), `proof-uicheck.log` | Verification logs |
| `INTERFACES-CRAFT-GUIDE.md` | The Stage 1-4 author handbook |
| `peek.py` | Dumps a real panel's drawn components (study helper) |

## Results

**Diagnosis.** In v1 the blind rebuilds failed on missing constructions, not on taste:
- thin-box edge offsets (648);
- contents drawn over a frame (648);
- a guessed translucency (648);
- an unnamed emphasis colour (648);
- a frame family missing from the rules: the grey tile tab (383);
- a wrong button-label rule (383);
- the 239 HUD colour where TSPS runs 242 colours (303).

After v2 turned everything into recipes, the only residue in the held-out rebuilds was icon identity, which a rules
sheet cannot carry, plus one nested-frame ordering case (422). Full table: INTERFACES-CRAFT.md section 1.

**Study findings that correct the brief:**
- The OSRS modal frame is the **steel** border 310-315/172/173 (26 of 28 exact panels), not "stone". Stone 2.3
  is the exception.
- **c8aa64 is not an interface colour.** It appears in none of the 973 states. Parchment text is ebd5b2.
- **Boss HUDs have no semi-transparent backdrop.** 303 and 596 are opaque, a 1px 191511 frame around an opaque
  897 well. 413 sits at transparency 255 until a script fades it in.
- The census measured revision 239; the per-panel measurements are cache-242 states, the revision TSPS runs and
  the harness draws.

**uicheck calibration:**

| Set | Result |
|---|---|
| 28 TSPS-exact modal panels + 303 | **0 FAIL** |
| The three v1 failures | **FAIL on their real defects**: 648 thin-edge offsets and draw order; 383 wrong family backing under the guessed tab; 303 off-palette green 009500 |
| v2 held-out rebuilds | 0 FAIL |
| O1 HUD | 0 FAIL |
| Synthetic anti-patterns | 10 FAIL and 2 FAIL |

It does **not** catch the 648 emphasis colour or the 383 label style, because those are legitimate in other
panels; only the pixel gate against the real panel catches them.

**Proof #1** (`proof-rebuild-ab.png`): 648, 383 and 303 rebuilt with osrs_ui only. Inputs were the facts on their
v2 rules sheets (sizes, strings, line pitch, emphasis colour names, band line, well transparency); no ifkit call
and no raw coordinates beyond the sheet's tab rectangle.

| Panel | v1 blind rebuild, same gate | osrs_ui rebuild | Gate lines |
|---|---|---|---|
| 648 | 10,599 px differ | **0 of 50,540 px** | every line PASS, every region matched |
| 383 | 957 px differ | **0 of 147,136 px** | every line PASS, every region matched |
| 303 | 1,253 px differ | **0 of 5,920 px** | every line PASS, every region matched |

uicheck on the osrs_ui versions: 0 FAIL (383 keeps the same margins WARN as the real 383, because the tab sits in
the title bar).

**Proof #2** (`proof-eclipse-sanctum-ui.png`, `-1x.png`):
- **Eclipse Sanctum boss HUD.** Two 303 blocks (Kaelith, Vaelgor), a Solar Charge meter in 413's meter grammar
  with an icon badge, and a phase/timer footer; 178x115 drawn, in three states (idle, mid, low).
- **Eclipse Sanctum reward chest.** CoX's 260x220 steel window, a 5x2 grid at the inventory pitch, a white
  "Total Value" line and the bin/coins/sack buttons at exactly CoX's positions.
- **uicheck: 0 FAIL, 0 WARN on all five builds.**
- `ifgate original`: PASS for both chests and the mid/low HUDs. FAIL for the idle HUD, a known limitation: at
  full HP the red base is covered, so the gate's [quoted words withheld] check finds no red. The real 303 at full HP
  would fail it the same way.
- All five convert with to_tsps (`proof2/*-tsps-widgets.json`).

## Visual inspection: what is worse than the reference

**proof-rebuild-ab.png.** The rebuilds are pixel-identical to the real panels as drawn; there is nothing to
critique visually. The magenta diff column is empty.

**proof-eclipse-sanctum-ui.png, HUD:**
- **Size.** At 178x115 it is far bulkier than 303 (148x40). Only ToB's HUD 28 (120x106, not drawn here) is
  comparable. Two full 303 blocks repeat the bar chrome. A real duo fight might use one box with two thinner
  bars; I did not measure such a HUD.
- **The orange "Solar Charge" label** reads louder than anything in 413, which has no text at all. The 16px orb
  badge (sprite 43, a spellbook icon) is my choice, not a measured HUD convention. At meter 0 the dark meter is
  nearly invisible.
- **The white footer** ("Phase II ... 0:42") is a plausible style but not measured; no real phase timer was
  studied.
- **Bars and names** match 303 exactly in construction, so they look like 303.

**proof-eclipse-sanctum-ui.png, chest:**
- The frame, title and buttons are identical in construction to CoX/ToA/ToB.
- **The empty band between the "Total Value" line and the buttons** is where the real chests put a model; ours has
  none. Iface.py cannot draw models, so the real ones look empty on the board too.
- The "Total Value" line follows Colosseum's white p12 style; whether the value should take an emphasis colour is
  unmeasured.
- **The loot icons are real-game stand-ins** (coins, runes, noted bones/bars/logs, Zulrah's scales, draconic
  visage). They are drawn by the client's icon function, with stack numbers in item_icon.rs's colours (yellow;
  "184K" white). No Eclipse Sanctum items exist yet.

**At 1x** (`-1x.png`) the chest reads as a standard OSRS chest panel. The grid is centred, with 18px side gaps.
The CoX chest it sits beside fills its body with models instead.

## What I checked, and what I did not

**Checked:**
- every proof JSON with uicheck and with ifgate (rebuild pixel gate or original checks);
- the TSPS conversion of every proof;
- the builder's refusals (`selftest_osrs_ui.log`, which also caught and fixed one builder bug: `Fixed` passed its
  parent's size through and let an oversized button label in);
- every board, by eye.

**Not checked:**
- **Nothing was opened in the TSPS client in this run.** The delivery channel is proven only for the earlier
  modal (148).
- Mounting a HUD overlay, per-tick updates and server-filled item grids are unproven (DELIVERY.md).
- Hover states, script-driven states, tab active/inactive art and scrollbars in osrs_ui (scrollbar 9 exists in
  INTERFACES.md but has no builder yet).
- The stone window variant was not drawn in a proof.

## Honest limits

- **Proof #1 uses SEEN panels.** INTERFACES.md v2 was revised on 648, 383 and 303, and v2's own self-test already
  rebuilt them at 0 px with ifkit. Proof #1 therefore shows that osrs_ui's composable defaults reproduce them
  without hand coordinates, and that uicheck flags the v1 defects. It does not show that rules generalise to
  unseen panels. That needs a new held-out draw built with osrs_ui by an author who has not seen the panels.
- **uicheck is calibrated on 29 real panels**, 6 of them held out of the palette census. Its FAIL rules are the
  ones that never fire on those and that catch a known failure. A real panel outside that pool could trip the
  palette FAIL with a one-off colour (`osrs_ui` has `unlisted_ok`; say why in the report when it is used).
- **The ifgate `differ` bug.** `ifgate.gate_rebuild` returns a `differ` count that a later loop overwrites. The
  share line is correct, and proof1 recomputes the count from it. ifgate.py was not modified; this note is for its
  owner.
- **Badge and dimensions are design choices.** The HUD's icon badge, its 180px width and its 40px block pitch are
  choices, not measurements.

## Departures from the method

- **No owner-judged interface verdicts exist except one.** Sitting 2026-11-30-b answered "HUD reads as the game's
  own: Yes" for the encounter HUD. This track therefore uses the TSPS-exact real panels as the reference, per rule 2.
- **The proofs were rendered with iface.py, not captured from the TSPS client.** iface.py is the harness's exact
  renderer, 0 px against TSPS on the 28-panel pool, but it is not the client itself.
