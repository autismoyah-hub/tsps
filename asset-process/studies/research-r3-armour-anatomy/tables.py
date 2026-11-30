"""tables.py: data/anatomy.json + silhouette.json + parts.json -> data/tables.md (markdown tables used in the docs)."""
import json, pathlib
H = pathlib.Path(__file__).resolve().parent
A = json.loads((H / 'data/anatomy.json').read_text()); S = json.loads((H / 'data/silhouette.json').read_text())
P = json.loads((H / 'data/parts.json').read_text())
out = ['## Helms (worn male; game units u)', '',
       '| helm | tris | colours | parts | w170 / w182 (jaw) | d194 / dmax (crown) | facets (<10 deg) mean u2 / top-5 share | black seen from front u2 | visor recess u | brow step median / max u | faces above y197: root x*z u, rise |',
       '|---|---|---|---|---|---|---|---|---|---|---|']
for k in ['torva', 'oathplate', 'justiciar', 'inquisitor', 'masori', 'faceguard', 'serpentine', 'v5', 'warhelm', 'umbralC', 'proof']:
    a, s = A[k], S[k]; p = s['profile']
    hr = a['horns']
    horn = f"{hr['root']['wx']}x{hr['root']['wz']}, {hr['rise']}" if hr.get('root') else '-'
    fd = a['frontdepth']
    out.append(f"| {k} | {a['faces']} | {a['colour']['colours']} | {a['components']} | {p['170']['w']}/{p['182']['w']} = {p['170']['w']/p['182']['w']:.2f} | "
               f"{p['194']['d']}/{s['d_max']} = {p['194']['d']/s['d_max']:.2f} | {a['plates']['mean_area']} / {a['plates']['top5_share']} | {fd['dark_px']/16:.0f} | "
               f"{fd['visor_recess']:+.2f} | {fd['brow_overhang_4u']:.1f} / {fd['brow_overhang_max']:.1f} | {horn} |")
out += ['', '## Back gear', '', '| item | tris | colours | welded parts | facets mean u2 / top-5 | soft folds <20 deg | hard >=60 deg |', '|---|---|---|---|---|---|---|']
for k in ['dizana', 'ava', 'infernal', 'masoriasm', 'quiver4']:
    a = A[k]
    out.append(f"| {k} | {a['faces']} | {a['colour']['colours']} | {len(P[k]['components'])} | {a['plates']['mean_area']} / {a['plates']['top5_share']} | {a['folds']['soft_lt20']} | {a['folds']['hard_ge60']} |")
out += ['', '## Body / legs', '', '| piece | tris | colours | welded parts (tris, height span) | width profile |', '|---|---|---|---|---|']
for k in ['torva_body', 'just_body', 'oath_body', 'v5body', 'torva_legs', 'just_legs', 'oath_legs', 'v5legs']:
    a = A[k]; b = P[k]['bands']
    parts = '; '.join(f"{c['faces']}t y{c['lo'][1]:.0f}-{c['hi'][1]:.0f} x{c['lo'][0]:.0f}..{c['hi'][0]:.0f}" for c in P[k]['components'][:6])
    if 'body' in k:
        ws = {int(y): v['w'] for y, v in b.items()}
        sh = max(ws[y] for y in ws if 140 <= y <= 156); wa = min(ws[y] for y in ws if 118 <= y <= 128)
        prof = f"shoulder {sh:.0f} / waist {wa:.0f} = {wa/sh:.2f}"
    else:
        fz = {int(y): v['front_z'] for y, v in b.items() if v['front_z'] is not None}; ws = {int(y): v['w'] for y, v in b.items()}
        knee = min(fz[y] for y in fz if 50 <= y <= 64); shin = max(fz[y] for y in fz if 30 <= y <= 46)
        prof = f"knee front ahead of shin front up to {shin-knee:.1f}; max thigh/tasset width {max(ws[y] for y in ws if 70 <= y <= 100):.0f}"
    out.append(f"| {k} | {a['faces']} | {a['colour']['colours']} | {parts} | {prof} |")
(H / 'data/tables.md').write_text('\n'.join(out) + '\n')
print('\n'.join(out))
