"""w1_boards.py: the four W1-A boards -> render/research-w1a-surface-palette/board-0N-*.png.  Venv Python + Pillow.
Every picture on the boards is a crop of a real client render (examples/asset_npc.exe draw, work/img/*.png and
work/proof-img/*.png); nothing is resampled except where a label says "x2 nearest" (pixel-exact enlargement) or
"fit" (LANCZOS downscale of an overview only). Charts are drawn from data/*.json.
usage: python -I -B w1_boards.py 1 2 3 4
"""
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import w1lib as W

IMG = W.WORK / 'img'; PIMG = W.WORK / 'proof-img'
OUT = W.RENDER
BGP = (0x30, 0x2b, 0x25); FG = (235, 230, 220); MUTED = (165, 158, 148); WIN = (110, 200, 120); WEAK = (230, 110, 90)
REAL = (150, 150, 150); ACC = (240, 200, 90)
MEAS = json.loads((W.DATA / 'measure.json').read_text())
IMGM = json.loads((W.DATA / 'image.json').read_text()) if (W.DATA / 'image.json').exists() else {}
CAMS = json.loads((W.DATA / 'cams.json').read_text()) if (W.DATA / 'cams.json').exists() else {}


def font(n, bold=False):
    try:
        return ImageFont.truetype('segoeuib.ttf' if bold else 'segoeui.ttf', n)
    except OSError:
        return ImageFont.load_default()


F = {k: font(v) for k, v in dict(s=15, m=18, l=24, xl=34).items()}
FB = {k: font(v, True) for k, v in dict(s=15, m=18, l=24, xl=38).items()}


def crop(im, pad=6):
    b = W.R.bbox([im])
    if b is None:
        return im
    return im.crop((max(0, b[0] - pad), max(0, b[1] - pad), min(im.width, b[2] + pad), min(im.height, b[3] + pad)))


def fit(im, w, h):
    if im.width <= w and im.height <= h:
        return im
    r = min(w / im.width, h / im.height)
    return im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))), Image.Resampling.LANCZOS)


def x2(im, k=2):
    return im.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)


