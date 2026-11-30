"""autopsy.py 1|2 : Part A boards (matched 3-mode close-ups) and per-crop measurements.

Every crop is a square window of ONE full-figure camera (stand pose, frame 0; figure fitted to 60% of a 1400 px cell,
client pitch / yaw as listed), shown three ways at the same pixels:
  client   asset_npc.exe draw (the client's own lit Gouraud picture)
  wire     own hidden-line wireframe over the dimmed raw paint (alignment with the client: bbox within 1-3 px)
  flat     own raw paint: each face's HSL16 colour, unlit
Measurements per crop (data/autopsy-N.json):
  sil_px            silhouette pixels inside the crop (client picture)
  vis_faces         distinct faces visible in the crop (own id buffer)
  faces_per_unit    vis_faces / (sil_px / fig_h^2) : visible faces per figure-height-squared of silhouette (scale-free)
  med_face_frac     median visible face area / fig_h^2 x 1e4 (how big one facet is relative to the whole boss)
  layers            mean faces covering a silhouette pixel / 2 (closed shells count 2): shell stacking / interlock
  paint_colours     raw colours covering >= 1% of the silhouette
  paint_L_span      p95 - p5 of raw-paint luminance (0..255)
  lit_L_span        p95 - p5 of client-picture luminance
  lit_edge_density  Canny edges (40/110) inside the silhouette per silhouette pixel, client picture (value structure)
  paint_edge_share  share of those client edges that coincide (+-1 px) with a raw-paint change (paint drawing the form)
  dark_share        silhouette share with client luminance < 40; light_share > 150
"""
import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, cv2, r4lib as R
from PIL import Image, ImageDraw

CELL = (1400, 1400); FRAC = 0.6; TILE = 250

# (yaw, pitch, cx, cy, size) in the normalised full frame
B1_ROWS = ['head / jaws', 'chest / torso', 'wings / claws', 'back / spine (high)', 'legs / tail']
B1 = {
    'kragox':  [(256, 128, .36, .57, .22), (512, 128, .55, .55, .30), (0, 128, .20, .71, .26), (768, 320, .58, .52, .34), (512, 128, .65, .33, .30)],
    'vaelgor': [(256, 128, .27, .56, .22), (512, 128, .52, .50, .22), (512, 128, .74, .55, .34), (768, 320, .50, .50, .26), (256, 128, .57, .58, .22)],
    'vorkath': [(256, 128, .22, .65, .20), (512, 128, .42, .52, .22), (512, 128, .55, .52, .32), (768, 320, .45, .46, .26), (1280, 128, .58, .58, .26)],
    'araxxor': [(0, 128, .50, .53, .18), (512, 128, .63, .48, .26), (0, 128, .30, .62, .30), (768, 320, .60, .58, .26), (512, 128, .22, .75, .30)],
}
B1_REF = [('galvek', 'Galvek head', (256, 128, .20, .48, .26)), ('galvek', 'Galvek body paint bands', (512, 128, .62, .62, .42)),
          ('kreearra', "Kree'arra wing (side)", (512, 128, .55, .38, .44)), ('vaelgor', 'Vaelgor wing (rear high)', (768, 320, .66, .56, .40))]
B2_ROWS = ['helm / face', 'torso armour', 'weapon / off-hand', 'back (rear)', 'legs / stance (side)']
B2 = {
    'kaelith3':  [(256, 128, .46, .37, .20), (0, 128, .48, .47, .20), (256, 128, .80, .40, .36), (1024, 128, .46, .43, .30), (512, 128, .53, .63, .24)],
    'sol':       [(256, 128, .45, .31, .13), (0, 128, .48, .45, .20), (256, 128, .40, .58, .26), (1024, 128, .53, .44, .30), (512, 128, .50, .64, .24)],
    'vardorvis': [(256, 128, .58, .34, .17), (0, 128, .52, .47, .22), (0, 128, .40, .50, .30), (1024, 128, .58, .40, .34), (512, 128, .52, .70, .24)],
    'akkha':     [(256, 128, .42, .25, .16), (512, 128, .53, .45, .22), (256, 128, .47, .45, .30), (1024, 128, .52, .42, .30), (512, 128, .52, .62, .22)],
    'branda':    [(256, 128, .53, .32, .18), (0, 128, .52, .47, .20), (0, 128, .33, .35, .30), (1024, 128, .53, .45, .30), (512, 128, .51, .67, .22)],
}
VERDICT = dict(kragox='OURS - Strong / Yes', vaelgor='OURS - Clearly below', kaelith3='OURS - Usable', vorkath='Jagex', araxxor='Jagex',
               sol='Jagex', vardorvis='Jagex', akkha='Jagex', branda='Jagex', galvek='Jagex', kreearra='Jagex')

