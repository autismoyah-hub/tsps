"""p2_floors_archetypes.py render|measure : Part 2 (D5.2 + D5.3).

A. Multi-floor telegraph legibility. Our Solar Nova (Sitting i, v2) and 11 real floor telegraphs drawn by the client on
   FOUR real arena floors (Fortis sand: bright; ToB Verzik stone: dark; ToA Wardens red tile: warm/red; Inferno: hot
   orange), same relative camera (R4 pitch/distance), a player 3 tiles west, no boss. Warning-phase frames only.
   Per (effect, floor), on the effect mask (|frame - bare| > 36):
     dL / dHue        mean luminance / hue change vs the bare floor (R4 C1)
     edge_contrast    |L(effect border band, 3 px inside the mask edge) - L(bare floor ring 3..9 px outside)|
     border_dL        mean L change of the border band; inner_dL: of the interior (mask eroded by 4 px)
     framing          'dark rim' (border_dL < -15), 'bright rim' (> +15), 'none'
B. Archetypes (model + motion):
   beams:   Fortis sunfire 2698, Fortis crystal charge 2689 / attack 2693, Doom beam head/middle/end/impact/charge,
            Verzik P1 pillar 1582, Akkha lightning 2256, Hueycoatl loot beam 3002 (vertical light-shaft reference)
   mortars: projectiles on a 5-tile arc (OUR staging: start height 90, end 0, slope 40, 60 cycles; the real server
            slopes are not in the cache), each paired with its real landing spot where one exists
   auras:   spots on the player (aspot p1), close camera; occlusion = share of the player's own pixels changed
   Model side for every id: faces, opaque share, alpha values, priorities, sequence cycles / loop / kind, amb / con.
Writes data/p2-floors.json, data/p2-archetypes.json. Frames: work/p2/<key>/ (private).
"""
import sys, json, pathlib
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import w2alib as W

FLOORS = ['fortis', 'verzik', 'baba', 'inferno']   # Wardens room is plane 1: arena_view draws spots on plane 0 only
# key, title, lines(x, y) -> list, warning cycles
TELE = [
    ('nova_i', 'OURS Nova (Sitting i) warning', lambda x, y: [f'loc 63171 {x-1} {y-1} 10 0 100 191 sync'], range(110, 171, 10)),
    ('nova_v2', 'OURS Nova v2 warning', lambda x, y: [f'loc 63171 {x-1} {y-1} 10 0 100 155 sync', f'loc 63201 {x} {y-1} 10 0 100 155 sync'],
     range(110, 151, 8)),
    ('wardens', 'Wardens P3 tile 2228 + warn 2198', lambda x, y: [f'spot 2228 {x} {y} 0 100', f'spot 2198 {x} {y} 0 100'], range(104, 129, 6)),
    ('vard', 'Vardorvis spike warning 2510', lambda x, y: [f'spot 2510 {x} {y} 0 100'], range(110, 181, 14)),
    ('doom', 'Doom burrow telegraph 3416', lambda x, y: [f'spot 3416 {x} {y} 0 100'], range(110, 157, 9)),
    ('yamaportal', 'Yama floor portal 3274', lambda x, y: [f'spot 3274 {x} {y} 0 100'], range(172, 221, 8)),
    ('levi', 'Leviathan 360 ground 2503', lambda x, y: [f'spot 2503 {x} {y} 0 100'], range(102, 121, 4)),
    ('dukemelee', 'Duke melee tile 2440', lambda x, y: [f'spot 2440 {x} {y} 0 100'], range(104, 131, 6)),
    ('moons', 'Moons floor symbol 2747', lambda x, y: [f'spot 2747 {x} {y} 0 100'], range(104, 151, 9)),
    ('amox', 'Amoxliatl ice floor 2940', lambda x, y: [f'spot 2940 {x} {y} 0 100'], range(102, 129, 6)),
    ('apmeken', 'ToA Apmeken sight floor 2136', lambda x, y: [f'spot 2136 {x} {y} 0 100'], range(110, 171, 12)),
    ('vzsafe', 'Verzik power-blast safe zone 1595', lambda x, y: [f'spot 1595 {x} {y} 0 100'], range(110, 191, 16)),
    ('bloodpool', 'Blood Moon pool 2750', lambda x, y: [f'spot 2750 {x} {y} 0 100'], range(110, 181, 14)),
]


