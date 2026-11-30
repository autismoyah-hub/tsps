"""q1lib.py: Track Q1 (A-035) shared library: the 20-subject calibration panel, one packed cache, native Fortis captures.

UNTESTED research code. The owner's judgment of the render is the only acceptance; nothing here accepts an asset.

Subjects
  6 real Jagex bosses from the rev-239 cache: 4 anchors (Vorkath, Yama, Tekton, Sol Heredit) + 2 blind ringers (Branda,
  Araxxor). 14 of our bosses with an owner verdict (docs/verdicts/COUNT.md, sitting files), each loaded from the exact
  shipped .bin the owner judged, with its own scale / ambient / contrast and its OWN stand sequence (so the pose on the
  card is the pose the owner saw in Fortis, not the bind pose):
    - 12 packed here into one cache (fxpack.py, read only) from their build folders' submission files;
    - Kaelith v3 and v5 (weighted rigs, scale 212) drawn from their own proof caches (read only), as w3lib.CLIENT does.
Cameras (all native arena_view pixels, nothing resampled; the conventions of research-npc-n5v2-ai3d-bosses/n5v2arena.py):
  hero   front 3/4 (NPC angle HERO_ANGLE, pitch 128), lens fitted so the drawn box's larger side is 550 px, 600x600 window
  head   the same camera at 2.0x the hero lens on a 1900 canvas, a 600x600 window around the hand-picked head/chest point
  1x     the played view: 600x600, focal 256, the n5v2 Charybdon 1x camera, the player standing beside for scale
"""
import sys, json, math, hashlib, subprocess, threading
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]; BLD = TF / 'builds'
R = TF / 'render' / HERE.name; R.mkdir(parents=True, exist_ok=True)
FR = HERE / 'frames'; FR.mkdir(exist_ok=True)
DATA = HERE / 'data'; DATA.mkdir(exist_ok=True)
WORK = HERE / 'work'; WORK.mkdir(exist_ok=True)
sys.dont_write_bytecode = True
sys.path[:0] = [str(BLD / 'research-w3a-npc-anatomy-sculpt')]
import w3lib as W          # noqa: E402  read only; every write redirected into this folder below
W.WORK = W.M.WORK = WORK
W.DATA = W.M.DATA = DATA
PY = W.PY

TIER = {'Real': 3, 'Strong': 3, 'Close': 2, 'Usable': 1, 'Clearly below': 0, 'Rework': -1}

