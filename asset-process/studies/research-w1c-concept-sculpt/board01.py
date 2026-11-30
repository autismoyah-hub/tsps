"""board01.py: concept-drift autopsy. Winners vs drifters: concept | client render (same camera) | silhouette overlay |
palettes, with the drift numbers, and small multiples of each metric against the owner's verdict.  P -I board01.py"""
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.stats import spearmanr
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import concept_check as CC

F = CC.font
AUD = HERE / 'work/audit'
OUTP = HERE.parents[1] / 'render/research-w1c-concept-sculpt/board-01-concept-drift-autopsy.png'
RD = HERE.parents[1] / 'render'
ORDER = ['kragox', 'caldera-v2', 'caldera-v1', 'obelisk-v1', 'brazier', 'kaelith-v2',
         'vaelgor-v1', 'vaelgor-v2', 'kaelith-v1', 'kaelith-v3', 'kaelith-v4', 'warhelm-v1', 'warhelm-v2', 'obelisk-v2', 'quiver-v4']
GRADE = {'kragox': 4, 'caldera-v2': 4, 'obelisk-v1': 4, 'brazier': 4, 'kaelith-v2': 3, 'vaelgor-v2': 2, 'kaelith-v1': 2,
         'kaelith-v3': 2, 'warhelm-v2': 2, 'quiver-v4': 2, 'warhelm-v1': 1, 'vaelgor-v1': 0, 'kaelith-v4': 0}
GNAME = {4: 'Strong', 3: 'Close', 2: 'Usable', 1: 'Rework', 0: 'Clearly below'}
METRICS = [('shape IoU (tolerant)', lambda r: r['silhouette']['iou_tolerant'], 'higher = closer silhouette'),
           ('palette EMD, value-light (dE)', lambda r: r['palette']['emd_chroma'], 'lower = closer palette'),
           ('off-concept colour share', lambda r: r['palette']['off_concept_share'], 'lower = fewer newcomers'),
           ('accent placement IoU', lambda r: r['accent']['iou_tolerant'], 'higher = glow/gold where the concept has it'),
           ('detail: edge density ratio', lambda r: r['detail']['ratio']['edge_density'], '1 = as busy as the concept'),
           ('size (render / concept, locked)', lambda r: (r.get('size') or {}).get('linear_ratio'), 'camera-locked only')]


def tile(a, win, H):
    im = Image.fromarray(np.asarray(a)[win[1]:win[3], win[0]:win[2]])
    s = H / im.height
    return im.resize((max(1, int(im.width * s)), H), Image.Resampling.LANCZOS)


