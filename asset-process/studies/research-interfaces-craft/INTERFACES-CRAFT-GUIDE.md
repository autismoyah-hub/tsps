# Author guide: OSRS interfaces and HUDs with osrs_ui.py and uicheck.py

Every rule and default in this guide is **UNTESTED** until the owner judges an interface built with it. A clean
uicheck means the interface is ready to be shown; it does not mean the interface is accepted.

`P` = `{PYTHON} -I -B`. Run from
`{ROOT}/studies/research-interfaces-craft/`. The tools import the exact harness from
`studies/research-interfaces/` read-only.

## Stage 1: start from a real reference

1. Pick the real interface of the same function from the study set (`study/STUDY-TABLES.md`; boards
   `study/board-study-a.png` and `-b.png`):

   | Function | Real references |
   |---|---|
   | Reward chest | 539 CoX, 771 ToA, 23 ToB, 246 Colosseum, 868 Moons |
   | Modal / confirm | 148, 156, 4, 92 |
   | List / shop | 2, 206, 302 |
   | Tab / table | 383, 648 |
   | Boss HUD | 303 (live), 596 and 413 (static) |

2. Draw it at the size it is judged at. Use
   `P -c [quoted words withheld]` (`U.real_rgb(group)`), or open the boards.
3. Note its window size, the layout of its body and where its buttons sit. Copy that structure; do not invent a
   new arrangement for a standard function.

## Stage 2: compose it with osrs_ui (never raw coordinates)

```python
import sys; sys.path.insert(0, r'{ROOT}/studies/research-interfaces-craft')
from osrs_ui import *

# A reward chest: CoX's 260x220 window, a 5x2 grid at the inventory pitch, the chest buttons where CoX puts them
ui = Interface(30941)                                  # group 30900+; modal by default
ui.root = Window('Eclipse Sanctum', 260, 220, body=VStack([
    ItemGrid(5, 2, items=[(1004, 184250), (565, 420)], stackable={1004, 565}),
    Label('Total Value: 2,148,350 coins', 'p12', 'white'),
    Spacer(flex=1),
    HStack([IconButton('bin'), Spacer(flex=1), IconButton('coins'), IconButton('sack')], gap=4, layer=False),
], gap=4))
ui.save('my-chest.json')

# A boss HUD for the HUD pane: 303's box grammar, one 303 block per boss, a 413-style meter, a footer
hud = Interface(30940, pane='hud')
hud.root = BossHud([('Kaelith', 612, 900), ('Vaelgor', 388, 900)],
                   meters=[('Solar Charge', 7, 10, 43)], footer=('Phase II', '0:42'), w=180)
hud.save('my-hud.json')
```

### Widgets

| Widget | What it builds (recipe source) | Defaults (all UNTESTED) |
|---|---|---|
| `Window(title, w, h, body, close=True, frame='steel', pad=(10,40,10,10), extras=[])` | Titled steel border 2.1 (or `'stone'` 2.3), b12 orange title, close 535, centred in the modal | Content box (10,40,W-20,H-50). Refuses more than 512x334, or a title that hits the close button. |
| `Inset(child, family, pad, backing, header_line)` | Dark/medium/light/beige bevel, steel inner, thin (with header band), grey/red tile, two-tone | Each family's own backing. Steel and thin draw their contents before the frame. |
| `Well(kind, child, transparency)` | Tiled 297/1040/897/1545, from its own corner | Opaque, unflipped |
| `Button(text, family='dark bevel', font='p12', colour='orange', w, h=25)` | Box recipe with the label filling it, centred, shadowed | Width = label + 20 |
| `IconButton('bin'\|'coins'\|'sack', back=170\|761)` | The chest icon buttons at the measured offsets | 36x36 |
| `TabBar(tabs, active, tab_w, tab_h=20, font='p11')` | Grey tile tabs (383) | Active label white: not measured |
| `ItemGrid(cols, rows, items, pitch=(42,36))` | inv_init layer and 36x32 slot layers; declared for the gate | Items are drawn on boards by the client's icon function; in game the server fills them |
| `Table(headings, cells, header_line=27, stripes=[(y,h,tr)])` | Thin box with a header band, equal columns (648) | Headings b12 orange |
| `StatBar(cur, max, style='hp'\|'meter')` | The 303 bar (21px) or the 413 meter (11px) | Palette colours only |
| `BossHud(bosses, meters, footer, w=150)` | The 303 box. With one boss and w=150 it is exactly 303. | Blocks at a 40px pitch; rows 16px |
| `Label(text, font, colour, align, valign, line_height, emphasis)` | Text with the shadow rule; lines given with `<br>` | Refuses a box smaller than its letters |
| `VStack`, `HStack`, `Grid`, `Fixed`, `Place`, `Spacer(flex)`, `Icon(sprite)` | Layout containers | Raise `LayoutError` instead of overlapping or clipping |

