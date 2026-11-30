"""armourcheck.py: preflight a helm / body / legs piece against measured revision-239 end-game bands.  A GUARD, NOT A JUDGE.

usage:  P armourcheck.py WORN.bin --slot helm|body|legs [--ground GROUND.bin] [--female FEMALE.bin]
                         [--pair OTHER.bin] [--json OUT.json] [--quiet]
        P armourcheck.py --calibrate        run every real and judged helm / set through the checker -> data/calibration.md

WORN.bin is our male worn model (worn space, as tools/blender_export.py writes it). --pair is the other half of a
body/legs set (seam and priority checks). P = <PYTHON> -I -B

Line kinds:
  FAIL  hygiene every real piece measured obeys (vertex labels outside the real slot's set, priorities outside the
        real slot's set, faces that cannot draw, ground model not on the floor). Exit code 1.
  LOOK  outside the measured band of the real pieces. NOT a defect by itself: Umbral C was inside nearly every band
        and still failed; HELM2, HELM3 and this study's pre-registered test (data/test.md, 0 of 9) found no number
        that predicts the owner's verdict on a helm. A LOOK line says: render it beside the reference and decide.
  NOTE  information only: real accepted helms do it too (e.g. an unpaired crest part on Justiciar, Serpentine).
  ok    inside. Says nothing about quality.
Bands: core = the five accepted real helms + Meridian v5 (helm) / the eight real sets (body, legs); wide = every real
item measured. The numbers come from data/helms.json, data/pieces.json, data/items.json (re-made by armour_study.py).
"""
import sys, json, argparse, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import armlib as A

D = A.HERE / 'data'
SCALE = 1.7333   # pixels per game unit at game zoom 300 (data/scale.json, Torva helm width 30 units = 52 px)


def _load():
    return (json.load(open(D / 'helms.json')), json.load(open(D / 'pieces.json')), json.load(open(D / 'items.json')),
            json.load(open(D / 'labels.json')))


class Report:
    def __init__(self):
        self.lines = []

    def add(self, kind, name, value, band, note=''):
        self.lines.append((kind, name, value, band, note))

    def band(self, name, value, core, wide=None, note='', fmt='{:.2f}'):
        """core/wide = (lo, hi) with None = open. LOOK when outside wide (or core if no wide)."""
        if value is None:
            self.add('n/a', name, '-', '', note); return
        ref = wide or core
        lo, hi = ref
        eps = 0.005                     # stored bands are rounded to 3-4 decimals
        out = (lo is not None and value < lo - eps) or (hi is not None and value > hi + eps)
        lo2, hi2 = core
        outc = (lo2 is not None and value < lo2 - eps) or (hi2 is not None and value > hi2 + eps)
        b = f"core {_r(core, fmt)}" + (f" wide {_r(wide, fmt)}" if wide else '')
        kind = 'LOOK' if out else ('ok*' if outc else 'ok')
        self.add(kind, name, fmt.format(value), b, note)

    def text(self):
        w = max(len(l[1]) for l in self.lines)
        rows = [f"{k:5s} {n:{w}s} {v:>8s}   {b}" + (f"   - {nt}" if nt else '') for k, n, v, b, nt in self.lines]
        nf = sum(1 for l in self.lines if l[0] == 'FAIL'); nl = sum(1 for l in self.lines if l[0] == 'LOOK')
        rows.append(f"\n{nf} FAIL, {nl} LOOK, {sum(1 for l in self.lines if l[0].startswith('ok'))} ok "
                    "(ok* = inside the wide real band but outside the core; NOTE = information, real items do it too). A clean report means READY TO SHOW, not good.")
        return '\n'.join(rows)


def _r(b, fmt):
    lo, hi = b
    return f"{'' if lo is None else fmt.format(lo)}..{'' if hi is None else fmt.format(hi)}"


def rng(vals):
    v = [x for x in vals if isinstance(x, (int, float)) and x is not None]
    return (min(v), max(v)) if v else (None, None)


def helm_bands(H):
    core = [k for k, r in H.items() if r['group'] == 'ACC']
    wide = core + [k for k, r in H.items() if r['src'].startswith('item:') and k not in core]
    return core, wide


