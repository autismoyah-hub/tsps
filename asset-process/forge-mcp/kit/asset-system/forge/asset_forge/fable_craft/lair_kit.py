"""Portable Fable Boss Lair & Arena Craft Toolkit (`asset_forge.fable_craft.lair_kit`) — Forge v7.4-frozen.

100% portable, cache-path-agnostic helpers ported from Goal v6 `lair-01` Strong hero prop &
`lair-04` (`roomlib.py`, `floor4.py`, `pieces4.py`) monumental architectural standards:
  - `fable_lair_camera_lines(...)` & `fable_lair_camera_params(...)`: Fable's exact `lair-04/scripts/roomlib.py`
    in-room play-camera formula (`behind`, `high`, `diag`, `side`) looking FROM inside the room so
    towering `520 u` northern walls & arches FILL the top of the frame with ZERO tabletop-tray black void.
  - `build_beveled_flagstone_floor(...)`: Fable `floor4.py` beveled stone cells (`gap = 5 u` dark grout
    `L=10..12`, randomized per-stone slate spread `L=18..26`, concentric courses with ivory/brass
    keystones, raised `22 u` gold rim + `36`-block alternating stepped collar around plain combat disc,
    gold-edged royal carpet lane, raised `28 u` perimeter border walk, and `40` dark wear stains).
  - Full-height `520 u` N/E/W dark basalt gothic/temple wall bay (`build_gothic_wall_bay`: plinth `0..60`,
    body `60..420`, gold dado rail `420..436`, studded frieze `436..480`, cornice `480..520`),
    free-standing gilded colonnade piers (`build_colonnade_pier`), corner glowing braziers
    (`build_corner_brazier`), and full N/E/W perimeter assembly leaving ONLY the South camera rim open
    (`build_perimeter_walls_open_south`).
  - `split_arena_into_chunks(...)`, `check_camera_sightline_occlusion(...)`,
    `check_brightness_hierarchy(...)`, `compose_hero_prop_tournament_sheet(...)`, and
    `audit_lair_surface_richness(...)` (`wall_h >= 480 u`, dark basalt walls `L=11..23`, never pale
    lavender-grey `L > 28`, dark gothic floor `median_L <= 24`, `p10_L <= 14`).

Authoring coordinates: `(x, y_up, z)` where `1 tile = 128 u`, `+z` = North, `-z` = South (camera side),
`+x` = East, `-x` = West. Cache coordinates: `(x, -y_up, z)`.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from PIL import Image, ImageDraw

from .. import osrs_codec, osrs_renderer
from .mesh_kit import Mesh, pack, unpack

TILE_U = 128.0

# Exact Fable `lair-04/scripts/roomlib.py` play-camera views: name -> (yaw_16384, pitch_2048)
FABLE_LAIR_VIEWS: dict[str, tuple[int, int]] = {
    "behind": (0, 256),
    "high": (0, 383),
    "diag": (2048, 256),
    "side": (4096, 300),
}

DEFAULT_WALL_PALETTE: dict[str, int] = {
    "wall_dark": pack(40, 1, 12),     # deep dark basalt gothic masonry (L=11..23, NEVER pale lavender-grey!)
    "wall_mid": pack(40, 1, 18),      # carved dark basalt pier/arch stone
    "wall_frieze": pack(40, 1, 22),   # upper studded basalt frieze
    "wall_trim": pack(8, 5, 48),      # burnished OSRS gold dado rail, studs, ribs & cornice
    "floor_dark": pack(40, 1, 16),    # dark basalt radial flagstone
    "floor_mid": pack(40, 1, 22),     # contrasting dark slate paver
    "floor_grout": pack(40, 1, 11),   # dark beveled grout & wear stains (L=10..12, p10_L <= 14)
    "dais_plain": pack(38, 2, 22),    # calm opposite-hue dark central combat disc
    "dais_kerb": pack(8, 5, 48),      # raised 22u gold rim around plain combat disc
    "carpet_main": pack(1, 5, 22),    # deep crimson royal carpet lane
    "carpet_trim": pack(8, 5, 48),    # burnished gold carpet border
    "keystone": pack(8, 3, 44),       # ivory/brass concentric course keystone
    "brazier_iron": pack(40, 1, 14),
    "brazier_flame": pack(5, 7, 64),
}


def fable_lair_camera_params(
    player_tile: tuple[float, float],
    boss_center_tile: tuple[float, float],
    view: str = "behind",
    *,
    width: int = 512,
    height: int = 334,
    focal: int | None = None,
    up: float = 65.0,
    yaw_override: int | None = None,
    pitch_override: int | None = None,
) -> dict[str, Any]:
    """Compute Fable `lair-04/scripts/roomlib.py` in-room play-camera parameters and `arena_view.exe` lines.

    Uses exact `VIEWS = {"behind": (0, 256), "high": (0, 383), "diag": (2048, 256), "side": (4096, 300)}`,
    `d = 600 + 3 * pitch`, `tx, ty = px + 0.5 + dx * 0.35, py + 0.5 + dy * 0.35`, and `focal = 256` at
    `512x334` (`512` at `1024x668`) so towering `520 u` northern walls & arches fill the top of the frame
    with ZERO zoomed-out tabletop-tray black void!
    """
    vkey = str(view).strip().lower()
    if vkey not in FABLE_LAIR_VIEWS:
        raise ValueError(f"Unknown lair camera view '{view}'. Valid views: {sorted(FABLE_LAIR_VIEWS)}")
    base_yaw, base_pitch = FABLE_LAIR_VIEWS[vkey]
    yaw = int(base_yaw if yaw_override is None else yaw_override)
    pitch = int(base_pitch if pitch_override is None else pitch_override)

    px, py = float(player_tile[0]), float(player_tile[1])
    bx, by = float(boss_center_tile[0]), float(boss_center_tile[1])
    dx, dy = bx - px, by - py
    tx = px + 0.5 + dx * 0.35
    ty = py + 0.5 + dy * 0.35

    d = 600.0 + 3.0 * float(pitch)
    t = float(pitch) * math.tau / 2048.0
    horiz = d * math.cos(t)
    vert = d * math.sin(t)
    eff_focal = int(round(256.0 * (float(width) / 512.0))) if focal is None else int(focal)

    lines = [
        f"size {int(width)} {int(height)}",
        f"focal {eff_focal}",
        f"camera {tx:.5f} {ty:.5f} {yaw} {horiz:.5f} {vert:.5f} {float(up):.2f}",
    ]
    return {
        "view": vkey,
        "yaw": yaw,
        "pitch": pitch,
        "dist": round(d, 4),
        "horiz": round(horiz, 5),
        "vert": round(vert, 5),
        "tx": round(tx, 5),
        "ty": round(ty, 5),
        "up": round(float(up), 2),
        "width": int(width),
        "height": int(height),
        "focal": eff_focal,
        "lines": lines,
    }


def fable_lair_camera_lines(
    player_tile: tuple[float, float],
    boss_center_tile: tuple[float, float],
    view: str = "behind",
    *,
    width: int = 512,
    height: int = 334,
    focal: int | None = None,
    up: float = 65.0,
    yaw_override: int | None = None,
    pitch_override: int | None = None,
) -> list[str]:
    """Return exact `arena_view.exe` scene camera lines implementing Fable `lair-04/scripts/roomlib.py`."""
    return fable_lair_camera_params(
        player_tile,
        boss_center_tile,
        view,
        width=width,
        height=height,
        focal=focal,
        up=up,
        yaw_override=yaw_override,
        pitch_override=pitch_override,
    )["lines"]


def _add_closed_box(
    m: Mesh,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    col: int,
    *,
    flat: int = 0,
) -> None:
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    v = [
        m.v((x, y, z))
        for x in (float(x0), float(x1))
        for y in (float(y0), float(y1))
        for z in (float(z0), float(z1))
    ]
    for q in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)):
        m.quad(v[q[0]], v[q[1]], v[q[2]], v[q[3]], col, ("from", (cx, cy, cz)), flat=flat)


def build_gothic_wall_bay(
    m: Mesh | None = None,
    *,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    width_u: float = 384.0,
    height_u: float = 520.0,
    depth_u: float = 112.0,
    yaw_deg: float = 0.0,
    palette: dict[str, int] | None = None,
) -> Mesh:
    """Build one monumental `520 u` Fable `pieces4.py`-spec dark basalt perimeter wall bay.

    Exact 5-tier elevation (scaled proportionally when `height_u != 520.0`):
      - Plinth: `0..60 u` (dark basalt base)
      - Body: `60..420 u` (recessed basalt curtain + monumental flanking piers + gilded arch ribs)
      - Gold Dado Rail: `420..436 u` (protruding burnished gold band)
      - Studded Frieze: `436..480 u` (dark basalt frieze punctuated by protruding gold studs)
      - Cornice: `480..520 u` (stepped overhanging basalt + burnished gold crown cornice)
    """
    pal = {**DEFAULT_WALL_PALETTE, **(palette or {})}
    mesh = m if m is not None else Mesh("gothic_wall_bay")
    prev_part = mesh.part
    mesh.part = "perimeter_wall"

    sub = Mesh("bay_tmp")
    hw = 0.5 * float(width_u)
    hd = 0.5 * float(depth_u)
    h = float(height_u)
    sc_h = h / 520.0
    y_plinth = 60.0 * sc_h
    y_body = 420.0 * sc_h
    y_dado = 436.0 * sc_h
    y_frieze = 480.0 * sc_h
    pier_w = max(56.0, 0.24 * float(width_u))

    # 1. Plinth (0..60) + deep dark basalt curtain (60..420)
    _add_closed_box(sub, -hw, hw, 0.0, y_plinth, -hd - 8.0, hd, pal["wall_dark"])
    _add_closed_box(sub, -hw, hw, y_plinth, y_body, 0.14 * hd, hd, pal["wall_dark"])

    # 2. Left & right monumental flanking piers (60..420, >= 100u paired width) + recessed arch header
    _add_closed_box(sub, -hw, -hw + pier_w, y_plinth, y_body, -hd, hd, pal["wall_mid"])
    _add_closed_box(sub, hw - pier_w, hw, y_plinth, y_body, -hd, hd, pal["wall_mid"])
    arch_y0 = y_plinth + 0.68 * (y_body - y_plinth)
    _add_closed_box(sub, -hw + pier_w, hw - pier_w, arch_y0, y_body, -0.55 * hd, 0.14 * hd, pal["wall_mid"])
    # Vertical gilded rib pilasters flanking the recessed arch niche
    _add_closed_box(sub, -hw + pier_w - 14.0, -hw + pier_w + 6.0, y_plinth, arch_y0, -hd - 6.0, -0.45 * hd, pal["wall_trim"])
    _add_closed_box(sub, hw - pier_w - 6.0, hw - pier_w + 14.0, y_plinth, arch_y0, -hd - 6.0, -0.45 * hd, pal["wall_trim"])

    # 3. Gold dado rail (420..436)
    _add_closed_box(sub, -hw - 4.0, hw + 4.0, y_body, y_dado, -hd - 12.0, hd + 4.0, pal["wall_trim"])

    # 4. Studded basalt frieze (436..480) with protruding burnished gold studs
    frieze_col = pal.get("wall_frieze", pal["wall_mid"])
    _add_closed_box(sub, -hw, hw, y_dado, y_frieze, -0.82 * hd, hd, frieze_col)
    n_studs = max(3, int(round(float(width_u) / 88.0)))
    stud_mid_y = 0.5 * (y_dado + y_frieze)
    stud_hy = max(6.0, 0.28 * (y_frieze - y_dado))
    for si in range(n_studs):
        sx = -hw + (si + 0.5) * (float(width_u) / n_studs)
        _add_closed_box(sub, sx - 10.0, sx + 10.0, stud_mid_y - stud_hy, stud_mid_y + stud_hy, -hd - 10.0, -0.78 * hd, pal["wall_trim"])

    # 5. Stepped overhanging cornice (480..520)
    y_corn_mid = y_frieze + 0.52 * (h - y_frieze)
    _add_closed_box(sub, -hw - 6.0, hw + 6.0, y_frieze, y_corn_mid, -hd - 14.0, hd + 8.0, pal["wall_dark"])
    _add_closed_box(sub, -hw - 10.0, hw + 10.0, y_corn_mid, h, -hd - 18.0, hd + 10.0, pal["wall_trim"])

    # Transform sub-mesh into world space
    V_s, F_s, C_s, FL_s, _ = sub.arrays()
    rad = math.radians(float(yaw_deg))
    c_r, s_r = math.cos(rad), math.sin(rad)
    cx, cy, cz = float(center[0]), float(center[1]), float(center[2])
    xr = V_s[:, 0] * c_r - V_s[:, 2] * s_r + cx
    yr = V_s[:, 1] + cy
    zr = V_s[:, 0] * s_r + V_s[:, 2] * c_r + cz
    v_off = len(mesh.V)
    for x, y, z in zip(xr, yr, zr):
        mesh.v((float(x), float(y), float(z)))
    for (a, b, c_i), col, fl in zip(F_s, C_s, FL_s):
        mesh.F.append((int(a) + v_off, int(b) + v_off, int(c_i) + v_off))
        mesh.C.append(int(col))
        mesh.FL.append(int(fl))
        mesh.PART.append("perimeter_wall")
    mesh.part = prev_part
    return mesh


def build_colonnade_pier(
    m: Mesh | None = None,
    *,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    height_u: float = 520.0,
    width_u: float = 108.0,
    palette: dict[str, int] | None = None,
) -> Mesh:
    """Build a free-standing `>= 100 u` wide gilded basalt colonnade pier (`pieces4.py` 5-tier elevation)."""
    pal = {**DEFAULT_WALL_PALETTE, **(palette or {})}
    mesh = m if m is not None else Mesh("colonnade_pier")
    prev_part = mesh.part
    mesh.part = "colonnade_pier"

    cx, cy, cz = float(center[0]), float(center[1]), float(center[2])
    hw = 0.5 * max(100.0, float(width_u))
    h = float(height_u)
    sc = h / 520.0
    y_plinth = cy + 60.0 * sc
    y_body = cy + 420.0 * sc
    y_dado = cy + 436.0 * sc
    y_frieze = cy + 480.0 * sc
    y_top = cy + h

    # Plinth (0..60)
    _add_closed_box(mesh, cx - hw * 1.12, cx + hw * 1.12, cy, y_plinth, cz - hw * 1.12, cz + hw * 1.12, pal["wall_dark"])
    # Main chamfered basalt pier shaft (60..420) + 4 gilded vertical corner ribs
    _add_closed_box(mesh, cx - hw * 0.86, cx + hw * 0.86, y_plinth, y_body, cz - hw * 0.86, cz + hw * 0.86, pal["wall_mid"])
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            _add_closed_box(
                mesh,
                cx + sx * hw * 0.78 - 7.0, cx + sx * hw * 0.78 + 7.0,
                y_plinth, y_body,
                cz + sz * hw * 0.78 - 7.0, cz + sz * hw * 0.78 + 7.0,
                pal["wall_trim"],
            )
    # Gold dado collar (420..436), studded frieze capital (436..480), overhanging gilded abacus cornice (480..520)
    _add_closed_box(mesh, cx - hw * 1.04, cx + hw * 1.04, y_body, y_dado, cz - hw * 1.04, cz + hw * 1.04, pal["wall_trim"])
    _add_closed_box(mesh, cx - hw * 0.96, cx + hw * 0.96, y_dado, y_frieze, cz - hw * 0.96, cz + hw * 0.96, pal.get("wall_frieze", pal["wall_dark"]))
    _add_closed_box(mesh, cx - hw * 1.16, cx + hw * 1.16, y_frieze, y_top, cz - hw * 1.16, cz + hw * 1.16, pal["wall_trim"])

    mesh.part = prev_part
    return mesh


def build_corner_brazier(
    m: Mesh | None = None,
    *,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    height_u: float = 240.0,
    radius_u: float = 54.0,
    palette: dict[str, int] | None = None,
) -> Mesh:
    """Build a monumental glowing corner brazier with stepped plinth, iron bowl, and layered flame tongues."""
    pal = {**DEFAULT_WALL_PALETTE, **(palette or {})}
    mesh = m if m is not None else Mesh("corner_brazier")
    prev_part = mesh.part
    mesh.part = "corner_brazier"
    cx, cy, cz = float(center[0]), float(center[1]), float(center[2])
    r = float(radius_u)
    h = float(height_u)

    # Stepped plinth + iron pedestal + flared bowl
    _add_closed_box(mesh, cx - 1.15 * r, cx + 1.15 * r, cy, cy + 0.22 * h, cz - 1.15 * r, cz + 1.15 * r, pal["wall_mid"])
    _add_closed_box(mesh, cx - 0.65 * r, cx + 0.65 * r, cy + 0.22 * h, cy + 0.68 * h, cz - 0.65 * r, cz + 0.65 * r, pal["brazier_iron"])
    _add_closed_box(mesh, cx - 1.05 * r, cx + 1.05 * r, cy + 0.68 * h, cy + 0.86 * h, cz - 1.05 * r, cz + 1.05 * r, pal["wall_trim"])

    # Glowing wavy flame tongues (smooth-shaded, 3 distinct peaks)
    mesh.part = "brazier_flame"
    for ox, oz, fh, fr in ((0.0, 0.0, 0.42 * h, 0.55 * r), (-0.35 * r, 0.20 * r, 0.28 * h, 0.32 * r), (0.32 * r, -0.18 * r, 0.30 * h, 0.34 * r)):
        base_y = cy + 0.85 * h
        ring = mesh.vs([
            (cx + ox + fr * math.cos(2.0 * math.pi * k / 6), base_y, cz + oz + fr * math.sin(2.0 * math.pi * k / 6))
            for k in range(6)
        ])
        tip = mesh.v((cx + ox * 0.7, base_y + fh, cz + oz * 0.7))
        bot = mesh.v((cx + ox, base_y - 2.0, cz + oz))
        for k in range(6):
            kn = (k + 1) % 6
            mesh.tri(ring[k], ring[kn], tip, pal["brazier_flame"], ("from", (cx + ox, base_y, cz + oz)))
            mesh.tri(ring[kn], ring[k], bot, pal["brazier_flame"], (0.0, -1.0, 0.0))

    mesh.part = prev_part
    return mesh


def build_beveled_flagstone_floor(
    m: Mesh | None = None,
    *,
    arena_tiles: int = 24,
    dais_radius_tiles: float = 4.5,
    rings: int = 5,
    grout_gap_u: float = 5.0,
    gold_rim_height_u: float = 22.0,
    collar_blocks: int = 36,
    border_walk_height_u: float = 28.0,
    wear_stains: int = 40,
    seed: int = 42,
    palette: dict[str, int] | None = None,
) -> Mesh:
    """Build Fable `floor4.py` beveled dark-grout stone arena flooring.

    Includes every `lair-04` floor craft element:
      - `gap = 5 u` dark grout (`L=10..12`) recessed seams around every individual beveled stone cell
        (each stone carries its own beveled grout skirt so OSRS centroid depth-sorting never overpaints stones!).
      - Randomized per-stone dark slate lightness spread (`L=18..26`) in concentric courses with
        ivory/brass keystones at cardinal/intercardinal axes.
      - Plain calm opposite-hue central boss combat disc encircled by a **raised `22 u` burnished gold rim**
        and a **`36`-block alternating stepped collar**.
      - **Gold-edged royal carpet lane** leading from the South entry up to the central combat disc.
      - **`40` dark wear stains** weathered across the outer flagstone courses.
      - **Raised `28 u` perimeter border walk** along the N/E/W perimeter edges.
    """
    pal = {**DEFAULT_WALL_PALETTE, **(palette or {})}
    mesh = m if m is not None else Mesh("beveled_flagstone_floor")
    prev_part = mesh.part
    rng = np.random.default_rng(int(seed))

    half_u = 0.5 * float(arena_tiles) * TILE_U
    dais_r = float(dais_radius_tiles) * TILE_U
    border_w = min(160.0, max(96.0, 0.14 * half_u))
    outer_r = max(dais_r + 140.0, half_u - border_w)
    gap = max(2.0, float(grout_gap_u))
    rim_h = float(gold_rim_height_u)
    grout_col = pal["floor_grout"]
    grout_h, grout_s, _ = unpack(grout_col)
    n_col = max(12, int(collar_blocks))

    def _add_beveled_arc_cell(
        r_in: float,
        r_out: float,
        a0: float,
        a1: float,
        y_base: float,
        y_top: float,
        top_col: int,
        skirt_col: int,
        *,
        bevel_u: float = 3.0,
    ) -> None:
        r_mid = 0.5 * (r_in + r_out)
        da_gap = (0.5 * gap) / max(r_mid, 32.0)
        da_bev = bevel_u / max(r_mid, 32.0)
        ri_b = r_in + 0.5 * gap
        ro_b = r_out - 0.5 * gap
        ai_b = a0 + da_gap
        ao_b = a1 - da_gap
        if ro_b <= ri_b + 4.0 or ao_b <= ai_b + 0.01:
            return
        ri_t = min(ri_b + bevel_u, 0.5 * (ri_b + ro_b) - 1.0)
        ro_t = max(ro_b - bevel_u, 0.5 * (ri_b + ro_b) + 1.0)
        ai_t = min(ai_b + da_bev, 0.5 * (ai_b + ao_b) - 0.002)
        ao_t = max(ao_b - da_bev, 0.5 * (ai_b + ao_b) + 0.002)

        b_pts = [
            (ri_b * math.cos(ai_b), y_base, ri_b * math.sin(ai_b)),
            (ro_b * math.cos(ai_b), y_base, ro_b * math.sin(ai_b)),
            (ro_b * math.cos(ao_b), y_base, ro_b * math.sin(ao_b)),
            (ri_b * math.cos(ao_b), y_base, ri_b * math.sin(ao_b)),
        ]
        t_pts = [
            (ri_t * math.cos(ai_t), y_top, ri_t * math.sin(ai_t)),
            (ro_t * math.cos(ai_t), y_top, ro_t * math.sin(ai_t)),
            (ro_t * math.cos(ao_t), y_top, ro_t * math.sin(ao_t)),
            (ri_t * math.cos(ao_t), y_top, ri_t * math.sin(ao_t)),
        ]
        vb = mesh.vs(b_pts)
        vt = mesh.vs(t_pts)
        # Top stone face
        mesh.quad(vt[0], vt[1], vt[2], vt[3], top_col, (0.0, 1.0, 0.0))
        # 4 dark grout chamfer skirts (outward-facing so stones never clip or z-fight with the grout bed)
        cen = (
            0.25 * sum(p[0] for p in t_pts),
            0.5 * (y_base + y_top),
            0.25 * sum(p[2] for p in t_pts),
        )
        for k in range(4):
            kn = (k + 1) % 4
            mesh.quad(vb[k], vb[kn], vt[kn], vt[k], skirt_col, ("from", cen))

    # 1. Dark grout foundation bed (y = -14..0, L=10..12)
    mesh.part = "floor_grout_bed"
    _add_closed_box(mesh, -half_u, half_u, -14.0, 0.0, -half_u, half_u, grout_col)

    # 2. Plain calm opposite-hue central boss combat disc + raised 22u gold rim (>= 16u stepped 3D relief!)
    mesh.part = "boss_dais"
    n_dais = n_col
    dais_inner_r = dais_r * 0.92
    dais_inner_y = min(14.0, max(2.0, rim_h - 8.0))
    center_top = mesh.v((0.0, dais_inner_y, 0.0))
    dais_ring = mesh.vs([
        (dais_inner_r * math.cos(2.0 * math.pi * k / n_dais), dais_inner_y, dais_inner_r * math.sin(2.0 * math.pi * k / n_dais))
        for k in range(n_dais)
    ])
    rim_in_t = mesh.vs([
        (dais_inner_r * math.cos(2.0 * math.pi * k / n_dais), rim_h, dais_inner_r * math.sin(2.0 * math.pi * k / n_dais))
        for k in range(n_dais)
    ])
    rim_out_t = mesh.vs([
        (dais_r * math.cos(2.0 * math.pi * k / n_dais), rim_h, dais_r * math.sin(2.0 * math.pi * k / n_dais))
        for k in range(n_dais)
    ])
    rim_out_b = mesh.vs([
        ((dais_r + 6.0) * math.cos(2.0 * math.pi * k / n_dais), 0.0, (dais_r + 6.0) * math.sin(2.0 * math.pi * k / n_dais))
        for k in range(n_dais)
    ])
    for k in range(n_dais):
        kn = (k + 1) % n_dais
        mesh.tri(center_top, dais_ring[k], dais_ring[kn], pal["dais_plain"], (0.0, 1.0, 0.0))
        mesh.quad(dais_ring[k], dais_ring[kn], rim_in_t[kn], rim_in_t[k], pal["dais_kerb"], ("from", (0.0, rim_h, 0.0)))
        mesh.quad(rim_in_t[k], rim_in_t[kn], rim_out_t[kn], rim_out_t[k], pal["dais_kerb"], (0.0, 1.0, 0.0))
        mesh.quad(rim_out_t[k], rim_out_t[kn], rim_out_b[kn], rim_out_b[k], grout_col, ("axis", (0.0, 0.0, 0.0), (0.0, 1.0, 0.0)))

    # 3. 36-block alternating stepped collar outside the gold rim
    mesh.part = "stepped_collar"
    collar_r0 = dais_r + 6.0
    collar_r1 = collar_r0 + 72.0
    y_col_hi = min(16.0, max(2.0, rim_h - 6.0))
    y_col_lo = min(11.0, max(1.0, rim_h - 11.0))
    for k in range(n_col):
        a0 = 2.0 * math.pi * k / n_col
        a1 = 2.0 * math.pi * (k + 1) / n_col
        is_hi = (k % 2 == 0)
        y_col = y_col_hi if is_hi else y_col_lo
        col_c = pal["floor_mid"] if is_hi else pal["floor_dark"]
        _add_beveled_arc_cell(collar_r0, collar_r1, a0, a1, 0.0, y_col, col_c, grout_col, bevel_u=3.0)

    # 4. Concentric beveled stone courses with randomized slate spread (L=18..26) & ivory/brass keystones
    mesh.part = "beveled_flagstones"
    n_rings = max(2, int(rings))
    r_edges = np.linspace(collar_r1 + 4.0, outer_r, n_rings + 1)
    stone_h, stone_s, _ = unpack(pal["floor_mid"])
    for ri in range(n_rings):
        r0, r1 = float(r_edges[ri]), float(r_edges[ri + 1])
        r_mid = 0.5 * (r0 + r1)
        n_cells = max(12, min(32, int(round((2.0 * math.pi * r_mid) / 145.0))))
        # Stagger courses like real cut masonry
        phase = (math.pi / n_cells) if (ri % 2 == 1) else 0.0
        for ci in range(n_cells):
            a0 = phase + 2.0 * math.pi * ci / n_cells
            a1 = phase + 2.0 * math.pi * (ci + 1) / n_cells
            a_mid = 0.5 * (a0 + a1)
            # Cardinal / intercardinal ivory-brass keystone markers on alternating rings
            deg = (math.degrees(a_mid) % 360.0)
            is_keystone = (ri in (0, n_rings - 1)) and any(abs(((deg - tgt + 180.0) % 360.0) - 180.0) < (180.0 / n_cells) for tgt in (0.0, 90.0, 180.0, 270.0))
            if is_keystone:
                c_stone = pal["keystone"]
                y_stone = 9.0
            else:
                # Randomized per-stone dark slate spread L=18..26 (with occasional deep L=16 slate)
                l_stone = int(rng.integers(18, 27)) if ((ri + ci) % 3 != 0) else int(rng.integers(15, 20))
                c_stone = pack(stone_h, stone_s, l_stone)
                y_stone = float(6.0 + (ci % 2) * 1.5)
            sk_l = int(rng.integers(10, 13))
            _add_beveled_arc_cell(r0, r1, a0, a1, 0.0, y_stone, c_stone, pack(grout_h, grout_s, sk_l), bevel_u=3.0)

    # 5. Gold-edged diamond-inlaid royal carpet lane leading from South (-Z) entry to the central stepped collar
    mesh.part = "royal_carpet"
    z_carp_s = -half_u + 72.0
    z_carp_n = -(collar_r1 + 6.0)
    if z_carp_n > z_carp_s + 48.0:
        carp_hw = min(96.0, 0.14 * half_u)
        trim_w = 18.0
        _add_closed_box(mesh, -carp_hw + trim_w, carp_hw - trim_w, 0.0, 10.0, z_carp_s, z_carp_n, pal["carpet_main"])
        _add_closed_box(mesh, -carp_hw, -carp_hw + trim_w, 0.0, 11.0, z_carp_s, z_carp_n, pal["carpet_trim"])
        _add_closed_box(mesh, carp_hw - trim_w, carp_hw, 0.0, 11.0, z_carp_s, z_carp_n, pal["carpet_trim"])
        # Gilded diamond inlays along the royal carpet centerline
        n_diam = max(2, min(5, int((z_carp_n - z_carp_s) // 130.0)))
        d_rad = min(28.0, 0.36 * (carp_hw - trim_w))
        for di in range(n_diam):
            zc = z_carp_s + (di + 0.5) * (z_carp_n - z_carp_s) / n_diam
            d_pts = mesh.vs([
                (0.0, 11.2, zc - d_rad),
                (d_rad, 11.2, zc),
                (0.0, 11.2, zc + d_rad),
                (-d_rad, 11.2, zc),
            ])
            mesh.quad(d_pts[0], d_pts[1], d_pts[2], d_pts[3], pal["carpet_trim"], (0.0, 1.0, 0.0))

    # 6. 40 deterministic dark wear stains across the outer flagstone courses
    mesh.part = "wear_stains"
    n_stains = max(0, int(wear_stains))
    for _ in range(n_stains):
        rad_s = float(rng.uniform(collar_r1 + 18.0, max(collar_r1 + 24.0, outer_r - 24.0)))
        ang_s = float(rng.uniform(0.0, 2.0 * math.pi))
        sx = rad_s * math.cos(ang_s)
        sz = rad_s * math.sin(ang_s)
        # Keep royal carpet lane clean
        if sz < -(collar_r1 + 6.0) and abs(sx) < 110.0:
            ang_s += 0.7
            sx = rad_s * math.cos(ang_s)
            sz = rad_s * math.sin(ang_s)
        sr = float(rng.uniform(16.0, 34.0))
        stain_col = pack(grout_h, grout_s, int(rng.integers(10, 13)))
        pts_s = mesh.vs([
            (sx + sr * math.cos(2.0 * math.pi * k / 5), 8.2, sz + sr * math.sin(2.0 * math.pi * k / 5))
            for k in range(5)
        ])
        for k in range(1, 4):
            mesh.tri(pts_s[0], pts_s[k], pts_s[k + 1], stain_col, (0.0, 1.0, 0.0))

    # 7. Raised 28u perimeter border walk along N/E/W perimeter edges
    if float(border_walk_height_u) > 0.0:
        mesh.part = "perimeter_border_walk"
        bw_h = float(border_walk_height_u)
        # North (+Z), East (+X), West (-X) raised walkways + burnished gold inner lip
        _add_closed_box(mesh, -half_u, half_u, 0.0, bw_h, half_u - border_w, half_u, pal["wall_dark"])
        _add_closed_box(mesh, half_u - border_w, half_u, 0.0, bw_h, -half_u + 80.0, half_u - border_w, pal["wall_dark"])
        _add_closed_box(mesh, -half_u, -half_u + border_w, 0.0, bw_h, -half_u + 80.0, half_u - border_w, pal["wall_dark"])
        _add_closed_box(mesh, -half_u + border_w, half_u - border_w, bw_h - 6.0, bw_h + 2.0, half_u - border_w - 10.0, half_u - border_w, pal["wall_trim"])

    mesh.part = prev_part
    return mesh


def build_boss_dais_and_radial_floor(
    m: Mesh | None = None,
    *,
    arena_tiles: int = 24,
    dais_radius_tiles: float = 4.5,
    rings: int = 5,
    sectors: int = 16,
    palette: dict[str, int] | None = None,
) -> Mesh:
    """Build a plain calm opposite-hue central boss dais surrounded by concentric radial masonry courses."""
    pal = {**DEFAULT_WALL_PALETTE, **(palette or {})}
    mesh = m if m is not None else Mesh("lair_floor")
    prev_part = mesh.part

    half_u = 0.5 * float(arena_tiles) * TILE_U
    dais_r = float(dais_radius_tiles) * TILE_U
    outer_r = half_u * 0.96

    # 1. Plain calm opposite-hue central boss dais (zero busy pattern inside boss footprint!)
    mesh.part = "boss_dais"
    n_sec = max(8, int(sectors))
    center_top = mesh.v((0.0, 14.0, 0.0))
    dais_inner = mesh.vs([(dais_r * 0.92 * math.cos(2.0 * math.pi * k / n_sec), 14.0, dais_r * 0.92 * math.sin(2.0 * math.pi * k / n_sec)) for k in range(n_sec)])
    dais_kerb_t = mesh.vs([(dais_r * math.cos(2.0 * math.pi * k / n_sec), 22.0, dais_r * math.sin(2.0 * math.pi * k / n_sec)) for k in range(n_sec)])
    dais_kerb_b = mesh.vs([(dais_r * 1.04 * math.cos(2.0 * math.pi * k / n_sec), 2.0, dais_r * 1.04 * math.sin(2.0 * math.pi * k / n_sec)) for k in range(n_sec)])
    for k in range(n_sec):
        kn = (k + 1) % n_sec
        mesh.tri(center_top, dais_inner[k], dais_inner[kn], pal["dais_plain"], (0.0, 1.0, 0.0))
        mesh.quad(dais_inner[k], dais_inner[kn], dais_kerb_t[kn], dais_kerb_t[k], pal["dais_kerb"], (0.0, 1.0, 0.0))
        mesh.quad(dais_kerb_t[k], dais_kerb_t[kn], dais_kerb_b[kn], dais_kerb_b[k], pal["floor_grout"], ("axis", (0.0, 0.0, 0.0), (0.0, 1.0, 0.0)))

    # 2. Concentric radial masonry courses outside the dais
    mesh.part = "radial_floor"
    r_edges = np.linspace(dais_r * 1.04, outer_r, max(2, int(rings)) + 1)
    for ri in range(len(r_edges) - 1):
        r0, r1 = float(r_edges[ri]), float(r_edges[ri + 1])
        ring0 = mesh.vs([(r0 * math.cos(2.0 * math.pi * k / n_sec), 2.0, r0 * math.sin(2.0 * math.pi * k / n_sec)) for k in range(n_sec)])
        ring1 = mesh.vs([(r1 * math.cos(2.0 * math.pi * k / n_sec), 2.0, r1 * math.sin(2.0 * math.pi * k / n_sec)) for k in range(n_sec)])
        for k in range(n_sec):
            kn = (k + 1) % n_sec
            col = pal["floor_mid"] if ((ri + k) % 2 == 0) else pal["floor_dark"]
            mesh.quad(ring0[k], ring0[kn], ring1[kn], ring1[k], col, (0.0, 1.0, 0.0))

    # 3. Outer square combat skirt framing up to perimeter walls
    _add_closed_box(mesh, -half_u, half_u, -16.0, 0.0, -half_u, half_u, pal["floor_grout"])
    mesh.part = prev_part
    return mesh


def build_perimeter_walls_open_south(
    m: Mesh | None = None,
    *,
    arena_tiles: int = 24,
    wall_height_u: float = 520.0,
    south_rim_height_u: float = 64.0,
    bays_per_side: int = 4,
    include_colonnade_piers: bool = True,
    palette: dict[str, int] | None = None,
) -> Mesh:
    """Assemble monumental `520 u` (`>= 480 u`) N/E/W dark basalt perimeter walls + free-standing gilded colonnade piers + 4 glowing corner braziers, keeping South rim `<= 96 u` open."""
    pal = {**DEFAULT_WALL_PALETTE, **(palette or {})}
    mesh = m if m is not None else Mesh("lair_perimeter")
    half_u = 0.5 * float(arena_tiles) * TILE_U
    bay_w = (2.0 * half_u) / max(1, int(bays_per_side))
    rim_h = min(96.0, float(south_rim_height_u))

    # North (+Z), East (+X), West (-X) full-height 520u dark basalt gothic bays
    for bi in range(int(bays_per_side)):
        offset = -half_u + (bi + 0.5) * bay_w
        build_gothic_wall_bay(mesh, center=(offset, 0.0, half_u - 48.0), width_u=bay_w, height_u=wall_height_u, yaw_deg=0.0, palette=pal)
        build_gothic_wall_bay(mesh, center=(half_u - 48.0, 0.0, offset), width_u=bay_w, height_u=wall_height_u, yaw_deg=-90.0, palette=pal)
        build_gothic_wall_bay(mesh, center=(-half_u + 48.0, 0.0, offset), width_u=bay_w, height_u=wall_height_u, yaw_deg=90.0, palette=pal)

    # Free-standing gilded colonnade piers seated inside the N/E/W perimeter border walk
    if include_colonnade_piers:
        col_inset = half_u - 168.0
        for bi in range(1, int(bays_per_side)):
            pos = -half_u + bi * bay_w
            build_colonnade_pier(mesh, center=(pos, 0.0, col_inset), height_u=wall_height_u, width_u=104.0, palette=pal)
            if pos > -half_u + 220.0:
                build_colonnade_pier(mesh, center=(col_inset, 0.0, pos), height_u=wall_height_u, width_u=104.0, palette=pal)
                build_colonnade_pier(mesh, center=(-col_inset, 0.0, pos), height_u=wall_height_u, width_u=104.0, palette=pal)

    # Low camera-clear South rim parapet (strictly <= 96u)
    prev_part = mesh.part
    mesh.part = "south_rim"
    _add_closed_box(mesh, -half_u, half_u, 0.0, rim_h, -half_u, -half_u + 64.0, pal["wall_dark"])
    mesh.part = prev_part

    # 4 corner glowing braziers inside the perimeter
    inset_u = half_u - 216.0
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            build_corner_brazier(mesh, center=(sx * inset_u, 0.0, sz * inset_u), palette=pal)
    return mesh


def split_arena_into_chunks(
    V: np.ndarray,
    F: np.ndarray,
    C: np.ndarray,
    *,
    chunk_tiles: int = 8,
    y_up: bool = True,
    render_types: np.ndarray | None = None,
) -> dict[str, Any]:
    """Split arena mesh `(V, F, C)` cleanly into `<= 8x8`-tile (`<= 1024u x 1024u`) TSPS chunks.

    Every triangle is assigned to the chunk containing its XZ centroid so 100% of faces (including
    low perimeter walls) are preserved with zero loss.
    """
    V_arr = np.asarray(V, dtype=np.float64).reshape(-1, 3)
    F_arr = np.asarray(F, dtype=np.int64).reshape(-1, 3)
    C_arr = np.asarray(C, dtype=np.int64).reshape(-1)
    RT_arr = np.zeros(len(F_arr), dtype=np.int64) if render_types is None else np.asarray(render_types, dtype=np.int64).reshape(-1)
    if len(F_arr) == 0:
        return {"ok": False, "error": "Empty arena mesh", "chunks": []}

    chunk_u = float(max(1, min(8, int(chunk_tiles)))) * TILE_U
    cen = V_arr[F_arr].mean(axis=1)
    x_min = float(V_arr[:, 0].min())
    z_min = float(V_arr[:, 2].min())

    buckets: dict[tuple[int, int], list[int]] = {}
    for fi in range(len(F_arr)):
        cx = int(math.floor((float(cen[fi, 0]) - x_min) / chunk_u))
        cz = int(math.floor((float(cen[fi, 2]) - z_min) / chunk_u))
        buckets.setdefault((cx, cz), []).append(fi)

    tri_all = V_arr[F_arr]
    total_area = float(0.5 * np.linalg.norm(np.cross(tri_all[:, 1] - tri_all[:, 0], tri_all[:, 2] - tri_all[:, 0]), axis=1).sum())
    chunks_out: list[dict[str, Any]] = []
    preserved_area = 0.0

    for (cx, cz), fis in sorted(buckets.items()):
        F_sub = F_arr[fis]
        C_sub = C_arr[fis]
        RT_sub = RT_arr[fis]
        used = np.unique(F_sub)
        rm = -np.ones(len(V_arr), dtype=np.int64)
        rm[used] = np.arange(len(used), dtype=np.int64)
        V_sub = V_arr[used]
        F_loc = rm[F_sub]
        tri_s = V_sub[F_loc]
        preserved_area += float(0.5 * np.linalg.norm(np.cross(tri_s[:, 1] - tri_s[:, 0], tri_s[:, 2] - tri_s[:, 0]), axis=1).sum())
        span_x = float(V_sub[:, 0].max() - V_sub[:, 0].min())
        span_z = float(V_sub[:, 2].max() - V_sub[:, 2].min())
        V_cache = np.column_stack([V_sub[:, 0], -V_sub[:, 1], V_sub[:, 2]]) if y_up else V_sub
        chunks_out.append({
            "chunk_id": f"chunk_{cx}_{cz}",
            "grid": [cx, cz],
            "tris": int(len(F_loc)),
            "verts": int(len(V_sub)),
            "span_tiles": [round(span_x / TILE_U, 2), round(span_z / TILE_U, 2)],
            "V_cache": V_cache,
            "F": F_loc,
            "C": C_sub,
            "render_types": RT_sub,
        })

    area_ratio = preserved_area / max(total_area, 1e-9)
    max_chunk_tris = max((c["tris"] for c in chunks_out), default=0)
    return {
        "ok": bool(area_ratio >= 0.99 and max_chunk_tris <= 9500 and len(chunks_out) <= 40),
        "chunk_count": len(chunks_out),
        "chunk_tiles": int(chunk_tiles),
        "max_chunk_tris": max_chunk_tris,
        "preserved_area_ratio": round(area_ratio, 5),
        "chunks": chunks_out,
    }


def check_camera_sightline_occlusion(
    V: np.ndarray,
    F: np.ndarray,
    *,
    combat_half_tiles: float = 7.5,
    max_south_rim_u: float = 96.0,
    overhead_y_min_u: float = 220.0,
    y_up: bool = True,
) -> dict[str, Any]:
    """Verify `0` overhead roof occlusion over walkable combat tiles and camera-clear south rim (`<= 96u`)."""
    V_arr = np.asarray(V, dtype=np.float64).reshape(-1, 3)
    F_arr = np.asarray(F, dtype=np.int64).reshape(-1, 3)
    if len(F_arr) == 0:
        return {"gate": "camera_sightline_occlusion", "ok": False, "error": "Empty mesh"}

    Vy = V_arr[:, 1] if y_up else -V_arr[:, 1]
    cen = V_arr[F_arr].mean(axis=1)
    cen_y = Vy[F_arr].mean(axis=1)
    tri_n = np.cross(V_arr[F_arr[:, 1]] - V_arr[F_arr[:, 0]], V_arr[F_arr[:, 2]] - V_arr[F_arr[:, 0]])
    nlen = np.linalg.norm(tri_n, axis=1)
    ny = (tri_n[:, 1] if y_up else -tri_n[:, 1]) / np.maximum(nlen, 1e-9)

    half_u = float(combat_half_tiles) * TILE_U
    # Overhead roof faces: horizontal-ish (|ny| > 0.55) situated above walkable combat floor
    in_combat_xz = (np.abs(cen[:, 0]) < half_u * 0.92) & (np.abs(cen[:, 2]) < half_u * 0.92)
    roof_faces = in_combat_xz & (cen_y >= float(overhead_y_min_u)) & (np.abs(ny) > 0.55)
    roof_count = int(roof_faces.sum())

    # South camera-side rim wall height (z < -half_u within the south sightline corridor |x| < half_u * 0.92,
    # excluding full-height East/West perimeter walls & corner pillars at |x| >= half_u)
    south_mask = (V_arr[:, 2] < -half_u) & (np.abs(V_arr[:, 0]) < half_u * 0.92)
    south_rim_max_y = float(Vy[south_mask].max()) if south_mask.any() else 0.0
    south_ok = south_rim_max_y <= float(max_south_rim_u) + 1e-6

    checks = {
        "zero_roof_occlusion_over_combat": roof_count == 0,
        "south_rim_clear_for_camera": south_ok,
    }
    return {
        "gate": "camera_sightline_occlusion",
        "ok": all(checks.values()),
        "roof_occluding_faces": roof_count,
        "south_rim_max_height_u": round(south_rim_max_y, 2),
        "max_south_rim_u": float(max_south_rim_u),
        "checks": checks,
    }


def _mean_luma_from_hsl_or_img(src: Sequence[int] | np.ndarray | str | Path) -> float:
    if isinstance(src, (str, Path)):
        with Image.open(src) as im:
            arr = np.asarray(im.convert("RGB"), dtype=np.float64)
        luma = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
        return float(luma.mean())
    arr = np.asarray(src, dtype=np.int64).reshape(-1)
    if len(arr) == 0:
        return 0.0
    lums = []
    for c in arr:
        r, g, b = osrs_codec.rs2_hsl_to_rgb(int(c))
        lums.append(0.2126 * r + 0.7152 * g + 0.0722 * b)
    return float(np.mean(lums))


def check_brightness_hierarchy(
    edge_colors_or_png: Sequence[int] | np.ndarray | str | Path,
    floor_colors_or_png: Sequence[int] | np.ndarray | str | Path,
    boss_colors_or_png: Sequence[int] | np.ndarray | str | Path,
    *,
    allow_dark_boss_inversion: bool = False,
) -> dict[str, Any]:
    """Verify Fable's `edge < floor < boss` luma brightness hierarchy (room quieter than the boss!)."""
    l_edge = _mean_luma_from_hsl_or_img(edge_colors_or_png)
    l_floor = _mean_luma_from_hsl_or_img(floor_colors_or_png)
    l_boss = _mean_luma_from_hsl_or_img(boss_colors_or_png)

    edge_lt_floor = l_edge < l_floor
    floor_lt_boss = l_floor < l_boss
    if allow_dark_boss_inversion and l_boss < 45.0:
        # Dark boss on calm lighter dais: perimeter walls must still be darker than floor, boss separates >= 10 luma
        ok = edge_lt_floor and (abs(l_floor - l_boss) >= 10.0)
    else:
        ok = edge_lt_floor and floor_lt_boss
    return {
        "gate": "lair_brightness_hierarchy",
        "ok": bool(ok),
        "edge_luma": round(l_edge, 2),
        "floor_luma": round(l_floor, 2),
        "boss_luma": round(l_boss, 2),
        "hierarchy_order": "edge < floor < boss" if (edge_lt_floor and floor_lt_boss) else "out_of_order",
        "checks": {
            "edge_darker_than_floor": edge_lt_floor,
            "floor_quieter_than_boss": floor_lt_boss or (allow_dark_boss_inversion and l_boss < 45.0 and abs(l_floor - l_boss) >= 10.0),
        },
    }


