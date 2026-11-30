"""board-02-weapons-topology-shading.png: 2H / 1H / bows (+ Caldera) face-by-face teardown. UNTESTED."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys
from pathlib import Path
R5 = Path(__file__).resolve().parent
sys.path[:0] = [str(R5), _AP.fix(r'<ROOT>\tools'), str(R5.parent / 'research-weapons-craft')]
from panels import *
import wlib as W
from r5_measure import ITEMS, CAL

KEYS = {k: (lab, cls, src) for k, lab, cls, src in ITEMS}
GROUPS = [('2H ENDGAME WEAPONS', ['scythe', 'soulreaper', 'shadow', 'maul']),
          ('1H ENDGAME WEAPONS', ['fang', 'rapier', 'saeldor', 'voidwaker']),
          ('ENDGAME BOWS vs CALDERA', ['tbow', 'bowfa', 'venator', 'caldera'])]
CELL = (250, 150)


def spec(src):
    return f'model:{src}@weapon' if isinstance(src, Path) else f'item:{src}'


def stand(src):
    return 808 if isinstance(src, Path) else W.anims(src)['stand']


def numbers(key):
    c = M[key]['colour']; p = PZ[key]
    main = max(c['materials'], key=lambda m: m['area'])
    L = main['L']; steps = [b - a for a, b in zip(L, L[1:])]
    acc = [m for m in c['materials'] if m is not main]
    lead = next((v['lead'] for v in p.values() if isinstance(v, dict) and 'lead' in v), {})
    return [f"{c['colours']} colours / {c['families']} families / {c['faces']} tris",
            f"main h{main['hs'][0]}s{main['hs'][1]} {int(main['area']*100)}%: L {' '.join(map(str, L[:10]))}",
            f"  min L step {min(steps) if steps else '-'}, median {int(np.median(steps)) if steps else '-'}",
            'others: ' + ', '.join(f"h{m['hs'][0]}s{m['hs'][1]}x{m['colours']}" for m in acc[:4]),
            f"colour regions {c['regions']}, mean {c['region_mean_area']:.0f} u2, top5 {c['region_top5_share']:.2f}",
            f"flat panels {c['panels_2plus']} mean {c['panel_mean_area']:.0f} u2, cover {c['panel_area_share']:.2f}",
            f"colour edge on a fold {c['boundary_on_fold_share']:.2f} (flat edges chg {c['change_on_flat']:.2f})",
            f"bind: head {p['head_dir'][:2]} broad {p['broad_dir'][:2]} thin {p['thin_dir']}",
            f"attack lead: edge {lead.get('broad', 0):.2f} flat {lead.get('thin', 0):.2f}",
            f"shells {M[key]['shells']['shells']} (floating {M[key]['shells']['floating']}) alpha faces {M[key]['shells']['alpha_faces']}"]


def main():
    jobs = []
    for _, keys in GROUPS:
        for k in keys:
            for mode in ('shadewire', 'unlit', 'planes', 'regions'):
                jobs.append(bjob(k, mode, [-90, 10], [CELL[0] * 2, CELL[1] * 2]))
    blender_batch(jobs)
    sections = []
    for gt, keys in GROUPS:
        rows = []
        for k in keys:
            lab, cls, src = KEYS[k]
            three = pose([spec(src)], stand(src), [0], yaw=1792, cell=(420, 420), focal=768)[0][0]
            one = pose([spec(src)], stand(src), [0], yaw=1792, cell=(150, 140), focal=256)[0][0]
            one = one.resize((one.width * 2, one.height * 2), Image.NEAREST)
            bl = [Image.open(bjob(k, m, [-90, 10], [CELL[0] * 2, CELL[1] * 2])['out']).convert('RGB').resize(CELL, Image.LANCZOS)
                  for m in ('shadewire', 'unlit', 'planes', 'regions')]
            cells = [fit(three, (190, 210)), fit(one, (150, 210)), *bl, sections_panel(k, size=(250, 150)),
                     text_panel(numbers(k), size=(330, 158), hi=(0,) if k == 'caldera' else ())]
            rows.append((lab.replace(' (Sitting i)', '\n(Sitting i)').replace(' 2', '\n2').replace("' ", "'\n"), cells))
        sections.append((gt, rows))
    cols = ['client 3x (stand f0,\nfront 3/4)', 'client 1x\n(x2 nearest)', 'Blender: flat faces +\nwire (outboard -x side)',
            'UNLIT raw packed HSL\n(exact face colours)', 'coplanar panels (<3 deg)\ngrey = lone triangle',
            'same-colour regions\n(one colour = one patch)', 'width profile + sections\nat 0.15 / 0.50 / 0.85', 'measured (bind, rev 239)']
    notes = ['Panels/regions: random palette per connected group (welded vertices). c# = corners on the section hull (4 diamond / 6 hexagonal / more = round).',
             'Caldera = Sitting i male-worn.bin (colour is identical in the R5 fix copy). Private cache-derived board: not for upload. Rules drawn from it are UNTESTED.']
    board('Endgame weapons  /  face-by-face topology, plane & colour economy (rev 239)',
          'Client renders by the real client code; Blender 5.2.2 Workbench for dissection. Every rule read from this board is UNTESTED until the owner judges.',
          cols, sections, OUTR / 'board-02-weapons-topology-shading.png', label_w=170, notes=notes)


if __name__ == '__main__':
    main()