def hygiene(rep, m, slot, LAB):
    used = np.unique(m['F'])
    labs = sorted(set(int(x) for x in m['vskin'][used]))
    allowed = set(LAB['union'][slot])
    bad = [l for l in labs if l not in allowed]
    rep.add('FAIL' if bad else 'ok', 'vertex labels in the real set', str(len(labs)),
            f"real {slot} labels {LAB['union'][slot]}", f"outside: {bad}" if bad else '')
    pr = sorted(set(int(x) for x in m['prio']))
    real_pr = sorted({int(p) for d in LAB[slot].values() for p in d['prio']})
    badp = [p for p in pr if p not in real_pr]
    rep.add('FAIL' if badp else 'ok', 'face priorities in the real set', str(pr), f"real {slot} uses {real_pr}",
            f"outside: {badp}" if badp else '')
    tri = m['V'][m['F']]
    a2 = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    deg = int((a2 < 1e-9).sum())
    rep.add('LOOK' if deg else 'ok', 'zero-area faces', str(deg), '0 (real Torva platelegs 10, Inquisitor plateskirt 1)',
            'collapsed at whole units: they never draw; check nothing you meant is lost' if deg else '')
    tex = int((np.asarray(m['tex']) >= 0).sum())
    rep.add('LOOK' if tex else 'ok', 'textured faces', str(tex), '0 on every real helm/body/legs measured',
            'a textured face discards its painted HSL (PAINT-STUDY 2.0)' if tex else '')


def check_helm(path, rep, H, I, LAB):
    m = A.worn_ours(path)
    hygiene(rep, m, 'helm', LAB)
    R = A.helm_measures(m)
    core, wide = helm_bands(H)
    g = lambda keys, k: rng([H[x].get(k) for x in keys])
    B = lambda name, k, note='', fmt='{:.2f}', core_only=False: rep.band(name, R.get(k), g(core, k), None if core_only else g(wide, k), note, fmt)
    rep.add('--', 'ENVELOPE (research-fit fit.py is the gate for these)', '', '')
    B('stand-off median', 'so_med', 'the shell sits ON the head (PLAYER-GEAR H1)', '{:.1f}')
    B('stand-off p10', 'so_p10', '', '{:.1f}')
    for k in ('so_brow', 'so_temple', 'so_cheek', 'so_crown', 'so_jaw', 'so_nape'):
        B(k.replace('so_', 'stand-off '), k, '', '{:.1f}')
    B('width / bare head', 'w_ratio', 'size from the signature, not the shell')
    B('lowest point (height)', 'bbox_low', 'down to the collar', '{:.0f}')
    B('top (height)', 'bbox_top', '', '{:.0f}')
    rep.add('--', 'FACE', '', '')
    B('void area (units^2, L<=12 in the face zone)', 'void_area', 'a decided dark face shape', '{:.1f}')
    rep.band('darkest paint on the shell (L)', float(R['paint']['L_min']), (0, 2), (0, 0),
             'every real helm reaches colour 0; rejected v2-v4 stopped at 8-10', '{:.0f}')
    B('lit frame round the void (share)', 'visor_framed', 'ACC 0.00..0.94: does NOT separate (test)')
    B('rim minus void lightness', 'visor_rim_contrast', '', '{:.0f}')
    B('void outline in straight runs', 'void_straight', 'crisp cut edges')
    B('glow area (units^2)', 'glow_area', '', '{:.1f}')
    rep.add('--', 'SIGNATURE (crest / horns / fins / wings)', '', '')
    B('signature share of shell area', 'sig_area_share')
    B('rise above the crown', 'rise_above_crown', '', '{:.0f}')
    B('reach behind the skull', 'reach_behind', '', '{:.0f}')
    sp = R.get('sig_paired')
    unp = [s for s in R['sig_list'] if not (s['paired'] or s['self_sym'])]
    rep.add('NOTE' if unp else 'ok', 'unpaired off-centre signature parts', str(len(unp)),
            'real helms have them too (Justiciar, Serpentine, Oathplate plume)',
            ('name each one\'s root and why it is single: ' + '; '.join(f"area {u['area']} at x {u['cen'][0]} h {u['cen'][1]}" for u in unp)) if unp else '')
    for v in ('front', 'side'):
        w = R.get(f'sig_width_med_{v}')
        rep.band(f'signature median width, {v} (px at game zoom)', None if w is None else w * SCALE,
                 tuple(None if x is None else x * SCALE for x in g(core, f'sig_width_med_{v}')),
                 tuple(None if x is None else x * SCALE for x in g(wide, f'sig_width_med_{v}')),
                 'under ~1.7 px (1 unit) a blade reads as a line or vanishes', '{:.1f}')
    rep.add('--', 'FORM (polygon budget, folds)', '', '')
    B('faces', 'faces', '', '{:.0f}')
    B('edge length folded > 45 deg', 'fold_fold45', 'HELM2 clean line: every earlier reject under 0.214; C passed at 0.39')
    B('concave creases <= -30 deg', 'fold_concave', 'earlier rejects 0.01..0.08; C 0.17')
    B('firm folds 30..50 deg', 'fold_firm')
    B('share in big plates (>=4% each)', 'plate_big_share', 'C 0.08: a patchwork of small plates (by eye too)')
    B('solidity front', 'solidity_front'); B('solidity side', 'solidity_side')
    rep.add('--', 'PAINT', '', '')
    P = R['paint']
    pk = lambda k: (rng([H[x]['paint'].get(k) for x in core]), rng([H[x]['paint'].get(k) for x in wide]))
    for name, k, note, fmt in (('main material span p10..p90 (L)', 'main_span', '', '{:.0f}'),
                               ('main material median L', 'main_p50', '', '{:.0f}'),
                               ('paint change inside flat areas', 'flat_change', 'C 0.07, A2 0.08: flat planes painted one tone', '{:.2f}'),
                               ('exposed minus occluded L (main)', 'cavity_dL', 'metal: real +7..+43', '{:.1f}'),
                               ('crease faces minus rest L (main)', 'crease_dL', '', '{:.1f}'),
                               ('mean |dL| across materials', 'across_dL', '', '{:.1f}'),
                               ('area painted L<=20', 'dark_share', '', '{:.2f}')):
        c, w = pk(k)
        rep.band(name, P.get(k), c, w, note, fmt)
    return R


