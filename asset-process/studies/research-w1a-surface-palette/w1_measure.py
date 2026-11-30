"""w1_measure.py: Part A mesh measurements for every W1-A subject -> data/measure.json (surface_audit per subject).
Venv Python. Read-only on the cache and on our builds.
usage: python -I -B w1_measure.py [KEY ...]
"""
import json, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import w1lib as W
import surface_audit as SA


def light_of(s):
    if s['light'].startswith('scenery'):
        a, c = s['loc_light']
        return (64 + a, 768 + 5 * c), (-50, -10, -50)
    return (64 + s['ambient'], 850 + 5 * s['contrast']), (-30, -50, -30)


def run(keys):
    out_p = W.DATA / 'measure.json'
    out = json.loads(out_p.read_text()) if out_p.exists() else {}
    for k in keys:
        t = time.time()
        s = W.load(k)
        M = W.combined(s)
        lt, dr = light_of(s)
        rep = SA.audit_model(M, lt, dr)
        rep.update(key=k, label=s['label'], cls=s['cls'], grp=s['grp'], year=s['year'], verdict=s.get('verdict'),
                   model_ids=[str(x) for x in s['model_ids']], light=s['light'], scale=list(s['scale']))
        out[k] = rep
        print(f"{k:14s} {s['cls']:8s} f={rep['faces']:5d} col={rep.get('n_col')} tpf={rep.get('tones_per_fam', 0):.1f} "
              f"crease={rep.get('crease_density', 0):.2f} seam={rep.get('seam_area_share', 0):.3f} "
              f"r2={rep.get('relief2', 0):.4f} {time.time() - t:.1f}s", flush=True)
    W.jdump(out_p, out)


if __name__ == '__main__':
    run(sys.argv[1:] or list(W.REG))
