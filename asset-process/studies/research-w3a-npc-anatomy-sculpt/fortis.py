"""fortis.py: Sub-Study 4 in the Fortis Colosseum - the pilot beside real Vorkath / Sol Heredit / our Kragox (scene A)
and beside our Vaelgor v3 / Kaelith v5 (scene B), drawn by the client's own map loader, actor path and software painter
(arena_view.exe, classic mode, revision-239 cache + this track's private packed cache work/cache-fortis).
Each scene: played 1x (focal 256) and native 3x (the SAME camera, 3x canvas and 3x focal: three times the samples, no
resampling).  Each boss is also drawn alone on the same pinned scene to find its pixel box (crops are native).
writes work/arena/<scene>-{1x,3x}.png, <scene>-<who>-{1x,3x}-box.json, data/fortis.json      UNTESTED."""
import json, math, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import w3lib as W
CACHE = HERE / 'work/cache-fortis'
A = HERE / 'work/arena'; A.mkdir(parents=True, exist_ok=True)
ids = json.loads((HERE / 'data/npc-ids.json').read_text())['fortis']
P = ids['pilot']['npc']; KG = ids['kragox']['npc']; VG = ids['vaelgor3']['npc']; KL = ids['kaelith5_static']['npc']
ANG = 1850
SCENES = {
    'A': dict(centre=(1825.5, 3107.5), actors=[('vorkath', f'npc 8061 1812 3104 {ANG} seq=7948@0'),
                                               ('pilot', f'npc {P} 1821 3106 {ANG}'),
                                               ('sol', f'npc 12821 1827 3105 {ANG} seq=10874@0'),
                                               ('kragox', f'npc {KG} 1834 3105 {ANG} seq=28270@0')], player='player 1826 3101 0 1024 -'),
    'B': dict(centre=(1823.5, 3107.5), actors=[('vaelgor3', f'npc {VG} 1815 3105 {ANG} seq=28680@0'),
                                               ('pilot', f'npc {P} 1822 3106 {ANG}'),
                                               ('kaelith5', f'npc {KL} 1829 3106 {ANG}')], player='player 1824 3101 0 1024 -'),
}
PITCH, UP = 150, 150
DIST = 600 + 3 * PITCH


def cam(centre, k):
    a = PITCH * math.tau / 2048
    return ['plane 0', f'size {1500 * k} {520 * k}', f'focal {256 * k}',
            f'camera {centre[0]:.4f} {centre[1]:.4f} 0 {DIST * math.cos(a):.6f} {DIST * math.sin(a):.6f} {UP}', 'pin']


def run(tag, lines):
    st = A / f'{tag}.txt'
    st.write_text('\n'.join(lines + [f'render 2 {(A / tag).as_posix()}']) + '\n')
    r = subprocess.run([str(W.ARENA_EXE), str(CACHE), str(st)], capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
    b = A / f'{tag}-0002.bmp'
    with Image.open(b) as im: rgb = im.convert('RGB')
    b.unlink(); return rgb


out = {}
for sc, s in SCENES.items():
    for k in (1, 3):
        base = cam(s['centre'], k)
        full = run(f'{sc}-{k}x', base + [a for _, a in s['actors']] + [s['player']]); full.save(A / f'{sc}-{k}x.png')
        empty = run(f'{sc}-{k}x-empty', base)
        boxes = {}
        for who, line in s['actors']:
            solo = run(f'{sc}-{k}x-{who}', base + [line])
            d = (np.abs(np.asarray(solo, int) - np.asarray(empty, int)).sum(2) > 0)
            ys, xs = np.nonzero(d)
            boxes[who] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if len(xs) else None
        out[f'{sc}-{k}x'] = dict(boxes=boxes, camera=base, actors=[a for _, a in s['actors']], player=s['player'])
        print(sc, k, boxes)
W.jdump(HERE / 'data/fortis.json', out)
