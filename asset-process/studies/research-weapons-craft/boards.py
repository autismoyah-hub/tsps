"""boards.py: the two proof boards of the weapon / off-hand study, every picture drawn by the client's own code.

  P boards.py 1     -> render/research-weapons-craft-proof/board-01-bows-and-2h.png   (+ .json: cameras, frames)
  P boards.py 2     -> render/research-weapons-craft-proof/board-02-offhands-and-1h.png
Needs data/weapons.json and data/anim.json (weapons_study.py measure, anim).

Renderers (read-only use): craft_pose.exe (research-jagex-craft; the client's actor path, standard male figure, posed
by the client's animation code, painted by the live priority pass; lens = env CRAFT_FOCAL), live_ground.exe (the client's
ground-item path, LIVE_FOCAL), research_items.exe icons (the client's icon renderer). Camera = the faithful rig:
pitch 128, distance 984. GAME = focal 256 (default zoom); CLOSE = 1.75 x (vanilla inner zoom limit), HIGH-RES 3x = focal
448 x 3 = 1344 with the raster 3x. The grip diagrams are this study's own projections of the bind-pose model (marked
as diagrams, not game pictures).
"""
import json, os, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import wlib as W  # noqa: E402
from weapons_study import craft  # noqa: E402

BG = (24, 25, 28)
FG = (235, 235, 235)
DIM = (165, 168, 175)
ACC = (255, 196, 80)
DIST, PITCH = 984, 128
F1X, FCLOSE = 256, 448
YAW_F, YAW_R, YAW_S = 192, 1216, 512


def font(n, bold=False):
    try:
        return ImageFont.truetype('segoeuib.ttf' if bold else 'segoeui.ttf', n)
    except OSError:
        return ImageFont.load_default()


def render(entry, seq, frames, yaw, focal, cell, aim, scratch):
    out = scratch / 'pose.bmp'
    craft([entry], seq, frames, out, yaw=yaw, focal=focal, cell=cell, aim=aim)
    with Image.open(out) as im:
        im = im.convert('RGB')
    out.unlink()
    return [im.crop((0, k * cell[1], cell[0], (k + 1) * cell[1])) for k in range(len(frames))]


def drawn(im):
    a = np.asarray(im)
    return (a != a[0, 0]).any(2)


def row_crop(ims, pad):
    """common vertical window over the row (feet line up), own horizontal window per image."""
    ys0, ys1 = 10 ** 9, -1
    for im in ims:
        m = drawn(im)
        ys = np.nonzero(m.any(1))[0]
        if len(ys):
            ys0, ys1 = min(ys0, ys[0]), max(ys1, ys[-1])
    out = []
    for im in ims:
        m = drawn(im)
        xs = np.nonzero(m.any(0))[0]
        x0, x1 = (xs[0], xs[-1]) if len(xs) else (0, im.width - 1)
        out.append(im.crop((max(0, x0 - pad), max(0, ys0 - pad), min(im.width, x1 + pad + 1), min(im.height, ys1 + pad + 1))))
    return out


