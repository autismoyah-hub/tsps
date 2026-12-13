"""Forge v5.0 Concept-Fidelity Instruments & System-2 Visual Modeling Critic Packet Builder.

Eliminates blind coordinate-typing by grounding every 3D build directly in the owner-approved hero concept:
  1. `extract_concept_rs2_palette`: extracts the concept's actual dominant foreground colors and converts
     them into stepped, anti-crush RS2 16-bit HSL ramps (`H, S, L`) — preventing dusty-violet -> neon-magenta drift!
  2. `decompose_concept_parts`: crops named signature parts from the hero concept into `parts/` + `part_roster.json`
     so every geometry author verifies every signature landmark (e.g. barred lantern, scalloped wings, floor inlay).
  3. `make_matched_camera_overlay`: aligns foreground silhouettes side-by-side AND as a 50/50 cyan/amber overlay
     (`concept_vs_render_overlay.png`) for visual inspection by the cross-model critic and owner.
  4. `build_modeling_critic_packet`: generates a structured, grade-word-free critique packet forcing a cross-model
     VLM critic to output at most 3 concrete per-part Blender geometric/color edit directives per revision.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from .osrs_codec import hsl_pack, rs2_hsl_to_rgb


def _foreground_mask(rgb: np.ndarray, tol: float = 22.0) -> np.ndarray:
    """Detect non-background foreground pixels using corner median background estimate."""
    h, w, _ = rgb.shape
    pad = max(4, min(h, w) // 20)
    corners = np.concatenate([
        rgb[:pad, :pad].reshape(-1, 3),
        rgb[:pad, -pad:].reshape(-1, 3),
        rgb[-pad:, :pad].reshape(-1, 3),
        rgb[-pad:, -pad:].reshape(-1, 3),
    ], axis=0)
    bg = np.median(corners, axis=0)
    dist = np.linalg.norm(rgb.astype(np.float64) - bg[None, None, :], axis=2)
    return dist > tol


def _rgb_to_rs2_hsl(r: float, g: float, b: float) -> tuple[int, int, int]:
    """Convert sRGB [0..255] to nearest OSRS 16-bit HSL `(H 0..63, S 0..7, L 0..127)`."""
    rf, gf, bf = r / 255.0, g / 255.0, b / 255.0
    mx, mn = max(rf, gf, bf), min(rf, gf, bf)
    l_f = 0.5 * (mx + mn)
    d = mx - mn
    if d < 1e-6:
        h_f, s_f = 0.0, 0.0
    else:
        s_f = d / (1.0 - abs(2.0 * l_f - 1.0)) if (1.0 - abs(2.0 * l_f - 1.0)) > 1e-6 else 0.0
        if mx == rf:
            h_f = ((gf - bf) / d) % 6.0
        elif mx == gf:
            h_f = ((bf - rf) / d) + 2.0
        else:
            h_f = ((rf - gf) / d) + 4.0
        h_f /= 6.0
    H = int(round(h_f * 63.0)) % 64
    S = max(0, min(7, int(round(s_f * 7.0))))
    L = max(14, min(120, int(round(l_f * 127.0))))
    return H, S, L


def extract_concept_rs2_palette(
    concept_png: str | Path,
    out_json: str | Path | None = None,
    *,
    n_families: int = 5,
    min_lightness: int = 20,
    max_saturation: int = 6,
) -> dict[str, Any]:
    """Cluster foreground concept pixels into stepped anti-crush RS2 16-bit HSL ramps."""
    cp = Path(concept_png)
    if not cp.is_file():
        return {"ok": False, "error": f"Missing concept PNG: {cp}"}
    im = Image.open(cp).convert("RGB")
    im.thumbnail((256, 256), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float64)
    mask = _foreground_mask(arr)
    fg = arr[mask]
    if len(fg) < 64:
        fg = arr.reshape(-1, 3)

    # Deterministic k-means++ style clustering in RGB
    rng = np.random.default_rng(42)
    k = max(2, min(int(n_families), len(fg)))
    idx0 = int(np.argmax(np.linalg.norm(fg - fg.mean(axis=0), axis=1)))
    centers = [fg[idx0].copy()]
    for _ in range(1, k):
        d2 = np.min([np.sum((fg - c) ** 2, axis=1) for c in centers], axis=0)
        centers.append(fg[int(np.argmax(d2))].copy())
    C = np.stack(centers, axis=0)
    for _ in range(18):
        dists = np.sum((fg[:, None, :] - C[None, :, :]) ** 2, axis=2)
        labels = np.argmin(dists, axis=1)
        for ci in range(k):
            pts = fg[labels == ci]
            if len(pts) > 0:
                C[ci] = pts.mean(axis=0)
    dists = np.sum((fg[:, None, :] - C[None, :, :]) ** 2, axis=2)
    labels = np.argmin(dists, axis=1)

    families: list[dict[str, Any]] = []
    order = sorted(range(k), key=lambda ci: -int(np.sum(labels == ci)))
    for rank, ci in enumerate(order, start=1):
        share = float(np.mean(labels == ci))
        r, g, b = [float(x) for x in C[ci]]
        H, S, L = _rgb_to_rs2_hsl(r, g, b)
        S_clamped = min(S, int(max_saturation))
        L_mid = max(int(min_lightness) + 8, min(104, L))
        # Build 4-step OSRS Gouraud ramp: shadow, base, mid-hi, highlight (guaranteed Delta-L >= 10!)
        ramp_L = [
            max(int(min_lightness), L_mid - 16),
            max(int(min_lightness) + 4, L_mid - 6),
            min(112, L_mid + 6),
            min(120, L_mid + 18),
        ]
        ramp = [
            {
                "H": H,
                "S": S_clamped,
                "L": lv,
                "packed": hsl_pack(H, S_clamped, lv),
                "rgb": list(rs2_hsl_to_rgb(hsl_pack(H, S_clamped, lv))),
            }
            for lv in ramp_L
        ]
        families.append({
            "family_index": rank,
            "share": round(share, 4),
            "source_rgb": [int(round(r)), int(round(g)), int(round(b))],
            "source_hex": f"#{int(round(r)):02x}{int(round(g)):02x}{int(round(b)):02x}",
            "rs2_base_hsl": [H, S_clamped, L_mid],
            "ramp_4step": ramp,
        })

    out = {"ok": True, "concept_png": str(cp), "families": families}
    if out_json:
        op = Path(out_json)
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


def decompose_concept_parts(
    concept_png: str | Path,
    part_specs: list[dict[str, Any]],
    out_dir: str | Path,
) -> dict[str, Any]:
    """Crop named signature parts (`bbox_norm: [x0, y0, x1, y1]`) from the approved hero concept into `parts/`.

    Each entry in `part_specs` has: `name`, `role` (e.g. 'focal_head', 'wing_fin', 'grip'), `bbox_norm`,
    and `must_match_notes`.
    """
    cp = Path(concept_png)
    if not cp.is_file():
        return {"ok": False, "error": f"Missing concept PNG: {cp}"}
    im = Image.open(cp).convert("RGB")
    w, h = im.size
    od = Path(out_dir)
    pdir = od / "parts"
    pdir.mkdir(parents=True, exist_ok=True)

    annotated = im.copy()
    draw = ImageDraw.Draw(annotated)
    palette_cols = [(255, 200, 70), (90, 220, 255), (255, 110, 140), (130, 240, 150), (210, 150, 255)]
    roster: list[dict[str, Any]] = []

    for idx, sp in enumerate(part_specs):
        name = str(sp.get("name", f"part_{idx + 1}"))
        x0, y0, x1, y1 = sp.get("bbox_norm", [0.0, 0.0, 1.0, 1.0])
        px0, py0 = max(0, int(round(x0 * w))), max(0, int(round(y0 * h)))
        px1, py1 = min(w, max(px0 + 4, int(round(x1 * w)))), min(h, max(py0 + 4, int(round(y1 * h))))
        crop = im.crop((px0, py0, px1, py1))
        slug = "".join(c if c.isalnum() else "_" for c in name.lower()).strip("_") or f"part_{idx+1}"
        crop_p = pdir / f"{idx+1:02d}_{slug}.png"
        crop.save(crop_p)
        col = palette_cols[idx % len(palette_cols)]
        draw.rectangle([px0, py0, px1, py1], outline=col, width=3)
        draw.text((px0 + 6, max(2, py0 + 4)), f"{idx+1}. {name}", fill=col)
        roster.append({
            "index": idx + 1,
            "name": name,
            "role": sp.get("role", "signature_part"),
            "bbox_norm": [x0, y0, x1, y1],
            "crop_png": str(crop_p),
            "must_match_notes": sp.get("must_match_notes", ""),
        })

    ann_p = od / "concept_part_map.png"
    annotated.save(ann_p)
    roster_p = od / "part_roster.json"
    out = {
        "ok": True,
        "concept_png": str(cp),
        "annotated_map_png": str(ann_p),
        "part_count": len(roster),
        "parts": roster,
    }
    roster_p.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


def make_matched_camera_overlay(
    concept_png: str | Path,
    render_png: str | Path,
    out_png: str | Path,
    *,
    cell: int = 384,
    regions: dict[str, list[float]] | None = None,
) -> dict[str, Any]:
    """Create a 3-panel matched-bounding-box overlay `[Concept | 50/50 Silhouette Overlay | Model Render]`.

    For human and cross-model visual critic inspection (NOT an automated pass/fail gate!).
    """
    cp, rp = Path(concept_png), Path(render_png)
    if not cp.is_file() or not rp.is_file():
        return {"ok": False, "error": f"Missing image: concept={cp.is_file()}, render={rp.is_file()}"}

    if not 64 <= cell <= 2048:
        return {"ok": False, "error": "cell must be between 64 and 2048"}
    if regions is not None and not isinstance(regions, dict):
        return {"ok": False, "error": "regions must map names to normalized boxes"}

    def _fit_fg(path: Path) -> tuple[Image.Image, np.ndarray]:
        # Carry the original mask through the transform. Re-segmenting the
        # padded composite turns a contrasting source background into a box.
        with Image.open(path) as src:
            rgba = src.convert("RGBA")
        im = rgba.convert("RGB")
        alpha = np.asarray(rgba.getchannel("A"))
        m = alpha >= 128 if alpha.min() < 128 else _foreground_mask(np.asarray(im), tol=14.0)
        mask = Image.fromarray(m.astype(np.uint8) * 255)
        box = mask.getbbox()
        if box is None:
            raise ValueError(f"No foreground detected in {path.name}")
        im, mask = im.crop(box), mask.crop(box)
        scale = (cell - 24) / max(im.size)
        size = tuple(max(1, round(n * scale)) for n in im.size)
        xy = tuple((cell - n) // 2 for n in size)
        bg = Image.new("RGB", (cell, cell), (48, 54, 62))
        fit = Image.new("L", bg.size)
        mask = mask.resize(size, Image.Resampling.NEAREST)
        fit.paste(mask, xy)
        bg.paste(im.resize(size, Image.Resampling.LANCZOS), xy, mask)
        return bg, np.asarray(fit) > 0

    try:
        c_im, c_m = _fit_fg(cp)
        r_im, r_m = _fit_fg(rp)
    except (OSError, ValueError) as exc:
        return {"ok": False, "error": str(exc)}

    details = {}
    for label, rect in (regions or {}).items():
        if (not isinstance(rect, list) or len(rect) != 4
                or not all(type(v) in (int, float) and 0 <= v <= 1 for v in rect)):
            return {"ok": False, "error": f"Invalid normalized box for {label}"}
        x0, y0, x1, y1 = [round(v * cell) for v in rect]
        if x1 <= x0 or y1 <= y0:
            return {"ok": False, "error": f"Empty region for {label}"}
        a, b = c_m[y0:y1, x0:x1], r_m[y0:y1, x0:x1]
        details[label] = {
            "box": rect, "pixels": int(a.size),
            "concept_px": int(a.sum()), "render_px": int(b.sum()),
            "missing_px": int((a & ~b).sum()), "extra_px": int((b & ~a).sum()),
        }

    # Diagnostic silhouette overlap (for critic eyes only!)
    inter = int(np.sum(c_m & r_m))
    union = int(np.sum(c_m | r_m))
    iou = inter / max(union, 1)

    # 50/50 overlay + amber=concept-only / cyan=render-only / white=overlap
    c_arr = np.asarray(c_im, dtype=np.float64)
    r_arr = np.asarray(r_im, dtype=np.float64)
    ov = 0.5 * c_arr + 0.5 * r_arr
    # Tint mismatches subtly so missing wings/lanterns pop immediately
    only_c = c_m & (~r_m)
    only_r = r_m & (~c_m)
    ov[only_c] = ov[only_c] * 0.55 + np.array([255.0, 175.0, 40.0]) * 0.45
    ov[only_r] = ov[only_r] * 0.55 + np.array([50.0, 215.0, 255.0]) * 0.45
    ov_im = Image.fromarray(np.clip(ov, 0, 255).astype(np.uint8))

    sheet = Image.new("RGB", (cell * 3 + 24, cell + 34), (24, 28, 34))
    sheet.paste(c_im, (6, 28))
    sheet.paste(ov_im, (cell + 12, 28))
    sheet.paste(r_im, (cell * 2 + 18, 28))
    draw = ImageDraw.Draw(sheet)
    draw.text((12, 8), "1. Concept (fitted)", fill=(235, 220, 170))
    draw.text((cell + 18, 8), f"2. Amber missing / cyan extra   {iou:.2f}", fill=(235, 220, 170))
    draw.text((cell * 2 + 24, 8), "3. Model (fitted)", fill=(235, 220, 170))

    op = Path(out_png)
    op.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(op)
    return {
        "ok": True,
        "overlay_png": str(op),
        "regions": details,
        "diagnostic_silhouette_iou": round(float(iou), 4),
        "note": "Use isolated subjects at the same angle. Bounding boxes are fitted independently. Camera, absolute size, internal detail and colour are not verified.",
    }


def build_modeling_critic_packet(
    asset_name: str,
    domain_id: str,
    concept_png: str | Path,
    render_png: str | Path,
    *,
    overlay_png: str | Path | None = None,
    jagex_peer_png: str | Path | None = None,
    part_roster_json: str | Path | None = None,
    palette_json: str | Path | None = None,
) -> dict[str, Any]:
    """Assemble the strict System-2 Cross-Model Visual Modeling Critic brief (ZERO owner grade words!)."""
    prompt = (
        f"You are a Cross-Model Visual Modeling Critic inspecting '{asset_name}' ({domain_id}).\n"
        f"RULES:\n"
        f"1. NEVER assign owner grade words (do NOT write Strong, Acceptable, Weak, Reject, Close, or Usable).\n"
        f"2. Inspect ALL attached images: Concept, Fitted Overlay (Amber = concept mass missing from model; Cyan = extra unmotivated mass), Model Render, and Real Jagex Endgame Peer.\n"
        f"3. Output STRICT JSON with:\n"
        f"   - `part_presence`: list of {{part, present_in_render: bool, proportion_error: str}}\n"
        f"   - `worse_than_peer`: 2-4 plain sentences stating exactly what looks worse than the real Jagex peer.\n"
        f"   - `verification`: identify the view, visible symptom and a second view to protect. Check internal detail and colour separately from silhouette. Mark occluded parts unknown.\n"
        f"   - `top_3_blender_edits`: at most 3 surgical, actionable Blender geometry or RS2 HSL color edits referencing exact part names, dimensions, bevel widths, or hue/saturation/lightness targets.\n"
    )
    return {
        "schema": "forge_v5_modeling_critic_packet",
        "asset_name": asset_name,
        "domain_id": domain_id,
        "images": {
            "concept_png": str(concept_png),
            "render_png": str(render_png),
            "overlay_png": str(overlay_png) if overlay_png else None,
            "jagex_peer_png": str(jagex_peer_png) if jagex_peer_png else None,
        },
        "part_roster_json": str(part_roster_json) if part_roster_json else None,
        "palette_json": str(palette_json) if palette_json else None,
        "critic_prompt": prompt,
    }