def check_piece(path, slot, rep, Pc, LAB, pair=None):
    m = A.worn_ours(path)
    hygiene(rep, m, slot, LAB)
    R = A.piece_measures(m, slot)
    real = [k for k, s in Pc.items() if s['kind'] == 'real']
    g = lambda k: rng([Pc[x][slot].get(k) for x in real])
    B = lambda name, k, note='', fmt='{:.2f}': rep.band(name, R.get(k), g(k), None, note, fmt)
    B('faces', 'faces', '', '{:.0f}')
    if slot == 'body':
        rep.add('--', 'SHOULDERS / CHEST', '', '')
        B('shoulder width / bare', 'width_ratio_shoulder')
        B('pauldron overhang past the bare arm (x>33)', 'pauldron_overhang', 'Bandos 23 is the outlier', '{:.0f}')
        B('pauldron top (height)', 'pauldron_top', '', '{:.0f}')
        B('clearance over shoulders, median', 'clear_shoulder_med', 'Meridian v5 (Strong) 5.0 is outside: a direction, not a rule', '{:.1f}')
        B('clearance over shoulders, p90', 'clear_shoulder_p90', '', '{:.1f}')
        B('clearance chest', 'clear_chest_med', '', '{:.1f}')
        B('clearance waist', 'clear_waist_med', 'the waist hugs the body on every real set', '{:.1f}')
        B('waist / chest width', 'waist_taper')
        B('chest relief depth (p90-p10)', 'chest_relief', '', '{:.1f}')
        B('central emblem area (units^2)', 'emblem_area', f'x{SCALE ** 2:.1f} = pixels at game zoom', '{:.0f}')
    else:
        rep.add('--', 'HIPS / LEGS', '', '')
        B('hip width / bare', 'width_ratio_hips')
        B('clearance waist', 'clear_waist_med', '', '{:.1f}')
        B('clearance hips', 'clear_hips_med', '', '{:.1f}')
        B('clearance thigh', 'clear_thigh_med', '', '{:.1f}')
        B('clearance shin', 'clear_shin_med', 'robes 7.8..11.4, plate -0.9..1.5', '{:.1f}')
        B('hip layers (tassets), median', 'hip_layers_med', '', '{:.1f}')
    B('edge length folded > 45 deg', 'fold_fold45')
    B('concave creases', 'fold_concave')
    rep.add('--', 'PAINT', '', '')
    pk = lambda k: rng([Pc[x][slot]['paint'].get(k) for x in real])
    for name, k, fmt in (('main material span', 'main_span', '{:.0f}'), ('paint change inside flat areas', 'flat_change', '{:.2f}'),
                         ('darkest L', 'L_min', '{:.0f}'), ('area L<=20', 'dark_share', '{:.2f}')):
        rep.band(name, R['paint'].get(k), pk(k), None, '', fmt)
    pr = R['prio']
    tot = sum(pr.values())
    if slot == 'body':
        rep.band('share of faces at priority 10', pr.get(10, 0) / tot,
                 rng([Pc[x]['body']['prio'].get('10', 0) / sum(Pc[x]['body']['prio'].values()) for x in real]), None,
                 'real bodies put the outer plates on 10 (sorted by depth) and the under-layer on 3')
    if pair:
        other = A.worn_ours(pair)
        b, l = (m, other) if slot == 'body' else (other, m)
        se = A.seam_check(b, l)
        rep.add('LOOK' if se['coplanar_same_prio'] else 'ok', 'body/legs coplanar faces on the same priority',
                str(se['coplanar_same_prio']), '0 on every real set', 'they flicker / tear in motion' if se['coplanar_same_prio'] else '')
        hi_l = max(se['legs_waist_prio'] or [0]); lo_b = min([p for p in se['body_waist_prio'] if p >= 2] or [99])
        rep.add('NOTE', 'legs / body priorities at the waist', f"{se['legs_waist_prio']} / {se['body_waist_prio']}",
                'real: legs 0-4 (mostly 1-2), body 2-3 under-layer + 10', '')
        rep.band('body lowest point minus legs top (overlap, units)', se['legs_top'] - se['body_low'],
                 rng([Pc[x]['seam']['legs_top'] - Pc[x]['seam']['body_low'] for x in real]), None, '', '{:.0f}')
    return R


