"""r6lib.py: shared helpers for research track R6 (scenery carving/banding/organic mastery). Venv Python, numpy + Pillow.
Every rule drawn from these measurements is UNTESTED until the owner judges an asset built to it.

* subject(key) -> dict(m = merged model in CACHE coordinates (y down, as the client places it, def scale applied),
  d = definition values (size, ambient, contrast, name), effect = 'loc:ID' / 'locf:PATH' for the client harness)
  Real locs are read exactly as research-environments-craft/env_study.merged reads them (read-only import).
  Ours are read from their own .bin and .loc (the loose definition copied into work/ with absolute paths, the
  deployment key `animation=` removed as scenery-eclipse-obelisk/render_stage4.py does for the offline arena).
* raster(): a small numpy z-buffer rasteriser, ORTHOGRAPHIC, used only for the UNLIT views: flat painted albedo
  through the client's own palette (floor.rs palette, brightness 0.8: what a face shows at brightness 128),
  face-id buffers (wireframe = boundaries between visible triangles), silhouettes. It is NOT the client renderer;
  every LIT picture on the boards comes from the client harness (asset_arena.exe via board_study.capture).
* client_lit(): the revision-239 client's own loc path on the Fortis Colosseum floor (1824, 3106), loc light.

Cache-derived: everything this reads or writes stays on this machine.
"""
import json, math, sys, tempfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
WORK = HERE / 'work'; WORK.mkdir(exist_ok=True)
DATA = HERE / 'data'; DATA.mkdir(exist_ok=True)
RENDER = TF / 'render/research-r6-scenery-ui-mastery'; RENDER.mkdir(parents=True, exist_ok=True)
sys.dont_write_bytecode = True
sys.path[:0] = [str(TF / 'studies/research-environments-craft'), str(TF / 'studies/research-effects2'),
                str(TF / 'studies/tools-blender-craft'), str(TF / 'tools')]
import env_study as ES        # noqa: E402  (read-only)
import board_study as BS      # noqa: E402
import objlib                 # noqa: E402
import craftgeo as G          # noqa: E402
import osrscache as OC        # noqa: E402

B = TF / 'builds'
# ---------------------------------------------------------------------------------------------- subjects
ARCH = [  # (key, loc id, label)
    ('wardens', 45582, 'Wardens pillar 45582 (ToA 2022)'),
    ('necro', 44296, 'Necropolis obelisk 44296 (ToA 2022)'),
    ('fortis', 52490, 'Colosseum arena pillar 52490 (Fortis 2024)'),
    ('kourend', 52704, 'Column of Kourend 52704 (Civitas 2024)'),
    ('maximus', 52716, 'Statue of King Maximus 52716 (Civitas 2024)'),
    ('dt2pillar', 49238, 'Broken Pillar 49238 (DT2 2023)'),
    ('overgrown', 57576, 'Overgrown pillar 57576 (Varlamore 2025)'),
    ('camtorum', 56976, 'Cam Torum brazier 56976 (2024)'),
]
ORGANIC = [
    ('cypress', 52449, 'Cypress tree 52449 (Varlamore 2024)'),
    ('pine', 55122, 'Pine tree 55122 (Auburnvale 2025)'),
    ('oak', 51772, 'Oak tree 51772 (Varlamore 2024)'),
    ('roots', 57221, 'Large roots 57221 (Custodia 2025)'),
    ('treeroot', 56776, 'Tree root 56776 (Varlamore 2024)'),
    ('rock', 48569, 'Big rock 48569 (Stranglewood DT2 2023)'),
    ('crystals', 46701, 'Ancient essence crystals 46701 (DT2 2023)'),
    ('vine', 46416, 'Strange Vine 46416 (DT2 2023)'),
]
OURS = {
    'obelisk': dict(label='OURS Rift Obelisk (Strong, Sitting i)', bin=B / 'scenery-eclipse-obelisk/obelisk-final.bin',
                    loc=B / 'scenery-eclipse-obelisk/obelisk-final.loc'),
    'brazier': dict(label='OURS Solar Brazier (final)', bin=B / 'scenery-eclipse-brazier/brazier.bin',
                    loc=B / 'scenery-eclipse-brazier/brazier.loc'),
    'tree': dict(label='OURS proof tree (env-craft, UNTESTED)', bin=B / 'research-environments-craft/out/tree.bin',
                 loc=B / 'research-environments-craft/out/tree.loc'),
}


def _kv(path):
    out = {}
    for line in Path(path).read_text().splitlines():
        if '=' in line and not line.startswith('#'):
            k, _, v = line.partition('='); out[k.strip()] = v.strip()
    return out


