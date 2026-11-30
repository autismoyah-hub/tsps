"""study_humanoid.py: what makes a humanoid boss's WALK read fluid / weighty and its ATTACK read authored / impactful,
measured on the poses the client shows at every 20 ms cycle (research-boss-motion posing port, read only, via rmlib).

usage: study_humanoid.py [KEY ...]          default: sol akkha vardorvis branda kaelith_v2   -> data/humanoid-KEY.json
       study_humanoid.py --table            print the comparison table from data/humanoid-*.json (-> data/humanoid-table.txt)
       (KEY may also be a subject registered by checks.py, e.g. rigmotion)

METHOD ("virtual joints" from vertex regions; the same code for classic and weighted rigs). On the stand's first pose
(P0, after the NPC scale, h = up), with the research-boss-anatomy regions (legs / arms / head / props / torso) and H =
the body's height:
  pelvis   = torso vertices at 0.38-0.56 H        chest = torso vertices at 0.66-0.84 H        head = head region
  each leg = legs-region vertices on one side (x sign), rings as fractions of that leg's top height: hip 0.82-1.0,
             knee 0.45-0.60, ankle 0.08-0.20
  foot     = wd_measure.feet_clusters (body vertices within 4 % H of the floor, clustered)
  weapon tip = wd_measure.tip_vertex (props vertex farthest from the torso centroid); off hand = the lowest quarter of the
             arms vertices on the side away from the weapon
Every cycle each segment's best rigid turn from P0 (Kabsch) gives its yaw (about up), roll (lateral axis tilting up/down)
and pitch (lean forward +); joint points are centroids of the posed rings. Forward = the direction opposite to the
planted foot's slide in the walk. Knee flexion = 180 - angle(hip, knee, ankle) in degrees (includes any drawn bend).
Phases are given in fractions of a STEP (half a walk loop) after that side's heel contact (sole first within 1 % H).
Every number is a description of real bosses, not an owner-approved rule.
"""
import sys, math, json, pathlib
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import rmlib as RL
W, M = RL.W, RL.M
import wd_measure as D

SUBJ = ['sol', 'akkha', 'vardorvis', 'branda', 'kaelith_v2']
TRAVEL = 128 / 30.0


# ------------------------------------------------------------------------------------------------ geometry
def seg_angles(R, fwd):
    """yaw (deg, + = front turns toward +x... reported signed), pitch (lean forward +), roll (deg) of a rotation R that
    maps rest -> posed, in (x, h, z) coordinates with forward = (0, 0, fwd)"""
    f = R @ np.array([0.0, 0.0, fwd]); l = R @ np.array([1.0, 0.0, 0.0])
    yaw = math.degrees(math.atan2(f[0], f[2] * fwd))
    pitch = -math.degrees(math.asin(max(-1, min(1, f[1]))))
    roll = math.degrees(math.asin(max(-1, min(1, l[1]))))
    return yaw, pitch, roll


def track_seg(Pc, idx, P0):
    R = []; c = []
    for t in range(len(Pc)):
        r, _, _ = W.kabsch(P0[idx], Pc[t][idx]); R.append(r); c.append(Pc[t][idx].mean(0))
    return R, np.array(c)


def angles(Rs, fwd):
    return np.array([seg_angles(r, fwd) for r in Rs])          # (T, 3) yaw, pitch, roll


def unwrap_deg(a): return np.degrees(np.unwrap(np.radians(a)))


def runs_cyclic(mask):
    T = len(mask); out = []
    if mask.all(): return [(0, T)]
    if not mask.any(): return []
    s0 = int(np.argmin(mask))                                   # start scanning from a False
    t = 0
    while t < T:
        i = (s0 + t) % T
        if mask[i]:
            u = t
            while u + 1 < T and mask[(s0 + u + 1) % T]: u += 1
            out.append((i, u - t + 1)); t = u + 1
        else: t += 1
    return out                                                  # (start index, length)


def phase_after(event, onset, T):
    """phase of `event` in fractions of a step (T/2) after `onset` (cyclic)"""
    return float(((event - onset) % T) / (T / 2.0))


def lag_cycles(a, b, T):
    """cycles by which b's first harmonic trails a's (positive = b later)"""
    pa = np.angle(np.fft.rfft(a - np.mean(a))[1]); pb = np.angle(np.fft.rfft(b - np.mean(b))[1])
    d = pa - pb
    return float(((d + math.pi) % (2 * math.pi) - math.pi) / (2 * math.pi) * T)


def h1(x): return float(np.abs(np.fft.rfft(np.asarray(x) - np.mean(x)))[1] / len(x) * 2) if len(x) > 2 else 0.0


