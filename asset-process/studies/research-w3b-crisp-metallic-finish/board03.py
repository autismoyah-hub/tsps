"""board03.py: board-03-weapon-shield-defect-and-finish.png (Forensic Question 3)."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from w3blib import *
from boardlib import *
import defects as DF

WD = WORK / 'weapon'
HIDE = 'head+hair+jaw+body+arms+legs+hands+feet'
GL = '64,768,-50,-10,-50'
CLAY_L = '64,768,-50,-10,-50'
DEF = json.loads((DATA / 'defects.json').read_text())
FIX = json.loads((DATA / 'weapon-fix.json').read_text())
CAMS = {'drop': (160, 260), 'face': (0, 511)}      # the Sitting-l ground-drop and weapon-face cameras (yaw, pitch)


def ent(path, mode='lit'):
    path = Path(path)
    if mode == 'clay':
        p = WORK / 'bins' / f'clay-{path.parent.name}-{path.stem}.bin'
        if not p.exists() or p.stat().st_mtime < path.stat().st_mtime:
            clay_bin(path.read_bytes(), p)
        path = p
    return f'model:{path.as_posix()}@{HIDE}'


def real_ground(iid):
    p = WORK / 'bins' / f'ground-{iid}.bin'
    if not p.exists():
        p.write_bytes(raw_bytes(IL.items()[iid]['model']))
    return p


def shot(paths, cam, focal, size, modes=None):
    yaw, pitch = CAMS[cam]
    modes = modes or ['lit'] * len(paths)
    return lab([ent(p, m) for p, m in zip(paths, modes)], yaw=yaw, pitch=pitch, focal=focal, aim=None, size=size,
               seq=None, light=GL)


def magenta_center(im):
    a = np.asarray(im).astype(int)
    mg = (a[..., 0] > 150) & (a[..., 2] > 150) & (a[..., 1] < 120)
    ys, xs = np.nonzero(mg)
    return int(np.median(xs)), int(np.median(ys)), (xs.min(), ys.min(), xs.max(), ys.max())


def wireframe(m, hit, cam, box_px, size=500):
    """orthographic wireframe of the model at the camera's yaw/pitch, shells coloured, intersecting faces magenta.
    Own projection: matched in angle and framed on the same region, not pixel-registered to the client."""
    yaw, pitch = CAMS[cam]
    V = np.array(m['vertices'], float); F = np.array(m['faces'])
    a = yaw / 2048 * 2 * np.pi; p = pitch / 2048 * 2 * np.pi
    x = V[:, 0] * np.cos(a) + V[:, 2] * np.sin(a); z = -V[:, 0] * np.sin(a) + V[:, 2] * np.cos(a)
    yv = V[:, 1] * np.cos(p) - z * np.sin(p); zz = V[:, 1] * np.sin(p) + z * np.cos(p)
    P = np.stack([x, yv], 1)
    sh = DF.shells(np.array(F), len(V))
    hitset = set(hit)
    cen = P[F[list(hitset)]].reshape(-1, 2)
    c0 = cen.mean(0); span = np.ptp(cen, 0).max() * 1.6 + 1
    sc = (size - 40) / span
    to = lambda q: ((q - c0) * sc + size / 2)
    im = Image.new('RGB', (size, size), '#14191b'); d = ImageDraw.Draw(im, 'RGBA')
    pal = ['#9aa7ab', '#e0a63a', '#6fb3ff', '#7ed39a', '#c99bff', '#ff9f6b']
    order = np.argsort(-zz[F].mean(1))
    for fi in order:
        pts = [tuple(to(P[v])) for v in F[fi]]
        if fi in hitset:
            d.polygon(pts, fill=(255, 59, 208, 70))
        d.line(pts + [pts[0]], fill=pal[sh[fi] % len(pal)], width=1)
    return im


def bars_small(b, x, y, w, h, title, labels, vals, ours, fmt, note=None):
    bars(b, x, y, w, h, title, labels, vals, ours=ours, fmt=fmt, note=note)


def main():
    W, T = 3040, 496
    b = board(W, 4000, 'Board 03  ·  Eclipse Claymore hilt-to-blade defect and Eclipse Aegis finish',
              'Native client captures (w1b_lab, ground light 64/768, sun (-50,-10,-50), Sitting-l drop and face cameras); '
              'crops are 1:1. Fix candidates are UNTESTED until the owner judges them.')
    y = 118
    gc, gm, gf = ARS / 'ground-claymore.bin', WD / 'ground-claymore-defect.bin', WD / 'ground-claymore-fixed.bin'
    for cam, label in [('drop', 'Ground-drop camera (yaw 160, pitch 260)'), ('face', 'Weapon-face camera (yaw 0, pitch 511)')]:
        txt(b, 30, y, f'CLAYMORE JUNCTION  ·  {label}  ·  focal 7400, {T} px native crops', 22, bold=True); y += 32
        ims = shot([gc, gc, gm, gf, gf], cam, 7400, (1600, 1600), ['lit', 'clay', 'lit', 'lit', 'clay'])
        cx, cy, mb = magenta_center(ims[2])
        tiles = [ims[0], ims[1], ims[2], None, ims[3], ims[4]]
        names = ['shipped · lit (as judged)', 'shipped · clay', 'faces passing through another shell',
                 'wireframe · shells coloured (own projection)', 'FIX: shells unioned · lit', 'FIX · clay']
        for j, t in enumerate(tiles):
            x = 30 + j * (T + 2)
            if t is None:
                hit = DEF['claymore']['hit_faces']
                t = wireframe(bin_part(gc), hit, cam, mb, T)
            else:
                t = t.crop((cx - T // 2, cy - T // 2, cx + T // 2, cy + T // 2))
            b.paste(t, (x, y))
            txt(b, x + 6, y + 4, names[j], 18, fill=OURS if 'FIX' in names[j] else INK, bold='FIX' in names[j])
        y += T + 16
    f = FIX['ground-claymore']
    dc = DEF['claymore']
    text = (
        "DIAGNOSIS (measured)\n"
        f"The Claymore is {dc['shells']} separate shells: grip+pommel, blade (with the amber channel), two gold crescent halves "
        f"and two black quillon horns. All five meet in the same 30 units at the hilt and PASS THROUGH each other: "
        f"{dc['intersecting_tri_pairs']} triangle pairs intersect, every one at priority 10. The client draws a priority-10 "
        "model with no depth buffer, face by face in order of each face's mean depth, so wherever two shells interpenetrate "
        "the nearer face CENTRE wins the whole triangle and the loser's corners poke through as jagged dark shards over the "
        "gold. It moves with every camera and animation frame. The five real weapons measured (Soulreaper axe, Elidinis' ward (f), "
        "Dragonfire ward, Ancient godsword, Colossal blade) have 0 intersecting pairs: their parts meet at shared edges or stay apart.\n"
        f"FIX CANDIDATE: Blender Exact boolean union of the shells (no shell passes through another), whole-unit coordinates, "
        f"bone labels from the nearest original vertex. Intersections {f['any_intersections_before']} -> {f['any_intersections_after']} "
        f"(the remainder are rounding slivers), faces {f['faces_before']} -> {f['faces_after']}. The tearing is gone at both cameras; "
        "the union leaves a small blocky collar where grip meets guard (visible in the fixed lit tiles): a hand-modelled seat "
        "would be cleaner. "
        "Male worn model fixed the same way (305 -> 0 between shells, 4 rounding pairs). Not done: female model; animation films."
    )
    y = para(b, 30, y, W - 60, text, 20, bold_first=True) + 14
    # Aegis
    txt(b, 30, y, 'AEGIS vs ELIDINIS\' WARD (f) and DRAGONFIRE WARD  ·  shield-face camera, each fitted to 470 px', 22, bold=True)
    y += 32
    ga, gam, gaf = ARS / 'ground-aegis.bin', WD / 'ground-aegis-defect.bin', WD / 'ground-aegis-fixed.bin'
    el, dr = real_ground(27251), real_ground(22002)
    row = [(ga, 'lit', 'Aegis shipped · lit'), (ga, 'clay', 'Aegis shipped · clay'), (gam, 'lit', 'Aegis: 45 intersecting pairs'),
           (gaf, 'lit', 'Aegis TREATMENT (UNTESTED)'), (el, 'lit', "Elidinis' ward (f)"), (dr, 'lit', 'Dragonfire ward')]
    metrics = {}
    for j, (p, mode, name) in enumerate(row):
        im0 = shot([p], 'face', 500, (900, 900), [mode])[0]
        bb = bbox(im0)
        foc = round(500 * 470 / max(bb[2] - bb[0], bb[3] - bb[1]))
        im = shot([p], 'face', foc, (900, 900), [mode])[0]
        t = crop_center(im, bbox(im), T, T)
        x = 30 + j * (T + 2)
        b.paste(t, (x, y)); txt(b, x + 6, y + 4, name, 18, fill=OURS if 'TREATMENT' in name else INK, bold='TREATMENT' in name)
        if mode == 'lit' and 'intersecting' not in name:
            metrics[name] = image_metrics(im)
            clay = shot([p], 'face', foc, (900, 900), ['clay'])[0]
            metrics[name]['clay'] = image_metrics(clay)
    y += T + 16
    # measured table
    G = {}
    for k, p in [('Aegis shipped · lit', ga), ('Aegis TREATMENT (UNTESTED)', gaf), ("Elidinis' ward (f)", el), ('Dragonfire ward', dr)]:
        G[k] = geometry_metrics([bin_part(p)], weld=False)
    mono = ImageFont.truetype(_AP.fix('<FONT_DIR>/consola.ttf'), 19)
    d = ImageDraw.Draw(b)
    cols = list(G)
    hdr = ['', 'Aegis', 'Aegis treat.', "Elidinis' (f)", 'Dragonfire']
    xs = [30, 470, 650, 830, 1010]
    for i, h in enumerate(hdr):
        d.text((xs[i], y), h, font=mono, fill=INK2)
    y += 28
    rows = [('translucent area (alpha)', lambda k: G[k]['alpha_share'], '{:.2f}'),
            ('painted L p10 / p50 / p90', lambda k: f"{G[k]['L_area_p10']}/{G[k]['L_area_p50']}/{G[k]['L_area_p90']}", '{}'),
            ('mean saturation (0-7)', lambda k: G[k]['S_area_mean'], '{:.2f}'),
            ('painted-light correlation', lambda k: G[k]['paint_light_corr'], '{:.2f}'),
            ('dark-dead area (L <= 12)', lambda k: G[k]['dark_dead_share'], '{:.2f}'),
            ('bevel-strip area share', lambda k: G[k]['bevel_strip_area_share'], '{:.3f}'),
            ('normal bend (deg)', lambda k: G[k]['normal_bend_mean'], '{:.1f}'),
            ('lit luma p95 - p10', lambda k: metrics[k]['dyn_p95_p10'], '{:.0f}'),
            ('lit glint-line share', lambda k: metrics[k]['glint_line_share'], '{:.3f}'),
            ('clay glint-line share', lambda k: metrics[k]['clay']['glint_line_share'], '{:.3f}')]
    for name, fn, fmt in rows:
        d.text((xs[0], y), name, font=mono, fill=INK)
        for i, k in enumerate(cols):
            d.text((xs[i + 1], y), fmt.format(fn(k)), font=mono, fill=OURS if i == 0 else INK)
        y += 26
    ytab = y
    # relief depth
    def relief(p):
        V = np.array(bin_part(p)['vertices'], float); c = V - V.mean(0)
        w, vec = np.linalg.eigh(np.cov(c.T)); e = [np.ptp(c @ vec[:, i]) for i in range(3)]
        return e[0] / e[2]
    rel = {k: relief(p) for k, p in [('Aegis', ga), ("Elidinis'", el), ('Dragonfire', dr)]}
    fa = FIX['ground-aegis']
    text = (
        "AEGIS DIAGNOSIS (measured)\n"
        f"Flat: its faces bend least of any shield measured (normal bend {G[cols[0]]['normal_bend_mean']:.0f} deg vs "
        f"{min(G[cols[2]]['normal_bend_mean'], G[cols[3]]['normal_bend_mean']):.0f}-{max(G[cols[2]]['normal_bend_mean'], G[cols[3]]['normal_bend_mean']):.0f}): broad near-planar faces with few strips, and "
        f"relief depth {rel['Aegis']:.2f} of its width vs Dragonfire {rel['Dragonfire']:.2f}.\n"
        f"Matte: 70% of the area sits in four dark iron steps (L 8-20) that copy the sun (painted-light corr "
        f"{G[cols[0]]['paint_light_corr']:.2f}), the brightest value is L 56, and saturation is low (mean {G[cols[0]]['S_area_mean']:.1f} of 7). Dragonfire carries "
        "steel highlights at L 76-101 on about a fifth of its area; Elidinis' is saturated energy (s 7) at alpha 100-130.\n"
        f"No translucency: {G[cols[0]]['alpha_share']:.0%} translucent area vs Elidinis' {G[cols[2]]['alpha_share']:.0%}. The amber core "
        "reads as a yellow disk.\n"
        f"Hidden defect: the iron prong bar passes through the boss ({DEF['aegis']['intersecting_tri_pairs']} pairs at priority 10), "
        "the same painter fault as the Claymore, smaller.\n"
        f"TREATMENT (UNTESTED, one candidate, not single-variable): shells unioned ({fa['any_intersections_before']} -> "
        f"{fa['any_intersections_after']} pairs), one plate field, steel glints on raised bevels, gold lifted to L 58, amber core "
        "saturated and translucent (alpha 110). Depth and concept fidelity of the silhouette are NOT addressed: that needs "
        "re-modelled relief (raised rim, recessed field, proud boss), not paint. "
        f"MEASURED WORSE, not better: lit glint {metrics[cols[0]]['glint_line_share']:.3f} -> {metrics[cols[1]]['glint_line_share']:.3f}, "
        f"range {metrics[cols[0]]['dyn_p95_p10']:.0f} -> {metrics[cols[1]]['dyn_p95_p10']:.0f}: the translucent core shows the dark "
        "recess behind it and reads darker. Kept on the board as a negative result; do not build from it."
    )
    yend = para(b, 1260, ytab - 26 * (len(rows) + 1) - 4, W - 1290, text, 19, bold_first=True)
    y += 20
    # crisp_finish_audit summary for the weapons (ground, unwelded) + real
    out = RENDER / 'board-03-weapon-shield-defect-and-finish.png'
    b = b.crop((0, 0, W, max(y, yend) + 30))
    b.save(out)
    jdump(dict(geometry=G, image=metrics, relief=rel), DATA / 'board03-aegis.json')
    print(out, b.size)


if __name__ == '__main__':
    main()
