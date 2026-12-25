"""Pictures by the real game client. Every call runs in its own folder, so several can run at once (keep it to 3).

The renderer is tools/client-build/rust-client/examples/stage.rs (its scene grammar is at the top of that file). Play scale is what a player sees: 512x334 at focal 256. `zoom` enlarges the same view."""
import json, math, os, shutil, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from . import config

VIEWS = {'front34': (256, 150), 'side': (512, 150), 'rear34': (1280, 150), 'front': (0, 150), 'rear': (1024, 150), 'top': (256, 400),
         'front34b': (1792, 150), 'rear34b': (768, 150), 'sideb': (1536, 150), 'play': (128, 256)}
SPOTS = {'arena': (1825, 3107, 0), 'grass': (3560, 3288, 0), 'dark': (3617, 3183, 0), 'dungeon': (2893, 9800, 0), 'snow': (2746, 3846, 0), 'sand': (3206, 2906, 0)}          # open ground: nothing stands within 11 tiles
PILLARS = [(52490, 1825 + a, 3107 + b) for a in (6, -9) for b in (6, -9)]          # of the arena: they stood behind every large creature on the sheets, and judges took them for a part of ours. Taken away before the first picture; their soft shadows stay
LIMIT = int(os.environ.get('OSRSKIT_LIMIT', 3))          # renders side by side
SLOTS, SPARE = int(os.environ.get('OSRSKIT_SLOTS', 3)), float(os.environ.get('OSRSKIT_FREE_GB', 6.5))          # on this whole machine, every agent together: pictures drawn at once, and the memory left to others

# What a scene may say, for films (examples/stage.rs of the renderer). ACTOR: n1, n2 .. npcs, p1, p2 .. players, in the order they were added. X Y: world tiles. CYCLE: 50 to a second, 30 to a game tick.
LINES = """
npc ID X Y ANGLE [seq=SEQ@CYCLE ..]             his south-west tile. ANGLE: 2048 to a circle, 0 looks south, 512 west, 1024 north, 1536 east
player X Y GENDER ANGLE ITEM,ITEM|- [stand=SEQ] [walk=SEQ] [seq=SEQ@CYCLE ..]
walk ACTOR X Y CYCLE [SPEED]                    at CYCLE the step to a NEIGHBOUR tile begins, one line a tile; SPEED 1 walk, 2 run
face ACTOR ANGLE CYCLE
spot ID X Y HEIGHT CYCLE                        a graphic on the ground, in the MIDDLE of one tile: under a boss of even size it lies half a tile off his middle
aspot ACTOR ID HEIGHT CYCLE [SLOT]              a graphic on somebody, in his true middle. ONE a SLOT: a second one in the same slot takes the first away, even one that has not begun
proj ID FROM TO H0 H1 START END SLOPE OFFSET    FROM, TO: X,Y or an ACTOR; heights in units; OFFSET: units from FROM's middle where it begins
loc ID X Y SHAPE ROT CYCLE [END|-] [sync]       an object put there; sync: from its first frame
locanim X Y SHAPE ROT SEQ CYCLE                 the object there plays SEQ
"""


def free_gb():
    """What Windows can still give out: the smaller of commit and physical memory. Elsewhere: plenty."""
    if os.name != 'nt': return 99.
    import ctypes
    class M(ctypes.Structure): _fields_ = [('n', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in ('phys', 'free_phys', 'page', 'free_page', 'virt', 'free_virt', 'ext')]
    m = M(); m.n = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return min(m.free_phys, m.free_page) / 2 ** 30


class polite:
    """with polite(): wait for one of SLOTS places on this machine and for SPARE GB, so that other work here is not starved. Gives up waiting for memory after ten minutes and goes on, and says so."""
    def __enter__(self):
        self.f = None
        if os.name != 'nt': return self
        import msvcrt, time
        t0, told = time.time(), False
        while True:
            for i in range(SLOTS):
                f = open(Path(tempfile.gettempdir()) / f'osrskit-slot{i}.lock', 'a+b')
                try: f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1); self.f = f; break
                except OSError: f.close()
            late = time.time() - t0 > 600
            if self.f and (free_gb() >= SPARE or late):
                if free_gb() < SPARE: print(f'little memory ({free_gb():.1f} GB free) for ten minutes: drawing all the same')
                return self
            if self.f: self.__exit__()
            if not told and time.time() - t0 > 20: told = True; print(f'waiting for a place to draw ({free_gb():.1f} GB free)', flush=True)
            time.sleep(1)

    def __exit__(self, *a):
        import msvcrt
        if self.f: self.f.seek(0); msvcrt.locking(self.f.fileno(), msvcrt.LK_UNLCK, 1); self.f.close(); self.f = None


