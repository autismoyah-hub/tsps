"""motiondelta.py — Empirically Calibrated Motion Readability Hard Gate for OSRS Boss Animations.

Solves the blind spot where stretchcheck.py proves zero mesh tearing without measuring whether
combat animations actually READ as distinct, weighty, telegraphed attacks from the gameplay
judging camera.

Empirically calibrated against:
  - 3 stock rev-239 Jagex Archive 22 bosses: Sol Heredit (12821), Yama (14176), Vardorvis (12223)
  - 4 old Stage 4 classic bosses (negative set): Malakor P1, Aurelius, Vespera, Khar'zul
  - 2 first-gen Track A22 bosses (mixed set): Malakor P1 A22, Sanguinor A22
Full calibration record:
  <ROOT>/builds/raid-senntisten-v2/motiondelta-calibration/CALIBRATION.md (measured from game data; not in this package)

Measured metrics per attack sequence (normalized to 20 ms client ticks = 50 FPS):
  1. idle_vs_apex_iou        : min silhouette IoU(idle mid-frame, attack) from gameplay camera
  2. idle_vs_windup_iou      : min silhouette IoU(idle mid-frame, windup <= 60 ticks / 1.2s)
                               enforcing the 2-game-tick (1.2 s) telegraph readability rule
  3. attack_pair_iou         : silhouette IoU between each pair of distinct attacks' apex frames
  4. weapon_tip_travel_ratio : total 3D arc distance of primary striking extremity / boss height H
  5. body_disp_ratio         : max 3D displacement of whole-body centroid / boss height H
  6. anticipation_frames     : consecutive 20 ms client ticks of active wind-up coil/lift before
                               peak strike speed (plus coil_depth_H and <= 60t telegraph check)
  7. hit_stop_frames         : consecutive 20 ms client ticks held near impact (<= 5% peak vel)
  8. death_sprawl_ratio      : final death (x,z) footprint / standing idle footprint, plus
                               final height collapse % and pose-hold check (loop_frames == 1)

Modes:
  1. Authoritative Native Mode (cache + arena_view.exe):
       python -I -B motiondelta.py --cache CACHE_DIR --npc NPC_ID \\
         --seqs idle=ID,melee=ID,special_a=ID,special_b=ID,death=ID [--json out.json]
  2. Fast Direct-File Iteration Mode (A22 loose files, projected 3D silhouettes):
       python -I -B motiondelta.py --model boss_a22.bin --base base.dat \\
         --anims idle:anim_idle.dat melee:anim_melee.dat special:anim_special.dat death:anim_death.dat \\
         [--rigid-mask rigid_vert_mask.npy] [--json out.json]

Note: Passing motiondelta.py means the animations are ready for blind review and owner review —
only the owner's verdict of the moving renders is acceptance.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import struct
import subprocess
import sys
import tempfile
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
TF_ROOT = HERE.parent
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
for _p in (
    str(HERE),
    _AP.fix('<ROOT>/studies/research-animation'),
    _AP.fix('<ROOT>/studies/research-bosses'),
    _AP.fix('<ROOT>/studies/research-effects2'),
    _AP.fix('<ROOT>/studies/research-jagex-craft'),
):
    if _p not in sys.path:
        sys.path.append(_p)

import a22lib as A22
import animlib as AL

ARENA_EXE_DEFAULT = pathlib.Path(_AP.get("CLIENT_BIN")) / "arena_view.exe"

# ---------------------------------------------------------------------------
# Empirically Calibrated Hard-Gate Thresholds (v2.0)
# Calibrated 2026-12-01 on Sol Heredit (12821), Yama (14176), Vardorvis (12223)
# vs Old Stage 4 (Malakor, Aurelius, Vespera, Khar'zul) + New A22 (Malakor, Sanguinor).
# ---------------------------------------------------------------------------
THRESHOLDS: dict[str, Any] = {
    # 1. Attack Apex Silhouette Break vs Idle (lower = stronger visual break)
    #    Real Jagex: 0.142 - 0.475 (median 0.259). Old S4 Malakor/Vespera: 0.486 - 0.526.
    "idle_vs_apex_iou_max": 0.48,
    "idle_vs_apex_iou_target": 0.40,

    # 2. Wind-Up Telegraph Silhouette Break within 2 game ticks (<= 60 client ticks = 1.2 s)
    #    Catches weak windups like Sanguinor Wing-Flare (0.489-0.583) & Old S4 (0.486-0.580).
    #    Real Jagex telegraphed attacks: Sol 0.145-0.457, Vard 0.221-0.418, Yama melee/pounce 0.362-0.500.
    "idle_vs_windup_iou_max": 0.48,       # Strict on specials / primary telegraphs (<= 0.48)
    "idle_vs_windup_iou_auto_max": 0.52,  # Slightly looser allowance for fast autos / wide winged bodies
    "telegraph_max_ticks": 60,            # 2 OSRS game ticks = 1.2 s (60 x 20 ms client ticks)

    # 3. Distinctness Between Different Attacks' Apex Silhouettes
    #    Real Jagex (9/9 pairs): 0.126 - 0.462. Old S4 Vespera/Malakor/Kharzul & Malakor A22: 0.472 - 0.539.
    "attack_pair_iou_max": 0.47,
    "attack_pair_iou_target": 0.40,

    # 4. Weapon Tip / Primary Striking Limb 3D Arc Travel / Standing Height H
    #    Real Jagex (9/9 attacks): 3.09 H - 6.03 H. Old S4 Vespera special & Kharzul: 2.17 - 2.77 H.
    "weapon_tip_travel_min": 2.80,
    "weapon_tip_travel_target": 3.20,

    # 5. Whole-Body Centroid Commitment / Standing Height H
    #    Real Jagex (9/9 attacks): 0.16 H - 0.36 H (matches MOTION-RULES.md median 0.16 H).
    #    Old S4 Aurelius/Malakor/Vespera: 0.04 - 0.14 H. First-gen A22 Malakor/Sanguinor: 0.12 - 0.14 H.
    "body_disp_min": 0.15,

    # 6. Anticipation Wind-Up Duration (consecutive 20 ms ticks on 5-tick smoothed trajectory)
    #    Real Jagex telegraphed attacks: 9 - 43 ticks; coil depth >= 0.08 H.
    #    Catches zero-coil snaps (e.g., Old Aurelius melee coil = 0.02 H).
    "anticipation_frames_min": 6,
    "coil_depth_H_min": 0.08,

    # 7. Impact Hit-Stop (consecutive 20 ms ticks <= 5% peak vel near strike impact before recovery)
    #    Real Jagex melee/heavy strikes: 2 - 6 ticks (Sol 4-6, Yama 2-3, Vard 4-6).
    #    Old S4 Malakor & Aurelius: 0 ticks (no impact weight).
    "hit_stop_frames_min": 2,
    "hit_stop_vel_frac": 0.05,

    # 8. Death Collapse & Sprawl (for physical collapse deaths; alpha-dissolve deaths noted separately)
    #    Real Sol Heredit: 2.90x (end_H 18.5%, loop=1). Real Vardorvis: 1.96x (end_H 21.1%, loop=1).
    #    Old S4 deaths: loop=-1 (snap back upright in-game!).
    "death_sprawl_min": 1.95,
    "death_sprawl_target": 2.50,
    "death_end_height_pct_max": 40.0,
    "death_require_hold_loop": True,
}

# Standard Gameplay Judging Camera (matches inscene_boss.py played pitch & Front 3/4 view)
DEFAULT_CAM = {
    "w": 384,
    "h": 384,
    "pitch": 192,      # 33.75 deg downward (OSRS gameplay pitch)
    "npc_yaw": 1856,   # Front 3/4 view (326 deg)
    "dist": 1750.0,
    "fill_frac": 0.31, # Standing max-span fills 31% of viewport -> zero edge clipping on wide swings/sprawls
}


# ---------------------------------------------------------------------------
# Rev-239 NPC & Visible Mesh Loader
# ---------------------------------------------------------------------------
def decode_npc_rev239(data: bytes) -> dict[str, Any]:
    """Decode rev-239 Archive 2 File 9 NPC definition (mirror of rust-client/src/npc.rs)."""
    i = 0
    out: dict[str, Any] = {"models": [], "scale": [128, 128], "size": 1, "anims": {}, "name": ""}

    def u8() -> int:
        nonlocal i
        v = data[i]
        i += 1
        return v

    def u16() -> int:
        nonlocal i
        v = (data[i] << 8) | data[i + 1]
        i += 2
        return v

    def u32() -> int:
        nonlocal i
        v = struct.unpack(">I", data[i : i + 4])[0]
        i += 4
        return v

    def s8() -> int:
        v = u8()
        return v - 256 if v >= 128 else v

    def string() -> str:
        nonlocal i
        j = data.index(0, i)
        s = data[i:j].decode("latin1")
        i = j + 1
        return s

    def lsmart() -> int:
        nonlocal i
        if data[i] & 128:
            return u32() & 0x7FFFFFFF
        return u16()

    def usmart() -> int:
        nonlocal i
        if data[i] < 128:
            return u8()
        return u16() - 32768

    while i < len(data):
        op = u8()
        if op == 0:
            break
        elif op == 1:
            out["models"] = [u16() for _ in range(u8())]
        elif op == 2:
            out["name"] = string()
        elif op == 12:
            out["size"] = u8()
        elif op == 13:
            out["anims"]["stand"] = u16()
        elif op == 14:
            out["anims"]["walk"] = u16()
        elif op in (15, 16, 18, 95, 103, 124, 126, 146):
            u16()
        elif op == 17:
            for _ in range(4):
                u16()
        elif 30 <= op <= 34:
            string()
        elif op in (40, 41):
            for _ in range(u8()):
                u16()
                u16()
        elif op == 60:
            for _ in range(u8()):
                u16()
        elif op == 61:
            out["models"] = [u32() for _ in range(u8())]
        elif op == 62:
            for _ in range(u8()):
                u32()
        elif 74 <= op <= 79:
            u16()
        elif op in (93, 99, 107, 109, 111, 122, 123, 130, 145, 147):
            pass
        elif op == 97:
            out["scale"][0] = u16()
        elif op == 98:
            out["scale"][1] = u16()
        elif op in (100, 101):
            s8()
        elif op == 102:
            mask = u8()
            for bit in range(8):
                if mask & (1 << bit):
                    lsmart()
                    usmart()
        elif op in (106, 118):
            u16()
            u16()
            if op == 118:
                u16()
            for _ in range(u8() + 1):
                u16()
        elif op in (114, 116):
            u16()
        elif op in (115, 117):
            for _ in range(4):
                u16()
        elif op == 148:
            u16()
            u8()
            u8()
        elif op in (149, 151):
            u8()
        elif op == 150:
            u8()
            u16()
            u8()
            u16()
        elif op == 152:
            u16()
            u16()
            u8()
            u8()
            for _ in range(u8()):
                u16()
        elif op == 249:
            for _ in range(u8()):
                k = u8()
                i += 3
                if k == 1:
                    string()
                elif k == 2:
                    i += 8
                else:
                    i += 4
        elif op == 251:
            u8()
            u8()
            string()
        else:
            break
    return out


def load_npc_visible_mesh(cache: AL.Cache, npc_id: int) -> dict[str, Any]:
    """Load and merge all visible (alpha < 254) model parts for an NPC, applying NPC scale."""
    info = decode_npc_rev239(cache.file(2, 9, npc_id))
    sx = info["scale"][0] / 128.0
    sy = info["scale"][1] / 128.0

    V_all, F_all, bw_all, vs_all = [], [], [], []
    v_off = 0
    has_bw = False
    for mid in info["models"]:
        m = A22.decode_model(cache.file(7, mid, 0))
        alphas = m.get("alpha")
        if alphas is not None and all(a >= 254 for a in alphas):
            continue  # Skip invisible clickbox submodels (e.g. 52585, 10338, 10340, 49299)
        V = np.array(m["vertices"], dtype=np.float64)
        V[:, 0] *= sx
        V[:, 1] *= sy
        V[:, 2] *= sx
        F = np.array(m["faces"], dtype=np.int32)
        if alphas is not None:
            F = F[np.array([a < 254 for a in alphas], dtype=bool)]
        if len(F) == 0:
            continue
        V_all.append(V)
        F_all.append(F + v_off)
        if m["bone_weights"] is not None:
            has_bw = True
            bw_all.extend(m["bone_weights"])
        else:
            bw_all.extend([[] for _ in range(len(V))])
        vs_all.extend(m["vertex_skins"] if m["vertex_skins"] is not None else [0] * len(V))
        v_off += len(V)

    return dict(
        info=info,
        V0=np.vstack(V_all),
        F=np.vstack(F_all),
        bone_weights=bw_all if has_bw else None,
        vertex_skins=vs_all,
        sx=sx,
        sy=sy,
    )


def load_loose_model(model_path: pathlib.Path) -> dict[str, Any]:
    """Load a single loose rev-239 .bin model for fast direct-file iteration mode."""
    m = A22.decode_model(model_path.read_bytes())
    V = np.array(m["vertices"], dtype=np.float64)
    F = np.array(m["faces"], dtype=np.int32)
    alphas = m.get("alpha")
    if alphas is not None:
        F = F[np.array([a < 254 for a in alphas], dtype=bool)]
    return dict(
        info={"name": model_path.stem, "size": 5, "scale": [128, 128], "models": []},
        V0=V,
        F=F,
        bone_weights=m["bone_weights"],
        vertex_skins=m["vertex_skins"] if m["vertex_skins"] is not None else [0] * len(V),
        sx=1.0,
        sy=1.0,
    )


# ---------------------------------------------------------------------------
# Fast Vectorized Sequence Evaluation (Archive 22 & Classic -> 20 ms ticks)
# ---------------------------------------------------------------------------
def _precompute_skin_arrays(V0: np.ndarray, bone_weights: list[list[tuple[int, int]]], nb: int):
    N = len(V0)
    max_k = max((len(w) for w in bone_weights), default=0)
    idx_arr = np.zeros((N, max(1, max_k)), dtype=np.int32)
    w_arr = np.zeros((N, max(1, max_k)), dtype=np.float64)
    has_w = np.zeros(N, dtype=bool)
    for i, ws in enumerate(bone_weights):
        if not ws:
            continue
        has_w[i] = True
        for k, (b, wt) in enumerate(ws):
            if 0 <= b < nb:
                idx_arr[i, k] = b
                w_arr[i, k] = wt / 255.0
    vm = V0[has_w].copy()
    vm[:, 1] = -vm[:, 1]
    vm[:, 2] = -vm[:, 2]
    return idx_arr[has_w], w_arr[has_w], has_w, vm


def _check_a22_alpha_fade(anim: dict[str, Any]) -> bool:
    """Detect whether an Archive 22 animation animates face/model alpha dissolve (e.g. Yama death 12161:
    kind=4, channel=16 ramping 0.0 -> 1.0 transparency)."""
    fade_chs = 0
    for ch in anim.get("channels", []):
        if ch.get("kind") == 4 and ch.get("channel") == 16:
            keys = ch.get("curve", {}).get("keys", [])
            if keys and max(float(k[1]) for k in keys) >= 0.85:
                fade_chs += 1
        elif ch.get("kind") == 2:
            keys = ch.get("curve", {}).get("keys", [])
            if keys and max(abs(float(k[1])) for k in keys) > 100.0:
                fade_chs += 1
    return fade_chs >= 4


def eval_cache_sequence(cache: AL.Cache, mesh: dict[str, Any], seq_id: int) -> dict[str, Any]:
    """Evaluate a cache sequence (Archive 22 or Classic) at every 20 ms client tick."""
    seq = AL.decode_sequence(cache.file(2, 12, seq_id))
    V0 = mesh["V0"]
    sx, sy = mesh["sx"], mesh["sy"]
    V0_raw = V0.copy()
    V0_raw[:, 0] /= sx
    V0_raw[:, 1] /= sy
    V0_raw[:, 2] /= sx

    if seq.get("cached_animation") is not None:
        aid = seq["cached_animation"]
        anim = A22.decode_anim(cache.file(22, aid >> 16, aid & 65535))
        base = A22.decode_base(cache.file(1, anim["base"], 0))
        return eval_a22_dict(mesh, base, anim, loop_frames=int(seq["loop_frames"]), cached_range=seq["cached_range"])

    # Classic Archive 0 frame animation expanded by frame hold lengths onto 20 ms timeline
    fids = seq["frames"]
    lens = seq["lengths"]
    T = int(sum(lens))
    frames = np.zeros((T, len(V0), 3), dtype=np.float64)
    bases_cache: dict[int, Any] = {}
    key_ticks: list[tuple[int, int]] = []
    cur = 0
    for fid, hold in zip(fids, lens):
        g, f = fid >> 16, fid & 65535
        fdata = cache.file(0, g, f)
        bid = (fdata[0] << 8) | fdata[1]
        if bid not in bases_cache:
            bases_cache[bid] = AL.decode_base(cache.file(1, bid, 0))
        fr = AL.decode_frame(fdata, bases_cache[bid])
        verts = [list(map(int, np.round(v))) for v in V0_raw]
        AL.apply_frame(verts, mesh["vertex_skins"], fr, bases_cache[bid])
        Vt = np.array(verts, dtype=np.float64)
        Vt[:, 0] *= sx
        Vt[:, 1] *= sy
        Vt[:, 2] *= sx
        key_ticks.append((cur, int(hold)))
        for dt in range(int(hold)):
            frames[cur + dt] = Vt
        cur += int(hold)
    return dict(
        mode="classic",
        T=T,
        frames_V=frames,
        key_ticks=key_ticks,
        loop_frames=int(seq["loop_frames"]),
        has_alpha_fade=False,
    )


def eval_a22_dict(
    mesh: dict[str, Any],
    base: dict[str, Any],
    anim: dict[str, Any],
    loop_frames: int = -1,
    cached_range: tuple[int, int] | None = None,
) -> dict[str, Any]:
    """Fast vectorized evaluation of an Archive 22 animation dict."""
    V0 = mesh["V0"]
    sx, sy = mesh["sx"], mesh["sy"]
    V0_raw = V0.copy()
    V0_raw[:, 0] /= sx
    V0_raw[:, 1] /= sy
    V0_raw[:, 2] /= sx
    bw = mesh["bone_weights"]
    assert bw is not None, "Archive 22 evaluation requires model bone_weights"

    rig = A22.Rig(base, anim["pose"])
    r0, r1 = cached_range if cached_range is not None else tuple(anim["range"])
    T = int(r1 - r0)
    idx_h, w_h, has_w, vm = _precompute_skin_arrays(V0_raw, bw, rig.nbones)
    frames = np.empty((T, len(V0), 3), dtype=np.float64)
    for t in range(T):
        sm = rig.skin_matrices(anim, float(r0 + t))
        M_blend = np.einsum("nk,nkij->nij", w_h, sm[idx_h])
        res = np.einsum("nij,nj->ni", M_blend[:, :3, :3], vm) + M_blend[:, :3, 3]
        out = V0_raw.copy()
        out[has_w, 0] = res[:, 0]
        out[has_w, 1] = -res[:, 1]
        out[has_w, 2] = -res[:, 2]
        out[:, 0] *= sx
        out[:, 1] *= sy
        out[:, 2] *= sx
        frames[t] = out

    return dict(
        mode="a22",
        T=T,
        frames_V=frames,
        key_ticks=None,
        loop_frames=int(loop_frames),
        has_alpha_fade=_check_a22_alpha_fade(anim),
    )


# ---------------------------------------------------------------------------
# Silhouette Extraction: (A) Native arena_view.exe & (B) Fast 3D Projection
# ---------------------------------------------------------------------------
def compute_camera_params(V_idle: np.ndarray, cam_cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = dict(DEFAULT_CAM)
    if cam_cfg:
        cfg.update(cam_cfg)
    H_stand = float(V_idle[:, 1].max() - V_idle[:, 1].min())
    W_stand = float(V_idle[:, 0].max() - V_idle[:, 0].min())
    D_stand = float(V_idle[:, 2].max() - V_idle[:, 2].min())
    span = max(H_stand, 0.90 * W_stand, 0.90 * D_stand)
    a = cfg["pitch"] * math.tau / 2048.0
    focal = (cfg["fill_frac"] * cfg["h"] * cfg["dist"]) / max(span * math.cos(a), 80.0)
    up = 0.45 * H_stand
    return dict(
        w=int(cfg["w"]),
        h=int(cfg["h"]),
        pitch=int(cfg["pitch"]),
        npc_yaw=int(cfg["npc_yaw"]),
        dist=float(cfg["dist"]),
        focal=round(focal, 2),
        up=round(up, 2),
        H_stand=round(H_stand, 1),
        span=round(span, 1),
    )


def render_native_silhouettes(
    cache_dir: pathlib.Path,
    npc_id: int,
    size: int,
    cam: dict[str, Any],
    seq_plan: dict[str, tuple[int, list[int]]],
    arena_exe: pathlib.Path = ARENA_EXE_DEFAULT,
    keep_rgb: bool = False,
) -> tuple[dict[str, dict[int, np.ndarray]], dict[str, dict[int, np.ndarray]], int]:
    """Render empty Colosseum plate + all sequences in TWO arena_view.exe calls total."""
    import inscene_boss as IB

    st = IB.stage("colosseum", size)
    bx, by = st["boss"]
    cx, cy = bx + size / 2.0, by + size / 2.0
    a = cam["pitch"] * math.tau / 2048.0
    base_lines = [
        "plane 0",
        f"size {cam['w']} {cam['h']}",
        f"focal {cam['focal']:.2f}",
        f"camera {cx:.4f} {cy:.4f} 0 {cam['dist'] * math.cos(a):.6f} {cam['dist'] * math.sin(a):.6f} {cam['up']:.2f}",
        "pin",
    ]

    seq_tokens = []
    cycle_map: list[tuple[int, str, int]] = []
    cur_start = 0
    for role, (sid, ticks) in seq_plan.items():
        seq_tokens.append(f"seq={sid}@{cur_start}")
        max_t = max(ticks) if ticks else 0
        for t in ticks:
            # arena_view ticks sequence once before drawing cycle c, so c = cur_start + max(1, t)
            # stays strictly inside [1..T-1] without hitting loop=-1 wrap at T!
            cyc = cur_start + max(1, t)
            cycle_map.append((cyc, role, t))
        cur_start += max_t + 10

    with tempfile.TemporaryDirectory() as td:
        tdp = pathlib.Path(td)
        sc_p = tdp / "plate.txt"
        sc_p.write_text("\n".join(base_lines + [f"render 1 {(tdp / 'plate').as_posix()}"]) + "\n", encoding="utf-8")
        r = subprocess.run([str(arena_exe), str(cache_dir), str(sc_p)], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"arena_view plate failed:\n{r.stderr[-1500:]}")
        plate = np.array(Image.open(tdp / "plate-0001.bmp").convert("RGB"))

        all_cycs = sorted({c for c, _, _ in cycle_map})
        c_str = ",".join(str(c) for c in all_cycs)
        npc_line = f"npc {npc_id} {bx} {by} {cam['npc_yaw']} " + " ".join(seq_tokens)
        sc_n = tdp / "npc.txt"
        sc_n.write_text("\n".join(base_lines + [npc_line, f"render {c_str} {(tdp / 'npc').as_posix()}"]) + "\n", encoding="utf-8")
        r2 = subprocess.run([str(arena_exe), str(cache_dir), str(sc_n)], capture_output=True, text=True)
        if r2.returncode != 0:
            raise RuntimeError(f"arena_view npc failed:\n{r2.stderr[-1500:]}")

        masks: dict[str, dict[int, np.ndarray]] = {r: {} for r in seq_plan}
        rgbs: dict[str, dict[int, np.ndarray]] = {r: {} for r in seq_plan}
        edge_clips = 0
        for cyc, role, t in cycle_map:
            arr = np.array(Image.open(tdp / f"npc-{cyc:04d}.bmp").convert("RGB"))
            msk = np.any(arr != plate, axis=-1)
            if msk[0, :].any() or msk[-1, :].any() or msk[:, 0].any() or msk[:, -1].any():
                edge_clips += 1
            masks[role][t] = msk
            if keep_rgb:
                rgbs[role][t] = arr

    return masks, rgbs, edge_clips


def project_silhouette_mask(Vt_osrs: np.ndarray, F: np.ndarray, cam: dict[str, Any]) -> np.ndarray:
    """Fast 3D triangle rasterization at the standardized gameplay judging camera (for direct-file mode)."""
    # OSRS coords: x right, y down, z depth. Turn model by npc_yaw around vertical Y axis.
    yaw_rad = cam["npc_yaw"] * math.tau / 2048.0
    cy, sy = math.cos(yaw_rad), math.sin(yaw_rad)
    # Apply NPC facing yaw
    x1 = Vt_osrs[:, 0] * cy + Vt_osrs[:, 2] * sy
    y1 = Vt_osrs[:, 1] + cam["up"]  # Shift target height up to origin (y_down)
    z1 = -Vt_osrs[:, 0] * sy + Vt_osrs[:, 2] * cy

    # Camera looks along +Z from (0, -dist*sin(pitch), -dist*cos(pitch)) pitched downward by pitch
    a = cam["pitch"] * math.tau / 2048.0
    cp, sp = math.cos(a), math.sin(a)
    # Translate relative to camera position
    yc = y1 + cam["dist"] * sp
    zc = z1 + cam["dist"] * cp
    # Rotate around X by -pitch to bring camera optical axis to +Z
    yr = yc * cp - zc * sp
    zr = yc * sp + zc * cp
    zr = np.maximum(zr, 10.0)

    w, h, foc = cam["w"], cam["h"], cam["focal"]
    sx = (w * 0.5) + (x1 * foc / zr)
    sy_px = (h * 0.5) + (yr * foc / zr)

    im = Image.new("L", (w, h), 0)
    dr = ImageDraw.Draw(im)
    for f0, f1, f2 in F:
        dr.polygon([(sx[f0], sy_px[f0]), (sx[f1], sy_px[f1]), (sx[f2], sy_px[f2])], fill=255)
    return np.asarray(im) > 0


def render_projected_silhouettes(
    seq_data: dict[str, dict[str, Any]],
    F: np.ndarray,
    cam: dict[str, Any],
    tick_plan: dict[str, list[int]],
) -> tuple[dict[str, dict[int, np.ndarray]], int]:
    masks: dict[str, dict[int, np.ndarray]] = {r: {} for r in tick_plan}
    edge_clips = 0
    for role, ticks in tick_plan.items():
        frames = seq_data[role]["frames_V"]
        for t in ticks:
            t_clamped = max(0, min(len(frames) - 1, t))
            msk = project_silhouette_mask(frames[t_clamped], F, cam)
            if msk[0, :].any() or msk[-1, :].any() or msk[:, 0].any() or msk[:, -1].any():
                edge_clips += 1
            masks[role][t] = msk
    return masks, edge_clips


# ---------------------------------------------------------------------------
# Core Motion Readability Metrics
# ---------------------------------------------------------------------------
def mask_iou(a: np.ndarray, b: np.ndarray) -> float:
    inter = int(np.count_nonzero(a & b))
    union = int(np.count_nonzero(a | b))
    return inter / union if union > 0 else 1.0


def footprint_area_xz(Vt: np.ndarray, F: np.ndarray, cell: float = 2.0) -> float:
    """Horizontal (x, z) ground projection footprint area in square OSRS units."""
    xs = Vt[:, 0]
    zs = Vt[:, 2]
    x0 = math.floor(xs.min() / cell) - 2
    z0 = math.floor(zs.min() / cell) - 2
    w = max(8, int(math.ceil(xs.max() / cell) - x0) + 4)
    h = max(8, int(math.ceil(zs.max() / cell) - z0) + 4)
    im = Image.new("L", (w, h), 0)
    dr = ImageDraw.Draw(im)
    px = (xs - x0 * cell) / cell
    pz = (zs - z0 * cell) / cell
    for a, b, c in F:
        dr.polygon([(px[a], pz[a]), (px[b], pz[b]), (px[c], pz[c])], fill=255)
    return float(np.count_nonzero(np.asarray(im))) * (cell * cell)


def analyze_attack_sequence(
    role: str,
    V_idle_frames: np.ndarray,
    seq_info: dict[str, Any],
    H_stand: float,
    idle_mask: np.ndarray,
    atk_masks: dict[int, np.ndarray],
    rigid_vert_mask: np.ndarray | None = None,
    tip_vert_override: int | None = None,
    is_special: bool | None = None,
) -> dict[str, Any]:
    """Compute all motion readability & kinematic metrics for one attack sequence."""
    V_atk = seq_info["frames_V"]
    T = int(seq_info["T"])
    mode = seq_info["mode"]
    key_ticks = seq_info["key_ticks"]
    if is_special is None:
        is_special = ("special" in role.lower()) or ("telegraph" in role.lower()) or ("nova" in role.lower()) or ("slam" in role.lower())

    # 1. Primary striking extremity (weapon tip / primary claw):
    #    Choose vertex with highest excess 3D arc over idle (optionally restricted to rigid verts)
    diffs_atk = np.linalg.norm(V_atk[1:] - V_atk[:-1], axis=2)
    arc_atk = diffs_atk.sum(axis=0)
    diffs_idle = np.linalg.norm(V_idle_frames[1:] - V_idle_frames[:-1], axis=2)
    rate_idle = diffs_idle.sum(axis=0) / max(1, len(V_idle_frames) - 1)
    excess_arc = arc_atk - rate_idle * max(1, T - 1)

    if tip_vert_override is not None and 0 <= tip_vert_override < V_atk.shape[1]:
        tip_idx = int(tip_vert_override)
    elif rigid_vert_mask is not None and np.any(rigid_vert_mask):
        cand = np.where(rigid_vert_mask, excess_arc, -1e18)
        tip_idx = int(np.argmax(cand))
    else:
        tip_idx = int(np.argmax(excess_arc))

    weapon_tip_travel_ratio = float(arc_atk[tip_idx] / max(H_stand, 1.0))

    # 2. Whole-body centroid displacement & travel
    cent = V_atk.mean(axis=1)
    body_disp_ratio = float(np.linalg.norm(cent - cent[0], axis=1).max() / max(H_stand, 1.0))
    body_arc_ratio = float(np.linalg.norm(cent[1:] - cent[:-1], axis=1).sum() / max(H_stand, 1.0))

    # 3. Continuous 20 ms trajectory p_cont(t) of striking tip
    #    Classic animations interpolate across keyframe centers so un-held transitions have nonzero velocity
    #    while genuinely held impact poses retain near-zero velocity!
    p_raw = V_atk[:, tip_idx, :]
    if mode == "classic" and key_ticks and len(key_ticks) >= 2:
        k_t = np.array([kt[0] + 0.5 * kt[1] for kt in key_ticks], dtype=np.float64)
        k_p = np.array([p_raw[kt[0]] for kt in key_ticks], dtype=np.float64)
        ts = np.arange(T, dtype=np.float64)
        p_cont = np.column_stack([np.interp(ts, k_t, k_p[:, ax]) for ax in range(3)])
    else:
        p_cont = p_raw

    # 3a. 5-tick triangular smoothing [1,2,3,2,1]/9 for anticipation (normalizes Jagex's 3-4 tick
    #     stepped Maya curves onto the exact same physical timescale as 50 FPS continuous Hermite!)
    ker5 = np.array([1.0, 2.0, 3.0, 2.0, 1.0]) / 9.0
    if T >= 5:
        p_sm = np.column_stack([np.convolve(np.pad(p_cont[:, ax], 2, mode="edge"), ker5, mode="valid") for ax in range(3)])
    else:
        p_sm = p_cont
    v_sm = np.gradient(p_sm, axis=0)
    sp_sm = np.linalg.norm(v_sm, axis=1)
    peak_sp_sm = float(sp_sm.max()) if T > 0 else 0.0
    t_peak = int(np.argmax(sp_sm)) if T > 0 else 0

    # Strike direction at peak smoothed velocity & impact point
    u_strike = v_sm[t_peak] / max(peak_sp_sm, 1e-6)
    s_proj = (p_sm - p_sm[0]) @ u_strike
    imp_hi = min(T, t_peak + max(18, min(40, T - t_peak)))
    t_impact = t_peak + int(np.argmax(s_proj[t_peak:imp_hi]))

    # 4. Anticipation wind-up detection (handles linear pullback, circular arc away from impact, AND overhead lift!)
    search_hi = max(1, t_peak)
    # Candidate A: pullback opposite strike direction
    t_coil_s = int(np.argmin(s_proj[: search_hi + 1]))
    gain_s = float(-s_proj[t_coil_s])
    # Candidate B: distance from impact point peaking before strike
    d_imp = np.linalg.norm(p_sm - p_sm[t_impact], axis=1)
    t_coil_d = int(np.argmax(d_imp[: search_hi + 1]))
    gain_d = float(d_imp[t_coil_d] - d_imp[0])
    # Candidate C: overhead weapon lift (-Y is up in OSRS!) before striking down/across
    y_up = -(p_sm[:, 1] - p_sm[0, 1])
    t_coil_y = int(np.argmax(y_up[: search_hi + 1]))
    gain_y = float(y_up[t_coil_y])

    best_cand = max(
        [(gain_s, t_coil_s, "pullback"), (gain_d, t_coil_d, "arc_away"), (gain_y * 0.90, t_coil_y, "overhead_lift")],
        key=lambda x: x[0],
    )
    t_coil = int(best_cand[1])
    coil_mode = best_cand[2]
    coil_vec = p_sm[t_coil] - p_sm[0]
    coil_dist = float(np.linalg.norm(coil_vec))
    coil_depth_H = coil_dist / max(H_stand, 1.0)

    # Count consecutive ticks leading into t_coil where striking tip actively moves toward coil apex
    if coil_dist > 1e-5 and t_coil > 0:
        u_coil = coil_vec / coil_dist
        coil_vel = v_sm[: t_coil + 1] @ u_coil
        antic_mask = coil_vel > 0.02 * peak_sp_sm
    else:
        antic_mask = np.zeros(max(1, t_coil + 1), dtype=bool)

    antic_frames = 0
    cur = 0
    for f in antic_mask:
        if f:
            cur += 1
            antic_frames = max(antic_frames, cur)
        else:
            cur = 0

    # 5. Hit-stop frames near strike apex/impact (crisp 3-tick central velocity <= 5% peak velocity)
    v_crisp = np.zeros_like(p_cont)
    if T >= 3:
        v_crisp[1:-1] = 0.5 * (p_cont[2:] - p_cont[:-2])
        v_crisp[0] = p_cont[1] - p_cont[0]
        v_crisp[-1] = p_cont[-1] - p_cont[-2]
    elif T == 2:
        v_crisp[0] = v_crisp[1] = p_cont[1] - p_cont[0]
    sp_crisp = np.linalg.norm(v_crisp, axis=1)
    peak_sp_crisp = float(sp_crisp.max()) if T > 0 else 0.0

    # For stepped Jagex A22 curves (e.g., 3-4 tick holds), a single hold gap inside a fast swing is <= 3 ticks;
    # evaluate hit-stop specifically in the impact arrest window [t_peak+1 .. min(T, t_impact+22)] on p_cont!
    hs_lo = max(t_peak + 1, t_impact - 5)
    hs_hi = min(T, t_impact + 22)
    thr05 = THRESHOLDS["hit_stop_vel_frac"] * peak_sp_crisp
    thr10 = 0.10 * peak_sp_crisp

    def _longest_le(arr: np.ndarray, thr: float) -> int:
        best = c = 0
        for val in arr:
            if val <= thr:
                c += 1
                best = max(best, c)
            else:
                c = 0
        return best

    hit_stop_frames = _longest_le(sp_crisp[hs_lo:hs_hi], thr05)
    hit_stop_10_frames = _longest_le(sp_crisp[hs_lo:hs_hi], thr10)

    # 6. Silhouette IoU vs idle across timeline
    ious = [(t, mask_iou(idle_mask, atk_masks[t])) for t in sorted(atk_masks)]
    apex_tick, idle_vs_apex_iou = min(ious, key=lambda kv: kv[1])

    # Wind-up silhouette break within 2 game ticks (<= 60 client ticks = 1.2 s):
    # - For strike attacks (melee/slam where impact follows peak speed within <= 15 ticks, or downward strike),
    #   measure silhouette break BEFORE the strike fires (t <= max(t_coil, t_peak - 2)).
    # - For sustained upward cast/roar specials (e.g. Yama 12145 raising halberd into a held overhead plateau
    #   where u_strike points upward (-Y) and plateau lasts > 15 ticks after t_peak), the raised plateau itself
    #   (up to min(60, t_impact)) IS the readable 2-tick telegraph!
    is_held_upward_cast = (t_impact - t_peak > 15) and (float(u_strike[1]) < -0.35)
    if is_held_upward_cast:
        wu_cut = min(THRESHOLDS["telegraph_max_ticks"], max(t_coil, t_impact))
    else:
        wu_cut = min(THRESHOLDS["telegraph_max_ticks"], max(t_coil, t_peak - 2))
    ious_wu = [(t, v) for t, v in ious if 2 <= t <= max(4, wu_cut)]
    if ious_wu:
        windup_tick, idle_vs_windup_iou = min(ious_wu, key=lambda kv: kv[1])
    else:
        windup_tick, idle_vs_windup_iou = (0, 1.0)

    ious_2t = [(t, v) for t, v in ious if t <= THRESHOLDS["telegraph_max_ticks"]]
    tick_within_2t, min_iou_within_2t = min(ious_2t, key=lambda kv: kv[1]) if ious_2t else (apex_tick, idle_vs_apex_iou)

    # 7. Per-attack Hard-Gate Evaluation
    wu_limit = THRESHOLDS["idle_vs_windup_iou_max"] if is_special else THRESHOLDS["idle_vs_windup_iou_auto_max"]
    checks = {
        "idle_vs_apex_iou": idle_vs_apex_iou <= THRESHOLDS["idle_vs_apex_iou_max"],
        "telegraph_2tick_windup": (idle_vs_windup_iou <= wu_limit) and (windup_tick <= THRESHOLDS["telegraph_max_ticks"]),
        "weapon_tip_travel_ratio": weapon_tip_travel_ratio >= THRESHOLDS["weapon_tip_travel_min"],
        "body_disp_ratio": body_disp_ratio >= THRESHOLDS["body_disp_min"],
        "anticipation_frames": (antic_frames >= THRESHOLDS["anticipation_frames_min"]) and (coil_depth_H >= THRESHOLDS["coil_depth_H_min"]),
        "hit_stop_frames": hit_stop_frames >= THRESHOLDS["hit_stop_frames_min"],
    }

    return dict(
        role=role,
        is_special=bool(is_special),
        mode=mode,
        frames_20ms=T,
        duration_s=round(T * 0.02, 2),
        tip_vert_idx=tip_idx,
        idle_vs_apex_iou=round(idle_vs_apex_iou, 4),
        apex_tick=int(apex_tick),
        idle_vs_windup_iou=round(idle_vs_windup_iou, 4),
        windup_tick=int(windup_tick),
        min_iou_within_2ticks=round(min_iou_within_2t, 4),
        tick_within_2ticks=int(tick_within_2t),
        weapon_tip_travel_ratio=round(weapon_tip_travel_ratio, 3),
        body_disp_ratio=round(body_disp_ratio, 3),
        body_arc_ratio=round(body_arc_ratio, 3),
        anticipation_frames=int(antic_frames),
        coil_tick=int(t_coil),
        coil_mode=coil_mode,
        coil_depth_H=round(coil_depth_H, 3),
        peak_strike_tick=int(t_peak),
        impact_tick=int(t_impact),
        hit_stop_frames=int(hit_stop_frames),
        hit_stop_10_frames=int(hit_stop_10_frames),
        checks=checks,
        pass_all=all(checks.values()),
    )


def evaluate_boss(
    label: str,
    mesh: dict[str, Any],
    seq_data: dict[str, dict[str, Any]],
    masks: dict[str, dict[int, np.ndarray]],
    cam: dict[str, Any],
    silhouette_source: str,
    edge_clips: int = 0,
    rigid_vert_mask: np.ndarray | None = None,
    tip_vert_override: int | None = None,
) -> dict[str, Any]:
    """Run full Motion Readability Gate across idle, attacks, attack pairs, and death."""
    assert "idle" in seq_data, "An 'idle' (or 'stand') sequence is required"
    idle_T = seq_data["idle"]["T"]
    idle_mid = idle_T // 2
    V_idle_mid = seq_data["idle"]["frames_V"][idle_mid]
    H_stand = float(V_idle_mid[:, 1].max() - V_idle_mid[:, 1].min())
    fp_idle = footprint_area_xz(V_idle_mid, mesh["F"], cell=2.0)
    idle_mask = masks["idle"][idle_mid]

    atk_roles = [r for r in seq_data if r not in ("idle", "walk", "death")]
    attacks: dict[str, Any] = {}
    apex_masks: dict[str, np.ndarray] = {}
    wu_masks: dict[str, np.ndarray] = {}

    for r in atk_roles:
        res = analyze_attack_sequence(
            r,
            seq_data["idle"]["frames_V"],
            seq_data[r],
            H_stand,
            idle_mask,
            masks[r],
            rigid_vert_mask=rigid_vert_mask,
            tip_vert_override=tip_vert_override,
        )
        attacks[r] = res
        apex_masks[r] = masks[r][res["apex_tick"]]
        wu_masks[r] = masks[r][res["windup_tick"]] if res["windup_tick"] in masks[r] else idle_mask

    # Attack-pair distinctness
    attack_pairs: dict[str, Any] = {}
    pair_all_pass = True
    for i in range(len(atk_roles)):
        for j in range(i + 1, len(atk_roles)):
            ri, rj = atk_roles[i], atk_roles[j]
            piou = round(mask_iou(apex_masks[ri], apex_masks[rj]), 4)
            wiou = round(mask_iou(wu_masks[ri], wu_masks[rj]), 4)
            ok = piou <= THRESHOLDS["attack_pair_iou_max"]
            if not ok:
                pair_all_pass = False
            attack_pairs[f"{ri}_vs_{rj}"] = dict(
                attack_pair_iou=piou,
                windup_pair_iou=wiou,
                pass_pair=ok,
            )

    # Death collapse & sprawl
    death_out: dict[str, Any] | None = None
    death_pass = True
    if "death" in seq_data:
        ds = seq_data["death"]
        Td = ds["T"]
        Vend = ds["frames_V"][-1]
        fp_end = footprint_area_xz(Vend, mesh["F"], cell=2.0)
        sprawl = round(fp_end / max(fp_idle, 1.0), 2)
        H_end = float(Vend[:, 1].max() - Vend[:, 1].min())
        end_h_pct = round(100.0 * H_end / max(H_stand, 1.0), 1)
        last_t = max(masks["death"].keys())
        d_iou = round(mask_iou(idle_mask, masks["death"][last_t]), 4)
        holds_pose = (ds["loop_frames"] == 1)
        alpha_fade = bool(ds.get("has_alpha_fade", False))
        # Physical collapse check (alpha-dissolve deaths like Yama are flagged as dissolve_death rather than sprawl fail)
        if alpha_fade and d_iou <= 0.35:
            sprawl_ok = True
            height_ok = True
        else:
            sprawl_ok = sprawl >= THRESHOLDS["death_sprawl_min"]
            height_ok = end_h_pct <= THRESHOLDS["death_end_height_pct_max"]
        hold_ok = holds_pose if THRESHOLDS["death_require_hold_loop"] else True
        death_checks = dict(
            death_sprawl_ratio=sprawl_ok,
            death_end_height_pct=height_ok,
            death_holds_pose=hold_ok,
        )
        death_pass = all(death_checks.values())
        death_out = dict(
            frames_20ms=Td,
            duration_s=round(Td * 0.02, 2),
            loop_frames=int(ds["loop_frames"]),
            has_alpha_fade=alpha_fade,
            death_sprawl_ratio=sprawl,
            death_end_height_pct=end_h_pct,
            death_vs_idle_iou=d_iou,
            checks=death_checks,
            pass_all=death_pass,
        )

    # Overall Hard-Gate Verdict
    all_attacks_pass = all(a["pass_all"] for a in attacks.values()) if attacks else True
    hard_gate_pass = all_attacks_pass and pair_all_pass and death_pass

    failures = []
    for r, a in attacks.items():
        for k, ok in a["checks"].items():
            if not ok:
                failures.append(f"{r}.{k}")
    for pk, pv in attack_pairs.items():
        if not pv["pass_pair"]:
            failures.append(f"pair.{pk}({pv['attack_pair_iou']:.3f}>{THRESHOLDS['attack_pair_iou_max']})")
    if death_out and not death_out["pass_all"]:
        for k, ok in death_out["checks"].items():
            if not ok:
                failures.append(f"death.{k}")

    return dict(
        label=label,
        silhouette_source=silhouette_source,
        standing_height_u=round(H_stand, 1),
        idle_footprint_u2=round(fp_idle, 1),
        camera=cam,
        edge_clips=int(edge_clips),
        thresholds=THRESHOLDS,
        attacks=attacks,
        attack_pairs=attack_pairs,
        death=death_out,
        hard_gate_pass=hard_gate_pass,
        failures=failures,
    )


def evaluate_cache_boss(
    cache_dir: pathlib.Path,
    npc_id: int,
    seqs: dict[str, int],
    label: str | None = None,
    arena_exe: pathlib.Path = ARENA_EXE_DEFAULT,
    rigid_vert_mask: np.ndarray | None = None,
    tip_vert_override: int | None = None,
    keep_rgb: bool = False,
    cam_cfg: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, dict[int, np.ndarray]], dict[str, dict[int, np.ndarray]]]:
    """Authoritative cache + native arena_view.exe evaluation.
    Returns (report_dict, masks_by_role_tick, rgbs_by_role_tick).
    """
    cache = AL.Cache(cache_dir)
    mesh = load_npc_visible_mesh(cache, npc_id)
    size = int(mesh["info"]["size"])
    norm_seqs = {("idle" if k == "stand" else k): int(v) for k, v in seqs.items()}
    seq_data = {r: eval_cache_sequence(cache, mesh, sid) for r, sid in norm_seqs.items()}

    idle_mid = seq_data["idle"]["T"] // 2
    V_idle_mid = seq_data["idle"]["frames_V"][idle_mid]
    cam = compute_camera_params(V_idle_mid, cam_cfg)

    plan: dict[str, tuple[int, list[int]]] = {}
    plan["idle"] = (norm_seqs["idle"], [1, idle_mid])
    for r, sid in norm_seqs.items():
        if r in ("idle", "walk", "death"):
            continue
        T = seq_data[r]["T"]
        step = 2 if T <= 150 else 3
        ticks = list(range(1, T, step))
        if ticks[-1] != T - 1:
            ticks.append(T - 1)
        plan[r] = (sid, ticks)
    if "death" in norm_seqs:
        Td = seq_data["death"]["T"]
        plan["death"] = (norm_seqs["death"], [1, max(1, Td // 2), max(1, Td - 2)])

    masks, rgbs, edge_clips = render_native_silhouettes(cache_dir, npc_id, size, cam, plan, arena_exe=arena_exe, keep_rgb=keep_rgb)
    boss_label = label or f"{mesh['info'].get('name') or 'NPC'} ({npc_id})"
    report = evaluate_boss(
        boss_label,
        mesh,
        seq_data,
        masks,
        cam,
        silhouette_source="arena_view_native",
        edge_clips=edge_clips,
        rigid_vert_mask=rigid_vert_mask,
        tip_vert_override=tip_vert_override,
    )
    return report, masks, rgbs


def evaluate_a22_files(
    model_path: pathlib.Path,
    base_path: pathlib.Path,
    anim_paths: dict[str, pathlib.Path],
    label: str | None = None,
    rigid_vert_mask: np.ndarray | None = None,
    tip_vert_override: int | None = None,
    cam_cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Fast direct-file evaluation using 3D projected silhouettes (for iteration loops).
    For final gate sign-off, pack and run evaluate_cache_boss() with native arena_view.exe.
    """
    mesh = load_loose_model(model_path)
    base = A22.decode_base(base_path.read_bytes())
    norm_paths = {("idle" if k == "stand" else k): pathlib.Path(v) for k, v in anim_paths.items()}
    seq_data = {}
    for r, p in norm_paths.items():
        anim = A22.decode_anim(p.read_bytes())
        loop_f = 1 if r == "death" else (anim["range"][1] - anim["range"][0] if r in ("idle", "walk") else -1)
        seq_data[r] = eval_a22_dict(mesh, base, anim, loop_frames=loop_f)

    idle_mid = seq_data["idle"]["T"] // 2
    V_idle_mid = seq_data["idle"]["frames_V"][idle_mid]
    cam = compute_camera_params(V_idle_mid, cam_cfg)

    tick_plan: dict[str, list[int]] = {"idle": [0, idle_mid]}
    for r in norm_paths:
        if r in ("idle", "walk", "death"):
            continue
        T = seq_data[r]["T"]
        step = 2 if T <= 150 else 3
        ticks = list(range(0, T, step))
        if ticks[-1] != T - 1:
            ticks.append(T - 1)
        tick_plan[r] = ticks
    if "death" in norm_paths:
        Td = seq_data["death"]["T"]
        tick_plan["death"] = [0, Td // 2, Td - 1]

    masks, edge_clips = render_projected_silhouettes(seq_data, mesh["F"], cam, tick_plan)
    return evaluate_boss(
        label or model_path.stem,
        mesh,
        seq_data,
        masks,
        cam,
        silhouette_source="projected_3d_fast",
        edge_clips=edge_clips,
        rigid_vert_mask=rigid_vert_mask,
        tip_vert_override=tip_vert_override,
    )


# ---------------------------------------------------------------------------
# CLI Formatting & Entry Point
# ---------------------------------------------------------------------------
def print_report(rep: dict[str, Any]) -> None:
    status = "PASS" if rep["hard_gate_pass"] else "FAIL"
    print(f"\n=== MOTIONDELTA ({rep['silhouette_source']}): {rep['label']} -> HARD_GATE={status} ===")
    print(
        f"  H={rep['standing_height_u']}u | cam={rep['camera']['w']}x{rep['camera']['h']} "
        f"pitch={rep['camera']['pitch']} yaw={rep['camera']['npc_yaw']} focal={rep['camera']['focal']} "
        f"edge_clips={rep['edge_clips']}"
    )
    print(
        f"  {'Attack':<12} {'T':>4} {'IoU_Ap':>7} {'IoU_WU':>7} {'<=2t':>6} "
        f"{'Tip/H':>6} {'Body/H':>7} {'Antic':>6} {'CoilH':>6} {'HitSt':>6} {'Gate':>6}"
    )
    for r, a in rep["attacks"].items():
        g = "PASS" if a["pass_all"] else "FAIL"
        print(
            f"  {r:<12} {a['frames_20ms']:>4} {a['idle_vs_apex_iou']:>7.3f} {a['idle_vs_windup_iou']:>7.3f} "
            f"{a['min_iou_within_2ticks']:>6.3f} {a['weapon_tip_travel_ratio']:>5.2f}H "
            f"{a['body_disp_ratio']:>6.2f}H {a['anticipation_frames']:>5}t {a['coil_depth_H']:>5.2f}H "
            f"{a['hit_stop_frames']:>5}t {g:>6}"
        )
    if rep["attack_pairs"]:
        for pk, pv in rep["attack_pairs"].items():
            g = "PASS" if pv["pass_pair"] else "FAIL"
            print(f"  pair {pk:<24s}: apex_IoU={pv['attack_pair_iou']:.3f} (windup_IoU={pv['windup_pair_iou']:.3f}) [{g}]")
    if rep["death"]:
        d = rep["death"]
        g = "PASS" if d["pass_all"] else "FAIL"
        fade_note = " [alpha-dissolve]" if d["has_alpha_fade"] else ""
        print(
            f"  death: sprawl={d['death_sprawl_ratio']:.2f}x | end_H={d['death_end_height_pct']:.1f}% | "
            f"loop={d['loop_frames']} | death_IoU={d['death_vs_idle_iou']:.3f}{fade_note} [{g}]"
        )
    if rep["failures"]:
        print(f"  FAILED CHECKS: {', '.join(rep['failures'])}")


def _parse_kv_int(spec: str) -> dict[str, int]:
    out: dict[str, int] = {}
    for tok in spec.split(","):
        tok = tok.strip()
        if not tok:
            continue
        k, v = tok.split("=", 1)
        out[k.strip()] = int(v.strip())
    return out


def _parse_kv_path(items: list[str]) -> dict[str, pathlib.Path]:
    out: dict[str, pathlib.Path] = {}
    for tok in items:
        k, v = tok.split(":", 1)
        out[k.strip()] = pathlib.Path(v.strip())
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Empirically Calibrated Boss Motion Readability Hard Gate (motiondelta.py)")
    ap.add_argument("--cache", type=pathlib.Path, help="Rev-239 cache directory (authoritative arena_view.exe mode)")
    ap.add_argument("--npc", type=int, help="NPC ID inside --cache")
    ap.add_argument("--seqs", type=str, help="Comma-separated role=seq_id map (e.g. idle=10874,melee=10883,special_a=10885,death=10888)")
    ap.add_argument("--model", type=pathlib.Path, help="Loose .bin model (fast projected 3D iteration mode)")
    ap.add_argument("--base", type=pathlib.Path, help="Loose Archive 1 base_*.dat (for --model mode)")
    ap.add_argument("--anims", nargs="+", help="role:anim_path pairs (for --model mode)")
    ap.add_argument("--rigid-mask", type=pathlib.Path, help="Optional rigid_vert_mask.npy to exclude cloth from tip search")
    ap.add_argument("--tip-vert", type=int, help="Optional explicit weapon-tip vertex index")
    ap.add_argument("--label", type=str, help="Display label for report")
    ap.add_argument("--arena-exe", type=pathlib.Path, default=ARENA_EXE_DEFAULT)
    ap.add_argument("--json", type=pathlib.Path, help="Write full JSON metrics report")
    ap.add_argument("--no-fail", action="store_true", help="Exit 0 even if hard gate fails")
    args = ap.parse_args()

    rigid_mask = np.load(args.rigid_mask) if args.rigid_mask else None

    if args.cache is not None:
        if args.npc is None or not args.seqs:
            ap.error("--cache requires --npc and --seqs")
        rep, _, _ = evaluate_cache_boss(
            args.cache,
            args.npc,
            _parse_kv_int(args.seqs),
            label=args.label,
            arena_exe=args.arena_exe,
            rigid_vert_mask=rigid_mask,
            tip_vert_override=args.tip_vert,
        )
    elif args.model is not None:
        if args.base is None or not args.anims:
            ap.error("--model requires --base and --anims")
        rep = evaluate_a22_files(
            args.model,
            args.base,
            _parse_kv_path(args.anims),
            label=args.label,
            rigid_vert_mask=rigid_mask,
            tip_vert_override=args.tip_vert,
        )
    else:
        ap.error("Specify either --cache + --npc + --seqs OR --model + --base + --anims")

    print_report(rep)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    return 0 if (rep["hard_gate_pass"] or args.no_fail) else 1


if __name__ == "__main__":
    raise SystemExit(main())
