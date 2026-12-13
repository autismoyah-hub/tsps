"""Portable Fable Weapon Craft Toolkit (`asset_forge.fable_craft.weapon_kit`).

100% portable, cache-path-agnostic implementation of Fable's Goal v6 Strong `weapon-02` /
`weapon-03` craft toolkit (`w3lib.py`, `bk.py`, `tourney.py`, `silh.py`, `pierce_parts.py`,
`handsheet.py`):
  - `compute_placement_frame(...)` & `placement_from_bin(...)`: exact donor-frame placement
    for BOTH `kind="pole"` (staff/scythe/maul/sword) AND `kind="bow"` (with guaranteed
    non-mirrored Male -> Female eigenvector alignment!).
  - `copy_donor_skins(...)`: auto-copies modal `(vertex_skin, face_skin)` from the donor
    model (`(27, 15)` on bows vs `(50, 29)` on poles/staffs/scythes).
  - `export_weapon_forms(...)`: exports `master`, `male`, `female`, and `ground` `.bin`
    plus `.npz` part map and `-report.json` with positive-determinant winding and `priority=10`.
  - Blockout kit (`bk`) pure-NumPy primitives: `plate`, `inset`, `rod`, `spike`, `ball`,
    `box`, `torus`, `arc`.
  - `Tourney`: Swiss + explicit pairwise blind tournament manager creating swapped-order
    `j1/{A,B}.png` and `j2/{A,B}.png` match folders and computing unanimous/split tables.
  - `render_black_silhouette_sheet(...)`: pure near-black `(0, 0, 3)` game-size silhouette strip.
  - `report_pierce_parts(...)`: per-part triangle piercing breakdown over posed frames.
  - `compose_handsheet(...)`: exact Fable weapon review sheet composer (4 enlarged top tiles,
    5 game-size bottom tiles, plus 1x & 4x `36x32` icon on `#38332c` slot tile).

Master authoring frame: `z` along weapon from hand (`hand = 0`, head `+z`, butt `-z`),
`x` across (`+x` = blade/belly side), `y` thin.
"""
from __future__ import annotations

import json
import math
import os
import random
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from PIL import Image

from .. import osrs_codec, osrs_renderer, paths
from ..a22_rig_builder import measure_tri_tri_crossings
from .mesh_kit import Mesh, earclip, pack, unpack

HAND_BIND_POS = np.array([-32.0, -96.0, 0.0], dtype=np.float64)  # bind-pose right hand (OSRS X, Y-down, Z)
HANDSHEET_BG = (22, 26, 30)
ICON_SLOT_BG = (56, 51, 44)  # #38332c OSRS bank/inventory slot colour

REAL_WEAPON_SPECS: dict[str, dict[str, Any]] = {
    "scythe":      {"item": 22325, "name": "Scythe of Vitur",       "kind": "pole", "stance": "diagonal_polearm", "seqs": (8057, 819, 824, 8056), "af": 11},
    "sangscythe":  {"item": 25739, "name": "Sanguine scythe",       "kind": "pole", "stance": "diagonal_polearm", "seqs": (8057, 819, 824, 8056), "af": 11},
    "shadow":      {"item": 27275, "name": "Tumeken's shadow",      "kind": "pole", "stance": "upright_staff",    "seqs": (9494, 1703, 1707, 9493), "af": 8},
    "sangstaff":   {"item": 22323, "name": "Sanguinesti staff",     "kind": "pole", "stance": "upright_staff",    "seqs": (813, 1205, 1210, 1167), "af": 6},
    "nmstaff":     {"item": 24422, "name": "Nightmare staff",       "kind": "pole", "stance": "upright_staff",    "seqs": (813, 1205, 1210, 1167), "af": 6},
    "eldermaul":   {"item": 21003, "name": "Elder maul",            "kind": "pole", "stance": "two_hand_heavy",   "seqs": (7518, 7520, 7519, 7516), "af": 9},
    "fang":        {"item": 26219, "name": "Osmumten's fang",       "kind": "pole", "stance": "one_hand",         "seqs": (809, 819, 824, 9471), "af": 6},
    "tbow":        {"item": 20997, "name": "Twisted bow",           "kind": "bow",  "stance": "bow",              "seqs": (808, 819, 824, 426), "af": 4},
    "lance":       {"item": 22978, "name": "Dragon hunter lance",   "kind": "pole", "stance": "diagonal_polearm", "seqs": (813, 1205, 2563, 8288), "af": 9},
    "zcb":         {"item": 26374, "name": "Zaryte crossbow",       "kind": "pole", "stance": "one_hand",         "seqs": (4591, 4226, 4228, 9168), "af": 8},
    "soulreaper":  {"item": 28338, "name": "Soulreaper axe",        "kind": "pole", "stance": "two_hand_heavy",   "seqs": (10169, 10170, 11170, 10172), "af": 5},
    "halberd":     {"item": 29796, "name": "Noxious halberd",       "kind": "pole", "stance": "diagonal_polearm", "seqs": (813, 1205, 1210, 440), "af": 6},
    "godsword":    {"item": 11804, "name": "Bandos godsword",       "kind": "pole", "stance": "two_hand_heavy",   "seqs": (7053, 7052, 7043, 7045), "af": 9},
    "bowfa":       {"item": 25865, "name": "Bow of Faerdhinen",     "kind": "bow",  "stance": "bow",              "seqs": (808, 819, 824, 426), "af": 4},
    "venator":     {"item": 27610, "name": "Venator bow",           "kind": "bow",  "stance": "bow",              "seqs": (808, 819, 824, 9858), "af": 4},
    "kodai":       {"item": 21006, "name": "Kodai wand",            "kind": "pole", "stance": "upright_staff",    "seqs": (808, 819, 824, 1979), "af": 4},
    "ayak":        {"item": 31113, "name": "Eye of Ayak",           "kind": "pole", "stance": "upright_staff",    "seqs": (808, 819, 824, 1167), "af": 6},
    "scorching":   {"item": 29591, "name": "Scorching bow",         "kind": "bow",  "stance": "bow",              "seqs": (808, 819, 824, 426), "af": 4},
    "twinflame":   {"item": 30634, "name": "Twinflame staff",       "kind": "pole", "stance": "upright_staff",    "seqs": (813, 1205, 1210, 1167), "af": 6},
    "granitemaul": {"item": 24227, "name": "Granite maul (or)",     "kind": "pole", "stance": "two_hand_heavy",   "seqs": (1662, 1663, 1664, 1665), "af": 5},
}

# Canonical stand-pose donor guidance (Forge v7.5-frozen):
# Circular/halo/lantern/reliquary staff heads MUST use an upright staff donor (`shadow` 27275 / `nmstaff` 24422 / `kodai` 21006)
# so the head floats cleanly ABOVE the player's head/shoulder in BOTH male & female stand poses with zero face crowding!
# Reserve diagonal polearm donors (`scythe` 22325) for sweeping curved blades/halberds that clear behind the shoulder.
CANONICAL_WEAPON_STANCE_DONORS: dict[str, dict[str, Any]] = {
    "upright_staff": {
        "recommended_keys": ["shadow", "nmstaff", "kodai", "sangstaff", "twinflame"],
        "item_ids": [27275, 24422, 21006, 22323, 30634],
        "rule": "Use for staves, halos, reliquaries, lanterns, and circular/ornate heads so the head floats cleanly above shoulder/head level in BOTH male and female stand poses with zero face crowding.",
    },
    "diagonal_polearm": {
        "recommended_keys": ["scythe", "sangscythe", "halberd", "lance"],
        "item_ids": [22325, 25739, 29796, 22978],
        "rule": "Reserve for sweeping scythes, halberds, and asymmetric curved polearms whose blade clears cleanly past the back/shoulder — do NOT mount circular staff heads on Scythe 22325 diagonal stance where they crowd the female face/shoulder.",
    },
}


# ---------------------------------------------------------------- Placement & Donor Skin Auto-Copy (`w3lib.py`)
def _placement_pole(V: np.ndarray, *, female: bool = False) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """`(O, a, b, c)` for poles/staffs/scythes/swords: `a` along toward head, `b` across toward blade side, `c = a x b`."""
    Vf = np.asarray(V, dtype=np.float64).reshape(-1, 3)
    cen = Vf.mean(axis=0)
    _, vec = np.linalg.eigh(np.cov((Vf - cen).T))
    a, b = vec[:, 2].copy(), vec[:, 1].copy()
    p = (Vf - cen) @ np.column_stack([a, b])
    L0, L1 = float(p[:, 0].min()), float(p[:, 0].max())
    lo = p[p[:, 0] < L0 + 0.3 * (L1 - L0)]
    hi = p[p[:, 0] > L1 - 0.3 * (L1 - L0)]
    if len(lo) and len(hi) and float(np.ptp(lo[:, 1])) > float(np.ptp(hi[:, 1])):
        a = -a
        p[:, 0] = -p[:, 0]
    L0, L1 = float(p[:, 0].min()), float(p[:, 0].max())
    head = p[p[:, 0] > L1 - 0.3 * (L1 - L0)]
    shaft_pts = p[p[:, 0] < L0 + 0.5 * (L1 - L0), 1]
    shaft_off = float(np.median(shaft_pts)) if len(shaft_pts) else 0.0
    if len(head) and abs(float(head[:, 1].max()) - shaft_off) < abs(float(head[:, 1].min()) - shaft_off):
        b = -b
        shaft_off = -shaft_off
    c = np.cross(a, b)
    c = c / max(float(np.linalg.norm(c)), 1e-9)
    q = (Vf - cen) @ c
    proj_a = (Vf - cen) @ a
    thin_pts = q[proj_a < float(np.median(proj_a))]
    thin_off = float(np.median(thin_pts)) if len(thin_pts) else 0.0
    base = cen + b * shaft_off + c * thin_off
    hand = HAND_BIND_POS + (np.array([3.0, 5.0, 0.0]) if female else np.zeros(3))
    O = base + a * float((hand - base) @ a)
    return O, a, b, c


def _placement_bow(V: np.ndarray, *, female: bool = False) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """`(O, a, b, c)` for bows (`kind='bow'`): `a` = string axis, `b` = from string toward grip/belly (+x), `c = a x b`."""
    Vf = np.asarray(V, dtype=np.float64).reshape(-1, 3)
    cen = Vf.mean(axis=0)
    _, vec = np.linalg.eigh(np.cov((Vf - cen).T))
    a = vec[:, 2].copy()
    if a[2] > 0:
        a = -a  # toward character front (-Z)
    t = (Vf - cen) @ a
    L0 = max(float(np.ptp(t)), 1e-6)
    t_mid = 0.5 * (float(t.min()) + float(t.max()))
    mid_pts = Vf[np.abs(t - t_mid) < 0.10 * L0]
    tip_pts = Vf[np.abs(t - t_mid) > 0.42 * L0]
    mid = mid_pts.mean(axis=0) if len(mid_pts) else cen
    tips = tip_pts.mean(axis=0) if len(tip_pts) else (cen + vec[:, 1])
    b = mid - tips
    b = b - a * float(b @ a)
    bn = float(np.linalg.norm(b))
    b = (b / bn) if bn > 1e-6 else vec[:, 1].copy()
    c = np.cross(a, b)
    c = c / max(float(np.linalg.norm(c)), 1e-9)
    hand = HAND_BIND_POS + (np.array([3.0, 5.0, 0.0]) if female else np.zeros(3))
    th = float((hand - cen) @ a)
    near = Vf[np.abs(t - th) < 0.08 * L0]
    b_off = float(((near - cen) @ b).mean()) if len(near) else 0.0
    c_off = float(np.median((Vf - cen) @ c))
    O = cen + a * th + b * b_off + c * c_off
    return O, a, b, c