### Rules the builder enforces (from the study; UNTESTED as authoring defaults)

- Fonts p11 494, p12 495, b12 496 or q8 497 only (98.7% of real text).
- Colours by palette name: `'orange'` ff981f, `'white'`, `'red'`, `'yellow'`, `'light orange'` ffb83f,
  `'off-white'` eaeaea, `'grey'` 9f9f9f, `'hud red'`, `'hud green'`, `'frame black'` 191511, and the rest of
  INTERFACES.md 12. Anything else raises. **c8aa64 is not an OSRS colour**; parchment text is ebd5b2.
- Light text gets the 1px black shadow; dark text (403020, 46320a, 800000, 0000ff, 000000) gets none.
- Frames, wells and buttons come only from the measured sprite families; there is no flat-rectangle body.
- Layout containers refuse overflow, so no widget overlaps a sibling or is clipped by its parent. `Place` (absolute
  positions, for rebuilding a measured panel) refuses overlaps unless you pass `allow_overlap=True`, because then
  draw order decides what is on top.

## Stage 3: check it

```
P uicheck.py my-chest.json my-hud.json        # exit 1 if any FAIL
P ../research-interfaces/ifgate.py draw my-chest.json my-chest.png       # pane + 3x crop
P ../research-interfaces/ifgate.py original my-chest.json --out gate-my-chest   # the existing convention checks
```

- **The bar: 0 FAIL on uicheck.** Read every WARN and either fix it or say in your report why the real panels
  justify it.
- `ifgate original` on a HUD at full HP reports [quoted words withheld], because at full HP the red is
  wholly covered and the check cannot see it. Real 303 at full HP would fail it the same way. Check a part-HP state.
- **For a rebuild of a real panel**, the pixel gate decides:
  `ifgate.gate_rebuild(group, comps, detail=True, out=DIR, board_path=...)`, as `proof1_rebuild.py` does. Read the
  share line; the gate's returned `differ` count is overwritten inside the gate.

## Stage 4: look at it, then deliver

1. Draw it next to the real reference at 1x and 3x (see `proof2_eclipse.py`: `U.render(comps, pane, items)` and
   `U.board(...)`), and say plainly what is worse than the reference.
2. Convert it for TSPS with `U.tsps_convert(json, out)`, which wraps `to_tsps.convert`. Register the result with a
   plugin (`registerCustomInterface({groupId, widgets})`, channel A in `research-interfaces/DELIVERY.md`). This
   channel is proven for a modal (PET_INSURANCE 148: 0 of 120,000 pixels).
3. Not yet proven:
   - mounting an `overlay: true` HUD into a HUD pane;
   - per-tick updates;
   - filling the item grid from the server. TSPS widgets from `to_tsps` carry `itemId = -1`; the items have to come
     from an inventory update.
4. Report: what you built, what you checked (uicheck summary, gate lines), what you did not check, and what looks
   worse than the reference. Never call it accepted.

## Verification log (this run, 2026-11-28)

```
selftest_osrs_ui.py:
  REFUSED off-palette c8aa64 | REFUSED font p14 | REFUSED label wider than its button (Button needs 151x25, given 60x25)
  REFUSED stack overflow | REFUSED 3 items in a 2x1 grid | REFUSED pitch below 36x32 | REFUSED title vs close
  REFUSED 600x300 window | REFUSED overlapping Place items | BUILT valid chest window (34 components)
uicheck --calibrate: 29 real panels 0 FAIL (7 with WARNs); v1 failures 648: 2 FAIL, 383: 1 FAIL, 303: 1 FAIL;
  v2 held-out rebuilds 0 FAIL; O1 HUD 0 FAIL; anti-patterns 10 FAIL and 2 FAIL
proof1 (gate vs real): 648 PASS 0 of 50,540 px | 383 PASS 0 of 147,136 | 303 PASS 0 of 5,920
  (v1 blind on the same gate: 10,599 / 957 / 1,253 px)
proof2 uicheck: chest empty / loot 0 FAIL 0 WARN; HUD idle / mid / low 0 FAIL 0 WARN
  ifgate original: chest PASS x2; HUD mid / low PASS; HUD idle FAIL (full-HP limitation above)
```