# key: label, group, verdict, source.  'sub' = a submission file packed here; 'cache' = (cache dir, npc id) read only
REAL = {
    'vorkath': dict(label='Vorkath', npc=8061, role='anchor'),
    'yama':    dict(label='Yama', npc=14176, role='anchor'),
    'tekton':  dict(label='Tekton', npc=7541, role='anchor'),
    'sol':     dict(label='Sol Heredit', npc=12821, role='anchor'),
    'branda':  dict(label='Branda (real)', npc=12596, role='ringer'),
    'araxxor': dict(label='Araxxor', npc=13668, role='ringer'),
}
OURS = {
    'kragox':    dict(label='Kragox', verdict='Strong', sitting='2026-11-30-h', sub=BLD / 'boss-kragox/submission.json'),
    'branda_rb': dict(label='Branda rebuild', verdict='Strong', sitting='2026-11-30-e (blind: "Can\'t tell")',
                      sub=BLD / 'titan-rebuild-12596-b/submission.json'),
    'wg3':       dict(label='Warden-General III', verdict='Strong', sitting='2026-11-30-a',
                      sub=BLD / 'boss-warden-general-3/boss-warden-general-3.json'),
    'kaelith2':  dict(label='Kaelith v2', verdict='Close', sitting='2026-11-30-h', sub=BLD / 'boss-eclipse-archon-b-v2/submission.json'),
    'wg4':       dict(label='Warden-General IV', verdict='Close', sitting='2026-11-30-e',
                      sub=BLD / 'boss-warden-general-4/boss-warden-general-4.json'),
    'ign_ai':    dict(label='Ignithrax AI-N5v2', verdict='Usable', sitting='2026-11-30-m', sub=BLD / 'w3-boss-ignithrax-ai-stage4/submission.json'),
    'cha_ai':    dict(label='Charybdon AI-N5v2', verdict='Usable', sitting='2026-11-30-m', sub=BLD / 'w3-boss-charybdon-ai-stage4/submission.json'),
    'vaelgor2':  dict(label='Vaelgor v2', verdict='Usable', sitting='2026-11-30-j', sub=BLD / 'val-v6-vaelgor-v2/submission-final.json'),
    'kaelith3':  dict(label='Kaelith v3', verdict='Usable', sitting='2026-11-30-i',
                      cache=(BLD / 'boss-eclipse-archon-v3/work/fig/cache-final', 16450),
                      bin=BLD / 'boss-eclipse-archon-v3/work/fig/export/part-0.bin', scale=[212, 212], size=3, ambient=0, contrast=0),
    'valk_n7':   dict(label='Valkyrion AI-N7', verdict='Clearly below', sitting='2026-11-30-m', sub=BLD / 'w3-boss-valkyrion-ai-n7/submission.json',
                      note='owner: "[quoted words withheld]"'),
    'valk_n9':   dict(label='Valkyrion N9', verdict='Clearly below', sitting='2026-11-30-m', sub=BLD / 'w3-boss-valkyrion-n9-hybrid/submission.json',
                      note='NOT graded by the owner: lost the m5 A/B to N7 (graded Clearly below); tier inferred as <= N7'),
    'vaelgor3':  dict(label='Vaelgor v3', verdict='Clearly below', sitting='2026-11-30-k', sub=BLD / 'w1-proof-vaelgor-v3/submission-final.json'),
    'kaelith5':  dict(label='Kaelith v5', verdict='Clearly below', sitting='2026-11-30-k',
                      cache=(BLD / 'w1-proof-kaelith-v5/work/fig/cache-kaelith', 16650),
                      bin=BLD / 'w1-proof-kaelith-v5/work/fig/export/part-0.bin', scale=[212, 212], size=3, ambient=0, contrast=0),
    'watcher1':  dict(label='Stone Watcher v1', verdict='Rework', sitting='2026-11-28-b', sub=BLD / 'creature-stone-watcher/creature-stone-watcher.json'),
}
ANCHORS = [k for k, v in REAL.items() if v['role'] == 'anchor']
LADDER = ['Real', 'Strong', 'Close', 'Usable', 'Clearly below', 'Rework']


def subjects():
    out = {}
    for k, v in REAL.items():
        out[k] = dict(key=k, label=v['label'], group='real', verdict='Real', tier=3, role=v['role'], npc=v['npc'])
    for k, v in OURS.items():
        out[k] = dict(key=k, label=v['label'], group='ours', verdict=v['verdict'], tier=TIER[v['verdict']], role='ours',
                      sitting=v['sitting'], note=v.get('note', ''))
    return out


SUBJ = subjects()


def sub_json(key):
    o = OURS[key]
    if 'sub' in o:
        j = json.loads(Path(o['sub']).read_text(encoding='utf-8'))
        rel = lambda p: Path(p) if Path(p).is_absolute() else (Path(o['sub']).parent / p)
        j['_models'] = [str(rel(m).resolve()) for m in j['models']]
        j['_rel'] = rel
        return j
    return dict(name=o['label'], _models=[str(o['bin'])], scale=o['scale'], size=o['size'], ambient=o['ambient'],
                contrast=o['contrast'])


def mesh_def(key):
    """a def JSON (absolute model paths) for cleanlib.load / cmesh: the shipped model(s) with their scale and light."""
    s = SUBJ[key]
    if s['group'] == 'real':
        return f"npc:{s['npc']}"
    j = sub_json(key)
    d = dict(name=key, models=j['_models'], scale=j.get('scale', [128, 128]), size=int(j.get('size', 1)),
             ambient=int(j.get('ambient', 0)), contrast=int(j.get('contrast', 0)), zbuffer=True)
    if j.get('recolor'): d['recolor'] = j['recolor']
    p = HERE / 'defs' / f'{key}.json'; p.parent.mkdir(exist_ok=True)
    txt = json.dumps(d, indent=1)
    if not p.exists() or p.read_text() != txt: p.write_text(txt)
    return 'def:' + str(p)


