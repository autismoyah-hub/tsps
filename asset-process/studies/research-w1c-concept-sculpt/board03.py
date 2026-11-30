"""board03.py: Workflow A vs B vs C on the boss head and the endgame cuirass, client renders at 3x and 1x beside
Vorkath / Kragox heads and Torva / Oathplate bodies, with the construction measures.  P -I board03.py"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import concept_check as CC
import wf_metrics as WM

RN = HERE / 'work/wf/render'; CR = RN / 'crops'; CR.mkdir(exist_ok=True)
OUTP = HERE.parents[1] / 'render/research-w1c-concept-sculpt/board-03-workflow-shootout-head-cuirass.png'
BGQ = (48, 43, 37)
F = CC.font
# head windows of the real bosses in the 3x full renders (picked by eye from the front 3/4 frame; 1x = /3)
REAL_WIN = {'vorkath': (790, 960, 1110, 1330), 'kragox': (1040, 950, 1370, 1300)}


def subject_crop(path, pad=10):
    im = Image.open(path).convert('RGB'); a = np.asarray(im); m = (a != a[0, 0]).any(2); ys, xs = np.nonzero(m)
    return im.crop((max(0, xs.min() - pad), max(0, ys.min() - pad), xs.max() + pad, ys.max() + pad))


def torso_crop(path, s):
    im = Image.open(path).convert('RGB'); a = np.asarray(im); m = (a != a[0, 0]).any(2); ys, xs = np.nonzero(m)
    cx = int(xs.mean())
    return im.crop((cx - 80 * s // 3, 95 * s // 3, cx + 80 * s // 3, 240 * s // 3))


def crops():
    out = {}
    for w in 'ABC':
        for v in ('front34', 'side'):
            out[f'head-{w}-{v}-3x'] = subject_crop(RN / f'head-{w}-{v}-3x-full.png')
        c1 = subject_crop(RN / f'head-{w}-front34-1x-full.png', 4)
        out[f'head-{w}-front34-1x'] = c1.resize((c1.width * 3, c1.height * 3), Image.Resampling.NEAREST)
    for k, win in REAL_WIN.items():
        out[f'head-{k}-front34-3x'] = Image.open(RN / f'head-{k}-front34-3x-full.png').convert('RGB').crop(win)
        w1 = tuple(v // 3 for v in win)
        c1 = Image.open(RN / f'head-{k}-front34-1x-full.png').convert('RGB').crop(w1)
        out[f'head-{k}-front34-1x'] = c1.resize((c1.width * 3, c1.height * 3), Image.Resampling.NEAREST)
    for k in ('A', 'B', 'C', 'torva', 'oathplate'):
        for v in ('front34', 'side', 'rear34'):
            out[f'cuirass-{k}-{v}-3x'] = torso_crop(RN / f'cuirass-{k}-{v}-3x.png', 3)
        c1 = torso_crop(RN / f'cuirass-{k}-front34-1x.png', 1)
        out[f'cuirass-{k}-front34-1x'] = c1.resize((c1.width * 3, c1.height * 3), Image.Resampling.NEAREST)
        out[f'cuirass-{k}-walk3-3x'] = torso_crop(RN / f'cuirass-{k}-walk3-3x.png', 3)
    for k, im in out.items():
        im.save(CR / f'{k}.png')
    return out


def main():
    cr = crops()
    # render detail on the 3x front 3/4 crops (background = the crop's corner)
    met = WM.main.__globals__
    WM.main()
    M = json.loads((HERE / 'data/workflow-metrics.json').read_text())
    cols = [('A  parametric loft', 'A'), ('B  box-model cage + bevel', 'B'), ('C  sculpt -> retopo', 'C')]
    W = 2400; page = Image.new('RGB', (W, 3300), (22, 23, 26)); d = ImageDraw.Draw(page)
    d.text((20, 12), 'W1-C board 03 - Blender authoring workflow shootout (client renders; UNTESTED, not owner-judged)', font=F(30, True), fill=(245, 240, 228))
    d.text((20, 56), 'One design per benchmark, same palette roles, flat paint per plate, same export. Only the authoring method differs. 3x = close-up hi-res lens; 1x = game pixels magnified 3x.', font=F(18), fill=(200, 196, 186))
    y = 100

    def row(title, keys, labels, cell_h, y, common=False):
        d.text((20, y), title + ('   [one scale for the whole row: true relative size]' if common else '   [each crop fitted to its cell]'), font=F(22, True), fill=(235, 205, 140)); y += 34
        ims = [cr[k] for k in keys]
        cw = (W - 40) // len(ims)
        sc = min(min(cell_h / im.height, (cw - 10) / im.width) for im in ims)
        for i, (im, lab) in enumerate(zip(ims, labels)):
            s = sc if common else min(cell_h / im.height, (cw - 10) / im.width)
            t = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.Resampling.NEAREST if s >= 1 else Image.Resampling.LANCZOS)
            x = 20 + i * cw
            d.text((x, y), lab, font=F(17, True), fill=(230, 226, 214))
            page.paste(t, (x + (cw - t.width) // 2, y + 26))
        return y + cell_h + 36

    def mtext(keys, y):
        cw = (W - 40) // len(keys)
        for i, k in enumerate(keys):
            m = M.get(k)
            if not m: continue
            r = M.get('render', {})
            lines = [f"tris {m['tris']}  colours {m['colours']}  plates {m['plates']}",
                     f"slivers {100 * m['sliver_share']:.0f}%  size range x{m['area_p95_p5']}",
                     f"edge CV {m['edge_cv']}  folds 35-60 {100 * m['fold_35_60']:.0f}%  >60 {100 * m['fold_gt60']:.0f}%"]
            d.multiline_text((20 + i * cw, y), '\n'.join(lines), font=F(15), fill=(205, 200, 190), spacing=3)
        return y + 70

    hl = [c[0] for c in cols] + ['Vorkath 8061 (head)', 'Kragox (ours, Strong)']
    y = row('BOSS HEAD - front 3/4, 3x close', [f'head-{w}-front34-3x' for w in 'ABC'] + ['head-vorkath-front34-3x', 'head-kragox-front34-3x'], hl, 420, y, common=True)
    y = mtext(['A-head', 'B-head', 'C-head', 'vorkath-head', 'kragox-head'], y)
    y = row('BOSS HEAD - side, 3x close', [f'head-{w}-side-3x' for w in 'ABC'], [c[0] for c in cols], 300, y)
    y = row('BOSS HEAD - front 3/4, 1x game pixels (x3 nearest)', [f'head-{w}-front34-1x' for w in 'ABC'] + ['head-vorkath-front34-1x', 'head-kragox-front34-1x'], hl, 300, y, common=True)
    cl = [c[0] for c in cols] + ['Torva platebody 26384', 'Oathplate chest 30753']
    ck = ['A', 'B', 'C', 'torva', 'oathplate']
    y = row('ENDGAME CUIRASS - front 3/4, 3x close (ours sleeveless: the kit arms stay)', [f'cuirass-{k}-front34-3x' for k in ck], cl, 380, y, common=True)
    y = mtext(['A-cuirass', 'B-cuirass', 'C-cuirass', 'torva-body', 'oathplate-body'], y)
    y = row('ENDGAME CUIRASS - side / rear 3/4, 3x close', [f'cuirass-{k}-side-3x' for k in ck[:3]] + [f'cuirass-{k}-rear34-3x' for k in ck[:2]], [f'{k} side' for k in 'ABC'] + ['A rear 3/4', 'B rear 3/4'], 300, y)
    y = row('ENDGAME CUIRASS - walk frame 3 (plates follow the body), 3x', [f'cuirass-{k}-walk3-3x' for k in ck], cl, 300, y)
    y = row('ENDGAME CUIRASS - front 3/4, 1x game pixels (x3 nearest)', [f'cuirass-{k}-front34-1x' for k in ck], cl, 300, y, common=True)
    verdict = json.loads((HERE / 'data/workflow-verdict.json').read_text()) if (HERE / 'data/workflow-verdict.json').is_file() else {}
    d.text((20, y), 'Teacher-side reading (mine, from these pictures; the owner has not judged any of this):', font=F(20, True), fill=(240, 200, 120)); y += 30
    for line in verdict.get('lines', []):
        d.text((30, y), '- ' + line, font=F(17), fill=(225, 222, 212)); y += 26
    page = page.crop((0, 0, W, y + 20))
    OUTP.parent.mkdir(parents=True, exist_ok=True)
    page.save(OUTP); print(OUTP, page.size)


if __name__ == '__main__':
    main()
