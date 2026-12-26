"""Models in the game's format: a line-for-line port of the revision-239 client's decoder, and a writer.

`decode(data)` ports `rust-client/src/model.rs` `Model::decode` (the client the
capture rig's renderer is built from) field for field, including the legacy texture-coordinate rule and the
"None unless used" rules of the older formats. It returns the model in the CLIENT's semantics, so two models that
decode equal here are drawn the same.

`encode(model)` writes any decoded model as the skinned-extended format (ends 0xFF 0xFD, the cache's newest), which
can carry every field the client reads: render types, per-face priorities, alpha, vertex labels, face labels
(alpha-animation labels), bone weights, textures and coordinates, per-face depth offsets and the metadata block.
It refuses what it cannot write exactly and always decodes its own output and compares (`check_roundtrip`).

A model dict (all plain Python ints and lists, None where the client holds None):
  format, vertices [[x,y,z]], faces [[a,b,c]], colors, render_types, priorities, priority, alpha, vertex_skins,
  face_skins, bone_weights, face_textures, texture_coords, texture_types, texture_triangles, face_flags, metadata
Coordinates: x across, y DOWN (negative is up), z along the body; a vertex label is `vertex_skins[i]`.
"""
from __future__ import annotations

import copy
import hashlib

FIELDS = ('vertices', 'faces', 'colors', 'render_types', 'priorities', 'priority', 'alpha', 'vertex_skins',
          'face_skins', 'bone_weights', 'face_textures', 'texture_coords', 'texture_types', 'texture_triangles',
          'face_flags', 'metadata')


class ModelError(ValueError):
    pass


class _R:
    def __init__(self, b: bytes):
        self.b, self.p = b, 0

    def take(self, n: int) -> bytes:
        if n < 0 or self.p + n > len(self.b):
            raise ModelError('model truncated')
        out = self.b[self.p:self.p + n]
        self.p += n
        return out

    def u8(self) -> int:
        return self.take(1)[0]

    def u16(self) -> int:
        return int.from_bytes(self.take(2), 'big')

    def u32(self) -> int:
        return int.from_bytes(self.take(4), 'big')

    def ssmart(self) -> int:
        if self.p >= len(self.b):
            raise ModelError('model truncated')
        if self.b[self.p] < 128:
            return self.u8() - 64
        return self.u16() - 49152

    def remaining(self) -> int:
        return len(self.b) - self.p


def _flag(r: _R) -> bool:
    v = r.u8()
    if v not in (0, 1):
        raise ModelError('model feature flag')
    return v == 1


