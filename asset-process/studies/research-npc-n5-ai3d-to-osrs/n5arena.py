"""n5arena.py: pack one cache with every N5 model and capture native Fortis Colosseum frames.  STATUS: UNTESTED.
All arena pixels come from the classic client renderer (arena_view.exe) at their native size and are never resampled.
Camera conventions are copied from the pure-Blender builds of each boss (Valkyrion stage 3 capture.py, Ignithrax
stage 3 v3 arena.py, Charybdon stage 3 v2 capture.py), so AI and pure-Blender are photographed identically.

usage: python -I -B n5arena.py pack            write manifest.json, pack cache-<hash>, cache.txt
       python -I -B n5arena.py capture [keys]  capture every view of every actor (or the given keys)"""
import sys, json, math, hashlib, subprocess, threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageChops
HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]; BLD = TF / 'builds'
R = TF / 'render' / HERE.name; R.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(BLD / 'research-w3a-npc-anatomy-sculpt')]
import w3lib as W          # noqa: E402
W.WORK = W.M.WORK = HERE / 'work'
FR = HERE / 'frames'; FR.mkdir(exist_ok=True)
OUT = HERE / 'out'

BOSS_OF = {'valkyrion': 'valk', 'ignithrax': 'ign', 'charybdon': 'cha'}
SIZE = {'valkyrion': 3, 'ignithrax': 4, 'charybdon': 5}
METHODS = ['M1', 'M2', 'M3Q', 'M3R', 'M4']


def manifest():
    ign = json.loads((BLD / 'w3-boss-ignithrax-stage3-v3/manifest.json').read_text())
    man = dict(models={'64106': ign['models']['64106']}, npcs={'17106': ign['npcs']['17106']},
               bases=ign['bases'], sequences=ign['sequences'])
    actors = {'Kragox': (17106, 5)}
    mid, nid = 64500, 17500
    def add(key, path, size):
        nonlocal mid, nid
        man['models'][str(mid)] = str(path)
        man['npcs'][str(nid)] = dict(name=key, models=[mid], size=size, scale=[128, 128], ambient=0, contrast=0,
                                     zbuffer=True, recolor=[])
        actors[key] = (nid, size); mid += 1; nid += 1
    add('ign-PB', BLD / 'w3-boss-ignithrax-stage3-v3/v3N.bin', 4)
    add('valk-PB', BLD / 'w3-boss-valkyrion-stage3/G.bin', 3)
    add('cha-PB', BLD / 'w3-boss-charybdon-stage3-v2/v2.bin', 5)
    for boss, short in BOSS_OF.items():
        for m in METHODS:
            p = OUT / f'{boss}-{m}.bin'
            if p.exists():
                add(f'{short}-{m}', p, SIZE[boss])
    return man, actors


def pack():
    man, actors = manifest()
    (HERE / 'manifest.json').write_text(json.dumps(man, indent=1))
    (HERE / 'actors.json').write_text(json.dumps(actors, indent=1))
    h = hashlib.sha256()
    for p in sorted(man['models'].values()):
        h.update(Path(p).read_bytes())
    h.update(json.dumps(man, sort_keys=True).encode())
    cache = HERE / ('cache-' + h.hexdigest()[:12])
    if not cache.exists():
        subprocess.run([W.PY, '-I', '-B', str(BLD / 'research-effects2/fxpack.py'), str(W.CACHE), str(cache),
                        str(HERE / 'manifest.json')], check=True)
    (HERE / 'cache.txt').write_text(str(cache))
    return cache


REAL = {'Vorkath': (8061, 7), 'Sol': (12821, 3), 'Yama': (14176, 5), 'Tekton': (7541, 4)}
guard = threading.Lock(); locks = {}


def actors():
    a = {k: tuple(v) for k, v in json.loads((HERE / 'actors.json').read_text()).items()}
    a.update(REAL); return a


