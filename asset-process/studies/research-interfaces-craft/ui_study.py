"""ui_study.py: empirical OSRS interface craft study (research track #4).

Measures real Jagex interfaces through the EXISTING exact renderer (studies/research-interfaces/iface.py via ifref, cache
242 = what TSPS runs, TSPS blend), on their drawn state (the tooling client's state after onLoad; each of the 28
modal panels below draws to 0 differing pixels against the TSPS client's own capture: tsps/modal/compare.json).

  P ui_study.py                 -> study/study.json, study/STUDY-TABLES.md, study/board-study-*.png
  P ui_study.py --census-only   -> only the whole-cache census (998 drawn states, JSON only, no drawing)

Parts:
  A. per-panel measurements of 18 curated panels across archetypes (modal frames, reward chests, selection lists,
     tab/table headers, confirm/info, HUD) and the remaining exact panels (aggregate only);
  B. a census over all 998 drawn 239 states (state/*.jsonl): fonts, text colour x shadow, transparency values,
     item-grid pitch, sprite usage by role;
  C. two cache HUDs drawn in their static cache state (INFERNO_HP_HUD 596, NIGHTMARE_TOTEMS 413) for the HUD grammar.
Nothing here writes outside this folder.
"""
import sys, json, glob, collections, argparse
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import uilib as U
from uilib import R, C, PAL, iface

OUT = HERE / 'study'
CURATED = [
    # (group, archetype)
    (148, 'modal: steel frame + steel inner boxes'), (156, 'modal: form / info'), (4, 'modal: confirm (two buttons)'),
    (92, 'confirm / info panel'), (68, 'info panel with model'),
    (23, 'reward chest (ToB)'), (539, 'reward chest (CoX)'), (771, 'reward chest (ToA)'),
    (246, 'reward chest (Colosseum)'), (868, 'reward chest (Moons)'),
    (2, 'shop / exchange list'), (206, 'reward shop (buttons + grid)'), (302, 'selection list (buttons)'),
    (383, 'tab header + table'), (648, 'table with header band'), (476, 'settings rows (translucent)'),
    (210, 'list (frame only)'), (303, 'boss HUD (HPBAR_HUD, live 242 state)'),
]
ROLE = {}
for fam, spec in R.FAMILIES.items():
    for s in spec['corners']:
        ROLE[s] = f'{fam} corner'
    for s in spec['edges']:
        ROLE.setdefault(s, f'{fam} edge/middle')
for s in R.DIVIDERS:
    ROLE[s] = 'divider/title ornament'
for s in R.CLOSES:
    ROLE[s] = 'close button'
ROLE.update({297: 'backing TRADEBACKING', 1040: 'light well', 897: 'dark well', 1545: 'beige well', 170: 'slot back 36x36',
             761: 'slot back 40x40', 1226: 'chest icon (bank-all)', 1227: 'chest icon (take/deposit)',
             1235: 'chest icon (discard)', 773: 'scrollbar arrow up', 788: 'scrollbar arrow down', 789: 'scroll thumb cap',
             790: 'scroll thumb', 791: 'scroll thumb cap', 792: 'scroll track', 8378: 'checkbox off', 8380: 'checkbox on'})


def rect_of(S, i):
    return list(S.lay[i]['abs']) + list(S.lay[i]['size'])


