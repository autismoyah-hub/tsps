"""research-r4-boss-vfx-craft shared library. Private to this machine (cache-derived, revision 239).

Reuses READ ONLY:
  research-boss-motion/bmlib.py    posing (classic integer port of deform.rs, weighted float64 port of skeletal.rs;
                                   bounding boxes equal to the client's on 191 of 192 checked frames)
  research-jagex-craft/inscene_boss.py   pack_submission (fxpack.py, ids checked free, read back byte for byte)
  client asset_npc.exe draw        client-shaded pictures (Painter, lit once in rest pose: light(64+amb, 850+con, (-30,-50,-30)))
Every write goes to this folder (work/, data/) or render/research-r4-boss-vfx-craft/.
Run with  <PYTHON> -I -B
"""
import sys, json, pathlib, hashlib, math, collections
import numpy as np

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
B = HERE.parent
TF = B.parent
WORK = HERE / 'work'; DATA = HERE / 'data'
WORK.mkdir(exist_ok=True); DATA.mkdir(exist_ok=True)
RENDER = TF / 'render' / 'research-r4-boss-vfx-craft'; RENDER.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(B / 'research-boss-motion'))
sys.path.insert(0, str(B / 'research-jagex-craft'))
sys.path.insert(0, str(TF / 'author-pack' / 'tools'))
import bmlib as M                      # read only; its write folders redirected here
M.WORK = WORK; M.DATA = DATA
(WORK / 'merged').mkdir(exist_ok=True); (WORK / 'dump').mkdir(exist_ok=True)
import gamecol
PAL = np.clip(np.asarray(gamecol.table()), 0, 255).astype(np.uint8)

from PIL import Image, ImageDraw, ImageFont
import cv2

BG = (0x30, 0x2b, 0x25)


def font(n=14, bold=False):
    for f in (('arialbd.ttf' if bold else 'arial.ttf'), 'DejaVuSans.ttf'):
        try: return ImageFont.truetype(f, n)
        except Exception: pass
    return ImageFont.load_default()


# ------------------------------------------------------------------------------------------------ subjects
def _pack(sub):
    import inscene_boss as I
    I.CACHES = WORK / 'caches'
    return I.pack_submission(sub)


def register():
    if 'kragox' in M.SUBJECTS: return
    p = _pack(B / 'boss-kragox' / 'submission.json')
    M._s('kragox', p['npc'], 'Kragox (ours)', 'ours', [
        ('stand', 28270, 'idle'), ('walk', 28271, 'walk'), ('melee', 28272, 'Dual Crusher Cleave'),
        ('special', 28273, 'Caldera Tail Volley'), ('death', 28274, 'death')], cache=str(p['cache']),
         verdict='Strong model; motion "[quoted words withheld]" (2026-11-30-h)')
    p = _pack(B / 'boss-vaelgor' / 'submission-stage4.json')
    M._s('vaelgor', p['npc'], 'Vaelgor (ours)', 'ours', [
        ('stand', 28280, 'idle'), ('walk', 28281, 'walk'), ('melee', 28282, 'Wing-Slam & Jaw Rend'),
        ('special', 28283, 'Caldera Roar & Ash-Wing Sweep'), ('death', 28284, 'death')], cache=str(p['cache']),
         verdict='Clearly below model; motion "[quoted words withheld]" (2026-11-30-i)')
    M._s('kaelith3', 16450, 'Kaelith v3 (ours)', 'ours', [
        ('stand', 21250, 'idle'), ('walk', 21251, 'walk'), ('melee', 21252, 'Eclipse Cleave'),
        ('special', 21253, 'Solar Nova'), ('death', 21254, 'death')],
         cache=str(B / 'boss-eclipse-archon-v3' / 'work' / 'fig' / 'cache-show'),
         verdict='Usable model; motion "[quoted words withheld]" (2026-11-30-i)')
    M._s('galvek', 8095, 'Galvek', 'classic', [('stand', 7902, 'idle')])
    M._s('kreearra', 3162, "Kree'arra", 'classic', [('stand', 6976, 'idle')])
    M._s('yama', 14176, 'Yama', 'weighted', [('stand', 12140, 'idle')])


register()
S = M.SUBJECTS


def stand_sid(key): return [q for q in S[key]['seqs'] if q['role'] == 'stand'][0]['sid']


