"""envcheck.py: environment preflight for an exported scenery model, against the 20 measured real models.  UNTESTED.

    P envcheck.py MODEL.bin --kind arch|animated|organic --tiles 2 [--tiles-z 2] [--loc X.loc | --ambient A --contrast C]
                  [--json OUT.json]
    P envcheck.py --real ID --kind KIND            the same report for a real cache object (calibration)
    P envcheck.py --calibrate                      every study model through its own kind's checks -> data/envcheck-calibration.txt

Each row: value, the real band of the kind (min .. max over the measured models, median in brackets), status.
  OK    inside the real band          LOOK  outside it: look at the render (not a verdict)
  FAIL  a hard fault: base not on the floor (shape-10 scenery), duplicate positions, zero-area triangles, alpha 254/255
        faces (the client hides them), a textured face with no reason given (no study model uses a texture)
The ambient/contrast advice searches the definition's two bytes for the lit value (client light, location_merge.rs:
64 + ambient, 768 + 5 x contrast, light -50,-10,-50) closest to the kind's median lit L p50 and lit span, inside the
kind's measured ambient/contrast range. A model inside every band is not good, only not unusual. Nothing here is the
owner's judgment.
"""
import argparse
import json
import pathlib
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
TF = HERE.parents[1]
sys.path[:0] = [str(HERE), str(TF / 'tools')]
import env_study as S
import craftgeo as G
import osrscache as OC

ROWS = [  # key, label, hard?
    ('footprint_fill', 'footprint fill (share of size x 128^2 covered)'),
    ('overhang', 'overhang outside the footprint'),
    ('height_ratio', 'height / tile width'),
    ('tris_per_tile', 'triangles per tile'),
    ('flat_share', 'flat-shaded face share'),
    ('folds_all.planar', 'planar edge share (< 8 deg)'),
    ('folds_all.firm', 'firm folds 30-50 deg'),
    ('folds_all.concave', 'concave folds <= -30 deg (carving)'),
    ('broad_plane_share', 'broad planes (coplanar regions >= 4 tris)'),
    ('paint.main_family.span', 'main material painted ramp p10..p90'),
    ('paint.main_family.tones', 'main material tones'),
    ('paint.flat_change_share', 'paint change inside flat areas'),
    ('translucent_area_share', 'translucent area share'),
    ('light.lit_L_p50', 'lit L p50 (client light, this def)'),
    ('light.lit_span', 'lit L span p10..p90'),
    ('light.r2_light', 'lit variance from the engine light'),
]


def measure_bin(path, tiles, ambient, contrast):
    m = OC.decode_model(pathlib.Path(path).read_bytes())
    m = dict(m, vertices=[list(v) for v in m['vertices']])
    n = len(m['faces'])
    for k, d in (('colors', 0), ('alpha', 0), ('render_types', 0), ('face_textures', -1), ('priorities', 0)):
        if not m.get(k):
            m[k] = [d] * n
    g = G.from_cache(dict(vertices=[tuple(v) for v in m['vertices']], faces=m['faces'], colors=m['colors'],
                          face_textures=m['face_textures'], alpha=m['alpha'], render_types=m['render_types']),
                     keep_translucent=True)
    V, Fall = g['V'], g['F']
    alpha = g['alpha']; rt = np.array(m['render_types'])
    drawn = g['keep']; opaque = drawn & (alpha == 0)
    _, _, aa = G.face_frame(V, Fall)
    trans = drawn & (alpha > 0)
    row = dict(faces_all=n, ambient=ambient, contrast=contrast,
               translucent_area_share=round(float(aa[trans].sum() / max(aa[drawn].sum(), 1e-9)), 3),
               alpha_values=sorted(set(int(x) for x in alpha[trans])),
               hidden_alpha=int(((np.array(m['alpha']) >= 254)).sum()),
               duplicates=len(m['vertices']) - len({tuple(v) for v in m['vertices']}),
               priorities=sorted(set(int(p) for p in m['priorities'])))
    row.update(S.geometry(V, Fall[drawn], g['colors'][drawn], tiles, (rt[drawn] & 1) == 1))
    F = Fall[opaque]
    row['paint'] = S.paint(V, F, g['colors'][opaque], g['textures'][opaque], alpha[opaque]) if opaque.any() else \
        S.paint(V, Fall[drawn], g['colors'][drawn], g['textures'][drawn], alpha[drawn])
    Vc = np.array(m['vertices'], float); Fc = np.array(m['faces'], int)
    sel = (opaque if opaque.any() else drawn) & (g['textures'] < 0)
    row['light'] = S.lit(Vc, Fc[sel], rt[sel], g['colors'][sel], aa[sel], ambient, contrast)
    row['_lit_inputs'] = (Vc, Fc[sel], rt[sel], g['colors'][sel], aa[sel])
    return row


