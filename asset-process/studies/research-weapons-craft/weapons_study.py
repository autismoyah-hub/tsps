"""weapons_study.py: empirical study of 17 real endgame OSRS weapons and off-hands (revision-239 cache).

usage (P = <PYTHON> -I -B):
  P weapons_study.py measure      geometry, labels, priorities, grip, thickness, silhouette, paint, female, ground
                                  -> data/weapons.json
  P weapons_study.py anim         every frame of stand / walk / run / attack / block (+ cast 1167 for the 2h staff)
                                  posed by the client's own code (craft_pose.exe), worn box per frame -> data/anim.json
  P weapons_study.py icons        the client's icon renderer (research_items.exe icons) -> data/icons.json, icons.png
  P weapons_study.py table        prints the tables used in WEAPONS-CRAFT.md (data/tables.md)
All private: renders and numbers stay under <ROOT>.
"""
import json, re, subprocess, sys, os
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import wlib as W  # noqa: E402

UP = np.array([0, 1.0, 0])


def oriented_axis(V, area_w=None):
    """PCA long axis, signed so +axis points to the HEAVY end (more vertex spread beyond the centre = the head)."""
    c, vec, lo, hi = W.pca(V)
    ax = vec[:, 0]
    t = (V - c) @ ax
    # heavy end: the half whose cross-section is wider on average
    rest = (V - c) - np.outer(t, ax)
    r = np.linalg.norm(rest, axis=1)
    pos, neg = r[t > 0], r[t < 0]
    if (pos.mean() if len(pos) else 0) < (neg.mean() if len(neg) else 0):
        vec[:, 0] = -ax
    P = (V - c) @ vec
    return c, vec, P.min(0), P.max(0)


def geometry(A, cls):
    V, F = A['V'], A['F']
    c, vec, lo, hi = oriented_axis(V)
    ext = hi - lo
    ax = vec[:, 0]
    out = dict(vertices=int(len(V)), faces=int(len(F)),
               aabb_min=V.min(0).round(1).tolist(), aabb_max=V.max(0).round(1).tolist(),
               centre=c.round(1).tolist(), length=float(ext[0]), width=float(ext[1]), thickness=float(ext[2]),
               axis=ax.round(3).tolist(), axis2=vec[:, 1].round(3).tolist(), axis3=vec[:, 2].round(3).tolist(),
               axis_elevation_deg=float(np.degrees(np.arcsin(abs(ax[1])))),
               axis_azimuth_deg=float(np.degrees(np.arctan2(ax[0], -ax[2]))),   # 0 = toward the front (-z)
               thin_normal_up_deg=W.angle_deg(vec[:, 2], UP))
    # grip: which hand, where along the axis
    H = W.hands()
    want = 28 if cls == 'shield' else 27
    dist = {k: float(np.linalg.norm(V - h, axis=1).min()) for k, h in H.items()}
    hk = min(dist, key=dist.get)
    h = H[hk]
    t = float((h - c) @ ax)
    foot = c + ax * t
    out.update(hand_label_nearest=hk, hand_expected=want, hand_centroid=h.round(1).tolist(),
               hand_to_nearest_vertex=dist[hk], hand_to_surface=W.point_surface_distance(h, V, F),
               hand_to_axis=float(np.linalg.norm(h - foot)),
               grip_point=foot.round(1).tolist(),
               grip_frac_from_butt=float((t - lo[0]) / max(ext[0], 1e-9)),
               reach_beyond_hand_head=float(hi[0] - t), reach_beyond_hand_butt=float(t - lo[0]))
    if cls == 'shield':
        n = vec[:, 2]
        out.update(face_normal=n.round(3).tolist(), face_normal_x_deg=W.angle_deg(n, np.array([1.0, 0, 0])),
                   centre_outboard_of_hand=float(c[0] - h[0]), centre_above_hand=float(c[1] - h[1]),
                   centre_front_of_hand=float(-(c[2] - h[2])), inner_face_gap=float(V[:, 0].min() - h[0]))
    # members
    rows = W.member_profile(V, F, stations=48)
    br = np.array([r[2] for r in rows if r[2] > 0.25]); nr = np.array([r[3] for r in rows if r[2] > 0.25])
    out['members'] = dict(n_sections=len(rows), broad_min=float(br.min()), broad_p10=float(np.percentile(br, 10)),
                          broad_p50=float(np.percentile(br, 50)), narrow_min=float(nr.min()),
                          narrow_p10=float(np.percentile(nr, 10)), narrow_p50=float(np.percentile(nr, 50)),
                          broad_min_px_1x=float(br.min() / W.UNITS_PER_PX_1X),
                          broad_min_px_close=float(br.min() / W.UNITS_PER_PX_CLOSE))
    roots = W.shells(F, len(V))
    sh = []
    for r in np.unique(roots):
        vi = np.where(roots == r)[0]
        if len(vi) < 3:
            continue
        _, _, l2, h2 = W.pca(V[vi])
        e = h2 - l2
        fcount = int((roots[F[:, 0]] == r).sum())
        sh.append(dict(vertices=int(len(vi)), faces=fcount, L=float(e[0]), W=float(e[1]), T=float(e[2])))
    sh.sort(key=lambda d: -d['faces'])
    out['shells'] = sh
    out['shell_count'] = len(sh)
    thin = [s for s in sh if s['L'] > 20 and s['W'] < 3.0]
    out['thin_long_shells'] = thin
    # silhouette in the weapon's own frame
    P = (V - c) @ vec
    for name, (i, j) in (('broad', (0, 1)), ('edge', (0, 2))):
        m = W.raster(P[:, [i, j]], F, res=1.0)
        sol, holes = W.solidity(m)
        bb = m.any(0).sum() * m.any(1).sum()
        out[f'silhouette_{name}'] = dict(solidity=sol, enclosed_holes=holes, bbox_fill=float(m.sum() / max(bb, 1)),
                                         area_units2=int(m.sum()))
    return out, (c, vec)