def scene(floor, extra):
    return W.head(floor) + W.actors(floor, boss=False) + extra


def render_floors(workers=4):
    jobs = []
    for fl in FLOORS:
        f = W.FLOORS[fl]
        allc = sorted({c for *_, cs in TELE for c in cs})
        jobs.append((f'bare-{fl}', scene(fl, []), allc))
        for key, title, fn, cs in TELE:
            jobs.append((f'{key}-{fl}', scene(fl, fn(f['x'], f['y'])), list(cs)))
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(lambda j: W.render(j[0], j[1], j[2], 'p2'), jobs))


def floor_measure():
    import cv2
    out = {}
    for fl in FLOORS:
        allc = sorted({c for *_, cs in TELE for c in cs})
        bare = W.render(f'bare-{fl}', scene(fl, []), allc, 'p2')
        Lf = None
        for key, title, fn, cs in TELE:
            f = W.FLOORS[fl]
            fr = W.render(f'{key}-{fl}', scene(fl, fn(f['x'], f['y'])), list(cs), 'p2')
            rows = []
            for c in cs:
                a, b = fr[c].astype(int), bare[c].astype(int)
                m = np.abs(a - b).sum(2) > 36
                if m.sum() < 150: continue
                mu = m.astype(np.uint8)
                inner = cv2.erode(mu, np.ones((9, 9), np.uint8)).astype(bool)
                band = m & ~cv2.erode(mu, np.ones((7, 7), np.uint8)).astype(bool)
                ring = cv2.dilate(mu, np.ones((19, 19), np.uint8)).astype(bool) & ~cv2.dilate(mu, np.ones((7, 7), np.uint8)).astype(bool)
                La, Lb = W.lum(a), W.lum(b)
                floorL = float(np.median(Lb[ring])) if ring.any() else float(np.median(Lb[m]))
                r = dict(cycle=c, area=int(m.sum()), dL=float((La - Lb)[m].mean()), dHue=W.V4.hue_dist(fr[c][m], bare[c][m]),
                         floorL=floorL, edge_contrast=float(abs(La[band].mean() - floorL)) if band.any() else 0.0,
                         border_dL=float((La - Lb)[band].mean()) if band.any() else 0.0,
                         inner_dL=float((La - Lb)[inner].mean()) if inner.any() else None,
                         effectL=float(La[m].mean()), inner_minus_border=float(La[inner].mean() - La[band].mean()) if inner.any() and band.any() else None)
                rows.append(r)
            if not rows:
                out.setdefault(key, {})[fl] = dict(visible=False); continue
            med = {k: round(float(np.median([r[k] for r in rows if r[k] is not None])), 1) for k in rows[0] if k != 'cycle'
                   and any(r[k] is not None for r in rows)}
            bd = med['border_dL']
            med['framing'] = 'dark rim' if bd < -15 else 'bright rim' if bd > 15 else 'none'
            med['pass_C1'] = bool(abs(med['dL']) >= 25 or med['dHue'] >= 60)
            med['frames'] = len(rows)
            med['show_cycle'] = rows[len(rows) // 2]['cycle']
            out.setdefault(key, {})[fl] = med
            print(fl, key, json.dumps(med), flush=True)
    for key, title, *_ in TELE:
        out[key]['_title'] = title
    W.jdump(W.DATA / 'p2-floors.json', out)


# ------------------------------------------------------------------------------------------ archetypes
X, Y = 1826, 3102
BEAMS = [
    ('sunfire', 'Fortis sunfire beam 2698', [f'spot 2698 {X} {Y} 0 100'], 250),
    ('crystcharge', 'Fortis crystal charge beam 2689', [f'spot 2689 {X} {Y} 0 100'], 222),
    ('crystattack', 'Fortis crystal attack beam 2693', [f'spot 2693 {X} {Y} 0 100'], 222),
    ('doomcharge', 'Doom beam charge-up 3412', [f'spot 3412 {X} {Y} 0 100'], 160),
    ('doomhead', 'Doom beam head 3409 + middle 3410 + end 3411 (3 tiles N)',
     [f'spot 3409 {X} {Y} 0 100', f'spot 3410 {X} {Y+1} 0 100', f'spot 3410 {X} {Y+2} 0 100', f'spot 3411 {X} {Y+3} 0 100'], 160),
    ('doomimpact', 'Doom beam impact 3413', [f'spot 3413 {X} {Y} 0 100'], 130),
    ('vzpillar', 'Verzik P1 impact pillar 1582', [f'spot 1582 {X} {Y} 0 100'], 130),
    ('akkhalight', 'Akkha lightning 2256', [f'spot 2256 {X} {Y} 0 100'], 130),
    ('lootbeam', 'Hueycoatl loot beam 3002 (light-shaft reference)', [f'spot 3002 {X} {Y} 0 100'], 284),
]
BEAM_IDS = {'sunfire': [2698], 'crystcharge': [2689], 'crystattack': [2693], 'doomcharge': [3412], 'doomhead': [3409, 3410, 3411],
            'doomimpact': [3413], 'vzpillar': [1582], 'akkhalight': [2256], 'lootbeam': [3002]}
MORTARS = [  # key, title, projectile id, landing spot id or None
    ('yamarock', 'Yama flaming rock projectile 3254 -> impact 3255', 3254, 3255),
    ('yamameteor', 'Yama meteor projectile 3271 -> impact 3255', 3271, 3255),
    ('acidbomb', 'Verzik acid bomb 1598 -> impact 1600', 1598, 1600),
    ('olmbomb', 'Olm crystal bomb travel 1352 -> explode 40', 1352, 40),
    ('jug', 'Zebak water jug 2173 -> break 2192', 2173, 2192),
    ('levibomb', 'Leviathan bomb 2506 -> explode 2494', 2506, 2494),
    ('doomrock', 'Doom rock projectile 3388 -> impact 3404', 3388, 3404),
    ('wbomb', 'Wardens bomb 2224', 2224, None),
    ('babaskull', 'Ba-Ba skull projectile 2246', 2246, None),
    ('hotsand', 'Colosseum hot sand 2709', 2709, None),
    ('yamaskull', 'Yama fire skull projectile 3250 -> impact 3251', 3250, 3251),
    ('cleave_v2', 'OURS Cleave v2 wave 4253 -> impact 4254 (low, flat)', 4253, 4254),
]
AURAS = [
    ('yamafire', 'Yama fire immunity 3280', 3280), ('yamashadow', 'Yama shadow immunity 3281', 3281),
    ('yamafireimp', 'Yama magic fire impact (player) 3247', 3247), ('vzpoison', 'Verzik P2 poison aura 1590', 1590),
    ('vzprotect', 'Verzik power-blast protection 1597', 1597), ('spores', 'Vardorvis spores idle 2524', 2524),
    ('olmburn', 'Olm burn-with-me 1351', 1351), ('levibuff', 'Leviathan buff spawn 2298', 2298),
    ('smokeshield', 'Smoke devil pool shield 3139', 3139), ('nminfect', 'Nightmare infection despawn 2542', 2542),
    ('apmeken', 'ToA Apmeken sight warning 2134', 2134), ('olmheal', 'Olm heal-me 1363', 1363),
    ('volatile', 'Volatile nightmare staff hit 1759', 1759), ('kephrishield', 'Kephri scarab shield alive 2141', 2141),
]
PROJ = f'{X-5},{Y}', f'{X},{Y}'


def beam_head():
    f = W.FLOORS['fortis']
    return W.head()      # the R4 camera (player 72 px); the 2300-unit wide view left small beams under the 200 px visibility floor


def aura_head():
    f = W.FLOORS['fortis']
    return ['plane 0', 'pin', 'size 640 640', 'focal 900', f"camera {f['x'] - 3 + 0.5} {f['y']}.0 16080 1100 420 110"]


def proj_lines(pid, land, title):
    if pid >= 4200:
        return [f'proj 4253 {X},{Y+3} {X},{Y-1} 5 5 100 147 0 0', f'spot 4254 {X} {Y-1} 0 148']
    L = [f'proj {pid} {PROJ[0]} {PROJ[1]} 90 0 100 160 40 0']
    if land: L.append(f'spot {land} {X} {Y} 0 160')
    return L


def render_arch(workers=4):
    jobs = [('a-bare-beam', beam_head() + W.actors(), list(range(98, 286, 3)))]
    for k, t, lines, last in BEAMS: jobs.append((f'beam-{k}', beam_head() + W.actors() + lines, list(range(98, last + 1, 3))))
    jobs.append(('a-bare-mortar', W.head() + W.actors(), list(range(98, 231, 2))))
    for k, t, pid, land in MORTARS: jobs.append((f'mortar-{k}', W.head() + W.actors() + proj_lines(pid, land, t), list(range(98, 231, 2))))
    jobs.append(('a-bare-aura', aura_head() + W.actors(), list(range(98, 200, 2))))
    for k, t, sid in AURAS:
        jobs.append((f'aura-{k}', aura_head() + W.actors() + [f'aspot p1 {sid} 0 100'], list(range(98, 200, 2))))
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(lambda j: W.render(j[0], j[1], j[2], 'p2'), jobs))


