"""uicheck.py: automated OSRS interface craft & layout checker (research track #4). Rules UNTESTED until the owner
judges what they pass.

  P uicheck.py IFACE.json [IFACE2.json | DIR ...]      check component lists (osrs_ui / ifkit / rebuild form)
  P uicheck.py --real 771 539 303                      check real panels (TSPS-exact drawn states)
  P uicheck.py --calibrate                             real pool vs prior rebuilds -> calibration/CALIBRATION.md

Every finding: LEVEL | check | message | component files. Levels: FAIL (never seen in the 29 TSPS-exact real panels
and a known defect of a failed rebuild), WARN (rare in real panels or a known risk), INFO (measured context).
"0 FAIL" is the bar for showing an interface to the owner; it is not acceptance.

Layout is the exact one (research-interfaces/iface.py via ifref: cache 242, TSPS blend); clipping and overlap are
measured on the drawn pixels, not on component boxes.
"""
import sys, json, argparse, collections, glob
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import uilib as U
from uilib import R, C, PAL, iface

FONTS = {494, 495, 496, 497}
OTHER_REAL_FONTS = {645, 646, 647, 648, 764, 819, 1442, 1443, 1444, 1445, 1446, 1447, 5607, 5608, 5675, 5676, 6315}
EXTRA = {0x2d2b00, 0xdbd300}   # NIGHTMARE_TOTEMS 413 meter colours (osrs_ui.EXTRA_COLOURS)
PALETTE = set(c for _, c in PAL.NAMED) | set(PAL.OTHER) | EXTRA
LIGHT_MAIN = {0xff981f, 0xffffff, 0xff0000, 0xffff00, 0x9f9f9f, 0xffcc33, 0xebd5b2, 0xbfbfbf, 0xffb83f, 0xeaeaea}
DARK_TEXT = {0x000000, 0x403020, 0x46320a, 0x800000, 0x0000ff, 0x4c3d26, 0x282315, 0x37242b, 0x2f2a25, 0x505050}
WELL_TR = {0, 100, 120, 125, 150}
WELLS = {297, 1040, 897, 1545}
FAMILY_BACKING = {'bevel-dark': 297, 'bevel-mid': 897, 'bevel-light': 1040, 'bevel-beige': 1545}


def recipe(fam, W, H):
    """(required pieces, optional pieces): sprite -> (x, y, w, h, tiled) relative to the box (INTERFACES.md 2)."""
    if fam == 'steel':
        req = {310: (0, 0, 25, 30), 311: (W - 25, 0, 25, 30), 312: (0, H - 30, 25, 30), 313: (W - 25, H - 30, 25, 30),
               172: (-15, 30, 36, H - 60), 315: (W - 21, 30, 36, H - 60), 314: (25, -15, W - 50, 36),
               173: (25, H - 21, W - 50, 36)}
        opt = {297: (1, 1, W - 2, H - 2), 2546: (5, 14, W - 10, 26), 535: (W - 29, 6, 26, 23)}
        return {k: v + (True,) for k, v in req.items()}, {k: v + (True,) for k, v in opt.items()}
    if fam == 'stone':
        req = {824: (0, 0, 32, 32), 825: (W - 32, 0, 32, 32), 826: (0, H - 32, 32, 32), 827: (W - 32, H - 32, 32, 32),
               820: (32, -13, W - 64, 32), 822: (32, H - 20, W - 64, 32), 821: (-13, 32, 32, H - 64),
               823: (W - 20, 32, 32, H - 64)}
        opt = {297: (1, 1, W - 2, H - 2), 829: (0, 17, 32, 32), 830: (W - 32, 17, 32, 32), 828: (11, 15, W - 22, 32),
               831: (W - 26, 10, 16, 16)}
        return {k: v + (True,) for k, v in req.items()}, {k: v + (True,) for k, v in opt.items()}
    if fam == 'thin':
        req = {991: (0, 0, 32, 32), 992: (W - 32, 0, 32, 32), 993: (0, H - 32, 32, 32), 994: (W - 32, H - 32, 32, 32),
               987: (16, -13, W - 32, 32), 989: (16, H - 20, W - 32, 32), 988: (-14, 16, 32, H - 32),
               990: (W - 20, 16, 32, H - 32)}
        return {k: v + (True,) for k, v in req.items()}, {}
    if fam.startswith('bevel'):
        c = R.FAMILIES[fam]['corners']
        e = {'bevel-dark': (917, 918, 919, 920), 'bevel-mid': (925, 926, 927, 928), 'bevel-light': (933, 934, 935, 936),
             'bevel-beige': (1558, 1559, 1560, 1561)}[fam]
        req = {c[0]: (0, 0, 9, 9), c[1]: (W - 9, 0, 9, 9), c[2]: (0, H - 9, 9, 9), c[3]: (W - 9, H - 9, 9, 9),
               e[0]: (0, 9, 9, H - 18), e[1]: (9, 0, W - 18, 9), e[2]: (W - 9, 9, 9, H - 18), e[3]: (9, H - 9, W - 18, 9)}
        return {k: v + (True,) for k, v in req.items()}, {}
    if fam.startswith('tile'):
        b = 1141 if fam == 'tile-grey' else 1150
        req = {b: (0, 0, 6, 6, False), b + 1: (6, 0, W - 12, 6, True), b + 2: (W - 6, 0, 6, 6, False),
               b + 3: (0, 6, 6, H - 12, True), b + 4: (6, 6, W - 12, H - 12, True), b + 5: (W - 6, 6, 6, H - 12, True),
               b + 6: (0, H - 6, 6, 6, False), b + 7: (6, H - 6, W - 12, 6, True), b + 8: (W - 6, H - 6, 6, 6, False)}
        return req, {}
    return None, None


