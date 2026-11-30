"""board02.py -> render/research-w3a-npc-anatomy-sculpt/board-02-sculpt-paradigm-shootout.png   UNTESTED.
Four headless Blender 5.2.2 authoring paradigms x two anatomical targets, each drawn by the game's own painter (native,
three views + ~1x) and by Blender (wire + skins / slits, clay matcap), beside real crops, with the measured table."""
import json, re, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import w3lib as W, boardlib as BL
from boardlib import font, fit, INK, INK2, DIM, BG, PANEL

pa = json.loads((HERE / 'data/paradigm-audit.json').read_text())
S = HERE / 'work/shoot'; BLD = HERE / 'work/bl'
src = (HERE / 'paradigms.py').read_text(encoding='utf-8')


def fn_lines(name):
    m = re.search(rf'\ndef {name}\(.*?(?=\n(?:def |# -{{5}}))', src, re.S)
    return len([l for l in m.group(0).splitlines() if l.strip() and not l.strip().startswith('#')]) if m else 0


LINES = {'p1': fn_lines('build_p1') + fn_lines('fan_plate') + fn_lines('cone'),
         'p2': fn_lines('build_p2') + fn_lines('sharpen'),
         'p3': fn_lines('build_p3') + fn_lines('cage_A') + fn_lines('cage_B') + fn_lines('place_face'),
         'p4': fn_lines('build_p4') + fn_lines('plate')}
LINES['p4'] += LINES['p3']
NAMES = {'p1': 'P1  Procedural bmesh lofting (baseline: how Vaelgor v3 / Kaelith v5 were made)',
         'p2': 'P2  Metaball volume -> voxel remesh -> smooth -> crease-sharpen -> decimate',
         'p3': 'P3  One quad cage locked to the spec silhouettes -> Catmull-Clark L1 + creases',
         'p4': 'P4  P3 base + fitted, WELDED armour plates (extruded regions + inset trim ridge)'}
SHORT = {'p1': 'P1 procedural loft', 'p2': 'P2 metaball+voxel', 'p3': 'P3 cage+subdiv', 'p4': 'P4 cage+welded plates'}
Wd = 3240; T = 505
B = Image.new('RGB', (Wd, 7600), BG); D = ImageDraw.Draw(B)
y = BL.header(D, Wd, 'Board 02 — Headless Blender 5.2.2 authoring paradigm shootout (organic + armoured boss anatomy)',
              ['Same design spec, same budget ceiling (~1,400 tris; real crops spend 1,034-1,793), same geometric paint rule '
               '(W1-A dark-anchored, 0 hue clash) for every paradigm: only the AUTHORING METHOD differs. 100 % scripted, re-runnable.',
               'Rows: game painter (native: 3/4, profile, front) | Blender wire (grey-blue = main skin, other colours = loose skins, RED = '
               'air slit, YELLOW = head) | clay matcap | native ~1x.  Real crops are cut from the posed cache mesh (lit on posed normals).',
               'Every rule and the declared winner are UNTESTED until the owner judges an asset built with it.'])
