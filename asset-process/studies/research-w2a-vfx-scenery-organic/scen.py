"""scen.py measure arch|org | capture arch|org : Parts 3 and 4 (D6.1 cool carved architecture, D6.2 organic scenery).

Subjects: 40 real modern raid / Varlamore / DT2 landmarks + our Rift Obelisk v1 (Strong) and v2 (lost to v1);
51 real organic pieces (trees, roots, rocks, cliffs, crystals, water, coral). Real models are merged exactly as
research-environments-craft/env_study.merged reads them; ours from their .bin (val-v4-obelisk-v2 loose defs).

Reuses READ ONLY: research-r6-scenery-ui-mastery/r6lib.py (orthographic raster, palette, client_lit via the
research-effects2 harness on Fortis sand) and r6_measure.py (env_numbers: env_study geometry/paint/lit; views:
seen colours / tones over 8 yaws). Adds:
  silhouette x 8 yaws (pitch 0): min/max width over the upper 70% (360 massing), side/front ratio, openings
    (holes inside the silhouette, share of its area, max over yaws), crown peaks (spires) and top taper,
    silhouette spikes and solidity (front);
  relief: concave / sharp fold shares (env_study dihedrals), broad planes, faces per tile;
  paint: colours >= 1% area, value span, accent shares (gold/metal, moss/green, glow L >= 100), S0 grey share;
  organic: textured share + texture ids + UV tile span (texture-triangle PM/PN lengths), texture transparency,
    loose pieces (vertex-connected components) and canopy clusters, alpha share, base sinking, trunk lean / flare /
    twist, up-facing strata levels.
Writes data/p3-arch.json, data/p4-organic.json; client captures work/cap/<key>-<yaw>.png (private).
"""
import sys, json, math, pathlib, collections
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / 'research-r6-scenery-ui-mastery'))
import w2alib as W
import r6lib as L          # read only (its import only re-creates its own existing folders)
import r6_measure as RM    # read only
ES, G, OC, objlib = L.ES, L.G, L.OC, L.objlib

