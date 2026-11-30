"""boards.py 1 2 3 4 : the four W2-A boards from the cached client frames and data/*.json.
Every picture cell is the client's own frame (arena_view / research-effects2 harness) except the cells marked UNLIT,
which come from r6lib's orthographic raster. Charts are matplotlib. Private: cache-derived. Rules: UNTESTED.
"""
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
from PIL import Image, ImageDraw
import w2alib as W

BG = (16, 15, 14); OURS_C = (255, 170, 60); REAL_C = (150, 210, 255); TXT = (226, 220, 205); DIM = (165, 160, 150)
BW = 2560


def load(n): return json.loads((W.DATA / n).read_text())


def fr(sub, key, c):
    p = W.WORK / sub / key / f'f-{c:04}.png'
    with Image.open(p) as im: return im.convert('RGB')


def crop_box(cx, cy, w, h, W_=1024, H_=668):
    x0 = int(min(max(cx - w / 2, 0), W_ - w)); y0 = int(min(max(cy - h / 2, 0), H_ - h))
    return (x0, y0, x0 + w, y0 + h)


def union_box(per, keys=None):
    bs = [v['box'] for c, v in per.items() if 'box' in v and v['area'] >= 200]
    if not bs: return None
    return min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs)


def header(title, sub, w=BW):
    im = Image.new('RGB', (w, 70), BG); d = ImageDraw.Draw(im)
    d.text((14, 8), title, font=W.font(26, True), fill=(245, 236, 216))
    d.text((14, 44), sub, font=W.font(15), fill=DIM)
    return im


def section(text, w=BW, note=None):
    im = Image.new('RGB', (w, 44 if not note else 66), (30, 27, 24)); d = ImageDraw.Draw(im)
    d.text((14, 10), text, font=W.font(20, True), fill=(255, 205, 130))
    if note: d.text((14, 40), note, font=W.font(14), fill=DIM)
    return im


def cell(img, lines, ours=False, w=None):
    img = W.to_im(img)
    w = w or img.width
    tb = W.text_block(w, lines, size=12, lh=15, bg=(22, 20, 18))
    out = W.stack([img, tb])
    if ours:
        d = ImageDraw.Draw(out); d.rectangle((0, 0, out.width - 1, out.height - 1), outline=OURS_C, width=3)
    return out


def grid(cells, cols, pad=6):
    rows = [W.stack(cells[i:i + cols], horizontal=True, pad=pad) for i in range(0, len(cells), cols)]
    return W.stack(rows, pad=pad)


def fig_png(fig):
    import io
    b = io.BytesIO(); fig.savefig(b, format='png', dpi=100, facecolor=fig.get_facecolor()); b.seek(0)
    return Image.open(b).convert('RGB')


def mpl():
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'axes.facecolor': '#1a1816', 'figure.facecolor': '#100f0e', 'axes.edgecolor': '#6b655c',
                         'axes.labelcolor': '#e2dccd', 'xtick.color': '#b9b2a4', 'ytick.color': '#b9b2a4', 'text.color': '#e2dccd',
                         'font.size': 11, 'axes.grid': True, 'grid.color': '#2e2a26', 'grid.linewidth': 0.6})
    return plt


# ============================================================================================ board 1
STRIP = ['nova_v2', 'cleave_v2', 'sunfire', 'yama', 'wardens', 'voidflare', 'solexplode', 'skullimpact', 'doomslam', 'akkhaburn']


