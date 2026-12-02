"""a22lib.py — Modern OSRS Revision-239 Archive 22 Maya Weighted Skeletal Animation Codec,
Evaluator, Authoring Math, and Cache Packer.

Exact Python mirror of the native rev-239 Rust client:
  - src/model.rs            (Format::SkinnedExtended 0xFFFD with per-vertex bone_weights)
  - src/animation.rs        (Sequence opcodes 13/15/2/5/8/17; Skeleton Maya bone hierarchy tail)
  - src/cached_animation.rs (Archive 22 channel layout)
  - src/curve.rs            (Maya Hermite & weighted cubic Bezier evaluator + Brent root solver)
  - src/skeletal.rs         (Rig::new, compose, global, inverse_bind, Model::skin linear blend)
  - src/disk_cache.rs       (Archive 22, 1, 2, 7, 255 reference table & sector packing)
"""
from __future__ import annotations

import copy
import gzip
import io
import json
import math
import pathlib
import shutil
import struct
import sys
import zlib
from typing import Any

import numpy as np

import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402

CACHE_DEFAULT = pathlib.Path(_AP.fix('<OSRS_CACHE_239>'))

# Pull read/write cache container helpers from animlib & bonecodec when available,
# while also keeping a22lib self-contained for all core codecs.
for _sub in ("research-animation", "research-bosses", "research-effects2"):
    _p = _AP.fix('<ROOT>/studies/' + _sub)
    if _p not in sys.path:
        sys.path.append(_p)

import animlib as A
import bonecodec as BC

F32_MAX = struct.unpack(">f", struct.pack(">f", 3.4028234663852886e38))[0]
F32_EPS = float(np.finfo(np.float32).eps)

# ---------------------------------------------------------------------------
# Re-exported byte-exact codecs (verified against all rev-239 cache files)
# ---------------------------------------------------------------------------
decode_model = BC.decode_model
encode_model = BC.encode_model
decode_base = BC.decode_base
encode_base = BC.encode_base
decode_anim = BC.decode_anim
encode_anim = BC.encode_anim
decode_sequence = A.decode_sequence
encode_sequence = A.encode_sequence


# ---------------------------------------------------------------------------
# Exact port of rust-client/src/curve.rs (Curve::evaluate)
# ---------------------------------------------------------------------------
def _f32(x: float) -> float:
    return float(np.float32(x))


def _poly(c: list[float], x: float) -> float:
    val = c[-1]
    for v in reversed(c[:-1]):
        val = v + x * val
    return val


def _brent(c: list[float], a: float, b: float) -> float:
    fa, fb = _poly(c, a), _poly(c, b)
    if abs(fa) < F32_EPS:
        return a
    if abs(fb) < F32_EPS:
        return b
    point, fp, d, e = a, fa, b - a, b - a
    reset = True
    for _ in range(128):
        if reset:
            point, fp, d, e = a, fa, b - a, b - a
            reset = False
        if abs(fp) < abs(fb):
            a, b, point = b, point, a
            fa, fb, fp = fb, fp, fa
        tol = 2.0 * F32_EPS * abs(b)
        mid = (point - b) * 0.5
        if abs(mid) <= tol or fb == 0.0:
            return b
        if abs(e) < tol or abs(fa) <= abs(fb):
            d = e = mid
        else:
            ratio = fb / fa
            if a == point:
                p = ratio * (2.0 * mid)
                q = 1.0 - ratio
            else:
                q_ = fa / fp
                r_ = fb / fp
                p = ((q_ - r_) * (q_ * (2.0 * mid)) - (b - a) * (r_ - 1.0)) * ratio
                q = (q_ - 1.0) * (r_ - 1.0) * (ratio - 1.0)
            if p > 0.0:
                q = -q
            else:
                p = -p
            ratio = e
            e = d
            if 2.0 * p < 3.0 * mid * q - abs(tol * q) and p < abs(0.5 * ratio * q):
                d = p / q
            else:
                d = e = mid
        a, fa = b, fb
        if abs(d) > tol:
            b += d
        elif mid > 0.0:
            b += tol
        else:
            b -= tol
        fb = _poly(c, b)
        if fp != 0.0 and fb * (fp / abs(fp)) > 0.0:
            reset = True
    return b


def _roots(
    inp: list[float], low: float, include_low: bool, high: float, include_high: bool
) -> list[float] | None:
    deg = len(inp) - 1
    s = sum(abs(v) for v in inp)
    tol = (abs(low) + abs(high)) * (deg + 1) * F32_EPS
    if s <= tol:
        return None
    c = [(1.0 / s) * v for v in inp]
    while deg > 0 and abs(c[deg]) < tol:
        deg -= 1
    c = c[: deg + 1]
    out: list[float] = []
    if deg == 0:
        return out
    if deg == 1:
        root = -c[0] / c[1]
        lo_ok = (low < tol + root) if include_low else (low < root - tol)
        hi_ok = (high > root - tol) if include_high else (high > tol + root)
        if lo_ok and hi_ok:
            if include_low and root < low:
                root = low
            elif include_high and root > high:
                root = high
            out.append(root)
        return out
    deriv = [c[i] * float(i) for i in range(1, deg + 1)]
    stationary = _roots(deriv, low, False, high, False)
    if stationary is None:
        return out
    last, last_val, skip = low, _poly(c, low), False
    if abs(last_val) <= tol and include_low:
        out.append(low)
    for i in range(len(stationary) + 1):
        if i == len(stationary):
            skip = False
            end = high
        else:
            end = stationary[i]
        val = _poly(c, end)
        if skip:
            skip = False
        elif abs(val) < tol:
            if i != len(stationary) or include_high:
                out.append(end)
                skip = True
        elif (last_val < 0.0 < val) or (last_val > 0.0 > val):
            root = _brent(c, last, end)
            out.append(root)
            if len(out) > 1 and out[-2] >= out[-1] - tol:
                out[-2] = (out[-2] + out[-1]) * 0.5
                out.pop()
        last, last_val = end, val
    return out


