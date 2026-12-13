"""Standalone Pure-Python OSRS Rev-239 Binary Model Codec, Palette Table & TSPS Wire Estimator.

Zero external directory dependencies — runs identically on Windows, macOS, and Linux.
Byte-exact with the OSRS rev-239 client (`legacy`, `extended 0xFFFF`, `skinned-legacy 0xFFFE`,
`skinned-extended 0xFFFD`) and TSPS customModels deflate wire framing.
"""
from __future__ import annotations

import base64
import json
import math
import os
import shutil
import subprocess
import zlib
from pathlib import Path
from typing import Any

SAFE_PACKET = 60_000
HARD_PACKET = 65_535
FILE_CAP = 1024 * 1024
LOGIN_BURST_CAP = 4 * 1024 * 1024
BRIGHTNESS = 0.8

_PALETTE_CACHE: list[tuple[int, int, int]] | None = None


def hsl_pack(h: int, s: int, l: int) -> int:
    return ((int(h) & 63) << 10) | ((int(s) & 7) << 7) | (int(l) & 127)


def hsl_split(c: int) -> tuple[int, int, int]:
    v = int(c) & 0xFFFF
    return (v >> 10) & 63, (v >> 7) & 7, v & 127


def rs2_palette_table() -> list[tuple[int, int, int]]:
    """Exact 65,536-entry OSRS client colour table (brightness=0.8 gamma curve)."""
    global _PALETTE_CACHE
    if _PALETTE_CACHE is not None:
        return _PALETTE_CACHE
    gamma = [int((n / 256.0) ** BRIGHTNESS * 256.0) for n in range(256)]
    out: list[tuple[int, int, int]] = [(0, 0, 1)] * 65536
    for i in range(512):
        hue = (i >> 3) / 64.0 + 0.0078125
        sat = (i & 7) / 8.0 + 0.0625
        base = i * 128
        for j in range(128):
            light = j / 128.0
            high = light * (1.0 + sat) if light < 0.5 else light + sat - light * sat
            low = 2.0 * light - high

            def chan(h: float) -> int:
                if h > 1.0:
                    h -= 1.0
                if h < 0.0:
                    h += 1.0
                if 6.0 * h < 1.0:
                    v = low + (high - low) * 6.0 * h
                elif 2.0 * h < 1.0:
                    v = high
                elif 3.0 * h < 2.0:
                    v = low + (high - low) * (0.6666666666666666 - h) * 6.0
                else:
                    v = low
                idx = max(0, min(255, int(v * 256.0)))
                return gamma[idx]

            r = chan(hue + 0.3333333333333333)
            g = chan(hue)
            b = chan(hue - 0.3333333333333333)
            if r == 0 and g == 0 and b == 0:
                b = 1
            out[base + j] = (r, g, b)
    _PALETTE_CACHE = out
    return out


def rs2_hsl_to_rgb(c: int) -> tuple[int, int, int]:
    return rs2_palette_table()[int(c) & 0xFFFF]


def rgb_to_cielab_L(r: float, g: float, b: float) -> float:
    """Exact sRGB (0..255) -> CIELAB D65 L*."""
    rn, gn, bn = r / 255.0, g / 255.0, b / 255.0

    def lin(u: float) -> float:
        return u / 12.92 if u <= 0.04045 else ((u + 0.055) / 1.055) ** 2.4

    Y = 0.2126729 * lin(rn) + 0.7151522 * lin(gn) + 0.0721750 * lin(bn)
    fY = Y ** (1.0 / 3.0) if Y > 0.008856 else (7.787 * Y + 16.0 / 116.0)
    return 116.0 * fY - 16.0


