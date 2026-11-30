"""r2lib.py: shared helpers for research track R2 (Jagex surface shading).  Venv Python, numpy + Pillow.

* subjects: real cache models (items as the male worn model with the item's recolours; NPCs as their model list) and
  our Sitting-i builds, with the light the client gives each (worn/NPC: ambient 64, contrast 850, light (-30,-50,-30);
  scenery: 64 / 768, light (-50,-10,-50)).
* byte-exact patching of a model file's COLOUR stream and RENDER-TYPE stream (nothing else in the file changes), so a
  repaint is the same geometry, order, priorities, alpha, labels and texture data as the original.
* light(): a line-for-line numpy port of model_light.rs (normals by vertex INDEX, flat faces / 1.5, Rust truncating
  division) plus model_merge.rs welding of equal coordinates when several parts are combined.
* render(): the real client renderer, examples/asset_npc.exe `draw` with `def:` files (Model::combine, recolour,
  Model::light(64 + ambient, 850 + 5 * contrast, [-30,-50,-30]), the actor painter).
  UNLIT ALBEDO = the same call with ambient +64 and an enormous contrast, so brightness = 128 exactly and
  L_shown = L_painted (model_light.rs shade: (L * 128) >> 7).

Private: everything read here is cache-derived and stays on this machine.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, math, os, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
B = TF / 'builds'
WORK = HERE / 'work'
DATA = HERE / 'data'
RENDER = TF / 'render/research-r2-jagex-shading'
sys.dont_write_bytecode = True
sys.path.insert(0, str(TF / 'tools'))
import osrscache as OC          # noqa: E402  (read-only use)

CACHE = _AP.fix(r'<OSRS_CACHE_239>')
NPC_EXE = _AP.bindir() / 'asset_npc.exe'

# ----------------------------------------------------------------------------------------------- subjects
# kind: worn (player light), npc (NPC light + its def's ambient/contrast), scenery (object light: NOT drawable by
# asset_npc; rendered with the NPC light and flagged), ours_*.
REAL = {
    'torva':      dict(name='Torva full helm 26382', kind='worn', models=[49446], recolor=[]),
    'oathplate':  dict(name='Oathplate helm 30750', kind='worn', models=[56300], recolor=[]),
    'justiciar':  dict(name='Justiciar faceguard 22326', kind='worn', models=[35349], recolor=[]),
    'dizana':     dict(name="Dizana's quiver 28951", kind='worn', models=[50822], recolor=[(64033, 37409)]),
    'tbow':       dict(name='Twisted bow 20997', kind='worn', models=[32674], recolor=[]),
    'sol':        dict(name='Sol Heredit 12821', kind='npc', npc=12821, models=[52580, 52582, 52578, 52585], recolor=[]),
    'vorkath':    dict(name='Vorkath 8061', kind='npc', npc=8061, models=[35023], recolor=[]),
    'araxxor':    dict(name='Araxxor 13668', kind='npc', npc=13668, models=[54289, 54290], recolor=[]),
    'pillar':     dict(name='Wardens pillar 45582 (loc)', kind='scenery', loc=45582, models=[45422], recolor=[],
                       obj_light=(-20, 20)),
    'infernal':   dict(name='Infernal cape 21295 (textured)', kind='worn', models=[33103], recolor=[]),
}
OURS = {
    'warhelm':  dict(name='OURS Eclipse Warhelm (Rework)', kind='worn', path=B / 'equip-eclipse-warhelm/stage3-male-worn.bin'),
    'quiver4':  dict(name='OURS Quiver v4 (Usable)', kind='worn', path=B / 'hd-original-meridian-quiver-v4/male-worn-labelled.bin'),
    'vaelgor':  dict(name='OURS Vaelgor (Clearly below)', kind='npc', path=B / 'boss-vaelgor/vaelgor-final.bin'),
    'kaelith':  dict(name='OURS Kaelith v3 (Usable)', kind='npc', path=B / 'boss-eclipse-archon-v3/work/bm/dump/kaelith_v3/model-62650.bin'),
    'obelisk':  dict(name='OURS Rift Obelisk (Strong)', kind='scenery', path=B / 'scenery-eclipse-obelisk/obelisk-final.bin',
                     obj_light=(30, 25)),
    'caldera':  dict(name='OURS Caldera bow (Jagex quality, +ctrl)', kind='worn', path=B / 'weapon-caldera-bow/stage3-worn.bin'),
}


def npcdef(npc_id):
    """the real NPC's definition values as written by `asset_npc dump` (ambient, contrast AS STORED, scale, stand...)."""
    p = DATA / f'npc-{npc_id}.npcdef.json'
    if p.exists():
        return json.loads(p.read_text())
    with tempfile.TemporaryDirectory(dir=WORK) as t:
        subprocess.run([str(NPC_EXE), CACHE, 'dump', str(npc_id), t], capture_output=True, text=True, check=True)
        d = {}
        for line in (Path(t) / f'npc-{npc_id}.npcdef').read_text().splitlines():
            if '=' in line and not line.startswith('#'):
                k, _, v = line.partition('='); d[k.strip()] = v.strip()
    p.write_text(json.dumps(d))
    return d


