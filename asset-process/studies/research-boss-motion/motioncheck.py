"""motioncheck.py - Stage 4 motion diagnostic: one boss's sequences against the band of real end-game bosses
(revision 239: Branda, Nex, Nightmare, Tekton, Araxxor, Vorkath, Sol Heredit, Akkha, Vardorvis).

usage (run with <PYTHON> -I -B):
  motioncheck.py --npc ID [--cache DIR] [--seq ROLE=SID ...] [--feet L,L..] [--json OUT.json]
        a real NPC, or one of ours already packed into a cache copy (--cache). Without --seq: the roles known to
        this study for that NPC, else the definition's stand and walk.
  motioncheck.py --submission submission.json --seq ROLE=PATH [--seq ROLE=PATH ...] [--base base_B.dat] [--feet ..]
        a loose build: the model files of the submission + loose sequences. PATH = a classic sequence directory
        (seq.dat, frame_G_F.dat, base_B.dat as skelanim.py writes it) or a keyframe .dat (weighted; --base or the
        base_*.dat beside it).
  motioncheck.py --key KEY      a subject of this study (bmlib.SUBJECTS: branda ... unset_b)
ROLE = stand | walk | melee | ranged | magic | special | death  (several of one role are fine)
--feet: vertex labels of the feet (classic). Default: body vertices within 4% of the boss height of the floor.
--no3x: skip the 3x silhouettes (faster). --rebuild-bands: recompute data/bands.json from data/measure-*.json.
--leave-out KEY: build the band without that real boss (to check a real boss against the OTHER eight).

What is printed per sequence, each with the real band (min .. max over the real bosses' sequences of that kind;
attacks = melee / ranged / magic / special) and a mark:  LOW / HIGH = outside every real sequence of that kind;
low / high = inside, but outside the middle half (25th-75th centile); ok = in the middle half. Definitions are in MOTION.md section 0. The band is a description of nine real bosses,
not a rule the owner has approved: every mark is a prompt to look, never a pass or a fail.
"""
import sys, json, pathlib, argparse, collections
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bmlib as M
import bm_measure as ME

KIND = dict(stand='stand', walk='walk', melee='attack', ranged='attack', magic='attack', special='attack', death='death')
# (field, label, getter, format)
def _g(path):
    def f(q):
        v = q
        for p in path.split('.'):
            if v is None: return None
            v = v.get(p) if isinstance(v, dict) else None
        return v
    return f

METRICS = [
    ('cycles', 'duration, cycles (x20 ms)', _g('cycles'), '{:.0f}'),
    ('entries', 'playback frames', _g('entries'), '{:.0f}'),
    ('hold_mean', 'mean hold, cycles', _g('hold_mean'), '{:.1f}'),
    ('hold_max', 'longest hold, cycles', _g('hold_max'), '{:.0f}'),
    ('v_peak', 'peak speed, %H / cycle', _g('v_peak'), '{:.2f}'),
    ('v_median', 'median speed, %H / cycle', _g('v_median'), '{:.2f}'),
    ('snap', 'snap = peak / median speed', _g('snap'), '{:.1f}'),
    ('snap2d', 'snap of the 1x outline change', _g('sil.1x_192.snap2d'), '{:.1f}'),
    ('disp_max', 'furthest pose from stand, mean %H', _g('disp_max'), '{:.1f}'),
    ('disp_tip_max', 'furthest pose from stand, tip (p95) %H', _g('disp_tip_max'), '{:.1f}'),
    ('break', 'outline break vs stand, 1x yaw 192', _g('sil.1x_192.break_'), '{:.2f}'),
    ('break512', 'outline break vs stand, 1x yaw 512', _g('sil.1x_512.break_'), '{:.2f}'),
    ('lag4', 'outline change in 80 ms, 1x', _g('sil.1x_192.lag4_change'), '{:.3f}'),
    ('bounce', 'centroid bounce, %H', _g('centroid_h_range_pct'), '{:.1f}'),
    ('top', 'top-of-head range, %H', _g('top_h_range_pct'), '{:.1f}'),
    ('active', 'share of body moving > 1% H', _g('active_share_1pct'), '{:.2f}'),
    ('feet', 'foot drift (median part), %H', _g('feet.median_drift_pct'), '{:.1f}'),
    ('anticip', 'anticipation, % of length', _g('beats.anticipation_pct'), '{:.0f}'),
    ('hold', 'apex hold, % of length', _g('beats.hold_pct'), '{:.0f}'),
    ('strike', 'strike, % of length', _g('beats.strike_pct'), '{:.0f}'),
    ('recovery', 'recovery, % of length', _g('beats.recovery_pct'), '{:.0f}'),
    ('peak_at', 'peak speed at, % of length', _g('beats.peak_pct'), '{:.0f}'),
    ('ret', 'last pose -> stand pop, %H', _g('return_pop_pct'), '{:.1f}'),
    ('step_med', 'joint step per frame, median (1.4 deg units)', _g('joint_steps.median'), '{:.1f}'),
    ('step_p90', 'joint step per frame, p90 (1.4 deg units)', _g('joint_steps.p90'), '{:.1f}'),
    ('final_top', 'death: final top height, % of stand', _g('death.final_top_pct'), '{:.0f}'),
    ('t50', 'death: half the drop at, % of length', _g('death.t50_pct'), '{:.0f}'),
]
SKIP = dict(stand={'anticip', 'hold', 'strike', 'recovery', 'peak_at', 'final_top', 't50', 'ret'},
            walk={'anticip', 'hold', 'strike', 'recovery', 'peak_at', 'final_top', 't50', 'feet', 'ret'},
            attack={'final_top', 't50'}, death={'feet', 'ret'})


