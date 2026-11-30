"""wf_render.py: client renders for the D0.6 shootout (private output: work/wf/render/*).
heads: quality_npc draw (tools-render-quality/quality.py) of our head NPC defs and of real Vorkath / Kragox, one
pixels-per-unit for every subject (true relative size), cropped to the head; cuirasses: craft_pose on the standard
male figure beside Torva platebody 26384 and Oathplate chest 30753.  P -I wf_render.py"""
import json, sys, math
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import w1c_render as R
Q = R.I.Q; L = Q.L
WF = HERE / 'work/wf'; OUT = WF / 'render'; OUT.mkdir(parents=True, exist_ok=True)

def head_def(w):
    p = WF / f'{w}-head.json'
    p.write_text(json.dumps(dict(name=f'{w} head', size=2, scale=[128, 128], models=[str(WF / f'{w}-head.bin')], ambient=0, contrast=0, zbuffer=True)))
    return p

def draw(entry, row, yaw, pitch, dist, focal, aim, size):
    Q.YAW, Q.PITCH = yaw, pitch
    with TemporaryDirectory(dir=R.WORK) as t:
        return Q.draw([entry], [row], Path(t), focal=focal, distance=dist, aim=aim, size=size)

def crop_subject(im, pad=8):
    a = np.asarray(im); m = (a != np.array(Q.BG, np.uint8)).any(2); ys, xs = np.nonzero(m)
    return im.crop((max(0, xs.min() - pad), max(0, ys.min() - pad), xs.max() + pad, ys.max() + pad))

def heads():
    rec = {}
    with TemporaryDirectory(dir=R.WORK) as t:
        ents = {w: (L.entry_ours(str(head_def(w)), {}, Path(t)), 'bind') for w in 'ABC'}
        ents['vorkath'] = (L.entry_real(8061, {'stand': L.npc_def(8061)['anims'][0]}), 'stand:0')
        sub = HERE.parents[0] / 'boss-kragox/submission.json'
        ents['kragox'] = (L.entry_ours(str(sub), {}, Path(t)), 'bind')
        for res, tag in ((3, '3x'), (1, '1x')):
            for vname, yaw, pitch in (('front34', 192, 128), ('side', 512, 128), ('front', 0, 160)):
                for k, (e, row) in ents.items():
                    # one lens for all: 1x = the vanilla close zoom (focal 448 at the rig distance 984)
                    focal = 448 * res; dist = 984
                    if k in ('A', 'B', 'C'):
                        aim, size = 70, (260 * res, 220 * res)
                    elif k == 'vorkath':
                        aim, size = 180, (900 * res, 600 * res)
                    else:
                        aim, size = 220, (900 * res, 700 * res)
                    im = draw(e, row, yaw, pitch, dist, focal, aim, size)
                    im.save(OUT / f'head-{k}-{vname}-{tag}-full.png')
    return rec

def cuirass():
    E = R.E
    entries = [f'model:{(WF / f"{w}-cuirass-labelled.bin").as_posix()}@body' for w in 'ABC'] + ['item:26384', 'item:30753']
    with TemporaryDirectory(dir=R.WORK) as t:
        for res, tag in ((3, '3x'), (1, '1x')):
            for vname, yaw in (('front34', 192), ('side', 512), ('rear34', 1216), ('front', 0)):
                ims = E.pose(entries, yaw, 448 * res, (150 * res, 130 * res), 135, Path(t))
                for k, im in zip(['A', 'B', 'C', 'torva', 'oathplate'], ims):
                    im.save(OUT / f'cuirass-{k}-{vname}-{tag}.png')
        for fr in (0, 3):     # walk frames: plates must follow the body
            ims = E.pose(entries, 192, 448 * 3, (450, 390), 135, Path(t), seq=819)
            for k, im in zip(['A', 'B', 'C', 'torva', 'oathplate'], ims):
                im.save(OUT / f'cuirass-{k}-walk{fr}-3x.png')

if __name__ == '__main__':
    what = sys.argv[1:] or ['heads', 'cuirass']
    if 'heads' in what: heads()
    if 'cuirass' in what: cuirass()
