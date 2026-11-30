"""board04.py -> render/research-w3a-npc-anatomy-sculpt/board-04-paradigm-pilot-fortis.png   UNTESTED.
The P4 pilot (Ashen Sand-Wyrm) in the Fortis Colosseum beside real Vorkath / Sol Heredit / our Kragox and beside our
Vaelgor v3 / Kaelith v5: played 1x frames (native), native 3x crops (same camera, 3x samples), the pilot's own turnaround
(client painter, native) and Blender wire / clay, measured table, honest assessment."""
import json, subprocess, sys
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import w3lib as W, boardlib as BL
from boardlib import font, fit, INK, INK2, DIM, BG, PANEL, VCOL

AR = HERE / 'work/arena'; S = HERE / 'work/shoot'; BLD = HERE / 'work/bl'
fz = json.loads((HERE / 'data/fortis.json').read_text())
pa = json.loads((HERE / 'data/pilot-audit.json').read_text())
fa = json.loads((HERE / 'data/form-audit.json').read_text())
gr = json.loads((HERE / 'data/grammar.json').read_text())
# W1-A surface audit (read-only tool) on the pilot
sa = subprocess.run([W.PY, '-I', '-B', str(W.B / 'research-w1a-surface-palette/surface_audit.py'), str(HERE / 'pilot/pilot.bin'), '--cls', 'boss'],
                    capture_output=True, text=True, cwd=str(W.B / 'research-w1a-surface-palette')).stdout
(HERE / 'data/pilot-surface-audit.txt').write_text(sa)


