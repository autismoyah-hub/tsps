"""r6_boards.py: R6 Part A boards.

    P r6_boards.py 1      -> render/research-r6-scenery-ui-mastery/board-01-scenery-carving-and-banding.png
    P r6_boards.py 2      -> render/research-r6-scenery-ui-mastery/board-02-organic-and-lighting-mastery.png

Columns per subject row:
  1 WIRE      unlit albedo dimmed + the boundaries between visible triangles (r6lib.raster, orthographic, yaw 22, pitch 31)
  2 UNLIT     flat painted albedo through the client palette (what each face shows at brightness 128); textured faces
              are a magenta checker
  3 LIT 3/4   the revision-239 client's loc path on the Fortis Colosseum sand (1824, 3106), loc light, a player for
              scale (asset_arena.exe via research-environments-craft/board_study.capture), yaw 22
  4 LIT SIDE  the same, yaw 112, no player
  5 LIT REAR  the same, yaw 202, no player
  6 SILHOUETTE eight yaws (0..315 step 45) at pitch 0, same scale: does it stay iconic from every side?
  7 BANDS     front, pitch 0, unlit; right of it the per-row median painted L (the value bands)
Then the measured numbers (r6_measure.py, data/measure.json). Strips under the rows: 3x CAP and 3x BASE crops of
the wire view (board 1); board 2: 3x canopy/trunk crops and our proof tree drawn by the client at the ambient /
contrast pairs real organic pieces ship with. Captures are cached in work/cap/. UNTESTED analysis.
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r6lib as L  # noqa: E402

CAP = L.WORK / 'cap'; CAP.mkdir(exist_ok=True)
CW, CH = 210, 270          # cell
BG = (18, 18, 20)


def font(n, bold=False):
    for f in (('segoeuib.ttf' if bold else 'segoeui.ttf'), 'arial.ttf'):
        try:
            return ImageFont.truetype(f, n)
        except OSError:
            pass
    return ImageFont.load_default()


def lit(s, yaw, player, tag=''):
    p = CAP / f"{s['key']}{tag}-y{yaw}{'-p' if player else ''}.png"
    if p.exists():
        return np.asarray(Image.open(p).convert('RGB'))
    im, _ = L.client_lit(s, yaw, cell=(CW, CH), player=player)
    L.save(im, p)
    return im


def silhouettes(s):
    sil = []
    frame = None
    for yaw in range(0, 360, 45):
        r = L.raster(s, yaw, 0, 120, 160, frame=frame)
        if frame is None:
            frame = r['frame']
        a = np.full(r['cover'].shape + (3,), 30, np.uint8)
        a[r['cover']] = (215, 205, 180)
        sil.append(a)
    top = np.concatenate([np.pad(x, ((0, 0), (0, 2), (0, 0))) for x in sil[:4]], 1)
    bot = np.concatenate([np.pad(x, ((0, 0), (0, 2), (0, 0))) for x in sil[4:]], 1)
    im = Image.fromarray(np.concatenate([top, np.zeros((4, top.shape[1], 3), np.uint8), bot], 0))
    return np.asarray(im.resize((CW, int(im.height * CW / im.width)), Image.LANCZOS))


def bands_view(s):
    r = L.raster(s, 0, 0, 130, CH)
    alb = L.albedo(r, BG)
    g = s['_geo']
    Lp = (np.asarray(g['colors']) & 127).astype(float)
    Lp[np.asarray(g['tex']) >= 0] = np.nan
    graph = np.full((CH, CW - 130, 3), BG, np.uint8)
    graph[:, 0] = (60, 60, 60)
    for y in range(CH):
        f = r['fid'][y][r['cover'][y]]
        if len(f):
            v = Lp[f]
            if np.isnan(v).all():
                continue
            m = np.nanmedian(v)
            w = int(m / 127 * (CW - 132))
            shade = L.PAL[np.asarray(g['colors'])[f][np.nanargmin(np.abs(v - m))]]
            graph[y, 1:1 + w] = shade
            graph[y, 1 + w:3 + w] = (230, 230, 230)
    return np.concatenate([alb, graph], 1)


def crop_band(s, which):
    """3x crop of the top 30% (cap) or the bottom 25% (base) of the wire view."""
    r = L.raster(s, 22, 31, CW, CH, ss=3)
    w = L.wire(r, BG, (235, 235, 235), dim=0.85)
    ys = np.nonzero(r['cover'].any(1))[0]; xs = np.nonzero(r['cover'].any(0))[0]
    y0, y1 = ys.min(), ys.max()
    h = y1 - y0
    if which == 'cap':
        a, b = y0, y0 + int(0.32 * h)
    else:
        a, b = y1 - int(0.27 * h), y1 + 1
    sub = w[a:b, xs.min():xs.max() + 1]
    im = Image.fromarray(sub)
    sc = min(300 / im.width, 230 / im.height)
    return np.asarray(im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.NEAREST))


def metrics_text(r):
    v, p, ge, li = r['views'], r['profile'], r['geometry'], r['light']
    o = r['organic']
    t = [f"{r['faces_drawn']} tris  {r['size'][0]}x{r['size'][1]}  amb {r['ambient']} con {r['contrast']}",
         f"flat {r['flat_share']:.0%}  split normals {r['split_positions']}",
         f"colours {r['colours_all']} (seen {v['colours_seen']})  tones {v['main_tones']}",
         f"near-black {v['near_black']:.0%}  dark<28 {v['dark']:.0%}  S0 grey {v['grey_s0']:.0%}",
         f"bands {p['bands']} (dark {p['dark_bands']})  base dL {p['base_contrast']:+.0f} dHue {p['base_hue_shift']:.0f}",
         f"ledges {p['ledges']}  taper {p['taper']:.2f}  concave {ge['folds_all']['concave']:.3f}",
         f"broad planes {ge['broad_plane_share']:.2f}  planar {ge['folds_all']['planar']:.2f}",
         f"silhouette 8-yaw min/max {p['silhouette_constancy']:.2f}",
         f"side/front width (upper) {p['side_front_ratio_upper']:.2f}",
         f"lit L p50 {li['lit_L_p50']:.0f} span {li['lit_span']:.0f}  light r2 {li['r2_light']:.2f}",
         f"pieces {o['shells']}  sunk {o['sunk']:.0f}  ground faces {o['low_face_share']:.0%}"]
    if v.get('textured_seen'):
        t.append(f"TEXTURED {v['textured_seen']:.0%} of seen pixels")
    return t


def board(keys, title, sub, out, strips):
    M = json.loads((L.DATA / 'measure.json').read_text())
    heads = ['WIRE (unlit, edges)', 'UNLIT ALBEDO', 'CLIENT LIT 3/4 (Fortis)', 'CLIENT LIT SIDE', 'CLIENT LIT REAR',
             'SILHOUETTE x8 yaws', 'FRONT + value bands']
    TXT = 330
    gap = 8
    lab = 22
    rowh = CH + lab + gap
    W = 7 * (CW + gap) + TXT + gap * 2
    fs, fm, fb, ft = font(13), font(14, True), font(15, True), font(22, True)
    head = 140
    total_strip = sum(h for _, h, _ in strips)
    H = head + len(keys) * rowh + total_strip + 40
    img = Image.new('RGB', (W, H), (26, 25, 23))
    d = ImageDraw.Draw(img)
    d.text((gap, 10), title, fill=(240, 228, 196), font=ft)
    for k, line in enumerate(sub):
        d.text((gap, 44 + 19 * k), line, fill=(175, 170, 158), font=fs)
    y = head
    for col, h_ in enumerate(heads):
        d.text((gap + col * (CW + gap), y - 18), h_, fill=(220, 205, 170), font=fm)
    for key in keys:
        s = L.subject(key)
        s['_geo'] = L.geo(s)
        r3 = L.raster(s, 22, 31, CW, CH, ss=1)
        cells = [L.wire(L.raster(s, 22, 31, CW, CH, ss=2), BG, (240, 240, 240), 0.6), L.albedo(r3, BG),
                 lit(s, 22, True), lit(s, 112, False), lit(s, 202, False), silhouettes(s), bands_view(s)]
        name = M[key]['label']
        colr = (255, 200, 120) if s['ours'] else (205, 225, 245)
        d.text((gap, y + 2), name, fill=colr, font=fb)
        x = gap
        for c in cells:
            im = Image.fromarray(np.asarray(c).astype(np.uint8))
            if im.width != CW:
                im = im.resize((CW, int(im.height * CW / im.width)), Image.LANCZOS)
            if im.height > CH:
                im = im.crop((0, 0, CW, CH))
            img.paste(im, (x, y + lab))
            x += CW + gap
        for k, line in enumerate(metrics_text(M[key])):
            d.text((x + 4, y + lab + 2 + 19 * k), line, fill=(215, 210, 195) if k else colr, font=fs)
        y += rowh
        print('row', key, flush=True)
    for name, h, fn in strips:
        d.text((gap, y + 4), name, fill=(240, 228, 196), font=fb)
        fn(img, d, y + 28, W)
        y += h
    img = img.crop((0, 0, W, y + 10))
    img.save(out)
    print('board', out, img.size)


def strip_crops(keys, which, labelfn=None):
    def f(img, d, y, W):
        x = 8
        for key in keys:
            s = L.subject(key); s['_geo'] = L.geo(s)
            a = crop_band(s, which)
            im = Image.fromarray(a)
            if x + im.width > W:
                break
            img.paste(im, (x, y + 18))
            d.text((x, y), (labelfn or (lambda k: k))(key), fill=(200, 195, 180), font=font(12))
            x += im.width + 10
    return f


def strip_light(img, d, y, W):
    """our proof tree drawn by the client at the ambient / contrast pairs real organic pieces ship with."""
    pairs = [(15, 15, 'ours as shipped'), (20, 15, 'cypress/tree root'), (15, 20, 'pine'), (25, 30, 'oak'),
             (-10, 20, 'Custodia roots'), (0, 35, 'essence crystals'), (30, 10, 'brighter, flatter')]
    s = L.subject('tree')
    src = Path(s['effect'].split(':', 1)[1])
    x = 8
    for amb, con, why in pairs:
        txt = src.read_text().splitlines()
        txt = [l for l in txt if not l.startswith(('ambient=', 'contrast='))] + [f'ambient={amb}', f'contrast={con}']
        p = L.WORK / f'tree-a{amb}-c{con}.loc'
        p.write_text('\n'.join(txt) + '\n')
        s2 = dict(s, effect='locf:' + p.as_posix(), key=f'tree-a{amb}-c{con}')
        im = Image.fromarray(lit(s2, 22, False))
        img.paste(im, (x, y + 36))
        d.text((x, y), f'ambient {amb} contrast {con}', fill=(220, 210, 190), font=font(13, True))
        d.text((x, y + 17), why, fill=(170, 165, 150), font=font(12))
        x += im.width + 8


def main():
    which = sys.argv[1:] or ['1', '2']
    arch = ['obelisk', 'brazier'] + [k for k, _, _ in L.ARCH]
    org = ['tree'] + [k for k, _, _ in L.ORGANIC]
    lbl = lambda k: L.subject(k)['label'].split(' (')[0][:34]
    if '1' in which:
        board(arch, 'R6 board-01: carved stone relief, masonry banding and 360-degree silhouettes - OURS (orange) vs real 2022-2025 Jagex scenery (blue)',
              ['Unlit columns: numpy orthographic raster through the client palette (not the client). Lit columns: the revision-239 client loc path on the Fortis sand, loc light.',
               'Numbers: r6_measure.py (env_study scale). "seen" = over the visible pixels of 8 game-pitch views. Cache-derived, private. Every reading is UNTESTED analysis, not acceptance.',
               'Look for: Obelisk side/front 0.22 (a slab edge-on) vs real 0.53-1.00; Brazier 58% flat faces, 34 seen colours, 13 tones vs real 0-4% flat (necro obelisk 64%), 5-15 colours.'],
              L.RENDER / 'board-01-scenery-carving-and-banding.png',
              [('CAP / CORNICE at 3x (wire over albedo, yaw 22): how the top is cut', 290, strip_crops(arch[:6], 'cap', lbl)),
               ('', 290, strip_crops(arch[6:], 'cap', lbl)),
               ('PLINTH / BASE at 3x: banding, notches and ground contact', 270, strip_crops(arch[:6], 'base', lbl)),
               ('', 270, strip_crops(arch[6:], 'base', lbl))])
    if '2' in which:
        board(org, 'R6 board-02: organic scenery (trees, roots, rock, crystals, vines) and loc lighting - OURS proof tree (orange) vs real 2022-2025 (blue)',
              ['Unlit columns: numpy orthographic raster through the client palette (magenta checker = textured face). Lit: revision-239 client on the Fortis sand.',
               'The 2024 Varlamore oak 51772 is 87% TEXTURED (textures 8, 60): a counterexample to env-craft\'s "0 of 20 scenery models use a texture".',
               'Bottom strip: our tree drawn by the client at the ambient/contrast pairs the real pieces ship with. UNTESTED analysis, cache-derived, private.'],
              L.RENDER / 'board-02-organic-and-lighting-mastery.png',
              [('CANOPY / CROWN at 3x (wire over albedo): card and cluster grammar', 290, strip_crops(org[:6], 'cap', lbl)),
               ('TRUNK BASE / GROUND CONTACT at 3x: root flare, bark blocking, grounding', 270, strip_crops(org[:6], 'base', lbl)),
               ('', 270, strip_crops(org[6:], 'base', lbl)),
               ('OUR PROOF TREE under the ambient / contrast of real organic locs (client, Fortis, yaw 22)', 380, strip_light)])


if __name__ == '__main__':
    main()
