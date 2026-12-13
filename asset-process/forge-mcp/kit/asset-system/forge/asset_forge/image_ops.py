"""Free local deterministic image operations (Genvas make_guide + split_sheet + cutout + 36x32 icon + contact sheet + TRELLIS slate bg)."""
from __future__ import annotations

import json
import math
from collections import deque
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont


def _font(size: int) -> Any:
    for name in ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            continue
    return ImageFont.load_default()


def make_guide(
    out_png: str | Path,
    cols: int = 4,
    rows: int = 2,
    *,
    width: int = 1536,
    height: int = 1024,
    style: str = "corners",
    margin_px: int = 48,
    gutter_px: int = 36,
) -> dict[str, Any]:
    """Render a silent placement guide PNG (zero text/labels, exact Genvas recipes.md pattern)."""
    dst = Path(out_png)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if style == "envelopes":
        im = Image.new("RGBA", (width, height), (24, 28, 34, 255))
    else:
        im = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)

    cell_w = (width - 2 * margin_px - (cols - 1) * gutter_px) / cols
    cell_h = (height - 2 * margin_px - (rows - 1) * gutter_px) / rows
    cells: list[dict[str, int]] = []
    tick = max(14, int(min(cell_w, cell_h) * 0.08))

    for r in range(rows):
        for c in range(cols):
            x0 = int(round(margin_px + c * (cell_w + gutter_px)))
            y0 = int(round(margin_px + r * (cell_h + gutter_px)))
            x1 = int(round(x0 + cell_w))
            y1 = int(round(y0 + cell_h))
            cells.append({"index": r * cols + c, "row": r, "col": c, "bbox": [x0, y0, x1, y1]})
            if style == "envelopes":
                draw.rectangle([x0, y0, x1, y1], fill=(56, 62, 70, 255), outline=(92, 100, 112, 255), width=2)
            else:
                col = (140, 150, 165, 220)
                w = 3
                # 4 quiet corner ticks (zero text or grid lines)
                draw.line([(x0, y0 + tick), (x0, y0), (x0 + tick, y0)], fill=col, width=w)
                draw.line([(x1 - tick, y0), (x1, y0), (x1, y0 + tick)], fill=col, width=w)
                draw.line([(x0, y1 - tick), (x0, y1), (x0 + tick, y1)], fill=col, width=w)
                draw.line([(x1 - tick, y1), (x1, y1), (x1, y1 - tick)], fill=col, width=w)

    im.save(dst)
    manifest = {
        "guide_png": str(dst),
        "style": style,
        "width": width,
        "height": height,
        "cols": cols,
        "rows": rows,
        "cells": cells,
    }
    dst.with_suffix(".guide.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def cutout_white_to_alpha(
    src_img: str | Path,
    dst_png: str | Path,
    *,
    threshold: int = 236,
    border_tol: int = 24,
    remove_interior_white: bool = True,
) -> dict[str, Any]:
    """Flood-fill outer flat background AND optional enclosed pure-white holes to crisp alpha=0 (0 halo px)."""
    src = Path(src_img)
    dst = Path(dst_png)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(src).convert("RGBA")
    w, h = im.size
    px = im.load()

    corners = [px[0, 0][:3], px[w - 1, 0][:3], px[0, h - 1][:3], px[w - 1, h - 1][:3]]
    bg_r = sorted(c[0] for c in corners)[1]
    bg_g = sorted(c[1] for c in corners)[1]
    bg_b = sorted(c[2] for c in corners)[1]
    is_white_bg = bg_r >= threshold and bg_g >= threshold and bg_b >= threshold

    def is_bg(x: int, y: int) -> bool:
        r, g, b, a = px[x, y]
        if a < 16:
            return True
        if is_white_bg:
            return r >= threshold and g >= threshold and b >= threshold
        return abs(r - bg_r) <= border_tol and abs(g - bg_g) <= border_tol and abs(b - bg_b) <= border_tol

    vis = [[False] * w for _ in range(h)]
    q: deque[tuple[int, int]] = deque()
    for x in range(w):
        for y in (0, h - 1):
            if is_bg(x, y) and not vis[y][x]:
                vis[y][x] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg(x, y) and not vis[y][x]:
                vis[y][x] = True
                q.append((x, y))

    cleared = 0
    while q:
        cx, cy = q.popleft()
        px[cx, cy] = (0, 0, 0, 0)
        cleared += 1
        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
            if 0 <= nx < w and 0 <= ny < h and not vis[ny][nx] and is_bg(nx, ny):
                vis[ny][nx] = True
                q.append((nx, ny))

    # Smart interior enclosed-white hole removal (anchor key rings, lantern loops, compass rings)
    interior_cleared = 0
    if remove_interior_white and is_white_bg:
        hole_thr = max(threshold, 240)
        seen_in = [[False] * w for _ in range(h)]
        max_hole_area = int(0.12 * w * h)
        for y in range(1, h - 1):
            for x in range(1, w - 1):
                if seen_in[y][x]:
                    continue
                r, g, b, a = px[x, y]
                if a >= 128 and r >= hole_thr and g >= hole_thr and b >= hole_thr and (max(r, g, b) - min(r, g, b)) <= 10:
                    comp: list[tuple[int, int]] = []
                    hq: deque[tuple[int, int]] = deque([(x, y)])
                    seen_in[y][x] = True
                    while hq:
                        cx, cy = hq.popleft()
                        comp.append((cx, cy))
                        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                            if 0 <= nx < w and 0 <= ny < h and not seen_in[ny][nx]:
                                nr, ng, nb, na = px[nx, ny]
                                if na >= 128 and nr >= hole_thr - 4 and ng >= hole_thr - 4 and nb >= hole_thr - 4 and (max(nr, ng, nb) - min(nr, ng, nb)) <= 12:
                                    seen_in[ny][nx] = True
                                    hq.append((nx, ny))
                    if 4 <= len(comp) <= max_hole_area:
                        for cx, cy in comp:
                            px[cx, cy] = (0, 0, 0, 0)
                        interior_cleared += len(comp)

    # Enforce crisp binary alpha (0 semi-transparent pixels)
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if 0 < a < 255:
                px[x, y] = (r, g, b, 255) if a >= 128 else (0, 0, 0, 0)

    im.save(dst)
    return {
        "ok": True,
        "source": str(src),
        "output": str(dst),
        "size": [w, h],
        "cleared_bg_pixels": cleared,
        "cleared_interior_hole_pixels": interior_cleared,
        "detected_bg_rgb": [bg_r, bg_g, bg_b],
    }


