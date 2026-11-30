"""Tables for MOTION.md / REPORT.md from data/measure-*.json and data/joints-*.json, plus the attack-distinctness
measure (apex poses of a boss's attacks compared with each other).

usage: bm_tables.py   -> data/tables.md (pasted into MOTION.md), data/summary.json, data/distinct.json
"""
import sys, json, pathlib, collections, itertools
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bmlib as M
import bm_measure as ME

ATT = M.ATTACK_ROLES
def load(key): return json.loads((M.DATA / f'measure-{key}.json').read_text())
def f(v, fmt='{:.1f}'):
    return '-' if v is None else fmt.format(v)
def pr(vals):
    vals = [v for v in vals if v is not None]
    if not vals: return '-'
    return f"{np.median(vals):.2f} ({min(vals):.2f}-{max(vals):.2f})"


def distinct():
    out = {}
    for key in M.SUBJECTS:
        d = load(key); qs = [q for q in d['seqs'] if q['role'] in ATT and 'error' not in q and q['cycles'] <= 400]
        if len(qs) < 2: continue
        body, reg, _ = ME.body_vertices(key); P0, _ = ME.stand_ref(key); H = d['H']
        apex = {}
        for q in qs:
            r = M.track(key, q['sid']); disp = np.linalg.norm(r['poses'][:, body] - P0[body][None], axis=-1).mean(1)
            apex[q['sid']] = r['poses'][int(disp.argmax())]
        sids = list(apex)
        allp = np.array([apex[s] for s in sids])
        r0 = M.track(key, sids[0])
        mk, lo = M.masks(key, r0, poses=allp)
        pairs = []
        for i, j in itertools.combinations(range(len(sids)), 2):
            pd = float(np.linalg.norm(allp[i][body] - allp[j][body], axis=-1).mean() / H * 100)
            pairs.append(dict(a=sids[i], b=sids[j], pose_dist_pct=pd, mask_iou=M.iou(mk[i], mk[j])))
        out[key] = dict(pairs=pairs, min_pose_dist=min(p['pose_dist_pct'] for p in pairs), min_mask_diff=min(1 - p['mask_iou'] for p in pairs),
                        median_mask_diff=float(np.median([1 - p['mask_iou'] for p in pairs])))
    M.jdump(M.DATA / 'distinct.json', out)
    return out


