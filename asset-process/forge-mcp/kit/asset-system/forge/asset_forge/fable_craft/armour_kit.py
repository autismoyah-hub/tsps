"""Portable Fable Armour Craft Toolkit (`asset_forge.fable_craft.armour_kit`).

100% portable, cache-path-agnostic implementation of Fable's Goal v6 Strong `armour-01`
craft system (`fig.py`, `ossuary.py`, `clear.py`, `sheets.py`, `fit.py`, `female_warp.py`):
  - `Piece` & `Design` donor-base loader preserving exact donor `vertex_skins`, `face_skins`,
    `priorities`, and open seam rings.
  - `shave(...)`: smoothly pulls donor signature vertices onto an ellipsoid (zero holes).
  - `conform(...)`: ray-casts new authored plates onto the male and female donor surfaces
    separately, with rigid `nearest_rigid` anchor labeling, exact donor priority preservation,
    and whole-unit 0.5u lift clearance against the donor mesh.
  - `relief(..., pits=[...])`: planar/curved plate with painted zones and recessed pits
    (eyes & visor slits) plus `horn`, `prism`, `blade`, `blob`, `sheet`, `arcpts`, `claw`.
  - `female_warp(...)`: symmetric portable Male -> Female anatomical displacement warp +
    exact measured OSRS seam-ring snapping (collar, neck, wrist, waist, hip, ankle).
  - `check_bare_head_standoff(...)`: ray-cast bare-head stand-off fit checker targeting
    `1–2 u` median stand-off (preventing 4–5u bucket helms).
  - `compose_armour_review_sheets(...)`: exact `card_r17.png`-style `full`, `game`, `helm`,
    and `motion` review sheet composer (uses `w1b_lab.exe` + `osrs-cache-239` via
    `asset_forge.paths` when present, else standalone `osrs_renderer` fallback).

Authoring ("kit") coordinates: `(x, d, h)` where `+x` is character's LEFT, `-d` is FRONT,
`+h` is UP. Cache coordinates: `(x, -h, d)` (Y-down).
"""
from __future__ import annotations

import copy
import json
import math
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable, Sequence

import numpy as np
from PIL import Image, ImageDraw

from .. import osrs_codec, osrs_renderer, paths
from ..a22_rig_builder import measure_tri_tri_crossings
from .mesh_kit import Mesh, connected_components, earclip, pack, unpack, weld_vertices

# Canonical OSRS player vertex-skin label constants (rev-239)
R_SH, L_SH = 21, 25
R_UA, L_UA = 20, 26
R_FA, L_FA = 19, 22
R_TH, L_TH = 44, 43
R_KN, L_KN = 33, 36
R_SHIN, L_SHIN = 32, 38
HEAD, CHEST, PELVIS, HIPRING = 1, 8, 41, 29
ARM_LABELS = {17, 18, 19, 20, 21, 22, 23, 24, 25, 26}
R_ARM_LABELS = {17, 18, 19, 20, 21, 67, 27}
L_ARM_LABELS = {22, 23, 24, 25, 26, 68, 28}
R_LEG_LABELS = {42, 44, 34, 31, 32, 33, 80, 83, 77, 166, 48, 45}
L_LEG_LABELS = {40, 43, 35, 37, 38, 36, 81, 82, 76, 167, 47, 46}

MIRROR_LABEL: dict[int, int] = {
    21: 25, 25: 21, 20: 26, 26: 20, 19: 22, 22: 19, 17: 23, 23: 17, 18: 24, 24: 18,
    44: 43, 43: 44, 33: 36, 36: 33, 32: 38, 38: 32, 34: 35, 35: 34, 31: 37, 37: 31,
    42: 40, 40: 42,
}

# Measured rev-239 real endgame reference sets (helm, body, legs item IDs)
REAL_ARMOUR_SETS: dict[str, dict[str, Any]] = {
    "torva": {"name": "Torva", "ids": (26382, 26384, 26386)},
    "sangtorva": {"name": "Sanguine Torva", "ids": (28254, 28256, 28258)},
    "oath": {"name": "Oathplate", "ids": (30750, 30753, 30756)},
    "radiant": {"name": "Radiant Oathplate", "ids": (30777, 30779, 30781)},
    "justiciar": {"name": "Justiciar", "ids": (22326, 22327, 22328)},
    "masori": {"name": "Masori (f)", "ids": (27235, 27238, 27241)},
    "ancestral": {"name": "Ancestral", "ids": (21018, 21021, 21024)},
    "virtus": {"name": "Virtus", "ids": (26241, 26243, 26245)},
    "inquisitor": {"name": "Inquisitor's", "ids": (24419, 24420, 24421)},
    "bandos_fg": {"name": "Bandos + Neitiznot faceguard", "ids": (24271, 11832, 11834)},
    "bandos_serp": {"name": "Bandos + Serpentine helm", "ids": (12931, 11832, 11834)},
}

SLOTS = ("helm", "body", "legs")
NEUTRAL_GLOVES_ID = 7462   # Barrows gloves
NEUTRAL_BOOTS_ID = 11836   # Bandos boots
STAND_SEQ, WALK_SEQ, RUN_SEQ, ATTACK_SEQ = 808, 819, 824, 390

# Measured rev-239 male -> female seam-ring correspondence (x, height_up, z) -> ((fx, fh, fz), slot_label_map)
FEMALE_SEAMS: dict[tuple[int, int, int], tuple[tuple[int, int, int], dict[str, int]]] = {
    # collar
    (-7, 164, -8): ((-4, 161, -3), {"head": 49, "helm": 49, "body": 8}),
    (7, 164, -8): ((4, 161, -3), {"head": 49, "helm": 49, "body": 8}),
    (-7, 165, 4): ((-5, 162, 5), {"head": 2, "helm": 2, "body": 94}),
    (7, 165, 4): ((5, 162, 5), {"head": 2, "helm": 2, "body": 94}),
    # neck
    (-3, 169, -9): ((-1, 168, -5), {}),
    (3, 169, -9): ((1, 168, -5), {}),
    (-5, 173, 2): ((-3, 169, 3), {}),
    (5, 173, 2): ((3, 169, 3), {}),
    # wrist
    (-32, 114, -2): ((-26, 110, 0), {}),
    (-25, 114, -2): ((-21, 110, 0), {}),
    (-25, 114, 4): ((-21, 110, 4), {}),
    (-32, 114, 4): ((-26, 110, 4), {}),
    (32, 114, -2): ((26, 110, 0), {}),
    (25, 114, -2): ((21, 110, 0), {}),
    (25, 114, 4): ((21, 110, 4), {}),
    (32, 114, 4): ((26, 110, 4), {}),
    # waist (symmetricized fallback available via symmetric=True)
    (-13, 114, 8): ((-13, 121, 5), {"body": 4, "legs": 30}),
    (13, 114, 8): ((12, 121, 5), {"body": 4, "legs": 30}),
    (-13, 114, -8): ((-10, 121, -8), {"body": 4, "legs": 30}),
    (13, 114, -8): ((9, 121, -8), {"body": 4, "legs": 30}),
    (-11, 114, -8): ((-10, 121, -8), {"body": 4}),
    (11, 114, -8): ((9, 121, -8), {"body": 4}),
    # hip ring
    (-13, 110, 8): ((-13, 117, 9), {}),
    (13, 110, 8): ((12, 117, 9), {}),
    (-13, 110, -8): ((-10, 117, -10), {}),
    (13, 110, -8): ((9, 117, -10), {}),
    # ankle
    (-12, 18, -4): ((-11, 17, -3), {}),
    (-6, 18, -4): ((-6, 17, -3), {}),
    (-12, 19, 6): ((-11, 18, 3), {}),
    (-6, 19, 6): ((-6, 18, 3), {}),
    (12, 18, -4): ((12, 17, -3), {}),
    (6, 18, -4): ((7, 17, -3), {}),
    (12, 19, 6): ((12, 18, 3), {}),
    (6, 19, 6): ((7, 18, 3), {}),
}

WEAPON_FEMALE_SHIFT = (4.0, -5.0, 1.0)   # (x, height_up, z)
SHIELD_FEMALE_SHIFT = (-5.0, -7.0, 1.0)


def to_cache(Vk: np.ndarray | Sequence[Sequence[float]]) -> np.ndarray:
    """Convert kit coordinates `(x, d, h)` to OSRS cache coordinates `(x, -h, d)`."""
    arr = np.asarray(Vk, dtype=np.float64).reshape(-1, 3)
    return np.column_stack([arr[:, 0], -arr[:, 2], arr[:, 1]])


def from_cache(Vc: np.ndarray | Sequence[Sequence[float]]) -> np.ndarray:
    """Convert OSRS cache coordinates `(x, y_down, z)` to kit coordinates `(x, z, -y_down)`."""
    arr = np.asarray(Vc, dtype=np.float64).reshape(-1, 3)
    return np.column_stack([arr[:, 0], arr[:, 2], -arr[:, 1]])


def limb_class(label: int) -> int:
    """Classify an OSRS vertex skin label: 0=core, 1=R_ARM, 2=L_ARM, 3=R_LEG, 4=L_LEG."""
    li = int(label)
    if li in R_ARM_LABELS:
        return 1
    if li in L_ARM_LABELS:
        return 2
    if li in R_LEG_LABELS:
        return 3
    if li in L_LEG_LABELS:
        return 4
    return 0


def female_warp(
    V_male: np.ndarray,
    vertex_skins: Sequence[int] | np.ndarray | None = None,
    slot: str = "body",
    *,
    snap_seams: bool = True,
    symmetric: bool = True,
    rounded: bool = False,
) -> tuple[np.ndarray, list[int]]:
    """Portable, symmetric Male -> Female worn-coordinate displacement warp (cache coords `(x, y_down, z)`).

    Uses measured rev-239 anatomical proportions (narrower shoulders `0.86x`, slimmer torso `0.88x`,
    shorter torso / longer legs `+6..7u` waist rise, `-5u` crown drop, `0.93x` helm width) +
    exact rev-239 seam-ring landmark interpolation (`FEMALE_SEAMS`). Zero external pickle/cache required.
    """
    Vm = np.asarray(V_male, dtype=np.float64).reshape(-1, 3)
    labels = [int(x) for x in vertex_skins] if vertex_skins is not None else [CHEST] * len(Vm)
    if len(Vm) == 0:
        return Vm.copy(), labels

    sl = str(slot).lower()
    if sl == "weapon":
        s = WEAPON_FEMALE_SHIFT
        out = Vm + np.array([s[0], -s[1], s[2]], dtype=np.float64)
        return (np.rint(out).astype(np.int32) if rounded else out), labels
    if sl == "shield":
        s = SHIELD_FEMALE_SHIFT
        out = Vm + np.array([s[0], -s[1], s[2]], dtype=np.float64)
        return (np.rint(out).astype(np.int32) if rounded else out), labels

    # Build landmark displacement field from exact FEMALE_SEAMS (optionally symmetrized in X)
    lm_a: list[list[float]] = []
    lm_d: list[list[float]] = []
    for (mx, mh, mz), ((fx, fh, fz), _) in FEMALE_SEAMS.items():
        if symmetric:
            # Enforce exact left-right symmetry in X so mirrored plates stay symmetric
            fx_sym = math.copysign(0.5 * (abs(fx) + abs(FEMALE_SEAMS.get((-mx, mh, mz), ((fx, fh, fz), {}))[0][0])), mx) if mx != 0 else 0.0
        else:
            fx_sym = float(fx)
        ma = [float(mx), float(-mh), float(mz)]
        fb = [float(fx_sym), float(-fh), float(fz)]
        lm_a.append(ma)
        lm_d.append([fb[0] - ma[0], fb[1] - ma[1], fb[2] - ma[2]])
    A_lm = np.asarray(lm_a, dtype=np.float64)
    D_lm = np.asarray(lm_d, dtype=np.float64)

    out = Vm.copy()
    for i in range(len(Vm)):
        x, y_down, z = float(Vm[i, 0]), float(Vm[i, 1]), float(Vm[i, 2])
        h = -y_down
        lc = limb_class(labels[i]) if i < len(labels) else 0

        if sl in ("helm", "head"):
            # Female helm: ~7% narrower, ~5u lower, slightly shallower
            nx = x * 0.93
            nh = h - 4.5 + (h - 180.0) * (-0.04)
            nz = z * 0.94 + 1.0
            out[i] = [nx, -nh, nz]
        elif sl == "legs":
            # Female legs: longer legs (+6u waist), slimmer thighs/hips
            t_leg = max(0.0, min(1.0, (h - 18.0) / max(114.0 - 18.0, 1.0)))
            nx = x * (0.94 - 0.06 * t_leg)
            nh = h + 6.5 * t_leg - 1.0 * (1.0 - t_leg)
            nz = z * 0.92 + 0.5 * t_leg
            out[i] = [nx, -nh, nz]
        else:
            # Body/arms/hands/feet: anatomical shoulder/arm narrowing + smooth seam-landmark blend
            if lc in (1, 2):
                # Arms move inward ~5u and down ~3u on female rig
                nx = x * 0.84
                nh = h - 3.5
                nz = z * 0.94 + 1.0
                out[i] = [nx, -nh, nz]
            else:
                # Torso: shorter waist-to-collar (waist +6u, collar -3u), slimmer X
                t_up = max(0.0, min(1.0, (h - 114.0) / max(164.0 - 114.0, 1.0)))
                nx = x * (0.86 + 0.04 * (1.0 - t_up))
                nh = h + 6.5 * (1.0 - t_up) - 3.0 * t_up
                nz = z * 0.90 + 1.2 * t_up
                out[i] = [nx, -nh, nz]

        # Blend smoothly toward exact measured seam landmarks within 18u
        d2 = np.sum((A_lm - Vm[i]) ** 2, axis=1)
        min_d = math.sqrt(float(d2.min()))
        if min_d < 18.0:
            w = np.exp(-d2 / (2.0 * 9.0 * 9.0)) + 1e-12
            lm_pos = Vm[i] + (D_lm * w[:, None]).sum(axis=0) / w.sum()
            alpha = max(0.0, min(1.0, 1.0 - min_d / 18.0)) ** 2
            out[i] = (1.0 - alpha) * out[i] + alpha * lm_pos

    if snap_seams:
        for i in range(len(Vm)):
            key = (int(round(Vm[i, 0])), int(round(-Vm[i, 1])), int(round(Vm[i, 2])))
            if key in FEMALE_SEAMS:
                to, lab_map = FEMALE_SEAMS[key]
                out[i] = [float(to[0]), float(-to[1]), float(to[2])]
                if sl in lab_map:
                    labels[i] = int(lab_map[sl])

    return (np.rint(out).astype(np.int32) if rounded else out), labels


def generic_zone(h: int, s: int, l: int) -> str:
    """Default donor colour-zone classifier (accent / second / dark / trim / main)."""
    if s >= 5:
        return "accent"
    if s >= 2:
        return "second"
    if l <= 14:
        return "dark"
    if l >= 58:
        return "trim"
    return "main"


