"""Blender half: per-face openness (craftgeo.cavity, BVHTree, 48 rays, reach 0.22 x diagonal) for every
work/cav/*.npz (V y-up, F outward, mask). Writes NAME.open.npy beside each.
blender -b --factory-startup --python-exit-code 1 --python r2_blender_cavity.py [-- NAME ...]"""
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools-blender-craft'))
import craftgeo as G
names = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
for p in sorted((HERE / 'work/cav').glob('*.npz')):
    if names and p.stem not in names:
        continue
    out = p.with_suffix('.open.npy')
    if out.exists() and not names:
        continue
    d = np.load(p)
    o = G.cavity(d['V'], d['F'], mask=d['mask'], occluders=d['occ'])
    np.save(out, o)
    print('CAVITY', p.stem, int(d['mask'].sum()), flush=True)