def compute_placement_frame(
    donor_V: np.ndarray,
    *,
    kind: str = "pole",
    female: bool = False,
    male_ref_frame: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray] | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Compute `(O, a, b, c)` placement frame from donor vertices, aligning female signs to `male_ref_frame`
    so PCA eigenvectors NEVER mirror female worn weapons."""
    fn = _placement_bow if str(kind).lower() == "bow" else _placement_pole
    O, a, b, c = fn(donor_V, female=female)
    if female and male_ref_frame is not None:
        _, a0, b0, _ = male_ref_frame
        if float(a @ a0) < 0.0:
            a = -a
        if float(b @ b0) < 0.0:
            b = -b
        c = np.cross(a, b)
        c = c / max(float(np.linalg.norm(c)), 1e-9)
    return O, a, b, c


def placement_from_bin(
    male_donor_bin: str | Path,
    female_donor_bin: str | Path | None = None,
    *,
    kind: str = "pole",
) -> dict[str, tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]]:
    """Compute aligned `(O, a, b, c)` placement frames for both male and female worn donor `.bin` files."""
    mm = osrs_codec.decode_model(Path(male_donor_bin).read_bytes())
    male_f = compute_placement_frame(np.asarray(mm["vertices"], dtype=np.float64), kind=kind, female=False)
    if female_donor_bin and Path(female_donor_bin).is_file():
        fm = osrs_codec.decode_model(Path(female_donor_bin).read_bytes())
        fem_f = compute_placement_frame(
            np.asarray(fm["vertices"], dtype=np.float64), kind=kind, female=True, male_ref_frame=male_f
        )
    else:
        O0, a0, b0, c0 = male_f
        # Modal female weapon shift: (+4, +5 in y_down, +1)
        fem_f = (O0 + np.array([4.0, 5.0, 1.0], dtype=np.float64), a0.copy(), b0.copy(), c0.copy())
    return {"male": male_f, "female": fem_f}


def copy_donor_skins(
    donor_source: str | Path | dict[str, Any] | None = None,
    *,
    kind: str = "pole",
) -> tuple[int, int]:
    """Auto-copy modal `(vertex_skin, face_skin)` from a donor model (`(27, 15)` for bows vs `(50, 29)` for poles)."""
    default_pair = (27, 15) if str(kind).lower() == "bow" else (50, 29)
    if donor_source is None:
        return default_pair
    if isinstance(donor_source, dict):
        m = donor_source
    else:
        p = Path(donor_source)
        if not p.is_file():
            return default_pair
        m = osrs_codec.decode_model(p.read_bytes())
    vs = m.get("vertex_skins")
    fs = m.get("face_skins")
    vsk = int(Counter(vs).most_common(1)[0][0]) if vs else default_pair[0]
    fsk = int(Counter(fs).most_common(1)[0][0]) if fs else default_pair[1]
    return vsk, fsk


def to_worn(
    Vm: np.ndarray,
    frame: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray],
    *,
    female: bool = False,
    roll_deg: float = 0.0,
    shift: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> np.ndarray:
    """Transform master-frame weapon vertices `(x, y, z)` into OSRS worn cache coordinates."""
    O, a, b, c = frame
    arr = np.asarray(Vm, dtype=np.float64).reshape(-1, 3) + np.asarray(shift, dtype=np.float64)
    x, y = arr[:, 0].copy(), arr[:, 1].copy()
    if roll_deg:
        r = math.radians(float(roll_deg))
        x, y = x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r)
    s = 0.975 if female else 1.0
    return O + s * (np.outer(arr[:, 2], a) + np.outer(x, b) + np.outer(y, c))


def to_ground(
    Vm: np.ndarray,
    *,
    scale: float = 0.62,
    ground_shaft: tuple[float, float] | None = None,
    hover_y_u: float = -3.0,
) -> np.ndarray:
    """Transform master-frame weapon vertices into diagonal ground/inventory model hovering safely above floor (`y <= -3u`)."""
    arr = np.array(Vm, dtype=np.float64).reshape(-1, 3)
    if ground_shaft is not None:
        zk, factor = float(ground_shaft[0]), float(ground_shaft[1])
        low = arr[:, 2] < zk
        arr[low, 2] = zk - (zk - arr[low, 2]) * factor
    a = math.radians(45.0)
    u, h, d = arr[:, 0], arr[:, 2], arr[:, 1]
    gx = u * math.cos(a) - h * math.sin(a)
    gz = u * math.sin(a) + h * math.cos(a)
    gx -= 0.5 * (float(gx.min()) + float(gx.max()))
    gz -= 0.5 * (float(gz.min()) + float(gz.max()))
    Y = (d - float(d.max())) * float(scale) + float(hover_y_u)
    return np.column_stack([gx * float(scale), Y, gz * float(scale)])


def _clean_mesh_quantized(Vf: np.ndarray, F: np.ndarray, C: np.ndarray, FL: np.ndarray | None) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, dict[str, int]]:
    Vq = np.rint(np.asarray(Vf, dtype=np.float64)).astype(np.int32)
    Fa = np.asarray(F, dtype=np.int32)
    Ca = np.asarray(C, dtype=np.int64)
    FLa = np.zeros(len(Fa), dtype=np.int32) if FL is None else np.asarray(FL, dtype=np.int32)
    tri = Vq[Fa].astype(np.float64)
    area = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    ok = area > 1e-6
    Fq, Cq, FLq = Fa[ok], Ca[ok], FLa[ok]
    if len(Fq) > 0:
        used = np.unique(Fq)
        rm = -np.ones(len(Vq), dtype=np.int32)
        rm[used] = np.arange(len(used), dtype=np.int32)
        Vq = Vq[used]
        Fq = rm[Fq]
    e = np.sort(np.concatenate([Fq[:, [0, 1]], Fq[:, [1, 2]], Fq[:, [2, 0]]], axis=0), axis=1) if len(Fq) else np.zeros((0, 2), dtype=np.int32)
    _, cnt = np.unique(e, axis=0, return_counts=True) if len(e) else (None, np.array([], dtype=np.int64))
    return Vq, Fq, Cq, FLq, {
        "verts": int(len(Vq)),
        "tris": int(len(Fq)),
        "dropped_degenerate": int((~ok).sum()),
        "open_edges": int((cnt == 1).sum()),
        "nonmanifold_edges": int((cnt > 2).sum()),
    }


def export_weapon_forms(
    outdir: str | Path,
    tag: str,
    mesh_or_arrays: Mesh | tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray | None, list[str] | None],
    *,
    donor_male_bin: str | Path | None = None,
    donor_female_bin: str | Path | None = None,
    frames: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]] | None = None,
    kind: str = "pole",
    roll_deg: float = 0.0,
    shift: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ground_scale: float = 0.62,
    ground_shaft: tuple[float, float] | None = None,
    priority: int = 10,
    ground_colors: Sequence[int] | None = None,
) -> dict[str, Any]:
    """Export `master`, `male`, `female`, and `ground` rev-239 `.bin` files + `.npz` part table + `-report.json`."""
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    if isinstance(mesh_or_arrays, Mesh):
        Vm, F, C, FL, PART = mesh_or_arrays.arrays()
    else:
        Vm, F, C, FL, PART = mesh_or_arrays
        Vm = np.asarray(Vm, dtype=np.float64)
        F = np.asarray(F, dtype=np.int32)
        C = np.asarray(C, dtype=np.int64)
        FL = np.zeros(len(F), dtype=np.int32) if FL is None else np.asarray(FL, dtype=np.int32)
        PART = list(PART) if PART is not None else ["weapon"] * len(F)

    if frames is not None:
        fr = frames
    elif donor_male_bin is not None and Path(donor_male_bin).is_file():
        fr = placement_from_bin(donor_male_bin, donor_female_bin, kind=kind)
    else:
        # Standalone canonical right-hand placement when no donor bin is passed
        a = np.array([0.0, -1.0, 0.0], dtype=np.float64)
        b = np.array([1.0, 0.0, 0.0], dtype=np.float64)
        c = np.cross(a, b)
        fr = {
            "male": (HAND_BIND_POS.copy(), a, b, c),
            "female": (HAND_BIND_POS + np.array([4.0, 5.0, 1.0]), a, b, c),
        }

    vsk, fsk = copy_donor_skins(donor_male_bin, kind=kind)
    forms = {
        "master": (np.column_stack([Vm[:, 0], -Vm[:, 2], Vm[:, 1]]), False),
        "male": (to_worn(Vm, fr["male"], female=False, roll_deg=roll_deg, shift=shift), True),
        "female": (to_worn(Vm, fr["female"], female=True, roll_deg=roll_deg, shift=shift), True),
        "ground": (to_ground(Vm, scale=ground_scale, ground_shaft=ground_shaft), False),
    }

    E = np.vstack([np.zeros(3), np.eye(3)])
    rep: dict[str, Any] = {"tag": tag, "kind": kind, "vertex_skin": vsk, "face_skin": fsk, "forms": {}}
    for name, (Vf, is_worn) in forms.items():
        paint = C
        if name == "ground" and ground_colors is not None:
            paint = np.asarray(ground_colors, dtype=np.int64)
            if paint.shape != C.shape or np.any((paint < 0) | (paint > 65535)):
                raise ValueError("Expected one packed colour per ground face")
        Vq, Fq, Cq, FLq, st = _clean_mesh_quantized(Vf, F, paint, FL)
        if name == "master":
            T = np.column_stack([E[:, 0], -E[:, 2], E[:, 1]])
        elif name == "ground":
            aa = math.radians(45.0)
            T = np.column_stack([
                E[:, 0] * math.cos(aa) - E[:, 2] * math.sin(aa),
                E[:, 1],
                E[:, 0] * math.sin(aa) + E[:, 2] * math.cos(aa),
            ])
        else:
            T = to_worn(E, fr[name], female=(name == "female"), roll_deg=roll_deg)
        if np.linalg.det((T[1:] - T[0]).T) < 0.0 and len(Fq) > 0:
            Fq = Fq[:, ::-1]

        payload: dict[str, Any] = {
            "vertices": [(int(v[0]), int(v[1]), int(v[2])) for v in Vq],
            "faces": [(int(f[0]), int(f[1]), int(f[2])) for f in Fq],
            "colors": [int(x) for x in Cq],
            "priorities": [int(priority)] * len(Fq),
            "render_types": [int(x) for x in FLq],
        }
        if is_worn:
            payload["vertex_skins"] = [int(vsk)] * len(Vq)
            payload["face_skins"] = [int(fsk)] * len(Fq)
        p = out / f"{tag}-{name}.bin"
        raw = osrs_codec.encode_model(payload)
        p.write_bytes(raw)
        rep["forms"][name] = {
            "path": str(p),
            "bytes": len(raw),
            "colours": len(set(int(x) for x in Cq)),
            "flat": int((FLq == 1).sum()),
            "bbox": [int(x) for x in (Vq.max(axis=0) - Vq.min(axis=0))] if len(Vq) else [0, 0, 0],
            "y_min": int(Vq[:, 1].min()) if len(Vq) else 0,
            "y_max": int(Vq[:, 1].max()) if len(Vq) else 0,
            **st,
        }

    np.savez(out / f"{tag}.npz", V=Vm, F=F, PART=np.array([str(x) for x in PART]))
    (out / f"{tag}-report.json").write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    return rep


# ---------------------------------------------------------------- Blockout kit (`bk.py` portable port)
def _signed_area(P: Sequence[tuple[float, float]]) -> float:
    n = len(P)
    return 0.5 * sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n))


def bk_plate(
    m: Mesh,
    outline: Sequence[tuple[float, float]],
    t: float,
    col: int,
    y0: float = 0.0,
    edge: int | None = None,
    back: int | None = None,
    ridge: Sequence[tuple[float, float]] | None = None,
    ridge_t: float | None = None,
) -> None:
    """Extruded closed plate in the master x-z plane (optional knife-edge beveled `ridge`)."""
    P = [(float(x), float(z)) for x, z in outline]
    R_in = [(float(x), float(z)) for x, z in ridge] if ridge is not None else None
    if _signed_area(P) < 0:
        P = P[::-1]
        if R_in is not None:
            R_in = R_in[::-1]
    n = len(P)
    edge_c = col if edge is None else edge
    back_c = col if back is None else back
    if R_in is None:
        f = m.vs([(x, y0 - t / 2.0, z) for x, z in P])
        b = m.vs([(x, y0 + t / 2.0, z) for x, z in P])
        for a, bb, c in earclip(np.array(P, dtype=np.float64)):
            m.tri(f[a], f[bb], f[c], col, (0.0, -1.0, 0.0))
            m.tri(b[a], b[bb], b[c], back_c, (0.0, 1.0, 0.0))
        for k in range(n):
            kn = (k + 1) % n
            ex, ez = P[kn][0] - P[k][0], P[kn][1] - P[k][1]
            m.quad(f[k], f[kn], b[kn], b[k], edge_c, (ez, 0.0, -ex))
    else:
        rt = float(t if ridge_t is None else ridge_t)
        o = m.vs([(x, y0, z) for x, z in P])
        f = m.vs([(x, y0 - rt / 2.0, z) for x, z in R_in])
        b = m.vs([(x, y0 + rt / 2.0, z) for x, z in R_in])
        for a, bb, c in earclip(np.array(R_in, dtype=np.float64)):
            m.tri(f[a], f[bb], f[c], col, (0.0, -1.0, 0.0))
            m.tri(b[a], b[bb], b[c], col, (0.0, 1.0, 0.0))
        for k in range(n):
            kn = (k + 1) % n
            m.quad(o[k], o[kn], f[kn], f[k], edge_c, (0.0, -1.0, 0.0))
            m.quad(o[k], o[kn], b[kn], b[k], edge_c, (0.0, 1.0, 0.0))


def bk_inset(P: Sequence[tuple[float, float]], d: float) -> list[tuple[float, float]]:
    arr = np.array(P, dtype=np.float64)
    n = len(arr)
    s = 1.0 if _signed_area(P) > 0 else -1.0
    out = []
    for i in range(n):
        a, b, c = arr[i - 1], arr[i], arr[(i + 1) % n]
        e1 = b - a
        e2 = c - b
        n1 = np.array([-e1[1], e1[0]]) / (float(np.linalg.norm(e1)) + 1e-9)
        n2 = np.array([-e2[1], e2[0]]) / (float(np.linalg.norm(e2)) + 1e-9)
        nn = n1 + n2
        nn = nn / (float(np.linalg.norm(nn)) + 1e-9)
        p_new = b + s * nn * float(d)
        out.append((float(p_new[0]), float(p_new[1])))
    return out


def bk_rod(
    m: Mesh,
    pts: Sequence[Sequence[float]],
    r: float | Sequence[float],
    col: int,
    n: int = 5,
    caps: bool = True,
    cols: Sequence[int] | None = None,
    flat_y: float = 1.0,
) -> None:
    P = [np.array(p, dtype=np.float64) for p in pts]
    rs = [float(r)] * len(P) if np.isscalar(r) else [float(x) for x in r]
    rings = []
    for i, p in enumerate(P):
        d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
        d = d / max(float(np.linalg.norm(d)), 1e-9)
        u = np.cross(d, (0.0, 1.0, 0.0))
        if np.linalg.norm(u) < 1e-6:
            u = np.array([1.0, 0.0, 0.0])
        u = u / float(np.linalg.norm(u))
        v = np.cross(d, u)
        rings.append(
            m.vs([
                p + rs[i] * (math.cos(2.0 * math.pi * k / n + 0.4) * u + float(flat_y) * math.sin(2.0 * math.pi * k / n + 0.4) * v)
                for k in range(n)
            ])
        )
    for i in range(len(P) - 1):
        c = col if cols is None else cols[min(i, len(cols) - 1)]
        m.loft([rings[i], rings[i + 1]], c, ("axis", tuple(P[i]), tuple(P[i + 1] - P[i])))
    if caps:
        for ring, p, q in ((rings[0], P[0], P[1]), (rings[-1], P[-1], P[-2])):
            c = col if cols is None else (cols[0] if ring is rings[0] else cols[-1])
            for k in range(1, n - 1):
                m.tri(ring[0], ring[k], ring[k + 1], c, tuple(p - q))


def bk_spike(m: Mesh, base: Sequence[float], tip: Sequence[float], r: float, col: int, n: int = 4, flat_y: float = 1.0) -> None:
    bk_rod(m, [base, tip], [r, 0.01], col, n=n, flat_y=flat_y)


def bk_ball(m: Mesh, c: Sequence[float], r: float, col: int, n: int = 6, ry: float | None = None) -> None:
    ca = np.array(c, dtype=np.float64)
    ry_v = float(r if ry is None else ry)
    top = m.v(ca + (0.0, 0.0, float(r)))
    bot = m.v(ca - (0.0, 0.0, float(r)))
    rings = []
    for lat in (0.5, -0.5):
        z = float(r) * math.sin(lat)
        rr = float(r) * math.cos(lat)
        rings.append(
            m.vs([ca + (rr * math.cos(2.0 * math.pi * k / n), (ry_v / max(float(r), 1e-6)) * rr * math.sin(2.0 * math.pi * k / n), z) for k in range(n)])
        )
    m.loft([[top], rings[0], rings[1], [bot]], col, ("from", tuple(ca)))


def bk_box(m: Mesh, lo: Sequence[float], hi: Sequence[float], col: int) -> None:
    lo_a = np.array(lo, dtype=np.float64)
    hi_a = np.array(hi, dtype=np.float64)
    c = 0.5 * (lo_a + hi_a)
    v = [m.v((x, y, z)) for x in (lo_a[0], hi_a[0]) for y in (lo_a[1], hi_a[1]) for z in (lo_a[2], hi_a[2])]
    for q in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)):
        m.quad(v[q[0]], v[q[1]], v[q[2]], v[q[3]], col, ("from", tuple(c)))


def bk_torus(
    m: Mesh,
    c: Sequence[float],
    R: float,
    r: float,
    col: int,
    n: int = 10,
    a0: float = 0.0,
    a1: float = 2.0 * math.pi,
    sect: int = 4,
    ry: float | None = None,
    cols: Sequence[int] | None = None,
) -> None:
    ca = np.array(c, dtype=np.float64)
    ry_v = float(r if ry is None else ry)
    full = abs((a1 - a0) - 2.0 * math.pi) < 1e-6
    steps = n if full else n + 1
    rings = []
    for i in range(steps):
        a = a0 + (a1 - a0) * i / n
        d = np.array([math.cos(a), 0.0, math.sin(a)])
        rings.append(
            m.vs([ca + d * (float(R) + float(r) * math.cos(2.0 * math.pi * k / sect)) + np.array([0.0, ry_v * math.sin(2.0 * math.pi * k / sect), 0.0]) for k in range(sect)])
        )
    for i in range(n):
        j = (i + 1) % steps
        a = a0 + (a1 - a0) * (i + 0.5) / n
        mid = ca + float(R) * np.array([math.cos(a), 0.0, math.sin(a)])
        m.loft([rings[i], rings[j]], col if cols is None else cols[i % len(cols)], ("from", tuple(mid)))
    if not full:
        for ring, a_end, a_out in ((rings[0], a0, a0 - 0.2), (rings[-1], a1, a1 + 0.2)):
            out_v = np.array([math.cos(a_out) - math.cos(a_end), 0.0, math.sin(a_out) - math.sin(a_end)])
            for k in range(1, sect - 1):
                m.tri(ring[0], ring[k], ring[k + 1], col if cols is None else cols[0], tuple(out_v))


def bk_arc(cx: float, cz: float, r: float, a0: float, a1: float, n: int) -> list[tuple[float, float]]:
    return [
        (float(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / max(n - 1, 1)))), float(cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / max(n - 1, 1)))))
        for i in range(n)
    ]


# Short aliases matching bk.py
plate, inset, rod, spike, ball, box, torus, arc = bk_plate, bk_inset, bk_rod, bk_spike, bk_ball, bk_box, bk_torus, bk_arc


# ---------------------------------------------------------------- Swiss / Explicit Blind Tournament (`tourney.py`)
class Tourney:
    """Swiss & explicit pairwise forced-choice tournament with swapped-order blind judging (`j1`/`j2`)."""

    def __init__(self, root_dir: str | Path, name: str) -> None:
        self.root = Path(root_dir)
        self.root.mkdir(parents=True, exist_ok=True)
        self.name = name
        self.state_path = self.root / f"{name}.json"

    def load(self) -> dict[str, Any]:
        if not self.state_path.is_file():
            raise FileNotFoundError(f"Tournament state not found: {self.state_path}")
        return json.loads(self.state_path.read_text(encoding="utf-8"))

    def save(self, st: dict[str, Any]) -> None:
        self.state_path.write_text(json.dumps(st, indent=2) + "\n", encoding="utf-8")

    def init(self, entries: dict[str, str | Path]) -> dict[str, Any]:
        st = {"name": self.name, "entries": {k: str(v) for k, v in entries.items()}, "matches": [], "round": 0}
        self.save(st)
        return st

    @staticmethod
    def compute_scores(st: dict[str, Any]) -> dict[str, float]:
        sc = {k: 0.0 for k in st["entries"]}
        for m in st["matches"]:
            r = m.get("result")
            if r is None:
                continue
            if r == "split":
                sc[m["x"]] += 0.5
                sc[m["y"]] += 0.5
            elif r in sc:
                sc[r] += 1.0
        return sc

    def _create_match(self, st: dict[str, Any], mid: str, x: str, y: str) -> dict[str, Any]:
        for j, (a, b) in (("j1", (x, y)), ("j2", (y, x))):
            d = self.root / self.name / f"{mid}_{j}"
            d.mkdir(parents=True, exist_ok=True)
            pa, pb = Path(st["entries"][a]), Path(st["entries"][b])
            if pa.is_file():
                shutil.copy(pa, d / "A.png")
            if pb.is_file():
                shutil.copy(pb, d / "B.png")
        rec = {"id": mid, "x": x, "y": y, "j1": None, "j2": None, "result": None, "notes": {}}
        st["matches"].append(rec)
        return rec

    def match(self, pairs: Sequence[tuple[str, str]]) -> list[dict[str, Any]]:
        st = self.load()
        st["round"] += 1
        created = []
        for i, (x, y) in enumerate(pairs):
            created.append(self._create_match(st, f"r{st['round']}_m{i + 1}", x, y))
        self.save(st)
        return created

    def pair_swiss(self, *, seed: int | None = None) -> list[dict[str, Any]]:
        st = self.load()
        sc = self.compute_scores(st)
        played = {frozenset((m["x"], m["y"])) for m in st["matches"]}
        rnd = random.Random((1000 + st["round"]) if seed is None else int(seed))
        keys = list(st["entries"].keys())
        rnd.shuffle(keys)
        keys.sort(key=lambda k: -sc[k])
        st["round"] += 1

        def solve(rem: list[str]) -> list[tuple[str, str]] | None:
            if len(rem) < 2:
                return []
            a = rem[0]
            for b in rem[1:]:
                if frozenset((a, b)) in played:
                    continue
                rest = solve([k for k in rem if k not in (a, b)])
                if rest is not None:
                    return [(a, b)] + rest
            return None

        pairs = solve(keys) or []
        created = []
        for i, (x, y) in enumerate(pairs):
            if rnd.random() < 0.5:
                x, y = y, x
            created.append(self._create_match(st, f"r{st['round']}_m{i + 1}", x, y))
        self.save(st)
        return created

    def record(self, match_id: str, *, j1: str | None = None, j2: str | None = None, note_j1: str = "", note_j2: str = "") -> dict[str, Any]:
        st = self.load()
        m = next(x for x in st["matches"] if x["id"] == match_id)
        if j1 is not None:
            m["j1"] = str(j1).upper()
        if j2 is not None:
            m["j2"] = str(j2).upper()
        if note_j1:
            m.setdefault("notes", {})["j1"] = note_j1
        if note_j2:
            m.setdefault("notes", {})["j2"] = note_j2
        if m["j1"] in ("A", "B") and m["j2"] in ("A", "B"):
            w1 = m["x"] if m["j1"] == "A" else m["y"]
            w2 = m["y"] if m["j2"] == "A" else m["x"]
            m["result"] = w1 if w1 == w2 else "split"
        self.save(st)
        return m

    def table(self) -> dict[str, Any]:
        st = self.load()
        sc = self.compute_scores(st)
        ranked = sorted(sc.items(), key=lambda t: (-t[1], t[0]))
        return {
            "name": self.name,
            "round": st["round"],
            "standings": [{"key": k, "points": v} for k, v in ranked],
            "matches": st["matches"],
        }


# ---------------------------------------------------------------- Black Silhouette Sheet (`silh.py`)
def render_black_silhouette_sheet(
    male_bin: str | Path,
    out_png: str | Path,
    *,
    female_bin: str | Path | None = None,
    donor_key: str = "shadow",
    use_native: bool | None = None,
) -> dict[str, Any]:
    """Recolour weapon faces to pure near-black `(0, 0, 3)` and compose game-size silhouette strip."""
    mp = Path(male_bin)
    fp = Path(female_bin) if female_bin else mp
    if not mp.is_file():
        return {"ok": False, "error": f"Missing male weapon bin: {mp}"}
    black_hsl = pack(0, 0, 3)
    with tempfile.TemporaryDirectory(prefix="forge_silh_") as td:
        tdir = Path(td)
        silh_bins = {}
        for gname, src_p in (("male", mp), ("female", fp if fp.is_file() else mp)):
            m = osrs_codec.decode_model(src_p.read_bytes())
            m["colors"] = [black_hsl] * len(m["faces"])
            m["render_types"] = [0] * len(m["faces"])
            m["alphas"] = [0] * len(m["faces"])
            dst_b = tdir / f"silh-{gname}.bin"
            dst_b.write_bytes(osrs_codec.encode_model(m))
            silh_bins[gname] = dst_b
        res = compose_handsheet(
            silh_bins["male"],
            out_png,
            female_bin=silh_bins["female"],
            donor_key=donor_key,
            only_small=True,
            use_native=use_native,
        )
    return {**res, "mode": "black_silhouette"}


# ---------------------------------------------------------------- Per-Part Piercing Reporter (`pierce_parts.py`)
def report_pierce_parts(
    part_npz: str | Path,
    posed_frames: Sequence[tuple[np.ndarray, np.ndarray, np.ndarray]],
    *,
    worn_verts_bind: np.ndarray | None = None,
) -> dict[str, Any]:
    """Count per-named-part weapon triangles piercing body triangles across posed frames.

    `part_npz`: `.npz` written by `export_weapon_forms` containing `V`, `F`, `PART`.
    `posed_frames`: sequence of `(V_frame, F_all, is_weapon_face_mask)` arrays.
    """
    with np.load(part_npz, allow_pickle=True) as z:
        parts_arr = [str(x) for x in z["PART"]]
        F_part = np.asarray(z["F"], dtype=np.int32)
        V_bind = np.rint(worn_verts_bind if worn_verts_bind is not None else z["V"]).astype(np.int64)

    def _tri_key(tri: np.ndarray) -> tuple[tuple[int, int, int], ...]:
        return tuple(sorted((int(p[0]), int(p[1]), int(p[2])) for p in tri))

    part_of = {_tri_key(V_bind[f]): parts_arr[i] for i, f in enumerate(F_part)}
    counts: Counter[str] = Counter()
    total_pierces = 0

    for V_fr, F_all, is_wep in posed_frames:
        Vf = np.asarray(V_fr, dtype=np.float64)
        Fa = np.asarray(F_all, dtype=np.int32)
        wmask = np.asarray(is_wep, dtype=bool)
        F_w = Fa[wmask]
        F_b = Fa[~wmask]
        if len(F_w) == 0 or len(F_b) == 0:
            continue
        ii_w, _ = measure_tri_tri_crossings(Vf, F_w, F_b)
        for wi in np.unique(ii_w):
            # Look up part name via bind-pose vertex index correspondence or fallback index
            pname = parts_arr[int(wi)] if int(wi) < len(parts_arr) else part_of.get(_tri_key(np.rint(Vf[F_w[int(wi)]])), "unknown")
            counts[pname] += 1
            total_pierces += 1

    return {
        "ok": total_pierces == 0,
        "total_piercing_face_frames": total_pierces,
        "parts_ranked": counts.most_common(),
        "by_part": dict(counts),
        "frames_checked": len(posed_frames),
    }


# ---------------------------------------------------------------- Exact Fable Handsheet Composer (`handsheet.py`)
def _w1b_weapon_shot(
    weapon_bin: Path,
    *,
    gender: int = 0,
    seq: int = 9494,
    frame: int = 0,
    yaw: int = 300,
    lens: int = 1250,
    size: tuple[int, int] = (420, 460),
    aim: int = 120,
) -> Image.Image | None:
    lab = paths.get_w1b_lab_exe(require_eclipse_track=False)
    cache = paths.get_rev239_cache_dir()
    if paths.is_strict_isolation() or not lab or not cache:
        return None
    with tempfile.TemporaryDirectory(prefix="forge_wep_shot_") as td:
        bmp = Path(td) / "shot.bmp"
        env = dict(os.environ)
        env["CRAFT_FOCAL"] = str(int(lens))
        env["W1B_BG"] = "161a1e"
        cmd = [
            str(lab),
            str(cache),
            str(bmp),
            f"aim={aim}",
            f"yaw={yaw}",
            "pitch=128",
            "zoom=984",
            f"gender={gender}",
            "draw=actor",
            f"cell={size[0]}x{size[1]}",
            f"seq={seq}",
            f"frames={frame}",
            f"model:{weapon_bin.resolve()}@weapon",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=60)
        if proc.returncode != 0 or not bmp.is_file():
            return None
        with Image.open(bmp) as im:
            return im.convert("RGB").copy()


def compose_handsheet(
    male_bin: str | Path,
    out_png: str | Path,
    *,
    female_bin: str | Path | None = None,
    icon_png: str | Path | None = None,
    donor_key: str = "shadow",
    only_small: bool = False,
    use_native: bool | None = None,
) -> dict[str, Any]:
    """Compose the exact Fable `handsheet.py` weapon review sheet:
    - Top row (enlarged 420x460): male stand yaw 300, male stand yaw 1324, female stand yaw 300, male attack frame.
    - Bottom row (game size 250x215): male stand two sides, female stand, male attack two sides + 1x & 4x `36x32` icon.
    Uses native `w1b_lab.exe` when available, else pure-Python `osrs_renderer` fallback.
    """
    mp = Path(male_bin)
    fp = Path(female_bin) if (female_bin and Path(female_bin).is_file()) else mp
    if not mp.is_file():
        return {"ok": False, "error": f"Missing male weapon bin: {mp}"}
    spec = REAL_WEAPON_SPECS.get(donor_key, REAL_WEAPON_SPECS["shadow"])
    stand_seq, attack_seq, af = int(spec["seqs"][0]), int(spec["seqs"][3]), int(spec["af"])

    can_native = (
        (use_native is not False)
        and (not paths.is_strict_isolation())
        and (paths.get_w1b_lab_exe(require_eclipse_track=False) is not None)
        and (paths.get_rev239_cache_dir() is not None)
    )
    mm = osrs_codec.decode_model(mp.read_bytes())
    fm = osrs_codec.decode_model(fp.read_bytes())

    def _shot(g: int, seq: int, fr: int, yaw: int, lens: int, size: tuple[int, int], aim: int) -> Image.Image:
        if can_native:
            im = _w1b_weapon_shot(fp if g else mp, gender=g, seq=seq, frame=fr, yaw=yaw, lens=lens, size=size, aim=aim)
            if im is not None:
                return im
        yaw_deg = 52.7 if yaw == 300 else 232.7
        pitch_deg = 24.0 if seq == attack_seq else 14.0
        arr = osrs_renderer.render_model_array(fm if g else mm, yaw_deg=yaw_deg, pitch_deg=pitch_deg, width=size[0], height=size[1], bg_rgb=HANDSHEET_BG)
        return Image.fromarray(arr, "RGB")

    SH, SAIM = 215, 142
    big = (
        []
        if only_small
        else [
            _shot(0, stand_seq, 0, 300, 1250, (420, 460), 120),
            _shot(0, stand_seq, 0, 1324, 1250, (420, 460), 120),
            _shot(1, stand_seq, 0, 300, 1250, (420, 460), 120),
            _shot(0, attack_seq, af, 300, 1250, (420, 460), 120),
        ]
    )
    small = [
        _shot(0, stand_seq, 0, 300, 520, (250, SH), SAIM),
        _shot(0, stand_seq, 0, 1324, 520, (250, SH), SAIM),
        _shot(1, stand_seq, 0, 300, 520, (250, SH), SAIM),
        _shot(0, attack_seq, af, 300, 520, (250, SH), SAIM),
        _shot(0, attack_seq, af, 1324, 520, (250, SH), SAIM),
    ]

    icon_im: Image.Image | None = None
    if icon_png and Path(icon_png).is_file():
        with Image.open(icon_png) as ic:
            icon_im = ic.convert("RGBA").copy()

    W = 4 * 426 + 6
    if only_small:
        page = Image.new("RGB", (5 * 256 + 6 + (190 if icon_im is not None else 0), SH + 12), HANDSHEET_BG)
        y = 6
    else:
        page = Image.new("RGB", (W, 460 + SH + 18), HANDSHEET_BG)
        for k, t in enumerate(big):
            page.paste(t, (6 + k * 426, 6))
        y = 460 + 12
    for k, t in enumerate(small):
        page.paste(t, (6 + k * 256, y))
    if icon_im is not None:
        x = 6 + 5 * 256
        t1 = Image.new("RGB", (36, 32), ICON_SLOT_BG)
        t1.paste(icon_im, (0, 0), icon_im)
        page.paste(t1, (x + 4, y + 70))
        b = icon_im.resize((144, 128), Image.Resampling.NEAREST)
        t4 = Image.new("RGB", (144, 128), ICON_SLOT_BG)
        t4.paste(b, (0, 0), b)
        page.paste(t4, (x + 44, y + 20))

    out = Path(out_png)
    out.parent.mkdir(parents=True, exist_ok=True)
    page.save(out)
    return {
        "ok": True,
        "out_png": str(out),
        "dimensions": [page.width, page.height],
        "renderer_mode": "native_w1b_lab" if can_native else "standalone_osrs_renderer",
        "only_small": only_small,
        "has_icon": icon_im is not None,
    }


def compose_weapon_tournament_sheet(
    candidates: dict[str, str | Path] | Sequence[tuple[str, str | Path]],
    out_png: str | Path,
    *,
    cols: int = 3,
    pad: int = 8,
    header_h: int = 24,
    donor_key: str = "shadow",
    use_native: bool | None = None,
    blind_labels: bool = False,
) -> dict[str, Any]:
    """Compose a weapon blockout/candidate tournament sheet at STRICTLY UNSCALED 1x native game scale.

    NEVER shrinks or downscales any candidate tile! Each candidate may be either:
      - An existing 1x native render PNG (pasted verbatim 1:1 with zero `.resize(...)`), OR
      - A weapon `.bin` model (rendered directly at true 1x gameplay size `(250, 215)`, `lens=520`, `aim=142`).
    """
    from PIL import ImageDraw

    items = list(candidates.items()) if isinstance(candidates, dict) else list(candidates)
    if not items:
        return {"ok": False, "error": "No candidates provided for tournament sheet."}

    spec = REAL_WEAPON_SPECS.get(donor_key, REAL_WEAPON_SPECS["shadow"])
    stand_seq = int(spec["seqs"][0])
    can_native = (
        (use_native is not False)
        and (not paths.is_strict_isolation())
        and (paths.get_w1b_lab_exe(require_eclipse_track=False) is not None)
        and (paths.get_rev239_cache_dir() is not None)
    )

    tiles: list[tuple[str, Image.Image, tuple[int, int]]] = []
    for idx, (name, raw_src) in enumerate(items):
        p = Path(raw_src)
        if not p.is_file():
            return {"ok": False, "error": f"Missing candidate file for '{name}': {p}"}
        if p.suffix.lower() in (".png", ".bmp", ".jpg", ".jpeg", ".webp"):
            with Image.open(p) as im:
                tile = im.convert("RGB").copy()
        else:
            tile = None
            if can_native:
                tile = _w1b_weapon_shot(p, gender=0, seq=stand_seq, frame=0, yaw=300, lens=520, size=(250, 215), aim=142)
            if tile is None:
                m = osrs_codec.decode_model(p.read_bytes())
                arr = osrs_renderer.render_model_array(
                    m, yaw_deg=52.7, pitch_deg=14.0, width=250, height=215, bg_rgb=HANDSHEET_BG
                )
                tile = Image.fromarray(arr, "RGB")
        lbl = f"C{idx + 1}" if blind_labels else str(name)
        tiles.append((lbl, tile, tile.size))

    # Strict 1x unscaled cell dimensions: max native width/height across candidates (zero downscaling!)
    cell_w = max(sz[0] for _, _, sz in tiles)
    cell_h = max(sz[1] for _, _, sz in tiles)
    n_cols = max(1, min(int(cols), len(tiles)))
    n_rows = int(math.ceil(len(tiles) / float(n_cols)))
    sheet_w = n_cols * cell_w + (n_cols + 1) * int(pad)
    sheet_h = n_rows * (cell_h + int(header_h)) + (n_rows + 1) * int(pad)

    sheet = Image.new("RGB", (sheet_w, sheet_h), HANDSHEET_BG)
    dr = ImageDraw.Draw(sheet)
    placed: list[dict[str, Any]] = []
    for idx, (lbl, tile, orig_sz) in enumerate(tiles):
        r = idx // n_cols
        c = idx % n_cols
        x0 = int(pad) + c * (cell_w + int(pad))
        y0 = int(pad) + r * (cell_h + int(header_h) + int(pad))
        dr.text((x0 + 4, y0 + 4), lbl, fill=(224, 232, 240))
        # Paste 1:1 UNSCALED centered horizontally inside the cell
        px = x0 + (cell_w - tile.width) // 2
        py = y0 + int(header_h) + (cell_h - tile.height) // 2
        sheet.paste(tile, (px, py))
        placed.append({
            "label": lbl,
            "native_size": [orig_sz[0], orig_sz[1]],
            "pasted_size": [tile.width, tile.height],
            "scale_factor": 1.0,
        })

    out = Path(out_png)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return {
        "ok": True,
        "out_png": str(out),
        "unscaled_1x_native": True,
        "candidate_count": len(tiles),
        "cell_size": [cell_w, cell_h],
        "dimensions": [sheet.width, sheet.height],
        "candidates": placed,
    }


def _weapon_principal_axes(V: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Compute `(cen, a, b, c, proj_a, proj_b, proj_c)` with `a` pointing from narrow shaft toward wider head."""
    cen = V.mean(axis=0)
    _, vec = np.linalg.eigh(np.cov((V - cen).T))
    a = vec[:, 2].copy()
    b = vec[:, 1].copy()
    proj_a = (V - cen) @ a
    proj_b = (V - cen) @ b
    a_min, a_max = float(proj_a.min()), float(proj_a.max())
    span_a = max(a_max - a_min, 1e-6)
    lo_b = proj_b[proj_a < a_min + 0.35 * span_a]
    hi_b = proj_b[proj_a > a_max - 0.35 * span_a]
    if len(lo_b) and len(hi_b) and float(np.ptp(lo_b)) > float(np.ptp(hi_b)):
        a = -a
        proj_a = -proj_a
    c = np.cross(a, b)
    c = c / max(float(np.linalg.norm(c)), 1e-9)
    proj_c = (V - cen) @ c
    return cen, a, b, c, proj_a, proj_b, proj_c


