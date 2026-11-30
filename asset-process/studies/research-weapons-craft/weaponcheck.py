"""weaponcheck.py: preflight for a WORN weapon or off-hand model (and its ground model) against 17 real endgame items.

usage (P = <PYTHON> -I -B):
  P weaponcheck.py WORN --class bow|2h|1h|shield [--ground GROUND] [--female FEMALE_WORN] [--grey] [--json OUT.json]
  WORN / GROUND / FEMALE_WORN: a model file (.bin, the cache model encoding our exporter writes) or item:ID /
  ground:ID / item:ID@female for a real item.
Exit 0 = no FAIL (WARN lines are for the author to read); 1 = at least one FAIL; 2 = usage error.

A PASS here means the model is READY TO SHOW, never that it is good. Every band below is the measured range of the
real study set (data/weapons.json, weapons_study.py measure) plus a stated margin; the RULES are UNTESTED until the
owner judges an asset made with them.

Coordinates as the cache: the figure's right is -x, up is -y, front is -z. The bind pose is the stand-less pose the
client merges the item in; the hands are the standard male hands kit (model 176): label 27 (right) at
(-30.8, 96.3, 0.7) and 28 (left) at (30.8, 96.3, 0.7) in (x, up, z).
"""
import argparse, json, sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import wlib as W                         # noqa: E402
from weapons_study import geometry, surface, ground_measure, female_compare, oriented_axis   # noqa: E402

# ------------------------------------------------------------------------------------------ measured bands
# (real min, real max) over the class in data/weapons.json; PASS window = real range widened by the margin noted.
REAL = {
    'length':      {'bow': (128, 209), '2h': (151, 301), '1h': (128, 155), 'shield': (54, 138)},
    'faces':       {'bow': (272, 420), '2h': (262, 788), '1h': (94, 262), 'shield': (116, 432)},
    'grip_near':   {'bow': (0.49, 0.50), '2h': (0.17, 0.50), '1h': (0.13, 0.17), 'shield': (0.26, 0.49)},
    'members_p10': {'bow': (2.0, 11.9), '2h': (4.6, 5.9), '1h': (2.2, 6.0), 'shield': (1.7, 9.5)},
}
LABELS = {  # allowed vertex-label sets -> the face label real items pair with them
    'weapon': [({50}, {29}), ({27}, {15}), ({27, 50, 70}, {15, 29})],
    'shield': [({161}, {55}), ({28}, {16})],
}
HAND = {'bow': 27, '2h': 27, '1h': 27, 'shield': 28}


class Report:
    def __init__(self):
        self.rows = []

    def add(self, cid, level, measured, band, msg):
        self.rows.append(dict(check=cid, level=level, measured=measured, real=band, note=msg))

    def worst(self):
        return 'FAIL' if any(r['level'] == 'FAIL' for r in self.rows) else (
            'WARN' if any(r['level'] == 'WARN' for r in self.rows) else 'PASS')

    def text(self):
        out = []
        for r in self.rows:
            out.append(f"{r['level']:4s}  {r['check']:22s} {str(r['measured'])[:44]:44s} real {str(r['real'])[:34]:34s} {r['note']}")
        return '\n'.join(out)


def band(x, lo, hi, warn_margin, fail_margin, rel=True):
    """PASS inside [lo, hi] widened by warn_margin; WARN up to fail_margin; FAIL beyond (margins relative if rel)."""
    wl, wh = (lo * (1 - warn_margin), hi * (1 + warn_margin)) if rel else (lo - warn_margin, hi + warn_margin)
    fl, fh = (lo * (1 - fail_margin), hi * (1 + fail_margin)) if rel else (lo - fail_margin, hi + fail_margin)
    if wl <= x <= wh:
        return 'PASS'
    return 'WARN' if fl <= x <= fh else 'FAIL'