class Scene:
    """One loaded place, any number of actors, any number of cameras; loading costs about 4 s, each picture about 0.3 s.

        s = Scene(cache)
        a = s.npc(16500, size=2, seq=5225); b = s.npc(2909, size=2, seq=5225)      # same spot: show one at a time
        s.shoot('ours', 'side', [0, 10], size=2, only=[a]); s.shoot('real', 'side', [0, 10], size=2, only=[b])
        pics = s.run()          # {'ours': {0: image, 10: image}, 'real': {...}}"""

    def __init__(self, cache=None, spot='arena'):
        self.cache, self.at = cache or config.path('cache239'), SPOTS.get(spot) if isinstance(spot, str) else spot
        if self.at is None: raise SystemExit(f'no ground called {spot!r}: ' + ', '.join(SPOTS))
        self.lines, self.shots, self.n = [], [], {'n': 0, 'p': 0}

    def _tile(self, size, off):
        w, d = (size, size) if isinstance(size, int) else size
        return self.at[0] - w // 2 + off[0], self.at[1] - d // 2 + off[1]

    def npc(self, nid, size=1, seq=None, off=(0, 0), angle=0):
        """seq: a sequence id, or [(sequence, start cycle), ...]. angle: 0 faces the front camera (2048 to a circle)."""
        x, y = self._tile(size, off); plays = [(seq, 0)] if isinstance(seq, int) else (seq or [])
        self.lines.append(f'npc {nid} {x} {y} {angle}' + ''.join(f' seq={q}@{c}' for q, c in plays if q is not None and q >= 0))
        self.n['n'] += 1; return f"n{self.n['n']}"

    def player(self, items='1127,1079,1333', off=(2, -2), angle=1024, gender=0, seq=None, stand=808, walk=819):
        plays = [(seq, 0)] if isinstance(seq, int) else (seq or [])
        self.lines.append(f'player {self.at[0] + off[0]} {self.at[1] + off[1]} {gender} {angle} {items or "-"} stand={stand} walk={walk}' + ''.join(f' seq={q}@{c}' for q, c in plays))
        self.n['p'] += 1; return f"p{self.n['p']}"

    def walk(self, who, path, start=0, every=30, size=1, off=(0, 0), speed=1):
        """path: tile steps [(dx, dy), ...] from the start tile, one per `every` cycles (30 = one game tick). The client's own
        movement, turning and walk sequences carry it: use this to see foot slip and turns, never a sliding still."""
        x, y = self._tile(size, off)
        for i, (dx, dy) in enumerate(path):
            x, y = x + dx, y + dy; self.lines.append(f'walk {who} {x} {y} {start + i * every} {speed}')

    def thing(self, lid, size=(1, 1), rot=0, shape=10, start=0, off=(0, 0), end=None, sync=False):
        """sync: an animated object starts at its first frame, not at the client's random one."""
        x, y = self._tile(size if rot % 2 == 0 else size[::-1], off); self.lines.append(f'loc {lid} {x} {y} {shape} {rot} {start}' + (f' {end}' if end is not None else '') + (' sync' if sync else ''))

    def add(self, line): self.lines.append(line)

    def shoot(self, name, view='front34', ticks=(0,), size=1, zoom=1, only=None, follow=None, up=None, dist=None, canvas=(512, 334), near=None, at=None):
        """at: a point (x, up, back) of an actor on the middle tile to look at, in model units; default the middle of the footprint."""
        yaw, pitch = VIEWS[view] if isinstance(view, str) else view
        w, d = (size, size) if isinstance(size, int) else size
        x, y = self._tile(size, (0, 0)); a = pitch * math.tau / 2048; r = dist or 600 + 3 * pitch
        if up is None: up = 80 if max(w, d) == 1 else 175 if max(w, d) <= 3 else 350
        if pitch > 300: up = min(up, 60)
        cx, cy = x + w / 2, y + d / 2
        if at is not None: cx, cy, up = cx + at[0] / 128, cy + at[2] / 128, at[1]
        o = [f'cam={cx},{cy},{8 * yaw},{r * math.cos(a):.4f},{r * math.sin(a):.4f},{up}', f'focal={256 * zoom:g}', f'size={round(canvas[0] * zoom)},{round(canvas[1] * zoom)}']
        if only is not None: o.append('only=' + (','.join(only) or 'none'))
        if follow: o.append(f'follow={follow}')
        if near: o.append(f'near={near}')
        self.shots.append((name, sorted(set(int(t) for t in ticks)), o))

    def run(self):
        w = self.at
        head = [f'plane {w[2]}', 'size 512 334', 'focal 256', f'camera {w[0] + .5} {w[1] + .5} 0 1000 400 80', 'pin']
        if tuple(w[:2]) == SPOTS['arena'][:2]: head += [f'loc {i} {x} {y} 10 0 99999999 0' for i, x, y in PILLARS]
        tail = [f"render {','.join(map(str, t))} s{i} {' '.join(o)}" for i, (_, t, o) in enumerate(self.shots)]
        assert tail, 'nothing to shoot'
        tmp = Path(tempfile.mkdtemp(prefix='shot_', dir=config.path('scratch')))
        try:
            (tmp / 'scene.txt').write_text('\n'.join(head + self.lines + tail) + '\n', encoding='utf8')
            with polite(): p = subprocess.run([str(config.path('client')), str(self.cache), 'scene.txt'], cwd=tmp, capture_output=True, timeout=900, creationflags=0x4000 if os.name == 'nt' else 0)          # below normal: whoever else works here goes first
            self.log = (p.stdout + p.stderr).decode(errors='replace')
            if p.returncode or 'pending:' in self.log.lower():
                raise RuntimeError('the client refused the scene: ' + self.log[-900:] + '\n' + '\n'.join(self.lines + tail))
            return {name: {k: Image.open(tmp / f's{i}-{k:04d}.bmp').convert('RGB') for k in t} for i, (name, t, _) in enumerate(self.shots)}
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