def evaluate_curve(curve: dict[str, Any], time: float) -> float:
    """Port of rust-client/src/curve.rs Curve::evaluate."""
    keys = curve["keys"]
    if not keys or not math.isfinite(time):
        return 0.0
    first = keys[0]
    last = keys[-1]
    if time < float(first[0]):
        return _extrapolate_curve(curve, time, True)
    if time > float(last[0]):
        return _extrapolate_curve(curve, time, False)
    # partition_point(|k| k.time as i32 <= time as i32).saturating_sub(1)
    t_int = int(time)
    lo, hi = 0, len(keys)
    while lo < hi:
        mid = (lo + hi) // 2
        if int(keys[mid][0]) <= t_int:
            lo = mid + 1
        else:
            hi = mid
    idx = max(0, lo - 1)
    a = keys[idx]
    ox, oy = float(a[4]), float(a[5])
    if ox == 0.0 and oy == 0.0:
        return float(a[1])
    if ox >= F32_MAX * 0.999999 and oy >= F32_MAX * 0.999999:
        if time != float(a[0]) and idx + 1 < len(keys):
            return float(keys[idx + 1][1])
        return float(a[1])
    if idx + 1 >= len(keys):
        return float(a[1])
    b = keys[idx + 1]
    x0, y0, x3, y3 = float(a[0]), float(a[1]), float(b[0]), float(b[1])
    x1 = x0 + 0.33333334 * ox
    y1 = oy * 0.33333334 + y0
    x2 = x3 - 0.33333334 * float(b[2])
    y2 = y3 - float(b[3]) * 0.33333334
    span = x3 - x0
    if not curve["weighted"]:
        slope0 = (y1 - y0) / (x1 - x0) if (x1 - x0) != 0.0 else 0.0
        slope1 = (y3 - y2) / (x3 - x2) if (x3 - x2) != 0.0 else 0.0
        dy = y3 - y0
        inv = 1.0 / (span * span)
        m0 = span * slope0
        m1 = span * slope1
        c0 = inv * (m0 + m1 - dy - dy) / span
        c1 = (dy + dy + dy - m0 - m0 - m1) * inv
        dt = time - x0
        return y0 + dt * (slope0 + (c1 + dt * c0) * dt)

    u = (x1 - x0) / span
    v = (x2 - x0) / span
    linear = abs(u - 0.33333334) < 1e-7 and abs(v - 0.6666667) < 1e-7
    orig_u, orig_v = u, v
    u = max(0.0, u)
    v = min(1.0, v)
    eps = F32_EPS
    if u > 1.0 or v < -1.0:
        v = max(0.0, 1.0 - v)
        if u > 1.0 or v > 1.0:
            curv = 1.0 + u * (u - 2.0 + v) + (v - 2.0) * v
            if curv + eps > 0.0:
                if eps + u < 1.3333334:
                    p_ = u - 2.0
                    q_ = u - 1.0
                    rt = math.sqrt(max(0.0, p_ * p_ - q_ * 4.0 * q_))
                    upper = (-p_ + rt) * 0.5
                    if v + eps > upper:
                        v = upper - eps
                    else:
                        lower = 0.5 * (-p_ - rt)
                        if v < lower + eps:
                            v = lower + eps
                else:
                    u = 1.3333334 - eps
                    v = 0.33333334 - eps
        v = 1.0 - v
    if u != orig_u and orig_u != 0.0:
        y1 = y0 + (y1 - y0) * u / orig_u
    if v != orig_v and orig_v != 0.0:
        y2 = y3 - (y3 - y2) * (1.0 - v) / (1.0 - orig_v)
    d0, d1, d2 = u, v - u, 1.0 - v
    d_ = d1 - d0
    xcoeff = [0.0, d0 + d0 + d0, d_ + d_ + d_, d2 - d1 - d_]
    d0, d1, d2 = y1 - y0, y2 - y1, y3 - y2
    d_ = d1 - d0
    ycoeff = [y0, d0 + d0 + d0, d_ + d_ + d_, d2 - d1 - d_]
    if time == x0:
        frac = 0.0
    elif time == x3:
        frac = 1.0
    else:
        frac = (time - x0) / (x3 - x0)
    if linear:
        t = frac
    else:
        rs = _roots([-frac, xcoeff[1], xcoeff[2], xcoeff[3]], 0.0, True, 1.0, True) or []
        t = rs[0] if len(rs) == 1 else 0.0
    return t * (ycoeff[1] + (t * ycoeff[3] + ycoeff[2]) * t) + ycoeff[0]