def _edges_stats(V: np.ndarray, F: np.ndarray, *, drop_degenerate: bool = False) -> dict[str, int]:
    if len(F) == 0:
        return {"open_edges": 0, "nonmanifold_edges": 0, "degenerate_faces": 0}
    Vq = np.rint(V).astype(np.int64)
    t = Vq[F].astype(np.float64)
    area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    degen_mask = area <= 1e-9
    degen_cnt = int(degen_mask.sum())
    F_eff = F[~degen_mask] if drop_degenerate else F
    if len(F_eff) == 0:
        return {"open_edges": 0, "nonmanifold_edges": 0, "degenerate_faces": degen_cnt}
    _, inv = np.unique(Vq, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    Fw = inv[F_eff]
    e = np.sort(np.concatenate([Fw[:, [0, 1]], Fw[:, [1, 2]], Fw[:, [2, 0]]], axis=0), axis=1)
    e = e[e[:, 0] != e[:, 1]]
    if len(e) == 0:
        return {"open_edges": 0, "nonmanifold_edges": 0, "degenerate_faces": degen_cnt}
    _, cnt = np.unique(e, axis=0, return_counts=True)
    return {
        "open_edges": int((cnt == 1).sum()),
        "nonmanifold_edges": int((cnt > 2).sum()),
        "degenerate_faces": degen_cnt,
    }


def check_shave_no_new_open_edges(
    before_piece: "Piece | str | Path",
    after_piece: "Piece | str | Path",
    *,
    simulate_save_drop: bool = True,
    raise_on_fail: bool = False,
) -> dict[str, Any]:
    """Verify `shave()` introduced ZERO new open edges (`open_edges(after) <= open_edges(before)`).

    Simulates `Piece.save()` whole-unit integer quantization + degenerate-face pruning by default so
    collinearly-flattened pauldron cap triangles that would open holes on export are caught immediately.
    """
    bp = before_piece if isinstance(before_piece, Piece) else Piece.from_bin(before_piece)
    ap = after_piece if isinstance(after_piece, Piece) else Piece.from_bin(after_piece)
    st_b = _edges_stats(bp.V, bp.F, drop_degenerate=simulate_save_drop)
    st_a = _edges_stats(ap.V, ap.F, drop_degenerate=simulate_save_drop)
    ob = int(st_b["open_edges"])
    oa = int(st_a["open_edges"])
    ok = oa <= ob
    res = {
        "gate": "shave_no_new_open_edges",
        "ok": ok,
        "open_edges_before": ob,
        "open_edges_after": oa,
        "new_open_edges": max(0, oa - ob),
        "nonmanifold_edges_before": int(st_b["nonmanifold_edges"]),
        "nonmanifold_edges_after": int(st_a["nonmanifold_edges"]),
        "degenerate_before": int(st_b["degenerate_faces"]),
        "degenerate_after": int(st_a["degenerate_faces"]),
        "faces_before": int(len(bp.F)),
        "faces_after": int(len(ap.F)),
    }
    if raise_on_fail and not ok:
        raise AssertionError(
            f"shave() opened {oa - ob} new open edge(s) (before={ob}, after={oa}, faces {len(bp.F)}->{len(ap.F)}). "
            "Never delete faces on donor pauldrons — project smoothly onto the shave ellipsoid!"
        )
    return res


class Piece:
    """Editable rev-239 worn model preserving donor vertex_skins, face_skins, priorities & tags."""

    def __init__(
        self,
        V: np.ndarray,
        F: np.ndarray,
        C: Sequence[int] | np.ndarray,
        P: Sequence[int] | np.ndarray,
        VS: Sequence[int] | np.ndarray,
        FS: Sequence[int] | np.ndarray,
        RT: Sequence[int] | np.ndarray | None = None,
        TAG: Sequence[str] | np.ndarray | None = None,
    ) -> None:
        self.V = np.array(V, dtype=np.float64).reshape(-1, 3)
        self.F = np.array(F, dtype=np.int64).reshape(-1, 3)
        n = len(self.F)
        self.C = np.array(C, dtype=np.int64)
        self.P = np.array(P, dtype=np.int64)
        self.VS = np.array(VS, dtype=np.int64)
        self.FS = np.array(FS, dtype=np.int64)
        self.RT = np.zeros(n, dtype=np.int64) if RT is None else np.array(RT, dtype=np.int64)
        self.TAG = np.array(["donor"] * n, dtype=object) if TAG is None else np.array(TAG, dtype=object)

    @classmethod
    def from_bin(cls, bin_path: str | Path) -> "Piece":
        m = osrs_codec.decode_model(Path(bin_path).read_bytes())
        nv = len(m["vertices"])
        nf = len(m["faces"])
        return cls(
            V=np.asarray(m["vertices"], dtype=np.float64),
            F=np.asarray(m["faces"], dtype=np.int64),
            C=m["colors"],
            P=m.get("priorities") or [0] * nf,
            VS=m.get("vertex_skins") or [0] * nv,
            FS=m.get("face_skins") or [0] * nf,
            RT=m.get("render_types") or [0] * nf,
        )

    def copy(self) -> "Piece":
        return copy.deepcopy(self)

    @property
    def h(self) -> np.ndarray:
        return -self.V[:, 1]

    def fcen(self) -> np.ndarray:
        return self.V[self.F].mean(axis=1)

    def fnorm(self) -> np.ndarray:
        t = self.V[self.F]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)

    def keep(self, mask: Sequence[bool] | np.ndarray) -> "Piece":
        m = np.asarray(mask, dtype=bool)
        self.F = self.F[m]
        self.C = self.C[m]
        self.P = self.P[m]
        self.FS = self.FS[m]
        self.RT = self.RT[m]
        self.TAG = self.TAG[m]
        return self

    def drop(self, mask: Sequence[bool] | np.ndarray) -> "Piece":
        return self.keep(~np.asarray(mask, dtype=bool))

    def compact(self) -> "Piece":
        if len(self.F) == 0:
            self.V = np.zeros((0, 3), dtype=np.float64)
            self.VS = np.zeros((0,), dtype=np.int64)
            return self
        used = np.unique(self.F)
        rm = -np.ones(len(self.V), dtype=np.int64)
        rm[used] = np.arange(len(used), dtype=np.int64)
        self.V = self.V[used]
        self.VS = self.VS[used]
        self.F = rm[self.F]
        return self

    def add(
        self,
        V: np.ndarray,
        F: np.ndarray,
        C: int | Sequence[int] | np.ndarray,
        prio: int | Sequence[int] | np.ndarray,
        vlabel: int | Sequence[int] | np.ndarray | tuple[str, Any] | str,
        flabel: int | Sequence[int] | np.ndarray | str = "nearest",
        tag: str = "new",
        rt: int | Sequence[int] | np.ndarray = 0,
    ) -> "Piece":
        """Append geometry preserving rigid vertex/face skinning anchors.

        `vlabel` accepts:
          - `int` or per-vertex array
          - `"nearest"` / `("nearest", allowed_labels_or_None)`: per-vertex nearest donor skin label
          - `"nearest_rigid"` / `("nearest_rigid", allowed_labels_or_None)`: ONE rigid anchor label
            per connected plate component (matches `armour-01` rule preventing 5x run stretch!).
        """
        V_arr = np.array(V, dtype=np.float64).reshape(-1, 3)
        F_arr = np.array(F, dtype=np.int64).reshape(-1, 3)
        if len(F_arr) == 0:
            return self
        n0 = len(self.V)

        if (isinstance(vlabel, str) and vlabel in ("nearest", "nearest_rigid")) or (
            isinstance(vlabel, tuple) and len(vlabel) >= 1 and vlabel[0] in ("nearest", "nearest_rigid")
        ):
            mode = vlabel if isinstance(vlabel, str) else vlabel[0]
            allowed = None if isinstance(vlabel, str) else vlabel[1]
            if n0 == 0:
                vl = np.full(len(V_arr), CHEST, dtype=np.int64)
            else:
                ok = np.ones(n0, dtype=bool) if allowed is None else np.isin(self.VS, list(allowed))
                idx = np.where(ok)[0] if ok.any() else np.arange(n0)
                d = ((V_arr[:, None, :] - self.V[idx][None]) ** 2).sum(axis=2)
                vl = self.VS[idx[d.argmin(axis=1)]].astype(np.int64)
                if mode == "nearest_rigid":
                    comp = connected_components(len(V_arr), F_arr)
                    for cid in np.unique(comp):
                        vm = np.where(comp == cid)[0]
                        top = vm[np.argsort(V_arr[vm, 1])[: min(2, len(vm))]]
                        vl[vm] = int(np.bincount(vl[top]).argmax())
        else:
            vl = np.broadcast_to(np.asarray(vlabel, dtype=np.int64), (len(V_arr),)).copy()

        m = len(F_arr)
        if isinstance(flabel, str) and flabel == "nearest":
            if len(self.F) > 0:
                near = np.isin(self.VS[self.F[:, 0]], [int(vl[0])])
                fl_val = int(np.bincount(self.FS[near]).argmax()) if near.any() else int(np.bincount(self.FS).argmax())
            else:
                fl_val = 0
            fl = np.full(m, fl_val, dtype=np.int64)
        else:
            fl = np.broadcast_to(np.asarray(flabel, dtype=np.int64), (m,)).copy()

        self.V = np.vstack([self.V, V_arr]) if n0 else V_arr.copy()
        self.VS = np.concatenate([self.VS, vl]) if n0 else vl
        self.F = np.vstack([self.F, F_arr + n0]) if len(self.F) else F_arr.copy()
        self.C = np.concatenate([self.C, np.broadcast_to(np.asarray(C, dtype=np.int64), (m,))])
        self.P = np.concatenate([self.P, np.broadcast_to(np.asarray(prio, dtype=np.int64), (m,))])
        self.FS = np.concatenate([self.FS, fl])
        self.RT = np.concatenate([self.RT, np.broadcast_to(np.asarray(rt, dtype=np.int64), (m,))])
        self.TAG = np.concatenate([self.TAG, np.array([tag] * m, dtype=object)])
        return self

    def recolour(self, fn: Callable[[int, int, int, int], Any], mask: np.ndarray | None = None) -> "Piece":
        for i in range(len(self.C)):
            if mask is not None and not mask[i]:
                continue
            r = fn(*unpack(int(self.C[i])), i)
            self.C[i] = int(r) if isinstance(r, (int, np.integer)) else pack(*r)
        return self

    def topo(self) -> dict[str, int]:
        total = _edges_stats(self.V, self.F)
        new_mask = self.TAG != "donor"
        if new_mask.any():
            new_st = _edges_stats(self.V, self.F[new_mask])
        else:
            new_st = {"open_edges": 0, "nonmanifold_edges": 0}
        return {
            "open_edges": total["open_edges"],
            "nonmanifold_edges": total["nonmanifold_edges"],
            "new_plate_open_edges": new_st["open_edges"],
            "new_plate_nonmanifold_edges": new_st["nonmanifold_edges"],
        }

    def save(self, path: str | Path, *, write_new_npz: bool = True) -> dict[str, Any]:
        """Round to whole units, drop degenerate faces, write rev-239 `.bin` via `osrs_codec`."""
        dst = Path(path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        Vq = np.rint(self.V).astype(np.int32)
        t = Vq[self.F].astype(np.float64)
        area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
        ok = area > 1e-9
        p = Piece(Vq, self.F[ok], self.C[ok], self.P[ok], self.VS, self.FS[ok], self.RT[ok], self.TAG[ok]).compact()
        payload = {
            "vertices": [(int(v[0]), int(v[1]), int(v[2])) for v in np.rint(p.V).astype(np.int32)],
            "faces": [(int(f[0]), int(f[1]), int(f[2])) for f in p.F.astype(np.int32)],
            "colors": [int(c) for c in p.C],
            "priorities": [int(x) for x in p.P],
            "render_types": [int(x) for x in p.RT],
            "vertex_skins": [int(x) for x in p.VS],
            "face_skins": [int(x) for x in p.FS],
        }
        raw = osrs_codec.encode_model(payload)
        dst.write_bytes(raw)
        new_mask = p.TAG != "donor"
        if write_new_npz and new_mask.any():
            Vq2 = np.rint(p.V).astype(np.int32)
            np.savez(
                dst.with_name(f"{dst.stem}-new.npz"),
                tris=Vq2[p.F[new_mask]],
                tags=np.array([str(x) for x in p.TAG[new_mask]]),
            )
        return {
            "path": str(dst),
            "bytes": len(raw),
            "tris": int(len(p.F)),
            "verts": int(len(p.V)),
            "colours": len(set(int(c) for c in p.C)),
            "flat": int((p.RT == 1).sum()),
            "dropped": int((~ok).sum()),
            "new_tris": int(new_mask.sum()),
            **p.topo(),
        }


# ---------------------------------------------------------------- donor surface raycast
def surface_hit(p: Piece, x: float, h: float, side: str = "front") -> float | None:
    """Depth `z` of a donor Piece's outer surface on vertical ray `(x, h)`: frontmost (`min z`) or rearmost (`max z`)."""
    if len(p.F) == 0:
        return None
    Vt = p.V[p.F]  # (m, 3, 3) cache coords: X, Y(-h), Z(d)
    a, b, cc = Vt[:, 0], Vt[:, 1], Vt[:, 2]
    px, py = float(x), float(-h)
    d1 = (b[:, 0] - a[:, 0]) * (py - a[:, 1]) - (b[:, 1] - a[:, 1]) * (px - a[:, 0])
    d2 = (cc[:, 0] - b[:, 0]) * (py - b[:, 1]) - (cc[:, 1] - b[:, 1]) * (px - b[:, 0])
    d3 = (a[:, 0] - cc[:, 0]) * (py - cc[:, 1]) - (a[:, 1] - cc[:, 1]) * (px - cc[:, 0])
    inside = ((d1 >= 0) & (d2 >= 0) & (d3 >= 0)) | ((d1 <= 0) & (d2 <= 0) & (d3 <= 0))
    den = d1 + d2 + d3
    ok = inside & (np.abs(den) > 1e-9)
    if not ok.any():
        return None
    w = np.stack([d2[ok], d3[ok], d1[ok]], axis=1) / den[ok][:, None]
    z = (w * Vt[ok][:, :, 2]).sum(axis=1)
    return float(z.min() if side == "front" else z.max())


def surf(p: Piece, x: float, h: float, side: str = "front") -> float:
    """Robust donor surface depth query with gentle fallback search toward torso midline."""
    for k in range(0, 14):
        for hh in (h, h + k, h - k):
            s = surface_hit(p, x * (1.0 - 0.07 * k), hh, side)
            if s is not None:
                return s
    return -10.0 if side == "front" else 10.0


def _plate_cuts_donor(Vg: np.ndarray, F_plate: np.ndarray, donor: Piece) -> int:
    if len(F_plate) == 0 or len(donor.F) == 0:
        return 0
    allv = np.rint(np.vstack([Vg, donor.V])).astype(np.float64)
    fb = donor.F + len(Vg)
    t = donor.V[donor.F]
    ar = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    ii, _ = measure_tri_tri_crossings(allv, F_plate.astype(np.int32), fb[ar > 1e-6].astype(np.int32))
    return int(len(ii))


class Design:
    """Portable donor-base armour set builder (`armour-01` Strong method)."""

    def __init__(
        self,
        key: str,
        name: str,
        slot_bins: dict[str, tuple[str | Path, str | Path]] | dict[str, Piece],
        *,
        slots_hide: dict[str, str] | None = None,
        fiction: str = "",
    ) -> None:
        """`slot_bins`: dict mapping slot (`helm`, `body`, `legs`) -> `(male_bin, female_bin)` paths
        or `(male_Piece, female_Piece)` pairs."""
        self.key = key
        self.name = name
        self.fiction = fiction
        self.m: dict[str, Piece] = {}
        self.f: dict[str, Piece] = {}
        self.donors: dict[str, Any] = {}
        for slot, pair in slot_bins.items():
            if isinstance(pair, tuple) and len(pair) == 2:
                mp, fp = pair
                self.m[slot] = mp.copy() if isinstance(mp, Piece) else Piece.from_bin(mp)
                self.f[slot] = fp.copy() if isinstance(fp, Piece) else Piece.from_bin(fp)
                self.donors[slot] = [str(mp), str(fp)] if not isinstance(mp, Piece) else "in_memory"
            elif isinstance(pair, Piece):
                self.m[slot] = pair.copy()
                Vf, flabs = female_warp(pair.V, pair.VS, slot, snap_seams=True, symmetric=True, rounded=False)
                fp = pair.copy()
                fp.V = Vf
                fp.VS = np.asarray(flabs, dtype=np.int64)
                self.f[slot] = fp
                self.donors[slot] = "in_memory_warped"
            else:
                mp = Piece.from_bin(pair)
                self.m[slot] = mp
                Vf, flabs = female_warp(mp.V, mp.VS, slot, snap_seams=True, symmetric=True, rounded=False)
                fp = mp.copy()
                fp.V = Vf
                fp.VS = np.asarray(flabs, dtype=np.int64)
                self.f[slot] = fp
                self.donors[slot] = str(pair)
        self.slots: dict[str, str] = slots_hide or {
            "helm": "head+hair+jaw",
            "body": "body+arms",
            "legs": "legs",
        }
        self.base: dict[str, dict[int, Piece]] = {
            s: {0: self.m[s].copy(), 1: self.f[s].copy()} for s in self.m
        }
        self.log: list[str] = []
        self.cutlog: list[tuple[str, int, int, float]] = []

    def both(self, slot: str) -> tuple[tuple[int, Piece], tuple[int, Piece]]:
        return ((0, self.m[slot]), (1, self.f[slot]))

    def snapshot_base(self) -> "Design":
        """Capture current shaved/painted donor pieces as the conforming surface reference."""
        self.base = {s: {0: self.m[s].copy(), 1: self.f[s].copy()} for s in self.m}
        return self

    def shave(
        self,
        slot: str,
        labels: Sequence[int],
        centre: tuple[float, float, float],
        radii: tuple[float, float, float],
        soft: float = 0.0,
        *,
        verify_no_new_holes: bool = True,
    ) -> "Design":
        """Smoothly project donor vertices of `labels` outside ellipsoid `(centre, radii)` onto its surface (NEVER deletes faces).

        Includes a post-projection integer-lattice stabilization guard so flattened Torva/Justiciar pauldron
        caps never collapse collinearly into dropped faces that open holes on export (`open_edges(after) <= open_edges(before)`).
        """
        c_m = to_cache([centre])[0]
        lbl_list = [int(x) for x in labels]
        for g, p in self.both(slot):
            before_snap = p.copy()
            if g == 0:
                c = c_m
            else:
                cw, _ = female_warp(c_m.reshape(1, 3), [lbl_list[0]], slot, snap_seams=False, symmetric=True, rounded=False)
                c = cw[0]
            r = np.array([radii[0], radii[2], radii[1]], dtype=np.float64) * (1.0 if g == 0 else 0.93)
            sel = np.where(np.isin(p.VS, lbl_list))[0]
            if len(sel) == 0:
                continue
            q = (p.V[sel] - c) / np.maximum(r, 1e-6)
            n = np.linalg.norm(q, axis=1)
            out = n > 1.0
            moved_idx = sel[out]
            if out.any():
                # Smooth ellipsoid projection (zero face deletion!)
                radial_factor = 1.0 + float(soft) * (n[out, None] - 1.0)
                p.V[moved_idx] = c + (q[out] / n[out, None]) * r * radial_factor

                # Prevent integer-quantization collinear collapse that would cause Piece.save() to drop
                # a pauldron cap face and tear open a hole!
                chk = check_shave_no_new_open_edges(before_snap, p, simulate_save_drop=True)
                if not chk["ok"]:
                    # Nudge vertices of newly-degenerate faces outward along the ellipsoid normal by 1u
                    # so integer-rounded triangles remain non-degenerate and zero holes open on export.
                    moved_set = set(int(vi) for vi in moved_idx)
                    orig_n_map = {int(vi): float(nv) for vi, nv in zip(sel, n)}
                    for attempt in range(4):
                        Vq = np.rint(p.V).astype(np.float64)
                        tri = Vq[p.F]
                        areas = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
                        bad_fs = np.where(areas <= 1e-9)[0]
                        if len(bad_fs) == 0:
                            break
                        nudged_any = False
                        for fi in bad_fs:
                            fv = [int(x) for x in p.F[fi]]
                            cand_vs = [vi for vi in fv if vi in moved_set]
                            if not cand_vs:
                                continue
                            # Pick the moved vertex that originally protruded farthest and lift slightly
                            vi = max(cand_vs, key=lambda idx_: orig_n_map.get(idx_, 1.0))
                            dv = p.V[vi] - c
                            dn = float(np.linalg.norm(dv))
                            nrm_out = dv / max(dn, 1e-6)
                            step_mag = 0.65 * (attempt + 1)
                            p.V[vi] = p.V[vi] + nrm_out * step_mag
                            nudged_any = True
                        chk = check_shave_no_new_open_edges(before_snap, p, simulate_save_drop=True)
                        if chk["ok"] or not nudged_any:
                            break
            chk_final = check_shave_no_new_open_edges(before_snap, p, simulate_save_drop=True, raise_on_fail=verify_no_new_holes)
            self.log.append(
                f"shave {slot} g{g}: {int(out.sum())} of {len(sel)} vertices "
                f"(open_edges {chk_final['open_edges_before']}->{chk_final['open_edges_after']})"
            )
        return self

    def paint(
        self,
        slot: str,
        pal: dict[str, tuple[int, int, int]],
        zone: Callable[[int, int, int], str] = generic_zone,
        keep_light: float = 0.0,
    ) -> "Design":
        """Reduce donor paint to clean material zones while optionally preserving donor tone steps."""
        for g, p in self.both(slot):
            zs = [zone(*unpack(int(c))) for c in p.C]
            for z in set(zs):
                if z not in pal:
                    continue
                idx = [i for i, zz in enumerate(zs) if zz == z]
                Ls = np.array([unpack(int(p.C[i]))[2] for i in idx], dtype=np.float64)
                mid = float(np.median(Ls))
                hh, ss, ll = pal[z]
                for i, L0 in zip(idx, Ls):
                    p.C[i] = pack(hh, ss, int(np.clip(round(ll + float(keep_light) * (L0 - mid)), 2, 125)))
        return self

    def drop_faces(self, slot: str, pred: Callable[..., bool]) -> "Design":
        """Drop donor faces where `pred(kit_cen, normal, hsl_tuple, first_vskin)` is True.

        WARNING: NEVER use `drop_faces` to remove Torva/Justiciar pauldron spikes or shoulder caps —
        deleting donor faces opens holes on top of shoulders! Always use `shave()` instead and verify
        with `check_shave_no_new_open_edges(before, after)`.
        """
        for g, p in self.both(slot):
            cen = p.fcen()
            nrm = p.fnorm()
            keep = np.ones(len(p.F), dtype=bool)
            for i in range(len(p.F)):
                c = cen[i]
                keep[i] = not pred((float(c[0]), float(c[2]), float(-c[1])), nrm[i], unpack(int(p.C[i])), int(p.VS[p.F[i][0]]))
            p.keep(keep)
        return self

    def _donor_priority_for(self, base: Piece, vlabel_scalar: int, slot: str) -> int:
        """Preserve the EXACT face priority of the donor faces under `vlabel_scalar`."""
        if len(base.F) > 0:
            near = np.isin(base.VS[base.F[:, 0]], [int(vlabel_scalar)])
            if near.any():
                return int(np.bincount(base.P[near]).argmax())
        if int(vlabel_scalar) in ARM_LABELS:
            return 10
        return {"helm": 6, "body": 3, "legs": 1}.get(slot, 3)

    def conform(
        self,
        slot: str,
        mesh: Mesh,
        label: int | str = "nearest_rigid",
        *,
        side: str | None = "front",
        mirror: bool = False,
        tag: str | None = None,
        prio: int | None = None,
        hard: bool = False,
        lift_steps: int = 9,
        step_u: float = 0.5,
        flift: tuple[float, float, float] | None = None,
        clear_solver: Any | None = None,
    ) -> "Design":
        """Conform a newly authored `Mesh` onto male & female donor surfaces with rigid skinning & priority preservation.

        - `side`: `'front'` (negative d = proud of front), `'back'` (positive d = proud of back), or `None` (no raycast).
        - `label`: explicit skin int, `'nearest'`, or `'nearest_rigid'` (recommended: one rigid label per plate).
        - Automatically searches `0..lift_steps-1` increments of `step_u` on integer-rounded coordinates until
          zero triangle-triangle cuts against the donor piece (and across posed stand/walk/run/slash frames
          when `clear_solver` — a `PosedClearanceSolver` instance — is provided)!
        - Preserves exact donor face priority at the anchor label unless `prio` is explicitly passed.
        """
        Vk, F, C, FL, _ = mesh.arrays()
        if len(F) == 0:
            return self
        if not hard:
            Vk, F = weld_vertices(Vk, F)
        jobs: list[tuple[np.ndarray, np.ndarray, int | str]] = [(Vk, F, label)]
        if mirror:
            mlab = MIRROR_LABEL.get(label, label) if isinstance(label, int) else label
            jobs.append((Vk * np.array([-1.0, 1.0, 1.0]), F[:, ::-1], mlab))

        for Vk_, F_, lab in jobs:
            for g, p in self.both(slot):
                base = self.base[slot][g]
                if side is not None:
                    Vm = to_cache(np.column_stack([Vk_[:, 0], np.zeros(len(Vk_)), Vk_[:, 2]]))
                else:
                    Vm = to_cache(Vk_)
                default_lbl = HEAD if slot == "helm" else (PELVIS if slot == "legs" else CHEST)
                wl = [int(lab)] * len(Vm) if isinstance(lab, (int, np.integer)) else [default_lbl] * len(Vm)
                if g == 0:
                    Vg = Vm.copy()
                else:
                    Vg, _ = female_warp(Vm, wl, slot, snap_seams=False, symmetric=True, rounded=False)
                if g == 1 and flift is not None:
                    sgn_x = float(np.sign(Vg[:, 0].mean())) if len(Vg) else 1.0
                    Vg = Vg + np.array([sgn_x * flift[0], -flift[2], flift[1]], dtype=np.float64)

                if side is not None:
                    sd = np.array([surf(base, float(Vg[i, 0]), float(-Vg[i, 1]), side) for i in range(len(Vg))], dtype=np.float64)
                    comp = connected_components(len(Vg), F_)
                    sign_dir = -1.0 if side == "front" else 1.0
                    near_l = (
                        base.VS[((Vg[:, None, :] - base.V[None]) ** 2).sum(axis=2).argmin(axis=1)]
                        if len(base.V) > 0
                        else np.full(len(Vg), default_lbl, dtype=np.int64)
                    )
                    for cid in np.unique(comp):
                        vm = comp == cid
                        fm = vm[F_[:, 0]]
                        sub = np.where(vm)[0]
                        rm = -np.ones(len(Vg), dtype=np.int64)
                        rm[sub] = np.arange(len(sub), dtype=np.int64)
                        if isinstance(lab, (int, np.integer)):
                            lab_c = int(lab)
                        else:
                            top_c = sub[np.argsort(Vg[sub, 1])[: min(2, len(sub))]]
                            lab_c = int(np.bincount(near_l[top_c]).argmax()) if len(top_c) else default_lbl
                        best: tuple[int, int] | None = None
                        for step in range(max(1, int(lift_steps))):
                            Vg[vm, 2] = sd[vm] + Vk_[vm, 1] + sign_dir * float(step_u) * step
                            static_cuts = _plate_cuts_donor(Vg, F_[fm], base)
                            if clear_solver is not None:
                                posed_cuts = int(clear_solver.cuts(g, slot, lab_c, Vg[sub], rm[F_[fm]]))
                                n_cuts = posed_cuts + (1000 if static_cuts > 0 else 0)
                            else:
                                n_cuts = static_cuts
                            if best is None or n_cuts < best[0]:
                                best = (n_cuts, step)
                            if n_cuts == 0:
                                break
                        assert best is not None
                        Vg[vm, 2] = sd[vm] + Vk_[vm, 1] + sign_dir * float(step_u) * best[1]
                        self.cutlog.append((tag or mesh.part, g, best[0], round(best[1] * float(step_u), 2)))

                # Rigid anchor label assignment
                if lab in ("nearest", "nearest_rigid") and len(base.V) > 0:
                    dd = ((Vg[:, None, :] - base.V[None]) ** 2).sum(axis=2)
                    vl: Any = base.VS[dd.argmin(axis=1)].astype(np.int64)
                    if lab == "nearest_rigid":
                        comp = connected_components(len(Vg), F_)
                        for cid in np.unique(comp):
                            vm = np.where(comp == cid)[0]
                            top = vm[np.argsort(Vg[vm, 1])[: min(2, len(vm))]]
                            vl[vm] = int(np.bincount(vl[top]).argmax())
                    first_lbl = int(vl[0])
                elif isinstance(lab, (int, np.integer)):
                    vl = int(lab)
                    first_lbl = int(lab)
                else:
                    vl = default_lbl
                    first_lbl = default_lbl

                pr = int(prio) if prio is not None else self._donor_priority_for(base, first_lbl, slot)
                if len(base.F) > 0:
                    near = np.isin(base.VS[base.F[:, 0]], [first_lbl])
                    fl = int(np.bincount(base.FS[near]).argmax()) if near.any() else int(np.bincount(base.FS).argmax())
                else:
                    fl = 0
                p.add(Vg, F_, C, pr, vl, fl, tag=tag or mesh.part, rt=FL)
        return self

    def add(
        self,
        slot: str,
        mesh: Mesh,
        label: int | str = "nearest_rigid",
        *,
        prio: int | None = None,
        tag: str | None = None,
        mirror: bool = False,
        hard: bool = False,
        conform: str | None = None,
        flift: tuple[float, float, float] | None = None,
        clear_solver: Any | None = None,
    ) -> "Design":
        """Convenience wrapper adding a 3D mesh (set `conform='front'|'back'` to ray-cast onto donor with optional `clear_solver`)."""
        return self.conform(
            slot,
            mesh,
            label,
            side=conform,
            mirror=mirror,
            tag=tag,
            prio=prio,
            hard=hard,
            flift=flift,
            clear_solver=clear_solver,
        )

    def export(self, outdir: str | Path) -> dict[str, Any]:
        out = Path(outdir)
        out.mkdir(parents=True, exist_ok=True)
        rep: dict[str, Any] = {
            "key": self.key,
            "name": self.name,
            "fiction": self.fiction,
            "donors": self.donors,
            "log": list(self.log),
            "cutlog": list(self.cutlog),
        }
        for s in self.m:
            for g, p in self.both(s):
                sx = "female" if g else "male"
                rep[f"{s}-{sx}"] = p.save(out / f"{s}-{sx}.bin", write_new_npz=True)
        (out / "slots.json").write_text(json.dumps(self.slots, indent=2) + "\n", encoding="utf-8")
        (out / "report.json").write_text(json.dumps(rep, indent=2, default=str) + "\n", encoding="utf-8")
        return rep


# ---------------------------------------------------------------- Fable armour geometry generators (kit coords x, d, h)
def relief(
    m: Mesh,
    zones: Sequence[tuple[Sequence[tuple[float, float]], int]],
    depth: float,
    zf: Callable[[float, float], float] = lambda x, h: 0.0,
    rim: int | None = None,
    back: int | None = None,
    outline: Sequence[tuple[float, float]] | None = None,
    axis: str = "xh",
    pos: float = 0.0,
    face: float = -1.0,
    pits: Sequence[tuple[Sequence[tuple[float, float]], int, int, float]] = (),
) -> None:
    """Closed solid plate with painted surface zones AND recessed pits (`pits=[(poly, floor_col, wall_col, pit_depth), ...]`).

    Matches Fable's `ossuary.py` `relief()` for helm faceplates with recessed eye/visor slits (`~1.5u` deep).
    """
    def P(u: float, v: float, off: float) -> tuple[float, float, float]:
        if axis == "xh":
            return (float(u), float(pos + face * (zf(u, v) + off)), float(v))
        return (float(pos + face * (zf(u, v) + off)), float(u), float(v))

    nrm = (0.0, float(face), 0.0) if axis == "xh" else (float(face), 0.0, 0.0)
    for poly, col in zones:
        ids = m.vs([P(u, v, 0.0) for u, v in poly])
        for a, b, cc in earclip(np.array(poly, dtype=np.float64)):
            m.tri(ids[a], ids[b], ids[cc], col, nrm)

    for poly, floor_col, wall_col, pd in pits:
        P2 = np.array(poly, dtype=np.float64)
        n = len(poly)
        area = 0.5 * sum(P2[i][0] * P2[(i + 1) % n][1] - P2[(i + 1) % n][0] * P2[i][1] for i in range(n))
        sg = 1.0 if area > 0 else -1.0
        top = m.vs([P(u, v, 0.0) for u, v in poly])
        flo = m.vs([P(u, v, -float(pd)) for u, v in poly])
        for a, b, cc in earclip(P2):
            m.tri(flo[a], flo[b], flo[cc], floor_col, nrm)
        for k in range(n):
            kn = (k + 1) % n
            e = P2[kn] - P2[k]
            o2 = -np.array([e[1], -e[0]], dtype=np.float64) * sg
            want_w = (float(o2[0]), 0.0, float(o2[1])) if axis == "xh" else (0.0, float(o2[0]), float(o2[1]))
            m.quad(top[k], top[kn], flo[kn], flo[k], wall_col, want_w)

    out_poly = outline or zones[0][0]
    rim_c = zones[0][1] if rim is None else rim
    back_c = rim_c if back is None else back
    f = m.vs([P(u, v, 0.0) for u, v in out_poly])
    b = m.vs([P(u, v, -float(depth)) for u, v in out_poly])
    P2 = np.array(out_poly, dtype=np.float64)
    n = len(out_poly)
    area = 0.5 * sum(P2[i][0] * P2[(i + 1) % n][1] - P2[(i + 1) % n][0] * P2[i][1] for i in range(n))
    sgn = 1.0 if area > 0 else -1.0
    for k in range(n):
        kn = (k + 1) % n
        e = P2[kn] - P2[k]
        o2 = np.array([e[1], -e[0]], dtype=np.float64) * sgn
        want_r = (float(o2[0]), 0.0, float(o2[1])) if axis == "xh" else (0.0, float(o2[0]), float(o2[1]))
        m.quad(f[k], f[kn], b[kn], b[k], rim_c, want_r)
    for a, bb, cc in earclip(P2):
        m.tri(b[a], b[bb], b[cc], back_c, tuple(-np.array(nrm, dtype=np.float64)))


def horn(m: Mesh, pts: Sequence[Sequence[float]], radii: Sequence[float], col: int, n: int = 5, cols: Sequence[int] | None = None, flat: float = 1.0) -> None:
    """Tapered closed tube along a 3D polyline (kit coords); use radius < 0.2 for a sharp welded point."""
    P = [np.array(p, dtype=np.float64) for p in pts]
    rings: list[list[int]] = []
    for i, p in enumerate(P):
        dvec = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
        dvec = dvec / max(float(np.linalg.norm(dvec)), 1e-9)
        u = np.cross(dvec, (0.0, 1.0, 0.0))
        if np.linalg.norm(u) < 1e-6:
            u = np.array([1.0, 0.0, 0.0])
        u = u / float(np.linalg.norm(u))
        v = np.cross(dvec, u)
        if float(radii[i]) < 0.2:
            rings.append([m.v(p)])
        else:
            rings.append(
                m.vs([
                    p + float(radii[i]) * (math.cos(2.0 * math.pi * k / n + 0.4) * u + float(flat) * math.sin(2.0 * math.pi * k / n + 0.4) * v)
                    for k in range(n)
                ])
            )
    for i in range(len(P) - 1):
        c = col if cols is None else cols[min(i, len(cols) - 1)]
        m.loft([rings[i], rings[i + 1]], c, ("axis", tuple(P[i]), tuple(P[i + 1] - P[i])))
    for ring, p, q in ((rings[0], P[0], P[1]), (rings[-1], P[-1], P[-2])):
        if len(ring) > 2:
            cap_c = col if cols is None else (cols[0] if ring is rings[0] else cols[-1])
            for k in range(1, len(ring) - 1):
                m.tri(ring[0], ring[k], ring[k + 1], cap_c, tuple(p - q))


def prism(m: Mesh, pts: Sequence[Sequence[float]], tvec: Sequence[float], col: int, edge: int | None = None, back: int | None = None, taper: float | None = None) -> None:
    """Closed planar polygon extruded by +-tvec/2 (optional taper < 1 for beveled bosses)."""
    P = np.array(pts, dtype=np.float64)
    t = np.array(tvec, dtype=np.float64)
    n = len(P)
    edge_c = col if edge is None else edge
    back_c = col if back is None else back
    cen = P.mean(axis=0)
    tn = t / max(float(np.linalg.norm(t)), 1e-9)
    u = P[1] - P[0]
    u = u - tn * float(u @ tn)
    u = u / max(float(np.linalg.norm(u)), 1e-9)
    v = np.cross(tn, u)
    P2 = np.column_stack([(P - cen) @ u, (P - cen) @ v])
    area = 0.5 * sum(P2[i][0] * P2[(i + 1) % n][1] - P2[(i + 1) % n][0] * P2[i][1] for i in range(n))
    sgn = 1.0 if area > 0 else -1.0
    Pf = P + t / 2.0 if taper is None else cen + (P - cen) * float(taper) + t / 2.0
    f = m.vs(Pf)
    b = m.vs(P - t / 2.0)
    for a, bb, c in earclip(P2):
        m.tri(f[a], f[bb], f[c], col, tuple(t))
        m.tri(b[a], b[bb], b[c], back_c, tuple(-t))
    for k in range(n):
        kn = (k + 1) % n
        e = P2[kn] - P2[k]
        out2 = np.array([e[1], -e[0]], dtype=np.float64) * sgn
        out = u * out2[0] + v * out2[1]
        m.quad(f[k], f[kn], b[kn], b[k], edge_c, tuple(out))


def blade(m: Mesh, pts: Sequence[Sequence[float]], tvec: Sequence[float], col: int, inner: float = 0.55, edge: int | None = None) -> None:
    """Closed plate with a knife-edge perimeter and raised beveled ridge."""
    P = np.array(pts, dtype=np.float64)
    t = np.array(tvec, dtype=np.float64)
    n = len(P)
    cen = P.mean(axis=0)
    edge_c = col if edge is None else edge
    o = m.vs(P)
    R = cen + (P - cen) * float(inner)
    f = m.vs(R + t / 2.0)
    b = m.vs(R - t / 2.0)
    tn = t / max(float(np.linalg.norm(t)), 1e-9)
    u = P[1] - P[0]
    u = u - tn * float(u @ tn)
    u = u / max(float(np.linalg.norm(u)), 1e-9)
    v = np.cross(tn, u)
    R2 = np.column_stack([(R - cen) @ u, (R - cen) @ v])
    for a, bb, c in earclip(R2):
        m.tri(f[a], f[bb], f[c], col, tuple(t))
        m.tri(b[a], b[bb], b[c], col, tuple(-t))
    for k in range(n):
        kn = (k + 1) % n
        m.quad(o[k], o[kn], f[kn], f[k], edge_c, tuple(t))
        m.quad(o[k], o[kn], b[kn], b[k], edge_c, tuple(-t))


def blob(m: Mesh, c: Sequence[float], r: Sequence[float], col: int, n: int = 6, lats: Sequence[float] = (0.55, -0.55), cols: Sequence[int] | None = None) -> None:
    """Closed ellipsoid at centre `c` with radii `(rx, rd, rh)`."""
    ca = np.array(c, dtype=np.float64)
    ra = np.array(r, dtype=np.float64)
    top = m.v(ca + (0.0, 0.0, ra[2]))
    bot = m.v(ca - (0.0, 0.0, ra[2]))
    rings: list[list[int]] = [[top]]
    for lat in lats:
        hh = math.sin(lat * math.pi / 2.0 * 1.2) if abs(lat) < 0.83 else math.copysign(0.95, lat)
        rr = math.sqrt(max(0.05, 1.0 - hh * hh))
        rings.append(
            m.vs([
                ca + (ra[0] * rr * math.cos(2.0 * math.pi * k / n), ra[1] * rr * math.sin(2.0 * math.pi * k / n), ra[2] * hh)
                for k in range(n)
            ])
        )
    rings.append([bot])
    for i in range(len(rings) - 1):
        m.loft([rings[i], rings[i + 1]], col if cols is None else cols[min(i, len(cols) - 1)], ("from", tuple(ca)))


def sheet(
    m: Mesh,
    rows: Sequence[Sequence[Sequence[float]]],
    col: int,
    t: float = 1.5,
    centre: tuple[float, float, float] = (0.0, 0.0, 150.0),
    cols: Sequence[int] | None = None,
    inner: int | None = None,
    closed: bool = False,
) -> None:
    """Closed thick curved plate from a grid of points, offset `t` inward toward `centre`."""
    R = [[np.array(p, dtype=np.float64) for p in row] for row in rows]
    c = np.array(centre, dtype=np.float64)
    inner_c = col if inner is None else inner
    nr, nc = len(R), len(R[0])

    def inw(p: np.ndarray) -> np.ndarray:
        v = c - p
        return p + v / (float(np.linalg.norm(v)) + 1e-9) * float(t)

    O = [m.vs(row) for row in R]
    I = [m.vs([inw(p) for p in row]) for row in R]
    span = nc if closed else nc - 1
    for i in range(nr - 1):
        for k in range(span):
            kn = (k + 1) % nc
            cc = col if cols is None else cols[i % len(cols)]
            m.quad(O[i][k], O[i][kn], O[i + 1][kn], O[i + 1][k], cc, ("from", tuple(c)), diag=(i + k) % 2)
            q = [I[i][k], I[i][kn], I[i + 1][kn], I[i + 1][k]]
            cq = np.mean([m.V[j] for j in q], axis=0)
            m.quad(*q, inner_c, tuple(c - cq), diag=(i + k) % 2)

    gc = np.mean([p for row in R for p in row], axis=0)

    def rimquad(a0: int, a1: int, b0: int, b1: int) -> None:
        cq = np.mean([m.V[j] for j in (a0, a1, b0, b1)], axis=0)
        m.quad(a0, a1, b1, b0, col if cols is None else cols[0], tuple(cq - gc))

    for k in range(span):
        kn = (k + 1) % nc
        rimquad(O[0][k], O[0][kn], I[0][k], I[0][kn])
        rimquad(O[-1][k], O[-1][kn], I[-1][k], I[-1][kn])
    if not closed:
        for i in range(nr - 1):
            rimquad(O[i][0], O[i + 1][0], I[i][0], I[i + 1][0])
            rimquad(O[i][-1], O[i + 1][-1], I[i][-1], I[i + 1][-1])


def arcpts(c: tuple[float, float], r: float, a0: float, a1: float, n: int, plane: str = "xh", d: float = 0.0, squash: float = 1.0) -> list[tuple[float, float, float]]:
    out = []
    for i in range(n):
        a = math.radians(a0 + (a1 - a0) * i / max(n - 1, 1))
        u, v = c[0] + r * math.cos(a), c[1] + r * squash * math.sin(a)
        out.append((float(u), float(d), float(v)) if plane == "xh" else (float(d), float(u), float(v)))
    return out


def mir(poly: Sequence[tuple[float, float]]) -> list[tuple[float, float]]:
    return [(-float(u), float(v)) for u, v in poly][::-1]


def claw(m: Mesh, pts: Sequence[Sequence[float]], radii: Sequence[float], ramp: Sequence[tuple[int, int, int]], n: int = 4, squash: float = 0.8) -> None:
    cols = [pack(*ramp[min(len(ramp) - 1, max(0, 4 - min(3, i)))]) for i in range(len(pts) - 1)]
    horn(m, pts, radii, cols[0], n=n, cols=cols[::-1], flat=squash)


# ---------------------------------------------------------------- Bare-head stand-off fit checker (`fit.py` / `fitlib.py` portable port)
def _ray_far(orig: np.ndarray, dirs: np.ndarray, T: np.ndarray) -> np.ndarray:
    """Farthest Moller-Trumbore ray hit distance on triangles `T` (nan = no hit)."""
    if len(T) == 0:
        return np.full(len(dirs), np.nan, dtype=np.float64)
    v0 = T[:, 0]
    e1 = T[:, 1] - v0
    e2 = T[:, 2] - v0
    out = np.full(len(dirs), np.nan, dtype=np.float64)
    for k, d in enumerate(dirs):
        p = np.cross(d, e2)
        det = (e1 * p).sum(axis=1)
        ok = np.abs(det) > 1e-9
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        t0 = orig - v0
        u = (t0 * p).sum(axis=1) * inv
        q = np.cross(t0, e1)
        v = (q @ d) * inv
        t = (e2 * q).sum(axis=1) * inv
        hit = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1.0 + 1e-6) & (t > 0.5)
        if hit.any():
            out[k] = float(t[hit].max())
    return out