def check_ground(path, slot, rep, I):
    g = A.worn_ours(path)
    used = np.unique(g['F'])
    V = g['V'][used]
    rep.add('--', 'GROUND / INVENTORY MODEL', '', '')
    floor = float(V[:, 1].min())
    reals = [r for r in I.values() if r['wear_positions'][0] == {'helm': 0, 'body': 4, 'legs': 7}[slot]]
    rep.band('lowest point (height; the model origin sits on the tile)', floor, rng([r['inv']['lo'][1] for r in reals]), None,
             'a little below 0 is normal (real -15..1): the drop settles into the ground', '{:.0f}')
    rep.add('FAIL' if floor > 3 else 'ok', 'not floating above the tile', f'{floor:.1f}', 'lowest point <= 3',
            'the drop hovers' if floor > 3 else '')
    ext = V.max(0) - V.min(0)
    for ax, nm in ((0, 'width'), (1, 'height'), (2, 'depth')):
        vals = [r['inv']['hi'][ax] - r['inv']['lo'][ax] for r in reals]
        rep.band(f'ground {nm}', float(ext[ax]), rng(vals), None, '', '{:.0f}')
    if slot in ('body', 'legs'):
        rep.add('ok' if ext[1] < 0.75 * max(ext[0], ext[2]) else 'LOOK', 'laid down (height < 0.75 of the long side)',
                f'{ext[1] / max(ext[0], ext[2]):.2f}', 'every real body and legs ground model lies on its back', '')


