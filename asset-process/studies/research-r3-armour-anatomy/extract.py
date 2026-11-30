"""extract.py: real revision-239 armour + our failed/accepted pieces -> worn-space arrays for Blender and the section study.

Private: cache-derived geometry. Output: work/<key>.npz (never committed / uploaded).
Frame (armlib): game units, y UP (feet 0, crown ~196), +x = wearer's left, front = -z, faces wound outward.
usage: P -I -B extract.py
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, pathlib
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path(_AP.fix('<ROOT>'))
sys.path[:0] = [str(ROOT / 'studies/research-armour-craft'), str(ROOT / 'tools')]
import armlib as A          # read-only import of earlier research tooling
import osrscache

WORK = HERE / 'work'
WORK.mkdir(exist_ok=True)
BB = ROOT / 'builds'
RF = ROOT / 'render'

REAL = {  # key: (item id, kind)
    'torva': (26382, 'helm'), 'oathplate': (30750, 'helm'), 'justiciar': (22326, 'helm'),
    'inquisitor': (24419, 'helm'), 'masori': (27235, 'helm'), 'faceguard': (24271, 'helm'),
    'serpentine': (12931, 'helm'),
    'dizana': (28951, 'back'), 'ava': (22109, 'back'), 'infernal': (21295, 'back'), 'masoriasm': (27374, 'back'),
    'torva_body': (26384, 'body'), 'torva_legs': (26386, 'legs'), 'just_body': (22327, 'body'),
    'just_legs': (22328, 'legs'), 'oath_body': (30753, 'body'), 'oath_legs': (30756, 'legs'),
}
OURS = {
    'warhelm': (RF / 'equip-eclipse-warhelm-final/male-worn.bin', 'helm'),
    'umbralC': (BB / 'umbral-helm-c/umbral-helm-c-labelled.bin', 'helm'),
    'v5': (BB / 'meridian-helm-v5-astra/meridian-helm-v5-astra-labelled.bin', 'helm'),
    'quiver4': (BB / 'hd-original-meridian-quiver-v4/male-worn-labelled.bin', 'back'),
}


def rgb(raw):
    return np.array([osrscache.hsl_to_rgb(int(c)) for c in raw], float)


def save(key, m, kind, src):
    keep = m['keep']
    np.savez(WORK / f'{key}.npz', V=m['V'].astype(float), F=m['F'].astype(int), rgb=rgb(m['raw']), raw=m['raw'],
             l=m['l'], h=m['h'], s=m['s'], prio=m['prio'], keep=keep, alpha=m['alpha'], flat=m['flat'],
             wearer=A.wearer(m), kind=kind, src=str(src))
    V = m['V']
    return dict(key=key, kind=kind, src=str(src), faces=int(len(m['F'])), drawn=int(keep.sum()), verts=int(len(V)),
                bbox=[[round(float(v), 1) for v in V.min(0)], [round(float(v), 1) for v in V.max(0)]])


def kits():
    d = json.loads((ROOT / 'author-pack/labels/body-kits.json').read_text())['slots']
    out = {}
    for k in ('hair', 'jaw', 'body', 'arms', 'legs', 'hands', 'feet'):
        s = d[k]
        V = np.array(s['vertices'], float)          # already (x, height-up, z)
        F = np.array(s['faces'], int)
        out[k] = (V, F)
    # same winding convention? decide by outward score against centroid
    np.savez(WORK / 'kits.npz', **{f'{k}_V': v for k, (v, f) in out.items()}, **{f'{k}_F': f for k, (v, f) in out.items()})


if __name__ == '__main__':
    info = []
    for k, (iid, kind) in REAL.items():
        try:
            info.append(save(k, A.worn_real(iid, 0), kind, f'item:{iid}'))
        except Exception as e:  # report, do not hide
            info.append(dict(key=k, error=repr(e)))
    for k, (p, kind) in OURS.items():
        info.append(save(k, A.worn_ours(p), kind, p.relative_to(ROOT).as_posix()))
    # inventory/ground models for the helm icon/drop comparison
    for k, iid in (('torva_inv', 26382), ('justiciar_inv', 22326), ('dizana_inv', 28951)):
        info.append(save(k, A.inv_real(iid), 'inv', f'item:{iid} inventory'))
    kits()
    (WORK / 'extract.json').write_text(json.dumps(info, indent=1))
    for r in info:
        print(r)


def extra_ours():
    """Meridian v5 cuirass / legs (accepted 'Strong' set) for the body/legs board."""
    for k, p in (('v5body', BB / 'meridian-cuirass-v5/meridian-cuirass-v5-labelled.bin'),
                 ('v5legs', BB / 'meridian-legs-v5/meridian-legs-v5-labelled.bin')):
        print(save(k, A.worn_ours(p), 'body' if 'body' in k else 'legs', p.relative_to(ROOT).as_posix()))