def _bare_head_ray_radii(dirs: np.ndarray, *, female: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """Analytical bare OSRS head ellipsoid matching measured `fitlib.py` bounds:
    Male bare head: x -11..11, h 164..196, z -20..4 -> centre (0, 180, -8), radii (11, 16, 12).
    Female bare head: ~2u narrower, ~5u lower -> centre (0, 175.5, -7), radii (10, 15.5, 11).
    """
    if not female:
        centre = np.array([0.0, 180.0, -8.0], dtype=np.float64)
        radii = np.array([11.0, 16.0, 12.0], dtype=np.float64)
    else:
        centre = np.array([0.0, 175.5, -7.0], dtype=np.float64)
        radii = np.array([10.0, 15.5, 11.0], dtype=np.float64)
    # Distance from ellipsoid centre along unit ray d is 1 / ||d / radii||
    scaled = dirs / radii[None, :]
    head_r = 1.0 / np.maximum(np.linalg.norm(scaled, axis=1), 1e-9)
    return centre, head_r


def check_bare_head_standoff(
    helm_source: str | Path | Piece | dict[str, Any],
    *,
    female: bool = False,
    target_median_range: tuple[float, float] = (0.5, 3.0),
    strict_ideal_range: tuple[float, float] = (1.0, 2.5),
) -> dict[str, Any]:
    """Measure helm shell stand-off from the canonical OSRS bare head (works 100% offline/standalone).

    Goal v6 / `armour-01` rule: helm shell sits `1–2 u` off the bare head (`so_med`), never `4–5 u`
    (bucket-helm fault) and never `< 0` (clipping into bare face/skull).
    """
    if isinstance(helm_source, Piece):
        V_cache = helm_source.V
        F = helm_source.F
        C = helm_source.C
    elif isinstance(helm_source, dict):
        V_cache = np.asarray(helm_source["vertices"], dtype=np.float64)
        F = np.asarray(helm_source["faces"], dtype=np.int64)
        C = np.asarray(helm_source["colors"], dtype=np.int64)
    else:
        p = Path(helm_source)
        if not p.is_file():
            return {"gate": "helm_bare_head_standoff", "ok": False, "error": f"Missing helm bin: {p}"}
        m = osrs_codec.decode_model(p.read_bytes())
        V_cache = np.asarray(m["vertices"], dtype=np.float64)
        F = np.asarray(m["faces"], dtype=np.int64)
        C = np.asarray(m["colors"], dtype=np.int64)

    # Convert cache (x, y_down, z) -> up-coordinates (x, h, z) matching fitlib.py
    V_up = np.column_stack([V_cache[:, 0], -V_cache[:, 1], V_cache[:, 2]])
    # Exclude wearer skin/hair/eye-black redraw faces if present
    shell_keep = []
    for i, f in enumerate(F):
        if len({int(f[0]), int(f[1]), int(f[2])}) < 3:
            continue
        raw = int(C[i]) & 0xFFFF
        h_, s_, _ = unpack(raw)
        if raw in (6798, 4550, 0) or (h_ == 4 and s_ == 3):
            continue
        shell_keep.append(i)
    T = V_up[F[shell_keep]] if shell_keep else np.zeros((0, 3, 3), dtype=np.float64)

    rows = []
    for el in range(-60, 91, 15):
        for az in range(0, 360, 15):
            e, a = math.radians(el), math.radians(az)
            rows.append((az, el, (math.cos(e) * math.sin(a), math.sin(e), -math.cos(e) * math.cos(a))))
    dirs = np.array([d for _, _, d in rows], dtype=np.float64)
    az_arr = np.array([a if a <= 180 else 360 - a for a, _, _ in rows], dtype=np.float64)
    el_arr = np.array([e for _, e, _ in rows], dtype=np.float64)

    centre, head_r = _bare_head_ray_radii(dirs, female=female)
    rs = _ray_far(centre, dirs, T)
    so = rs - head_r
    upper = el_arr >= -30.0
    both = (~np.isnan(so)) & upper
    cover = float(both.sum() / max(int(upper.sum()), 1))
    vals = so[both]

    regions = {
        "crown": ((0, 180), (60, 90)),
        "brow": ((0, 30), (10, 40)),
        "temple": ((60, 120), (0, 40)),
        "nape": ((140, 180), (-50, -10)),
        "cheek": ((30, 70), (-40, -10)),
        "jaw": ((0, 20), (-60, -30)),
    }
    reg_meds: dict[str, float | None] = {}
    for rname, ((a0, a1), (e0, e1)) in regions.items():
        sel = (~np.isnan(so)) & (az_arr >= a0) & (az_arr <= a1) & (el_arr >= e0) & (el_arr <= e1)
        reg_meds[f"so_{rname}"] = round(float(np.median(so[sel])), 2) if sel.any() else None

    if len(vals) == 0:
        return {
            "gate": "helm_bare_head_standoff",
            "ok": False,
            "female": female,
            "cover": 0.0,
            "error": "No helm shell triangles intersected rays from bare head centre.",
        }

    so_med = round(float(np.median(vals)), 2)
    so_p10 = round(float(np.percentile(vals, 10)), 2)
    so_p90 = round(float(np.percentile(vals, 90)), 2)
    # Skull band width & depth (heights 176..194 male, 171..189 female)
    h_lo, h_hi = (171.0, 189.0) if female else (176.0, 194.0)
    sk_v = V_up[(V_up[:, 1] >= h_lo) & (V_up[:, 1] <= h_hi)]
    w_skull = round(float(sk_v[:, 0].max() - sk_v[:, 0].min()), 1) if len(sk_v) else 0.0
    d_skull = round(float(sk_v[:, 2].max() - sk_v[:, 2].min()), 1) if len(sk_v) else 0.0

    lo_t, hi_t = float(target_median_range[0]), float(target_median_range[1])
    checks = {
        "has_shell_coverage": cover >= 0.45,
        "median_standoff_in_range": lo_t <= so_med <= hi_t,
        "not_bucket_helm": so_med <= 3.5,
        "p10_no_deep_clip": so_p10 >= -1.5,
    }
    return {
        "gate": "helm_bare_head_standoff",
        "ok": all(checks.values()),
        "female": female,
        "so_med": so_med,
        "so_p10": so_p10,
        "so_p90": so_p90,
        "in_ideal_1_to_2u_band": float(strict_ideal_range[0]) <= so_med <= float(strict_ideal_range[1]),
        "cover": round(cover, 3),
        "w_skull": w_skull,
        "d_skull": d_skull,
        **reg_meds,
        "target_median_range": [lo_t, hi_t],
        "checks": checks,
    }


# ---------------------------------------------------------------- Exact `card_r17.png`-style sheet composer (`sheets.py` portable port)
SHEET_BG = (22, 26, 30)
ARMOUR_YAWS_W1B = (0, 300, 512, 1024)
ARMOUR_YAWS_DEG = (0.0, 52.7, 90.0, 180.0)


def _row_images(tiles: Sequence[Image.Image], pad: int = 4, bg: tuple[int, int, int] = SHEET_BG) -> Image.Image:
    w = sum(t.width for t in tiles) + pad * (len(tiles) + 1)
    h = max((t.height for t in tiles), default=64) + 2 * pad
    im = Image.new("RGB", (w, h), bg)
    x = pad
    for t in tiles:
        im.paste(t, (x, pad))
        x += t.width + pad
    return im


def _stack_rows(rows: Sequence[Image.Image], bg: tuple[int, int, int] = SHEET_BG) -> Image.Image:
    w = max((r.width for r in rows), default=64)
    h = sum(r.height for r in rows)
    im = Image.new("RGB", (w, h), bg)
    y = 0
    for r in rows:
        im.paste(r, (0, y))
        y += r.height
    return im


def _merge_bins_for_preview(bin_paths: Sequence[Path]) -> dict[str, Any]:
    verts: list[tuple[int, int, int]] = []
    faces: list[tuple[int, int, int]] = []
    colors: list[int] = []
    rtypes: list[int] = []
    alphas: list[int] = []
    off = 0
    for bp in bin_paths:
        if not bp.is_file():
            continue
        m = osrs_codec.decode_model(bp.read_bytes())
        v = m["vertices"]
        f = m["faces"]
        verts.extend(v)
        faces.extend((a + off, b + off, c + off) for a, b, c in f)
        colors.extend(m["colors"])
        rtypes.extend(m.get("render_types") or [0] * len(f))
        alphas.extend(m.get("alphas") or [0] * len(f))
        off += len(v)
    return {
        "vertices": verts or [(0, 0, 0), (1, 0, 0), (0, -1, 0)],
        "faces": faces or [(0, 1, 2)],
        "colors": colors or [5000],
        "render_types": rtypes or [0],
        "alphas": alphas or [0],
    }


def _extract_up_verts(source: Piece | dict[str, Any] | str | Path) -> np.ndarray:
    if isinstance(source, Piece):
        V_cache = np.asarray(source.V, dtype=np.float64).reshape(-1, 3)
    elif isinstance(source, dict):
        V_cache = np.asarray(source["vertices"], dtype=np.float64).reshape(-1, 3)
    else:
        m = osrs_codec.decode_model(Path(source).read_bytes())
        V_cache = np.asarray(m["vertices"], dtype=np.float64).reshape(-1, 3)
    if len(V_cache) == 0:
        return np.zeros((0, 3), dtype=np.float64)
    return np.column_stack([V_cache[:, 0], -V_cache[:, 1], V_cache[:, 2]])


def check_neck_collar_coverage(
    helm_bin: Piece | dict[str, Any] | str | Path,
    body_bin: Piece | dict[str, Any] | str | Path,
    *,
    female: bool = False,
    max_gap_u: float = 4.0,
) -> dict[str, Any]:
    """Verify no floating collar gap between helm bottom (`low_front`/`low_back`) and body collar top.

    Catches the tilted-closeup neck gap defect seen when an authored helm stops too high above the
    body's collar seam ring (e.g. Wave v3 `Carrion Judicator`).
    """
    for lbl, src in (("helm", helm_bin), ("body", body_bin)):
        if isinstance(src, (str, Path)) and not Path(src).is_file():
            return {"gate": "neck_collar_coverage", "ok": False, "error": f"Missing {lbl} bin: {src}"}

    Vh = _extract_up_verts(helm_bin)
    Vb = _extract_up_verts(body_bin)
    if len(Vh) == 0 or len(Vb) == 0:
        return {"gate": "neck_collar_coverage", "ok": False, "error": "Empty helm or body vertices."}

    # Helm bottom front (z <= 0) & back (z > 0) within neck/head width (|x| <= 18u)
    h_neck = Vh[np.abs(Vh[:, 0]) <= 18.0]
    if len(h_neck) == 0:
        h_neck = Vh
    h_front = h_neck[h_neck[:, 2] <= 0.0]
    h_back = h_neck[h_neck[:, 2] > 0.0]
    low_front = float(np.percentile(h_front[:, 1], 5)) if len(h_front) else float(h_neck[:, 1].min())
    low_back = float(np.percentile(h_back[:, 1], 5)) if len(h_back) else float(h_neck[:, 1].min())

    # Body collar top within inner neck aperture (|x| <= 14u, upper torso band) so tall shoulder pauldrons don't mask a low collar
    b_inner = Vb[np.abs(Vb[:, 0]) <= 14.0]
    if len(b_inner) == 0:
        b_inner = Vb
    b_top_cut = float(np.percentile(b_inner[:, 1], 70))
    b_collar = b_inner[b_inner[:, 1] >= b_top_cut]
    if len(b_collar) == 0:
        b_collar = b_inner
    b_front = b_collar[b_collar[:, 2] <= 0.0]
    b_back = b_collar[b_collar[:, 2] > 0.0]
    collar_front = float(np.percentile(b_front[:, 1], 95)) if len(b_front) else float(b_collar[:, 1].max())
    collar_back = float(np.percentile(b_back[:, 1], 95)) if len(b_back) else float(b_collar[:, 1].max())

    front_gap = max(0.0, low_front - collar_front)
    back_gap = max(0.0, low_back - collar_back)
    worst_gap = max(front_gap, back_gap)
    checks = {
        "front_collar_covered": front_gap <= float(max_gap_u) + 1e-6,
        "back_collar_covered": back_gap <= float(max_gap_u) + 1e-6,
    }
    ok = all(checks.values())
    return {
        "gate": "neck_collar_coverage",
        "ok": ok,
        "female": bool(female),
        "helm_low_front_h": round(low_front, 2),
        "helm_low_back_h": round(low_back, 2),
        "body_collar_front_h": round(collar_front, 2),
        "body_collar_back_h": round(collar_back, 2),
        "front_gap_u": round(front_gap, 2),
        "back_gap_u": round(back_gap, 2),
        "max_gap_u": round(worst_gap, 2),
        "limit_max_gap_u": float(max_gap_u),
        "checks": checks,
        "advice": None if ok else (
            f"Floating neck/collar gap detected (front={front_gap:.1f}u, back={back_gap:.1f}u > {max_gap_u:.1f}u). "
            "Extend helm gorget/nape downward or raise body collar ring to overlap cleanly."
        ),
    }


def _build_w1b_shot_cmd(
    lab: Path | str,
    cache: Path | str,
    bmp: Path | str,
    entry: str,
    *,
    gender: int = 0,
    seq: int = STAND_SEQ,
    frame: int = 0,
    yaw: int = 0,
    size: tuple[int, int] = (120, 150),
    aim: int = 95,
    jaw: int | None = None,
) -> list[str]:
    """Construct `w1b_lab.exe` command arguments, always passing `jaw=0` for female (`gender==1`)
    unless `jaw` is explicitly passed or `entry` explicitly overrides jaw (prevents female goatee bug!)."""
    cmd = [
        str(lab),
        str(cache),
        str(bmp),
        f"aim={aim}",
        f"yaw={yaw}",
        "pitch=128",
        "zoom=984",
        f"gender={gender}",
    ]
    entry_has_jaw_override = "jaw=" in str(entry).lower()
    if jaw is not None:
        cmd.append(f"jaw={int(jaw)}")
    elif int(gender) == 1 and not entry_has_jaw_override:
        cmd.append("jaw=0")
    cmd.extend([
        "draw=actor",
        f"cell={size[0]}x{size[1]}",
        f"seq={seq}",
        f"frames={frame}",
        entry,
    ])
    return cmd


def _w1b_shot(
    entry: str,
    *,
    gender: int = 0,
    seq: int = STAND_SEQ,
    frame: int = 0,
    yaw: int = 0,
    lens: int = 520,
    size: tuple[int, int] = (120, 150),
    aim: int = 95,
    jaw: int | None = None,
) -> Image.Image | None:
    lab = paths.get_w1b_lab_exe(require_eclipse_track=False)
    cache = paths.get_rev239_cache_dir()
    if paths.is_strict_isolation() or not lab or not cache:
        return None
    with tempfile.TemporaryDirectory(prefix="forge_armour_shot_") as td:
        bmp = Path(td) / "shot.bmp"
        env = dict(os.environ)
        env["CRAFT_FOCAL"] = str(int(lens))
        env["W1B_BG"] = "161a1e"
        cmd = _build_w1b_shot_cmd(
            lab,
            cache,
            bmp,
            entry,
            gender=gender,
            seq=seq,
            frame=frame,
            yaw=yaw,
            size=size,
            aim=aim,
            jaw=jaw,
        )
        proc = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=60)
        if proc.returncode != 0 or not bmp.is_file():
            return None
        with Image.open(bmp) as im:
            return im.convert("RGB").copy()