def shot(lines):
    with guard:
        lock = locks.setdefault(tuple(lines), threading.Lock())
    with lock:
        cache = (HERE / 'cache.txt').read_text()
        digest = hashlib.sha256((cache + '\n' + '\n'.join(lines)).encode()).hexdigest()[:20]
        path = FR / (digest + '.png')
        if not path.exists():
            from tempfile import TemporaryDirectory
            with TemporaryDirectory(dir=FR) as temp:
                tmp = Path(temp); prefix = tmp / 'frame'; src = tmp / 'capture.scene'
                content = '\n'.join(['plane 0', *lines, 'render 2 ' + prefix.as_posix()]) + '\n'
                src.write_text(content)
                res = subprocess.run([str(W.ARENA_EXE), cache, str(src)], capture_output=True, text=True)
                if res.returncode:
                    raise RuntimeError(res.stdout + res.stderr)
                with Image.open(tmp / 'frame-0002.bmp') as im:
                    im.save(tmp / 'capture.png')
                (tmp / 'capture.png').replace(path)
                path.with_suffix('.scene').write_text(content)
        return Image.open(path).convert('RGB')


def scene(key, angle, w, h, focal, dist, pitch, up, dx=0, dy=0):
    npc, size = actors()[key]
    bx, by = 1822, 3106
    center = (bx + size / 2, by + size / 2)
    a = pitch * math.tau / 2048
    lines = [f'size {w} {h}', f'focal {focal}',
             f'camera {center[0]+dx:.5f} {center[1]+dy:.5f} 0 {dist*math.cos(a):.4f} {dist*math.sin(a):.4f} {up:.2f}', 'pin']
    image = shot(lines + [f'npc {npc} {bx} {by} {angle}']); empty = shot(lines)
    box = ImageChops.difference(image, empty).getbbox()
    if not box:
        raise RuntimeError(key + ' invisible')
    return image, box, empty


