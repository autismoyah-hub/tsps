"""concept_check.py: how far a client render has drifted from its OSRS-grounded hero concept.  UNTESTED (W1-C).

Input: the frozen hero CONCEPT image and a CLIENT RENDER of the asset drawn at the concept's camera; best also the
render's PLATE (the same camera without the asset: the empty arena, or the bare figure for worn gear), which gives
an exact render mask and, when the concept was painted over that plate, a camera lock for the concept too.

Output (OUT = --out prefix):
  OUT.png    diagnostic: concept | render (same frame) | silhouette overlay with region grid and named drift blobs |
             palette swatches concept vs render | detail (edge) maps concept vs render.
  OUT.json   every number, the registration used and the flags.
  OUT.md     the drift report: which region drifted in silhouette, proportion, palette or detail, in words.

Four axes (all measured on the subject only):
  1 SILHOUETTE   IoU; contour Hausdorff (max and 95th percentile) as % of the concept's subject diagonal; missing
                 (concept has, render lacks) and extra (render has, concept lacks) per 3x3 region of the concept box;
                 the largest missing/extra blobs named by where they sit.
  2 PROPORTION   box aspect, fill, convex solidity (negative space), enclosed-opening ratio, radial span in 16
                 directions from the concept's centroid (render/concept), width profile in 8 height bands; optional
                 named landmark boxes (--landmarks JSON {name: [x0,y0,x1,y1] in concept pixels}) -> area share.
  3 PALETTE      CIELAB: weighted k-means palettes (k=8) and their Earth-Mover distance; median L / chroma, hue
                 histogram distance; OFF-CONCEPT share = render pixels with no concept colour within dE 20 (garish
                 newcomers) and DROPPED share = concept pixels with no render colour within dE 20.
  4 DETAIL       both subjects resampled to one subject height; inside each mask: edge density (|grad L| > 6 per px),
                 high-frequency energy (L minus Gaussian-blurred L), flat-patch count per 10k px; per-region ratios
                 render/concept. Concept paint includes lighting the client cannot draw; judge ratios against the
                 calibration from Strong assets (CONCEPT-ADHERENCE-PROTOCOL.md), not against 1.0.

Gates (flags): provisional, calibrated on 13 owner-graded versions (scripts/calibrate.py). In that record no single
measure separated Strong from Rework / Clearly below; accent placement (rho +0.54) and newcomer colours came closest.
Read a flag as a question for the author, never as a grade.

Registration modes (--register):
  plate       concept -> plate affine from SIFT matches + RANSAC (the concept was painted over the plate); then the
              subject is compared in the render's own frame. Only translation may be added (--allow-shift) to forgive
              a placement offset; scale stays locked, so size drift is measured.
  similarity  no shared plate (concept on a flat backdrop): the concept mask is fitted to the render mask by
              scale + translation maximising IoU (camera / zoom unknown). Size drift is then NOT measured; the
              reported scale is the fitted one.
Use fit_camera() to pick the best of several renders (e.g. a yaw sweep) when the concept's camera is unknown.

usage (-I):  concept_check.py CONCEPT RENDER --out OUT [--plate PLATE] [--register plate|similarity]
             [--concept-plate PLATE2] [--name NAME] [--landmarks JSON] [--allow-shift 40]
"""
import argparse, json, math, sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
from scipy.optimize import linprog

sys.dont_write_bytecode = True
REGIONS = [["top-left", "top", "top-right"], ["left", "middle", "right"], ["bottom-left", "bottom", "bottom-right"]]
DIRS16 = ["right", "right-up-right", "up-right", "up-up-right", "up", "up-up-left", "up-left", "left-up-left", "left",
          "left-down-left", "down-left", "down-down-left", "down", "down-down-right", "down-right", "right-down-right"]

# Flags: PROVISIONAL gates calibrated on 13 owner-graded versions of our own assets (scripts/calibrate.py,
# data/calibration.json): LOOK = worse than the worst Strong version; DRIFT = worse than every Strong by a margin.
# No single measure separated Strong from Rework / Clearly below in that record. UNTESTED.
TH = dict(iou_look=0.50, iou_drift=0.40, haus95_look=13.6, haus95_drift=18.0, span_dev=0.25,
          emd_look=15.0, emd_drift=20.0, off_look=0.02, off_drift=0.10, drop_look=0.03, drop_drift=0.06,
          acc_look=0.30, acc_drift=0.15, region_missing=0.35, region_extra=0.35)


# ------------------------------------------------------------------ helpers
def load(p):
    return np.asarray(Image.open(p).convert("RGB"))


def lab(rgb):
    return (cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32) * np.float32([100 / 255, 1, 1])
            - np.float32([0, 128, 128])).astype(np.float32)


def clean(mask, min_frac=0.002, close=3):
    m = mask.astype(np.uint8)
    if close:
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * close + 1, 2 * close + 1))
        m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, k), cv2.MORPH_CLOSE, k)
    n, lb, st, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = np.zeros(n, bool)
    big = st[1:, cv2.CC_STAT_AREA].max() if n > 1 else 0
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] >= max(min_frac * m.size, 0.02 * big):
            keep[i] = True
    return keep[lb]


def fill_holes(m):
    return ndi.binary_fill_holes(m)