_full = {}
def full(key, yaw, pitch):
    k = (key, yaw, pitch)
    if k not in _full:
        sid = R.stand_sid(key)
        P, al = R.pose(key, sid, 0)
        zoom, aim = R.fit(key, P, CELL, FRAC)
        v = R.views(key, sid, 0, yaw, CELL, FRAC, pitch=pitch, zoom=zoom, aim=aim)
        v['id'] = R.raster(key, P, al, yaw, zoom, aim, CELL, 'id', pitch=pitch)
        v['count'] = R.raster(key, P, al, yaw, zoom, aim, CELL, 'count', pitch=pitch)
        xy, _ = R.project(P, yaw, zoom, aim, CELL, pitch)
        m = R.M.load(key); F = m['F']; t = xy[F]
        v['area'] = 0.5 * np.abs((t[:, 1, 0] - t[:, 0, 0]) * (t[:, 2, 1] - t[:, 0, 1]) - (t[:, 2, 0] - t[:, 0, 0]) * (t[:, 1, 1] - t[:, 0, 1]))
        bb = R.bbox(R.mask_of(v['client']))
        v['fig_h'] = max(bb[3] - bb[1], bb[2] - bb[0]) if bb else CELL[1]
        _full[k] = v
    return _full[k]


def lum(im): return im.astype(float) @ np.array([0.299, 0.587, 0.114])


def crop_box(cx, cy, s):
    x0 = int((cx - s / 2) * CELL[0]); y0 = int((cy - s / 2) * CELL[1]); n = int(s * CELL[0])
    return x0, y0, x0 + n, y0 + n


def cut(a, box, fill=0):
    x0, y0, x1, y1 = box
    H, W = a.shape[:2]
    out = np.full((y1 - y0, x1 - x0) + a.shape[2:], fill, a.dtype)
    if a.ndim == 3 and fill == 0: out[:] = R.BG
    sx0, sy0, sx1, sy1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    out[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0] = a[sy0:sy1, sx0:sx1]
    return out