def key_frames(arec, seqname):
    """A = the longest-held frame (what the eye sees), B = the frame of greatest forward reach (or highest top)."""
    s = arec['seqs'][seqname]
    L = s['lengths']
    pf = s['per_frame']
    a = int(np.argmax(L)) if max(L) > min(L) else int(np.argmax([f['top'] for f in pf]))   # uniform timing: wind-up
    b = int(np.argmax([f['front'] for f in pf]))
    if b == a:
        b = int(np.argmax([f['top'] for f in pf]))
    if b == a:
        b = (a + len(L) // 2) % len(L)
    return [a, b]


def ground_triples(triples, scratch, focal=700):
    out = []
    for t in triples:
        bmp = scratch / 'ground.bmp'
        r = subprocess.run([str(W.GROUND), W.CACHE, str(bmp), *[f'item:{i}' for i in t]], capture_output=True, text=True,
                           env={**os.environ, 'LIVE_FOCAL': f'{focal:g}'})
        if r.returncode:
            raise SystemExit(r.stdout + r.stderr)
        with Image.open(bmp) as im:
            out.append(im.convert('RGB'))
        bmp.unlink()
    return out


def icons(ids, scratch, mag=3):
    bmp = scratch / 'icons.bmp'
    r = subprocess.run([str(W.ICONS), W.CACHE, 'icons', str(bmp), 'bg=181a1e', *[f'item:{i}' for i in ids]],
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stdout + r.stderr)
    with Image.open(bmp) as im:
        im = im.convert('RGB')
    bmp.unlink()
    return [im.crop((k * 36, 0, (k + 1) * 36, 32)).resize((36 * mag, 32 * mag), Image.Resampling.NEAREST)
            for k in range(len(ids))]


def rgb(h, s, l):
    return tuple(int(v) for v in O_rgb((int(h) << 10) | (int(s) << 7) | int(l)))


def O_rgb(c):
    r = W.O.hsl_to_rgb(c)
    if isinstance(r, int):
        return ((r >> 16) & 255, (r >> 8) & 255, r & 255)
    return tuple(int(round(v * 255)) for v in r)


def ramp_panel(iid, width=300):
    """Per material (area >= 3 %): one bar, each tone a segment as wide as its area share; alpha faces hatched."""
    A = W.arrays(W.worn(iid))
    keep = (A['rt'] & 3) != 2
    ps = W.paint_stats(A, keep)
    mats = ps['_mats']
    tot = A['area'][keep].sum()
    rows = []
    for k in sorted(set(mats[mats >= 0].tolist()), key=lambda k: -A['area'][mats == k].sum()):
        sel = mats == k
        share = A['area'][sel].sum() / tot
        if share < 0.03:
            continue
        cols = {}
        for c, a, al in zip(A['col'][sel], A['area'][sel], A['alpha'][sel]):
            key = (int(c), int(al > 0))
            cols[key] = cols.get(key, 0) + a
        rows.append((share, sorted(cols.items(), key=lambda kv: kv[0][0] & 127)))
    rows = rows[:4]
    bh, gap = 16, 5
    im = Image.new('RGB', (width, len(rows) * (bh + gap) + 2), BG)
    d = ImageDraw.Draw(im)
    f = font(11)
    for r, (share, cols) in enumerate(rows):
        y = r * (bh + gap)
        w_tot = sum(a for _, a in cols)
        x = 34.0
        d.text((0, y), f'{share * 100:.0f}%', font=f, fill=DIM)
        for (c, al), a in cols:
            w = (width - 36) * a / w_tot
            col = O_rgb(c)
            d.rectangle([int(x), y, max(int(x), int(x + w) - 1), y + bh - 1], fill=col)
            if al:
                for xx in range(int(x), int(x + w), 4):
                    d.line([(xx, y + bh - 1), (min(xx + 4, int(x + w)), y + bh - 5)], fill=(255, 255, 255))
            x += w
    return im


def grip_diagram(rec, size=(300, 150)):
    """Bind-pose side view (z across, up) for weapons, front view (x across, up) for shields; hand centroid (red),
    grip point on the long axis (yellow). Own projection; scale 1 px = 1 unit, centred on the hand."""
    A = W.arrays(W.worn(rec['id']))
    V, F = A['V'], A['F']
    g = rec['worn']
    h = np.array(g['hand_centroid']); gp = np.array(g['grip_point'])
    if rec['cls'] == 'shield':
        ax = (0, 1); lab = 'front view (x, up)'
    else:
        ax = (2, 1); lab = 'side view (z, up)'
    sc = min((size[0] - 20) / max(np.ptp(V[:, ax[0]]), 1), (size[1] - 30) / max(np.ptp(V[:, ax[1]]), 1), 1.0)
    cx = (V[:, ax[0]].max() + V[:, ax[0]].min()) / 2; cy = (V[:, ax[1]].max() + V[:, ax[1]].min()) / 2

    def P(p):
        return (size[0] / 2 + (p[ax[0]] - cx) * sc * (-1 if ax[0] == 2 else 1), size[1] / 2 + 6 - (p[ax[1]] - cy) * sc)
    im = Image.new('RGB', size, (32, 34, 38))
    d = ImageDraw.Draw(im)
    for f_ in F:
        d.polygon([P(V[i]) for i in f_], fill=(110, 112, 118))
    for p, c in ((h, (230, 60, 60)), (gp, (255, 210, 60))):
        x, y = P(p); d.ellipse([x - 3, y - 3, x + 3, y + 3], outline=c, width=2)
    d.text((4, 2), f'{lab} {sc:.2f} px/unit  red hand  yellow grip', font=font(10), fill=DIM)
    return im


def text_block(lines, width, fsize=12):
    f = font(fsize)
    h = (fsize + 4) * len(lines) + 4
    im = Image.new('RGB', (width, h), BG)
    d = ImageDraw.Draw(im)
    for k, (t, c) in enumerate(lines):
        d.text((0, k * (fsize + 4)), t, font=f, fill=c)
    return im


def annotate(rec, arec):
    g = rec['worn']; s = rec['surface']; p = s['paint']; m = g['members']; gr = rec['ground']
    near = min(g['grip_frac_from_butt'], 1 - g['grip_frac_from_butt'])
    lab = ' '.join(f'{k}x{v}' for k, v in s['vertex_labels'].items())
    pr = ' '.join(f'{k}x{v}' for k, v in s['priorities'].items())
    al = ' '.join(f'a{k}x{v}' for k, v in s['alpha_values'].items()) or 'none'
    an = rec['anims']
    L = [(f"{rec['short']}  ({rec['id']})", FG),
         (f"slot {rec['wear_positions'][0]}  hides {[x for x in rec['wear_positions'][1:] if x >= 0]}  faces {g['faces']}", DIM),
         (f"labels v[{lab}]  f[{' '.join(f'{k}x{v}' for k, v in s['face_labels'].items())}]", ACC),
         (f"priority {pr}", DIM),
         (f"L x W x T {g['length']:.0f} x {g['width']:.0f} x {g['thickness']:.0f} u", FG),
         (f"grip {near:.2f} from near end; hand-axis {g['hand_to_axis']:.1f} u", FG),
         (f"members p10 {m['broad_p10']:.1f} u = {m['broad_p10'] / W.UNITS_PER_PX_1X:.1f} px@1x", FG),
         (f"flat {s['flat_share']:.2f}  alpha {s['alpha_share']:.2f} ({al})", DIM),
         (f"L p05/50/95 {p['L_p05']:.0f}/{p['L_p50']:.0f}/{p['L_p95']:.0f}  within-chg {p['within_change_share']:.2f}", DIM),
         (f"seq stand {an['stand']} walk {an['walk']} run {an['run']} atk {an.get('attack')} blk {an['block']}", DIM),
         (f"ground L {gr['length']:.0f} tilt {gr['long_axis_elevation_deg']:.0f} deg yaw {gr['long_axis_yaw_deg']:.0f}  icon zoom {rec['icon']['zoom2d']}", DIM)]
    if rec['cls'] == 'shield':
        L.insert(6, (f"centre {g['centre_outboard_of_hand']:.0f} u outboard of hand; inner face {-g['inner_face_gap']:.0f} u inside", FG))
    lo = min(v['bottom_min'] for v in arec['seqs'].values())
    if lo < 0:
        L.append((f"dips {-lo} u below ground in {[k for k, v in arec['seqs'].items() if v['bottom_min'] < 0]}", (255, 140, 120)))
    return L


def build(which):
    data = {r['id']: r for r in json.loads((W.DATA / 'weapons.json').read_text())}
    anim = {r['id']: r for r in json.loads((W.DATA / 'anim.json').read_text())}
    W.PROOF.mkdir(parents=True, exist_ok=True)
    scratch = HERE / 'scratch'; scratch.mkdir(exist_ok=True)
    if which == 1:
        ids = [s['id'] for s in W.STUDY if s['cls'] in ('bow', '2h')]
        out = W.PROOF / 'board-01-bows-and-2h.png'
        title = 'BOARD 01 · ENDGAME BOWS and 2H RAID WEAPONS · all real (revision-239 cache) · drawn by the client'
        triples = [[20997, 25865, 27610], [11235, 22325, 28338], [27275, 21003, 1319]]
        tri_note = 'last slot: Rune 2h sword 1319 as a familiar yardstick'
    else:
        ids = [s['id'] for s in W.STUDY if s['cls'] in ('shield', '1h')]
        ids = [i for i in ids if data[i]['cls'] == 'shield'] + [i for i in ids if data[i]['cls'] == '1h']
        out = W.PROOF / 'board-02-offhands-and-1h.png'
        title = 'BOARD 02 · ENDGAME OFF-HANDS / SHIELDS and 1H WEAPONS · all real (revision-239 cache) · drawn by the client'
        triples = [[12817, 22002, 21000], [27251, 22322, 26219], [22324, 23995, 27690]]
        tri_note = ''
    meta = dict(cameras=dict(distance=DIST, pitch=PITCH, game_focal=F1X, close_focal=FCLOSE, hires=3,
                             yaw_front34=YAW_F, yaw_rear34=YAW_R), rows={})
    rows = []      # (label, [image per column])
    # A: CLOSE 3x stand, front 3/4
    cell3 = (960, 1000)
    imgs = []
    for i in ids:
        imgs += render(f'item:{i}', anim[i]['seqs']['stand']['seq'], [0], YAW_F, FCLOSE * 3, cell3, 140, scratch)
    rows.append(('CLOSE · HIGH-RES 3×\nstand (own stand seq,\nframe 0) · front 3/4', row_crop(imgs, 8)))
    if which == 2:
        imgs = []
        for i in ids:
            imgs += render(f'item:{i}', anim[i]['seqs']['stand']['seq'], [0], YAW_R, FCLOSE * 3, cell3, 140, scratch)
        rows.append(('CLOSE · HIGH-RES 3×\nstand · rear 3/4\n(arm / shield\nclearance)', row_crop(imgs, 8)))
    # B: combat key frames 3x
    kf = {}
    for slot in (0, 1):
        imgs = []
        for i in ids:
            sq = 'attack' if 'attack' in anim[i]['seqs'] else 'block'
            fr = key_frames(anim[i], sq)
            kf[i] = (sq, anim[i]['seqs'][sq]['seq'], fr)
            imgs += render(f'item:{i}', anim[i]['seqs'][sq]['seq'], [fr[slot]], YAW_F if which == 1 else YAW_S, FCLOSE * 3, cell3, 140, scratch)
        lab = ('A: longest-held frame' if slot == 0 else 'B: greatest reach')
        rows.append((f'CLOSE · HIGH-RES 3×\n{"attack" if which == 1 else "attack / block"} key frame\n{lab}\n'
                     f'{"front 3/4" if which == 1 else "side"}', row_crop(imgs, 8)))
    meta['key_frames'] = {str(i): dict(seq_name=v[0], seq=v[1], frames=v[2]) for i, v in kf.items()}
    # C: 1x GAME stand and attack frame A, magnified 2x nearest
    imgs, imgs2 = [], []
    for i in ids:
        imgs += render(f'item:{i}', anim[i]['seqs']['stand']['seq'], [0], YAW_F, F1X, (220, 240), 110, scratch)
        sq, sqid, fr = kf[i]
        imgs2 += render(f'item:{i}', sqid, [fr[0]], YAW_F, F1X, (220, 240), 110, scratch)
    m2 = lambda ims: [im.resize((im.width * 2, im.height * 2), Image.Resampling.NEAREST) for im in ims]
    rows.append(('GAME · 1× (default\nzoom) magnified 2×\nnearest · stand', m2(row_crop(imgs, 3))))
    rows.append(('GAME · 1× magnified\n2× nearest · key\nframe A', m2(row_crop(imgs2, 3))))
    rows.append(('GAME · 1× native\n(true size)', row_crop(imgs, 3)))
    rows.append(('INVENTORY ICON\n36 × 32 magnified 3×\n(client icon renderer)', icons(ids, scratch)))
    if which == 2:
        rows.append(('PAINT RAMPS (worn)\nper material: tones\nby area, sorted by L;\nhatched = alpha', [ramp_panel(i) for i in ids]))
    rows.append(('BIND-POSE GRIP\n(diagram, own\nprojection)', [grip_diagram(data[i]) for i in ids]))
    rows.append(('MEASURED', [text_block(annotate(data[i], anim[i]), 330, 12) for i in ids]))
    grounds = ground_triples(triples, scratch)

    # ---- compose
    label_w, gap = 230, 26
    colw = [max(r[1][k].width for r in rows) for k in range(len(ids))]
    page_w = label_w + sum(colw) + gap * len(ids) + 20
    page_w = max(page_w, label_w + 3 * 766 + 2 * gap + 20)
    rh = [max(im.height for im in r[1]) for r in rows]
    gh = grounds[0].height
    foot = footer(which, data)
    H = 70 + sum(h + 22 for h in rh) + 76 + gh + 40 + foot.height + 20
    page = Image.new('RGB', (page_w, H), BG)
    d = ImageDraw.Draw(page)
    d.text((20, 18), title, font=font(26, True), fill=FG)
    y = 70
    xs = []; x = label_w
    for k in range(len(ids)):
        xs.append(x); x += colw[k] + gap
    for (lab, ims), h in zip(rows, rh):
        d.multiline_text((20, y), lab, font=font(14, True), fill=FG, spacing=3)
        for k, im in enumerate(ims):
            page.paste(im, (xs[k] + (colw[k] - im.width) // 2, y + (h - im.height if 'GAME' in lab or 'CLOSE' in lab else 0)))
        d.line([(20, y + h + 10), (page_w - 20, y + h + 10)], fill=(50, 52, 58))
        y += h + 22
    d.text((20, y + 6), 'GROUND · client ground-item path (live_ground, close camera, LIVE_FOCAL 700), flat checker tiles, '
                        'items one tile apart in line-ups of three', font=font(15, True), fill=FG)
    d.text((20, y + 28), f'left to right {triples}' + (f' · {tri_note}' if tri_note else ''), font=font(14), fill=DIM)
    y += 56
    for k, g in enumerate(grounds):
        page.paste(g, (label_w + k * (766 + gap), y))
    y += gh + 30
    page.paste(foot, (20, y))
    page.save(out)
    meta['rows'] = [r[0].replace('\n', ' ') for r in rows]
    meta['ids'] = ids; meta['ground_triples'] = triples
    out.with_suffix('.json').write_text(json.dumps(meta, indent=1))
    print('wrote', out, page.size)


def footer(which, data):
    if which == 1:
        lines = [
            ('WHAT THE BOARD SHOWS (measured; rules derived from it are UNTESTED until the owner judges an asset made with them)', FG),
            ('- Hand: every weapon sits on the RIGHT hand (hands-kit label 27 at bind (-30.8, 96.3, 0.7)); the long axis passes within 0.2-5.5 u of it (Venator 10.3: string off-axis).', DIM),
            ('- Labels: two real schemes: all vertices label 50 (Twisted bow, Scythe, Soulreaper, Shadow, Maul) or all label 27 = the hand itself (Bow of faerdhinen, Dark bow); Venator mixes 27/50/70.', DIM),
            ('- Bind pose: the weapon lies HORIZONTAL along the front-back axis (elevation 0-16 deg; Shadow 28) in the hanging hand; bows are gripped at mid-length (0.49-0.50), 2H shafts 0.17-0.50 from the butt.', DIM),
            ('- Priority 10 on every opaque face; Shadow puts its 48 alpha-140 glow faces on 11 (drawn over the staff).', DIM),
            ('- Members: p10 cross-section 4.6-11.9 u on bows/2H except the Venator (string = flat ribbon 2 u wide, 0 thick). At 1x one pixel is ~3.8 u, at the close limit ~2.2 u.', DIM),
            ('- Real 2H weapons dip below the ground: Scythe -13 u in every stand frame, Soulreaper -22 and Elder maul -17 on impact. Ground contact is not a defect.', DIM),
        ]
    else:
        lines = [
            ('WHAT THE BOARD SHOWS (measured; rules derived from it are UNTESTED until the owner judges an asset made with them)', FG),
            ('- Shields sit on the LEFT hand (label 28 at (30.8, 96.3, 0.7)) and use label 161 on every vertex, face label 55; the Avernic defender uses the hand label 28 itself.', DIM),
            ('- The shield plate faces +x (outward), its centre 6-17 u outboard of the hand, its inner face 5-11 u INSIDE the hand line: it wraps the forearm; no gap.', DIM),
            ('- 1H weapons: label 50, gripped 0.13-0.17 of the length from the pommel end; the blade reaches 112-130 u forward of the hand at bind (horizontal, pointing to the front).', DIM),
            ('- Translucency is a material: crystal = alpha 75, flat-shaded, 1-3 tones near L 99-105 (Saeldor, Bow of faerdhinen); spirit/ward glass alpha 75-150 with saturation 7.', DIM),
            ('- Opaque main materials carry 4-11 tones, p10..p90 span 10-89 L; within-material paint change 0.09-0.40 of same-material edge length.', DIM),
        ]
    return text_block(lines, 2300, 15)


if __name__ == '__main__':
    build(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