def joint_steps(key, sid, body=None):
    """classic only: per-frame change of every rotate group that moves BODY vertices (flame / VFX / ground groups
    left out: their flicker loops are not limb motion), in stored units (1.40625 deg)"""
    r = M.track(key, sid)
    if r['kind'] != 'classic': return None
    base = r['base_def']; fr = [r['frames'][k] for k in r['order']]
    if body is None: body, _, _ = ME.body_vertices(key)
    labs = set(M.load(key)['L'][body].tolist())
    steps = []
    for g, t in enumerate(base['types']):
        if t != 2 or not (set(base['labels'][g]) & labs): continue
        vals = np.array([f['groups'].get(g, [0, 0, 0]) for f in fr], int)
        if (vals == vals[0]).all(): continue
        d = np.abs(((np.diff(vals, axis=0) + 128) % 256) - 128).max(1)
        steps += [int(x) for x in d if x > 0]
    if not steps: return dict(median=0, p90=0, max=0, n=0)
    return dict(median=float(np.median(steps)), p90=float(np.percentile(steps, 90)), max=int(max(steps)), n=len(steps))


def real_bands(rebuild=False, exclude=None):
    """bands over the real bosses' measured sequences (data/measure-*.json); joint steps computed here with the same
    function used on the checked boss. Cached in data/bands.json (rebuild with --rebuild-bands)."""
    cache = M.DATA / 'bands.json'
    if cache.exists() and not rebuild and not exclude: return json.loads(cache.read_text())
    rows = collections.defaultdict(list)
    for key in M.REAL:
        if key == exclude: continue
        d = json.loads((M.DATA / f'measure-{key}.json').read_text())
        body = ME.body_vertices(key)[0]
        for q in d['seqs']:
            if 'error' in q or q['cycles'] > 400: continue
            q = dict(q); q['joint_steps'] = joint_steps(key, q['sid'], body)
            rows[KIND[q['role']]].append((key, q))
    bands = {}
    for kind, lst in rows.items():
        bands[kind] = {}
        for name, _, get, _ in METRICS:
            vals = [get(q) for _, q in lst]; vals = [v for v in vals if v is not None]
            if vals:
                bands[kind][name] = dict(min=float(min(vals)), p25=float(np.percentile(vals, 25)), median=float(np.median(vals)),
                                         p75=float(np.percentile(vals, 75)), max=float(max(vals)), n=len(vals))
    if not exclude: M.jdump(cache, bands)
    return bands


