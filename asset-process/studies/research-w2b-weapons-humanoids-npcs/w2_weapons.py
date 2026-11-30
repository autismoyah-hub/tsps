"""w2_weapons.py: Part 2 (D4.1-D4.4) endgame 2H melee, shields/off-hands, powered staves/wands, crossbows and
ranged specials: 30 real items from the revision-239 cache.

usage: P w2_weapons.py measure   -> data/weapons.json   (worn geometry, labels, priorities, alpha, paint, motion)
       P w2_weapons.py render    -> work/img/weapons/*   (8 yaws stand, attack keyframes, 8-yaw fire frame)

Reuses research-weapons-craft (read-only): wlib.worn/arrays, weapons_study.geometry/surface (PCA axis, grip, hand,
members, shells, paint materials) and W1-A surface_audit (colours, tones, micro-tonal share).
Motion: asset_pose prints the worn item's posed bbox per frame; asset_anim track= the hand centroids (27 right,
28 left).  Figure frame: x = figure's left (+), height up, z: front is -z.
Every rule drawn from this is UNTESTED.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import csv, re, sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import w2lib as L  # noqa: E402
import wlib as WL  # noqa: E402
import weapons_study as WS  # noqa: E402

OUT = L.IMG / 'weapons'; OUT.mkdir(parents=True, exist_ok=True)
CENSUS = Path(_AP.fix(r'<TSPS_CHECKOUT>/docs/audits/weapon-census.csv'))
# (item id, short, group, weaponcheck class, attack sequence override or None)
ITEMS = [
    # D4.1 2H heavy melee (and the claws/dual 2-slot melee)
    (22325, 'Scythe of vitur', '2h', '2h', 8056), (28338, 'Soulreaper axe', '2h', '2h', None),
    (29796, 'Noxious halberd', '2h', '2h', None), (21003, 'Elder maul', '2h', '2h', None),
    (11802, 'Armadyl godsword', '2h', '2h', None), (26233, 'Ancient godsword', '2h', '2h', None),
    (27021, 'Colossal blade', '2h', '2h', None), (28997, 'Dual macuahuitl', '2h', '2h', None),
    (13652, 'Dragon claws', '2h', '2h', None), (29577, 'Burning claws', '2h', '2h', None),
    (27690, 'Voidwaker', '1h', '1h', 390),
    # D4.2 shields and off-hands
    (22322, 'Avernic defender', 'shield', 'shield', 1156), (27251, "Elidinis' ward (f)", 'shield', 'shield', 1156),
    (12817, 'Elysian spirit shield', 'shield', 'shield', 1156), (12821, 'Spectral spirit shield', 'shield', 'shield', 1156),
    (22002, 'Dragonfire ward', 'shield', 'shield', 1156), (21000, 'Twisted buckler', 'shield', 'shield', 1156),
    (21015, "Dinh's bulwark", 'bulwark', '2h', 7507),
    # D4.3 powered staves and wands
    (27275, "Tumeken's shadow", 'staff', '2h', 9493), (22323, 'Sanguinesti staff', 'staff', '2h', 1167),
    (21006, 'Kodai wand', 'staff', '1h', 1167), (24424, 'Volatile nightmare staff', 'staff', '2h', 1167),
    (27665, 'Accursed sceptre', 'staff', '1h', 1167), (31113, 'Eye of ayak', 'staff', '1h', 1167),
    # D4.4 crossbows, thrown, blowpipe-class
    (26374, 'Zaryte crossbow', 'ranged', 'bow', None), (21012, 'Dragon hunter crossbow', 'ranged', 'bow', None),
    (27655, 'Webweaver bow', 'ranged', 'bow', None), (12926, 'Toxic blowpipe', 'ranged', 'bow', None),
    (29000, 'Eclipse atlatl', 'ranged', 'bow', 11057), (20997, 'Twisted bow', 'ranged', 'bow', None),
]
GROUP_TITLE = {'2h': 'D4.1 2H heavy melee', '1h': 'D4.1 1H (spec reference)', 'shield': 'D4.2 shields / off-hands',
               'bulwark': 'D4.2 bulwark (2H shield)', 'staff': 'D4.3 powered staves / wands', 'ranged': 'D4.4 crossbows / thrown'}
SHIELD_PAIR = 27690          # the 1h a shield is drawn with (Voidwaker)


def census_attack(iid):
    with CENSUS.open(encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if int(r['id']) == iid:
                m = re.findall(r'=(\d+):', r['animations'] or '')
                ids = [int(x) for x in m if int(x) > 0]
                return (ids[0] if ids else None), r['animations'][:200]
    return None, ''


def outfit(iid, grp):
    if grp == 'shield':
        return f'item:{SHIELD_PAIR}+item:{iid}'
    return f'item:{iid}'


def parse_boxes(stdout, iid):
    out = {}
    for m in re.finditer(r'item:(\d+) frame (\w+): .*?labels (\{[^}]*\}), box min \[(-?\d+), (-?\d+), (-?\d+)\] '
                         r'max \[(-?\d+), (-?\d+), (-?\d+)\]', stdout):
        if int(m.group(1)) == iid:
            v = [int(m.group(i)) for i in range(4, 10)]
            # cache space (y down) -> figure space (x, height up, z)
            out[m.group(2)] = dict(min=[v[0], -v[4], v[2]], max=[v[3], -v[1], v[5]])
    return out


def parse_track(stdout):
    out = {}
    for m in re.finditer(r'track entry 0 frame (\d+) label (\d+) n \d+ x (-?[\d.]+) h (-?[\d.]+) z (-?[\d.]+)', stdout):
        out.setdefault(int(m.group(1)), {})[int(m.group(2))] = [float(m.group(3)), float(m.group(4)), float(m.group(5))]
    return out


def motion(iid, grp, seq, label):
    si = L.seqinfo(seq)[0]
    n = si['frames'] if not si['skeletal'] else si['total']
    frames = sorted(set([0, n // 4, n // 2, (3 * n) // 4, n - 1])) if n else [0]
    ent = outfit(iid, grp)
    _, so = L.pose_draw([ent], seq=seq, frames=frames, cell=(64, 64), zoom=3000, log=True)
    boxes = parse_boxes(so, iid)
    tr = parse_track(L.anim_track(ent, seq, frames, [27, 28, 50, 161]))
    rows = []
    for f in frames:
        bx = boxes.get(str(f)); t = tr.get(f, {})
        if not bx or 27 not in t:
            continue
        lo, hi = np.array(bx['min'], float), np.array(bx['max'], float)
        hand = np.array(t[28] if grp == 'shield' else t[27])
        zspan = max(hi[2] - lo[2], 1e-6)
        r = dict(frame=f, start_cycle=L.frame_start_cycles(si)[f] if not si['skeletal'] else f,
                 box_min=lo.tolist(), box_max=hi.tolist(), hand=hand.round(1).tolist(),
                 forward_share=float((hand[2] - lo[2]) / zspan),          # share of the item's depth in front of the hand
                 top_over_head=float(hi[1] - 196), lowest=float(lo[1]))
        if label in t:
            r['item_centroid'] = [round(x, 1) for x in t[label]]
            c = np.array(t[label])
            r['centroid_minus_hand'] = (c - hand).round(1).tolist()
        if grp == 'shield':
            r['inner_edge_x'] = float(lo[0]); r['outer_edge_x'] = float(hi[0])
        rows.append(r)
    return dict(seq=seq, name=L.seq_name(seq), total_cycles=si['total'], frames=frames, rows=rows)


def measure():
    out = []
    for iid, short, grp, cls, atk in ITEMS:
        d = L.items()[iid]
        m = WL.worn(iid, 0)
        A = WL.arrays(m)
        geo, frame = WS.geometry(A, cls)
        surf = WS.surface(A)
        rep = L.SA.audit_model(m)
        an = WL.anims(iid)
        c_atk, c_raw = census_attack(iid)
        attack = atk or c_atk or 426
        label = 161 if grp == 'shield' else 50
        rec = dict(id=iid, name=d['name'], short=short, group=grp, cls=cls, wear_positions=d['wear_positions'],
                   worn_models=d['wear_models'], two_handed=5 in d['wear_positions'][1:],
                   stance=dict(stand=an['stand'], walk=an['walk'], run=an['run'], block=an['block'],
                               stand_name=L.seq_name(an['stand']), walk_name=L.seq_name(an['walk'])),
                   attack=attack, attack_name=L.seq_name(attack), census_animations=c_raw,
                   worn=dict((k, geo[k]) for k in ('vertices', 'faces', 'length', 'width', 'thickness',
                                                   'axis_elevation_deg', 'axis_azimuth_deg', 'hand_label_nearest',
                                                   'hand_to_surface', 'hand_to_axis', 'grip_frac_from_butt',
                                                   'reach_beyond_hand_head', 'reach_beyond_hand_butt', 'shell_count',
                                                   'aabb_min', 'aabb_max', 'thin_normal_up_deg')),
                   members=geo['members'], silhouette=dict(broad=geo['silhouette_broad'], edge=geo['silhouette_edge']),
                   shield=({k: geo[k] for k in ('face_normal_x_deg', 'centre_outboard_of_hand', 'centre_above_hand',
                                               'centre_front_of_hand', 'inner_face_gap')} if cls == 'shield' else None),
                   labels=dict(vertex=surf['vertex_labels'], face=surf['face_labels']),
                   priorities=surf['priorities'], alpha_share=surf['alpha_share'], alpha_values=surf['alpha_values'],
                   alpha_priorities=surf['alpha_priorities'], alpha_layer=surf.get('alpha_layer'),
                   textures=surf['textures'], flat_share=surf['flat_share'],
                   paint=dict(n_col=rep.get('n_col'), tones_per_fam=rep.get('tones_per_fam'),
                              main_family_tones=rep.get('main_family_tones'), tones_max=rep.get('tones_max'),
                              micro=rep.get('boundary_micro_share'), bold=rep.get('boundary_bold_share'),
                              clash=rep.get('clash_mass'), sat_mean=rep.get('sat_mean'),
                              val_deep=rep.get('val_deep<=15'), val_dark=rep.get('val_dark16-32'),
                              val_mid=rep.get('val_mid33-55'), val_light=rep.get('val_light56-80'),
                              val_hot=rep.get('val_hot>80'), translucent_area=rep.get('translucent_area'),
                              accent_share=surf['paint'].get('accent_area_share'),
                              accent_largest_px_1x=surf['paint'].get('accent_largest_patch_px_1x')))
        mot = {}
        for nm, sq in (('stand', an['stand']), ('walk', an['walk']), ('run', an['run']), ('attack', attack)):
            try:
                mot[nm] = motion(iid, grp, sq, label)
            except Exception as e:      # noqa: BLE001
                mot[nm] = dict(error=str(e)[:300])
        rec['motion'] = mot
        out.append(rec)
        a = mot.get('attack', {})
        fs = [r['forward_share'] for r in a.get('rows', [])]
        print(f"{iid:6d} {short[:22]:22s} {grp:7s} faces {geo['faces']:4d} L {geo['length']:5.0f} labels "
              f"{list(surf['vertex_labels'])} prio {list(surf['priorities'])} col {rep.get('n_col')} "
              f"tpf {rep.get('tones_per_fam', 0):.1f} alpha {surf['alpha_share']:.2f} atk {attack} "
              f"fwd {[round(x, 2) for x in fs]}", flush=True)
    L.jdump(L.DATA / 'weapons.json', out)


YAWS = [0, 256, 512, 768, 1024, 1280, 1536, 1792]


def render():
    W = L.jload(L.DATA / 'weapons.json')
    for r in W:
        iid, grp = r['id'], r['group']
        ent = outfit(iid, grp)
        st = r['stance']['stand']
        cols = []
        for y in YAWS:
            cols.append(L.pose_draw([ent], seq=st, frames=(0,), yaw=y, pitch=150, zoom=640, cell=(220, 300))[0][0])
        S = Image.new('RGB', (220 * 8, 300), L.BG)
        for i, im in enumerate(cols):
            S.paste(im, (i * 220, 0))
        S.save(OUT / f'{iid}_stand8.png')
        a = r['motion'].get('attack', {})
        if 'frames' in a:
            si = L.seqinfo(r['attack'])[0]
            n = si['frames'] if not si['skeletal'] else si['total']
            fr = sorted(set(int(round(x)) for x in np.linspace(0, max(n - 1, 0), 6)))
            ims = L.pose_draw([ent], seq=r['attack'], frames=fr, yaw=1792, pitch=150, zoom=640, cell=(220, 300))[0]
            S = Image.new('RGB', (220 * len(ims), 300), L.BG)
            for i, im in enumerate(ims):
                S.paste(im, (i * 220, 0))
            S.save(OUT / f'{iid}_attack.png')
            if grp in ('ranged', 'shield', 'staff'):
                fm = fr[len(fr) // 2]
                cols = [L.pose_draw([ent], seq=r['attack'], frames=(fm,), yaw=y, pitch=150, zoom=640,
                                    cell=(220, 300))[0][0] for y in YAWS]
                S = Image.new('RGB', (220 * 8, 300), L.BG)
                for i, im in enumerate(cols):
                    S.paste(im, (i * 220, 0))
                S.save(OUT / f'{iid}_attack8.png')
        print(iid, 'rendered', flush=True)


if __name__ == '__main__':
    globals()[sys.argv[1]]()