def object_as_npc_light(amb, con):
    """scenery is lit by the client with light(64 + ambient, 768 + 5 * contrast, [-50,-10,-50]); asset_npc can only
    draw light(64 + ambient, 850 + 5 * c, [-30,-50,-30]). We keep ambient and pick c so the contrast matches; the
    light DIRECTION differs (flagged on every board)."""
    return amb, round((768 + 5 * con - 850) / 5)


# ----------------------------------------------------------------------------------------------- byte streams
def streams(data):
    """offsets (start, length) of the colour stream and the render-type stream inside a model file (decode_model's
    section order). Returns dict(fmt, nv, nf, color=(s, n), render=(s, n) or None, texture=..., legacy flags)."""
    suffix = data[-2:]
    fmt = {b'\xff\xfd': 'skinned-extended', b'\xff\xfe': 'skinned-legacy', b'\xff\xff': 'extended'}.get(suffix, 'legacy')
    extended = fmt in ('extended', 'skinned-extended')
    skinned = fmt in ('skinned-legacy', 'skinned-extended')
    fsize = {'legacy': 18, 'skinned-extended': 26}.get(fmt, 23)
    end = len(data) - fsize
    f = OC.R(data[end:])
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
    out = dict(fmt=fmt, nv=nv, nf=nf, render=None)
    p = 0
    def take(n, key=None):
        nonlocal p
        s = p; p += n
        if key: out[key] = (s, n)
    if extended:
        take(nt)
        take(nv)
        take(nf if render else 0, 'render' if render else None)
        take(nf); take(nf if priority == 255 else 0); take(nf if face_skin else 0); take(vlen)
        take(nf if alpha else 0); take(ilen); take(nf * 2 if face_texture else 0); take(tlen)
        take(nf * 2, 'color')
    else:
        take(nv); take(nf); take(nf if priority == 255 else 0); take(nf if face_skin else 0)
        take(nf if render else 0, 'render' if render else None)
        take(vlen); take(nf if alpha else 0); take(ilen)
        take(nf * 2, 'color')
    out['legacy_render_textures'] = (not extended) and render
    return out


def patch(data, colors=None, render_types=None):
    """new model bytes with the colour stream and/or render types replaced; every other byte identical.
    Textured faces (legacy: render bit 2; extended: separate texture stream) keep their stored colour word."""
    st = streams(data)
    b = bytearray(data)
    m = OC.decode_model(data)
    textured = [t >= 0 for t in m['face_textures']]
    if colors is not None:
        s, n = st['color']
        assert n == 2 * st['nf'] and len(colors) == st['nf']
        for i, c in enumerate(colors):
            if st['legacy_render_textures'] and textured[i]:
                continue                       # that word is the texture id
            b[s + 2 * i:s + 2 * i + 2] = int(c).to_bytes(2, 'big')
    if render_types is not None:
        if st['render'] is None:
            raise ValueError('model has no render-type stream: cannot patch (all faces smooth)')
        s, n = st['render']
        for i, rt in enumerate(render_types):
            if st['fmt'] in ('extended', 'skinned-extended'):
                b[s + i] = int(rt) & 0xff if not textured[i] else b[s + i]
            else:
                b[s + i] = (b[s + i] & 0xFE) | (int(rt) & 1)
    out = bytes(b)
    chk = OC.decode_model(out)
    if colors is not None:
        exp = [c if not (st['legacy_render_textures'] and textured[i]) else m['colors'][i] for i, c in enumerate(colors)]
        assert chk['colors'] == [int(x) for x in exp], 'colour patch did not round-trip'
    assert chk['faces'] == m['faces'] and chk['vertices'] == m['vertices']
    return out


# ----------------------------------------------------------------------------------------------- loading
def raw_parts(key):
    """list of (bytes) model files for a subject."""
    if key in OURS:
        return [Path(OURS[key]['path']).read_bytes()]
    s = REAL[key]
    return [OC.unpack(OC.group(7, i)) for i in s['models']]


