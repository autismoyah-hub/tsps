"""From a sheet (one body drawn from several sides) to a body, and back. craft/sheet.md is the chapter.

    osrs.py sheet read PICTURE [OUT] --views 4 --high 330     cuts the sheet into its views and finds feet, top and middle; crops with a grid in units (whole views and thirds near by),
                                                              the paints in game numbers, and where the views contradict each other. OUT: a folder, else PICTURE's name and -read
    osrs.py sheet read PICTURE --part side:-40,200,60,330     one piece of one view, large, in units (across, up, across, up)
    osrs.py sheet beside ASSET PICTURE [OUT.png]              ours from the same sides under the picture, in the same frame, the two outlines over each other, one number a view (all but front and back are laid where they fit best):
                                                              the share both cover of what either covers (1 = the same). Give it the --views, --high .. that `read` was given
    osrs.py sheet make ASSET|ID OUT.png [--views 4|8]         the sheet of a finished body, ours or the game's, as it was modelled (no clip), facet by facet

ASSET: a folder with asset.json, or a model.bin. ID: an npc of the game.
--views N      how many views, row by row. 4 are taken for front, side, back, three quarters; 8 for eighths of a turn from the front on
--as 0,90,180,?   what they are, where that is wrong: degrees (0 front, 90 his left side with the head to the picture's left, 180 back, 270 the other side); ? = to be found
--high H       how tall the body is to be, from the lowest point to the highest, in game units (a player is about 190)
--tilt D       the picture looks D degrees down on the body, or up at it if D is below 0 (straight on: 0, and that is the better sheet)
--cuts X,X,X   where one view ends, in pixels, when two touch and the program cannot tell them apart

THE FRAME, the same in every picture and in pull.py: x to the body's own left (right in the front view), up from the feet, back: the face looks to minus back. In the front and back
views 0 is where the two halves mirror best, in a side view the middle of the feet, in the three quarters where front and side put it."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

NAMES = {0: 'front', 90: 'side', 180: 'back', 270: 'sideb'}
USUAL = {1: (0,), 2: (0, 90), 3: (0, 90, 180), 4: (0, 90, 180, None), 5: (0, None, 90, 180, 270), 8: (0, 35, 90, 145, 180, 215, 270, 325)}
GROUNDS = [(70, 72, 78), (206, 208, 212), (44, 46, 52), (120, 126, 150), (96, 128, 104)]          # what a sheet may stand on: the first that no paint of the body comes near


# ---------------------------------------------------------------- a body, drawn straight on
def body_of(what):
    """An npc's number, a folder with asset.json or a model.bin -> its points (x, up, back) in game units with the feet on 0, faces, paints. As modelled, without a clip."""
    from .model import Model
    s = [128, 128]
    if str(what).isdigit():
        from .asset import game
        d = game().npc(int(what)); m = game().body(int(what)); s = d['scale']
    elif Path(what).is_dir() or Path(what).name == 'asset.json':
        from .asset import Asset
        a = Asset(what); m = a.body(); s = a.d['scale']
    else: m = Model.load(what)
    k = m.solid(); C = m.C
    if max(m.d.get('face_textures') or [-1]) >= 0:
        from .bare import paints
        C = paints(m)
    V = m.V * [1, -1, 1] * np.array([s[0], s[1], s[0]]) / 128; V[:, 1] -= V[np.unique(m.F[k])][:, 1].min(); return V, m.F[k], C[k]


def turned(V, turn, tilt=0.):
    """Points as seen: across, up, away from the eye."""
    t, p = np.radians(turn), np.radians(tilt); X = V[:, 0] * np.cos(t) + V[:, 2] * np.sin(t); D = V[:, 2] * np.cos(t) - V[:, 0] * np.sin(t); Y = V[:, 1]
    return np.stack([X, Y * np.cos(p) + D * np.sin(p), D * np.cos(p) - Y * np.sin(p)], 1)


