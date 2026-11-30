"""Measure every sequence of every subject: timing, 3D motion, silhouettes at the faithful 1x / 3x cameras, beats,
feet, regions, death profile.  usage: bm_measure.py [KEY ...]  -> data/measure-KEY.json (+ data/curves-KEY.json)

Definitions (all in MOTION.md section 0):
  H            boss height = vertical extent of the stand's first pose (after the definition's scale)
  step(t)      mean distance the body's vertices move between the poses shown at cycle t-1 and t (classic poses are
               HELD, so a classic step is 0 inside a hold and the whole jump on the cycle the next frame appears)
  v(t)         step box-filtered over 4 cycles (80 ms), centred: the same window for classic and weighted, so a held
               classic pose and a per-cycle keyframe pose are measured alike.  % of H per cycle.
  snap         peak v / median v over the sequence (peak / mean also kept)
  beats        strike peak = the last speed peak within 80% of the highest that comes before 75% of the length;
               strike = the run of cycles around it with v >= 0.5 of it; apex hold = the run with
               v < 0.25 peak that ends at most 2 cycles before the strike starts; anticipation = everything before
               the hold (or before the strike when there is no hold); recovery = everything after the strike.
  break        1 - min over the sequence of IoU(silhouette, the stand's first silhouette)   (1x, yaw 192 / 512)
  lag-4 change 1 - mean IoU(silhouette at t, silhouette at t-4)  (how much the outline changes in 80 ms)
"""
import sys, json, pathlib, math, collections
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bmlib as M

W = 4                       # smoothing window, cycles


def box(x, w=W):
    x = np.asarray(x, float)
    if len(x) == 0: return x
    k = np.ones(w) / w
    pad = np.concatenate([np.repeat(x[:1], w), x, np.repeat(x[-1:], w)])
    y = np.convolve(pad, k, mode='same')[w:-w]
    return y


def runs(mask):
    """[(start, end_exclusive)] of True runs"""
    out = []; s = None
    for i, v in enumerate(list(mask) + [False]):
        if v and s is None: s = i
        if not v and s is not None: out.append((s, i)); s = None
    return out


def beats(v):
    T = len(v)
    if T < 3 or v.max() <= 0: return None
    p = int(np.argmax(v)); pk = v[p]
    # an attack's wind-up is often as fast as its hit: among the speed peaks within 80% of the highest, the LAST one
    # before 75% of the length is taken as the strike (the first one is then part of the anticipation)
    cand = [t for t in range(1, T - 1) if v[t] >= v[t - 1] and v[t] >= v[t + 1] and v[t] >= 0.8 * pk and t < 0.75 * T]
    if cand: p = cand[-1]
    pk_global = pk; pk = v[p]
    a = p
    while a > 0 and v[a - 1] >= 0.5 * pk: a -= 1
    b = p
    while b < T - 1 and v[b + 1] >= 0.5 * pk: b += 1
    strike = (a, b + 1)
    # apex hold: low-speed run ending within 2 cycles before the strike
    hold = None
    low = v < 0.25 * pk
    for s, e in runs(low):
        if e <= a and a - e <= 2: hold = (s, e)
    ant_end = hold[0] if hold else a
    ant = (0, ant_end)
    rec = (b + 1, T)
    f = lambda r: (r[1] - r[0]) if r else 0
    return dict(peak_cycle=p, peak_pct=100 * p / T, strike_peak_over_global=float(pk / pk_global), first_peak_cycle=int(np.argmax(v)), anticipation=f(ant), hold=f(hold), strike=f(strike), recovery=f(rec),
                anticipation_pct=100 * f(ant) / T, hold_pct=100 * f(hold) / T, strike_pct=100 * f(strike) / T, recovery_pct=100 * f(rec) / T,
                ranges=dict(anticipation=ant, hold=hold, strike=strike, recovery=rec))