def advise(row, band, kind):
    Vc, F, rt, col, area = row['_lit_inputs']
    tgt_p50 = band['light.lit_L_p50']['median']; tgt_span = band['light.lit_span']['median']
    a0, a1 = band['ambient']['min'], band['ambient']['max']
    c0, c1 = band['contrast']['min'], band['contrast']['max']
    best = None
    for a in range(int(a0), int(a1) + 1, 5):
        for c in range(int(c0), int(c1) + 1, 5):
            li = S.lit(Vc, F, rt, col, area, a, c)
            score = abs(li['lit_L_p50'] - tgt_p50) / 10 + abs(li['lit_span'] - tgt_span) / 20
            if best is None or score < best[0]:
                best = (score, a, c, li)
    _, a, c, li = best
    return dict(ambient=a, contrast=c, lit_L_p50=li['lit_L_p50'], lit_span=li['lit_span'],
                target=dict(lit_L_p50=tgt_p50, lit_span=tgt_span), searched=dict(ambient=[a0, a1], contrast=[c0, c1]))


def report(row, kind, title, reason_texture=False):
    bands = json.loads((HERE / 'data/bands.json').read_text())
    band = bands[kind]
    out = []

    def add(name, value, bandtxt, status):
        out.append(dict(check=name, value=value, band=bandtxt, status=status))
    # real: 17 of 20 at exactly 0; Prifddinas tree -3, ore crystal -1 (sunk into the ground), Yama's portal -30.
    # gate.py original-object still demands 0 for our shape-10 originals; floating above the floor is the hard fault.
    b0 = row['base']
    add('base height (lowest y)', b0, '0; real organic sinks to -3 (Yama portal -30); gate needs 0',
        'FAIL' if b0 > 0.5 else ('OK' if b0 >= -4 else 'LOOK'))
    if 'duplicates' in row:
        add('duplicate vertex positions', row['duplicates'], '0 (real: 0 of 13 checked)', 'OK' if row['duplicates'] == 0 else 'FAIL')
    add('faces with alpha 254/255', row.get('hidden_alpha', 0), '0', 'OK' if not row.get('hidden_alpha') else 'FAIL')
    tex = row['paint']['textured_share']
    add('textured area share', tex, '0 (no study model uses a texture)',
        'OK' if tex == 0 else ('LOOK' if reason_texture else 'FAIL'))
    for key, label in ROWS:
        v = S.get(row, key)
        b = band.get(key)
        if v is None or b is None:
            add(label, v, 'n/a', 'INFO'); continue
        st = 'OK' if b['min'] - 1e-9 <= v <= b['max'] + 1e-9 else 'LOOK'
        add(label, round(float(v), 3), f"{b['min']:.3g} .. {b['max']:.3g} (median {b['median']:.3g}, n {b['n']})", st)
    for key in ('ambient', 'contrast'):
        b = band[key]; v = row[key]
        add(f'definition {key} (stored)', v, f"{b['min']:.3g} .. {b['max']:.3g} (median {b['median']:.3g})",
            'OK' if b['min'] <= v <= b['max'] else 'LOOK')
    if kind == 'animated' and row['translucent_area_share'] == 0:
        out.append(dict(check='translucent faces', value=0, band='all 6 real set-pieces use alpha (40-245)', status='LOOK'))
    adv = advise(row, band, kind) if '_lit_inputs' in row else None
    print(f'ENVCHECK {title}  (kind {kind})')
    for r in out:
        print(f"  {r['status']:5s} {r['check']:48s} {str(r['value']):12s} {r['band']}")
    if adv:
        print(f"  ADVICE ambient {adv['ambient']} contrast {adv['contrast']} -> lit L p50 {adv['lit_L_p50']} span {adv['lit_span']}"
              f" (kind median {adv['target']['lit_L_p50']} / {adv['target']['lit_span']}; current {row['light']['lit_L_p50']} / {row['light']['lit_span']})")
    nf = sum(r['status'] == 'FAIL' for r in out); nl = sum(r['status'] == 'LOOK' for r in out)
    print(f'  => {nf} FAIL, {nl} LOOK' + ('' if nf else '  (no hard fault; still only ready to SHOW)'))
    return out, adv


