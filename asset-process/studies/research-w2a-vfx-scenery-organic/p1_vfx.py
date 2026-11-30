"""p1_vfx.py render|measure : Part 1 (D5.1). 40+ real modern raid/endgame effects beside our Solar Nova and Eclipse Cleave
(Sitting i and v2), each drawn by the client on the SAME Fortis tile with R4's camera and yardsticks, every cycle paired
with a bare twin (the effect is what differs). Adds to R4's measures:
  shape at PEAK and at MAX-HEIGHT: solidity, fragments, spikes, roughness, aspect (silhouette breakup / "sail" test)
  core-to-shell: white-hot px / effect px; white-hot bbox width / effect bbox width (visual core thickness)
  heat ladder: share of effect pixels white-hot / gold / orange / crimson / ember / cool / neutral (peak and life mean)
  residue: the late floor mark (85% of the way from peak to last): radial irregularity, solidity, spikes, dL vs sand
Model side (cache): faces, opaque share, alpha values, HSL16 ladder of the drawn faces (area weighted), amb/con.
Writes data/p1-vfx.json. Frames: work/frames/<key>/ (private).
"""
import sys, json, pathlib
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import w2alib as W

X, Y = 1826, 3102
S = lambda i, c=100, x=X, y=Y: f'spot {i} {x} {y} 0 {c}'
# key, owner, family, title, lines, last cycle
EFFECTS = [
    # ---- ours
    ('nova_i', 'ours', 'Sanctum', 'OURS Solar Nova (Sitting i)', [f'loc 63171 {X-1} {Y-1} 10 0 100 191 sync'], 199),
    ('nova_v2', 'ours', 'Sanctum', 'OURS Solar Nova v2 (Sitting j: Usable)',
     [f'loc 63171 {X-1} {Y-1} 10 0 100 155 sync', f'loc 63201 {X} {Y-1} 10 0 100 155 sync', S(4251, 155), S(4252, 160)], 199),
    ('cleave_i', 'ours', 'Sanctum', 'OURS Eclipse Cleave (Sitting i)', [f'proj 4170 {X},{Y+3} {X},{Y-1} 5 5 100 147 0 0'], 160),
    ('cleave_v2', 'ours', 'Sanctum', 'OURS Eclipse Cleave v2 (Sitting j: Close)',
     [f'proj 4253 {X},{Y+3} {X},{Y-1} 5 5 100 147 0 0', S(4254, 148, X, Y - 1)], 185),
    # ---- Fortis Colosseum / Sol Heredit (2024)
    ('sunfire', 'real', 'Fortis', 'Fortis sunfire lightning beam 2698', [S(2698)], 252),
    ('crystalbeam', 'real', 'Fortis', 'Fortis crystal attack beam 2693 + impact 2697', [S(2693), S(2697, 120)], 226),
    ('solmelee', 'real', 'Fortis', 'Sol Heredit melee ground spot 2669', [S(2669)], 132),
    ('clap', 'real', 'Fortis', 'Colossi clap shockwave 2679', [S(2679)], 192),
    ('totem', 'real', 'Fortis', 'Colosseum totem impact 2688', [S(2688)], 132),
    ('javelin', 'real', 'Fortis', 'Colossi javelin spearhead fire 2677', [S(2677)], 162),
    ('solexplode', 'real', 'Fortis', 'Colosseum final-boss explosion 2724', [S(2724)], 162),
    # ---- Yama (2025)
    ('yama', 'real', 'Yama', 'Yama meteor 3270 -> flaming-rock impact 3255', [S(3270), S(3255, 200)], 252),
    ('skullimpact', 'real', 'Yama', 'Yama flaming-skull fire impact 3251', [S(3251)], 147),
    ('voidflare', 'real', 'Yama', 'Yama voidflare explosion (red) 3239', [S(3239)], 138),
    ('shadowspike', 'real', 'Yama', 'Yama shadow spike 3256', [S(3256)], 222),
    ('firewall', 'real', 'Yama', 'Yama fire wall 3267', [S(3267)], 132),
    ('flamingrock', 'real', 'Yama', 'Yama flaming rock 3253', [S(3253)], 222),
    ('yamaportal', 'real', 'Yama', 'Yama floor portal 3274', [S(3274)], 266),
    # ---- Tombs of Amascut (2022)
    ('wardens', 'real', 'ToA', 'Wardens P3 tile 2228 + warn 2198 -> strike 2197', [S(2228), S(2198), S(2197, 130)], 162),
    ('wexplode', 'real', 'ToA', 'Wardens explosion 2216', [S(2216)], 252),
    ('bloodwave', 'real', 'ToA', 'Wardens blood wave 2201', [S(2201)], 178),
    ('drone', 'real', 'ToA', 'Wardens drone strike fire 2235', [S(2235)], 162),
    ('jugbreak', 'real', 'ToA', 'Zebak water-jug break 2192', [S(2192)], 192),
    ('roardust', 'real', 'ToA', 'Zebak roar wave dust 2184', [S(2184)], 162),
    ('zebakrock', 'real', 'ToA', 'Zebak rock fall 2195', [S(2195)], 252),
    ('akkhalight', 'real', 'ToA', 'Akkha lightning 2256', [S(2256)], 132),
    ('akkhaburn', 'real', 'ToA', 'Akkha burn 2258', [S(2258)], 137),
    ('akkhadark', 'real', 'ToA', 'Akkha darkness 2257', [S(2257)], 132),
    ('akkhaorb', 'real', 'ToA', 'Akkha enrage orb impact 2260', [S(2260)], 125),
    ('scarab', 'real', 'ToA', 'Kephri kamikaze scarab explosion 2148', [S(2148)], 162),
    ('babarock', 'real', 'ToA', 'Ba-Ba rock fall 2250', [S(2250)], 252),
    # ---- Theatre of Blood (2018)
    ('vzpillar', 'real', 'ToB', 'Verzik P1 impact pillar 1582', [S(1582)], 132),
    ('vzacid', 'real', 'ToB', 'Verzik acid-bomb impact 1600', [S(1600)], 137),
    ('vzlight', 'real', 'ToB', 'Verzik P2 lightning 1585', [S(1585)], 190),
    ('vzranged', 'real', 'ToB', 'Verzik ranged impact 1584', [S(1584)], 170),
    ('vzsafe', 'real', 'ToB', 'Verzik power-blast safe zone 1595', [S(1595)], 252),
    ('vzcreeper', 'real', 'ToB', 'Verzik P3 creeper / tornado 1602', [S(1602)], 252),
    # ---- Chambers of Xeric (2017)
    ('olmbomb', 'real', 'CoX', 'Olm crystal bomb explosion 40', [S(40)], 197),
    ('olmshock', 'real', 'CoX', 'Olm shockwave 1356', [S(1356)], 147),
    ('olmcrystal', 'real', 'CoX', 'Olm crystal explode 1358', [S(1358)], 147),
    ('olmburn', 'real', 'CoX', 'Olm burn-with-me player fire 1351', [S(1351)], 232),
    # ---- Desert Treasure II (2023)
    ('levi', 'real', 'DT2', 'Leviathan 360 ground 2503 + lightning 2504', [S(2503), S(2504)], 162),
    ('leviexplode', 'real', 'DT2', 'Leviathan boulder explode 2494', [S(2494)], 192),
    ('vard', 'real', 'DT2', 'Vardorvis spike warning 2510 -> spike 2512', [S(2510), S(2512, 190)], 252),
    ('duke', 'real', 'DT2', 'Duke vent spawn 2431 -> idle 2432', [S(2431), S(2432, 160)], 222),
    ('dukemelee', 'real', 'DT2', 'Duke melee tile slam 2440', [S(2440)], 192),
    ('screech', 'real', 'DT2', 'Whisperer screech 2470', [S(2470)], 222),
    # ---- Nightmare (2020), Doom (2025), Moons (2024), Hueycoatl (2024), Muspah, Branda (2024), Amoxliatl (2024)
    ('nmblast', 'real', 'Nightmare', 'Nightmare impact blast 1782', [S(1782)], 222),
    ('doom', 'real', 'Doom', 'Doom burrow telegraph 3416 -> move 3415', [S(3416), S(3415, 160)], 252),
    ('doomslam', 'real', 'Doom', 'Doom area slam 3370', [S(3370)], 186),
    ('doomexplode', 'real', 'Doom', 'Doom burrowed explosion 3373', [S(3373)], 192),
    ('doomrock', 'real', 'Doom', 'Doom rock projectile impact 3404', [S(3404)], 135),
    ('doombeam', 'real', 'Doom', 'Doom beam impact 3413', [S(3413)], 132),
    ('bloodpool', 'real', 'Moons', 'Blood Moon blood pool 2750', [S(2750)], 194),
    ('hueyslam', 'real', 'Hueycoatl', 'Hueycoatl tail-slam shockwave impact 2993', [S(2993)], 162),
    ('muspah', 'real', 'Muspah', 'Phantom Muspah explosion 2322', [S(2322)], 252),
    ('branda', 'real', 'Royal Titans', 'Branda fire AoE 3214', [S(3214)], 282),
    ('amoxice', 'real', 'Amoxliatl', 'Amoxliatl ice-block explosion 2946', [S(2946)], 142),
]
LAST = {k: e for k, *_, e in EFFECTS}