class Checker:
    def __init__(self, S, comps=None, meta=None, label=''):
        self.S, self.comps, self.meta, self.label = S, comps, meta or {}, label
        self.f = []

    def add(self, level, check, msg, ids=()):
        self.f.append(dict(level=level, check=check, msg=msg, files=[i & 0xffff for i in ids][:12]))

    # ------------------------------------------------------------ helpers
    def rect(self, i):
        return list(self.S.lay[i]['abs']) + list(self.S.lay[i]['size'])

    def ink_unclipped(self, i):
        S = self.S
        W, H = S.pane
        lay = dict(S.lay)
        full = [-4096, -4096, 4096, 4096]
        lay[i] = dict(lay[i], clip=full)
        p = lay[i]['parent']
        if p is not None:
            lay[p] = dict(lay[p], clip=full)
        ras = iface.Raster(W, H, 0xff000000)
        ras, _ = iface.draw(R.cache(), [i], lay, S.byid, ras, (W, H))
        a = ras.rgb()
        ras = iface.Raster(W, H, 0xffffffff)
        ras, _ = iface.draw(R.cache(), [i], lay, S.byid, ras, (W, H))
        b = ras.rgb()
        return (a != 0).any(-1) | (b != 255).any(-1)

    def overhang(self, i):
        """Pixels a component would draw inside the pane but are cut by its ancestors' clip; and pixels outside the
        pane (cut by the pane: for a modal panel, off-pane)."""
        m_cl, _ = self.S.ink(i)
        m_full = self.ink_unclipped(i)
        if m_cl is None:
            m_cl = np.zeros_like(m_full)
        return int((m_full & ~m_cl).sum())

    # ------------------------------------------------------------ checks
    def run(self):
        S = self.S
        by, lay = S.byid, S.lay
        self.draw = S.drawable()
        self.regions, self.texts = R.classify(S)
        self.construction()
        self.text_checks()
        self.clipping()
        self.overlaps()
        self.frames()
        self.flat_boxes()
        self.wells()
        self.grids()
        if S.kind == 'hud' or self.meta.get('overlay'):
            self.hud()
        else:
            self.modal()
        return self.result()

    def construction(self):
        S = self.S
        if self.comps is not None:
            ids = {c['id'] for c in self.comps}
            roots = [c for c in self.comps if c['parent'] is None]
            orphans = [c['id'] for c in self.comps if c['parent'] is not None and c['parent'] not in ids]
            if len(roots) != 1:
                self.add('FAIL', 'construction', f'{len(roots)} roots (one root, attached by the server)',
                         [c['id'] for c in roots])
            if orphans:
                self.add('FAIL', 'construction', f'{len(orphans)} components with a missing parent', orphans)
            bad_kind = [c['id'] for c in self.comps if c['kind'] not in (0, 3, 4, 5, 6, 9)]
            if bad_kind:
                self.add('FAIL', 'construction', 'kinds other than 0/3/4/5/6/9', bad_kind)
        bad_spr, bad_font = [], []
        for i in S.order:
            w = S.byid[i]
            if w['kind'] == 5 and w['sprites'][0] >= 0 and w.get('item', -1) == -1:
                try:
                    C.sprite_sheet(R.cache(), w['sprites'][0])
                except Exception:
                    bad_spr.append(i)
            if w['kind'] == 4 and w['font'] >= 0 and w['text']:
                try:
                    C.font(R.cache(), w['font'])
                except Exception:
                    bad_font.append(i)
        if bad_spr:
            self.add('FAIL', 'sprite-ref', 'sprite ids missing from cache 242: ' +
                     str(sorted({S.byid[i]['sprites'][0] for i in bad_spr})), bad_spr)
        if bad_font:
            self.add('FAIL', 'font-ref', 'font ids missing from cache 242', bad_font)
        if S.kind == 'modal':
            pr = S.panel_rect()
            if pr[0] < 0 or pr[1] < 0 or pr[0] + pr[2] > 512 or pr[1] + pr[3] > 334:
                self.add('FAIL', 'construction', f'panel {pr} does not fit the 512x334 modal')

    def text_checks(self):
        S = self.S
        tw = [i for i in self.draw if S.byid[i]['kind'] == 4]
        for i in tw:
            w = S.byid[i]
            if w['font'] not in FONTS:
                lvl = 'WARN' if w['font'] in OTHER_REAL_FONTS else 'FAIL'
                self.add(lvl, 'font', f'font {w["font"]} is not p11/p12/b12/q8 (98.7% of real text)', [i])
            runs = R.colour_runs(w)
            off = sorted({c for _, c in runs if c not in PALETTE})
            if off:
                self.add('FAIL', 'palette', 'text colour(s) outside the measured palette (0 of 29 real panels, 6 of '
                         'them held out of the palette census): ' +
                         ', '.join(f'{c:06x}' for c in off), [i])
            light = [c for _, c in runs if c not in DARK_TEXT]
            dark = [c for _, c in runs if c in DARK_TEXT]
            if light and not w['text_shadow']:
                main = [c for c in light if c in LIGHT_MAIN]
                self.add('FAIL' if main else 'WARN', 'shadow',
                         f'light text {light[0]:06x} without the 1px black shadow (98.7-99.9% of real orange/white/'
                         f'red/yellow/grey text has it)', [i])
            if dark and not light and w['text_shadow']:
                self.add('WARN', 'shadow', f'dark text {dark[0]:06x} with a shadow (real dark text on parchment has '
                         'none)', [i])
            # unintended wrap: more drawn lines than explicit <br>
            lines = R.text_lines(S, i)
            want = visible = w['text'].count('<br>') + 1
            if len(lines) > want:
                self.add('INFO', 'wrap', f'text wraps to {len(lines)} lines in its {S.lay[i]["size"]} box (it has '
                         f'{want} explicit); real body text wraps too (92, 156, 476) - check it is meant', [i])
        others = [i for i in self.draw if S.byid[i]['kind'] in (3, 9)]
        offc = [i for i in others if (S.byid[i]['colors'][0] & 0xffffff) not in PALETTE]
        if offc:
            self.add('FAIL', 'palette', 'rectangle/line colours outside the measured palette (0 of 29 real '
                     'panels): ' +
                     ', '.join(sorted({f"{S.byid[i]['colors'][0] & 0xffffff:06x}" for i in offc})), offc)

    def clipping(self):
        S = self.S
        frame_ids = set()
        for r in self.regions:
            if r['family'] in R.FAMILIES or r['family'] in ('divider', 'close', 'well'):
                frame_ids |= set(r['members'])
        for i in self.draw:
            w = S.byid[i]
            if w['kind'] not in (3, 4, 5, 9) or w.get('item', -1) != -1:
                continue
            if w['kind'] == 5 and (w['sprites'][0] in R.BORDERS or i in frame_ids):
                continue   # recipe pieces overhang their box by design and are clipped by it
            n = self.overhang(i)
            if n:
                if w['kind'] == 4:
                    self.add('FAIL', 'clipped-text', f'{n} pixels of the letters of {R.plain(w["text"])[:30]!r} '
                             'are cut off by an ancestor (layer too small or text outside it)', [i])
                else:
                    kind = {3: 'rectangle', 5: f'sprite {w["sprites"][0]}', 9: 'line'}[w['kind']]
                    self.add('INFO' if w['kind'] == 3 else 'WARN', 'clipped-widget',
                             f'{n} pixels of a {kind} are cut off by an ancestor' +
                             (' (303 clips its bar rectangles the same way)' if w['kind'] == 3 else ''), [i])

    def overlaps(self):
        S = self.S
        tw = [i for i in self.draw if S.byid[i]['kind'] == 4]
        masks = {i: S.ink(i)[0] for i in tw}
        for a_ in range(len(tw)):
            for b_ in range(a_ + 1, len(tw)):
                i, j = tw[a_], tw[b_]
                if masks[i] is None or masks[j] is None:
                    continue
                n = int((masks[i] & masks[j]).sum())
                if n:
                    self.add('FAIL', 'text-overlap', f'texts {R.plain(S.byid[i]["text"])[:20]!r} and '
                             f'{R.plain(S.byid[j]["text"])[:20]!r} share {n} pixels', [i, j])
        btns = [r for r in self.regions if r.get('button') or r['family'] in ('tile-grey', 'tile-red')]
        for k, a in enumerate(btns):
            for b in btns[k + 1:]:
                ra, rb = a['rect'], b['rect']
                if ra[0] < rb[0] + rb[2] and rb[0] < ra[0] + ra[2] and ra[1] < rb[1] + rb[3] and rb[1] < ra[1] + ra[3]:
                    self.add('FAIL', 'control-overlap', f'controls {ra} and {rb} overlap', a['members'][:1] + b['members'][:1])
        for t in self.texts:
            for b in btns:
                ink, br = t['ink'], b['rect']
                inter = ink[0] < br[0] + br[2] and br[0] < ink[0] + ink[2] and ink[1] < br[1] + br[3] and \
                    br[1] < ink[1] + ink[3]
                if inter and not R._inside(ink, br, 0):
                    self.add('FAIL', 'text-over-control', f'text {t["text"][:20]!r} straddles the control at {br}',
                             [t['id']])
        # buttons in a row: same y and height; near-misses are misalignment
        bs = [r['rect'] for r in self.regions if r.get('button')]
        for k, a in enumerate(bs):
            for b in bs[k + 1:]:
                if 0 < abs(a[1] - b[1]) <= 3 and abs(a[3] - b[3]) <= 3:
                    self.add('WARN', 'alignment', f'buttons at y {a[1]} and {b[1]} are 1-3px out of line')

    def frames(self):
        S = self.S
        used = set()
        for r in self.regions:
            fam = r['family']
            req, opt = recipe(fam, r['rect'][2], r['rect'][3])
            if req is None:
                continue
            used |= set(r['members'])
            bx, by_ = r['rect'][:2]
            have = collections.defaultdict(list)
            for m in r['members']:
                w = S.byid[m]
                if w['kind'] == 5:
                    rr = self.rect(m)
                    have[w['sprites'][0]].append((rr[0] - bx, rr[1] - by_, rr[2], rr[3], bool(w['sprite_tiling'])))
            bad, soft = [], []
            for s, want in list(req.items()) + [(k, v) for k, v in (opt or {}).items() if k in have]:
                got = have.get(s, [])
                tgt = bad if s in req else soft
                if s in req and not got:
                    bad.append(f'{s} missing')
                elif got and not any(g == tuple(want) for g in got):
                    tgt.append(f'{s} at {got[0][:4]} (recipe {want[:4]}{"" if got[0][4] == want[4] else ", tiling"})')
            if bad:
                lvl = 'WARN' if fam in ('stone', 'stone2') else 'FAIL'
                self.add(lvl, 'frame-recipe', f'{fam} box {r["rect"]}: ' + '; '.join(bad[:5]), r['members'][:1])
            if soft:
                self.add('WARN', 'frame-recipe', f'{fam} box {r["rect"]} optional piece(s): ' + '; '.join(soft[:4]) +
                         ' (422 puts its backing to the edges)', r['members'][:1])
            fi = r.get('fill_info')
            if fi:
                bk = [m for m in r['members'] if S.byid[m]['kind'] == 5 and S.byid[m]['sprites'][0] == fi['sprite']]
                pieces = [m for m in r['members'] if S.byid[m]['kind'] == 5 and S.byid[m]['sprites'][0] in req]
                if bk and pieces and S.order.index(bk[0]) > min(S.order.index(m) for m in pieces):
                    self.add('FAIL', 'draw-order', f'{fam} box {r["rect"]}: its backing {fi["sprite"]} is drawn after '
                             'its frame pieces and covers them (backing first in every recipe)', bk)
            if fam in FAMILY_BACKING and fi and fi['sprite'] != FAMILY_BACKING[fam]:
                self.add('FAIL', 'frame-recipe', f'{fam} box {r["rect"]} backed by {fi["sprite"]}, its family backing '
                         f'is {FAMILY_BACKING[fam]} (every backed real {fam} box: census 2.4/2.6)', r['members'][:1])
            # contents drawn over the frame (steel 2.2, thin 2.5: contents BEFORE frame pieces)
            if fam in ('steel', 'thin'):
                frame = [m for m in r['members'] if S.byid[m]['kind'] == 5 and S.byid[m]['sprites'][0] not in WELLS
                         and S.byid[m]['sprites'][0] not in R.DIVIDERS and S.byid[m]['sprites'][0] not in R.CLOSES]
                if frame:
                    last = max(S.order.index(m) for m in frame)
                    fm = np.zeros(S.pane[::-1], bool)
                    for m in frame:
                        mk = S.ink(m)[0]
                        if mk is not None:
                            fm |= mk
                    others, nested = set(), []
                    for r2 in self.regions:
                        if r2 is not r and (r2['family'] in R.FAMILIES or r2['family'] == 'sprite-built'):
                            others |= set(r2['members'])
                            if R._inside(r2['rect'], r['rect'], 1):
                                nested.append(r2['rect'])
                    # a component inside a nested framed box is that box's content (148's mirrored wells)
                    others |= {i for i in self.draw if any(R._inside(self.rect(i), nr, 1) for nr in nested)}
                    over = [i for i in self.draw if i not in r['members'] and i not in others and
                            S.order.index(i) > last and S.byid[i]['kind'] in (3, 5) and
                            not (S.byid[i]['kind'] == 5 and S.byid[i]['sprites'][0] in R.BORDERS) and
                            R._inside(self.rect(i), r['rect'], 1) and
                            S.ink(i)[0] is not None and (S.ink(i)[0] & fm).any()]
                    if over:
                        self.add('FAIL', 'draw-order', f'{len(over)} component(s) drawn OVER the frame of the {fam} box '
                                 f'{r["rect"]} (contents go before the frame pieces)', over)
        # stray frame pieces not forming a family box
        stray = [i for i in self.draw if S.byid[i]['kind'] == 5 and S.byid[i]['sprites'][0] in R.BORDERS and
                 i not in used and S.byid[i]['sprites'][0] not in R.CLOSES and S.byid[i]['sprites'][0] not in R.DIVIDERS]
        if stray:
            self.add('WARN', 'frame-recipe', f'{len(stray)} frame sprite(s) outside a complete box (real 2 hand-places '
                     'one; a guessed frame shows up here): ' +
                     str(sorted({S.byid[i]['sprites'][0] for i in stray})), stray)
        sb = [r for r in self.regions if r['family'] == 'sprite-built']
        if sb:
            self.add('WARN', 'frame-recipe', f'{len(sb)} box(es) built of sprite pieces outside the measured families',
                     [r['members'][0] for r in sb])

    def flat_boxes(self):
        S = self.S
        pr = S.panel_rect()
        area = max(pr[2] * pr[3], 1)
        for i in self.draw:
            w = S.byid[i]
            if w['kind'] != 3 or not w['filled'] or w['transparency'] >= 200:
                continue
            ink = S.ink(i)[1]
            if not ink:
                continue
            a = ink[2] * ink[3]
            if ink[3] > 21 and (a >= 2500 or a >= 0.15 * area):
                self.add('FAIL', 'flat-box', f'opaque flat rectangle {ink[2]}x{ink[3]} {w["colors"][0]:06x}: real '
                         'panels fill with tiled backings/wells (26 of 28 exact panels have no flat fill)', [i])
        outl = [i for i in self.draw if S.byid[i]['kind'] == 3 and not S.byid[i]['filled']]
        big = [i for i in outl if self.rect(i)[2] * self.rect(i)[3] >= 0.5 * area]
        if big and not any(r['family'] in ('steel', 'stone', 'stone2') for r in self.regions) and S.kind == 'modal':
            self.add('FAIL', 'flat-box', 'panel framed by plain outline rectangles instead of a sprite frame', big)

    def wells(self):
        S = self.S
        for r in self.regions:
            if r['family'] == 'well' and r['transparency'] not in WELL_TR:
                self.add('WARN', 'well', f'{r["well"]} at transparency {r["transparency"]} (real wells: 0, or '
                         '100/120/125/150)', r['members'])
            if r['family'] == 'well' and (r['flip_h'] or r['flip_v']):
                self.add('INFO', 'well', f'{r["well"]} flipped (2 of 427 real uses)', r['members'])

    def grids(self):
        S = self.S
        for g in self.meta.get('grids') or []:
            lid = next((i for i in S.order if S.byid[i]['file'] == g['layer']), None)
            if lid is None:
                self.add('FAIL', 'grid', f'declared grid layer {g["layer"]} not found')
                continue
            Wl, Hl = S.lay[lid]['size']
            c, r = g['columns'], g['rows']
            px = (Wl - 36) / (c - 1) if c > 1 else 36
            py = (Hl - 32) / (r - 1) if r > 1 else 32
            if px < 36 or py < 32:
                self.add('FAIL', 'grid', f'{c}x{r} in {Wl}x{Hl}: pitch {px}x{py}, slots overlap', [lid])
            elif not (float(px).is_integer() and float(py).is_integer()):
                self.add('WARN', 'grid', f'{c}x{r} in {Wl}x{Hl}: fractional pitch {px}x{py}', [lid])
            else:
                common = {(42, 36): 9, (43, 39): 2, (48, 36): 1, (51, 38): 1, (53, 43): 1, (45, 42): 1}
                self.add('INFO', 'grid', f'{c}x{r} pitch {int(px)}x{int(py)} (measured pitches: 42x36 in 9 grids, '
                         f'43x39 2, 48x36 bank, 51x38, 53x43){"" if (px, py) in common else " - not a measured pitch"}')
            cl = S.lay[lid]['clip']
            if cl[2] - cl[0] < Wl or cl[3] - cl[1] < Hl:
                self.add('FAIL', 'grid', f'grid layer {Wl}x{Hl} is clipped by its parent', [lid])

    def modal(self):
        S = self.S
        pr = S.panel_rect()
        outer = next((r for r in self.regions if r['family'] in ('steel', 'stone', 'stone2') and r['rect'] == pr), None)
        if not outer:
            self.add('WARN', 'frame', 'no steel (26 of 28 exact panels) or stone frame around the panel (468 uses its '
                     'own art); a flat or outline frame is a FAIL under flat-box')
            return
        fx, fy, W, H = outer['rect']
        if outer['family'] == 'stone':
            self.add('INFO', 'frame', 'stone frame (1 of 28 exact panels; steel is the modal standard)')
        titles = [t for t in self.texts if t['role'] == 'title']
        if outer.get('divider') is not None and not titles:
            self.add('WARN', 'title', 'title bar without a title (92 leaves it for the server to fill)')
        for t in titles[:1]:
            w = S.byid[t['id']]
            rr = self.rect(t['id'])
            box = [rr[0] - fx, rr[1] - fy, rr[2], rr[3]]
            want = [6, 6, W - 12, 24] if outer['family'] == 'steel' else [6, 6, W - 12, 23]
            probs = []
            if w['font'] != 496:
                probs.append(f'font {w["font"]} (b12 496 in 24 of 26)')
            if w['colors'][0] not in (0xff981f, 0xff9933, 0xff9820):
                probs.append(f'colour {w["colors"][0]:06x} (orange ff981f)')
            if not w['text_shadow']:
                probs.append('no shadow')
            if box != want or w['text_alignment'] != [1, 1]:
                probs.append(f'box {box} align {w["text_alignment"]} (recipe {want} centred)')
            if probs:
                self.add('WARN', 'title', '; '.join(probs), [t['id']])
        if outer.get('close') is not None:
            c = self.rect(outer['close'])
            rel = [c[0] - fx, c[1] - fy, c[2], c[3]]
            want = [W - 29, 6, 26, 23] if outer['family'] == 'steel' else [W - 26, 10, 16, 16]
            if rel != want:
                self.add('WARN', 'close', f'close button at {rel} (recipe {want}; 25 of 28 exact panels)',
                         [outer['close']])
        members = set(outer['members']) | {t['id'] for t in titles}
        boxes = [S.ink(i)[1] for i in self.draw if i not in members and S.ink(i)[1]]
        if boxes:
            u = R._union(boxes)
            m = [u[0] - fx, u[1] - fy, fx + W - (u[0] + u[2]), fy + H - (u[1] + u[3])]
            if m[1] < 36:
                self.add('WARN', 'margins', f'content starts {m[1]}px from the top: it reaches into the title bar '
                         '(real content starts at 39-50)')
            if min(m[0], m[2], m[3]) < 5:
                self.add('WARN', 'margins', f'content margins {m} (L,T,R,B): under 5px from the frame '
                         '(the steel edge shows a 6px strip)')
            self.add('INFO', 'margins', f'content margins L,T,R,B {m} (commonest real: 10,40,10,10)')

    def hud(self):
        S = self.S
        outl = [i for i in self.draw if S.byid[i]['kind'] == 3 and not S.byid[i]['filled']]
        wells = [i for i in self.draw if S.byid[i]['kind'] == 5 and S.byid[i]['sprites'][0] == 897]
        ok = any(S.byid[o]['colors'][0] == 0x191511 and any(
            self.rect(w)[0] - self.rect(o)[0] in (1, 2) and self.rect(w)[1] - self.rect(o)[1] in (1, 2) for w in wells)
            for o in outl)
        if not ok:
            self.add('WARN', 'hud', 'no 1px 191511 frame around a dark well 897 (the HPBAR_HUD 303 / 413 box)')
        root = next((i for i in S.order if S.lay[i]['parent'] is None), None)
        if root is not None and S.byid[root]['size_mode'] != [1, 1] and self.comps is not None:
            self.add('WARN', 'hud', 'overlay root does not fill its pane (all 81 real HUD/overlay groups do)', [root])
        fills = [i for i in self.draw if S.byid[i]['kind'] == 3 and S.byid[i]['filled']]
        hs = sorted({S.ink(i)[1][3] for i in fills if S.ink(i)[1]})
        if any(h > 21 for h in hs):
            self.add('WARN', 'hud', f'filled bar heights {hs}: real HUD bars are 9-21px')
        tr = [i for i in self.draw if S.byid[i]['kind'] in (3, 5) and 0 < S.byid[i]['transparency'] < 255]
        if tr:
            self.add('INFO', 'hud', f'{len(tr)} translucent components (303 and 596 are opaque; 413 fades in from 255)')
        for t in self.texts:
            w = S.byid[t['id']]
            if w['font'] not in (494, 495):
                self.add('WARN', 'hud', f'HUD text {t["text"][:16]!r} in font {w["font"]} (303/596 use p11)', [t['id']])

    def result(self):
        cnt = collections.Counter(f['level'] for f in self.f)
        order = {'FAIL': 0, 'WARN': 1, 'INFO': 2}
        self.f.sort(key=lambda f: order[f['level']])
        return dict(label=self.label, summary=f"{cnt['FAIL']} FAIL, {cnt['WARN']} WARN, {cnt['INFO']} INFO",
                    fail=cnt['FAIL'], warn=cnt['WARN'], findings=self.f)