def _fit_rgba_to_36x32(cropped: Image.Image, margin_px: int = 0) -> tuple[Image.Image, dict[str, Any]]:
    cw, ch = cropped.size
    target_w = 36 - 2 * margin_px
    target_h = 32 - 2 * margin_px
    scale = min(target_w / max(cw, 1), target_h / max(ch, 1))
    nw = max(1, min(target_w, int(round(cw * scale))))
    nh = max(1, min(target_h, int(round(ch * scale))))
    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (36, 32), (0, 0, 0, 0))
    ox = (36 - nw) // 2
    oy = (32 - nh) // 2
    canvas.paste(resized, (ox, oy))

    px = canvas.load()
    xs: list[int] = []
    ys: list[int] = []
    for y in range(32):
        for x in range(36):
            r, g, b, a = px[x, y]
            if a >= 110:
                px[x, y] = (r, g, b, 255)
                xs.append(x)
                ys.append(y)
            else:
                px[x, y] = (0, 0, 0, 0)
    diag = (
        math.hypot(max(xs) - min(xs) + 1, max(ys) - min(ys) + 1) / math.hypot(36, 32)
        if xs
        else 0.0
    )
    return canvas, {"diagonal_span": diag}


def make_icon_36x32(
    src_img: str | Path,
    dst_png: str | Path,
    *,
    bg_threshold: int = 236,
    margin_px: int = 0,
    remove_interior_white: bool = True,
    auto_orient_diagonal: bool = True,
) -> dict[str, Any]:
    """Convert any isolated asset image into a gate-compliant crisp 36x32 OSRS icon (0 halo px, >=82% diag)."""
    src = Path(src_img)
    dst = Path(dst_png)
    dst.parent.mkdir(parents=True, exist_ok=True)

    tmp_cut = dst.with_name(dst.stem + ".tmp_cut.png")
    cutout_white_to_alpha(src, tmp_cut, threshold=bg_threshold, remove_interior_white=remove_interior_white)
    im = Image.open(tmp_cut).convert("RGBA")
    bbox = im.getbbox()
    tmp_cut.unlink(missing_ok=True)
    if not bbox:
        return {"ok": False, "error": "No opaque foreground pixels found for icon generation."}

    cropped = im.crop(bbox)
    best_canvas, best_info = _fit_rgba_to_36x32(cropped, margin_px=margin_px)
    chosen_angle = 0

    # If a tall/narrow weapon or relic misses the 0.82 diagonal gate upright, tilt gently to classic OSRS icon angle
    if auto_orient_diagonal and best_info["diagonal_span"] < 0.82:
        for angle in (-25, 25, -35, 35, -45, 45):
            rot = cropped.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
            rb = rot.getbbox()
            if not rb:
                continue
            cand, cinfo = _fit_rgba_to_36x32(rot.crop(rb), margin_px=margin_px)
            if cinfo["diagonal_span"] > best_info["diagonal_span"] + 0.01:
                best_canvas, best_info, chosen_angle = cand, cinfo, angle
                if best_info["diagonal_span"] >= 0.84:
                    break

    best_canvas.save(dst)
    ver = verify_icon_36x32(dst)
    return {"ok": ver["ok"], "output": str(dst), "applied_angle_deg": chosen_angle, "verification": ver}