def compose_hero_prop_tournament_sheet(
    prop_candidates: dict[str, str | Path] | Sequence[tuple[str, str | Path]],
    out_png: str | Path,
    *,
    min_props: int = 6,
    cols: int = 3,
    pad: int = 10,
    tile_size: tuple[int, int] = (240, 240),
) -> dict[str, Any]:
    """Compose an isolated hero-prop tournament contact sheet (`>= 6` props BEFORE room assembly `r01`)."""
    items = list(prop_candidates.items()) if isinstance(prop_candidates, dict) else list(prop_candidates)
    if len(items) < int(min_props):
        return {
            "ok": False,
            "error": f"Isolated hero-prop tournament requires >= {min_props} distinct hero prop candidates before room assembly; got {len(items)}.",
            "candidate_count": len(items),
        }

    tiles: list[tuple[str, Image.Image]] = []
    for name, raw_p in items:
        p = Path(raw_p)
        if not p.is_file():
            return {"ok": False, "error": f"Missing hero prop file for '{name}': {p}"}
        if p.suffix.lower() in (".png", ".bmp", ".jpg", ".jpeg", ".webp"):
            with Image.open(p) as im:
                tiles.append((str(name), im.convert("RGB").copy()))
        else:
            m = osrs_codec.decode_model(p.read_bytes())
            arr = osrs_renderer.render_model_array(
                m, yaw_deg=35.0, pitch_deg=18.0, width=int(tile_size[0]), height=int(tile_size[1]), bg_rgb=(26, 30, 36)
            )
            tiles.append((str(name), Image.fromarray(arr, "RGB")))

    cw = max(im.width for _, im in tiles)
    ch = max(im.height for _, im in tiles)
    n_cols = max(1, min(int(cols), len(tiles)))
    n_rows = int(math.ceil(len(tiles) / float(n_cols)))
    hdr_h = 24
    sheet = Image.new("RGB", (n_cols * cw + (n_cols + 1) * pad, n_rows * (ch + hdr_h) + (n_rows + 1) * pad), (20, 24, 30))
    dr = ImageDraw.Draw(sheet)
    for idx, (lbl, im) in enumerate(tiles):
        r, c = idx // n_cols, idx % n_cols
        x0 = pad + c * (cw + pad)
        y0 = pad + r * (ch + hdr_h + pad)
        dr.text((x0 + 4, y0 + 4), lbl, fill=(235, 224, 188))
        sheet.paste(im, (x0 + (cw - im.width) // 2, y0 + hdr_h + (ch - im.height) // 2))

    dst = Path(out_png)
    dst.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(dst)
    return {
        "ok": True,
        "out_png": str(dst),
        "candidate_count": len(tiles),
        "candidates": [lbl for lbl, _ in tiles],
        "dimensions": [sheet.width, sheet.height],
    }


def audit_lair_surface_richness(
    chunk_bins: Sequence[str | Path | dict[str, Any]] | str | Path | Mesh,
    *,
    max_floor_wall_p25_L: float = 26.0,
    max_floor_median_L: float = 24.0,
    max_floor_p10_L: float = 14.0,
    max_wall_median_L: float = 28.0,
    min_floor_stone_tones: int = 3,
    min_floor_tone_contrast_L: float = 4.0,
    min_perimeter_wall_height_u: float = 480.0,
    min_warm_accent_share: float = 0.03,
    min_dais_rim_height_u: float = 16.0,
    y_up: bool | None = None,
) -> dict[str, Any]:
    """Audit lair monumental wall height (`>= 480 u`, `520 u` recommended), dark basalt walls (`L=11..23`, never pale lavender-grey `L > 28`), true dark gothic floor (`median_L <= 24`, `p10_L <= 14`), warm-vs-cool architectural contrast (`>= 3%`), 3D stepped dais relief (`>= 16 u`), & multi-tone beveled flagstones (v7.5-frozen).

    Verifies Fable `lair-04` (`pieces4.py` + `floor4.py`) standards:
      1. Monumental Wall Height Gate: perimeter wall geometry reaches `>= 480 u` (`520 u` recommended).
      2. Dark basalt walls: vertical masonry `wall_median_L <= 28.0` (target `L=11..23`, banning pale lavender-grey walls `L > 28`!).
      3. Dark-grounded raid stone: floor/wall area-weighted `p25_L <= 26`.
      4. True dark gothic raid floor: floor unlit area-weighted `median_L <= 24.0` and dark beveled grout seams `p10_L <= 14.0`.
      5. Multi-tone alternating beveled radial/checkerboard flagstones: `>= 3` distinct stone tones with `>= 4` L-step contrast.
      6. Visible warm-vs-cool architectural contrast (`warm_accent_share >= 0.03` — gold rims, gilded niches/ark, blazing orange braziers with `H in 4..11, S >= 4, L >= 36`, banning cold monochrome dim grey/blue rooms!).
      7. True 3D stepped dais relief (`dais_rim_height_u >= 16 u`, banning sticker-flat flush floor discs!).
    """
    if isinstance(chunk_bins, Mesh):
        V_m, F_m, C_m, _, _ = chunk_bins.arrays()
        items: list[dict[str, Any]] = [{"V": V_m, "F": F_m, "C": C_m, "_y_up": True}]
    elif isinstance(chunk_bins, (str, Path)):
        items = [{"_path": Path(chunk_bins)}]
    else:
        items = []
        for entry in chunk_bins:
            if isinstance(entry, (str, Path)):
                items.append({"_path": Path(entry)})
            elif isinstance(entry, dict):
                items.append(entry)
            elif isinstance(entry, Mesh):
                V_m, F_m, C_m, _, _ = entry.arrays()
                items.append({"V": V_m, "F": F_m, "C": C_m, "_y_up": True})

    if not items:
        return {"gate": "lair_surface_richness", "ok": False, "error": "No lair chunk bins provided."}

    loaded_chunks: list[tuple[np.ndarray, np.ndarray, np.ndarray, bool, bool]] = []
    for item in items:
        is_yup = bool(y_up) if y_up is not None else bool(item.get("_y_up", False))
        from_bin = "_path" in item
        if from_bin:
            p = Path(item["_path"])
            if not p.is_file():
                return {"gate": "lair_surface_richness", "ok": False, "error": f"Missing lair chunk bin: {p}"}
            m = osrs_codec.decode_model(p.read_bytes())
            V = np.asarray(m["vertices"], dtype=np.float64).reshape(-1, 3)
            F = np.asarray(m["faces"], dtype=np.int64).reshape(-1, 3)
            C = np.asarray(m["colors"], dtype=np.int64).reshape(-1)
            is_yup = False if y_up is None else bool(y_up)
        else:
            V = np.asarray(item.get("V_cache", item.get("V", item.get("vertices", []))), dtype=np.float64).reshape(-1, 3)
            F = np.asarray(item.get("F", item.get("faces", [])), dtype=np.int64).reshape(-1, 3)
            C = np.asarray(item.get("C", item.get("colors", [])), dtype=np.int64).reshape(-1)
            if "V_cache" in item and y_up is None:
                is_yup = False
        if len(V) == 0 or len(F) == 0 or len(C) != len(F):
            continue
        loaded_chunks.append((V, F, C, is_yup, from_bin))

    if not loaded_chunks:
        return {"gate": "lair_surface_richness", "ok": False, "error": "No valid lair geometry found across chunks."}

    global_y_lo = min(float((V[:, 1] if is_yup else -V[:, 1]).min()) for V, _, _, is_yup, _ in loaded_chunks)
    global_y_hi = max(float((V[:, 1] if is_yup else -V[:, 1]).max()) for V, _, _, is_yup, _ in loaded_chunks)
    global_x_lo = min(float(V[:, 0].min()) for V, _, _, _, _ in loaded_chunks)
    global_x_hi = max(float(V[:, 0].max()) for V, _, _, _, _ in loaded_chunks)
    global_z_lo = min(float(V[:, 2].min()) for V, _, _, _, _ in loaded_chunks)
    global_z_hi = max(float(V[:, 2].max()) for V, _, _, _, _ in loaded_chunks)
    global_cx = 0.5 * (global_x_lo + global_x_hi)
    global_cz = 0.5 * (global_z_lo + global_z_hi)
    global_half_xz = max(0.5 * max(global_x_hi - global_x_lo, global_z_hi - global_z_lo), 1.0)
    global_y_span = max(global_y_hi - global_y_lo, 1.0)
    # Keep floor deck cap tight (<= +36u above deck base) so y=60+ wall plinth tops aren't miscounted as floor!
    floor_y_cap = global_y_lo + min(36.0, max(24.0, 0.14 * global_y_span))
    dais_y_cap = global_y_lo + min(64.0, max(48.0, 0.22 * global_y_span))

    floor_Ls: list[np.ndarray] = []
    floor_Hs: list[np.ndarray] = []
    floor_Ws: list[np.ndarray] = []
    floor_Ys: list[np.ndarray] = []
    floor_Rs: list[np.ndarray] = []
    dais_max_Ys: list[float] = []
    wall_Ls: list[np.ndarray] = []
    wall_Hs: list[np.ndarray] = []
    wall_Ws: list[np.ndarray] = []
    all_Ls: list[np.ndarray] = []
    all_Ws: list[np.ndarray] = []
    wall_top_y = float("-inf")
    wall_bot_y = float("inf")
    warm_area = 0.0
    warm_accent_area = 0.0
    total_area = 0.0

    for V, F, C, is_yup, from_bin in loaded_chunks:
        tri = V[F]
        cr = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        ar = 0.5 * np.linalg.norm(cr, axis=1)
        valid = ar > 1e-6
        if not valid.any():
            continue
        ar = ar[valid]
        cr = cr[valid]
        C_v = C[valid]
        F_v = F[valid]
        ny_signed = cr[:, 1] / np.maximum(2.0 * ar, 1e-9)
        ny = np.abs(ny_signed)

        Vy_up = V[:, 1] if is_yup else -V[:, 1]
        face_vy = Vy_up[F_v]
        cen_y = face_vy.mean(axis=1)
        cen_x = V[F_v, 0].mean(axis=1)
        cen_z = V[F_v, 2].mean(axis=1)
        cen_r = np.hypot(cen_x - global_cx, cen_z - global_cz)

        H = (C_v >> 10) & 63
        S = (C_v >> 7) & 7
        L = (C_v & 127).astype(np.float64)

        # Warm gold/brass trim and blazing fire braziers
        warm_mask = ((H <= 11) | (H >= 60)) & (S >= 3) & (L >= 38)
        warm_area += float(ar[warm_mask].sum())
        # Forge v7.5-frozen explicit warm-vs-cool contrast band (gold rims, gilded niches/ark, blazing braziers)
        warm_accent_mask = (H >= 4) & (H <= 11) & (S >= 4) & (L >= 36.0)
        warm_accent_area += float(ar[warm_accent_mask].sum())
        total_area += float(ar.sum())

        # Floor faces: upward-facing horizontal surfaces in the combat deck band
        up_sign = -1.0 if (from_bin and not is_yup) else 1.0
        up_horiz = (ny_signed * up_sign) >= 0.65
        if not up_horiz.any():
            up_horiz = ny >= 0.65
        fl_mask = up_horiz & (cen_y <= floor_y_cap)
        if fl_mask.any():
            floor_Ls.append(L[fl_mask])
            floor_Hs.append(H[fl_mask])
            floor_Ws.append(ar[fl_mask])
            floor_Ys.append(cen_y[fl_mask])
            floor_Rs.append(cen_r[fl_mask])

        # Central dais stepped relief height (upward-facing central combat disc / gold rim inside r <= 50% arena half-span)
        dais_zone_mask = up_horiz & (cen_r <= 0.50 * global_half_xz) & (cen_y <= dais_y_cap)
        if dais_zone_mask.any():
            dais_max_Ys.append(float(face_vy[dais_zone_mask].max()))

        # Structural stone faces (exclude tiny blazing fire flames with S>=6 & L>=58)
        stone_mask = ~((S >= 6) & (L >= 58))
        if stone_mask.any():
            all_Ls.append(L[stone_mask])
            all_Ws.append(ar[stone_mask])

        # Vertical perimeter wall faces (|ny| < 0.50, excluding blazing flames)
        wall_mask = (ny < 0.50) & stone_mask
        if wall_mask.any():
            w_vy = face_vy[wall_mask]
            wall_top_y = max(wall_top_y, float(w_vy.max()))
            wall_bot_y = min(wall_bot_y, float(w_vy.min()))
            # Wall masonry colour audit (above floor deck, excluding gilded trim & flames)
            w_col_mask = wall_mask & (~warm_mask) & (cen_y > floor_y_cap)
            if not w_col_mask.any():
                w_col_mask = wall_mask & (~warm_mask)
            if w_col_mask.any():
                wall_Ls.append(L[w_col_mask])
                wall_Hs.append(H[w_col_mask])
                wall_Ws.append(ar[w_col_mask])

    if not all_Ls:
        return {"gate": "lair_surface_richness", "ok": False, "error": "No valid lair geometry found across chunks."}

    def _wq(vals: np.ndarray, wts: np.ndarray, q: float) -> float:
        order = np.argsort(vals)
        cum = np.cumsum(wts[order])
        return float(vals[order[min(int(np.searchsorted(cum, q * cum[-1])), len(vals) - 1)]])

    st_L = np.concatenate(all_Ls)
    st_W = np.concatenate(all_Ws)
    st_W = st_W / max(float(st_W.sum()), 1e-9)
    floor_wall_p25_L = _wq(st_L, st_W, 0.25)
    floor_wall_median_L = _wq(st_L, st_W, 0.50)

    if floor_Ls:
        f_L = np.concatenate(floor_Ls)
        f_H = np.concatenate(floor_Hs)
        f_W = np.concatenate(floor_Ws)
        f_Y = np.concatenate(floor_Ys)
        f_R = np.concatenate(floor_Rs)
        f_W = f_W / max(float(f_W.sum()), 1e-9)
        floor_deck_y = _wq(f_Y, f_W, 0.75)
        outer_sel = f_R > 0.45 * global_half_xz
        if outer_sel.any():
            ow = f_W[outer_sel]
            ow = ow / max(float(ow.sum()), 1e-9)
            floor_base_y = _wq(f_Y[outer_sel], ow, 0.10)
        else:
            floor_base_y = _wq(f_Y, f_W, 0.10)
    else:
        f_L = st_L
        f_H = np.zeros_like(st_L, dtype=np.int64)
        f_W = st_W
        floor_deck_y = global_y_lo
        floor_base_y = global_y_lo

    dais_rim_height_u = max(0.0, float(max(dais_max_Ys)) - floor_base_y) if dais_max_Ys else 0.0

    floor_p10_L = _wq(f_L, f_W, 0.10)
    floor_median_L = _wq(f_L, f_W, 0.50)

    if wall_Ls:
        w_L = np.concatenate(wall_Ls)
        w_H = np.concatenate(wall_Hs)
        w_W = np.concatenate(wall_Ws)
        w_W = w_W / max(float(w_W.sum()), 1e-9)
        wall_median_L = _wq(w_L, w_W, 0.50)
        wall_pale_lavender_share = float(w_W[(w_H >= 36) & (w_H <= 50) & (w_L > float(max_wall_median_L))].sum())
    else:
        wall_median_L = floor_wall_median_L
        wall_pale_lavender_share = 0.0

    if wall_top_y > float("-inf"):
        wall_base_ref = wall_bot_y if abs(wall_bot_y - floor_deck_y) <= 32.0 else floor_deck_y
        perimeter_wall_height_u = max(0.0, wall_top_y - wall_base_ref)
    else:
        perimeter_wall_height_u = 0.0

    # Distinct floor stone tones (bucketed by 2-unit L steps + coarse hue, keeping tones with >= 1.5% floor share)
    tone_weights: dict[tuple[int, int], float] = {}
    tone_L_acc: dict[tuple[int, int], float] = {}
    for h_i, l_i, w_i in zip(f_H, f_L, f_W):
        key = (int(h_i) // 4, int(round(float(l_i) / 2.0)) * 2)
        tone_weights[key] = tone_weights.get(key, 0.0) + float(w_i)
        tone_L_acc[key] = tone_L_acc.get(key, 0.0) + float(l_i) * float(w_i)

    sig_tones = [
        {"hue_bucket": k[0], "L": round(tone_L_acc[k] / max(wt, 1e-9), 2), "share": round(wt, 4)}
        for k, wt in sorted(tone_weights.items(), key=lambda kv: -kv[1])
        if wt >= 0.015
    ]
    distinct_tone_Ls: list[float] = []
    for t in sig_tones:
        if all(abs(t["L"] - prev) >= 2.0 for prev in distinct_tone_Ls):
            distinct_tone_Ls.append(t["L"])
    distinct_tone_Ls.sort()
    distinct_count = len(distinct_tone_Ls)
    if len(distinct_tone_Ls) >= 2:
        max_step_contrast = max(b - a for a, b in zip(distinct_tone_Ls, distinct_tone_Ls[1:]))
        total_floor_tone_span = distinct_tone_Ls[-1] - distinct_tone_Ls[0]
    else:
        max_step_contrast = 0.0
        total_floor_tone_span = 0.0

    warm_share = warm_area / max(total_area, 1e-9)
    warm_accent_share = warm_accent_area / max(total_area, 1e-9)

    wall_h_ok = bool(perimeter_wall_height_u >= float(min_perimeter_wall_height_u))
    wall_dark_ok = bool(wall_median_L <= float(max_wall_median_L) and wall_pale_lavender_share <= 0.25)
    warm_accent_ok = bool(warm_accent_share >= float(min_warm_accent_share))
    dais_relief_ok = bool(dais_rim_height_u >= float(min_dais_rim_height_u))
    checks = {
        "monumental_wall_height_ge_480u": wall_h_ok,
        "dark_basalt_walls_median_le_28": wall_dark_ok,
        "dark_grounded_raid_stone_p25_le_26": bool(floor_wall_p25_L <= float(max_floor_wall_p25_L)),
        "floor_dark_gothic_median_le_24": bool(floor_median_L <= float(max_floor_median_L)),
        "floor_not_chalky_median_le_36": bool(floor_median_L <= 36.0),
        "floor_dark_grout_p10_le_14": bool(floor_p10_L <= float(max_floor_p10_L)),
        "multi_tone_floor_ge_3_tones": bool(distinct_count >= int(min_floor_stone_tones)),
        "floor_tone_contrast_ge_4_L": bool(max_step_contrast >= float(min_floor_tone_contrast_L)),
        "warm_vs_cool_accent_ge_3pct": warm_accent_ok,
        "stepped_dais_rim_relief_ge_16u": dais_relief_ok,
    }
    warnings: list[str] = []
    if not wall_h_ok:
        warnings.append(
            f"Squat tabletop diorama box wall rejected: perimeter_wall_height_u={perimeter_wall_height_u:.1f}u "
            f"(< {min_perimeter_wall_height_u:.0f}u). Build monumental >= 480 u (520 u recommended, Fable pieces4.py:21) "
            "dark basalt perimeter walls with plinth/body/dado/studded frieze/cornice & free-standing colonnade piers!"
        )
    if not wall_dark_ok:
        warnings.append(
            f"Pale washed-out / lavender-grey walls rejected: wall_median_L={wall_median_L:.1f} (> {max_wall_median_L:.0f}), "
            f"pale_lavender_share={100.0 * wall_pale_lavender_share:.1f}%. Anchor perimeter walls in dark basalt (L=11..23, NEVER pale lavender-grey L > 28)!"
        )
    if not checks["dark_grounded_raid_stone_p25_le_26"]:
        warnings.append(
            f"Sterile washed-out raid stone: floor/wall p25_L={floor_wall_p25_L:.1f} (> {max_floor_wall_p25_L:.0f}). "
            "Ground lair masonry in dark basalt/obsidian stone (L=11..23) like Verzik / ToA / lair-04!"
        )
    if not checks["floor_dark_gothic_median_le_24"]:
        warnings.append(
            f"Washed-out mid-grey floor rejected: floor median_L={floor_median_L:.1f} (> {max_floor_median_L:.0f}). "
            "Anchor gothic raid floors in beveled dark-grout basalt flagstones (L=18..26 stones + L=10..12 grout, median_L <= 24.0)!"
        )
    if not checks["floor_dark_grout_p10_le_14"]:
        warnings.append(
            f"Missing dark grout/border seams: floor p10_L={floor_p10_L:.1f} (> {max_floor_p10_L:.0f}). "
            "Carve crisp 5u dark grout seams (L=10..12) around beveled flagstones via build_beveled_flagstone_floor!"
        )
    if not checks["multi_tone_floor_ge_3_tones"] or not checks["floor_tone_contrast_ge_4_L"]:
        warnings.append(
            f"Flat monotonous floor: {distinct_count} distinct stone tone(s) (need >= {min_floor_stone_tones}) "
            f"with max adjacent step={max_step_contrast:.1f} L (need >= {min_floor_tone_contrast_L:.0f}). "
            "Add >= 3 alternating beveled dark stone tones (L=10..26) with >= 4 L-step contrast!"
        )
    if not warm_accent_ok:
        warnings.append(
            f"Cold monochrome dim room rejected: warm_accent_share={100.0 * warm_accent_share:.2f}% "
            f"(< {100.0 * min_warm_accent_share:.1f}% for gold rims, gilded niches/sanctuary & blazing orange braziers in H=4..11, S>=4, L>=36). "
            "Add warm-vs-cool architectural contrast (raised 22u gold dais rim, gilded focal northern sanctuary/ark, and blazing fire braziers)!"
        )
    if not dais_relief_ok:
        warnings.append(
            f"Sticker-flat flush floor dais rejected: dais_rim_height_u={dais_rim_height_u:.1f}u (< {min_dais_rim_height_u:.0f}u). "
            "Build true 3D stepped dais relief via build_beveled_flagstone_floor (raised 22u burnished gold rim + 36-block alternating stepped collar)!"
        )

    return {
        "gate": "lair_surface_richness",
        "ok": all(checks.values()),
        "chunks_checked": len(items),
        "perimeter_wall_height_u": round(perimeter_wall_height_u, 2),
        "wall_median_L": round(wall_median_L, 2),
        "wall_pale_lavender_share": round(wall_pale_lavender_share, 4),
        "floor_wall_p25_L": round(floor_wall_p25_L, 2),
        "floor_wall_median_L": round(floor_wall_median_L, 2),
        "floor_p10_L": round(floor_p10_L, 2),
        "floor_median_L": round(floor_median_L, 2),
        "distinct_floor_stone_tones": distinct_count,
        "distinct_floor_tone_Ls": distinct_tone_Ls,
        "floor_tone_max_step_L": round(max_step_contrast, 2),
        "floor_tone_total_span_L": round(total_floor_tone_span, 2),
        "warm_gold_or_fire_accent_share": round(warm_share, 4),
        "warm_accent_share": round(warm_accent_share, 4),
        "dais_rim_height_u": round(dais_rim_height_u, 2),
        "thresholds": {
            "min_perimeter_wall_height_u": float(min_perimeter_wall_height_u),
            "max_wall_median_L": float(max_wall_median_L),
            "max_floor_wall_p25_L": float(max_floor_wall_p25_L),
            "max_floor_median_L": float(max_floor_median_L),
            "max_floor_p10_L": float(max_floor_p10_L),
            "min_floor_stone_tones": int(min_floor_stone_tones),
            "min_floor_tone_contrast_L": float(min_floor_tone_contrast_L),
            "min_warm_accent_share": float(min_warm_accent_share),
            "min_dais_rim_height_u": float(min_dais_rim_height_u),
        },
        "checks": checks,
        "warnings": warnings,
    }


# ---------------------------------------------------------------- Forge v8.0.0-frozen: True `METHOD-LAIRS.md` Parity Helpers
def measure_boss_surround_luma(
    on_png: str | Path | Image.Image | np.ndarray,
    off_png: str | Path | Image.Image | np.ndarray,
    ring_px: int = 24,
    *,
    diff_threshold: float = 3.0,
    min_contrast_delta: float = 13.0,
) -> dict[str, Any]:
    """Measure boss luma, 24-px surround luma, contrast delta, and frame luma (`lair-04/scripts/surround.py`).

    Compares a boss-ON render (`on_png`) against a boss-OFF render (`off_png`) from the same camera:
      - `boss_mask = |lum(on) - lum(off)| > diff_threshold`
      - `surround_ring = binary_dilation(boss_mask, iterations=ring_px) & ~boss_mask`
      - Checks against real OSRS arena benchmarks: frame luma `41–45` band (`35–55` practical range)
        and `contrast_delta = |boss_luma - surround_luma| >= 13.0`.
    """
    from scipy.ndimage import binary_dilation

    def _to_luma(src: str | Path | Image.Image | np.ndarray) -> np.ndarray:
        if isinstance(src, np.ndarray):
            arr = src.astype(np.float64)
        elif isinstance(src, Image.Image):
            arr = np.asarray(src.convert("RGB"), dtype=np.float64)
        else:
            p = Path(src)
            if not p.is_file():
                raise FileNotFoundError(f"Missing image: {p}")
            with Image.open(p) as im:
                arr = np.asarray(im.convert("RGB"), dtype=np.float64)
        if arr.ndim == 2:
            return arr
        return 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]

    try:
        a = _to_luma(on_png)
        b = _to_luma(off_png)
    except FileNotFoundError as exc:
        return {"gate": "boss_surround_luma", "ok": False, "error": str(exc)}

    if a.shape != b.shape:
        return {"gate": "boss_surround_luma", "ok": False, "error": f"Image shapes differ: {a.shape} vs {b.shape}"}

    bm = np.abs(a - b) > float(diff_threshold)
    boss_px = int(bm.sum())
    if boss_px == 0:
        return {
            "gate": "boss_surround_luma",
            "ok": False,
            "error": "No boss pixels detected between on_png and off_png (delta <= threshold).",
            "boss_px": 0,
            "frame_luma": round(float(a.mean()), 2),
        }

    ring = binary_dilation(bm, iterations=max(1, int(ring_px))) & (~bm)
    ring_count = int(ring.sum())
    boss_luma = float(a[bm].mean())
    surround_luma = float(a[ring].mean()) if ring_count > 0 else float(a[~bm].mean())
    frame_luma = float(a.mean())
    signed_delta = boss_luma - surround_luma
    contrast_delta = abs(signed_delta)

    contrast_ok = contrast_delta >= float(min_contrast_delta)
    in_real_41_45_band = 41.0 <= frame_luma <= 45.0
    in_practical_frame_band = 35.0 <= frame_luma <= 55.0

    warnings: list[str] = []
    if not contrast_ok:
        warnings.append(
            f"Weak boss-vs-surround separation: |boss ({boss_luma:.1f}) - surround ({surround_luma:.1f})| = "
            f"{contrast_delta:.1f} (< {min_contrast_delta:.1f} guidance). Place boss on a calm contrasting ground!"
        )
    if not in_practical_frame_band:
        warnings.append(
            f"Frame luma {frame_luma:.1f} sits far outside real OSRS arena 41–45 band (practical 35–55)."
        )

    return {
        "gate": "boss_surround_luma",
        "ok": bool(contrast_ok and in_practical_frame_band),
        "boss_luma": round(boss_luma, 1),
        "surround_luma": round(surround_luma, 1),
        "contrast_delta": round(contrast_delta, 1),
        "signed_delta": round(signed_delta, 1),
        "frame_luma": round(frame_luma, 1),
        "ring_px": int(ring_px),
        "boss_px": boss_px,
        "surround_px": ring_count,
        "checks": {
            "contrast_delta_ge_13": contrast_ok,
            "frame_in_real_41_45_band": in_real_41_45_band,
            "frame_in_practical_35_55_band": in_practical_frame_band,
        },
        "warnings": warnings,
    }


def standing_object_inward_rotation(wall_side: str) -> int:
    """Return the exact measured OSRS standing-object rotation facing INWARD into the room (`METHOD-LAIRS.md` Sec 10.1).

    Measured directly in `arena_view.exe` (`lair-04/work/t_rot.png`):
      - `0`: front faces SOUTH  -> `'north'` wall faces inward south (`0`)
      - `1`: front faces WEST   -> `'east'`  wall faces inward west  (`1`)
      - `2`: front faces NORTH  -> `'south'` wall faces inward north (`2`)
      - `3`: front faces EAST   -> `'west'`  wall faces inward east  (`3`)
    Prevents the `lair-01..03` bug where swapped 1/3 turned west/east niches and panels outward!
    """
    side_norm = str(wall_side or "").strip().lower()
    mapping = {
        "north": 0,
        "n": 0,
        "east": 1,
        "e": 1,
        "south": 2,
        "s": 2,
        "west": 3,
        "w": 3,
    }
    if side_norm not in mapping:
        raise ValueError(f"Invalid wall_side {wall_side!r}; expected one of 'north', 'east', 'south', 'west'.")
    return mapping[side_norm]


def build_flagstone_cell(
    x0: float,
    y0: float,
    w: float,
    h: float,
    top_col: int,
    grout_col: int,
    gap: float = 5.0,
    z: float = 1.0,
    *,
    mesh: Mesh | None = None,
    y_up: bool = True,
) -> Mesh:
    """Build ONE flagstone with its own surrounding grout ring (`lair-04/scripts/floors.py` `cell()`).

    Inside a single OSRS model, faces depth-sort by centroid, so a flat grout slab beneath flagstones
    overpaints them near the camera (`METHOD-LAIRS.md` Sec 8.3). Drawing each flagstone as its inset
    top polygon surrounded by 4 non-overlapping grout-ring quads guarantees ZERO centroid overpaint!
    """
    m = mesh if mesh is not None else Mesh("flagstone_cell")
    prev_part = m.part
    m.part = "floor_flagstone"

    x0_f, y0_f = float(x0), float(y0)
    w_f, h_f = float(w), float(h)
    g = min(float(gap), 0.45 * min(abs(w_f), abs(h_f)))
    x1_f, y1_f = x0_f + w_f, y0_f + h_f
    outer = [(x0_f, y0_f), (x1_f, y0_f), (x1_f, y1_f), (x0_f, y1_f)]
    inner = [(x0_f + g, y0_f + g), (x1_f - g, y0_f + g), (x1_f - g, y1_f - g), (x0_f + g, y1_f - g)]

    if y_up:
        po = m.vs([(px, float(z), py) for px, py in outer])
        pi = m.vs([(px, float(z), py) for px, py in inner])
        up_n = (0.0, 1.0, 0.0)
    else:
        po = m.vs([(px, py, float(z)) for px, py in outer])
        pi = m.vs([(px, py, float(z)) for px, py in inner])
        up_n = (0.0, 0.0, 1.0)

    # Central inset flagstone quad (no overlap with grout!)
    m.quad(pi[0], pi[1], pi[2], pi[3], int(top_col), up_n, flat=0)
    # Four surrounding non-overlapping grout-ring quads
    for k in range(4):
        kn = (k + 1) % 4
        m.quad(po[k], po[kn], pi[kn], pi[k], int(grout_col), up_n, flat=0)

    m.part = prev_part
    return m


def build_lair_sanctuary_ark(
    cx: float = 0.0,
    cz: float = 0.0,
    base_y: float = 0.0,
    *,
    scale: float = 1.0,
    palette: dict[str, int] | None = None,
    with_flanking_braziers: bool = True,
    mesh: Mesh | None = None,
) -> Mesh:
    """Build a dramatic warm-gilded `2×2`-tile northern sanctuary focal landmark (`lair-04/scripts/pieces4.py` `build_ark`).

    Combines a 3-step basalt/ivory/gold plinth, arched gilded reliquary ark with ivory panels and
    jewel/accent lozenges, corner colonnettes, gabled gold lid with ridge crest & finials, plus
    optional flanking warm glowing braziers so the northern focal wall always anchors warm-vs-cool
    architectural storytelling! Coordinates are Y-up `(x, y_up, z)`.
    """
    m = mesh if mesh is not None else Mesh("lair_sanctuary_ark")
    prev_part = m.part
    m.part = "sanctuary_ark"

    pal = {
        "basalt_l": pack(40, 1, 22),
        "basalt": pack(40, 1, 16),
        "ivory": pack(10, 1, 60),
        "ivory_d": pack(10, 1, 38),
        "gold": pack(9, 5, 52),
        "gold_d": pack(9, 5, 36),
        "gold_l": pack(9, 5, 62),
        "accent": pack(50, 5, 28),
        "flame_hi": pack(6, 7, 74),
        "flame_mid": pack(4, 7, 56),
        **(palette or {}),
    }
    sc = float(scale)

    def _box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, col: int, flat: int = 1) -> None:
        _add_closed_box(
            m,
            cx + x0 * sc,
            cx + x1 * sc,
            base_y + y0 * sc,
            base_y + y1 * sc,
            cz + z0 * sc,
            cz + z1 * sc,
            col,
            flat=flat,
        )

    def _col(px: float, pz: float, y0: float, y1: float, r0: float, r1: float, col: int, n: int = 6) -> None:
        r_lo = m.vs([
            (cx + (px + r0 * math.cos(2.0 * math.pi * k / n)) * sc, base_y + y0 * sc, cz + (pz + r0 * math.sin(2.0 * math.pi * k / n)) * sc)
            for k in range(n)
        ])
        r_hi = m.vs([
            (cx + (px + r1 * math.cos(2.0 * math.pi * k / n)) * sc, base_y + y1 * sc, cz + (pz + r1 * math.sin(2.0 * math.pi * k / n)) * sc)
            for k in range(n)
        ])
        m.loft([r_lo, r_hi], col, ("axis", (cx + px * sc, base_y, cz + pz * sc), (0.0, 1.0, 0.0)), cap0=col, cap1=col)

    # 1. Three-stepped sanctuary dais plinth (0..92 u)
    _box(-124.0, 124.0, 0.0, 34.0, -110.0, 110.0, pal["basalt_l"])
    _box(-106.0, 106.0, 34.0, 70.0, -92.0, 92.0, pal["basalt"])
    _box(-90.0, 90.0, 70.0, 92.0, -76.0, 76.0, pal["gold_d"])

    # 2. Gilded reliquary ark body (92..250 u) with recessed ivory panels & jewel lozenges
    _box(-78.0, 78.0, 92.0, 250.0, -60.0, 60.0, pal["gold"])
    for x_p in (-52.0, 0.0, 52.0):
        _box(x_p - 19.0, x_p + 19.0, 112.0, 228.0, -64.0, -59.0, pal["ivory"])
        # Raised jewel lozenge on front panel (-z)
        _box(x_p - 9.0, x_p + 9.0, 150.0, 190.0, -68.0, -63.0, pal["accent"])
    for sx in (-1.0, 1.0):
        _box(sx * 76.0 - 4.0, sx * 76.0 + 4.0, 112.0, 228.0, -40.0, 40.0, pal["ivory"])
        for sz in (-1.0, 1.0):
            _col(sx * 82.0, sz * 62.0, 92.0, 264.0, 9.0, 9.0, pal["gold_l"], n=6)

    # 3. Cornice + pitched gabled lid (250..340 u) + ridge bar & spire finials (up to 405 u)
    _box(-88.0, 88.0, 250.0, 268.0, -68.0, 68.0, pal["gold_d"])
    # Gabled roof prism (ridge along X)
    x0_g, x1_g = cx - 86.0 * sc, cx + 86.0 * sc
    z0_g, z1_g = cz - 70.0 * sc, cz + 70.0 * sc
    y0_g, y1_g = base_y + 268.0 * sc, base_y + 340.0 * sc
    a_g = m.vs([(x0_g, y0_g, z0_g), (x1_g, y0_g, z0_g), (x1_g, y0_g, z1_g), (x0_g, y0_g, z1_g)])
    t_g = m.vs([(x0_g, y1_g, cz), (x1_g, y1_g, cz)])
    m.quad(a_g[0], a_g[1], t_g[1], t_g[0], pal["gold"], (0.0, 1.0, -1.0), flat=1)
    m.quad(a_g[3], a_g[2], t_g[1], t_g[0], pal["gold"], (0.0, 1.0, 1.0), flat=1)
    m.tri(a_g[0], a_g[3], t_g[0], pal["ivory"], (-1.0, 0.0, 0.0), flat=1)
    m.tri(a_g[1], a_g[2], t_g[1], pal["ivory"], (1.0, 0.0, 0.0), flat=1)
    m.quad(a_g[0], a_g[1], a_g[2], a_g[3], pal["gold_d"], (0.0, -1.0, 0.0), flat=1)

    _box(-88.0, 88.0, 336.0, 348.0, -6.0, 6.0, pal["gold_l"])
    for fx in (-90.0, 90.0):
        _col(fx, 0.0, 332.0, 378.0, 10.0, 2.0, pal["gold_l"], n=5)
    _col(0.0, 0.0, 340.0, 358.0, 13.0, 13.0, pal["gold_d"], n=6)
    _col(0.0, 0.0, 358.0, 405.0, 13.0, 2.5, pal["gold_l"], n=6)

    # 4. Flanking warm glowing braziers for strong warm-vs-cool northern sanctuary storytelling
    if with_flanking_braziers:
        for sx in (-1.0, 1.0):
            build_corner_brazier(
                m,
                center=(cx + sx * 164.0 * sc, base_y, cz - 24.0 * sc),
                height_u=148.0 * sc,
                radius_u=34.0 * sc,
                palette={
                    "wall_dark": pal["basalt"],
                    "wall_mid": pal["basalt_l"],
                    "wall_trim": pal["gold"],
                    "flame_hi": pal["flame_hi"],
                    "flame_mid": pal["flame_mid"],
                },
            )

    m.part = prev_part
    return m


__all__ = [
    "TILE_U",
    "FABLE_LAIR_VIEWS",
    "DEFAULT_WALL_PALETTE",
    "fable_lair_camera_params",
    "fable_lair_camera_lines",
    "standing_object_inward_rotation",
    "build_flagstone_cell",
    "build_gothic_wall_bay",
    "build_colonnade_pier",
    "build_corner_brazier",
    "build_lair_sanctuary_ark",
    "build_beveled_flagstone_floor",
    "build_boss_dais_and_radial_floor",
    "build_perimeter_walls_open_south",
    "split_arena_into_chunks",
    "measure_boss_surround_luma",
    "check_camera_sightline_occlusion",
    "check_brightness_hierarchy",
    "compose_hero_prop_tournament_sheet",
    "audit_lair_surface_richness",
]