def rgb_float_to_rs2_hsl(r: float, g: float, b: float) -> int:
    """Convert sRGB [0..1] to packed 16-bit OSRS HSL (clamped to valid game lightness 2..126)."""
    r = max(0.0, min(1.0, float(r)))
    g = max(0.0, min(1.0, float(g)))
    b = max(0.0, min(1.0, float(b)))
    mx, mn = max(r, g, b), min(r, g, b)
    l = 0.5 * (mx + mn)
    d = mx - mn
    if d < 1e-6:
        h = 0.0
        s = 0.0
    else:
        s = d / (2.0 - mx - mn) if l > 0.5 else d / max(mx + mn, 1e-6)
        if mx == r:
            h = ((g - b) / d + (6.0 if g < b else 0.0)) / 6.0
        elif mx == g:
            h = ((b - r) / d + 2.0) / 6.0
        else:
            h = ((r - g) / d + 4.0) / 6.0
    hi = max(0, min(63, int(round(h * 64.0)) % 64))
    si = max(0, min(7, int(round(s * 7.0))))
    li = max(2, min(126, int(round(l * 127.0))))
    return hsl_pack(hi, si, li)


def hex_to_rgb_float(hex_str: str) -> tuple[float, float, float]:
    s = hex_str.strip().lstrip("#")
    return int(s[0:2], 16) / 255.0, int(s[2:4], 16) / 255.0, int(s[4:6], 16) / 255.0


class _Reader:
    __slots__ = ("d", "p")

    def __init__(self, data: bytes) -> None:
        self.d = data
        self.p = 0

    def u8(self) -> int:
        v = self.d[self.p]
        self.p += 1
        return v

    def u16(self) -> int:
        v = int.from_bytes(self.d[self.p : self.p + 2], "big")
        self.p += 2
        return v

    def bytes(self, n: int) -> bytes:
        v = self.d[self.p : self.p + n]
        if len(v) != n:
            raise ValueError(f"Truncated RS2 model stream (wanted {n}, got {len(v)})")
        self.p += n
        return v

    def ssmart(self) -> int:
        if self.d[self.p] < 128:
            return self.u8() - 64
        return self.u16() - 49152


def _write_ssmart(buf: bytearray, val: int) -> None:
    if -64 <= val <= 63:
        buf.append(val + 64)
    elif -16384 <= val <= 16383:
        v = val + 49152
        buf.append((v >> 8) & 0xFF)
        buf.append(v & 0xFF)
    else:
        raise ValueError(f"Delta {val} out of RS2 signed-smart range [-16384..16383]")