def draw(V, F, C, turn, box, k, tilt=0., ground=GROUNDS[0]):
    """box = (left, low, right, high) in units, k pixels a unit -> picture, mask. Straight on (no perspective), nearest face in front, each facet one tone; a face seen from its back is not drawn, as in the client."""
    from . import colour
    P = turned(V, turn, tilt); w, h = round((box[2] - box[0]) * k), round((box[3] - box[1]) * k); S = np.stack([(P[:, 0] - box[0]) * k - .5, (box[3] - P[:, 1]) * k - .5, P[:, 2]], 1)
    T = P[F]; N = np.cross(T[:, 2] - T[:, 0], T[:, 1] - T[:, 0]); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; lit = np.maximum(0, N @ (np.array([-.4, .75, -.55]) / 1.013)); near = np.full((h, w), np.inf); im = np.empty((h, w, 3), np.uint8); im[:] = ground; paint = {}
    for i in np.flatnonzero(N[:, 2] < -1e-4):
        a, b, c = S[F[i]]; x0, y0 = np.maximum(0, np.ceil(np.minimum(np.minimum(a, b), c)[:2])).astype(int); x1, y1 = np.floor(np.maximum(np.maximum(a, b), c)[:2]).astype(int); x1, y1 = min(x1, w - 1), min(y1, h - 1)
        if x1 < x0 or y1 < y0: continue
        d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-9: continue
        y, x = np.mgrid[y0:y1 + 1, x0:x1 + 1]; u = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / d; v = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / d; z = a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2]); s = (slice(y0, y1 + 1), slice(x0, x1 + 1)); on = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (z < near[s])
        l = min(126, int((int(C[i]) & 127) * (.7 + .45 * lit[i]))); q = int(C[i]) & ~127 | l
        if q not in paint: paint[q] = colour.rgb(q)
        near[s][on] = z[on]; im[s][on] = paint[q]
    return Image.fromarray(im), np.isfinite(near)