B = W.B
OURS = {
    'obelisk_v1': dict(label='OURS Rift Obelisk v1 (Strong; preferred)', bin=B / 'scenery-eclipse-obelisk/obelisk-final.bin',
                       loc=B / 'val-v4-obelisk-v2/obelisk.loc'),
    'obelisk_v2': dict(label='OURS Rift Obelisk v2 (lost to v1)', bin=B / 'val-v4-obelisk-v2/obelisk-v2.bin',
                       loc=B / 'val-v4-obelisk-v2/v2.loc'),
}
ARCH = [  # (key, loc id, label, family)
    ('xeric', 29937, 'Xerician Statue 29937', 'CoX'), ('olmic', 29944, 'Great Olmic Statue 29944', 'CoX'),
    ('olmpillar', 34401, 'Olmic pillar 34401', 'CoX'), ('olmcrystal', 29888, 'Olm crystal structure 29888', 'CoX'),
    ('vzthrone', 32737, "Verzik's throne 32737", 'ToB'), ('tobpillar', 32687, 'ToB supporting pillar 32687', 'ToB'),
    ('tobstatue', 32671, 'ToB statue 32671', 'ToB'), ('tobchest', 32990, 'ToB monumental chest 32990', 'ToB'),
    ('wardens', 45582, 'Wardens pillar 45582', 'ToA'), ('necro', 44296, 'Necropolis obelisk 44296', 'ToA'),
    ('shielded', 45485, 'ToA shielded statue 45485', 'ToA'), ('caster', 45486, 'ToA caster statue 45486', 'ToA'),
    ('toastatue', 45205, 'ToA statue 45205', 'ToA'), ('babathrone', 45756, "Ba-Ba's throne 45756", 'ToA'),
    ('grouping', 46068, 'ToA grouping obelisk 46068', 'ToA'), ('amascut', 50333, 'Amascut statue 50333', 'ToA'),
    ('tumeken', 50345, 'Tumeken statue 50345', 'ToA'), ('toapillar6', 44204, 'ToA pillar 6x6 44204', 'ToA'),
    ('dt2pillar', 49238, 'DT2 broken pillar 49238', 'DT2'), ('dt2monument', 48448, 'DT2 monument 48448', 'DT2'),
    ('dt2pillar3', 48898, 'DT2 pillar 48898', 'DT2'), ('dt2altar', 48929, 'DT2 altar 48929', 'DT2'),
    ('fleshy', 49406, 'DT2 fleshy pillar 49406', 'DT2'), ('strangeshrine', 49548, 'DT2 strange shrine 49548', 'DT2'),
    ('dt2statue', 47773, 'DT2 statue 47773', 'DT2'), ('dt2statue3', 48800, 'DT2 statue 48800', 'DT2'),
    ('fortis', 52490, 'Fortis Colosseum pillar 52490', 'Fortis'), ('kourend', 52704, 'Column of Kourend 52704', 'Varlamore'),
    ('maximus', 52716, 'Statue of King Maximus 52716', 'Varlamore'), ('atlazora', 52714, 'Statue of Atlazora 52714', 'Varlamore'),
    ('ralos', 52405, 'Shrine of Ralos 52405', 'Varlamore'), ('ranul', 52412, 'Shrine of Ranul 52412', 'Varlamore'),
    ('twilight', 54427, 'Shrine of Twilight 54427', 'Varlamore'), ('monolith', 51379, 'Varlamore monolith 51379', 'Varlamore'),
    ('sunstatue', 56680, 'Sun Statue 56680', 'Varlamore'), ('moonstatue', 56691, 'Moon Statue 56691', 'Varlamore'),
    ('obelisk55', 55299, 'Varlamore obelisk 55299', 'Varlamore'), ('ancientgate', 54384, 'Ancient gate 54384', 'Varlamore'),
    ('camtorum', 56976, 'Cam Torum brazier 56976', 'Varlamore'), ('yamathrone', 56265, "Yama's throne 56265", 'Yama'),
    ('yamaportal', 56249, "Yama's glowing portal 56249", 'Yama'), ('overgrown', 57574, 'Overgrown pillar 57574', 'Varlamore 25'),
    ('monument58', 58446, 'Monument 58446', 'Varlamore 25'), ('pillar61', 61117, 'Pillar 61117', 'Sailing 25'),
]
ORGANIC = [
    ('oak', 51772, 'Varlamore oak 51772', 'tree'), ('cypress', 52449, 'Varlamore cypress 52449', 'tree'),
    ('cypress2', 52448, 'Cypress tree 52448', 'tree'), ('pine', 55122, 'Auburnvale pine 55122', 'tree'),
    ('pine2', 57161, 'Pine 57161', 'tree'), ('palm', 57815, 'Tropical palm 57815', 'tree'), ('palm2', 58415, 'Palm 58415', 'tree'),
    ('tropical', 57511, 'Tropical tree 57511', 'tree'), ('acacia', 51769, 'Acacia 51769', 'tree'),
    ('stonepine', 51771, 'Stonepine 51771', 'tree'), ('jatoba', 58555, 'Jatoba 58555', 'tree'), ('camphor', 58557, 'Camphor 58557', 'tree'),
    ('ironwood', 58559, 'Ironwood 58559', 'tree'), ('rosewood', 58561, 'Rosewood 58561', 'tree'), ('cacao', 56956, 'Cacao tree 56956', 'tree'),
    ('redwood', 47372, 'Redwood 47372', 'tree'), ('prif', 36672, 'Prifddinas tree 36672', 'tree'),
    ('strangled', 48349, 'Stranglewood strangled tree 48349', 'tree'), ('swpine', 48367, 'Stranglewood pine 48367', 'tree'),
    ('longbranch', 61949, 'Long branched tree 61949', 'tree'), ('darkwood', 61045, 'Darkwood trees 61045', 'tree'),
    ('yew57', 57790, 'Yew 57790', 'tree'), ('crabapple', 59317, 'Crab apple tree 59317', 'tree'), ('orange', 50887, 'Orange tree 50887', 'tree'),
    ('roots', 57221, 'Custodia large roots 57221', 'trunk'), ('treeroot', 56776, 'Tree root 56776', 'trunk'),
    ('infroot', 56781, 'Infected root 56781', 'trunk'), ('warped', 49903, 'Warped tree roots 49903', 'trunk'),
    ('fallen', 53139, 'Fallen tree 53139', 'trunk'), ('stump', 57113, 'Beautiful tree stump 57113', 'trunk'),
    ('bigrock', 48569, 'Stranglewood big rock 48569', 'rock'), ('outcrop44', 44109, 'Desert rock outcrop 44109', 'rock'),
    ('beautrock', 57114, 'Beautiful rock 57114', 'rock'), ('outcrop59', 59125, 'Outcrop 59125', 'rock'),
    ('treach', 59284, 'Treacherous rock 59284', 'rock'), ('rock57', 57257, 'Rock 57257', 'rock'), ('rocks54', 54501, 'Rocks 54501', 'rock'),
    ('debris', 41445, 'Rock debris 41445', 'rock'), ('rockwall', 43103, 'Rock wall 43103', 'cliff'),
    ('gemrock', 57607, 'Gemstone rock 57607', 'rock'),
    ('essence', 46701, 'Ancient essence crystals 46701', 'crystal'), ('prifsupport', 36370, 'Prifddinas crystal support 36370', 'crystal'),
    ('prifcluster', 36217, 'Prifddinas crystal outcrop 36217', 'crystal'), ('ithell', 58935, 'Crystal of Ithell 58935', 'crystal'),
    ('telecrystal', 45137, 'ToA teleport crystal 45137', 'crystal'), ('spire', 36493, 'Crystal spire 36493', 'crystal'),
    ('waterfall', 44602, 'Waterfall 44602', 'water'), ('waterfall51', 51484, 'Waterfall 51484', 'water'),
    ('waterfall45', 45398, 'Waterfall 7x5 45398', 'water'), ('icypool', 54279, 'Icy pool 54279', 'water'),
    ('scrying', 55907, 'Scrying pool 55907', 'water'), ('rift', 56397, 'Infernal rift 56397 (magenta portal; NOT lava)', 'water'),
    ('coral', 58677, 'Elkhorn coral 58677', 'coral'),
]
TEXDEFS = json.loads((B / 'research-w1a-surface-palette/data/texture-defs.json').read_text())