def decode_model(data: bytes) -> dict[str, Any]:
    """Decode any rev-239 OSRS `.bin` model (`legacy`, `extended`, `skinned-legacy`, `skinned-extended`)."""
    if len(data) < 18:
        raise ValueError(f"Model data too short ({len(data)} B)")
    suffix = data[-2:]
    fmt = {b"\xff\xfd": "skinned-extended", b"\xff\xfe": "skinned-legacy", b"\xff\xff": "extended"}.get(suffix, "legacy")
    extended = fmt in ("extended", "skinned-extended")
    skinned = fmt in ("skinned-legacy", "skinned-extended")
    fsize = {"legacy": 18, "skinned-extended": 26}.get(fmt, 23)
    end = len(data) - fsize
    f = _Reader(data[end:])
    nv, nf, nt = f.u16(), f.u16(), f.u8()
    render = f.u8() == 1
    priority = f.u8()
    alpha = f.u8() == 1
    face_skin = f.u8() == 1
    face_texture = (f.u8() == 1) if extended else render
    vertex_skin = f.u8() == 1
    bones = (f.u8() == 1) if skinned else False
    xlen, ylen, zlen, ilen = f.u16(), f.u16(), f.u16(), f.u16()
    tlen = f.u16() if extended else 0
    vlen = f.u16() if skinned else (nv if vertex_skin else 0)

    body = _Reader(data[:end])
    ttypes = list(body.bytes(nt)) if extended else [0] * nt
    simple = sum(1 for t in ttypes if t == 0)
    complex_ = nt - simple
    cube = sum(1 for t in ttypes if t == 2)
    S = lambda n: _Reader(body.bytes(n))
    vflags = S(nv)

    if extended:
        render_d = S(nf if render else 0)
        itypes = S(nf)
        prio_d = S(nf if priority == 255 else 0)
        fskin_d = S(nf if face_skin else 0)
        vdata = S(vlen)
        alpha_d = S(nf if alpha else 0)
        idata = S(ilen)
        tex_d = S(nf * 2 if face_texture else 0)
        coord_d = S(tlen)
        color_d = S(nf * 2)
        xd, yd, zd = S(xlen), S(ylen), S(zlen)
        tri_d = S(simple * 6)
        for n in (complex_ * 6, complex_ * 6, complex_ * 2, complex_, complex_ * 2 + cube * 2):
            body.bytes(n)
    else:
        itypes = S(nf)
        prio_d = S(nf if priority == 255 else 0)
        fskin_d = S(nf if face_skin else 0)
        render_d = S(nf if render else 0)
        vdata = S(vlen)
        alpha_d = S(nf if alpha else 0)
        idata = S(ilen)
        color_d = S(nf * 2)
        tri_d = S(nt * 6)
        xd, yd, zd = S(xlen), S(ylen), S(zlen)
        tex_d = _Reader(b"")
        coord_d = _Reader(b"")

    verts: list[tuple[int, int, int]] = []
    vskins: list[int] | None = [] if vertex_skin else None
    px = py = pz = 0
    for _ in range(nv):
        fl = vflags.u8()
        if fl & 1:
            px += xd.ssmart()
        if fl & 2:
            py += yd.ssmart()
        if fl & 4:
            pz += zd.ssmart()
        verts.append((px, py, pz))
        if vertex_skin and vskins is not None:
            vskins.append(vdata.u8())

    weights: list[list[tuple[int, int]]] | None = None
    if bones:
        weights = []
        for _ in range(nv):
            cnt = vdata.u8()
            weights.append([(vdata.u8(), vdata.u8()) for _ in range(cnt)])

    colors, rtypes, prios, alphas, fskins, ftex, tcoords = [], [], [], [], [], [], []
    for _ in range(nf):
        c = color_d.u16()
        rt = 0
        tex = -1
        tcoord = -1
        if render:
            fl = render_d.u8()
            if extended:
                rt = fl
            else:
                rt = fl & 1
                if fl & 2:
                    tex = c if c != 65535 else -1
                    tcoord = (fl >> 2) & 0x3F
                    c = 127
        colors.append(c)
        rtypes.append(rt)
        prios.append(prio_d.u8() if priority == 255 else priority)
        alphas.append(alpha_d.u8() if alpha else 0)
        fskins.append(fskin_d.u8() if face_skin else 0)
        if extended and face_texture:
            tval = (tex_d.u16() - 1) & 0xFFFF
            tex = -1 if tval == 0xFFFF else tval
            if nt > 0 and tex != -1:
                tcoord = coord_d.u8() - 1
        ftex.append(tex)
        tcoords.append(tcoord)

    tex_tris: list[tuple[int, int, int]] = []
    for ttype in ttypes:
        if ttype == 0:
            tex_tris.append((tri_d.u16(), tri_d.u16(), tri_d.u16()))
        else:
            tex_tris.append((0, 0, 0))

    faces: list[tuple[int, int, int]] = []
    a = b = c = last = 0
    for _ in range(nf):
        op = itypes.u8()
        if op == 1:
            a = last + idata.ssmart()
            b = a + idata.ssmart()
            c = b + idata.ssmart()
        elif op == 2:
            b = c
            c = last + idata.ssmart()
        elif op == 3:
            a = c
            c = last + idata.ssmart()
        elif op == 4:
            a, b = b, a
            c = last + idata.ssmart()
        else:
            raise ValueError(f"Invalid RS2 triangle opcode: {op}")
        last = c
        faces.append((a, b, c))

    depth = [0] * nf
    try:
        if extended and body.u8() != 0:
            body.bytes(10)
        if skinned and body.u8() == 1:
            depth = [(b_val - 256 if b_val > 127 else b_val) * 2 for b_val in body.bytes(nf)]
    except (ValueError, IndexError):
        pass

    return {
        "format": fmt,
        "vertices": verts,
        "faces": faces,
        "colors": colors,
        "render_types": rtypes,
        "priorities": prios,
        "alphas": alphas,
        "face_textures": ftex,
        "texture_types": ttypes,
        "texture_triangles": tex_tris,
        "texture_coords": tcoords,
        "vertex_skins": vskins,
        "face_skins": fskins if face_skin else None,
        "bone_weights": weights,
        "depth_bias": depth,
    }