def local_loc(key):
    """a copy of our loose definition with absolute model/anim paths, without `animation=` (offline arena)."""
    o = OURS[key]
    src = Path(o['loc'])
    lines = []
    for line in src.read_text().splitlines():
        if line.startswith('animation='):
            continue
        if line.startswith('model='):
            line = 'model=' + (src.parent / line.split('=', 1)[1]).as_posix()
        if line.startswith('anim='):
            line = 'anim=' + (src.parent / line.split('=', 1)[1]).as_posix()
        lines.append(line)
    dst = WORK / f'{key}.loc'
    dst.write_text('\n'.join(lines) + '\n')
    return dst


def subject(key):
    for k, oid, label in ARCH + ORGANIC:
        if k == key:
            d = objlib.obj(oid)
            m, shape, n = ES.merged(d)
            return dict(key=key, label=label, oid=oid, m=m, size=list(d['size']), ambient=d['ambient'],
                        contrast=d['contrast'], anim=d['anim'], effect=f'loc:{oid}', ours=False)
    o = OURS[key]
    kv = _kv(o['loc'])
    m = OC.decode_model(Path(o['bin']).read_bytes())
    n = len(m['faces'])
    for k_, dflt in (('alpha', 0), ('render_types', 0), ('face_textures', -1), ('priorities', 0), ('face_skins', 0)):
        if not m.get(k_):
            m[k_] = [dflt] * n
    return dict(key=key, label=o['label'], oid=None, m=m, size=[int(x) for x in kv.get('size', '1,1').split(',')],
                ambient=int(kv.get('ambient', 0)), contrast=int(kv.get('contrast', 0)), anim=kv.get('anim'),
                effect='locf:' + local_loc(key).as_posix(), ours=True)


def geo(s):
    """y-up arrays: V, F (all faces), colors, alpha, rt, keep (drawn), opaque."""
    m = s['m']
    g = G.from_cache(dict(vertices=[tuple(v) for v in m['vertices']], faces=m['faces'], colors=m['colors'],
                          face_textures=m['face_textures'], alpha=m['alpha'], render_types=m['render_types']),
                     keep_translucent=True)
    rt = np.array(m['render_types'], int)
    return dict(V=g['V'], F=g['F'], colors=g['colors'], alpha=g['alpha'], rt=rt, keep=g['keep'],
                opaque=g['keep'] & (g['alpha'] == 0), tex=g['textures'])


# ---------------------------------------------------------------------------------------------- palette
def _palette(brightness=0.8):
    gamma = np.array([int((n / 256.0) ** brightness * 256.0) for n in range(256)])
    out = np.zeros((65536, 3), np.uint8)
    i = np.arange(512)
    hue = (i >> 3) / 64.0 + 0.0078125
    sat = (i & 7) / 8.0 + 0.0625
    for j in range(128):
        light = j / 128.0
        high = np.where(light < 0.5, light * (1 + sat), light + sat - light * sat)
        low = 2 * light - high

        def ch(h):
            h = np.where(h > 1, h - 1, h); h = np.where(h < 0, h + 1, h)
            v = np.where(6 * h < 1, low + (high - low) * 6 * h,
                         np.where(2 * h < 1, high, np.where(3 * h < 2, low + (high - low) * (2 / 3 - h) * 6, low)))
            return gamma[np.clip((v * 256).astype(int), 0, 255)]
        idx = i * 128 + j
        out[idx, 0], out[idx, 1], out[idx, 2] = ch(hue + 1 / 3), ch(hue), ch(hue - 1 / 3)
    return out


PAL = _palette()


def hsl(c):
    c = np.asarray(c)
    return (c >> 10) & 63, (c >> 7) & 7, c & 127


# ---------------------------------------------------------------------------------------------- raster
def project(V, yaw, pitch):
    """orthographic: rotate about y by yaw (deg), camera elevated by pitch (deg) looking down. Returns
    (sx, sy_up, depth_toward_camera)."""
    t, p = math.radians(yaw), math.radians(pitch)
    x = V[:, 0] * math.cos(t) + V[:, 2] * math.sin(t)
    z = -V[:, 0] * math.sin(t) + V[:, 2] * math.cos(t)
    y = V[:, 1]
    sy = y * math.cos(p) - z * math.sin(p)
    dep = z * math.cos(p) + y * math.sin(p)
    return x, sy, dep