def _measure_shaft_cross_section_width(
    F: np.ndarray,
    proj_a: np.ndarray,
    proj_b: np.ndarray,
    proj_c: np.ndarray,
    *,
    n_slices: int = 7,
) -> tuple[float, list[float]]:
    """Measure rotation-invariant median cross-section width (u) across the weapon grip/shaft band (`12%..52%`).

    Slices actual mesh triangles at `n_slices` planes perpendicular to the primary weapon axis `a` so
    even 2-ring rods with vertices only at endpoints yield accurate cross-section thickness!
    """
    a_min, a_max = float(proj_a.min()), float(proj_a.max())
    span_a = max(a_max - a_min, 1e-6)
    t_planes = np.linspace(a_min + 0.12 * span_a, a_min + 0.52 * span_a, max(3, int(n_slices)))

    fa = proj_a[F]  # (nF, 3)
    fb = proj_b[F]
    fc = proj_c[F]
    f_amin = fa.min(axis=1)
    f_amax = fa.max(axis=1)

    angles = np.linspace(0.0, math.pi, 8, endpoint=False)
    cos_a = np.cos(angles)
    sin_a = np.sin(angles)

    widths: list[float] = []
    edges = ((0, 1), (1, 2), (2, 0))
    for tp in t_planes:
        straddle = (f_amin <= tp) & (f_amax >= tp) & ((f_amax - f_amin) > 1e-9)
        pts_b: list[float] = []
        pts_c: list[float] = []
        if straddle.any():
            idxs = np.flatnonzero(straddle)
            for fi in idxs:
                for u, v in edges:
                    a0, a1 = float(fa[fi, u]), float(fa[fi, v])
                    if (a0 <= tp <= a1) or (a1 <= tp <= a0):
                        denom = a1 - a0
                        if abs(denom) > 1e-9:
                            alpha = (tp - a0) / denom
                            pts_b.append(float(fb[fi, u] + alpha * (fb[fi, v] - fb[fi, u])))
                            pts_c.append(float(fc[fi, u] + alpha * (fc[fi, v] - fc[fi, u])))
        if len(pts_b) >= 3:
            pb = np.asarray(pts_b, dtype=np.float64)
            pc = np.asarray(pts_c, dtype=np.float64)
            # Rotation-invariant caliper width across 8 orientations in the (b, c) cross-section plane
            proj = pb[:, None] * cos_a[None, :] + pc[:, None] * sin_a[None, :]
            calipers = proj.max(axis=0) - proj.min(axis=0)
            w_slice = float(np.median(calipers))
            if w_slice > 1e-4:
                widths.append(w_slice)

    if not widths:
        # Fallback: vertices inside lower 55% along axis
        mask_v = proj_a <= (a_min + 0.55 * span_a)
        if mask_v.any():
            wb = float(np.ptp(proj_b[mask_v]))
            wc = float(np.ptp(proj_c[mask_v]))
            widths.append(0.5 * (wb + wc))
        else:
            widths.append(0.0)
    return float(np.median(widths)), [round(x, 2) for x in widths]


