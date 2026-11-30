"""board04.py -> render/research-npc-n2-topology-blueprints/board-04-blueprint-check-kit.png.
Runs blueprint_check.py on (1) three real bosses exported as prototype files (self-test: must reproduce the blueprint's
primary values) and (2) the two stage-2 prototypes copied read-only from builds/w3-boss-ignithrax and w3-boss-charybdon.
UNTESTED content; a report, not acceptance."""
import sys, pathlib, json, subprocess, shutil; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
from PIL import Image, ImageDraw
import n2lib as N, boardparts as T
from boardkit import font, BG, PANEL, INK, INK2, DIM, GOOD, WARN, BAD, REAL, OURS

HERE = N.HERE; PY = N.W.PY; W = 2640
WK = HERE / 'work'; (WK / 'selftest').mkdir(exist_ok=True); (WK / 'candidates').mkdir(exist_ok=True)
FAMK = {'vorkath': 'dragon', 'tekton': 'monster', 'sol': 'humanoid'}


def run(args):
    r = subprocess.run([PY, '-I', '-B', str(HERE / 'blueprint_check.py')] + args, capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
    return r.stdout


# 1. self-test exports (posed stand frame 0, opaque form, hand regions)
self_rows = [['subject', 'family', 'checks', 'equal to primary', 'max |diff|']]
for k, fam in FAMK.items():
    p = N.posed(k); ff = N.form_faces(k); _, fr = N.regions(k); keep = ff & (fr != 'other')
    (WK / 'selftest' / f'{k}.json').write_text(json.dumps(dict(V=p['V'].tolist(), F=p['F'][keep].tolist())))
    (WK / 'selftest' / f'{k}-regions.json').write_text(json.dumps(list(fr[keep])))
    run([str(WK / 'selftest' / f'{k}.json'), '--family', fam, '--regions', str(WK / 'selftest' / f'{k}-regions.json'),
         '--forward=-z', '--out', str(WK / 'selftest' / f'out-{k}'), '--label', f'self-test {k}'])
    rep = json.loads((WK / 'selftest' / f'out-{k}' / 'report.json').read_text())
    n = eq = 0; mx = 0.0
    for c in rep['checks']:
        if c['value'] is None or c['primary'] is None: continue
        n += 1; d = abs(float(c['value']) - float(c['primary'])); tol = max(5e-4, 1e-3 * abs(float(c['primary'])))
        eq += d <= tol; mx = max(mx, d / max(abs(float(c['primary'])), 1e-9))
    self_rows.append([N.SUBJECTS[k]['label'], fam, n, eq, f'{mx:.1e} (relative)'])

# 2. prototypes (copied read-only; never written back)
shutil.copyfile(N.B / 'w3-boss-ignithrax' / 'geometry.json', WK / 'candidates' / 'ignithrax-stage2-geometry.json')
shutil.copyfile(N.B / 'w3-boss-charybdon' / 'mesh.json', WK / 'candidates' / 'charybdon-stage2-mesh.json')
run([str(WK / 'candidates' / 'ignithrax-stage2-geometry.json'), '--family', 'dragon', '--regions', str(WK / 'candidates' / 'ignithrax-regions.json'),
     '--out', str(WK / 'check-ignithrax'), '--label', 'Ignithrax stage-2 cage'])
run([str(WK / 'candidates' / 'charybdon-stage2-mesh.json'), '--family', 'monster', '--regions', str(WK / 'candidates' / 'charybdon-regions.json'),
     '--out', str(WK / 'check-charybdon'), '--label', 'Charybdon stage-2'])
run([str(WK / 'candidates' / 'ignithrax-stage2-geometry.json'), '--family', 'dragon', '--out', str(WK / 'check-ignithrax-auto'),
     '--label', 'Ignithrax stage-2 cage (auto regions)'])

out = []
hd = Image.new('RGB', (W, 92), BG); d = ImageDraw.Draw(hd)
d.text((16, 10), 'N2 Board 04: blueprint_check.py, the executable check kit for the Tri-Model Jury', fill=INK, font=font(30, True))
d.text((16, 52), 'A REPORT, NOT A GATE: "inside" means inside the spread of the real Jagex references, not good; "outside" means outside it, not bad. '
       'Only the owner\'s judgment of the render is acceptance. All ranges UNTESTED.', fill=DIM, font=font(15))
out.append(hd)
out.append(T.section(W, 'A. How to run it (venv Python 3.13, this folder)'))
out.append(T.text_panel(W, [
    'python -I -B blueprint_check.py MODEL --family dragon|monster|humanoid [--regions REGIONS.json] [--forward=-z|+z|auto] [--axes X,Z,Y] [--out DIR]',
    'MODEL: OSRS .bin, sculptkit export_json (V/F/tag, x h z), or a build script\'s raw {v, f} dump (polygons fine; --axes maps Blender X,Y,Z to x,h,z).',
    'REGIONS: a list with one region name per input face, or rules {"default": "torso", "rules": [["wing", "expr: axn > 0.4 and hn > 0.3"], ["skull", "tag: tooth,eye"]]} '
    'on face centroids (f 0 rear..1 front, hn 0 ground..1 top, axn, xn, x, h, z, tag). Without it the auto template is used: fair on winged quadrupeds, NOT reliable on monsters or humanoids.',
    'Writes report.md (every check: value, real span, primary, inside / BELOW / ABOVE with the distance in span-widths, and the rule it belongs to), report.json (all measures) and regions.png (check this first).'], size=14))

out.append(T.section(W, 'B. Self-test: three real bosses exported as prototype files must reproduce the blueprint primaries (same code path)'))
st = T.table(self_rows, [220, 120, 90, 160, 180], rowh=24, size=14)
out.append(T.row([st, T.text_panel(W - st.width - 16, [
    'Vorkath, Tekton and Sol were written out as sculptkit-style JSON (posed stand frame 0, opaque faces) with their hand regions, run through '
    'blueprint_check, and compared with the primary column of their blueprint. Equal within rounding on every measured check means a builder\'s '
    'numbers and the blueprint ranges come from the same measurement.'], size=14)], gap=16))


def report_block(dirn, title, sub, maxrows=26):
    rep = json.loads((dirn / 'report.json').read_text())
    im = Image.open(dirn / 'regions.png').convert('RGB')
    flagged = [c for c in rep['checks'] if c['status'] in ('BELOW', 'ABOVE')]
    flagged.sort(key=lambda c: -(c['outside_by_range_widths'] or 0))
    rows = [['check', 'rule', 'value', 'real span', 'primary', 'status']]
    colours = {}
    fm = lambda x: '-' if x is None else (f'{x:.0f}' if isinstance(x, int) or abs(x) >= 100 else f'{x:.3f}')
    for j, c in enumerate(flagged[:maxrows], start=1):
        rows.append([c['id'], c['rule'], fm(c['value']), f"{fm(c['range'][0])} to {fm(c['range'][1])}", fm(c['primary']),
                     f"{c['status']} {c['outside_by_range_widths']:.2f} w"])
        colours[(j, 5)] = WARN
    n_in = sum(c['status'] == 'inside' for c in rep['checks']); n_out = len(flagged); n_na = sum(c['status'] == 'n/a' for c in rep['checks'])
    tb = T.table(rows, [230, 50, 90, 190, 90, 140], rowh=21, size=13, colours=colours)
    head = T.text_panel(tb.width, [f'{title}: {rep["measure"]["tris"]} triangles; {n_in} checks inside, {n_out} outside, {n_na} n/a. '
                                   f'Regions: {rep["regions"].split("/")[-1]}. {sub}'], size=13)
    return T.stack([im, T.row([T.stack([head, tb], gap=4)], gap=0)], gap=6)


out.append(T.section(W, 'C. Ignithrax stage-2 cage (builds/w3-boss-ignithrax/geometry.json, read only) against dragon_blueprint.json',
                     'Region rules written by looking (work/candidates/ignithrax-regions.json). The cage is pre-paint and pre-final subdivision: fold / crease numbers will move.'))
ig = report_block(WK / 'check-ignithrax', 'Ignithrax stage-2', 'Outside checks sorted by distance.')
ig_txt = T.text_panel(W - ig.width - 16, [
    'What the numbers say (UNTESTED, for the builder and the jury to weigh against the owner-approved concept):',
    '- Wings: total height 1.78x the body height (real 1.06-1.37), 46 % of triangles (real 11-28 %), span = body length (real ~0.6 L). '
    'If the approved turnaround wants these wings, this is the concept, not an error; it is still far outside every winged quadruped in the cache.',
    '- Head: 10 % of triangles (real 18-37 %) although its density is Vorkath-like (3.5x): the head is small, not under-detailed.',
    '- Neck: rises 60 deg (real 3-45) and is short for the body (0.59 Hb vs 0.62-0.86); gape 23 deg (real 5-13).',
    '- Legs: thigh / torso girth 0.54 is inside the real span; thigh girth 0.17 Hb slightly below (0.21-0.24).',
    '- Plane changes: crisp 0.29 (real 0.37-0.39), median crease 34 deg (real 37-41): softer than Jagex, as expected from a smoothed cage.',
    '- Construction: one skin, no slit; head not hidden by the wings at front or 3/4 (D6 holds); 7 wing scallops and 6 tips (inside D10).'], size=14)
out.append(T.row([ig, ig_txt], gap=16))

out.append(T.section(W, 'D. Charybdon stage-2 (builds/w3-boss-charybdon/mesh.json, read only) against monstrous_blueprint.json',
                     'Region rules written by looking (work/candidates/charybdon-regions.json): two arm pairs, legs, head, the plated torso.'))
ch = report_block(WK / 'check-charybdon', 'Charybdon stage-2', 'Outside checks sorted by distance.')
ch_txt = T.text_panel(W - ch.width - 16, [
    'What the numbers say (UNTESTED):',
    '- Arms: 49 % of triangles (real 26-44 %), upper-arm girth 0.27 Hb (real 0.12-0.22) and a fist end of 0.32 Hb (real 0.10-0.13, the largest outlier: 8 span-widths) with taper 1.18: a Tekton-style pillar arm (M2), much heavier than any reference. Partly expected for four arms; the jury should judge the read, not the number.',
    '- Spike tips: 1 (real 2-50): the cage has almost no pointed tips yet.',
    '- Head: 8 % of triangles (real 11-16 %) at 1.6x density; it breaks the side outline on 97 % of its silhouette and is never hidden at 3/4 (M1 holds, more than any reference).',
    '- Arms top out 0.05 Hb below the head top (inside, M1).',
    '- Back plates: 2 ridge peaks with a tight 0.019 L spacing (real 0.044-0.55): read in side view as a comb of small steps rather than a few big ones (M4).',
    '- Plane changes: hard edges 8.5 % overall, 7 % on the torso (real 13-31 % / 8-18 %): plates meet softer than Jagex plates (M5).',
    '- Construction: one skin, no slit.'], size=14)
out.append(T.row([ch, ch_txt], gap=16))

out.append(T.section(W, 'E. Can the kit segment a prototype by itself? Auto-template agreement with the hand regions on the real bosses (coarse regions)'))
seg = json.loads((N.DATA / 'seg-agreement.json').read_text())
rows = [['family', 'subject', 'agreement', 'worst region']]
for fam in ('dragon', 'monster', 'humanoid'):
    for k in N.FAMS[fam]:
        s = seg[k]; worst = min(s['per_region'].items(), key=lambda t: t[1])
        rows.append([fam, N.SUBJECTS[k]['label'], f"{s['agreement']:.2f}", f'{worst[0]} {worst[1]:.2f}'])
tb = T.table(rows, [110, 230, 100, 160], rowh=20, size=13)
auto = Image.open(WK / 'check-ignithrax-auto' / 'regions.png').convert('RGB')
out.append(T.row([tb, T.stack([auto, T.text_panel(auto.width, [
    'Auto template on Ignithrax: it calls the huge upright wing arms "torso" (they stay inside 42 % of the half-width). '
    'Median agreement: dragons 0.74, monsters 0.43, humanoids 0.57. Use a region file for anything but a plain winged quadruped.'], size=14)], gap=6)], gap=16))
out.append(T.text_panel(W, [
    'Not checked: no owner verdict exists on anything built from these blueprints; the prototypes are stage-2 cages and may change; the check thresholds are the min-max of 4-6 references; '
    'measures that need colour (accents) are not run on grey cages. Reports: work/check-*/report.md (PRIVATE, cache-derived ranges).'], size=13))
board = T.stack(out, gap=12, w=W)
p = N.RENDER / 'board-04-blueprint-check-kit.png'; board.save(p); print(p, board.size)
print(self_rows)
