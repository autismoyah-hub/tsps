"""Pure-NumPy OSRS Mesh Construction Kit (`mesh_kit.py`).

Portable, zero-path-dependency core shared by `fable_craft.armour_kit` and `fable_craft.weapon_kit`.
Accumulator of vertex-coloured triangles with explicit outward orientation, ring lofts, strips,
zippers, and fattest-ear polygon ear-clipping. Runs identically in standard Python and headless Blender.
"""
from __future__ import annotations

import numpy as np


def pack_hsl(h: int, s: int, l: int) -> int:
    """Pack OSRS 16-bit HSL (h: 0..63, s: 0..7, l: 0..127)."""
    return ((int(h) & 63) << 10) | ((int(s) & 7) << 7) | (int(l) & 127)


def unpack_hsl(c: int) -> tuple[int, int, int]:
    """Unpack OSRS 16-bit HSL into (h, s, l)."""
    ci = int(c) & 0xFFFF
    return (ci >> 10) & 63, (ci >> 7) & 7, ci & 127


# Short aliases matching Fable's `a1lib` / `w3lib` / `bk` ergonomics
pack = pack_hsl
unpack = unpack_hsl

# Canonical OSRS 2048-unit camera yaw standardization (Forge v7.1-frozen)
# OSRS rev-239 camera angles use 2048 units per full 360-degree turn (512 = 90 deg, 1024 = 180 deg).
FORTIS_FOUR_YAWS_OSRS: tuple[int, int, int, int] = (0, 512, 1024, 1536)
BOSS_TOURNAMENT_YAWS_OSRS: tuple[int, int, int, int] = (0, 256, 512, 1024)


def deg_to_osrs_yaw(deg: float) -> int:
    """Convert degrees (0..360) to OSRS 2048-unit camera yaw (0..2047)."""
    return int(round((float(deg) % 360.0) * (2048.0 / 360.0))) % 2048


def osrs_yaw_to_deg(yaw: int) -> float:
    """Convert OSRS 2048-unit camera yaw (0..2047) to degrees [0.0, 360.0)."""
    return round(((int(yaw) % 2048) * 360.0) / 2048.0, 4)


def _poly_normal(P: np.ndarray) -> np.ndarray:
    n = np.zeros(3, dtype=np.float64)
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        n += np.cross(a, b)
    return n


def earclip(P: np.ndarray | list[tuple[float, float]]) -> list[tuple[int, int, int]]:
    """Ear-clip a simple 2D polygon preferring the fattest ear (best min-angle) to avoid slivers."""
    P = np.asarray(P, dtype=np.float64)
    n = len(P)
    if n < 3:
        return []
    idx = list(range(n))
    area = sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n))
    if area < 0:
        idx.reverse()
    out: list[tuple[int, int, int]] = []

    def cross(o: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
        return float((a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]))

    def inside(p: np.ndarray, a: np.ndarray, b: np.ndarray, c: np.ndarray) -> bool:
        return cross(a, b, p) > 1e-9 and cross(b, c, p) > 1e-9 and cross(c, a, p) > 1e-9

    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        best = None
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = P[i0], P[i1], P[i2]
            if cross(a, b, c) <= 1e-9:
                continue
            if any(inside(P[j], a, b, c) for j in idx if j not in (i0, i1, i2)):
                continue
            e = [float(np.linalg.norm(b - a)), float(np.linalg.norm(c - b)), float(np.linalg.norm(a - c))]
            q = cross(a, b, c) / (max(e) ** 2 + 1e-9)
            if best is None or q > best[0]:
                best = (q, k, (i0, i1, i2))
        if best is None:
            break
        out.append(best[2])
        idx.pop(best[1])
    if len(idx) == 3:
        out.append((idx[0], idx[1], idx[2]))
    return out