def fit(key, yaw, pitch, target, up, focal, canvas=950, dist=1650):
    for _ in range(6):
        im, box, empty = scene(key, yaw, canvas, canvas, focal, dist, pitch, up)
        span = max(box[2] - box[0], box[3] - box[1])
        if abs(span - target) <= 3 and min(box) > 0 and max(box) < canvas:
            break
        focal = max(150, round(focal * target / span))
    assert min(box) > 0 and max(box) < canvas, (key, box)
    x = max(0, min(canvas - 600, (box[0] + box[2] - 600) // 2)); y = max(0, min(canvas - 600, (box[1] + box[3] - 600) // 2))
    tile = im.crop((x, y, x + 600, y + 600))
    mask = np.any(np.asarray(ImageChops.difference(im, empty)) != 0, axis=2)
    keyed = np.asarray(im).copy(); keyed[~mask] = (35, 225, 92)
    return tile, Image.fromarray(keyed).crop((x, y, x + 600, y + 600)), dict(yaw=yaw, pitch=pitch, focal=focal, span=span, box=box)


# per-boss camera conventions (copied from the pure-Blender builds)
CONV = {
    'valkyrion': dict(views={'front': (120, 80, 550), 'rear': (1120, 80, 550), 'side': (512, 78, 500)},
                      up={'Yama': 260}, focal={'Yama': 1150},
                      head={'Sol': (120, 100, 493, 0.95, 0, 2500), 'Yama': (1730, 95, 493, 1.13, -.8, 2800)},
                      head_default=(45, 45, 363, 0, -.20, 3300), onex_yaw=48),
    'charybdon': dict(views={'front': (80, 88, 550), 'rear': (816, 88, 550), 'side': (1536, 78, 500)},
                      up={'Yama': 260, 'Kragox': 185, 'Tekton': 200}, focal={'Yama': 1150, 'Kragox': 1050, 'Tekton': 1500},
                      head={'Kragox': (0, 160, 181, 0, -1.35, 3400), 'Tekton': (90, 90, 530, 0, 0, 2550)},
                      head_default=(80, 85, 276, -.24, -.45, 3450), onex_yaw=80),
    'ignithrax': dict(views={'front': (1730, 145, 550), 'rear': (720, 180, 550), 'side': (512, 105, 550)},
                      up={'Vorkath': 140, 'Yama': 260, 'Kragox': 190}, focal={'Vorkath': 1231, 'Yama': 1157, 'Kragox': 1012},
                      head={'Vorkath': (1730, 95, 173, 2.43, -1.5, 3350), 'Yama': (1730, 95, 493, 1.13, -.8, 2800)},
                      head_default=(1730, 95, 260, .96, -.75, 2850), onex_yaw=None),
}
ROWS = {'valkyrion': ['valk-PB', 'Sol', 'Yama'] + [f'valk-{m}' for m in METHODS],
        'ignithrax': ['ign-PB', 'Vorkath', 'Yama'] + [f'ign-{m}' for m in METHODS],
        'charybdon': ['cha-PB', 'Tekton', 'Kragox', 'cha-M4']}


def capture(task):
    boss, key, view = task
    if key not in actors():
        return None
    c = CONV[boss]; dest = R / f'{boss}--{key}-{view}.png'
    if view == '1x':
        npc, size = actors()[key]
        if c['onex_yaw'] is None:                      # Ignithrax convention: 640x480 at focal 256, 280x300 crop
            im, box, _ = scene(key, 1730, 640, 480, 256, 1050, 150, 150)
            x = (box[0] + box[2] - 280) // 2; im.crop((x, 48, x + 280, 348)).save(dest)
        else:
            lines = ['size 600 600', 'focal 256', 'camera 1825.5 3107.5 0 909.09746 376.56050 65', 'pin',
                     f'npc {npc} 1823 3105 {c["onex_yaw"]}', 'player 1827 3107 0 0 -']
            shot(lines).save(dest)
        return (boss, key, view), 'native'
    if view == 'head':
        yaw, pitch, up, dx, dy, f = c['head'].get(key, c['head_default'])
        if key.startswith('ign-M'):
            # the height-matched TRELLIS dragon carries its head 420 u forward of the origin against the pure-Blender
            # build's 193 u: the pure-Blender aim offset scaled by 420/193 along the same bearing
            dx, dy = 0.96 * 420 / 193, -0.75 * 420 / 193
        if key.startswith('valk-M'):
            # the TRELLIS knight leans back (head centroid z +49 u, height 377; G: -27 u, 397)
            dy, up = 0.1, 400          # tried (0.38,344) (0.2,380) (0.25,420): this one frames the helm
        im, box, _ = scene(key, yaw, 600, 600, f, 1500, pitch, up, dx, dy); im.save(dest)
        return (boss, key, view), [yaw, pitch, up, dx, dy, f]
    yaw, pitch, target = c['views'][view]
    tile, keyed, cam = fit(key, yaw, pitch, target, c['up'].get(key, 210 if boss != 'ignithrax' else 300),
                           c['focal'].get(key, 1700 if boss != 'ignithrax' else 1250))
    tile.save(dest); keyed.save(FR / f'{boss}--{key}-{view}-key.png')
    return (boss, key, view), cam


def capture_all(only=None):
    tasks = [(b, k, v) for b, keys in ROWS.items() for k in keys for v in ('front', 'rear', 'side', 'head', '1x')
             if only is None or k in only]
    with ThreadPoolExecutor(max_workers=6) as ex:
        res = [r for r in ex.map(capture, tasks) if r]
    cams = {f'{b}--{k}-{v}': cam for (b, k, v), cam in res}
    old = json.loads((HERE / 'cameras.json').read_text()) if (HERE / 'cameras.json').exists() else {}
    old.update(cams); (HERE / 'cameras.json').write_text(json.dumps(old, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'pack':
        print(pack())
    else:
        capture_all(sys.argv[2:] or None)