def yaw_angle(P0, P1):
    """rotation about the vertical axis taking the xz cloud P0 to P1 (least squares), degrees"""
    a = P0[:, [0, 2]] - P0[:, [0, 2]].mean(0); b = P1[:, [0, 2]] - P1[:, [0, 2]].mean(0)
    s = (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum(); c = (a * b).sum()
    return math.degrees(math.atan2(s, c))


def body_vertices(key):
    m = M.load(key)
    reg, src = M.regions_of(key)
    painted = m['drawn'] & (m['A'] < 254)
    vf = np.zeros(len(m['V']), bool); vf[m['F'][painted].ravel()] = True
    opaque = np.zeros(len(m['V']), bool); opaque[m['F'][painted & (m['A'] < 30)].ravel()] = True
    body = vf & opaque & ~np.isin(reg, ['ground', 'vfx'])
    return body, reg, src


def stand_ref(key):
    s = M.SUBJECTS[key]
    st = [q for q in s['seqs'] if q['role'] == 'stand'][0]['sid']
    r = M.track(key, st)
    return r['poses'][r['order'][0]], st


def mask_set(key, r, P0, yaw, focal):
    """masks of [stand pose 0] + the sequence's distinct poses on one canvas"""
    allp = np.concatenate([P0[None], r['poses']], 0)
    mk, lo = M.masks(key, r, yaw=yaw, focal=focal, poses=allp)
    return mk[0], mk[1:], lo


def measure_seq(key, q, P0, H, body, reg, three_x=True):
    r = M.track(key, q['sid'])
    pc = M.per_cycle(r); T = len(pc)
    P = r['poses']
    loop = q['role'] in ('stand', 'walk')
    # ---- timing
    L = np.array(r['lengths'])
    out = dict(role=q['role'], sid=q['sid'], what=q['what'], kind=r['kind'], cycles=T, seconds=T * M.TICK, server_ticks=T / M.SERVER_TICK,
               entries=len(L), distinct=len(P), hold_min=int(L.min()), hold_median=float(np.median(L)), hold_max=int(L.max()),
               hold_mean=float(L.mean()), constant_holds=bool(L.min() == L.max()),
               holds=[int(x) for x in L] if r['kind'] == 'classic' else None, loop_frames=r['seq'].get('loop_frames'),
               priority=r['seq'].get('priority'))
    # ---- 3D motion, body vertices
    Pb = P[:, body]
    disp_pose = np.linalg.norm(Pb - P0[body][None], axis=-1)              # (distinct, nb) distance from stand pose 0
    step = np.zeros(T); step_tip = np.zeros(T)
    for t in range(1, T):
        if pc[t] != pc[t - 1]:
            d = np.linalg.norm(Pb[pc[t]] - Pb[pc[t - 1]], axis=-1)
            step[t] = d.mean(); step_tip[t] = np.percentile(d, 95)
    wrap = np.linalg.norm(Pb[pc[0]] - Pb[pc[-1]], axis=-1)
    if loop:
        step[0] = wrap.mean(); step_tip[0] = np.percentile(wrap, 95)
    ret = np.linalg.norm(Pb[pc[-1]] - P0[body], axis=-1)                    # last pose -> stand pose 0
    chg = [t for t in range(1, T) if step[t] > 1e-3 * H]                    # cycles on which the shown pose changes visibly
    eh = np.diff([0] + chg + [T]) if chg else np.array([T])
    out.update(eff_hold_min=int(eh.min()), eff_hold_median=float(np.median(eh)), eff_hold_max=int(eh.max()), eff_hold_mean=float(eh.mean()),
               pose_changes=len(chg))
    v = box(step) / H * 100; vt = box(step_tip) / H * 100                   # % of H per cycle
    med = float(np.median(v)); mean = float(v.mean()); pk = float(v.max())
    out.update(v_peak=pk, v_median=med, v_mean=mean, snap=pk / med if med > 1e-9 else None, snap_mean=pk / mean if mean > 0 else None,
               tip_v_peak=float(vt.max()), tip_v_median=float(np.median(vt)),
               v_peak_Hps=pk / 100 / M.TICK, path_H=float(step.sum() / H),
               return_pop_pct=float(ret.mean() / H * 100), return_pop_tip_pct=float(np.percentile(ret, 95) / H * 100),
               wrap_pct=float(wrap.mean() / H * 100))
    D = disp_pose.mean(1)[pc] / H * 100; Dt = np.percentile(disp_pose, 95, axis=1)[pc] / H * 100
    out.update(disp_max=float(D.max()), disp_tip_max=float(Dt.max()), disp_max_cycle=int(D.argmax()), disp_max_pct=100 * float(D.argmax()) / T,
               farthest_vertex_H=float(disp_pose.max() / H))
    if not loop: out['beats'] = beats(v)
    # ---- vertical / lateral
    cen = Pb.mean(1)[pc]; top = P[:, body, 1].max(1)[pc]; low = P[:, body, 1].min(1)[pc]
    out.update(centroid_h_range_pct=float(np.ptp(cen[:, 1]) / H * 100), top_h_range_pct=float(np.ptp(top) / H * 100),
               centroid_x_range_pct=float(np.ptp(cen[:, 0]) / H * 100), centroid_z_range_pct=float(np.ptp(cen[:, 2]) / H * 100),
               low_h_range_pct=float(np.ptp(low) / H * 100))
    # ---- active share
    dmax = np.linalg.norm(Pb - Pb[pc[0]][None], axis=-1).max(0)
    out.update(active_share_1pct=float((dmax > 0.01 * H).mean()), active_share_3pct=float((dmax > 0.03 * H).mean()))
    # ---- regions: speed curves, peak lag vs torso, twist
    regs = {}
    rb = reg[body]
    for name in sorted(set(rb.tolist())):
        sel = rb == name
        if sel.sum() < 8: continue
        st = np.zeros(T)
        for t in range(1, T):
            if pc[t] != pc[t - 1]: st[t] = np.linalg.norm(Pb[pc[t], sel] - Pb[pc[t - 1], sel], axis=-1).mean()
        if loop: st[0] = np.linalg.norm(Pb[pc[0], sel] - Pb[pc[-1], sel], axis=-1).mean()
        vr = box(st) / H * 100
        tw = [yaw_angle(Pb[pc[0], sel], Pb[k, sel]) for k in range(len(P))]
        twc = np.array(tw)[pc]
        regs[name] = dict(n=int(sel.sum()), v_peak=float(vr.max()), peak_cycle=int(vr.argmax()), v_mean=float(vr.mean()),
                          disp_max=float(np.linalg.norm(Pb[:, sel] - P0[body][sel][None], axis=-1).mean(1).max() / H * 100),
                          twist_range_deg=float(np.ptp(twc)), curve=vr.round(3).tolist())
    if 'torso' in regs:
        for name, d in regs.items():
            d['lag_vs_torso'] = d['peak_cycle'] - regs['torso']['peak_cycle']
            a = np.asarray(regs['torso']['curve']) - np.mean(regs['torso']['curve']); b = np.asarray(d['curve']) - np.mean(d['curve'])
            best, bl = -1e9, 0
            for lag in range(-12, 13):
                if lag >= 0: c = (a[:T - lag] * b[lag:]).sum()
                else: c = (a[-lag:] * b[:T + lag]).sum()
                if c > best: best, bl = c, lag
            d['xcorr_lag_vs_torso'] = bl
    out['regions'] = regs
    # ---- feet (body vertices low in the stand pose)
    hs = P0[:, 1]; foot = body & (hs < max(hs[body].min(), 0) + 0.04 * H)
    m = M.load(key)
    if M.SUBJECTS[key].get('feet'): foot = np.isin(m['L'], M.SUBJECTS[key]['feet'])      # foot labels given (motioncheck --feet)
    part = np.array([max(w, key=lambda t: t[1])[0] if w else -1 for w in m['W']], int) if m['weighted'] else m['L']
    feet = []
    if foot.sum():
        for pid in sorted(set(part[foot].tolist())):
            sel = foot & (part == pid)
            if sel.sum() < 1: continue
            X = P[:, sel]                                                   # (distinct, n, 3)
            Xc = X[pc]
            hor0 = np.linalg.norm(Xc[:, :, [0, 2]] - Xc[0][None, :, [0, 2]], axis=-1).max(0)      # vs this sequence's first pose
            lift0 = (Xc[:, :, 1] - Xc[0][None, :, 1]).max(0)
            hor_s = np.linalg.norm(Xc[:, :, [0, 2]] - P0[sel][None, :, [0, 2]], axis=-1).max(0)   # vs stand pose 0
            feet.append(dict(part=int(pid), n=int(sel.sum()), drift_units=float(np.median(hor0)), drift_pct=float(np.median(hor0) / H * 100),
                             drift_max_pct=float(hor0.max() / H * 100), lift_pct=float(np.median(lift0) / H * 100),
                             drift_vs_stand_pct=float(np.median(hor_s) / H * 100), rest=P0[sel].mean(0).round(1).tolist()))
    big = [f for f in feet if f['n'] >= 4] or feet
    out['feet'] = dict(n_parts=len(big), planted_2pct=sum(f['drift_pct'] < 2 and f['lift_pct'] < 2 for f in big),
                       planted_1pct=sum(f['drift_pct'] < 1 and f['lift_pct'] < 1 for f in big),
                       median_drift_pct=float(np.median([f['drift_pct'] for f in big])) if big else None,
                       worst_drift_pct=float(max([f['drift_pct'] for f in big])) if big else None,
                       median_drift_units=float(np.median([f['drift_units'] for f in big])) if big else None,
                       parts=feet)
    # ---- death profile
    if q['role'] == 'death':
        topH = P0[body, 1].max()
        out['death'] = dict(top_curve_pct=(top / topH * 100).round(1).tolist(), centroid_curve_pct=(cen[:, 1] / max(P0[body, 1].mean(), 1) * 100).round(1).tolist(),
                            final_top_pct=float(top[-1] / topH * 100), final_centroid_pct=float(cen[-1, 1] / max(P0[body, 1].mean(), 1) * 100),
                            min_top_pct=float(top.min() / topH * 100))
        drop = cen[0, 1] - cen[:, 1]; tot = drop[-1]
        if abs(tot) > 1e-6:
            fr = drop / tot
            out['death'].update(t50=int(np.argmax(fr >= 0.5)), t90=int(np.argmax(fr >= 0.9)),
                                t50_pct=100 * int(np.argmax(fr >= 0.5)) / T, t90_pct=100 * int(np.argmax(fr >= 0.9)) / T)
        last = pc[-1]; held = 0
        for t in range(T - 1, -1, -1):
            if np.linalg.norm(Pb[pc[t]] - Pb[last], axis=-1).mean() < 0.002 * H: held += 1
            else: break
        out['death']['final_hold_cycles'] = held
        op = M.opacity(key, r); out['death']['opacity_curve'] = [round(op[k], 3) for k in pc]
        out['death']['final_opacity'] = op[pc[-1]]
    # ---- silhouettes
    sil = {}
    for yaw in (192, 512):
        for scale, focal in (('1x', M.FOCAL1), ('3x', 3 * M.FOCAL1)):
            if scale == '3x' and not three_x: continue
            m0, mk, lo = mask_set(key, r, P0, yaw, focal)
            iou0 = np.array([M.iou(mk[k], m0) for k in range(len(mk))])
            ious = iou0[pc]
            lag = [M.iou(mk[pc[t]], mk[pc[t - 4]]) if pc[t] != pc[t - 4] else 1.0 for t in range(4, T)] or [1.0]
            area0 = m0.sum()
            xor = np.zeros(T)
            for t in range(1, T):
                if pc[t] != pc[t - 1]: xor[t] = np.logical_xor(mk[pc[t]], mk[pc[t - 1]]).sum() / area0
            if loop: xor[0] = np.logical_xor(mk[pc[0]], mk[pc[-1]]).sum() / area0
            v2 = box(xor)
            ys = [np.nonzero(mk[k].any(1))[0] for k in range(len(mk))]
            topy = np.array([y.min() if len(y) else 0 for y in ys])[pc]
            h0 = np.nonzero(m0.any(1))[0]; hpx = int(h0.max() - h0.min() + 1)
            cx = np.array([np.nonzero(mk[k])[1].mean() if mk[k].any() else 0 for k in range(len(mk))])[pc]
            cy = np.array([np.nonzero(mk[k])[0].mean() if mk[k].any() else 0 for k in range(len(mk))])[pc]
            cv = box(np.r_[0, np.hypot(np.diff(cx), np.diff(cy))])
            apex = int(np.argmin(ious))
            sil[f'{scale}_{yaw}'] = dict(height_px=hpx, area0_px=int(area0), break_=float(1 - ious.min()), break_cycle=apex,
                                         break_pct_time=100 * apex / T, mean_iou0=float(ious.mean()), lag4_change=float(1 - np.mean(lag)),
                                         xor_peak=float(v2.max()), xor_median=float(np.median(v2)),
                                         snap2d=float(v2.max() / np.median(v2)) if np.median(v2) > 0 else None,
                                         top_bounce_px=int(np.ptp(topy)), centroid_v_peak_px=float(cv.max()), centroid_v_median_px=float(np.median(cv)),
                                         iou_curve=ious.round(3).tolist() if scale == '1x' else None, xor_curve=v2.round(4).tolist() if scale == '1x' else None)
    out['sil'] = sil
    out['curves'] = dict(v=v.round(4).tolist(), v_tip=vt.round(4).tolist(), disp=D.round(3).tolist(), step=(step / H * 100).round(4).tolist(),
                         top_h=(top / H * 100).round(2).tolist(), centroid_h=(cen[:, 1] / H * 100).round(2).tolist())
    return out


def measure(key, three_x=True):
    s = M.SUBJECTS[key]; m = M.load(key)
    body, reg, src = body_vertices(key)
    P0, st = stand_ref(key)
    H = float(np.ptp(P0[body, 1]))
    res = dict(key=key, npc=s['npc'], name=s['name'], group=s['group'], verdict=s['verdict'], weighted=m['weighted'], scale=m['scale'],
               size=m['size'], vertices=int(len(m['V'])), faces=int(len(m['F'])), body_vertices=int(body.sum()), H=H,
               extent=np.ptp(P0[body], 0).round(1).tolist(), L=float(np.ptp(P0[body], 0).max()),
               top=float(P0[body, 1].max()), bottom=float(P0[body, 1].min()), regions_source=src,
               region_counts=dict(collections.Counter(reg[body].tolist())), seqs=[])
    for q in s['seqs']:
        try:
            d = measure_seq(key, q, P0, H, body, reg, three_x)
        except Exception as e:
            import traceback; traceback.print_exc(); d = dict(role=q['role'], sid=q['sid'], what=q['what'], error=repr(e))
        res['seqs'].append(d)
        if 'error' not in d:
            b = d.get('beats') or {}
            print(f"{key:10s} {q['role']:8s} {q['sid']:6d} {d['cycles']:4d} cyc ({d['seconds']:.2f} s) holds {d['hold_min']}-{d['hold_max']} "
                  f"v peak {d['v_peak']:.2f} med {d['v_median']:.2f} snap {d['snap'] or 0:.1f} | disp {d['disp_max']:.1f}% | "
                  f"break1x {d['sil']['1x_192']['break_']:.2f} | beats A{b.get('anticipation_pct', 0):.0f} H{b.get('hold_pct', 0):.0f} "
                  f"S{b.get('strike_pct', 0):.0f} R{b.get('recovery_pct', 0):.0f} | feet {d['feet']['planted_2pct']}/{d['feet']['n_parts']} "
                  f"drift {d['feet']['median_drift_pct'] or 0:.1f}%", flush=True)
    curves = {str(d['sid']): d.pop('curves') for d in res['seqs'] if 'curves' in d}
    M.jdump(M.DATA / f'measure-{key}.json', res)
    M.jdump(M.DATA / f'curves-{key}.json', curves)
    return res


if __name__ == '__main__':
    keys = [a for a in sys.argv[1:] if not a.startswith('--')] or list(M.SUBJECTS)
    for k in keys: measure(k, three_x='--no3x' not in sys.argv)
