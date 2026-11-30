"""board-03-offhands-and-2h-anatomy.png: shields (face, dome, rim) + 2H/1H shell anatomy and combat-pose strips. UNTESTED."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys
from pathlib import Path
R5 = Path(__file__).resolve().parent
sys.path[:0] = [str(R5), _AP.fix(r'<ROOT>\tools'), str(R5.parent / 'research-weapons-craft')]
from panels import *
from rlib import info
import wlib as W
from r5_measure import ITEMS

KEYS = {k: (lab, cls, src) for k, lab, cls, src in ITEMS}
SH = ['ely', 'dfw', 'buckler', 'elidinis', 'avernic']
TWO = ['scythe', 'soulreaper', 'shadow', 'maul']
ONE = ['fang', 'rapier', 'saeldor', 'voidwaker']
C = (230, 150)


def lab(k):
    return KEYS[k][0].replace(' 2', '\n2').replace("' ", "'\n")


def shield_numbers(k):
    s = M[k]['shield']; c = M[k]['colour']; p = PZ[k]; b = p['block']
    return [f"face {s['face_w']:.0f} x {s['face_h']:.0f} u (z x y)",
            f"dome (core - rim front) {s['dome']:+.1f} u",
            f"thickness rim {s['rim_thick']:.1f} u / core {s['core_thick']:.1f} u",
            f"front relief p90 (after quadric) {s['relief_p90']:.1f} u",
            f"{c['colours']} colours, {c['regions']} regions, top5 {c['region_top5_share']:.2f}",
            f"flat panels {c['panels_2plus']} mean {c['panel_mean_area']:.0f} u2",
            f"bind thin axis {p['thin_dir']}",
            f"block {b['seq']}: plate n . front {min(b['thin_vs_front']):+.2f}..{max(b['thin_vs_front']):+.2f}",
            f"  plate n . out(+x) {min(b['thin_vs_out']):+.2f}..{max(b['thin_vs_out']):+.2f}",
            f"alpha faces {M[k]['shells']['alpha_faces']} {M[k]['shells']['alpha_values']}"]


def weapon_numbers(k):
    p = PZ[k]; a = p['attack']; s = M[k]['shells']; c = M[k]['colour']
    sp = np.array(a['tip_speed']); pk = int(sp.argmax())
    return [f"attack seq {a['seq']} ({a['frames']} frames), peak f{pk}->{(pk+1) % a['frames']}",
            f"tip speed peak {sp.max():.0f} u/frame",
            f"lead: EDGE {a['lead']['broad']:.2f}  flat {a['lead']['thin']:.2f}  axis {a['lead']['axis']:.2f}",
            f"bind head {p['head_dir'][:2]} broad {p['broad_dir'][:2]} thin {p['thin_dir']}",
            f"shells {s['shells']} (floating {s['floating']})",
            'largest shells (tris): ' + ' '.join(str(t[0]) for t in s['top_shells'][:5]),
            f"alpha faces {s['alpha_faces']} {s['alpha_values']}",
            'priorities ' + ' '.join(f'{k_}:{v}' for k_, v in sorted(s['priorities'].items())),
            f"{c['colours']} colours / {c['families']} families"]


def spec(k, slot=None):
    src = KEYS[k][2]
    return f'item:{src}'


def main():
    jobs = []
    for k in SH:
        for m in ('shadewire', 'unlit', 'regions'):
            jobs.append(bjob(k, m, [90, 8], [C[0] * 2, C[1] * 2]))
    for k in TWO + ONE:
        jobs.append(bjob(k, 'shells', [-90, 10], [C[0] * 2, C[1] * 2], explode=10, tag='-x10'))
        jobs.append(bjob(k, 'shadewire', [-35, 15], [C[0] * 2, C[1] * 2]))
    blender_batch(jobs)
    secs = []
    rows = []
    for k in SH:
        n = len(info(1156))
        blk = pose([spec(k)], 1156, [n // 2], yaw=1792, cell=(300, 330), focal=640)[0][0]
        rear = pose([spec(k)], 808, [0], yaw=1280, cell=(300, 330), focal=640)[0][0]
        side = pose([spec(k)], 808, [0], yaw=512, cell=(300, 330), focal=640)[0][0]
        bl = [Image.open(bjob(k, m, [90, 8], [C[0] * 2, C[1] * 2])['out']).convert('RGB').resize(C, Image.LANCZOS)
              for m in ('shadewire', 'unlit', 'regions')]
        cells = [fit(blk, (150, 190)), fit(rear, (150, 190)), fit(side, (150, 190)), *bl, heat_panel(k, (190, 150)),
                 sections_panel(k, fracs=(0.25, 0.5, 0.75), size=(250, 150)), text_panel(shield_numbers(k), (300, 158))]
        rows.append((lab(k), cells))
    secs.append(('A  ENDGAME OFF-HANDS / SHIELDS   (cols 1-3 client: block 1156 mid / stand rear 3/4 / stand outer side;  '
                 'Blender from +x = the face)', rows))
    for title, keys in (('B  2H ENDGAME: shells (exploded 10 u) + attack, all angles', TWO),
                        ('C  1H ENDGAME: shells + attack, all angles', ONE)):
        rows = []
        for k in keys:
            a = PZ[k]['attack']; n = a['frames']; sp = np.array(a['tip_speed']); pk = int(sp.argmax()); nx = (pk + 1) % n
            seq = a['seq']
            front = pose([spec(k)], seq, [0, pk, nx], yaw=1792, cell=(360, 380), focal=640)
            rear = pose([spec(k)], seq, [pk, nx], yaw=1024, cell=(360, 380), focal=640)
            r34 = pose([spec(k)], seq, [nx], yaw=1280, cell=(360, 380), focal=640)
            cl = [fit(front[0][0], (150, 190)), fit(front[1][0], (150, 190)), fit(front[2][0], (150, 190)),
                  fit(rear[0][0], (150, 190)), fit(rear[1][0], (150, 190)), fit(r34[0][0], (150, 190))]
            bl = [Image.open(bjob(k, 'shells', [-90, 10], [C[0] * 2, C[1] * 2], explode=10, tag='-x10')['out']).convert('RGB').resize(C, Image.LANCZOS),
                  Image.open(bjob(k, 'shadewire', [-35, 15], [C[0] * 2, C[1] * 2])['out']).convert('RGB').resize(C, Image.LANCZOS)]
            rows.append((lab(k) + f'\nattack {seq}', cl[:3] + [bl[0], bl[1]] + cl[3:] + [text_panel(weapon_numbers(k), (300, 158))]))
        secs.append((title, rows))
    cols = ['client 1', 'client 2', 'client 3', 'Blender 1', 'Blender 2', 'Blender 3', 'client 4 / map', 'client 5 /\nsections',
            'measured']
    notes = ['Shields: client = block 1156 mid frame (front 3/4), stand rear 3/4, stand outer side; Blender = flat+wire, UNLIT raw HSL, same-colour regions; heat = outer-face height (x) over z,y.',
             'Weapons (B, C): client = attack f0 / peak f / next f at front 3/4, then peak f and next f from directly behind, next f rear 3/4; Blender = shells exploded 10 u, flat+wire 3/4.',
             'lead = speed-weighted |cos| between the tip velocity and the bind broad axis (EDGE) / thin axis (flat) / long axis. Private cache-derived board. Rules from it are UNTESTED.']
    board('Endgame off-hands & 2H/1H anatomy  /  shields, shells and combat-pose orientation (rev 239)',
          'Client renders by the real client code; Blender 5.2.2 Workbench for dissection. UNTESTED until the owner judges.',
          cols, secs, OUTR / 'board-03-offhands-and-2h-anatomy.png', label_w=160, notes=notes)


if __name__ == '__main__':
    main()
