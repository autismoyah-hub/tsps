"""blueprint_check.py: measure a boss prototype against its family blueprint.  STATUS: UNTESTED.

It REPORTS where a prototype sits against the spread of the real Jagex references (dragon / monstrous / humanoid
blueprint JSON in this folder).  'inside' is not 'good' and 'outside' is not 'bad': only the owner's judgment of the
render is acceptance (AGENTS.md rule 1).  The same measurement code (n2anat.measure) produced the blueprint ranges.

Usage (venv Python 3.13, run with -I -B):
  python -I -B blueprint_check.py MODEL --family dragon|monster|humanoid [options]

MODEL formats
  *.bin                OSRS model file (native codec); --scale X,Y as in the NPC definition (default 128,128)
  *.json with V/F      sculptkit.export_json output: V already (x, h, z) game units
  *.json with v/f      a build script's raw Blender dump (polygons allowed): --axes maps it to (x, h, z), default
                       'X,Z,Y' (Blender X across, Z up, Y along the body)
Options
  --forward -z|+z|auto  which z direction the creature faces after mapping (default auto: the side holding the faces
                        tagged tooth / mouth / eye, else -z, the OSRS convention); the model is mirrored to face -z
  --regions FILE        per-face region names (JSON list, one per input face / polygon) OR rules
                        {"default": "torso", "rules": [["wing", "expr: axn > 0.4 and hn > 0.3"], ["head", "tag: tooth,eye"], ...]}
                        evaluated on face centroids: f (0 rear .. 1 front), hn (0 ground .. 1 top), xn, axn, x, h, z, tag
                        region names: dragon skull jaw horns neck torso foreleg hindleg wing tail other;
                        monster head jaw torso arm leg tail carapace weapon other; humanoid head torso arm leg weapon cape wing other
  (no --regions)        the n2seg auto template: usable for winged quadrupeds (agreement 0.69-0.80 on Vorkath, KBD,
                        Adamant, Rune); NOT reliable for monsters (median 0.43) or humanoids (0.57): a warning is printed
  --tags FILE           optional per-face material tags (sculptkit names) when the model file has none
  --blueprint FILE      default: the family's blueprint JSON beside this script
  --out DIR             writes report.md, report.json, regions.png (default: ./blueprint-check-<model stem>)
  --label TEXT          name shown in the report
Exit code 0 always (a report, not a gate).
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import argparse, json, math, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import n2anat as A   # noqa: E402
import n2seg as S    # noqa: E402

BLUEPRINT = {'dragon': 'dragon_blueprint.json', 'monster': 'monstrous_blueprint.json', 'humanoid': 'humanoid_blueprint.json'}
RULE_OF = {
    'dragon': {'tris': 'D1', 'head_share': 'D1', 'head_density': 'D1', 'wing_share': 'D1', 'hindleg_share': 'D1', 'foreleg_share': 'D1',
               'jaw_of_head': 'D2', 'gape_deg': 'D3', 'mouth_negative': 'D3', 'teeth_upper': 'D3', 'teeth_lower': 'D3',
               'head_lift': 'D5', 'head_reach': 'D5', 'neck_rise_deg': 'D5', 'neck_length_Hb': 'D5',
               'wing_top_above_head_Hb': 'D6', 'H_over_Hb': 'D6', 'wing_head_occluded_q34': 'D6', 'wing_head_occluded_front': 'D6',
               'hind_girth_Hb': 'D7', 'hind_vs_torso': 'D7', 'hind_taper': 'D7', 'fore_girth_Hb': 'D7', 'chest_pelvis': 'D8',
               'fold_crisp': 'D9', 'fold_hard': 'D9', 'crease_median_deg': 'D9', 'wing_scallops': 'D10', 'wing_tips': 'D10',
               'skins': 'D11', 'slit': 'D11'},
    'monster': {'head_free_q34': 'M1', 'head_free_side': 'M1', 'head_occluded_q34': 'M1', 'arm_top_vs_head_top_H': 'M1',
                'arm_taper': 'M2', 'arm_girth_Hb': 'M2', 'arm_dist_girth_Hb': 'M2', 'head_share': 'M3', 'head_density': 'M3',
                'dorsal_peaks': 'M4', 'dorsal_spacing_L': 'M4', 'dorsal_prominence_H': 'M4', 'torso_crisp': 'M5', 'torso_hard': 'M5',
                'skins': 'M7', 'slit': 'M7'},
    'humanoid': {'skins': 'H1', 'main_skin_share': 'H1', 'slit': 'H2', 'head_height_Hb': 'H3', 'head_free_front': 'H3',
                 'arm_girth_jumps': 'H4', 'arm_top_vs_head_top_H': 'H4', 'weapon_gap_front_H': 'H5', 'weapon_head_occluded_front': 'H5',
                 'weapon_head_occluded_q34': 'H5', 'weapon_reach_H': 'H5', 'stance_width_Hb': 'H6', 'stance_depth_Hb': 'H6',
                 'fold_hard': 'H7', 'fold_crisp': 'H7'},
}


def load_model(path, scale, axes):
    path = Path(path); tags = None
    if path.suffix.lower() == '.bin':
        sys.path.insert(0, str(HERE.parents[1] / 'research-w3a-npc-anatomy-sculpt'))
        import npc_form_audit as FA
        V, F, drawn, _ = FA.load_bin(path, scale)
        return V, F[drawn], None, list(range(int(drawn.sum()))), 'bin (drawn faces)'
    d = json.loads(path.read_text())
    if 'V' in d and 'F' in d:
        V = np.array(d['V'], float); polys = d['F']; tags = d.get('tag'); how = 'sculptkit (x, h, z)'
    elif 'v' in d and 'f' in d:
        raw = np.array(d['v'], float); polys = d['f']
        idx = {'X': 0, 'Y': 1, 'Z': 2}
        cols = []
        for a in axes.split(','):
            s = -1.0 if a.startswith('-') else 1.0
            cols.append(s * raw[:, idx[a.strip('+-').upper()]])
        V = np.stack(cols, 1); how = f'raw v/f, axes {axes} -> (x, h, z)'
    else:
        raise SystemExit('unknown JSON layout (need V/F or v/f)')
    F, src, T = [], [], []
    for i, p in enumerate(polys):
        for k in range(1, len(p) - 1):
            F.append((p[0], p[k], p[k + 1])); src.append(i)
            T.append(tags[i] if tags else None)
    return V, np.array(F, np.int64), (T if tags else None), src, how


def orient(V, F, tags, forward):
    """mirror so the creature faces -z; returns V, chosen forward."""
    if forward == 'auto':
        forward = '-z'
        if tags is not None:
            T = np.array(tags, dtype=object)
            m = np.isin(T, ('tooth', 'mouth', 'eye'))
            if m.any():
                zc = V[F[m]].mean((0, 1))[2]; used = np.unique(F); z0, z1 = V[used, 2].min(), V[used, 2].max()
                forward = '-z' if abs(zc - z0) < abs(zc - z1) else '+z'
    if forward == '+z':
        V = V.copy(); V[:, 2] *= -1; V[:, 0] *= -1        # rotate 180 deg about the vertical (keeps handedness)
    return V, forward


def regions_from(arg, V, F, src, tags, family):
    if arg is None:
        return S.template(V, F, family, tags), 'auto template (n2seg)'
    d = json.loads(Path(arg).read_text())
    if isinstance(d, list):
        return np.array([d[s] for s in src], dtype=object), f'region list {arg}'
    f, hn, axn = S.frame(V, F)
    C = V[F].mean(1); cx = np.median(C[:, 0]); used = np.unique(F); half = max(np.ptp(V[used, 0]) / 2, 1e-9)
    R = np.full(len(F), d.get('default', 'torso'), dtype=object)
    done = np.zeros(len(F), bool)
    for name, spec in d['rules']:
        if spec.startswith('tag:'):
            want = [t.strip() for t in spec[4:].split(',')]
            m = np.array([(tags[i] in want) if tags is not None else False for i in range(len(F))])
        elif spec.startswith('expr:'):
            code = compile(spec[5:].strip(), 'rule', 'eval')
            m = np.array([bool(eval(code, {'abs': abs}, dict(f=f[i], hn=hn[i], axn=axn[i], xn=(C[i, 0] - cx) / half, x=C[i, 0], h=C[i, 1],
                                                                 z=C[i, 2], tag=(tags[i] if tags is not None else None))))
                          for i in range(len(F))])
        else:
            raise SystemExit(f'bad rule spec {spec}')
        m &= ~done; R[m] = name; done |= m
    return R, f'region rules {arg}'


def compare(meas, bp, family):
    rows = []
    for q in bp['checks']:
        v = A.get_metric(meas, q['metric'])
        r = q['range']
        if v is None or r is None:
            st = 'n/a'; dist = None
        else:
            w = max(r[1] - r[0], 1e-9)
            tol = max(0.01 * w, 1e-3 * abs(v), 5e-4)     # ranges are stored rounded to 4 decimals
            if r[0] - tol <= v <= r[1] + tol: st, dist = 'inside', 0.0
            elif v < r[0]: st, dist = 'BELOW', (r[0] - v) / w
            elif v > r[1]: st, dist = 'ABOVE', (v - r[1]) / w
            else: st, dist = 'inside', 0.0
        rows.append(dict(id=q['id'], rule=RULE_OF[family].get(q['id'], ''), value=v, range=r, primary=q['primary'],
                         status=st, outside_by_range_widths=dist, why=q['why']))
    return rows


def region_png(V, F, R, out, label):
    from PIL import Image, ImageDraw, ImageFont
    sys.path.insert(0, str(HERE.parents[1] / 'research-w3a-npc-anatomy-sculpt'))
    import npc_form_audit as FA
    COL = {'skull': (235, 70, 60), 'head': (235, 70, 60), 'jaw': (255, 150, 40), 'horns': (255, 235, 70), 'neck': (150, 90, 230),
           'torso': (60, 150, 235), 'foreleg': (70, 200, 110), 'arm': (70, 200, 110), 'hindleg': (20, 130, 80), 'leg': (20, 130, 80),
           'wing': (230, 110, 200), 'tail': (150, 120, 90), 'carapace': (230, 110, 200), 'weapon': (250, 250, 250), 'cape': (150, 120, 90)}
    cell = 420; can = Image.new('RGB', (cell * 3, cell + 30), (18, 18, 22)); d = ImageDraw.Draw(can)
    _, _, _, n, _ = FA.tri_geom(V, F); nn = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rgb = np.array([COL.get(r, (90, 90, 90)) for r in R], float)
    for i, v in enumerate(('side', 'front', 'q34')):
        fid, _ = FA.zraster(V, F, FA.VIEWS[v], cell)
        lam = np.clip(0.35 + 0.65 * np.abs((nn @ FA.rot(*FA.VIEWS[v]).T)[:, 2]), 0, 1)
        img = np.zeros((cell, cell, 3), np.uint8); img[:] = (18, 18, 22); m = fid >= 0
        img[m] = np.clip(rgb[fid[m]] * lam[fid[m], None], 0, 255).astype(np.uint8)
        can.paste(Image.fromarray(img), (i * cell, 30))
    try: f = ImageFont.truetype(_AP.fix('<FONT_DIR>/segoeui.ttf'), 16)
    except OSError: f = None
    d.text((8, 6), f'{label}: regions used by blueprint_check (side / front / 3-4, orthographic)', fill=(230, 230, 230), font=f)
    can.save(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('model'); ap.add_argument('--family', required=True, choices=list(BLUEPRINT))
    ap.add_argument('--scale', default='128,128'); ap.add_argument('--axes', default='X,Z,Y'); ap.add_argument('--forward', default='auto')
    ap.add_argument('--regions'); ap.add_argument('--tags'); ap.add_argument('--blueprint'); ap.add_argument('--out'); ap.add_argument('--label')
    a = ap.parse_args(argv)
    V, F, tags, src, how = load_model(a.model, tuple(int(x) for x in a.scale.split(',')), a.axes)
    if a.tags:
        t = json.loads(Path(a.tags).read_text()); tags = [t[s] for s in src]
    V, fwd = orient(V, F, tags, a.forward)
    R, rhow = regions_from(a.regions, V, F, src, tags, a.family)
    bp = json.loads(Path(a.blueprint or HERE / BLUEPRINT[a.family]).read_text())
    meas = A.measure(V, F, R, a.family)
    rows = compare(meas, bp, a.family)
    label = a.label or Path(a.model).stem
    out = Path(a.out or f'blueprint-check-{Path(a.model).stem}'); out.mkdir(parents=True, exist_ok=True)
    warn = []
    if a.regions is None and a.family != 'dragon':
        warn.append(f'AUTO REGIONS ON A {a.family.upper()}: the template agrees with hand regions only ~0.4-0.6 on real bosses; '
                    'give --regions for numbers you can trust.')
    if a.regions is None and a.family == 'dragon':
        warn.append('auto regions: template agreement 0.69-0.80 on the real winged quadrupeds; check regions.png before trusting '
                    'head / neck / tail numbers.')
    rep = dict(status='UNTESTED report, not acceptance', label=label, model=str(a.model), loaded_as=how, forward=fwd,
               regions=rhow, family=a.family, blueprint=bp.get('for_build'), warnings=warn,
               region_counts={r: int((R == r).sum()) for r in sorted(set(R.tolist()))}, checks=rows, measure=meas)
    (out / 'report.json').write_text(json.dumps(rep, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o)))
    fmt = lambda x: '-' if x is None else (f'{x:.3f}' if isinstance(x, float) else str(x))
    L = [f'# blueprint_check: {label}  ({a.family}; UNTESTED, a report, not acceptance)', '',
         f'- model: `{a.model}` loaded as {how}; facing {fwd}; regions: {rhow}', f'- blueprint: {bp.get("for_build")}',
         f'- triangles {meas["tris"]}; regions ' + ', '.join(f'{r} {n}' for r, n in rep['region_counts'].items())]
    L += [f'- **WARNING** {w}' for w in warn]
    n_out = sum(r['status'] in ('BELOW', 'ABOVE') for r in rows)
    L += ['', f'{n_out} of {sum(r["status"] != "n/a" for r in rows)} measured checks fall outside the span of the real references.', '',
          '| check | rule | value | real range | primary | status | why |', '|---|---|---|---|---|---|---|']
    for r in rows:
        rg = '-' if r['range'] is None else f'{fmt(r["range"][0])} to {fmt(r["range"][1])}'
        st = r['status'] if r['status'] in ('inside', 'n/a') else f"**{r['status']}** ({r['outside_by_range_widths']:.2f} w)"
        L.append(f"| {r['id']} | {r['rule']} | {fmt(r['value'])} | {rg} | {fmt(r['primary'])} | {st} | {r['why']} |")
    L += ['', 'Rules referenced (from the blueprint, all UNTESTED):', '']
    used = sorted({r['rule'] for r in rows if r['rule'] and r['status'] in ('BELOW', 'ABOVE')})
    for ru in bp.get('rules', []):
        if ru['id'] in used: L.append(f"- **{ru['id']}** {ru['rule']}")
    (out / 'report.md').write_text('\n'.join(L), encoding='utf-8')
    try:
        region_png(V, F, R, out / 'regions.png', label)
    except Exception as ex:   # noqa: BLE001
        print('region map failed:', ex)
    print('\n'.join(L))
    print(f'\nwritten: {out / "report.md"}, {out / "report.json"}, {out / "regions.png"}')


if __name__ == '__main__':
    main()
