"""Camera runs, stills and a film with letters under it, of ANY place that ensemble.json describes (osrskit.scenery.Room) or of a real one.

    osrs.py run KIT/osrskit/shots.py stills PLACE_FOLDER OUT_FOLDER [1,4,11]      one picture a shot, with its line under it
    osrs.py run KIT/osrskit/shots.py film   PLACE_FOLDER OUT.mp4    [1,4,11]      every shot with its camera move
    osrs.py run KIT/osrskit/shots.py strips PLACE_FOLDER OUT.png    [1,4,11]      eight moments of each, before the film
    osrs.py run KIT/osrskit/shots.py beside PLACE_FOLDER OUT.png                  each still beside the frame of the old film ("film", "t" of a shot)

PLACE_FOLDER/shots.json:
  {"canvas": [640, 360], "focal": .62,                    focal in widths of the picture (.5 = 90 degrees across, the game's own; .62 = 78)
   "film": "../ref/x.mp4",                                 the film it follows, for `beside`
   "cast": {"green": "figures/green", "elf": 5293},        a folder of ours, or an npc of the game
   "shots": [{"line": "word for word", "t": 12, "secs": 14, "plane": 0,
      "eye": [x, y, up], "look": [x, y, up],              room tiles and units above HEIGHT 0 OF THE MAP (not above the ground there), so nothing jumps when the ground is not flat.
      "ground": true                                       ... unless this is said: then `up` is above the ground under each point
      "eye2": .., "look2": .., "ease": true,                where they are at the end; or "keys": [[second, eye, look], ..]
      "still": .5,                                          the moment of the still, as a share of the shot
      "people": [["green", x, y, angle, clip or sequence, start], ..],   or in place of the clip a list: [[clip, cycle], [clip, cycle], ..]
      "says": [["Mind the ferns!", 1, 2.0, 5.0, 215], ..],   what the first person says over their head, from second 2 to 5, 215 units over the feet
      "lines": ["walk n1 {3} {4} 30", ..]}]}                more lines for the client (calls film); {x+3} {y+4}: room tile 3,4 in the world
In code: from osrskit.shots import Place, caption
A shot has its own people, and each `plane` its own load of the map (4 to 20 s). People stand on the plane of their shot."""
import json, math, re, sys
from pathlib import Path
import numpy as np
from PIL import Image
from osrskit import stage, scenery as S, ui
from osrskit.asset import Asset
from osrskit.codec import ifdraw

BAR = 34          # the black strip under the picture, for 640 wide