def check_female(path, male_path, slot, rep, I):
    mf, mm = A.worn_ours(path), A.worn_ours(male_path)
    ef = mf['V'][np.unique(mf['F'])]; em = mm['V'][np.unique(mm['F'])]
    r = (ef.max(0) - ef.min(0)) / np.maximum(em.max(0) - em.min(0), 1e-9)
    dc = (ef.max(0) + ef.min(0)) / 2 - (em.max(0) + em.min(0)) / 2
    reals = [x for x in I.values() if x['wear_positions'][0] == {'helm': 0, 'body': 4, 'legs': 7}[slot]]
    rep.add('--', 'FEMALE FORM', '', '')
    for ax, nm in ((0, 'x'), (1, 'height'), (2, 'z')):
        rep.band(f'female / male extent, {nm}', float(r[ax]), rng([x['f_over_m_extent'][ax] for x in reals]), None)
    rep.band('female centre minus male, height', float(dc[1]), rng([x['f_minus_m_centre'][1] for x in reals]), None, '', '{:.1f}')
    same = len(mf['F']) == len(mm['F'])
    rep.add('ok', 'same face count as male', 'yes' if same else 'no',
            'real: mostly different topology; Torva legs, Masori/Virtus/Oathplate helms are moved copies', '')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('worn', nargs='?'); ap.add_argument('--slot', choices=['helm', 'body', 'legs'])
    ap.add_argument('--ground'); ap.add_argument('--female'); ap.add_argument('--pair'); ap.add_argument('--json')
    ap.add_argument('--calibrate', action='store_true'); ap.add_argument('--quiet', action='store_true')
    a = ap.parse_args()
    H, Pc, I, LAB = _load()
    if a.calibrate:
        return calibrate(H, Pc, I, LAB)
    if not a.worn or not a.slot:
        ap.error('WORN.bin and --slot are required')
    rep = Report()
    if a.slot == 'helm':
        check_helm(a.worn, rep, H, I, LAB)
    else:
        check_piece(a.worn, a.slot, rep, Pc, LAB, a.pair)
    if a.ground:
        check_ground(a.ground, a.slot, rep, I)
    if a.female:
        check_female(a.female, a.worn, a.slot, rep, I)
    if not a.quiet:
        print(f'armourcheck {a.worn} --slot {a.slot}\n')
        print(rep.text())
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps([dict(kind=k, name=n, value=v, band=b, note=nt) for k, n, v, b, nt in rep.lines], indent=1))
    return 1 if any(l[0] == 'FAIL' for l in rep.lines) else 0


def calibrate(H, Pc, I, LAB):
    """run the checker on bins of every helm (real ones exported to work/real-*.bin) and both of our sets."""
    import itemlib as IL
    rows = ['| piece | group | FAIL | LOOK | ok* | LOOK lines |', '|---|---|---:|---:|---:|---|']
    targets = []
    for key, iid, label, grp, *_ in A.REAL_HELMS:
        p = A.HERE / 'work' / f'real-{key}.bin'
        if not p.exists():
            IL.save_bin(p, IL.concat(IL.worn_ids(A.item(iid), 0)))
        targets.append((key, grp, 'helm', p, None))
    for key, path, label, grp, spec in A.OURS_HELMS:
        targets.append((key, grp, 'helm', path, None))
    for key, label, b, l in A.REAL_SETS[:4]:
        for slot, iid, other in (('body', b, l), ('legs', l, b)):
            p = A.HERE / 'work' / f'real-{key}-{slot}.bin'; po = A.HERE / 'work' / f'real-{key}-{"legs" if slot == "body" else "body"}.bin'
            for pp, ii in ((p, iid), (po, other)):
                if not pp.exists():
                    IL.save_bin(pp, IL.concat(IL.worn_ids(A.item(ii), 0)))
            targets.append((f'{key}-{slot}', 'real', slot, p, po))
    for key, label, bp, lp, verdict in A.OURS_SETS:
        targets.append((f'{key}-body', verdict, 'body', bp, lp)); targets.append((f'{key}-legs', verdict, 'legs', lp, bp))
    out = {}
    for key, grp, slot, p, pair in targets:
        rep = Report()
        if slot == 'helm':
            check_helm(p, rep, H, I, LAB)
        else:
            check_piece(p, slot, rep, Pc, LAB, pair)
        nf = [l for l in rep.lines if l[0] == 'FAIL']; nl = [l for l in rep.lines if l[0] == 'LOOK']
        no = [l for l in rep.lines if l[0] == 'ok*']
        rows.append(f"| {key} | {grp} | {len(nf)} | {len(nl)} | {len(no)} | " + '; '.join(f"{l[1]} {l[2]}" for l in nf + nl) + ' |')
        out[key] = [dict(kind=k, name=n, value=v, band=b, note=nt) for k, n, v, b, nt in rep.lines]
        print(key, len(nf), len(nl), flush=True)
    (D / 'calibration.md').write_text('\n'.join(rows) + '\n')
    A.jdump(out, D / 'calibration.json')
    print('\n'.join(rows))
    return 0


if __name__ == '__main__':
    sys.exit(main())