def _extrapolate_curve(curve: dict[str, Any], time: float, before: bool) -> float:
    keys = curve["keys"]
    a, b = keys[0], keys[-1]
    mode = curve["before"] if before else curve["after"]
    if mode == 0:
        return float(a[1] if before else b[1])
    start, end = float(a[0]), float(b[0])
    span = end - start
    if span == 0.0:
        return float(a[1])
    ratio = (time - end) / span if time > end else (time - start) / span
    integral = float(int(ratio))
    local = abs(ratio - integral) * span
    cycles = abs(integral + 1.0)
    half = cycles / 2.0
    odd = half - float(int(half))
    if before:
        if mode == 4:
            local = local + start if odd != 0.0 else end - local
        elif mode in (2, 3):
            local = end - local
        elif mode == 1:
            return float(a[1]) - float(a[3]) * (start - time) / float(a[2]) if a[2] != 0.0 else float(a[1])
    else:
        if mode == 4:
            local = end - local if odd != 0.0 else local + start
        elif mode in (2, 3):
            local = local + start
        elif mode == 1:
            return float(b[1]) + float(b[5]) * (time - end) / float(b[4]) if b[4] != 0.0 else float(b[1])
    val = evaluate_curve(curve, max(start, min(end, local)))
    if mode == 3:
        delta = float(b[1]) - float(a[1])
        val = val - cycles * delta if before else val + delta * cycles
    return val


# ---------------------------------------------------------------------------
# Exact port of rust-client/src/skeletal.rs (Rig, compose, skin)
# ---------------------------------------------------------------------------
def _mat_from_colmajor(m16: list[float] | np.ndarray) -> np.ndarray:
    """Convert 16 column-major floats into standard (4, 4) row-major numpy array."""
    return np.array(m16, dtype=np.float64).reshape((4, 4), order="F")


def _colmajor_from_mat(M: np.ndarray) -> list[float]:
    """Convert standard (4, 4) numpy array into 16 column-major floats."""
    return [float(np.float32(v)) for v in np.asarray(M, dtype=np.float64).reshape(16, order="F")]


def _quat_product_rs(a: tuple[float, float, float, float], b: tuple[float, float, float, float]):
    """Exact port of skeletal.rs quaternion_product(a, b) (note: computes Hamilton b * a!)."""
    return (
        b[1] * a[2] + (a[3] * b[0] + a[0] * b[3]) - a[1] * b[2],
        a[0] * b[2] + (a[1] * b[3] - b[0] * a[2] + b[1] * a[3]),
        a[3] * b[2] + (a[1] * b[0] + a[2] * b[3] - b[1] * a[0]),
        b[3] * a[3] - a[0] * b[0] - b[1] * a[1] - a[2] * b[2],
    )


def compose_rs(rotation: list[float] | tuple[float, float, float],
               translation: list[float] | tuple[float, float, float],
               scale: list[float] | tuple[float, float, float] = (1.0, 1.0, 1.0)) -> np.ndarray:
    """Exact port of skeletal.rs compose(rotation, translation, scale) -> (4, 4) matrix.

    Note: Because skeletal.rs loops axis in [2, 0, 1] with reversed quaternion_product(q, r),
    the rotation matrix equals R_y(ry) @ R_x(rx) @ R_z(rz), and rows are scaled by scale[row].
    """
    q = (0.0, 0.0, 0.0, 1.0)
    for axis in (2, 0, 1):
        half = float(rotation[axis]) * 0.5
        r = [0.0, 0.0, 0.0, math.cos(half)]
        r[axis] = math.sin(half)
        q = _quat_product_rs(q, tuple(r))
    x, y, z, w = q
    ww, wx, wy, wz = w * w, w * x, w * y, w * z
    xx, xy, xz, yy, yz, zz = x * x, y * x, x * z, y * y, y * z, z * z
    M = np.eye(4, dtype=np.float64)
    # Column 0
    M[0, 0] = ww + xx - zz - yy
    M[1, 0] = wz + (xy + wz + xy)
    M[2, 0] = xz + (xz - wy - wy)
    # Column 1
    M[0, 1] = xy + (xy - wz - wz)
    M[1, 1] = yy + ww - xx - zz
    M[2, 1] = yz + (wx + yz) + wx
    # Column 2
    M[0, 2] = wy + xz + xz + wy
    M[1, 2] = yz - wx - wx + yz
    M[2, 2] = zz + ww - yy - xx
    for row in range(3):
        M[row, :3] *= float(scale[row])
    M[0, 3] = float(translation[0])
    M[1, 3] = float(translation[1])
    M[2, 3] = float(translation[2])
    return M


def decompose_compose_euler(R: np.ndarray) -> tuple[float, float, float]:
    """Exact inverse of compose_rs rotation part: returns (rx, ry, rz) such that
    compose_rs((rx, ry, rz), (0,0,0), (1,1,1))[:3, :3] == R.

    Since R = R_y(ry) @ R_x(rx) @ R_z(rz):
      R[1, 2] = -sin(rx)
      R[0, 2] =  cos(rx) * sin(ry),   R[2, 2] = cos(rx) * cos(ry)
      R[1, 0] =  cos(rx) * sin(rz),   R[1, 1] = cos(rx) * cos(rz)
    """
    s = float(np.clip(-R[1, 2], -1.0, 1.0))
    rx = math.asin(s)
    cx = math.cos(rx)
    if abs(cx) > 1e-6:
        ry = math.atan2(float(R[0, 2]), float(R[2, 2]))
        rz = math.atan2(float(R[1, 0]), float(R[1, 1]))
    else:
        # Gimbal lock (rx = +/- pi/2): set rz = 0, solve ry from R[0, 0], R[2, 0]
        rz = 0.0
        ry = math.atan2(-float(R[2, 0]), float(R[0, 0]))
    return (rx, ry, rz)