for T_, real, title in (('A', ['crop-vorkath'], 'TARGET A — draconic skull + sweeping S-neck + wing joint   (vs real Vorkath)'),
                        ('B', ['crop-sol', 'crop-vardorvis'], 'TARGET B — armoured humanoid boss bust: helm, neck, shoulders, chest   (vs real Sol Heredit, Vardorvis)')):
    D.text((30, y), title, fill=INK, font=font(32, True)); y += 52
    cols = [f'{T_}-p{i}' for i in (1, 2, 3, 4)] + real
    x0 = 30
    for j, k in enumerate(cols):
        x = x0 + j * (T + 14) + (30 if k.startswith('crop') else 0)
        lab = SHORT[k[-2:]] if not k.startswith('crop') else ('REAL ' + k[5:].capitalize())
        D.rectangle((x, y, x + T, y + 34), fill=(0, 0, 0))
        D.text((x + 8, y + 4), lab, fill=BL.REAL if k.startswith('crop') else BL.OURS, font=font(21, True))
        yy = y + 38
        for tag in ('hero', 'side', 'front'):
            B.paste(fit(Image.open(S / f'{k}-{tag}.png'), T, T, (0x30, 0x2b, 0x25)), (x, yy)); yy += T + 4
        pre = '' if k.startswith('crop') else 'par-'
        for tag in ('wire', 'matcap'):
            B.paste(fit(Image.open(BLD / f'{pre}{k}-{tag}.png'), T, T, (40, 40, 44)), (x, yy)); yy += T + 4
        one = Image.open(S / f'{k}-1x.png'); b = W.bbox(one)
        B.paste(Image.new('RGB', (T, 150), (0x30, 0x2b, 0x25)), (x, yy))
        if b:
            one = one.crop((b[0] - 4, b[1] - 4, b[2] + 4, b[3] + 4)); B.paste(one, (x + (T - one.width) // 2, yy + (150 - one.height) // 2))
        D.text((x + 6, yy + 4), 'native ~1x', fill=DIM, font=font(13))
    y = yy + 166
    # table
    rows = [('triangles', 'tris', '{:.0f}'), ('separate skins (>=0.2 % area)', 'shells', '{:.0f}'),
            ('air-slit share (floating plates)', 'slit_share', '{:.1%}'), ('largest skin / surface', 'main_shell_share', '{:.0%}'),
            ('open edges (bust cut is intended)', 'open_edges', '{:.0f}'), ('sliver share (edge/height > 6)', 'sliver_share', '{:.1%}'),
            ('triangle size range p95/p5', 'tri_size_range', '{:.0f}x'), ('crisp folds 25-75 deg (edge share)', 'fold_crisp', '{:.0%}'),
            ('crease-run coherence (/H)', 'fold_coherence', '{:.2f}'), ('fold reversal (zig-zag)', 'fold_reversal', '{:.0%}'),
            ('silhouette jaggedness 3/4', 'jagged_q34', '{:.2f}'), ('see-through holes 3/4', 'holes_q34', '{:.2f}'),
            ('head clear of outline (side)', 'head_free_side', '{:.0%}'), ('build time (s) / script lines', None, None)]
    tw = 360
    D.rectangle((30, y, Wd - 30, y + 36 + 30 * len(rows)), fill=PANEL)
    for j, k in enumerate(cols):
        D.text((30 + tw + j * 470, y + 6), SHORT.get(k[-2:], 'REAL ' + k[5:]) if not k.startswith('crop') else 'REAL ' + k[5:].capitalize(),
               fill=BL.REAL if k.startswith('crop') else BL.OURS, font=font(18, True))
    for i, (lab, key, f) in enumerate(rows):
        yy = y + 36 + i * 30
        D.text((44, yy), lab, fill=INK2, font=font(17))
        for j, k in enumerate(cols):
            r = pa.get(k, {})
            if key is None:
                t = '-' if k.startswith('crop') else f"{r.get('build_seconds', 0):.1f} s / {LINES[k[-2:]]}"
            else:
                v = r.get(key); t = f.format(v) if v is not None else '-'
            D.text((30 + tw + j * 470, yy), t, fill=INK, font=font(17))
    y += 36 + 30 * len(rows) + 30

# ------------------------------------------------------------------ verdict
D.rectangle((30, y, Wd - 30, y + 430), fill=PANEL)
V = [('HONEST WINNER (UNTESTED): P4 — one quad cage locked to the silhouettes, Catmull-Clark level 1, then armour as WELDED extruded plates with an inset trim ridge.', BL.GOOD),
     ('Why: it is the only paradigm that gives BOTH properties the autopsy (Board 01) says our bosses lack: one continuous skin (1 skin, 0 % air slit on both targets: '
      'joints and plates are welded, nothing floats) AND real plane changes (stepped plate edges 5-7 u, read at 1x as dark/light lines; gold rims sit ON the step, '
      'as Jagex inlays do: W1-C found 91 % welded). It is also the closest to real crisp-fold share (25-75 deg folds: P4 21-22 %, P3 12-16 %, real crops 30-36 %). It costs 1.5-2.2x P3\'s triangles; the knight bust (1,928) is near Sol\'s real bust crop (1,793).', INK),
     ('P3 (runner-up): the cleanest topology of the four (B: 0.1 % slivers, 1 skin, flowing S-neck, deltoid flowing into the arm) but it reads as a smooth mannequin: '
      'detail lives only in paint. It is the right BASE, not a finished method.', INK),
     ('P1 (baseline) reproduces our defect exactly: 11-24 loose skins and 11-28 % air slit (Kaelith v5 had 36 %), stacked accordion rings, fan plates hovering over the '
      'body, cone shards stuck into the surface. Retire it for bodies and armour; keep it only for small props (spikes, weapon heads).', BL.BAD),
     ('P2 (metaball -> voxel -> decimate) gives continuous organic volume (the S-neck flows) but no crisp planes: everything reads as soft dough, the decimator leaves '
      '15 % slivers on the drake and irregular triangle fans, and parts only merge when they overlap by about a third (first attempt: floating arms; Blender clamps '
      'metaball size_* so radius must carry the scale). Sculpt-mode brushes need a window context and could not be tested headless (R1).', BL.WARN),
     ('What NO paradigm fixed: richness. Real Vorkath\'s head alone spends 531 triangles on an open jaw, teeth, horn cluster, brow and cheek spikes; Sol\'s bust has a '
      'face, a crest and fur. Our busts carry the spec\'s idea and no more. The paradigm decides whether the form is clean and continuous; the CONCEPT decides '
      'whether it is interesting (Board 03). P4 + a richer, owner-approved concept is the proposed route (pilot: Board 04).', INK),
     ('Not tested: hand sculpting in an interactive Blender session; retopology of a dense sculpt; equal-triangle comparison of P4 vs P3 (P4 is 1.5-2.2x); motion '
      '(does a welded plate deform well at joints?); any owner verdict.', DIM)]
BL.text_block(D, (46, y + 14), V, 20, INK, width=Wd - 120, gap=5)
y += 450
B = B.crop((0, 0, Wd, y))
out = W.RENDER / 'board-02-sculpt-paradigm-shootout.png'; B.save(out); print(out, B.size)
