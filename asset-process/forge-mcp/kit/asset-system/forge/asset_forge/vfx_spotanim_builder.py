"""Vertex-animated volumetric SpotAnim frame exporter (Forge v4.0, D7 `vfx_spotanim`).

A SpotAnim in this domain is a short sequence of untextured (`max_face_textures = 0`) closed-shell models
whose *topology is identical in every frame* - only vertex positions (and optionally per-face alpha/colour)
change. Earlier proof suites re-sorted vertices per frame inside ad-hoc suite scripts, which silently broke
that vertex-animation contract. This module is the single audited implementation:

    rep = export_vfx_frames(build_frame, 12, out_dir, name="mothdust_nova", colour_table=[...])

`build_frame(frame_index, n_frames)` returns a `lair_kit_builder.ClosedChunkBuilder` in z-up game space whose
`MAT` values index `colour_table` (packed OSRS HSL ints) and whose `ALPHA` / `FLAT` lists carry per-face
translucency and flat shading. The exporter:
  * converts game (+x, +y north, +z up) -> OSRS (+x, -y up, +z north) and rounds to the integer lattice,
  * applies the vertex / face order of the hero frame to EVERY frame (true vertex animation),
  * writes `frames/frame_XX.bin` + `<name>.bin` (hero frame) with uniform priority 10 and zero face textures,
  * audits every frame (`0/0/0` topology, roundtrip, SAFE packet budget) plus the sequence
    (identical vertex/face counts and face index arrays, non-zero inter-frame vertex motion, translucent share),
  * writes `vfx_spotanim_receipt.json` and returns it.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

import numpy as np

from . import crisp_mesh_ops as OPS
from . import osrs_codec


def export_vfx_frames(
    build_frame: Callable[[int, int], Any],
    n_frames: int,
    out_dir: str | Path,
    *,
    name: str,
    colour_table: list[int],
    hero_frame: int | None = None,
    min_mean_motion_u: float = 0.5,
) -> dict[str, Any]:
    out = Path(out_dir)
    frames_dir = out / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for old in frames_dir.glob("frame_*.bin"):
        old.unlink()
    hero = int(n_frames // 2 if hero_frame is None else hero_frame)
    lut = np.asarray(colour_table, dtype=np.int32)

    built = []
    for fi in range(n_frames):
        cb = build_frame(fi, n_frames)
        V = np.asarray(cb.V, dtype=np.float64)
        Vo = np.rint(V[:, [0, 2, 1]] * np.array([1.0, -1.0, 1.0])).astype(np.int32)
        built.append({
            "Vo": Vo, "F": np.asarray(cb.F, dtype=np.int64), "C": lut[np.asarray(cb.MAT, dtype=np.int64)],
            "AL": np.asarray(cb.ALPHA, dtype=np.int32), "FL": np.asarray(cb.FLAT, dtype=np.int32),
            "has_tex": bool((np.asarray(cb.TEX, dtype=np.int32) >= 0).any()),
        })

    same_topology = all(len(b["Vo"]) == len(built[0]["Vo"]) and b["F"].shape == built[0]["F"].shape and bool((b["F"] == built[0]["F"]).all()) for b in built)
    h = built[hero]
    order = np.lexsort((h["Vo"][:, 2], h["Vo"][:, 0], h["Vo"][:, 1]))
    inv = np.empty_like(order)
    inv[order] = np.arange(len(order))
    f_ord = None
    reports: list[dict[str, Any]] = []
    prev = None
    motions: list[float] = []
    bins: list[Path] = []
    for fi, b in enumerate(built):
        if same_topology:
            Vs = b["Vo"][order]
            Fs = inv[b["F"]]
            if f_ord is None:
                f_ord = np.lexsort((Fs.max(axis=1), Fs.min(axis=1)))
            Fs, C, AL, FL = Fs[f_ord], b["C"][f_ord], b["AL"][f_ord], b["FL"][f_ord]
        else:
            Vs, Fs, C, AL, FL = b["Vo"], b["F"], b["C"], b["AL"], b["FL"]
        raw = osrs_codec.encode_model({
            "vertices": Vs.tolist(), "faces": Fs.tolist(), "colors": [int(c) for c in C],
            "render_types": [int(x) for x in FL], "priorities": [10] * len(Fs), "alphas": [int(x) for x in AL],
        })
        fp = frames_dir / f"frame_{fi:02d}.bin"
        fp.write_bytes(raw)
        bins.append(fp)
        if fi == hero:
            (out / f"{name}.bin").write_bytes(raw)
        _, _, ec = OPS._edge_counts(Fs)
        tri = Vs[Fs].astype(np.float64)
        deg = int((np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) == 0).sum())
        if prev is not None and same_topology:
            motions.append(float(np.linalg.norm((Vs - prev).astype(np.float64), axis=1).mean()))
        prev = Vs
        reports.append({"frame": fi, "bin": str(fp), "verts": int(len(Vs)), "faces": int(len(Fs)), "bytes": len(raw),
                        "open": int((ec == 1).sum()), "nm": int((ec > 2).sum()), "deg": deg,
                        "translucent_face_share": round(float((AL > 0).mean()), 4)})
    rt = osrs_codec.verify_roundtrip(bins)
    bud = osrs_codec.measure_tsps_budget(bins)
    checks = {
        "frame_count_ok": len(reports) == n_frames and n_frames >= 2,
        "all_000_topo": all(r["open"] == 0 and r["nm"] == 0 and r["deg"] == 0 for r in reports),
        "identical_topology_all_frames": bool(same_topology),
        "vertex_animated_motion": bool(motions) and min(motions) >= min_mean_motion_u,
        "max_face_textures_0": not any(b["has_tex"] for b in built),
        "roundtrip_ok": bool(rt["ok"]),
        "all_tsps_safe": all(m["verdict"] == "SAFE" for m in bud["models"]),
    }
    rep = {
        "gate": "vfx_spotanim_frames", "ok": all(checks.values()), "name": name, "frame_count": len(reports), "hero_frame": hero,
        "hero_bin": str(out / f"{name}.bin"), "checks": checks, "max_face_textures": 0,
        "min_mean_vertex_motion_u": round(min(motions), 3) if motions else None,
        "max_mean_vertex_motion_u": round(max(motions), 3) if motions else None,
        "max_packet_bytes": max(m["packetBytes"] for m in bud["models"]), "frames": reports,
    }
    (out / "vfx_spotanim_receipt.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
    return rep