def _rotations_rs(inv_M: np.ndarray) -> list[float]:
    """Exact port of skeletal.rs rotations(inverse) (note: inv_M is 4x4 numpy matrix)."""
    # Column-major indexing: inverse[6] = inv_M[2, 1], inverse[2] = inv_M[2, 0],
    # inverse[10] = inv_M[2, 2], inverse[4] = inv_M[0, 1], inverse[5] = inv_M[1, 1],
    # inverse[1] = inv_M[1, 0], inverse[0] = inv_M[0, 0]
    x = -math.asin(max(-1.0, min(1.0, float(inv_M[2, 1]))))
    if abs(math.cos(x)) > 0.005:
        y = math.atan2(float(inv_M[2, 0]), float(inv_M[2, 2]))
        z = math.atan2(float(inv_M[0, 1]), float(inv_M[1, 1]))
    else:
        y0 = math.atan2(float(inv_M[1, 0]), float(inv_M[0, 0]))
        y = y0 if inv_M[2, 1] < 0.0 else -y0
        z = 0.0
    return [x, y, z]


class Rig:
    """Exact port of rust-client/src/skeletal.rs Rig."""

    def __init__(self, base: dict[str, Any], pose: int = 0):
        self.base = base
        self.pose = pose
        bones = base["bones"]
        self.nbones = len(bones)
        self.parents = [b["parent"] for b in bones]
        self.local_rest = [_mat_from_colmajor(b["matrices"][pose]) for b in bones]
        self.global_rest = self._solve_globals(self.local_rest)
        self.inverse_bind = [np.linalg.inv(G) for G in self.global_rest]
        self.rest_rot = [_rotations_rs(np.linalg.inv(M)) for M in self.local_rest]
        self.rest_trans = [[float(M[0, 3]), float(M[1, 3]), float(M[2, 3])] for M in self.local_rest]
        self.rest_scale = [
            [float(np.linalg.norm(M[:3, col])) for col in range(3)]
            for M in self.local_rest
        ]

    def _solve_globals(self, locals_: list[np.ndarray]) -> list[np.ndarray]:
        cache: list[np.ndarray | None] = [None] * self.nbones

        def solve(i: int) -> np.ndarray:
            if cache[i] is not None:
                return cache[i]
            p = self.parents[i]
            M = solve(p) @ locals_[i] if p >= 0 else locals_[i]
            cache[i] = M
            return M

        return [solve(i) for i in range(self.nbones)]

    def local_matrices(self, anim: dict[str, Any], time: float) -> list[np.ndarray]:
        rot = [list(r) for r in self.rest_rot]
        trans = [list(t) for t in self.rest_trans]
        scale = [list(s) for s in self.rest_scale]
        # Note: cached_animation.rs keeps last channel per (kind==1, target, component)
        for ch in anim["channels"]:
            if ch["kind"] != 1:
                continue
            code = ch["channel"]
            if not (1 <= code <= 9):
                continue
            comp = code - 1
            val = evaluate_curve(ch["curve"], time)
            tgt = ch["target"]
            if comp < 3:
                rot[tgt][comp] = val
            elif comp < 6:
                trans[tgt][comp - 3] = val
            else:
                scale[tgt][comp - 6] = val
        return [compose_rs(rot[i], trans[i], scale[i]) for i in range(self.nbones)]

    def skin_matrices(self, anim: dict[str, Any], time: float) -> np.ndarray:
        """Return (nbones, 4, 4) array of skinning matrices (global_anim @ inverse_bind)."""
        locals_ = self.local_matrices(anim, time)
        globals_ = self._solve_globals(locals_)
        return np.stack([globals_[i] @ self.inverse_bind[i] for i in range(self.nbones)], axis=0)


def skin_vertices(verts_osrs: np.ndarray, bone_weights: list[list[tuple[int, int]]], skin_mats: np.ndarray) -> np.ndarray:
    """Exact port of skeletal.rs Model::skin.

    verts_osrs: (N, 3) float array in OSRS cache coordinates (x right, y DOWN, z depth).
    skin_mats: (B, 4, 4) array from Rig.skin_matrices.
    Returns (N, 3) deformed vertices in OSRS cache coordinates.
    """
    V = np.asarray(verts_osrs, dtype=np.float64)
    out = V.copy()
    nb = len(skin_mats)
    # Vectorized fast path when max influences <= 8
    max_k = max((len(w) for w in bone_weights), default=0)
    if max_k == 0:
        return out
    N = len(V)
    idx_arr = np.zeros((N, max_k), dtype=np.int32)
    w_arr = np.zeros((N, max_k), dtype=np.float64)
    has_w = np.zeros(N, dtype=bool)
    for i, ws in enumerate(bone_weights):
        if not ws:
            continue
        has_w[i] = True
        for k, (b, wt) in enumerate(ws):
            if 0 <= b < nb:
                idx_arr[i, k] = b
                w_arr[i, k] = wt / 255.0
    # Blended (N, 4, 4) matrices for vertices with weights
    M_blend = np.einsum("nk,nkij->nij", w_arr[has_w], skin_mats[idx_arr[has_w]])
    vm = V[has_w].copy()
    vm[:, 1] = -vm[:, 1]
    vm[:, 2] = -vm[:, 2]
    res = np.einsum("nij,nj->ni", M_blend[:, :3, :3], vm) + M_blend[:, :3, 3]
    res[:, 1] = -res[:, 1]
    res[:, 2] = -res[:, 2]
    out[has_w] = res
    return out