def make(what, out, views=4, tilt=0., px=700, turns=None):
    """The sheet of a body: 4 = front, side, back, three quarters in one row; 8 = two rows. -> (turns, height in units)"""
    V, F, C = body_of(what); turns = turns or [35 if t is None else t for t in USUAL[views]]; P = [turned(V[np.unique(F)], t, tilt) for t in turns]; lo, hi = min(p[:, 1].min() for p in P), max(p[:, 1].max() for p in P)
    half = max((p[:, 0].max() - p[:, 0].min()) / 2 for p in P); k = px * .92 / max(hi - lo, 2 * half); w = round(min(px, (2 * half + .12 * (hi - lo)) * k)); r = 2 if len(turns) > 5 else 1; full = px; px = round(min(px, 1.09 * (hi - lo) * k)); n = -(-len(turns) // r); from . import colour; T = np.array([colour.rgb(int(c) & ~127 | min(126, int((int(c) & 127) * q))) for c in np.unique(C) for q in (.7, .85, 1, 1.15)]); g = max(GROUNDS[:2] if np.abs(T - np.array(GROUNDS[0])).max(1).min() > 14 else GROUNDS, key=lambda g: min(15, np.abs(T - np.array(g)).max(1).min())); W = Image.new('RGB', (w * n, px * r), g)
    for i, (t, p) in enumerate(zip(turns, P)):
        c, m = (p[:, 0].max() + p[:, 0].min()) / 2, (lo + hi) / 2; W.paste(draw(V, F, C, t, (c - w / 2 / k, m - px / 2 / k, c + w / 2 / k, m + px / 2 / k), 2 * k, tilt, g)[0].resize((w, px), 1), (i % n * w, i // n * px))
    W.save(out); high = float(np.ptp(V[np.unique(F)][:, 1])); print(f'{out}: {len(turns)} views at ' + ', '.join(f'{t:g}' for t in turns) + f' degrees, {high:.0f} units high, {len(F)} faces' + (f', seen {abs(tilt):g} degrees from ' + ('above' if tilt > 0 else 'below') if tilt else '')); return turns, high


# ---------------------------------------------------------------- a picture, read
class View:
    """One view of a sheet: im the picture, m where the body is, turn (None: not known), k pixels a unit, x0 the column of 0, feet the row under the lowest point."""
    def __init__(self, im, m, turn): self.im, self.m, self.turn = im, m, turn; self.found = turn is None; y = np.flatnonzero(m.any(1)); self.top, self.feet = int(y[0]), int(y[-1]) + 1
    @property
    def name(self): return '34' if self.found else NAMES.get(self.turn, f'at{self.turn:g}')
    def box(self): x = np.flatnonzero(self.m.any(0)); return ((x[0] - self.x0) / self.k, (self.feet - self.top) / self.k * 0, (x[-1] + 1 - self.x0) / self.k, (self.feet - self.top) / self.k)
    def crop(self, box, k):
        """The picture and the mask in units: box = (left, low, right, high), k pixels a unit."""
        s = (round((box[2] - box[0]) * k), round((box[3] - box[1]) * k)); a = (self.k / k, 0, self.x0 + box[0] * self.k, 0, self.k / k, self.feet - box[3] * self.k); f = Image.fromarray(self.im); g = tuple(int(q) for q in self.ground)
        return f.transform(s, Image.AFFINE, a, Image.BICUBIC, fillcolor=g), np.asarray(Image.fromarray(self.m.astype(np.uint8) * 255).transform(s, Image.AFFINE, a, Image.BILINEAR)) > 127


def cut(picture, views=4, cuts=None):
    """-> [(picture of one view, its mask)], the colour of the ground. Views lie row by row; frame lines between them are left out."""
    I = np.asarray(Image.open(picture).convert('RGB')).astype(int); h, w = I.shape[:2]; e = max(2, h // 60); rim = np.concatenate([I[:e].reshape(-1, 3), I[-e:].reshape(-1, 3), I[:, :e].reshape(-1, 3), I[:, -e:].reshape(-1, 3)]); g = np.median(rim, 0); d = np.abs(I - g).max(2); noise = np.percentile(np.abs(rim - g).max(1), 75); m = d > (max(9, 3 * noise + 5) if noise else 3)
    rim = m & ndimage.binary_dilation(~m); m &= ~rim | (d >= .5 * ndimage.maximum_filter(d, 3))                         # at the soft edge of a drawing half covered counts as covered, less does not: else all comes out a pixel too large
    for ax in (0, 1):                                                                  # a line right across the sheet is a frame, not a body
        q = np.flatnonzero(m.mean(1 - ax) > .93)
        for i in q: s = slice(max(0, i - 2), i + 3); m[(s, slice(None)) if ax == 0 else (slice(None), s)] = False
    L, n = ndimage.label(m, np.ones((3, 3))); size = np.bincount(L.ravel()); size[0] = 0; m = (size > max(6, .0004 * size.max()))[L]
    if not m.any(): raise SystemExit(f'{picture}: nothing stands out from its ground')
    def runs(line, least): b = np.flatnonzero(np.diff(np.r_[0, line.astype(int), 0])); r = [list(q) for q in zip(b[::2], b[1::2])]; return r
    def join(r, n):
        while len(r) > n: i = min(range(len(r) - 1), key=lambda i: r[i + 1][0] - r[i][1]); r[i:i + 2] = [[r[i][0], r[i + 1][1]]]
        return r
    R = runs(m.any(1), 0); big = max(b - a for a, b in R)
    while len(R) > 1 and min(b - a for a, b in R) < .4 * big: i = min(range(len(R)), key=lambda i: R[i][1] - R[i][0]); j = i - 1 if i and (i == len(R) - 1 or R[i][0] - R[i - 1][1] < R[i + 1][0] - R[i][1]) else i; R[j:j + 2] = [[R[j][0], R[j + 1][1]]]
    if views % len(R): raise SystemExit(f'{len(R)} rows of drawings for {views} views: say --views N as they are, or cut the picture yourself')
    out = []
    for r, (a, b) in enumerate(R):
        n = views // len(R); s = m[a:b]; c = [0, *cuts[r * (n - 1):(r + 1) * (n - 1)], w] if cuts else None; q = [[x, y] for x, y in zip(c, c[1:])] if c else join(runs(s.any(0), 0), n)
        if len(q) < n: raise SystemExit(f'row {r + 1} shows {len(q)} drawings that stand apart, not {n}: at columns ' + ', '.join(f'{x} to {y}' for x, y in q) + f'. Is --views {views} right? If two views touch, say where one ends: --cuts X,X,..')
        for x, y in q: p = 4; v = np.pad(s[:, x:y], p); y0, x0 = max(0, a - p), max(0, x - p); J = np.empty((*v.shape, 3), np.uint8); J[:] = g; J[p:-p, p:-p] = I[a:b, x:y]; out.append((J, v))
    return out, g


def shared(a, b): return float((a & b).sum() / max(1, (a | b).sum()))


def read(picture, views=4, high=330., turns=None, cuts=None, quiet=True):
    """The sheet as a list of View with one frame for all."""
    turns = list(turns or USUAL.get(views) or [None] * views); cells, g = cut(picture, views, cuts)
    if len(turns) != views: raise SystemExit(f'{len(turns)} sides named for {views} views')
    L = [View(i, m, t) for (i, m), t in zip(cells, turns)]
    for v in L:
        v.ground = g; v.k = (v.feet - v.top) / high; x = np.flatnonzero(v.m.any(0)); mid = (x[0] + x[-1] + 1) / 2
        if v.turn in (0, 180):
            best = []
            for c in np.arange(-.2, .2001, .004) * (x[-1] - x[0]) + mid: r = np.arange(v.m.shape[1]); q = np.rint(2 * c - 1 - r).astype(int); ok = (q >= 0) & (q < v.m.shape[1]); o = np.zeros_like(v.m); o[:, ok] = v.m[:, q[ok]]; best.append((shared(v.m, o), -abs(c - mid), c))
            v.x0 = max(best)[2]
        else: f = np.flatnonzero(v.m[int(v.feet - .05 * (v.feet - v.top)):v.feet].any(0)); v.x0 = (f[0] + f[-1] + 1) / 2 if v.turn is not None else mid
    f, s, b = (next((v for v in L if v.turn in t), None) for t in ((0,), (90, 270), (180,)))
    if f and b:                                                                            # one body: the back lies over the front, mirrored, so its 0 is the front's
        half = 1.2 * max(abs(q) for v in (f, b) for q in (v.box()[0], v.box()[2])); A, B = rows(f, 2, high, half), rows(b, 2, high, half)[:, ::-1]; b.x0 += max((shared(A, np.roll(B, d, 1)), -abs(d), d) for d in range(-round(.1 * high), round(.1 * high) + 1))[2] * -b.k / 2
    for v in L:
        if v.turn is not None and v.turn % 90 == 0 or not (f and s): v.turn = 35 if v.turn is None else v.turn; continue
        v.turn, v.x0, v.out = seat(v, f, s, [v.turn] if v.turn is not None else range(20, 71, 5))
    return L


def rows(v, k, high, half):
    """The mask in units: k pixels a unit, 0 in the middle column."""
    return v.crop((-half, 0, half, high), k)[1]


def seat(v, f, s, turns):
    """Where a view between front and side belongs: (turn, column of 0, what the three cannot all be right about: {name of the view: mask of 1 pixel a unit}).
    At each height the body is some set of places (x, back); each view says at which it may stand, and what one view shows must stand at a place that the other two allow."""
    high = (f.feet - f.top) / f.k; half = 1.6 * max(abs(q) for w in (f, s, v) for q in ((0 - w.x0) / w.k, (w.m.shape[1] - w.x0) / w.k)); m, A, B = (rows(w, 1, high, half) for w in (v, f, s)); B = B[:, ::-1] if s.turn == 270 else B; n = m.shape[1]; c = np.arange(n) + .5 - n / 2; best = None; lines = [y for y in range(len(m)) if A[y].any() and B[y].any() and m[y].any()]
    def shut(t):                                                                       # all that front and side leave room for, seen from t
        o = np.zeros_like(m); u, w = np.cos(np.radians(t)), np.sin(np.radians(t))
        for y in lines: a, b = c[A[y]] * u, c[B[y]] * w; q = np.zeros(n + 2, int); i = np.clip(np.floor(np.add.outer(a, b) + n / 2).astype(int), 0, n - 1); o[y, i.ravel()] = True
        return ndimage.binary_closing(o, np.ones((1, 5))) | o
    for t in turns:
        h = shut(t)
        for d in range(-int(.25 * high), int(.25 * high) + 1, 2):
            q = np.roll(m, d, 1); r = (12 * (q & ~h).sum() + (h & ~q).sum(), abs(d))
            if best is None or r < best[0]: best = (r, t, d, q & ~h, q)
    _, t, d, out, q = best; u, w = np.cos(np.radians(t)), np.sin(np.radians(t)); fat = ndimage.binary_dilation(q, np.ones((3, 5))); no = {v.name: out, f.name: np.zeros_like(m), s.name: np.zeros_like(m)}
    for y in lines:
        a, b = np.flatnonzero(A[y]), np.flatnonzero(B[y]); ok = fat[y][np.clip(np.floor(np.add.outer(c[a] * u, c[b] * w) + n / 2).astype(int), 0, n - 1)]; no[f.name][y, a[~ok.any(1)]] = True; no[s.name][y, b[~ok.any(0)]] = True
    if s.turn == 270: no[s.name] = no[s.name][:, ::-1]
    return t, v.x0 - d * v.k, no


# ---------------------------------------------------------------- what is wrong with it
def patches(mask, least=30):
    """The larger pieces of a mask of 1 pixel a unit: [(size, across, up)], 0 across in the middle column."""
    L, n = ndimage.label(ndimage.binary_opening(mask, np.ones((3, 3)))); return sorted(((int((L == i).sum()), *(np.argwhere(L == i).mean(0)[::-1] * [1, -1] + [-mask.shape[1] / 2, mask.shape[0]])) for i in range(1, n + 1) if (L == i).sum() >= least), reverse=True)


def against(L, high):
    """Where the views contradict each other, as lines to print."""
    say = []; f, b, s = (next((v for v in L if v.turn == t), None) for t in (0, 180, 90)); H = [v.feet - v.top for v in L]; half = 1.2 * max(max(abs(v.box()[0]), abs(v.box()[2])) for v in L)
    if max(H) > 1.015 * min(H): say.append('drawn in different sizes: ' + ', '.join(f'{v.name} {h}' for v, h in zip(L, H)) + ' pixels high. Each was brought to the same height; what is then too wide or too narrow is a fault of the sheet')
    for a, o in ((f, b), (s, next((v for v in L if v.turn == 270), None))):
        if a and o:
            A, B = rows(a, 1, high, half), rows(o, 1, high, half)[:, ::-1]; say.append(f'{a.name} and {o.name}, one mirrored, share {shared(A, B):.2f} (the same body: .97 and over)')
            for m, w in ((A & ~B, a.name), (B & ~A, o.name)): say += [f'   only in the {w}: {n} square units near ({x:.0f}, {y:.0f} up) of the {a.name} view' for n, x, y in patches(m, max(30, .0006 * high ** 2))[:4]]
    for v in L:
        if hasattr(v, 'out'):
            n = sum(m.sum() for m in v.out.values()) / max(1, rows(v, 1, high, half).sum()); say.append(f'{v.name} with front and side: fits best when turned {v.turn:g} degrees (to 5 or so); {n:.1%} cannot be true in all three'); say += [f'   in the {name} view: {q} square units near ({x:.0f}, {y:.0f} up) stand where the other two leave no room' for name, m in v.out.items() for q, x, y in patches(m, max(30, .0006 * high ** 2))[:3]]
    return say


def tones(L, most=9):
    """The paints of the sheet: [(share, game colour of the middle tone, darkest and lightest lightness, {view: (low, high) in units})]. Lit and shaded faces of one paint count as one."""
    from . import colour
    px = [v.im[v.m].astype(int) for v in L]; at = [((v.feet - np.nonzero(v.m)[0]) / v.k) for v in L]; q = [(p >> 3) @ [1024, 32, 1] for p in px]; u, inv = np.unique(np.concatenate(q), return_inverse=True); n = np.bincount(inv); rgb = np.stack([u >> 10, u >> 5 & 31, u & 31], 1) * 8. + 4; s = rgb.sum(1) + 30; hue = (rgb + 10) / s[:, None]; group = np.full(len(u), -1); mid = []
    for i in np.argsort(-n):
        d = [np.abs(hue[i] - hue[j]).max() * 9 + abs(np.log(s[i] / s[j])) * .45 for j in mid]
        if d and min(d) < .42: group[i] = int(np.argmin(d))
        else: mid.append(i); group[i] = len(mid) - 1
    w = np.bincount(group, n); out = []; cutp = np.split(group[inv], np.cumsum([len(x) for x in q])[:-1]); all_ = np.concatenate(px)
    for g in np.argsort(-w)[:most]:
        if w[g] < .004 * n.sum(): break
        p = all_[group[inv] == g]; lum = p.sum(1); near = lambda a: colour.nearest(*np.median(p[np.abs(lum - np.percentile(lum, a)) <= 6], 0)); c = near(50); span = {}
        for v, y, z in zip(L, at, cutp):
            y = y[z == g]
            if len(y) > .004 * v.m.sum(): span[v.name] = tuple(np.percentile(y, (1, 99)))
        out.append((w[g] / n.sum(), c, near(8) & 127, near(92) & 127, span))
    return out


# ---------------------------------------------------------------- pictures
def font(n):
    for f in ('arialbd.ttf', 'DejaVuSans-Bold.ttf'):
        try: return ImageFont.truetype(f, n)
        except OSError: pass
    return ImageFont.load_default()


def gridded(v, box, k):
    """A piece of a view, large, with a line every 10 units (every 5 when near by) and numbers."""
    im = v.crop(box, k)[0]; d = ImageDraw.Draw(im, 'RGBA'); step = 5 if k >= 9 else 10; name = 20 if k >= 5 else 50; light = sum(v.ground) > 380; c = (0, 0, 0) if light else (255, 255, 255); f = font(15)
    for q in range(int(np.ceil(box[0] / step)) * step, int(box[2]) + 1, step): x = (q - box[0]) * k; d.line((x, 0, x, im.height), (*c, 150 if q == 0 else 90 if q % 50 == 0 else 34), 2 if q % 50 == 0 else 1)
    for q in range(int(np.ceil(box[1] / step)) * step, int(box[3]) + 1, step): y = (box[3] - q) * k; d.line((0, y, im.width, y), (*c, 150 if q == 0 else 90 if q % 50 == 0 else 34), 2 if q % 50 == 0 else 1)
    o = Image.new('RGB', (im.width + 40, im.height + 22), (24, 25, 29)); o.paste(im, (40, 0)); d = ImageDraw.Draw(o)
    for q in range(int(np.ceil(box[0] / name)) * name, int(box[2]) + 1, name): d.text((40 + (q - box[0]) * k, im.height + 11), str(q), (255, 230, 130), f, 'mm')
    for q in range(int(np.ceil(box[1] / name)) * name, int(box[3]) + 1, name): d.text((36, min(im.height - 8, max(8, (box[3] - q) * k))), str(q), (255, 230, 130), f, 'rm')
    return o


def across(v): return {0: 'x', 180: 'minus x', 90: 'back', 270: 'minus back'}.get(v.turn, 'across')


def write(picture, out, views, high, turns, cuts):
    """`sheet read`"""
    from . import colour
    L = read(picture, views, high, turns, cuts); out = Path(out); out.mkdir(parents=True, exist_ok=True); print(f'{len(L)} views, {high:g} units high; the pictures lie in {out.as_posix()}'); print('view      turned  height px  1 unit is  from .. to across')
    for v in L:
        b = v.box(); m = .03 * high; w = (b[0] - m, -m, b[2] + m, high + m); gridded(v, w, 1000 / high).save(out / f'{v.name}.png'); print(f'{v.name:9} {v.turn:4g}    {v.feet - v.top:7}   {v.k:6.2f} px  {b[0]:6.0f} .. {b[2]:<6.0f} ({across(v)})')
        for i, n in enumerate(('low', 'mid', 'top')): lo, hi = i * high / 3 - m, (i + 1) * high / 3 + m; r = v.crop((b[0] - m, lo, b[2] + m, hi), 1)[1].any(0); x = np.flatnonzero(r); gridded(v, (b[0] - m + x[0] - m, lo, b[0] - m + x[-1] + m, hi), 2300 / high).save(out / f'{v.name}-{n}.png')
    H = [gridded(v, (v.box()[0] - .02 * high, -.02 * high, v.box()[2] + .02 * high, 1.02 * high), 900 / high) for v in L[:5]]; W = Image.new('RGB', (sum(h.width for h in H), H[0].height)); x = 0
    for h in H: W.paste(h, (x, 0)); x += h.width
    W.save(out / 'all.png'); print('each as VIEW.png, near by as VIEW-top, -mid, -low.png, and all.png: the views side by side with one set of lines. Follow a line from view to view: hands, tail, belt, knee must lie on the same one'); print('\nDO THE VIEWS AGREE?'); [print(' ', l) for l in against(L, high) or ['nothing to compare: only one view, or none from the front and the side']]
    print('\nPAINTS (hue, saturation, lightness of the middle tone; lit and shaded sides of one paint counted as one), and from where to where up the body each view shows them (it may be hidden in one)'); names = [v.name for v in L]; print('  share   h  s  l  (dark..light)  ' + ''.join(f'{n:>11}' for n in names))
    for w, c, a, b, span in tones(L):
        h, s, l = map(int, colour.split(c)); print(f'  {w:5.1%}  {h:2} {s:2} {l:3}  ({a}..{b})'.ljust(34) + ''.join(f'{span[n][0]:.0f}-{span[n][1]:.0f}'.rjust(11) if n in span else '-'.rjust(11) for n in names))
    return L



def beside(what, picture, out, views=4, high=330., turns=None, cuts=None, tilt=0.):
    """-> [the share both outlines cover, one number a view]"""
    V, F, C = body_of(what); L = read(picture, views, high, turns, cuts); k = 640 / high; N, W, INSIDE = [], [], []; tall = np.ptp(V[np.unique(F)][:, 1])
    if abs(tall - high) > .02 * high: print(f'ours is {tall:.0f} units high, the picture was read as {high:g}: put that right first (--high), all else follows from it')
    low = V[np.unique(F)]; low = low[low[:, 1] < .05 * tall]; own = V - [0, 0, (low[:, 2].min() + low[:, 2].max()) / 2]
    for v in L:
        mid = own
        if tilt:                                                                         # seen from above a body stands taller or lower in the picture than it is: the measure is then what ours shows
            q = turned(own[np.unique(F)], v.turn, tilt)[:, 1]; v.k = (v.feet - v.top) / np.ptp(q); mid = own - [0, q.min() / np.cos(np.radians(tilt)), 0]
        b = v.box(); r = turned(mid[np.unique(F)], v.turn, tilt)[:, 0]; m = .05 * high; top = (v.feet - v.top) / v.k + m; box = (min(b[0], r.min()) - m, -m, max(b[2], r.max()) + m, top)
        if v.turn not in (0, 180):                                                       # where 0 lies in such a view, and often how far it is turned, no one has said: it is laid where it fits ours best
            wide = round(.15 * high); big = (box[0] - wide, box[1], box[2] + wide, box[3]); a = v.crop(big, 1)[1]; c = []
            for t in range(20, 71, 5) if v.found else (v.turn,): o = draw(mid, F, C, t, big, 1, tilt)[1]; c += [(shared(np.roll(a, e, 1), o), -abs(e), e, t) for e in range(-wide, wide + 1)]
            _, _, e, v.turn = max(c); v.x0 -= e * v.k; b = v.box(); r = turned(mid[np.unique(F)], v.turn, tilt)[:, 0]; box = (min(b[0], r.min()) - m, -m, max(b[2], r.max()) + m, top)
        p, a = v.crop(box, k); im, o = draw(mid, F, C, v.turn, box, k, tilt, tuple(int(q) for q in v.ground))
        if v.turn not in (0, 180): e = max((shared(np.roll(a, e, 1), o), -abs(e), e) for e in range(-round(k), round(k) + 1))[2]; v.x0 -= e / k * v.k; p, a = v.crop(box, k)
        N.append(shared(a, o)); move = max((shared(np.roll(a, d, 1), o), -abs(d), d) for d in range(-round(12 * k), round(12 * k) + 1, 3)); both = a & o; A, B = (np.asarray(q).astype(float) for q in (p, im)); g = np.median(A[both].sum(1)) / max(1, np.median(B[both].sum(1))) if both.any() else 1; e = np.abs(A - B * g).max(2) * both; e = ndimage.uniform_filter(e, 5); INSIDE.append(float(e[both].mean()) if both.any() else 0.); inner = Image.fromarray(np.where(both, np.minimum(255, 28 + 4 * e), 40).astype(np.uint8)).convert('RGB'); u = np.full((*a.shape, 3), 40, np.uint8); u[a & o] = 128; u[a & ~o] = (70, 150, 245); u[o & ~a] = (240, 70, 60); one = lambda q: np.asarray(Image.fromarray(q).resize((round(q.shape[1] / k), round(q.shape[0] / k)), 1)) if q.dtype != bool else np.asarray(Image.fromarray(q.astype(np.uint8) * 255).resize((round(q.shape[1] / k), round(q.shape[0] / k)), 1)) > 127
        cells = [p, im, Image.fromarray(u), inner]; W.append(cells); shift = -box[0] - (box[2] - box[0]) / 2; said = []
        for q, w in ((a & ~o, 'missing'), (o & ~a, 'too much')): said += [f'{w} {n} near ({x - shift:.0f}, {y + box[1]:.0f} up)' for n, x, y in patches(one(q), max(12, .0002 * high ** 2))[:2]]
        print(f'{v.name:6} {v.turn:4g} deg   {N[-1]:.3f}   inside {INSIDE[-1]:3.0f}   ' + (f'(moved {-move[2] / k:.0f} across it would be {move[0]:.3f})   ' if move[0] > N[-1] + .01 else '') + '; '.join(said))
    w = [max(c.width for c in r) for r in W]; h = max(r[0].height for r in W); O = Image.new('RGB', (sum(w) + 6 * (len(w) - 1), 4 * h + 36), (24, 25, 29)); d = ImageDraw.Draw(O); x = 0
    for r, a, v, n, q in zip(W, w, L, N, INSIDE): d.text((x + 6, 6), f'{v.name}  {n:.3f}  inside {q:.0f}', (255, 230, 130), font(18)); [O.paste(c, (x, 30 + i * (h + 2))) for i, c in enumerate(r)]; x += a + 6
    O.save(out); print(f'{Path(out).as_posix()}: the picture, ours, both outlines (grey: both, blue: only the picture, red: only ours), and where the tones inside differ (white: much). `inside` is that difference on the mean, of 255, ours made as light as the picture: once the outline fits it is the one that still moves. Its light is not ours unless `make` drew the sheet, so it never comes to 0'); return N


def main(argv):
    from .options import split
    a, o = split(argv, ('views', 'high', 'as', 'cuts', 'tilt', 'part', 'out', 'px'), ('help',))
    if len(a) < 2 or 'help' in o or a[0] not in ('read', 'beside', 'make'): print(__doc__); return 0 if not a or 'help' in o else 1
    n = int(o.get('views', len(o['as'].split(',')) if 'as' in o else 4)); high = float(o.get('high', 330)); turns = [None if t.strip() == '?' else float(t) % 360 for t in o['as'].split(',')] if 'as' in o else None; cuts = [int(c) for c in o['cuts'].split(',')] if 'cuts' in o else None; tilt = float(o.get('tilt', 0))
    if a[0] == 'make': make(a[1], o.get('out') or (a[2] if len(a) > 2 else 'sheet.png'), n, tilt, int(o.get('px', 700)), turns); return 0
    if a[0] == 'beside':
        if len(a) < 3: raise SystemExit('sheet beside ASSET PICTURE [OUT.png]')
        beside(a[1], a[2], o.get('out') or (a[3] if len(a) > 3 else 'beside.png'), n, high, turns, cuts, tilt); return 0
    out = Path(o.get('out') or (a[2] if len(a) > 2 else Path(a[1]).stem + '-read'))
    if 'part' in o:
        name, _, box = o['part'].partition(':'); box = [float(q) for q in box.split(',')]; L = {v.name: v for v in read(a[1], n, high, turns, cuts)}
        if name not in L or len(box) != 4 or box[2] <= box[0] or box[3] <= box[1]: raise SystemExit('--part VIEW:across,up,across,up with VIEW one of ' + ', '.join(L))
        out = out if out.suffix else out / f'{name}_{"_".join(f"{q:g}" for q in box)}.png'; out.parent.mkdir(parents=True, exist_ok=True); gridded(L[name], box, min(14., 1100 / max(box[2] - box[0], box[3] - box[1]))).save(out); print(out.as_posix()); return 0
    write(a[1], out, n, high, turns, cuts); return 0