def caption(im, text, colour=0xffffff, font='q8', bar=None):
    """The picture with a black strip under it and the line in the game's own letters (q8 quill, p12 plain, b12 bold), broken where the client would break it. A wide picture gets them twice the size."""
    k = max(1, round(im.width / 640)); w = im.width // k; f = ui.cache().font(ui.FONTS[font]); L = ifdraw.wrap(f, text, w - 24); lh = f.ascent + 4; h = max((bar or BAR), len(L) * lh + 10); h += h % 2
    r = ifdraw.Raster((w, h), 0); d = dict(colors=[colour], transparency=0, text_shadow=False, line_height=lh, text_alignment=(1, 1), text='<br>'.join(L), if3=True)
    ifdraw.draw_text(r, f, d, 0, 0, w, h); s = Image.fromarray(r.px).resize((w * k, h * k), 0); o = Image.new('RGB', (im.width, im.height + h * k)); o.paste(im, (0, 0)); o.paste(s, ((im.width - s.width) // 2, im.height)); return o


def shout(im, text, x, y, colour=0xffff00, font='b12'):
    """What somebody says over their head, as the game writes it, the middle of its foot at x, y."""
    k = max(1, round(im.width / 640)); f = ui.cache().font(ui.FONTS[font]); w, h = ifdraw.width(f, text) + 4, f.up + f.down + 3; r = [ifdraw.Raster((w, h), b) for b in (0xff00ff, 0x00ff00)]; d = dict(colors=[colour], transparency=0, text_shadow=True, line_height=0, text_alignment=(1, 1), text=text, if3=True)
    for q in r: ifdraw.draw_text(q, f, d, 0, 0, w, h)
    m = Image.fromarray(((r[0].px == r[1].px).all(2) * 255).astype(np.uint8)).resize((w * k, h * k), 0); im = im.copy(); im.paste(Image.fromarray(r[0].px).resize((w * k, h * k), 0), (round(x - w * k / 2), round(y - h * k)), m); return im


class Place:
    def __init__(self, folder):
        self.dir = Path(folder).resolve(); self.d = json.loads((self.dir / 'shots.json').read_text(encoding='utf8')); self.canvas = tuple(self.d.get('canvas', (640, 360)))

    def heights(self, land, reach):
        """-> up(x, y, plane): the height of the ground at a point in room tiles, as the client reckons it."""
        import functools
        tile, upper = land.get('tile'), land.get('upper')
        @functools.lru_cache(maxsize=None)
        def corner(x, y, z):
            t = (tile(x, y) or {}) if z == 0 else (upper(x, y) or {} if upper else {}); h = t.get('high'); r = round((h or 0) / 8); h = (0 if r < 1 else min(255, max(2, r))) * 8
            return h if z == 0 else corner(x, y, 0) + (h if 'high' in t else 240)
        def up(x, y, z=0):
            a, b = math.floor(x), math.floor(y); u, v = x - a, y - b
            return sum(corner(a + i, b + j, z) * (u if i else 1 - u) * (v if j else 1 - v) for i in (0, 1) for j in (0, 1))
        return up

    def scene(self, shots):
        """One load of the map with everybody of these shots in it. -> scene; each shot gets its actors in shot['_who']"""
        import runpy
        plane = shots[0].get('plane', 0); R = S.Room(self.dir); R.d['players'], R.d['actors'], R.d['effects'] = [], [], []; self.R = R
        cast = {k: (v, {}) if isinstance(v, int) else Asset(self.dir / v).place(R.o) for k, v in self.d.get('cast', {}).items()}
        self.spots = {}          # "spots": {"moon": {"model": "moon.bin", ..}, "hit": {"of": 2127, "recolor": [[from, to]]}}: graphics of ours, or the game's in other paints; a line calls them <moon>
        for k, v in self.d.get('spots', {}).items():
            from osrskit.asset import game
            v = dict(v); base = {a: b for a, b in game().spot(v.pop('of')).items() if a in ('model', 'sequence', 'scale', 'rotation', 'ambient', 'contrast', 'flag')} if 'of' in v else {}; m = v.pop('model', None); 
            if isinstance(v.get('sequence'), str): R.o._n['seq'] += 1; v['sequence'] = R.o.sequence(R.o._n['seq'] - 1, self.dir / v['sequence'])          # a folder with a clip of ours
            self.spots[k] = R.o.spot({**base, **v}, (self.dir / m).read_bytes() if m else None)
        land = runpy.run_path(str(self.dir / R.d['land'])) if 'land' in R.d else {'tile': lambda x, y: {}}; self.up = self.heights(land, 0)
        s = R.scene(); s.at = s.home = (s.at[0], s.at[1], plane); n = 0
        for q in shots:
            q['_who'] = []
            for name, x, y, angle, *more in q.get('people', []):
                nid, clips = cast[name]; plays = more[0] if more and isinstance(more[0], list) else [[more[0], more[1] if len(more) > 1 else 0]] if more else []
                s.add(f'npc {nid} {R.x + x} {R.y + y} {angle}' + ''.join(f' seq={clips.get(c, c)}@{t}' for c, t in plays if c is not None)); n += 1; q['_who'].append(f'n{n}')
            f = lambda m: str({'x': R.x, 'y': R.y, 'n': n - len(q['_who'])}[m[1]] + int(m[2] or 0))
            for l in q.get('lines', []): s.add(re.sub(r'<(\w+)>', lambda m: str(self.spots[m[1]]), re.sub(r'\{([xyn])([+-]\d+)?\}', f, l)))
        return s

    def view(self, q, f):
        """Eye and look at a share f of the shot, in room tiles and units above height 0."""
        g = (lambda p: (p[0], p[1], p[2] + self.up(p[0], p[1], q.get('plane', 0)))) if q.get('ground') else tuple
        if 'keys' in q:
            T = [k[0] for k in q['keys']]; t = f * T[-1]; return [np.array([np.interp(t, T, [g(k[j])[i] for k in q['keys']]) for i in range(3)]) for j in (1, 2)]
        f = f * f * (3 - 2 * f) if q.get('ease') else f; a, b = (np.array(g(q[k]), float) for k in ('eye', 'look')); c, d = (np.array(g(q.get(k, q[k[:-1]])), float) for k in ('eye2', 'look2')); return a + (c - a) * f, b + (d - b) * f

    def cam(self, q, f, canvas):
        """The client's camera line for that moment. Its height counts from the ground under the point looked at: reckoned out here."""
        e, l = self.view(q, f); dx, dy = (l[0] - e[0]) * 128, (l[1] - e[1]) * 128; flat = math.hypot(dx, dy) or 1; yaw = math.atan2(-dx, dy) % math.tau / math.tau * 16384
        up = l[2] - self.up(l[0], l[1], q.get('plane', 0)); return [f'cam={self.R.x + l[0]:.4f},{self.R.y + l[1]:.4f},{yaw:.2f},{flat:.3f},{e[2] - l[2]:.3f},{up:.2f}', f'focal={q.get("focal", self.d.get("focal", .62)) * canvas[0]:.1f}', f'size={canvas[0]},{canvas[1]}']

    def draw(self, want, canvas, frames):
        """want: [(number, shot)], frames(shot) -> [(share, cycle)]. -> {number: [images]}; one load a plane."""
        out = {}
        for plane in sorted({q.get('plane', 0) for _, q in want}):
            G = [(k, q) for k, q in want if q.get('plane', 0) == plane]; s = self.scene([q for _, q in G]); names = {}
            for k, q in G:
                for i, (f, c) in enumerate(frames(q)): names[k, i] = c; s.shots.append(((k, i), [c], self.cam(q, f, canvas) + ['only=' + (','.join(q['_who']) or 'none')]))
            r = s.run()
            for k, q in G: out[k] = [self.said(q, f, c, r[k, i][c]) for i, (f, c) in enumerate(frames(q))]
        return out

    def said(self, q, f, c, im):
        """"says": [[text, number of the person, second it begins, second it ends, height over the feet], ..]: drawn on the picture, where their head is (people who stand still)."""
        for text, i, a, b, h in q.get('says', []):
            if not a * 50 <= c < b * 50: continue
            e, l = self.view(q, f); _, x, y, *_ = q['people'][i - 1]; z = q.get('plane', 0); n = 1 if h < 260 else 2; t = np.array(((x + n / 2) * 128, (y + n / 2) * 128, self.up(x + n / 2, y + n / 2, z) + h)); E = np.array((e[0] * 128, e[1] * 128, e[2])); L = np.array((l[0] * 128, l[1] * 128, l[2])) - E; L /= np.linalg.norm(L); S = np.cross(L, (0, 0, 1)); S /= np.linalg.norm(S); U = np.cross(S, L); v = t - E; F = q.get('focal', self.d.get('focal', .62)) * im.width
            if v @ L > 50: im = shout(im, text, im.width / 2 + F * (v @ S) / (v @ L), im.height / 2 - F * (v @ U) / (v @ L))
        return im

    def pick(self, which=None): return [(k + 1, q) for k, q in enumerate(self.d['shots']) if not which or k + 1 in which]


def stills(folder, out, which=None):
    P = Place(folder); out = Path(out); out.mkdir(parents=True, exist_ok=True); r = {}; [r.update(P.draw([p], P.canvas, lambda q: [(q.get('still', .5), q.get('cycle', 10))])) for p in P.pick(which)]          # each alone: in one load the arrows of one shot fly through the others
    for k, q in P.pick(which): caption(r[k][0], q['line']).save(out / f'still-{k:02d}.png')
    print('stills:', out); return P


def film(folder, out, which=None, wide=1280, step=2, chunk=60, fade=.4, gap=1.):
    """25 pictures a second (step 2; 4: 12.5). Each shot comes out of black and goes back into it (`fade` seconds), `gap` seconds of black between. In pieces of `chunk` frames, so that nothing large lies in memory; a shot that is there already is not drawn again (OUT-parts/)."""
    P = Place(folder); out = Path(out); parts = out.with_name(out.stem + '-parts'); parts.mkdir(exist_ok=True); W = (wide, round(wide * P.canvas[1] / P.canvas[0] / 2) * 2); L = []
    for k, q in P.pick(which):
        n = round(q['secs'] * 50 / step); d = parts / f'{k:02d}'; d.mkdir(exist_ok=True); todo = [i for i in range(n) if not (d / f'{i:05d}.jpg').exists()]
        for a in range(0, len(todo), chunk):
            I = todo[a:a + chunk]; r = P.draw([(k, q)], W, lambda q: [(i / max(1, n - 1), i * step) for i in I])
            for i, im in zip(I, r[k]): caption(im, q['line']).save(d / f'{i:05d}.jpg', quality=95)
        m = round(fade * 50 / step); L += [(d / f'{i:05d}.jpg', min(1, (i + 1) / m, (n - i) / m)) for i in range(n)] + [(None, 0)] * round(gap * 50 / step); print('shot', k, n, 'frames', flush=True)
    H = max(Image.open(p).height for p, _ in L[::25] if p)
    def even(p, k): im = Image.open(p).convert('RGB') if p else Image.new('RGB', (W[0], 2)); im = im.point(lambda v: int(v * k)) if k < 1 else im; o = Image.new('RGB', (W[0], H)); o.paste(im, (0, 0)); return o
    import subprocess; from osrskit import config
    p = subprocess.Popen([str(config.maybe('ffmpeg') or __import__('imageio_ffmpeg').get_ffmpeg_exe()), '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W[0]}x{H}', '-r', f'{50 / step:g}', '-i', '-', '-c:v', 'libx264', '-crf', '21', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(out)], stdin=subprocess.PIPE)
    for f, k in L: p.stdin.write(even(f, k).tobytes())
    p.stdin.close(); p.wait(); print('film:', out)


def strips(folder, out, which=None, n=8, canvas=(480, 264)):
    """n moments of every shot, small, all in one load: the way to see what moves before the film is drawn (three minutes for eleven shots)."""
    P = Place(folder); r = P.draw(P.pick(which), canvas, lambda q: [(i / (n - 1), round(q['secs'] * 50 * i / (n - 1))) for i in range(n)]); rows = [r[k] for k, _ in P.pick(which)]
    if len(rows) == 1: rows = [rows[0][i:i + 4] for i in range(0, n, 4)]
    stage.grid(rows, out, [str(k) for k, _ in P.pick(which)] if len(rows) == len(P.pick(which)) else None); print('picture:', out)


def old(video, t, w):
    import cv2
    c = cv2.VideoCapture(str(video)); c.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, f = c.read(); f = cv2.cvtColor(f, cv2.COLOR_BGR2RGB); return Image.fromarray(f).resize((w, round(f.shape[0] * w / f.shape[1])), Image.LANCZOS)


def beside(folder, out, stills_in=None):
    """Two columns: the old film's frame, ours."""
    P = Place(folder); d = Path(stills_in or P.dir / 'stills'); rows = [[old(P.dir / P.d['film'], q['t'], P.canvas[0]), Image.open(d / f'still-{k:02d}.png')] for k, q in P.pick()]
    stage.grid(rows, out, [f'{k}\n{q["t"]} s' for k, q in P.pick()], ['the film', 'ours']); print('picture:', out)


if __name__ == '__main__':
    a = sys.argv[1:]; w = [int(v) for v in a[3].split(',')] if len(a) > 3 else None
    c = Path(a[0]).name if a else ''          # osrs.py makes a whole path of an argument that is also a folder here
    if c == 'stills': stills(a[1], a[2], w)
    elif c == 'film': film(a[1], a[2], w)
    elif c == 'strips': strips(a[1], a[2], w)
    elif c == 'beside': beside(a[1], a[2])
    else: print(__doc__)