# ---------------------------------------------------------------------------
# Authoring helpers: pure-translation Maya skeleton + smooth Hermite curves
# ---------------------------------------------------------------------------
def build_maya_base(
    joints_maya: list[tuple[str, int, tuple[float, float, float]]],
    classic_types: list[int] | None = None,
    classic_labels: list[list[int]] | None = None,
) -> dict[str, Any]:
    """Create a valid Archive 1 Skeleton dict with pure-translation local rest matrices.

    joints_maya: list of (name, parent_index_or_-1, (x_maya, y_maya, z_maya)).
      Remember: Maya coords from OSRS cache coords (x, y_down, z) are (x, -y_down, -z).
    """
    positions = [np.array(pos, dtype=np.float64) for _, _, pos in joints_maya]
    bones = []
    for i, (_name, parent, _pos) in enumerate(joints_maya):
        local_t = positions[i] - positions[parent] if parent >= 0 else positions[i]
        M = np.eye(4, dtype=np.float64)
        M[:3, 3] = local_t
        bones.append(
            dict(
                parent=int(parent),
                matrices=[_colmajor_from_mat(M)],
                extra=[[0.0, 0.0, 0.0]],
            )
        )
    return dict(
        types=list(classic_types or []),
        labels=list(classic_labels or []),
        bones=bones,
        poses=1,
        _tail=b"",
    )


def unwrap_euler_track(eulers: np.ndarray) -> np.ndarray:
    """Continuously unwrap (T, 3) Euler angles (radians) so curves never jump by 2*pi."""
    out = np.asarray(eulers, dtype=np.float64).copy()
    for axis in range(3):
        out[:, axis] = np.unwrap(out[:, axis])
    return out


def make_hermite_curve(
    times: list[int],
    values: list[float],
    closed_loop: bool = False,
    byte0: int = 0,
) -> dict[str, Any]:
    """Build an unweighted Maya Hermite cubic spline curve (weighted=0) from (times, values).

    Uses Catmull-Rom / finite-difference C1 slopes so the client's Curve::evaluate
    produces smooth 50 fps interpolation with exact keyframe values at every key time.
    """
    assert len(times) == len(values) and len(times) >= 1
    n = len(times)
    if n == 1:
        return dict(
            byte0=byte0,
            before=0,
            after=0,
            weighted=0,
            keys=[[int(times[0]), float(values[0]), 1.0, 0.0, 1.0, 0.0]],
        )
    slopes = [0.0] * n
    for i in range(n):
        if i == 0:
            if closed_loop and n >= 3:
                dt = (times[1] - times[0]) + (times[-1] - times[-2])
                slopes[i] = (values[1] - values[-2]) / dt if dt > 0 else 0.0
            else:
                dt = times[1] - times[0]
                slopes[i] = (values[1] - values[0]) / dt if dt > 0 else 0.0
        elif i == n - 1:
            if closed_loop and n >= 3:
                slopes[i] = slopes[0]
            else:
                dt = times[-1] - times[-2]
                slopes[i] = (values[-1] - values[-2]) / dt if dt > 0 else 0.0
        else:
            dt = times[i + 1] - times[i - 1]
            slopes[i] = (values[i + 1] - values[i - 1]) / dt if dt > 0 else 0.0

    keys = []
    for i in range(n):
        dt_in = float(times[i] - times[i - 1]) if i > 0 else 1.0
        dt_out = float(times[i + 1] - times[i]) if i + 1 < n else 1.0
        # For unweighted curve.rs: slope0 = oy / ox, slope1 = iy / ix
        # Setting ix = dt_in, iy = slopes[i] * dt_in, ox = dt_out, oy = slopes[i] * dt_out
        keys.append(
            [
                int(times[i]),
                float(np.float32(values[i])),
                float(np.float32(dt_in)),
                float(np.float32(slopes[i] * dt_in)),
                float(np.float32(dt_out)),
                float(np.float32(slopes[i] * dt_out)),
            ]
        )
    return dict(byte0=byte0, before=0, after=0, weighted=0, keys=keys)