def flat_mask(rgb, tol=16.0, grabcut=True):
    """subject on a flat backdrop: LAB distance from the border median, cleaned, largest parts kept, holes kept."""
    L = lab(rgb)
    border = np.concatenate([L[:4].reshape(-1, 3), L[-4:].reshape(-1, 3), L[:, :4].reshape(-1, 3), L[:, -4:].reshape(-1, 3)])
    bg = np.median(border, 0)
    spread = np.percentile(np.linalg.norm(border - bg, axis=1), 95)
    d = np.linalg.norm(L - bg, axis=2)
    seed = clean(d > max(tol, 2.5 * spread), 0.001, 2)
    if not grabcut:
        return seed
    # GrabCut refinement: dark subjects on dark backdrops (Kaelith's armour on olive) lose their body to the
    # colour-distance threshold; a colour-model cut seeded by it recovers the whole figure.
    gm = np.full(seed.shape, cv2.GC_PR_BGD, np.uint8)
    gm[d > 0.5 * max(tol, 2.5 * spread)] = cv2.GC_PR_FGD
    gm[seed] = cv2.GC_FGD
    m = max(4, int(0.02 * min(seed.shape)))
    gm[:m] = gm[-m:] = cv2.GC_BGD; gm[:, :m] = gm[:, -m:] = cv2.GC_BGD
    bgdm, fgdm = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2BGR), gm, None, bgdm, fgdm, 6, cv2.GC_INIT_WITH_MASK)
    out = (gm == cv2.GC_FGD) | (gm == cv2.GC_PR_FGD)
    return clean(out, 0.001, 2)


def diff_mask(rgb, plate, tol=0.0, lab_tol=None):
    if lab_tol is None:
        return np.abs(rgb.astype(int) - plate.astype(int)).max(2) > tol
    return np.linalg.norm(lab(rgb) - lab(plate), axis=2) > lab_tol


def bbox(m):
    ys, xs = np.nonzero(m)
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1) if len(xs) else (0, 0, 1, 1)


# ------------------------------------------------------------------ registration
def register_to_plate(concept, plate):
    """affine concept -> plate from SIFT + RANSAC. returns 2x3 matrix, inlier count, residual px."""
    g1 = cv2.cvtColor(concept, cv2.COLOR_RGB2GRAY); g2 = cv2.cvtColor(plate, cv2.COLOR_RGB2GRAY)
    s = cv2.SIFT_create(6000)
    k1, d1 = s.detectAndCompute(g1, None); k2, d2 = s.detectAndCompute(g2, None)
    mt = cv2.BFMatcher().knnMatch(d1, d2, k=2)
    good = [m for m, n in (p for p in mt if len(p) == 2) if m.distance < 0.75 * n.distance]
    a = np.float32([k1[m.queryIdx].pt for m in good]); b = np.float32([k2[m.trainIdx].pt for m in good])
    M, inl = cv2.estimateAffine2D(a, b, ransacReprojThreshold=4.0, maxIters=20000, confidence=0.999)
    inl = inl.ravel().astype(bool)
    res = np.linalg.norm((a[inl] @ M[:, :2].T + M[:, 2]) - b[inl], axis=1)
    return M, int(inl.sum()), float(np.median(res)) if len(res) else float("nan")


def warp(img, M, shape, nearest=False):
    return cv2.warpAffine(img, M, (shape[1], shape[0]), flags=cv2.INTER_NEAREST if nearest else cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_REPLICATE)


def iou(a, b):
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else 0.0


def similarity_fit(mc, mr, scale_range=(0.5, 2.0)):
    """scale+translation of concept mask mc onto render mask mr. Objective: IoU of masks dilated by 1.5% of the
    render diagonal (tolerant: thin parts such as bow strings do not decide the fit). Several starts (area, box
    diagonal, identity); coarse-to-fine pattern search. returns 2x3, tolerant IoU."""
    bx = bbox(mr); diag = math.hypot(bx[2] - bx[0], bx[3] - bx[1])
    rad = max(1, int(0.015 * diag))
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * rad + 1, 2 * rad + 1))
    mrd = cv2.dilate(mr.astype(np.uint8), ker).astype(bool)
    mcd = cv2.dilate(mc.astype(np.uint8), ker)

    def score(s, tx, ty):
        M = np.float32([[s, 0, tx], [0, s, ty]])
        return iou(warp(mcd, M, mr.shape, True).astype(bool), mrd)
    yc, xc = np.nonzero(mc); yr, xr = np.nonzero(mr)
    bc = bbox(mc)
    starts = [math.sqrt(len(xr) / max(len(xc), 1)), diag / max(math.hypot(bc[2] - bc[0], bc[3] - bc[1]), 1), 1.0]
    best = None
    for s0 in starts:
        for s in s0 * np.linspace(0.85, 1.15, 7):
            if not scale_range[0] <= s <= scale_range[1]:
                continue
            for anchor in ("centroid", "box"):
                if anchor == "centroid":
                    tx, ty = xr.mean() - s * xc.mean(), yr.mean() - s * yc.mean()
                else:
                    tx, ty = (bx[0] + bx[2]) / 2 - s * (bc[0] + bc[2]) / 2, (bx[1] + bx[3]) / 2 - s * (bc[1] + bc[3]) / 2
                v = score(s, tx, ty)
                if best is None or v > best[0]:
                    best = (v, s, tx, ty)
    v, s, tx, ty = best
    step = 0.05 * diag
    while step >= 0.5:
        improved = False
        for ds, dx, dy in [(1.02, 0, 0), (0.98, 0, 0), (1, step, 0), (1, -step, 0), (1, 0, step), (1, 0, -step)]:
            vv = score(s * ds, tx + dx, ty + dy)
            if vv > v + 1e-5:
                v, s, tx, ty, improved = vv, s * ds, tx + dx, ty + dy, True
        if not improved:
            step /= 2
    return np.float32([[s, 0, tx], [0, s, ty]]), v


def tolerant_iou(a, b, frac=0.02):
    bx = bbox(a | b); rad = max(1, int(frac * math.hypot(bx[2] - bx[0], bx[3] - bx[1])))
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * rad + 1, 2 * rad + 1))
    return iou(cv2.dilate(a.astype(np.uint8), k).astype(bool), cv2.dilate(b.astype(np.uint8), k).astype(bool))


