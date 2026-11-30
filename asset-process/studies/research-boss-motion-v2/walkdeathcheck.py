"""walkdeathcheck.py: check a boss's WALK, DEATH and IDLE (and the weapon timing of its attacks) against seven real
end-game bosses (Branda 12596, Tekton 7541, Sol Heredit 12821, Akkha 11789, Vardorvis 12223, Nex 11278, Araxxor 13668).

usage (<PYTHON> -I -B):
  walkdeathcheck.py --key archon_b                      a subject already in wdlib (archon_b or a real key)
  walkdeathcheck.py --npc 7541 [--leave-out tekton]     a real NPC (roles from the research-boss-motion table)
  walkdeathcheck.py --submission PATH.json --seq stand=ID --seq walk=ID --seq death=ID [--seq melee=ID ..]
                                                        ours, packed once into this folder's caches/ (inscene_boss)
  walkdeathcheck.py --packed CACHE_DIR:NPC_ID --seq ...  ours, already packed
  [--leave-out KEY]  bands without that real boss (held-out check)   [--json OUT]   [--all]  every real boss held out + Arm B

Each line: the measure, the subject's value, the real band (min / median / max over the bosses that have it) and the
GATE (a threshold written from the real bands in WALK-DEATH-RULES.md; UNTESTED: no gate has been tied to an owner
verdict yet). Verdict per line: ok | FAIL (outside the gate) | n/a. A FAIL is a prompt to look at the film, not an
acceptance test, and passing every line does not make motion good: only the owner's judgment of the render does.
Measures and their exact definitions: wd_measure.py's docstring.
"""
import argparse, json, sys, pathlib
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import wdlib as W
import wd_measure as D
M = W.M

# (section, measure path, label, gate(op, value), applies) ; applies: None | 'classic' | 'biped'
GATES = [
    ('walk', 'hold_cv', 'frame-hold unevenness (CV of the holds)', ('<=', 0.20), 'classic'),
    ('walk', 'seam_ratio', 'loop seam step / median step', ('<=', 1.6), None),
    ('walk', 'ground_frac', 'share of the loop a foot is ON the floor (within 1% H)', ('>=', 0.50), 'biped'),
    ('walk', 'stance_flat_pct', 'planted foot height wobble in its stance half (% H)', ('<=', 1.0), 'biped'),
    ('walk', 'stride_over_travel', 'foot fore-aft sweep / ground the NPC covers in half a loop', ('<=', 1.8), 'biped'),
    ('walk', 'slide_ratio', 'planted foot backward speed / NPC travel speed', ('<=', 1.6), 'biped'),
    ('walk', 'bounce_h2', 'hip bounce share at 2 per loop (one dip per step)', ('>=', 0.45), 'biped'),
    ('walk', 'tip.hf_share', 'weapon tip path energy at harmonic >= 3 (wobble)', ('<=', 0.10), None),
    ('death', 'end_state', 'ends grounded (top <= 25% H) OR faded (opacity <= 0.2) OR flipped (>= 150 deg)', ('==', 1), None),
    ('death', 'final_top_pct', 'final top height (% of standing top)', None, None),
    ('death', 'hold_fall', 'mean frame hold DURING the fall (cycles)', ('<=', 4.0), 'classic'),
    ('death', 'stagger_activity', 'body speed before the fall (% H / cycle): a stagger, not a stand', ('>=', 1.0), 'nofade'),
    ('death', 'nonrigid_at_theta_pct', 'body bend at the most-tipped frame (RMS off a rigid fit, % H)', ('>=', 12.0), None),
    ('death', 'n_drop_stages', 'separate drops of the body (kneel plateau between = 2)', ('>=', 2), 'nofade'),
    ('death', 'final_hold', 'cycles the final pose is held', ('>=', 10), None),
    ('death', 'trunk_clearance_pct', 'fallen trunk lowest point above the floor at the end (% H)', ('<=', 2.0), 'nofade'),
    ('idle', 'break_512', 'outline change vs stand, profile 1x (1 - IoU)', ('<=', 0.30), 'biped'),
    ('idle', 'break_192', 'outline change vs stand, front 1x (1 - IoU)', ('<=', 0.30), 'biped'),
    ('idle', 'rate_stutter', 'frame-to-frame speed unevenness (median |ln v ratio|)', ('<=', 0.45), None),
    ('idle', 'seam_ratio', 'loop seam step / median step (low = a duplicate frame: a hitch)', ('>=', 0.30), 'classic'),
    ('idle', 'tip.still_share', 'share of shown frames the weapon tip does not move', ('<=', 0.10), 'classic'),
    ('idle', 'tip.step_cv', 'weapon tip jump per frame, CV', ('<=', 0.55), 'classic'),
    ('idle', 'feet_drift_pct', 'feet drift (% H)', ('<=', 2.0), None),
    ('attack', 'tip.peak_minus_body_peak_pct', 'weapon tip fastest minus body fastest (% of length)', ('<=', 12.0), None),
]
REAL = W.REAL7


