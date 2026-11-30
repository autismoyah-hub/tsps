"""w2_bosses_windup.py: D3.3 early-windup readability.  For every boss, cycles 0..14 of each attack (and stand
cycle 0) at the 3/4 game camera, twice the played 1x size (zoom 1075 = 0.52 px/unit; 1x masks are 60-110 px tall
and too coarse for an IoU curve).

Per cycle: silhouette distance (1 - IoU) of each attack against the stand pose and against the other attacks, and
the silhouette's bbox height / width relative to the stand.  "Readable by cycle N" below = the first cycle at which
EVERY pair of this boss's attacks differs by 1 - IoU >= 0.25 -- an UNTESTED threshold chosen before looking at the
owner's verdicts (Kaelith v4 motion = Yes).

usage: P w2_bosses_windup.py   -> data/windup.json, work/img/windup/*.png
"""
import itertools, sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import w2lib as L  # noqa: E402
import w2_bosses as B  # noqa: E402

OUT = L.IMG / 'windup'; OUT.mkdir(parents=True, exist_ok=True)
CYC = list(range(0, 15))
ZOOM = 1075
CELL = (300, 300)
THRESH = 0.25


def frames_for(seq, cycles):
    si = L.seqinfo(seq)[0]
    if si is None:              # a sequence of our private caches: skeletal, frame = cycle
        return [c for c in cycles], dict(id=seq, skeletal=True, total=None)
    return [L.frame_at_cycle(si, c) for c in cycles], si


def iou_d(a, b):
    u = (a | b).sum()
    return 1 - (a & b).sum() / u if u else 0.0


def run():
    out = {}
    for k, lab, nid, stand, atk in B.SUBJECTS:
        cache = B.cache_of(k)
        rows = [f'seq:{stand}:0']
        meta = {}
        for name, seq in atk.items():
            fr, si = frames_for(seq, CYC) if not k.startswith('kaelith') else (CYC, dict(id=seq, skeletal=k != 'kaelith2'))
            if k == 'kaelith2':     # classic private sequences: one frame per key; lengths read through asset_pose info on that cache
                fr = CYC
            meta[name] = dict(seq=seq, name=L.seq_name(seq), frames=fr, skeletal=si.get('skeletal'),
                              total=si.get('total'), lengths=si.get('lengths'))
            rows += [f'seq:{seq}:{f}' for f in fr]
        ims = L.npc_draw([B.entry(k)], rows=tuple(rows), yaw=1792, pitch=B.PITCH, zoom=ZOOM, cell=CELL, aim=None,
                         cache=cache)[0]
        stand_m = L.mask_of(ims[0])
        hs = (lambda b: (b[3] - b[1], b[2] - b[0]))(L.bbox(ims[0]))
        res = dict(attacks={}, label=lab)
        masks = {}
        j = 1
        for name in atk:
            ms = []
            strip = []
            for c in CYC:
                im = ims[j]; j += 1
                ms.append(L.mask_of(im)); strip.append(im)
            masks[name] = ms
            bbs = [L.bbox(im) for im in strip]
            res['attacks'][name] = dict(meta[name], vs_stand=[round(float(iou_d(stand_m, m)), 3) for m in ms],
                                        h_rel=[round((b[3] - b[1]) / hs[0], 3) for b in bbs],
                                        w_rel=[round((b[2] - b[0]) / hs[1], 3) for b in bbs])
            S = Image.new('RGB', (CELL[0] * 8, CELL[1]), L.BG)
            for n, c in enumerate([0, 2, 4, 6, 8, 10, 12, 14]):
                S.paste(strip[c], (n * CELL[0], 0))
            S.save(OUT / f'{k}_{name}.png')
        ims[0].save(OUT / f'{k}_stand.png')
        pairs = {}
        for a, b in itertools.combinations(atk, 2):
            pairs[f'{a}|{b}'] = [round(float(iou_d(masks[a][c], masks[b][c])), 3) for c in CYC]
        res['pairs'] = pairs
        first = None
        if pairs:
            for c in CYC:
                if all(v[c] >= THRESH for v in pairs.values()):
                    first = c; break
        res['first_cycle_all_pairs_distinct'] = first
        res['max_pair_distance_by_c10'] = {p: max(v[:11]) for p, v in pairs.items()}
        res['first_cycle_leaving_stand'] = {n: next((c for c in CYC if d['vs_stand'][c] >= THRESH), None)
                                            for n, d in res['attacks'].items()}
        out[k] = res
        print(k, 'all pairs distinct by cycle', first, '| leave stand', res['first_cycle_leaving_stand'],
              '| pair max<=c10', {p: round(v, 2) for p, v in res['max_pair_distance_by_c10'].items()}, flush=True)
    L.jdump(L.DATA / 'windup.json', out)


if __name__ == '__main__':
    run()
