"""p1_render.py -- native classic-client renders (rev-239 arena_view, Fortis Colosseum) for every P1 candidate,
the N7/N9 baselines and real bosses.  Same camera recipe as w3-boss-valkyrion-ai-n7/boards.py (no upscaling).
Writes PNG tiles to render/research-p1-crisp-ai3d-paint/tiles/<entry>/<view>.png and a tiles.json index."""
import sys, json
from pathlib import Path
from PIL import Image, ImageChops
HERE = Path(__file__).resolve().parent; B = HERE.parent
sys.path[:0] = [str(B / x) for x in ('research-jagex-craft', 'research-boss-motion-v2', 'research-animation', 'research-clean')]
import inscene_boss as I
import inscene_compare as C

R = B.parent / 'render' / 'research-p1-crisp-ai3d-paint'; T = R / 'tiles'; T.mkdir(parents=True, exist_ok=True)
I.CACHES = HERE / 'cache'; I.free_ids = lambda n: (64770, 17770)
I.Q.L.cmesh.DATA = HERE / 'decode'; I.Q.L.cmesh.DATA.mkdir(exist_ok=True)
C.ARENA_CACHE = HERE / 'arena-frames'
scratch = HERE / 'render-scratch'; scratch.mkdir(exist_ok=True)

ENTRIES = {   # label: (submission path | npc id, stand sequence or None)
    'N7 baseline': (B / 'w3-boss-valkyrion-ai-n7' / 'submission.json', 29780),
    'N9': (B / 'w3-boss-valkyrion-n9-hybrid' / 'submission.json', 30670),
    'P1-B': (HERE / 'P1-B' / 'submission.json', 29780),
    'P1-C': (HERE / 'P1-C' / 'submission.json', 29780),
    'P1-D': (HERE / 'P1-D' / 'submission.json', 29780),
    'Sol Heredit': (12821, None), 'Yama': (14176, None), 'Tekton': (7541, None),
}


def resolve(label):
    src, seq = ENTRIES[label]
    if isinstance(src, int):
        return dict(cache=I.SOURCE, npc=src, size=I.Q.L.npc_def(src)['size'], seq=seq)
    b = I.pack_submission(src)
    return dict(cache=b['cache'], npc=b['npc'], size=b['size'], seq=seq)


def shot(e, yaw, lens, up, pitch, width, height, dist=1550):
    st = I.stage('colosseum', e['size']); bx, by = st['boss']; center = (bx + e['size'] / 2, by + e['size'] / 2)
    lines = ['plane 0', *I.camera_lines(center, 0, pitch, dist, up, 1, lens), 'pin']; lines[1] = f'size {width} {height}'
    actor = f"npc {e['npc']} {bx} {by} {yaw}" + (f" seq={e['seq']}@0" if e['seq'] else '')
    im = C.run_arena(e['cache'], lines + [actor], [1], scratch, 'actor')[1]
    bg = C.run_arena(e['cache'], lines, [1], scratch, 'blank')[1]
    box = ImageChops.difference(im, bg).getbbox(); assert box is not None
    return im, box


def center_crop(im, box, w, h):
    x = (box[0] + box[2] - w) // 2; y = (box[1] + box[3] - h) // 2
    x = max(0, min(x, im.width - w)); y = max(0, min(y, im.height - h)); return im.crop((x, y, x + w, y + h))


def fitted(e, yaw, target=550, up=225, pitch=100):
    lens = 1700 * (3 / max(e['size'], 1)) ** .5
    for _ in range(6):
        im, box = shot(e, yaw, lens, up if e['size'] <= 3 else up * e['size'] / 3, pitch, 1100, 1000)
        span = box[3] - box[1]
        if abs(target - span) <= 1: break
        lens = lens * target / span
    return center_crop(im, box, 620, 620), dict(span=box[3] - box[1], lens=round(lens, 1))


def render(label):
    e = resolve(label); d = T / label.replace(' ', '_'); d.mkdir(exist_ok=True); info = {}
    for view, yaw in [('front34', 1880), ('rear34', 880), ('profile', 512)]:
        tile, inf = fitted(e, yaw); tile.save(d / f'{view}.png'); info[view] = inf
    # greathelm + cuirass close-up: same recipe for every entry -- whole figure fitted to 1350 px, native 600 px crop
    # around the head and upper torso (top 3%..47% of the figure)
    lens = 4000.0
    for _ in range(6):
        im, box = shot(e, 1930, lens, 260 if e['size'] <= 3 else 260 * e['size'] / 3, 95, 1000, 1700)
        span = box[3] - box[1]
        if abs(span - 1350) <= 3: break
        lens = lens * 1350 / span
    cx = (box[0] + box[2]) // 2; top = box[1] + int(.03 * span)
    im.crop((cx - 300, top, cx + 300, top + 600)).save(d / 'helm600.png'); info['helm_lens'] = round(lens, 1)
    im, box = shot(e, 1880, 256, 205 if e['size'] == 5 else 150, 155, 600, 480, 1050)
    center_crop(im, box, 389, 314).save(d / 'gameplay1x.png')
    info['cache'] = str(e['cache']); info['npc'] = e['npc']
    (d / 'info.json').write_text(json.dumps(info, indent=1))
    print(label, info, flush=True)


if __name__ == '__main__':
    for label in (sys.argv[1:] or ENTRIES):
        render(label)