def audit_weapon_sun_blowout_and_thickness(
    bin_path: str | Path | dict[str, Any],
    *,
    max_structural_L: float = 62.0,
    max_bright_gem_share: float = 0.12,
    min_shaft_width_u: float = 5.5,
    min_head_depth_u: float = 10.0,
    max_shaft_median_L: float = 30.0,
    max_head_olive_mustard_share: float = 0.45,
    min_focal_crystal_diameter_u: float = 12.0,
    min_focal_crystal_head_share: float = 0.04,
) -> dict[str, Any]:
    """Audit weapon anti-sun-blowout cap (`L <= 62` non-gem), sturdy shaft (`>= 5.5 u`), 3D head edge-on depth (`>= 10 u`), warm burnished gold hue discipline & bold focal crystal sizing (v7.5-frozen).

    Prevents:
      1. Reverse-sun chalky white blowout: non-gem structural surfaces (`> 12%` of faces) MUST stay
         at `L <= 62` (banning pale `L=70..85` bone/white-metal crooks that blow out to flat white under
         reverse Gouraud sun!). Lightness `L > 64` is reserved strictly for small glowing focal crystals/orbs
         (`< 12%` of faces, `S >= 5`).
      2. Spindly `1x` vanishing shafts: grip/shaft cross-section median width MUST be `>= 5.5 u`
         (banning `< 4.0 u` sticks that dissolve at `1x` gameplay zoom!).
      3. Paper-thin edge-on vanishing weapon heads: working head 3D depth along the thin axis MUST be
         `>= 10.0 u` so crown rings/blades/bezels do NOT vanish into a flat sliver edge-on during walk/run!
      4. Washed-out shafts: keeps dark-anchored shaft (`median_L <= 30`) paired with rich burnished
         OSRS gold (`H=7..9, S=5..6, L=38..58`, exact `Shattered Halo` / `Tumeken's Shadow` gold!).
      5. Dull desaturated olive-mustard metallic heads (`H=10..13, S<=4, L=32..54` dominating head `> 45%`):
         flagged in favor of rich burnished OSRS gold (`H=7..9, S=5..6, L=38..58`).
      6. Undersized focal crystal/orb advisory: recommends `>= 12 u` diameter and `>= 4%` of head faces
         so the focal gem pops unmistakably at `1x` gameplay zoom!
    """
    if isinstance(bin_path, dict):
        m = bin_path
        src = None
    else:
        p = Path(bin_path)
        if not p.is_file():
            return {"gate": "weapon_sun_blowout_and_thickness", "ok": False, "error": f"Missing weapon bin: {p}"}
        m = osrs_codec.decode_model(p.read_bytes())
        src = str(p)

    v_raw = m.get("vertices")
    f_raw = m.get("faces")
    c_raw = m.get("colors")
    V = np.asarray([] if v_raw is None else v_raw, dtype=np.float64).reshape(-1, 3)
    F = np.asarray([] if f_raw is None else f_raw, dtype=np.int64).reshape(-1, 3)
    C = np.asarray([] if c_raw is None else c_raw, dtype=np.int64).reshape(-1)
    if len(V) == 0 or len(F) == 0 or len(C) != len(F):
        return {"gate": "weapon_sun_blowout_and_thickness", "ok": False, "error": "Empty or invalid weapon model."}

    _, _, _, _, proj_a, proj_b, proj_c = _weapon_principal_axes(V)
    a_min, a_max = float(proj_a.min()), float(proj_a.max())
    span_a = max(a_max - a_min, 1e-6)
    fc_a = proj_a[F].mean(axis=1)
    head_mask = fc_a >= (a_min + 0.60 * span_a)
    if not head_mask.any():
        head_mask = fc_a >= float(np.percentile(fc_a, 65))
    shaft_mask = fc_a < (a_min + 0.55 * span_a)
    if not shaft_mask.any():
        shaft_mask = fc_a <= float(np.percentile(fc_a, 55))

    H_all = (C >> 10) & 63
    S_all = (C >> 7) & 7
    L_all = (C & 127).astype(np.float64)

    # Anti-sun-blowout cap:
    above_L62_mask = L_all > float(max_structural_L)
    above_L64_mask = L_all > (float(max_structural_L) + 2.0)
    non_gem_mask = S_all <= 4
    above_L62_share = float(above_L62_mask.mean())
    above_L64_share = float(above_L64_mask.mean())
    non_gem_above_L62_share = float((above_L62_mask & non_gem_mask).mean())
    non_gem_above_L64_share = float((above_L64_mask & non_gem_mask).mean())
    non_gem_p90_L = float(np.percentile(L_all[non_gem_mask], 90)) if non_gem_mask.any() else 0.0
    non_gem_max_L = float(L_all[non_gem_mask].max()) if non_gem_mask.any() else 0.0

    # Sturdy 1x shaft thickness, 3D head edge-on depth (>= 10 u) & dark-anchored shaft
    shaft_width_u, slice_widths = _measure_shaft_cross_section_width(F, proj_a, proj_b, proj_c)
    shaft_median_L = float(np.median(L_all[shaft_mask])) if shaft_mask.any() else 0.0
    head_verts_idx = np.unique(F[head_mask])
    head_depth_u = float(np.ptp(proj_c[head_verts_idx])) if len(head_verts_idx) >= 2 else 0.0
    head_depth_ok = head_depth_u >= float(min_head_depth_u)

    # Forge v7.4-frozen: Warm burnished gold hue discipline (H=7..9, S=5..6, L=38..58) vs dull olive-mustard (H=10..13, S<=4, L=32..54)
    H_head = H_all[head_mask]
    S_head = S_all[head_mask]
    L_head = L_all[head_mask]
    F_head = F[head_mask]
    olive_mustard_mask = (H_head >= 10) & (H_head <= 13) & (S_head <= 4) & (L_head >= 32.0) & (L_head <= 54.0)
    head_olive_mustard_share = float(olive_mustard_mask.mean()) if len(H_head) else 0.0
    burnished_gold_mask = (H_head >= 7) & (H_head <= 9) & (S_head >= 5) & (S_head <= 6) & (L_head >= 38.0) & (L_head <= 58.0)
    head_burnished_gold_share = float(burnished_gold_mask.mean()) if len(H_head) else 0.0
    head_not_olive_mustard_ok = head_olive_mustard_share <= float(max_head_olive_mustard_share)

    # Bold focal crystal/orb sizing advisory (>= 12 u diameter & >= 4% of head faces so gem pops at 1x)
    gem_head_mask = ((S_head >= 5) & (L_head >= 58.0)) | ((S_head >= 6) & (L_head >= 52.0))
    head_gem_face_share = float(gem_head_mask.mean()) if len(H_head) else 0.0
    focal_crystal_diameter_u = 0.0
    if gem_head_mask.any():
        gem_verts = V[np.unique(F_head[gem_head_mask])]
        if len(gem_verts) >= 2:
            focal_crystal_diameter_u = float(np.max(gem_verts.max(axis=0) - gem_verts.min(axis=0)))
    bold_focal_crystal_ok = (head_gem_face_share >= float(min_focal_crystal_head_share)) and (
        focal_crystal_diameter_u >= float(min_focal_crystal_diameter_u)
    )

    anti_blowout_ok = (
        (above_L62_share <= float(max_bright_gem_share))
        and (above_L64_share < float(max_bright_gem_share))
        and (non_gem_above_L64_share <= 0.04)
        and (non_gem_p90_L <= float(max_structural_L))
    )
    shaft_thickness_ok = shaft_width_u >= float(min_shaft_width_u)
    shaft_dark_ok = shaft_median_L <= float(max_shaft_median_L)

    checks = {
        "anti_sun_blowout_non_gem_L_le_62": bool(anti_blowout_ok),
        "sturdy_1x_shaft_width_ge_5_5u": bool(shaft_thickness_ok),
        "head_3d_depth_ge_10u": bool(head_depth_ok),
        "shaft_dark_anchored_le_30": bool(shaft_dark_ok),
        "head_not_dull_olive_mustard": bool(head_not_olive_mustard_ok),
    }
    warnings: list[str] = []
    advisories: list[str] = []
    if not checks["anti_sun_blowout_non_gem_L_le_62"]:
        warnings.append(
            f"Reverse-sun chalky white blowout risk: >L{max_structural_L:.0f} share={100.0 * above_L62_share:.1f}% "
            f"(limit <= {100.0 * max_bright_gem_share:.0f}%), non-gem >L64 share={100.0 * non_gem_above_L64_share:.1f}%, "
            f"non-gem p90_L={non_gem_p90_L:.1f} (max {non_gem_max_L:.1f}). Keep non-gem bone/metal <= L62 "
            "(warm burnished gold H=7..9, S=5..6, L=38..58) and reserve L > 64 strictly for < 12% glowing focal crystals/orbs!"
        )
    if not checks["sturdy_1x_shaft_width_ge_5_5u"]:
        warnings.append(
            f"Spindly vanishing shaft rejected: median shaft cross-section width={shaft_width_u:.2f}u "
            f"(< {min_shaft_width_u:.1f}u minimum). Thicken lower shaft/grip/finial to >= 5.5u so it survives 1x gameplay zoom!"
        )
    if not checks["head_3d_depth_ge_10u"]:
        warnings.append(
            f"Paper-thin weapon head edge-on depth rejected: head_depth_u={head_depth_u:.2f}u "
            f"(< {min_head_depth_u:.1f}u minimum). Keep >= 10 u 3D depth on crown rings, blades, and bezels so the head does NOT vanish edge-on during walk/run!"
        )
    if not checks["shaft_dark_anchored_le_30"]:
        warnings.append(
            f"Washed-out pale weapon shaft: shaft_median_L={shaft_median_L:.1f} (> {max_shaft_median_L:.0f}). "
            "Anchor shaft in dark charcoal/obsidian/steel (L=14..28)!"
        )
    if not checks["head_not_dull_olive_mustard"]:
        warnings.append(
            f"Dull olive-mustard metallic head rejected: {100.0 * head_olive_mustard_share:.1f}% of head faces sit in "
            f"H=10..13, S<=4, L=32..54 (limit <= {100.0 * max_head_olive_mustard_share:.0f}%). Shift metallic gold to rich "
            "burnished OSRS gold (H=7..9, S=5..6, L=38..58, matching Shattered Halo & Tumeken's Shadow)!"
        )
    if gem_head_mask.any() and not bold_focal_crystal_ok:
        advisories.append(
            f"Small focal crystal/orb advisory: diameter={focal_crystal_diameter_u:.1f}u (recommend >= {min_focal_crystal_diameter_u:.0f}u), "
            f"head face share={100.0 * head_gem_face_share:.1f}% (recommend >= {100.0 * min_focal_crystal_head_share:.0f}%) "
            "so the glowing crystal pops unmistakably at 1x gameplay zoom!"
        )
    elif not gem_head_mask.any():
        advisories.append(
            f"No glowing focal crystal/orb detected on head; for staves/focus weapons, add a bold >= {min_focal_crystal_diameter_u:.0f}u "
            f"diameter crystal (>= {100.0 * min_focal_crystal_head_share:.0f}% of head faces, < 12% of total faces) for 1x pop."
        )

    return {
        "gate": "weapon_sun_blowout_and_thickness",
        "ok": all(checks.values()),
        "file": src,
        "above_L62_face_share": round(above_L62_share, 4),
        "above_L64_face_share": round(above_L64_share, 4),
        "non_gem_above_L62_share": round(non_gem_above_L62_share, 4),
        "non_gem_above_L64_share": round(non_gem_above_L64_share, 4),
        "non_gem_p90_L": round(non_gem_p90_L, 2),
        "non_gem_max_L": round(non_gem_max_L, 2),
        "shaft_median_width_u": round(shaft_width_u, 2),
        "shaft_slice_widths_u": slice_widths,
        "head_depth_u": round(head_depth_u, 2),
        "shaft_median_L": round(shaft_median_L, 2),
        "head_olive_mustard_share": round(head_olive_mustard_share, 4),
        "head_burnished_gold_share": round(head_burnished_gold_share, 4),
        "focal_crystal_face_share_in_head": round(head_gem_face_share, 4),
        "focal_crystal_diameter_u": round(focal_crystal_diameter_u, 2),
        "bold_focal_crystal_ok": bool(bold_focal_crystal_ok),
        "thresholds": {
            "max_structural_L": float(max_structural_L),
            "max_bright_gem_share": float(max_bright_gem_share),
            "min_shaft_width_u": float(min_shaft_width_u),
            "min_head_depth_u": float(min_head_depth_u),
            "max_shaft_median_L": float(max_shaft_median_L),
            "max_head_olive_mustard_share": float(max_head_olive_mustard_share),
            "min_focal_crystal_diameter_u": float(min_focal_crystal_diameter_u),
            "min_focal_crystal_head_share": float(min_focal_crystal_head_share),
        },
        "checks": checks,
        "warnings": warnings,
        "advisories": advisories,
    }