def cycles(key):
    last = LAST[key]
    step = 2 if last - 100 <= 110 else 3
    return list(range(98, last + 1, step))


def render_all(workers=4):
    def one(e):
        key, owner, fam, title, lines, last = e
        W.render(key, W.head() + W.actors() + lines, cycles(key))
        return key
    allc = sorted({c for e in EFFECTS for c in cycles(e[0])})
    W.render('bare', W.head() + W.actors(), allc)
    with ThreadPoolExecutor(workers) as ex:
        for k in ex.map(one, EFFECTS): print('rendered', k, flush=True)


# ------------------------------------------------------------------------------------------ model side
def model_stats(key, lines):
    sys.path.insert(0, str(W.TF / "tools")); import osrscache as OC
    out = []
    ids = [int(t.split()[1]) for t in lines if t.startswith(('spot', 'proj'))]
    for i in ids:
        if i >= 4200:   # ours (v2): read the authored bins
            p = {4251: 'column', 4252: 'scorch', 4253: 'wave', 4254: 'impact'}.get(i)
            if not p: continue
            m = OC.decode_model((W.B / 'val-v7b-raid-vfx-v2' / p / f'{p}.bin').read_bytes()); amb = con = None
        elif i >= 4000:
            continue
        else:
            sp = W.SPOTS[i]; m = OC.model(sp['model']); amb, con = sp['ambient'], sp['contrast']
        out.append(dict(id=i, **ladder(m), ambient=amb, contrast=con))
    return out


