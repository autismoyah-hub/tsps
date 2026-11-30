"""Q3: classic skeleton craft of the real bosses - joint tree, what each joint does in stand / walk / attacks / death,
rotation step sizes, and HOW THE FEET STAY PLANTED (counterfactual re-posing with the legs or the root frozen).

usage: bm_joints.py [KEY ...]   (classic subjects; default branda nex tekton araxxor nightmare vorkath)
       -> data/joints-KEY.json, work/tree-KEY.txt
Tree recovery is research-skeleton/skelread.py's (blocks = origin + following groups; parent = the block with the
smallest label list that contains this one's), re-implemented here so nothing is written into that folder.
Angles: one stored unit = 360/256 = 1.40625 degrees; stored bytes are read as signed (-128..127).
"""
import sys, json, pathlib, collections, math
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bmlib as M
import bm_measure as ME
A = M.A
DEG = 360 / 256


def blocks_of(base):
    out = []; cur = None
    for i, t in enumerate(base['types']):
        if t == 0:
            cur = dict(origin=i, groups=[], pivot=set(base['labels'][i]), moved=set(), kinds=[]); out.append(cur)
        else:
            if cur is None:
                cur = dict(origin=None, groups=[], pivot=set(), moved=set(), kinds=[]); out.append(cur)
            cur['groups'].append(i); cur['kinds'].append(t)
            if t in (1, 2, 3): cur['moved'] |= set(base['labels'][i])
    return out


def tree_of(blocks):
    parent = [None] * len(blocks)
    for b, Bk in enumerate(blocks):
        if not Bk['moved']: continue
        best = None
        for a, Ab in enumerate(blocks):
            if a == b or not Ab['moved']: continue
            if Bk['moved'] < Ab['moved'] or (Bk['moved'] == Ab['moved'] and a < b):
                if best is None or len(Ab['moved']) < len(blocks[best]['moved']) or (len(Ab['moved']) == len(blocks[best]['moved']) and a > best):
                    best = a
        parent[b] = best
    return parent


def owner_of(blocks):
    own = {}
    for b, Bk in enumerate(blocks):
        for l in Bk['moved']:
            if l not in own or len(Bk['moved']) < len(blocks[own[l]]['moved']): own[l] = b
    return own


def sgn(v): return ((int(v) + 128) % 256) - 128


def circ_range(vals):
    """per axis: the smallest arc (in stored units) that holds every value, angles being modulo 256"""
    out = []
    for a in np.asarray(vals, int).T:
        u = np.unique(np.mod(a, 256))
        if len(u) < 2: out.append(0); continue
        gaps = np.diff(np.r_[u, u[0] + 256])
        out.append(int(256 - gaps.max()))
    return np.array(out, float)


def circ_steps(vals):
    d = np.diff(np.asarray(vals, int), axis=0)
    return np.abs(((d + 128) % 256) - 128)