def audit_weapon_head_silhouette(
    bin_path: str | Path | dict[str, Any],
    *,
    min_head_shaft_contrast_L: float = 16.0,
    max_shaft_median_L: float = 30.0,
    max_blunt_blob_solidity: float = 0.84,
    max_blunt_blob_bbox_fill: float = 0.72,
    min_enclosed_void_share: float = 0.03,
    max_structural_L: float = 62.0,
    max_bright_gem_share: float = 0.12,
    min_shaft_width_u: float = 5.5,
    min_head_depth_u: float = 10.0,
    out_png: str | Path | None = None,
) -> dict[str, Any]:
    """Audit weapon head negative-space pure-black silhouette, anti-sun-blowout cap (`L <= 62`), sturdy shaft (`>= 5.5u`) & contrast (v7.3-frozen).

    Renders a pure-black broadside silhouette of the weapon working head (top 40% along the primary
    axis) to verify crisp open negative space / hooked / crescent / halo / floating-crystal cutout
    (blocking blunt solid clumps that disappear behind the player's head), verifies strong head-vs-shaft
    lightness contrast (`head_peak_L - shaft_median_L >= 16`) with a dark-anchored shaft (`<= 30`),
    blocks reverse-sun chalky white blowout (`non-gem L <= 62`, `L > 64` strictly `< 12%` glowing gem),
    and enforces sturdy `1x` shaft cross-section width (`>= 5.5 u`).
    """
    from PIL import ImageDraw
    from scipy.ndimage import binary_fill_holes
    from scipy.spatial import ConvexHull

    if isinstance(bin_path, dict):
        m = bin_path
        src = None
    else:
        p = Path(bin_path)
        if not p.is_file():
            return {"gate": "weapon_head_silhouette", "ok": False, "error": f"Missing weapon bin: {p}"}
        m = osrs_codec.decode_model(p.read_bytes())
        src = str(p)

    v_raw = m.get("vertices")
    f_raw = m.get("faces")
    c_raw = m.get("colors")
    V = np.asarray([] if v_raw is None else v_raw, dtype=np.float64).reshape(-1, 3)
    F = np.asarray([] if f_raw is None else f_raw, dtype=np.int64).reshape(-1, 3)
    C = np.asarray([] if c_raw is None else c_raw, dtype=np.int64).reshape(-1)
    if len(V) == 0 or len(F) == 0 or len(C) != len(F):
        return {"gate": "weapon_head_silhouette", "ok": False, "error": "Empty or invalid weapon model."}

    # Establish weapon axis (a = along weapon toward wider head, b = across broadside, c = thin)
    _, _, _, _, proj_a, proj_b, _ = _weapon_principal_axes(V)
    a_min, a_max = float(proj_a.min()), float(proj_a.max())
    span_a = max(a_max - a_min, 1e-6)

    # Split faces into working head (top 40%) and shaft (lower 55%)
    fc_a = proj_a[F].mean(axis=1)
    head_mask = fc_a >= (a_min + 0.60 * span_a)
    shaft_mask = fc_a < (a_min + 0.55 * span_a)
    if not head_mask.any():
        head_mask = fc_a >= float(np.percentile(fc_a, 65))
    if not shaft_mask.any():
        shaft_mask = ~head_mask

    # Rasterize pure-black broadside silhouette of the head in the (b, a) plane at 192x192
    F_head = F[head_mask]
    hv = np.unique(F_head)
    xb = proj_b[hv]
    ya = proj_a[hv]
    bx0, bx1 = float(xb.min()), float(xb.max())
    ay0, ay1 = float(ya.min()), float(ya.max())
    w_head = max(bx1 - bx0, 1e-4)
    h_head = max(ay1 - ay0, 1e-4)
    sz = 192
    pad = 14
    sc = (sz - 2 * pad) / max(w_head, h_head)
    cx_b = 0.5 * (bx0 + bx1)
    cy_a = 0.5 * (ay0 + ay1)

    sil_im = Image.new("L", (sz, sz), 255)
    dr = ImageDraw.Draw(sil_im)
    for f0, f1, f2 in F_head:
        pts = [
            (sz * 0.5 + (float(proj_b[i]) - cx_b) * sc, sz * 0.5 - (float(proj_a[i]) - cy_a) * sc)
            for i in (int(f0), int(f1), int(f2))
        ]
        dr.polygon(pts, fill=0)

    if out_png is not None:
        op = Path(out_png)
        op.parent.mkdir(parents=True, exist_ok=True)
        sil_im.convert("RGB").save(op)

    mask = np.asarray(sil_im, dtype=np.uint8) < 128
    fg_px = int(mask.sum())
    ys, xs = np.where(mask)
    if fg_px < 12:
        return {"gate": "weapon_head_silhouette", "ok": False, "error": "Degenerate empty weapon head silhouette."}

    bbox_area = max(1, int(xs.max() - xs.min() + 1) * int(ys.max() - ys.min() + 1))
    bbox_fill = float(fg_px) / float(bbox_area)

    # Interior enclosed holes (e.g. shattered halo ring, crescent eye, open cutout frame)
    filled = binary_fill_holes(mask)
    enclosed_px = int((filled & ~mask).sum())
    enclosed_void_share = float(enclosed_px) / max(float(filled.sum()), 1.0)

    # 2D convex hull solidity (catches solid rounded/rectangular clumps vs open hooks/crescents/prongs)
    pts_2d = np.column_stack([xs.astype(np.float64), ys.astype(np.float64)])
    if len(pts_2d) >= 4:
        try:
            hull_area = float(ConvexHull(pts_2d).volume)  # in 2D, scipy ConvexHull.volume is polygon area!
        except Exception:
            hull_area = float(fg_px)
    else:
        hull_area = float(fg_px)
    solidity = min(1.0, float(fg_px) / max(hull_area, 1.0))

    # Open negative-space profile check: passes if it has genuine enclosed cutout void OR crisp non-blobby
    # concave profile (hook/crescent/fork/halo with solidity <= 0.84) OR open aspect (bbox_fill <= 0.62)
    is_blunt_solid_blob = (
        (solidity > float(max_blunt_blob_solidity))
        and (enclosed_void_share < float(min_enclosed_void_share))
        and (bbox_fill > float(max_blunt_blob_bbox_fill))
    )
    not_blunt_blob = not is_blunt_solid_blob

    # Shaft vs Head RS2 L contrast
    L_all = (C & 127).astype(np.float64)
    L_head = L_all[head_mask]
    L_shaft = L_all[shaft_mask]
    head_peak_L = float(np.percentile(L_head, 95)) if len(L_head) else 0.0
    head_median_L = float(np.median(L_head)) if len(L_head) else 0.0
    shaft_median_L = float(np.median(L_shaft)) if len(L_shaft) else 0.0
    contrast_L = head_peak_L - shaft_median_L

    # Anti-sun-blowout cap (L <= 62 non-gem), 3D head depth (>= 10 u) & sturdy 1x shaft thickness (>= 5.5 u)
    bt = audit_weapon_sun_blowout_and_thickness(
        m,
        max_structural_L=max_structural_L,
        max_bright_gem_share=max_bright_gem_share,
        min_shaft_width_u=min_shaft_width_u,
        min_head_depth_u=min_head_depth_u,
        max_shaft_median_L=max_shaft_median_L,
    )

    checks = {
        "head_negative_space_not_blunt_blob": bool(not_blunt_blob),
        "head_shaft_value_contrast_ge_16": bool(contrast_L >= float(min_head_shaft_contrast_L)),
        "shaft_dark_anchored": bool(shaft_median_L <= float(max_shaft_median_L)),
        "anti_sun_blowout_non_gem_L_le_62": bool(bt["checks"]["anti_sun_blowout_non_gem_L_le_62"]),
        "sturdy_1x_shaft_width_ge_5_5u": bool(bt["checks"]["sturdy_1x_shaft_width_ge_5_5u"]),
        "head_3d_depth_ge_10u": bool(bt["checks"]["head_3d_depth_ge_10u"]),
        "head_not_dull_olive_mustard": bool(bt["checks"]["head_not_dull_olive_mustard"]),
    }
    warnings: list[str] = []
    if not checks["head_negative_space_not_blunt_blob"]:
        warnings.append(
            f"Blunt solid weapon head clump detected: solidity={solidity:.3f} (> {max_blunt_blob_solidity}), "
            f"bbox_fill={bbox_fill:.3f} (> {max_blunt_blob_bbox_fill}), enclosed_void={enclosed_void_share:.3f}. "
            "Carve crisp negative-space cutouts (crescent, shattered halo, hooked blade, or floating crystal with air gap)!"
        )
    if not checks["head_shaft_value_contrast_ge_16"]:
        warnings.append(
            f"Weak head-vs-shaft value contrast: head_peak_L={head_peak_L:.1f} - shaft_median_L={shaft_median_L:.1f} = {contrast_L:.1f} "
            f"(< {min_head_shaft_contrast_L:.0f}). Anchor shaft dark (L=14..28) and lift focal gold/crystal head!"
        )
    if not checks["shaft_dark_anchored"]:
        warnings.append(
            f"Washed-out pale weapon shaft: shaft_median_L={shaft_median_L:.1f} (> {max_shaft_median_L:.0f}). "
            "Use dark charcoal/obsidian/iron shaft tones (L=14..28) like Shattered Halo & Tumeken's Shadow!"
        )
    for w_msg in bt.get("warnings", []):
        if w_msg not in warnings and not w_msg.startswith("Washed-out pale weapon shaft:"):
            warnings.append(w_msg)

    return {
        "gate": "weapon_head_silhouette",
        "ok": all(checks.values()),
        "file": src,
        "head_faces": int(head_mask.sum()),
        "shaft_faces": int(shaft_mask.sum()),
        "head_bbox_fill_ratio": round(bbox_fill, 4),
        "head_convex_solidity": round(solidity, 4),
        "enclosed_void_share": round(enclosed_void_share, 4),
        "head_peak_L": round(head_peak_L, 2),
        "head_median_L": round(head_median_L, 2),
        "shaft_median_L": round(shaft_median_L, 2),
        "head_vs_shaft_contrast_L": round(contrast_L, 2),
        "shaft_median_width_u": bt["shaft_median_width_u"],
        "head_depth_u": bt["head_depth_u"],
        "above_L62_face_share": bt["above_L62_face_share"],
        "non_gem_p90_L": bt["non_gem_p90_L"],
        "head_olive_mustard_share": bt["head_olive_mustard_share"],
        "head_burnished_gold_share": bt["head_burnished_gold_share"],
        "focal_crystal_diameter_u": bt["focal_crystal_diameter_u"],
        "focal_crystal_face_share_in_head": bt["focal_crystal_face_share_in_head"],
        "bold_focal_crystal_ok": bt["bold_focal_crystal_ok"],
        "sun_blowout_and_thickness": bt,
        "thresholds": {
            "min_head_shaft_contrast_L": float(min_head_shaft_contrast_L),
            "max_shaft_median_L": float(max_shaft_median_L),
            "max_blunt_blob_solidity": float(max_blunt_blob_solidity),
            "max_blunt_blob_bbox_fill": float(max_blunt_blob_bbox_fill),
            "min_enclosed_void_share": float(min_enclosed_void_share),
            "max_structural_L": float(max_structural_L),
            "max_bright_gem_share": float(max_bright_gem_share),
            "min_shaft_width_u": float(min_shaft_width_u),
            "min_head_depth_u": float(min_head_depth_u),
        },
        "checks": checks,
        "warnings": warnings,
        "advisories": list(bt.get("advisories", [])),
    }


