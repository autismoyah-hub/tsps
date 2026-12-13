"""Portable pure-math Jagex crispness & paint-cap audit (Forge v4.0, Track Q1 port).

Computes deterministic mesh-face crispness metrics directly from decoded rev-239 `.bin`
models (`osrs_codec.decode_model` + `osrs_codec.rs2_palette_table()`) using the exact
client integer lighting formula (`light_numbers`, `850 + contrast_stored * 5`) and hue
clustering (`hue_clusters`, `face_geometry`, `outward_sign`) from `research-q1-jagex-quality-judge`.

Privacy / Rule 6 Compliance:
- ZERO game-cache-derived measurements or real-boss z-score constants are committed here.
- Real-boss z-score baselines for `PAINT_DEFICIT` / `GEO_DEFICIT` are loaded strictly at
  runtime via `paths.get_crispness_baseline_json()` (or `OSRS_CRISPNESS_BASELINE_JSON`).
- When no private baseline JSON is present (e.g., `OSRS_FORGE_STRICT_ISOLATION=1`),
  `paint_deficit` returns `None` with `status: "unverified_no_baseline"`.
- This module computes deterministic mesh-face math only (never visual images fed to a VLM judge).
"""
from __future__ import annotations

import collections
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from . import osrs_codec, paths

DE_SEAM = 12.0
DIRECTION = np.array([-30, -50, -30], dtype=np.int64)

PAINT_COMPOSITE_SPEC: list[tuple[str, int]] = [
    ("seam_zigzag", 1),
    ("seam_inflation", 1),
    ("speckle_share", 1),
    ("crumple_share", 1),
    ("shading_noise", 1),
    ("offhue_share", 1),
]
GEO_COMPOSITE_SPEC: list[tuple[str, int]] = [
    ("normal_entropy", -1),
    ("flat_share", 1),
    ("big_face_share", 1),
]

# Q1 Rubric hard paint caps (bosses D4/D5/D9 only)
CAP_OFFHUE_MAX = 0.056
CAP_SPECKLE_MAX = 0.025
CAP_PAINT_DEFICIT_MAX = 1.50
CAP_SLIVER_MAX = 0.20
TARGET_SLIVER = 0.14
# v7.2-frozen Goal v6 Strong-calibrated anti-crush ceilings (measured on Ossuary r17, Drowned Admiral r25, Chest r10)
CAP_REAR34_BELOW_L14_MAX = 0.50
CAP_FRONT34_BELOW_L14_MAX = 0.35
CAP_CRUSH_BELOW_L18_MAX = 0.45


def _fib_dirs(n: int = 192) -> np.ndarray:
    i = np.arange(n) + 0.5
    phi = np.arccos(1.0 - 2.0 * i / n)
    th = math.pi * (1.0 + 5.0 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], axis=1)


_DIRS = _fib_dirs(192)
_PALETTE_TABLE_CACHE: np.ndarray | None = None


def _palette_table() -> np.ndarray:
    global _PALETTE_TABLE_CACHE
    if _PALETTE_TABLE_CACHE is None:
        raw = osrs_codec.rs2_palette_table()
        arr = np.asarray(raw, dtype=np.uint8)
        if arr.ndim == 1:
            r = (arr >> 16) & 0xFF
            g = (arr >> 8) & 0xFF
            b = arr & 0xFF
            arr = np.stack([r, g, b], axis=1).astype(np.uint8)
        _PALETTE_TABLE_CACHE = arr
    return _PALETTE_TABLE_CACHE


def _rgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    c = np.asarray(rgb, dtype=np.float64) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array(
        [[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]],
        dtype=np.float64,
    )
    xyz = (c @ m.T) / np.array([0.95047, 1.0, 1.08883], dtype=np.float64)
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16.0 / 116.0)
    return np.stack([116.0 * f[:, 1] - 16.0, 500.0 * (f[:, 0] - f[:, 1]), 200.0 * (f[:, 1] - f[:, 2])], axis=1)