def model_side(i):
    sys.path.insert(0, str(W.TF / 'tools')); import osrscache as OC
    if i >= 4200:
        p = {4253: 'wave', 4254: 'impact'}[i]
        m = OC.decode_model((W.B / 'val-v7b-raid-vfx-v2' / p / f'{p}.bin').read_bytes()); sp = None
    else:
        sp = W.SPOTS[i]; m = OC.model(sp['model'])
    n = len(m['faces']); al = np.asarray(m['alpha'] or [0] * n); pr = np.asarray(m['priorities'] or [0] * n)
    V = np.asarray(m['vertices'], float)
    out = dict(id=i, faces=n, opaque_share=round(float((al == 0).mean()), 3), alpha_values=sorted({int(x) for x in al if x > 0})[:10],
               priorities=sorted({int(x) for x in pr}), extent_xyz=[int(x) for x in np.ptp(V, 0)], colours=len(set(m['colors'])),
               fmt=m.get('format'), bone_weights=bool(m.get('has_bone_weights')))
    if sp:
        s = sp['s']
        out.update(name=sp['name'], seq=sp['sequence'], seq_kind=s.get('kind'), cycles=s.get('cycles'), loop=s.get('loop'),
                   frames=s.get('frames'), uses=s.get('uses'), ambient=sp['ambient'], contrast=sp['contrast'], scale=sp['scale'],
                   alpha_first=s.get('alpha_first'), alpha_min=s.get('alpha_min'), size_first=s.get('size_first'), size_max=s.get('size_max'))
    return out