def ngon(cx: float, cy: float, z: float, rx: float, ry: float, n: int, phase: float = 0.0) -> list[tuple[float, float, float]]:
    """Ring in a horizontal plane around the z axis: points (x, y, z)."""
    return [
        (
            float(cx + rx * np.cos(phase + 2.0 * np.pi * k / n)),
            float(cy + ry * np.sin(phase + 2.0 * np.pi * k / n)),
            float(z),
        )
        for k in range(n)
    ]


def weld_vertices(V: np.ndarray, F: np.ndarray, tol: float = 0.05) -> tuple[np.ndarray, np.ndarray]:
    """Weld coincident vertices within `tol` inside one authored part (enables smooth Gouraud normals)."""
    V_arr = np.asarray(V, dtype=np.float64)
    F_arr = np.asarray(F, dtype=np.int64)
    if len(V_arr) == 0:
        return V_arr, F_arr
    key = np.round(V_arr / float(tol)).astype(np.int64)
    _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    return V_arr[idx], inv[F_arr]


def connected_components(n_verts: int, F: np.ndarray) -> np.ndarray:
    """Return per-vertex connected component IDs via union-find."""
    par = list(range(int(n_verts)))

    def find(a: int) -> int:
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a

    for f in F:
        a, b, c = int(f[0]), int(f[1]), int(f[2])
        for u, v in ((a, b), (b, c)):
            ru, rv = find(u), find(v)
            if ru != rv:
                par[ru] = rv
    return np.array([find(i) for i in range(int(n_verts))], dtype=np.int64)