def measure(key, v, box):
    cl = cut(v['client'], box); fl = cut(v['flat'], box); ids = cut(v['id'], box, -1); cnt = cut(v['count'], box, 0)
    sil = R.mask_of(cl)
    n = int(sil.sum())
    if n < 50: return dict(sil_px=n)
    vis = np.unique(ids[(ids >= 0) & sil])
    fh2 = float(v['fig_h']) ** 2
    Lc = lum(cl)[sil]; Lf = lum(fl)[sil]
    cols, cnts = np.unique((fl[sil] // 4).reshape(-1, 3), axis=0, return_counts=True)
    ed = cv2.Canny(cv2.cvtColor(cl, cv2.COLOR_RGB2GRAY), 40, 110) > 0
    ed &= cv2.erode(sil.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)          # not the outline
    pchg = np.zeros(sil.shape, bool)
    q = fl.astype(int)
    pchg[:, 1:] |= np.abs(q[:, 1:] - q[:, :-1]).sum(2) > 24; pchg[1:, :] |= np.abs(q[1:] - q[:-1]).sum(2) > 24
    pchg = cv2.dilate(pchg.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    return dict(sil_px=n, vis_faces=int(len(vis)), faces_per_unit=round(len(vis) / (n / fh2), 1),
                med_face_frac=round(float(np.median(v['area'][vis])) / fh2 * 1e4, 2) if len(vis) else None,
                layers=round(float(cnt[sil].mean()) / 2, 2),
                paint_colours=int((cnts >= 0.01 * n).sum()),
                paint_L_span=round(float(np.percentile(Lf, 95) - np.percentile(Lf, 5)), 1),
                lit_L_span=round(float(np.percentile(Lc, 95) - np.percentile(Lc, 5)), 1),
                lit_edge_density=round(float(ed.sum()) / n, 4),
                paint_edge_share=round(float((ed & pchg).sum()) / max(int(ed.sum()), 1), 3),
                dark_share=round(float((Lc < 40).mean()), 3), light_share=round(float((Lc > 150).mean()), 3))


def tiles(key, spec, title):
    yaw, pitch, cx, cy, s = spec
    v = full(key, yaw, pitch); box = crop_box(cx, cy, s)
    out = []
    for mode in ('client', 'wire', 'flat'):
        im = Image.fromarray(cut(v[mode], box)).resize((TILE, TILE), Image.LANCZOS)
        out.append(R.label(im, f'{title} | {mode}' if mode == 'client' else mode, 12))
    return out, measure(key, v, box)


def header(text, w, h=34, size=20, fill=(240, 232, 214), bg=(16, 15, 14)):
    im = Image.new('RGB', (w, h), bg); ImageDraw.Draw(im).text((8, 6), text, font=R.font(size, True), fill=fill); return im


def compose(rows, row_names, colnames, title, notes):
    cols = len(rows[0]); pad = 6; left = 150
    W = left + cols * (TILE + pad) + pad
    blocks = [header(title, W, 44, 26)]
    ch = Image.new('RGB', (W, 30), (16, 15, 14)); d = ImageDraw.Draw(ch)
    per = 3
    for j, (name, verdict) in enumerate(colnames):
        x = left + pad + j * per * (TILE + pad)
        col = (255, 196, 120) if verdict.startswith('OURS') else (150, 220, 255)
        d.rectangle((x, 2, x + per * (TILE + pad) - pad, 28), outline=col)
        d.text((x + 8, 5), f'{name}  [{verdict}]', font=R.font(17, True), fill=col)
    blocks.append(ch)
    for r, (name, row) in enumerate(zip(row_names, rows)):
        im = Image.new('RGB', (W, TILE + pad), (16, 15, 14)); dd = ImageDraw.Draw(im)
        dd.multiline_text((8, TILE // 2 - 20), name.replace(' / ', '\n/ ').replace(' (', '\n('), font=R.font(17, True), fill=(240, 232, 214))
        for j, t in enumerate(row): im.paste(t, (left + pad + j * (TILE + pad), pad // 2))
        blocks.append(im)
    nh = 24 * len(notes) + 16
    nb = Image.new('RGB', (W, nh), (24, 22, 20)); dn = ImageDraw.Draw(nb)
    for i, t in enumerate(notes): dn.text((10, 8 + 24 * i), t, font=R.font(16), fill=(235, 228, 210))
    blocks.append(nb)
    out = Image.new('RGB', (W, sum(b.height for b in blocks)), (16, 15, 14)); y = 0
    for b in blocks: out.paste(b, (0, y)); y += b.height
    return out


def fmt(m):
    if 'vis_faces' not in m: return 'n/a'
    return (f"faces/unit {m['faces_per_unit']:.0f}  facet {m['med_face_frac']}  layers {m['layers']}  paint {m['paint_colours']}c "
            f"Lspan {m['paint_L_span']:.0f}->{m['lit_L_span']:.0f}  edges {m['lit_edge_density']:.3f} ({m['paint_edge_share']:.0%} paint)  dark {m['dark_share']:.0%}")


def board(n):
    spec, rown = (B1, B1_ROWS) if n == 1 else (B2, B2_ROWS)
    keys = list(spec)
    rows = [[] for _ in rown]; meas = {k: {} for k in keys}
    for k in keys:
        for r, s in enumerate(spec[k]):
            t, m = tiles(k, s, S_NAME.get(k, k)); rows[r] += t; meas[k][rown[r]] = m; print(k, rown[r], fmt(m), flush=True)
    colnames = [(S_NAME.get(k, k), VERDICT[k]) for k in keys]
    notes = []
    if n == 1:
        ref = []; meas['_ref'] = {}
        for key, name, s in B1_REF:
            t, m = tiles(key, s, name); ref += t; meas['_ref'][name] = m; print(name, fmt(m), flush=True)
        rows.append(ref); rown = rown + ['Jagex wing / head / paint refs']
        title = 'R4 board 01 - monstrous boss autopsy: Kragox [Strong] vs Vaelgor [Clearly below] vs Vorkath 8061 & Araxxor 13668 (+ Galvek, Kree\'arra)'
        colnames_ref = colnames
    else:
        title = 'R4 board 02 - humanoid boss autopsy: Kaelith v3 [Usable] vs Sol Heredit 12821, Vardorvis 12223, Akkha 11789, Branda 12596'
    for k in keys:
        mm = meas[k]
        notes.append(f"{S_NAME.get(k, k):11s}: " + ' | '.join(f"{rn.split(' ')[0]} {mm[rn].get('faces_per_unit', 0):.0f}f/{mm[rn].get('layers', 0)}L/{mm[rn].get('paint_colours', 0)}c/{mm[rn].get('lit_edge_density', 0):.3f}e/dark {mm[rn].get('dark_share', 0):.0%}" for rn in (B1_ROWS if n == 1 else B2_ROWS)))
    notes.append('per crop: f = visible faces per figure-height^2 of silhouette, L = shell layers, c = raw paint colours >=1%, e = client value-edge density, dark = luminance<40 share. Stand pose frame 0, client pitch 128 unless (high)=320. Private: cache-derived.')
    im = compose(rows, rown, colnames, title, notes)
    out = R.RENDER / ('board-01-boss-autopsy-kragox-vaelgor-vorkath.png' if n == 1 else 'board-02-humanoid-autopsy-kaelith-sol-vardorvis.png')
    im.save(out); R.jdump(R.DATA / f'autopsy-{n}.json', meas); print('wrote', out, im.size)
    im.save(R.WORK / f'board-0{n}-base.png')


S_NAME = dict(kragox='Kragox', vaelgor='Vaelgor', vorkath='Vorkath 8061', araxxor='Araxxor 13668', kaelith3='Kaelith v3', sol='Sol Heredit',
              vardorvis='Vardorvis', akkha='Akkha', branda='Branda', galvek='Galvek', kreearra="Kree'arra")

if __name__ == '__main__':
    for a in sys.argv[1:]: board(int(a))