def arch_measure():
    res = dict(beams={}, mortars={}, auras={})
    ph_beam = None
    # beams
    bc = list(range(98, 286, 3)); bare = W.render('a-bare-beam', beam_head() + W.actors(), bc, 'p2')
    a = W.render('a-noplayer-beam', beam_head() + W.actors()[:1], [101], 'p2')[101]
    ys, xs = np.nonzero(np.abs(bare[101].astype(int) - a.astype(int)).sum(2) > 36); ph_beam = int(ys.max() - ys.min())
    for k, t, lines, last in BEAMS:
        cs = list(range(98, last + 1, 3)); fr = W.render(f'beam-{k}', beam_head() + W.actors() + lines, cs, 'p2')
        ms = W.V4.measure(fr, {c: bare[c] for c in cs}, ph_beam); sm = W.V4.summary(ms, last - 100)
        ext = {}
        if sm.get('visible'):
            pk = sm['peak']; m = np.abs(fr[pk].astype(int) - bare[pk].astype(int)).sum(2) > 36
            ext = dict(peak_shape=W.shape_stats(m), heat=W.heat_classes(fr[pk][m]),
                       sweep_px=int(np.ptp([ms[c]['box'][0] + ms[c]['box'][2] for c in cs if 'box' in ms[c]]) / 2))
        res['beams'][k] = dict(title=t, summary=sm, ext=ext, models=[model_side(i) for i in BEAM_IDS[k]], per_cycle=ms)
        print('beam', k, json.dumps(sm)[:150], flush=True)
    res['beams']['_player_px'] = ph_beam
    # mortars
    mc = list(range(98, 231, 2)); bare = W.render('a-bare-mortar', W.head() + W.actors(), mc, 'p2')
    ph, _ = W.player_height()
    for k, t, pid, land in MORTARS:
        fr = W.render(f'mortar-{k}', W.head() + W.actors() + proj_lines(pid, land, t), mc, 'p2')
        ms = W.V4.measure(fr, {c: bare[c] for c in mc}, ph)
        fl = [c for c in mc if c < (148 if pid >= 4200 else 160) and ms[c]['area'] >= 30]
        apex = min((ms[c]['box'][1] for c in fl if 'box' in ms[c]), default=None)
        inflight = dict(frames=len(fl), mean_area=round(float(np.mean([ms[c]['area'] for c in fl])), 1) if fl else 0,
                        max_area=max((ms[c]['area'] for c in fl), default=0),
                        hot=round(float(np.mean([ms[c].get('hot', 0) for c in fl])), 3) if fl else 0,
                        apex_y=apex)
        land_ = [c for c in mc if c >= (148 if pid >= 4200 else 160)]
        lm = {c: ms[c] for c in land_}
        lsm = W.V4.summary(lm, 70) if land else None
        res['mortars'][k] = dict(title=t, inflight=inflight, landing=lsm,
                                 models=[model_side(pid)] + ([model_side(land)] if land else []), per_cycle=ms)
        print('mortar', k, json.dumps(inflight), flush=True)
    res['mortars']['_player_px'] = ph
    # auras
    ac = list(range(98, 200, 2)); bare = W.render('a-bare-aura', aura_head() + W.actors(), ac, 'p2')
    nop = W.render('a-noplayer-aura', aura_head() + W.actors()[:1], [100], 'p2')[100]
    pm = np.abs(bare[100].astype(int) - nop.astype(int)).sum(2) > 36
    ys, xs = np.nonzero(pm); pha = int(ys.max() - ys.min())
    for k, t, sid in AURAS:
        fr = W.render(f'aura-{k}', aura_head() + W.actors() + [f'aspot p1 {sid} 0 100'], ac, 'p2')
        ms = W.V4.measure(fr, {c: bare[c] for c in ac}, pha); sm = W.V4.summary(ms, 98)
        occ = []
        for c in ac:
            d = np.abs(fr[c].astype(int) - bare[c].astype(int)).sum(2) > 36
            if d.sum() >= 30: occ.append(float((d & pm).sum() / pm.sum()))
        ext = {}
        if sm.get('visible'):
            pk = sm['peak']; m = np.abs(fr[pk].astype(int) - bare[pk].astype(int)).sum(2) > 36
            ext = dict(heat=W.heat_classes(fr[pk][m]), shape=W.shape_stats(m))
        res['auras'][k] = dict(title=t, summary=sm, ext=ext, occlusion_median=round(float(np.median(occ)), 3) if occ else 0,
                               occlusion_max=round(float(max(occ)), 3) if occ else 0, visible_cycles=len(occ) * 2,
                               model=model_side(sid), per_cycle=ms)
        print('aura', k, res['auras'][k]['occlusion_median'], json.dumps(sm)[:120], flush=True)
    res['auras']['_player_px'] = pha
    W.jdump(W.DATA / 'p2-archetypes.json', res)


if __name__ == '__main__':
    for a in sys.argv[1:]:
        {'render': lambda: (render_floors(), render_arch()), 'measure': lambda: (floor_measure(), arch_measure()),
         'floors': lambda: (render_floors(), floor_measure()), 'arch': lambda: (render_arch(), arch_measure())}[a]()