def _kv(p):
    out = {}
    for line in pathlib.Path(p).read_text().splitlines():
        if '=' in line and not line.startswith('#'):
            k, _, v = line.partition('='); out[k.strip()] = v.strip()
    return out


def subject(key):
    for k, oid, label, fam in ARCH + ORGANIC:
        if k == key:
            d = objlib.obj(oid)
            m, shape, n = ES.merged(d)
            raw = [OC.model(mm) for mm in objlib.models_for(d, shape)]
            return dict(key=key, label=label, family=fam, oid=oid, m=m, raw=raw, size=list(d['size']), ambient=d['ambient'],
                        contrast=d['contrast'], anim=d['anim'], effect=f'loc:{oid}', ours=False, scale=list(d['scale']))
    o = OURS[key]; kv = _kv(o['loc'])
    m = OC.decode_model(pathlib.Path(o['bin']).read_bytes())
    n = len(m['faces'])
    for k_, dflt in (('alpha', 0), ('render_types', 0), ('face_textures', -1), ('priorities', 0), ('face_skins', 0)):
        if not m.get(k_): m[k_] = [dflt] * n
    return dict(key=key, label=o['label'], family='ours', oid=None, m=m, raw=[m], size=[int(x) for x in kv.get('size', '1,1').split(',')],
                ambient=int(kv.get('ambient', 0)), contrast=int(kv.get('contrast', 0)), anim=kv.get('anim'),
                effect='locf:' + pathlib.Path(o['loc']).as_posix(), ours=True, scale=[128, 128, 128])


# ------------------------------------------------------------------------------------------ silhouettes
def silhouettes(s, g, n=8, W_=240):
    """side views (pitch 0) at n yaws, one scale; returns masks and per-yaw measures."""
    ext = np.array(L.extent(s)); frame = None; out = []
    for i in range(n):
        yaw = i * 360 / n
        r = L.raster(s, yaw, 0, W_, W_, frame=frame)
        if frame is None: frame = r['frame']
        out.append(r['cover'])
    return out