def main():
    L = []; S = {}
    D = {k: load(k) for k in M.SUBJECTS}
    dist = distinct()
    L.append('## T1. Every measured sequence\n')
    L.append('Durations in 20 ms client cycles (30 cycles = one 600 ms server tick). Holds = classic frame lengths (weighted = keyframe poses sampled every cycle). '
             'Speed in % of boss height H per cycle (x 0.5 = heights per second). Snap = peak / median speed. Break = 1 - min IoU(outline, stand outline) at 1x, yaw 192. '
             'Beats A/H/S/R = anticipation / apex hold / strike / recovery as % of the length.\n')
    L.append('| subject | role | seq | what | cycles | s | ticks | frames | holds min/med/max | peak %H/c | median %H/c | snap | tip reach %H | break 1x 192 / 512 | lag-4 change | A/H/S/R % | peak at % |')
    L.append('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for key, d in D.items():
        for q in d['seqs']:
            if 'error' in q: L.append(f"| {key} | {q['role']} | {q['sid']} | ERROR {q['error'][:60]} |"); continue
            b = q.get('beats') or {}
            beats = f"{b.get('anticipation_pct', 0):.0f}/{b.get('hold_pct', 0):.0f}/{b.get('strike_pct', 0):.0f}/{b.get('recovery_pct', 0):.0f}" if b else '-'
            L.append(f"| {key} | {q['role']} | {q['sid']} | {q['what']} | {q['cycles']} | {q['seconds']:.2f} | {q['server_ticks']:.1f} | {q['entries']} | "
                     f"{q['hold_min']}/{q['hold_median']:g}/{q['hold_max']} | {q['v_peak']:.2f} | {q['v_median']:.2f} | {f(q['snap'])} | {q['disp_tip_max']:.0f} | "
                     f"{q['sil']['1x_192']['break_']:.2f} / {q['sil']['1x_512']['break_']:.2f} | {q['sil']['1x_192']['lag4_change']:.3f} | {beats} | {f(b.get('peak_pct'), '{:.0f}')} |")
    # ---- aggregates
    def group(keys, roles, cap=400):
        return [(k, q) for k in keys for q in D[k]['seqs'] if q.get('role') in roles and 'error' not in q and q['cycles'] <= cap]
    real_att = group(M.REAL, ATT); ours_att = group(M.OURS, ATT)
    agg = {}
    for name, rows in (('real classic', [x for x in real_att if M.SUBJECTS[x[0]]['group'] == 'classic']),
                       ('real weighted', [x for x in real_att if M.SUBJECTS[x[0]]['group'] == 'weighted']),
                       ('real all', real_att), ('ours', ours_att)):
        g = lambda fn: [fn(q) for _, q in rows]
        agg[name] = dict(n=len(rows), seconds=pr(g(lambda q: q['seconds'])), cycles=pr(g(lambda q: q['cycles'])),
                         anticipation=pr(g(lambda q: q['beats']['anticipation_pct'] if q.get('beats') else None)),
                         hold=pr(g(lambda q: q['beats']['hold_pct'] if q.get('beats') else None)),
                         strike=pr(g(lambda q: q['beats']['strike_pct'] if q.get('beats') else None)),
                         strike_cycles=pr(g(lambda q: q['beats']['strike'] if q.get('beats') else None)),
                         recovery=pr(g(lambda q: q['beats']['recovery_pct'] if q.get('beats') else None)),
                         peak_at=pr(g(lambda q: q['beats']['peak_pct'] if q.get('beats') else None)),
                         snap=pr(g(lambda q: q['snap'])), v_peak=pr(g(lambda q: q['v_peak'])), v_peak_Hps=pr(g(lambda q: q['v_peak_Hps'])),
                         v_median=pr(g(lambda q: q['v_median'])), tip=pr(g(lambda q: q['disp_tip_max'])), disp=pr(g(lambda q: q['disp_max'])),
                         brk=pr(g(lambda q: q['sil']['1x_192']['break_'])), brk512=pr(g(lambda q: q['sil']['1x_512']['break_'])),
                         brk3=pr(g(lambda q: q['sil']['3x_192']['break_'] if '3x_192' in q['sil'] else None)),
                         lag4=pr(g(lambda q: q['sil']['1x_192']['lag4_change'])), snap2d=pr(g(lambda q: q['sil']['1x_192']['snap2d'])),
                         hold_mean=pr(g(lambda q: q['hold_mean'] if q['kind'] == 'classic' else None)),
                         feet=pr(g(lambda q: q['feet']['median_drift_pct'] if q['feet']['n_parts'] else None)))
    S['attacks'] = agg
    L.append('\n## T2. Attacks pooled: median (min-max)\n')
    cols = [('seconds', 'duration s'), ('anticipation', 'anticipation %'), ('hold', 'apex hold %'), ('strike', 'strike %'), ('strike_cycles', 'strike cycles'),
            ('recovery', 'recovery %'), ('peak_at', 'peak at %'), ('snap', 'snap'), ('v_peak_Hps', 'peak H/s'), ('v_median', 'median %H/c'), ('tip', 'tip reach %H'),
            ('brk', 'break 1x 192'), ('brk512', 'break 1x 512'), ('brk3', 'break 3x 192'), ('lag4', 'lag-4 change'), ('snap2d', 'outline snap'), ('hold_mean', 'mean hold (classic)'), ('feet', 'foot drift %H')]
    L.append('| group | n | ' + ' | '.join(c[1] for c in cols) + ' |'); L.append('|---|---|' + '---|' * len(cols))
    for name, a in agg.items(): L.append(f"| {name} | {a['n']} | " + ' | '.join(a[c] for c, _ in cols) + ' |')
    # ---- stand / walk / death
    for role, title, fields in (
        ('stand', 'T3. Stand / idle', [('cycles', 'cycles', lambda q: q['cycles'], '{:.0f}'), ('hold', 'holds', lambda q: f"{q['hold_min']}-{q['hold_max']}", '{}'),
                                       ('bob', 'centroid bounce %H', lambda q: q['centroid_h_range_pct'], '{:.2f}'), ('top', 'head-top range %H', lambda q: q['top_h_range_pct'], '{:.2f}'),
                                       ('bobpx', 'top bounce px 1x', lambda q: q['sil']['1x_192']['top_bounce_px'], '{}'), ('hpx', 'height px 1x', lambda q: q['sil']['1x_192']['height_px'], '{}'),
                                       ('sway', 'sway x / z %H', lambda q: f"{q['centroid_x_range_pct']:.2f} / {q['centroid_z_range_pct']:.2f}", '{}'),
                                       ('act', 'moving >1% / >3% H', lambda q: f"{q['active_share_1pct']:.2f} / {q['active_share_3pct']:.2f}", '{}'),
                                       ('vpk', 'peak %H/c', lambda q: q['v_peak'], '{:.2f}'), ('snap', 'snap', lambda q: q['snap'], '{:.1f}'),
                                       ('miou', 'mean IoU vs frame 0 (1x)', lambda q: q['sil']['1x_192']['mean_iou0'], '{:.2f}'),
                                       ('lag', 'lag-4 change 1x / 3x', lambda q: f"{q['sil']['1x_192']['lag4_change']:.3f} / {q['sil'].get('3x_192', {}).get('lag4_change', 0):.3f}", '{}'),
                                       ('feet', 'foot drift %H', lambda q: q['feet']['median_drift_pct'], '{:.2f}')]),
        ('walk', 'T4. Walk', [('cycles', 'cycle (cycles)', lambda q: q['cycles'], '{:.0f}'), ('hold', 'holds', lambda q: f"{q['hold_min']}-{q['hold_max']}", '{}'),
                              ('bob', 'centroid bounce %H', lambda q: q['centroid_h_range_pct'], '{:.1f}'), ('top', 'head-top range %H', lambda q: q['top_h_range_pct'], '{:.1f}'),
                              ('tw', 'torso twist deg', lambda q: q['regions'].get('torso', {}).get('twist_range_deg'), '{:.0f}'),
                              ('stride', 'foot travel (median part) %H', lambda q: q['feet']['median_drift_pct'], '{:.0f}'),
                              ('vpk', 'peak / median %H/c', lambda q: f"{q['v_peak']:.2f} / {q['v_median']:.2f}", '{}'), ('snap', 'snap', lambda q: q['snap'], '{:.1f}'),
                              ('brk', 'break 1x', lambda q: q['sil']['1x_192']['break_'], '{:.2f}'), ('lag', 'lag-4 change', lambda q: q['sil']['1x_192']['lag4_change'], '{:.3f}')]),
        ('death', 'T5. Death', [('cycles', 'cycles', lambda q: q['cycles'], '{:.0f}'), ('s', 's', lambda q: q['seconds'], '{:.2f}'), ('hold', 'holds', lambda q: f"{q['hold_min']}-{q['hold_max']}", '{}'),
                                ('t50', 'half drop at %', lambda q: q['death'].get('t50_pct'), '{:.0f}'), ('t90', '90% drop at %', lambda q: q['death'].get('t90_pct'), '{:.0f}'),
                                ('ft', 'final top % of stand', lambda q: q['death']['final_top_pct'], '{:.0f}'), ('mt', 'lowest top %', lambda q: q['death']['min_top_pct'], '{:.0f}'),
                                ('fh', 'final hold cycles', lambda q: q['death']['final_hold_cycles'], '{}'), ('op', 'final opacity', lambda q: q['death']['final_opacity'], '{:.2f}'),
                                ('vpk', 'peak %H/c', lambda q: q['v_peak'], '{:.2f}'), ('snap', 'snap', lambda q: q['snap'], '{:.1f}'), ('brk', 'break 1x', lambda q: q['sil']['1x_192']['break_'], '{:.2f}')])):
        L.append(f'\n## {title}\n')
        L.append('| subject | seq | ' + ' | '.join(x[1] for x in fields) + ' |'); L.append('|---|---|' + '---|' * len(fields))
        S[role] = {}
        for key, d in D.items():
            for q in d['seqs']:
                if q.get('role') != role or 'error' in q: continue
                cells = []
                for _, _, fn, fmt in fields:
                    try: v = fn(q)
                    except Exception: v = None
                    cells.append('-' if v is None else fmt.format(v))
                L.append(f"| {key} | {q['sid']} | " + ' | '.join(cells) + ' |')
                S[role].setdefault(key, []).append(q['sid'])
    # ---- distinctness
    L.append('\n## T6. How different a boss\'s attacks are from each other (apex poses: the pose furthest from stand)\n')
    L.append('| subject | attacks | closest pair: pose distance %H | closest pair: 1 - outline IoU (1x) | median pair 1 - IoU |'); L.append('|---|---|---|---|---|')
    for key, x in dist.items():
        L.append(f"| {key} | {len(set([p['a'] for p in x['pairs']] + [p['b'] for p in x['pairs']]))} | {x['min_pose_dist']:.1f} | {x['min_mask_diff']:.2f} | {x['median_mask_diff']:.2f} |")
    # ---- phase lag
    L.append('\n## T7. Follow-through: when each region peaks relative to the torso, in cycles (attacks; + = later)\n')
    L.append('| subject | seq | role | torso peak cycle | arms | props | head | legs | vfx | torso twist deg |'); L.append('|---|---|---|---|---|---|---|---|---|---|')
    lags = collections.defaultdict(list)
    for key, d in D.items():
        for q in d['seqs']:
            if q.get('role') not in ATT or 'error' in q or q['cycles'] > 400: continue
            rg = q['regions']
            if 'torso' not in rg: continue
            row = []
            for nm in ('arms', 'props', 'head', 'legs', 'vfx'):
                if nm in rg:
                    row.append(f"{rg[nm]['lag_vs_torso']:+d} (xc {rg[nm]['xcorr_lag_vs_torso']:+d})")
                    if M.SUBJECTS[key]['group'] != 'ours': lags[nm].append(rg[nm]['xcorr_lag_vs_torso'])
                else: row.append('-')
            L.append(f"| {key} | {q['sid']} | {q['role']} | {rg['torso']['peak_cycle']} | " + ' | '.join(row) + f" | {rg['torso']['twist_range_deg']:.0f} |")
    S['lags_real_xcorr'] = {k: dict(median=float(np.median(v)), n=len(v), values=v) for k, v in lags.items()}
    L.append('\nCross-correlation lag (xc) of the region speed curve against the torso\'s, best shift in -12..+12 cycles. Real-boss medians: ' +
             ', '.join(f"{k} {np.median(v):+.1f} (n {len(v)})" for k, v in lags.items()))
    (M.DATA / 'tables.md').write_text('\n'.join(L), encoding='utf-8')
    M.jdump(M.DATA / 'summary.json', S)
    print('\n'.join(L[-60:]))
    print(json.dumps(agg, indent=1))


if __name__ == '__main__':
    main()