def measure(S, group=None):
    regions, texts = R.classify(S)
    draw = S.drawable()
    by = S.byid
    pr = S.panel_rect()
    m = dict(group=group, name=R.if_name(group) if group else None, panel=pr)
    # frames
    fams = collections.Counter(r['family'] for r in regions)
    m['families'] = dict(fams)
    outer = next((r for r in regions if r['family'] in ('steel', 'stone', 'stone2') and r['rect'] == pr), None)
    m['outer_frame'] = outer['family'] if outer else None
    if outer and outer.get('close') is not None:
        c = rect_of(S, outer['close'])
        fx, fy, W, H = outer['rect']
        m['close_rect_rel'] = [c[0] - fx, c[1] - fy, c[2], c[3]]
        m['close_inset_right_top'] = [fx + W - (c[0] + c[2]), c[1] - fy]
    # sprites by role
    spr = collections.Counter()
    for i in draw:
        w = by[i]
        if w['kind'] == 5:
            spr[w['sprites'][0]] += 1
    m['sprites'] = {str(s): [n, ROLE.get(s, 'icon/other')] for s, n in spr.most_common()}
    # texts
    tw = [i for i in draw if by[i]['kind'] == 4]
    m['fonts'] = dict(collections.Counter(U.FONT_IDS.get(by[i]['font'], str(by[i]['font'])) for i in tw))
    cols = collections.Counter()
    shadow_pairs = collections.Counter()
    for i in tw:
        w = by[i]
        for _, c in R.colour_runs(w):
            cols[f'{c:06x}'] += 1
        shadow_pairs[(f"{w['colors'][0]:06x}", bool(w['text_shadow']))] += 1
    m['text_colours'] = dict(cols)
    m['text_colour_shadow'] = {f'{c} shadow={s}': n for (c, s), n in shadow_pairs.items()}
    m['texts'] = []
    for t in texts:
        w = by[t['id']]
        m['texts'].append(dict(role=t['role'], text=t['text'][:40], font=U.FONT_IDS.get(w['font'], w['font']),
                               colour=f"{w['colors'][0]:06x}", shadow=bool(w['text_shadow']),
                               align=w['text_alignment'], box=rect_of(S, t['id']), ink=t['ink'],
                               line_height=w['line_height']))
    # title
    tit = [t for t in m['texts'] if t['role'] == 'title']
    if tit and outer:
        t = tit[0]
        fx, fy = outer['rect'][:2]
        m['title'] = dict(font=t['font'], colour=t['colour'], shadow=t['shadow'], align=t['align'],
                          box_rel=[t['box'][0] - fx, t['box'][1] - fy, t['box'][2], t['box'][3]],
                          ink_rel=[t['ink'][0] - fx, t['ink'][1] - fy, t['ink'][2], t['ink'][3]])
    # content margins (everything that is not the outer frame or title)
    if outer:
        members = set(outer['members']) | {t['id'] for t in texts if t['role'] == 'title'}
        content = [i for i in draw if i not in members]
        boxes = []
        for i in content:
            cl = S.lay[i]['clip']
            ink = S.ink(i)[1]
            boxes.append(ink if ink else [cl[0], cl[1], cl[2] - cl[0], cl[3] - cl[1]])
        if boxes:
            u = R._union(boxes)
            fx, fy, W, H = outer['rect']
            m['content_margins_ltrb'] = [u[0] - fx, u[1] - fy, fx + W - (u[0] + u[2]), fy + H - (u[1] + u[3])]
    # buttons
    btns = []
    for r in regions:
        if r.get('button'):
            labs = [t for t in m['texts'] if R._inside(t['ink'], r['rect'])]
            btns.append(dict(family=r['family'], rect=r['rect'], labels=[(l['text'], l['font'], l['colour'], l['shadow'],
                                                                         l['align']) for l in labs]))
    m['buttons'] = btns
    # button rows: equal heights and spacing
    rows = collections.defaultdict(list)
    for b in btns:
        rows[(b['rect'][1], b['rect'][3])].append(b['rect'])
    m['button_rows'] = [dict(y=k[0], h=k[1], n=len(v), widths=sorted({r[2] for r in v}),
                             gaps=sorted({b[0] - (a[0] + a[2]) for a, b in zip(sorted(v), sorted(v)[1:])}))
                        for k, v in rows.items() if len(v) >= 2]
    # icon-slot buttons (chest style: slot back 170/761 with a 29x22 icon on it)
    slots = []
    for i in draw:
        w = by[i]
        if w['kind'] == 5 and w['sprites'][0] in (170, 761):
            r0 = rect_of(S, i)
            icon = [j for j in draw if by[j]['kind'] == 5 and by[j]['sprites'][0] in (1226, 1227, 1235)
                    and R._inside(rect_of(S, j), r0, 0)]
            slots.append(dict(back=w['sprites'][0], rect=[r0[0] - pr[0], r0[1] - pr[1], r0[2], r0[3]],
                              icon=[[by[j]['sprites'][0], rect_of(S, j)[0] - r0[0], rect_of(S, j)[1] - r0[1]] +
                                    rect_of(S, j)[2:] for j in icon]))
    m['icon_slots'] = slots
    # rectangles: flat fills
    fills = [i for i in draw if by[i]['kind'] == 3 and by[i]['filled']]
    area = pr[2] * pr[3] or 1
    m['filled_rects'] = [dict(colour=f"{by[i]['colors'][0]:06x}", transparency=by[i]['transparency'],
                              rect=rect_of(S, i)) for i in fills]
    m['filled_rect_area_share'] = round(sum(min(S.ink(i)[1][2] * S.ink(i)[1][3], area) for i in fills
                                            if S.ink(i)[1]) / area, 3)
    m['outline_rects'] = [dict(colour=f"{by[i]['colors'][0]:06x}", rect=rect_of(S, i))
                          for i in draw if by[i]['kind'] == 3 and not by[i]['filled']]
    m['transparencies'] = dict(collections.Counter(by[i]['transparency'] for i in draw if by[i]['kind'] in (3, 5)))
    m['wells'] = [dict(well=r['well'], rect=r['rect'], transparency=r['transparency']) for r in regions
                  if r['family'] == 'well']
    m['inner_boxes'] = [dict(family=r['family'], rect=r['rect'], backing=r.get('fill_info')) for r in regions
                        if r['family'] not in ('icon', 'well', 'model', 'item', 'grid', 'divider', 'close', 'line',
                                               'highlight', 'filled', 'bar', 'outline', 'two-tone') and r is not outer]
    m['bars'] = [dict(rect=r['rect'], colours=[f'{c:06x}' for c in r['colours']], parts=r['parts']) for r in regions
                 if r['family'] == 'bar']
    m['models'] = [r['rect'] for r in regions if r['family'] == 'model']
    return m