def decode(data: bytes) -> dict:
    """Port of model.rs Model::decode. Raises ModelError where the client returns an error."""
    data = bytes(data)
    if len(data) < 18:
        raise ModelError('model truncated')
    tail = data[-2:]
    fmt = {b'\xff\xfd': 'skinned-extended', b'\xff\xfe': 'skinned-legacy', b'\xff\xff': 'extended'}.get(tail, 'legacy')
    extended = fmt in ('extended', 'skinned-extended')
    skinned = fmt in ('skinned-legacy', 'skinned-extended')
    fsize = {'legacy': 18, 'skinned-extended': 26}.get(fmt, 23)
    end = len(data) - fsize
    if end < 0:
        raise ModelError('model truncated')
    f = _R(data[end:])
    nv, nf, nt = f.u16(), f.u16(), f.u8()
    render = _flag(f)
    priority = f.u8()
    alpha = _flag(f)
    face_skin = _flag(f)
    face_texture = _flag(f) if extended else render
    vertex_skin = _flag(f)
    bones = _flag(f) if skinned else False
    xlen, ylen, zlen, ilen = f.u16(), f.u16(), f.u16(), f.u16()
    tlen = f.u16() if extended else 0
    vlen = f.u16() if skinned else (nv if vertex_skin else 0)
    body = _R(data[:end])
    ttypes = list(body.take(nt)) if extended else [0] * nt
    if any(t > 3 for t in ttypes):
        raise ModelError('model texture type')
    simple = sum(1 for t in ttypes if t == 0)
    complex_ = nt - simple
    cube = sum(1 for t in ttypes if t == 2)
    S = lambda n: _R(body.take(n))
    vflags = S(nv)
    if extended:
        render_d = S(nf if render else 0); itypes = S(nf); prio_d = S(nf if priority == 255 else 0)
        fskin_d = S(nf if face_skin else 0); vdata = S(vlen); alpha_d = S(nf if alpha else 0); idata = S(ilen)
        tex_d = S(nf * 2 if face_texture else 0); coord_d = S(tlen); color_d = S(nf * 2)
        xd, yd, zd = S(xlen), S(ylen), S(zlen); tri_d = S(simple * 6)
        body.take(complex_ * 6 + complex_ * 6 + complex_ * 2 + complex_ + complex_ * 2 + cube * 2)
    else:
        itypes = S(nf); prio_d = S(nf if priority == 255 else 0); fskin_d = S(nf if face_skin else 0)
        render_d = S(nf if render else 0); vdata = S(vlen); alpha_d = S(nf if alpha else 0); idata = S(ilen)
        color_d = S(nf * 2); tri_d = S(nt * 6); xd, yd, zd = S(xlen), S(ylen), S(zlen)
        tex_d = _R(b''); coord_d = _R(b'')
    m = dict(format=fmt, vertices=[], faces=[], colors=[],
             render_types=[0] * nf if render else None,
             priorities=[0] * nf if priority == 255 else None,
             priority=0 if priority == 255 else priority,
             alpha=[0] * nf if alpha else None,
             vertex_skins=[0] * nv if vertex_skin else None,
             face_skins=[0] * nf if face_skin else None,
             bone_weights=[] if bones else None,
             face_textures=[-1] * nf if face_texture else None,
             texture_coords=[0] * nf if (face_texture and (not extended or nt > 0)) else None,
             texture_types=ttypes, texture_triangles=[[0, 0, 0] for _ in range(nt)],
             face_flags=None, metadata=None)
    prev = [0, 0, 0]
    for i in range(nv):
        fl = vflags.u8()
        if fl & ~7:
            raise ModelError('model vertex flags')
        d = [xd.ssmart() if fl & 1 else 0, yd.ssmart() if fl & 2 else 0, zd.ssmart() if fl & 4 else 0]
        prev = [_i32(prev[a] + d[a]) for a in range(3)]
        m['vertices'].append(list(prev))
        if vertex_skin:
            m['vertex_skins'][i] = vdata.u8()
    if bones:
        for _ in range(nv):
            m['bone_weights'].append([(vdata.u8(), vdata.u8()) for _ in range(vdata.u8())])
    any_render = any_texture = False
    for i in range(nf):
        color = color_d.u16()
        if render:
            fl = render_d.u8()
            if extended:
                m['render_types'][i] = fl
            else:
                kind = fl & 1
                any_render |= kind != 0
                m['render_types'][i] = kind
                if fl & 2:
                    m['texture_coords'][i] = _i8(fl >> 2)
                    m['face_textures'][i] = _i16(color)
                    any_texture |= color != 65535
                    color = 127
                else:
                    m['texture_coords'][i] = -1
        m['colors'].append(color)
        if m['priorities'] is not None:
            m['priorities'][i] = prio_d.u8()
        if m['alpha'] is not None:
            m['alpha'][i] = alpha_d.u8()
        if m['face_skins'] is not None:
            m['face_skins'][i] = fskin_d.u8()
        if extended and face_texture:
            tid = _i16((tex_d.u16() - 1) & 0xffff)
            m['face_textures'][i] = tid
            if m['texture_coords'] is not None and tid != -1:
                m['texture_coords'][i] = _i8((coord_d.u8() - 1) & 0xff)
    a = b = c = last = 0
    for _ in range(nf):
        op = itypes.u8()
        if op == 1:
            a = last + idata.ssmart(); b = a + idata.ssmart(); c = b + idata.ssmart()
        elif op == 2:
            b = c; c = last + idata.ssmart()
        elif op == 3:
            a = c; c = last + idata.ssmart()
        elif op == 4:
            a, b = b, a; c = last + idata.ssmart()
        else:
            raise ModelError('model triangle opcode')
        last = c
        if any(v < 0 or v >= nv for v in (a, b, c)):
            raise ModelError('model triangle vertex index')
        m['faces'].append([a, b, c])
    for i in range(nt):
        if ttypes[i] == 0:
            tri = [tri_d.u16(), tri_d.u16(), tri_d.u16()]
            if any(v >= nv for v in tri):
                raise ModelError('texture triangle vertex')
            m['texture_triangles'][i] = tri
    if extended and body.u8() != 0:
        m['metadata'] = [[body.u16(), body.u16(), body.u16()], body.u32()]
    if skinned and body.u8() == 1:
        m['face_flags'] = list(body.take(nf))
    if not extended:
        if m['texture_coords'] is not None:
            anyc = False
            for fi, coord in enumerate(m['texture_coords']):
                if coord != -1:
                    idx = coord & 0xff
                    if idx >= len(m['texture_triangles']):
                        raise ModelError('legacy texture coordinate')
                    if m['texture_triangles'][idx] == m['faces'][fi]:
                        m['texture_coords'][fi] = -1
                    else:
                        anyc = True
            if not anyc:
                m['texture_coords'] = None
        if not any_render:
            m['render_types'] = None
        if not any_texture:
            m['face_textures'] = None
    for r in (body, vflags, vdata, xd, yd, zd, itypes, idata, color_d, prio_d, alpha_d, fskin_d, render_d, tex_d,
              coord_d, tri_d):
        if r.remaining():
            raise ModelError('model section trailing bytes')
    return m