def check(worn_spec, cls, ground_spec=None, female_spec=None, grey=False):
    R = Report()
    m = W.load(worn_spec)
    if m is None:
        raise SystemExit(f'{worn_spec}: no model')
    A = W.arrays(m)
    nv, nf = len(A['V']), len(A['F'])
    kind = 'shield' if cls == 'shield' else 'weapon'

    # 1 LABELS ---------------------------------------------------------------------------------------------
    vl = set(np.unique(A['vskin']).tolist()); fl = set(np.unique(A['fskin']).tolist())
    unl = int((A['vskin'] == 0).sum())
    ok = [(v, f) for v, f in LABELS[kind] if vl <= v]
    if unl:
        R.add('labels.all_labelled', 'FAIL', f'{unl} of {nv} vertices label 0', 'every vertex labelled',
              'unlabelled vertices join the skeleton pivots and deform the wearer (FINDINGS 18)')
    if not ok:
        other = 'shield' if kind == 'weapon' else 'weapon'
        wrong = any(vl <= v for v, _ in LABELS[other])
        R.add('labels.scheme', 'FAIL', f'vertex labels {sorted(vl)}', [sorted(v) for v, _ in LABELS[kind]],
              f'these are {other} labels: the model will follow the wrong hand' if wrong else 'not a real scheme for this class')
    else:
        R.add('labels.scheme', 'PASS', f'vertex labels {sorted(vl)}', [sorted(v) for v, _ in LABELS[kind]], '')
        want_f = set().union(*[f for _, f in ok])
        lvl = 'PASS' if fl <= want_f else 'WARN'
        R.add('labels.face', lvl, f'face labels {sorted(fl)}', sorted(want_f),
              '' if lvl == 'PASS' else 'real items pair these vertex labels with these face labels (alpha groups)')

    # 2 PRIORITY -------------------------------------------------------------------------------------------
    opaque = A['alpha'] == 0
    bad = int((A['prio'][opaque] != 10).sum())
    R.add('priority.opaque', 'FAIL' if bad else 'PASS', f'{bad} opaque faces not priority 10', 'all 10 (17 of 17)',
          'priority 4 painted hilts over the body in the faithful drawing (FINDINGS 26 Nov)' if bad else '')
    ap = sorted(set(A['prio'][~opaque].tolist()))
    if ap:
        lvl = 'PASS' if set(ap) <= {4, 10, 11} else 'WARN'
        R.add('priority.alpha', lvl, f'alpha-face priorities {ap}', '10; 11 glow over (Shadow); 4 inner (Saeldor)', '')

    # 3 GRIP -----------------------------------------------------------------------------------------------
    geo, _ = geometry(A, cls)
    want = HAND[cls]
    if geo['hand_label_nearest'] != want:
        R.add('grip.hand', 'FAIL', f"nearest hand label {geo['hand_label_nearest']}", f'{want}',
              'the model sits at the other hand in the bind pose')
    else:
        R.add('grip.hand', 'PASS', f"hand {want}", f'{want}', '')
    d = geo['hand_to_surface']
    lvl = 'PASS' if d <= 10 else ('WARN' if d <= 18 else 'FAIL')
    R.add('grip.contact', lvl, f'hand centroid to surface {d:.1f} u', '0.1-7.0 u', '' if lvl == 'PASS' else 'the grip floats off the hand')
    is_plate = cls == 'shield' and geo['width'] / max(geo['length'], 1e-9) > 0.45
    if not is_plate:
        d2 = geo['hand_to_axis']
        lvl = 'PASS' if d2 <= 12 else ('WARN' if d2 <= 20 else 'FAIL')
        R.add('grip.axis_through_hand', lvl, f'hand to long axis {d2:.1f} u', '0.2-10.3 u (bows <= 10.3)',
              '' if lvl == 'PASS' else 'the shaft does not pass through the fist')
        near = min(geo['grip_frac_from_butt'], 1 - geo['grip_frac_from_butt'])
        lo, hi = REAL['grip_near'][cls]
        lvl = band(near, lo, hi, 0.08, 0.20, rel=False)
        R.add('grip.station', lvl, f'grip {near:.2f} of length from the near end', f'{lo}-{hi}',
              {'bow': 'bows are held at mid-length', '2h': '', '1h': 'one-handers are held at the pommel end',
               'shield': ''}[cls] if lvl != 'PASS' else '')
    else:
        out = geo['centre_outboard_of_hand']
        lvl = 'PASS' if -5 <= out <= 22 else ('WARN' if -10 <= out <= 30 else 'FAIL')
        R.add('grip.plate_outboard', lvl, f'plate centre {out:.1f} u outboard of the hand', '5.8-16.8 u', '')
        gap = geo['inner_face_gap']
        lvl = 'PASS' if gap <= 0 else ('WARN' if gap <= 4 else 'FAIL')
        R.add('grip.plate_wraps_arm', lvl, f'inner face {gap:+.1f} u from hand x', '-4.8 to -8.8 u (inside)',
              '' if lvl == 'PASS' else 'a gap between forearm and shield shows daylight')

    # 4 BIND ORIENTATION -----------------------------------------------------------------------------------
    if not is_plate:
        el = geo['axis_elevation_deg']
        lvl = 'PASS' if el <= 30 else ('WARN' if el <= 45 else 'FAIL')
        R.add('bind.axis_level', lvl, f'long axis {el:.1f} deg from horizontal', '0-28.4 deg', '' if lvl == 'PASS' else
              'real weapons lie level in the hanging hand at bind; the animations raise them')
        ax = np.array(geo['axis']); hz = np.hypot(ax[0], ax[2])
        az = float(np.degrees(np.arctan2(abs(ax[0]), abs(ax[2])))) if hz > 1e-6 else 0.0
        lvl = 'PASS' if az <= 15 else ('WARN' if az <= 30 else 'FAIL')
        R.add('bind.axis_front_back', lvl, f'{az:.1f} deg off the front-back axis', '0-1.2 deg', '' if lvl == 'PASS' else
              'the weapon must point forward (-z) / back along the body side')
    else:
        n = np.array(geo['face_normal'])
        a = W.angle_deg(n, np.array([1.0, 0, 0]))
        lvl = 'PASS' if a <= 20 else ('WARN' if a <= 35 else 'FAIL')
        R.add('bind.plate_faces_out', lvl, f'plate normal {a:.1f} deg from +x', '0-2 deg', '' if lvl == 'PASS' else
              'the shield face must face outward (+x) from the left arm')

    # 5 SPAN, FACES ----------------------------------------------------------------------------------------
    lo, hi = REAL['length'][cls]
    R.add('span.length', band(geo['length'], lo, hi, 0.12, 0.5), f"{geo['length']:.0f} u", f'{lo}-{hi} u', '')
    lo, hi = REAL['faces'][cls]
    lvl = 'PASS' if lo * 0.5 <= nf <= hi * 1.5 else 'WARN'
    R.add('budget.faces', lvl, f'{nf} faces', f'{lo}-{hi}', '')

    # 6 MEMBERS --------------------------------------------------------------------------------------------
    p10 = geo['members']['broad_p10']
    lvl = 'PASS' if p10 >= 2.5 else ('WARN' if p10 >= 1.5 else 'FAIL')
    lo, hi = REAL['members_p10'][cls]
    R.add('members.p10_cross_section', lvl, f'{p10:.1f} u = {p10 / W.UNITS_PER_PX_1X:.2f} px at 1x', f'{lo}-{hi} u',
          '' if lvl == 'PASS' else 'members this thin break into dotted pixels; real thinnest p10 is 1.7 u (Avernic)')
    if is_plate:
        T = geo['thickness']
        lvl = 'PASS' if T >= 12 else ('WARN' if T >= 6 else 'FAIL')
        R.add('members.plate_thickness', lvl, f'plate depth {T:.1f} u', '20.0-36.0 u (Avernic 14.1)',
              '' if lvl == 'PASS' else 'a paper-thin plate reads as a line edge-on')
    thin = [s for s in geo['thin_long_shells'] if s['W'] < 1.5]
    if thin:
        R.add('members.ribbon_width', 'FAIL', f"{len(thin)} long shell(s) narrower than 1.5 u", 'Venator string 2.0 u wide',
              'a string / chain narrower than the real 2-unit ribbon')

    # 7 SURFACE / PAINT ------------------------------------------------------------------------------------
    S = surface(A)
    P = S['paint']
    opaque_share = 1 - S['alpha_share']
    main = P['main_material']
    if grey:
        R.add('paint(skipped)', 'INFO', 'grey Stage 2 model', '', 'paint rows skipped (--grey)')
    if main and opaque_share >= 0.5 and not grey:
        span = main['L_p90'] - main['L_p10']
        t = main['tones']
        lvl = 'FAIL' if t <= 2 else ('WARN' if t == 3 or span < 10 else 'PASS')
        R.add('paint.main_tones', lvl, f"main h{main['hue']} s{main['sat']} ({main['area_share']:.0%}): {t} tones, p10-p90 {span:.0f} L",
              'main 4-11 tones (Venator 3), 10-86 L',
              {'FAIL': 'flat, unpainted main surface (Quiver v3 "lazy paint")', 'WARN': 'thin ramp', 'PASS': ''}[lvl])
    wc = P['within_change_share']
    if opaque_share >= 0.5 and wc is not None and not grey:
        lvl = 'PASS' if wc >= 0.08 else ('WARN' if wc >= 0.05 else 'FAIL')
        R.add('paint.within_change', lvl, f'{wc:.2f} of same-material edge length', '0.09-0.40 (opaque items)',
              '' if lvl == 'PASS' else 'paint does not vary inside materials')
    fc = P['flat_change_share']
    R.add('paint.flat_change(info)', 'INFO', 'n/a' if fc is None else f'{fc:.2f}', '0.00-0.31 (median 0.12)',
          'reported only: does not separate on weapons')
    if S['alpha_share'] > 0:
        vals = [int(k) for k in S['alpha_values']]
        lvl = 'PASS' if all(60 <= v <= 160 for v in vals) else 'WARN'
        R.add('paint.alpha_values', lvl, f'alpha {vals} on {S["alpha_share"]:.0%}', '75, 100, 130, 140, 150', '')
    R.add('paint.colours(info)', 'INFO', P['colours'], '3-16', '')
    R.add('paint.flat_shaded(info)', 'INFO', f"{S['flat_share']:.2f}", '0 opaque metal; 0.84-0.88 crystal', '')

    # 8 GROUND ---------------------------------------------------------------------------------------------
    gm = None
    if ground_spec:
        Ag = W.arrays(W.load(ground_spec))
        gm = ground_measure(Ag, A, geo)
        lvl = 'PASS' if gm['long_axis_elevation_deg'] <= 8 else ('WARN' if gm['long_axis_elevation_deg'] <= 15 else 'FAIL')
        R.add('ground.lies_flat', lvl, f"long axis {gm['long_axis_elevation_deg']:.1f} deg", '0-5.2 deg',
              '' if lvl == 'PASS' else 'real ground models lie flat; tilt reads as floating')
        if gm['width'] / max(gm['thickness'], 1e-9) > 1.6:
            t = gm['thin_axis_from_vertical_deg']
            lvl = 'PASS' if t <= 12 else ('WARN' if t <= 25 else 'FAIL')
            R.add('ground.thin_axis_up', lvl, f'{t:.1f} deg', '0-6 deg (round Shadow excepted)', '')
        lvl = 'PASS' if -16 <= gm['bottom'] <= 26 else 'WARN'
        R.add('ground.bottom', lvl, f"lowest point {gm['bottom']:.0f} u", '-15 to +25 u', '')
        r = gm['length_ratio_to_worn']
        lvl = 'PASS' if 0.45 <= r <= 1.35 else 'WARN'
        R.add('ground.size_vs_worn', lvl, f'{r:.2f} x worn length', '0.55-1.20', '')
        lab = set(int(k) for k in gm['labels'])
        R.add('ground.labels', 'PASS' if lab <= {0} else 'WARN', f'labels {sorted(lab)}', 'none (all 0)',
              '' if lab <= {0} else 'inventory/ground models carry no labels')

    # 9 FEMALE ---------------------------------------------------------------------------------------------
    fm = None
    if female_spec:
        Af = W.arrays(W.load(female_spec))
        fm = female_compare(A, Af)
        if fm['same_vertex_count']:
            dx, dy, dz = fm['per_vertex_delta_median']
            inward = dx if cls != 'shield' else -dx
            ok = 0 <= inward <= 8 and -9 <= dy <= 0
            R.add('female.offset', 'PASS' if ok else 'WARN', f'median move ({dx:+.0f}, {dy:+.0f}, {dz:+.0f})',
                  'inward 0-8, down 0-8 (or identical + item offset 6)', '')
        else:
            R.add('female.offset', 'WARN', 'different vertex count', 'real: same vertices, moved', '')
    return R, dict(worn=geo, surface={k: v for k, v in S.items()}, ground=gm, female=fm)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('worn')
    ap.add_argument('--class', dest='cls', required=True, choices=['bow', '2h', '1h', 'shield'])
    ap.add_argument('--ground'); ap.add_argument('--female'); ap.add_argument('--json')
    ap.add_argument('--grey', action='store_true', help='Stage 2 grey model: skip the paint rows')
    a = ap.parse_args()
    R, detail = check(a.worn, a.cls, a.ground, a.female, a.grey)
    print(f'weaponcheck {a.worn} --class {a.cls}' + (f' --ground {a.ground}' if a.ground else ''))
    print(R.text())
    v = R.worst()
    print(f'VERDICT {v}  (PASS/WARN = ready to show beside the real reference; never "accepted")')
    if a.json:
        Path(a.json).write_text(json.dumps(dict(verdict=v, rows=R.rows, detail=detail), indent=1, default=float))
    sys.exit(1 if v == 'FAIL' else 0)


if __name__ == '__main__':
    main()