# ---------------------------------------------------------------- Forge v8.0.0-frozen: True `METHOD-WEARABLES.md` Weapon Checks
def _extract_weapon_vf(
    bin_or_V: str | Path | dict[str, Any] | Mesh | np.ndarray,
    F: np.ndarray | Sequence[Sequence[int]] | None = None,
) -> tuple[np.ndarray, np.ndarray, bool]:
    """Extract `(V, F, is_bin_cache_coords)` from a `.bin` path, decoded dict, `Mesh`, or `(V, F)`."""
    if isinstance(bin_or_V, Mesh):
        V_m, F_m, _, _, _ = bin_or_V.arrays()
        return np.asarray(V_m, dtype=np.float64).reshape(-1, 3), np.asarray(F_m, dtype=np.int64).reshape(-1, 3), False
    if isinstance(bin_or_V, (str, Path)):
        p = Path(bin_or_V)
        if not p.is_file():
            raise FileNotFoundError(f"Missing weapon bin: {p}")
        m = osrs_codec.decode_model(p.read_bytes())
        return (
            np.asarray(m["vertices"], dtype=np.float64).reshape(-1, 3),
            np.asarray(m["faces"], dtype=np.int64).reshape(-1, 3),
            True,
        )
    if isinstance(bin_or_V, dict):
        V_d = np.asarray(bin_or_V.get("vertices", bin_or_V.get("V", [])), dtype=np.float64).reshape(-1, 3)
        F_d = np.asarray(bin_or_V.get("faces", bin_or_V.get("F", [])), dtype=np.int64).reshape(-1, 3)
        return V_d, F_d, ("vertices" in bin_or_V and "V" not in bin_or_V)
    V_a = np.asarray(bin_or_V, dtype=np.float64).reshape(-1, 3)
    F_a = np.asarray([] if F is None else F, dtype=np.int64).reshape(-1, 3) if F is not None else np.zeros((0, 3), dtype=np.int64)
    return V_a, F_a, False


