"""w2_bosses_measure.py: Part 1 measurements on the renders made by w2_bosses.py (render, segment, highlight).

usage: P w2_bosses_measure.py            -> data/bosses.json
Image metrics use CIE L* (0-100) of the client's lit render; mesh paint metrics use surface_audit (W1-A, read-only).
Face, crown and eye regions come from the hand annotations in data/boss-annotations.json.  UNTESTED as rules.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import w2lib as L  # noqa: E402
import w2_bosses as B  # noqa: E402

OUT = B.OUT
CELL3 = B.CELL3


def rgb2lab(a):
    c = np.asarray(a, float) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 216 / 24389, np.cbrt(xyz), (24389 / 27 * xyz + 16) / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def dilate(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


def sobel_energy(Lm, mask):
    gx = np.zeros_like(Lm); gy = np.zeros_like(Lm)
    gx[:, 1:-1] = Lm[:, 2:] - Lm[:, :-2]; gy[1:-1] = Lm[2:] - Lm[:-2]
    inner = mask & np.roll(mask, 1, 0) & np.roll(mask, -1, 0) & np.roll(mask, 1, 1) & np.roll(mask, -1, 1)
    if inner.sum() < 10:
        return dict(energy=None, anis=None)
    return dict(energy=float(np.hypot(gx, gy)[inner].mean()),
                anis=float(np.abs(gx)[inner].mean() / max(np.abs(gy)[inner].mean(), 1e-6)))


def period_strength(Lm, mask):
    """regular vertical-stripe rhythm: max autocorrelation of the column-mean L* profile at lags 3-24 px."""
    cols = [Lm[:, j][mask[:, j]].mean() for j in range(Lm.shape[1]) if mask[:, j].sum() >= 4]
    if len(cols) <= 30:
        return None
    x = np.array(cols) - np.mean(cols)
    if (x ** 2).sum() == 0:
        return None
    ac = [float((x[:-k] * x[k:]).sum() / (x ** 2).sum()) for k in range(3, min(25, len(x) // 2))]
    return max(ac) if ac else None


def hue_families(lab, mask):
    """number of 30-degree hue bins (chroma >= 12) holding >= 5 % of the region, and the chromatic share."""
    a, b = lab[..., 1][mask], lab[..., 2][mask]
    ch = np.hypot(a, b)
    keep = ch >= 12
    if keep.sum() == 0:
        return 0, 0.0
    hue = (np.degrees(np.arctan2(b[keep], a[keep])) + 360) % 360
    h, _ = np.histogram(hue, bins=12, range=(0, 360))
    return int((h >= 0.05 * mask.sum()).sum()), float(keep.mean())


def measure():
    ann = L.jload(B.ANN); seg = L.jload(L.DATA / 'boss-weapon-seg.json')
    out = {}
    for k, lab_, nid, stand, atk in B.SUBJECTS:
        a = ann[k]
        pim = Image.open(OUT / f'{k}_front.png')
        im = np.asarray(pim).astype(int)
        sil = np.abs(im - np.array(L.BG)).sum(2) > 0
        lab = rgb2lab(im); Lm = lab[..., 0]; C = np.hypot(lab[..., 1], lab[..., 2])
        b = L.bbox(pim); Hpx = b[3] - b[1]

        def row(f):
            return int(round(b[3] - Hpx * f / 100))
        x0, x1 = int(a['face_x'][0] * CELL3[0]), int(a['face_x'][1] * CELL3[0]) + 1
        fw = x1 - x0; cx = (x0 + x1) // 2
        ys, yc = row(a['skull']), row(a['chin'])
        fh = yc - ys
        face = np.zeros_like(sil); face[ys:yc, x0:x1] = True; face &= sil
        crown = np.zeros_like(sil); crown[row(a['crown_top']):ys, max(0, cx - 2 * fw):cx + 2 * fw] = True; crown &= sil
        frame = np.zeros_like(sil)
        frame[max(0, ys - fh // 3):yc + fh // 2, max(0, cx - 2 * fw):cx + 2 * fw] = True
        frame &= sil & ~face
        eye = np.zeros_like(sil); ye = row(a['eye'])
        eye[max(0, ye - max(2, fh // 7)):ye + max(2, fh // 7) + 1, x0:x1] = True
        eye &= sil
        fL = float(np.median(Lm[face])); frL = float(np.median(Lm[frame])) if frame.any() else None
        r = dict(label=lab_, npc=nid, stand=stand,
                 head_over_body=(a['skull'] - a['chin']) / a['skull'],
                 crown_over_body=(a['crown_top'] - a['skull']) / a['skull'],
                 crown_over_head=(a['crown_top'] - a['skull']) / max(a['skull'] - a['chin'], 1e-6),
                 crown_px_over_face_px=float(crown.sum() / max(face.sum(), 1)),
                 crown_L=float(np.median(Lm[crown])) if crown.any() else None,
                 crown_chroma=float(np.median(C[crown])) if crown.any() else None,
                 face_px_3x=int(face.sum()), face_h_px_3x=int(fh), face_w_px_3x=int(fw),
                 face_L=fL, frame_L=frL, face_minus_frame_L=None if frL is None else fL - frL,
                 face_chroma=float(np.median(C[face])),
                 eye_contrast_p95=float(np.percentile(np.abs(Lm[eye] - fL), 95)) if eye.any() else None,
                 eye_chroma_p95=float(np.percentile(C[eye], 95)) if eye.any() else None)
        for v in ('front', 'q34'):
            im1 = Image.open(OUT / f'{k}_{v}_1x.png'); b1 = L.bbox(im1)
            r[f'stand_h_px_1x_{v}'] = int(b1[3] - b1[1])
            r[f'face_h_px_1x_{v}'] = float((a['skull'] - a['chin']) / 100 * (b1[3] - b1[1]))
        tor = np.zeros_like(sil)
        tor[yc:row(a['chin'] * 0.62), max(0, cx - int(2.2 * fw)):cx + int(2.2 * fw)] = True; tor &= sil
        r['torso_dark_share_L20'] = float((Lm[tor] < 20).mean())
        r['torso_L_p10_p90'] = [float(np.percentile(Lm[tor], 10)), float(np.percentile(Lm[tor], 90))]
        r['torso_detail'] = sobel_energy(Lm, tor)
        pan = np.zeros_like(sil)
        pan[row(a['chin'] * 0.62):row(a['chin'] * 0.30), max(0, cx - int(1.2 * fw)):cx + int(1.2 * fw)] = True
        pan &= sil
        r['front_panel'] = dict(sobel_energy(Lm, pan), period=period_strength(Lm, pan), hue_fam=hue_families(lab, pan))
        pb = Image.open(OUT / f'{k}_back.png'); imb = np.asarray(pb).astype(int)
        silb = np.abs(imb - np.array(L.BG)).sum(2) > 0
        bb = L.bbox(pb); Hb = bb[3] - bb[1]

        def rowb(f):
            return int(round(bb[3] - Hb * f / 100))
        cxb = CELL3[0] - cx; fwb = max(4, int(fw * Hb / Hpx))
        bp = np.zeros_like(silb)
        bp[rowb(a['chin']):rowb(a['chin'] * 0.25), max(0, cxb - int(2.2 * fwb)):cxb + int(2.2 * fwb)] = True
        bp &= silb
        labb = rgb2lab(imb); Lb = labb[..., 0]
        r['back_panel'] = dict(sobel_energy(Lb, bp), period=period_strength(Lb, bp), hue_fam=hue_families(labb, bp),
                               L_p10_p90=[float(np.percentile(Lb[bp], 10)), float(np.percentile(Lb[bp], 90))],
                               dark_share_L20=float((Lb[bp] < 20).mean()))
        for v in ('front', 'q34'):
            p = OUT / f'{k}_{v}_wmask.png'
            if seg[k]['method'] == 'none' or not p.exists():
                r[f'weapon_{v}'] = None; continue
            wm = np.asarray(Image.open(p)).astype(int)
            wmask = (wm[..., 0] > 200) & (wm[..., 1] < 80) & (wm[..., 2] > 150)
            imv = np.asarray(Image.open(OUT / f'{k}_{v}.png')).astype(int)
            silv = np.abs(imv - np.array(L.BG)).sum(2) > 0
            labv = rgb2lab(imv)
            ring = dilate(wmask, 10) & silv & ~wmask
            bgnear = dilate(~silv, 3)
            wl, rl = labv[wmask & silv], labv[ring]
            if len(wl) < 5 or len(rl) < 5:
                r[f'weapon_{v}'] = None; continue
            r[f'weapon_{v}'] = dict(px=int(wmask.sum()), share_of_figure=float(wmask.sum() / silv.sum()),
                                    L_weapon=float(np.median(wl[:, 0])), L_ring=float(np.median(rl[:, 0])),
                                    dL=float(np.median(wl[:, 0]) - np.median(rl[:, 0])),
                                    dE=float(np.linalg.norm(np.median(wl, 0) - np.median(rl, 0))),
                                    against_background=float((wmask & bgnear).sum() / max(wmask.sum(), 1)),
                                    weapon_L_p10_p90=[float(np.percentile(wl[:, 0], 10)), float(np.percentile(wl[:, 0], 90))])
        parts = []
        nd = L.npcs().get(nid) if not k.startswith('kaelith') else None
        rec = dict(tuple(x) for x in (nd['recolor'] or [])) if nd else {}
        for mid, data, m, fg in B.face_groups(k):
            m = dict(m); m['colors'] = [rec.get(c, c) for c in m['colors']]; parts.append(m)
        M = L.R.combined(parts)
        amb, con = (nd['ambient'], nd['contrast']) if nd else (0, 0)
        rep = L.SA.audit_model(M, (64 + amb, 850 + 5 * con))
        keep = ['faces', 'n_col', 'tones_per_fam', 'main_family_tones', 'tones_max', 'boundary_micro_share',
                'boundary_bold_share', 'clash_mass', 'sat_mean', 'sat_zero_share', 'val_deep<=15', 'val_dark16-32',
                'val_mid33-55', 'val_light56-80', 'val_hot>80', 'shown_deep<=15', 'shown_dark16-32', 'seam_area_share',
                'crease_density', 'relief2', 'translucent_area', 'hue_dist_top2', 'normal_variation']
        r['paint'] = {x: rep.get(x) for x in keep}
        r['weapon_seg'] = seg[k]
        out[k] = r
        w = r.get('weapon_q34')
        print(f"{k:10s} head/body {r['head_over_body']:.3f} crown/head {r['crown_over_head']:.2f} crownpx/face "
              f"{r['crown_px_over_face_px']:.2f} face-frame dL {r['face_minus_frame_L']:+.1f} eye {r['eye_contrast_p95']:.1f} "
              f"face1x {r['face_h_px_1x_q34']:.1f}px  weapon q34 " + (f"dL {w['dL']:+.1f} dE {w['dE']:.1f} bg {w['against_background']:.2f}" if w else '-'),
              flush=True)
    L.jdump(L.DATA / 'bosses.json', out)


if __name__ == '__main__':
    measure()