def subject(key):
    """dict(name, kind, parts=[decoded], datas=[bytes], recolor, ambient, contrast) ; recolours applied in the
    decoded parts (`colors`), raw bytes untouched."""
    if key in OURS:
        s = dict(OURS[key]); s['recolor'] = []
    else:
        s = dict(REAL[key])
    datas = raw_parts(key)
    parts = [OC.decode_model(d) for d in datas]
    rec = list(s.get('recolor') or [])
    amb, con, extra = 0, 0, []
    if key in REAL and s['kind'] == 'npc':
        d = npcdef(s['npc'])
        amb, con = int(d.get('ambient', 0)), int(d.get('contrast', 0))
        extra = [f'{k}={d[k]}' for k in ('scale', 'stand') if d.get(k)]
    if s['kind'] == 'scenery':
        amb, con = object_as_npc_light(*s['obj_light'])
    if key == 'kaelith':
        extra = ['scale=212,212']
    for p in parts:
        p['colors'] = [dict(rec).get(c, c) for c in p['colors']]
    s.update(key=key, parts=parts, datas=datas, recolor=rec, ambient=amb, contrast=con, extra=extra)
    return s


def combined(parts):
    """model_merge.rs Model::combine (equal integer coordinates welded in first-use order) for >1 part; a single part
    is used as decoded (its duplicate vertices stay split, as npc_model.rs / item_model.rs do)."""
    if len(parts) == 1:
        m = parts[0]
        return dict(V=np.array(m['vertices'], np.int64).reshape(-1, 3), F=np.array(m['faces'], np.int64).reshape(-1, 3),
                    colors=np.array(m['colors'], np.int64), rt=np.array(m['render_types'] or [0] * len(m['faces'])),
                    alpha=np.array(m['alpha'] or [0] * len(m['faces'])), tex=np.array(m['face_textures'], np.int64),
                    prio=np.array(m['priorities']), part=np.zeros(len(m['faces']), int))
    pos, V, F, cols, rts, als, txs, prs, pid = {}, [], [], [], [], [], [], [], []
    for k, m in enumerate(parts):
        def idx(i):
            p = tuple(int(x) for x in m['vertices'][i])
            if p not in pos:
                pos[p] = len(V); V.append(p)
            return pos[p]
        F += [tuple(idx(i) for i in f) for f in m['faces']]
        cols += m['colors']; rts += (m['render_types'] or [0] * len(m['faces'])); als += (m['alpha'] or [0] * len(m['faces']))
        txs += m['face_textures']; prs += m['priorities']; pid += [k] * len(m['faces'])
    return dict(V=np.array(V, np.int64), F=np.array(F, np.int64), colors=np.array(cols, np.int64), rt=np.array(rts),
                alpha=np.array(als), tex=np.array(txs, np.int64), prio=np.array(prs), part=np.array(pid))


# ----------------------------------------------------------------------------------------------- client light port
def _tdiv(a, b):
    """Rust i32 division (truncates toward zero), elementwise."""
    a = np.asarray(a, np.int64); b = np.asarray(b, np.int64)
    q = np.abs(a) // np.abs(b)
    return np.where((a < 0) ^ (b < 0), -q, q)


def normals(M):
    """model_light.rs Model::normals: per-face integer normal of length ~256; smooth faces add theirs to each corner
    VERTEX INDEX (so a split vertex = a hard edge); flat faces keep their own."""
    V, F = M['V'], M['F']
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    d, e = b - a, c - a
    n = np.stack([d[:, 1] * e[:, 2] - e[:, 1] * d[:, 2], d[:, 2] * e[:, 0] - e[:, 2] * d[:, 0],
                  d[:, 0] * e[:, 1] - e[:, 0] * d[:, 1]], 1).astype(np.int64)
    for i in range(len(n)):
        while np.any(np.abs(n[i]) > 8192):
            n[i] >>= 1
    ln = np.maximum(np.sqrt((n * n).sum(1).astype(float)).astype(np.int64), 1)
    n = _tdiv(n * 256, ln[:, None])
    vn = np.zeros((len(V), 3), np.int64); vc = np.zeros(len(V), np.int64)
    sm = M['rt'] == 0
    for k in range(3):
        np.add.at(vn, F[sm, k], n[sm]); np.add.at(vc, F[sm, k], 1)
    return n, vn, vc