def render_debug_sides_check(
    V: np.ndarray | Sequence[Sequence[float]],
    F: np.ndarray | Sequence[Sequence[int]],
    out_png: str | Path | None = None,
    *,
    size: int = 480,
) -> dict[str, Any]:
    """First-round `debug_sides` diagnostic (`METHOD-WEARABLES.md` Section 5).

    Paints `+Y`-facing faces bright RED (`pack(0, 7, 56)`) and `-Y`-facing faces bright GREEN
    (`pack(22, 7, 56)`) so the author sees immediately on `r01` which broadside the default worn
    camera sees and which side the worn Gouraud light hits (before applying side tone lifts!).
    Optionally renders a two-panel `+Y` (red) | `-Y` (green) ortho check image to `out_png`.
    """
    from PIL import ImageDraw

    V_arr = np.asarray(V, dtype=np.float64).reshape(-1, 3)
    F_arr = np.asarray(F, dtype=np.int64).reshape(-1, 3)
    if len(V_arr) == 0 or len(F_arr) == 0:
        return {"ok": False, "error": "Empty weapon mesh.", "colors": np.zeros((0,), dtype=np.int64)}

    tri = V_arr[F_arr]
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nl = np.linalg.norm(nrm, axis=1, keepdims=True)
    nn = nrm / np.maximum(nl, 1e-12)
    ny = nn[:, 1]

    col_red = pack(0, 7, 56)
    col_green = pack(22, 7, 56)
    col_neutral = pack(40, 1, 44)
    plus_m = ny > 1e-6
    minus_m = ny < -1e-6
    C_debug = np.full(len(F_arr), col_neutral, dtype=np.int64)
    C_debug[plus_m] = col_red
    C_debug[minus_m] = col_green

    out_str: str | None = None
    if out_png is not None:
        S = max(128, int(size))
        cen = 0.5 * (V_arr.min(axis=0) + V_arr.max(axis=0))
        Q = V_arr - cen
        max_xz = max(float(np.abs(Q[:, 0]).max()), float(np.abs(Q[:, 2]).max()), 1e-6)
        sc = (S - 36.0) / (2.0 * max_xz)
        sheet_im = Image.new("RGB", (S * 2, S), (106, 111, 118))
        for panel_i, (label_txt, sgn_y) in enumerate((("+Y view (RED)", 1.0), ("-Y view (GREEN)", -1.0))):
            tile = Image.new("RGB", (S, S), (106, 111, 118))
            dr = ImageDraw.Draw(tile)
            px = S * 0.5 + (Q[:, 0] * (-sgn_y)) * sc
            py = S * 0.5 - Q[:, 2] * sc
            depth = Q[:, 1] * sgn_y
            for fi in np.argsort(depth[F_arr].mean(axis=1)):
                a, b, c = int(F_arr[fi, 0]), int(F_arr[fi, 1]), int(F_arr[fi, 2])
                fill_rgb = (220, 48, 48) if plus_m[fi] else ((48, 200, 64) if minus_m[fi] else (150, 150, 155))
                dr.polygon([(float(px[a]), float(py[a])), (float(px[b]), float(py[b])), (float(px[c]), float(py[c]))], fill=fill_rgb, outline=(20, 20, 20))
            dr.text((10, 10), label_txt, fill=(245, 245, 245))
            sheet_im.paste(tile, (panel_i * S, 0))
        op = Path(out_png)
        op.parent.mkdir(parents=True, exist_ok=True)
        sheet_im.save(op)
        out_str = str(op)

    return {
        "ok": True,
        "colors": C_debug,
        "plus_y_red_hsl": int(col_red),
        "minus_y_green_hsl": int(col_green),
        "plus_y_faces": int(plus_m.sum()),
        "minus_y_faces": int(minus_m.sum()),
        "neutral_faces": int(len(F_arr) - int(plus_m.sum()) - int(minus_m.sum())),
        "out_png": out_str,
    }