def ladder(m):
    V = np.asarray(m['vertices'], float); F = np.asarray(m['faces'], int)
    n = len(F)
    al = np.asarray(m['alpha'] or [0] * n); rt = np.asarray(m['render_types'] or [0] * n)
    tex = np.asarray(m['face_textures'] or [-1] * n)
    col = np.asarray(m['colors'], int) & 0xffff
    drawn = (al < 254) & ((rt & 3) < 2)
    a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    w = a * drawn
    hs = {}
    for c, ww in zip(col, w):
        if ww > 0: hs[int(c)] = hs.get(int(c), 0) + ww
    tot = max(sum(hs.values()), 1)
    lad = sorted(((W.hsl16(c), v / tot) for c, v in hs.items()), key=lambda t: -t[0][2])
    big = [(list(h), round(s, 3)) for h, s in lad if s >= 0.01]
    ls = np.array([h[2] for h, s in lad]); ss = np.array([s for h, s in lad])
    return dict(faces=int(n), drawn=int(drawn.sum()), opaque_share=round(float((drawn & (al == 0)).sum() / max(drawn.sum(), 1)), 3),
                alpha_values=sorted({int(x) for x in al[drawn] if x > 0})[:12], colours=len(hs),
                L_hot_share=round(float(ss[ls >= 100].sum()), 3), L_mid_share=round(float(ss[(ls >= 50) & (ls < 100)].sum()), 3),
                L_dark_share=round(float(ss[ls < 50].sum()), 3), textured=int((tex >= 0).sum()), ladder=big[:14])