def build_a22_anim(
    base_id: int,
    base: dict[str, Any],
    world_mats_per_frame: np.ndarray,
    closed_loop: bool = False,
    sample_stride: int = 1,
    eps: float = 1e-5,
) -> dict[str, Any]:
    """Encode a (T, B, 4, 4) sequence of Maya-space bone world matrices into an Archive 22 dict.

    T = number of client ticks (each tick = 20ms = 50fps).
    For seamless loops (closed_loop=True), frame T wraps seamlessly back to frame 0
    (we include an end knot at time T matching frame 0 so interpolation on [0..T-1] is exact).
    """
    T, B = world_mats_per_frame.shape[:2]
    assert B == len(base["bones"]), (B, len(base["bones"]))
    rig = Rig(base, 0)
    parents = rig.parents

    # Convert world matrices to parent-relative local matrices, then decompose rot/trans/scale
    rots = np.zeros((T, B, 3), dtype=np.float64)
    trans = np.zeros((T, B, 3), dtype=np.float64)
    scales = np.ones((T, B, 3), dtype=np.float64)

    for t in range(T):
        W = world_mats_per_frame[t]
        for b in range(B):
            p = parents[b]
            L = np.linalg.inv(W[p]) @ W[b] if p >= 0 else W[b]
            trans[t, b] = L[:3, 3]
            # Extract row scales matching compose_rs (rows scaled by scale[row])
            s = np.array([np.linalg.norm(L[r, :3]) for r in range(3)], dtype=np.float64)
            s = np.where(s < 1e-8, 1.0, s)
            scales[t, b] = s
            R = L[:3, :3] / s[:, None]
            rots[t, b] = decompose_compose_euler(R)

    for b in range(B):
        rots[:, b, :] = unwrap_euler_track(rots[:, b, :])

    # Build key times (include closing key at T for closed loops)
    if sample_stride <= 1:
        key_idx = list(range(T))
    else:
        key_idx = list(range(0, T, sample_stride))
        if key_idx[-1] != T - 1:
            key_idx.append(T - 1)

    channels = []
    for b in range(B):
        rest_r = rig.rest_rot[b]
        rest_t = rig.rest_trans[b]
        rest_s = rig.rest_scale[b]
        # 1..3 rot, 4..6 trans, 7..9 scale
        groups = [
            (1, rots[:, b, :], rest_r, 0),
            (4, trans[:, b, :], rest_t, 1),
            (7, scales[:, b, :], rest_s, 3),
        ]
        for ch_base, arr, rest_v, byte0 in groups:
            for ax in range(3):
                vals_full = arr[:, ax]
                if np.max(np.abs(vals_full - rest_v[ax])) < eps:
                    continue
                if closed_loop:
                    times = list(key_idx) + [T]
                    # Keep continuity across loop wrap (for rotations, unwrap frame 0 near frame T-1)
                    v_end = float(vals_full[0])
                    if ch_base == 1:
                        while v_end - vals_full[-1] > math.pi:
                            v_end -= 2.0 * math.pi
                        while v_end - vals_full[-1] < -math.pi:
                            v_end += 2.0 * math.pi
                    vals = [float(vals_full[i]) for i in key_idx] + [v_end]
                else:
                    times = list(key_idx)
                    vals = [float(vals_full[i]) for i in key_idx]
                curve = make_hermite_curve(times, vals, closed_loop=closed_loop, byte0=byte0)
                channels.append(dict(kind=1, target=b, channel=ch_base + ax, curve=curve))

    return dict(version=1, base=int(base_id), range=[0, int(T)], pose=0, channels=channels)


def build_a22_sequence(
    a22_group: int,
    frame_count: int,
    a22_file: int = 0,
    loop_frames: int = -1,
    priority: int = 5,
    max_loops: int = 99,
) -> bytes:
    """Encode an Archive 2 group 12 Sequence pointing to Archive 22 (a22_group << 16 | a22_file)."""
    s = dict(
        A.SEQ_DEFAULTS,
        frames=[],
        lengths=[],
        cached_animation=(int(a22_group) << 16) | int(a22_file),
        cached_range=(0, int(frame_count)),
        loop_frames=int(loop_frames),
        priority=int(priority),
        max_loops=int(max_loops),
    )
    return encode_sequence(s)


def normalize_bone_weights(
    weights_float: list[list[tuple[int, float]]], max_influences: int = 4
) -> list[list[tuple[int, int]]]:
    """Quantize floating-point bone weights to uint8 pairs summing to EXACTLY 255 per vertex.

    Uses largest-remainder apportionment so there is zero drift and zero origin pull.
    """
    out: list[list[tuple[int, int]]] = []
    for ws in weights_float:
        # Merge duplicate bone indices and drop tiny weights
        merged: dict[int, float] = {}
        for b, w in ws:
            if w > 0.0:
                merged[int(b)] = merged.get(int(b), 0.0) + float(w)
        items = sorted(merged.items(), key=lambda kv: -kv[1])[:max_influences]
        total = sum(w for _, w in items)
        if total <= 0.0 or not items:
            out.append([(0, 255)])
            continue
        scaled = [(b, (w / total) * 255.0) for b, w in items]
        floors = [(b, int(math.floor(v)), v - math.floor(v)) for b, v in scaled]
        rem = 255 - sum(f for _, f, _ in floors)
        order = sorted(range(len(floors)), key=lambda i: -floors[i][2])
        q = [[b, f] for b, f, _ in floors]
        for k in range(rem):
            q[order[k % len(order)]][1] += 1
        final = [(b, wt) for b, wt in q if wt > 0]
        assert sum(wt for _, wt in final) == 255, final
        out.append(final)
    return out