def _render_standalone_tile(model_dict: dict[str, Any], yaw_deg: float, size: tuple[int, int], *, pitch_deg: float = 12.0, label: str | None = None) -> Image.Image:
    arr = osrs_renderer.render_model_array(
        model_dict,
        yaw_deg=yaw_deg,
        pitch_deg=pitch_deg,
        width=size[0],
        height=size[1],
        bg_rgb=SHEET_BG,
    )
    im = Image.fromarray(arr, "RGB")
    if label:
        dr = ImageDraw.Draw(im)
        dr.text((4, 3), label, fill=(210, 220, 232))
    return im


def compose_armour_review_sheets(
    set_dir: str | Path,
    out_dir: str | Path,
    *,
    modes: Sequence[str] = ("full", "game", "helm", "motion"),
    gloves_id: int | None = NEUTRAL_GLOVES_ID,
    boots_id: int | None = NEUTRAL_BOOTS_ID,
    use_native: bool | None = None,
) -> dict[str, Any]:
    """Compose exact `card_r17.png`-style `full`, `game`, `helm`, and `motion` armour review sheets.

    Uses native `w1b_lab.exe` + `osrs-cache-239` (via `asset_forge.paths`) whenever present, and
    cleanly falls back to built-in pure-Python `osrs_renderer` under strict isolation or cache-free PCs.
    """
    src = Path(set_dir)
    dst = Path(out_dir)
    dst.mkdir(parents=True, exist_ok=True)

    slots_p = src / "slots.json"
    slots_map = json.loads(slots_p.read_text(encoding="utf-8")) if slots_p.is_file() else {
        "helm": "head+hair+jaw",
        "body": "body+arms",
        "legs": "legs",
    }

    male_bins = [src / f"{s}-male.bin" for s in SLOTS if (src / f"{s}-male.bin").is_file()]
    female_bins = [src / f"{s}-female.bin" for s in SLOTS if (src / f"{s}-female.bin").is_file()]
    if not male_bins:
        return {"ok": False, "error": f"No <slot>-male.bin models found in {src}"}
    if not female_bins:
        female_bins = male_bins

    def _entry(g: int) -> str:
        sx = "female" if g else "male"
        parts = [f"model:{(src / f'{s}-{sx}.bin').resolve()}@{slots_map.get(s, s)}" for s in SLOTS if (src / f"{s}-{sx}.bin").is_file()]
        if gloves_id:
            parts.append(f"item:{gloves_id}")
        if boots_id:
            parts.append(f"item:{boots_id}")
        return "+".join(parts)

    can_native = (
        (use_native is not False)
        and (not paths.is_strict_isolation())
        and (paths.get_w1b_lab_exe(require_eclipse_track=False) is not None)
        and (paths.get_rev239_cache_dir() is not None)
    )
    m_merged = _merge_bins_for_preview(male_bins)
    f_merged = _merge_bins_for_preview(female_bins)
    h_male = _merge_bins_for_preview([src / "helm-male.bin"]) if (src / "helm-male.bin").is_file() else m_merged
    h_fem = _merge_bins_for_preview([src / "helm-female.bin"]) if (src / "helm-female.bin").is_file() else f_merged

    def _tile(g: int, yaw_idx: int, size: tuple[int, int], lens: int = 520, aim: int = 95, seq: int = STAND_SEQ, frame: int = 0, helm_only: bool = False) -> Image.Image:
        if can_native:
            im = _w1b_shot(_entry(g), gender=g, seq=seq, frame=frame, yaw=ARMOUR_YAWS_W1B[yaw_idx % 4], lens=lens, size=size, aim=aim)
            if im is not None:
                return im
        md = (h_fem if g else h_male) if helm_only else (f_merged if g else m_merged)
        return _render_standalone_tile(md, ARMOUR_YAWS_DEG[yaw_idx % 4], size)

    written: dict[str, str] = {}
    mode_list = list(modes)
    if "full" in mode_list or "card_r17" in mode_list:
        r_m = _row_images([_tile(0, i, (300, 400), lens=1500, aim=95) for i in range(4)] + [_tile(0, 0, (300, 400), lens=3400, aim=178, helm_only=True)])
        r_f = _row_images([_tile(1, i, (300, 400), lens=1500, aim=95) for i in range(4)] + [_tile(1, 0, (300, 400), lens=3400, aim=172, helm_only=True)])
        r_g = _row_images(
            [_tile(0, i, (120, 150), lens=520, aim=95) for i in range(4)]
            + [_tile(1, i, (120, 150), lens=520, aim=95) for i in range(4)]
            + [
                _tile(0, 1, (120, 150), lens=520, aim=95, seq=WALK_SEQ, frame=3),
                _tile(0, 2, (120, 150), lens=520, aim=95, seq=RUN_SEQ, frame=2),
                _tile(0, 1, (120, 150), lens=520, aim=95, seq=ATTACK_SEQ, frame=2),
                _tile(1, 0, (120, 150), lens=520, aim=95, seq=ATTACK_SEQ, frame=2),
            ]
        )
        p_full = dst / "armour_full.png"
        _stack_rows([r_m, r_f, r_g]).save(p_full)
        written["full"] = str(p_full)

    if "game" in mode_list:
        g_tiles = [_tile(0, i, (120, 150), lens=520, aim=95) for i in range(4)] + [_tile(1, i, (120, 150), lens=520, aim=95) for i in range(2)]
        big = [_tile(0, 0, (200, 300), lens=1040, aim=95), _tile(0, 1, (200, 300), lens=1040, aim=95), _tile(1, 0, (200, 300), lens=1040, aim=95), _tile(0, 3, (200, 300), lens=1040, aim=95)]
        p_game = dst / "armour_game.png"
        _stack_rows([_row_images(g_tiles), _row_images(big)]).save(p_game)
        written["game"] = str(p_game)

    if "helm" in mode_list:
        top = [_tile(0, i, (280, 300), lens=3400, aim=180, helm_only=True) for i in range(4)] + [_tile(1, 0, (280, 300), lens=3400, aim=174, helm_only=True)]
        bot = [_tile(0, i, (90, 70), lens=520, aim=165, helm_only=True) for i in range(4)] + [_tile(1, i, (90, 70), lens=520, aim=160, helm_only=True) for i in range(2)]
        p_helm = dst / "armour_helm.png"
        _stack_rows([_row_images(top), _row_images(bot)]).save(p_helm)
        written["helm"] = str(p_helm)

    if "motion" in mode_list:
        r1 = [_tile(0, 1, (190, 290), lens=1040, aim=95, seq=WALK_SEQ, frame=f) for f in (0, 2, 4, 6)] + [
            _tile(0, 1, (190, 290), lens=1040, aim=95, seq=RUN_SEQ, frame=f) for f in (0, 2, 4)
        ]
        r2 = [_tile(0, 1, (190, 290), lens=1040, aim=95, seq=ATTACK_SEQ, frame=f) for f in (0, 2, 4)] + [
            _tile(0, 3, (190, 290), lens=1040, aim=95, seq=RUN_SEQ, frame=f) for f in (1, 3)
        ] + [_tile(1, 1, (190, 290), lens=1040, aim=95, seq=RUN_SEQ, frame=f) for f in (0, 3)]
        p_mot = dst / "armour_motion.png"
        _stack_rows([_row_images(r1), _row_images(r2)]).save(p_mot)
        written["motion"] = str(p_mot)

    return {
        "ok": True,
        "renderer_mode": "native_w1b_lab" if can_native else "standalone_osrs_renderer",
        "sheets": written,
    }