# ------------------------------------------------------------------------------------------------ client pictures
def client_draw(key, rows, yaw=192, zoom=1400, pitch=128, cell=(900, 900), aim=None):
    """client-shaded pictures (asset_npc.exe draw) of rows ['seq:SID:FRAME' | 'bind'] -> list of RGB arrays.
    aim (rest-height/2 units) defaults to the client's own rule. Cached in work/tiles."""
    s = S[key]
    aim = int(aim) if aim is not None else None
    tag = hashlib.md5(f"{s['cache']}|{s['npc']}|{rows}|{yaw}|{zoom}|{pitch}|{cell}|{aim}".encode()).hexdigest()[:16]
    d = WORK / 'tiles'; d.mkdir(exist_ok=True)
    png = d / f'{key}-{tag}.png'
    if not png.exists():
        bmp = d / f'{tag}.bmp'
        cmd = [M.NPC_EXE, s['cache'], 'draw', bmp, 'rows=' + ','.join(rows), f'zoom={zoom}', f'pitch={pitch}', f'yaw={yaw}',
               f'cell={cell[0]}x{cell[1]}'] + ([f'aim={aim}'] if aim is not None else []) + [f"npc:{s['npc']}"]
        M.run(cmd)
        Image.open(bmp).convert('RGB').save(png); bmp.unlink()
    im = np.asarray(Image.open(png).convert('RGB'))
    return [im[k * cell[1]:(k + 1) * cell[1], :cell[0]].copy() for k in range(len(rows))]


def rest_half(key):
    """the client's default aim for a single entry: rest height (after scale) / 2"""
    m = M.load(key)
    h = -(m['V'][:, 1].astype(float) * m['scale'][1] / 128.0)
    return int(max(h.max(), 0)) // 2


# ------------------------------------------------------------------------------------------------ own rasteriser
def pose(key, sid, frame):
    """posed vertices (x, h, z) after scale for distinct pose index `frame` (classic) / cycle (weighted)"""
    r = M.track(key, sid)
    k = min(frame, len(r['poses']) - 1)
    return r['poses'][k], r['alphas'][k]


def project(P, yaw, zoom, aim, cell, pitch=128):
    xy, z = M.project(P, yaw=yaw, focal=512, pitch=pitch, zoom=zoom, aim=aim)
    return xy + np.array([cell[0] / 2.0, cell[1] / 2.0]), z


def face_rgb(m):
    C = m['C'].astype(int) & 0xffff
    return PAL[C].astype(float)


def lit_rgb(m, P):
    """approximation of the client's Gouraud lighting (light(64+amb, 850+con, (-30,-50,-30)) on the posed mesh, per
    face, flat): used ONLY for the wire panel's underlay, never presented as the client's shading."""
    F = m['F']; V = P.copy(); V[:, 1] *= -1        # back to stored (y down)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    L = np.array([-30, -50, -30], float); L /= np.linalg.norm(L)
    d = n @ L
    return d


