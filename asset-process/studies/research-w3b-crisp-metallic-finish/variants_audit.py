"""variants_audit.py: crisp_finish_audit on every ablation variant (male, five slots) -> data/variants-audit.json."""
import sys; sys.path.insert(0, '.')
from crisp_finish_audit import *
out = {}
bd = bands()
for v in ['A', 'B', 'B2', 'B3', 'C', 'D']:
    bins = [(WORK / 'variants' / v / f'male-{k}.bin', s) for k, s in OBS_SPEC.items()]
    rec = audit(bins, label=f'Obsidian variant {v}')
    txt = report(rec, bd)
    (WORK / f'audit-{v}.txt').write_text(txt)
    out[v] = rec
    print(v, 'flags:', rec['flags_matte_side'])
jdump(out, DATA / 'variants-audit.json')