def audit_armour_endgame_contrast(
    helm_bin: str | Path | Piece | dict[str, Any],
    body_bin: str | Path | Piece | dict[str, Any] | None = None,
    legs_bin: str | Path | Piece | dict[str, Any] | None = None,
    *,
    max_p10_L: float = 24.0,
    min_contrast_span_L: float = 36.0,
    max_helm_min_L: float = 12.0,
    max_body_legs_median_L: float = 34.0,
    max_legs_p75_L: float = 40.0,
    max_legs_bright_L48_share: float = 0.18,
    max_body_shoulder_x_span_u: float = 98.0,
    max_body_helm_garish_yellow_share: float = 0.12,
    max_legs_primary_red_share: float = 0.22,
) -> dict[str, Any]:
    """Audit endgame armour value contrast, dark grounding, deep rich tabards, anti-canary-yellow/primary-toy restraint & tight non-bulbous pauldrons (v7.5-frozen).

    Verifies against Fable `armour-01` (`Ossuary r17`), `Torva`, `Oathplate`, and `Inquisitor` standards:
      1. Rich dark value anchor: combined area-weighted `p10_L <= 24` (banning chalky bleached plastic sets!).
      2. High material separation: combined area-weighted `p90_L - p10_L >= 36` between dark metal/visor
         recesses and bone/gold/bright trim accents.
      3. Recessed dark visor pit: `min_L <= 12` on the helm (preventing flat bright-orange/yellow painted
         visor faces — visor slits must sit over a recessed dark shadow floor `L=4..10`!).
      4. Primary plate grounding: `body` and `legs` median unlit `L <= 34` (banning chalky pale mint-grey/slate-teal sets!).
      5. No bright chalky front skirt/apron: on `legs_bin`, `p75_L <= 40` AND high-lightness bright faces
         `L > 48` strictly `< 18%` of `legs` faces (keeping tabards rich deep emerald/crimson/navy/obsidian
         `L=18..34`, `tabard_L <= 38`, NEVER a bright flat pale-grey skirt flap!).
      6. Tight athletic shoulder silhouette: `body_bin` shoulder X-span `<= 98 u` total width on male
         (`Ossuary r17` is `96 u`!) preventing oversized puffy dome pauldrons.
      7. Anti-canary-yellow & garish primary-toy guard (`no_garish_saturated_yellow_or_primary_slabs`):
         - Bright saturated yellow/orange (`H in 7..13, S >= 5, L >= 46`) MUST cover `<= 12%` of `body_bin`
           and `helm_bin` faces (banning canary-yellow pauldrons/helmets — reserve gold/bone trim for subtle
           edges, filigree, and single chest medallion using muted bone `S=1..3` or burnished antique gold
           `H=7..9, S=4..5, L=36..52`!).
         - Bright primary red (`H in 0..2, S >= 6, L >= 42`) MUST cover `<= 22%` of `legs_bin` faces
           (keep crimson/emerald/royal tabards rich & deep `L=18..34`, NEVER garish fire-engine red!).
    """
    def _extract_slot(src: str | Path | Piece | dict[str, Any]) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        if isinstance(src, Piece):
            V, F, C = src.V, src.F, src.C
        elif isinstance(src, dict):
            v_raw = src.get("vertices")
            f_raw = src.get("faces")
            c_raw = src.get("colors")
            V = np.asarray([] if v_raw is None else v_raw, dtype=np.float64).reshape(-1, 3)
            F = np.asarray([] if f_raw is None else f_raw, dtype=np.int64).reshape(-1, 3)
            C = np.asarray([] if c_raw is None else c_raw, dtype=np.int64).reshape(-1)
        else:
            p = Path(src)
            if not p.is_file():
                raise FileNotFoundError(f"Missing armour bin: {p}")
            m = osrs_codec.decode_model(p.read_bytes())
            V = np.asarray(m["vertices"], dtype=np.float64).reshape(-1, 3)
            F = np.asarray(m["faces"], dtype=np.int64).reshape(-1, 3)
            C = np.asarray(m["colors"], dtype=np.int64).reshape(-1)
        if len(C) == 0:
            return (
                np.zeros((0, 3), dtype=np.float64),
                np.zeros((0, 3), dtype=np.int64),
                np.zeros((0,), dtype=np.int64),
                np.zeros((0,), dtype=np.int64),
                np.zeros((0,), dtype=np.float64),
                np.zeros((0,), dtype=np.float64),
            )
        H = (C >> 10) & 63
        S = (C >> 7) & 7
        L = (C & 127).astype(np.float64)
        if len(V) > 0 and len(F) == len(C):
            tri = V[F]
            ar = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
            ar = np.where(ar > 1e-9, ar, 1e-9)
        else:
            ar = np.ones(len(C), dtype=np.float64)
        return V, F, H, S, L, ar

    def _wq(vals: np.ndarray, wts: np.ndarray, q: float) -> float:
        order = np.argsort(vals)
        cum = np.cumsum(wts[order])
        return float(vals[order[min(int(np.searchsorted(cum, q * cum[-1])), len(vals) - 1)]])

    try:
        slot_data: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]] = {}
        for sname, ssrc in (("helm", helm_bin), ("body", body_bin), ("legs", legs_bin)):
            if ssrc is not None:
                slot_data[sname] = _extract_slot(ssrc)
    except FileNotFoundError as exc:
        return {"gate": "armour_endgame_contrast", "ok": False, "error": str(exc)}

    if "helm" not in slot_data or len(slot_data["helm"][4]) == 0:
        return {"gate": "armour_endgame_contrast", "ok": False, "error": "Helm model has no faces/colors."}

    all_L = np.concatenate([v[4] for v in slot_data.values() if len(v[4]) > 0])
    all_W = np.concatenate([v[5] for v in slot_data.values() if len(v[4]) > 0])
    all_W = all_W / max(float(all_W.sum()), 1e-9)

    p10_L = _wq(all_L, all_W, 0.10)
    med_L = _wq(all_L, all_W, 0.50)
    p90_L = _wq(all_L, all_W, 0.90)
    contrast_span = p90_L - p10_L

    helm_L = slot_data["helm"][4]
    helm_min_L = float(helm_L.min())
    dark_visor_faces = int((helm_L <= float(max_helm_min_L)).sum())

    per_slot: dict[str, dict[str, Any]] = {}
    for sname, (sV, sF, sH, sS, sL, sW) in slot_data.items():
        if len(sL) == 0:
            continue
        wn = sW / max(float(sW.sum()), 1e-9)
        garish_yellow_mask = (sH >= 7) & (sH <= 13) & (sS >= 5) & (sL >= 46.0)
        primary_red_mask = (sH >= 0) & (sH <= 2) & (sS >= 6) & (sL >= 42.0)
        per_slot[sname] = {
            "min_L": round(float(sL.min()), 2),
            "p10_L": round(_wq(sL, wn, 0.10), 2),
            "median_L": round(_wq(sL, wn, 0.50), 2),
            "p75_L": round(_wq(sL, wn, 0.75), 2),
            "p90_L": round(_wq(sL, wn, 0.90), 2),
            "bright_L48_share": round(float(wn[sL > 48.0].sum()), 4),
            "garish_yellow_share": round(float(wn[garish_yellow_mask].sum()), 4),
            "primary_red_share": round(float(wn[primary_red_mask].sum()), 4),
        }

    # Body & legs primary plate grounding (median unlit L <= 34)
    body_median_L = per_slot["body"]["median_L"] if "body" in per_slot else None
    legs_median_L = per_slot["legs"]["median_L"] if "legs" in per_slot else None
    body_legs_grounded_ok = True
    if body_median_L is not None and body_median_L > float(max_body_legs_median_L):
        body_legs_grounded_ok = False
    if legs_median_L is not None and legs_median_L > float(max_body_legs_median_L):
        body_legs_grounded_ok = False

    # Legs deep rich tabard check: p75_L <= 40 AND bright L > 48 strictly < 18%
    legs_p75_L = per_slot["legs"]["p75_L"] if "legs" in per_slot else None
    legs_bright_L48_share = per_slot["legs"]["bright_L48_share"] if "legs" in per_slot else None
    legs_no_bright_skirt_ok = True
    if legs_p75_L is not None and legs_p75_L > float(max_legs_p75_L):
        legs_no_bright_skirt_ok = False
    if legs_bright_L48_share is not None and legs_bright_L48_share >= float(max_legs_bright_L48_share):
        legs_no_bright_skirt_ok = False

    # Forge v7.5-frozen: Anti-canary-yellow / garish-primary-toy guard
    helm_garish_yellow_share = per_slot["helm"]["garish_yellow_share"] if "helm" in per_slot else 0.0
    body_garish_yellow_share = per_slot["body"]["garish_yellow_share"] if "body" in per_slot else None
    legs_primary_red_share = per_slot["legs"]["primary_red_share"] if "legs" in per_slot else None
    garish_yellow_fail = bool(
        (helm_garish_yellow_share > float(max_body_helm_garish_yellow_share))
        or (body_garish_yellow_share is not None and body_garish_yellow_share > float(max_body_helm_garish_yellow_share))
    )
    legs_primary_red_fail = bool(
        legs_primary_red_share is not None and legs_primary_red_share > float(max_legs_primary_red_share)
    )
    no_garish_yellow_or_primary_ok = not (garish_yellow_fail or legs_primary_red_fail)

    # Body tight athletic shoulder silhouette check: shoulder X-span <= 98 u (Ossuary r17 = 96 u)
    body_shoulder_x_span_u: float | None = None
    tight_shoulder_ok = True
    if "body" in slot_data:
        Vb, Fb, _, _, _, _ = slot_data["body"]
        if len(Vb) >= 2:
            used_v = Vb[np.unique(Fb)] if len(Fb) > 0 else Vb
            h_up = -used_v[:, 1]
            h_span = float(h_up.max() - h_up.min())
            if h_span > 10.0:
                upper = used_v[h_up >= (float(h_up.min()) + 0.35 * h_span)]
                pts_sh = upper if len(upper) >= 2 else used_v
            else:
                pts_sh = used_v
            body_shoulder_x_span_u = round(float(pts_sh[:, 0].max() - pts_sh[:, 0].min()), 2)
            tight_shoulder_ok = bool(body_shoulder_x_span_u <= float(max_body_shoulder_x_span_u))
            per_slot["body"]["shoulder_x_span_u"] = body_shoulder_x_span_u

    checks = {
        "rich_dark_value_anchor_p10_le_24": bool(p10_L <= float(max_p10_L)),
        "high_material_separation_span_ge_36": bool(contrast_span >= float(min_contrast_span_L)),
        "recessed_visor_pit_dark_min_le_12": bool(helm_min_L <= float(max_helm_min_L)),
        "body_and_legs_grounded_median_le_34": bool(body_legs_grounded_ok),
        "legs_no_bright_chalky_skirt_p75_le_40": bool(legs_no_bright_skirt_ok),
        "tight_shoulder_silhouette_le_98u": bool(tight_shoulder_ok),
        "no_garish_saturated_yellow_or_primary_slabs": bool(no_garish_yellow_or_primary_ok),
    }
    warnings: list[str] = []
    if not checks["rich_dark_value_anchor_p10_le_24"]:
        warnings.append(
            f"Chalky bleached armour set rejected: combined p10_L={p10_L:.1f} (> {max_p10_L:.0f}). "
            "Anchor primary dark metal plate at L=16..26 (like Ossuary r17 / Torva / Oathplate / Inquisitor)!"
        )
    if not checks["high_material_separation_span_ge_36"]:
        warnings.append(
            f"Low material contrast span: p90_L - p10_L = {contrast_span:.1f} (< {min_contrast_span_L:.0f}). "
            "Contrast deep dark metal/visor pits against bright bone, silver, or gold trim & clean unified tabard!"
        )
    if not checks["recessed_visor_pit_dark_min_le_12"]:
        warnings.append(
            f"Missing dark recessed helm visor pit: helm min_L={helm_min_L:.1f} (> {max_helm_min_L:.0f}). "
            "Never paint visor openings flat bright orange/yellow — recess a dark shadow floor (L=4..10) inside the visor!"
        )
    if not checks["body_and_legs_grounded_median_le_34"]:
        warnings.append(
            f"Chalky pale body/legs plate rejected: body_median_L={body_median_L}, legs_median_L={legs_median_L} "
            f"(limit <= {max_body_legs_median_L:.0f}). Ground primary plate in dark steel/obsidian/slate (L=16..28)!"
        )
    if not checks["legs_no_bright_chalky_skirt_p75_le_40"]:
        warnings.append(
            f"Bright chalky front skirt/apron on legs rejected: legs p75_L={legs_p75_L} (limit <= {max_legs_p75_L:.0f}), "
            f"bright >L48 share={100.0 * (legs_bright_L48_share or 0.0):.1f}% (limit < {100.0 * max_legs_bright_L48_share:.0f}%). "
            "Keep tabards rich deep emerald/crimson/navy/obsidian (L=18..34, tabard_L <= 38) — NEVER a bright pale-grey skirt flap!"
        )
    if not checks["tight_shoulder_silhouette_le_98u"]:
        warnings.append(
            f"Oversized puffy dome pauldrons rejected: body shoulder X-span={body_shoulder_x_span_u}u "
            f"(> {max_body_shoulder_x_span_u:.0f}u limit; Ossuary r17 is 96u!). Keep pauldrons crisp, faceted, and athletic!"
        )
    if garish_yellow_fail:
        warnings.append(
            f"Garish canary-yellow/orange slab rejected: helm_garish_yellow={100.0 * helm_garish_yellow_share:.1f}%, "
            f"body_garish_yellow={100.0 * (body_garish_yellow_share or 0.0):.1f}% (limit <= {100.0 * max_body_helm_garish_yellow_share:.0f}% for H=7..13, S>=5, L>=46). "
            "Reserve gold/bone trim for subtle edges, filigree, and ONE chest medallion using muted bone (S=1..3) or burnished antique gold (H=7..9, S=4..5, L=36..52)!"
        )
    if legs_primary_red_fail:
        warnings.append(
            f"Garish fire-engine primary-red skirt rejected: legs_primary_red={100.0 * (legs_primary_red_share or 0.0):.1f}% "
            f"(limit <= {100.0 * max_legs_primary_red_share:.0f}% for H=0..2, S>=6, L>=42). "
            "Keep crimson/emerald/royal tabards rich & deep (L=18..34) like Ossuary Regalia r17!"
        )

    return {
        "gate": "armour_endgame_contrast",
        "ok": all(checks.values()),
        "p10_L": round(p10_L, 2),
        "median_L": round(med_L, 2),
        "p90_L": round(p90_L, 2),
        "contrast_span_p90_p10": round(contrast_span, 2),
        "helm_min_L": round(helm_min_L, 2),
        "helm_dark_visor_faces": dark_visor_faces,
        "body_median_L": body_median_L,
        "legs_median_L": legs_median_L,
        "legs_p75_L": legs_p75_L,
        "legs_bright_L48_share": legs_bright_L48_share,
        "body_shoulder_x_span_u": body_shoulder_x_span_u,
        "helm_garish_yellow_share": helm_garish_yellow_share,
        "body_garish_yellow_share": body_garish_yellow_share,
        "legs_primary_red_share": legs_primary_red_share,
        "per_slot": per_slot,
        "thresholds": {
            "max_p10_L": float(max_p10_L),
            "min_contrast_span_L": float(min_contrast_span_L),
            "max_helm_min_L": float(max_helm_min_L),
            "max_body_legs_median_L": float(max_body_legs_median_L),
            "max_legs_p75_L": float(max_legs_p75_L),
            "max_legs_bright_L48_share": float(max_legs_bright_L48_share),
            "max_body_shoulder_x_span_u": float(max_body_shoulder_x_span_u),
            "max_body_helm_garish_yellow_share": float(max_body_helm_garish_yellow_share),
            "max_legs_primary_red_share": float(max_legs_primary_red_share),
        },
        "checks": checks,
        "warnings": warnings,
    }