def check_file(path):
    comps, meta = U.load(path)
    pane = 'hud' if meta.get('overlay') or meta.get('pane') == 'hud' else 'modal'
    S = R.rebuild_scene(comps, pane)
    return Checker(S, comps, meta, str(path)).run()


def check_real(group):
    S = R.real_scene(group)
    return Checker(S, None, {'overlay': S.kind == 'hud'}, f'real {group} {R.if_name(group)}').run()


def show(res, out=sys.stdout):
    print(f"== {res['label']}: {res['summary']}", file=out)
    for f in res['findings']:
        print(f"  {f['level']:4s} | {f['check']:17s} | {f['msg']} | files {f['files']}", file=out)


def calibrate():
    d = HERE / 'calibration'
    d.mkdir(exist_ok=True)
    rows = []
    reals = R.exact_pool() + [303]
    for g in reals:
        r = check_real(g)
        rows.append(('real', g, R.if_name(g), r))
        print('real', g, r['summary'])
    prior = sorted(glob.glob(str(HERE.parent / 'iface-rebuild-*' / 'iface-rebuild-*.json')))
    for p in prior:
        r = check_file(p)
        g = int(Path(p).stem.split('-')[-1])
        rows.append(('prior rebuild', g, R.if_name(g), r))
        print('prior', g, r['summary'])
    for p in sorted(glob.glob(str(HERE.parent / 'iface-original-o1' / '*.json'))):
        r = check_file(p)
        rows.append(('prior original O1', Path(p).stem, '', r))
        print('o1', Path(p).stem, r['summary'])
    for p in sorted(glob.glob(str(HERE / 'calibration' / 'antipattern-*.json'))):
        r = check_file(p)
        rows.append(('synthetic anti-pattern', Path(p).stem, '', r))
        print('anti', Path(p).stem, r['summary'])
    L = ['# uicheck calibration (generated by `uicheck.py --calibrate`)', '',
         'Real = the 28 modal panels whose drawn state equals the TSPS capture pixel for pixel, plus HPBAR_HUD 303 '
         '(live 242 state). Prior rebuilds = every `builds/iface-rebuild-*/iface-rebuild-*.json` (the v1 blind '
         'failures 648/383/303 and the v2 held-out rebuilds). Gate verdicts are from their REPORT.md files.', '',
         '| set | group | name | uicheck | FAIL/WARN findings |', '|---|---|---|---|---|']
    for kind, g, name, r in rows:
        fw = [f"{f['level']} {f['check']}: {f['msg']}" for f in r['findings'] if f['level'] != 'INFO']
        L.append(f"| {kind} | {g} | {name} | {r['summary']} | {'<br>'.join(x.replace('|', '/') for x in fw[:8]) or '-'} |")
    (d / 'CALIBRATION.md').write_text('\n'.join(L) + '\n')
    (d / 'calibration.json').write_text(json.dumps([dict(set=k, group=g, name=n, result=r) for k, g, n, r in rows],
                                                   indent=1, default=str))
    print('wrote', d / 'CALIBRATION.md')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('paths', nargs='*')
    ap.add_argument('--real', nargs='*', type=int)
    ap.add_argument('--calibrate', action='store_true')
    ap.add_argument('--json', help='write all results to this JSON')
    a = ap.parse_args()
    if a.calibrate:
        calibrate()
        return
    res = []
    for g in a.real or []:
        res.append(check_real(g))
    for p in a.paths:
        P_ = Path(p)
        files = sorted(P_.glob('*.json')) if P_.is_dir() else [P_]
        for f in files:
            try:
                spec = json.loads(f.read_text())
            except Exception:
                continue
            if not isinstance(spec, (dict, list)) or (isinstance(spec, dict) and 'components' not in spec):
                continue
            res.append(check_file(f))
    for r in res:
        show(r)
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=1, default=str))
    sys.exit(1 if any(r['fail'] for r in res) else 0)


if __name__ == '__main__':
    main()
