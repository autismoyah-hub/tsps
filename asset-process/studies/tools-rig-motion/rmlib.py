"""tools-rig-motion shared library (plain Python, NOT Blender). Private to this machine (cache-derived).

Reuses, READ ONLY, the validated posing of research-boss-motion/bmlib.py (classic integer port of deform.rs, weighted
float64 port of skeletal.rs) through research-boss-motion-v2/wdlib.py, and redirects EVERY folder those modules write
into (merged meshes, npc dumps, measurements, arena frame cache, packed caches) to this folder, so nothing is written
into research-boss-motion/, research-boss-motion-v2/, research-jagex-craft/ or research-rig3/.
Run with  <PYTHON> -I -B
"""
import sys, json, shutil, pathlib
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
B = HERE.parent
TF = B.parent
V2 = B / 'research-boss-motion-v2'
V1 = B / 'research-boss-motion'
RIG3 = B / 'research-rig3'
KAEL = B / 'boss-eclipse-archon-b-v2'
PROOF = TF / 'render' / 'tools-rig-motion-proof'
for p in (str(V2), str(V1), str(B / 'research-jagex-craft')):
    if p not in sys.path: sys.path.insert(0, p)

import wdlib as W                        # (registers Arm B from its existing packed copy in v2/caches: read only)
M = W.M
DATA = HERE / 'data'; WORK = HERE / 'work'
DATA.mkdir(exist_ok=True); WORK.mkdir(exist_ok=True)
M.WORK = WORK / 'bm'; M.DATA = DATA / 'bm'; M.WORK.mkdir(parents=True, exist_ok=True); M.DATA.mkdir(parents=True, exist_ok=True)
W.WORK = WORK / 'wd'; W.DATA = DATA / 'wd'; W.WORK.mkdir(parents=True, exist_ok=True); W.DATA.mkdir(parents=True, exist_ok=True)
# the real bosses' walk/death measurements and motioncheck bands are COPIED here (the checkers read them from DATA)
for k in W.REAL7:
    src = V2 / 'data' / f'wd-{k}.json'
    if src.exists() and not (W.DATA / src.name).exists(): shutil.copyfile(src, W.DATA / src.name)
for f in (V1 / 'data').glob('*.json'):
    if (f.name == 'bands.json' or f.name.startswith('measure-')) and not (M.DATA / f.name).exists(): shutil.copyfile(f, M.DATA / f.name)

ROLES5 = ['stand', 'walk', 'melee', 'special', 'death']


def private_inscene():
    """inscene_boss with its pack cache redirected to Kaelith v2's own private cache folder (as its review.py does)."""
    import inscene_boss as I
    I.CACHES = KAEL / 'cache' / W.seq_digest(KAEL)
    return I


def register_kaelith():
    """[quoted words withheld]"""
    if 'kaelith_v2' in M.SUBJECTS: return M.SUBJECTS['kaelith_v2']
    p = private_inscene().pack_submission(KAEL / 'submission.json')
    M._s('kaelith_v2', p['npc'], 'Kaelith v2 (ours)', 'ours', [(r, 28260 + i, r) for i, r in enumerate(ROLES5)], cache=str(p['cache']),
         verdict='motion "[quoted words withheld]" (2026-11-30-h)')
    joints = json.loads((KAEL / 'skeleton.json').read_text())['joints']
    groups = {}
    for j in joints:
        n = j['name']
        if n in ('head', 'crest', 'flame'): k = 'head'
        elif n in ('weapon', 'shield'): k = 'props'
        elif any(w in n for w in ('thigh', 'shin', 'ankle')): k = 'legs'
        elif any(w in n for w in ('shoulder', 'elbow', 'wrist')): k = 'arms'
        else: k = 'torso'
        groups.setdefault(k, []).extend(j['own'])
    M.EXTRA_REGIONS['kaelith_v2'] = [(k, ','.join(map(str, sorted(v)))) for k, v in groups.items()]
    return M.SUBJECTS['kaelith_v2']


def register_packed(key, cache, npc, seqs, name, regions=None):
    """one of ours, packed into a private cache copy: seqs = [(role, sid)]"""
    M._s(key, int(npc), name, 'ours', [(r, int(s), r) for r, s in seqs], cache=str(cache))
    if regions: M.EXTRA_REGIONS[key] = regions
    return M.SUBJECTS[key]


def jdump(path, obj): M.jdump(path, obj)
