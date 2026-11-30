"""scout.py: list candidate real scenery for the environment study (read only).
P scout.py REGEX [minid]   -> objects whose gameval symbol or name matches, with size, model count, faces, anim, placements"""
import sys, re, pathlib, pickle
sys.dont_write_bytecode = True
TF = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TF / 'studies/research-effects2'))
import objlib
from fxlib import names, oc
ix = pickle.loads((TF / 'studies/research-arenas/cache/locindex.pkl').read_bytes())
pat = re.compile(sys.argv[1], re.I); minid = int(sys.argv[2]) if len(sys.argv) > 2 else 0
sym = names(6); objs = objlib.objects()
for oid in sorted(objs):
    if oid < minid: continue
    try: d = objlib.decode(objs[oid])
    except Exception: continue
    s = sym.get(oid, '')
    if not (pat.search(s) or pat.search(d['name'])): continue
    if not d['models']: continue
    nf = 0
    try:
        for m in d['models'][:3]: nf += len(oc.model(m)['faces']) // 3 if isinstance(oc.model(m)['faces'][0], int) else len(oc.model(m)['faces'])
    except Exception as e: nf = -1
    pl = ix.get(oid, [])
    print(f"{oid:6d} {s[:44]:44s} {d['name'][:22]:22s} sz{d['size'][0]}x{d['size'][1]} m{len(d['models'])} f{nf} anim{d['anim']} amb{d['ambient']} con{d['contrast']} n{len(pl)} {pl[0][:3] if pl else ''}")