def mark(v, b):
    """LOW / HIGH = outside every real sequence of that kind; low / high = inside, but outside the middle half
    (25th-75th centile) of the real sequences; ok = in the middle half."""
    if v is None or b is None: return ''
    if v < b['min']: return 'LOW'
    if v > b['max']: return 'HIGH'
    if v < b['p25']: return 'low'
    if v > b['p75']: return 'high'
    return 'ok'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--npc', type=int); ap.add_argument('--cache', default=M.CACHE); ap.add_argument('--key')
    ap.add_argument('--submission'); ap.add_argument('--base'); ap.add_argument('--seq', action='append', default=[])
    ap.add_argument('--feet'); ap.add_argument('--json'); ap.add_argument('--no3x', action='store_true')
    ap.add_argument('--rebuild-bands', action='store_true'); ap.add_argument('--leave-out', help='a study key (branda ...) whose sequences are left out of the band: a held-out check of a real boss')
    a = ap.parse_args()
    if a.key:
        key = a.key
    else:
        key = '_check'
        seqs = []
        if a.submission:
            sys.path.insert(1, str(M.B / 'research-npc')); import npc as npcmod
            ddir = M.WORK / 'defs'; ddir.mkdir(exist_ok=True)
            npcdef = npcmod.to_npcdef(pathlib.Path(a.submission).resolve(), ddir)
            for k, spec in enumerate(a.seq):
                role, _, path = spec.partition('=')
                seqs.append(dict(role=role, sid=900000 + k, what=pathlib.Path(path).name, src=M.Loose(path, a.base)))
            M.SUBJECTS[key] = dict(key=key, npc=0, name=pathlib.Path(a.submission).parent.name, group='check', cache=M.CACHE,
                                   npcdef=str(npcdef), seqs=seqs, verdict=None)
        else:
            if a.npc is None: raise SystemExit('give --npc, --submission or --key')
            known = next((s for s in M.SUBJECTS.values() if s['npc'] == a.npc and pathlib.Path(s['cache']).resolve() == pathlib.Path(a.cache).resolve()), None)
            if a.seq:
                seqs = [dict(role=x.partition('=')[0], sid=int(x.partition('=')[2]), what='') for x in a.seq]
            elif known:
                seqs = known['seqs']
            else:
                m = M.load_entry(a.cache, a.npc, f'check-{M.entry_key(a.cache, a.npc)}')
                seqs = [dict(role=r, sid=int(m['kv'][r]), what=r) for r in ('stand', 'walk', 'attack', 'death') if r in m['kv'] and int(m['kv'][r]) >= 0]
                for q in seqs:
                    if q['role'] == 'attack': q['role'] = 'melee'
            M.SUBJECTS[key] = dict(key=key, npc=a.npc, name=known['name'] if known else f'npc {a.npc}', group='check', cache=a.cache, seqs=seqs, verdict=None, refresh=True, regions_key=known['key'] if known else None)
        if a.feet: M.SUBJECTS[key]['feet'] = [int(x) for x in a.feet.split(',')]
        M.load(key)
    s = M.SUBJECTS[key]
    if not any(q['role'] == 'stand' for q in s['seqs']): raise SystemExit('a stand sequence is needed (the reference pose)')
    body, reg, src = ME.body_vertices(key)
    P0, st = ME.stand_ref(key)
    H = float(np.ptp(P0[body, 1]))
    floating = P0[body, 1].min() > 0.04 * H            # no vertex near the floor: no feet to plant
    bands = real_bands(a.rebuild_bands, a.leave_out)
    out = dict(subject=s['name'], H=H, regions=src, seqs=[])
    print(f"motioncheck: {s['name']}  H = {H:.0f} units after scale; {int(body.sum())} body vertices; regions: {src}")
    if floating: print('floating subject: foot drift is not measured')
    print(f"real band = min..max over {', '.join(M.SUBJECTS[k]['name'] for k in M.REAL if k != a.leave_out)}")
    for q in s['seqs']:
        d = ME.measure_seq(key, q, P0, H, body, reg, three_x=not a.no3x)
        d['joint_steps'] = joint_steps(key, q['sid'], body)
        d.pop('curves', None)
        kind = KIND.get(q['role'], 'attack')
        print(f"\n== {q['role']} {q['sid'] if q['sid'] < 900000 else ''} {q['what']}  ({d['kind']}; {d['cycles']} cycles = {d['seconds']:.2f} s = {d['server_ticks']:.2f} server ticks; "
              f"holds {d['hold_min']}-{d['hold_max']}{', constant' if d['constant_holds'] else ''})")
        print(f"   {'measure':46s} {'value':>8s}   {'real ' + kind + ': min / p25 / median / p75 / max':46s} mark")
        res = {}
        for name, label, get, fmt in METRICS:
            if name in SKIP.get(kind, ()) or (floating and name == 'feet'): continue
            v = get(d)
            if v is None: continue
            b = bands.get(kind, {}).get(name)
            mk = mark(v, b)
            res[name] = dict(value=v, band=b, mark=mk)
            bs = ' / '.join(fmt.format(b[x]) for x in ('min', 'p25', 'median', 'p75', 'max')) if b else '-'
            print(f"   {label:46s} {fmt.format(v):>8s}   {bs:46s} {mk}")
        if floating: print('   feet: none (the body floats: its lowest vertex is over 4% of H above the floor)')
        elif d.get('feet', {}).get('n_parts'):
            f = d['feet']; print(f"   feet: {f['planted_2pct']} of {f['n_parts']} foot parts stay within 2% H; worst part drifts {f['worst_drift_pct']:.1f}% H ({f['median_drift_units']:.1f} units median)")
        d['check'] = res; out['seqs'].append(d)
    lows = [(q['role'], n) for q in out['seqs'] for n, r in q['check'].items() if r['mark'] in ('LOW', 'HIGH')]
    soft = [(q['role'], n, r['mark']) for q in out['seqs'] for n, r in q['check'].items() if r['mark'] in ('low', 'high')]
    print(f"\n{len(lows)} measures OUTSIDE every real sequence: " + ', '.join(f'{r}:{n}' for r, n in lows))
    print(f"{len(soft)} more outside the real middle half: " + ', '.join(f'{r}:{n}({m})' for r, n, m in soft))
    if a.json: M.jdump(a.json, out)


if __name__ == '__main__':
    main()
