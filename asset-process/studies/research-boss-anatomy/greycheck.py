"""Stage 2 Grey-Mesh Gate helper (UNTESTED): measure a new boss the way ANATOMY.md measured the real eleven, and print
each line against the real band (family A or B). It informs the Teacher's look; it is not an acceptance.

usage: greycheck.py NAME DEF.json RULES.json A|B [--no-pose]
  DEF.json    an NPC definition in the harness JSON form (models, scale, stand, ...); stand must be a sequence in the
              real cache to be drawn posed (else rest pose)
  RULES.json  the region rules for this mesh, in regions.json's form: [["head", "12-20"], ["props", "expr: ..."], ...]
Writes data/greycheck-NAME.json and render/.../work/coded-NAME.png (look at it: the regions must be right).
"""
import sys, os, json, pathlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from common import *
import common, segment

def band(keys, fn):
    v = [fn(k) for k in keys]; v = [x for x in v if x is not None]
    return (min(v), float(np.median(v)), max(v)) if v else None

def main():
    name, dpath, rpath, fam = sys.argv[1:5]
    common.OURS[name] = dict(path=pathlib.Path(dpath).resolve(), name=name, verdict='candidate')
    segment.RULES[name] = json.loads(pathlib.Path(rpath).read_text())
    import measure_regions, proportions
    r = measure_regions.measure(name)
    p = proportions.run(name) if '--no-pose' not in sys.argv else None
    R = json.loads((DATA / 'regions.json').read_text()); P = json.loads((DATA / 'proportions.json').read_text())
    real = [k for k in BOSSES if BOSSES[k]['fam'] == fam]
    lines = []
    def line(label, val, fn, lo_ok=None, hi_ok=None):
        b = band(real, fn)
        if b is None or val is None: lines.append((label, val, b, 'n/a')); return
        lo, med, hi = b
        flag = 'inside' if lo <= val <= hi else 'OUTSIDE'
        lines.append((label, round(val, 3), tuple(round(x, 3) for x in b), flag))
    g = lambda k, reg, f: R[k]['regions'][reg].get(f) if R[k]['regions'][reg]['faces'] else None
    for reg in ('head', 'torso', 'arms', 'legs', 'props'):
        line(f'{reg}: share of body faces', r['regions'][reg].get('face_share_body'), lambda k, reg=reg: g(k, reg, 'face_share_body'))
        line(f'{reg}: density', r['regions'][reg].get('density'), lambda k, reg=reg: g(k, reg, 'density'))
        line(f'{reg}: triangle aspect median', r['regions'][reg].get('aspect_med'), lambda k, reg=reg: g(k, reg, 'aspect_med'))
        line(f'{reg}: firm-fold share (30-50°)', r['regions'][reg].get('fold_firm_30_50'), lambda k, reg=reg: g(k, reg, 'fold_firm_30_50'))
    for pair in ('head|torso', 'arms|torso', 'legs|torso'):
        line(f'seam {pair}: paint-change share', r['region_joints'].get(pair, {}).get('paint_change_share'), lambda k, pair=pair: R[k]['region_joints'].get(pair, {}).get('paint_change_share'))
    for reg in ('arms', 'legs'):
        line(f'{reg}: ring at mid-part', (r['rings'].get(reg) or {}).get('mid_part_ring_med'), lambda k, reg=reg: (R[k]['rings'].get(reg) or {}).get('mid_part_ring_med'))
    if p:
        fn_ = lambda k, f: P[k]['front_noprops'].get(f)
        for f in ('h_over_w', 'shoulder_px_over_height', 'shoulder_over_hip'):
            line(f'stand: {f}', p['front_noprops'].get(f), lambda k, f=f: fn_(k, f))
        line('stand: head height share', p['front'].get('head_height_share'), lambda k: P[k]['front'].get('head_height_share'))
        line('stand: solidity front', p['front']['solidity'], lambda k: P[k]['front']['solidity'])
        line('stand: solidity side', p['side']['solidity'], lambda k: P[k]['side']['solidity'])
        line('stand: torso share of front outline', p['front']['outline_owner'].get('torso', 0), lambda k: P[k]['front']['outline_owner'].get('torso', 0))
        line('yaws: head share at the worst yaw', p['head_visible_min'], lambda k: P[k]['head_visible_min'])
    try:
        import colour_plan
        cp = colour_plan.plan(name); C = json.loads((DATA / 'colour-plan.json').read_text())
        line('colour: dark anchor share', cp['dark'], lambda k: C[k]['dark'])
    except Exception as e:
        lines.append(('colour plan', None, None, f'not run: {e}'))
    out = dict(name=name, family=fam, lines=lines, regions=r, proportions=p)
    jdump(DATA / f'greycheck-{name}.json', out)
    print(f'{name} against family {fam} (min, median, max of the real {len(real)}). UNTESTED bands: a look aid, not a verdict.')
    for l in lines: print(f'  {l[0]:44s} {str(l[1]):>8s}  {str(l[2]):28s} {l[3]}')

if __name__ == '__main__':
    main()