def grammar_of(path):
    im = Image.open(path); fig = W.mask_of(im)
    a = cv2.cvtColor(np.asarray(im.convert('RGB')), cv2.COLOR_RGB2LAB).astype(float)
    L = a[..., 0] * 100 / 255
    edges = cv2.Canny(np.clip(L * 2.55, 0, 255).astype(np.uint8), 40, 100) > 0
    edges &= cv2.erode(fig.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    cells = []
    for y in range(0, fig.shape[0], 16):
        for x in range(0, fig.shape[1], 16):
            f = fig[y:y + 16, x:x + 16].sum()
            if f > 64: cells.append((edges[y:y + 16, x:x + 16].sum(), f))
    cells.sort(key=lambda t: -t[0] / t[1]); top = cells[:max(1, len(cells) // 5)]
    return dict(detail_conc=sum(e for e, _ in top) / max(sum(e for e, _ in cells), 1), edge_density=edges.sum() / fig.sum())


pg = grammar_of(S / 'pilot-hero.png')
Wd = 3360
B = Image.new('RGB', (Wd, 7000), BG); D = ImageDraw.Draw(B)
y = BL.header(D, Wd, 'Board 04 — Live Fortis Colosseum pilot of the winning paradigm (P4): "Ashen Sand-Wyrm"',
              ['Drawn by the client\'s own map loader, actor path and software painter (arena_view, classic mode, revision-239 cache + a private packed copy). '
               '1x = played focal 256, native pixels. 3x = the SAME camera with 3x canvas and focal: three times the samples, NO upscaling.',
               'Real Vorkath and Sol at stand frame 0; Kragox and Vaelgor v3 at their own stand sequences; Kaelith v5 (weighted rig) as its stand-frame-0 pose '
               'written as a static model (lit on posed normals); the pilot has no animation yet (bind pose).',
               'The pilot is a RESEARCH PILOT, not a submission: UNTESTED, unjudged, unrigged. Nothing here is acceptance.'])
# ---------------------------------------------------------------- 1x frames
D.text((30, y), 'Played 1x (native, not enlarged): scene A — Vorkath | PILOT | Sol Heredit | Kragox (Strong)        scene B — Vaelgor v3 | PILOT | Kaelith v5', fill=INK, font=font(24, True)); y += 40
a1 = Image.open(AR / 'A-1x.png'); b1 = Image.open(AR / 'B-1x.png')
ca = a1.crop((150, 40, 1450, 400)); cb = b1.crop((330, 40, 1130, 400))
B.paste(ca, (30, y)); B.paste(cb, (30 + ca.width + 30, y))
y += ca.height + 24


def crops(scene, order, y, title):
    D.text((30, y), title, fill=INK, font=font(26, True)); y += 42
    img = Image.open(AR / f'{scene}-3x.png'); boxes = fz[f'{scene}-3x']['boxes']
    x = 30; hmax = 0
    pieces = []
    for who in order:
        b = boxes[who]; pad = 18
        c = img.crop((b[0] - pad, max(b[1] - pad, 0), b[2] + pad, b[3] + pad)); pieces.append((who, c))
    tot = sum(c.width for _, c in pieces) + 24 * (len(pieces) - 1)
    sc = min(1.0, (Wd - 60) / tot)
    for who, c in pieces:
        if sc < 1: c = c.resize((int(c.width * sc), int(c.height * sc)), Image.Resampling.LANCZOS)
        B.paste(c, (x, y + 30))
        lab = {'pilot': 'PILOT (P4, UNTESTED)', 'vorkath': 'Vorkath (REAL)', 'sol': 'Sol Heredit (REAL)', 'kragox': 'Kragox (ours, Strong)',
               'vaelgor3': 'Vaelgor v3 (ours, Clearly below)', 'kaelith5': 'Kaelith v5 (ours, Clearly below)'}[who]
        col = BL.OURS if who == 'pilot' else (BL.REAL if who in ('vorkath', 'sol') else VCOL['Strong' if who == 'kragox' else 'Clearly below'])
        D.text((x, y), lab, fill=col, font=font(20, True))
        x += c.width + 24; hmax = max(hmax, c.height)
    D.text((Wd - 40, y + 4), 'native 3x' + (f' (shown at {sc:.2f} of native to fit)' if sc < 1 else ''), fill=DIM, font=font(15), anchor='ra')
    return y + 30 + hmax + 24


y = crops('A', ['vorkath', 'pilot', 'sol', 'kragox'], y, 'Scene A at native 3x — beside the real bosses and our only Strong boss')
y = crops('B', ['vaelgor3', 'pilot', 'kaelith5'], y, 'Scene B at native 3x — beside the two models the owner graded Clearly below in Sitting k')

# ---------------------------------------------------------------- pilot turnaround + construction
D.text((30, y), 'The pilot itself: client painter turnaround (native, object 480 px) and Blender 5.2 wire (one skin: grey-blue, no red slits) / clay', fill=INK, font=font(26, True)); y += 42
T = 520
tiles = [fit(Image.open(S / f'pilot-{t}.png'), T, T, (0x30, 0x2b, 0x25)) for t in ('hero', 'side', 'front', 'back34')]
tiles += [fit(Image.open(BLD / 'pilot-wire.png'), T, T, (40, 40, 44)), fit(Image.open(BLD / 'pilot-matcap.png'), T, T, (40, 40, 44))]
for i, t in enumerate(tiles): B.paste(t, (30 + i * (T + 12), y))
y += T + 20

# ---------------------------------------------------------------- table
cols = [('PILOT (P4)', pa, pg, None), ('Vaelgor v3', fa['vaelgor3'], gr['vaelgor3'], 'Clearly below'),
        ('Kaelith v5', fa['kaelith5'], gr['kaelith5'], 'Clearly below'), ('Kragox', fa['kragox'], gr['kragox'], 'Strong'),
        ('Vorkath', fa['vorkath'], gr['vorkath'], 'REAL'), ('Sol Heredit', fa['sol'], gr['sol'], 'REAL')]
rows = [('triangles', 'tris', '{:.0f}', 0), ('separate skins', 'shells', '{:.0f}', 0), ('largest skin / surface', 'main_shell_share', '{:.0%}', 0),
        ('air-slit share (floating armour)', 'slit_share', '{:.1%}', 0), ('sliver share (area, edge/height > 6)', 'sliver_share', '{:.1%}', 0),
        ('crisp folds 25-75 deg', 'fold_crisp', '{:.0%}', 0), ('head clear of outline (side)', 'head_free_side', '{:.0%}', 0),
        ('head hidden at 3/4', 'head_occlusion_q34', '{:.0%}', 0), ('length / height', 'aspect_LH', '{:.2f}', 0),
        ('detail concentration (hero render)', 'detail_conc', '{:.2f}', 1), ('interior edge density', 'edge_density', '{:.3f}', 1)]
D.rectangle((30, y, Wd - 30, y + 40 + 30 * len(rows)), fill=PANEL)
for j, (n, _, _, v) in enumerate(cols):
    D.text((470 + j * 470, y + 8), n, fill=BL.OURS if v is None else VCOL.get(v, INK), font=font(19, True))
for i, (lab, key, f, src) in enumerate(rows):
    yy = y + 40 + i * 30
    D.text((44, yy), lab, fill=INK2, font=font(17))
    for j, c in enumerate(cols):
        v = c[1 + src].get(key); D.text((470 + j * 470, yy), f.format(v) if v is not None else '-', fill=INK, font=font(17))
y += 40 + 30 * len(rows) + 16
pal = (f"Pilot paint (W1-A volcanic archetype): {pa['colours']} HSL16 colours (real boss p50 39), {pa['area_L_le_32']:.0%} of the area at L <= 32, "
       f"{pa['area_L_le_15']:.0%} at L <= 15, complementary clash mass 0.000, hue families {pa['hue_families']} (umber 4-5, bronze-ember 6, bone 7, mouth 1), "
       "0 % flat faces, 0 textures.  W1-A surface_audit flags: fold-line density BELOW real p10 (26.3 vs 29.4) and sliver triangles ABOVE real p90 "
       "(15.9 % by count vs 10.8 %).  Full output: data/pilot-surface-audit.txt")
y = BL.text_block(D, (44, y), [pal], 18, INK2, width=Wd - 100) + 12
# ---------------------------------------------------------------- honest assessment
D.rectangle((30, y, Wd - 30, y + 250), fill=PANEL)
TXT = [('WHAT THE PILOT SHOWS, AND WHAT IT DOES NOT (my reading; the owner\'s judgment is the only acceptance)', INK),
       ('Better on what the autopsy measured: ONE welded skin like Vaelgor v3 (Kaelith v5: 74 skins, 36 % air slit), and a head carried clear of the mass on an '
        'S-neck and readable at 1x (92 % of its profile breaks the outline, 2 % hidden at 3/4; Vaelgor v3 69 % / 22 %, Kaelith v5 21 % / 59 %), one hook '
        '(neck + swept horns), detail concentrated on the head (open hinged jaw, welded teeth, ember eyes), dark rest zones on the body, 0 clash. In Fortis it '
        'reads as one clean creature at a glance.', BL.GOOD),
       ('Worse, said plainly: it is PLAINER than every boss beside it — far less modelled detail than Vorkath (fold-line density below the real p10; W1-A said geometry '
        'must carry about half the detail), the forelimbs are long thin stilts with weak shoulders, the lower body is a simple flared column, and the dorsal scutes '
        'are a regular stack; Vaelgor v3 carries more crisp folds (33 % vs 18 %). Its sliver share by count (15.9 %) is above the real p90: the 2.5 u inset trim rims and step walls make thin triangles; the next '
        'iteration should widen rims to >= 4 u or merge them into longer quads. It has no animation, so it is shown in bind pose.', BL.BAD),
       ('It was NOT taken through the Owner Concept Gate (Board 03): there is no approved concept, turnaround or real-boss line-up behind it. It tests the '
        'PARADIGM (structure, continuity, readability), not a design the owner chose. The proposed next step is the gate first, then P4 at Vorkath-level detail.', BL.WARN),
       ('Suggested owner question: "Beside Vaelgor v3 and Kaelith v5 in Fortis, is the pilot\'s construction (one clean continuous body, readable head) the right '
        'direction, even though it is plainer?"  My prediction: Yes on construction, Clearly below / Usable on overall quality because of the low detail.', INK)]
yy = BL.text_block(D, (46, y + 12), TXT, 19, INK, width=Wd - 120, gap=5, bold_first=True)
y = max(y + 250, yy + 10) + 20
B = B.crop((0, 0, Wd, y))
out = W.RENDER / 'board-04-paradigm-pilot-fortis.png'; B.save(out); print(out, B.size)
