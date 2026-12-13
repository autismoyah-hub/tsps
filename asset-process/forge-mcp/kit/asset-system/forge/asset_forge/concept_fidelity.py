"""Pure-Python/NumPy/PIL Concept-to-Model Realization Metric (Tool #39).

Zero `scipy` dependency — works identically on a blank PC and on the workstation.
Compares an input OSRS concept image against a rendered OSRS model view across 4 objective
sub-metrics summed to a deterministic 0–100% Realization Score:
  1. Normalized Foreground Silhouette Match (35%): Mask IoU + Chamfer boundary similarity + aspect agreement.
  2. CIELAB Dominant Palette & High-Chroma Accent Hue Match (30%): Lab histogram cosine + accent hue preservation.
  3. 4-Band Vertical Color-Zone Layout Match (20%): Top / Upper-Mid / Lower-Mid / Base mean Lab agreement.
  4. Multi-Scale Sobel Edge-Gradient Structural Cosine (15%): Structural edge orientation correlation inside silhouette.

Explicit per-domain scopes:
  - Standard 3D builds (D1-D7, D9): concept PNG vs realized front34 render (checks both orientations if mirrored).
  - Domain 8A icons: each of the 8 individual concept cells paired with its own 3D-rendered native 36x32 icon.
  - Domain 8B deterministic HUD widget (no concept): explicitly returns `status="inapplicable"` (excluded from means/correlations).
  - Domain 10 showcase reels: evaluates preselected non-intro decoded frames (25%, 50%, 75% of turntable/anim segment)
    and aggregates by median (with min/max reported).
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from .osrs_codec import hex_to_rgb_float

WEIGHTS = {
    "silhouette": 0.35,
    "palette": 0.30,
    "color_zones": 0.20,
    "structure": 0.15,
}


def _rgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """Exact sRGB [0..1] (..., 3) -> CIELAB (..., 3) in pure NumPy."""
    c = np.clip(rgb.astype(np.float64), 0.0, 1.0)
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    x = lin[..., 0] * 0.4124564 + lin[..., 1] * 0.3575761 + lin[..., 2] * 0.1804375
    y = lin[..., 0] * 0.2126729 + lin[..., 1] * 0.7151522 + lin[..., 2] * 0.0721750
    z = lin[..., 0] * 0.0193339 + lin[..., 1] * 0.1191920 + lin[..., 2] * 0.9503041
    xr, yr, zr = x / 0.95047, y / 1.00000, z / 1.08883
    eps = 0.008856
    kappa = 903.3
    fx = np.where(xr > eps, np.cbrt(np.maximum(xr, 0.0)), (kappa * xr + 16.0) / 116.0)
    fy = np.where(yr > eps, np.cbrt(np.maximum(yr, 0.0)), (kappa * yr + 16.0) / 116.0)
    fz = np.where(zr > eps, np.cbrt(np.maximum(zr, 0.0)), (kappa * zr + 16.0) / 116.0)
    L = 116.0 * fy - 16.0
    a = 500.0 * (fx - fy)
    b = 200.0 * (fy - fz)
    return np.stack([L, a, b], axis=-1)


def _segment_foreground(img: Image.Image, size: int = 128) -> tuple[np.ndarray, np.ndarray, float, float]:
    """Return normalized (rgb_crop[size,size,3], mask[size,size], aspect_ratio, fg_coverage_pct)."""
    rgba = img.convert("RGBA")
    arr = np.asarray(rgba, dtype=np.uint8)
    h, w = arr.shape[:2]
    alpha = arr[:, :, 3]
    rgb = arr[:, :, :3].astype(np.float64) / 255.0

    # If meaningful transparency exists, use alpha directly
    if int((alpha < 240).sum()) > int(0.05 * h * w):
        fg = alpha >= 32
    else:
        # Border corner median CIELAB floodfill (handles dark charcoal #302B25, #1C1E22, #FFFFFF, and mild JPEG noise)
        lab = _rgb_to_lab(rgb)
        border = np.concatenate(
            [
                lab[0, :, :],
                lab[-1, :, :],
                lab[:, 0, :],
                lab[:, -1, :],
            ],
            axis=0,
        )
        bg_med = np.median(border, axis=0)
        dist = np.linalg.norm(lab - bg_med[None, None, :], axis=-1)
        # Adaptive threshold based on border spread
        b_spread = float(np.percentile(np.linalg.norm(border - bg_med[None, :], axis=-1), 90))
        thr = max(7.5, min(22.0, b_spread * 2.2 + 6.5))
        bg_cand = dist <= thr

        # BFS floodfill from image edges strictly through bg_cand so interior dark/white zones stay foreground!
        bg = np.zeros((h, w), dtype=bool)
        q_r: list[int] = []
        q_c: list[int] = []
        for x in range(w):
            if bg_cand[0, x]:
                bg[0, x] = True
                q_r.append(0)
                q_c.append(x)
            if bg_cand[h - 1, x]:
                bg[h - 1, x] = True
                q_r.append(h - 1)
                q_c.append(x)
        for y in range(1, h - 1):
            if bg_cand[y, 0]:
                bg[y, 0] = True
                q_r.append(y)
                q_c.append(0)
            if bg_cand[y, w - 1]:
                bg[y, w - 1] = True
                q_r.append(y)
                q_c.append(w - 1)
        head = 0
        while head < len(q_r):
            r, c = q_r[head], q_c[head]
            head += 1
            for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                if 0 <= nr < h and 0 <= nc < w and not bg[nr, nc] and bg_cand[nr, nc]:
                    bg[nr, nc] = True
                    q_r.append(nr)
                    q_c.append(nc)
        fg = ~bg

    fg_cov = float(fg.mean() * 100.0)
    ys, xs = np.nonzero(fg)
    if len(ys) < 12:
        # Fallback to full frame
        fg = np.ones((h, w), dtype=bool)
        ys, xs = np.nonzero(fg)
        fg_cov = 100.0

    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    bw = max(1, x1 - x0)
    bh = max(1, y1 - y0)
    aspect = float(bw) / float(bh)

    # Tight square-padded crop (matched 8% margin) -> resized cleanly to size x size
    pad = int(round(max(bw, bh) * 0.08))
    side = max(bw, bh) + 2 * pad
    canvas_rgb = np.zeros((side, side, 3), dtype=np.uint8)
    canvas_m = np.zeros((side, side), dtype=np.uint8)
    ox = (side - bw) // 2
    oy = (side - bh) // 2
    canvas_rgb[oy : oy + bh, ox : ox + bw] = arr[y0:y1, x0:x1, :3]
    canvas_m[oy : oy + bh, ox : ox + bw] = (fg[y0:y1, x0:x1].astype(np.uint8) * 255)

    res_rgb = np.asarray(
        Image.fromarray(canvas_rgb, "RGB").resize((size, size), Image.Resampling.BILINEAR),
        dtype=np.float64,
    ) / 255.0
    res_m = (
        np.asarray(
            Image.fromarray(canvas_m, "L").resize((size, size), Image.Resampling.NEAREST),
            dtype=np.uint8,
        )
        >= 128
    )
    return res_rgb, res_m, aspect, fg_cov


def _chamfer_similarity(m1: np.ndarray, m2: np.ndarray) -> float:
    """Pure-NumPy symmetric boundary Chamfer similarity in [0..1]."""
    def _edges(m: np.ndarray) -> np.ndarray:
        p = np.pad(m, 1, mode="constant", constant_values=False)
        eroded = p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
        return m & (~eroded)

    e1 = np.argwhere(_edges(m1))
    e2 = np.argwhere(_edges(m2))
    if len(e1) == 0 or len(e2) == 0:
        return 0.0
    # Subsample deterministically to <= 240 boundary points for O(ms) pure-NumPy speed
    if len(e1) > 240:
        e1 = e1[np.linspace(0, len(e1) - 1, 240, dtype=int)]
    if len(e2) > 240:
        e2 = e2[np.linspace(0, len(e2) - 1, 240, dtype=int)]
    diff = e1[:, None, :].astype(np.float64) - e2[None, :, :].astype(np.float64)
    dmat = np.sqrt((diff * diff).sum(axis=-1))
    mean_d = 0.5 * (float(dmat.min(axis=1).mean()) + float(dmat.min(axis=0).mean()))
    diag = math.hypot(m1.shape[0], m1.shape[1])
    # 0 px -> 1.0, >= 16% of diag -> 0.0
    return float(max(0.0, 1.0 - mean_d / (0.16 * diag)))


def _lab_histogram(lab: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """3D quantized CIELAB histogram (6 L x 6 a x 6 b = 216 bins), L2-normalized."""
    pts = lab[mask]
    if len(pts) == 0:
        return np.zeros(216, dtype=np.float64)
    li = np.clip((pts[:, 0] / 100.0 * 6.0).astype(np.int32), 0, 5)
    ai = np.clip(((pts[:, 1] + 90.0) / 180.0 * 6.0).astype(np.int32), 0, 5)
    bi = np.clip(((pts[:, 2] + 90.0) / 180.0 * 6.0).astype(np.int32), 0, 5)
    idx = li * 36 + ai * 6 + bi
    hist = np.bincount(idx, minlength=216).astype(np.float64)
    # Mild 1-bin box smoothing across adjacent bins for perceptual robustness
    h3 = hist.reshape(6, 6, 6)
    sm = h3.copy()
    for axis in (0, 1, 2):
        sm = 0.6 * sm + 0.2 * np.roll(sm, 1, axis=axis) + 0.2 * np.roll(sm, -1, axis=axis)
    vec = sm.ravel()
    n = float(np.linalg.norm(vec))
    return vec / max(n, 1e-12)


def _accent_hue_similarity(lab1: np.ndarray, m1: np.ndarray, lab2: np.ndarray, m2: np.ndarray) -> float:
    """Compare high-chroma accent hue angle distribution (CIELAB C* > 22) in [0..1]."""
    def _hue_hist(lab: np.ndarray, m: np.ndarray) -> tuple[np.ndarray, float]:
        pts = lab[m]
        if len(pts) == 0:
            return np.zeros(12, dtype=np.float64), 0.0
        C = np.hypot(pts[:, 1], pts[:, 2])
        hi = pts[C >= 20.0]
        if len(hi) < 8:
            return np.zeros(12, dtype=np.float64), 0.0
        ang = (np.degrees(np.arctan2(hi[:, 2], hi[:, 1])) + 360.0) % 360.0
        bins = np.clip((ang / 30.0).astype(np.int32), 0, 11)
        w = np.hypot(hi[:, 1], hi[:, 2])
        h = np.bincount(bins, weights=w, minlength=12).astype(np.float64)
        # Circular smoothing across neighbor hue wedges
        h = 0.6 * h + 0.2 * np.roll(h, 1) + 0.2 * np.roll(h, -1)
        n = float(np.linalg.norm(h))
        return h / max(n, 1e-12), float(len(hi) / max(len(pts), 1))

    h1, s1 = _hue_hist(lab1, m1)
    h2, s2 = _hue_hist(lab2, m2)
    if s1 < 0.01 and s2 < 0.01:
        return 1.0
    if s1 < 0.01 or s2 < 0.01:
        return 0.35
    return float(np.clip(np.dot(h1, h2), 0.0, 1.0))


def _vertical_band_match(lab1: np.ndarray, m1: np.ndarray, lab2: np.ndarray, m2: np.ndarray) -> float:
    """Compare mean CIELAB color across 4 vertical anatomical/structural bands (top -> base)."""
    h = m1.shape[0]
    band_edges = np.linspace(0, h, 5, dtype=int)
    scores: list[float] = []
    for i in range(4):
        r0, r1 = int(band_edges[i]), int(band_edges[i + 1])
        b1, b2 = m1[r0:r1, :], m2[r0:r1, :]
        if b1.any() and b2.any():
            mu1 = lab1[r0:r1, :][b1].mean(axis=0)
            mu2 = lab2[r0:r1, :][b2].mean(axis=0)
            # Delta-E in CIELAB: 0 -> 1.0, >= 60 -> 0.0
            de = float(np.linalg.norm(mu1 - mu2))
            scores.append(max(0.0, 1.0 - de / 60.0))
        elif not b1.any() and not b2.any():
            scores.append(1.0)
        else:
            scores.append(0.0)
    return float(np.mean(scores)) if scores else 0.0


def _sobel_structure_cosine(rgb1: np.ndarray, m1: np.ndarray, rgb2: np.ndarray, m2: np.ndarray) -> float:
    """Multi-scale Sobel edge-gradient structural cosine inside union silhouette."""
    def _grad_vec(rgb: np.ndarray, m: np.ndarray) -> np.ndarray:
        gray = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
        gray = np.where(m, gray, 0.0)
        # 2 scales: full (128) and half (64)
        feats: list[np.ndarray] = []
        for arr in (gray, gray[::2, ::2]):
            p = np.pad(arr, 1, mode="edge")
            gx = (p[:-2, 2:] + 2 * p[1:-1, 2:] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[1:-1, :-2] + p[2:, :-2])
            gy = (p[2:, :-2] + 2 * p[2:, 1:-1] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[:-2, 1:-1] + p[:-2, 2:])
            mag = np.hypot(gx, gy)
            # Pool into 8x8 spatial orientation cells (magnitude + abs(gx) + abs(gy))
            sh, sw = arr.shape
            bh, bw = max(1, sh // 8), max(1, sw // 8)
            for rr in range(8):
                for cc in range(8):
                    sl = (slice(rr * bh, (rr + 1) * bh), slice(cc * bw, (cc + 1) * bw))
                    feats.append(
                        np.array(
                            [float(mag[sl].mean()), float(np.abs(gx[sl]).mean()), float(np.abs(gy[sl]).mean())],
                            dtype=np.float64,
                        )
                    )
        v = np.concatenate(feats)
        return v / max(float(np.linalg.norm(v)), 1e-12)

    v1 = _grad_vec(rgb1, m1)
    v2 = _grad_vec(rgb2, m2)
    return float(np.clip(np.dot(v1, v2), 0.0, 1.0))


def _score_pair_arrays(
    rgb_c: np.ndarray,
    m_c: np.ndarray,
    asp_c: float,
    rgb_r: np.ndarray,
    m_r: np.ndarray,
    asp_r: float,
) -> dict[str, float]:
    inter = int((m_c & m_r).sum())
    union = max(1, int((m_c | m_r).sum()))
    iou = float(inter) / float(union)
    chamfer = _chamfer_similarity(m_c, m_r)
    asp_sim = min(asp_c, asp_r) / max(asp_c, asp_r, 1e-6)
    sil_score = 0.50 * iou + 0.30 * chamfer + 0.20 * asp_sim

    lab_c = _rgb_to_lab(rgb_c)
    lab_r = _rgb_to_lab(rgb_r)
    hist_sim = float(np.clip(np.dot(_lab_histogram(lab_c, m_c), _lab_histogram(lab_r, m_r)), 0.0, 1.0))
    acc_sim = _accent_hue_similarity(lab_c, m_c, lab_r, m_r)
    pal_score = 0.65 * hist_sim + 0.35 * acc_sim

    zone_score = _vertical_band_match(lab_c, m_c, lab_r, m_r)
    struct_score = _sobel_structure_cosine(rgb_c, m_c, rgb_r, m_r)

    total = (
        WEIGHTS["silhouette"] * sil_score
        + WEIGHTS["palette"] * pal_score
        + WEIGHTS["color_zones"] * zone_score
        + WEIGHTS["structure"] * struct_score
    )
    return {
        "realization_score_pct": round(100.0 * total, 2),
        "silhouette_pct": round(100.0 * sil_score, 2),
        "silhouette_iou": round(iou, 4),
        "silhouette_chamfer": round(chamfer, 4),
        "aspect_similarity": round(asp_sim, 4),
        "palette_pct": round(100.0 * pal_score, 2),
        "palette_lab_hist": round(hist_sim, 4),
        "accent_hue_sim": round(acc_sim, 4),
        "color_zones_pct": round(100.0 * zone_score, 2),
        "structure_pct": round(100.0 * struct_score, 2),
    }


def _dominant_swatches(rgb: np.ndarray, mask: np.ndarray, k: int = 5) -> list[tuple[int, int, int]]:
    pts = rgb[mask]
    if len(pts) < k:
        return [(120, 120, 120)] * k
    step = max(1, len(pts) // 800)
    sub = pts[::step]
    # Deterministic farthest-point seeding + 8 K-means steps
    luma = 0.299 * sub[:, 0] + 0.587 * sub[:, 1] + 0.114 * sub[:, 2]
    idx = [int(np.argmin(luma))]
    for _ in range(1, k):
        d2 = np.min(((sub[:, None, :] - sub[idx][None, :, :]) ** 2).sum(axis=2), axis=1)
        idx.append(int(np.argmax(d2)))
    ctr = sub[idx].copy()
    for _ in range(8):
        d2 = ((sub[:, None, :] - ctr[None, :, :]) ** 2).sum(axis=2)
        lab = np.argmin(d2, axis=1)
        for ci in range(k):
            sel = lab == ci
            if np.any(sel):
                ctr[ci] = sub[sel].mean(axis=0)
    # Sort by population descending
    d2 = ((sub[:, None, :] - ctr[None, :, :]) ** 2).sum(axis=2)
    lab = np.argmin(d2, axis=1)
    order = sorted(range(k), key=lambda i: int((lab == i).sum()), reverse=True)
    return [tuple(int(round(np.clip(c, 0.0, 1.0) * 255)) for c in ctr[i]) for i in order]


def _render_alignment_strip(
    concept_img: Image.Image,
    render_img: Image.Image,
    m_c: np.ndarray,
    m_r: np.ndarray,
    rgb_c: np.ndarray,
    rgb_r: np.ndarray,
    scores: dict[str, Any],
    out_path: Path,
    title: str,
) -> None:
    cell = 280
    pad = 14
    hdr = 42
    ftr = 54
    w = cell * 3 + pad * 4
    h = hdr + cell + ftr + pad
    canvas = Image.new("RGB", (w, h), (18, 23, 30))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, w, hdr], fill=(24, 32, 43))
    draw.text(
        (pad, 12),
        f"{title}  |  Concept Realization: {scores['realization_score_pct']:.1f}%  "
        f"(Sil {scores['silhouette_pct']:.0f}% · Pal {scores['palette_pct']:.0f}% · Zones {scores['color_zones_pct']:.0f}% · Edge {scores['structure_pct']:.0f}%)",
        fill=(238, 224, 175),
    )

    def _fit(im: Image.Image) -> Image.Image:
        rgba = im.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, (32, 30, 27, 255))
        flat = Image.alpha_composite(bg, rgba).convert("RGB")
        flat.thumbnail((cell - 8, cell - 8), Image.Resampling.LANCZOS)
        box = Image.new("RGB", (cell, cell), (32, 30, 27))
        box.paste(flat, ((cell - flat.width) // 2, (cell - flat.height) // 2))
        return box

    # Overlap visualization: Green = intersection, Cyan = concept-only, Orange = render-only
    ov = np.full((m_c.shape[0], m_c.shape[1], 3), (24, 28, 34), dtype=np.uint8)
    ov[m_c & m_r] = (72, 214, 134)
    ov[m_c & (~m_r)] = (78, 174, 236)
    ov[(~m_c) & m_r] = (238, 136, 74)
    ov_im = Image.fromarray(ov, "RGB").resize((cell, cell), Image.Resampling.NEAREST)

    panels = [
        (_fit(concept_img), "Input OSRS Concept"),
        (_fit(render_img), f"Realized OSRS Render ({scores.get('orientation', 'direct')})"),
        (ov_im, "Silhouette Overlap (G=Match C=Concept O=Model)"),
    ]
    for i, (im_p, cap) in enumerate(panels):
        x = pad + i * (cell + pad)
        canvas.paste(im_p, (x, hdr))
        draw.rectangle([x, hdr, x + cell - 1, hdr + cell - 1], outline=(55, 72, 92))
        draw.text((x + 4, hdr + cell + 4), cap, fill=(195, 212, 230))

    # Dominant palette swatch comparison bar at bottom
    sw_c = _dominant_swatches(rgb_c, m_c, k=5)
    sw_r = _dominant_swatches(rgb_r, m_r, k=5)
    y_sw = hdr + cell + 24
    draw.text((pad, y_sw + 2), "Concept Palette:", fill=(160, 180, 200))
    for i, col in enumerate(sw_c):
        x0 = pad + 112 + i * 28
        draw.rectangle([x0, y_sw, x0 + 22, y_sw + 18], fill=col, outline=(90, 105, 120))
    x_mid = w // 2
    draw.text((x_mid, y_sw + 2), "Model Palette:", fill=(160, 180, 200))
    for i, col in enumerate(sw_r):
        x0 = x_mid + 100 + i * 28
        draw.rectangle([x0, y_sw, x0 + 22, y_sw + 18], fill=col, outline=(90, 105, 120))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)


def score_concept_realization(
    concept_png: str | Path | None,
    render_png: str | Path | None,
    *,
    out_strip_png: str | Path | None = None,
    title: str = "Concept vs Realization",
    allow_mirror: bool = True,
    inapplicable_reason: str | None = None,
    min_pass_pct: float | None = None,
    frame_renders: list[str | Path] | None = None,
    cell_pairs: list[tuple[str | Path, str | Path]] | None = None,
) -> dict[str, Any]:
    """Compute the deterministic 0–100% Concept-to-Model Realization score (pure NumPy + PIL)."""
    if inapplicable_reason:
        return {
            "ok": True,
            "status": "inapplicable",
            "applicable": False,
            "reason": inapplicable_reason,
            "realization_score_pct": None,
            "weights": WEIGHTS,
        }

    # Domain 8A multi-cell icon pack mode: 8 individual (concept_cell, native_36x32_icon) pairs
    if cell_pairs:
        per_cell: list[dict[str, Any]] = []
        for idx, (cp, rp) in enumerate(cell_pairs):
            res = score_concept_realization(cp, rp, allow_mirror=False, min_pass_pct=min_pass_pct)
            if not res.get("ok"):
                return {"ok": False, "error": f"Cell pair #{idx + 1} failed: {res.get('error')}", "pairs": per_cell}
            per_cell.append({"index": idx + 1, "concept": str(cp), "render": str(rp), **res})
        vals = [float(p["realization_score_pct"]) for p in per_cell]
        mean_pct = round(float(np.mean(vals)), 2) if vals else 0.0
        return {
            "ok": True if min_pass_pct is None else (mean_pct >= float(min_pass_pct)),
            "status": "scored",
            "applicable": True,
            "mode": "cell_pairs",
            "pair_count": len(per_cell),
            "realization_score_pct": mean_pct,
            "min_pct": round(min(vals), 2) if vals else 0.0,
            "max_pct": round(max(vals), 2) if vals else 0.0,
            "weights": WEIGHTS,
            "pairs": per_cell,
        }

    if not concept_png:
        return {"ok": False, "error": "concept_png is required unless inapplicable_reason is provided."}
    cp = Path(concept_png)
    if not cp.is_file():
        return {"ok": False, "error": f"Concept PNG not found: {cp}"}

    # Domain 10 reel mode: preselected non-intro decoded frames aggregated by median
    if frame_renders:
        per_frame: list[dict[str, Any]] = []
        for idx, fp in enumerate(frame_renders):
            res = score_concept_realization(cp, fp, allow_mirror=allow_mirror)
            if not res.get("ok"):
                return {"ok": False, "error": f"Frame #{idx + 1} failed: {res.get('error')}"}
            per_frame.append({"frame_index": idx, "render": str(fp), **res})
        vals = [float(p["realization_score_pct"]) for p in per_frame]
        med_pct = round(float(np.median(vals)), 2) if vals else 0.0
        best = max(per_frame, key=lambda x: float(x["realization_score_pct"]))
        if out_strip_png and best:
            score_concept_realization(cp, best["render"], out_strip_png=out_strip_png, title=title, allow_mirror=allow_mirror)
        return {
            "ok": True if min_pass_pct is None else (med_pct >= float(min_pass_pct)),
            "status": "scored",
            "applicable": True,
            "mode": "reel_non_intro_median",
            "frame_count": len(per_frame),
            "realization_score_pct": med_pct,
            "min_pct": round(min(vals), 2) if vals else 0.0,
            "max_pct": round(max(vals), 2) if vals else 0.0,
            "strip_png": str(out_strip_png) if out_strip_png else None,
            "weights": WEIGHTS,
            "frames": per_frame,
        }

    if not render_png:
        return {"ok": False, "error": "render_png is required."}
    rp = Path(render_png)
    if not rp.is_file():
        return {"ok": False, "error": f"Render PNG not found: {rp}"}

    c_img = Image.open(cp)
    r_img = Image.open(rp)
    rgb_c, m_c, asp_c, cov_c = _segment_foreground(c_img, size=128)
    rgb_r, m_r, asp_r, cov_r = _segment_foreground(r_img, size=128)

    direct = _score_pair_arrays(rgb_c, m_c, asp_c, rgb_r, m_r, asp_r)
    chosen = dict(direct)
    chosen["orientation"] = "direct"
    chosen_m_r, chosen_rgb_r = m_r, rgb_r

    if allow_mirror:
        mir = _score_pair_arrays(rgb_c, m_c, asp_c, rgb_r[:, ::-1, :], m_r[:, ::-1], asp_r)
        if mir["realization_score_pct"] > direct["realization_score_pct"] + 1.5:
            chosen = dict(mir)
            chosen["orientation"] = "mirrored_yaw"
            chosen_m_r, chosen_rgb_r = m_r[:, ::-1], rgb_r[:, ::-1, :]

    chosen["concept_fg_coverage_pct"] = round(cov_c, 2)
    chosen["render_fg_coverage_pct"] = round(cov_r, 2)
    chosen["weights"] = WEIGHTS

    strip_out = None
    if out_strip_png:
        sp = Path(out_strip_png)
        _render_alignment_strip(c_img, r_img, m_c, chosen_m_r, rgb_c, chosen_rgb_r, chosen, sp, title)
        strip_out = str(sp)

    passed = True if min_pass_pct is None else (chosen["realization_score_pct"] >= float(min_pass_pct))
    return {
        "ok": passed,
        "status": "scored",
        "applicable": True,
        "concept_png": str(cp),
        "render_png": str(rp),
        "strip_png": strip_out,
        "min_pass_pct": min_pass_pct,
        **chosen,
    }