def shift_fit(mc, mr, limit):
    """translation only (scale locked) within +-limit px, maximising IoU."""
    best = (iou(mc, mr), 0, 0)
    step = max(1, limit // 4)
    cx, cy = 0, 0
    while step >= 1:
        for dx in (-step, 0, step):
            for dy in (-step, 0, step):
                x, y = cx + dx, cy + dy
                if abs(x) > limit or abs(y) > limit:
                    continue
                w = np.roll(np.roll(mc, y, 0), x, 1)
                v = iou(w, mr)
                if v > best[0] + 1e-6:
                    best = (v, x, y)
        if (best[1], best[2]) == (cx, cy):
            step //= 2
        cx, cy = best[1], best[2]
    return best


# ------------------------------------------------------------------ axis 1: silhouette
def contour_distances(a, b):
    """distances from a's boundary to b's boundary (px)."""
    ea = a & ~ndi.binary_erosion(a); eb = b & ~ndi.binary_erosion(b)
    dt = ndi.distance_transform_edt(~eb)
    return dt[ea]


def silhouette(mc, mr):
    box = bbox(mc); diag = math.hypot(box[2] - box[0], box[3] - box[1])
    d1, d2 = contour_distances(mc, mr), contour_distances(mr, mc)
    both = np.concatenate([d1, d2])
    missing, extra = mc & ~mr, mr & ~mc
    x0, y0, x1, y1 = box
    xs = np.linspace(x0, x1, 4).astype(int); ys = np.linspace(y0, y1, 4).astype(int)
    regions = {}
    for i in range(3):
        for j in range(3):
            sl = (slice(ys[i], ys[i + 1]), slice(xs[j], xs[j + 1]))
            area = max(int(mc[sl].sum()), 1)
            regions[REGIONS[i][j]] = dict(concept_px=int(mc[sl].sum()), missing=round(missing[sl].sum() / area, 3),
                                          extra=round(extra[sl].sum() / area, 3))
    blobs = []
    for kind, m in (("missing", missing), ("extra", extra)):
        mm = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        n, lb, st, cen = cv2.connectedComponentsWithStats(mm, 8)
        for k in range(1, n):
            a = int(st[k, cv2.CC_STAT_AREA])
            if a < 0.004 * mc.sum():
                continue
            cx, cy = cen[k]
            i = min(2, max(0, int(3 * (cy - y0) / max(y1 - y0, 1)))); j = min(2, max(0, int(3 * (cx - x0) / max(x1 - x0, 1))))
            blobs.append(dict(kind=kind, region=REGIONS[i][j], share_of_concept=round(a / mc.sum(), 3),
                              centre=[int(cx), int(cy)], box=[int(st[k, 0]), int(st[k, 1]), int(st[k, 0] + st[k, 2]), int(st[k, 1] + st[k, 3])]))
    blobs.sort(key=lambda b: -b["share_of_concept"])
    return dict(iou=round(iou(mc, mr), 3), iou_tolerant=round(tolerant_iou(mc, mr), 3),
                hausdorff_pct=round(100 * float(both.max()) / diag, 2) if len(both) else None,
                hausdorff95_pct=round(100 * float(np.percentile(both, 95)) / diag, 2) if len(both) else None,
                mean_contour_pct=round(100 * float(both.mean()) / diag, 2) if len(both) else None,
                missing_share=round(missing.sum() / max(mc.sum(), 1), 3), extra_share=round(extra.sum() / max(mc.sum(), 1), 3),
                area_ratio=round(mr.sum() / max(mc.sum(), 1), 3), regions=regions, blobs=blobs[:8])


# ------------------------------------------------------------------ axis 2: proportion
def shape_stats(m, centre):
    x0, y0, x1, y1 = bbox(m)
    w, h = x1 - x0, y1 - y0
    filled = fill_holes(m)
    hull = cv2.convexHull(np.argwhere(m)[:, ::-1].astype(np.int32))
    hull_area = cv2.contourArea(hull)
    ys, xs = np.nonzero(m)
    ang = (np.degrees(np.arctan2(-(ys - centre[1]), xs - centre[0])) + 360 + 11.25) % 360
    r = np.hypot(xs - centre[0], ys - centre[1])
    span = []
    for k in range(16):
        sel = (ang >= k * 22.5) & (ang < (k + 1) * 22.5)
        span.append(float(np.percentile(r[sel], 98)) if sel.sum() > 20 else 0.0)
    prof = []
    for k in range(8):
        band = m[y0 + k * h // 8: y0 + (k + 1) * h // 8]
        cols = np.nonzero(band.any(0))[0]
        prof.append(float(cols.max() - cols.min() + 1) if len(cols) else 0.0)
    return dict(aspect=round(w / max(h, 1), 3), width=w, height=h, fill=round(m.sum() / max(w * h, 1), 3),
                solidity=round(m.sum() / max(hull_area, 1), 3), openings=round((filled.sum() - m.sum()) / max(filled.sum(), 1), 3),
                span=span, width_profile=prof)


def proportion(mc, mr, landmarks=None, Mc=None):
    yc, xc = np.nonzero(mc); centre = (xc.mean(), yc.mean())
    c, r = shape_stats(mc, centre), shape_stats(mr, centre)
    span_ratio = [round(b / a, 3) if a > 0 else None for a, b in zip(c["span"], r["span"])]
    prof_ratio = [round(b / a, 3) if a > 0 else None for a, b in zip(c["width_profile"], r["width_profile"])]
    out = dict(concept={k: v for k, v in c.items() if k not in ("span", "width_profile")},
               render={k: v for k, v in r.items() if k not in ("span", "width_profile")},
               span_ratio=dict(zip(DIRS16, span_ratio)), width_profile_ratio=prof_ratio,
               aspect_ratio=round(r["aspect"] / max(c["aspect"], 1e-6), 3),
               solidity_delta=round(r["solidity"] - c["solidity"], 3), openings_delta=round(r["openings"] - c["openings"], 3))
    if landmarks:
        lm = {}
        for name, bx in landmarks.items():
            if Mc is not None:          # landmark boxes are in concept pixels: carry them into the common frame
                pts = np.float32([[bx[0], bx[1]], [bx[2], bx[3]]]) @ Mc[:, :2].T + Mc[:, 2]
                bx = [int(pts[0, 0]), int(pts[0, 1]), int(pts[1, 0]), int(pts[1, 1])]
            sl = (slice(bx[1], bx[3]), slice(bx[0], bx[2]))
            a, b = mc[sl].sum() / max(mc.sum(), 1), mr[sl].sum() / max(mr.sum(), 1)
            lm[name] = dict(box=bx, concept_share=round(float(a), 3), render_share=round(float(b), 3), ratio=round(float(b / a), 3) if a else None)
        out["landmarks"] = lm
    return out


# ------------------------------------------------------------------ axis 3: palette
def kmeans_palette(L, k=8, seed=0):
    rng = np.random.default_rng(seed)
    X = L if len(L) <= 40000 else L[rng.choice(len(L), 40000, replace=False)]
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 60, 0.2)
    k = min(k, len(np.unique(X.round(0), axis=0)))
    _, lb, cen = cv2.kmeans(X.astype(np.float32), k, None, crit, 4, cv2.KMEANS_PP_CENTERS)
    w = np.bincount(lb.ravel(), minlength=k) / len(lb)
    o = np.argsort(cen[:, 0])
    return cen[o], w[o]


def emd(c1, w1, c2, w2):
    D = np.linalg.norm(c1[:, None] - c2[None], axis=2)
    n, m = len(w1), len(w2)
    A = []; b = []
    for i in range(n):
        row = np.zeros((n, m)); row[i] = 1; A.append(row.ravel()); b.append(w1[i])
    for j in range(m):
        row = np.zeros((n, m)); row[:, j] = 1; A.append(row.ravel()); b.append(w2[j])
    r = linprog(D.ravel(), A_eq=np.array(A), b_eq=np.array(b), bounds=(0, None), method="highs")
    return float(r.fun)


def lab_to_rgb(c):
    x = ((np.atleast_2d(c) + [0, 128, 128]) / [100 / 255, 1, 1]).clip(0, 255).astype(np.uint8)[None]
    return cv2.cvtColor(x, cv2.COLOR_LAB2RGB)[0]


def hue_hist(L):
    C = np.hypot(L[:, 1], L[:, 2]); h = (np.degrees(np.arctan2(L[:, 2], L[:, 1])) + 360) % 360
    hist, _ = np.histogram(h, bins=24, range=(0, 360), weights=C)
    return hist / max(hist.sum(), 1e-9)


def nearest_de(A, B, chunk=4000):
    """for each row of A, distance to the nearest row of B (LAB dE76)."""
    out = np.empty(len(A), np.float32)
    for i in range(0, len(A), chunk):
        d = np.linalg.norm(A[i:i + chunk, None] - B[None], axis=2)
        out[i:i + chunk] = d.min(1)
    return out


def palette(rgb_c, mc, rgb_r, mr, de=20.0, seed=0):
    rng = np.random.default_rng(seed)
    ec = ndi.binary_erosion(mc, iterations=2); er = ndi.binary_erosion(mr, iterations=1)
    Lc = lab(rgb_c)[ec if ec.sum() > 200 else mc]; Lr = lab(rgb_r)[er if er.sum() > 200 else mr]
    pc, wc = kmeans_palette(Lc, 8, seed); pr, wr = kmeans_palette(Lr, 8, seed)
    sc = Lc[rng.choice(len(Lc), min(len(Lc), 3000), replace=False)]
    sr = Lr[rng.choice(len(Lr), min(len(Lr), 3000), replace=False)]
    off = nearest_de(sr, sc); drop = nearest_de(sc, sr)
    Cc, Cr = np.hypot(Lc[:, 1], Lc[:, 2]), np.hypot(Lr[:, 1], Lr[:, 2])
    hh = 0.5 * np.abs(hue_hist(Lc) - hue_hist(Lr)).sum()
    offending = sr[off > de]
    off_pal = []
    if len(offending) > 30:
        oc, ow = kmeans_palette(offending, min(4, len(offending) // 10), seed)
        off_pal = [dict(rgb=lab_to_rgb(c)[0].tolist(), lab=[round(float(v), 1) for v in c], share=round(float(w * (off > de).mean()), 3))
                   for c, w in zip(oc, ow)]
        off_pal.sort(key=lambda d: -d["share"])
    dropped = sc[drop > de]
    drop_pal = []
    if len(dropped) > 30:
        dc, dw = kmeans_palette(dropped, min(4, len(dropped) // 10), seed)
        drop_pal = [dict(rgb=lab_to_rgb(c)[0].tolist(), lab=[round(float(v), 1) for v in c], share=round(float(w * (drop > de).mean()), 3))
                    for c, w in zip(dc, dw)]
        drop_pal.sort(key=lambda d: -d["share"])
    wL = np.float32([0.35, 1, 1])
    pc2, wc2 = kmeans_palette(Lc * wL, 8, seed); pr2, wr2 = kmeans_palette(Lr * wL, 8, seed)
    return dict(emd=round(emd(pc, wc, pr, wr), 2), emd_chroma=round(emd(pc2, wc2, pr2, wr2), 2),
                concept_palette=[dict(rgb=lab_to_rgb(c)[0].tolist(), w=round(float(w), 3)) for c, w in zip(pc, wc)],
                render_palette=[dict(rgb=lab_to_rgb(c)[0].tolist(), w=round(float(w), 3)) for c, w in zip(pr, wr)],
                L50=[round(float(np.median(Lc[:, 0])), 1), round(float(np.median(Lr[:, 0])), 1)],
                L_spread=[round(float(np.percentile(Lc[:, 0], 90) - np.percentile(Lc[:, 0], 10)), 1),
                          round(float(np.percentile(Lr[:, 0], 90) - np.percentile(Lr[:, 0], 10)), 1)],
                C50=[round(float(np.median(Cc)), 1), round(float(np.median(Cr)), 1)],
                C95=[round(float(np.percentile(Cc, 95)), 1), round(float(np.percentile(Cr, 95)), 1)],
                vivid_share=[round(float((Cc >= 40).mean()), 3), round(float((Cr >= 40).mean()), 3)],
                hue_hist_distance=round(float(hh), 3),
                off_concept_share=round(float((off > de).mean()), 3), dropped_share=round(float((drop > de).mean()), 3),
                off_concept_colours=off_pal, dropped_colours=drop_pal)


# ------------------------------------------------------------------ axis 4: detail / crispness
def crop_scaled(rgb, m, H=420, pad=6):
    x0, y0, x1, y1 = bbox(m)
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad); x1, y1 = min(m.shape[1], x1 + pad), min(m.shape[0], y1 + pad)
    s = H / (y1 - y0)
    size = (max(1, int(round((x1 - x0) * s))), H)
    im = cv2.resize(rgb[y0:y1, x0:x1], size, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    mm = cv2.resize(m[y0:y1, x0:x1].astype(np.uint8), size, interpolation=cv2.INTER_NEAREST).astype(bool)
    return im, mm


def detail_maps(rgb, m):
    L = lab(rgb)[..., 0]
    gx = cv2.Sobel(L, cv2.CV_32F, 1, 0, ksize=3) / 8; gy = cv2.Sobel(L, cv2.CV_32F, 0, 1, ksize=3) / 8
    g = np.hypot(gx, gy)
    hf = L - cv2.GaussianBlur(L, (0, 0), 2.0)
    inner = ndi.binary_erosion(m, iterations=3)
    return g, hf, inner


def patch_count(rgb, inner):
    L = lab(rgb)
    q = np.round(L / [6, 8, 8]).astype(int)
    key = (q[..., 0] * 1000 + q[..., 1]) * 1000 + q[..., 2]
    key[~inner] = -1
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    idx = np.full(key.shape, -1, np.int64); idx[inner] = np.arange(inner.sum())
    rows, cols = [], []
    for a, b in ((key[:, :-1], key[:, 1:]), (key[:-1], key[1:])):
        ia, ib = (idx[:, :-1], idx[:, 1:]) if a.shape[1] != key.shape[1] else (idx[:-1], idx[1:])
        sel = (a == b) & (a >= 0)
        rows.append(ia[sel]); cols.append(ib[sel])
    rows, cols = np.concatenate(rows), np.concatenate(cols)
    N = int(inner.sum())
    g = coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(N, N))
    n, _ = connected_components(g, directed=False)
    return 1e4 * n / max(N, 1)


def detail(rgb_c, mc, rgb_r, mr, H=420, edge_t=6.0):
    ic, kc = crop_scaled(rgb_c, mc, H); ir, kr = crop_scaled(rgb_r, mr, H)
    gc, hc, nc = detail_maps(ic, kc); gr, hr, nr = detail_maps(ir, kr)

    def stats(g, h, n, im):
        Lr = lab(im)[..., 0][n]
        rel_t = max(2.0, 0.12 * float(np.percentile(Lr, 90) - np.percentile(Lr, 10)))
        return dict(edge_density=round(float((g[n] > edge_t).mean()), 3), edge_density_rel=round(float((g[n] > rel_t).mean()), 3), mean_grad=round(float(g[n].mean()), 2),
                    hf_rms=round(float(np.sqrt((h[n] ** 2).mean())), 2), patches_per_10k=round(patch_count(im, n), 1))
    sc, sr = stats(gc, hc, nc, ic), stats(gr, hr, nr, ir)
    reg = {}
    for i in range(3):
        for j in range(3):
            def cell(a, n):
                hh, ww = a.shape
                sl = (slice(i * hh // 3, (i + 1) * hh // 3), slice(j * ww // 3, (j + 1) * ww // 3))
                sel = n[sl]
                return float((a[sl][sel] > edge_t).mean()) if sel.sum() > 150 else None
            a, b = cell(gc, nc), cell(gr, nr)
            reg[REGIONS[i][j]] = dict(concept=round(a, 3) if a is not None else None, render=round(b, 3) if b is not None else None,
                                      ratio=round(b / a, 2) if a and b is not None and a > 0.02 else None)
    ratio = {k: round(sr[k] / sc[k], 3) if sc[k] else None for k in sc}
    return dict(concept=sc, render=sr, ratio=ratio, regions=reg), (ic, kc, gc), (ir, kr, gr)


def accent(rgb_c, mc, rgb_r, mr, cmin=35.0):
    """where the vivid accent colour sits: masks of chroma >= cmin inside each subject, tolerant IoU, shares."""
    Lc, Lr = lab(rgb_c), lab(rgb_r)
    ac = mc & (np.hypot(Lc[..., 1], Lc[..., 2]) >= cmin); ar = mr & (np.hypot(Lr[..., 1], Lr[..., 2]) >= cmin)
    if ac.sum() < 50 or ar.sum() < 50:
        return dict(iou_tolerant=None, concept_share=round(float(ac.sum() / max(mc.sum(), 1)), 3),
                    render_share=round(float(ar.sum() / max(mr.sum(), 1)), 3))
    return dict(iou_tolerant=round(tolerant_iou(ac, ar, 0.03), 3), concept_share=round(float(ac.sum() / max(mc.sum(), 1)), 3),
                render_share=round(float(ar.sum() / max(mr.sum(), 1)), 3))


# ------------------------------------------------------------------ flags & words
def level(v, look, drift, higher_is_bad=True):
    if v is None:
        return "n/a"
    bad = v >= drift if higher_is_bad else v <= drift
    lk = v >= look if higher_is_bad else v <= look
    return "DRIFT" if bad else ("LOOK" if lk else "ok")


def flags(r):
    s, p, c, d = r["silhouette"], r["proportion"], r["palette"], r["detail"]
    acc = (r.get("accent") or {}).get("iou_tolerant")
    f = dict(silhouette=level(s["iou_tolerant"], TH["iou_look"], TH["iou_drift"], False),
             contour=level(s["hausdorff95_pct"], TH["haus95_look"], TH["haus95_drift"]),
             palette_emd=level(c["emd_chroma"], TH["emd_look"], TH["emd_drift"]),
             off_concept=level(c["off_concept_share"], TH["off_look"], TH["off_drift"]),
             dropped=level(c["dropped_share"], TH["drop_look"], TH["drop_drift"]),
             accent=level(acc, TH["acc_look"], TH["acc_drift"], False),
             detail="report")          # edge density did not track verdicts (rho 0.00): report only
    devs = [k for k, v in p["span_ratio"].items() if v is not None and abs(v - 1) > TH["span_dev"]]
    f["proportion"] = "DRIFT" if len(devs) >= 6 else ("LOOK" if devs else "ok")
    return f


def words(r, name):
    s, p, c, d, f = r["silhouette"], r["proportion"], r["palette"], r["detail"], r["flags"]
    L = [f"# Concept drift report: {name}", "", f"Registration: {r['registration']['mode']} ({r['registration']['note']}).", "",
         "| axis | flag | key numbers |", "|---|---|---|",
         *([f"| size (camera locked) | {f.get('size')} | model drawn at x{r['size']['linear_ratio']} the concept's linear size; locked IoU {r['size']['locked_iou']} |"] if r.get("size") else
           ["| size | n/a | concept camera unknown: size not measured (scale-free fit) |"]),
         f"| silhouette | {f['silhouette']} / contour {f['contour']} | IoU {s['iou']}, Hausdorff95 {s['hausdorff95_pct']}% of diagonal, missing {s['missing_share']}, extra {s['extra_share']}, area ratio {s['area_ratio']} |",
         f"| proportion | {f['proportion']} | aspect x{p['aspect_ratio']}, solidity {p['solidity_delta']:+}, openings {p['openings_delta']:+} |",
         f"| palette | EMD {f['palette_emd']} / off {f['off_concept']} / dropped {f['dropped']} | EMD {c['emd']} dE (value-light {c['emd_chroma']}), off-concept {c['off_concept_share']}, dropped {c['dropped_share']}, chroma median {c['C50'][0]}->{c['C50'][1]}, L median {c['L50'][0]}->{c['L50'][1]} |",
         f"| accent placement | {f.get('accent')} | tolerant IoU of chroma >= 35 regions {r.get('accent', {}).get('iou_tolerant')} |",
         f"| detail | {f['detail']} | edge density x{d['ratio']['edge_density']}, HF x{d['ratio']['hf_rms']}, patches x{d['ratio']['patches_per_10k']} |", "", "## Where it drifted", ""]
    for b in s["blobs"][:6]:
        what = "the concept has mass here that the model lacks" if b["kind"] == "missing" else "the model has mass here the concept does not"
        L.append(f"- SILHOUETTE {b['region']}: {b['kind']} {100 * b['share_of_concept']:.1f}% of the concept area ({what}); box {b['box']} in the overlay.")
    for k, v in p["span_ratio"].items():
        if v is not None and abs(v - 1) > TH["span_dev"]:
            L.append(f"- PROPORTION towards {k}: the silhouette reaches {100 * v:.0f}% of the concept's span.")
    for k, v in (p.get("landmarks") or {}).items():
        if v["ratio"] is not None and abs(v["ratio"] - 1) > 0.2:
            L.append(f"- LANDMARK {k}: {100 * v['render_share']:.1f}% of the model's silhouette vs {100 * v['concept_share']:.1f}% in the concept (x{v['ratio']}).")
    for o in c["off_concept_colours"][:3]:
        L.append(f"- PALETTE newcomer rgb{tuple(o['rgb'])}: {100 * o['share']:.1f}% of the model's pixels have no concept colour within dE 20.")
    for o in c["dropped_colours"][:3]:
        L.append(f"- PALETTE dropped rgb{tuple(o['rgb'])}: {100 * o['share']:.1f}% of the concept's pixels have no model colour within dE 20.")
    for k, v in d["regions"].items():
        if v["ratio"] is not None and v["ratio"] < 0.5:
            L.append(f"- DETAIL {k}: edge density {v['render']} vs concept {v['concept']} (x{v['ratio']}): crisp concept breakup may be flattened here (report only: detail did not track verdicts).")
    L += ["", "Flags use provisional thresholds (UNTESTED). A clean report means ready to show, never accepted."]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------ the diagnostic picture
def font(n, bold=False):
    try:
        return ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", n)
    except OSError:
        return ImageFont.load_default()


def overlay(mc, mr, box):
    o = np.full(mc.shape + (3,), 30, np.uint8)
    o[mc & mr] = (150, 150, 150); o[mc & ~mr] = (235, 70, 60); o[mr & ~mc] = (60, 140, 255)
    im = Image.fromarray(o); d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = box
    for k in (1, 2):
        x = x0 + k * (x1 - x0) // 3; y = y0 + k * (y1 - y0) // 3
        d.line([(x, y0), (x, y1)], fill=(90, 90, 70)); d.line([(x0, y), (x1, y)], fill=(90, 90, 70))
    d.rectangle(box, outline=(110, 110, 90))
    return im


def swatches(pal, w=300, h=34):
    im = Image.new("RGB", (w, h)); x = 0
    for p in pal:
        ww = int(round(p.get("w", p.get("share", 0)) * w))
        ImageDraw.Draw(im).rectangle([x, 0, x + ww, h], fill=tuple(p["rgb"])); x += ww
    return im


def edge_img(g, k, t=6.0):
    e = np.where(k, np.clip(g * 12, 0, 255), 25).astype(np.uint8)
    e[k & (g > t)] = 255
    return Image.fromarray(e).convert("RGB")


def diagnostic(path, name, rgb_c_w, mc, rgb_r, mr, r, dc, dr):
    x0, y0, x1, y1 = bbox(mc | mr)
    pad = int(0.06 * max(x1 - x0, y1 - y0))
    win = (max(0, x0 - pad), max(0, y0 - pad), min(mc.shape[1], x1 + pad), min(mc.shape[0], y1 + pad))
    H = 430
    s = H / (win[3] - win[1]); W = int((win[2] - win[0]) * s)
    def tile(a):
        return Image.fromarray(np.asarray(a)[win[1]:win[3], win[0]:win[2]]).resize((W, H), Image.Resampling.LANCZOS)
    cbox = bbox(mc)
    ov = overlay(mc, mr, cbox)
    for b in r["silhouette"]["blobs"][:6]:
        ImageDraw.Draw(ov).rectangle(b["box"], outline=(255, 230, 120) if b["kind"] == "missing" else (150, 255, 255), width=3)
    ov = Image.fromarray(np.asarray(ov)[win[1]:win[3], win[0]:win[2]]).resize((W, H), Image.Resampling.NEAREST)
    cols = [("Concept (registered)", tile(rgb_c_w)), ("Client render", tile(rgb_r)),
            ("Shape (scale-free): grey both, RED concept-only, BLUE model-only", ov)]
    ec = edge_img(dc[2], dc[1]); er = edge_img(dr[2], dr[1])
    eh = 300
    ec = ec.resize((max(1, int(ec.width * eh / ec.height)), eh)); er = er.resize((max(1, int(er.width * eh / er.height)), eh))
    px = max(60 + ec.width + er.width, 700)
    page_w = max(sum(c[1].width for c in cols) + 40, px + 360, 1500)
    page = Image.new("RGB", (page_w, 90 + H + 40 + eh + 150), (22, 23, 26))
    d = ImageDraw.Draw(page)
    d.text((14, 8), f"{name}  -  concept adherence (W1-C concept_check, UNTESTED)", font=font(24, True), fill=(245, 240, 228))
    f, s_ = r["flags"], r["silhouette"]
    sz = f"SIZE x{r['size']['linear_ratio']} (locked IoU {r['size']['locked_iou']})  |  " if r.get("size") else "size n/a  |  "
    d.text((14, 42), sz + f"shape IoU {s_['iou']}  Haus95 {s_['hausdorff95_pct']}%  area x{s_['area_ratio']}   |   palette EMD {r['palette']['emd']}  off-concept {r['palette']['off_concept_share']}  dropped {r['palette']['dropped_share']}   |   edge density x{r['detail']['ratio']['edge_density']}   |   reg: {r['registration']['mode']}",
           font=font(16), fill=(220, 205, 160))
    x = 10
    for t, im in cols:
        d.text((x, 66), t, font=font(15, True), fill=(230, 226, 214)); page.paste(im, (x, 90)); x += im.width + 10
    y = 90 + H + 12
    d.text((10, y), "Detail edges (|grad L|>6): concept | render", font=font(15, True), fill=(230, 226, 214))
    page.paste(ec, (10, y + 24)); page.paste(er, (20 + ec.width, y + 24))
    d.text((px, y), "Palette (k=8, weighted)", font=font(15, True), fill=(230, 226, 214))
    d.text((px, y + 26), "concept", font=font(14), fill=(200, 200, 200)); page.paste(swatches(r["palette"]["concept_palette"]), (px, y + 46))
    d.text((px, y + 86), "render", font=font(14), fill=(200, 200, 200)); page.paste(swatches(r["palette"]["render_palette"]), (px, y + 106))
    if r["palette"]["off_concept_colours"]:
        d.text((px, y + 146), "off-concept newcomers", font=font(14), fill=(255, 170, 150))
        page.paste(swatches([dict(rgb=o["rgb"], w=o["share"] / max(sum(q["share"] for q in r["palette"]["off_concept_colours"]), 1e-6)) for o in r["palette"]["off_concept_colours"]], 300, 24), (px, y + 166))
    if r["palette"]["dropped_colours"]:
        d.text((px, y + 198), "concept colours dropped", font=font(14), fill=(150, 220, 255))
        page.paste(swatches([dict(rgb=o["rgb"], w=o["share"] / max(sum(q["share"] for q in r["palette"]["dropped_colours"]), 1e-6)) for o in r["palette"]["dropped_colours"]], 300, 24), (px, y + 218))
    yy = y + 24 + eh + 10
    fl = "   ".join(f"{k}: {v}" for k, v in f.items())
    d.text((14, yy), "Flags (provisional): " + fl, font=font(15), fill=(240, 200, 120))
    blob = "; ".join(f"{b['kind']} {b['region']} {100 * b['share_of_concept']:.0f}%" for b in s_["blobs"][:5])
    d.text((14, yy + 26), "Largest drift blobs: " + (blob or "none"), font=font(15), fill=(220, 220, 220))
    page.save(path)


# ------------------------------------------------------------------ main entry points
def masks_for(concept, render, plate=None, register="similarity", concept_plate=None, allow_shift=0, concept_mask_tol=None):
    rgb_r = render
    mr = clean(diff_mask(render, plate), 0.0005, 1) if plate is not None else flat_mask(render, grabcut=False)
    reg = dict(mode=register)
    if register == "plate":
        cp = concept_plate if concept_plate is not None else plate
        M, n_in, resid = register_to_plate(concept, cp)
        cw = warp(concept, M, cp.shape)
        valid = warp(np.full(concept.shape[:2], 255, np.uint8), M, cp.shape, True) > 0
        mc = diff_mask(cw, cp, lab_tol=concept_mask_tol or 14.0) & valid
        mc = clean(mc, 0.002, 3)                    # no hole filling: openings (arches, wing gaps) are shape
        dx = dy = 0
        if allow_shift:
            _, dx, dy = shift_fit(mc, mr, allow_shift)
            mc = np.roll(np.roll(mc, dy, 0), dx, 1); cw = np.roll(np.roll(cw, dy, 0), dx, 1)
        sx, sy = math.hypot(*M[:, 0]), math.hypot(*M[:, 1])
        reg.update(matrix=M.tolist(), inliers=n_in, median_residual_px=round(resid, 2), shift=[int(dx), int(dy)],
                   note=f"camera locked by {n_in} SIFT inliers on the shared plate (residual {resid:.2f}px, scale {sx:.3f}x{sy:.3f}); shift {dx},{dy}px; SIZE DRIFT IS MEASURED")
        Mc = M.copy(); Mc[:, 2] += [dx, dy]
    else:
        mc0 = flat_mask(concept)
        M, v = similarity_fit(mc0, mr)
        cw = warp(concept, M, render.shape)
        mc = warp(mc0.astype(np.uint8), M, render.shape, True).astype(bool)
        reg.update(matrix=M.tolist(), note=f"camera unknown: concept fitted to the render by scale {M[0, 0]:.3f} + shift; size drift NOT measured")
        Mc = M
    return cw, mc, rgb_r, mr, reg, Mc


def check(concept, render, plate=None, register="similarity", concept_plate=None, allow_shift=0, landmarks=None,
          concept_mask_tol=None, mc_override=None):
    cw, mc, rgb_r, mr, reg, Mc = masks_for(concept, render, plate, register, concept_plate, allow_shift, concept_mask_tol)
    if mc_override is not None:
        mc = mc_override
    size = None
    mc_shape, Mc_shape = mc, Mc
    if register == "plate":
        # SIZE vs SHAPE: the locked frame measures both together; a scale-free fit isolates shape.
        locked = silhouette(mc, mr)
        s_area = math.sqrt(mr.sum() / max(mc.sum(), 1))
        if abs(math.log(s_area)) < math.log(1.2):
            M2 = np.float32([[1, 0, 0], [0, 1, 0]])          # same size: keep the locked frame (pose drift stays visible)
        else:                                               # size differs: fit shape within +-15% of the area scale
            M2, _ = similarity_fit(mc, mr, (0.85 * s_area, 1.15 * s_area))
        mc_shape = warp(mc.astype(np.uint8), M2, mr.shape, True).astype(bool)
        Mc_shape = np.vstack([M2, [0, 0, 1]]) @ np.vstack([Mc, [0, 0, 1]])
        Mc_shape = Mc_shape[:2]
        cw = warp(cw, M2, mr.shape)
        size = dict(linear_ratio=round(float(M2[0, 0]) if M2[0, 0] != 1 else s_area, 3), shape_fit="locked frame" if M2[0, 0] == 1 else "scale-free", area_ratio=locked["area_ratio"], locked_iou=locked["iou"],
                    locked_hausdorff95_pct=locked["hausdorff95_pct"],
                    note="render size / concept size at the concept's own camera (1.0 = same size)")
    r = dict(registration=reg, size=size, silhouette=silhouette(mc_shape, mr), proportion=proportion(mc_shape, mr, landmarks, Mc_shape),
             palette=palette(cw, mc_shape, rgb_r, mr))
    r["detail"], dc, dr = detail(cw, mc_shape, rgb_r, mr)
    r["accent"] = accent(cw, mc_shape, rgb_r, mr)
    r["flags"] = flags(r)
    if size:
        r["flags"]["size"] = "DRIFT" if abs(math.log(size["linear_ratio"])) > math.log(1.35) else (
            "LOOK" if abs(math.log(size["linear_ratio"])) > math.log(1.15) else "ok")
    return r, (cw, mc_shape, rgb_r, mr, dc, dr)


def fit_camera(concept, candidates, register="similarity", **kw):
    """candidates: [(label, render, plate)] -> (best label, best result, all IoUs). Picks max silhouette IoU."""
    scores = []
    for label, im, pl in candidates:
        cw, mc, rgb_r, mr, reg, Mc = masks_for(concept, im, pl, register, **kw)
        scores.append((iou(mc, mr), label))
    return max(scores)[1], scores


def run(concept_path, render_path, out, plate_path=None, register=None, concept_plate_path=None, name=None,
        landmarks=None, allow_shift=0):
    concept, render = load(concept_path), load(render_path)
    plate = load(plate_path) if plate_path else None
    cplate = load(concept_plate_path) if concept_plate_path else None
    register = register or ("plate" if (cplate is not None) else "similarity")
    r, (cw, mc, rgb_r, mr, dc, dr) = check(concept, render, plate, register, cplate, allow_shift, landmarks)
    name = name or Path(render_path).stem
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    diagnostic(out.with_suffix(".png"), name, cw, mc, rgb_r, mr, r, dc, dr)
    out.with_suffix(".json").write_text(json.dumps(dict(name=name, concept=str(concept_path), render=str(render_path),
                                                        plate=str(plate_path) if plate_path else None, **r), indent=1), encoding="utf-8")
    out.with_suffix(".md").write_text(words(r, name), encoding="utf-8")
    return r


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("concept"); ap.add_argument("render"); ap.add_argument("--out", required=True)
    ap.add_argument("--plate"); ap.add_argument("--concept-plate"); ap.add_argument("--register", choices=["plate", "similarity"])
    ap.add_argument("--name"); ap.add_argument("--landmarks"); ap.add_argument("--allow-shift", type=int, default=0)
    a = ap.parse_args()
    lm = json.loads(Path(a.landmarks).read_text()) if a.landmarks else None
    cp = a.concept_plate or (a.plate if a.register == "plate" else None)
    r = run(a.concept, a.render, a.out, a.plate, a.register, cp, a.name, lm, a.allow_shift)
    print(json.dumps(dict(flags=r["flags"], iou=r["silhouette"]["iou"], emd=r["palette"]["emd"],
                          off=r["palette"]["off_concept_share"], edge=r["detail"]["ratio"]["edge_density"])))


if __name__ == "__main__":
    main()
