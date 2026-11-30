"""Walk / death / idle (and attack weapon-path) anatomy of the 7 real bosses and Arm B.

usage: wd_measure.py [KEY ...]     -> data/wd-KEY.json  (+ data/wdcurves-KEY.json, per-cycle curves for the boards)

Everything is measured on the POSES THE CLIENT SHOWS at every 20 ms cycle (bmlib.per_cycle: a classic frame is held for
its length; a weighted keyframe animation is sampled at every cycle), after the NPC definition's scale, h = up.
H = vertical extent of the body in the stand's first pose.  Bands used below (stand pose heights, fraction of H):
  hip band       0.38-0.58 H        shoulder band 0.68-0.86 H        head = top 12 % of H
Feet = body vertices within 4 % of H of the floor in the stand pose, split into feet by connected spatial clusters
(xz distance < 6 % H) - 2 feet for a biped, one per leg tip for Araxxor.

WALK  (looping; T = cycles of one loop; travel = NPC speed 128 units per 30 cycles = 4.27 units / cycle)
  holds / hold_cv / distinct_holds   frame-hold pattern of the loop (classic only; weighted keys are 1 cycle)
  rate_stutter     median |ln(v[k+1]/v[k])| over successive frame changes, v[k] = body displacement of change k / hold
                   before it: how unevenly the figure APPEARS to move from one shown frame to the next (0 = even)
  foot: contact_frac, lift_pct (sole height max, % H), lift_peaks (local maxima of the sole in one swing: 1 = clean arc),
        contact_slide (units / cycle the planted sole moves backward, fitted line) and slide_ratio (/ travel speed),
        slide_wobble_pct (RMS of the planted sole about that line, % H: drag / skate jitter), lateral_drift_pct,
        pop (largest change of the sole's vertical speed between frames / median: knee pop)
  hip_bounce_pct (peak-to-peak of the hip band height), bounce_h2 (share of the bounce's spectrum at 2 per loop),
  sway_pct (hip band x, first harmonic amplitude x 2), hip_yaw / shoulder_yaw ranges (deg) and twist_corr
  (correlation of the two yaw curves; negative = counter-rotation), weapon tip: amp_pct, hf_share (energy at harmonic
  >= 3 of the tip path: wobble / twitch), lag_cycles (tip x behind hip-band x, first harmonic phase), seam_ratio
  (last -> first frame step / median step).
DEATH
  top_curve (max body height / standing top), final_top_pct, t10 / t50 / t90 of the top's drop (% of length),
  fall_cycles = t90 - t10, hold means before / during / after the fall, beats = speed peaks >= 20 % of the highest
  separated by a valley under 60 % of the smaller one, region_t50 (cycle each region's centroid has dropped half its
  total), region_spread, hip_lead (head t50 - hip t50: > 0 the hips drop first = buckle; < 0 tip-over),
  rigidity: Kabsch of the body to the stand pose on every frame; at the most-rotated frame theta (deg) and
  nonrigid_pct (RMS residual, % H); articulation = residual / mean displacement over the fall (0 = falls like a plank),
  settle_rebound_pct (rise of the centroid after it first reaches 95 % of its drop), final_hold, opacity (classic).
IDLE
  break_192 / break_512 (1 - min IoU vs stand frame 0 at the faithful 1x camera; Arm B Stage-4 'profile break'),
  breath_pct (shoulder band height peak-to-peak), tip amp / hf_share / reversals per loop, seam_ratio, active share.
ATTACKS
  weapon tip path length (H), tip peak speed (H / s), hf_share, the cycle of peak tip speed (% of length).
"""
import sys, math, collections, pathlib
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import wdlib as W
M = W.M
TRAVEL = 128 / 30.0


def displayed(key, sid):
    r = M.track(key, sid)
    pc = M.per_cycle(r)
    return r, pc


def key_changes(pc):
    return [t for t in range(1, len(pc)) if pc[t] != pc[t - 1]]


def harmonics(x, n=6):
    """|X_k| for k = 0..n of a looping curve"""
    X = np.fft.rfft(np.asarray(x, float) - np.mean(x))
    return np.abs(X[:n + 1]) / len(x) * 2


def phase1(x):
    X = np.fft.rfft(np.asarray(x, float) - np.mean(x))
    return float(np.angle(X[1])) if len(X) > 1 else 0.0