def _i32(v: int) -> int:
    v &= 0xffffffff
    return v - (1 << 32) if v & 0x80000000 else v


def _i16(v: int) -> int:
    v &= 0xffff
    return v - 65536 if v & 0x8000 else v


def _i8(v: int) -> int:
    v &= 0xff
    return v - 256 if v & 0x80 else v


# ------------------------------------------------------------------------------------------------ writing

def _ssmart(buf: bytearray, v: int):
    if -64 <= v < 64:
        buf.append(v + 64)
    elif -16384 <= v < 16384:
        buf += (v + 49152).to_bytes(2, 'big')
    else:
        raise ModelError(f'delta {v} outside the signed-smart range')


def encode(m: dict) -> bytes:
    """The skinned-extended (0xFFFD) bytes of a model in client semantics; checked by decoding them again."""
    V, F = m['vertices'], m['faces']
    nv, nf = len(V), len(F)
    if nv > 65535 or nf > 65535:
        raise ModelError('too many vertices or faces')
    ttypes = list(m.get('texture_types') or [])
    tris = [list(t) for t in (m.get('texture_triangles') or [])]
    nt = len(ttypes)
    if nt > 255 or len(tris) != nt:
        raise ModelError('texture types and triangles')
    simple = [i for i, t in enumerate(ttypes) if t == 0]
    complex_ = nt - len(simple)
    cube = sum(1 for t in ttypes if t == 2)
    for i, t in enumerate(ttypes):
        if t != 0 and tris[i] != [0, 0, 0]:
            raise ModelError('complex texture mapping with data the client does not read')
    rt, pr, al = m.get('render_types'), m.get('priorities'), m.get('alpha')
    vs, fs, bw = m.get('vertex_skins'), m.get('face_skins'), m.get('bone_weights')
    ft, tc, ff = m.get('face_textures'), m.get('texture_coords'), m.get('face_flags')
    if tc is not None and ft is None:
        raise ModelError('texture coordinates without face textures')
    if ft is not None and tc is None and nt > 0:
        raise ModelError('textured model with texture triangles but no coordinates')
    if ft is not None and tc is not None and nt == 0:
        # extended semantics: coordinates exist only when the model has texture triangles
        if any(c not in (-1, 0) for c in tc):
            raise ModelError('texture coordinates without texture triangles')
    vflags, xd, yd, zd = bytearray(), bytearray(), bytearray(), bytearray()
    px = py = pz = 0
    for x, y, z in V:
        fl = 0
        if x != px: fl |= 1; _ssmart(xd, x - px)
        if y != py: fl |= 2; _ssmart(yd, y - py)
        if z != pz: fl |= 4; _ssmart(zd, z - pz)
        vflags.append(fl)
        px, py, pz = x, y, z
    itypes, idata = bytearray(), bytearray()
    last = 0
    pa = pb = pc = None
    for a, b, c in F:
        if a == pa and b == pc:
            itypes.append(2); _ssmart(idata, c - last)
        elif a == pc and b == pb:
            itypes.append(3); _ssmart(idata, c - last)
        elif a == pb and b == pa:
            itypes.append(4); _ssmart(idata, c - last)
        else:
            itypes.append(1); _ssmart(idata, a - last); _ssmart(idata, b - a); _ssmart(idata, c - b)
        pa, pb, pc, last = a, b, c, c
    vdata = bytearray()
    if vs is not None:
        if len(vs) != nv:
            raise ModelError('vertex label count')
        vdata += bytes(v & 255 for v in vs)
    if bw is not None:
        if len(bw) != nv:
            raise ModelError('bone weight count')
        for row in bw:
            vdata.append(len(row))
            for bone, w in row:
                vdata += bytes((bone & 255, w & 255))
    tex, coords = bytearray(), bytearray()
    if ft is not None:
        for i, t in enumerate(ft):
            tex += ((t + 1) & 0xffff).to_bytes(2, 'big')
            if nt > 0 and t != -1:
                coords.append((tc[i] + 1) & 0xff)
    body = bytearray()
    body += bytes(ttypes)
    body += vflags
    if rt is not None: body += bytes(v & 255 for v in rt)
    body += itypes
    if pr is not None: body += bytes(v & 255 for v in pr)
    if fs is not None: body += bytes(v & 255 for v in fs)
    body += vdata
    if al is not None: body += bytes(v & 255 for v in al)
    body += idata
    body += tex
    body += coords
    for c in m['colors']:
        body += (c & 0xffff).to_bytes(2, 'big')
    body += xd + yd + zd
    for i in simple:
        for v in tris[i]:
            body += v.to_bytes(2, 'big')
    body += bytes(complex_ * 6 + complex_ * 6 + complex_ * 2 + complex_ + complex_ * 2 + cube * 2)
    if m.get('metadata') is not None:
        (u0, u1, u2), w = m['metadata']
        body.append(1)
        body += u0.to_bytes(2, 'big') + u1.to_bytes(2, 'big') + u2.to_bytes(2, 'big') + w.to_bytes(4, 'big')
    else:
        body.append(0)
    if ff is not None:
        body.append(1)
        body += bytes(v & 255 for v in ff)
    else:
        body.append(0)
    if pr is None:
        prio_byte = m.get('priority', 0)
        if prio_byte == 255:
            raise ModelError('model-wide priority 255 is the per-face marker')
    else:
        prio_byte = 255
    foot = bytearray()
    foot += nv.to_bytes(2, 'big') + nf.to_bytes(2, 'big') + bytes([nt])
    foot += bytes([rt is not None, prio_byte, al is not None, fs is not None, ft is not None, vs is not None,
                   bw is not None])
    for n in (len(xd), len(yd), len(zd), len(idata), len(coords), len(vdata)):
        if n > 65535:
            raise ModelError('section too long')
        foot += n.to_bytes(2, 'big')
    foot += b'\xff\xfd'
    out = bytes(body + foot)
    check_roundtrip(m, out)
    return out