def main():
    D = json.loads((HERE / 'data/concept-drift.json').read_text())
    W = 2400; page = Image.new('RGB', (W, 6400), (22, 23, 26)); d = ImageDraw.Draw(page)
    d.text((20, 12), 'W1-C board 01 - concept-drift autopsy: our hero concepts vs the client render at the concept\'s own camera', font=F(30, True), fill=(245, 240, 228))
    d.text((20, 56), 'concept_check.py (UNTESTED). Camera LOCKED where the concept was painted over a client picture (arena plate, bare figure); FITTED (yaw/pitch sweep, scale-free) for flat-backdrop concepts.',
           font=F(18), fill=(200, 196, 186))
    y = 96
    # ---------------- small multiples
    d.text((20, y), 'A. EACH MEASURE AGAINST THE OWNER\'S VERDICT (13 graded versions; Spearman rho, n = 13: |rho| < 0.55 is not distinguishable from chance at p 0.05)', font=F(21, True), fill=(235, 205, 140)); y += 34
    pw, ph = 370, 290
    rhos = {}
    for k, (name, fn, hint) in enumerate(METRICS):
        x0 = 20 + k * (pw + 20); y0 = y
        pts = [(GRADE[key], fn(D[key]), key) for key in GRADE if key in D and fn(D[key]) is not None]
        d.rectangle([x0, y0, x0 + pw, y0 + ph], outline=(60, 62, 68))
        d.text((x0 + 8, y0 + 6), name, font=F(15, True), fill=(230, 226, 214))
        d.text((x0 + 8, y0 + 26), hint, font=F(13), fill=(170, 168, 160))
        if len(pts) >= 4:
            rho, p = spearmanr([a for a, _, _ in pts], [b for _, b, _ in pts])
            rhos[name] = (round(float(rho), 2), round(float(p), 3), len(pts))
            d.text((x0 + 8, y0 + 44), f'Spearman rho {rho:+.2f}  (n {len(pts)}, p {p:.2f})', font=F(14, True), fill=(240, 200, 120))
        vals = [b for _, b, _ in pts]
        lo, hi = (min(vals), max(vals)) if vals else (0, 1)
        if hi - lo < 1e-6: hi = lo + 1
        px0, px1, py0, py1 = x0 + 50, x0 + pw - 24, y0 + 78, y0 + ph - 36
        for g in range(5):
            gx = px0 + (px1 - px0) * g / 4
            d.line([(gx, py0), (gx, py1)], fill=(44, 46, 52))
            d.text((gx - 18, py1 + 6), ['CB', 'Rwk', 'Usbl', 'Close', 'Strg'][g], font=F(12), fill=(160, 158, 150))
        for t in (0, 0.5, 1):
            v = lo + (hi - lo) * t; yy = py1 - (py1 - py0) * t
            d.text((x0 + 4, yy - 7), f'{v:.2f}', font=F(11), fill=(150, 148, 140))
        for g, v, key in pts:
            jitter = (hash(key) % 7 - 3) * 4
            gx = px0 + (px1 - px0) * g / 4 + jitter; yy = py1 - (py1 - py0) * (v - lo) / (hi - lo)
            d.ellipse([gx - 6, yy - 6, gx + 6, yy + 6], fill=(110, 170, 255), outline=(22, 23, 26), width=2)
            if key in ('kaelith-v4', 'vaelgor-v2'):
                d.text((gx + 8, yy - 8), key, font=F(11), fill=(205, 200, 190))
    (HERE / 'data/verdict-correlation.json').write_text(json.dumps(rhos, indent=1))
    y += ph + 24
    # ---------------- per asset rows
    d.text((20, y), 'B. PER VERSION: concept (registered) | client render | silhouette (grey both, RED concept only, BLUE model only) | concept vs render palette, off-concept newcomers', font=F(21, True), fill=(235, 205, 140)); y += 34
    H = 250
    for key in ORDER:
        if key not in D: continue
        info = json.loads((AUD / key / 'cam.json').read_text())
        from concept_check import load, check
        cp = None
        if info['register'] == 'plate':
            cp = (RD / 'boss-vaelgor-stage1/refs/plate-close34-hires.png') if key.split('-')[0] in ('vaelgor', 'obelisk') else AUD / key / 'concept-plate.png'
        r, (cw, mc, rgb_r, mr, dc, dr) = check(load(info['concept']), load(AUD / key / 'render.png'), load(AUD / key / 'plate.png'),
                                               info['register'], load(cp) if cp else None, 24 if info['register'] == 'plate' else 0)
        x0, y0, x1, y1 = CC.bbox(mc | mr)
        pad = int(0.05 * max(x1 - x0, y1 - y0))
        win = (max(0, x0 - pad), max(0, y0 - pad), min(mc.shape[1], x1 + pad), min(mc.shape[0], y1 + pad))
        a, b = tile(cw, win, H), tile(rgb_r, win, H)
        ov = CC.overlay(mc, mr, CC.bbox(mc))
        o = Image.fromarray(np.asarray(ov)[win[1]:win[3], win[0]:win[2]]).resize(a.size, Image.Resampling.NEAREST)
        rec = D[key]
        g = GRADE.get(key)
        tag = f"{rec['name']}   [{rec['verdict']}]"
        d.text((20, y), tag, font=F(19, True), fill=(120, 255, 150) if g == 4 else ((255, 140, 120) if g is not None and g <= 1 else (230, 226, 214)))
        d.text((900, y + 2), f"camera {'LOCKED' if info['register'] == 'plate' else 'FITTED (scale-free; size not measured)'}", font=F(14), fill=(170, 168, 160))
        yy = y + 28
        x = 20
        for im in (a, b, o):
            sc = min(1.0, 560 / im.width)
            im2 = im if sc == 1 else im.resize((int(im.width * sc), int(im.height * sc)), Image.Resampling.LANCZOS)
            page.paste(im2, (x, yy)); x += im2.width + 8
        px = max(x + 10, 1500)
        P = rec['palette']
        d.text((px, yy), 'concept', font=F(13), fill=(200, 200, 200)); page.paste(CC.swatches(P['concept_palette'], 300, 26), (px + 70, yy))
        d.text((px, yy + 34), 'render', font=F(13), fill=(200, 200, 200)); page.paste(CC.swatches(P['render_palette'], 300, 26), (px + 70, yy + 34))
        if P['off_concept_colours']:
            tot = sum(q['share'] for q in P['off_concept_colours'])
            d.text((px, yy + 68), 'newcomers', font=F(13), fill=(255, 170, 150))
            page.paste(CC.swatches([dict(rgb=q['rgb'], w=q['share'] / tot) for q in P['off_concept_colours']], 300, 22), (px + 70, yy + 68))
        s = rec['silhouette']; sz = rec.get('size') or {}
        lines = [f"shape IoU {s['iou']} (tolerant {s['iou_tolerant']})   Haus95 {s['hausdorff95_pct']}%",
                 f"size x{sz.get('linear_ratio', 'n/a')}   accent IoU {rec['accent']['iou_tolerant']}",
                 f"EMD {P['emd']} / value-light {P['emd_chroma']}   off-concept {P['off_concept_share']}",
                 f"chroma median {P['C50'][0]} -> {P['C50'][1]}   L median {P['L50'][0]} -> {P['L50'][1]}",
                 f"edge density x{rec['detail']['ratio']['edge_density']}  (rel x{rec['detail']['ratio'].get('edge_density_rel')})"]
        d.multiline_text((px, yy + 100), '\n'.join(lines), font=F(14), fill=(215, 210, 200), spacing=3)
        y = yy + H + 18
    # ---------------- findings
    notes = json.loads((HERE / 'data/drift-findings.json').read_text()) if (HERE / 'data/drift-findings.json').is_file() else {'lines': []}
    d.text((20, y), 'C. WHAT THE NUMBERS SAY (the Teacher-side reading; owner has not judged this board)', font=F(21, True), fill=(240, 200, 120)); y += 32
    for ln in notes['lines']:
        d.text((30, y), '- ' + ln, font=F(16), fill=(225, 222, 212)); y += 25
    page = page.crop((0, 0, W, y + 20))
    page.save(OUTP); print(OUTP, page.size)


if __name__ == '__main__':
    main()
