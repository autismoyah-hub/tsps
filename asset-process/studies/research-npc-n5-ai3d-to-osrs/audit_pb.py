"""Audit copies of the pure-Blender baselines with the exact N5 audit code (copies in out/, originals untouched)."""
import sys, json, shutil
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import trellis_to_osrs as T
SRC = {'ignithrax': HERE.parent / 'w3-boss-ignithrax-stage3-v3/v3N.bin', 'valkyrion': HERE.parent / 'w3-boss-valkyrion-stage3/G.bin',
       'charybdon': HERE.parent / 'w3-boss-charybdon-stage3-v2/v2.bin'}
for boss, src in SRC.items():
    dst = T.OUT / f'{boss}-PB.bin'; shutil.copyfile(src, dst)
    d = dst.with_suffix('.def'); d.write_text(f'name={boss}-PB\nsize={T.BOSSES[boss]["size"]}\nambient=0\ncontrast=0\nmodels={dst.as_posix()}\n')
    a = T.audit(dst, d, boss, f'{boss}-PB')
    (T.OUT / f'{boss}-PB.metrics.json').write_text(json.dumps(dict(method='PB', source=str(src), audit=a), indent=1, default=float))
    print(boss, 'PB', a['native_topology']['tris'], '%d/7' % a['cleancheck_inside'], a['cleancheck_outside'], 'splotch %.3f' % a['cleancheck']['splotch'],
          'open', a['native_topology']['open_edges'], 'nonman', a['native_topology']['nonmanifold_edges'], 'sliver %.3f' % a['native_topology']['sliver_share'], 'shells', a['native_topology']['shells'])