def semantic(m: dict) -> dict:
    """The fields the client draws from (format left out), with the extended-format reading of coordinates."""
    out = {k: copy.deepcopy(m.get(k)) for k in FIELDS}
    if out['priorities'] is not None:
        out['priority'] = None            # with per-face priorities the model-wide value is never read
    if out['bone_weights'] is not None:
        out['bone_weights'] = [[tuple(p) for p in row] for row in out['bone_weights']]
    if out['texture_coords'] is not None and out['face_textures'] is not None:
        # an untextured face's coordinate is never read; a legacy "own triangle" coordinate is -1
        out['texture_coords'] = [c if t != -1 else None for c, t in zip(out['texture_coords'], out['face_textures'])]
    return out


def check_roundtrip(m: dict, data: bytes):
    back = decode(data)
    a, b = semantic(m), semantic(back)
    if a['texture_coords'] is None and b['texture_coords'] is not None and all(
            c in (None, -1) for c in b['texture_coords']):
        b['texture_coords'] = None
    if a != b:
        diff = [k for k in FIELDS if a[k] != b[k]]
        raise ModelError(f'writer cannot reproduce the model exactly; fields differ: {diff}')


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def new_model(vertices, faces, colors, labels, *, render_types=None, priority=0, alpha=None, face_skins=None) -> dict:
    """A plain model dict for a mesh made here (smooth shading unless render_types is given)."""
    nf = len(faces)
    return dict(format='skinned-extended', vertices=[[int(round(c)) for c in v] for v in vertices],
                faces=[[int(i) for i in f] for f in faces], colors=[int(c) for c in colors],
                render_types=None if render_types is None else [int(r) for r in render_types],
                priorities=None, priority=int(priority), alpha=None if alpha is None else [int(a) for a in alpha],
                vertex_skins=[int(l) for l in labels], face_skins=None if face_skins is None else list(face_skins),
                bone_weights=None, face_textures=None, texture_coords=None, texture_types=[], texture_triangles=[],
                face_flags=None, metadata=None)