# ---------------------------------------------------------------- B. census over every drawn state
def census():
    fonts = collections.Counter()
    colour_shadow = collections.Counter()
    transp = collections.Counter()
    spr = collections.Counter()
    grids = collections.Counter()
    align = collections.Counter()
    files = sorted(glob.glob(str(U.HARNESS / 'state' / '*.jsonl')))
    for f in files:
        rows = [json.loads(l) for l in open(f) if l.strip()]
        items = collections.defaultdict(list)
        for r in rows:
            if r.get('hidden'):
                continue
            k = r['kind']
            if k == 4 and r.get('text') and r.get('font', -1) >= 0:
                fonts[r['font']] += 1
                colour_shadow[(r['colors'][0] & 0xffffff, bool(r.get('text_shadow')))] += 1
                align[tuple(r.get('text_alignment', [0, 0]))] += 1
            if k in (3, 5):
                transp[(k, r.get('transparency', 0))] += 1
            if k == 5 and r.get('item', -1) == -1:
                spr[r['sprites'][0]] += 1
            if r.get('item', -1) != -1 and tuple(r['size']) == (36, 32):
                items[r['parent']].append(r)
        for p, rs in items.items():
            xs = sorted({r['abs'][0] for r in rs}); ys = sorted({r['abs'][1] for r in rs})
            if len(xs) >= 2 and len(ys) >= 2:
                dx = collections.Counter(b - a for a, b in zip(xs, xs[1:])).most_common(1)[0][0]
                dy = collections.Counter(b - a for a, b in zip(ys, ys[1:])).most_common(1)[0][0]
                grids[(dx, dy)] += 1
    tot = sum(fonts.values())
    main4 = sum(fonts[f] for f in U.FONT_IDS)
    shadow_by_colour = {}
    for (c, s), n in colour_shadow.items():
        d = shadow_by_colour.setdefault(f'{c:06x}', [0, 0])
        d[1 if s else 0] += n
    top_cols = sorted(shadow_by_colour.items(), key=lambda kv: -sum(kv[1]))[:30]
    return dict(states=len(files), text_components=tot, main_font_share=round(main4 / tot, 4),
                fonts={U.FONT_IDS.get(f, str(f)): n for f, n in fonts.most_common(12)},
                colours_with_shadow=[[c, n[0], n[1], round(n[1] / sum(n), 3)] for c, n in top_cols],
                text_alignment={str(list(k)): n for k, n in align.most_common(8)},
                transparency_rect={t: n for (k, t), n in sorted(transp.items()) if k == 3 and n >= 3},
                transparency_sprite={t: n for (k, t), n in sorted(transp.items()) if k == 5 and n >= 3},
                item_grid_pitch={f'{a}x{b}': n for (a, b), n in grids.most_common()},
                sprites_top=[[s, n, ROLE.get(s, 'other')] for s, n in spr.most_common(60)])