class Mesh:
    """Coloured triangle accumulator with explicit outward normal orientation & part tagging."""

    def __init__(self, part: str = "none") -> None:
        self.V: list[tuple[float, float, float]] = []
        self.F: list[tuple[int, int, int]] = []
        self.C: list[int] = []
        self.FL: list[int] = []
        self.PART: list[str] = []
        self.part: str = part

    def v(self, p: tuple[float, float, float] | np.ndarray) -> int:
        self.V.append((float(p[0]), float(p[1]), float(p[2])))
        return len(self.V) - 1

    def vs(self, pts: list[Any] | np.ndarray) -> list[int]:
        return [self.v(p) for p in pts]

    def tri(self, a: int, b: int, c: int, colour: Any, want: Any, flat: int = 0) -> None:
        """Append triangle oriented so its normal aligns with `want`:
        3-vector, callable(cen), ('from', point), or ('axis', p0, dir)."""
        pa = np.array(self.V[a], dtype=np.float64)
        pb = np.array(self.V[b], dtype=np.float64)
        pc = np.array(self.V[c], dtype=np.float64)
        n = np.cross(pb - pa, pc - pa)
        if np.linalg.norm(n) < 1e-9:
            return
        cen = (pa + pb + pc) / 3.0
        if isinstance(want, tuple) and want and want[0] == "from":
            w = cen - np.array(want[1], dtype=np.float64)
        elif isinstance(want, tuple) and want and want[0] == "axis":
            p0 = np.array(want[1], dtype=np.float64)
            d = np.array(want[2], dtype=np.float64)
            d = d / max(float(np.linalg.norm(d)), 1e-9)
            r = cen - p0
            w = r - d * float(r @ d)
            if np.linalg.norm(w) < 1e-6:
                w = n
        elif callable(want):
            w = np.array(want(cen), dtype=np.float64)
        else:
            w = np.array(want, dtype=np.float64)
        if float(n @ w) < 0.0:
            b, c = c, b
            n = -n
        col = colour(cen, n) if callable(colour) else colour
        self.F.append((int(a), int(b), int(c)))
        self.C.append(int(col))
        self.FL.append(int(flat))
        self.PART.append(str(self.part))

    def quad(self, a: int, b: int, c: int, d: int, colour: Any, want: Any, flat: int = 0, diag: int = 0) -> None:
        if diag == 0:
            self.tri(a, b, c, colour, want, flat)
            self.tri(a, c, d, colour, want, flat)
        else:
            self.tri(a, b, d, colour, want, flat)
            self.tri(b, c, d, colour, want, flat)

    def loft(
        self,
        rings: list[list[int]],
        colour: Any,
        want: Any,
        close: bool = True,
        cap0: Any = None,
        cap1: Any = None,
        flat: int = 0,
        skip: Any = None,
        bandcol: Any = None,
        bandflat: Any = None,
    ) -> None:
        for bi, (r0, r1) in enumerate(zip(rings, rings[1:])):
            n = max(len(r0), len(r1))
            for k in range(n if close else n - 1):
                kn = (k + 1) % n
                if skip and skip(bi, k):
                    continue
                c = bandcol(bi, k) if bandcol is not None else colour
                fl = bandflat(bi, k) if bandflat is not None else flat
                if len(r0) == 1:
                    self.tri(r0[0], r1[k], r1[kn], c, want, fl)
                elif len(r1) == 1:
                    self.tri(r0[k], r0[kn], r1[0], c, want, fl)
                else:
                    self.quad(r0[k], r0[kn], r1[kn], r1[k], c, want, fl, diag=(k + bi) % 2)
        for ring, capc, sgn in ((rings[0], cap0, -1), (rings[-1], cap1, 1)):
            if capc is not None and len(ring) > 2:
                P = np.array([self.V[i] for i in ring], dtype=np.float64)
                other = np.array([self.V[i] for i in (rings[1] if sgn < 0 else rings[-2])], dtype=np.float64).mean(0)
                w = P.mean(0) - other
                for k in range(1, len(ring) - 1):
                    self.tri(ring[0], ring[k], ring[k + 1], capc, w, flat)

    def strip(self, A: list[int], B: list[int], colour: Any, want: Any, flat: int = 0) -> None:
        for k in range(len(A) - 1):
            self.quad(A[k], A[k + 1], B[k + 1], B[k], colour, want, flat, diag=k % 2)

    def zipper(
        self,
        A: list[int],
        B: list[int],
        colour: Any,
        want: Any,
        flat: int = 0,
        hold_last_a: bool = False,
        hold_last_b: bool = False,
    ) -> None:
        i = j = 0
        P = lambda k: np.array(self.V[k], dtype=np.float64)
        while i < len(A) - 1 or j < len(B) - 1:
            can_a = i < len(A) - 1 and not (hold_last_a and i == len(A) - 2 and j < len(B) - 1)
            can_b = j < len(B) - 1 and not (hold_last_b and j == len(B) - 2 and i < len(A) - 1)
            if can_a and can_b:
                da = float(np.linalg.norm(P(A[i + 1]) - P(B[j])))
                db = float(np.linalg.norm(P(B[j + 1]) - P(A[i])))
                adv_a = da <= db
            else:
                adv_a = can_a if (can_a or can_b) else (i < len(A) - 1)
            if adv_a:
                self.tri(A[i], A[i + 1], B[j], colour, want, flat)
                i += 1
            else:
                self.tri(A[i], B[j], B[j + 1], colour, want, flat)
                j += 1

    def poly(self, ids: list[int], colour: Any, want: Any, flat: int = 0, plane: tuple[int, int] = (0, 2)) -> None:
        P = np.array([[self.V[i][plane[0]], self.V[i][plane[1]]] for i in ids], dtype=np.float64)
        for a, b, c in earclip(P):
            self.tri(ids[a], ids[b], ids[c], colour, want, flat)

    def arrays(self) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, list[str]]:
        V = np.array(self.V, dtype=np.float64).reshape(-1, 3) if self.V else np.zeros((0, 3), dtype=np.float64)
        F = np.array(self.F, dtype=np.int32).reshape(-1, 3) if self.F else np.zeros((0, 3), dtype=np.int32)
        C = np.array(self.C, dtype=np.int64) if self.C else np.zeros((0,), dtype=np.int64)
        FL = np.array(self.FL, dtype=np.int32) if self.FL else np.zeros((0,), dtype=np.int32)
        return V, F, C, FL, list(self.PART)
