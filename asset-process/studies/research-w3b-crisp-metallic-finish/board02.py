"""board02.py: board-02-controlled-antimatte-ablation.png (Forensic Question 2)."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from w3blib import *
from boardlib import *
import census as CE

VV = WORK / 'variants'
VA = json.loads((DATA / 'variants-audit.json').read_text())
S = json.loads((DATA / 'census.json').read_text())['subjects']
BUILD = json.loads((DATA / 'ablation-build.json').read_text())
COLS = [('A', 'A  Shipped (baseline)'), ('B', 'B  Split normals ONLY'), ('B2', 'B2  Bevel strips ONLY'),
        ('C', 'C  Coherent paint ONLY'), ('D', 'D  B2 + C + concept edging'),
        ('torva', 'Torva'), ('oathplate', 'Oathplate'), ('justiciar', 'Justiciar')]
GROUND = '64,768,-50,-10,-50'
HIDE = 'head+hair+jaw+body+arms+legs+hands+feet'


def entry(k, mode='lit'):
    if k in REAL_SETS:
        return CE.entry(k, mode)
    return '+'.join(bin_entry(VV / k / f'male-{q}.bin', s, mode) for q, s in OBS_SPEC.items())


def main():
    W, CW = 3020, 370
    b = board(W, 4400, 'Board 02  ·  Controlled anti-matte ablation on Obsidian Eclipse Plate (male, five slots)',
              'One variable per column, same camera and light as Sitting l (native client captures, never resized). '
              'A-D share every vertex position except B2/D strips. All conclusions UNTESTED until the owner judges.')
    y = 120
    for j, (k, t) in enumerate(COLS):
        txt(b, 30 + j * (CW + 2) + 4, y, t, 20, fill=OURS if k in ('C', 'D', 'B2') else INK, bold=True)
    y += 34
    rows = [('Front three-quarter  (yaw 192)', dict(yaw=192), 'lit', 440),
            ('Rear three-quarter  (yaw 832): baked light shows here', dict(yaw=832), 'lit', 440),
            ('Clay  (geometry and normals only)', dict(yaw=192), 'clay', 440)]
    for title, kw, mode, ch in rows:
        txt(b, 30, y, title, 22, fill=INK2); y += 30
        ims = lab([entry(k, mode) for k, _ in COLS], light=light_mode(mode), **kw)
        for j, im in enumerate(ims):
            b.paste(crop_center(im, bbox(im), CW, ch), (30 + j * (CW + 2), y))
        y += ch + 14
    txt(b, 30, y, 'Helm and cuirass  (focal 4800, native)', 22, fill=INK2); y += 30
    ims = lab([entry(k) for k, _ in COLS], focal=4800, aim=182, size=(650, 820))
    for j, im in enumerate(ims):
        bb = bbox(im); cx = (bb[0] + bb[2]) // 2
        b.paste(im.crop((cx - CW // 2, 300, cx + CW // 2, 820)), (30 + j * (CW + 2), y))
    y += 534
    # B proof
    txt(b, 30, y, 'Why B does nothing on a player: Model::combine welds equal coordinates. Drawn WITHOUT combine '
                  '(asset_npc, single part) the same split file does change; B3 shows a mechanism that survives the weld.', 22, bold=True); y += 36
    ab = lab([entry('A'), entry('B')])
    a0, b0 = np.asarray(ab[0]).astype(int), np.asarray(ab[1]).astype(int)
    diff = (np.abs(a0 - b0).sum(2) > 0)
    dm = np.zeros(diff.shape + (3,), np.uint8); dm[:] = (0x20, 0x28, 0x2b); dm[fgmask(ab[0])] = (0x3a, 0x45, 0x49)
    dm[diff] = (0xff, 0x3b, 0xd0)
    box = bbox(ab[0])
    b.paste(crop_center(Image.fromarray(dm), box, CW, 440), (30, y))
    txt(b, 36, y + 6, f'worn A vs B: {int(diff.sum())} px differ', 20, fill=OURS, bold=True)
    # the same helm drawn WITHOUT Model::combine (asset_npc, single part): the split does change the picture
    defs = [R2.write_def(WORK / f'npc-whelm-{v}.def', [VV / v / 'male-helm.bin'], name='w3b') for v in 'AB']
    npc = R2.render(defs, yaw=192, pitch=128, zoom=110, cell=(740, 520), aim=180)
    na, nb = (np.asarray(o[0]).astype(int) for o in npc)
    nd = int((np.abs(na - nb).sum(2) > 0).sum())
    x = 30 + CW + 2
    for j, o in enumerate(npc):
        b.paste(crop_center(o[0], R2.bbox([npc[0][0]]), 560, 440), (x, y))
        txt(b, x + 6, y + 6, ['A helm, NO combine (NPC path)', 'B helm, NO combine (NPC path)'][j], 20)
        x += 562
    txt(b, 30 + CW + 2 + 568, y + 34, f'{nd} px differ: splits make crisp planes only where nothing welds', 18, fill=OURS)
    b3 = lab([entry('B3')], focal=4800, aim=182, size=(650, 820))[0]
    bb = bbox(b3); cxx = (bb[0] + bb[2]) // 2
    b.paste(b3.crop((cxx - 280, 330, cxx + 280, 770)), (x, y))
    txt(b, x + 6, y + 6, 'B3 worn: flat shading on faces at >= 35 deg', 20, fill=OURS, bold=True)
    txt(b, x + 6, y + 32, '(render type 1 survives combine; 74% of faces flat)', 17, fill=INK2)
    x += 562
    b3f = lab([entry('B3')])[0]
    b.paste(crop_center(b3f, bbox(b3f), min(560, W - 30 - x), 440), (x, y))
    txt(b, x + 6, y + 6, 'B3 worn, full figure', 20)
    y += 460
    # table
    txt(b, 30, y, 'Measured with crisp_finish_audit.py (five slots for ours; real sets: own helm/body/legs geometry, '
                  'five-slot captures). Amber = moved toward the real sets; red = beyond every real plate set.', 22, bold=True)
    y += 36
    plate = ['torva', 'oathplate', 'justiciar', 'inquisitor', 'masori', 'bandos', 'crystal']
    rows = [('faces', 'geometry', 'faces', '{:.0f}', 0), ('bevel-strip area share', 'geometry', 'bevel_strip_area_share', '{:.3f}', 1),
            ('clay glint-line share', 'clay', 'glint_line_share', '{:.3f}', 1),
            ('lit glint-line share', 'lit', 'glint_line_share', '{:.3f}', 1),
            ('lit luma p50', 'lit', 'p50', '{:.0f}', 0), ('lit luma p95 - p10', 'lit', 'dyn_p95_p10', '{:.0f}', 1),
            ('lit edge share (step >= 16)', 'lit', 'edge_share_16', '{:.3f}', 1),
            ('lit seam-line share', 'lit', 'seam_line_share', '{:.3f}', 1),
            ('painted-light correlation', 'geometry', 'paint_light_corr', '{:.2f}', -1),
            ('dark-dead area (L <= 12)', 'geometry', 'dark_dead_share', '{:.2f}', -1)]
    mono = ImageFont.truetype(_AP.fix('<FONT_DIR>/consola.ttf'), 20)
    d = ImageDraw.Draw(b)
    x0 = 30; cx = [x0 + 380 + i * 160 for i in range(10)]
    for i, h in enumerate(['A', 'B', 'B2', 'B3', 'C', 'D', 'Torva', 'Oathplate', 'Justiciar', 'real range']):
        d.text((cx[i], y), h, font=mono, fill=INK2)
    y += 30
    for lab_, src, key, fmt, way in rows:
        d.text((x0, y), lab_, font=mono, fill=INK)
        vals = [VA[v][src][key] for v in ('A', 'B', 'B2', 'B3', 'C', 'D')]
        real = [S[k][src][key] for k in plate]
        lo, hi = min(real), max(real)
        for i, v in enumerate(vals):
            col = INK
            if way and i:
                better = (v - vals[0]) * way > 1e-9
                col = OURS if better else INK
            if (src, key) != ('geometry', 'faces') and (v > hi or v < lo):
                col = WARN
            d.text((cx[i], y), fmt.format(v), font=mono, fill=col)
        for i, k in enumerate(('torva', 'oathplate', 'justiciar')):
            d.text((cx[6 + i], y), fmt.format(S[k][src][key]), font=mono, fill=INK2)
        d.text((cx[9], y), (fmt + '-' + fmt).format(lo, hi), font=mono, fill=INK2)
        y += 28
    y += 16
    bl = BUILD
    nB = sum(v['split_vertices']['after'] - v['split_vertices']['before'] for v in bl.values())
    nE = sum(v['bevel']['bevelled_edges'] for v in bl.values())
    va = VA
    text = (
        "READING THE ABLATION (one variable at a time; UNTESTED)\n"
        f"B  split normals ONLY ({nB} extra vertices, 0 colour changes, 0 flat faces): 0 pixels change on the player. "
        "The fault is not welded normals per se; worn gear cannot carry splits at all.\n"
        f"B3 flat shading on crease faces (a different mechanism, NOT the brief's B; render type 1 survives the weld): "
        f"clay glint {va['A']['clay']['glint_line_share']:.3f} -> {va['B3']['clay']['glint_line_share']:.3f}, lit glint "
        f"{va['A']['lit']['glint_line_share']:.3f} -> {va['B3']['lit']['glint_line_share']:.3f}. It gives the concept's faceted planes "
        "with no new faces; real armour sets use almost none (0-1.6%), Kragox 10.7% and Colossal blade 29%.\n"
        f"B2 bevel strips ONLY ({nE} edges bevelled 1.5 u, strips inherit their neighbour's paint): clay glint "
        f"{va['A']['clay']['glint_line_share']:.3f} -> {va['B2']['clay']['glint_line_share']:.3f} (real {min(S[k]['clay']['glint_line_share'] for k in plate):.3f}-"
        f"{max(S[k]['clay']['glint_line_share'] for k in plate):.3f}) and bevel-strip area into the real band: plate breaks become lines. "
        "On its own it barely changes the matte read, because the paint stays dark and baked.\n"
        f"C  paint ONLY (byte-identical geometry): baked ramps replaced by role fields; dark-dead area "
        f"{va['A']['geometry']['dark_dead_share']:.2f} -> {va['C']['geometry']['dark_dead_share']:.2f}, median luma "
        f"{va['A']['lit']['p50']:.0f} -> {va['C']['lit']['p50']:.0f}, rear view now matches front. It removes the patchiness but, "
        "without strips, it has FEWER glints than A: coherent paint alone reads flatter.\n"
        f"D  B2 + C + strips painted by what they separate (plate edge -> gold, plate seam / fold -> steel; helm blades gold): "
        f"lit glint {va['A']['lit']['glint_line_share']:.3f} -> {va['D']['lit']['glint_line_share']:.3f}, edge share "
        f"{va['A']['lit']['edge_share_16']:.3f} -> {va['D']['lit']['edge_share_16']:.3f}. The only column that reaches the real "
        "sets' material league, and it OVERSHOOTS them (red): too many lines, and the face count is 2.3x A. "
        "A build from this should bevel fewer edges (plate outlines first) and stay inside the real band.\n"
        "Not done here: no re-sculpt of the helm's brow / cheek silhouette (concept fidelity of the helm shape is still open); "
        "female and ground variants were not rebuilt; motion was not filmed."
    )
    y = para(b, 30, y, W - 60, text, 21, bold_first=True)
    b = b.crop((0, 0, W, y + 30))
    out = RENDER / 'board-02-controlled-antimatte-ablation.png'
    b.save(out)
    print(out, b.size)


if __name__ == '__main__':
    main()