# ---------------------------------------------------------------------------
# Cache packer supporting Archive 7 (models), Archive 1 (Maya bases),
# Archive 22 (Maya animations), Archive 2 (sequences, NPCs), Archive 0 (classic frames)
# ---------------------------------------------------------------------------
def pack_a22_cache(
    source_cache: pathlib.Path | str,
    out_cache: pathlib.Path | str,
    manifest: dict[str, Any],
    overwrite: bool = False,
) -> dict[str, Any]:
    """Copy source_cache to out_cache and inject models, bases, a22 anims, classic frames, sequences, NPCs.

    Manifest keys (all optional):
      models:     {model_id: path_or_bytes}
      bases:      {base_id: path_or_bytes}
      a22_anims:  {group_id: path_or_bytes}            (stored in Archive 22, file 0)
      sequences:  {seq_id: path_or_bytes_or_dir}       (loose dir with seq.dat + frame_*.dat OR raw seq.dat path/bytes)
      npcs:       {npc_id: dict_for_fxpack_encode_npc}
    """
    import fxpack as FP

    src_dir = pathlib.Path(source_cache)
    out = pathlib.Path(out_cache)
    if out.exists():
        if not overwrite:
            raise FileExistsError(f"{out} already exists")
        shutil.rmtree(out)
    assert out.resolve() != src_dir.resolve(), "Refusing to overwrite source cache"

    src = A.Cache(src_dir)
    refs: dict[int, dict[str, Any]] = {}
    raws: dict[int, bytes] = {}

    def ref(ar: int) -> dict[str, Any]:
        if ar not in refs:
            refs[ar] = copy.deepcopy(src.reference(ar))
            raws[ar] = src.raw(255, ar)
            assert A.build_reference(refs[ar]) == A.unpack(raws[ar]), f"ref table {ar} mismatch"
        return refs[ar]

    def as_bytes(v: Any) -> bytes:
        return v if isinstance(v, (bytes, bytearray)) else pathlib.Path(v).read_bytes()

    models = {int(k): as_bytes(v) for k, v in manifest.get("models", {}).items()}
    bases = {int(k): as_bytes(v) for k, v in manifest.get("bases", {}).items()}
    a22_anims = {int(k): as_bytes(v) for k, v in manifest.get("a22_anims", {}).items()}
    npcs = {int(k): FP.encode_npc(v) for k, v in manifest.get("npcs", {}).items()}

    seqs: dict[int, bytes] = {}
    classic_frames: dict[int, dict[int, bytes]] = {}
    for k, v in manifest.get("sequences", {}).items():
        sid = int(k)
        if isinstance(v, (bytes, bytearray)):
            seqs[sid] = bytes(v)
        else:
            p = pathlib.Path(v)
            if p.is_dir():
                seqs[sid] = (p / "seq.dat").read_bytes()
                for fp in p.glob("frame_*.dat"):
                    _, g, f = fp.stem.split("_")
                    classic_frames.setdefault(int(g), {})[int(f)] = fp.read_bytes()
            else:
                seqs[sid] = p.read_bytes()

    # Validate free IDs and integrity before writing anything
    clashes = []
    for mid, b in models.items():
        decode_model(b)
        if mid in ref(7)["groups"]:
            clashes.append(f"model {mid}")
    for bid, b in bases.items():
        decode_base(b)
        if bid in ref(1)["groups"]:
            clashes.append(f"base {bid}")
    for gid, b in a22_anims.items():
        a = decode_anim(b)
        assert a["base"] in bases or a["base"] in ref(1)["groups"], f"a22 {gid} missing base {a['base']}"
        if gid in ref(22)["groups"]:
            clashes.append(f"a22 {gid}")
    for g in classic_frames:
        if g in ref(0)["groups"]:
            clashes.append(f"frame_group {g}")
    if seqs:
        have_s = set(ref(2)["groups"][12]["files"])
        for sid, b in seqs.items():
            s = decode_sequence(b)
            if s["cached_animation"] is not None:
                ag = s["cached_animation"] >> 16
                assert ag in a22_anims or ag in ref(22)["groups"], f"seq {sid} missing a22 group {ag}"
            if sid in have_s:
                clashes.append(f"seq {sid}")
    if npcs:
        have_n = set(ref(2)["groups"][9]["files"])
        for nid in npcs:
            if nid in have_n:
                clashes.append(f"npc {nid}")
    if clashes:
        raise ValueError("ID collisions with source cache: " + ", ".join(clashes))

    # Copy source cache and write additions
    out.mkdir(parents=True, exist_ok=True)
    for p in src_dir.iterdir():
        if p.name.startswith("main_file_cache."):
            shutil.copy2(p, out / p.name)

    for mid in sorted(models):
        FP.store(out, 7, mid, {0: models[mid]}, refs[7], version=1)
    for bid in sorted(bases):
        FP.store(out, 1, bid, {0: bases[bid]}, refs[1], version=1)
    for gid in sorted(a22_anims):
        FP.store(out, 22, gid, {0: a22_anims[gid]}, refs[22], version=1)
    for g in sorted(classic_frames):
        FP.store(out, 0, g, classic_frames[g], refs[0], version=1)
    if seqs:
        files = dict(src.files(2, 12))
        files.update(seqs)
        FP.store(out, 2, 12, files, refs[2])
    if npcs:
        files = dict(src.files(2, 9))
        files.update(npcs)
        FP.store(out, 2, 9, files, refs[2])

    for ar in sorted(refs):
        r = refs[ar]
        r["version"] += 1
        container = A.pack_container(A.build_reference(r))
        FP.write_group(out, 255, ar, container + raws[ar][A.container_span(raws[ar]) :])

    # Byte-for-byte readback check
    chk = A.Cache(out)
    for mid, b in models.items():
        assert chk.file(7, mid, 0) == b, f"model {mid} readback failed"
    for bid, b in bases.items():
        assert chk.file(1, bid, 0) == b, f"base {bid} readback failed"
    for gid, b in a22_anims.items():
        assert chk.file(22, gid, 0) == b, f"a22 {gid} readback failed"
    for g, fls in classic_frames.items():
        for f, b in fls.items():
            assert chk.file(0, g, f) == b, f"frame {g}:{f} readback failed"
    if seqs:
        back = chk.files(2, 12)
        for sid, b in seqs.items():
            assert back[sid] == b, f"seq {sid} readback failed"
    if npcs:
        back = chk.files(2, 9)
        for nid, b in npcs.items():
            assert back[nid] == b, f"npc {nid} readback failed"

    return dict(
        out=str(out),
        models=sorted(models),
        bases=sorted(bases),
        a22_anims=sorted(a22_anims),
        classic_frame_groups=sorted(classic_frames),
        sequences=sorted(seqs),
        npcs=sorted(npcs),
    )