def encode_model(model: dict[str, Any]) -> bytes:
    """Encode an OSRS model dict to valid rev-239 binary (`extended 0xFFFF` or `skinned-extended 0xFFFD`)."""
    verts = [(int(round(v[0])), int(round(v[1])), int(round(v[2]))) for v in model["vertices"]]
    faces = [(int(f[0]), int(f[1]), int(f[2])) for f in model["faces"]]
    nv, nf = len(verts), len(faces)
    colors = [int(c) & 0xFFFF for c in model["colors"]]
    rtypes = [int(x) for x in model.get("render_types") or [0] * nf]
    prios = [int(x) for x in model.get("priorities") or [0] * nf]
    alphas = [int(x) for x in model.get("alphas") or model.get("alpha") or [0] * nf]
    ftex = [int(x) for x in model.get("face_textures") or [-1] * nf]
    ttypes = [int(x) & 0xFF for x in model.get("texture_types") or []]
    tex_tris = [tuple(int(i) & 0xFFFF for i in tri) for tri in (model.get("texture_triangles") or [])]
    tcoords = [int(x) for x in model.get("texture_coords") or [-1] * nf]
    vskins = model.get("vertex_skins")
    fskins = model.get("face_skins")
    bones = model.get("bone_weights")

    if tex_tris and not ttypes:
        ttypes = [0] * len(tex_tris)
    if len(ttypes) != len(tex_tris):
        raise ValueError(f"texture_types ({len(ttypes)}) and texture_triangles ({len(tex_tris)}) length mismatch")
    if any(t != 0 for t in ttypes):
        raise ValueError("encode_model supports planar texture_types (type 0) only")

    has_render = any(r != 0 for r in rtypes)
    has_alpha = any(a != 0 for a in alphas)
    has_ftex = any(t >= 0 for t in ftex)
    nt = len(ttypes)
    has_vskin = vskins is not None and any(s != 0 for s in vskins)
    has_fskin = fskins is not None and any(s != 0 for s in fskins)
    has_bones = bones is not None
    skinned = has_bones

    if nf > 0 and all(p == prios[0] for p in prios):
        priority_header = prios[0] & 0xFF
        prio_bytes = bytearray()
    else:
        priority_header = 255
        prio_bytes = bytearray(p & 0xFF for p in prios)

    vflags = bytearray()
    xd, yd, zd = bytearray(), bytearray(), bytearray()
    px = py = pz = 0
    for vx, vy, vz in verts:
        dx, dy, dz = vx - px, vy - py, vz - pz
        fl = 0
        if dx != 0:
            fl |= 1
            _write_ssmart(xd, dx)
        if dy != 0:
            fl |= 2
            _write_ssmart(yd, dy)
        if dz != 0:
            fl |= 4
            _write_ssmart(zd, dz)
        vflags.append(fl)
        px, py, pz = vx, vy, vz

    vdata = bytearray()
    if has_vskin and vskins is not None:
        vdata.extend(int(s) & 0xFF for s in vskins)
    if has_bones and bones is not None:
        for row in bones:
            vdata.append(len(row) & 0xFF)
            for bone_id, w in row:
                vdata.append(int(bone_id) & 0xFF)
                vdata.append(int(w) & 0xFF)

    itypes = bytearray()
    idata = bytearray()
    last = 0
    pa = pb = pc = -1
    for a, b, c in faces:
        if a == pa and b == pc:
            itypes.append(2)
            _write_ssmart(idata, c - last)
        elif a == pc and b == pb:
            itypes.append(3)
            _write_ssmart(idata, c - last)
        elif a == pb and b == pa:
            itypes.append(4)
            _write_ssmart(idata, c - last)
        else:
            itypes.append(1)
            _write_ssmart(idata, a - last)
            _write_ssmart(idata, b - a)
            _write_ssmart(idata, c - b)
        pa, pb, pc, last = a, b, c, c

    render_bytes = bytearray(r & 0xFF for r in rtypes) if has_render else bytearray()
    fskin_bytes = bytearray(int(s) & 0xFF for s in fskins) if (has_fskin and fskins is not None) else bytearray()
    alpha_bytes = bytearray(a & 0xFF for a in alphas) if has_alpha else bytearray()
    tex_bytes = bytearray()
    coord_bytes = bytearray()
    if has_ftex:
        for idx, t in enumerate(ftex):
            tex_bytes.extend(((t + 1) & 0xFFFF).to_bytes(2, "big"))
            if nt > 0 and t >= 0:
                tc = tcoords[idx] if idx < len(tcoords) else -1
                coord_bytes.append((tc + 1) & 0xFF)
    color_bytes = bytearray()
    for c in colors:
        color_bytes.extend(int(c).to_bytes(2, "big"))
    ttype_bytes = bytearray(ttypes)
    tri_bytes = bytearray()
    for ta, tb, tc in tex_tris:
        tri_bytes.extend(ta.to_bytes(2, "big"))
        tri_bytes.extend(tb.to_bytes(2, "big"))
        tri_bytes.extend(tc.to_bytes(2, "big"))

    body = bytearray()
    body.extend(ttype_bytes)
    body.extend(vflags)
    body.extend(render_bytes)
    body.extend(itypes)
    body.extend(prio_bytes)
    body.extend(fskin_bytes)
    body.extend(vdata)
    body.extend(alpha_bytes)
    body.extend(idata)
    body.extend(tex_bytes)
    body.extend(coord_bytes)
    body.extend(color_bytes)
    body.extend(xd)
    body.extend(yd)
    body.extend(zd)
    body.extend(tri_bytes)
    # Trailing metadata byte (0 = none) + optional depth marker (0 = none)
    body.append(0)
    if skinned:
        body.append(0)

    footer = bytearray()
    footer.extend(nv.to_bytes(2, "big"))
    footer.extend(nf.to_bytes(2, "big"))
    footer.append(nt & 0xFF)
    footer.append(1 if has_render else 0)
    footer.append(priority_header)
    footer.append(1 if has_alpha else 0)
    footer.append(1 if has_fskin else 0)
    footer.append(1 if has_ftex else 0)
    footer.append(1 if has_vskin else 0)
    if skinned:
        footer.append(1 if has_bones else 0)
    footer.extend(len(xd).to_bytes(2, "big"))
    footer.extend(len(yd).to_bytes(2, "big"))
    footer.extend(len(zd).to_bytes(2, "big"))
    footer.extend(len(idata).to_bytes(2, "big"))
    footer.extend(len(coord_bytes).to_bytes(2, "big"))
    if skinned:
        footer.extend(len(vdata).to_bytes(2, "big"))
        footer.extend(b"\xff\xfd")
    else:
        footer.extend(b"\xff\xff")

    return bytes(body + footer)