def board1():
    d = load('p1-vfx.json'); ph = d['_player_height_px']
    keys = [k for k in d if not k.startswith('_')]
    parts = [header('W2-A board 01 - Spectacular yet restrained: 54 real raid / endgame effects vs our Eclipse Cleave v2 and Solar Nova v2, + 4-floor telegraph test',
                    f'Client arena_view, revision 239. Every effect on the same Fortis tile, R4 camera (pitch 128, distance 1400), stock player 3 W and Kaelith v2 N as yardsticks (player = {ph} px). '
                    'Effect = |frame - bare twin| > 36. Orange frame = OURS. All rules UNTESTED. Private.')]
    # ---- A: peak gallery at one common scale
    parts.append(section('A. Every effect at its PEAK (max added light), one common scale (each crop 400 x 300 native px, centred on the effect)',
                         note='Lines: height x player | white-hot share of effect px (L>215) | silhouette solidity at max height (1 = one smooth convex slab) | fragments | spikes'))
    cells = []
    order = sorted(keys, key=lambda k: (d[k]['owner'] != 'ours', d[k]['family'], k))
    for k in order:
        e = d[k]; sm = e['summary']
        if not sm.get('visible'): continue
        per = {int(c): v for c, v in e['per_cycle'].items()}
        b = per[sm['peak']]['box']; cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        im = fr('frames', k, sm['peak']).crop(crop_box(cx, cy, 400, 300)).resize((250, 188), Image.LANCZOS)
        mh = e['ext']['maxheight_shape']
        cells.append(cell(W.label(im, e['title'][:40], 11), [
            f"H {sm['max_height']:.1f}x  W {sm['max_width']:.1f}x  hot {e['ext']['peak_shape']['hot_share']:.0%}",
            f"solid {mh.get('solidity', 0):.2f}  frag {mh.get('fragments', 0)}  spikes {mh.get('spikes', 0)}"], ours=e['owner'] == 'ours'))
    parts.append(grid(cells, 10))
    # ---- B: life strips
    parts.append(section('B. Life strips: ours (top two) vs the real effects closest in job (first visible / charge / PEAK / peak+ / fade / residue)'))
    for k in STRIP:
        e = d[k]; sm = e['summary']; per = {int(c): v for c, v in e['per_cycle'].items()}; cs = sorted(per)
        ub = union_box(per); cx, cy = (ub[0] + ub[2]) / 2, (ub[1] + ub[3]) / 2
        w = max(ub[2] - ub[0], (ub[3] - ub[1]) * 1.4, 280) * 1.12; w = min(w, 1000); h = w / 1.4
        pk, first, last = sm['peak'], sm['first'], sm['last']
        rc = e['ext']['residue']['cycle']
        pick = [first, first + (pk - first) // 2, pk, min(pk + 3 * e['step'], last), (pk + last) // 2, rc]
        pick = [min(cs, key=lambda c: abs(c - p)) for p in pick]
        labs = ['first', 'charge', 'PEAK', 'peak+', 'fade', 'residue']
        ims = [W.label(fr('frames', k, c).crop(crop_box(cx, cy, int(w), int(h))).resize((300, 214), Image.LANCZOS), f'{labs[i]} c{c - 100}', 11)
               for i, c in enumerate(pick)]
        ps = e['ext']['peak_shape']; lh = e['ext']['life_heat']; res = e['ext']['residue']
        rad = res.get('radial') or {}
        txt = [(e['title'], OURS_C if e['owner'] == 'ours' else REAL_C),
               f"lead {sm['lead']} c, flash x{sm['flash']}, H {sm['max_height']:.2f}x  W {sm['max_width']:.2f}x player",
               f"PEAK: hot {ps['hot_share']:.0%}, core width {ps['core_width_ratio']:.2f} of effect width",
               f"heat at peak: wh {ps['heat']['white-hot']:.0%} gold {ps['heat']['gold']:.0%} orange {ps['heat']['orange']:.0%} crim {ps['heat']['crimson']:.0%} ember {ps['heat']['ember']:.0%}",
               f"life: wh {lh['white-hot']:.0%} gold {lh['gold']:.0%} or {lh['orange']:.0%} cr {lh['crimson']:.0%} emb {lh['ember']:.0%} cool {lh['cool']:.0%}",
               f"max-height shape: solidity {e['ext']['maxheight_shape'].get('solidity', 0):.2f}, fragments {e['ext']['maxheight_shape'].get('fragments', 0)}, spikes {e['ext']['maxheight_shape'].get('spikes', 0)}",
               f"residue c{res['cycle'] - 100}: {res['area']} px, dL {res['dL'] or 0:+.0f}, radial cv {rad.get('cv', 0):.2f} jag {rad.get('jag', 0):.2f}"]
        row = W.stack(ims + [W.text_block(640, txt, size=13, lh=19)], horizontal=True, pad=4)
        parts.append(row)
    # ---- C: charts
    parts.append(section('C. Measured grammar across all 58 effects (ours labelled)'))
    parts.append(charts1(d, keys))
    # ---- D: residues
    parts.append(section('D. Residue / floor scorch at 85% of the way from peak to last frame (ragged vs geometric)',
                         note='radial cv = std/mean of the outline radius around the centre (0 = clean circle); jag = mean neighbour step; spikes = convexity defects > 4 px'))
    rk = [k for k in order if d[k]['summary'].get('visible') and d[k]['ext']['residue']['area'] >= 250
          and (d[k]['ext']['residue'].get('height') or 9) <= 0.9]
    cells = []
    for k in rk[:30]:
        e = d[k]; res = e['ext']['residue']; per = {int(c): v for c, v in e['per_cycle'].items()}
        b = per[res['cycle']]['box']; cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        im = fr('frames', k, res['cycle']).crop(crop_box(cx, cy, 300, 200)).resize((240, 160), Image.LANCZOS)
        rad = res.get('radial') or {}; sh = res.get('shape') or {}
        cells.append(cell(W.label(im, e['title'][:36], 11), [f"cv {rad.get('cv', 0):.2f} jag {rad.get('jag', 0):.2f} spikes {sh.get('spikes', 0)}",
                                                            f"dL {res['dL'] or 0:+.0f}  solid {sh.get('solidity', 0):.2f}  {res['area']} px"], ours=e['owner'] == 'ours'))
    parts.append(grid(cells, 10))
    # ---- E: multi-floor telegraphs
    parts.append(floors_section())
    img = W.stack(parts, pad=6)
    img.save(W.RENDER / 'board-01-restrained-raid-vfx.png'); print('board 1', img.size)


def charts1(d, keys):
    import pilchart as PC
    vis = [k for k in keys if d[k]['summary'].get('visible')]
    srt = sorted(vis, key=lambda k: -d[k]['ext']['peak_shape']['heat']['white-hot'])
    rows = [(d[k]['title'], d[k]['ext']['peak_shape']['heat'], d[k]['owner'] == 'ours') for k in srt]
    bars = PC.hbars(rows, W.HEAT, W.HEAT_RGB, w=1060, row_h=13, title='Heat ladder at PEAK, every effect (sorted by white-hot share)')
    pts = [dict(x=d[k]['summary']['max_height'], y=d[k]['ext']['peak_shape']['hot_share'], label=k, ours=d[k]['owner'] == 'ours') for k in vis]
    s1 = PC.scatter(pts, w=740, h=bars.height, xlabel='max height (x player)', ylabel='share of effect px with L > 215 at peak',
                    title='Size vs white-hot core', xlim=(0, 6), ylim=(0, 1), label_rule=lambda p: p['y'] > 0.15,
                    legend=[('OURS', PC.OURS, 'D'), ('real', (143, 200, 240), 'o')])
    pts = [dict(x=d[k]['ext']['maxheight_shape'].get('solidity', 0), y=min(d[k]['ext']['maxheight_shape'].get('fragments', 0), 20), label=k,
                ours=d[k]['owner'] == 'ours') for k in vis]
    s2 = PC.scatter(pts, w=740, h=bars.height, xlabel='solidity at the max-height frame (area / convex hull; 1 = one smooth slab)',
                    ylabel='separate fragments (>= 12 px), clipped at 20', title='Silhouette breakup', xlim=(0, 1), ylim=(0, 20),
                    label_rule=lambda p: p['y'] >= 9, legend=[('OURS', PC.OURS, 'D'), ('real', (143, 200, 240), 'o')])
    return W.stack([bars, s1, s2], horizontal=True, pad=8)


def floors_section():
    fl = load('p2-floors.json')
    import p2_floors_archetypes as P2
    head = section('E. Multi-floor telegraph legibility: the same warning frame on Fortis sand / ToB Verzik stone / ToA Ba-Ba red terracotta / Inferno orange',
                   note='edge = |L(effect border band) - L(floor just outside)|; dL / dHue = mean change vs bare floor; rim = border-band dL sign (dark rim < -15, bright rim > +15); C1 = |dL| >= 25 or dHue >= 60')
    rows = []
    for key, title, fn, cs in P2.TELE:
        cells = [W.text_block(250, [(title, OURS_C if key.startswith('nova') else REAL_C)], size=13, lh=18)]
        for f in P2.FLOORS:
            m = fl.get(key, {}).get(f, {})
            if not m.get('show_cycle'):
                c = list(cs)[len(list(cs)) // 2]
                img = fr('p2', f'{key}-{f}', c).crop(crop_box(510, 345, 250, 178)).resize((300, 214), Image.LANCZOS)
                cells.append(cell(img, [('NOT DETECTED: < 150 px differ from the bare floor', (255, 120, 110)), ('C1 FAIL', (255, 120, 110))],
                                  ours=key.startswith('nova'))); continue
            c = int(m['show_cycle'])
            im = fr('p2', f'{key}-{f}', c)
            F = W.FLOORS[f]
            # effect sits on the camera target: crop the middle-lower part of the frame
            box = crop_box(510, 345, 250, 178)
            img = im.crop(box).resize((300, 214), Image.LANCZOS)
            ok = m['pass_C1']
            cells.append(cell(img, [f"edge {m['edge_contrast']:.0f}  dL {m['dL']:+.0f}  dHue {m['dHue']:.0f}",
                                    (f"rim {m['framing']}  C1 {'pass' if ok else 'FAIL'}", (140, 230, 140) if ok else (255, 120, 110))],
                              ours=key.startswith('nova')))
        rows.append(W.stack(cells, horizontal=True, pad=6))
    hdr = W.stack([W.text_block(250, ['effect'], size=13)] + [W.text_block(300, [W.FLOORS[f]['label']], size=13) for f in P2.FLOORS], horizontal=True, pad=6)
    return W.stack([head, hdr] + rows, pad=6)


# ============================================================================================ board 2
def board2():
    import p2_floors_archetypes as P2
    a = load('p2-archetypes.json')
    parts = [header('W2-A board 02 - Advanced VFX archetypes: sweeping / segmented beams, arcing mortars, on-player status auras',
                    'Client arena_view, revision 239, Fortis sand. Beams: R4 camera, each row cropped to its own drawn extent. Mortars: OUR 5-tile arc staging (height 90 -> 0, slope 40, 60 c); the real server slopes are not in the cache. '
                    'Auras: close camera on the player. All rules UNTESTED. Private.')]
    # beams
    parts.append(section('A. Beams: first / charge / PEAK / fade / last. Lines: H x player, max px, hot share, flash, horizontal travel of the box centre, model faces / opaque / priorities / cycles'))
    pb = a['beams']['_player_px']
    for k, t, lines, last in P2.BEAMS:
        e = a['beams'][k]; sm = e['summary']
        if not sm.get('visible'): continue
        per = {int(c): v for c, v in e['per_cycle'].items()}; cs = sorted(per)
        pk, first, lst = sm['peak'], sm['first'], sm['last']
        pick = [first, (first + pk) // 2, pk, (pk + lst) // 2, lst]
        pick = [min(cs, key=lambda c: abs(c - p)) for p in pick]
        ub = union_box(per); cx, cy = (ub[0] + ub[2]) / 2, (ub[1] + ub[3]) / 2
        bw = int(min(max(ub[2] - ub[0], (ub[3] - ub[1]) * 1.53, 230) * 1.15, 1020)); bh = int(min(bw / 1.53, 666))
        ims = [W.label(fr('p2', f'beam-{k}', c).crop(crop_box(cx, cy, bw, bh)).resize((340, 222), Image.LANCZOS), f'c{c - 100}', 11) for c in pick]
        ms = e['models']
        txt = [(t, REAL_C), f"H {sm['max_height']:.1f}x  W {sm['max_width']:.1f}x player  max {sm['max_area']} px  lead {sm['lead']} c  flash x{sm['flash']}",
               f"hot at peak {sm['hot_at_peak'] or 0:.0%}, sat body {sm['satrim_at_peak'] or 0:.0%}, sweep {e['ext'].get('sweep_px', 0)} px"]
        for m in ms[:3]:
            txt.append(f"{m['id']}: {m['faces']} f, opaque {m['opaque_share']:.0%}, alpha {m['alpha_values'][:4]}, prio {m['priorities']}, {m.get('cycles')} c loop {m.get('loop')}")
        parts.append(W.stack(ims + [W.text_block(780, txt, size=13, lh=19)], horizontal=True, pad=4))
    # mortars
    parts.append(section('B. Mortars: in-flight trail composite (every 2nd cycle laid over one frame) + landing PEAK',
                         note='trail = per-pixel maximum of |frame - bare| over the flight, painted with the effect colour; lines: in-flight mean / max px, hot, model faces / opaque / alpha / cycles'))
    mc = list(range(98, 231, 2)); bare = {c: np.asarray(fr('p2', 'a-bare-mortar', c)) for c in mc}
    cells = []
    for k, t, pid, land in P2.MORTARS:
        e = a['mortars'][k]
        base = bare[100].astype(float).copy(); best = np.zeros(base.shape[:2])
        endc = 148 if pid >= 4200 else 160
        for c in [c for c in mc if c < endc]:
            f = np.asarray(fr('p2', f'mortar-{k}', c)).astype(float); dd = np.abs(f - bare[c]).sum(2)
            sel = (dd > 36) & (dd > best); base[sel] = f[sel]; best[sel] = dd[sel]
        trail = Image.fromarray(base.astype(np.uint8)).crop(crop_box(470, 330, 560, 380)).resize((330, 224), Image.LANCZOS)
        per = {int(c): v for c, v in e['per_cycle'].items()}
        lc = [c for c in per if c >= endc and per[c]['area'] >= 200]
        if lc:
            pkc = max(lc, key=lambda c: per[c]['energy']); bx = per[pkc]['box']
            li = fr('p2', f'mortar-{k}', pkc).crop(crop_box((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2, 380, 260)).resize((330, 224), Image.LANCZOS)
            li = W.label(li, f'landing peak c{pkc - 100}', 11)
        else:
            li = Image.new('RGB', (330, 224), BG)
        inf = e['inflight']; m0 = e['models'][0]
        lines_ = [f"in flight: {inf['mean_area']:.0f} px mean, {inf['max_area']} max, hot {inf['hot']:.0%}",
                  f"proj {m0['id']}: {m0['faces']} f, opaque {m0['opaque_share']:.0%}, {m0.get('cycles')} c loop {m0.get('loop')}"]
        if len(e['models']) > 1:
            m1 = e['models'][1]; ls = e['landing'] or {}
            lines_.append(f"land {m1['id']}: {m1['faces']} f, opaque {m1['opaque_share']:.0%}; H {ls.get('max_height', 0):.1f}x hot {ls.get('max_hot', 0):.0%}")
        cells.append(cell(W.stack([W.label(trail, t[:44], 11), li], horizontal=True, pad=2), lines_, ours=k.startswith('cleave')))
    parts.append(grid(cells, 4))
    # auras
    parts.append(section('C. On-player status auras / shields at PEAK (close camera). Lines: occlusion = share of the player\'s own pixels the aura changes (median over its life)',
                         note='plus H / W x player, hot share, model faces, opaque share, alpha values, priorities, sequence cycles / loop'))
    cells = []
    for k, t, sid in P2.AURAS:
        e = a['auras'][k]; sm = e['summary']
        if not sm.get('visible'):
            continue
        im = fr('p2', f'aura-{k}', sm['peak']).crop((120, 60, 520, 560)).resize((240, 300), Image.LANCZOS)
        m = e['model']
        cells.append(cell(W.label(im, t[:34], 11), [f"occl {e['occlusion_median']:.0%} (max {e['occlusion_max']:.0%})  life {e['visible_cycles']} c",
                                                   f"H {sm['max_height']:.1f}x W {sm['max_width']:.1f}x hot {sm['max_hot']:.0%}",
                                                   f"{m['faces']} f opq {m['opaque_share']:.0%} a{m['alpha_values'][:3]}",
                                                   f"prio {m['priorities'][:4]} {m.get('cycles')} c loop {m.get('loop')}"]))
    parts.append(grid(cells, 10))
    img = W.stack(parts, pad=6)
    img.save(W.RENDER / 'board-02-beams-mortars-auras.png'); print('board 2', img.size)


# ============================================================================================ boards 3 / 4
def scen_cells(data, keys, defs, lines_fn, yaws=(22, 112), unlit=True):
    import scen
    cells = []
    for k in keys:
        r = data.get(k)
        if not r or 'error' in r: continue
        ims = []
        for y in yaws:
            p = W.WORK / 'cap' / f'{k}-{y}.png'
            ims.append(W.label(Image.open(p).convert('RGB').resize((210, 238), Image.LANCZOS), f'lit {y}', 10) if p.exists() else Image.new('RGB', (210, 238), BG))
        if unlit:
            pa, pw = scen.unlit(k)
            ims.append(W.label(Image.open(pw).convert('RGB').resize((210, 238), Image.LANCZOS), 'UNLIT wire', 10))
        top = W.stack(ims, horizontal=True, pad=2)
        cells.append(cell(W.label(top, r['label'][:48], 12, bold=True), lines_fn(r), ours=k in ('obelisk_v1', 'obelisk_v2')))
    return cells


def arch_lines(r):
    s, p, e = r['sil'], r['paint'], r['env']
    g = e['geometry']
    return [f"360 massing min/max width {s['min_over_max_width']:.2f}  side/front {s['side_over_front']:.2f}  openings max {s['openings_max']:.0%} side {s['openings_side']:.0%}",
            f"crown peaks {s['crown_peaks']}  top taper {s['top_taper']:.2f}  front solidity {s['front_solidity'] or 0:.2f}  spikes {s['front_spikes']}",
            f"relief: concave {g['folds_all']['concave']:.3f} sharp {g['folds_all']['sharp']:.2f} broad planes {g['broad_plane_share']:.2f}  {g['faces']} f ({g['tris_per_tile']:.0f}/tile)",
            f"paint: {p['colours_1pct']} colours>=1%  L {p['L_p05']:.0f}-{p['L_p95']:.0f}  S0 {p['s0_share']:.0%} gold {p['gold_share']:.0%} moss {p['moss_share']:.0%} glow {p['glow_share']:.0%}",
            f"amb {r['ambient']} con {r['contrast']}  tex {e['paint']['textured_share']:.0%}  {'animated' if r['animated'] else 'static'}  h/tile {g['height_ratio']:.2f}"]


def board3():
    import scen
    d = load('p3-arch.json')
    keys = list(scen.OURS) + [k for k, *_ in scen.ARCH]
    parts = [header('W2-A board 03 - Cool factor + 360 deg carved raid architecture: 44 modern Jagex landmarks vs our Rift Obelisk v1 (Strong, preferred) and v2 (lost to v1)',
                    'lit = revision-239 client loc path on Fortis sand (research-effects2 harness) at yaw 22 (front three-quarter) and 112 (side); UNLIT wire = r6lib orthographic raster. '
                    'Silhouette measures: 8 side views at pitch 0. All rules UNTESTED. Private.')]
    parts.append(section('A. Measured grammar (ours labelled)'))
    parts.append(charts3(d, keys))
    parts.append(section('B. Every piece: lit front 3/4, lit side, unlit wire + measures', note='orange frame = OURS'))
    parts.append(grid(scen_cells(d, keys, scen.ARCH, arch_lines), 4))
    img = W.stack(parts, pad=6)
    img.save(W.RENDER / 'board-03-cool-carved-architecture.png'); print('board 3', img.size)


def charts3(d, keys):
    import pilchart as PC
    ok = [k for k in keys if k in d and 'error' not in d[k]]
    lg = [('OURS', PC.OURS, 'D'), ('real', (143, 200, 240), 'o')]
    def P(fx, fy): return [dict(x=fx(d[k]), y=fy(d[k]), label=k, ours=k in ('obelisk_v1', 'obelisk_v2')) for k in ok]
    a = PC.scatter(P(lambda r: r['sil']['min_over_max_width'], lambda r: r['sil']['openings_max']), w=840, h=560,
                   xlabel='min / max silhouette width over 8 yaws (360 massing; 1 = same from every side)', ylabel='largest see-through opening share',
                   title='Massing vs openings', xlim=(0, 1.05), ylim=(0, 0.8), legend=lg, label_rule=lambda p: p['y'] > 0.15 or p['x'] < 0.3)
    b = PC.scatter(P(lambda r: r['env']['geometry']['folds_all']['concave'], lambda r: r['paint']['colours_1pct']), w=840, h=560,
                   xlabel='concave fold share (carving; edge length with dihedral <= -30 deg)', ylabel='colours covering >= 1% of painted area',
                   title='Carved relief vs paint ladder', xlim=(0, 0.25), ylim=(0, 22), legend=lg, label_rule=lambda p: p['x'] > 0.17 or p['y'] >= 15)
    c = PC.scatter(P(lambda r: r['sil']['crown_peaks'], lambda r: min(r['sil']['top_taper'], 2.5)), w=840, h=560,
                   xlabel='crown peaks in the upper 40% of the front silhouette', ylabel='top taper (width 8% from top / mid width), clipped 2.5',
                   title='Crown drama', xlim=(0, 7), ylim=(0, 2.5), legend=lg, label_rule=lambda p: p['x'] >= 4)
    return W.stack([a, b, c], horizontal=True, pad=8)


def org_lines(r):
    o, p, e = r['organic'], r['paint'], r['env']
    g = e['geometry']
    tx = ', '.join(f"t{t}:{v['share']:.0%}{'*' if v['animated'] else ''}" for t, v in list(o['textures'].items())[:3]) or 'none'
    uv = ', '.join(f"t{t}:{v:.0f}u" for t, v in list(o['uv_span'].items())[:3])
    return [f"tex {o['textured_share']:.0%} [{tx}]  UV span {uv}",
            f"pieces {o['pieces']}  canopy clusters {o['canopy_clusters']}  alpha {o['alpha_share']:.0%} {o['alpha_values'][:3]}",
            f"sunk {o['sunk']:.0f}u  lean {o.get('trunk_lean', 0):.2f} flare {o.get('trunk_flare', 0):.2f} twist {o.get('trunk_twist_deg', 0):.0f} deg",
            f"up faces {o['up_share']:.0%} strata {o.get('strata_levels', 0)}  {p['colours_1pct']} colours L {p['L_p05'] or 0:.0f}-{p['L_p95'] or 0:.0f}  glow {p['glow_share']:.0%}",
            f"amb {r['ambient']} con {r['contrast']}  {g['faces']} f  concave {g['folds_all']['concave']:.3f}  {'animated' if r['animated'] else 'static'}"]


def board4():
    import scen
    d = load('p4-organic.json')
    keys = [k for k, *_ in scen.ORGANIC]
    parts = [header('W2-A board 04 - Modern organic scenery: textured Varlamore canopies, gnarled trunks and roots, layered rocks / cliffs, crystals, water and lava',
                    'lit = revision-239 client loc path on Fortis sand (yaw 22 and 112); UNLIT wire = r6lib raster (textured faces drawn as a magenta checker). tN = texture id, * = animated texture. All rules UNTESTED. Private.')]
    parts.append(section('A. Texture tiles in use (revision-239 texture definitions, from W1-A work/tex)'))
    parts.append(tex_strip(d))
    parts.append(section('B. Measured grammar by group'))
    parts.append(charts4(d, keys))
    parts.append(section('C. Every piece: lit front 3/4, lit side, unlit wire + measures'))
    parts.append(grid(scen_cells(d, keys, scen.ORGANIC, org_lines), 4))
    img = W.stack(parts, pad=6)
    img.save(W.RENDER / 'board-04-organic-trees-rocks-water.png'); print('board 4', img.size)


def tex_strip(d):
    use = {}
    for k, r in d.items():
        if 'error' in r: continue
        for t, v in r['organic']['textures'].items(): use.setdefault(int(t), []).append(k)
    cells = []
    for t in sorted(use):
        p = W.B / 'research-w1a-surface-palette' / 'work' / 'tex' / f'tex-{t}.png'
        if not p.exists(): continue
        im = Image.open(p).convert('RGBA').resize((128, 128), Image.NEAREST)
        bgk = Image.new('RGBA', im.size, (60, 120, 60, 255)); bgk.alpha_composite(im)
        td = json.loads((W.B / 'research-w1a-surface-palette/data/texture-defs.json').read_text()).get(str(t), {})
        cells.append(cell(bgk.convert('RGB'), [f"tex {t}{' (animated)' if td.get('speed') else ''}", f"transp {td.get('transparent_px', 0):.0%}",
                                              ', '.join(use[t][:2])[:20]]))
    return grid(cells, 16) if cells else Image.new('RGB', (BW, 20), BG)


def charts4(d, keys):
    import pilchart as PC
    ok = [k for k in keys if k in d and 'error' not in d[k]]
    gcol = {'tree': (124, 207, 124), 'trunk': (200, 160, 112), 'rock': (176, 170, 160), 'cliff': (208, 192, 160), 'crystal': (184, 144, 240),
            'water': (112, 184, 240), 'coral': (240, 144, 144)}
    lg = [(g, c, 'o') for g, c in gcol.items()]
    def P(fx, fy): return [dict(x=fx(d[k]), y=fy(d[k]), label=k, colour=gcol.get(d[k]['family'], (200, 200, 200))) for k in ok]
    a = PC.scatter(P(lambda r: r['organic']['textured_share'], lambda r: min(r['organic']['canopy_clusters'], 40)), w=840, h=560,
                   xlabel='textured share of drawn area', ylabel='canopy clusters (loose pieces above 45% height), clipped 40',
                   title='Foliage: textured cards vs faceted clusters', xlim=(0, 1), ylim=(0, 40), legend=lg, label_rule=lambda p: p['x'] > 0.3 or p['y'] > 12)
    b = PC.scatter(P(lambda r: r['organic']['sunk'], lambda r: min(r['organic'].get('trunk_flare', 0), 4)), w=840, h=560,
                   xlabel='base sunk below ground level (model units)', ylabel='flare: base width / width at 20-40% height, clipped 4',
                   title='Ground contact: sinking and flare', xlim=(0, 60), ylim=(0, 4), legend=lg, label_rule=lambda p: p['x'] > 10)
    c = PC.scatter(P(lambda r: r['paint']['colours_1pct'], lambda r: r['env']['geometry']['folds_all']['concave']), w=840, h=560,
                   xlabel='colours covering >= 1% of painted area', ylabel='concave fold share', title='Paint ladder vs carved folds',
                   xlim=(0, 22), ylim=(0, 0.3), legend=lg, label_rule=lambda p: p['y'] > 0.15 or p['x'] >= 14)
    return W.stack([a, b, c], horizontal=True, pad=8)


if __name__ == '__main__':
    for a in sys.argv[1:]: {'1': board1, '2': board2, '3': board3, '4': board4}[a]()