def raster(s, yaw=22, pitch=31, W=260, H=320, scale=None, ss=1, frame=None):
    """returns dict(rgb (H,W,3) unlit albedo on transparent=None mask, fid (H,W) face id or -1, scale, cover).
    frame=(cx, cy, scale) fixes the projection (for matched views); else the model's projected bbox is fitted."""
    g = s['_geo'] if '_geo' in s else geo(s)
    s['_geo'] = g
    V, F = g['V'], g['F']
    drawn = np.nonzero(g['keep'])[0]
    x, y, d = project(V, yaw, pitch)
    W2, H2 = W * ss, H * ss
    if frame is None:
        used = np.unique(F[drawn])
        x0, x1, y0, y1 = x[used].min(), x[used].max(), y[used].min(), y[used].max()
        sc = scale or 0.9 * min(W / max(x1 - x0, 1), H / max(y1 - y0, 1))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    else:
        cx, cy, sc = frame
    sc2 = sc * ss
    px = W2 / 2 + (x - cx) * sc2
    py = H2 / 2 - (y - cy) * sc2
    zb = np.full((H2, W2), -1e18)
    fid = np.full((H2, W2), -1, np.int64)
    trans = []
    for f in drawn:
        if g['alpha'][f] > 0:
            trans.append(f); continue
        _tri(f, F[f], px, py, d, zb, fid, W2, H2)
    rgb = PAL[np.asarray(g['colors'])[np.clip(fid, 0, None)]].astype(float)
    cover = fid >= 0
    # textured faces: their colour word is not a painted colour; drawn as a magenta checker (see the lit view)
    tx = cover & (np.asarray(g['tex'])[np.clip(fid, 0, None)] >= 0)
    if tx.any():
        yy, xx = np.indices(fid.shape)
        chk = ((xx // (3 * ss)) + (yy // (3 * ss))) % 2 == 0
        rgb[tx & chk] = (200, 60, 200); rgb[tx & ~chk] = (90, 30, 90)
    # translucent faces: blended over in depth order (no z write), alpha byte as the client stores it
    if trans:
        order = sorted(trans, key=lambda f: d[F[f]].mean())
        for f in order:
            m = np.zeros((H2, W2), bool)
            zz = np.full((H2, W2), -1e18); ff = np.full((H2, W2), -1, np.int64)
            _tri(f, F[f], px, py, d, zz, ff, W2, H2)
            m = (ff == f) & (zz >= zb - 0.5)
            a = 1 - g['alpha'][f] / 255.0
            rgb[m] = rgb[m] * (1 - a) + PAL[g['colors'][f]] * a
            rgb[m & ~cover] = PAL[g['colors'][f]] * a + np.array([60, 58, 52]) * (1 - a)
            cover |= m
    return dict(rgb=rgb.astype(np.uint8), fid=fid, cover=cover, frame=(cx, cy, sc), ss=ss)


def _tri(f, tri, px, py, d, zb, fid, W, H):
    xs, ys, zs = px[tri], py[tri], d[tri]
    x0, x1 = int(max(math.floor(xs.min()), 0)), int(min(math.ceil(xs.max()), W - 1))
    y0, y1 = int(max(math.floor(ys.min()), 0)), int(min(math.ceil(ys.max()), H - 1))
    if x0 > x1 or y0 > y1:
        return
    den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
    if abs(den) < 1e-9:
        return
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
    w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / den
    w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / den
    w2 = 1 - w0 - w1
    inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
    if not inside.any():
        return
    z = w0 * zs[0] + w1 * zs[1] + w2 * zs[2]
    sub = zb[y0:y1 + 1, x0:x1 + 1]
    upd = inside & (z > sub)
    sub[upd] = z[upd]
    fid[y0:y1 + 1, x0:x1 + 1][upd] = f


def wire(r, bg=(16, 16, 18), line=(255, 255, 255), dim=0.55):
    """the unlit albedo (dimmed) with the boundaries between visible triangles drawn."""
    fid = r['fid']
    e = np.zeros(fid.shape, bool)
    e[:, 1:] |= fid[:, 1:] != fid[:, :-1]
    e[1:, :] |= fid[1:, :] != fid[:-1, :]
    out = (r['rgb'].astype(float) * dim).astype(np.uint8)
    out[~r['cover']] = bg
    out[e & (r['cover'] | np.roll(r['cover'], 1, 0) | np.roll(r['cover'], 1, 1))] = line
    return out


def albedo(r, bg=(16, 16, 18)):
    out = r['rgb'].copy()
    out[~r['cover']] = bg
    return out


# ---------------------------------------------------------------------------------------------- client-lit
def extent(s):
    g = s['_geo'] if '_geo' in s else geo(s); s['_geo'] = g
    used = np.unique(g['F'][g['keep']])
    V = g['V'][used]
    return [float(x) for x in (V.max(0) - V.min(0))]


def client_lit(s, yaw_deg=22, cell=(300, 340), player=True, cycle=4):
    """the revision-239 client's loc path on the Fortis floor (research-environments-craft/board_study.capture)."""
    BS.fx.PLACE = (1824, 3106)
    im, focal = BS.capture(s['effect'], s['size'], extent(s), yaw_deg=yaw_deg, cell=cell, cycle=cycle, player=player)
    return np.asarray(im), focal


def save(a, path):
    Image.fromarray(np.asarray(a).astype(np.uint8)).save(path)