def get(d, path):
    for k in path.split('.'):
        if d is None: return None
        d = d.get(k) if isinstance(d, dict) else None
    return d


def sections(res):
    """{'walk': dict, 'death': dict, 'idle': dict, 'attack': [dicts]} with derived fields"""
    out = {'attack': []}
    for d in res['seqs'].values():
        r = d['role']
        if r == 'walk': out['walk'] = d
        elif r == 'death':
            d = dict(d)
            d['end_state'] = int(d['final_top_pct'] <= 25 or d['opacity_final'] <= 0.2 or d['theta_max'] >= 150)
            d['_fade'] = d['opacity_final'] <= 0.2 and d['final_top_pct'] > 25
            out['death'] = d
        elif r == 'stand':
            d = dict(d)
            if d.get('tip') and d['tip'].get('frames'):
                d['tip'] = dict(d['tip'], still_share=d['tip']['still_frames'] / d['tip']['frames'])
            out['idle'] = d
        else: out['attack'].append(d)
    return out


def load(key, remeasure=False):
    p = W.DATA / f'wd-{key}.json'
    if remeasure or not p.exists(): return D.measure(key)
    return json.loads(p.read_text())


def applies(app, res, d, sec):
    if app is None: return True
    if app == 'classic': return d.get('kind') == 'classic'
    if app == 'biped': return not res.get('beast')
    if app == 'nofade': return not d.get('_fade')
    return True


def values(res, sec, path):
    s = sections(res)
    if sec == 'attack':
        return [get(d, path) for d in s['attack'] if get(d, path) is not None]
    d = s.get(sec)
    return [] if d is None or get(d, path) is None else [get(d, path)]


def check(res, leave_out=None):
    reals = {k: sections(load(k)) for k in REAL if k != leave_out}
    lines = []; fails = 0
    for sec, path, label, gate, app in GATES:
        band = []
        for k, s in reals.items():
            rk = load(k)
            if sec == 'attack':
                band += [get(d, path) for d in s['attack'] if get(d, path) is not None and applies(app, rk, d, sec)]
            elif s.get(sec) is not None and get(s[sec], path) is not None and applies(app, rk, s[sec], sec):
                band.append(get(s[sec], path))
        ss = sections(res)
        subj = ss['attack'] if sec == 'attack' else ([ss[sec]] if ss.get(sec) else [])
        for d in subj:
            v = get(d, path)
            if v is None or not applies(app, res, d, sec):
                lines.append(dict(sec=sec, path=path, label=label, value=v, verdict='n/a', band=band, gate=gate, sid=d.get('sid'))); continue
            verdict = 'ok'
            if gate:
                op, g = gate
                okv = (v <= g) if op == '<=' else (v >= g) if op == '>=' else (v == g)
                verdict = 'ok' if okv else 'FAIL'
            fails += verdict == 'FAIL'
            real_fail = None
            if gate:
                op, g = gate
                real_fail = sum(1 for x in band if not ((x <= g) if op == '<=' else (x >= g) if op == '>=' else (x == g)))
            lines.append(dict(sec=sec, path=path, label=label, value=v, verdict=verdict, band=band, gate=gate, sid=d.get('sid'),
                              real_outside_gate=real_fail))
    return lines, fails