def surface(A):
    area = A['area']; tot = area.sum()
    out = dict(flat_share=float(area[A['rt'] & 3 == 1].sum() / tot),
               alpha_share=float(area[A['alpha'] > 0].sum() / tot),
               alpha_values=W.hist(A['alpha'][A['alpha'] > 0]) if (A['alpha'] > 0).any() else {},
               textured_share=float(area[A['tex'] >= 0].sum() / tot),
               textures=W.hist(A['tex'][A['tex'] >= 0]) if (A['tex'] >= 0).any() else {},
               priorities=W.hist(A['prio']),
               alpha_priorities=W.hist(A['prio'][A['alpha'] > 0]) if (A['alpha'] > 0).any() else {},
               vertex_labels=W.hist(A['vskin']), face_labels=W.hist(A['fskin']))
    keep = (A['rt'] & 3) != 2
    ps = W.paint_stats(A, keep)
    mats, edges = ps.pop('_mats'), ps.pop('_edges')
    main = max(ps['materials'], key=lambda m: m['area_share']) if ps['materials'] else None
    acc_ids = []
    seeds_idx = sorted(set(mats[mats >= 0].tolist()))
    # accent = small (<= 20 % area) material that is saturated (s >= 4) or much brighter than the main material
    for k in seeds_idx:
        sel = mats == k
        share = area[sel].sum() / tot
        Lm = W.wq(A['l'][sel], area[sel], .5)
        s_med = np.median(A['s'][sel])
        if share <= 0.20 and (s_med >= 4 or (main and Lm >= main['L_p50'] + 25)):
            acc_ids.append(k)
    patches = W.accent_patches(A, mats, edges, acc_ids)
    ps['accent_materials'] = len(acc_ids)
    ps['accent_area_share'] = float(area[np.isin(mats, acc_ids)].sum() / tot) if acc_ids else 0.0
    ps['accent_largest_patch_units2'] = patches[0] if patches else 0.0
    ps['accent_largest_patch_px_1x'] = (patches[0] / W.UNITS_PER_PX_1X ** 2) if patches else 0.0
    ps['accent_largest_patch_px_close'] = (patches[0] / W.UNITS_PER_PX_CLOSE ** 2) if patches else 0.0
    ps['accent_patches'] = len(patches)
    ps['main_material'] = main
    out['paint'] = ps
    # alpha layer: what the translucent faces are (lightness, saturation, priority)
    if (A['alpha'] > 0).any():
        s = A['alpha'] > 0
        out['alpha_layer'] = dict(L_p50=W.wq(A['l'][s], area[s], .5), S_p50=float(np.median(A['s'][s])),
                                  hues=W.hist(A['h'][s]))
    return out