def audit_armour_chunky_silhouette(
    helm_bin: str | Path | Piece | dict[str, Any],
    body_bin: str | Path | Piece | dict[str, Any] | None = None,
    *,
    min_spike_width_u: float = 2.5,
    max_sliver_share: float = 0.08,
    max_needle_spike_share: float = 0.04,
    max_colour_transition_ratio: float = 0.55,
    max_small_accent_island_share: float = 0.35,
    max_accent_boundary_ratio: float = 0.78,
    max_accent_islands: int = 6,
) -> dict[str, Any]:
    """Audit endgame armour bold chunky OSRS silhouette & focal restraint against needle-thin spikes and speckle clutter (v7.3-frozen).

    Verifies against Fable `armour-01` (`Ossuary Regalia r17`) silhouette discipline:
      1. Zero needle-thin sliver spikes on helm/body: flags high-aspect spikes `< 2.5 u` wide or
         excessive sliver triangle share `> 0.08` (preventing crown/shoulder spikes that dissolve into
         speckles at `1x` zoom; build bold sculptural horns/crests `>= 4–5 u` thick at base!).
      2. Cohesive large colour regions & focal restraint: checks that gold/accent face transitions
         form cohesive focal regions (e.g., ONE bold chest medallion + clean layered plate blocking)
         rather than fragmented high-frequency jagged zigzag stripes or speckle noise!
    """
    from collections import defaultdict
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components as _cc

    def _extract_vfc(src: str | Path | Piece | dict[str, Any]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        if isinstance(src, Piece):
            return (
                np.asarray(src.V, dtype=np.float64).reshape(-1, 3),
                np.asarray(src.F, dtype=np.int64).reshape(-1, 3),
                np.asarray(src.C, dtype=np.int64).reshape(-1),
            )
        if isinstance(src, dict):
            v_raw = src.get("vertices")
            f_raw = src.get("faces")
            c_raw = src.get("colors")
            return (
                np.asarray([] if v_raw is None else v_raw, dtype=np.float64).reshape(-1, 3),
                np.asarray([] if f_raw is None else f_raw, dtype=np.int64).reshape(-1, 3),
                np.asarray([] if c_raw is None else c_raw, dtype=np.int64).reshape(-1),
            )
        p = Path(src)
        if not p.is_file():
            raise FileNotFoundError(f"Missing armour bin: {p}")
        m = osrs_codec.decode_model(p.read_bytes())
        return (
            np.asarray(m["vertices"], dtype=np.float64).reshape(-1, 3),
            np.asarray(m["faces"], dtype=np.int64).reshape(-1, 3),
            np.asarray(m["colors"], dtype=np.int64).reshape(-1),
        )

    def _analyze_slot(V: np.ndarray, F: np.ndarray, C: np.ndarray) -> dict[str, Any]:
        nF = len(F)
        if nF == 0 or len(V) == 0 or len(C) != nF:
            return {"ok": False, "error": "Empty or invalid armour slot geometry."}

        tri = V[F]
        e0 = np.linalg.norm(tri[:, 1] - tri[:, 0], axis=1)
        e1 = np.linalg.norm(tri[:, 2] - tri[:, 1], axis=1)
        e2 = np.linalg.norm(tri[:, 0] - tri[:, 2], axis=1)
        e_max = np.maximum(np.maximum(e0, e1), e2)
        areas = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
        h_perp = (2.0 * areas) / np.maximum(e_max, 1e-9)
        aspect = e_max / np.maximum(h_perp, 1e-9)

        sliver_mask = ((aspect > 4.5) & (h_perp < float(min_spike_width_u))) | (aspect > 6.5)
        needle_mask = (e_max >= 5.0) & (h_perp < float(min_spike_width_u)) & (aspect >= 3.2)
        sliver_share = float(sliver_mask.mean())
        needle_count = int(needle_mask.sum())
        needle_share = float(needle_mask.mean())
        min_detected_spike_w = float(h_perp[needle_mask].min()) if needle_mask.any() else float(h_perp.min())

        # Face adjacency on welded vertices for colour-transition & accent-island cohesion check
        V_w, F_w = weld_vertices(V, F, tol=0.25)
        ed: dict[tuple[int, int], list[int]] = defaultdict(list)
        for fi, (a, b, c) in enumerate(F_w):
            ai, bi, ci = int(a), int(b), int(c)
            for u, v in ((ai, bi), (bi, ci), (ci, ai)):
                if u != v:
                    ed[(u, v) if u < v else (v, u)].append(fi)
        fa_list: list[int] = []
        fb_list: list[int] = []
        for fs in ed.values():
            if len(fs) == 2:
                fa_list.append(fs[0])
                fb_list.append(fs[1])
            elif len(fs) > 2:
                for idx_i in range(len(fs) - 1):
                    fa_list.append(fs[idx_i])
                    fb_list.append(fs[idx_i + 1])

        H = (C >> 10) & 63
        S = (C >> 7) & 7
        L = (C & 127).astype(np.float64)
        fam = np.where(S == 0, -1, (H // 4).astype(np.int64))
        ltier = np.rint(L / 10.0).astype(np.int64)
        tok = fam * 32 + ltier

        # Gold/bright focal accent faces (warm gold/amber S>=2 & L>=36, OR bright trim L>=46)
        is_accent = (((H <= 12) | (H >= 58)) & (S >= 2) & (L >= 36.0)) | (L >= 46.0)
        accent_faces = int(is_accent.sum())

        if fa_list:
            fa = np.asarray(fa_list, dtype=np.int64)
            fb = np.asarray(fb_list, dtype=np.int64)
            overall_trans = float((tok[fa] != tok[fb]).mean())
            acc_touch = is_accent[fa] | is_accent[fb]
            if accent_faces >= 3 and acc_touch.any():
                acc_boundary = float((is_accent[fa[acc_touch]] != is_accent[fb[acc_touch]]).mean())
            else:
                acc_boundary = 0.0

            if accent_faces >= 3:
                same_acc = is_accent[fa] & is_accent[fb]
                if same_acc.any():
                    g = coo_matrix((np.ones(int(same_acc.sum())), (fa[same_acc], fb[same_acc])), shape=(nF, nF))
                    _, comp = _cc(g, directed=False)
                else:
                    comp = np.arange(nF, dtype=np.int64)
                acc_idx = np.flatnonzero(is_accent)
                acc_comps = comp[acc_idx]
                uniq_c, cnt_c = np.unique(acc_comps, return_counts=True)
                accent_island_count = int(len(uniq_c))
                small_acc_faces = int(cnt_c[cnt_c <= 2].sum())
                small_acc_share = float(small_acc_faces) / float(accent_faces)
            else:
                accent_island_count = 1 if accent_faces > 0 else 0
                small_acc_share = 0.0
        else:
            overall_trans = 0.0
            acc_boundary = 0.0
            accent_island_count = 1 if accent_faces > 0 else 0
            small_acc_share = 0.0

        return {
            "ok": True,
            "tris": nF,
            "sliver_share": round(sliver_share, 4),
            "needle_spike_count": needle_count,
            "needle_spike_share": round(needle_share, 4),
            "min_detected_spike_width_u": round(min_detected_spike_w, 3),
            "overall_colour_transition_ratio": round(overall_trans, 4),
            "accent_face_count": accent_faces,
            "accent_island_count": accent_island_count,
            "small_accent_island_face_share": round(small_acc_share, 4),
            "accent_boundary_ratio": round(acc_boundary, 4),
        }

    try:
        per_slot: dict[str, dict[str, Any]] = {}
        for sname, ssrc in (("helm", helm_bin), ("body", body_bin)):
            if ssrc is not None:
                Vs, Fs, Cs = _extract_vfc(ssrc)
                st = _analyze_slot(Vs, Fs, Cs)
                if not st.get("ok"):
                    return {"gate": "armour_chunky_silhouette", "ok": False, "error": f"{sname}: {st.get('error')}"}
                per_slot[sname] = st
    except FileNotFoundError as exc:
        return {"gate": "armour_chunky_silhouette", "ok": False, "error": str(exc)}

    if not per_slot:
        return {"gate": "armour_chunky_silhouette", "ok": False, "error": "No helm or body geometry provided."}

    worst_sliver = max(s["sliver_share"] for s in per_slot.values())
    worst_needle = max(s["needle_spike_share"] for s in per_slot.values())
    worst_trans = max(s["overall_colour_transition_ratio"] for s in per_slot.values())
    worst_small_acc = max(s["small_accent_island_face_share"] for s in per_slot.values())
    worst_acc_bnd = max(s["accent_boundary_ratio"] for s in per_slot.values())
    worst_acc_islands = max(s["accent_island_count"] for s in per_slot.values())

    checks = {
        "low_sliver_share_le_0_08": bool(worst_sliver <= float(max_sliver_share)),
        "no_needle_thin_spikes_under_2_5u": bool(worst_needle <= float(max_needle_spike_share)),
        "cohesive_accent_regions_no_speckle": bool(
            (worst_trans <= float(max_colour_transition_ratio))
            and (worst_small_acc <= float(max_small_accent_island_share))
            and (worst_acc_bnd <= float(max_accent_boundary_ratio))
            and (worst_acc_islands <= int(max_accent_islands))
        ),
    }
    warnings: list[str] = []
    if not checks["low_sliver_share_le_0_08"] or not checks["no_needle_thin_spikes_under_2_5u"]:
        warnings.append(
            f"Needle-thin sliver spikes detected: max sliver_share={worst_sliver:.3f} (limit <= {max_sliver_share}), "
            f"needle_spike_share={worst_needle:.3f} (width < {min_spike_width_u:.1f}u). "
            "Replace needle-thin 1–2u crown/shoulder spikes with bold chunky OSRS horns/crests (>= 4–5u thick at base)!"
        )
    if not checks["cohesive_accent_regions_no_speckle"]:
        warnings.append(
            f"Fragmented high-frequency speckle/zigzag clutter detected: transition_ratio={worst_trans:.3f} "
            f"(limit <= {max_colour_transition_ratio}), small_accent_island_share={worst_small_acc:.3f} "
            f"(limit <= {max_small_accent_island_share}), accent_boundary_ratio={worst_acc_bnd:.3f} "
            f"(limit <= {max_accent_boundary_ratio}), accent_islands={worst_acc_islands} (limit <= {max_accent_islands}). "
            "Use ONE bold chest focal centerpiece (medallion/emblem/gem) and clean solid plate blocking — NEVER busy repeated jagged zigzag stripes!"
        )

    return {
        "gate": "armour_chunky_silhouette",
        "ok": all(checks.values()),
        "worst_sliver_share": round(worst_sliver, 4),
        "worst_needle_spike_share": round(worst_needle, 4),
        "worst_colour_transition_ratio": round(worst_trans, 4),
        "worst_small_accent_island_share": round(worst_small_acc, 4),
        "worst_accent_boundary_ratio": round(worst_acc_bnd, 4),
        "worst_accent_island_count": int(worst_acc_islands),
        "per_slot": per_slot,
        "thresholds": {
            "min_spike_width_u": float(min_spike_width_u),
            "max_sliver_share": float(max_sliver_share),
            "max_needle_spike_share": float(max_needle_spike_share),
            "max_colour_transition_ratio": float(max_colour_transition_ratio),
            "max_small_accent_island_share": float(max_small_accent_island_share),
            "max_accent_boundary_ratio": float(max_accent_boundary_ratio),
            "max_accent_islands": int(max_accent_islands),
        },
        "checks": checks,
        "warnings": warnings,
    }


# ---------------------------------------------------------------- Forge v8.0.0-frozen: True `armour-01` Parity Toolkit
# Exact bare-head-fitted helm shell rings (`ossuary.py:248-252`):
# (height h, half-width a, front depth zf, back depth zb) in kit coords (x, d, h), front = -d.
# Bare male head is 11u half-wide at h=180..184, face d=-19, back d=4.5, crown h=196; shell stands 1..2u off it.
BARE_HEAD_RINGS: tuple[tuple[float, float, float, float], ...] = (
    (164.8, 11.4, -13.0, 9.2),
    (170.5, 10.6, -16.2, 7.8),
    (177.0, 10.5, -18.6, 5.6),
    (184.0, 11.4, -19.0, 5.4),
    (187.6, 12.0, -19.3, 5.9),
    (190.2, 11.8, -19.0, 5.5),
    (194.2, 9.4, -15.2, 3.2),
    (197.0, 5.0, -10.5, -0.8),
)


def _helm_superellipse_ring(a: float, zf: float, zb: float, h: float, n: int = 8, e: float = 0.8) -> list[tuple[float, float, float]]:
    """Superellipse helm ring (`ossuary.py:255-262`): k=0 is front centre (-d), k=n//2 is back centre (+d)."""
    cen = 0.5 * (float(zf) + float(zb))
    half = 0.5 * (float(zb) - float(zf))
    out: list[tuple[float, float, float]] = []
    for k in range(int(n)):
        t = 2.0 * math.pi * k / float(n)
        s, co = math.sin(t), -math.cos(t)
        out.append((
            float(a) * math.copysign(abs(s) ** float(e), s),
            cen + half * math.copysign(abs(co) ** float(e), co),
            float(h),
        ))
    return out


def build_fitted_helm_shell(
    rings: Sequence[tuple[float, float, float, float]] | None = None,
    apex: tuple[float, float, float] = (0.0, -5.5, 198.0),
    setback_front_d: float = 2.8,
    band_colors: Callable[[int, int], int] | Sequence[int] | dict[int, int] | None = None,
    n: int = 8,
    e: float = 0.8,
) -> Mesh:
    """Build Fable `armour-01` (`ossuary.py`) bare-head-fitted helm shell loft (`1–2 u` off bare head).

    Sets the front centre vertex (`k == 0`) back by `+setback_front_d` (`+2.8 u`) on middle rings (`1..5`)
    so recessed `1.5 u` `relief(..., pits=...)` eye/visor pits are NEVER occluded by the shell!
    Returns a `Mesh` (`m.part = 'shell'`) in kit coordinates `(x, d, h)` ready for `Design.add('helm', m, HEAD, tag='shell')`.
    """
    ring_specs = list(BARE_HEAD_RINGS if rings is None else rings)
    if len(ring_specs) < 2:
        raise ValueError("build_fitted_helm_shell requires at least 2 rings.")
    n_pts = max(4, int(n))
    rr = [_helm_superellipse_ring(a, zf, zb, h, n=n_pts, e=e) for (h, a, zf, zb) in ring_specs]

    # Set front centre vertex (k=0) back behind the face plate so recessed eye pits are never covered
    if float(setback_front_d) != 0.0:
        mid_hi = min(len(rr) - 1, 6)
        for i in range(1, mid_hi):
            x_, d_, h_ = rr[i][0]
            rr[i][0] = (x_, d_ + float(setback_front_d), h_)

    # Default Ossuary dark-iron + pale edge hem/brow band palette
    iron_ramp = [pack(40, 1, lv) for lv in (8, 13, 18, 23, 29, 36)]
    edge_ramp = [pack(9, 1, lv) for lv in (44, 51, 58, 65, 72)]

    def _default_bandcol(bi: int, k: int) -> int:
        back = k in (n_pts // 2 - 1, n_pts // 2, (n_pts // 2 + 1) % n_pts)
        side = k in (n_pts // 4, (3 * n_pts) // 4)
        if bi == 0:
            return edge_ramp[1 if back else 2]
        if bi == 4 and len(rr) >= 6:
            return edge_ramp[2 if back else 3]
        idx_map = [0, 2, 3, 3, 0, 4, 5, 5]
        idx = idx_map[bi] if bi < len(idx_map) else 4
        return iron_ramp[max(0, min(len(iron_ramp) - 1, idx - (1 if side else 0)))]

    if callable(band_colors):
        bcol_fn: Callable[[int, int], int] = band_colors
    elif isinstance(band_colors, dict):
        bcol_fn = lambda bi, k: int(band_colors.get(bi, _default_bandcol(bi, k)))
    elif isinstance(band_colors, Sequence):
        bc_list = [int(x) for x in band_colors]
        bcol_fn = lambda bi, k: bc_list[min(bi, len(bc_list) - 1)] if bc_list else _default_bandcol(bi, k)
    else:
        bcol_fn = _default_bandcol

    m = Mesh("shell")
    R_ids = [m.vs(r_) for r_ in rr]
    apex_id = m.v(tuple(float(v) for v in apex))
    m.loft(
        R_ids + [[apex_id]],
        iron_ramp[3],
        ("axis", (0.0, -4.0, 160.0), (0.0, 0.0, 1.0)),
        bandcol=bcol_fn,
    )
    return m


def apply_female_helm_fit(
    piece: Piece,
    scale_x: float = 0.93,
    scale_d: float = 0.93,
    shift_d: float = 0.9,
) -> Piece:
    """Apply Fable `armour-01` (`ossuary.py:242-243`) female helm tightness adjustment after general warp.

    Scales female helm width (`X`) by `scale_x`, depth (`Z` in cache coords) around its mean by `scale_d`,
    and shifts depth by `+shift_d` (back onto the female head), reducing general-warp looseness (`2.4 u` -> `1.0 u`).
    Mutates `piece.V` in place and returns `piece`.
    """
    if len(piece.V) == 0:
        return piece
    cd_ = float(piece.V[:, 2].mean())
    piece.V[:, 0] = piece.V[:, 0] * float(scale_x)
    piece.V[:, 2] = cd_ + (piece.V[:, 2] - cd_) * float(scale_d) + float(shift_d)
    return piece


def _kabsch_rigid(P: np.ndarray, Q: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Rigid Kabsch alignment `(R, t)` mapping bind points `P` -> posed points `Q` (`det(R) = +1`, `clear.py`)."""
    P_arr = np.asarray(P, dtype=np.float64).reshape(-1, 3)
    Q_arr = np.asarray(Q, dtype=np.float64).reshape(-1, 3)
    if len(P_arr) < 3:
        return np.eye(3, dtype=np.float64), (Q_arr - P_arr).mean(axis=0) if len(P_arr) else np.zeros(3, dtype=np.float64)
    cp, cq = P_arr.mean(axis=0), Q_arr.mean(axis=0)
    U, _, Vt = np.linalg.svd((P_arr - cp).T @ (Q_arr - cq))
    d = float(np.sign(np.linalg.det(Vt.T @ U.T)))
    if d == 0.0:
        d = 1.0
    R = Vt.T @ np.diag([1.0, 1.0, d]) @ U.T
    return R, cq - R @ cp


def _w1b_track_raw_poses(
    lab_exe: Path,
    cache_dir: Path,
    entry: str,
    gender: int,
    seq: int | None = None,
    frames: Sequence[int] | None = None,
) -> list[tuple[int, np.ndarray, np.ndarray]]:
    """Invoke `w1b_lab.exe` with `ECLIPSE_TRACK=1` returning `[(frame_id, verts_cache_ydown, faces)]`."""
    import re as _re

    with tempfile.TemporaryDirectory(prefix="forge_clear_") as td:
        bmp = Path(td) / "track.bmp"
        args = [
            str(cache_dir),
            str(bmp),
            "aim=120",
            "yaw=0",
            "pitch=128",
            "zoom=984",
            f"gender={int(gender)}",
            "draw=actor",
            "cell=64x64",
        ]
        if int(gender) == 1:
            args.append("jaw=0")
        if seq is not None:
            args.append(f"seq={int(seq)}")
            if frames:
                args.append("frames=" + ",".join(str(int(f)) for f in frames))
        args.append(entry)
        env = dict(os.environ)
        env.update({"ECLIPSE_TRACK": "1", "CRAFT_FOCAL": "256", "W1B_BG": "667667"})
        proc = subprocess.run([str(lab_exe), *args], capture_output=True, text=True, timeout=60, env=env)
        if proc.returncode != 0:
            raise RuntimeError(f"w1b_lab ECLIPSE_TRACK failed (rc={proc.returncode}): {(proc.stderr or proc.stdout)[-400:]}")
        out_rows: list[tuple[int, np.ndarray, np.ndarray]] = []
        for line in (proc.stdout or "").splitlines():
            if not line.startswith("pose "):
                continue
            parts = line.split(" ", 2)
            if len(parts) < 3:
                continue
            fid = -1 if parts[1] == "bind" else int(parts[1])
            chunks = _re.findall(r"\[\[.*?\]\]|\[[^\[\]]+\]", parts[2])
            if len(chunks) < 3:
                continue
            verts = np.asarray(json.loads(chunks[1]), dtype=np.float64).reshape(-1, 3)
            faces = np.asarray(json.loads(chunks[2]), dtype=np.int32).reshape(-1, 3)
            out_rows.append((fid, verts, faces))
        return out_rows


def _build_armour_w1b_entry(base_dir: Path, gender: int, slots_hide: dict[str, str]) -> str:
    sx = "female" if int(gender) else "male"
    parts: list[str] = []
    for s in SLOTS:
        bp = base_dir / f"{s}-{sx}.bin"
        if bp.is_file():
            hide = slots_hide.get(s, {"helm": "head+hair+jaw", "body": "body+arms", "legs": "legs"}[s])
            parts.append(f"model:{bp}@{hide}")
    parts.append(f"item:{NEUTRAL_GLOVES_ID}")
    parts.append(f"item:{NEUTRAL_BOOTS_ID}")
    return "+".join(parts)


class PosedClearanceSolver:
    """Motion-aware Kabsch posed-figure clearance solver (portable port of `armour-01/scripts/clear.py`).

    Poses the shaved donor figure via `w1b_lab.exe` (`ECLIPSE_TRACK=1`) across sampled frames of
    stand (`808`), walk (`819`), run (`824`), and slash (`390`) for both Male (`0`) and Female (`1`),
    computes rigid Kabsch `(R, t)` per vertex label, and exposes `cuts(...)` and `solve_best_lift(...)`.
    Gracefully falls back to static donor-surface crossing checks when `w1b_lab.exe` or the local
    rev-239 cache is unavailable (including under `OSRS_FORGE_STRICT_ISOLATION=1`).
    """

    DEFAULT_FRAMES: dict[int, tuple[int, ...]] = {
        STAND_SEQ: (0,),
        WALK_SEQ: (0, 2, 4, 6),
        RUN_SEQ: (0, 2, 4, 6),
        ATTACK_SEQ: (0, 2, 4, 6),
    }

    def __init__(
        self,
        design: Design | None = None,
        *,
        frames_by_seq: dict[int, Sequence[int]] | None = None,
        use_native_poses: bool = True,
    ) -> None:
        self.frames_by_seq = {int(k): tuple(int(x) for x in v) for k, v in (frames_by_seq or self.DEFAULT_FRAMES).items()}
        self._cache: dict[int, dict[str, Any]] = {}
        self._static_base: dict[str, dict[int, Piece]] = {}
        self.mode: str = "uninitialized"
        self.last_error: str | None = None
        if design is not None:
            self.setup(design, use_native_poses=use_native_poses)

    def setup(self, design: Design, *, use_native_poses: bool = True) -> dict[str, Any]:
        """Cache posed donor frames (native `w1b_lab.exe` `ECLIPSE_TRACK=1` when available, else static fallback)."""
        self._static_base = {s: {0: design.base[s][0].copy(), 1: design.base[s][1].copy()} for s in design.base}
        lab_exe = None if (not use_native_poses or paths.is_strict_isolation()) else paths.get_w1b_lab_exe(require_eclipse_track=True)
        cache_dir = None if (not use_native_poses or paths.is_strict_isolation()) else paths.get_rev239_cache_dir()

        if lab_exe is not None and cache_dir is not None:
            try:
                with tempfile.TemporaryDirectory(prefix="forge_clear_base_") as td:
                    out = Path(td)
                    for s in design.base:
                        for g in (0, 1):
                            design.base[s][g].save(out / f"{s}-{'female' if g else 'male'}.bin", write_new_npz=False)
                    for g in (0, 1):
                        ent = _build_armour_w1b_entry(out, g, design.slots)
                        bind_rows = _w1b_track_raw_poses(lab_exe, cache_dir, ent, g)
                        bind = next((r for r in bind_rows if r[0] == -1), bind_rows[0] if bind_rows else None)
                        if bind is None:
                            raise RuntimeError(f"No bind pose emitted for gender={g}")
                        vb, fb = bind[1], bind[2]
                        posed: list[np.ndarray] = []
                        for seq, frs in self.frames_by_seq.items():
                            seq_rows = _w1b_track_raw_poses(lab_exe, cache_dir, ent, g, seq=seq, frames=frs)
                            posed.extend(r[1] for r in seq_rows if r[0] >= 0)
                        pos = {tuple(int(round(x)) for x in v): i for i, v in enumerate(vb)}
                        lab: dict[tuple[str, int], set[int]] = {}
                        for s in design.base:
                            p = design.base[s][g]
                            Vq = np.rint(p.V).astype(int)
                            for v, l_val in zip(Vq, p.VS):
                                idx = pos.get((int(v[0]), int(v[1]), int(v[2])))
                                if idx is not None:
                                    lab.setdefault((s, int(l_val)), set()).add(idx)
                        tri = vb[fb]
                        ok = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) > 1e-6
                        self._cache[g] = {
                            "vb": vb,
                            "fb": fb[ok].astype(np.int32),
                            "posed": posed,
                            "lab": {k: np.array(sorted(v), dtype=np.int64) for k, v in lab.items()},
                        }
                self.mode = "native_eclipse_track"
                self.last_error = None
                return {"ok": True, "mode": self.mode, "frames_per_gender": {g: len(self._cache[g]["posed"]) for g in self._cache}}
            except Exception as exc:
                self.last_error = str(exc)
                self._cache.clear()

        # Portable static fallback (zero external dependencies; works under OSRS_FORGE_STRICT_ISOLATION=1)
        self.mode = "static_fallback"
        return {"ok": True, "mode": self.mode, "note": self.last_error or "w1b_lab ECLIPSE_TRACK unavailable; using static donor clearance."}

    def register_synthetic_poses(
        self,
        gender: int,
        vb: np.ndarray,
        fb: np.ndarray,
        posed_verts: Sequence[np.ndarray],
        label_indices: dict[tuple[str, int], Sequence[int]],
    ) -> None:
        """Register in-memory bind + posed frames (useful for deterministic unit tests and offline pipelines)."""
        vb_a = np.asarray(vb, dtype=np.float64).reshape(-1, 3)
        fb_a = np.asarray(fb, dtype=np.int32).reshape(-1, 3)
        tri = vb_a[fb_a]
        ok = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) > 1e-6
        self._cache[int(gender)] = {
            "vb": vb_a,
            "fb": fb_a[ok],
            "posed": [np.asarray(pv, dtype=np.float64).reshape(-1, 3) for pv in posed_verts],
            "lab": {k: np.asarray(v, dtype=np.int64) for k, v in label_indices.items()},
        }
        self.mode = "posed_cached"

    def cuts(
        self,
        gender: int,
        slot: str,
        label: int,
        V: np.ndarray | Sequence[Sequence[float]],
        F: np.ndarray | Sequence[Sequence[int]],
    ) -> int:
        """Total triangle-triangle cuts of plate `(V, F)` (cache coords, rigid on `label`) across posed frames."""
        V_arr = np.asarray(V, dtype=np.float64).reshape(-1, 3)
        F_arr = np.asarray(F, dtype=np.int32).reshape(-1, 3)
        if len(V_arr) == 0 or len(F_arr) == 0:
            return 0
        c = self._cache.get(int(gender))
        if c is not None:
            idx = c["lab"].get((str(slot), int(label)))
            if idx is None or len(idx) == 0:
                return 0
            total = 0
            Vq = np.rint(V_arr)
            fb_off = c["fb"] + len(Vq)
            for vf in c["posed"]:
                R, t = _kabsch_rigid(c["vb"][idx], vf[idx])
                allv = np.vstack([Vq @ R.T + t, vf])
                ii, _ = measure_tri_tri_crossings(allv, F_arr, fb_off)
                total += int(len(ii))
            return total
        # Static fallback against stored donor base
        base_slot = self._static_base.get(str(slot), {})
        base = base_slot.get(int(gender))
        if base is None:
            return 0
        return _plate_cuts_donor(V_arr, F_arr, base)

    def solve_best_lift(
        self,
        gender: int,
        slot: str,
        label: int,
        V_base: np.ndarray | Sequence[Sequence[float]],
        F: np.ndarray | Sequence[Sequence[int]],
        direction: Sequence[float] | str = "front",
        max_steps: int = 9,
        step_u: float = 0.5,
        *,
        static_base: Piece | None = None,
    ) -> dict[str, Any]:
        """Find minimum-cut integer-rounded `step_u` lift along `direction` across posed frames."""
        V0 = np.asarray(V_base, dtype=np.float64).reshape(-1, 3)
        F_arr = np.asarray(F, dtype=np.int32).reshape(-1, 3)
        if isinstance(direction, str):
            d_vec = np.array([0.0, 0.0, -1.0 if direction.lower() == "front" else 1.0], dtype=np.float64)
        else:
            d_vec = np.asarray(direction, dtype=np.float64).reshape(3)
            dn = float(np.linalg.norm(d_vec))
            d_vec = d_vec / dn if dn > 1e-9 else np.array([0.0, 0.0, -1.0], dtype=np.float64)

        best_step = 0
        best_cuts = -1
        best_V = V0.copy()
        for step in range(max(1, int(max_steps))):
            V_try = V0 + d_vec[None, :] * (float(step_u) * step)
            n_c = self.cuts(gender, slot, label, V_try, F_arr)
            if static_base is not None and _plate_cuts_donor(V_try, F_arr, static_base) > 0:
                n_c += 1000
            if best_cuts < 0 or n_c < best_cuts:
                best_cuts = n_c
                best_step = step
                best_V = V_try.copy()
            if n_c == 0:
                break
        return {
            "ok": True,
            "mode": self.mode,
            "gender": int(gender),
            "slot": str(slot),
            "label": int(label),
            "best_step": int(best_step),
            "lift_u": round(float(best_step) * float(step_u), 4),
            "min_cuts": int(max(0, best_cuts)),
            "V_lifted": best_V,
        }


def _tri_key(tri: np.ndarray) -> tuple[tuple[int, int, int], ...]:
    pts = [tuple(int(round(float(x))) for x in p) for p in tri]
    pts.sort()
    return tuple(pts)


def diagnose_plate_hits(
    build_dir: str | Path,
    tag: str,
    gender: int = 0,
    seq: int = STAND_SEQ,
    *,
    frame: int = 0,
    use_native_poses: bool = True,
) -> dict[str, Any]:
    """Identify which donor/body triangles are pierced by tagged plate `tag` (port of `armour-01/scripts/dbg_hits.py`).

    Reads `<slot>-<sex>.bin` and `<slot>-<sex>-new.npz` from `build_dir`. Uses `w1b_lab.exe` (`ECLIPSE_TRACK=1`)
    posed vertices at `(seq, frame)` when available (not strict isolation), else runs exact triangle-triangle
    crossing analysis directly on the exported bind-pose coordinates.
    """
    d = Path(build_dir)
    if not d.is_dir():
        return {"ok": False, "error": f"Build directory not found: {d}"}
    sx = "female" if int(gender) else "male"
    slots_hide = {"helm": "head+hair+jaw", "body": "body+arms", "legs": "legs"}
    sp = d / "slots.json"
    if sp.is_file():
        try:
            slots_hide.update(json.loads(sp.read_text(encoding="utf-8")))
        except Exception:
            pass

    new_keys: dict[tuple[tuple[int, int, int], ...], str] = {}
    owner_keys: dict[tuple[tuple[int, int, int], ...], str] = {}
    slot_meshes: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    for s in SLOTS:
        bp = d / f"{s}-{sx}.bin"
        if bp.is_file():
            m = osrs_codec.decode_model(bp.read_bytes())
            V_s = np.asarray(m["vertices"], dtype=np.float64).reshape(-1, 3)
            F_s = np.asarray(m["faces"], dtype=np.int32).reshape(-1, 3)
            slot_meshes[s] = (V_s, F_s)
            for f in F_s:
                owner_keys.setdefault(_tri_key(V_s[f]), s)
        npzp = d / f"{s}-{sx}-new.npz"
        if npzp.is_file():
            z = np.load(npzp, allow_pickle=True)
            tris_z = z["tris"]
            tags_z = z["tags"]
            for tri, tg in zip(tris_z, tags_z):
                new_keys[_tri_key(np.asarray(tri, dtype=np.float64))] = f"{s}:{str(tg)}"

    if not slot_meshes:
        return {"ok": False, "error": f"No <slot>-{sx}.bin files found in {d}"}

    mode = "bind_pose_portable"
    vb: np.ndarray | None = None
    vf: np.ndarray | None = None
    fb: np.ndarray | None = None

    lab_exe = None if (not use_native_poses or paths.is_strict_isolation()) else paths.get_w1b_lab_exe(require_eclipse_track=True)
    cache_dir = None if (not use_native_poses or paths.is_strict_isolation()) else paths.get_rev239_cache_dir()
    if lab_exe is not None and cache_dir is not None:
        try:
            ent = _build_armour_w1b_entry(d, int(gender), slots_hide)
            bind_rows = _w1b_track_raw_poses(lab_exe, cache_dir, ent, int(gender))
            bind = next((r for r in bind_rows if r[0] == -1), bind_rows[0] if bind_rows else None)
            pose_rows = _w1b_track_raw_poses(lab_exe, cache_dir, ent, int(gender), seq=int(seq), frames=[int(frame)])
            pose = next((r for r in pose_rows if r[0] >= 0), None)
            if bind is not None and pose is not None:
                vb, fb = bind[1], bind[2]
                vf = pose[1]
                mode = "native_eclipse_track"
        except Exception:
            vb = vf = fb = None

    if vb is None or vf is None or fb is None:
        # Stack all slot meshes into a single bind-pose vertex/face buffer
        vs_all: list[np.ndarray] = []
        fs_all: list[np.ndarray] = []
        off = 0
        for s in SLOTS:
            if s not in slot_meshes:
                continue
            V_s, F_s = slot_meshes[s]
            vs_all.append(V_s)
            fs_all.append(F_s + off)
            off += len(V_s)
        vb = np.vstack(vs_all)
        vf = vb.copy()
        fb = np.vstack(fs_all).astype(np.int32)

    keys = [_tri_key(vb[f]) for f in fb]
    mine_mask = np.array([
        (new_keys.get(k, "") == str(tag)) or new_keys.get(k, "").endswith(":" + str(tag))
        for k in keys
    ], dtype=bool)
    any_new_mask = np.array([k in new_keys for k in keys], dtype=bool)
    other_idx = np.flatnonzero(~any_new_mask)
    mine_idx = np.flatnonzero(mine_mask)

    by_owner_pts: dict[str, list[tuple[int, int, int]]] = {}
    if len(mine_idx) > 0 and len(other_idx) > 0:
        _, hit_j = measure_tri_tri_crossings(vf, fb[mine_idx], fb[other_idx])
        for hj in hit_j:
            gj = int(other_idx[int(hj)])
            cen = vb[fb[gj]].mean(axis=0)
            ow = owner_keys.get(keys[gj], "figure")
            by_owner_pts.setdefault(ow, []).append((int(round(cen[0])), int(round(-cen[1])), int(round(cen[2]))))

    by_owner = {
        k: {
            "count": len(v),
            "centroids_xhd": sorted(set(v))[:20],
        }
        for k, v in sorted(by_owner_pts.items())
    }
    total_hits = sum(v["count"] for v in by_owner.values())
    return {
        "ok": True,
        "mode": mode,
        "build_dir": str(d),
        "tag": str(tag),
        "gender": int(gender),
        "seq": int(seq),
        "frame": int(frame),
        "tagged_tris": int(len(mine_idx)),
        "total_hits": int(total_hits),
        "by_owner": by_owner,
    }


def _principal_frame(V: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Centroid, principal axes `U`, and axis std deviations `sqrt(w)` (`invlay.py:16-17`)."""
    V_a = np.asarray(V, dtype=np.float64).reshape(-1, 3)
    c = V_a.mean(axis=0)
    cov = np.cov((V_a - c).T) if len(V_a) >= 2 else np.eye(3, dtype=np.float64)
    w, U = np.linalg.eigh(cov)
    return c, U, np.sqrt(np.maximum(w, 1e-12))


def _load_donor_worn_and_inv_from_cache(donor_item_id: int) -> tuple[np.ndarray, np.ndarray] | None:
    """Optionally resolve donor worn & inventory vertex arrays from local rev-239 cache when present."""
    if paths.is_strict_isolation():
        return None
    tf = paths.get_teacher_fable_root()
    if tf is None:
        return None
    itemlib_dir = tf / "builds" / "research-items"
    if not (itemlib_dir / "itemlib.py").is_file():
        return None
    import sys as _sys
    inserted = False
    try:
        if str(itemlib_dir) not in _sys.path:
            _sys.path.insert(0, str(itemlib_dir))
            inserted = True
        import itemlib as _il  # type: ignore
        it = _il.items()[int(donor_item_id)]
        wear_ids = [int(i) for i in it["wear_models"][0] if int(i) != -1]
        if not wear_ids or int(it["model"]) == -1:
            return None
        W = np.vstack([np.asarray(_il.model(i)["V"], dtype=np.float64) for i in wear_ids])
        I = np.asarray(_il.model(int(it["model"]))["V"], dtype=np.float64)
        return W, I
    except Exception:
        return None
    finally:
        if inserted:
            try:
                _sys.path.remove(str(itemlib_dir))
            except ValueError:
                pass


def layout_donor_inventory_model(
    worn_bin: str | Path,
    donor_item_id: int | None,
    out_inv_bin: str | Path,
    *,
    donor_worn_bin: str | Path | np.ndarray | None = None,
    donor_inv_bin: str | Path | np.ndarray | None = None,
    slot_hint: str | None = None,
) -> dict[str, Any]:
    """Lay out a worn `.bin` as an inventory model via exact 24-rotation principal-axes fit (`armour-01/scripts/invlay.py`).

    Finds the proper similarity transform `(R, scale, offset)` (`det(R) > 0`, smallest `cKDTree` mean
    nearest-vertex distance across all 24 signed axis permutations) carrying donor worn `W` onto donor
    inventory `I`, applies it to `worn_bin`, strips worn `vertex_skins`/`face_skins`/`priorities`, and
    writes `out_inv_bin`.

    Pass `donor_worn_bin` + `donor_inv_bin` for 100% offline/strict-isolation execution, or pass
    `donor_item_id` (auto-reads rev-239 cache when available, gracefully falling back to the canonical
    OSRS slot inventory orientation otherwise).
    """
    import itertools
    from scipy.spatial import cKDTree

    wp = Path(worn_bin)
    if not wp.is_file():
        return {"ok": False, "error": f"Missing worn bin: {wp}"}
    m = osrs_codec.decode_model(wp.read_bytes())
    V_worn = np.asarray(m["vertices"], dtype=np.float64).reshape(-1, 3)
    if len(V_worn) == 0:
        return {"ok": False, "error": f"Empty worn model: {wp}"}

    def _as_verts(src: str | Path | np.ndarray | dict[str, Any]) -> np.ndarray:
        if isinstance(src, np.ndarray):
            return np.asarray(src, dtype=np.float64).reshape(-1, 3)
        if isinstance(src, dict):
            return np.asarray(src.get("vertices", src.get("V", [])), dtype=np.float64).reshape(-1, 3)
        dec = osrs_codec.decode_model(Path(src).read_bytes())
        return np.asarray(dec["vertices"], dtype=np.float64).reshape(-1, 3)

    W_donor: np.ndarray | None = None
    I_donor: np.ndarray | None = None
    mode = "principal_axes_similarity"

    if donor_worn_bin is not None and donor_inv_bin is not None:
        W_donor = _as_verts(donor_worn_bin)
        I_donor = _as_verts(donor_inv_bin)
    elif donor_item_id is not None:
        loaded = _load_donor_worn_and_inv_from_cache(int(donor_item_id))
        if loaded is not None:
            W_donor, I_donor = loaded

    if W_donor is not None and I_donor is not None and len(W_donor) >= 3 and len(I_donor) >= 3:
        cw, Uw, sw = _principal_frame(W_donor)
        ci, Ui, si = _principal_frame(I_donor)
        tree = cKDTree(I_donor)
        sc = float(np.mean(si / np.maximum(sw, 1e-6)))
        best_err: float | None = None
        best_R = np.eye(3, dtype=np.float64)
        for perm in itertools.permutations(range(3)):
            for sg in itertools.product((1.0, -1.0), repeat=3):
                R = (Ui[:, list(perm)] * np.array(sg, dtype=np.float64)) @ Uw.T
                if float(np.linalg.det(R)) < 0.0:
                    continue
                pred = (W_donor - cw) @ R.T * sc + ci
                err = float(tree.query(pred)[0].mean())
                if best_err is None or err < best_err:
                    best_err = err
                    best_R = R
        V_inv = np.rint((V_worn - cw) @ best_R.T * sc + ci).astype(np.int32)
        fit_err = float(best_err or 0.0)
        R_used = best_R
    else:
        # Canonical measured OSRS slot fallback (`METHOD-UI.md` Section 2.1):
        # helm stays upright centred at origin; body/legs rotate -90 deg about X and centre.
        mode = "canonical_slot_fallback"
        s_low = str(slot_hint or wp.stem).lower()
        cw = V_worn.mean(axis=0)
        sc = 1.0
        if "helm" in s_low or "hat" in s_low or "hood" in s_low:
            R_used = np.eye(3, dtype=np.float64)
        else:
            # -90 deg about X in cache coords
            R_used = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]], dtype=np.float64)
        V_inv = np.rint((V_worn - cw) @ R_used.T).astype(np.int32)
        fit_err = 0.0

    out_m = dict(m)
    out_m["vertices"] = V_inv
    out_m["vertex_skins"] = None
    out_m["face_skins"] = None
    out_m["priorities"] = None
    out_m["priority"] = 0
    out_p = Path(out_inv_bin)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_bytes(osrs_codec.encode_model(out_m))

    return {
        "ok": True,
        "mode": mode,
        "worn_bin": str(wp),
        "donor_item_id": int(donor_item_id) if donor_item_id is not None else None,
        "out_inv_bin": str(out_p),
        "fit_error_u": round(fit_err, 3),
        "scale": round(float(sc), 4),
        "rotation_matrix": [[round(float(x), 5) for x in row] for row in R_used.tolist()],
        "vertex_count": int(len(V_inv)),
        "face_count": int(len(m["faces"])),
        "bytes": int(out_p.stat().st_size),
    }


def make_neutral_steel_bin(
    src_bin: str | Path,
    out_bin: str | Path,
    hue: int = 40,
    sat: int = 1,
    l_min: int = 14,
    l_max: int = 58,
) -> dict[str, Any]:
    """Rank faces by original lightness and remap onto one neutral steel ramp (`armour-01/scripts/neutral.py`, `A15`).

    Removes hue and accent bias for unbiased form-only blind judging while keeping geometry, skins,
    priorities, and render types byte-for-byte intact.
    """
    sp = Path(src_bin)
    if not sp.is_file():
        return {"ok": False, "error": f"Missing source bin: {sp}"}
    m = osrs_codec.decode_model(sp.read_bytes())
    C_orig = np.asarray(m["colors"], dtype=np.int64).reshape(-1)
    if len(C_orig) == 0:
        return {"ok": False, "error": f"Empty colour array in {sp}"}

    L_orig = (C_orig & 127).astype(np.int64)
    order = np.sort(L_orig)
    denom = max(1, len(order) - 1)
    span = float(int(l_max) - int(l_min))
    C_new = np.empty_like(C_orig)
    for i, lv in enumerate(L_orig):
        rank = float(np.searchsorted(order, int(lv), side="left")) / float(denom)
        l_out = int(round(int(l_min) + span * rank))
        C_new[i] = pack(int(hue), int(sat), max(2, min(125, l_out)))

    out_m = dict(m)
    out_m["colors"] = C_new
    op = Path(out_bin)
    op.parent.mkdir(parents=True, exist_ok=True)
    op.write_bytes(osrs_codec.encode_model(out_m))

    return {
        "ok": True,
        "src_bin": str(sp),
        "out_bin": str(op),
        "faces": int(len(C_new)),
        "hue": int(hue),
        "sat": int(sat),
        "l_min": int(l_min),
        "l_max": int(l_max),
        "unique_colors": int(len(set(int(x) for x in C_new.tolist()))),
        "bytes": int(op.stat().st_size),
    }


# ---------------------------------------------------------------- Forge v8.1.0-frozen: Ossuary r17 Polish Primitives & Audit
_DEFAULT_OSSUARY_BONE_RAMP: tuple[tuple[int, int, int], ...] = (
    (9, 1, 50),
    (9, 1, 61),
    (9, 1, 72),
    (9, 1, 82),
    (9, 1, 92),
)
_DEFAULT_OSSUARY_GLOW_RAMP: tuple[tuple[int, int, int], ...] = (
    (22, 7, 40),
    (22, 7, 58),
    (21, 6, 78),
)


def _normalize_armour_ramp(
    ramp: Sequence[int] | Sequence[Sequence[int]] | int | None,
    default_ramp: Sequence[tuple[int, int, int]] = _DEFAULT_OSSUARY_BONE_RAMP,
) -> list[int]:
    if ramp is None:
        return [pack(*t) for t in default_ramp]
    if isinstance(ramp, (int, np.integer)):
        h, s, l = unpack(int(ramp))
        return [pack(h, s, int(np.clip(l + dl, 4, 124))) for dl in (-18, -9, 0, 10, 20)]
    if isinstance(ramp, (tuple, list)) and len(ramp) == 3 and all(isinstance(x, (int, np.integer)) for x in ramp):
        h, s, l = int(ramp[0]), int(ramp[1]), int(ramp[2])
        return [pack(h, s, int(np.clip(l + dl, 4, 124))) for dl in (-18, -9, 0, 10, 20)]
    out: list[int] = []
    for item in ramp:  # type: ignore[union-attr]
        if isinstance(item, (tuple, list, np.ndarray)) and len(item) == 3:
            out.append(pack(int(item[0]), int(item[1]), int(item[2])))
        else:
            out.append(int(item))
    return out or [pack(*t) for t in default_ramp]


def _ramp_pick(ramp_packed: Sequence[int], idx: int) -> int:
    return int(ramp_packed[max(0, min(len(ramp_packed) - 1, int(idx)))])


def _facing_ramp_colour(ramp_packed: Sequence[int], lo: int = 1) -> Callable[[np.ndarray, np.ndarray], int]:
    """Exact port of `ossuary.py:265-271` facing shader: up & front lightest, under & back darkest."""
    def _fn(cen: np.ndarray, n: np.ndarray) -> int:
        na = np.asarray(n, dtype=np.float64)
        na = na / max(float(np.linalg.norm(na)), 1e-9)
        v = 0.75 * float(na[2]) - 0.45 * float(na[1])
        step = 3 if v > 0.45 else (2 if v > 0.0 else (1 if v > -0.45 else 0))
        return _ramp_pick(ramp_packed, int(lo) + step)

    return _fn


def build_swept_tapered_horns(
    mesh: Mesh | None,
    root: Sequence[float] = (9.6, -16.5, 191.2),
    tip: Sequence[float] = (12.4, 23.0, 208.6),
    radii: Sequence[float] = (2.4, 3.0, 2.9, 2.4, 1.7, 0.05),
    ramp: Sequence[int] | Sequence[Sequence[int]] | int | None = None,
    n: int = 3,
    flat: float = 0.9,
    *,
    mirror: bool = False,
    part: str = "horn",
) -> dict[str, Any]:
    """Build swept razor-tapered brow horns tapering cleanly to a sharp `0.05 u` tip (exact port of `ossuary.py:345-348`).

    Leaves the brow corners (`root`) and curves smoothly outward, back, and upward along the skull to `tip`,
    terminating in a sharp welded apex (`radii[-1] < 0.2`) — NEVER blunt, stubby paddle-like crest prongs!
    Pass `mirror=False` (default) when feeding into `Design.add('helm', m, HEAD, mirror=True, tag='horn')`,
    or `mirror=True` to write both left and right horns directly into `mesh`.
    """
    m = mesh if mesh is not None else Mesh(part)
    prev_part = m.part
    m.part = str(part)
    start_f = len(m.F)

    r_arr = [float(x) for x in radii]
    if len(r_arr) < 2:
        raise ValueError("build_swept_tapered_horns requires at least 2 radii.")
    # Guarantee a razor-tapered tip point (never blunt paddle truncation)
    if r_arr[-1] >= 0.2:
        r_arr[-1] = 0.05

    p0 = np.asarray(root, dtype=np.float64).reshape(3)
    p1 = np.asarray(tip, dtype=np.float64).reshape(3)
    seg_len = max(float(np.linalg.norm(p1 - p0)), 1e-6)
    oss_len = float(np.linalg.norm(np.array([12.4, 23.0, 208.6]) - np.array([9.6, -16.5, 191.2])))
    scale = seg_len / max(oss_len, 1e-6)
    x_sgn = -1.0 if p0[0] < 0.0 else 1.0

    # Normalized Ossuary r17 horn bow offsets (exact match to ossuary.py:346 at defaults!)
    oss_t = np.array([0.0, 0.2, 0.4, 0.6, 0.8, 1.0], dtype=np.float64)
    oss_dx = np.array([0.0, 2.44, 3.28, 2.92, 1.76, 0.0], dtype=np.float64)
    oss_dy = np.array([0.0, -0.40, 1.20, 2.80, 1.90, 0.0], dtype=np.float64)
    oss_dz = np.array([0.0, -1.08, -0.96, -0.04, 0.28, 0.0], dtype=np.float64)

    ts = np.linspace(0.0, 1.0, len(r_arr))
    pts: list[tuple[float, float, float]] = []
    for t in ts:
        base = p0 + float(t) * (p1 - p0)
        off = np.array([
            x_sgn * float(np.interp(t, oss_t, oss_dx)) * scale,
            float(np.interp(t, oss_t, oss_dy)) * scale,
            float(np.interp(t, oss_t, oss_dz)) * scale,
        ], dtype=np.float64)
        q = base + off
        pts.append((float(q[0]), float(q[1]), float(q[2])))

    ramp_p = _normalize_armour_ramp(ramp, _DEFAULT_OSSUARY_BONE_RAMP)
    band_pattern = (4, 2, 3, 1, 3)
    cols = [_ramp_pick(ramp_p, band_pattern[i % len(band_pattern)]) for i in range(len(r_arr) - 1)]

    horn(m, pts, r_arr, cols[0], n=max(3, int(n)), cols=cols, flat=float(flat))
    if mirror:
        pts_m = [(-x, y, z) for x, y, z in pts]
        horn(m, pts_m, r_arr, cols[0], n=max(3, int(n)), cols=cols, flat=float(flat))

    m.part = prev_part
    return {
        "ok": True,
        "tris": int(len(m.F) - start_f),
        "n_sides": max(3, int(n)),
        "flat": float(flat),
        "tip": [round(float(x), 2) for x in pts[-1]],
        "tip_radius": round(float(r_arr[-1]), 4),
        "mirror": bool(mirror),
        "pts": [[round(v, 2) for v in pt] for pt in pts],
        "mesh": m,
    }


def build_layered_pauldron_ribs(
    mesh: Mesh | None,
    center: Sequence[float] = (30.0, 0.0, 151.0),
    shave_radii: Sequence[float] = (11.0, 13.5, 13.5),
    ramp: Sequence[int] | Sequence[Sequence[int]] | int | None = None,
    rib_specs: Sequence[tuple[float, float, tuple[float, float]]] | None = None,
    *,
    radii: Sequence[float] = (1.1, 1.5, 1.6, 1.6, 1.3, 0.05),
    n: int = 4,
    flat: float = 2.5,
    mirror: bool = False,
    part: str = "shrib",
) -> dict[str, Any]:
    """Wrap 2–3 broad curved shoulder ribs over a smooth-shaved pauldron ellipsoid rising to sharp outer tips (exact port of `ossuary.py:416-426`).

    Replaces scattered primitive cone studs on shoulders/pauldrons with sleek, layered curved ribs that hug
    the shaved pauldron dome and terminate in rising sharp outer points (`0.05 u`).
    """
    m = mesh if mesh is not None else Mesh(part)
    prev_part = m.part
    m.part = str(part)
    start_f = len(m.F)

    cx, cy, ch = (float(center[0]), float(center[1]), float(center[2]))
    rx, rd, rh = (float(shave_radii[0]), float(shave_radii[1]), float(shave_radii[2]))
    specs = list(
        rib_specs
        if rib_specs is not None
        else ((-7.0, -1.5, (6.5, 6.5)), (0.0, 0.0, (8.5, 9.5)), (7.0, 1.5, (6.5, 6.5)))
    )
    r_arr = [float(x) for x in radii]
    if len(r_arr) != 6:
        r_arr = [float(x) for x in np.interp(np.linspace(0, 1, 6), np.linspace(0, 1, max(2, len(r_arr))), r_arr)]
    if r_arr[-1] >= 0.2:
        r_arr[-1] = 0.05

    ramp_p = _normalize_armour_ramp(ramp, _DEFAULT_OSSUARY_BONE_RAMP)
    col_fn = _facing_ramp_colour(ramp_p, lo=1)
    x_sgn = -1.0 if cx < 0.0 else 1.0
    cx_abs = abs(cx)

    tips: list[list[float]] = []
    for d0, fan, top in specs:
        pts: list[tuple[float, float, float]] = []
        for t_deg in (-18.0, 4.0, 26.0, 48.0):
            a_ = math.radians(t_deg)
            s_d = math.sqrt(max(0.05, 1.0 - (float(d0) / max(rd + 2.5, 1e-6)) ** 2))
            px = x_sgn * (cx_abs + (rx + 2.4) * s_d * math.sin(a_))
            py = cy + float(d0) + float(fan) * (t_deg + 18.0) / 66.0
            pz = ch + (rh + 2.4) * s_d * math.cos(a_)
            pts.append((px, py, pz))
        last = np.array(pts[-1], dtype=np.float64)
        mid = last + np.array([x_sgn * 3.4, float(fan) * 0.2, 0.6], dtype=np.float64)
        tip_pt = last + np.array([x_sgn * float(top[0]), float(fan) * 0.4, float(top[1])], dtype=np.float64)
        full_pts = pts + [tuple(mid.tolist()), tuple(tip_pt.tolist())]
        horn(m, full_pts, r_arr, col_fn, n=max(3, int(n)), flat=float(flat))
        tips.append([round(float(x), 2) for x in tip_pt])
        if mirror:
            full_m = [(-x, y, z) for x, y, z in full_pts]
            horn(m, full_m, r_arr, col_fn, n=max(3, int(n)), flat=float(flat))

    m.part = prev_part
    return {
        "ok": True,
        "tris": int(len(m.F) - start_f),
        "rib_count": len(specs),
        "tips": tips,
        "mirror": bool(mirror),
        "mesh": m,
    }


def build_faceted_chest_medallion(
    mesh: Mesh | None,
    center_h: float = 148.1,
    outer_r: float = 3.6,
    inner_r: float = 2.3,
    bezel_ramp: Sequence[int] | Sequence[Sequence[int]] | int | None = None,
    gem_ramp: Sequence[int] | Sequence[Sequence[int]] | int | None = None,
    pos: float = -3.2,
    *,
    center_x: float = 0.0,
    depth: float = 1.6,
    part: str = "gem",
) -> dict[str, Any]:
    """Build ONE crisp hexagonal faceted bezel + 3-facet glowing gem centerpiece (exact port of `ossuary.py:392-398`).

    Framed by converging layered cuirass chevron plates (`gorget`, `pectoral`, `plackart`) — replaces flat,
    busy triangular chest badges with a sculpted 9-zone faceted focal medallion!
    """
    m = mesh if mesh is not None else Mesh(part)
    prev_part = m.part
    m.part = str(part)
    start_f = len(m.F)

    cx = float(center_x)
    ch = float(center_h)
    ro = max(0.8, float(outer_r))
    ri = max(0.4, min(ro * 0.88, float(inner_r)))

    # Exact Ossuary proportions: outer_r=3.6 -> half_h=5.1, shoulder_h=2.5; inner_r=2.3 -> half_h=3.5, shoulder_h=1.9
    oh = ro * (5.1 / 3.6)
    os_h = ro * (2.5 / 3.6)
    ih = ri * (3.5 / 2.3)
    is_h = ri * (1.9 / 2.3)
    apex_pt = (cx, ch + 0.3 * (ro / 3.6))

    hexo = [
        (cx, ch + oh),
        (cx + ro, ch + os_h),
        (cx + ro, ch - os_h),
        (cx, ch - oh),
        (cx - ro, ch - os_h),
        (cx - ro, ch + os_h),
    ]
    hexi = [
        (cx, ch + ih),
        (cx + ri, ch + is_h),
        (cx + ri, ch - is_h),
        (cx, ch - ih),
        (cx - ri, ch - is_h),
        (cx - ri, ch + is_h),
    ]

    bez_p = _normalize_armour_ramp(bezel_ramp, _DEFAULT_OSSUARY_BONE_RAMP)
    gem_p = _normalize_armour_ramp(gem_ramp, _DEFAULT_OSSUARY_GLOW_RAMP)
    b2, b3, b4 = _ramp_pick(bez_p, 2), _ramp_pick(bez_p, 3), _ramp_pick(bez_p, 4)
    g0, g1, g2 = _ramp_pick(gem_p, 0), _ramp_pick(gem_p, 1), _ramp_pick(gem_p, 2)

    zones: list[tuple[list[tuple[float, float]], int]] = [
        ([hexo[k], hexo[(k + 1) % 6], hexi[(k + 1) % 6], hexi[k]], b4 if k in (0, 5) else (b3 if k in (1, 4) else b2))
        for k in range(6)
    ]
    zones += [
        ([hexi[0], hexi[1], hexi[2], apex_pt], g2),
        ([hexi[0], apex_pt, hexi[4], hexi[5]], g1),
        ([apex_pt, hexi[2], hexi[3], hexi[4]], g0),
    ]
    relief(m, zones, float(depth), rim=b2, outline=hexo, pos=float(pos))
    m.part = prev_part
    return {
        "ok": True,
        "tris": int(len(m.F) - start_f),
        "facet_zones": len(zones),
        "center_x": round(cx, 2),
        "center_h": round(ch, 2),
        "outer_r": round(ro, 2),
        "inner_r": round(ri, 2),
        "pos": round(float(pos), 2),
        "mesh": m,
    }


def audit_armour_helm_taper_and_polish(
    helm_bin: str | Path | Piece | dict[str, Any],
    body_bin: str | Path | Piece | dict[str, Any],
    *,
    crown_h_min: float = 198.0,
    blunt_cap_area_min: float = 4.0,
    max_body_sawtooth_share: float = 0.18,
    max_tiny_stud_components: int = 7,
    tiny_stud_max_faces: int = 12,
    tiny_stud_max_span_u: float = 14.0,
) -> dict[str, Any]:
    """Audit Wave v9 / Ossuary r17 armour polish invariants on helm + body (Forge v8.1.0-frozen).

    Catches all 3 Wave v9 `armour_tweak` polish defects vs `armour-01 r17`:
      1. **Blunt truncated upper crown prongs/paddles on helm:** inspects upper crown faces above
         `h > 198 u` (and top 20% crown vertices) for wide flat horizontal/outward cap faces or
         coplanar cap clusters (`area >= 4.0 u^2`) with no sharp horn taper!
      2. **Clean colour continuity on chest/pauldron surfaces:** checks chest/pauldron band
         (`h in [125, 175]`) for jagged multi-family colour discontinuity (`<= 0.18`).
      3. **No scattered primitive tiny cone studs on body:** flags `>= 8` tiny disconnected
         sub-12-face spikes/studs (`max_span <= 14 u`) stuck onto pauldrons or wrist cuffs!
    """
    import collections

    def _load_armour_mesh(src: str | Path | Piece | dict[str, Any], label: str) -> tuple[np.ndarray, np.ndarray, np.ndarray] | dict[str, Any]:
        if isinstance(src, Piece):
            V_c, F_a, C_a = src.V, src.F, src.C
        elif isinstance(src, dict):
            V_c = np.asarray(src.get("vertices", src.get("V", [])), dtype=np.float64).reshape(-1, 3)
            F_a = np.asarray(src.get("faces", src.get("F", [])), dtype=np.int64).reshape(-1, 3)
            C_a = np.asarray(src.get("colors", src.get("C", [])), dtype=np.int64).reshape(-1)
        else:
            p = Path(src)
            if not p.is_file():
                return {"error": f"Missing {label} bin: {p}"}
            m = osrs_codec.decode_model(p.read_bytes())
            V_c = np.asarray(m["vertices"], dtype=np.float64).reshape(-1, 3)
            F_a = np.asarray(m["faces"], dtype=np.int64).reshape(-1, 3)
            C_a = np.asarray(m["colors"], dtype=np.int64).reshape(-1)
        if len(V_c) == 0 or len(F_a) == 0:
            return {"error": f"Empty {label} mesh."}
        # Convert cache (x, y_down, z) -> right-handed kit coords (x, d, h) (det = +1 preserves outward normals!)
        V_kit = from_cache(V_c)
        return V_kit, F_a.astype(np.int64), C_a.astype(np.int64)

    h_loaded = _load_armour_mesh(helm_bin, "helm")
    if isinstance(h_loaded, dict):
        return {"gate": "armour_helm_taper_and_polish", "ok": False, **h_loaded}
    b_loaded = _load_armour_mesh(body_bin, "body")
    if isinstance(b_loaded, dict):
        return {"gate": "armour_helm_taper_and_polish", "ok": False, **b_loaded}

    Vh, Fh, _ = h_loaded
    Vb, Fb, Cb = b_loaded

    # --- 1. Helm blunt truncated upper crown prong/paddle detector (h > 198 u; kit coords x, d, h) ---
    h_tri = Vh[Fh]
    h_cen = h_tri.mean(axis=1)
    h_raw_n = np.cross(h_tri[:, 1] - h_tri[:, 0], h_tri[:, 2] - h_tri[:, 0])
    h_area = 0.5 * np.linalg.norm(h_raw_n, axis=1)
    h_nn = h_raw_n / np.maximum(2.0 * h_area, 1e-9)[:, None]

    h_min_v = float(Vh[:, 2].min())
    h_max_v = float(Vh[:, 2].max())
    h_span_v = max(h_max_v - h_min_v, 1.0)
    top20_h = h_max_v - 0.20 * h_span_v
    crown_core = np.array([0.0, -6.0, 184.0], dtype=np.float64)

    # Identify candidate flat cap faces above h > crown_h_min (198 u)
    blunt_face_indices: list[int] = []
    for fi in range(len(Fh)):
        if float(h_cen[fi, 2]) <= float(crown_h_min):
            continue
        af = float(h_area[fi])
        if af < 0.5:
            continue
        pts_f = h_tri[fi]
        rad = h_cen[fi] - crown_core
        rad_hat = rad / max(float(np.linalg.norm(rad)), 1e-9)
        n_f = h_nn[fi]
        n_up = float(n_f[2])
        n_rad = float(n_f @ rad_hat)
        h_ptp = float(np.ptp(pts_f[:, 2]))
        rad_ptp = float(np.ptp((pts_f - crown_core[None, :]) @ rad_hat))
        is_flat_horiz_cap = (n_up >= 0.65) and (h_ptp <= 1.25)
        is_flat_outward_cap = (n_rad >= 0.72) and (rad_ptp <= 1.60) and (float(h_cen[fi, 2]) >= min(top20_h, float(crown_h_min) + 2.0))
        if is_flat_horiz_cap or is_flat_outward_cap:
            blunt_face_indices.append(fi)

    # Cluster edge-adjacent coplanar cap faces so a 2-triangle quad cap (2 x 2.5u^2 = 5.0u^2) is measured cleanly!
    blunt_clusters: list[dict[str, Any]] = []
    if blunt_face_indices:
        Vh_q = np.rint(Vh * 2.0).astype(np.int64)
        _, inv_hq = np.unique(Vh_q, axis=0, return_inverse=True)
        Fhw = inv_hq.reshape(-1)[Fh]
        bset = set(blunt_face_indices)
        b_ed: dict[tuple[int, int], list[int]] = collections.defaultdict(list)
        for fi in blunt_face_indices:
            f = Fhw[fi]
            for k in range(3):
                a_i, b_i = int(f[k]), int(f[(k + 1) % 3])
                if a_i != b_i:
                    b_ed[(a_i, b_i) if a_i < b_i else (b_i, a_i)].append(fi)
        b_adj: dict[int, set[int]] = {fi: set() for fi in blunt_face_indices}
        for fs in b_ed.values():
            for i_a in fs:
                for i_b in fs:
                    if i_a != i_b and float(h_nn[i_a] @ h_nn[i_b]) >= 0.90:
                        b_adj[i_a].add(i_b)
        seen_b: set[int] = set()
        for fi in blunt_face_indices:
            if fi in seen_b:
                continue
            comp_f: list[int] = []
            stack = [fi]
            seen_b.add(fi)
            while stack:
                cur = stack.pop()
                comp_f.append(cur)
                for nb in b_adj[cur]:
                    if nb not in seen_b:
                        seen_b.add(nb)
                        stack.append(nb)
            tot_a = float(h_area[comp_f].sum())
            if tot_a >= float(blunt_cap_area_min):
                c_pos = h_cen[comp_f].mean(axis=0)
                blunt_clusters.append({
                    "faces": len(comp_f),
                    "area_u2": round(tot_a, 2),
                    "center_xhd": [round(float(c_pos[0]), 1), round(float(c_pos[2]), 1), round(float(c_pos[1]), 1)],
                })

    max_blunt_cap_area = max((c["area_u2"] for c in blunt_clusters), default=0.0)

    # --- 2. Body chest/pauldron colour continuity ---
    b_tri = Vb[Fb]
    b_cen = b_tri.mean(axis=1)
    Vb_q = np.rint(Vb).astype(np.int64)
    _, inv_bq = np.unique(Vb_q, axis=0, return_inverse=True)
    Fbw = inv_bq.reshape(-1)[Fb]

    def _fam_key(col: int) -> str:
        h_, s_, l_ = unpack(int(col))
        if l_ <= 12 or s_ <= 1:
            return "neutral-dark" if l_ < 42 else "neutral-pale"
        return f"h{h_ // 4}"

    b_fams = [_fam_key(int(c)) for c in Cb]
    ed_b: dict[tuple[int, int], list[int]] = collections.defaultdict(list)
    for fi, f in enumerate(Fbw):
        for k in range(3):
            a_i, b_i = int(f[k]), int(f[(k + 1) % 3])
            if a_i != b_i:
                ed_b[(a_i, b_i) if a_i < b_i else (b_i, a_i)].append(fi)
    nbrs_b: list[list[int]] = [[] for _ in range(len(Fb))]
    for fs in ed_b.values():
        if len(fs) == 2:
            nbrs_b[fs[0]].append(fs[1])
            nbrs_b[fs[1]].append(fs[0])

    chest_pauldron_interior = 0
    chest_pauldron_sawtooth = 0
    for fi, nlist in enumerate(nbrs_b):
        fh_z = float(b_cen[fi, 2])
        if not (125.0 <= fh_z <= 175.0) or len(nlist) < 2:
            continue
        chest_pauldron_interior += 1
        f0 = b_fams[fi]
        if sum(1 for nb in nlist if b_fams[nb] != f0) >= 2:
            chest_pauldron_sawtooth += 1
    body_sawtooth_share = float(chest_pauldron_sawtooth) / max(chest_pauldron_interior, 1)

    # --- 3. Body scattered tiny cone studs (>= 8 tiny disconnected sub-12-face spikes/studs) ---
    n_vbw = int(Fbw.max()) + 1 if len(Fbw) else 0
    par = list(range(n_vbw))

    def _find(x: int) -> int:
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x

    for f in Fbw:
        ra, rb, rc = _find(int(f[0])), _find(int(f[1])), _find(int(f[2]))
        if ra != rb:
            par[ra] = rb
        ra2 = _find(int(f[0]))
        if ra2 != rc:
            par[ra2] = rc

    comp_faces: dict[int, list[int]] = collections.defaultdict(list)
    for fi, f in enumerate(Fbw):
        comp_faces[_find(int(f[0]))].append(fi)

    tiny_stud_components = 0
    for fs in comp_faces.values():
        nf_c = len(fs)
        if 3 <= nf_c <= int(tiny_stud_max_faces):
            vs_c = np.unique(Fb[fs])
            span_c = float(np.max(Vb[vs_c].max(axis=0) - Vb[vs_c].min(axis=0))) if len(vs_c) else 0.0
            if span_c <= float(tiny_stud_max_span_u):
                tiny_stud_components += 1

    checks = {
        "no_blunt_truncated_crown_prongs": len(blunt_clusters) == 0,
        "chest_pauldron_colour_continuity_ok": bool(body_sawtooth_share <= float(max_body_sawtooth_share)),
        "no_scattered_primitive_cone_studs": bool(tiny_stud_components <= int(max_tiny_stud_components)),
    }
    warnings: list[str] = []
    if not checks["no_blunt_truncated_crown_prongs"]:
        warnings.append(
            f"Blunt truncated upper crown prong/paddle cap(s) detected above h={crown_h_min:.0f}u "
            f"({len(blunt_clusters)} flat cap(s), max area={max_blunt_cap_area:.1f} u^2 >= {blunt_cap_area_min:.1f} u^2). "
            "Use build_swept_tapered_horns(..., radii=(..., 0.05)) tapering cleanly to razor-sharp <= 0.1 u tips!"
        )
    if not checks["chest_pauldron_colour_continuity_ok"]:
        warnings.append(
            f"Noisy chest/pauldron colour continuity: {100.0 * body_sawtooth_share:.1f}% sawtooth faces "
            f"({chest_pauldron_sawtooth}/{chest_pauldron_interior} > {100.0 * max_body_sawtooth_share:.0f}%). "
            "Use converging layered cuirass chevrons framing ONE build_faceted_chest_medallion()!"
        )
    if not checks["no_scattered_primitive_cone_studs"]:
        warnings.append(
            f"Scattered primitive cone studs detected on body: {tiny_stud_components} tiny disconnected "
            f"<= {tiny_stud_max_faces}-face components (limit <= {max_tiny_stud_components}). "
            "Replace stuck-on shoulder/cuff studs with build_layered_pauldron_ribs() over smooth-shaved full-plate donors!"
        )

    return {
        "gate": "armour_helm_taper_and_polish",
        "ok": all(checks.values()),
        "helm_metrics": {
            "h_max": round(h_max_v, 2),
            "top20_h_threshold": round(top20_h, 2),
            "blunt_crown_cap_count": len(blunt_clusters),
            "max_blunt_cap_area_u2": round(max_blunt_cap_area, 2),
            "blunt_caps": blunt_clusters[:8],
        },
        "body_metrics": {
            "total_components": len(comp_faces),
            "tiny_stud_component_count": int(tiny_stud_components),
            "chest_pauldron_interior_faces": int(chest_pauldron_interior),
            "chest_pauldron_sawtooth_faces": int(chest_pauldron_sawtooth),
            "chest_pauldron_sawtooth_share": round(body_sawtooth_share, 4),
        },
        "thresholds": {
            "crown_h_min": float(crown_h_min),
            "blunt_cap_area_min": float(blunt_cap_area_min),
            "max_body_sawtooth_share": float(max_body_sawtooth_share),
            "max_tiny_stud_components": int(max_tiny_stud_components),
        },
        "checks": checks,
        "warnings": warnings,
    }