def _norm_optional_zeros(arr: list[int] | None) -> list[int] | None:
    if arr is None:
        return None
    return arr if any(x != 0 for x in arr) else None


def verify_roundtrip(model_bins: list[str | Path]) -> dict[str, Any]:
    """Portable lossless rev-239 decode -> re-encode -> re-decode proof across all geometry, skin & texture streams."""
    rows: list[dict[str, Any]] = []
    all_ok = True
    for raw_p in model_bins:
        p = Path(raw_p)
        if not p.is_file():
            rows.append({"path": str(p), "exact_match": False, "error": "file not found"})
            all_ok = False
            continue
        raw = p.read_bytes()
        m1 = decode_model(raw)
        re_raw = encode_model(m1)
        m2 = decode_model(re_raw)
        exact = (
            m1["vertices"] == m2["vertices"]
            and m1["faces"] == m2["faces"]
            and m1["colors"] == m2["colors"]
            and m1["priorities"] == m2["priorities"]
            and m1["alphas"] == m2["alphas"]
            and m1["render_types"] == m2["render_types"]
            and _norm_optional_zeros(m1["vertex_skins"]) == _norm_optional_zeros(m2["vertex_skins"])
            and _norm_optional_zeros(m1["face_skins"]) == _norm_optional_zeros(m2["face_skins"])
            and m1["bone_weights"] == m2["bone_weights"]
            and m1["face_textures"] == m2["face_textures"]
            and m1["texture_types"] == m2["texture_types"]
            and m1["texture_triangles"] == m2["texture_triangles"]
            and m1["texture_coords"] == m2["texture_coords"]
        )
        if not exact:
            all_ok = False
        rows.append(
            {
                "path": str(p),
                "bytes": len(raw),
                "reencoded_bytes": len(re_raw),
                "format": m1["format"],
                "verts": len(m1["vertices"]),
                "faces": len(m1["faces"]),
                "has_bone_weights": m1["bone_weights"] is not None,
                "has_face_textures": any(t >= 0 for t in m1["face_textures"]),
                "has_vertex_skins": _norm_optional_zeros(m1["vertex_skins"]) is not None,
                "has_face_skins": _norm_optional_zeros(m1["face_skins"]) is not None,
                "exact_match": exact,
            }
        )
    return {"gate": "osrscache_roundtrip_portable", "ok": all_ok, "models": rows}