def paste_c(pg, im, box):
    x, y, w, h = box
    pg.paste(im, (x + (w - im.width) // 2, y + (h - im.height) // 2))


def text(d, xy, s, f=None, fill=FG, w=None):
    f = f or F['m']
    if w is None:
        d.text(xy, s, font=f, fill=fill); return xy[1] + f.size + 4
    words = s.split(); line = ''; y = xy[1]
    for wd in words:
        t = (line + ' ' + wd).strip()
        if d.textlength(t, font=f) > w and line:
            d.text((xy[0], y), line, font=f, fill=fill); y += f.size + 4; line = wd
        else:
            line = t
    if line:
        d.text((xy[0], y), line, font=f, fill=fill); y += f.size + 4
    return y


def img(key, var):
    p = IMG / f'{key}_{var}.png'
    return Image.open(p).convert('RGB') if p.exists() else Image.new('RGB', (40, 40), W.BG)


def detail_window(key, var='lit', size=170):
    """native 3x crop around the most detailed interior window (max Sobel energy), returned x2 nearest."""
    im = img(key, var)
    L = W.lstar(np.asarray(im).astype(float)); m = W.mask_of(im)
    gy, gx = np.gradient(L); g = np.hypot(gx, gy) * m
    best, bx = -1, (0, 0)
    for y in range(0, im.height - size, 12):
        for x in range(0, im.width - size, 12):
            if m[y:y + size, x:x + size].mean() < 0.35:
                continue
            e = g[y:y + size, x:x + size].sum()
            if e > best:
                best, bx = e, (x, y)
    if best < 0:
        c = crop(im); return x2(fit(c, size, size))
    return x2(im.crop((bx[0], bx[1], bx[0] + size, bx[1] + size)))


def one_x(k, src=None):
    im = crop(src if src is not None else img(k, 'lit1x'), 2)
    return x2(im) if max(im.size) < 110 else im


def colour_of(r):
    return WIN if r['grp'] == 'win' else WEAK if r['grp'] == 'weak' else REAL


def tag(r):
    return f"[{r.get('verdict')}]" if r['grp'] != 'real' else f"({r['year']})"


def swatch_row(d, x, y, h, s, Ls, sw=22):
    for i, L in enumerate(Ls):
        c = W.hsl_rgb(W.hsl_pack(h, s, L))
        d.rectangle([x + i * sw, y, x + (i + 1) * sw - 2, y + sw], fill=tuple(int(v) for v in c))
    return x + len(Ls) * sw


def strip_plot(d, x, y, w, metric, cls, label, fmt='{:.2f}', h=58):
    rs = [r for r in MEAS.values() if r['cls'] == cls and r['grp'] != 'atlas' and isinstance(r.get(metric), (int, float)) and r.get(metric) == r.get(metric)]
    if not rs:
        return y
    vals = [r[metric] for r in rs]
    lo, hi = min(vals), max(vals)
    if hi == lo: hi = lo + 1
    real = [r[metric] for r in rs if r['grp'] == 'real']
    p10, p50, p90 = np.percentile(real, [10, 50, 90])
    def X(v): return x + 10 + (w - 20) * (v - lo) / (hi - lo)
    d.text((x, y), f'{label}  [{cls}]   real p10 {fmt.format(p10)} | p50 {fmt.format(p50)} | p90 {fmt.format(p90)}', font=F['s'], fill=MUTED)
    yy = y + 22
    d.rectangle([X(p10), yy, X(p90), yy + 18], fill=(60, 56, 50))
    d.line([X(p50), yy - 2, X(p50), yy + 20], fill=(200, 200, 200), width=2)
    for r in rs:
        if r['grp'] == 'real':
            d.ellipse([X(r[metric]) - 3, yy + 6, X(r[metric]) + 3, yy + 12], fill=REAL)
    k = 0
    for r in rs:
        if r['grp'] in ('win', 'weak'):
            cx = X(r[metric]); c = colour_of(r)
            d.polygon([(cx, yy + 20), (cx - 6, yy + 32), (cx + 6, yy + 32)], fill=c)
            d.text((cx - 20, yy + 33 + 16 * (k % 3)), r['key'][:9], font=F['s'], fill=c); k += 1
    return y + h + 20


def title(d, W_, s, sub):
    d.text((30, 20), s, font=FB['xl'], fill=FG)
    y = 72
    for line in sub:
        y = text(d, (30, y), line, F['m'], MUTED, W_ - 60)
    return y + 10


# ------------------------------------------------------------------------------------------------ board 01
def board1():
    cols = ['kragox', 'vorkath', 'araxxor', 'sol', 'vaelgor2', 'kaelith4', 'kaelith3', 'caldera_roll', 'caldera_clean',
            'tbow', 'helm_v5', 'warhelm2', 'torva_h']
    CW = 360; Wd = 40 + CW * 7
    rows_a = [('lit 3x', 'lit'), ('PAINT only (unlit albedo)', 'unlit'), ('GEOMETRY only (grey, lit)', 'grey')]
    wide = [k for k in ['yama', 'doom', 'verzik3', 'akkha', 'nex', 'vardorvis', 'whisperer', 'leviathan', 'nightmare',
                        'zebak', 'kephri', 'baba', 'tumeken', 'duke', 'branda', 'huey', 'eclipsemoon', 'scurrius',
                        'torva_b', 'oath_b', 'just_h', 'masori_b', 'virtus_h', 'inq_h', 'sunfire_b', 'bloodm_b',
                        'scythe', 'shadow', 'fang', 'soulreaper', 'ward_f', 'ayak', 'emberlight', 'venator',
                        'wardens', 'toa_sarc', 'maximus', 'vard_st', 'nex_altar', 'pmoon_st', 'obelisk', 'brazier',
                        'quiver4']]
    nrow_w = math.ceil(len(wide) / 9)
    Hh = 260 + 2 * (len(rows_a) * (CW + 10) + CW + 300) + nrow_w * 300 + 120 + 9 * 112 + 100
    pg = Image.new('RGB', (Wd, Hh), BGP); d = ImageDraw.Draw(pg)
    y = title(d, Wd, 'Board 01 - Wide-sample surface "texturing", crisp detail and depth (W1-A, all rules UNTESTED)', [
        'Real revision-239 client renders (asset_npc draw). Real NPCs at stand frame 0; ours and items at rest pose. Scenery lit with the NPC light (contrast matched, direction differs). '
        'Rows: LIT 3x | PAINT ONLY (brightness forced to 128) | GEOMETRY ONLY (every face grey, lit) | most-detailed native 3x window x2 nearest | game 1x x2 nearest.',
        'Measured on 123 real models (40 bosses, 35 armour, 26 weapons, 22 scenery; 2017-2025) - key: real bosses put 46% of colour boundaries as MICRO-TONAL steps (dL 1-8, p10 28%); '
        'Vaelgor v2 8%, Kaelith v4 2%, Kaelith v3 21%; Kragox 42%; Caldera V2-Roll 62% vs V2-Clean 0%. Numbers under each column: colours | tones/family | L-step | micro share | bold share.'])
    for blk, keys in enumerate((cols[:7], cols[7:])):
        y += 10
        for j, k in enumerate(keys):
            r = MEAS[k]
            x = 20 + j * CW
            d.text((x + 6, y), r['label'][:30], font=FB['m'], fill=colour_of(r))
            d.text((x + 6, y + 24), f"{tag(r)}  {r['faces']} tris", font=F['s'], fill=MUTED)
            d.text((x + 6, y + 44), f"col {r['n_col']} | t/f {r['tones_per_fam']:.1f} | step {r['step_median']:.0f} | "
                                    f"micro {r.get('boundary_micro_share', 0):.2f} | bold {r.get('boundary_bold_share', 0):.2f}",
                   font=F['s'], fill=FG)
        y += 70
        for rn, var in rows_a:
            d.text((20, y - 2), rn, font=F['s'], fill=ACC)
            for j, k in enumerate(keys):
                paste_c(pg, crop(img(k, var)), (20 + j * CW, y + 16, CW - 8, CW - 10))
            y += CW + 10
        d.text((20, y - 2), 'most-detailed native 3x window, x2 nearest', font=F['s'], fill=ACC)
        for j, k in enumerate(keys):
            paste_c(pg, detail_window(k, 'lit', 160), (20 + j * CW, y + 16, CW - 8, CW - 10))
        y += CW + 10
        d.text((20, y - 2), 'approx. game 1x (R2 scale; x2 nearest when under 110 px)', font=F['s'], fill=ACC)
        for j, k in enumerate(keys):
            paste_c(pg, one_x(k), (20 + j * CW, y + 16, CW - 8, 250))
        y += 280
    # wide sample
    y += 10
    d.text((20, y), 'Wide real sample (lit 3x, fit) - with colours | tones per family | micro-tonal boundary share', font=FB['l'], fill=FG)
    y += 40
    cw = (Wd - 40) // 9
    for i, k in enumerate(wide):
        r = MEAS[k]
        x = 20 + (i % 9) * cw; yy = y + (i // 9) * 300
        paste_c(pg, fit(crop(img(k, 'lit')), cw - 10, 240), (x, yy, cw - 10, 240))
        d.text((x + 4, yy + 242), f"{r['label'][:24]} {tag(r)}", font=F['s'], fill=colour_of(r))
        d.text((x + 4, yy + 262), f"col {r['n_col']} | t/f {r['tones_per_fam']:.1f} | micro {r.get('boundary_micro_share', 0):.2f}",
               font=F['s'], fill=MUTED)
    y += nrow_w * 300 + 20
    d.text((20, y), 'Where ours sit in the real distribution (grey dots = real, band = p10..p90, line = median; green = judged winners, red = weak/regressed)',
           font=FB['m'], fill=FG)
    y += 34
    plots = [('boundary_micro_share', 'boss', 'micro-tonal boundary share (dL 1..8)'),
             ('step_median', 'boss', 'median L step inside a family'),
             ('n_col', 'boss', 'distinct paint colours'),
             ('tones_per_fam', 'boss', 'tones per material family'),
             ('boundary_micro_share', 'weapon', 'micro-tonal boundary share'),
             ('boundary_micro_share', 'armour', 'micro-tonal boundary share'),
             ('crease_density', 'boss', 'fold-line (>=35 deg) density'),
             ('relief2', 'boss', 'high-frequency relief / bbox diagonal', '{:.4f}'),
             ('seam_area_share', 'boss', 'dark seam / framing area share', '{:.3f}')]
    half = (Wd - 60) // 2
    for i, p in enumerate(plots):
        yy = y + (i // 2) * 112
        strip_plot(d, 20 + (i % 2) * (half + 20), yy, half, *p)
    pg = pg.crop((0, 0, Wd, y + math.ceil(len(plots) / 2) * 112 + 30))
    pg.save(OUT / 'board-01-wide-surface-texturing.png')
    print('board 1', pg.size)


# ------------------------------------------------------------------------------------------------ board 02
def board2():
    A = json.loads((W.DATA / 'archetypes.json').read_text())
    PAL = json.loads((W.DATA / 'palette.json').read_text())
    Wd = 2700
    pg = Image.new('RGB', (Wd, 6000), BGP); d = ImageDraw.Draw(pg)
    y = title(d, Wd, 'Board 02 - Cohesive endgame palettes and value architecture (W1-A, UNTESTED)', [
        'Each archetype: real exemplar client renders (lit 3x, fit), their measured HSL16 family ramps (swatches = the real tones, client palette), the pooled PAINTED value budget '
        '(L<=15 | 16-32 | 33-55 | 56-80 | >80) and the SHOWN budget after the client light. HSL16 hue: 0-7 red-orange-gold, 8-12 yellow, 16-28 green, 32-36 cyan, 40-44 blue, 48-52 violet, 56-63 magenta-crimson.',
        'Rule found: real bosses keep their two biggest chromatic families ~6 hue steps apart (median; 34 deg). "Clash mass" (area of a 2nd family >= 16 steps from the 1st, both sat >= 2): '
        f"real p90 {PAL['summary']['clash_p90']:.2f}; ALL five judged winners 0.00; Vaelgor v2 {PAL['summary']['clash_ours']['vaelgor2']:.2f}, Kaelith v4 {PAL['summary']['clash_ours']['kaelith4']:.2f}, Quiver v4 {PAL['summary']['clash_ours']['quiver4']:.2f}."])
    bcol = [(20, 20, 24), (70, 60, 55), (130, 120, 110), (200, 190, 175), (255, 240, 190)]
    def budget(x, y0, vb, w=360, lab=''):
        xx = x
        for i, v in enumerate(vb.values()):
            ww = int(w * v)
            d.rectangle([xx, y0, xx + ww, y0 + 18], fill=bcol[i]); xx += ww
        d.text((x + w + 8, y0 - 1), lab + ' ' + ' '.join(f'{v * 100:.0f}' for v in vb.values()), font=F['s'], fill=MUTED)
    for key, a in A.items():
        d.text((20, y), a['title'], font=FB['l'], fill=ACC)
        d.text((20, y + 32), f"colours p10/50/90 {a['n_col']} | tones/family {a['tones_per_fam']:.1f} | L-step {a['step']:.1f} | "
                             f"mean sat {a['sat_mean']:.2f} | loud (s>=4) {a['loud'] * 100:.0f}% | top-2 hue distance {a['top2']:.0f} steps",
               font=F['m'], fill=FG)
        y0 = y + 64
        mem = [m for m in a['members'] if (IMG / f'{m}_lit.png').exists()][:6]
        for i, m in enumerate(mem):
            paste_c(pg, fit(crop(img(m, 'lit')), 220, 200), (20 + i * 228, y0, 220, 200))
            d.text((24 + i * 228, y0 + 202), MEAS[m]['label'][:24], font=F['s'], fill=MUTED)
        xs = 20 + 6 * 228 + 20
        yy = y0
        for m in a['members'][:8]:
            rl = a['roles'].get(m, {})
            d.text((xs, yy), MEAS[m]['label'][:22], font=F['s'], fill=FG)
            xx = xs + 190
            seen = set()
            for nm in ('body', 'dark', 'metal', 'accent'):
                f = rl.get(nm)
                if not f or (f['h'], f['s']) in seen:
                    continue
                seen.add((f['h'], f['s']))
                d.text((xx, yy), f"{nm} h{f['h']}s{f['s']} {f['area'] * 100:.0f}%", font=F['s'], fill=MUTED)
                xx = swatch_row(d, xx + 130, yy, f['h'], f['s'], f['L'][:14], 14) + 12
            yy += 26
        y0 = max(y0 + 230, yy + 6)
        budget(20, y0, a['value_budget'], lab='painted %'); budget(20, y0 + 24, a['shown_budget'], lab='shown %')
        ours = [o for o in a['ours'] if o in MEAS]
        if ours:
            d.text((900, y0), 'ours in this theme: ' + ', '.join(f"{MEAS[o]['label']} {tag(MEAS[o])}" for o in ours), font=F['s'], fill=FG)
        y = y0 + 64
        d.line([20, y - 10, Wd - 20, y - 10], fill=(60, 56, 50))
    # ours: families + hue wheel
    d.text((20, y), 'Our builds: families (swatches), hue wheel (dot area = family area; ring = saturation), value budgets', font=FB['l'], fill=FG)
    y += 44
    ours = ['kragox', 'caldera_roll', 'obelisk', 'brazier', 'helm_v5', 'vaelgor2', 'kaelith4', 'kaelith3', 'kaelith2',
            'caldera_clean', 'warhelm2', 'quiver4']
    for i, k in enumerate(ours):
        r = MEAS[k]
        x = 20 + (i % 2) * 1340; yy = y + (i // 2) * 250
        paste_c(pg, fit(crop(img(k, 'lit')), 200, 200), (x, yy, 200, 200))
        d.text((x + 210, yy), f"{r['label']} {tag(r)}", font=FB['m'], fill=colour_of(r))
        cm = PAL['subjects'][k]['clash']
        d.text((x + 210, yy + 24), f"col {r['n_col']} | hue fams {r['n_hue_fam']} | top-2 dist {r.get('hue_dist_top2', '-')} | spread {r['hue_spread']:.1f} | "
                                   f"loud {r['sat_loud_share'] * 100:.0f}% | clash {cm:.2f}", font=F['s'], fill=WEAK if cm > 0.1 else FG)
        fy = yy + 50
        for f in [f for f in r['families'] if f['area'] >= 0.02][:5]:
            d.text((x + 210, fy), f"h{f['hue']}s{f['sat']} {f['area'] * 100:.0f}%", font=F['s'], fill=MUTED)
            swatch_row(d, x + 320, fy, f['hue'], f['sat'], f['L_tones'][:24], 14); fy += 20
        budget(x + 210, yy + 160, {b: r[f'val_{b}'] for b in ['deep<=15', 'dark16-32', 'mid33-55', 'light56-80', 'hot>80']}, w=300, lab='painted %')
        cx, cy, R0 = x + 1170, yy + 100, 80
        d.ellipse([cx - R0, cy - R0, cx + R0, cy + R0], outline=(80, 76, 70))
        for hh in range(0, 64, 4):
            a_ = hh / 64 * 2 * math.pi
            c = W.hsl_rgb(W.hsl_pack(hh, 6, 64))
            d.line([cx + (R0 + 4) * math.cos(a_), cy - (R0 + 4) * math.sin(a_), cx + (R0 + 12) * math.cos(a_), cy - (R0 + 12) * math.sin(a_)], fill=tuple(int(v) for v in c), width=4)
        for f in r['families']:
            if f['area'] < 0.02: continue
            a_ = f['hue'] / 64 * 2 * math.pi; rr = R0 * f['sat'] / 7
            px, py = cx + rr * math.cos(a_), cy - rr * math.sin(a_)
            s_ = 4 + 26 * math.sqrt(f['area'])
            c = W.hsl_rgb(W.hsl_pack(f['hue'], f['sat'], max(40, int(f['L_med']))))
            d.ellipse([px - s_, py - s_, px + s_, py + s_], fill=tuple(int(v) for v in c), outline=(240, 240, 240))
    y += 6 * 250 + 20
    pg = pg.crop((0, 0, Wd, y)); pg.save(OUT / 'board-02-endgame-palettes.png'); print('board 2', pg.size)


# ------------------------------------------------------------------------------------------------ board 03
def board3():
    TX = json.loads((W.DATA / 'texatlas.json').read_text())
    Wd = 2700
    pg = Image.new('RGB', (Wd, 9000), BGP); d = ImageDraw.Draw(pg)
    y = title(d, Wd, 'Board 03 - Authentic Jagex texture, transparency and emissive craft atlas (W1-A, UNTESTED)', TX['header'])
    d.text((20, y), 'Most-used textures in models >= id 35000 (texture tile, id, models using it, faces, animated?)', font=FB['l'], fill=FG)
    y += 40
    for i, t in enumerate(TX['top_textures'][:24]):
        x = 20 + (i % 12) * 222; yy = y + (i // 12) * 200
        p = W.WORK / 'tex' / f"tex-{t['id']}.png"
        if p.exists():
            paste_c(pg, Image.open(p).convert('RGB').resize((128, 128), Image.Resampling.NEAREST), (x, yy, 200, 130))
        d.text((x + 10, yy + 134), f"tex {t['id']}: {t['models']} models", font=F['s'], fill=FG)
        d.text((x + 10, yy + 152), f"{t['faces']} faces{' ANIM' if t['anim'] else ''}", font=F['s'], fill=ACC if t['anim'] else MUTED)
        d.text((x + 10, yy + 170), t['use'][:26], font=F['s'], fill=MUTED)
    y += 2 * 200 + 20
    d.text((20, y), 'Exemplars: LIT 3x | MATERIAL MAP: grey = opaque bare HSL | texture kept as is | cyan = soft alpha 1-50 | magenta = glass 51-150 | blue = faint 151-253 | yellow = translucent hot L>=90',
           font=FB['l'], fill=FG)
    y += 40
    ex = TX['exemplars']
    for i, e in enumerate(ex):
        x = 20 + (i % 4) * 670; yy = y + (i // 4) * 440
        for j, var in enumerate(('lit', 'mat')):
            p = W.WORK / 'texatlas' / f"{e['key']}-{var}.png"
            if p.exists():
                paste_c(pg, fit(crop(Image.open(p).convert('RGB')), 300, 330), (x + j * 310, yy, 300, 330))
        d.text((x, yy + 334), e['label'][:60], font=FB['s'], fill=FG)
        text(d, (x, yy + 354), e['note'], F['s'], MUTED, 640)
    y += math.ceil(len(ex) / 4) * 440 + 20
    pg = pg.crop((0, 0, Wd, y)); pg.save(OUT / 'board-03-textures-alpha-craft.png'); print('board 3', pg.size)


# ------------------------------------------------------------------------------------------------ board 04
def board4():
    PM = json.loads((HERE / 'proof' / 'measure.json').read_text())
    keys = ['kragox', 'vaelgor2', 'kaelith4', 'kaelith3', 'kaelith2', 'vorkath', 'araxxor', 'sol', 'yama', 'verzik3']
    CW = 300; Wd = 40 + CW * len(keys)
    pg = Image.new('RGB', (Wd, 7000), BGP); d = ImageDraw.Draw(pg)
    y = title(d, Wd, 'Board 04 - Boss autopsy: Kragox vs Vaelgor v2 vs Kaelith v2/v3/v4 vs Vorkath, Araxxor, Sol, Yama, Verzik + controlled proof (UNTESTED)', [
        'Rows: LIT 3x (fit) | PAINT ONLY | GEOMETRY ONLY | game 1x x2 nearest. Real NPCs at stand frame 0 with their own definition light; ours at rest pose, ambient 0 contrast 0.'])
    for j, k in enumerate(keys):
        r = MEAS[k]; x = 20 + j * CW
        d.text((x + 4, y), r['label'][:24], font=FB['s'], fill=colour_of(r))
        d.text((x + 4, y + 20), f"{tag(r)} col {r['n_col']} t/f {r['tones_per_fam']:.1f}", font=F['s'], fill=MUTED)
        d.text((x + 4, y + 38), f"micro {r.get('boundary_micro_share', 0):.2f} deep {r['val_deep<=15'] * 100:.0f}% clash "
                                f"{json.loads((W.DATA / 'palette.json').read_text())['subjects'][k]['clash']:.2f}", font=F['s'], fill=MUTED)
    y += 64
    for rn, var in (('lit 3x', 'lit'), ('paint only', 'unlit'), ('geometry only', 'grey')):
        d.text((20, y), rn, font=F['s'], fill=ACC)
        for j, k in enumerate(keys):
            paste_c(pg, fit(crop(img(k, var)), CW - 8, CW - 10), (20 + j * CW, y + 18, CW - 8, CW - 10))
        y += CW + 14
    d.text((20, y), 'approx. game 1x (x2 nearest under 110 px, then fit to the cell)', font=F['s'], fill=ACC)
    for j, k in enumerate(keys):
        paste_c(pg, fit(one_x(k), CW - 8, 260), (20 + j * CW, y + 18, CW - 8, 260))
    y += 290
    # proof
    d.line([20, y, Wd - 20, y], fill=(90, 85, 80), width=2); y += 14
    d.text((20, y), 'CONTROLLED PROOF (one variable): A shipped | B plate-ramp micro-tonal L only (hue, sat, plate mean L, geometry, alpha, priorities FROZEN) | '
                    'C palette-only hue/sat (L frozen) | D = B+C | E value-architecture only (family L ranges remapped, hue/sat frozen) | F = E+C', font=FB['m'], fill=FG)
    y += 34
    for key in ('vaelgor2', 'kaelith4'):
        d.text((20, y), MEAS[key]['label'] + ' ' + tag(MEAS[key]), font=FB['l'], fill=WEAK); y += 36
        cw = (Wd - 40) // 6
        for i, nm in enumerate('ABCDEF'):
            m = PM[f'{key}-{nm}']
            d.text((20 + i * cw, y), f"{nm}: col {m['n_col']} t/f {m['tones_per_fam']:.1f} step {m['step_median']:.0f} micro {m['boundary_micro_share']:.2f}", font=F['s'], fill=FG)
            d.text((20 + i * cw, y + 18), f"bold {m['boundary_bold_share']:.2f} deep {m['val_deep<=15'] * 100:.0f}% sat {m['sat_mean']:.1f} | 3x hf {m['img3_hf']:.2f}", font=F['s'], fill=MUTED)
        y += 44
        for tagv in ('3x', '3x-b'):
            for i, nm in enumerate('ABCDEF'):
                im = Image.open(PIMG / f'{key}-{nm}-{tagv}.png').convert('RGB')
                paste_c(pg, crop(im), (20 + i * cw, y, cw - 10, 400))
            y += 410
        # detail windows: same window for all four variants
        base = Image.open(PIMG / f'{key}-A-3x.png').convert('RGB')
        L = W.lstar(np.asarray(base).astype(float)); m_ = W.mask_of(base)
        size = 150; best, bx = -1, (0, 0)
        gy_, gx_ = np.gradient(L); g_ = np.hypot(gx_, gy_) * m_
        for yy in range(0, base.height - size, 8):
            for xx in range(0, base.width - size, 8):
                cov = m_[yy:yy + size, xx:xx + size].mean()
                e = cov * 1000 + g_[yy:yy + size, xx:xx + size].sum() / 50
                if cov > 0.5 and e > best: best, bx = e, (xx, yy)
        for i, nm in enumerate('ABCDEF'):
            im = Image.open(PIMG / f'{key}-{nm}-3x.png').convert('RGB').crop((bx[0], bx[1], bx[0] + size, bx[1] + size))
            paste_c(pg, x2(im), (20 + i * cw, y, cw - 10, 2 * size))
        d.text((20, y + 2 * size + 2), 'same native 3x window, x2 nearest', font=F['s'], fill=ACC)
        y += 2 * size + 26
        for i, nm in enumerate('ABCDEF'):
            im = Image.open(PIMG / f'{key}-{nm}-1x.png').convert('RGB')
            paste_c(pg, one_x(key, im), (20 + i * cw, y + 20, cw - 10, 300))
        d.text((20, y + 2), 'approx. game 1x (x2 nearest when under 110 px)', font=F['s'], fill=ACC)
        y += 330
        # Kragox for reference at the same 1x
        d.line([20, y, Wd - 20, y], fill=(60, 56, 50)); y += 10
    pg = pg.crop((0, 0, Wd, y)); pg.save(OUT / 'board-04-kragox-vs-bosses-ablation.png'); print('board 4', pg.size)


if __name__ == '__main__':
    for a in sys.argv[1:]:
        {'1': board1, '2': board2, '3': board3, '4': board4}[a]()