def female_compare(Am, Af):
    if Af is None:
        return None
    o = dict(vertices_male=len(Am['V']), vertices_female=len(Af['V']), faces_female=len(Af['F']),
             centre_delta=(Af['V'].mean(0) - Am['V'].mean(0)).round(2).tolist(),
             min_delta=(Af['V'].min(0) - Am['V'].min(0)).round(1).tolist(),
             max_delta=(Af['V'].max(0) - Am['V'].max(0)).round(1).tolist())
    if len(Am['V']) == len(Af['V']):
        d = Af['V'] - Am['V']
        o['same_vertex_count'] = True
        o['per_vertex_delta_median'] = np.median(d, 0).round(2).tolist()
        o['rigid_translation_rms'] = float(np.sqrt(((d - d.mean(0)) ** 2).sum(1).mean()))
        _, rms = W.kabsch(Am['V'], Af['V'])
        o['rigid_rotation_rms'] = rms
        ls = (Af['V'].max(0) - Af['V'].min(0)) / np.maximum(Am['V'].max(0) - Am['V'].min(0), 1e-9)
        o['extent_ratio'] = ls.round(3).tolist()
    else:
        o['same_vertex_count'] = False
    return o


def ground_measure(Ag, Am, worn_geo):
    V = Ag['V']
    c, vec, lo, hi = W.pca(V)
    ext = hi - lo
    ax = vec[:, 0]
    o = dict(vertices=len(V), faces=len(Ag['F']), length=float(ext[0]), width=float(ext[1]), thickness=float(ext[2]),
             bottom=float(V[:, 1].min()), top=float(V[:, 1].max()), height=float(np.ptp(V[:, 1])),
             aabb_min=V.min(0).round(1).tolist(), aabb_max=V.max(0).round(1).tolist(),
             centre=c.round(1).tolist(),
             long_axis_elevation_deg=float(np.degrees(np.arcsin(min(1, abs(ax[1]))))),
             long_axis_yaw_deg=float(np.degrees(np.arctan2(ax[2], ax[0])) % 180),
             thin_axis_from_vertical_deg=W.angle_deg(vec[:, 2], UP),
             length_ratio_to_worn=float(ext[0] / max(worn_geo['length'], 1e-9)),
             height_over_length=float(np.ptp(V[:, 1]) / max(ext[0], 1e-9)))
    if len(V) == len(Am['V']):
        R, rms = W.kabsch(Am['V'], V)
        o['rigid_copy_of_worn_rms'] = rms
    else:
        o['rigid_copy_of_worn_rms'] = None
    A2 = surface(Ag)
    o['paint_flat_change_share'] = A2['paint']['flat_change_share']
    o['flat_share'] = A2['flat_share']
    o['labels'] = A2['vertex_labels']
    o['priorities'] = A2['priorities']
    return o


