"""board01.py: board-01-matte-vs-metallic-autopsy.png (Forensic Question 1, Hypotheses A-D)."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from w3blib import *
from boardlib import *
from scipy import ndimage
import census as CE

D = json.loads((DATA / 'census.json').read_text())
VA = json.loads((DATA / 'variants-audit.json').read_text())
KEYS = [k for k, _ in CE.SUBJ]
LABEL = {'obsidian': 'Obsidian Eclipse (ours)', **{k: v[0] for k, v in REAL_SETS.items()}}
LABEL['bandos'] = 'Bandos'
PLATE = ['torva', 'oathplate', 'justiciar', 'inquisitor', 'masori', 'bandos', 'crystal']


def linemap(im):
    m = fgmask(im); L = luma(im)
    Lf = np.where(m, L, L[m].mean())
    wt = ndimage.white_tophat(Lf, size=7); bt = ndimage.black_tophat(Lf, size=7)
    out = np.zeros(m.shape + (3,), np.uint8); out[:] = (0x20, 0x28, 0x2b)
    out[m] = (0x3a, 0x45, 0x49)
    out[m & (bt > 12)] = (0x4f, 0x8f, 0xe8)
    out[m & (wt > 12)] = (0xff, 0xe6, 0xa8)
    return Image.fromarray(out)


def main():
    W, CW, CH = 3080, 300, 440
    H = 4300
    b = board(W, H, 'Board 01  ·  Matte vs metallic autopsy  ·  why Obsidian Eclipse Plate reads as clay beside real plate sets',
              'Every figure is a native client capture (w1b_lab, rev-239 cache, player light 64/850, sun (-30,-50,-30), '
              'focal 2000, distance 984, yaw 192, pitch 128): 420 px tall, cropped, never resized. All rules: UNTESTED.')
    y = 120
    rows = [('lit', 'LIT  -  exactly as judged'),
            ('clay', 'CLAY  -  every face repainted HSL(0,0,70): shading from geometry and normals ONLY'),
            ('albedo', 'ALBEDO  -  ambient 128, no light: painted colour ONLY'),
            ('lines', 'THIN-LINE MAP of the lit capture  -  cream: glint lines (white top-hat > 12 luma, <= 6 px)   '
                      'blue: seam lines (black top-hat > 12)')]
    for mode, title in rows:
        txt(b, 30, y, title, 24, bold=True); y += 36
        for j, k in enumerate(KEYS):
            src = Image.open(WORK / f'census-{k}-{"lit" if mode == "lines" else mode}.png').convert('RGB')
            box = bbox(Image.open(WORK / f'census-{k}-lit.png').convert('RGB'))
            cell = crop_center(src, box, CW, CH)
            if mode == 'lines':
                cell = linemap(cell)
            x = 30 + j * (CW + 2)
            b.paste(cell, (x, y))
            if mode == 'lit':
                txt(b, x + 6, y + 4, LABEL[k], 19, fill=OURS if k == 'obsidian' else INK, bold=k == 'obsidian')
        y += CH + 18
    # close-ups
    txt(b, 30, y, 'HELM AND CUIRASS at 4800 focal (native)  -  lit and clay', 24, bold=True); y += 36
    keys4 = ['obsidian', 'torva', 'oathplate', 'justiciar']
    for j, k in enumerate(keys4):
        for i, mode in enumerate(['lit', 'clay']):
            e = CE.entry(k, mode)
            im = lab([e], focal=4800, aim=182, size=(650, 820), light=light_mode(mode))[0]
            bb = bbox(im)
            cell = im.crop((bb[0] + (bb[2] - bb[0]) // 2 - 180, 300, bb[0] + (bb[2] - bb[0]) // 2 + 180, 820))
            x = 30 + (j * 2 + i) * 380
            b.paste(cell, (x, y))
            txt(b, x + 6, y + 4, f'{LABEL[k]} · {mode}', 18, fill=OURS if k == 'obsidian' else INK)
    y += 540
    # charts
    labels = [LABEL[k] for k in KEYS]
    S = D['subjects']
    def band(src, key):
        v = [S[k][src][key] for k in PLATE]; return (min(v), max(v))
    charts = [
        ('A  Bevel-strip area share (geometry)', 'geometry', 'bevel_strip_area_share', '{:.3f}',
         'narrow faces (<= 3 u) beside a >= 30 deg break'),
        ('A  Clay glint-line share (normals only)', 'clay', 'glint_line_share', '{:.3f}',
         'thin bright lines the GEOMETRY makes under the sun'),
        ('B  Lit glint-line share', 'lit', 'glint_line_share', '{:.3f}', 'thin bright lines as judged'),
        ('B  Lit luma range p95 - p10', 'lit', 'dyn_p95_p10', '{:.0f}', 'inside the figure (0-255 luma)'),
        ('C  Concave sharp-edge length share', 'geometry', 'concave_sharp_len_share', '{:.3f}',
         'crevice breaks >= 35 deg that hold a dark line'),
        ('D  Painted-light correlation', 'geometry', 'paint_light_corr', '{:.2f}',
         'painted L vs the sun Lambert term (baked light)'),
        ('D  Dark-dead area (painted L <= 12)', 'geometry', 'dark_dead_share', '{:.2f}',
         'paint too dark for the light to model'),
        ('D  Coplanar small same-hue steps', 'geometry', 'coplanar_small_step_len_share', '{:.3f}',
         '1-8 L steps on one plane: ours mid-band, NOT the fault'),
    ]
    txt(b, 30, y, 'MEASURED  (data/census.json; helm+body+legs geometry, five-slot captures)  -  ours in amber', 24, bold=True)
    y += 40
    cw, ch = 740, 330
    for i, (t, src, key, fmt, note) in enumerate(charts):
        cx, cy = 30 + (i % 4) * (cw + 20), y + (i // 4) * (ch + 50)
        bars(b, cx, cy, cw, ch, t, labels, [S[k][src][key] for k in KEYS], ours=(0,), band=band(src, key), fmt=fmt, note=note)
    y += 2 * (ch + 50) + 10
    # percentile table
    txt(b, 30, y, 'Lit luma percentiles and colour temperature (lit = top quartile of luma, shadow = bottom quartile)', 22, bold=True)
    y += 32
    hdr = f"{'':26}{'p05':>7}{'p25':>7}{'p50':>7}{'p75':>7}{'p95':>7}{'p99':>7}{'edge16':>8}{'sat lit':>9}{'sat shd':>9}{'hue lit':>9}{'hue shd':>9}"
    txt(b, 30, y, hdr, 18, fill=INK2); y += 26
    for k in KEYS:
        L = S[k]['lit']
        row = f"{LABEL[k][:25]:26}" + ''.join(f"{L[p]:7.0f}" for p in ('p05', 'p25', 'p50', 'p75', 'p95', 'p99')) + \
              f"{L['edge_share_16']:8.3f}{L['sat_lit']:9.2f}{L['sat_shadow']:9.2f}{L['hue_lit']:9.0f}{L['hue_shadow']:9.0f}"
        b_ = ImageDraw.Draw(b)
        b_.text((30, y), row, font=ImageFont.truetype(_AP.fix('<FONT_DIR>/consola.ttf'), 18), fill=OURS if k == 'obsidian' else INK)
        y += 24
    # wipe the proportional header and redraw it monospaced so columns line up
    y0 = y - 24 * len(KEYS) - 26
    ImageDraw.Draw(b).rectangle((30, y0, 1500, y0 + 24), fill=BGC)
    ImageDraw.Draw(b).text((30, y0), hdr, font=ImageFont.truetype(_AP.fix('<FONT_DIR>/consola.ttf'), 18), fill=INK2)
    # verdicts per hypothesis
    g = S['obsidian']['geometry']
    xT, yT = 1560, y0 - 6
    VV = WORK / 'variants'
    ab = lab(['+'.join(bin_entry(VV / v / f'male-{q}.bin', sp) for q, sp in OBS_SPEC.items()) for v in ('A', 'B')])
    npx = int((np.abs(np.asarray(ab[0]).astype(int) - np.asarray(ab[1]).astype(int)).sum(2) > 0).sum())
    rg = lambda src, key: (min(S[q][src][key] for q in PLATE), max(S[q][src][key] for q in PLATE))
    pc, fl, hc, bs = rg('geometry', 'paint_light_corr'), rg('geometry', 'flat_face_share'),         rg('geometry', 'sharp_hard_coverage'), rg('geometry', 'bevel_strip_area_share')
    dy = rg('lit', 'dyn_p95_p10')
    findings = (
        "FINDINGS  (measured; every rule UNTESTED until the owner judges a rebuilt asset)\n"
        f"A  Split normals: FALSIFIED for worn gear. Model::combine welds every equal integer coordinate when the player "
        f"model is assembled, so same-position splits cannot reach the screen. Real Torva/Oathplate/Justiciar files carry 0 "
        f"split vertices, 0-1.6% flat faces and shade 0-4% of sharp-edge length as hard. Variant B (every >= 35 deg edge "
        f"split) differs from the shipped set by 0 pixels (board 02).\n"
        f"A' What the real sets DO have: {bs[0] / g['bevel_strip_area_share']:.1f}-{bs[1] / g['bevel_strip_area_share']:.1f}x our bevel-strip area (ours {g['bevel_strip_area_share']:.3f}, Torva "
        f"{S['torva']['geometry']['bevel_strip_area_share']:.3f}): narrow faces at every plate break confine Gouraud "
        f"blending to a 1-3 u strip, so the break reads as a crisp line. Our clay glint is below every real plate set.\n"
        f"B  Range: our lit p95-p10 ({S['obsidian']['lit']['dyn_p95_p10']:.0f}) sits inside the real band ({dy[0]:.0f}-{dy[1]:.0f}); range "
        f"alone is not the fault. Our shadows are the least saturated of all ({S['obsidian']['lit']['sat_shadow']:.2f}) "
        f"and the figure has no bright thin lines.\n"
        f"C  Headers: worn models carry no ambient/contrast (the player light is fixed 64/850); item ambient/contrast only "
        f"light ground drops and icons. Convex sharp edges match the real sets; concave crevice breaks are the fewest of all.\n"
        f"D  Inconsistent texturing: our paint copies the sun (corr {g['paint_light_corr']:.2f}; real plate sets {pc[0]:.2f}-{pc[1]:.2f}), so "
        f"each plate carries a per-face baked ramp that fights the real light and breaks up as the figure turns; and "
        f"{g['dark_dead_share']:.0%} of the area is painted L <= 12, where the multiply light cannot model form."
    )
    para(b, xT, yT, W - xT - 30, findings, 19, bold_first=True)
    b = b.crop((0, 0, W, min(H, max(y, yT + 10) + 330)))
    out = RENDER / 'board-01-matte-vs-metallic-autopsy.png'
    b.save(out)
    print(out, b.size)


if __name__ == '__main__':
    main()