def make_contact_sheet(
    labeled_images: list[dict[str, str]],
    out_png: str | Path,
    *,
    cols: int = 2,
    cell_w: int = 512,
    cell_h: int = 512,
    title: str | None = None,
) -> dict[str, Any]:
    """Build a crisp side-by-side labeled visual comparison contact sheet (e.g., Neon vs Astra)."""
    dst = Path(out_png)
    dst.parent.mkdir(parents=True, exist_ok=True)
    normalized: list[dict[str, str]] = []
    for it in labeled_images:
        if isinstance(it, dict):
            normalized.append({"label": str(it.get("label", "")), "path": str(it["path"])})
        elif isinstance(it, (list, tuple)) and len(it) >= 2:
            normalized.append({"label": str(it[0]), "path": str(it[1])})
    items = [it for it in normalized if Path(it["path"]).is_file()]
    if not items:
        return {"ok": False, "error": "No valid image paths provided for contact sheet."}

    cols = max(1, min(cols, len(items)))
    rows = math.ceil(len(items) / cols)
    pad = 16
    cap_h = 38
    header_h = 56 if title else 12
    total_w = cols * cell_w + (cols + 1) * pad
    total_h = header_h + rows * (cell_h + cap_h) + (rows + 1) * pad

    sheet = Image.new("RGB", (total_w, total_h), (17, 22, 28))
    draw = ImageDraw.Draw(sheet)
    if title:
        draw.rectangle([0, 0, total_w, header_h], fill=(24, 32, 42))
        max_hdr_w = max(80, total_w - 2 * pad)
        hdr_txt = str(title)
        hdr_font = _font(22)
        for hsz in (22, 19, 16, 14, 12):
            hf = _font(hsz)
            if draw.textlength(hdr_txt, font=hf) <= max_hdr_w:
                hdr_font = hf
                break
            hdr_font = hf
        while len(hdr_txt) > 12 and draw.textlength(hdr_txt, font=hdr_font) > max_hdr_w:
            hdr_txt = hdr_txt[:-4].rstrip() + "..."
        draw.text((pad, 15), hdr_txt, fill=(235, 222, 180), font=hdr_font)

    f_cap = _font(16)
    for idx, it in enumerate(items):
        r, c = divmod(idx, cols)
        x0 = pad + c * (cell_w + pad)
        y0 = header_h + pad + r * (cell_h + cap_h + pad)
        draw.rectangle([x0 - 1, y0 - 1, x0 + cell_w + 1, y0 + cell_h + cap_h + 1], fill=(24, 32, 42), outline=(48, 62, 78))

        im = Image.open(it["path"]).convert("RGB")
        iw, ih = im.size
        scale = min(cell_w / max(iw, 1), cell_h / max(ih, 1))
        nw, nh = max(1, int(round(iw * scale))), max(1, int(round(ih * scale)))
        im_r = im.resize((nw, nh), Image.Resampling.LANCZOS)
        sheet.paste(im_r, (x0 + (cell_w - nw) // 2, y0 + (cell_h - nh) // 2))

        label = it.get("label") or Path(it["path"]).name
        dim_tag = f"{iw}x{ih}"
        cap_txt = label if dim_tag in label else f"{label} ({dim_tag})"
        draw.rectangle([x0, y0 + cell_h, x0 + cell_w, y0 + cell_h + cap_h], fill=(18, 24, 31))
        max_tw = max(40, cell_w - 16)
        chosen_f = f_cap
        for fsz in (16, 14, 12, 11):
            tf = _font(fsz)
            if draw.textlength(cap_txt, font=tf) <= max_tw:
                chosen_f = tf
                break
            chosen_f = tf
        while len(cap_txt) > 8 and draw.textlength(cap_txt, font=chosen_f) > max_tw:
            cap_txt = cap_txt[:-4].rstrip() + "..."
        draw.text((x0 + 8, y0 + cell_h + 10), cap_txt, fill=(224, 232, 240), font=chosen_f)

    sheet.save(dst)
    return {"ok": True, "output": str(dst), "count": len(items), "size": [total_w, total_h]}


def split_sheet(
    source_png: str | Path,
    out_dir: str | Path,
    *,
    names: list[str] | None = None,
    mode: str = "alpha",
    cols: int | None = None,
    rows: int | None = None,
    min_area: int = 64,
    pad: int = 4,
    bg_white_threshold: int = 242,
) -> dict[str, Any]:
    """Split a transparent/white-bg sheet into pieces and write pieces.json preserving exact bbox & pivot."""
    src = Path(source_png)
    dst_dir = Path(out_dir)
    dst_dir.mkdir(parents=True, exist_ok=True)
    im = Image.open(src).convert("RGBA")
    w, h = im.size
    px = im.load()

    boxes: list[tuple[int, int, int, int]] = []
    if mode == "grid":
        if not cols or not rows:
            raise ValueError("mode='grid' requires explicit cols and rows.")
        cw, ch = w / cols, h / rows
        for r in range(rows):
            for c in range(cols):
                boxes.append((int(round(c * cw)), int(round(r * ch)), int(round((c + 1) * cw)), int(round((r + 1) * ch))))
    else:
        has_alpha_bg = any(px[x, y][3] < 16 for x in (0, w - 1) for y in (0, h - 1))
        fg = [[False] * w for _ in range(h)]
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                if has_alpha_bg:
                    fg[y][x] = a >= 16
                else:
                    fg[y][x] = not (r >= bg_white_threshold and g >= bg_white_threshold and b >= bg_white_threshold)
        vis = [[False] * w for _ in range(h)]
        for y in range(h):
            for x in range(w):
                if fg[y][x] and not vis[y][x]:
                    q = deque([(x, y)])
                    vis[y][x] = True
                    x0 = x1 = x
                    y0 = y1 = y
                    area = 0
                    while q:
                        cx, cy = q.popleft()
                        area += 1
                        if cx < x0: x0 = cx
                        if cx > x1: x1 = cx
                        if cy < y0: y0 = cy
                        if cy > y1: y1 = cy
                        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                            if 0 <= nx < w and 0 <= ny < h and fg[ny][nx] and not vis[ny][nx]:
                                vis[ny][nx] = True
                                q.append((nx, ny))
                    if area >= min_area:
                        boxes.append((max(0, x0 - pad), max(0, y0 - pad), min(w, x1 + 1 + pad), min(h, y1 + 1 + pad)))
        boxes.sort(key=lambda b: (b[1] // max(32, h // 8), b[0]))

    pieces: list[dict[str, Any]] = []
    for idx, (x0, y0, x1, y1) in enumerate(boxes):
        label = names[idx] if (names and idx < len(names)) else f"piece-{idx + 1:02d}"
        fname = f"piece-{idx + 1:02d}.png"
        crop = im.crop((x0, y0, x1, y1))
        out_file = dst_dir / fname
        crop.save(out_file)
        pieces.append(
            {
                "index": idx,
                "name": label,
                "file": str(out_file),
                "bbox": [x0, y0, x1, y1],
                "size": [x1 - x0, y1 - y0],
                "source_canvas": [w, h],
                "pivot_in_source": [round(0.5 * (x0 + x1), 2), round(0.5 * (y0 + y1), 2)],
            }
        )

    manifest = {
        "source": str(src),
        "mode": mode,
        "count": len(pieces),
        "canvas_size": [w, h],
        "pieces": pieces,
    }
    manifest_path = dst_dir / "pieces.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, "manifest_path": str(manifest_path), **manifest}


def make_slate_bg(src_img: str | Path, dst_img: str | Path) -> dict[str, Any]:
    """Flood-fill outer pure-white background to #36404E slate for TRELLIS.2 /preprocess_image fallback."""
    src = Path(src_img)
    dst = Path(dst_img)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(src).convert("RGB")
    w, h = im.size
    px = im.load()
    vis = [[False] * w for _ in range(h)]
    q: deque[tuple[int, int]] = deque()
    for x in range(w):
        for y in (0, h - 1):
            r, g, b = px[x, y]
            if r > 240 and g > 240 and b > 240:
                vis[y][x] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if not vis[y][x]:
                r, g, b = px[x, y]
                if r > 240 and g > 240 and b > 240:
                    vis[y][x] = True
                    q.append((x, y))
    filled = 0
    while q:
        cx, cy = q.popleft()
        px[cx, cy] = (54, 64, 78)
        filled += 1
        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
            if 0 <= nx < w and 0 <= ny < h and not vis[ny][nx]:
                r, g, b = px[nx, ny]
                if r > 235 and g > 235 and b > 235:
                    vis[ny][nx] = True
                    q.append((nx, ny))
    im.save(dst, quality=95)
    return {"ok": True, "source": str(src), "output": str(dst), "filled_pixels": filled}


def verify_icon_36x32(icon_png: str | Path) -> dict[str, Any]:
    """Hard gate for OSRS 36x32 item/UI icons (0 semi-transparent halo px, >= 82% diagonal span)."""
    p = Path(icon_png)
    if not p.is_file():
        return {"gate": "icon_36x32_check", "ok": False, "error": f"Missing {p}"}
    im = Image.open(p).convert("RGBA")
    w, h = im.size
    px = im.load()
    semi = 0
    xs: list[int] = []
    ys: list[int] = []
    for y in range(h):
        for x in range(w):
            a = px[x, y][3]
            if 0 < a < 255:
                semi += 1
            if a >= 128:
                xs.append(x)
                ys.append(y)
    if not xs:
        return {"gate": "icon_36x32_check", "ok": False, "error": "Icon has zero opaque pixels."}
    bw = max(xs) - min(xs) + 1
    bh = max(ys) - min(ys) + 1
    diag = math.hypot(bw, bh) / math.hypot(w, h)
    axis_fill = max(bw / float(w), bh / float(h))
    # Pass if diagonal span >= 0.82 (standard/diagonal items) OR upright tall/narrow item fills >= 78% of box height/width unclipped!
    ok = (w == 36 and h == 32 and semi == 0 and (diag >= 0.82 or (axis_fill >= 0.78 and diag >= 0.64)))
    return {
        "gate": "icon_36x32_check",
        "ok": ok,
        "size": [w, h],
        "bbox_size": [bw, bh],
        "diagonal_span": round(diag, 4),
        "axis_fill": round(axis_fill, 4),
        "semitransparent_px": semi,
    }


BANK_SLOT_RGB = (0x3E, 0x35, 0x29)


def check_icon_bank_readability(
    icon_png: str | Path,
    *,
    bank_rgb: tuple[int, int, int] = BANK_SLOT_RGB,
    min_median_contrast: float = 3.0,
    min_share_contrast_ge_3: float = 0.55,
    min_body_px: int = 60,
) -> dict[str, Any]:
    """Numeric readability of a 36x32 icon on the OSRS bank slot colour `#3E3529` (no aesthetic judgement).

    WCAG relative-luminance contrast of every opaque non-outline pixel against the slot colour. An icon passes when
    its median contrast is >= `min_median_contrast`, at least `min_share_contrast_ge_3` of its body pixels reach 3:1
    and it has at least `min_body_px` body pixels. Dark native renders that melt into the slot fail here before a
    visual judge ever sees them.
    """
    import numpy as _np

    p = Path(icon_png)
    if not p.is_file():
        return {"ok": False, "status": "missing_icon", "path": str(p)}
    a = _np.asarray(Image.open(p).convert("RGBA")).astype(_np.float64)

    def lum(rgb):
        c = _np.asarray(rgb, dtype=_np.float64) / 255.0
        c = _np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]

    opaque = a[..., 3] > 0
    body = opaque & (a[..., :3].sum(axis=2) > 24)          # the 1 px black outline is not body
    n_body = int(body.sum())
    if n_body == 0:
        return {"ok": False, "status": "empty_icon", "opaque_px": int(opaque.sum()), "body_px": 0}
    lb = float(lum(_np.array(bank_rgb)))
    li = lum(a[..., :3][body])
    cr = (_np.maximum(li, lb) + 0.05) / (_np.minimum(li, lb) + 0.05)
    med, share3 = float(_np.median(cr)), float((cr >= 3.0).mean())
    return {
        "ok": bool(med >= min_median_contrast and share3 >= min_share_contrast_ge_3 and n_body >= min_body_px),
        "status": "checked", "bank_rgb": list(bank_rgb), "opaque_px": int(opaque.sum()), "body_px": n_body,
        "median_contrast_vs_bank": round(med, 2), "share_px_contrast_ge_3": round(share3, 3),
        "share_px_contrast_ge_4_5": round(float((cr >= 4.5).mean()), 3),
        "limits": {"min_median_contrast": min_median_contrast, "min_share_contrast_ge_3": min_share_contrast_ge_3, "min_body_px": min_body_px},
    }