def measure():
    W.DATA.mkdir(exist_ok=True)
    out = []
    for s in W.STUDY:
        iid, cls = s['id'], s['cls']
        d = W.item_def(iid)
        Am = W.arrays(W.worn(iid, 0))
        fw = W.worn(iid, 1)
        Af = W.arrays(fw) if fw else None
        geo, frame = geometry(Am, cls)
        rec = dict(id=iid, name=d['name'], cls=cls, short=s['short'],
                   wear_positions=d['wear_positions'], wear_offsets=d['wear_offsets'],
                   two_handed=5 in d['wear_positions'][1:], worn_models=d['wear_models'],
                   inventory_model=d['inventory_model'], scale=d['scale'],
                   icon=dict(zoom2d=d['icon_zoom'], xan2d=d['icon_angles'][0], yan2d=d['icon_angles'][1],
                             zan2d=d['icon_angles'][2], xof2d=d['icon_offsets'][0], yof2d=d['icon_offsets'][1]),
                   anims=W.anims(iid), server=dict((k, W.server(iid).get(k)) for k in
                                                   ('weaponInterface', 'doubleHanded', 'standTurnAnim')),
                   worn=geo, surface=surface(Am), female=female_compare(Am, Af))
        Ag = W.arrays(W.ground(iid))
        rec['ground'] = ground_measure(Ag, Am, geo)
        out.append(rec)
        g = rec['worn']
        print(f"{iid:6d} {s['short'][:20]:20s} L {g['length']:6.1f} W {g['width']:5.1f} T {g['thickness']:5.1f} "
              f"elev {g['axis_elevation_deg']:5.1f} az {g['axis_azimuth_deg']:6.1f} hand {g['hand_label_nearest']} "
              f"d {g['hand_to_nearest_vertex']:5.1f} axis {g['hand_to_axis']:5.1f} grip {g['grip_frac_from_butt']:.2f} "
              f"memb {g['members']['broad_min']:.1f}/{g['members']['narrow_min']:.1f} "
              f"flatchg {rec['surface']['paint']['flat_change_share']}", flush=True)
    (W.DATA / 'weapons.json').write_text(json.dumps(out, indent=1, default=float))
    print('wrote', W.DATA / 'weapons.json')


# ------------------------------------------------------------------------------------------------ anim
BOX = re.compile(r'item:(\d+) frame (\d+): .*?labels (\{[^}]*\}), box min \[(-?\d+), (-?\d+), (-?\d+)\] max \[(-?\d+), (-?\d+), (-?\d+)\]')
SEQ = re.compile(r'seq (\d+): frames=(\d+) lengths=\[([^\]]*)\]')


def craft(entries, seq, frames, out, yaw=192, focal=256, cell=(200, 260), aim=110, zoom=984, pitch=128, extra=()):
    args = [str(W.POSE), W.CACHE, str(out), 'draw=actor', f'zoom={zoom}', f'pitch={pitch}', f'aim={aim}', f'yaw={yaw}',
            f'cell={cell[0]}x{cell[1]}', f'seq={seq}', 'frames=' + ','.join(map(str, frames)), *extra, *entries]
    r = subprocess.run(args, capture_output=True, text=True, env={**os.environ, 'CRAFT_FOCAL': f'{focal:g}'})
    if r.returncode:
        raise RuntimeError(' '.join(args) + '\n' + r.stdout[-800:] + r.stderr[-800:])
    return r.stdout


def seq_frames(seq, entry):
    tmp = W.DATA / '_probe.bmp'
    so = craft([entry], seq, [0], tmp, cell=(40, 40))
    tmp.unlink(missing_ok=True)
    m = SEQ.search(so)
    return int(m.group(2)), [int(x) for x in m.group(3).split(',')]