def audit_weapon_grip_bare_zone(
    bin_or_V: str | Path | dict[str, Any] | Mesh | np.ndarray,
    F: np.ndarray | Sequence[Sequence[int]] | None = None,
    z_lo: float = -12.0,
    z_hi: float = 45.0,
    max_grip_radius: float = 5.2,
) -> dict[str, Any]:
    """Audit two-hand weapon grip bare zone (`METHOD-WEARABLES.md` Pitfall P10: `z = -12..45` bare shaft).

    Catches protruding decorative rings, collars, or flanges inside the two-hand grip stretch (`z_lo..z_hi`)
    that pierce the character's hands (`216–559` triangles per sequence in run animations!).
    """
    try:
        V, _, is_cache = _extract_weapon_vf(bin_or_V, F)
    except FileNotFoundError as exc:
        return {"gate": "weapon_grip_bare_zone", "ok": False, "error": str(exc)}
    if len(V) == 0:
        return {"gate": "weapon_grip_bare_zone", "ok": False, "error": "Empty weapon vertices."}

    # In master weapon coords, Z is along the pole (hand at z=0). In worn .bin cache coords, use principal axis
    # anchored at grip origin if Z doesn't span the grip range cleanly.
    if not is_cache:
        z_ax = V[:, 2]
        xy = V[:, :2]
    else:
        _, _, _, _, proj_a, proj_b, proj_c = _weapon_principal_axes(V)
        z_ax = proj_a
        xy = np.column_stack([proj_b, proj_c])

    grip_mask = (z_ax >= float(z_lo)) & (z_ax <= float(z_hi))
    grip_count = int(grip_mask.sum())
    if grip_count == 0:
        return {
            "gate": "weapon_grip_bare_zone",
            "ok": True,
            "z_lo": float(z_lo),
            "z_hi": float(z_hi),
            "max_grip_radius": float(max_grip_radius),
            "grip_vertex_count": 0,
            "max_radius_in_grip_u": 0.0,
            "offending_vertex_count": 0,
            "offending_z_range": None,
            "warnings": [],
        }

    # Measure radial distance from the grip shaft's own median centreline
    grip_xy = xy[grip_mask]
    grip_z = z_ax[grip_mask]
    cx, cy = float(np.median(grip_xy[:, 0])), float(np.median(grip_xy[:, 1]))
    radii = np.hypot(grip_xy[:, 0] - cx, grip_xy[:, 1] - cy)
    max_r = float(radii.max())
    off_mask = radii > float(max_grip_radius)
    off_count = int(off_mask.sum())
    off_z_rng = [round(float(grip_z[off_mask].min()), 2), round(float(grip_z[off_mask].max()), 2)] if off_count > 0 else None
    ok = off_count == 0
    warnings: list[str] = []
    if not ok:
        warnings.append(
            f"Pitfall P10 grip intrusion: {off_count} vertices inside grip zone z=[{z_lo:.1f}, {z_hi:.1f}] "
            f"exceed max_grip_radius={max_grip_radius:.1f}u (max radius={max_r:.2f}u over z={off_z_rng}). "
            "Keep the two-hand grip stretch bare shaft so collars/bands never pierce the hands in run!"
        )
    return {
        "gate": "weapon_grip_bare_zone",
        "ok": ok,
        "z_lo": float(z_lo),
        "z_hi": float(z_hi),
        "max_grip_radius": float(max_grip_radius),
        "grip_vertex_count": grip_count,
        "max_radius_in_grip_u": round(max_r, 3),
        "offending_vertex_count": off_count,
        "offending_z_range": off_z_rng,
        "warnings": warnings,
    }


def audit_weapon_size_creep(
    bin_or_V: str | Path | dict[str, Any] | Mesh | np.ndarray,
    donor_bin_or_V: str | Path | dict[str, Any] | Mesh | np.ndarray | None = None,
    max_length_u: float = 310.0,
    max_head_width_u: float = 115.0,
    *,
    max_donor_ratio: float = 1.25,
) -> dict[str, Any]:
    """Guard against round-over-round weapon size creep (`METHOD-WEARABLES.md` Pitfall P13).

    Measures total weapon length along the primary axis and working-head width along the broadside axis
    against `max_length_u` (`310 u`) and `max_head_width_u` (`115 u`), plus optional relative ratios
    against a real donor weapon (`donor_bin_or_V`).
    """
    try:
        V, _, _ = _extract_weapon_vf(bin_or_V)
    except FileNotFoundError as exc:
        return {"gate": "weapon_size_creep", "ok": False, "error": str(exc)}
    if len(V) == 0:
        return {"gate": "weapon_size_creep", "ok": False, "error": "Empty weapon vertices."}

    def _measure_dims(V_pts: np.ndarray) -> tuple[float, float, float]:
        _, _, _, _, pa, pb, pc = _weapon_principal_axes(V_pts)
        a_min, a_max = float(pa.min()), float(pa.max())
        length_u = a_max - a_min
        head_sel = pa >= (a_min + 0.60 * max(length_u, 1e-6))
        head_w = float(pb[head_sel].max() - pb[head_sel].min()) if head_sel.any() else float(pb.max() - pb.min())
        depth_u = float(pc[head_sel].max() - pc[head_sel].min()) if head_sel.any() else float(pc.max() - pc.min())
        return length_u, head_w, depth_u

    length_u, head_width_u, head_depth_u = _measure_dims(V)
    figure_heights = length_u / 190.0

    donor_length_u: float | None = None
    donor_head_width_u: float | None = None
    length_ratio: float | None = None
    head_width_ratio: float | None = None
    if donor_bin_or_V is not None:
        try:
            Vd, _, _ = _extract_weapon_vf(donor_bin_or_V)
            if len(Vd) > 0:
                donor_length_u, donor_head_width_u, _ = _measure_dims(Vd)
                length_ratio = length_u / max(donor_length_u, 1e-6)
                head_width_ratio = head_width_u / max(donor_head_width_u, 1e-6)
        except FileNotFoundError:
            pass

    checks: dict[str, bool] = {
        "length_within_peer_cap": bool(length_u <= float(max_length_u)),
        "head_width_within_peer_cap": bool(head_width_u <= float(max_head_width_u)),
    }
    if length_ratio is not None:
        checks["length_ratio_vs_donor_ok"] = bool(length_ratio <= float(max_donor_ratio))
    if head_width_ratio is not None:
        checks["head_width_ratio_vs_donor_ok"] = bool(head_width_ratio <= float(max_donor_ratio) * 1.15)

    warnings: list[str] = []
    if not checks["length_within_peer_cap"]:
        warnings.append(
            f"Pitfall P13 size creep: length={length_u:.1f}u ({figure_heights:.2f} figure-heights) exceeds cap {max_length_u:.1f}u."
        )
    if not checks["head_width_within_peer_cap"]:
        warnings.append(
            f"Pitfall P13 head-width creep: head_width={head_width_u:.1f}u exceeds cap {max_head_width_u:.1f}u."
        )
    if length_ratio is not None and not checks.get("length_ratio_vs_donor_ok", True):
        warnings.append(
            f"Pitfall P13 donor ratio creep: weapon length is {length_ratio:.2f}x donor ({length_u:.1f}u vs {donor_length_u:.1f}u, limit <= {max_donor_ratio:.2f}x)."
        )

    return {
        "gate": "weapon_size_creep",
        "ok": all(checks.values()),
        "length_u": round(length_u, 2),
        "head_width_u": round(head_width_u, 2),
        "head_depth_u": round(head_depth_u, 2),
        "figure_heights": round(figure_heights, 3),
        "donor_length_u": round(donor_length_u, 2) if donor_length_u is not None else None,
        "donor_head_width_u": round(donor_head_width_u, 2) if donor_head_width_u is not None else None,
        "length_ratio": round(length_ratio, 3) if length_ratio is not None else None,
        "head_width_ratio": round(head_width_ratio, 3) if head_width_ratio is not None else None,
        "thresholds": {
            "max_length_u": float(max_length_u),
            "max_head_width_u": float(max_head_width_u),
            "max_donor_ratio": float(max_donor_ratio),
        },
        "checks": checks,
        "warnings": warnings,
    }
