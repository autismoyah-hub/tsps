"""Standalone Pure-Python/NumPy Exact OSRS Gouraud Software Renderer.

Implements Jagex's exact `Model::light` integer vertex-vote lighting (`DIRECTION = [-30, -50, -30]`,
`64 + ambient`, `850 + contrast_stored * 5`) and the exact `brightness=0.8` 65,536-entry RS2 colour
table with a fast NumPy z-buffered triangle rasterizer (supporting per-face alpha for VFX!).

Works on ANY computer (Windows, macOS, Linux) with ZERO Rust binaries or external game caches.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .osrs_codec import decode_model, rs2_palette_table

DIRECTION = np.array([-30, -50, -30], dtype=np.int64)
BG_DEFAULT = (48, 43, 37)  # Exact OSRS native harness backdrop

_NP_TABLE: np.ndarray | None = None


def _palette_np() -> np.ndarray:
    global _NP_TABLE
    if _NP_TABLE is None:
        _NP_TABLE = np.asarray(rs2_palette_table(), dtype=np.uint8)
    return _NP_TABLE


def _tdiv(a: np.ndarray, b: np.ndarray | int) -> np.ndarray:
    return np.sign(a) * (np.abs(a) // b)


def compute_osrs_light(
    V: np.ndarray,
    F: np.ndarray,
    C: np.ndarray,
    T: np.ndarray,
    *,
    ambient: int = 25,
    contrast_stored: int = 20,
) -> np.ndarray:
    """Exact port of Jagex Model::light -> per-face-corner lit lightness [nf, 3] in 2..126."""
    Vi = np.round(V).astype(np.int64)
    a, b, c = Vi[F[:, 0]], Vi[F[:, 1]], Vi[F[:, 2]]
    d, e = b - a, c - a
    n = np.stack(
        [
            d[:, 1] * e[:, 2] - e[:, 1] * d[:, 2],
            d[:, 2] * e[:, 0] - e[:, 2] * d[:, 0],
            d[:, 0] * e[:, 1] - e[:, 0] * d[:, 1],
        ],
        axis=1,
    )
    for _ in range(40):
        big = (np.abs(n) > 8192).any(axis=1)
        if not big.any():
            break
        n[big] >>= 1
    length = np.maximum(np.floor(np.sqrt((n * n).sum(axis=1).astype(np.float64))).astype(np.int64), 1)
    n = _tdiv(n * 256, length[:, None])

    amb = 64 + int(ambient)
    con = 850 + int(contrast_stored) * 5
    den = max(1, (con * 65) >> 8)

    acc = np.zeros((len(V), 3), dtype=np.int64)
    votes = np.zeros(len(V), dtype=np.int64)
    sm = T == 0
    for k in range(3):
        np.add.at(acc, F[sm, k], n[sm])
        np.add.at(votes, F[sm, k], 1)

    ln = np.where(votes > 0, amb + _tdiv(acc @ DIRECTION, den * np.maximum(votes, 1)), amb)
    flat = amb + _tdiv(n @ DIRECTION, max(1, den + den // 2))
    pl = (C & 127).astype(np.int64)
    lc = np.clip((pl[:, None] * ln[F]) >> 7, 2, 126)
    fl = np.clip((pl * flat) >> 7, 2, 126)
    lc[T == 1] = fl[T == 1][:, None]
    return lc


def _camera_basis(yaw_deg: float, pitch_deg: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """OSRS coordinate basis: x right, y DOWN, z depth (front = -z)."""
    yr = math.radians(yaw_deg)
    pr = math.radians(pitch_deg)
    # Forward ray from camera toward origin
    fwd = np.array(
        [math.sin(yr) * math.cos(pr), math.sin(pr), math.cos(yr) * math.cos(pr)],
        dtype=np.float64,
    )
    fwd /= max(np.linalg.norm(fwd), 1e-9)
    world_down = np.array([0.0, 1.0, 0.0], dtype=np.float64)
    right = np.cross(world_down, fwd)
    rn = np.linalg.norm(right)
    if rn < 1e-6:
        right = np.array([1.0, 0.0, 0.0], dtype=np.float64)
    else:
        right /= rn
    down = np.cross(fwd, right)
    down /= max(np.linalg.norm(down), 1e-9)
    return right, down, fwd


def render_model_array(
    model: dict[str, Any],
    *,
    yaw_deg: float = 215.0,
    pitch_deg: float = 18.0,
    width: int = 480,
    height: int = 480,
    fill_frac: float = 0.80,
    ambient: int = 25,
    contrast_stored: int = 20,
    bg_rgb: tuple[int, int, int] = BG_DEFAULT,
    transparent_bg: bool = False,
    fixed_extent_u: float | None = None,
    show_tile_grid: bool = False,
    grid_tiles: int = 4,
    backface_cull: bool = False,
) -> np.ndarray:
    """Render a decoded OSRS model into an RGB or RGBA uint8 NumPy array with exact OSRS lighting.

    When `fixed_extent_u` is supplied, anchors the camera strictly to the shared `y=0` floor plane
    (`center = [0, -0.45 * fixed_extent_u, 0]`) so models of different footprints/heights visibly
    scale against each other on the exact same floor. Set `show_tile_grid=True` to rasterize a
    z-buffered 3D `128u`-per-tile ground grid at `y=0`.
    """
    V = np.asarray(model["vertices"], dtype=np.float64)
    F = np.asarray(model["faces"], dtype=np.int32)
    C = np.asarray(model["colors"], dtype=np.int64)
    T = np.asarray(model.get("render_types") or [0] * len(F), dtype=np.int64)
    A = np.asarray(model.get("alphas") or [0] * len(F), dtype=np.int64)
    if len(V) == 0 or len(F) == 0:
        ch = 4 if transparent_bg else 3
        out = np.zeros((height, width, ch), dtype=np.uint8)
        if not transparent_bg:
            out[:, :] = bg_rgb
        return out

    # Optional z-buffered 3D 128u tile floor grid (rendered at y=+1 so sole y=0 sits cleanly on top)
    if show_tile_grid and not transparent_bg:
        half = max(1, int(grid_tiles))
        gv: list[list[float]] = []
        gf: list[list[int]] = []
        gc: list[int] = []
        gt: list[int] = []
        ga: list[int] = []
        base_idx = len(V)
        # Checkerboard subtle dark/light stone tiles + bright 128u seam lines
        for tx in range(-half, half):
            for tz in range(-half, half):
                x0g, x1g = tx * 128.0, (tx + 1) * 128.0
                z0g, z1g = tz * 128.0, (tz + 1) * 128.0
                i0 = base_idx + len(gv)
                gv.extend([[x0g, 2.0, z0g], [x1g, 2.0, z0g], [x1g, 2.0, z1g], [x0g, 2.0, z1g]])
                gf.extend([[i0, i0 + 1, i0 + 2], [i0, i0 + 2, i0 + 3]])
                col_tile = 4135 if ((tx + tz) & 1) == 0 else 4141
                gc.extend([col_tile, col_tile])
                gt.extend([1, 1])
                ga.extend([0, 0])
        V = np.vstack([V, np.asarray(gv, dtype=np.float64)])
        F = np.vstack([F, np.asarray(gf, dtype=np.int32)])
        C = np.concatenate([C, np.asarray(gc, dtype=np.int64)])
        T = np.concatenate([T, np.asarray(gt, dtype=np.int64)])
        A = np.concatenate([A, np.asarray(ga, dtype=np.int64)])

    lc = compute_osrs_light(V, F, C, T, ambient=ambient, contrast_stored=contrast_stored)
    hs_base = (C & 0xFF80).astype(np.int64)
    pal = _palette_np()

    # Project vertices (orthographic-perspective OSRS camera)
    right, down, fwd = _camera_basis(yaw_deg, pitch_deg)
    if fixed_extent_u is not None and fixed_extent_u > 1.0:
        # Shared y=0 floor plane anchor: identical camera height & scale across 1x1 / 2x2 / 3x3!
        center = np.array([0.0, -0.45 * float(fixed_extent_u), 0.0], dtype=np.float64)
        Vr = V - center
        cx = Vr @ right
        cy = Vr @ down
        cz = Vr @ fwd
        rad = float(fixed_extent_u)
        dist = 4.5 * rad
        persp = dist / np.maximum(dist + cz, rad * 0.5)
        px = cx * persp
        py = cy * persp
        scale = min(width, height) * fill_frac / max(rad * 1.18, 1.0)
        sx = px * scale + 0.5 * width
        sy = py * scale + 0.5 * height
    else:
        center = 0.5 * (V.min(axis=0) + V.max(axis=0))
        Vr = V - center
        cx = Vr @ right
        cy = Vr @ down
        cz = Vr @ fwd
        rad = max(float(np.linalg.norm(Vr, axis=1).max()), 1.0)
        dist = 4.5 * rad
        persp = dist / np.maximum(dist + cz, rad * 0.5)
        px = cx * persp
        py = cy * persp
        span_x = max(float(px.max() - px.min()), 1e-4)
        span_y = max(float(py.max() - py.min()), 1e-4)
        scale = min((width * fill_frac) / span_x, (height * fill_frac) / span_y)
        sx = (px - 0.5 * (px.min() + px.max())) * scale + 0.5 * width
        sy = (py - 0.5 * (py.min() + py.max())) * scale + 0.5 * height

    img = np.zeros((height, width, 4 if transparent_bg else 3), dtype=np.uint8)
    if not transparent_bg:
        img[:, :] = bg_rgb
    zbuf = np.full((height, width), np.inf, dtype=np.float64)

    # Sort opaque faces front-to-back for early-Z, then transparent faces back-to-front
    fz = cz[F].mean(axis=1)
    drawn = (A < 254) & (T < 2)
    opaque_idx = np.nonzero(drawn & (A == 0))[0]
    trans_idx = np.nonzero(drawn & (A > 0))[0]
    order = np.concatenate(
        [
            opaque_idx[np.argsort(fz[opaque_idx])],
            trans_idx[np.argsort(-fz[trans_idx])],
        ]
    )

    for fi in order:
        i0, i1, i2 = int(F[fi, 0]), int(F[fi, 1]), int(F[fi, 2])
        x0, y0, z0 = sx[i0], sy[i0], cz[i0]
        x1, y1, z1 = sx[i1], sy[i1], cz[i1]
        x2, y2, z2 = sx[i2], sy[i2], cz[i2]

        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if backface_cull and area >= -1e-4:
            continue
        if abs(area) < 1e-4:
            continue

        min_x = max(0, int(math.floor(min(x0, x1, x2))))
        max_x = min(width - 1, int(math.ceil(max(x0, x1, x2))))
        min_y = max(0, int(math.floor(min(y0, y1, y2))))
        max_y = min(height - 1, int(math.ceil(max(y0, y1, y2))))
        if min_x > max_x or min_y > max_y:
            continue

        xs = np.arange(min_x, max_x + 1, dtype=np.float64)[None, :] + 0.5
        ys = np.arange(min_y, max_y + 1, dtype=np.float64)[:, None] + 0.5

        w0 = ((x1 - x2) * (ys - y2) - (y1 - y2) * (xs - x2)) / (-area)
        w1 = ((x2 - x0) * (ys - y0) - (y2 - y0) * (xs - x0)) / (-area)
        w2 = 1.0 - w0 - w1
        mask = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not mask.any():
            continue

        z_interp = w0 * z0 + w1 * z1 + w2 * z2
        sub_z = zbuf[min_y : max_y + 1, min_x : max_x + 1]
        vis = mask & (z_interp < sub_z)
        if not vis.any():
            continue

        # Gouraud-interpolated RS2 palette lightness
        l_interp = np.clip(
            np.rint(w0 * lc[fi, 0] + w1 * lc[fi, 1] + w2 * lc[fi, 2]).astype(np.int64),
            2,
            126,
        )
        col_idx = hs_base[fi] | l_interp[vis]
        rgb = pal[col_idx]

        sub_img = img[min_y : max_y + 1, min_x : max_x + 1]
        alpha_val = int(A[fi])
        if alpha_val == 0:
            sub_z[vis] = z_interp[vis]
            if transparent_bg:
                sub_img[vis, :3] = rgb
                sub_img[vis, 3] = 255
            else:
                sub_img[vis] = rgb
        else:
            opac = max(0.05, 1.0 - alpha_val / 255.0)
            cur = sub_img[vis, :3].astype(np.float64)
            blended = np.clip(np.rint(rgb * opac + cur * (1.0 - opac)), 0, 255).astype(np.uint8)
            sub_img[vis, :3] = blended
            if transparent_bg:
                sub_img[vis, 3] = np.maximum(sub_img[vis, 3], int(round(opac * 255)))

    return img


def render_model_views(
    model_bin: str | Path,
    out_dir: str | Path,
    *,
    ambient: int = 25,
    contrast_stored: int = 20,
    size: int = 440,
    title: str | None = None,
    also_icon_36x32: bool = True,
    make_icon: bool | None = None,
    fixed_extent_u: float | None = None,
    show_tile_grid: bool = False,
) -> dict[str, Any]:
    """Render Front-3/4, Rear-3/4, Side, Gameplay-1x, and a 2x2 OSRS review sheet directly from a `.bin`."""
    if make_icon is not None:
        also_icon_36x32 = bool(make_icon)
    src = Path(model_bin)
    dst = Path(out_dir)
    dst.mkdir(parents=True, exist_ok=True)
    m = decode_model(src.read_bytes())

    views_spec = [
        ("osrs_front34", 35.0, 18.0, 0.80, "Front 3/4 (OSRS Gouraud)"),
        ("osrs_rear34", 215.0, 18.0, 0.80, "Rear 3/4 (Anti-Crush Audit)"),
        ("osrs_side", 125.0, 10.0, 0.80, "Side Profile"),
        ("osrs_gameplay_1x", 35.0, 32.0, 0.42, "Gameplay 1x Distance"),
    ]
    outputs: dict[str, str] = {}
    tiles: list[tuple[str, Image.Image]] = []
    for key, yaw, pitch, fill, label in views_spec:
        arr = render_model_array(
            m,
            yaw_deg=yaw,
            pitch_deg=pitch,
            width=size,
            height=size,
            fill_frac=fill,
            ambient=ambient,
            contrast_stored=contrast_stored,
            fixed_extent_u=fixed_extent_u,
            show_tile_grid=show_tile_grid,
        )
        im = Image.fromarray(arr, mode="RGB")
        p = dst / f"{key}.png"
        im.save(p)
        outputs[key] = str(p)
        tiles.append((label, im))

    # Compose labeled 2x2 sheet
    pad = 12
    cap_h = 30
    head_h = 44
    sw = 2 * size + 3 * pad
    sh = head_h + 2 * (size + cap_h) + 3 * pad
    sheet = Image.new("RGB", (sw, sh), (18, 22, 27))
    draw = ImageDraw.Draw(sheet)
    try:
        f_title = ImageFont.truetype("segoeui.ttf", 19)
        f_cap = ImageFont.truetype("segoeui.ttf", 14)
    except Exception:
        f_title = ImageFont.load_default()
        f_cap = ImageFont.load_default()
    hdr = title or f"{src.stem} — OSRS Exact Gouraud ({len(m['faces'])} tris, amb={ambient}, con={contrast_stored * 5})"
    draw.text((pad, 10), hdr, fill=(238, 224, 175), font=f_title)
    for idx, (lbl, im) in enumerate(tiles):
        r, c = divmod(idx, 2)
        x0 = pad + c * (size + pad)
        y0 = head_h + pad + r * (size + cap_h + pad)
        sheet.paste(im, (x0, y0))
        draw.rectangle([x0, y0 + size, x0 + size, y0 + size + cap_h], fill=(24, 30, 38))
        draw.text((x0 + 8, y0 + size + 6), lbl, fill=(220, 228, 236), font=f_cap)
    sheet_p = dst / "osrs_sheet_2x2.png"
    sheet.save(sheet_p)
    outputs["osrs_sheet_2x2"] = str(sheet_p)

    if also_icon_36x32:
        # Render crisp high-res transparent sprite from 3D .bin -> auto-orient diagonal crisp 36x32 icon (0 halo px!)
        from .image_ops import make_icon_36x32

        arr_hi = render_model_array(
            m,
            yaw_deg=35.0,
            pitch_deg=22.0,
            width=256,
            height=256,
            fill_frac=0.90,
            ambient=ambient,
            contrast_stored=contrast_stored,
            transparent_bg=True,
        )
        arr_hi[:, :, 3] = np.where(arr_hi[:, :, 3] >= 128, 255, 0)
        hi_p = dst / "_icon_src_256.png"
        Image.fromarray(arr_hi, mode="RGBA").save(hi_p)
        ic_p = dst / "osrs_icon_36x32.png"
        make_icon_36x32(hi_p, ic_p, margin_px=0, remove_interior_white=False, auto_orient_diagonal=True)
        try:
            hi_p.unlink()
        except OSError:
            pass
        outputs["osrs_icon_36x32"] = str(ic_p)

    views_alias = {
        "front34": outputs.get("osrs_front34"),
        "rear34": outputs.get("osrs_rear34"),
        "side": outputs.get("osrs_side"),
        "gameplay_1x": outputs.get("osrs_gameplay_1x"),
        "sheet_2x2": outputs.get("osrs_sheet_2x2"),
    }
    if "osrs_icon_36x32" in outputs:
        views_alias["icon_36x32"] = outputs["osrs_icon_36x32"]

    return {
        "ok": True,
        "diagnostic_only": True,
        "model_bin": str(src),
        "verts": len(m["vertices"]),
        "faces": len(m["faces"]),
        "ambient": ambient,
        "contrast_effective": contrast_stored * 5,
        "outputs": outputs,
        "views": views_alias,
    }


def render_turntable_frames(
    model_bin: str | Path,
    out_dir: str | Path,
    *,
    frames: int = 36,
    size: int | None = None,
    width: int = 640,
    height: int = 640,
    pitch_deg: float = 18.0,
    ambient: int = 25,
    contrast_stored: int = 20,
) -> list[str]:
    """Render a smooth 360-degree OSRS turntable sequence directly from any `.bin`."""
    if size is not None:
        width = height = int(size)
    src = Path(model_bin)
    dst = Path(out_dir)
    dst.mkdir(parents=True, exist_ok=True)
    m = decode_model(src.read_bytes())
    paths: list[str] = []
    for i in range(frames):
        yaw = 35.0 + (360.0 * i / max(frames, 1))
        arr = render_model_array(
            m,
            yaw_deg=yaw,
            pitch_deg=pitch_deg,
            width=width,
            height=height,
            fill_frac=0.78,
            ambient=ambient,
            contrast_stored=contrast_stored,
        )
        p = dst / f"frame_{i:04d}.png"
        Image.fromarray(arr, mode="RGB").save(p)
        paths.append(str(p))
    return paths


def render_blind_lineup_strip(
    candidate_bin: str | Path,
    peer_bins: list[tuple[str, str | Path]],
    out_png: str | Path,
    *,
    seed: int = 42,
    ambient: int = 25,
    contrast_stored: int = 20,
    cell_size: int = 340,
    yaw_deg: float = 35.0,
    pitch_deg: float = 18.0,
) -> dict[str, Any]:
    """Pure classic-camera shuffled blind lineup (`A / B / C / D`) per OSRS-ASSETS-METHOD.md.

    Renders ONLY the candidate and real same-function peers individually from the exact same
    classic OSRS camera (never mixing concept art, benchmarks, or WebGPU screenshots inside
    the blind strip!). Saves hidden answer key JSON alongside the PNG.
    """
    import hashlib
    import json

    items: list[dict[str, Any]] = [{"label": "candidate", "bin": Path(candidate_bin), "is_candidate": True}]
    for name, bp in peer_bins:
        p = Path(bp)
        if p.is_file():
            items.append({"label": str(name), "bin": p, "is_candidate": False})

    rng_seed = int(hashlib.sha256(f"{seed}:{Path(candidate_bin).name}".encode("utf-8")).hexdigest()[:8], 16)
    rng = np.random.default_rng(rng_seed)
    perm = rng.permutation(len(items)).tolist()
    shuffled = [items[i] for i in perm]

    max_ext = 180.0
    decoded_list = []
    for it in shuffled:
        m = decode_model(it["bin"].read_bytes())
        V = np.asarray(m["vertices"], dtype=np.float64)
        if len(V):
            h_u = float(V[:, 1].max() - V[:, 1].min())
            w_u = float(max(V[:, 0].max() - V[:, 0].min(), V[:, 2].max() - V[:, 2].min()))
            max_ext = max(max_ext, h_u, w_u)
        decoded_list.append((it, m))

    pad = 14
    hdr = 38
    ftr = 30
    n = len(decoded_list)
    sw = n * cell_size + (n + 1) * pad
    sh = hdr + cell_size + ftr + pad
    sheet = Image.new("RGB", (sw, sh), (18, 22, 27))
    draw = ImageDraw.Draw(sheet)
    draw.rectangle([0, 0, sw, hdr], fill=(24, 30, 39))
    draw.text((pad, 11), "BLIND CLASSIC-CAMERA LINEUP - Pick candidate slot (or 'Can't tell') before reveal", fill=(238, 224, 175))

    letters = "ABCDEFGH"
    key_map: dict[str, dict[str, Any]] = {}
    candidate_slot = "A"
    for idx, (it, m) in enumerate(decoded_list):
        slot = letters[idx]
        # Center each slot's bbox to origin & normalize cell fill (0.76) so raw cache Y-offset or giant peers never leak identity!
        m_centered = dict(m)
        V_c = np.asarray(m["vertices"], dtype=np.float64)
        if len(V_c):
            mid = 0.5 * (V_c.min(axis=0) + V_c.max(axis=0))
            V_c = V_c - mid
            m_centered["vertices"] = [(int(round(p[0])), int(round(p[1])), int(round(p[2]))) for p in V_c]
        arr = render_model_array(
            m_centered,
            yaw_deg=yaw_deg,
            pitch_deg=pitch_deg,
            width=cell_size,
            height=cell_size,
            fill_frac=0.76,
            ambient=ambient,
            contrast_stored=contrast_stored,
        )
        x0 = pad + idx * (cell_size + pad)
        sheet.paste(Image.fromarray(arr, "RGB"), (x0, hdr))
        draw.rectangle([x0, hdr, x0 + cell_size - 1, hdr + cell_size - 1], outline=(58, 74, 92))
        draw.rectangle([x0, hdr + cell_size, x0 + cell_size, hdr + cell_size + ftr], fill=(24, 30, 38))
        draw.text((x0 + cell_size // 2 - 22, hdr + cell_size + 7), f"SLOT {slot}", fill=(242, 224, 170))
        key_map[slot] = {"label": it["label"], "is_candidate": it["is_candidate"], "file": str(it["bin"])}
        if it["is_candidate"]:
            candidate_slot = slot

    dst = Path(out_png)
    dst.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(dst)
    key_p = dst.with_suffix(".blind-key.json")
    key_p.write_text(json.dumps({"candidate_slot": candidate_slot, "slots": key_map, "seed": seed}, indent=2), encoding="utf-8")
    return {
        "ok": True,
        "lineup_png": str(dst),
        "key_json": str(key_p),
        "candidate_slot": candidate_slot,
        "slot_count": n,
    }