# ---------------------------------------------------------------------------
# Self-test: real Jagex Archive 22 bosses + Euler math + evaluator parity
# ---------------------------------------------------------------------------
def selftest() -> None:
    print("=== a22lib.py SELF-TEST ===")
    c = A.Cache(CACHE_DEFAULT)

    # 1. Byte-exact round-trip on real Jagex bosses: Sol Heredit, Yama, Vardorvis
    cases = [
        ("Sol Heredit", 52580, 2245, 10874),
        ("Sol Heredit walk", 52580, 2245, 10878),
        ("Yama", 10468, 2404, 12140),
        ("Vardorvis", 49298, 2151, 10337),
    ]
    for label, mid, bid, sid in cases:
        m_raw = c.file(7, mid, 0)
        m = decode_model(m_raw)
        assert encode_model(m, hints=False) == m_raw, f"{label} model round-trip failed"
        b_raw = c.file(1, bid, 0)
        b = decode_base(b_raw)
        assert encode_base(b) == b_raw, f"{label} base round-trip failed"
        s_raw = c.file(2, 12, sid)
        s = decode_sequence(s_raw)
        assert encode_sequence(s) == s_raw, f"{label} sequence round-trip failed"
        aid = s["cached_animation"]
        a_raw = c.file(22, aid >> 16, aid & 65535)
        a = decode_anim(a_raw)
        assert encode_anim(a) == a_raw, f"{label} a22 anim round-trip failed"
        # Evaluate frame 0 and mid-frame through our Rig & skin_vertices
        rig = Rig(b, a["pose"])
        V0 = np.array(m["vertices"], dtype=np.float64)
        for t in (0, (a["range"][1] - a["range"][0]) // 2):
            sm = rig.skin_matrices(a, float(t))
            Vt = skin_vertices(V0, m["bone_weights"], sm)
            assert np.all(np.isfinite(Vt)), f"{label} non-finite skinning at t={t}"
        print(
            f"  [PASS] {label:18s}: model {mid} ({len(m['vertices'])}v, bw OK), "
            f"base {bid} ({len(b['bones'])} bones), a22 {aid>>16}:{aid&65535} ({len(a['channels'])} ch), "
            f"seq {sid} range={s['cached_range']} -> 100% BYTE-EXACT ROUND-TRIP"
        )

    # 2. Verify decompose_compose_euler <-> compose_rs across 500 random rotations + gimbal lock
    rng = np.random.default_rng(239)
    max_err = 0.0
    for _ in range(500):
        ang = rng.uniform(-math.pi, math.pi, size=3)
        M = compose_rs(ang, (0.0, 0.0, 0.0))
        ang2 = decompose_compose_euler(M[:3, :3])
        M2 = compose_rs(ang2, (0.0, 0.0, 0.0))
        max_err = max(max_err, float(np.max(np.abs(M - M2))))
    for g_ang in [(math.pi / 2, 0.7, -0.4), (-math.pi / 2, -1.2, 0.9)]:
        M = compose_rs(g_ang, (0.0, 0.0, 0.0))
        M2 = compose_rs(decompose_compose_euler(M[:3, :3]), (0.0, 0.0, 0.0))
        max_err = max(max_err, float(np.max(np.abs(M - M2))))
    assert max_err < 1e-6, f"Euler round-trip error {max_err}"
    print(f"  [PASS] Euler compose/decompose round-trip max_err={max_err:.2e}")

    # 3. Verify synthetic 3-bone hierarchy + build_a22_anim round-trip
    joints = [("root", -1, (0.0, 0.0, 0.0)), ("mid", 0, (0.0, 100.0, 0.0)), ("tip", 1, (50.0, 200.0, 0.0))]
    base = build_maya_base(joints)
    base_bytes = encode_base(base)
    assert decode_base(base_bytes) == base
    T = 20
    W = np.zeros((T, 3, 4, 4), dtype=np.float64)
    for t in range(T):
        ph = 2.0 * math.pi * t / T
        M0 = compose_rs((0.1 * math.sin(ph), 0.2 * math.cos(ph), 0.0), (0.0, 5.0 * math.sin(ph), 0.0))
        M1 = M0 @ compose_rs((0.3 * math.sin(ph), 0.0, -0.2 * math.cos(ph)), (0.0, 100.0, 0.0))
        M2 = M1 @ compose_rs((0.0, 0.4 * math.sin(ph), 0.3 * math.sin(ph)), (50.0, 100.0, 0.0))
        W[t, 0], W[t, 1], W[t, 2] = M0, M1, M2
    anim = build_a22_anim(9999, base, W, closed_loop=True)
    anim_bytes = encode_anim(anim)
    anim_back = decode_anim(anim_bytes)
    rig = Rig(base, 0)
    max_m_err = 0.0
    for t in range(T):
        sm = rig.skin_matrices(anim_back, float(t))
        for b_i in range(3):
            expected = W[t, b_i] @ rig.inverse_bind[b_i]
            max_m_err = max(max_m_err, float(np.max(np.abs(sm[b_i] - expected))))
    assert max_m_err < 1e-4, f"build_a22_anim skin matrix mismatch {max_m_err}"
    print(f"  [PASS] Synthetic 3-bone Archive 22 encode/decode/skin round-trip max_err={max_m_err:.2e}")
    print("=== ALL SELF-TESTS PASSED ===")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
