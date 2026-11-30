"""r2_boards.py: the three R2 boards (client renders only: examples/asset_npc.exe draw).

    P r2_boards.py [1] [2] [3]   -> render/research-r2-jagex-shading/board-0N-*.png

board-01  Jagex vs ours: lit 3x | unlit albedo (paint only) | paint-deviation map | grey (normals only) | lit 1x x2
board-02  stripped-mesh repaint proof (data/proof.json from r2_proof.py): 3x and 1x x2
board-03  normals and seams: lit | grey as shipped | render-type map | grey all-smooth | paint all-smooth
"""
import json, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r2lib as R
import r2_render as RR
import r2_features as RF
import r2_measure as RM

OUT = R.RENDER
BGP = R.BG
WHITE = (235, 235, 235); DIM = (175, 180, 188); GOLD = (255, 214, 120); TEAL = (150, 214, 205); RED = (240, 140, 120)


def font(n, bold=False):
    try:
        return ImageFont.truetype('segoeuib.ttf' if bold else 'segoeui.ttf', n)
    except OSError:
        return ImageFont.load_default()


def px_per_unit(s):
    return 0.455 if s['kind'] == 'worn' else 0.26


def one_x_target(s):
    M = R.combined(s['parts'])
    sc = [int(x.split('=')[1].split(',')[1]) for x in s.get('extra', []) if x.startswith('scale=')]
    sc = sc[0] / 128 if sc else 1.0
    V = M['V'].astype(float) * sc
    h = np.ptp(V[:, 1]); w = max(np.ptp(V[:, 0]), np.ptp(V[:, 2]))
    return max(12, int(round(px_per_unit(s) * max(h, w / 1.6))))


def x2(im):
    return im.resize((im.width * 2, im.height * 2), Image.Resampling.NEAREST)


def facts(key):
    """the per-row numbers shown on board-01."""
    T = RF.table(key)
    op, A, L, o, sat = T['op'], T['A'], T['L'], T['cues']['open'], T['s']
    ex = op & (o >= 0.8); hid = op & (o < 0.6)
    med = lambda s: RM.wq(L[s], A[s] + 1e-9, .5) if s.any() else float('nan')
    M = T['M']
    lit = R.light(M)
    drawn = lit['kind'] < 2
    flat = A[drawn & (M['rt'] == 1)].sum() / A[drawn].sum()
    X, y, w, sel = RF.design(T)
    i = RF.CUES.index('plate_open')
    return dict(flat=flat, hid_minus_exp=med(hid) - med(ex), exp_dark=A[ex & (L < 15)].sum() / max(A[ex].sum(), 1e-9),
                sat0=A[op & (sat == 0)].sum() / A[op].sum(), r_open=RF.wr(X[:, i], y, w) if len(y) > 2 else float('nan'))