def many(scenes, limit=LIMIT):
    """Run several scenes side by side; results in order."""
    with ThreadPoolExecutor(limit) as ex:
        return list(ex.map(lambda s: s.run(), scenes))


# ---------------------------------------------------------------- sheets
def subject_box(im, blank):
    d = np.abs(np.asarray(im).astype(int) - np.asarray(blank)).max(2) > 4
    y, x = np.where(d)
    return (int(x.min()), int(y.min()), int(x.max()) + 1, int(y.max()) + 1) if len(x) else None


def mask(im, blank):
    return np.abs(np.asarray(im).astype(int) - np.asarray(blank)).max(2) > 4


def union(boxes, pad, size):
    b = [b for b in boxes if b]
    if not b: raise RuntimeError('nothing is drawn: wrong id, hidden behind the camera, or an empty pose')
    return (max(0, min(x[0] for x in b) - pad), max(0, min(x[1] for x in b) - pad), min(size[0], max(x[2] for x in b) + pad), min(size[1], max(x[3] for x in b) + pad))


def grid(rows, out, labels=None, heads=None, gap=6, scale=1, bg=(24, 25, 29)):
    """rows: list of lists of images (None = empty). Labels at the left of each row, heads over the columns."""
    n = max(len(r) for r in rows)
    cw = [max([r[i].width * scale for r in rows if i < len(r) and r[i]] or [1]) for i in range(n)]
    rh = [max([im.height * scale for im in r if im] or [1]) for r in rows]
    lw = 0 if not labels else 8 + max(6 * max(len(s) for s in t.split('\n')) for t in labels)
    top = 16 if heads else 0
    o = Image.new('RGB', (lw + sum(cw) + gap * n, top + sum(rh) + gap * len(rows)), bg); d = ImageDraw.Draw(o)
    y = top
    for k, r in enumerate(rows):
        x = lw
        if labels: d.multiline_text((4, y + 4), labels[k], fill=(235, 235, 180))
        for i, im in enumerate(r):
            if heads and k == 0 and i < len(heads): d.text((x + 2, 2), str(heads[i]), fill=(180, 200, 235))
            if im: o.paste(im if scale == 1 else im.resize((im.width * scale, im.height * scale), 0), (x, y))
            x += cw[i] + gap
        y += rh[k] + gap
    o.save(out); return out


def film(frames, out, step=2, size=None):
    """frames: images one per `step` client cycles (20 ms each). .webp (lossless, plays in a page) or .mp4."""
    out = Path(out)
    if out.suffix == '.webp':
        frames[0].save(out, save_all=True, append_images=frames[1:], duration=20 * step, loop=0, quality=92, method=4)
        return out
    w, h = (v - v % 2 for v in frames[0].size)
    p = subprocess.Popen([str(config.maybe('ffmpeg') or __import__('imageio_ffmpeg').get_ffmpeg_exe()), '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', f'{50 / step:g}', '-i', '-',
                          '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(out)], stdin=subprocess.PIPE)
    for f in frames: p.stdin.write(f.crop((0, 0, w, h)).tobytes())
    p.stdin.close()
    if p.wait(): raise RuntimeError('ffmpeg failed')
    return out