def fmt(v):
    if v is None: return '-'
    if isinstance(v, bool): return str(v)
    if isinstance(v, (int, np.integer)): return str(int(v))
    return f'{v:.2f}'


def report(res, lines, fails, leave_out=None):
    out = [f"walkdeathcheck: {res['name']} (key {res['key']}, npc {res['npc']}, H {res['H']:.0f}, "
           f"{'weighted' if res['weighted'] else 'classic'}{', beast' if res.get('beast') else ''})"
           + (f'   bands WITHOUT {leave_out}' if leave_out else '   bands: 7 real bosses')]
    out.append(f"{'':7s}{'measure':58s}{'value':>8s}   {'real min / median / max (n)':30s} {'gate':>9s}  real off-gate  verdict")
    for L in lines:
        b = L['band']
        bs = f"{fmt(min(b))} / {fmt(float(np.median(b)))} / {fmt(max(b))} ({len(b)})" if b else '-'
        g = f"{L['gate'][0]} {fmt(L['gate'][1])}" if L['gate'] else ''
        tag = L['sec'] + (f" {L['sid']}" if L['sec'] == 'attack' else '')
        out.append(f"{tag:12s} {L['label'][:52]:52s} {fmt(L['value']):>8s}   {bs:30s} {g:>9s}  {str(L.get('real_outside_gate', '')):>6s}         {L['verdict']}")
    out.append(f'{fails} FAIL line(s). Gates are UNTESTED (WALK-DEATH-RULES.md); a FAIL means "look at the film", not "rejected".')
    return '\n'.join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--key'); ap.add_argument('--npc', type=int); ap.add_argument('--submission'); ap.add_argument('--packed')
    ap.add_argument('--seq', action='append', default=[]); ap.add_argument('--leave-out'); ap.add_argument('--json')
    ap.add_argument('--remeasure', action='store_true'); ap.add_argument('--all', action='store_true')
    a = ap.parse_args()
    if a.all:
        allres = {}
        for k in REAL + ['archon_b']:
            res = load(k, a.remeasure)
            lo = k if k in REAL else None
            lines, fails = check(res, lo)
            txt = report(res, lines, fails, lo)
            print(txt + '\n')
            (W.DATA / 'check').mkdir(exist_ok=True)
            (W.DATA / 'check' / f'{k}.txt').write_text(txt + '\n', encoding='utf-8')
            allres[k] = dict(fails=fails, lines=lines)
        W.jdump(W.DATA / 'check' / 'all.json', allres)
        print('summary (each real boss held out of its own bands):')
        for k, v in allres.items():
            print(f"  {k:10s} {v['fails']:2d} FAIL: " + ', '.join(f"{L['sec']}:{L['path']}" for L in v['lines'] if L['verdict'] == 'FAIL'))
        return
    if a.key: key = a.key
    elif a.npc:
        key = next((k for k, s in M.SUBJECTS.items() if s['npc'] == a.npc and s['group'] != 'ours'), None)
        if key is None: raise SystemExit(f'npc {a.npc}: not in the subject table; give its sequences with --packed {W.I if False else ""}SOURCE:{a.npc} --seq')
    else:
        seqs = [s.split('=') for s in a.seq]
        if a.submission:
            I = W.inscene(); p = I.pack_submission(a.submission); cache, npc = str(p['cache']), p['npc']
        else:
            cache, _, npc = a.packed.rpartition(':'); npc = int(npc)
        key = f'check_{npc}_{abs(hash(cache)) % 10 ** 6}'
        M._s(key, npc, f'{npc} ({pathlib.Path(cache).name})', 'ours', [(r, int(s), r) for r, s in seqs], cache=cache)
        a.remeasure = True
    res = load(key, a.remeasure)
    lines, fails = check(res, a.leave_out)
    print(report(res, lines, fails, a.leave_out))
    if a.json: W.jdump(a.json, dict(key=key, fails=fails, lines=lines))
    sys.exit(0)


if __name__ == '__main__':
    main()