def page_rows(title, subtitle, heads, rows, colw=None, notes=()):
    """rows: list of (label, caption, [images]). One column width per column (max over rows)."""
    ncol = len(heads)
    colw = colw or [max(r[2][k].width for r in rows if k < len(r[2])) for k in range(ncol)]
    gap, lw = 16, 250
    W = lw + sum(colw) + gap * ncol + 20
    H = 120 + sum(max(im.height for im in r[2]) + 30 for r in rows) + 40 + 22 * len(notes)
    pg = Image.new('RGB', (W, H), BGP); d = ImageDraw.Draw(pg)
    d.text((20, 12), title, font=font(28, True), fill=WHITE)
    d.multiline_text((20, 50), subtitle, font=font(15), fill=DIM, spacing=2)
    xs, x = [], lw
    for k in range(ncol):
        xs.append(x); x += colw[k] + gap
    y = 50 + 20 * (subtitle.count('\n') + 1) + 14
    for k, h in enumerate(heads):
        d.text((xs[k], y), h, font=font(15, True), fill=GOLD if k == 0 else TEAL)
    y += 28
    for label, cap, ims in rows:
        rh = max(im.height for im in ims)
        d.text((20, y + 2), label, font=font(16, True), fill=WHITE if not label.startswith('OURS') else RED)
        d.multiline_text((20, y + 26), cap, font=font(13), fill=DIM, spacing=3)
        for k, im in enumerate(ims):
            pg.paste(im, (xs[k] + (colw[k] - im.width) // 2, y + (rh - im.height) // 2))
        y += rh + 30
    for n in notes:
        d.text((20, y), n, font=font(14), fill=DIM); y += 22
    return pg.crop((0, 0, W, y + 16))


# ------------------------------------------------------------------------------------------------------- board 1
B1_KEYS = ['torva', 'oathplate', 'justiciar', 'dizana', 'tbow', 'sol', 'vorkath', 'araxxor', 'pillar', 'infernal',
           'warhelm', 'quiver4', 'vaelgor', 'kaelith', 'obelisk', 'caldera']


def board1():
    rows = []
    for k in B1_KEYS:
        s = R.subject(k)
        defs = RR.standard(s)
        t1 = one_x_target(s)
        big = RR.shots(s, [defs[v] for v in ('lit', 'unlit', 'dev', 'grey')], max(190, min(300, round(1.2 * t1))))
        one = RR.shots(s, [defs['lit']], t1)[0]
        one = x2(one) if t1 < 80 else one
        f = facts(k)
        cap = (f"flat-shaded {f['flat']:.0%}   no-colour (s0) {f['sat0']:.0%}\n"
               f"hidden - exposed L {f['hid_minus_exp']:+.0f}\n"
               f"near-black on exposed {f['exp_dark']:.0%}\n"
               f"r(L, plate openness) {f['r_open']:+.2f}")
        rows.append((s['name'].replace(' (textured)', ''), cap, big + [one]))
        print('board1', k, flush=True)
    heads = ['LIT (client, close-up)', 'UNLIT ALBEDO (paint only)', 'PAINT DEVIATION from material median',
             'GREY (normals / Gouraud only)', 'LIT game 1x (x2 nearest if small)']
    pg = page_rows('R2 board 01 · Jagex vs ours · what is paint and what is light   (UNTESTED analysis, not a verdict)',
                   'All pictures by the client (asset_npc draw: Model::combine, Model::light, actor painter). Unlit = brightness forced to 128, '
                   'so the colour IS the painted HSL.\nDeviation: grey = on the material median, orange/light = lighter, blue/dark = darker. '
                   'Scenery (pillar, obelisk) drawn with the NPC light direction (-30,-50,-30), not the object light: flagged.',
                   heads, rows,
                   notes=['Read across a row: Jagex rows are 100% smooth-shaded (column 4 is a soft continuous gradient); Quiver v4 76%, Vaelgor 100%, '
                          'Kaelith 21% flat: their column 4 shows hard triangle steps.',
                          "Jagex near-black is a GRAPHIC element on exposed faces (Torva slit, Twisted bow, pillar bands); ours sits in holes. "
                          'Jagex main materials are mostly tinted (s1-s3) or hued; ours mostly s0 grey.'])
    OUT.mkdir(parents=True, exist_ok=True)
    pg.save(OUT / 'board-01-jagex-vs-ours-shading.png'); print('saved board 1', pg.size)


# ------------------------------------------------------------------------------------------------------- board 2
def board2():
    P = json.loads((R.DATA / 'proof.json').read_text())
    rows = []
    for key in ['torva', 'dizana', 'vorkath', 'warhelm', 'quiver4']:
        s = R.subject(key); rec = P[key]; defs = rec['defs']; sc = rec['scores']
        if key in ('warhelm', 'quiver4'):
            order = ['real', 'v1', 'v2auto', 'v2roles'] + (['original+smooth', 'v2roles+smooth'] if 'v2roles+smooth' in defs else [])
            names = {'real': 'ORIGINAL (as judged)', 'v1': 'osrs_paint v1', 'v2auto': 'v2 auto', 'v2roles': 'v2 + own role map',
                     'original+smooth': 'original paint, ALL SMOOTH', 'v2roles+smooth': 'v2 roles, ALL SMOOTH'}
        else:
            order = ['real', 'stripped', 'v1', 'v2auto', 'v2roles']
            names = {'real': 'REAL Jagex paint', 'stripped': 'stripped: 1 colour / material', 'v1': 'osrs_paint v1 (materials)',
                     'v2auto': 'v2 auto (materials)', 'v2roles': 'v2 + plate role map'}
        big = RR.shots(s, [defs[n] for n in order], 230)
        t1 = one_x_target(s)
        one = RR.shots(s, [defs[n] for n in order], t1)
        one = [x2(im) for im in one] if t1 < 80 else one
        def cap(n):
            d = sc.get(n, {})
            t = []
            if 'r_z' in d and key not in ('warhelm', 'quiver4'):
                t.append(f"pattern r {d['r_z']:+.2f}")
            if n != 'real':
                t.append(f"render |dL*| {d.get('image_dLstar_vs_real', 0):.1f}")
            return '  '.join(t)
        big = [labelled(im, names[n], cap(n)) for im, n in zip(big, order)]
        title = s['name']
        rc = rec['scores']
        roles = list(rec['roles'].items())
        if key not in ('warhelm', 'quiver4'):
            caption = ('role map painted flat (not drawn):\n pattern r '
                       f"{rc['rolesflat']['r_z']:+.2f}, |dL*| {rc['rolesflat']['image_dLstar_vs_real']:.1f}\n"
                       + 'roles ' + ' '.join(f"{k} {v:.0%}" for k, v in roles[:2]) + '\n '
                       + ' '.join(f"{k} {v:.0%}" for k, v in roles[2:]))
        else:
            caption = '|dL*| here = distance from OUR original\n(not from any real model)\nroles = our own shipped darks/lights'
        rows.append((title + ' · close-up', caption, big))
        rows.append(('   game 1x' + (', shown x2 nearest' if t1 < 80 else ' (native)'), '', one))
        print('board2', key, flush=True)
    ncol = max(len(r[2]) for r in rows)
    for r in rows:
        while len(r[2]) < ncol:
            r[2].append(Image.new('RGB', (1, 1), BGP))
    heads = [f'column {i + 1}' for i in range(ncol)]
    pg = page_rows('R2 board 02 · stripped-mesh repaint proof   (UNTESTED; for the owner to judge)',
                   'Real meshes: every face colour discarded; kept = material tag + ONE base colour per material. v2 weights were locked on a DEV set '
                   '(Oathplate, Justiciar, Twisted bow, Sol, Araxxor, Wardens pillar) before these test meshes were scored.\n'
                   'pattern r = correlation with the real per-face lightness inside each material; |dL*| = mean CIE L* difference from the real lit render.',
                   heads, rows,
                   notes=['RESULT (strict material tags): neither procedural painter recovers Jagex paint: v1 pattern r +0.30..+0.71, v2 auto -0.12..+0.46 -- v2 auto is WORSE than v1 on all three test meshes. '
                          'On Dizana and Vorkath the flat stripped colours are CLOSER to the real render than either painter.',
                          'A 4-level per-PLATE role map (void/dark/body/light) painted flat gets r +0.61..+0.75 and the lowest render error; v2 on top of it does not beat it painted flat.',
                          'Warhelm and Quiver v4 barely change under any repaint (|dL*| 2-6): their verdicts are not about the shading formula. Quiver v4 all-smooth softens its faceted leather and strap.'])
    pg.save(OUT / 'board-02-stripped-mesh-repaint-proof.png'); print('saved board 2', pg.size)


def labelled(im, a, b):
    w = max(im.width, 170)
    out = Image.new('RGB', (w, im.height + 40), BGP)
    out.paste(im, ((w - im.width) // 2, 40))
    d = ImageDraw.Draw(out)
    d.text((2, 0), a, font=font(13, True), fill=TEAL)
    d.text((2, 19), b, font=font(12), fill=DIM)
    return out


# ------------------------------------------------------------------------------------------------------- board 3
B3_KEYS = ['torva', 'sol', 'vorkath', 'dizana', 'quiver4', 'vaelgor', 'kaelith', 'caldera']


def board3():
    meas = json.loads((R.DATA / 'measure.json').read_text())
    rows = []
    for k in B3_KEYS:
        s = R.subject(k); M = R.combined(s['parts'])
        defs = RR.standard(s)
        rtmap = np.where(M['tex'] >= 0, M['colors'], np.where(M['rt'] == 1, R.hsl_pack(6, 6, 70), R.hsl_pack(0, 0, 60)))
        defs['rtmap'] = RR.build(s, 'rtmap', rtmap, unlit=True)
        order = ['lit', 'grey', 'rtmap']
        if 'smooth' in defs:
            allsm = np.where(M['rt'] >= 2, M['rt'], 0)
            defs['paint_smooth'] = RR.build(s, 'paint-smooth', None, allsm)
            order += ['smooth', 'paint_smooth']
        ims = RR.shots(s, [defs[v] for v in order], 200)
        m = meas[k]
        cap = (f"flat-shaded faces {m['flat_share']:.0%}\nsplit normals {m['split_share']:.0%} of positions\n"
               f"Gouraud range in a face {m['gouraud_within_face_bright_mean']:.0f} (of 128)\n"
               f"faces {m['faces']}  parts {m['parts']}")
        if 'smooth' not in defs:
            cap += '\n(no render-type stream: every\n face already smooth)'
        rows.append((s['name'], cap, ims))
        print('board3', k, flush=True)
    for r in rows:
        while len(r[2]) < 5:
            r[2].append(Image.new('RGB', (1, 1), BGP))
    heads = ['LIT as shipped', 'GREY, normals as shipped', 'RENDER TYPE (orange = flat)', 'GREY, all faces SMOOTH',
             'shipped PAINT, all faces SMOOTH']
    pg = page_rows('R2 board 03 · Gouraud normals, flat vs smooth, and where hard lines come from   (UNTESTED)',
                   'model_light.rs: a smooth face gets a brightness per CORNER from the summed normals of every smooth face on that vertex index; '
                   'a flat face gets one brightness at 2/3 of the contrast.\nModel::combine welds equal coordinates, so a worn item can never split a normal.',
                   heads, rows,
                   notes=['All 10 real models (2017-2025, gear, bosses, scenery, a cape): 0 flat faces, 0 split normals. Every hard line on a Jagex model is a PAINT step '
                          '(board 01: 69-100% of hard lit pixels coincide with paint edges).',
                          'Ours: Vaelgor 100% flat, Quiver v4 76%, Kaelith 21%, Caldera bow 16%: columns 4-5 show the same meshes with Jagex-style all-smooth normals.'])
    pg.save(OUT / 'board-03-normal-and-seam-craft.png'); print('saved board 3', pg.size)


if __name__ == '__main__':
    which = sys.argv[1:] or ['1', '2', '3']
    for w in which:
        globals()['board' + w]()