def light(M, ambient=64, contrast=850, direction=(-30, -50, -30)):
    """per-face corner BRIGHTNESS (before the colour multiply) and shown lightness, exactly as model_light.rs.
    returns dict(bright (m,3) float with nan for unused corners, shown (m,3) lightness 2..126, kind (m,))."""
    D = np.array(direction, np.int64)
    length = int(math.sqrt(int((D * D).sum())))
    den = (contrast * length) >> 8
    fn, vn, vc = normals(M)
    F = M['F']
    kind = M['rt'].copy()
    kind[M['alpha'] == 255] = 2
    kind[M['alpha'] == 254] = 3
    bright = np.full((len(F), 3), np.nan)
    sm = kind == 0
    for k in range(3):
        v = F[sm, k]
        bright[sm, k] = ambient + _tdiv((vn[v] * D).sum(1), den * np.maximum(vc[v], 1))
    fl = kind == 1
    bright[fl, :] = (ambient + _tdiv((fn[fl] * D).sum(1), den + den // 2))[:, None]
    L = (M['colors'] & 127)[:, None]
    shown = np.clip((L * np.nan_to_num(bright).astype(np.int64)) >> 7, 2, 126).astype(float)
    shown[np.isnan(bright)] = np.nan
    tx = M['tex'] >= 0
    shown[tx] = np.clip(np.nan_to_num(bright[tx]), 2, 126)
    return dict(bright=bright, shown=shown, kind=kind, fn=fn, vn=vn, vc=vc)


# ----------------------------------------------------------------------------------------------- rendering
def write_def(path, files, ambient=0, contrast=0, recolor=(), scale=None, name='r2', extra=()):
    lines = [f'name={name}', 'models=' + '|'.join(Path(f).as_posix() if not str(f).startswith('cache:') else str(f)
                                                   for f in files),
             f'ambient={ambient}', f'contrast={contrast}']
    if recolor:
        lines.append('recolor=' + ','.join(f'{a}:{b}' for a, b in recolor))
    if scale:
        lines.append(f'scale={scale[0]},{scale[1]}')
    lines += list(extra)
    Path(path).write_text('\n'.join(lines) + '\n')
    return Path(path)


UNLIT = dict(ambient_add=64, contrast=400000)      # brightness 128 exactly: L_shown = L_painted


def render(defs, yaw=192, pitch=128, zoom=900, cell=(400, 400), aim=None, rows=('bind',), bg=None):
    """asset_npc draw; defs = list of def paths (or 'npc:ID'); returns list (per def) of list (per row) of RGB images."""
    with tempfile.TemporaryDirectory(dir=WORK) as t:
        out = Path(t) / 'o.bmp'
        args = [str(NPC_EXE), CACHE, 'draw', str(out), f'zoom={zoom}', f'yaw={yaw}', f'pitch={pitch}',
                f'cell={cell[0]}x{cell[1]}', 'rows=' + ','.join(rows)]
        if aim is not None:
            args.append(f'aim={aim}')
        args += [('def:' + Path(d).as_posix()) if not str(d).startswith(('npc:', 'player:')) else str(d) for d in defs]
        r = subprocess.run(args, capture_output=True, text=True)
        if r.returncode or 'NOT APPLIED' in r.stdout:
            raise RuntimeError('asset_npc failed\n' + ' '.join(args) + '\n' + r.stdout[-2000:] + r.stderr[-2000:])
        im = Image.open(out).convert('RGB')
        im.load()
    W, H = cell
    return [[im.crop((k * W, j * H, (k + 1) * W, (j + 1) * H)) for j in range(len(rows))] for k in range(len(defs))]


BG = (0x30, 0x2b, 0x25)


def mask_of(im):
    a = np.asarray(im).astype(int)
    return (np.abs(a - np.array(BG)).sum(2) > 0)


def bbox(ims):
    box = None
    for im in ims:
        m = mask_of(im)
        ys, xs = np.nonzero(m)
        if not len(xs):
            continue
        b = [xs.min(), ys.min(), xs.max() + 1, ys.max() + 1]
        box = b if box is None else [min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3])]
    return box


def lstar(rgb):
    c = np.asarray(rgb, float) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    y = c @ np.array([0.2126, 0.7152, 0.0722])
    return np.where(y > 216 / 24389, 116 * np.cbrt(y) - 16, y * 24389 / 27)


def hsl_pack(h, s, l):
    return ((np.asarray(h, np.int64) & 63) << 10) | ((np.asarray(s, np.int64) & 7) << 7) | (np.asarray(l, np.int64) & 127)


def hsl_split(c):
    c = np.asarray(c, np.int64)
    return (c >> 10) & 63, (c >> 7) & 7, c & 127