# ------------------------------------------------------------------------------------------ measure
def measure_all():
    ph, pbox = W.player_height()
    print('player px', ph)
    allc = sorted({c for e in EFFECTS for c in cycles(e[0])})
    bare = W.render('bare', W.head() + W.actors(), allc)
    res = dict(_player_height_px=ph, _player_box=pbox)
    for key, owner, fam, title, lines, last in EFFECTS:
        cs = cycles(key)
        fr = W.render(key, W.head() + W.actors() + lines, cs)
        ms = W.V4.measure(fr, {c: bare[c] for c in cs}, ph)
        sm = W.V4.summary(ms, last - 100)
        ext = {}
        if sm.get('visible'):
            vis = [c for c in cs if ms[c]['area'] >= 200]
            pk = sm['peak']
            mh = max(vis, key=lambda c: (ms[c].get('height', 0), ms[c]['area']))
            ma = max(vis, key=lambda c: ms[c]['area'])
            def mask(c): return np.abs(fr[c].astype(int) - bare[c].astype(int)).sum(2) > 36
            def shp(c):
                m = mask(c); st = W.shape_stats(m) or {}
                px = fr[c][m]; L = W.lum(px)
                hot = m.copy(); hot[m] = L > 215
                ys, xs = np.nonzero(m); hy, hx = np.nonzero(hot)
                st['hot_share'] = round(float((L > 215).mean()), 3)
                st['core_width_ratio'] = round(float((np.ptp(hx) + 1) / (np.ptp(xs) + 1)), 3) if len(hx) > 8 else 0.0
                st['core_height_ratio'] = round(float((np.ptp(hy) + 1) / (np.ptp(ys) + 1)), 3) if len(hy) > 8 else 0.0
                st['heat'] = W.heat_classes(px)
                st['cycle'] = c
                return st
            life_heat = {k: 0.0 for k in W.HEAT}; npx = 0
            for c in vis:
                m = mask(c); h = W.heat_classes(fr[c][m]); n = int(m.sum())
                for k in h: life_heat[k] += h[k] * n
                npx += n
            life_heat = {k: round(v / max(npx, 1), 3) for k, v in life_heat.items()}
            # residue: 85% of the way from peak to the last visible frame
            rc = min(vis, key=lambda c: abs(c - (pk + 0.85 * (vis[-1] - pk))))
            rm = mask(rc)
            res_ = dict(cycle=rc, area=int(rm.sum()), dL=ms[rc].get('dL'), height=ms[rc].get('height'),
                        shape=W.shape_stats(rm), radial=W.radial_irregularity(rm), heat=W.heat_classes(fr[rc][rm]))
            ext = dict(peak_shape=shp(pk), maxheight_shape=shp(mh), maxarea_shape=shp(ma), life_heat=life_heat, residue=res_,
                       vis_cycles=len(vis) * (cs[1] - cs[0]))
        res[key] = dict(owner=owner, family=fam, title=title, lines=lines, step=cs[1] - cs[0], summary=sm, ext=ext,
                        model=model_stats(key, lines), per_cycle=ms)
        print(f"{key:12s} {owner} {json.dumps(sm)[:160]}", flush=True)
    W.jdump(W.DATA / 'p1-vfx.json', res)


if __name__ == '__main__':
    for a in sys.argv[1:]: {'render': render_all, 'measure': measure_all}[a]()