def anim():
    W.DATA.mkdir(exist_ok=True)
    res = []
    tmp = W.DATA / '_anim.bmp'
    for s in W.STUDY:
        iid = s['id']
        an = W.anims(iid)
        seqs = dict(stand=an['stand'], walk=an['walk'], run=an['run'], attack=an['attack'], block=an['block'])
        if iid == 27275:
            seqs['cast_1167'] = W.CAST
        if s['cls'] == 'shield':
            seqs.pop('attack')
        rec = dict(id=iid, short=s['short'], cls=s['cls'], seqs={})
        for name, sq in seqs.items():
            n, lengths = seq_frames(sq, f'item:{iid}')
            so = craft([f'item:{iid}'], sq, list(range(n)), tmp, cell=(40, 40))
            frames = []
            for m in BOX.finditer(so):
                mn = np.array([int(m.group(i)) for i in (4, 5, 6)]); mx = np.array([int(m.group(i)) for i in (7, 8, 9)])
                # WORLD: up = -y; front = -z
                frames.append(dict(frame=int(m.group(2)), bottom=int(-mx[1]), top=int(-mn[1]),
                                   front=int(-mn[2]), back=int(-mx[2]), right=int(-mn[0]), left=int(mx[0])))
            b = [f['bottom'] for f in frames]; t = [f['top'] for f in frames]
            rec['seqs'][name] = dict(seq=sq, frames=n, lengths=lengths, ticks=sum(lengths),
                                     bottom_min=min(b), top_max=max(t), front_max=max(f['front'] for f in frames),
                                     below_ground_frames=sum(1 for x in b if x < 0), per_frame=frames)
            print(f"{iid:6d} {s['short'][:18]:18s} {name:9s} seq {sq:5d} frames {n:2d} bottom_min {min(b):5d} "
                  f"top_max {max(t):4d} front_max {rec['seqs'][name]['front_max']:4d} below0 {rec['seqs'][name]['below_ground_frames']}",
                  flush=True)
        res.append(rec)
    tmp.unlink(missing_ok=True)
    (W.DATA / 'anim.json').write_text(json.dumps(res, indent=1))


