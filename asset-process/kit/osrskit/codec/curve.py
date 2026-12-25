"""How the client reads one animation curve of a weighted clip (archive 22) at a time: a port of its curve.rs. Kept as it was proven."""
import math, struct
from typing import Any
import numpy as np

F32_MAX = struct.unpack(">f", struct.pack(">f", 3.4028234663852886e38))[0]
F32_EPS = float(np.finfo(np.float32).eps)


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