def read_loc(path):
    kv = dict(l.split('=', 1) for l in pathlib.Path(path).read_text().splitlines() if '=' in l and not l.startswith('#'))
    return int(kv.get('ambient', 0)), int(kv.get('contrast', 0))


def calibrate():
    rows = json.loads((HERE / 'data/study.json').read_text())
    lines = ['envcheck on every study model against its own kind (the bands are made from these models, so every '
             'value is inside min..max by construction; this run checks the code path and the FAIL rules):']
    for r in rows:
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            out, _ = report(dict(r), r['category'], f"real {r['id']}")
        nf = sum(x['status'] == 'FAIL' for x in out); nl = sum(x['status'] == 'LOOK' for x in out)
        why = '; '.join(f"{x['check']}={x['value']}" for x in out if x['status'] != 'OK' and x['status'] != 'INFO')
        lines.append(f"{r['id']:6d} {r['category']:9s} {r['symbol'][:34]:34s} FAIL {nf} LOOK {nl}  {why}")
    txt = '\n'.join(lines) + '\n'
    (HERE / 'data/envcheck-calibration.txt').write_text(txt, encoding='utf-8')
    print(txt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('model', nargs='?')
    ap.add_argument('--kind', choices=('arch', 'animated', 'organic'))
    ap.add_argument('--tiles', type=int, default=1); ap.add_argument('--tiles-z', type=int)
    ap.add_argument('--loc'); ap.add_argument('--ambient', type=int, default=0); ap.add_argument('--contrast', type=int, default=0)
    ap.add_argument('--real', type=int); ap.add_argument('--calibrate', action='store_true')
    ap.add_argument('--texture-reason', action='store_true', help='a texture is deliberate: report LOOK, not FAIL')
    ap.add_argument('--json')
    a = ap.parse_args()
    if a.calibrate:
        return calibrate()
    if a.real:
        row = S.measure_one(a.real, a.kind, 'real')
        out, adv = report(row, a.kind, f'real {a.real}')
    else:
        amb, con = read_loc(a.loc) if a.loc else (a.ambient, a.contrast)
        row = measure_bin(a.model, [a.tiles, a.tiles_z or a.tiles], amb, con)
        out, adv = report(row, a.kind, a.model, a.texture_reason)
        row.pop('_lit_inputs', None)
    if a.json:
        row.pop('_lit_inputs', None)
        pathlib.Path(a.json).write_text(json.dumps(dict(rows=out, advice=adv, measures=row), indent=1, default=str))
    sys.exit(1 if any(r['status'] == 'FAIL' for r in out) else 0)


if __name__ == '__main__':
    main()
