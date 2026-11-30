"""w2alib.py: shared helpers for research track W2-A (restrained raid VFX, multi-floor telegraphs, cool carved
architecture, organic scenery). Private: revision-239 cache-derived. Every rule drawn from it is UNTESTED.

Reuses READ ONLY:
  research-r4-boss-vfx-craft/vfx.py   R4 measure()/summary() (effect = |frame - bare twin| > 36 summed RGB), HEAD camera
  client arena_view.exe               the client's own world-spot / projectile / actor-spot / loc paths on real map squares
  val-v7b-raid-vfx-v2/cache-4         revision 239 + Sitting i FX + Nova v2 / Cleave v2 (read only)
Writes only to this folder (work/, data/) and render/research-w2a-vfx-scenery-organic/.
Run:  <PYTHON> -I -B <script>
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, types, subprocess, pathlib, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
B = HERE.parent; TF = B.parent
WORK = HERE / 'work'; DATA = HERE / 'data'; RENDER = TF / 'render' / 'research-w2a-vfx-scenery-organic'
for _d in (WORK, DATA, RENDER): _d.mkdir(parents=True, exist_ok=True)
ARENA = _AP.bindir() / 'arena_view.exe'
CACHE = B / 'val-v7b-raid-vfx-v2' / 'cache-4'
R4 = B / 'research-r4-boss-vfx-craft'
# vfx.py imports r4lib only for path constants; give it a stand-in so nothing is created in R4's folders.
sys.modules.setdefault('r4lib', types.SimpleNamespace(TF=TF, B=B, WORK=WORK, DATA=DATA, RENDER=RENDER))
sys.path.insert(0, str(R4))
import vfx as V4  # noqa: E402  (read only: measure, summary, hue_dist, lum)
V4.OUT = WORK / 'frames'; V4.CACHE = CACHE

SPOTS = {}
for _l in open(B / 'research-effects' / 'data' / 'spots.jsonl'):
    _r = json.loads(_l); SPOTS[_r['id']] = _r

# ---------------------------------------------------------------- floors (real map squares; research-arenas/ARENAS.md)
FLOORS = {
    'fortis':  dict(x=1826, y=3102, plane=0, label='Fortis Colosseum sand (Sol Heredit)'),
    'verzik':  dict(x=3164, y=4312, plane=0, label='ToB Verzik Vitur stone'),
    'wardens': dict(x=3808, y=5154, plane=1, label='ToA Wardens obelisk room'),
    'baba':    dict(x=3812, y=5410, plane=0, label='ToA Ba-Ba red terracotta tile'),
    'akkha':   dict(x=3680, y=5407, plane=1, label='ToA Akkha floor'),
    'zebak':   dict(x=3934, y=5408, plane=0, label='ToA Zebak floor'),
    'kephri':  dict(x=3551, y=5408, plane=0, label='ToA Kephri floor'),
    'inferno': dict(x=2271, y=5343, plane=0, label='Inferno floor (red-black)'),
    'doom':    dict(x=1311, y=9572, plane=0, label='Doom of Mokhaiotl delve'),
}


def head(floor='fortis', size=(1024, 668), focal=512, yaw=16080, dist=(1293.45, 535.76), up=60, dx=0.5, pin=True):
    f = FLOORS[floor]
    return [f"plane {f['plane']}"] + (['pin'] if pin else []) + [f'size {size[0]} {size[1]}', f'focal {focal}',
            f"camera {f['x'] + dx} {f['y']}.0 {yaw} {dist[0]} {dist[1]} {up}"]


def actors(floor='fortis', boss=True):
    f = FLOORS[floor]; x, y = f['x'], f['y']
    a = [f'player {x - 3} {y} 0 1536 - stand=808']
    if boss: a = [f'npc 16420 {x - 1} {y + 4} 0'] + a
    return a


def render(key, lines, cycles, sub='frames'):
    """client frames for a scene (lines = full script without render); cached as work/<sub>/<key>/f-CCCC.png"""
    d = WORK / sub / key; d.mkdir(parents=True, exist_ok=True)
    cycles = sorted(set(cycles))
    need = [c for c in cycles if not (d / f'f-{c:04}.png').exists()]
    if need:
        prefix = (d / 'frame').as_posix()
        (d / 'scene.txt').write_text('\n'.join(lines + ['render ' + ','.join(map(str, need)) + ' ' + prefix]) + '\n')
        r = subprocess.run([str(ARENA), str(CACHE), str(d / 'scene.txt')], capture_output=True, text=True)
        (d / 'client.log').write_text(r.stdout + r.stderr)
        if r.returncode: raise SystemExit(f'arena_view failed for {key}:\n{r.stdout[-1500:]}{r.stderr[-1500:]}')
        for c in need:
            b = d / f'frame-{c:04}.bmp'
            with Image.open(b) as im: im.convert('RGB').save(d / f'f-{c:04}.png', compress_level=1)
            b.unlink()
    out = {}
    for c in cycles:
        with Image.open(d / f'f-{c:04}.png') as im: out[c] = np.asarray(im.convert('RGB'))
    return out


def player_height(floor='fortis', sub='frames'):
    a = render(f'_player-{floor}', head(floor) + actors(floor), [100], sub)[100]
    b = render(f'_noplayer-{floor}', head(floor) + actors(floor)[:1], [100], sub)[100]
    ys, xs = np.nonzero(np.abs(a.astype(int) - b.astype(int)).sum(2) > 36)
    return int(ys.max() - ys.min()), (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))


# ---------------------------------------------------------------- colour helpers
def lum(a): return np.asarray(a, float) @ np.array([0.299, 0.587, 0.114])


def hsv(px):
    px = np.asarray(px, float).reshape(-1, 3) / 255
    mx = px.max(1); mn = px.min(1); d = mx - mn
    s = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0)
    h = np.zeros(len(px)); r, g, b = px.T
    m = d > 1e-6
    i = m & (mx == r); h[i] = ((g[i] - b[i]) / d[i]) % 6
    i = m & (mx == g) & ~(mx == r); h[i] = (b[i] - r[i]) / d[i] + 2
    i = m & (mx == b) & ~(mx == r) & ~(mx == g); h[i] = (r[i] - g[i]) / d[i] + 4
    return h * 60, s, mx


HEAT = ['white-hot', 'gold', 'orange', 'crimson', 'ember', 'cool', 'neutral']
HEAT_RGB = dict(zip(HEAT, [(250, 248, 230), (240, 200, 70), (235, 120, 30), (180, 30, 30), (70, 34, 22),
                           (90, 170, 230), (150, 150, 150)]))


def heat_classes(px):
    """share of rendered effect pixels per heat class.
    white-hot: L > 215 and S < 0.35.  cool: S > 0.25, hue 160..300.  neutral: S < 0.25.
    warm rest: ember L < 60; gold hue 38..160; orange 15..38; crimson < 15 or > 300."""
    px = np.asarray(px, float).reshape(-1, 3)
    if not len(px): return {k: 0.0 for k in HEAT}
    L = lum(px); h, s, v = hsv(px)
    wh = (L > 215) & (s < 0.35)
    cool = ~wh & (s > 0.25) & (h >= 160) & (h <= 300)
    neutral = ~wh & ~cool & (s < 0.25)
    warm = ~wh & ~cool & ~neutral
    ember = warm & (L < 60)
    gold = warm & ~ember & (h >= 38) & (h < 160)
    orange = warm & ~ember & (h >= 15) & (h < 38)
    crimson = warm & ~ember & ~gold & ~orange
    return {k: round(float(m.mean()), 3) for k, m in zip(HEAT, (wh, gold, orange, crimson, ember, cool, neutral))}


# ---------------------------------------------------------------- shape helpers (effect masks)
def shape_stats(mask):
    """silhouette breakup of a boolean mask:
    solidity = area / convex-hull area (1 = a convex slab, low = ragged / fragmented);
    fragments = outer components >= 12 px; roughness = P^2 / (4 pi A) of the largest component (1 = disc);
    aspect = bbox h / w; spikes = convexity defects deeper than 4 px on the largest component;
    largest_share = largest component / all components."""
    import cv2
    m = np.ascontiguousarray(mask.astype(np.uint8))
    n = int(m.sum())
    if n < 30: return None
    cnts, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    outer = [c for i, c in enumerate(cnts) if hier[0][i][3] < 0]
    areas = [cv2.contourArea(c) for c in outer]
    frags = sum(1 for a in areas if a >= 12)
    hull = cv2.convexHull(np.vstack(outer))
    ha = max(cv2.contourArea(hull), 1)
    big = outer[int(np.argmax(areas))]
    P = cv2.arcLength(big, True); A = max(cv2.contourArea(big), 1)
    ys, xs = np.nonzero(m)
    holes = sum(1 for i, c in enumerate(cnts) if hier[0][i][3] >= 0 and cv2.contourArea(c) >= 6)
    spikes = 0
    if len(big) >= 5:
        try:
            hi = cv2.convexHull(big, returnPoints=False)
            dfx = cv2.convexityDefects(big, hi)
            if dfx is not None: spikes = int((np.asarray(dfx).reshape(-1, 4)[:, 3] / 256.0 > 4).sum())
        except cv2.error:
            pass
    return dict(px=n, solidity=round(min(n / ha, 1.0), 3), fragments=frags, roughness=round(P * P / (4 * math.pi * A), 2),
                aspect=round((np.ptp(ys) + 1) / (np.ptp(xs) + 1), 2), holes=holes, spikes=spikes,
                largest_share=round(max(areas) / max(sum(areas), 1), 3))


def radial_irregularity(mask, squash=2.2, bins=72):
    """floor residue outline: outer radius per angle bin after undoing the camera's vertical squash.
    cv = std/mean of the radius (0 = clean circle); jag = mean |step| between neighbouring bins / mean radius."""
    ys, xs = np.nonzero(mask)
    if len(xs) < 30: return None
    cx, cy = xs.mean(), ys.mean()
    ang = np.arctan2((ys - cy) * squash, xs - cx)
    r = np.hypot(xs - cx, (ys - cy) * squash)
    k = ((ang + math.pi) / (2 * math.pi) * bins).astype(int) % bins
    rad = np.array([r[k == i].max() if (k == i).any() else 0 for i in range(bins)])
    rr = rad[rad > 0]
    d = np.abs(np.diff(np.r_[rr, rr[:1]]))
    return dict(cv=round(float(rr.std() / max(rr.mean(), 1e-6)), 3), jag=round(float(d.mean() / max(rr.mean(), 1e-6)), 3),
                coverage=round(float((rad > 0).mean()), 2))


def hsl16(c):
    c = int(c) & 0xffff
    return (c >> 10) & 63, (c >> 7) & 7, c & 127


# ---------------------------------------------------------------- composition
def font(n=14, bold=False):
    for f in (('arialbd.ttf' if bold else 'arial.ttf'), 'segoeui.ttf', 'DejaVuSans.ttf'):
        try: return ImageFont.truetype(f, n)
        except Exception: pass
    return ImageFont.load_default()


def to_im(a):
    return a if isinstance(a, Image.Image) else Image.fromarray(np.asarray(a).astype(np.uint8))


def label(im, text, size=13, fill=(240, 232, 214), bg=(20, 18, 16), bold=False, pos=(0, 0)):
    im = to_im(im).copy()
    d = ImageDraw.Draw(im); f = font(size, bold)
    tw = d.textlength(text, font=f)
    d.rectangle((pos[0], pos[1], pos[0] + tw + 8, pos[1] + size + 5), fill=bg)
    d.text((pos[0] + 4, pos[1] + 1), text, font=f, fill=fill)
    return im


def text_block(w, lines, size=13, fill=(225, 220, 205), bg=(16, 15, 14), lh=None, title=None, tfill=(255, 200, 120)):
    lh = lh or size + 5
    h = 8 + (size + 9 if title else 0) + lh * len(lines) + 4
    im = Image.new('RGB', (w, h), bg); d = ImageDraw.Draw(im); y = 4
    if title:
        d.text((8, y), title, font=font(size + 2, True), fill=tfill); y += size + 9
    for t in lines:
        col = fill
        if isinstance(t, tuple): t, col = t
        d.text((8, y), t, font=font(size), fill=col); y += lh
    return im


def stack(ims, bg=(16, 15, 14), pad=0, horizontal=False):
    ims = [to_im(i) for i in ims]
    if horizontal:
        W = sum(i.width for i in ims) + pad * (len(ims) - 1); H = max(i.height for i in ims)
        out = Image.new('RGB', (W, H), bg); x = 0
        for i in ims: out.paste(i, (x, 0)); x += i.width + pad
    else:
        W = max(i.width for i in ims); H = sum(i.height for i in ims) + pad * (len(ims) - 1)
        out = Image.new('RGB', (W, H), bg); y = 0
        for i in ims: out.paste(i, (0, y)); y += i.height + pad
    return out


def jdump(path, obj):
    def conv(o):
        if isinstance(o, np.integer): return int(o)
        if isinstance(o, np.floating): return float(o)
        if isinstance(o, np.ndarray): return o.tolist()
        raise TypeError(type(o))
    pathlib.Path(path).write_text(json.dumps(obj, indent=1, default=conv))
