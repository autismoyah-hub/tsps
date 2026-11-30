"""Freeze the Part A fix copy and measure it. UNTESTED.
fix = roll the whole Caldera worn model -37.8 deg (world) about the grip line (x=-31, y=96.5, along z), then move the
string prism's 8 end-ring vertices 9 u outward (-x, lateral of the bow forearm)."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys,json,hashlib,subprocess
sys.path.insert(0,_AP.fix(r'<ROOT>\studies\research-r5-weapons-deep'))
from fix import *
full=tip_roll()
r=rolled(full,R5/'work/fix-stage-roll.bin')
FIX,ring=string_shift(r,-9,OUT/'caldera-r5fix-male-worn.bin')
before=W.from_bin(CAL); after=W.from_bin(FIX)
assert before['faces']==after['faces'] and before['colors']==after['colors'] and before['vertex_skins']==after['vertex_skins']
res=analyse([f'model:{CAL}@weapon',f'model:{FIX}@weapon','item:20997','item:25865','item:27610'],
            [('Caldera before',before),('Caldera after',after),('Twisted bow 20997',W.worn(20997)),('Bowfa 25865',W.worn(25865)),('Venator 27610',W.worn(27610))])
cr={'before':crossings(CAL),'after':crossings(FIX),'roll only':crossings(OUT/'caldera-roll38n-male-worn.bin')}
Vb=W.arrays(before)['V']; Va=W.arrays(after)['V']
out=dict(roll_deg=full,string_shift_x=-9,fix=str(FIX),sha256=hashlib.sha256(FIX.read_bytes()).hexdigest(),
         max_vertex_move=float(np.abs(Va-Vb).max()),posed=res,crossings=cr)
(R5/'data/fix-final.json').write_text(json.dumps(out,indent=1))
for k,rows in res.items():
    print(f'{k:18s} cos(bulge away from archer) {min(r["cos_bulge_archer"] for r in rows):+.2f}..{max(r["cos_bulge_archer"] for r in rows):+.2f}',
          ('string toward archer %+.2f..%+.2f'%(min(r['cos_string_archer'] for r in rows),max(r['cos_string_archer'] for r in rows))) if 'cos_string_archer' in rows[0] else '')
for k,v in cr.items(): print(k,{s:sum(x) for s,x in v.items()},v[426])
print(out['sha256'])