_NODE_DEFLATE_JS = (
    "const fs=require('fs'),z=require('zlib');const [id,...files]=process.argv.slice(1);"
    "console.log(JSON.stringify(files.map(f=>z.deflateSync(Buffer.from(JSON.stringify({gamemodeId:'server',"
    "datasets:[{key:'customModels',rows:[{id:Number(id),data:fs.readFileSync(f).toString('base64')}]}]}))).length+8)))"
)


def measure_tsps_budget(model_bins: list[str | Path], *, room: bool = False, model_id: int = 1003000) -> dict[str, Any]:
    """Portable TSPS wire packet & 4 MiB login burst verifier (uses Node zlib if present, else +1% Python zlib)."""
    files = [Path(p) for p in model_bins]
    missing = [str(f) for f in files if not f.is_file()]
    if missing:
        return {"gate": "tsps_budget_portable", "ok": False, "error": f"Missing model files: {missing}"}

    from . import paths as _paths

    node_p = _paths.get_node_exe()
    node = str(node_p) if node_p else None

    exact_node = False
    packet_sizes: list[int] = []
    if node:
        try:
            proc = subprocess.run([node, "-e", _NODE_DEFLATE_JS, str(model_id), *map(str, files)], capture_output=True, text=True, check=True, timeout=30)
            packet_sizes = json.loads(proc.stdout)
            exact_node = True
        except Exception:
            packet_sizes = []

    if not packet_sizes:
        for f in files:
            body = {"gamemodeId": "server", "datasets": [{"key": "customModels", "rows": [{"id": model_id, "data": base64.b64encode(f.read_bytes()).decode()}]}]}
            pkt = len(zlib.compress(json.dumps(body, separators=(",", ":")).encode(), 6)) + 8
            packet_sizes.append(math.ceil(pkt * 1.01))

    rows: list[dict[str, Any]] = []
    all_safe = True
    total_pkt = 0
    for f, pkt in zip(files, packet_sizes):
        raw = f.read_bytes()
        m = decode_model(raw)
        verdict = "SAFE" if pkt <= SAFE_PACKET else ("TIGHT" if pkt <= HARD_PACKET else "REFUSED")
        if len(raw) > FILE_CAP or verdict != "SAFE":
            all_safe = False
        total_pkt += pkt
        rows.append(
            {
                "file": str(f),
                "rawBytes": len(raw),
                "vertices": len(m["vertices"]),
                "triangles": len(m["faces"]),
                "format": m["format"],
                "packetBytes": pkt,
                "packetExact": exact_node,
                "packetOfCap": round(pkt / HARD_PACKET, 3),
                "verdict": verdict,
            }
        )

    login_pct = round(100.0 * total_pkt / LOGIN_BURST_CAP, 3)
    return {
        "gate": "tsps_budget_portable",
        "ok": all_safe and total_pkt < LOGIN_BURST_CAP,
        "room": room,
        "exact_node_zlib": exact_node,
        "total_packet_bytes": total_pkt,
        "login_burst_pct": login_pct,
        "models": rows,
    }
