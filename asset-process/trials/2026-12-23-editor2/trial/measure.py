import sys
from osrskit.asset import Asset
from osrskit import check
for d in sys.argv[1:]:
    a=Asset(d); m=a.body(); print(d, end='')
    for c in [k for k,v in a.d['clips'].items()]:
        r=check.motion(m,a.clip(c),tuple(a.d['scale'])); print(f"  | {c}: over2x {r['over_2x']:3d} widest {r['widest']:.3f} folds {r['folded_over']:3d} low {r['lowest'][0]:.0f}", end='')
    print(flush=True)