def feet_clusters(P0, body, H, key, reg=None):
    m = M.load(key)
    hs = P0[:, 1]; floor = max(hs[body].min(), 0)
    idx = np.nonzero(body & (hs < floor + 0.04 * H))[0]
    if len(idx) == 0: return []
    par = list(range(len(idx)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    xz = P0[idx][:, [0, 2]]
    for i in range(len(idx)):
        d = np.linalg.norm(xz[i + 1:] - xz[i], axis=1)
        for j in np.nonzero(d < 0.06 * H)[0]: par[f(i)] = f(i + 1 + j)
    groups = collections.defaultdict(list)
    for i in range(len(idx)): groups[f(i)].append(idx[i])
    out = [np.array(g) for g in groups.values() if len(g) >= (3 if key in W.BEAST else 8)]
    if reg is not None:                                   # a staff butt or a prop on the floor is not a foot
        out = [g for g in out if (reg[g] == 'props').mean() < 0.5] or out
    out.sort(key=lambda g: P0[g, 0].mean())
    return out


def tip_vertex(P0, body, reg, H, prefer=('props',)):
    """weapon / prop tip: the body vertex of `prefer` regions (else arms) farthest from the torso centroid"""
    cen = P0[body].mean(0)
    for regs in (prefer, ('arms',)):
        sel = np.nonzero(body & np.isin(reg, regs))[0]
        if len(sel) >= 8:
            d = np.linalg.norm(P0[sel] - cen, axis=1)
            return int(sel[np.argmax(d)]), regs[0]
    return None, None


def band(P0, body, lo, hi, H, reg=None, drop=('arms', 'props', 'legs')):
    """body vertices whose stand height is in [lo, hi] H; with regions, limbs and props are left out (the trunk only)"""
    h = P0[:, 1] - P0[body, 1].min()
    b = body & (h >= lo * H) & (h <= hi * H)
    if reg is not None:
        for d in (drop, ('arms', 'props')):
            c = b & ~np.isin(reg, d)
            if c.sum() >= 20: return c
    return b


def tip_stats(Xt, H, loop=True):
    """Xt (T,3) tip position per cycle"""
    T = len(Xt)
    d = Xt - Xt.mean(0)
    amp = float(np.ptp(Xt, 0).max() / H * 100)
    if loop:
        hf = []; tot = []
        for a in range(3):
            X = np.abs(np.fft.rfft(d[:, a])) ** 2
            tot.append(X[1:].sum()); hf.append(X[3:].sum())
        hf_share = float(sum(hf) / max(sum(tot), 1e-9))
    else:
        hf_share = None
    vel = np.linalg.norm(np.diff(Xt, axis=0, append=Xt[:1] if loop else Xt[-1:]), axis=1)
    # direction reversals on the dominant axis
    ax = int(np.argmax(np.ptp(Xt, 0)))
    dv = np.diff(Xt[:, ax]); dv = dv[np.abs(dv) > 1e-6]
    rev = int((np.sign(dv[1:]) != np.sign(dv[:-1])).sum()) if len(dv) > 1 else 0
    return dict(amp_pct=amp, hf_share=hf_share, reversals=rev, path_H=float(vel.sum() / H),
                v_peak_Hps=float(W.box(vel).max() / H / M.TICK), v_peak_cycle_pct=100 * float(np.argmax(W.box(vel))) / T)


def common(key):
    body, reg, src = W.body_mask(key)
    st = W.seq_of_role(key, 'stand')['sid']
    r0 = M.track(key, st)
    P0 = r0['poses'][r0['order'][0]]
    H = float(np.ptp(P0[body, 1]))
    return body, reg, src, P0, H


def holds_info(r, pc, body_P, H):
    L = np.array(r['lengths'])
    ch = key_changes(pc)
    out = dict(kind=r['kind'], cycles=len(pc), entries=len(L))
    if r['kind'] == 'classic':
        out.update(holds=L.tolist(), hold_mean=float(L.mean()), hold_cv=float(L.std() / L.mean()), distinct_holds=sorted(set(L.tolist())))
    # effective holds = cycles between visible pose changes (>0.1 % H)
    T = len(pc)
    steps = np.zeros(T)
    for t in range(1, T):
        if pc[t] != pc[t - 1]: steps[t] = np.linalg.norm(body_P[pc[t]] - body_P[pc[t - 1]], axis=-1).mean()
    vis = [t for t in range(1, T) if steps[t] > 1e-3 * H]
    eh = np.diff([0] + vis + [T]) if vis else np.array([T])
    out.update(eff_hold_mean=float(eh.mean()), eff_hold_median=float(np.median(eh)), eff_hold_max=int(eh.max()))
    return out, steps


def rate_stutter(pc, body_P, loop=True, H=None):
    """median |ln(v[k+1]/v[k])|, v = displacement of the frame change / cycles the previous frame was held.
    Only VISIBLE changes count (mean body step > 0.1 % H): a weighted rig sampled every cycle that barely moves for
    a few cycles is a hold, as it is on screen."""
    T = len(pc)
    thr = 1e-3 * (H if H else np.ptp(body_P[0][:, 1]))
    seq = [pc[0]]; hold = [1]
    for t in range(1, T):
        if np.linalg.norm(body_P[pc[t]] - body_P[seq[-1]], axis=-1).mean() > thr: seq.append(pc[t]); hold.append(1)
        else: hold[-1] += 1
    if loop and len(seq) > 1 and seq[-1] == seq[0]:
        hold[0] += hold.pop(); seq.pop()
    n = len(seq)
    if n < 3: return None, []
    v = []
    for k in range(n if loop else n - 1):
        d = np.linalg.norm(body_P[seq[(k + 1) % n]] - body_P[seq[k]], axis=-1).mean()
        v.append(d / hold[k])
    v = np.array(v)
    good = v > 1e-6
    lr = []
    for k in range(len(v) - (0 if loop else 1)):
        a, b = v[k], v[(k + 1) % len(v)]
        if a > 1e-6 and b > 1e-6: lr.append(abs(math.log(b / a)))
    return (float(np.median(lr)) if lr else None), v.tolist()


def walk(key, q, body, reg, P0, H):
    r, pc = displayed(key, q['sid']); T = len(pc)
    P = r['poses']; Pc = P[pc]                                    # (T, nv, 3)
    out, steps = holds_info(r, pc, P[:, body], H)
    out['rate_stutter'], vcurve = rate_stutter(pc, P[:, body], H=H)
    seam = np.linalg.norm(P[pc[0], body] - P[pc[-1], body], axis=-1).mean()
    med = np.median([s for s in steps if s > 0]) if (steps > 0).any() else 1
    out['seam_ratio'] = float(seam / med)
    feet = feet_clusters(P0, body, H, key, reg)
    fo = []; contact_dz = []
    for g in feet:
        sole = Pc[:, g, 1].min(1)
        sole = sole - sole.min()
        pos = Pc[:, g].mean(1)
        # stance = the half of the loop in which this foot is lowest (a planted foot is flat there)
        order = np.argsort(sole, kind='stable'); con = np.zeros(T, bool); con[order[:T // 2]] = True
        ground = sole < 0.01 * H
        swing = ~con
        lift = float(sole.max() / H * 100)
        # sole height peaks inside each swing run
        peaks = []
        for s, e in _runs_c(swing):
            seg = [sole[t % T] for t in range(s, e)]
            # count frame-level local maxima on the shown frames (collapse holds)
            vals = [seg[0]] + [seg[i] for i in range(1, len(seg)) if seg[i] != seg[i - 1]]
            pk = sum(1 for i in range(1, len(vals) - 1) if vals[i] > vals[i - 1] and vals[i] >= vals[i + 1] and vals[i] > 0.005 * H)
            peaks.append(pk)
        # planted slide: linear fit of z (and x) against time over each contact run
        slides, wob, lat = [], [], []
        for s, e in sorted(_runs_c(con), key=lambda r: r[0] - r[1])[:1]:      # the longest stance run
            tt = np.arange(s, e); z = np.array([pos[t % T, 2] for t in tt]); x = np.array([pos[t % T, 0] for t in tt])
            a, b = np.polyfit(tt, z, 1); slides.append(a)
            wob.append(np.sqrt(((z - (a * tt + b)) ** 2).mean()))
            lat.append(np.ptp(x))
        vz = np.diff(sole, append=sole[:1])
        ch = [t for t in range(T) if abs(vz[t]) > 1e-9]
        acc = np.abs(np.diff([vz[t] for t in ch])) if len(ch) > 2 else np.array([0.0])
        fo.append(dict(n=int(len(g)), x=float(P0[g, 0].mean()), ground_frac=float(ground.mean()),
                       stance_flat_pct=float(np.ptp(sole[con]) / H * 100), stance_runs=len(_runs_c(con)), lift_pct=lift,
                       stride_pct=float(np.ptp(pos[:, 2]) / H * 100), stride_units=float(np.ptp(pos[:, 2])),
                       lift_peaks=peaks, contact_slide=float(np.mean(slides)) if slides else None,
                       slide_wobble_pct=float(np.mean(wob) / H * 100) if wob else None,
                       lateral_drift_pct=float(np.mean(lat) / H * 100) if lat else None,
                       pop=float(acc.max() / max(np.median(acc), 1e-6)) if acc.size else None,
                       sole_curve=(sole / H * 100).round(2).tolist(), z_curve=((pos[:, 2] - pos[:, 2].mean()) / H * 100).round(2).tolist()))
        contact_dz += slides
    out['feet'] = fo
    if contact_dz:
        sl = float(np.median(np.abs(contact_dz)))
        md = lambda k: float(np.median([f[k] for f in fo if f[k] is not None]))
        out.update(contact_slide=sl, slide_ratio=sl / TRAVEL, forward_sign=-int(np.sign(np.median(contact_dz))),
                   slide_wobble_pct=md('slide_wobble_pct'), lift_pct=md('lift_pct'), ground_frac=md('ground_frac'),
                   stance_flat_pct=md('stance_flat_pct'), stride_pct=md('stride_pct'), pop=md('pop'),
                   stride_over_travel=md('stride_units') / (TRAVEL * T / 2), n_feet=len(fo))
    hip = band(P0, body, 0.38, 0.58, H, reg); sho = band(P0, body, 0.68, 0.86, H, reg)
    hh = Pc[:, hip, 1].mean(1); hx = Pc[:, hip, 0].mean(1)
    hb = harmonics(hh)
    out.update(hip_bounce_pct=float(np.ptp(hh) / H * 100), bounce_h2=float(hb[2] / max(hb[1:].sum(), 1e-9)),
               bounce_peaks=_loop_peaks(hh, 0.15 * np.ptp(hh)), bounce_asym=_bounce_asym(hh),
               sway_pct=float(harmonics(hx)[1] * 2 / H * 100))
    arm = body & (reg == 'arms')
    yh = np.array([W.yaw_of(P0[hip], Pc[t][hip]) for t in range(T)])
    ys = np.array([W.yaw_of(P0[sho], Pc[t][sho]) for t in range(T)])
    corr = float(np.corrcoef(yh, ys)[0, 1]) if np.ptp(yh) > 0.2 and np.ptp(ys) > 0.2 else None
    out.update(hip_yaw_deg=float(np.ptp(yh)), shoulder_yaw_deg=float(np.ptp(ys)), twist_corr=corr,
               rel_twist_deg=float(np.ptp(ys - yh)))
    tip, treg = tip_vertex(P0, body, reg, H)
    if tip is not None:
        Xt = Pc[:, tip]
        ts = tip_stats(Xt, H)
        lag = (phase1(hx) - phase1(Xt[:, 0]))
        ts['lag_cycles'] = float(((lag + math.pi) % (2 * math.pi) - math.pi) / (2 * math.pi) * T)
        if arm.sum() >= 8 and treg != 'arms':
            ax = int(np.argmax(np.ptp(Xt, 0)))
            ac = Pc[:, arm, ax].mean(1)
            la = phase1(ac) - phase1(Xt[:, ax])
            ts['lag_vs_arms_cycles'] = float(((la + math.pi) % (2 * math.pi) - math.pi) / (2 * math.pi) * T)
        ts['region'] = treg
        out['tip'] = ts
        out['tip_curve'] = ((Xt - Xt.mean(0)) / H * 100).round(2).tolist()
    out['curves'] = dict(hip_h=((hh - hh.mean()) / H * 100).round(2).tolist(), hip_x=((hx - hx.mean()) / H * 100).round(2).tolist(),
                         hip_yaw=yh.round(2).tolist(), shoulder_yaw=ys.round(2).tolist(), rate=vcurve)
    return out


def _bounce_asym(hh):
    """the two step peaks of the hip bounce, starting the loop at its lowest point: |p1 - p2| / peak-to-peak
    (0 = both steps alike; large = one step rises more than the other, a limp)"""
    h = np.roll(np.asarray(hh, float), -int(np.argmin(hh))); T = len(h)
    a, b = h[:T // 2].max(), h[T // 2:].max()
    return float(abs(a - b) / max(np.ptp(h), 1e-9))


def spread_speed(pc, steps):
    """per-cycle speed with each frame change's displacement spread over the cycles the previous frame was held
    (what the eye reads as speed on a held-frame animation; a weighted 1-cycle key is unchanged)"""
    T = len(pc); out = np.zeros(T); last = 0
    for t in range(1, T):
        if pc[t] != pc[t - 1]:
            out[last:t] = steps[t] / (t - last); last = t
    return out


def _runs_lin(mask):
    out = []; s = None
    for i, v in enumerate(list(mask) + [False]):
        if v and s is None: s = i
        if not v and s is not None: out.append((s, i)); s = None
    return out


def _runs_c(mask):
    """runs of True in a LOOP (a run across the seam is joined); returns (start, end) with end possibly > T"""
    T = len(mask); m = list(mask)
    if all(m): return [(0, T)]
    if not any(m): return []
    s0 = next(i for i in range(T) if not m[i])
    out = []; s = None
    for k in range(T + 1):
        i = (s0 + k) % T; v = m[i] if k < T else False
        if v and s is None: s = s0 + k
        if not v and s is not None: out.append((s, s0 + k)); s = None
    return out


def _loop_peaks(x, prom):
    x = np.asarray(x); T = len(x)
    vals = []; idx = []
    for t in range(T):
        if not vals or x[t] != vals[-1]: vals.append(x[t]); idx.append(t)
    n = len(vals)
    if n < 3: return 0
    pk = 0
    for i in range(n):
        if vals[i] > vals[i - 1] and vals[i] >= vals[(i + 1) % n]:
            lo = min(min(vals[max(0, i - n // 4):i] or [vals[i]]), min(vals[i + 1:i + 1 + n // 4] or [vals[i]]))
            if vals[i] - lo >= prom: pk += 1
    return pk


def death(key, q, body, reg, P0, H):
    r, pc = displayed(key, q['sid']); T = len(pc)
    P = r['poses']; Pc = P[pc]
    out, steps = holds_info(r, pc, P[:, body], H)
    top0 = P0[body, 1].max()
    top = Pc[:, body, 1].max(1)
    out['top_curve'] = (top / top0 * 100).round(1).tolist()
    out['final_top_pct'] = float(top[-1] / top0 * 100)
    out['min_top_pct'] = float(top.min() / top0 * 100)
    drop = top[0] - top; tot = drop.max()
    def tfrac(f): return int(np.argmax(drop >= f * tot)) if tot > 0 else 0
    t10, t50, t90 = tfrac(0.1), tfrac(0.5), tfrac(0.9)
    out.update(t10=t10, t50=t50, t90=t90, t10_pct=100 * t10 / T, t50_pct=100 * t50 / T, t90_pct=100 * t90 / T,
               fall_cycles=t90 - t10, fall_share=(t90 - t10) / T)
    # holds per phase
    L = np.array(r['lengths']); t0 = np.array(r['t0'])
    def hm(a, b):
        sel = (t0 >= a) & (t0 < b)
        return float(L[sel].mean()) if sel.any() else None
    if r['kind'] == 'classic':
        out.update(hold_pre=hm(0, t10), hold_fall=hm(t10, t90 + 1), hold_post=hm(t90 + 1, T))
    # speed and beats
    v = W.box(spread_speed(pc, steps) / H * 100, 6)
    out['speed_curve'] = v.round(3).tolist()
    out['beats'] = _beats(v)
    # regions
    rb = reg
    rt = {}
    for name in ('head', 'torso', 'arms', 'props', 'legs'):
        sel = body & (rb == name)
        if sel.sum() < 8: continue
        c = Pc[:, sel, 1].mean(1); dr = c[0] - c; tt = dr.max()
        rt[name] = dict(t50=int(np.argmax(dr >= 0.5 * tt)) if tt > 0.02 * H else None, drop_pct=float(tt / H * 100),
                        curve=((c) / H * 100).round(1).tolist())
    hip = band(P0, body, 0.38, 0.58, H, reg); hd = band(P0, body, 0.88, 1.01, H)
    for name, sel in (('hipband', hip), ('headband', hd)):
        c = Pc[:, sel, 1].mean(1); dr = c[0] - c; tt = dr.max()
        rt[name] = dict(t50=int(np.argmax(dr >= 0.5 * tt)) if tt > 0.02 * H else None, drop_pct=float(tt / H * 100),
                        curve=(c / H * 100).round(1).tolist())
    out['regions'] = rt
    ts = [d['t50'] for k, d in rt.items() if k in ('head', 'torso', 'arms', 'props', 'legs') and d['t50'] is not None]
    out['region_spread'] = int(max(ts) - min(ts)) if ts else None
    out['region_spread_pct'] = 100 * out['region_spread'] / T if ts else None
    if rt['hipband']['t50'] is not None and rt['headband']['t50'] is not None:
        out['hip_lead'] = rt['headband']['t50'] - rt['hipband']['t50']
    # rigidity
    th, res, disp = [], [], []
    for k in range(len(P)):
        R, t, rms = W.kabsch(P0[body], P[k, body])
        th.append(W.rot_angle(R)); res.append(rms)
        disp.append(np.linalg.norm(P[k, body] - P0[body], axis=-1).mean())
    th = np.array(th)[pc]; res = np.array(res)[pc]; disp = np.array(disp)[pc]
    km = int(np.argmax(th))
    out.update(theta_max=float(th.max()), nonrigid_at_theta_pct=float(res[km] / H * 100),
               nonrigid_final_pct=float(res[-1] / H * 100),
               articulation=float(res[t10:t90 + 1].mean() / max(disp[t10:t90 + 1].mean(), 1e-6)) if t90 > t10 else None,
               articulation_final=float(res[-1] / max(disp[-1], 1e-6)))
    # drop stages on the body centroid height (a kneel plateau between two drops = 2 stages)
    cen = Pc[:, body, 1].mean(1)
    cs = W.box(cen, 6); dcs = -np.diff(cs, prepend=cs[:1]); tot_c = cen[0] - cen.min()
    stages = []
    if tot_c > 0.02 * H:
        falling = dcs > 0.12 * dcs.max()
        for s0, e0 in _runs_lin(falling):
            dd = cs[max(s0 - 1, 0)] - cs[min(e0, T - 1)]
            if dd >= 0.10 * tot_c: stages.append(dict(start=int(s0), end=int(e0), drop_pct_of_total=round(100 * dd / tot_c, 1)))
    out['drop_stages'] = stages; out['n_drop_stages'] = len(stages)
    out['centroid_final_pct'] = float(cen[-1] / max(cen[0], 1e-6) * 100)
    cdr = cen[0] - cen
    if tot_c > 0:
        for f in (10, 50, 90): out[f'c_t{f}_pct'] = 100 * int(np.argmax(cdr >= f / 100 * tot_c)) / T
    sp = spread_speed(pc, steps) / H * 100
    out['stagger_activity'] = float(sp[:max(t10, 1)].mean())
    out['fall_speed'] = float(sp[t10:t90 + 1].mean()) if t90 > t10 else None
    # settle
    cd = cen[0] - cen; ct = cd.max()
    t95 = int(np.argmax(cd >= 0.95 * ct)) if ct > 0 else T - 1
    after = cen[t95:]
    out['settle_rebound_pct'] = float((after.max() - after[0]) / H * 100) if len(after) else 0.0
    # is the fallen trunk actually ON the ground? lowest point of the trunk (torso / head regions, else the hip band) at the
    # end, % H above the floor (the floor = the stand pose's lowest point, 0). A body propped on one foot hangs in the air.
    trunk = body & np.isin(reg, ['torso', 'head'])
    if trunk.sum() < 20: trunk = band(P0, body, 0.38, 1.01, H)
    out['trunk_clearance_pct'] = float(Pc[-1, trunk, 1].min() / H * 100)
    out['final_low_pct'] = float(Pc[-1, body, 1].min() / H * 100)
    out['settle_motion_pct'] = float(np.linalg.norm(Pc[-1, body] - Pc[t95, body], axis=-1).mean() / H * 100)
    out['t95'] = t95
    held = 0
    for t in range(T - 1, -1, -1):
        if np.linalg.norm(Pc[t, body] - Pc[-1, body], axis=-1).mean() < 0.002 * H: held += 1
        else: break
    out['final_hold'] = held
    op = M.opacity(key, r)
    opc = [op[k] for k in pc]
    out['opacity_final'] = float(opc[-1])
    out['fade_start_pct'] = float(100 * next((t for t in range(T) if opc[t] < opc[0] - 0.02), T) / T)
    out['opacity_curve'] = [round(x, 3) for x in opc]
    out['theta_curve'] = th.round(1).tolist(); out['nonrigid_curve'] = (res / H * 100).round(2).tolist()
    return out


def _beats(v):
    v = np.asarray(v); T = len(v); pk = v.max()
    if pk <= 0: return []
    cands = [t for t in range(1, T - 1) if v[t] > v[t - 1] and v[t] >= v[t + 1] and v[t] >= 0.2 * pk]
    beats = []
    for t in cands:
        if not beats: beats.append(t); continue
        p = beats[-1]
        valley = v[p:t + 1].min()
        if valley < 0.6 * min(v[p], v[t]): beats.append(t)
        elif v[t] > v[p]: beats[-1] = t
    return [dict(cycle=int(t), pct=round(100 * t / T, 1), v=round(float(v[t]), 3)) for t in beats]


def idle(key, q, body, reg, P0, H):
    r, pc = displayed(key, q['sid']); T = len(pc)
    P = r['poses']; Pc = P[pc]
    out, steps = holds_info(r, pc, P[:, body], H)
    out['rate_stutter'], _ = rate_stutter(pc, P[:, body], H=H)
    seam = np.linalg.norm(P[pc[0], body] - P[pc[-1], body], axis=-1).mean()
    med = np.median([s for s in steps if s > 0]) if (steps > 0).any() else 1
    out['seam_ratio'] = float(seam / med) if med else None
    sho = band(P0, body, 0.68, 0.86, H, reg)
    sh =Pc[:, sho, 1].mean(1)
    out['breath_pct'] = float(np.ptp(sh) / H * 100)
    out['breath_peaks'] = _loop_peaks(sh, 0.15 * max(np.ptp(sh), 1e-9))
    dmax = np.linalg.norm(Pc[:, body] - Pc[0, body][None], axis=-1).max(0)
    out['active_1pct'] = float((dmax > 0.01 * H).mean())
    feet = feet_clusters(P0, body, H, key, reg)
    out['feet_drift_pct'] = float(max(np.linalg.norm(Pc[:, g][:, :, [0, 2]] - Pc[0, g][None, :, [0, 2]], axis=-1).max() for g in feet) / H * 100) if feet else None
    tip, treg = tip_vertex(P0, body, reg, H)
    if tip is not None:
        out['tip'] = tip_stats(Pc[:, tip], H); out['tip']['region'] = treg
        # per shown frame, how far the tip jumps (distinct poses in display order, loop): CV = std / mean.
        # Even motion = low CV; a joint that ticks one integer unit on some frames and none on others = high CV.
        seq = [pc[0]] + [pc[t] for t in range(1, T) if pc[t] != pc[t - 1]]
        if len(seq) > 1 and seq[-1] == seq[0]: seq = seq[:-1]
        js = np.array([np.linalg.norm(P[seq[(k + 1) % len(seq)], tip] - P[seq[k], tip]) for k in range(len(seq))])
        out['tip']['step_cv'] = float(js.std() / max(js.mean(), 1e-9))
        out['tip']['step_max_pct'] = float(js.max() / H * 100)
        out['tip']['still_frames'] = int((js < 0.002 * H).sum())
        out['tip']['frames'] = len(js)
        out['tip_curve'] = ((Pc[:, tip] - Pc[:, tip].mean(0)) / H * 100).round(2).tolist()
    for yaw in (192, 512):
        allp = np.concatenate([P0[None], P], 0)
        mk, lo = M.masks(key, r, yaw=yaw, focal=M.FOCAL1, poses=allp)
        ious = np.array([M.iou(mk[1 + k], mk[0]) for k in range(len(P))])[pc]
        out[f'break_{yaw}'] = float(1 - ious.min())
        out[f'iou_curve_{yaw}'] = ious.round(3).tolist()
    return out


def attack(key, q, body, reg, P0, H):
    r, pc = displayed(key, q['sid']); T = len(pc)
    P = r['poses']; Pc = P[pc]
    out, steps = holds_info(r, pc, P[:, body], H)
    tip, treg = tip_vertex(P0, body, reg, H)
    if tip is not None:
        ts = tip_stats(Pc[:, tip], H, loop=False)
        # jerk of the tip path: share of frame changes where the tip REVERSES direction (angle > 120 deg between steps)
        X = Pc[:, tip]; ch = [0] + key_changes(pc)
        pts = np.array([X[t] for t in ch])
        d = np.diff(pts, axis=0); n = np.linalg.norm(d, axis=1)
        ok = n > 0.005 * H
        dd = d[ok] / n[ok][:, None]
        cosv = (dd[1:] * dd[:-1]).sum(1) if len(dd) > 1 else np.array([1.0])
        ts['sharp_turns'] = int((cosv < -0.5).sum())
        ts['region'] = treg
        out['tip'] = ts
        out['tip_curve'] = ((X - X.mean(0)) / H * 100).round(2).tolist()
    v = W.box(steps / H * 100)
    out['speed_curve'] = v.round(3).tolist()
    out['v_peak_Hps'] = float(v.max() / 100 / M.TICK)
    if 'tip' in out:
        tv = W.box(np.linalg.norm(np.diff(Pc[:, tip], axis=0, prepend=Pc[:1, tip]), axis=1))
        out['tip']['peak_minus_body_peak_pct'] = 100 * float(np.argmax(tv) - np.argmax(v)) / T
    out['peak_pct'] = 100 * float(np.argmax(v)) / T
    return out


def measure(key):
    body, reg, src, P0, H = common(key)
    s = M.SUBJECTS[key]
    res = dict(key=key, npc=s['npc'], name=s['name'], group=s['group'], H=H, regions_source=src,
               beast=key in W.BEAST, weighted=M.load(key)['weighted'], seqs={})
    curves = {}
    for q in s['seqs']:
        role = q['role']
        if role == 'walk': d = walk(key, q, body, reg, P0, H)
        elif role == 'death': d = death(key, q, body, reg, P0, H)
        elif role == 'stand': d = idle(key, q, body, reg, P0, H)
        else: d = attack(key, q, body, reg, P0, H)
        d.update(role=role, sid=q['sid'], what=q['what'])
        big = {k: d.pop(k) for k in list(d) if k.endswith('_curve') or k in ('curves',)}
        for f in d.get('feet', []):
            big.setdefault('feet', []).append(dict(sole=f.pop('sole_curve'), z=f.pop('z_curve')))
        for k2 in ('regions',):
            if k2 in d:
                for nm, rr in d[k2].items(): big.setdefault('regions', {})[nm] = rr.pop('curve')
        curves[str(q['sid'])] = big
        res['seqs'][str(q['sid'])] = d
        print(summary_line(key, d), flush=True)
    W.jdump(W.DATA / f'wd-{key}.json', res)
    W.jdump(W.DATA / f'wdcurves-{key}.json', curves)
    return res


def summary_line(key, d):
    role = d['role']; f = lambda x, p=2: '-' if x is None else (f'{x:.{p}f}' if isinstance(x, float) else str(x))
    if role == 'walk':
        return (f"{key:10s} walk  {d['cycles']:3d}c holds {d.get('distinct_holds', 'w')} cv {f(d.get('hold_cv'))} stutter {f(d['rate_stutter'])} "
                f"seam {f(d['seam_ratio'])} | feet {d.get('n_feet')} lift {f(d.get('lift_pct'), 1)}% ground {f(d.get('ground_frac'))} "
                f"flat {f(d.get('stance_flat_pct'), 1)}% stride/travel {f(d.get('stride_over_travel'))} slide x{f(d.get('slide_ratio'))} asym {f(d.get('bounce_asym'))} "
                f"wob {f(d.get('slide_wobble_pct'))}% pop {f(d.get('pop'), 1)} | bounce {f(d['hip_bounce_pct'], 1)}% h2 {f(d['bounce_h2'])} "
                f"sway {f(d['sway_pct'], 1)}% | yaw hip {f(d['hip_yaw_deg'], 1)} sh {f(d['shoulder_yaw_deg'], 1)} corr {f(d['twist_corr'])} | "
                f"tip amp {f(d.get('tip', {}).get('amp_pct'), 1)}% hf {f(d.get('tip', {}).get('hf_share'))} lag {f(d.get('tip', {}).get('lag_cycles'), 1)} lag_arm {f(d.get('tip', {}).get('lag_vs_arms_cycles'), 1)}")
    if role == 'death':
        return (f"{key:10s} death {d['cycles']:3d}c final {f(d['final_top_pct'], 1)}% t10/50/90 {d['t10']}/{d['t50']}/{d['t90']} fall {d['fall_cycles']}c "
                f"holds pre/fall/post {f(d.get('hold_pre'), 1)}/{f(d.get('hold_fall'), 1)}/{f(d.get('hold_post'), 1)} beats {len(d['beats'])} "
                f"stages {d['n_drop_stages']} c_final {f(d['centroid_final_pct'], 0)}% stagger {f(d['stagger_activity'])} spread {d['region_spread']} hip_lead {d.get('hip_lead')} theta {f(d['theta_max'], 0)} nonrigid {f(d['nonrigid_at_theta_pct'], 1)}% "
                f"artic {f(d['articulation'])} rebound {f(d['settle_rebound_pct'], 1)}% hold_end {d['final_hold']} op {f(d['opacity_final'])}")
    if role == 'stand':
        return (f"{key:10s} idle  {d['cycles']:3d}c break {f(d['break_192'])}/{f(d['break_512'])} breath {f(d['breath_pct'], 1)}% "
                f"stutter {f(d['rate_stutter'])} seam {f(d['seam_ratio'])} active {f(d['active_1pct'])} feet {f(d['feet_drift_pct'])} | tip cv {f(d.get('tip', {}).get('step_cv'))} still {d.get('tip', {}).get('still_frames')}/{d.get('tip', {}).get('frames')} max {f(d.get('tip', {}).get('step_max_pct'))}% amp "
                f"{f(d.get('tip', {}).get('amp_pct'), 1)}% hf {f(d.get('tip', {}).get('hf_share'))} rev {d.get('tip', {}).get('reversals')}")
    t = d.get('tip', {})
    return (f"{key:10s} {role:6s}{d['sid']:6d} {d['cycles']:3d}c v_peak {f(d['v_peak_Hps'])} H/s at {f(d['peak_pct'], 0)}% | tip path {f(t.get('path_H'))}H "
            f"peak {f(t.get('v_peak_Hps'))}H/s at {f(t.get('v_peak_cycle_pct'), 0)}% sharp {t.get('sharp_turns')} amp {f(t.get('amp_pct'), 0)}%")


if __name__ == '__main__':
    keys = sys.argv[1:] or W.ALL
    for k in keys: measure(k)