# ------------------------------------------------------------------------------------------------ packing
def manifest():
    man = dict(models={}, npcs={}, bases={}, sequences={})
    ids = {}
    mid, nid = 66100, 19100
    for key, o in OURS.items():
        if 'sub' not in o: continue
        j = sub_json(key); rel = j['_rel']
        ms = []
        for m in j['_models']:
            man['models'][str(mid)] = m; ms.append(mid); mid += 1
        d = dict(name=key, models=ms, size=int(j.get('size', 1)), scale=j.get('scale', [128, 128]),
                 ambient=int(j.get('ambient', 0)), contrast=int(j.get('contrast', 0)), zbuffer=bool(j.get('zbuffer', True)),
                 recolor=j.get('recolor', []))
        st = j.get('stand')
        if st is not None:
            d['stand'] = int(st)
            if str(st) in j.get('sequences', {}):
                man['sequences'][str(st)] = str(rel(j['sequences'][str(st)]))
                for b, p in j.get('bases', {}).items():
                    man['bases'][b] = str(rel(p))
        man['npcs'][str(nid)] = d
        ids[key] = nid; nid += 1
    return man, ids


def pack():
    man, ids = manifest()
    (HERE / 'manifest.json').write_text(json.dumps(man, indent=1))
    h = hashlib.sha256()
    for p in sorted(man['models'].values()) + sorted(man['bases'].values()):
        h.update(Path(p).read_bytes())
    h.update(json.dumps(man, sort_keys=True).encode())
    cache = WORK / ('cache-' + h.hexdigest()[:12])
    if not cache.exists():
        r = subprocess.run([PY, '-I', '-B', str(BLD / 'research-effects2/fxpack.py'), str(W.CACHE), str(cache),
                            str(HERE / 'manifest.json')], capture_output=True, text=True)
        (WORK / 'pack.log').write_text(r.stdout + r.stderr)
        if r.returncode: raise SystemExit('fxpack failed:\n' + r.stdout[-2000:] + r.stderr[-2000:])
    act = {}
    for key in SUBJ:
        s = SUBJ[key]
        if s['group'] == 'real':
            act[key] = dict(cache=str(W.CACHE), npc=s['npc'], size=int(W.npcdef(s['npc']).get('size', 1)))
        elif 'cache' in OURS[key]:
            c, n = OURS[key]['cache']
            act[key] = dict(cache=str(c), npc=n, size=OURS[key]['size'])
        else:
            act[key] = dict(cache=str(cache), npc=ids[key], size=int(man['npcs'][str(ids[key])]['size']))
    (DATA / 'actors.json').write_text(json.dumps(act, indent=1))
    return cache


def actors():
    return json.loads((DATA / 'actors.json').read_text())


# ------------------------------------------------------------------------------------------------ capture
guard = threading.Lock(); locks = {}


def shot(cache, lines):
    """one native arena_view frame (cycle 2), cached by (cache, script) under frames/"""
    with guard:
        lock = locks.setdefault((cache, tuple(lines)), threading.Lock())
    with lock:
        digest = hashlib.sha256((str(cache) + '\n' + '\n'.join(lines)).encode()).hexdigest()[:20]
        path = FR / (digest + '.png')
        if not path.exists():
            from tempfile import TemporaryDirectory
            with TemporaryDirectory(dir=FR) as temp:
                tmp = Path(temp); prefix = tmp / 'frame'; src = tmp / 'capture.scene'
                content = '\n'.join(['plane 0', *lines, 'render 2 ' + prefix.as_posix()]) + '\n'
                src.write_text(content)
                res = subprocess.run([str(W.ARENA_EXE), str(cache), str(src)], capture_output=True, text=True)
                if res.returncode:
                    raise RuntimeError(res.stdout[-2000:] + res.stderr[-2000:])
                with Image.open(tmp / 'frame-0002.bmp') as im:
                    im.save(tmp / 'capture.png')
                (tmp / 'capture.png').replace(path)
                path.with_suffix('.scene').write_text(str(cache) + '\n' + content)
        return Image.open(path).convert('RGB')


BX, BY = 1822, 3106          # boss south-west tile in Fortis (n5v2 convention)
HERO_ANGLE, HERO_PITCH, DIST = 1800, 128, 1650