def analyse(key):
    s = M.SUBJECTS[key]; m = M.load(key)
    body, reg, src = ME.body_vertices(key)
    P0, st = ME.stand_ref(key)
    H = float(np.ptp(P0[body, 1]))
    r0 = M.track(key, st); base = r0['base_def']; bid = r0['base']
    blocks = blocks_of(base); parent = tree_of(blocks); own = owner_of(blocks)
    labels = m['L']
    nl = len(set(labels.tolist()))
    depth = [0] * len(blocks)
    def dep(b):
        d = 0
        while parent[b] is not None: b = parent[b]; d += 1
        return d
    depth = [dep(b) for b in range(len(blocks))]
    allmoved = set().union(*[Bk['moved'] for Bk in blocks])
    joints = []
    for b, Bk in enumerate(blocks):
        ownl = [l for l, o in own.items() if o == b]
        vsel = np.isin(labels, ownl)
        bsel = vsel & body
        region = collections.Counter(reg[bsel].tolist()).most_common(1)[0][0] if bsel.any() else ('vfx/ground' if vsel.any() else '-')
        piv = np.isin(labels, list(Bk['pivot']))
        pivot = P0[piv].mean(0) if piv.any() else None
        cx = float(P0[vsel, 0].mean()) if vsel.any() else 0.0
        side = 'C' if abs(cx) < 0.06 * H else ('R' if cx < 0 else 'L')
        joints.append(dict(block=b, origin=Bk['origin'], groups=Bk['groups'], kinds=''.join({1: 'T', 2: 'R', 3: 'S', 5: 'A'}[k] for k in Bk['kinds']),
                           parent=parent[b], depth=depth[b], moved_labels=len(Bk['moved']), own_labels=len(ownl), own_vertices=int(vsel.sum()),
                           region=region, side=side, pivot_h_pct=None if pivot is None else float(pivot[1] / H * 100),
                           pivot=None if pivot is None else pivot.round(1).tolist(),
                           order=('child-first' if parent[b] is not None and parent[b] > b else ('parent-first' if parent[b] is not None else 'root')),
                           whole_body=len(Bk['moved']) >= 0.9 * len(allmoved)))
    # ---- per sequence
    usage = {}
    for q in s['seqs']:
        r = M.track(key, q['sid'])
        if r['kind'] != 'classic': continue
        fr = [r['frames'][k] for k in r['order']]
        per = {}
        steps_all = []
        for j in joints:
            for g in j['groups']:
                t = base['types'][g]
                vals = np.array([[sgn(x) if t == 2 else x for x in f['groups'].get(g, [128 if t == 3 else 0] * 3)] for f in fr], float)
                if t == 2:
                    rng = circ_range(vals); mx = np.abs(vals).max(0)
                    st_ = circ_steps(np.vstack([vals, vals[:1]]) if q['role'] in ('stand', 'walk') else vals).max(1) if len(vals) > 1 else np.zeros(1)
                    if rng.max() > 0 and j['region'] in ('torso', 'head', 'arms', 'legs', 'props'): steps_all += [float(x) for x in st_ if x > 0]
                    per.setdefault(j['block'], {})['rot'] = dict(range_steps=rng.tolist(), range_deg=float(rng.max() * DEG), max_abs_deg=float(mx.max() * DEG),
                                                                 max_step_deg=float(st_.max() * DEG), median_step=float(np.median(st_[st_ > 0])) if (st_ > 0).any() else 0.0,
                                                                 values=vals.astype(int).tolist())
                elif t == 1:
                    per.setdefault(j['block'], {})['move'] = dict(range_units=np.ptp(vals, 0).tolist(), max_abs=np.abs(vals).max(0).tolist(), values=vals.astype(int).tolist())
                elif t == 3:
                    per.setdefault(j['block'], {})['scale'] = dict(range=np.ptp(vals, 0).tolist(), min=vals.min(0).tolist(), max=vals.max(0).tolist())
                elif t == 5:
                    per.setdefault(j['block'], {})['alpha'] = dict(range=float(np.ptp(vals[:, 0])), max=float(vals[:, 0].max()))
            if j['origin'] is not None:
                off = np.array([f['groups'].get(j['origin'], [0, 0, 0]) for f in fr], float)
                if np.abs(off).max() > 0: per.setdefault(j['block'], {})['pivot_offset'] = np.abs(off).max(0).tolist()
        moving = {b: d for b, d in per.items() if d.get('rot', {}).get('range_deg', 0) >= 2 * DEG or max(d.get('move', {}).get('range_units', [0])) > 1}
        byreg = collections.defaultdict(list)
        for b, d in per.items():
            if 'rot' in d and d['rot']['range_deg'] > 0: byreg[joints[b]['region']].append(d['rot']['range_deg'])
        usage[str(q['sid'])] = dict(role=q['role'], what=q['what'], joints_moving=len(moving), joints_total=len(joints),
                                    step_median=float(np.median(steps_all)) if steps_all else 0, step_p90=float(np.percentile(steps_all, 90)) if steps_all else 0,
                                    step_max=float(max(steps_all)) if steps_all else 0,
                                    region_range_deg={k: dict(n=len(v), median=float(np.median(v)), max=float(max(v))) for k, v in byreg.items()},
                                    per_joint=per)
    # ---- planted feet: counterfactual re-posing
    hs = P0[:, 1]; foot = body & (hs < max(hs[body].min(), 0) + 0.04 * H)
    leg_blocks = [j['block'] for j in joints if j['region'] == 'legs' and not j['whole_body']]
    root_blocks = [j['block'] for j in joints if j['whole_body']]
    rest = [list(map(int, v)) for v in m['V']]; lab = [int(l) for l in labels]
    def pose_without(frame, drop_blocks):
        f = dict(frame); g2 = dict(frame['groups'])
        for b in drop_blocks:
            for g in blocks[b]['groups']: g2.pop(g, None)
        f['groups'] = g2
        v = [list(x) for x in rest]; A.apply_frame(v, lab, f, base)
        P = M._scale(np.array(v)[None], m['scale'])[0]; P[:, 1] *= -1
        return P
    planted = {}
    for q in s['seqs']:
        if q['role'] not in ('stand', 'melee', 'special', 'magic', 'ranged'): continue
        r = M.track(key, q['sid'])
        if r['kind'] != 'classic' or not foot.any(): continue
        res = {}
        for name, drop in (('actual', []), ('legs_frozen', leg_blocks), ('root_frozen', root_blocks)):
            if name != 'actual' and not drop: continue
            Ps = [pose_without(f, drop) for f in r['frames']] if drop else list(r['poses'])
            Ps = np.array(Ps)[r['order']]
            hor = np.linalg.norm(Ps[:, foot][:, :, [0, 2]] - Ps[0, foot][None][:, :, [0, 2]], axis=-1).max(0)
            lift = (Ps[:, foot, 1] - Ps[0, foot, 1][None]).max(0)
            res[name] = dict(drift_median_pct=float(np.median(hor) / H * 100), drift_p90_pct=float(np.percentile(hor, 90) / H * 100),
                             lift_median_pct=float(np.median(lift) / H * 100))
        # root motion in this sequence
        rm = {}
        for b in root_blocks:
            for g in blocks[b]['groups']:
                t = base['types'][g]
                vals = np.array([[sgn(x) if t == 2 else x for x in r['frames'][k]['groups'].get(g, [128 if t == 3 else 0] * 3)] for k in r['order']], float)
                rm[f"g{g}{'TRSA'[[1, 2, 3, 5].index(t)] if t in (1, 2, 3, 5) else t}"] = dict(range=np.ptp(vals, 0).tolist(), max_abs=np.abs(vals).max(0).tolist())
        res['root_channels'] = rm
        planted[str(q['sid'])] = dict(role=q['role'], what=q['what'], **res)
    out = dict(key=key, npc=s['npc'], base=bid, groups=len(base['types']), group_kinds=dict(collections.Counter(M.A.KIND.get(t, str(t)) for t in base['types'])),
               blocks=len(blocks), joints_with_moves=sum(1 for b in blocks if b['moved']), labels_on_mesh=nl, H=H,
               order_counts=dict(collections.Counter(j['order'] for j in joints)), max_depth=max(depth),
               region_joints=dict(collections.Counter(j['region'] for j in joints if j['own_vertices'])),
               foot_vertices=int(foot.sum()), leg_blocks=leg_blocks, root_blocks=root_blocks,
               joints=joints, usage=usage, planted=planted, regions_source=src)
    M.jdump(M.DATA / f'joints-{key}.json', out)
    # text tree
    lines = [f"{s['name']} (npc {s['npc']}), base {bid}: {len(base['types'])} groups, {len(blocks)} blocks, {nl} labels on the mesh, max depth {max(depth)}; H = {H:.0f} units",
             "block [kinds] region side pivot-height owned-vertices order | rotation range in degrees per sequence (stand walk attacks.. death)"]
    sids = [q['sid'] for q in s['seqs'] if str(q['sid']) in usage]
    kids = collections.defaultdict(list)
    for j in joints: kids[j['parent']].append(j['block'])
    def show(b, d):
        j = joints[b]
        rr = ' '.join(f"{usage[str(x)]['per_joint'].get(b, {}).get('rot', {}).get('range_deg', 0):4.0f}" for x in sids)
        lines.append(f"{'  ' * d}j{b:<3d} [{j['kinds']}] {j['region']:6s} {j['side']} piv {j['pivot_h_pct'] if j['pivot_h_pct'] is None else round(j['pivot_h_pct'])}% "
                     f"own {j['own_vertices']} {j['order']} | {rr}")
        for c in kids[b]: show(c, d + 1)
    for b in kids[None]: show(b, 0)
    lines.append('sequences: ' + ' '.join(f"{x}({usage[str(x)]['role']})" for x in sids))
    (M.WORK / f'tree-{key}.txt').write_text('\n'.join(lines), encoding='utf-8')
    print(f"{key}: base {bid}, {len(base['types'])} groups, {len(blocks)} blocks, depth {max(depth)}, orders {out['order_counts']}")
    for sid, u in usage.items():
        print(f"   {sid} {u['role']:8s} joints moving {u['joints_moving']:3d}/{u['joints_total']} step median {u['step_median']:.1f} p90 {u['step_p90']:.1f} max {u['step_max']:.0f} units; "
              + ', '.join(f"{k} {v['median']:.0f}/{v['max']:.0f}deg" for k, v in sorted(u['region_range_deg'].items())))
    for sid, p in planted.items():
        print(f"   feet {sid} {p['role']:8s} " + ' | '.join(f"{k} drift {v['drift_median_pct']:.2f}% lift {v['lift_median_pct']:.2f}%" for k, v in p.items() if isinstance(v, dict) and 'drift_median_pct' in v))
    return out


if __name__ == '__main__':
    for k in (sys.argv[1:] or ['branda', 'nex', 'tekton', 'araxxor', 'nightmare', 'vorkath']): analyse(k)
