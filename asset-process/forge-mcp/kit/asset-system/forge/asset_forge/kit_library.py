"""Forge v5.0 Compounding Kit Library & Ensemble Lair Composer (Domain 6 Overhaul).

Directly implements the owner's area/lair craft mandate:
  "The area skill is meant to demonstrate artful creation of a full ensemble of assets.
   Each crafted one at a time to create a perfect scene."

Workflow:
  1. Craft each hero scenery prop (`D1`: altar, pillars, braziers, archways, floor inlays, chained lanterns)
     individually against its own concept & real peer.
  2. Register each verified piece into `kit_library.json` via `register_kit_piece`.
  3. Compose a complete >=24x24 boss arena (`D6`) via `compose_ensemble_lair`, placing kit pieces with
     explicit transforms (position, yaw rotation, scale), adding a crisp stepped stone combat floor + low
     south sightline parapet (<= 96u), splitting into <=8x8 tile closed-shell chunks, and validating
     `verify_arena_layout_and_walkability`!
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from .cad_primitives import split_arena_into_chunks, verify_arena_layout_and_walkability
from .osrs_codec import decode_model, encode_model, hsl_pack


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def register_kit_piece(
    library_json: str | Path,
    *,
    piece_id: str,
    display_name: str,
    role: str,
    model_bin: str | Path,
    footprint_tiles: tuple[int, int] = (1, 1),
    concept_png: str | Path | None = None,
    owner_verdict: str = "pending_owner_verdict",
    theme_tags: list[str] | None = None,
) -> dict[str, Any]:
    """Register an individually crafted hero asset into a reusable Forge Kit Library."""
    bp = Path(model_bin)
    if not bp.is_file():
        return {"ok": False, "error": f"Missing model_bin: {bp}"}
    m = decode_model(bp.read_bytes())
    V = np.asarray(m["vertices"], dtype=np.float64)
    F = m["faces"]
    if len(V) == 0 or len(F) == 0:
        return {"ok": False, "error": f"Empty model_bin: {bp}"}

    lp = Path(library_json)
    lp.parent.mkdir(parents=True, exist_ok=True)
    lib = json.loads(lp.read_text(encoding="utf-8")) if lp.is_file() else {"schema": "forge_v5_kit_library", "pieces": {}}

    ext = V.max(axis=0) - V.min(axis=0)
    entry = {
        "piece_id": piece_id,
        "display_name": display_name,
        "role": role,
        "model_bin": str(bp.resolve()),
        "model_sha256": _sha256(bp),
        "concept_png": str(Path(concept_png).resolve()) if (concept_png and Path(concept_png).is_file()) else None,
        "footprint_tiles": [int(footprint_tiles[0]), int(footprint_tiles[1])],
        "verts": int(len(V)),
        "faces": int(len(F)),
        "span_xyz_u": [round(float(ext[0]), 1), round(float(ext[1]), 1), round(float(ext[2]), 1)],
        "sole_y_u": round(float(V[:, 1].max()), 1),
        "owner_verdict": owner_verdict,
        "theme_tags": list(theme_tags or []),
    }
    lib["pieces"][piece_id] = entry
    lp.write_text(json.dumps(lib, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, "library_json": str(lp), "piece": entry, "total_pieces": len(lib["pieces"])}


def _make_box_tris(
    x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, color: int, render_type: int = 0
) -> tuple[list[tuple[int, int, int]], list[tuple[int, int, int]], list[int], list[int]]:
    vs = [
        (int(round(x0)), int(round(y0)), int(round(z0))),
        (int(round(x1)), int(round(y0)), int(round(z0))),
        (int(round(x1)), int(round(y0)), int(round(z1))),
        (int(round(x0)), int(round(y0)), int(round(z1))),
        (int(round(x0)), int(round(y1)), int(round(z0))),
        (int(round(x1)), int(round(y1)), int(round(z0))),
        (int(round(x1)), int(round(y1)), int(round(z1))),
        (int(round(x0)), int(round(y1)), int(round(z1))),
    ]
    fs = [
        (0, 1, 2), (0, 2, 3),  # bottom/y0
        (4, 6, 5), (4, 7, 6),  # top/y1
        (0, 4, 5), (0, 5, 1),
        (1, 5, 6), (1, 6, 2),
        (2, 6, 7), (2, 7, 3),
        (3, 7, 4), (3, 4, 0),
    ]
    return vs, fs, [int(color)] * len(fs), [int(render_type)] * len(fs)


def compose_ensemble_lair(
    library_json: str | Path,
    placements: list[dict[str, Any]],
    out_dir: str | Path,
    *,
    lair_name: str = "Ensemble Raid Sanctuary",
    tiles_x: int = 24,
    tiles_z: int = 24,
    combat_floor_x: int = 16,
    combat_floor_z: int = 16,
    floor_hsl: tuple[int, int, int] = (34, 1, 34),
    inlay_hsl: tuple[int, int, int] = (46, 3, 52),
    trim_hsl: tuple[int, int, int] = (8, 3, 46),
    chunk_tiles: int = 8,
) -> dict[str, Any]:
    """Compose a cohesive >=24x24 OSRS boss lair from individually crafted hero Kit Library pieces.

    Each placement dict has: `piece_id`, `tile_x`, `tile_z` (centered around 0,0), optional `y_u` (default 0),
    `yaw_deg` (default 0), `scale` (default 1.0), `blocks_walk` (default True).
    """
    lp = Path(library_json)
    if not lp.is_file():
        return {"ok": False, "error": f"Missing kit library: {lp}"}
    lib = json.loads(lp.read_text(encoding="utf-8"))
    pieces = lib.get("pieces") or {}

    od = Path(out_dir)
    od.mkdir(parents=True, exist_ok=True)

    all_V: list[tuple[int, int, int]] = []
    all_F: list[tuple[int, int, int]] = []
    all_C: list[int] = []
    all_RT: list[int] = []
    all_PR: list[int] = []
    all_AL: list[int] = []

    def _append_geom(vs, fs, cs, rts=None, prs=None, als=None):
        off = len(all_V)
        all_V.extend(vs)
        all_F.extend((a + off, b + off, c + off) for a, b, c in fs)
        all_C.extend(cs)
        all_RT.extend(rts if rts is not None else [0] * len(fs))
        all_PR.extend(prs if prs is not None else [0] * len(fs))
        all_AL.extend(als if als is not None else [0] * len(fs))

    # 1. Stepped architectural floor tiles (with decorative border & center sanctuary medallion inlay!)
    half_x = (tiles_x * 128.0) / 2.0
    half_z = (tiles_z * 128.0) / 2.0
    c_floor_a = hsl_pack(*floor_hsl)
    c_floor_b = hsl_pack(floor_hsl[0], floor_hsl[1], max(18, floor_hsl[2] - 4))
    c_inlay = hsl_pack(*inlay_hsl)
    c_trim = hsl_pack(*trim_hsl)
    # Build tiled 2x2 floor flagstones across the arena so Gouraud shading & chunking stay crisp
    step = 256.0
    nx_f = max(2, int(round((tiles_x * 128.0) / step)))
    nz_f = max(2, int(round((tiles_z * 128.0) / step)))
    for ix in range(nx_f):
        for iz in range(nz_f):
            x0 = -half_x + ix * step
            x1 = min(half_x, x0 + step)
            z0 = -half_z + iz * step
            z1 = min(half_z, z0 + step)
            cx = 0.5 * (x0 + x1)
            cz = 0.5 * (z0 + z1)
            dist = math.hypot(cx, cz)
            if 220.0 <= dist <= 380.0:
                col = c_inlay
                rt_f = 1
            elif abs(cx) > half_x - 320.0 or abs(cz) > half_z - 320.0:
                col = c_trim
                rt_f = 0
            else:
                col = c_floor_a if (ix + iz) % 2 == 0 else c_floor_b
                rt_f = 0
            vs, fs, cs, rts = _make_box_tris(x0, x1, 0.0, 24.0, z0, z1, col, render_type=rt_f)
            _append_geom(vs, fs, cs, rts)

    # Low south sightline parapet (<= 84u <= 96u cap!) + stepped perimeter curb (4 depth layers!)
    for layer_i, (inset, h_u, col_l) in enumerate([
        (0.0, 80.0, c_floor_b),
        (24.0, 62.0, c_trim),
        (52.0, 38.0, c_floor_a),
        (80.0, 18.0, c_inlay),
    ]):
        # South low parapet (z = +half_z side)
        vs, fs, cs, rts = _make_box_tris(-half_x + inset, half_x - inset, -h_u, 0.0, half_z - 48.0 - inset, half_z - inset, col_l)
        _append_geom(vs, fs, cs, rts)
        # North, East, West stepped wall curbs (taller on north for heroic backdrop, zero roof!)
        nh = h_u * 2.2 if layer_i < 2 else h_u * 1.4
        vs, fs, cs, rts = _make_box_tris(-half_x + inset, half_x - inset, -nh, 0.0, -half_z + inset, -half_z + 56.0 + inset, col_l)
        _append_geom(vs, fs, cs, rts)
        vs, fs, cs, rts = _make_box_tris(-half_x + inset, -half_x + 56.0 + inset, -nh * 0.85, 0.0, -half_z + inset, half_z - inset, col_l)
        _append_geom(vs, fs, cs, rts)
        vs, fs, cs, rts = _make_box_tris(half_x - 56.0 - inset, half_x - inset, -nh * 0.85, 0.0, -half_z + inset, half_z - inset, col_l)
        _append_geom(vs, fs, cs, rts)

    # 2. Place every individually crafted hero Kit Piece with exact transform & walkable grid blocking
    walk_grid = [[1 for _ in range(combat_floor_x)] for _ in range(combat_floor_z)]
    placed_summary: list[dict[str, Any]] = []
    unique_pieces_used: set[str] = set()
    min_pillar_w = 999.0

    for pl in placements:
        pid = str(pl["piece_id"])
        if pid not in pieces:
            return {"ok": False, "error": f"Unknown kit piece_id: {pid}"}
        pe = pieces[pid]
        unique_pieces_used.add(pid)
        m = decode_model(Path(pe["model_bin"]).read_bytes())
        V = np.asarray(m["vertices"], dtype=np.float64)
        sc = float(pl.get("scale", 1.0))
        yaw = math.radians(float(pl.get("yaw_deg", 0.0)))
        cy, sy = math.cos(yaw), math.sin(yaw)
        tx = float(pl.get("tile_x", 0.0)) * 128.0
        tz = float(pl.get("tile_z", 0.0)) * 128.0
        ty = float(pl.get("y_u", 0.0))

        Vs = V * sc
        Vx = Vs[:, 0] * cy - Vs[:, 2] * sy + tx
        Vy = Vs[:, 1] + ty
        Vz = Vs[:, 0] * sy + Vs[:, 2] * cy + tz
        vtup = [(int(round(x)), int(round(y)), int(round(z))) for x, y, z in zip(Vx, Vy, Vz)]
        _append_geom(
            vtup,
            m["faces"],
            m["colors"],
            m.get("render_types"),
            m.get("priorities"),
            m.get("alphas"),
        )
        if pe.get("role") == "pillar":
            span_w = max(float(Vx.max() - Vx.min()), float(Vz.max() - Vz.min()))
            min_pillar_w = min(min_pillar_w, span_w)
        # Mark blocked tiles inside combat floor (leaving central 6x6 boss ring clear!)
        if pl.get("blocks_walk", True):
            gx = int(round(float(pl.get("tile_x", 0.0)) + combat_floor_x / 2.0))
            gz = int(round(float(pl.get("tile_z", 0.0)) + combat_floor_z / 2.0))
            fw, fd = pe.get("footprint_tiles", [1, 1])
            for dx in range(-(fw // 2), (fw + 1) // 2):
                for dz in range(-(fd // 2), (fd + 1) // 2):
                    rr, cc = gz + dz, gx + dx
                    if 0 <= rr < combat_floor_z and 0 <= cc < combat_floor_x:
                        if abs(rr - combat_floor_z // 2) > 2 or abs(cc - combat_floor_x // 2) > 2:
                            walk_grid[rr][cc] = 0
        placed_summary.append({
            "piece_id": pid,
            "role": pe.get("role"),
            "tile_xz": [pl.get("tile_x", 0.0), pl.get("tile_z", 0.0)],
            "yaw_deg": pl.get("yaw_deg", 0.0),
            "scale": sc,
        })

    # Write combined master model + split into <=8x8 tile chunks
    master_bin = od / "ensemble_lair_master.bin"
    raw_master = encode_model({
        "vertices": all_V,
        "faces": all_F,
        "colors": all_C,
        "render_types": all_RT,
        "priorities": all_PR,
        "alphas": all_AL,
    })
    master_bin.write_bytes(raw_master)
    chunk_res = split_arena_into_chunks(master_bin, od / "chunks", chunk_tiles=chunk_tiles, prefix="lair_chunk")

    layout = {
        "lair_name": lair_name,
        "tiles_x": tiles_x,
        "tiles_z": tiles_z,
        "combat_floor_x": combat_floor_x,
        "combat_floor_z": combat_floor_z,
        "chunk_tiles": chunk_tiles,
        "south_wall_height_u": 80.0,
        "min_pillar_width_u": round(min_pillar_w if min_pillar_w < 999.0 else 0.0, 1),
        "wall_depth_layers": 4,
        "walkable_grid": walk_grid,
        "unique_kit_pieces_count": len(unique_pieces_used),
        "total_placements": len(placed_summary),
        "placements": placed_summary,
    }
    layout_p = od / "arena_layout.json"
    layout_p.write_text(json.dumps(layout, indent=2), encoding="utf-8")
    arena_audit = verify_arena_layout_and_walkability(chunk_res.get("chunk_bins") or [], layout_p)
    return {
        "ok": bool(chunk_res.get("ok") and arena_audit.get("ok")),
        "lair_name": lair_name,
        "unique_kit_pieces": sorted(unique_pieces_used),
        "total_placements": len(placed_summary),
        "master_bin": str(master_bin),
        "chunks": chunk_res,
        "arena_layout_json": str(layout_p),
        "arena_audit": arena_audit,
    }