def raster(key, P, alpha, yaw, zoom, aim, cell, mode="flat", ss=2, wire_rgb=(235, 235, 235), cull=True, pitch=128):
    """mode flat: raw face colour (HSL16 palette, unlit) with face alpha; wire: hidden-line wireframe (visible edges)
    over the dimmed raw colour; id: int32 visible face index (-1 empty), opaque faces only, at cell size (ss=1);
    count: number of drawn faces covering each pixel (layering; a closed shell counts 2). Painter's order by mean depth."""
    m = M.load(key)
    F = m['F']; drawn = (np.asarray(alpha) < 254) & (m['T'] < 2)
    xy, z = project(P, yaw, zoom, aim, cell, pitch)
    if mode in ('id', 'count'): ss = 1
    xy = xy * ss
    W, H = cell[0] * ss, cell[1] * ss
    rgb = face_rgb(m)
    a = 1.0 - np.asarray(alpha, float) / 255.0
    depth = z[F].mean(1)
    order = np.argsort(-depth)
    tri = xy[F]
    if mode == 'id':
        img = np.full((H, W), -1, np.int32)
        for i in order:
            if drawn[i] and a[i] > 0.5: cv2.fillConvexPoly(img, np.round(tri[i]).astype(np.int32), int(i))
        return img
    if mode == 'count':
        img = np.zeros((H, W), np.int32); one = np.zeros((H, W), np.uint8)
        for i in range(len(F)):
            if not drawn[i] or a[i] <= 0.5: continue
            pts = np.round(tri[i]).astype(np.int32)
            x0, y0 = np.maximum(pts.min(0), 0); x1, y1 = np.minimum(pts.max(0) + 1, [W, H])
            if x1 <= x0 or y1 <= y0: continue
            sub = np.zeros((y1 - y0, x1 - x0), np.uint8)
            cv2.fillConvexPoly(sub, pts - [x0, y0], 1)
            img[y0:y1, x0:x1] += sub
        return img
    img = np.zeros((H, W, 3), np.float32); img[:] = BG
    lw = max(1, ss // 2)
    for i in order:
        if not drawn[i]: continue
        pts = np.round(tri[i]).astype(np.int32)
        col = rgb[i] if mode == 'flat' else rgb[i] * 0.55
        if a[i] >= 0.999:
            cv2.fillConvexPoly(img, pts, tuple(float(c) for c in col), lineType=cv2.LINE_8)
        else:
            x0, y0 = np.maximum(pts.min(0), 0); x1, y1 = np.minimum(pts.max(0) + 1, [W, H])
            if x1 > x0 and y1 > y0:
                sub = np.zeros((y1 - y0, x1 - x0), np.uint8)
                cv2.fillConvexPoly(sub, pts - [x0, y0], 1)
                sel = sub.astype(bool); reg = img[y0:y1, x0:x1]
                reg[sel] = reg[sel] * (1 - a[i]) + np.array(col, np.float32) * a[i]
        if mode == 'wire':
            cv2.polylines(img, [pts], True, wire_rgb if a[i] > 0.5 else (120, 200, 230), lw, lineType=cv2.LINE_AA)
    out = cv2.resize(img, (cell[0], cell[1]), interpolation=cv2.INTER_AREA)
    return np.clip(out, 0, 255).astype(np.uint8)


def mask_of(img, tol=6):
    return (np.abs(img.astype(int) - np.array(BG)).sum(2) > tol)


def bbox(mask):
    ys, xs = np.nonzero(mask)
    if not len(xs): return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


# ------------------------------------------------------------------------------------------------ composition
def label(im, text, size=14, fill=(240, 232, 214), bg=(20, 18, 16), bold=False):
    im = Image.fromarray(im) if isinstance(im, np.ndarray) else im
    d = ImageDraw.Draw(im)
    f = font(size, bold)
    tw = d.textlength(text, font=f)
    d.rectangle((0, 0, tw + 8, size + 6), fill=bg)
    d.text((4, 2), text, font=f, fill=fill)
    return im


def grid(cells, cols, pad=6, bg=(16, 15, 14)):
    cells = [Image.fromarray(c) if isinstance(c, np.ndarray) else c for c in cells]
    w = max(c.width for c in cells); h = max(c.height for c in cells)
    rows = (len(cells) + cols - 1) // cols
    out = Image.new('RGB', (cols * (w + pad) + pad, rows * (h + pad) + pad), bg)
    for i, c in enumerate(cells):
        out.paste(c, (pad + (i % cols) * (w + pad), pad + (i // cols) * (h + pad)))
    return out


def jdump(path, obj): M.jdump(path, obj)


def fit(key, P, cell, frac=0.9, yaw=None):
    """zoom and aim so the posed figure P fills `frac` of the cell (aim = middle of its height range)"""
    h0, h1 = P[:, 1].min(), P[:, 1].max()
    ext = max(h1 - h0, np.ptp(P[:, 0]), np.ptp(P[:, 2]))
    return int(ext * 512 / (frac * min(cell))), int((h0 + h1) / 2)


def views(key, sid, frame, yaw, cell, frac=0.9, pitch=128, zoom=None, aim=None, modes=('client', 'flat', 'wire')):
    """the same camera in up to three modes: client-shaded (asset_npc), own raw-colour flat, own hidden-line wire"""
    P, al = pose(key, sid, frame)
    z0, a0 = fit(key, P, cell, frac)
    zoom = zoom or z0; aim = a0 if aim is None else aim
    out = {}
    if 'client' in modes: out['client'] = client_draw(key, [f'seq:{sid}:{frame}'], yaw=yaw, zoom=zoom, pitch=pitch, cell=cell, aim=aim)[0]
    if "flat" in modes: out["flat"] = raster(key, P, al, yaw, zoom, aim, cell, "flat", pitch=pitch)
    if "wire" in modes: out["wire"] = raster(key, P, al, yaw, zoom, aim, cell, "wire", pitch=pitch)
    out['zoom'] = zoom; out['aim'] = aim
    return out
