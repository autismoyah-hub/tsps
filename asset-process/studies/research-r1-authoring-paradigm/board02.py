"""Compose board-02-paradigm-shootout.png.  P board02.py
Columns: A baseline (Sitting i Warhelm), B (modifier stack + reduction, rev b1), C (sub-plate kit, rev c3), Torva, Justiciar.
Rows: clay wire front / clay matcap 3/4 / clay wire side (all ONE fixed scale) / client hero 3x / client front 3x /
client native 1x and the same pixels x3. Plus B's dense pre-reduction sculpt for reference."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, pathlib
from PIL import Image, ImageDraw, ImageFont
HERE = pathlib.Path(__file__).resolve().parent
W_ = HERE / 'work'
OUT = pathlib.Path(_AP.fix(r'<ROOT>/render/research-r1-authoring-paradigm')); OUT.mkdir(parents=True, exist_ok=True)
BG, INK, DIM, GOLD = (24, 24, 27), (232, 229, 222), (160, 158, 152), (255, 214, 120)


def font(n, bold=False):
    try: return ImageFont.truetype('segoeuib.ttf' if bold else 'segoeui.ttf', n)
    except OSError: return ImageFont.load_default()


def clay(name, s):
    im = Image.open(W_ / 'shoot' / f'{name}.png').convert('RGBA').resize((s, s), Image.Resampling.LANCZOS)
    bg = Image.new('RGBA', (s, s), (34, 34, 38, 255)); bg.alpha_composite(im); return bg.convert('RGB')


def client(name):
    return Image.open(W_ / 'client' / f'{name}.png').convert('RGB')


COLS = [('A', 'A · Baseline: Sitting i Warhelm', 'Rework (owner)', (255, 110, 90)),
        ('b1', 'B · Modifier stack -> reduce', 'not judged', (240, 200, 90)),
        ('c3', 'C · Stepped sub-plate kit', 'not judged', (240, 200, 90)),
        ('torva', 'Torva full helm 26382', 'real', (120, 190, 255)),
        ('justiciar', 'Justiciar faceguard 22326', 'real', (120, 190, 255))]
MET = {'A': 'A', 'b1': 'b1', 'c3': 'c3', 'torva': 'torva', 'justiciar': 'justiciar'}
FIT = {'A': 'fit PASS (so_med 1.8) · armourcheck 0 FAIL 0 LOOK', 'b1': 'fit FAIL (so_med 5.0, too big) · armourcheck 0 FAIL 8 LOOK',
       'c3': 'fit FAIL (so_med 5.0, too big) · armourcheck 0 FAIL 5 LOOK', 'torva': 'real', 'justiciar': 'real'}

cw, s = 372, 340
W = 40 + cw * 5 + 560
B = Image.new('RGB', (W, 2700), BG)
d = ImageDraw.Draw(B)
d.text((24, 14), 'R1 · Board 02 · Authoring-paradigm shootout on the Eclipse Warhelm (same brief, same paint recipe, same exporter + labeller)', font=font(28, True), fill=INK)
d.text((24, 54), 'Clay rows: Blender 5.2 Workbench, orthographic, ONE fixed scale and framing for all five (worn space), black wire, red = creases >= 40 deg. '
       'Client rows: craft_pose.exe standard male figure, Stage 1 hero camera (yaw 128, focal 1344 = "3x close"), front (yaw 0), native (focal 256).',
       font=font(15), fill=DIM)
d.text((24, 76), 'B and C are paint-identical by construction (osrs_paint, Warhelm Stage 3 recipes, no hand tweaks); A keeps its Stage 3 hand tweaks. Nothing here is accepted: B and C are UNTESTED and unjudged.',
       font=font(15), fill=DIM)
y0 = 108
for i, (k, title, verdict, col) in enumerate(COLS):
    x = 24 + i * cw
    d.text((x, y0), title, font=font(18, True), fill=col)
    d.text((x, y0 + 24), verdict, font=font(14), fill=DIM)
rows = [('Clay front', lambda k: clay(f'{k}-front-wire', s)), ('Clay 3/4 matcap', lambda k: clay(f'{k}-q34-matcap', s)),
        ('Clay side', lambda k: clay(f'{k}-side-wire', s))]
y = y0 + 50
for label, fn in rows:
    for i, (k, *_r) in enumerate(COLS):
        B.paste(fn(k), (24 + i * cw, y))
    d.text((30, y + 6), label, font=font(15, True), fill=DIM)
    y += s + 8
# client 3x rows: 236x180 cells shown at 1.5x nearest
for label, shot in (('Client hero 3x (yaw 128)', 'hero'), ('Client front 3x (yaw 0)', 'front')):
    for i, (k, *_r) in enumerate(COLS):
        im = client(f'{k}-{shot}').crop((16, 0, 220, 180)).resize((306, 270), Image.Resampling.NEAREST)
        B.paste(im, (24 + i * cw + 17, y))
    d.text((30, y + 6), label, font=font(15, True), fill=(220, 218, 210))
    y += 270 + 8
for i, (k, *_r) in enumerate(COLS):
    im = client(f'{k}-native')
    B.paste(im, (24 + i * cw, y + 40))
    head = im.crop((38, 38, 72, 72)).resize((204, 204), Image.Resampling.NEAREST)
    B.paste(head, (24 + i * cw + 120, y))
d.text((30, y + 216), 'Client native 1x  +  same pixels x3 (head)', font=font(15, True), fill=DIM)
y += 240
for i, (k, *_r) in enumerate(COLS):
    m = json.loads((HERE / f'data/shoot-metrics-{MET[k]}.json').read_text())
    x = 24 + i * cw; yy = y
    for line in [f"{m['F']} tris · {m['shells']} shells · {m['boundary_edges']} open edges",
                 f"size {m['size'][0]:.0f} x {m['size'][1]:.0f} x {m['size'][2]:.0f} u",
                 f"stacked {m['stacked_share']*100:.0f}% of area, step {m['step_median']}u",
                 f"never-seen tris {m['hidden_tri_share']*100:.1f}%", FIT[k]]:
        d.text((x, yy), line, font=font(14), fill=INK); yy += 19
y = yy + 20
# right-hand column: B dense + verdict
rx = 24 + 5 * cw + 10
d.text((rx, y0), 'B before reduction (4,298 tris)', font=font(18, True), fill=(240, 200, 90))
B.paste(clay('bdense-q34-matcap', 250), (rx, y0 + 30))
B.paste(clay('bdense-front-wire', 250), (rx + 255, y0 + 30))
notes = [
    ('Verdict (my reading, not the owner\'s)', True),
    ('Neither B nor C closes the gap to Torva /', False),
    ('Justiciar. Both are worse than the real helms', False),
    ('at 3x and at 1x, and I would not show either', False),
    ('as a candidate.', False),
    ('', False),
    ('C is the better of the two new paradigms:', True),
    ('· its front reads at 3x: gold frame, black T,', False),
    ('  brow lozenge, stepped brow, rooted horns', False),
    ('  - more readable than B and arguably than A', False),
    ('  from the front;', False),
    ('· but it is a pot helm with a face shield bolted', False),
    ('  on: side view shows the plate standing off', False),
    ('  the skull, 12 shells, steps of 1.3u median;', False),
    ('· it is 5u off the head (fit FAIL): a bucket', False),
    ('  next to Torva\'s close-fitting skin;', False),
    ('· horns + collars read as "Viking", not as', False),
    ('  the concept\'s swept temple horns.', False),
    ('', False),
    ('B (modifier stack) lost on craft control:', True),
    ('· the dense sculpt was smooth and soft; collapse', False),
    ('  decimation to 409 tris gave irregular', False),
    ('  triangles, broken creases and a T opening', False),
    ('  whose void paint vanished (armourcheck void', False),
    ('  area 0, darkest paint L21);', False),
    ('· the mask floats ~5u in front of the skull', False),
    ('  (side), cheeks stand off like doors;', False),
    ('· every fix is indirect (lattice point, bend', False),
    ('  angle, taper sign): b2 got WORSE (taper', False),
    ('  sign flipped the chin into a bib);', False),
    ('· the EXACT boolean silently dropped the back', False),
    ('  of the skull and both horns on this input;', False),
    ('  MANIFOLD kept them.', False),
    ('', False),
    ('A vs C: A fits the head and its face is', True),
    ('carved INTO one skin like Torva; C has the', False),
    ('stronger 3x face read. Neither has Torva\'s', False),
    ('big-plane + spike-row silhouette, which is', False),
    ('what reads at 1x.', False),
]
yy = y0 + 300
for t, b in notes:
    d.text((rx, yy), t, font=font(16, b), fill=GOLD if b else INK); yy += 22
B = B.crop((0, 0, W, max(y, yy) + 10))
B.save(OUT / 'board-02-paradigm-shootout.png')
print('saved', OUT / 'board-02-paradigm-shootout.png', B.size)