# ------------------------------------------------------------------------------------------------ subject setup
def setup(key):
    if key == 'kaelith_v2': RL.register_kaelith()
    body, reg, src, P0, H = D.common(key)
    floor = P0[body, 1].min(); h = (P0[:, 1] - floor) / H
    torso = body & (reg == 'torso')
    S = dict(key=key, body=body, reg=reg, P0=P0, H=H, h=h, src=src)
    S['pelvis'] = np.nonzero(torso & (h >= 0.38) & (h <= 0.56))[0]
    S['chest'] = np.nonzero(torso & (h >= 0.66) & (h <= 0.84))[0]
    S['head'] = np.nonzero(body & (reg == 'head'))[0]
    if len(S['pelvis']) < 12: S['pelvis'] = np.nonzero(D.band(P0, body, 0.38, 0.56, H, reg))[0]
    if len(S['chest']) < 12: S['chest'] = np.nonzero(D.band(P0, body, 0.66, 0.84, H, reg))[0]
    cx = P0[body, 0].mean()
    legs = body & (reg == 'legs')
    if legs.sum() < 30: legs = body & (h < 0.5)
    S['legs'] = {}
    for side, sg in (('L', -1), ('R', 1)):
        lg = legs & (np.sign(P0[:, 0] - cx) == sg)
        rings = {}
        top = h[lg].max() if lg.sum() else 0.5                     # rings relative to THIS leg's own span (floor .. its top)
        for nm, lo, hi in (('hip', 0.82, 1.0), ('knee', 0.45, 0.60), ('ankle', 0.08, 0.20)):
            ix = np.nonzero(lg & (h >= lo * top) & (h <= hi * top))[0]
            rings[nm] = ix
        S.setdefault('leg_top', {})[side] = float(top)
        S['legs'][side] = rings
    feet = D.feet_clusters(P0, body, H, key, reg)
    S['feet'] = {('L' if P0[g, 0].mean() < cx else 'R'): g for g in feet[:2]} if len(feet) >= 2 else {}
    tip, treg = D.tip_vertex(P0, body, reg, H)
    S['tip'] = tip; S['tip_region'] = treg
    props = body & (reg == 'props')
    wside = np.sign(P0[props, 0].mean() - cx) if props.sum() >= 8 else np.sign(P0[tip, 0] - cx)
    S['weapon_side'] = 'R' if wside > 0 else 'L'
    arms = body & (reg == 'arms')
    off = arms & (np.sign(P0[:, 0] - cx) == -wside)
    if off.sum() >= 8:
        ho = h[off]; S['offhand'] = np.nonzero(off & (h <= np.percentile(ho, 25)))[0]
    else: S['offhand'] = np.array([], int)
    wa = arms & (np.sign(P0[:, 0] - cx) == wside)
    S['weaponhand'] = np.nonzero(wa & (h <= np.percentile(h[wa], 25)))[0] if wa.sum() >= 8 else np.array([], int)
    return S


def posed(key, sid):
    r, pc = D.displayed(key, sid)
    return r['poses'][pc]