# ------------------------------------------------------------------------------------------------ icons
def icons():
    from PIL import Image
    ids = [s['id'] for s in W.STUDY]
    res = {}
    imgs = {}
    for bg in ('ff00ff', '00ff00'):
        bmp = W.DATA / f'_icons_{bg}.bmp'
        r = subprocess.run([str(W.ICONS), W.CACHE, 'icons', str(bmp), f'bg={bg}', *[f'item:{i}' for i in ids]],
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(r.stdout + r.stderr)
        with Image.open(bmp) as im:
            imgs[bg] = np.array(im.convert('RGB'))
        bmp.unlink()
    a, b = imgs['ff00ff'], imgs['00ff00']
    print('icon strip', a.shape)
    drawn = np.all(a == b, axis=2)          # same over both backgrounds = drawn (incl. outline and shadow)
    Image.fromarray(a).save(W.DATA / 'icons.png')
    for k, iid in enumerate(ids):
        m = drawn[:, k * 36:(k + 1) * 36]
        ys, xs = np.nonzero(m)
        P = np.stack([xs, ys], 1).astype(float)
        c = P.mean(0); ev, vec = np.linalg.eigh(np.cov((P - c).T)); v = vec[:, -1]
        ang = float(np.degrees(np.arctan2(-v[1], v[0])) % 180)
        res[iid] = dict(drawn_px=int(m.sum()), fill=float(m.sum() / (36 * 32)), x0=int(xs.min()), x1=int(xs.max()),
                        y0=int(ys.min()), y1=int(ys.max()), box_w=int(np.ptp(xs) + 1), box_h=int(np.ptp(ys) + 1),
                        centre=[round(float(c[0]), 1), round(float(c[1]), 1)], long_axis_screen_deg=ang,
                        elongation=float(np.sqrt(ev[-1] / max(ev[0], 1e-9))))
        print(iid, res[iid])
    (W.DATA / 'icons.json').write_text(json.dumps(res, indent=1))



def table():
    d = json.loads((W.DATA / 'weapons.json').read_text())
    an = {r['id']: r for r in json.loads((W.DATA / 'anim.json').read_text())}
    ic = json.loads((W.DATA / 'icons.json').read_text())
    L = []
    L.append('| item | class | slot / hides | vertex labels | face labels | priorities | faces | L x W x T (u) | bind elev / az | grip from near end | hand-axis (u) | members p10 broad / narrow (u) |')
    L.append('|---|---|---|---|---|---|---|---|---|---|---|---|')
    for r in d:
        g = r['worn']; s = r['surface']; m = g['members']
        near = min(g['grip_frac_from_butt'], 1 - g['grip_frac_from_butt'])
        L.append(f"| {r['short']} {r['id']} | {r['cls']} | {r['wear_positions'][0]} / {[x for x in r['wear_positions'][1:] if x >= 0]} | "
                 f"{s['vertex_labels']} | {s['face_labels']} | {s['priorities']} | {g['faces']} | {g['length']:.0f} x {g['width']:.0f} x {g['thickness']:.0f} | "
                 f"{g['axis_elevation_deg']:.0f} / {g['axis_azimuth_deg']:.0f} | {near:.2f} | {g['hand_to_axis']:.1f} | {m['broad_p10']:.1f} / {m['narrow_p10']:.1f} |")
    L.append('')
    L.append('| item | flat-shaded | alpha share (values) | main material h/s: tones, L p10/50/90 | within-chg | flat-chg | seam abs dL | dark / bright / accent share | largest accent patch u2 (px@1x) | silhouette solidity broad / edge |')
    L.append('|---|---|---|---|---|---|---|---|---|---|')
    for r in d:
        s = r['surface']; p = s['paint']; mm = p['main_material']; g = r['worn']
        fc = 'n/a' if p['flat_change_share'] is None else f"{p['flat_change_share']:.2f}"
        L.append(f"| {r['short']} | {s['flat_share']:.2f} | {s['alpha_share']:.2f} {s['alpha_values'] or ''} | h{mm['hue']} s{mm['sat']}: {mm['tones']}, "
                 f"{mm['L_p10']:.0f}/{mm['L_p50']:.0f}/{mm['L_p90']:.0f} | {p['within_change_share']:.2f} | {fc} | {(p['seam_mean_absdL'] or 0):.1f} | "
                 f"{p['dark_share']:.2f} / {p['bright_share']:.2f} / {p['accent_area_share']:.2f} | {p['accent_largest_patch_units2']:.0f} ({p['accent_largest_patch_px_1x']:.1f}) | "
                 f"{g['silhouette_broad']['solidity']:.2f} / {g['silhouette_edge']['solidity']:.2f} |")
    L.append('')
    L.append('| item | seq stand / walk / run / attack / block | attack frames (ticks) | lowest point over all seqs (u) | highest (u) | furthest forward (u) |')
    L.append('|---|---|---|---|---|---|')
    for r in d:
        a = an[r['id']]; sq = a['seqs']
        atk = sq.get('attack') or sq['block']
        L.append(f"| {r['short']} | {' / '.join(str(sq[k]['seq']) if k in sq else '-' for k in ('stand', 'walk', 'run', 'attack', 'block'))} | "
                 f"{atk['frames']} ({atk['ticks']}) | {min(v['bottom_min'] for v in sq.values())} | {max(v['top_max'] for v in sq.values())} | "
                 f"{max(v['front_max'] for v in sq.values())} |")
    L.append('')
    L.append('| item | female worn | female move (median dx, dup, dz) | wear_offsets | ground L x W x T | ground tilt / yaw | ground lowest | ground / worn length | icon zoom2d, xan2d, yan2d, zan2d, xof2d, yof2d | icon box w x h, fill, screen angle |')
    L.append('|---|---|---|---|---|---|---|---|---|---|')
    for r in d:
        f = r['female']; gr = r['ground']; i = r['icon']; c = ic[str(r['id'])]
        same = r['worn_models'][0] == r['worn_models'][1]
        mv = f.get('per_vertex_delta_median') if f else None
        L.append(f"| {r['short']} | {'same model' if same else 'own model'} | {mv} | {r['wear_offsets']} | {gr['length']:.0f} x {gr['width']:.0f} x {gr['thickness']:.0f} | "
                 f"{gr['long_axis_elevation_deg']:.1f} / {gr['long_axis_yaw_deg']:.0f} | {gr['bottom']:.0f} | {gr['length_ratio_to_worn']:.2f} | "
                 f"{i['zoom2d']}, {i['xan2d']}, {i['yan2d']}, {i['zan2d']}, {i['xof2d']}, {i['yof2d']} | {c['box_w']} x {c['box_h']}, {c['fill']:.2f}, {c['long_axis_screen_deg']:.0f} |")
    (W.DATA / 'tables.md').write_text('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    {'measure': measure, 'anim': anim, 'icons': icons, 'table': table}.get(cmd, lambda: sys.exit(__doc__))()