# ---------------------------------------------------------------- C. static cache HUDs
def cache_hud(group):
    cache = C.Cache(C.CACHE_239)
    widgets = C.load_interface(cache, group)
    ras, rep = iface.render(cache, widgets, (765, 503), 0xff29251f)
    rgb = ras.rgb().astype(np.uint8)
    lay, order = iface.layout(widgets, (765, 503))
    by = {w['id']: w for w in widgets}
    out = []
    for i in order:
        w = by[i]
        if lay[i]['hidden'] or w['kind'] not in (3, 4, 5):
            continue
        d = dict(kind=w['kind'], abs=lay[i]['abs'], size=lay[i]['size'])
        if w['kind'] == 3:
            d.update(colour=f"{w['colors'][0]:06x}", filled=w['filled'], transparency=w['transparency'])
        elif w['kind'] == 4:
            d.update(font=U.FONT_IDS.get(w['font'], w['font']), colour=f"{w['colors'][0]:06x}", shadow=w['text_shadow'],
                     text=w['text'][:30])
        else:
            d.update(sprite=w['sprites'][0], tiled=w['sprite_tiling'], transparency=w['transparency'])
        out.append(d)
    return rgb, out


def tables(study):
    L = ['# Study tables (generated by ui_study.py; do not edit by hand)', '']
    L += ['## A. Per-panel measurements (curated, TSPS-exact drawn states, cache 242)', '',
          '| group | name | archetype | size | outer frame | close (x,y from frame; inset R,T) | title font/colour/shadow, box | '
          'content margins L,T,R,B | fonts | flat fill share |',
          '|---|---|---|---|---|---|---|---|---|---|']
    for m in study['panels']:
        t = m.get('title') or {}
        L.append(f"| {m['group']} | {m['name']} | {m['archetype']} | {m['panel'][2]}x{m['panel'][3]} | "
                 f"{m['outer_frame']} | {m.get('close_rect_rel', '-')} ; {m.get('close_inset_right_top', '-')} | "
                 f"{t.get('font', '-')} {t.get('colour', '')} {t.get('shadow', '')} {t.get('box_rel', '')} | "
                 f"{m.get('content_margins_ltrb', '-')} | {m['fonts']} | {m['filled_rect_area_share']} |")
    L += ['', '## A2. Buttons, icon slots, rows', '', '| group | buttons (family, w x h, label font/colour/shadow/align) | '
          'button rows (y, h, n, widths, gaps) | chest icon slots (back sprite, rect rel. panel, icon [id, dx, dy, w, h]) |',
          '|---|---|---|---|']
    for m in study['panels']:
        b = '; '.join(f"{x['family']} {x['rect'][2]}x{x['rect'][3]} {x['labels'][0][1:] if x['labels'] else ''}"
                      for x in m['buttons'][:6]) or '-'
        rws = '; '.join(f"y{r['y']} h{r['h']} n{r['n']} w{r['widths']} gap{r['gaps']}" for r in m['button_rows']) or '-'
        sl = '; '.join(f"{s['back']} {s['rect']} {s['icon']}" for s in m['icon_slots']) or '-'
        L.append(f"| {m['group']} | {b} | {rws} | {sl} |")
    L += ['', '## A3. Sprite vocabulary per panel (sprite: uses, role)', '']
    for m in study['panels']:
        L.append(f"- **{m['group']} {m['name']}**: " + ', '.join(f"{s} x{v[0]} ({v[1]})" for s, v in
                                                               list(m['sprites'].items())[:18]))
    L += ['', '## A4. Text colour x shadow per panel', '']
    for m in study['panels']:
        L.append(f"- **{m['group']}**: " + ', '.join(f'{k} x{n}' for k, n in m['text_colour_shadow'].items()))
    c = study['census']
    L += ['', f"## B. Census over {c['states']} drawn 239 states ({c['text_components']} visible text components)", '',
          f"- Share of text in the four main fonts (p11 494, p12 495, b12 496, q8 497): **{c['main_font_share']}**",
          f"- Fonts: {c['fonts']}", f"- Text alignment [x, y]: {c['text_alignment']}",
          f"- Rectangle transparency values (count >= 3): {c['transparency_rect']}",
          f"- Sprite transparency values (count >= 3): {c['transparency_sprite']}",
          f"- Item grid pitch (36x32 item slots, x by y; number of grids): {c['item_grid_pitch']}", '',
          '| text colour | without shadow | with shadow | shadow share |', '|---|---|---|---|']
    for col, a, b, s in c['colours_with_shadow']:
        L.append(f'| {col} ({PAL.name(int(col, 16))}) | {a} | {b} | {s} |')
    L += ['', '### Top sprites over all states', '', ', '.join(f'{s} x{n} ({r})' for s, n, r in c['sprites_top'])]
    L += ['', '## C. Static cache HUDs (cache 239, onLoad not run; NOT TSPS-verified)', '']
    for g, comps in study['cache_huds'].items():
        L.append(f'- **{g}**: ' + '; '.join(json.dumps(d) for d in comps[:24]))
    agg = study['aggregate']
    L += ['', '## D. Aggregate over all TSPS-exact modal panels', '', f"```\n{json.dumps(agg, indent=1)}\n```"]
    return '\n'.join(L) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--census-only', action='store_true')
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    cen = census()
    if a.census_only:
        (OUT / 'census.json').write_text(json.dumps(cen, indent=1))
        print(json.dumps(cen, indent=1)[:3000])
        return
    panels, cells = [], []
    for g, arch in CURATED:
        rgb, S = U.real_rgb(g)
        m = measure(S, g)
        m['archetype'] = arch
        panels.append(m)
        cells.append((f'{g} {R.if_name(g)}\n{arch}', U.crop(rgb, m['panel'], 3)))
        print(g, R.if_name(g), m['panel'], m['outer_frame'], m.get('close_rect_rel'), m.get('content_margins_ltrb'))
    # aggregate over every exact modal panel
    agg = collections.defaultdict(collections.Counter)
    for g in R.exact_pool():
        S = R.real_scene(g)
        m = measure(S, g)
        agg['outer_frame'][str(m['outer_frame'])] += 1
        agg['close_rect_rel_minus_W'][str([m['close_rect_rel'][0] - m['panel'][2]] + m['close_rect_rel'][1:])
                                      if 'close_rect_rel' in m else 'none'] += 1
        if 'title' in m:
            agg['title_style'][f"{m['title']['font']} {m['title']['colour']} sh={m['title']['shadow']} "
                               f"al={m['title']['align']} box_xy={m['title']['box_rel'][:2]} "
                               f"box_h={m['title']['box_rel'][3]}"] += 1
        if 'content_margins_ltrb' in m:
            agg['content_margins'][str(m['content_margins_ltrb'])] += 1
        for b in m['buttons']:
            agg['button_family_size'][f"{b['family']} {b['rect'][2]}x{b['rect'][3]}"] += 1
            for lab in b['labels']:
                agg['button_label'][f'{lab[1]} {lab[2]} sh={lab[3]} al={lab[4]}'] += 1
        for s in m['icon_slots']:
            agg['icon_slot'][f"back {s['back']} {s['rect'][2]}x{s['rect'][3]} icon {s['icon']}"] += 1
        for k, n in m['fonts'].items():
            agg['fonts'][k] += n
        agg['filled_rect_area_share'][str(m['filled_rect_area_share'])] += 1
        for f in m['inner_boxes']:
            agg['inner_box_family'][f['family']] += 1
    study = dict(panels=panels, census=cen, aggregate={k: dict(v.most_common(15)) for k, v in agg.items()},
                 cache_huds={})
    for g in (596, 413):
        rgb, comps = cache_hud(g)
        study['cache_huds'][f'{g} {R.if_name(g)}'] = comps
        ys, xs = np.nonzero((rgb != np.array([0x29, 0x25, 0x1f])).any(-1))
        if len(xs):
            cells.append((f'{g} {R.if_name(g)}\nstatic cache 239 (not TSPS-verified)',
                          rgb[ys.min():ys.max() + 1, xs.min():xs.max() + 1]))
    (OUT / 'study.json').write_text(json.dumps(study, indent=1, default=str))
    (OUT / 'STUDY-TABLES.md').write_text(tables(study))
    U.board(cells[:10], OUT / 'board-study-a.png', 1, 'Real panels measured (iface.py, cache 242, TSPS blend) 1/2', cols=5)
    U.board(cells[10:], OUT / 'board-study-b.png', 1, 'Real panels measured 2/2 (+ static cache HUDs)', cols=5)
    print('wrote', OUT)


if __name__ == '__main__':
    main()