def sil_measures(masks):
    import cv2
    res = dict(widths=[], holes=[], area=[])
    ys_all = np.nonzero(np.any(np.array(masks), axis=(0, 2)))[0]
    y0, y1 = ys_all.min(), ys_all.max(); H = y1 - y0 + 1
    up = slice(y0, y0 + int(0.7 * H) + 1)          # image rows: top is y0 -> upper 70%
    for m in masks:
        cols = m[up].any(0); w = int(cols.sum())
        res['widths'].append(w)
        mu = np.ascontiguousarray(m.astype(np.uint8))
        cnts, hier = cv2.findContours(mu, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        hole = sum(cv2.contourArea(c) for i, c in enumerate(cnts) if hier[0][i][3] >= 0)
        res['holes'].append(round(hole / max(m.sum(), 1), 4)); res['area'].append(int(m.sum()))
    w = np.array(res['widths'], float)
    front = masks[0]
    # crown: top profile in the top 30% of height, count peaks (spires) that rise >= 4% of height above both
    # neighbouring valleys
    tops = np.array([np.nonzero(front[:, x])[0].min() if front[:, x].any() else 10 ** 6 for x in range(front.shape[1])], float)
    valid = tops < 10 ** 6; tp = tops[valid]
    peaks = 0
    if len(tp) > 5:
        from scipy.signal import find_peaks
        hgt = np.r_[0, (y1 - tp), 0]          # height of the top edge per column, padded with the floor
        pk, pr = find_peaks(hgt, prominence=0.04 * H)
        peaks = int(sum(1 for p in pk if hgt[p] >= 0.6 * H))   # spires/crown points in the upper 40%
    rowsw = front.sum(1)
    def wat(fr):  # width at fraction of height from the top
        return float(rowsw[int(y0 + fr * H)])
    taper = round(wat(0.08) / max(wat(0.5), 1), 3)
    ss = W.shape_stats(front) or {}
    return dict(min_over_max_width=round(float(w.min() / max(w.max(), 1)), 3),
                side_over_front=round(float(w[2] / max(w[0], 1)), 3),
                width_cv=round(float(w.std() / max(w.mean(), 1)), 3),
                openings_max=round(max(res['holes']), 4), openings_mean=round(float(np.mean(res['holes'])), 4),
                openings_side=round(max(res['holes'][2], res['holes'][6]), 4),
                crown_peaks=int(peaks), top_taper=taper, front_solidity=ss.get('solidity'), front_spikes=ss.get('spikes'),
                front_roughness=ss.get('roughness'), aspect=ss.get('aspect'))


# ------------------------------------------------------------------------------------------ paint & relief
def paint_extra(g):
    V, F = g['V'], g['F']; keep = g['keep']
    n, c, a = G.face_frame(V, F)
    col = np.asarray(g['colors']); tex = np.asarray(g['tex'])
    bare = keep & (tex < 0)
    h, s, l = L.hsl(col)
    A = a[bare].sum() or 1
    cnt = collections.defaultdict(float)
    for cc, aa in zip(col[bare], a[bare]): cnt[int(cc)] += aa
    big = sorted(((W.hsl16(cc), v / A) for cc, v in cnt.items() if v / A >= 0.01), key=lambda t: -t[1])
    w = a * bare
    def share(m): return round(float(w[m].sum() / A), 3)
    return dict(colours_1pct=len(big), top_colours=[(list(hh), round(v, 3)) for hh, v in big[:16]],
                s0_share=share(bare & (s == 0)), gold_share=share(bare & (h >= 6) & (h <= 11) & (s >= 4) & (l >= 45)),
                moss_share=share(bare & (h >= 13) & (h <= 24) & (s >= 2)), glow_share=share(bare & (l >= 100)),
                dark_share=share(bare & (l < 20)),
                L_p05=float(np.percentile(np.repeat(l[bare], 1), 5)) if bare.any() else None,
                L_p95=float(np.percentile(l[bare], 95)) if bare.any() else None,
                hue_families=len({(int(hh) // 4, int(ss) >= 3) for (hh, ss, ll), v in big if v >= 0.03}))


def organic_extra(s, g):
    V, F = g['V'], g['F']; keep = g['keep']
    n, c, a = G.face_frame(V, F)
    tex = np.asarray(g['tex']); al = np.asarray(g['alpha'])
    A = a[keep].sum() or 1
    out = {}
    # textures
    texs = collections.defaultdict(float)
    for t, aa in zip(tex[keep], a[keep]):
        if t >= 0: texs[int(t)] += aa
    out['textured_share'] = round(sum(texs.values()) / A, 3)
    out['textures'] = {str(t): dict(share=round(v / A, 3), transparent_px=round(TEXDEFS.get(str(t), {}).get('transparent_px', -1), 3),
                                    animated=bool(TEXDEFS.get(str(t), {}).get('speed', 0)),
                                    avg_hsl=list(W.hsl16(TEXDEFS.get(str(t), {}).get('avg_hsl', 0))))
                       for t, v in sorted(texs.items(), key=lambda kv: -kv[1])}
    # UV span: texture triangles (P, M, N vertex indices) of the raw models -> |PM|, |PN| in model units
    spans = collections.defaultdict(list); light = collections.defaultdict(list)
    for m in s['raw']:
        Vr = np.asarray(m['vertices'], float)
        tc = m.get('texture_coords') or []; tt = m.get('texture_triangles') or []; ft = m.get('face_textures') or []
        colr = m.get('colors') or []
        for f, t in enumerate(ft):
            if t is None or t < 0: continue
            k = tc[f] if f < len(tc) else -1
            if k is not None and 0 <= k < len(tt):
                p, mm, nn = tt[k]
            else:
                p, mm, nn = m['faces'][f]
            spans[int(t)].append((np.linalg.norm(Vr[mm] - Vr[p]) + np.linalg.norm(Vr[nn] - Vr[p])) / 2)
            if f < len(colr): light[int(t)].append(int(colr[f]) & 127)
    out['uv_span'] = {str(t): round(float(np.median(v)), 1) for t, v in spans.items()}
    out['textured_face_L'] = {str(t): [int(np.percentile(v, 10)), int(np.percentile(v, 90))] for t, v in light.items() if v}
    out['alpha_share'] = round(float(a[keep & (al > 0)].sum() / A), 3)
    out['alpha_values'] = sorted({int(x) for x in al[keep] if x > 0})[:10]
    # loose pieces: components over shared (welded) positions
    used = np.unique(F[keep]); key_ = np.round(V / 0.5).astype(np.int64)
    _, inv = np.unique(key_, axis=0, return_inverse=True); inv = inv.ravel()
    FF = inv[F[keep]]
    parent = np.arange(inv.max() + 1)
    def find(x):
        while parent[x] != x: parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for t in FF:
        r0 = find(t[0])
        for v in t[1:]:
            r1 = find(v)
            if r1 != r0: parent[max(r0, r1)] = min(r0, r1); r0 = min(r0, r1)
    comp = np.array([find(t[0]) for t in FF])
    ca = collections.defaultdict(float); cy = collections.defaultdict(list)
    for cc, aa, yy in zip(comp, a[keep], c[keep][:, 1]): ca[cc] += aa; cy[cc].append(yy)
    ytop = V[used][:, 1].max(); ybot = max(V[used][:, 1].min(), 0)
    sig = [k for k, v in ca.items() if v / A >= 0.002]
    out['pieces'] = len(sig)
    out['canopy_clusters'] = sum(1 for k in sig if np.mean(cy[k]) > ybot + 0.45 * (ytop - ybot))
    # base sinking / trunk
    out['sunk'] = round(float(max(0, -V[used][:, 1].min())), 1)
    H = ytop - ybot
    Vu = V[used]
    def slab(f0, f1):
        m = (Vu[:, 1] >= ybot + f0 * H) & (Vu[:, 1] < ybot + f1 * H); return Vu[m]
    sl = [slab(i / 10, (i + 1) / 10) for i in range(4)]
    if all(len(x) >= 3 for x in sl):
        cen = np.array([x[:, [0, 2]].mean(0) for x in sl])
        wid = np.array([np.ptp(x[:, 0]) + np.ptp(x[:, 2]) for x in sl]) / 2
        ang = []
        for x in sl:
            q = x[:, [0, 2]] - x[:, [0, 2]].mean(0)
            if len(q) >= 3:
                ev = np.linalg.eigh(q.T @ q)[1][:, -1]; ang.append(math.degrees(math.atan2(ev[1], ev[0])) % 180)
        tw = [min(abs(ang[i + 1] - ang[i]), 180 - abs(ang[i + 1] - ang[i])) for i in range(len(ang) - 1)]
        out['trunk_lean'] = round(float(np.linalg.norm(cen[-1] - cen[0]) / max(0.4 * H, 1)), 3)
        out['trunk_flare'] = round(float(wid[0] / max(wid[2:].mean(), 1)), 2)
        out['trunk_twist_deg'] = round(float(np.sum(tw)), 1)
    # strata: up-facing faces (n_y > 0.8) by height level (8-unit bins with >= 1% of area)
    upm = keep & (n[:, 1] > 0.8)
    out['up_share'] = round(float(a[upm].sum() / A), 3)
    if upm.any():
        lv = collections.Counter()
        for yy, aa in zip(c[upm][:, 1], a[upm]): lv[int(yy // 12)] += aa
        out['strata_levels'] = sum(1 for v in lv.values() if v / A >= 0.01)
    return out


def measure(key):
    s = subject(key); g = L.geo(s); s['_geo'] = g
    env = RM.env_numbers(s, g)
    try:
        vw = RM.views(s, g)
    except ValueError:          # fully textured: no painted face is seen
        vw = dict(textured_seen=1.0, note='no painted faces seen')
    masks = silhouettes(s, g)
    r = dict(key=key, label=s['label'], family=s['family'], oid=s['oid'], size=s['size'], ambient=s['ambient'],
             contrast=s['contrast'], animated=bool(s['anim']), extent=L.extent(s), env=env, views=vw,
             sil=sil_measures(masks), paint=paint_extra(g))
    r['organic'] = organic_extra(s, g)
    return r


def run_measure(which):
    keys = ([k for k in OURS] if which == 'arch' else []) + [k for k, *_ in (ARCH if which == 'arch' else ORGANIC)]
    out = {}
    for k in keys:
        try:
            out[k] = measure(k); e = out[k]
            print(k, e['sil']['min_over_max_width'], e['sil']['openings_max'], e['sil']['crown_peaks'], e['paint']['colours_1pct'],
                  e['organic']['textured_share'], flush=True)
        except Exception as ex:
            import traceback; traceback.print_exc(); out[k] = dict(error=repr(ex))
    W.jdump(W.DATA / ('p3-arch.json' if which == 'arch' else 'p4-organic.json'), out)


def capture(which, yaws=(22, 112)):
    from PIL import Image
    d = W.WORK / 'cap'; d.mkdir(exist_ok=True)
    keys = ([k for k in OURS] if which == 'arch' else []) + [k for k, *_ in (ARCH if which == 'arch' else ORGANIC)]
    for k in keys:
        s = None
        for yaw in yaws:
            p = d / f'{k}-{yaw}.png'
            if p.exists(): continue
            s = s or subject(k)
            try:
                im, focal = L.client_lit(s, yaw_deg=yaw, cell=(300, 340))
                Image.fromarray(im).save(p)
            except Exception as ex:
                print('capture failed', k, yaw, ex, flush=True)
        print('captured', k, flush=True)


def unlit(key, yaw=22, pitch=31, W_=300, H_=340):
    """unlit albedo + wire through r6lib.raster (cached in work/unlit)."""
    from PIL import Image
    d = W.WORK / 'unlit'; d.mkdir(exist_ok=True)
    pa, pw = d / f'{key}-{yaw}-alb.png', d / f'{key}-{yaw}-wire.png'
    if not pa.exists():
        s = subject(key)
        r = L.raster(s, yaw, pitch, W_, H_, ss=1)
        Image.fromarray(L.albedo(r)).save(pa); Image.fromarray(L.wire(r)).save(pw)
    return pa, pw


if __name__ == '__main__':
    a = sys.argv[1:]
    {'measure': run_measure, 'capture': capture}[a[0]](a[1])