def scene(key, angle, w, h, focal, pitch, up, dx=0.0, dy=0.0, dist=DIST):
    a = actors()[key]; size = a['size']
    center = (BX + size / 2, BY + size / 2)
    t = pitch * math.tau / 2048
    lines = [f'size {w} {h}', f'focal {focal}',
             f'camera {center[0]+dx:.5f} {center[1]+dy:.5f} 0 {dist*math.cos(t):.4f} {dist*math.sin(t):.4f} {up:.2f}', 'pin']
    image = shot(a['cache'], lines + [f"npc {a['npc']} {BX} {BY} {angle}"]); empty = shot(a['cache'], lines)
    diff = np.any(np.asarray(ImageChops.difference(image, empty)) != 0, axis=2)
    ys, xs = np.nonzero(diff)
    if not len(xs): raise RuntimeError(key + ' invisible')
    box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    return image, box, empty, diff


def fit_hero(key, target=550, canvas=950, tile=600, angle=HERO_ANGLE, pitch=HERO_PITCH):
    """lens fitted so the drawn box's larger side is `target` px; the target height (up) centred on the drawn box"""
    p = DATA / 'hero-cams.json'
    cams = json.loads(p.read_text()) if p.exists() else {}
    ck = f'{key}|{target}|{canvas}|{angle}|{pitch}'
    if ck in cams:
        c = cams[ck]; im, box, empty, diff = scene(key, angle, canvas, canvas, c['focal'], pitch, c['up'])
    else:
        focal, up = 1200, 200
        for _ in range(10):
            im, box, empty, diff = scene(key, angle, canvas, canvas, focal, pitch, up)
            span = max(box[2] - box[0], box[3] - box[1])
            cy = (box[1] + box[3]) / 2
            inside = min(box) > 0 and box[2] < canvas and box[3] < canvas
            if abs(span - target) <= 3 and inside and abs(cy - canvas / 2) < 40: break
            if inside or span > target:
                focal = max(100, round(focal * target / span))
            else:
                focal = max(100, round(focal * 0.8))
            up = up - (cy - canvas / 2) * DIST / focal * 0.9 * (1 if inside else 0.5)
        cams[ck] = dict(focal=focal, up=round(up, 2), box=box)
        p.write_text(json.dumps(cams, indent=1))
    c = cams[ck]
    x = max(0, min(canvas - tile, (box[0] + box[2] - tile) // 2)); y = max(0, min(canvas - tile, (box[1] + box[3] - tile) // 2))
    crop = (x, y, x + tile, y + tile)
    return im.crop(crop), Image.fromarray(diff[y:y + tile, x:x + tile]), dict(c, crop=crop)


def head_shot(key, point, mag=2.0, canvas=1900, tile=600, angle=HERO_ANGLE, pitch=HERO_PITCH):
    """the hero camera with `mag` x the hero lens on a bigger canvas: point = (u, v) in the 600-px hero TILE; the 600x600
    window is centred on that point's image at the higher lens (a window of a native render, never a resample)."""
    hero, _, cam = fit_hero(key)
    focal = round(cam['focal'] * mag)
    im, box, empty, diff = scene(key, angle, canvas, canvas, focal, pitch, cam['up'])
    # hero canvas 950 centre (475, 475) maps to canvas centre; a hero pixel offset scales by mag
    u = cam['crop'][0] + point[0]; v = cam['crop'][1] + point[1]
    cx = canvas / 2 + (u - 950 / 2) * mag; cy = canvas / 2 + (v - 950 / 2) * mag
    x = int(max(0, min(canvas - tile, round(cx - tile / 2)))); y = int(max(0, min(canvas - tile, round(cy - tile / 2))))
    return im.crop((x, y, x + tile, y + tile)), Image.fromarray(diff[y:y + tile, x:x + tile]), dict(focal=focal, up=cam['up'], window=(x, y))


def onex(key, angle=HERO_ANGLE):
    """the played 1x view (n5v2 Charybdon convention): 600x600, focal 256, player 2 tiles east of the boss footprint"""
    a = actors()[key]; s = a['size']
    bx, by = 1823 + (5 - s) // 2, 3105 + (5 - s) // 2
    lines = ['size 600 600', 'focal 256', 'camera 1825.5 3107.5 0 909.09746 376.56050 65', 'pin',
             f"npc {a['npc']} {bx} {by} {angle}", f'player {bx + s + 1} {by + s // 2} 0 0 -']
    return shot(a['cache'], lines)


def anchor_hero(key, target=410, canvas=760, tile=450):
    return fit_hero(key, target=target, canvas=canvas, tile=tile)


def font(n, bold=False):
    return W.font(n, bold)
