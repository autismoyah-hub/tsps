"""Compose board-01-wireframe-autopsy.png from work/autopsy/*.png and data/metrics-*.json.  P board01.py"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, pathlib
from PIL import Image, ImageDraw, ImageFont
HERE = pathlib.Path(__file__).resolve().parent
A = HERE / 'work/autopsy'
OUT = pathlib.Path(_AP.fix(r'<ROOT>/render/research-r1-authoring-paradigm')); OUT.mkdir(parents=True, exist_ok=True)
BG, INK, DIM = (24, 24, 27), (232, 229, 222), (160, 158, 152)
VCOL = {'REAL': (120, 190, 255), 'Strong': (110, 220, 130), 'great': (110, 220, 130), 'Usable': (240, 200, 90),
        'Rework': (255, 110, 90), 'Clearly below': (255, 110, 90)}


def font(n, bold=False):
    try: return ImageFont.truetype('segoeuib.ttf' if bold else 'segoeui.ttf', n)
    except OSError: return ImageFont.load_default()


def M(k): return json.loads((HERE / f'data/metrics-{k}.json').read_text())


def panel(name, s):
    im = Image.open(A / f'{name}.png').convert('RGBA').resize((s, s), Image.Resampling.LANCZOS)
    bg = Image.new('RGBA', (s, s), (34, 34, 38, 255)); bg.alpha_composite(im); return bg.convert('RGB')


SHORT = {'torva': 'Torva helm 26382', 'oathplate': 'Oathplate helm 30750', 'justiciar': 'Justiciar 22326',
         'warhelm': 'Eclipse Warhelm · Rework', 'dizana': "Dizana's quiver 28951", 'quiver4': 'Quiver v4 · Usable',
         'tbow': 'Twisted bow 20997', 'caldera': 'Caldera bow · great', 'vorkath': 'Vorkath 8061',
         'sol': 'Sol Heredit 12821', 'kragox': 'Kragox · Strong', 'vaelgor': 'Vaelgor · Clearly below',
         'kaelith': 'Kaelith v3 · Usable', 'pillar': 'Wardens pillar 45582', 'obelisk': 'Rift Obelisk · Strong'}


def facts(m):
    L = [f"{m['F']} tris · {m['shells']} shell{'s' if m['shells']>1 else ''} · {m['boundary_edges']} open edges",
         f"flat-shaded {m['flat_share']*100:.0f}% · never seen {m['hidden_tri_share']*100:.0f}%",
         (f"stacked {m['stacked_share']*100:.0f}% of area, step {m['step_median']}u" if m['step_median'] else 'no stacked layers'),
         f"tri size p90/p10 {m['area_ratio_p90_p10']}x",
         f"crease soft/firm/hard {m['edge_soft']:.2f}/{m['edge_firm']:.2f}/{m['edge_hard']:.2f}"]
    if m.get('head_budget_ratio'):
        L.append(f"head {m['head_tri_share']*100:.0f}% of tris on {m['head_area_share']*100:.0f}% area")
    return L


def column(d, x, y, k, names, s, title=None):
    m = M(k)
    d.text((x, y), title or SHORT[k], font=font(17, True), fill=VCOL[m['verdict']])
    y += 26
    for n in names:
        B.paste(panel(n, s), (x, y)); y += s + 4
    for line in facts(m):
        d.text((x, y), line, font=font(14 if s >= 280 else 13), fill=INK); y += 19
    return y


W = 2600
B = Image.new('RGB', (W, 3330), BG)
d = ImageDraw.Draw(B)
d.text((24, 14), 'R1 · Board 01 · Wireframe & sub-part autopsy (revision-239 cache vs our Sitting h/i models)', font=font(30, True), fill=INK)
d.text((24, 56), 'Blender 5.2 Workbench, orthographic. WIRE: black edges over clay, faces tinted per shell (one tint = one connected shell), red tubes = creases >= 40 deg. '
       'BUDGET: triangle size vs the model median (red = 2-8x smaller: budget spent; blue = 2-8x larger). MATCAP: smooth-shaded as the client does (vertex normals per shared index).',
       font=font(15), fill=DIM)
d.text((24, 78), 'Blue title = real Jagex · green = our hit · amber = Usable · red = our miss.  "u" = game units.  All numbers measured by osrs_sculpt.topology(); every conclusion drawn from them is UNTESTED.',
       font=font(15), fill=DIM)

# 1. helms
y0 = 116
d.text((24, y0), '1  HELMS  worn models  (front wire / front budget / 3/4 matcap; each framed to its own size, all 28-34u wide)', font=font(22, True), fill=INK)
s = 300
bottom = 0
for i, k in enumerate(['torva', 'oathplate', 'justiciar', 'warhelm']):
    x = 24 + i * (s + 22)
    bottom = max(bottom, column(d, x, y0 + 34, k, [f'{k}-front-wire', f'{k}-front-alloc', f'{k}-matcap'], s))
# helm findings
fx = 24 + 4 * (s + 22) + 10
notes = [
    ('What the real helms are made of', True),
    ('· ONE skin, not a kit of stacked shells. Torva 49446 = 1 shell; Justiciar = 284-tri skin + an 8-tri', False),
    ('  inner card; Oathplate = 352-tri skin (plume included, as open strips) + a 22-tri inner collar.', False),
    ('  The "layered sub-shell" premise is NOT how these were built: plates are folds of one skin.', False),
    ('· They are OPEN where nobody looks (Torva 4 open edges, Justiciar 18, Oathplate 146). Ours: 0.', False),
    ('· Where a real helm steps over itself the step is 5-6 units (Torva 6.3, Oathplate 5.6, Justiciar', False),
    ('  4.9 median). Warhelm steps are 2.1u median: below one pixel at the native 1x worn scale.', False),
    ('· Face fields are a few LARGE triangles (blue on the budget map); the budget goes to ONE', False),
    ('  horizontal brow band and to the silhouette spikes/crown (red band, red spikes).', False),
    ('· Creases run long and unbroken (Torva centre ridge, Justiciar crown, brow lines).', False),
    ('', False),
    ('What the Warhelm did instead', True),
    ('· Same counts as a real helm on almost every summary number (1 shell, 364 tris, crease mix', False),
    ('  0.27/0.19/0.32 vs real 0.30-0.35/0.17-0.23/0.24-0.27). The summary numbers cannot see it.', False),
    ('· The budget went INTO the face: eye pits, a T recess, a lozenge - red clusters 2-3 units', False),
    ('  across that vanish at 1x (12x size range vs real 3.5-9x). Cheeks/crown are the same mid', False),
    ('  triangles as everywhere else, so no big plane reads as a designed facet.', False),
    ('· Silhouette: two thin cones and a small dome. Torva/Justiciar put a ROW of crown spikes or a', False),
    ('  flared crown on a big dome: the silhouette carries the design, not the interior.', False),
    ('· Matcap: Warhelm reads as a smooth hood; Torva/Justiciar read as big planes + spikes.', False),
]
yy = y0 + 40
for t, b in notes:
    d.text((fx, yy), t, font=font(16, b), fill=INK if not b else (255, 214, 120)); yy += 22

# 2. creatures - head close-ups
y1 = bottom + 30
d.text((24, y1), '2  CREATURES  (head close-up: wire / matcap / budget, then the whole model)', font=font(22, True), fill=INK)
s2 = 236
bottom2 = 0
for i, k in enumerate(['vorkath', 'sol', 'kragox', 'vaelgor', 'kaelith']):
    x = 24 + i * (s2 + 28)
    bottom2 = max(bottom2, column(d, x, y1 + 34, k, [f'{k}-head-wire', f'{k}-head-matcap', f'{k}-head-alloc', f'{k}-wire'], s2))
fx2 = 24 + 5 * (s2 + 28) + 6
notes2 = [
    ('Why Kragox (Strong) landed and Vaelgor / Kaelith did not', True),
    ('· Shading model. Every real model measured has 0 flat-shaded faces: smooth skin, one', False),
    ('  vertex per position, so creases read as soft-edged planes. Vaelgor is 100% flat-shaded', False),
    ('  (3,578/3,578): a faceted low-poly-art body, the opposite of the Vorkath read. Kragox 9.5%', False),
    ('  flat (only chitin plates), Kaelith 18%.', False),
    ('· Budget goes to the head. Vorkath puts 19% of its triangles on 5% of its area (3.6x);', False),
    ('  Kragox 22% on 11% (2.0x). Vaelgor 1.35x: its head is the same mid triangles as its flank,', False),
    ('  and its teeth are a few big wedges where Vorkath has a row of many small separate fangs.', False),
    ('· Triangle size range: Vorkath 13x, Sol 22x, Kragox 18x (p90/p10). Vaelgor 8x, Kaelith 9x:', False),
    ('  uniform rings everywhere = no hierarchy of big masses and small detail.', False),
    ('· Hidden budget. Kaelith: 40% of its 3,296 triangles can be seen from NO outside camera', False),
    ('  (armour shells laid over an intact body). Sol 8%, Vorkath 0.7%, Kragox 5%.', False),
    ('· NOT a separator: long crease runs (Kaelith 5%, Vorkath 31%, but our hit Kragox 8%,', False),
    ('  Sol 9%), shell count, stacked share. Tested, reported, not used as a reason.', False),
    ('· Sol (11 shells, 6 open) IS layered: armour plates over a body, step 8u median, but only', False),
    ('  8% hidden: the body under the plates was cut away. Kaelith layered without cutting.', False),
]
yy = y1 + 40
for t, b in notes2:
    d.text((fx2, yy), t, font=font(16, b), fill=INK if not b else (255, 214, 120)); yy += 22
bottom2 = max(bottom2, yy)

# 3. quivers, bows, scenery
y2 = bottom2 + 30
d.text((24, y2), '3  SAME-FUNCTION PAIRS  (wire / matcap)', font=font(22, True), fill=INK)
s3 = 250
bottom3 = 0
for i, k in enumerate(['dizana', 'quiver4', 'tbow', 'caldera', 'pillar', 'obelisk']):
    x = 24 + i * (s3 + 30)
    bottom3 = max(bottom3, column(d, x, y2 + 34, k, [f'{k}-wire', f'{k}-matcap'], s3))
fx3 = 24 + 6 * (s3 + 30)
notes3 = [
    ('Our hits copied the construction of their', True),
    ('real counterpart; our misses did not', True),
    ('· Caldera vs Twisted bow: both swept limbs', False),
    ('  of long hard-creased strips; long creases', False),
    ('  (61% vs 58% of crease length in long runs).', False),
    ('· Obelisk vs Wardens pillar: big planes', False),
    ('  (42% vs 68% area), almost no soft edges', False),
    ('  (0.04 vs 0.02): architecture = flat + firm.', False),
    ('  Its cost: 26% of triangles never seen', False),
    ('  (20 interpenetrating closed shells).', False),
    ('· Quiver v4 vs Dizana: Dizana is a SOFT', False),
    ('  tapered tube (hard creases 0.09, 0 flat,', False),
    ('  17 open shells: arrows/straps as separate', False),
    ('  open strips). Quiver v4 is a hard box', False),
    ('  (72% flat-shaded, hard 0.29): a leather', False),
    ('  case built as a steel slab.', False),
]
yy = y2 + 40
for t, b in notes3:
    d.text((fx3, yy), t, font=font(15, b), fill=INK if not b else (255, 214, 120)); yy += 21
H = max(bottom3, yy) + 24
B = B.crop((0, 0, W, H))
B.save(OUT / 'board-01-wireframe-autopsy.png')
print('saved', OUT / 'board-01-wireframe-autopsy.png', B.size)