# ------------------------------------------------------------------------------------------------ walk
def walk(S, sid):
    key, P0, H = S['key'], S['P0'], S['H']
    Pc = posed(key, sid); T = len(Pc)
    out = dict(sid=sid, cycles=T)
    # forward: opposite to the planted foot's slide
    slides = []
    for side, g in S['feet'].items():
        sole = Pc[:, g, 1].min(1); z = Pc[:, g, 2].mean(1)
        con = sole <= sole.min() + 0.01 * H
        dz = np.diff(z, append=z[:1])
        if con.sum() > 3: slides.append(np.median(dz[con]))
    fwd = -float(np.sign(np.median(slides))) if slides and abs(np.median(slides)) > 1e-6 else -1.0
    S['fwd'] = fwd; out['forward_sign'] = fwd
    Rp, cp = track_seg(Pc, S['pelvis'], P0); Rc, cc = track_seg(Pc, S['chest'], P0)
    ap = angles(Rp, fwd); ac = angles(Rc, fwd)
    ah = angles(track_seg(Pc, S['head'], P0)[0], fwd) if len(S['head']) >= 8 else None
    for a in (ap, ac): a[:, 0] = unwrap_deg(a[:, 0])
    ph = (cp[:, 1] - cp[:, 1].mean()) / H * 100; px = (cp[:, 0] - cp[:, 0].mean()) / H * 100
    out['pelvis'] = dict(drop_rise_pct=float(np.ptp(cp[:, 1]) / H * 100), h2_share=float(D.harmonics(cp[:, 1])[2] / max(D.harmonics(cp[:, 1])[1:].sum(), 1e-9)),
                         sway_pct=float(h1(cp[:, 0]) * 2 / H * 100), sway_ptp_pct=float(np.ptp(cp[:, 0]) / H * 100),
                         yaw_deg=float(np.ptp(ap[:, 0])), roll_deg=float(np.ptp(ap[:, 2])), pitch_deg=float(np.ptp(ap[:, 1])),
                         yaw_h1_deg=float(h1(ap[:, 0]) * 2), roll_h1_deg=float(h1(ap[:, 2]) * 2))
    rel = ac[:, 0] - ap[:, 0]
    corr = float(np.corrcoef(ap[:, 0], ac[:, 0])[0, 1]) if np.ptp(ap[:, 0]) > 0.3 and np.ptp(ac[:, 0]) > 0.3 else None
    out['chest'] = dict(yaw_deg=float(np.ptp(ac[:, 0])), yaw_h1_deg=float(h1(ac[:, 0]) * 2), roll_deg=float(np.ptp(ac[:, 2])),
                        pitch_deg=float(np.ptp(ac[:, 1])), counter_twist_deg=float(np.ptp(rel)), counter_h1_deg=float(h1(rel) * 2),
                        yaw_corr_with_pelvis=corr,
                        yaw_lag_vs_pelvis_cycles=lag_cycles(ap[:, 0], ac[:, 0], T) if np.ptp(ac[:, 0]) > 0.3 else None)
    if ah is not None:
        hc = track_seg(Pc, S['head'], P0)[1]
        out['head'] = dict(pitch_deg=float(np.ptp(ah[:, 1])), yaw_deg=float(np.ptp(unwrap_deg(ah[:, 0]))),
                           height_ptp_pct=float(np.ptp(hc[:, 1]) / H * 100),
                           pitch_over_chest_pitch=float(np.ptp(ah[:, 1]) / max(np.ptp(ac[:, 1]), 1e-6)))
    legs = {}; onsets = {}
    for side in ('L', 'R'):
        rg = S['legs'][side]; g = S['feet'].get(side)
        d = {}
        if all(len(rg[k]) >= 4 for k in ('hip', 'knee', 'ankle')):
            hp = Pc[:, rg['hip']].mean(1); kn = Pc[:, rg['knee']].mean(1); an = Pc[:, rg['ankle']].mean(1)
            u = hp - kn; v = an - kn
            ang = np.degrees(np.arccos(np.clip((u * v).sum(1) / np.linalg.norm(u, axis=1) / np.linalg.norm(v, axis=1), -1, 1)))
            flex = 180 - ang; d['knee_flex_curve'] = flex.round(2).tolist()
            u0 = P0[rg['hip']].mean(0) - P0[rg['knee']].mean(0); v0 = P0[rg['ankle']].mean(0) - P0[rg['knee']].mean(0)
            d['knee_flex_rest'] = float(180 - np.degrees(np.arccos(np.clip(u0 @ v0 / np.linalg.norm(u0) / np.linalg.norm(v0), -1, 1))))
            d['knee_flex_min'] = float(flex.min()); d['knee_flex_max'] = float(flex.max())
        if g is not None:
            sole = Pc[:, g, 1].min(1) - P0[S['body'], 1].min()
            con = sole <= max(sole.min(), 0) + 0.01 * H
            runs = runs_cyclic(con)
            if runs:
                st, ln = max(runs, key=lambda x: x[1]); onsets[side] = st
                d['contact_frac'] = float(con.mean()); d['contact_onset'] = int(st)
                d['lift_pct'] = float((sole.max() - sole.min()) / H * 100)
                # ankle pitch (toe up +) from the foot's rigid turn
                Rf, _ = track_seg(Pc, g, P0); af = angles(Rf, fwd)
                toe_up = -af[:, 1]
                d['ankle_pitch_range_deg'] = float(np.ptp(toe_up))
                d['ankle_at_contact_deg'] = float(toe_up[st])                                    # heel strike: toe up > 0
                d['ankle_mid_stance_deg'] = float(toe_up[(st + ln // 2) % T])
                d['ankle_at_toe_off_deg'] = float(toe_up[(st + ln) % T])                         # toe off: toe down < 0
                d['ankle_min_deg'] = float(toe_up.min()); d['ankle_max_deg'] = float(toe_up.max())
                d['ankle_curve'] = toe_up.round(2).tolist()
                if 'knee_flex_curve' in d:
                    f = np.array(d['knee_flex_curve'])
                    stance = [(st + k) % T for k in range(ln)]
                    d['knee_at_contact'] = float(f[st])
                    i_dip = stance[int(np.argmax(f[stance[:max(2, int(0.6 * ln))]]))]
                    d['knee_stance_dip_deg'] = float(f[i_dip] - f[st])                          # weight absorption: bend AFTER contact
                    d['knee_stance_dip_phase'] = phase_after(i_dip, st, T)
                    sw = [t for t in range(T) if not con[t]]
                    d['knee_swing_max'] = float(f[sw].max()) if sw else None
                    d['knee_swing_max_phase'] = phase_after(sw[int(np.argmax(f[sw]))], st, T) if sw else None
                    d['knee_stance_min'] = float(f[stance].min())
                # stride (fore-aft) and slide
                zz = Pc[:, g, 2].mean(1) * fwd
                d['stride_pct'] = float(np.ptp(zz) / H * 100)
                d['stride_units'] = float(np.ptp(zz))
        legs[side] = d
    out['legs'] = legs
    # phases relative to heel contact
    if onsets:
        side0 = 'L' if 'L' in onsets else next(iter(onsets)); st = onsets[side0]
        lo_ = int(np.argmin(cp[:, 1])); hi_ = int(np.argmax(cp[:, 1]))
        # one dip per step: fold to step phase (0..1)
        out['phase'] = dict(pelvis_low_after_contact=phase_after(lo_, st, T) % 1.0, pelvis_high_after_contact=phase_after(hi_, st, T) % 1.0,
                            ref_side=side0)
        # pelvis sways toward the stance leg? x of pelvis at mid-stance of that side relative to mean
        sg = -1 if side0 == 'L' else 1
        mid = (st + int(0.25 * T)) % T
        out['phase']['sway_toward_stance_leg'] = bool(np.sign(px[mid]) == sg)
        out['phase']['pelvis_yaw_at_contact_deg'] = float(ap[st, 0] - ap[:, 0].mean())
        out['phase']['chest_yaw_at_contact_deg'] = float(ac[st, 0] - ac[:, 0].mean())
    # weapon / off hand
    fz = lambda ix: Pc[:, ix].mean(1)[:, 2] * fwd
    if S['tip'] is not None:
        tz = Pc[:, S['tip'], 2] * fwd; tx = Pc[:, S['tip'], 0]
        st_side = 'L' if S['weapon_side'] == 'R' else 'R'                                         # contralateral leg
        g = S['feet'].get(st_side)
        out['weapon'] = dict(side=S['weapon_side'], tip_region=S['tip_region'], tip_fore_aft_pct=float(np.ptp(tz) / H * 100),
                             tip_ptp_pct=float(np.ptp(Pc[:, S['tip']], 0).max() / H * 100),
                             tip_sweep_over_stride=float(np.ptp(tz) / max(np.mean([legs[s].get('stride_units', np.nan) for s in legs if 'stride_units' in legs[s]]), 1e-6)))
        if g is not None:
            out['weapon']['lag_vs_contralateral_foot_cycles'] = lag_cycles(fz(g), tz, T)
            out['weapon']['lag_vs_contralateral_foot_cycles_frac'] = out['weapon']['lag_vs_contralateral_foot_cycles'] / T
        if len(S['weaponhand']):
            out['weapon']['lag_vs_hand_cycles'] = lag_cycles(fz(S['weaponhand']), tz, T)
            out['weapon']['hand_fore_aft_pct'] = float(np.ptp(fz(S['weaponhand'])) / H * 100)
        out['weapon']['tip_curve_fwd_pct'] = ((tz - tz.mean()) / H * 100).round(2).tolist()
    if len(S['offhand']):
        oz = fz(S['offhand']); same = S['feet'].get('L' if S['weapon_side'] == 'R' else 'R')
        out['offhand'] = dict(fore_aft_pct=float(np.ptp(oz) / H * 100))
        if same is not None: out['offhand']['lag_vs_same_side_foot_cycles_frac'] = lag_cycles(fz(same), oz, T) / T     # ~0.5 = opposite (natural)
    out['curves'] = dict(pelvis_h=ph.round(2).tolist(), pelvis_x=px.round(2).tolist(), pelvis_yaw=ap[:, 0].round(2).tolist(),
                         pelvis_roll=ap[:, 2].round(2).tolist(), chest_yaw=ac[:, 0].round(2).tolist(), rel_twist=rel.round(2).tolist())
    return out


# ------------------------------------------------------------------------------------------------ attack
def attack(S, q):
    key, P0, H, body = S['key'], S['P0'], S['H'], S['body']
    fwd = S.get('fwd', -1.0)
    Pc = posed(key, q['sid']); T = len(Pc)
    out = dict(sid=q['sid'], role=q['role'], what=q['what'], cycles=T)
    sp = np.linalg.norm(np.diff(Pc[:, body], axis=0, prepend=Pc[:1, body]), axis=-1).mean(1) / H * 100
    spb = W.box(sp)
    tip = S['tip']
    tv = np.linalg.norm(np.diff(Pc[:, tip], axis=0, prepend=Pc[:1, tip]), axis=-1) / H * 100 if tip is not None else spb
    tvb = W.box(tv, 3)
    pk = int(np.argmax(tvb)); peak = float(tvb[pk])
    # snap window: contiguous cycles around the peak with tip speed >= 50 % of the peak
    a0 = pk
    while a0 > 0 and tvb[a0 - 1] >= 0.5 * peak: a0 -= 1
    a1 = pk
    while a1 < T - 1 and tvb[a1 + 1] >= 0.5 * peak: a1 += 1
    on = pk
    while on > 0 and tvb[on - 1] >= 0.2 * peak: on -= 1
    pre = tvb[:max(1, on)]
    out['timing'] = dict(peak_cycle=pk, peak_pct=100 * pk / T, tip_peak_pct_H_per_cycle=peak, snap_cycles=int(a1 - a0 + 1),
                         onset_cycle=int(on), anticipation_pct=100 * on / T,
                         antic_mean_over_peak=float(pre.mean() / peak), post_mean_over_peak=float(tvb[a1 + 1:].mean() / peak) if a1 + 1 < T else 0.0,
                         body_peak_cycle=int(np.argmax(spb)), body_peak_pct_H=float(spb.max()),
                         body_snap=float(spb.max() / max(np.median(spb), 1e-6)), tip_snap=float(peak / max(np.median(tvb), 1e-6)))
    # settle: tip reversals after the snap with amplitude > 1 % H, and the tip's overshoot beyond where it comes to rest
    if tip is not None and a1 + 2 < T:
        X = Pc[a1:, tip]; d0 = X[0] - Pc[a0, tip]; dn = d0 / max(np.linalg.norm(d0), 1e-9)
        proj = (X - X[0]) @ dn
        out['timing']['follow_through_pct_H'] = float(proj.max() / H * 100)                       # carries on past the snap end
        out['timing']['recoil_pct_H'] = float((proj.max() - proj[np.argmax(proj):min(len(proj), np.argmax(proj) + 15)].min()) / H * 100)
    # coil: segment yaw (pelvis, chest) and COM
    Rp, cp = track_seg(Pc, S['pelvis'], P0); Rc, cc = track_seg(Pc, S['chest'], P0)
    ap = angles(Rp, fwd); ac = angles(Rc, fwd)
    for a in (ap, ac): a[:, 0] = unwrap_deg(a[:, 0])
    end = min(T - 1, a1 + 3)
    def coil(a):
        y_on = a[on, 0]; y_end = a[end, 0]; swing = y_end - y_on
        pre_ext = a[:on + 1, 0][np.argmax(np.abs(a[:on + 1, 0]))]
        return dict(yaw_at_onset=float(y_on), yaw_after_snap=float(y_end), strike_swing_deg=float(swing), pre_extreme=float(pre_ext),
                    coiled_opposite=bool(abs(y_on) > 2 and np.sign(y_on) != np.sign(swing)), yaw_range=float(np.ptp(a[:, 0])),
                    pitch_range=float(np.ptp(a[:, 1])), pitch_at_peak=float(a[pk, 1]))
    out['pelvis'] = coil(ap); out['chest'] = coil(ac)
    vy_p = np.abs(np.diff(ap[:, 0], prepend=ap[0, 0])); vy_c = np.abs(np.diff(ac[:, 0], prepend=ac[0, 0]))
    out['lead'] = dict(pelvis_turn_peak=int(np.argmax(W.box(vy_p, 3))), chest_turn_peak=int(np.argmax(W.box(vy_c, 3))), tip_peak=pk)
    com = Pc[:, body].mean(1); c0 = P0[body].mean(0)
    fa = (com[:, 2] - c0[2]) * fwd / H * 100; vh = (com[:, 1] - c0[1]) / H * 100
    lat = (com[:, 0] - c0[0]) / H * 100
    out['com'] = dict(back_at_onset_pct=float(fa[on]), forward_at_peak_pct=float(fa[pk]), forward_max_pct=float(fa.max()), back_min_pct=float(fa.min()),
                      drop_max_pct=float(-vh.min()), shift_into_blow_pct=float(fa[min(T - 1, a1)] - fa[on]), lateral_range_pct=float(np.ptp(lat)),
                      pelvis_drop_max_pct=float((P0[S['pelvis'], 1].mean() - cp[:, 1].min()) / H * 100))
    # weapon tip arc over the snap (wider window: onset .. snap end + 2)
    if tip is not None:
        w0, w1 = on, min(T - 1, a1 + 2)
        X = Pc[w0:w1 + 1, tip]; seg = np.linalg.norm(np.diff(X, axis=0), axis=1); L = seg.sum(); chord = np.linalg.norm(X[-1] - X[0])
        ev, evec = np.linalg.eigh(np.cov((X - X.mean(0)).T)) if len(X) >= 3 else (np.zeros(3), np.eye(3))
        cen = cc[w0:w1 + 1]
        v0 = X[0] - cen[0]; v1 = X[-1] - cen[-1]
        sweep = math.degrees(math.acos(np.clip(v0 @ v1 / np.linalg.norm(v0) / np.linalg.norm(v1), -1, 1)))
        nrm = evec[:, 0]
        out['tip_arc'] = dict(path_pct_H=float(L / H * 100), chord_pct_H=float(chord / H * 100), path_over_chord=float(L / max(chord, 1e-6)),
                              out_of_plane=float(math.sqrt(max(ev[0], 0) / max(ev[2], 1e-9))), sweep_deg_about_chest=float(sweep),
                              plane_tilt_from_vertical_deg=float(math.degrees(math.acos(abs(nrm[1])))),                      # 0 = horizontal sweep plane, 90 = vertical chop plane
                              drop_pct_H=float((X[0, 1] - X[-1, 1]) / H * 100), start_height_pct=float((X[0, 1] - P0[body, 1].min()) / H * 100),
                              window=[int(w0), int(w1)])
        # whole-attack: the tip path length (H), as wd_measure
        out['tip_arc']['whole_path_H'] = float(np.linalg.norm(np.diff(Pc[:, tip], axis=0), axis=1).sum() / H)
    # off hand counterbalance: fore-aft (and lateral) motion of the off hand during the snap vs the tip's
    if len(S['offhand']) and tip is not None:
        oh = Pc[:, S['offhand']].mean(1)
        dt_ = (Pc[min(T - 1, a1), tip] - Pc[on, tip]); do = oh[min(T - 1, a1)] - oh[on]
        out['offhand'] = dict(move_pct_H=float(np.linalg.norm(do) / H * 100),
                              cos_vs_tip=float(do @ dt_ / max(np.linalg.norm(do) * np.linalg.norm(dt_), 1e-9)),          # < 0 = counterbalance
                              fore_aft_vs_tip=float(np.sign(do[2] * fwd) * np.sign(dt_[2] * fwd)))
    # staggered follow-through: cycle each region reaches its farthest from the stand pose
    ext = {}
    for nm, ix in (('pelvis', S['pelvis']), ('chest', S['chest']), ('head', S['head']), ('offhand', S['offhand']), ('weaponhand', S['weaponhand'])):
        if len(ix) >= 4: ext[nm] = int(np.argmax(np.linalg.norm(Pc[:, ix] - P0[ix], axis=-1).mean(1)))
    if tip is not None: ext['tip'] = int(np.argmax(np.linalg.norm(Pc[:, tip] - P0[tip], axis=-1)))
    out['extreme_cycles'] = ext
    out['extreme_spread_cycles'] = int(max(ext.values()) - min(ext.values())) if ext else 0
    # 1x visibility: outline change of the snap-end pose vs the stand pose (faithful 1x camera, yaw 192 and 512)
    try:
        r = M.track(key, q['sid'])
        vis = {}
        for yaw in (192, 512):
            mk, _ = M.masks(key, r, yaw=yaw, poses=np.stack([P0, Pc[min(T - 1, a1)], Pc[on]]))
            vis[f'break_snap_{yaw}'] = 1 - M.iou(mk[0], mk[1]); vis[f'onset_vs_snap_{yaw}'] = 1 - M.iou(mk[2], mk[1])
            vis[f'px_{yaw}'] = int(mk[0].sum())
        out['visibility_1x'] = vis
    except Exception as e:                                                                        # noqa
        out['visibility_1x'] = dict(error=str(e))
    out['curves'] = dict(tip_speed=tvb.round(3).tolist(), body_speed=spb.round(3).tolist(), pelvis_yaw=ap[:, 0].round(2).tolist(),
                         chest_yaw=ac[:, 0].round(2).tolist(), com_forward=fa.round(2).tolist(), com_h=vh.round(2).tolist())
    return out


def study(key):
    S = setup(key); s = M.SUBJECTS[key]
    res = dict(key=key, name=s['name'], npc=s['npc'], H=S['H'], regions=S['src'], weighted=M.load(key)['weighted'],
               n=dict(pelvis=len(S['pelvis']), chest=len(S['chest']), head=len(S['head']), feet={k: len(v) for k, v in S['feet'].items()},
                      legs={sd: {k: len(v) for k, v in r.items()} for sd, r in S['legs'].items()}, offhand=len(S['offhand'])),
               weapon_side=S['weapon_side'], tip_region=S['tip_region'], walk=None, attacks=[])
    w = W.seq_of_role(key, 'walk')
    if w: res['walk'] = walk(S, w['sid'])
    for q in s['seqs']:
        if q['role'] in ('melee', 'special', 'magic', 'ranged'): res['attacks'].append(attack(S, q))
    RL.jdump(RL.DATA / f'humanoid-{key}.json', res)
    return res


# ------------------------------------------------------------------------------------------------ table
def fmt(v, n=1):
    if v is None: return '-'
    if isinstance(v, bool): return 'yes' if v else 'no'
    if isinstance(v, (int, np.integer)): return str(int(v))
    return f'{v:.{n}f}'


def g(d, path):
    for k in path.split('.'):
        if d is None: return None
        d = d.get(k) if isinstance(d, dict) else None
    return d


WALK_ROWS = [
    ('pelvis drop/rise, % H (peak to peak)', 'pelvis.drop_rise_pct'), ('  share at 2 per loop (one dip a step)', 'pelvis.h2_share'),
    ('pelvis lowest, step phase after heel contact', 'phase.pelvis_low_after_contact'), ('pelvis highest, step phase', 'phase.pelvis_high_after_contact'),
    ('lateral hip sway, % H (1st harmonic x2)', 'pelvis.sway_pct'), ('  sways toward the stance leg', 'phase.sway_toward_stance_leg'),
    ('pelvis yaw, deg (ptp)', 'pelvis.yaw_deg'), ('pelvis roll, deg (ptp)', 'pelvis.roll_deg'),
    ('chest yaw, deg (ptp)', 'chest.yaw_deg'), ('chest vs pelvis yaw correlation (- = counter)', 'chest.yaw_corr_with_pelvis'),
    ('chest - pelvis twist, deg (ptp)', 'chest.counter_twist_deg'), ('chest yaw lag behind pelvis, cycles', 'chest.yaw_lag_vs_pelvis_cycles'),
    ('chest pitch, deg (ptp)', 'chest.pitch_deg'), ('head pitch / chest pitch (< 1 = stabilised)', 'head.pitch_over_chest_pitch'),
    ('knee flex in the stand pose (drawn bend), deg (L)', 'legs.L.knee_flex_rest'), ('knee flex min over the walk, deg (L)', 'legs.L.knee_flex_min'),
    ('knee flex at heel contact, deg (L)', 'legs.L.knee_at_contact'), ('knee stance dip after contact, deg (L)', 'legs.L.knee_stance_dip_deg'),
    ('  dip at step phase (L)', 'legs.L.knee_stance_dip_phase'), ('knee max in swing, deg (L)', 'legs.L.knee_swing_max'),
    ('knee flex at heel contact, deg (R)', 'legs.R.knee_at_contact'), ('knee stance dip, deg (R)', 'legs.R.knee_stance_dip_deg'), ('knee max in swing, deg (R)', 'legs.R.knee_swing_max'),
    ('ankle pitch range, deg (L)', 'legs.L.ankle_pitch_range_deg'), ('ankle at contact (toe up +), deg (L)', 'legs.L.ankle_at_contact_deg'),
    ('ankle at toe-off, deg (L)', 'legs.L.ankle_at_toe_off_deg'), ('ankle pitch range, deg (R)', 'legs.R.ankle_pitch_range_deg'),
    ('foot on floor share (L)', 'legs.L.contact_frac'), ('foot lift, % H (L)', 'legs.L.lift_pct'), ('stride fore-aft, % H (L)', 'legs.L.stride_pct'),
    ('weapon tip fore-aft, % H', 'weapon.tip_fore_aft_pct'), ('weapon tip sweep / stride', 'weapon.tip_sweep_over_stride'),
    ('weapon tip lag vs contralateral foot, loop frac', 'weapon.lag_vs_contralateral_foot_cycles_frac'),
    ('weapon tip lag behind its hand, cycles', 'weapon.lag_vs_hand_cycles'),
    ('off hand fore-aft, % H', 'offhand.fore_aft_pct'), ('off hand vs same-side foot, loop frac (0.5 = opposed)', 'offhand.lag_vs_same_side_foot_cycles_frac'),
]
ATT_ROWS = [
    ('length, cycles', 'cycles'), ('tip onset (>=20 % peak), % of length', 'timing.anticipation_pct'), ('tip peak at, % of length', 'timing.peak_pct'),
    ('snap: cycles at >= 50 % of tip peak', 'timing.snap_cycles'), ('anticipation mean tip speed / peak', 'timing.antic_mean_over_peak'),
    ('after-snap mean tip speed / peak', 'timing.post_mean_over_peak'), ('tip peak speed, % H / cycle', 'timing.tip_peak_pct_H_per_cycle'),
    ('body snap (peak / median speed)', 'timing.body_snap'), ('tip follow-through past snap, % H', 'timing.follow_through_pct_H'),
    ('chest yaw at onset (coil), deg', 'chest.yaw_at_onset'), ('chest strike swing, deg', 'chest.strike_swing_deg'), ('  chest coiled opposite', 'chest.coiled_opposite'),
    ('pelvis yaw at onset, deg', 'pelvis.yaw_at_onset'), ('pelvis strike swing, deg', 'pelvis.strike_swing_deg'), ('  pelvis coiled opposite', 'pelvis.coiled_opposite'),
    ('pelvis turn peak cycle', 'lead.pelvis_turn_peak'), ('chest turn peak cycle', 'lead.chest_turn_peak'), ('tip peak cycle', 'lead.tip_peak'),
    ('COM back at onset, % H (- = back)', 'com.back_at_onset_pct'), ('COM shift into the blow, % H', 'com.shift_into_blow_pct'), ('COM drop max, % H', 'com.drop_max_pct'),
    ('tip arc path / chord', 'tip_arc.path_over_chord'), ('tip arc out-of-plane (0 = planar)', 'tip_arc.out_of_plane'),
    ('tip arc sweep about chest, deg', 'tip_arc.sweep_deg_about_chest'), ('tip arc plane tilt (0 horiz, 90 vertical)', 'tip_arc.plane_tilt_from_vertical_deg'),
    ('tip arc path, % H', 'tip_arc.path_pct_H'), ('off hand vs tip direction cos (- = counter)', 'offhand.cos_vs_tip'),
    ('region extremes spread, cycles', 'extreme_spread_cycles'), ('1x outline break at snap, yaw 192', 'visibility_1x.break_snap_192'),
    ('1x outline break at snap, yaw 512', 'visibility_1x.break_snap_512'), ('1x onset->snap change, yaw 192', 'visibility_1x.onset_vs_snap_192'),
]


def table(keys):
    R = {}
    for k in keys:
        p = RL.DATA / f'humanoid-{k}.json'
        if p.exists(): R[k] = json.loads(p.read_text())
    ks = list(R)
    lines = ['WALK  (' + ', '.join(f"{k}: H {R[k]['H']:.0f}, {R[k]['walk']['cycles'] if R[k]['walk'] else '-'} c" for k in ks) + ')']
    lines.append(f"{'measure':56s}" + ''.join(f'{k[:11]:>12s}' for k in ks))
    for lab, path in WALK_ROWS:
        lines.append(f'{lab[:56]:56s}' + ''.join(f"{fmt(g(R[k]['walk'], path), 2):>12s}" for k in ks))
    lines.append('\nATTACKS')
    cols = [(k, a) for k in ks for a in R[k]['attacks']]
    for i in range(0, len(cols), 7):
        cc = cols[i:i + 7]
        lines.append(f"{'measure':46s}" + ''.join(f"{(k[:5] + ' ' + str(a['sid'])):>13s}" for k, a in cc))
        lines.append(f"{'':46s}" + ''.join(f"{a['what'][:12]:>13s}" for k, a in cc))
        for lab, path in ATT_ROWS:
            lines.append(f'{lab[:46]:46s}' + ''.join(f"{fmt(g(a, path), 2):>13s}" for k, a in cc))
        lines.append('')
    txt = '\n'.join(lines)
    (RL.DATA / 'humanoid-table.txt').write_text(txt, encoding='utf-8')
    return txt


if __name__ == '__main__':
    args = sys.argv[1:]
    if '--table' in args:
        rest = [a for a in args if a != '--table']
        print(table(rest or SUBJ))
    else:
        for k in (args or SUBJ):
            r = study(k); print(f"{k}: H {r['H']:.0f}, weapon {r['weapon_side']} ({r['tip_region']}), n {r['n']}", flush=True)
        print(table(args or SUBJ))