def _hsl(c: int) -> tuple[int, int, int]:
    ci = int(c) & 0xFFFF
    return (ci >> 10) & 63, (ci >> 7) & 7, ci & 127


def hue_clusters(colours: list[int]) -> dict[int, int]:
    """Neighboring OSRS hues (1 step apart, wrapping at 64) collapse into one family (cmesh.py port)."""
    hs = sorted({_hsl(c)[0] for c in colours if _hsl(c)[1] > 0 and 6 < _hsl(c)[2] < 122})
    m: dict[int, int] = {}
    for i, h in enumerate(hs):
        m[h] = m[hs[i - 1]] if i and (h - hs[i - 1] <= 1) else h
    if len(hs) > 1 and (hs[0] + 64 - hs[-1] <= 1):
        last = m[hs[-1]]
        for h in hs:
            if m[h] == last:
                m[h] = m[hs[0]]
    return m


def _tdiv(a: np.ndarray, b: np.ndarray | int) -> np.ndarray:
    """Integer division toward zero, elementwise (cleanlib.py port)."""
    return np.sign(a) * (np.abs(a) // b)


def face_geometry(V: np.ndarray, F: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    n = np.cross(b - a, c - a)
    norms = np.linalg.norm(n, axis=1)
    area = norms / 2.0
    unit = n / np.maximum(norms, 1e-9)[:, None]
    cen = (a + b + c) / 3.0
    return area, unit, cen


def outward_sign(area: np.ndarray, unit: np.ndarray, cen: np.ndarray) -> float:
    centre = (cen * area[:, None]).sum(axis=0) / max(float(area.sum()), 1e-9)
    return 1.0 if float(((cen - centre) * unit).sum(axis=1) @ area) >= 0.0 else -1.0


def light_numbers(V: np.ndarray, F: np.ndarray, T: np.ndarray, amb: int, con: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Exact RS2 integer vertex & flat light numbers (cleanlib.py port; caller passes 64+ambient, 850+contrast*5)."""
    vi = np.round(V).astype(np.int64)
    a, b, c = vi[F[:, 0]], vi[F[:, 1]], vi[F[:, 2]]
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
    acc = np.zeros((len(V), 3), dtype=np.int64)
    votes = np.zeros(len(V), dtype=np.int64)
    sm = T == 0
    for k in range(3):
        np.add.at(acc, F[sm, k], n[sm])
        np.add.at(votes, F[sm, k], 1)
    den = (con * 65) >> 8
    dot = acc @ DIRECTION
    ln = np.where(votes > 0, amb + _tdiv(dot, den * np.maximum(votes, 1)), -999)
    flat = amb + _tdiv(n @ DIRECTION, den + den // 2)
    return ln, flat, votes


def _load_merged_models(
    model_bins: list[Path],
    *,
    scale: tuple[int, int] = (128, 128),
    ambient: int = 0,
    contrast_stored: int = 0,
) -> dict[str, Any]:
    """Decode and merge one or more rev-239 `.bin` files exactly as `asset_npc.exe merged` + `cleanlib.load` do."""
    all_v: list[np.ndarray] = []
    all_f: list[np.ndarray] = []
    all_c: list[np.ndarray] = []
    all_t: list[np.ndarray] = []
    all_a: list[np.ndarray] = []
    v_off = 0
    sx, sy = int(scale[0]), int(scale[1])
    for p in model_bins:
        m = osrs_codec.decode_model(p.read_bytes())
        v = np.asarray(m["vertices"], dtype=np.int64).reshape(-1, 3)
        if sx != 128 or sy != 128:
            # Match client Model::scale integer arithmetic (truncation toward zero by >> 7 / // 128)
            v = v.copy()
            v[:, 0] = _tdiv(v[:, 0] * sx, 128)
            v[:, 1] = _tdiv(v[:, 1] * sy, 128)
            v[:, 2] = _tdiv(v[:, 2] * sx, 128)
        f = np.asarray(m["faces"], dtype=np.int64).reshape(-1, 3) + v_off
        c = np.asarray(m["colors"], dtype=np.int64)
        t = np.asarray(m["render_types"], dtype=np.int64)
        a = np.asarray(m["alphas"], dtype=np.int64)
        all_v.append(v.astype(np.float64))
        all_f.append(f)
        all_c.append(c)
        all_t.append(t)
        all_a.append(a)
        v_off += len(v)

    V = np.concatenate(all_v, axis=0) if all_v else np.zeros((0, 3), dtype=np.float64)
    F = np.concatenate(all_f, axis=0) if all_f else np.zeros((0, 3), dtype=np.int64)
    C = np.concatenate(all_c, axis=0) if all_c else np.zeros((0,), dtype=np.int64)
    T = np.concatenate(all_t, axis=0) if all_t else np.zeros((0,), dtype=np.int64)
    A = np.concatenate(all_a, axis=0) if all_a else np.zeros((0,), dtype=np.int64)

    area, unit, cen = face_geometry(V, F)
    sign = outward_sign(area, unit, cen)
    ln, flat, votes = light_numbers(V, F, T, 64 + int(ambient), 850 + int(contrast_stored) * 5)
    pl = (C & 127).astype(np.int64)
    lc = np.clip((pl[:, None] * ln[F]) >> 7, 2, 126)
    fl = np.clip((pl * flat) >> 7, 2, 126)
    lc[T == 1] = fl[T == 1][:, None]
    drawn = (A != 255) & (T < 2) & (area > 0)
    return {
        "V": V,
        "F": F,
        "C": C,
        "T": T,
        "A": A,
        "LN": ln,
        "LC": lc,
        "drawn": drawn,
        "area": area,
        "unit": unit * sign,
        "cen": cen,
        "sign": sign,
        "ambient": int(ambient),
        "contrast": int(contrast_stored) * 5,
    }


def _welded(c: dict[str, Any]) -> dict[str, Any]:
    keep = np.nonzero(c["drawn"] & (c["A"] == 0))[0]
    vi = np.rint(c["V"]).astype(np.int64)
    uq, inv = np.unique(vi, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    F = inv[c["F"][keep]]
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    keep, F = keep[ok], F[ok]
    P = uq.astype(np.float64)
    a, b, d = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
    n = np.cross(b - a, d - a)
    norms = np.linalg.norm(n, axis=1)
    ar = norms / 2.0
    unit = (n / np.maximum(norms, 1e-9)[:, None]) * c["sign"]
    cen = (a + b + d) / 3.0

    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], axis=0)
    E.sort(axis=1)
    fid = np.tile(np.arange(len(F)), 3)
    order = np.lexsort((E[:, 1], E[:, 0]))
    E, fid = E[order], fid[order]
    same = (E[1:] == E[:-1]).all(axis=1)
    start = np.concatenate([[True], ~same])
    grp = np.cumsum(start) - 1
    cnt = np.bincount(grp)
    first = np.nonzero(start)[0]
    i0 = first[cnt == 2]
    ea, eb, ev = fid[i0], fid[i0 + 1], E[i0]
    elen = np.linalg.norm(P[ev[:, 0]] - P[ev[:, 1]], axis=1)
    ang = np.degrees(np.arccos(np.clip((unit[ea] * unit[eb]).sum(axis=1), -1.0, 1.0)))
    convex = ((cen[eb] - cen[ea]) * unit[ea]).sum(axis=1) < 0.0
    dih = np.where(convex, ang, -ang)
    hgt = float(np.ptp(P[np.unique(F)][:, 1])) if len(F) else 0.0
    return {
        "F": F,
        "P": P,
        "area": ar,
        "unit": unit,
        "cen": cen,
        "ea": ea,
        "eb": eb,
        "ev": ev,
        "elen": elen,
        "dih": dih,
        "C": c["C"][keep],
        "LC": c["LC"][keep].astype(np.float64),
        "hgt": hgt,
    }


def _seam_chains(ev: np.ndarray) -> list[tuple[list[int], bool]]:
    adj: dict[int, list[tuple[int, int]]] = collections.defaultdict(list)
    for k, (a, b) in enumerate(ev):
        adj[int(a)].append((int(b), k))
        adj[int(b)].append((int(a), k))
    used = np.zeros(len(ev), dtype=bool)
    chains: list[tuple[list[int], bool]] = []

    def walk(v: int, k: int) -> list[int]:
        path = [v]
        while True:
            used[k] = True
            a, b = ev[k]
            w = int(b) if int(a) == v else int(a)
            path.append(w)
            if len(adj[w]) != 2:
                break
            nxt = [kk for (_, kk) in adj[w] if not used[kk]]
            if not nxt:
                break
            v, k = w, nxt[0]
        return path

    for v, lst in adj.items():
        if len(lst) != 2:
            for _, k in lst:
                if not used[k]:
                    chains.append((walk(v, k), False))
    for k in range(len(ev)):
        if not used[k]:
            chains.append((walk(int(ev[k][0]), k), True))
    return chains


def _seam_metrics(g: dict[str, Any], vnormal: np.ndarray) -> tuple[dict[str, float], np.ndarray]:
    P = g["P"]
    tbl = _palette_table()
    lab = _rgb_to_lab(tbl[np.asarray(g["C"], dtype=np.int64) & 0xFFFF])
    dE = np.linalg.norm(lab[g["ea"]] - lab[g["eb"]], axis=1)
    seam = dE > DE_SEAM
    ev = g["ev"][seam]
    chains = _seam_chains(ev)

    turns: list[float] = []
    zig = 0
    zig_n = 0
    infl_num = 0.0
    infl_den = 0.0
    tort: list[float] = []
    for path, _closed in chains:
        X = P[path]
        if len(X) < 3:
            continue
        d = np.diff(X, axis=0)
        ln = np.linalg.norm(d, axis=1)
        if (ln > 1e-9).sum() < 2:
            continue
        u = d / np.maximum(ln, 1e-9)[:, None]
        cosv = np.clip((u[:-1] * u[1:]).sum(axis=1), -1.0, 1.0)
        t = np.degrees(np.arccos(cosv))
        cr = np.cross(u[:-1], u[1:])
        sgn = np.sign((cr * vnormal[path[1:-1]]).sum(axis=1))
        turns.extend(t.tolist())
        big = t > 30.0
        for i in range(1, len(t)):
            zig_n += 1
            if big[i] and big[i - 1] and sgn[i] != 0 and sgn[i] == -sgn[i - 1]:
                zig += 1
        Y = X.copy()
        for _ in range(3):
            Y[1:-1] = 0.25 * Y[:-2] + 0.5 * Y[1:-1] + 0.25 * Y[2:]
        infl_num += float(ln.sum())
        infl_den += float(np.linalg.norm(np.diff(Y, axis=0), axis=1).sum())
        if len(X) >= 5:
            for i in range(len(X) - 4):
                ch = float(np.linalg.norm(X[i + 4] - X[i]))
                pl = float(ln[i : i + 4].sum())
                if ch > 1e-9:
                    tort.append(pl / ch - 1.0)

    nf = len(g["F"])
    parent = np.arange(nf)

    def find(x: int) -> int:
        r = x
        while parent[r] != r:
            r = int(parent[r])
        while parent[x] != r:
            parent[x], x = r, int(parent[x])
        return r

    for a, b in zip(g["ea"][~seam], g["eb"][~seam]):
        ra, rb = find(int(a)), find(int(b))
        if ra != rb:
            parent[ra] = rb
    roots = np.array([find(i) for i in range(nf)])
    _, inv, size = np.unique(roots, return_inverse=True, return_counts=True)
    fsize = size[inv]
    tot = max(float(g["area"].sum()), 1e-9)
    nb = np.bincount(np.concatenate([g["ea"], g["eb"]]), minlength=nf)
    one = (fsize == 1) & (nb >= 3)
    return (
        {
            "seam_zigzag": float(zig / max(zig_n, 1)),
            "seam_turn_mean": float(np.mean(turns)) if turns else 0.0,
            "seam_inflation": float(infl_num / max(infl_den, 1e-9) - 1.0),
            "seam_tortuosity4": float(np.mean(tort)) if tort else 0.0,
            "seam_density": float(g["elen"][seam].sum() / math.sqrt(tot)),
            "speckle_share": float(g["area"][one].sum() / tot),
            "speckle_per_kface": float(one.sum() * 1000.0 / max(nf, 1)),
            "island3_share": float(g["area"][(fsize <= 3) & (nb >= 2)].sum() / tot),
        },
        seam,
    )


def _shape_metrics(g: dict[str, Any], seam: np.ndarray) -> dict[str, float | int]:
    inm = ~seam
    L, dih = g["elen"], g["dih"]
    w = L[inm]
    dd = dih[inm]
    nf = len(g["F"])
    conv = np.zeros(nf, dtype=bool)
    conc = np.zeros(nf, dtype=bool)
    m8 = inm & (np.abs(dih) > 8.0)
    for side in ("ea", "eb"):
        conv[g[side][m8 & (dih > 0.0)]] = True
        conc[g[side][m8 & (dih < 0.0)]] = True
    crumple = conv & conc
    tot = max(float(g["area"].sum()), 1e-9)
    lit = g["LC"].mean(axis=1)
    acc = np.zeros(nf, dtype=np.float64)
    cnt = np.zeros(nf, dtype=np.float64)
    ea, eb = g["ea"][inm], g["eb"][inm]
    np.add.at(acc, ea, lit[eb])
    np.add.at(cnt, ea, 1.0)
    np.add.at(acc, eb, lit[ea])
    np.add.at(cnt, eb, 1.0)
    has = cnt > 0
    noise = np.abs(lit[has] - acc[has] / cnt[has])
    mu = float(np.average(dd, weights=w)) if len(w) and float(w.sum()) > 0 else 0.0
    bins = np.argmax(g["unit"] @ _DIRS.T, axis=1)
    hist = np.bincount(bins, weights=g["area"], minlength=len(_DIRS))
    p = hist / max(float(hist.sum()), 1e-9)
    p = p[p > 0]
    big = g["area"] > (0.04 * g["hgt"]) ** 2
    return {
        "crumple_share": float(g["area"][crumple].sum() / tot),
        "in_mat_dih_std": float(math.sqrt(np.average((dd - mu) ** 2, weights=w))) if len(w) and float(w.sum()) > 0 else 0.0,
        "shading_noise": float(np.average(noise, weights=g["area"][has])) if has.any() else 0.0,
        "normal_entropy": float(-(p * np.log2(p)).sum()) if len(p) else 0.0,
        "flat_share": float(w[np.abs(dd) < 3.0].sum() / max(float(w.sum()), 1e-9)) if len(w) else 0.0,
        "big_face_share": float(g["area"][big].sum() / tot),
        "faces": int(nf),
    }


def _palette_metrics(g: dict[str, Any]) -> dict[str, float | int]:
    C = np.asarray(g["C"], dtype=np.int64) & 0xFFFF
    a = g["area"]
    tot = max(float(a.sum()), 1e-9)
    S = (C >> 7) & 7
    Lp = C & 127
    lit = g["LC"].mean(axis=1)
    uc, inv = np.unique(C, return_inverse=True)
    ca = np.bincount(inv, weights=a) / tot
    fam_map = hue_clusters([int(x) for x in uc.tolist()])

    def fam(c: int) -> str:
        h, s, l = _hsl(c)
        if l <= 6:
            return "k"
        if l >= 122:
            return "w"
        if s == 0:
            return "g"
        return str(fam_map.get(h, h))

    fams = np.array([fam(int(c)) for c in uc])
    fa: collections.Counter[str] = collections.Counter()
    for f_str, share in zip(fams, ca):
        fa[str(f_str)] += float(share)
    hue_fams = [f for f, x in fa.items() if x >= 0.02 and f not in ("k", "w", "g")]
    top2 = [f for f, _ in sorted(((f, x) for f, x in fa.items() if f not in ("k", "w", "g")), key=lambda t: -t[1])[:2]]
    sat = S >= 4
    fam_face = fams[inv]
    off = sat & ~np.isin(fam_face, top2)
    pr = ca[ca > 0]
    return {
        "colours": int(len(uc)),
        "colour_entropy": float(-(pr * np.log2(pr)).sum()) if len(pr) else 0.0,
        "hue_families": int(len(hue_fams)),
        "sat_mean": float(np.average(S, weights=a)) if len(a) else 0.0,
        "garish_share": float(a[(S >= 5) & (Lp >= 40)].sum() / tot),
        "offhue_share": float(a[off].sum() / tot),
        "dead_black": float(a[lit <= 12].sum() / tot),
        "midtone": float(a[(lit >= 25) & (lit <= 80)].sum() / tot),
    }


def _sliver_share(c: dict[str, Any]) -> float:
    V = c["V"]
    F = c["F"][c["drawn"]]
    if len(F) == 0:
        return 0.0
    a, b, d = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    Ls = np.stack([np.linalg.norm(a - b, axis=1), np.linalg.norm(b - d, axis=1), np.linalg.norm(d - a, axis=1)], axis=1)
    ar = np.linalg.norm(np.cross(b - a, d - a), axis=1) / 2.0
    h = 2.0 * ar / np.maximum(Ls.max(axis=1), 1e-9)
    return float(((Ls.max(axis=1) / np.maximum(h, 1e-9)) > 6.0).mean())


def _compute_composites(metrics: dict[str, Any], baseline_json: Path | None) -> dict[str, Any]:
    if baseline_json is None or not baseline_json.is_file():
        return {
            "paint_deficit": None,
            "geo_deficit": None,
            "baseline_status": "unverified_no_baseline",
            "baseline_path": None,
        }
    rows = json.loads(baseline_json.read_text(encoding="utf-8"))
    real = [r for r in rows.values() if isinstance(r, dict) and r.get("group") == "real"]
    if not real:
        return {
            "paint_deficit": None,
            "geo_deficit": None,
            "baseline_status": "unverified_no_baseline",
            "baseline_path": str(baseline_json),
        }
    out: dict[str, Any] = {
        "baseline_status": "loaded",
        "baseline_path": str(baseline_json),
        "baseline_real_count": len(real),
    }
    for key, spec in (("paint_deficit", PAINT_COMPOSITE_SPEC), ("geo_deficit", GEO_COMPOSITE_SPEC)):
        zs = []
        for m_name, sgn in spec:
            v = np.array([float(x[m_name]) for x in real], dtype=np.float64)
            sd = float(v.std()) or 1e-9
            zs.append(sgn * (float(metrics[m_name]) - float(v.mean())) / sd)
        out[key] = float(np.mean(zs))
    return out


def audit_jagex_crispness(
    model_bins: list[str | Path] | str | Path,
    *,
    scale: tuple[int, int] = (128, 128),
    ambient: int = 0,
    contrast_stored: int = 0,
    baseline_json: str | Path | None = None,
    apply_boss_caps: bool = True,
) -> dict[str, Any]:
    """Compute Jagex crispness metrics & Q1 paint caps directly on rev-239 `.bin` file(s)."""
    if isinstance(model_bins, (str, Path)):
        p = Path(model_bins)
        if p.suffix.lower() == ".json":
            cfg = json.loads(p.read_text(encoding="utf-8"))
            bins = [Path(m) if Path(m).is_absolute() else (p.parent / m) for m in cfg["models"]]
            sc = cfg.get("scale", [128, 128])
            scale = (int(sc[0]), int(sc[1]))
            ambient = int(cfg.get("ambient", 0))
            contrast_stored = int(cfg.get("contrast", 0))
        else:
            bins = [p]
    else:
        bins = [Path(x) for x in model_bins]

    missing = [str(b) for b in bins if not b.is_file()]
    if missing:
        return {"gate": "jagex_crispness_caps", "ok": False, "status": "missing_models", "missing": missing}

    c = _load_merged_models(bins, scale=scale, ambient=ambient, contrast_stored=contrast_stored)
    g = _welded(c)
    vn = np.zeros((len(g["P"]), 3), dtype=np.float64)
    for k in range(3):
        np.add.at(vn, g["F"][:, k], g["unit"] * g["area"][:, None])
    vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-9)[:, None]

    sm, seam = _seam_metrics(g, vn)
    sh = _shape_metrics(g, seam)
    pal = _palette_metrics(g)
    sliver = _sliver_share(c)

    metrics: dict[str, Any] = {"height": g["hgt"], "sliver_share": sliver}
    metrics.update(sm)
    metrics.update(sh)
    metrics.update(pal)

    bpath = Path(baseline_json) if baseline_json else paths.get_crispness_baseline_json()
    comp = _compute_composites(metrics, bpath)
    metrics["paint_deficit"] = comp["paint_deficit"]
    metrics["geo_deficit"] = comp["geo_deficit"]

    offhue_exceeded = metrics["offhue_share"] > CAP_OFFHUE_MAX
    speckle_exceeded = metrics["speckle_share"] > CAP_SPECKLE_MAX
    pd_val = metrics["paint_deficit"]
    pd_exceeded = (pd_val is not None) and (pd_val > CAP_PAINT_DEFICIT_MAX)
    sliver_exceeded = sliver > CAP_SLIVER_MAX

    cap_tier: str | None = None
    reasons: list[str] = []
    if apply_boss_caps:
        if (offhue_exceeded and speckle_exceeded) or pd_exceeded:
            cap_tier = "Clearly below"
        elif offhue_exceeded or speckle_exceeded:
            cap_tier = "Usable"
        if offhue_exceeded:
            reasons.append(f"offhue_share={metrics['offhue_share']:.4f} > {CAP_OFFHUE_MAX}")
        if speckle_exceeded:
            reasons.append(f"speckle_share={metrics['speckle_share']:.4f} > {CAP_SPECKLE_MAX}")
        if pd_exceeded:
            reasons.append(f"paint_deficit={pd_val:.4f} > {CAP_PAINT_DEFICIT_MAX}")
        if sliver_exceeded:
            reasons.append(f"sliver_share={sliver:.4f} > {CAP_SLIVER_MAX}")

    status = "ok"
    if comp["baseline_status"] != "loaded":
        status = comp["baseline_status"]
    elif reasons:
        status = "capped_reject"

    ok = (status == "ok") if apply_boss_caps else (comp["baseline_status"] == "loaded")
    return {
        "gate": "jagex_crispness_caps",
        "ok": ok,
        "status": status,
        "cap_tier": cap_tier,
        "reasons": reasons,
        "baseline_status": comp["baseline_status"],
        "models": [str(b) for b in bins],
        "metrics": metrics,
        "caps": {
            "offhue_share_max": CAP_OFFHUE_MAX,
            "speckle_share_max": CAP_SPECKLE_MAX,
            "paint_deficit_max": CAP_PAINT_DEFICIT_MAX,
            "sliver_share_max": CAP_SLIVER_MAX,
            "sliver_share_target": TARGET_SLIVER,
        },
        "telemetry_only_note": "crumple_share and seam_zigzag are telemetry only (never hard caps).",
    }
