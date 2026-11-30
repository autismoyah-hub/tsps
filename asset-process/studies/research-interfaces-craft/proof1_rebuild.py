"""proof1_rebuild.py: Proof #1, blind/rebuild recovery. The three panels whose v1 blind rules rebuilds FAILED
(TARGET_STREAKS 648: 20.97% of pixels; GE_HISTORY 383: borders 10/19; HPBAR_HUD 303: 21.17%) are rebuilt with
osrs_ui.py ONLY (no ifkit call, no raw component, no sprite number), from the facts a v2 RULES sheet gives
(sheets/<g>-rules/sheet.md: panel size, strings, line pitch, emphasis colour names, region words such as
"thin-border box with a header band (its line at y 27)" and "light well, transparency 125").

Then: the existing gate (ifgate.gate_rebuild, cache 242, TSPS blend) against the real panel; the v1 failed rebuilds
re-gated the same way for the board; uicheck.py on all of them. Outputs in proof1/ and the proof board
render/research-interfaces-craft-proof/proof-rebuild-ab.png.

Honesty: these three panels are SEEN (training) panels of INTERFACES.md v2; v2's own self-test already rebuilt them
at 0 pixels with ifkit. What this proves is that the composable builder's DEFAULTS (Window margins, Table columns,
TabBar, BossHud) reproduce them without hand coordinates, not that rules alone generalise to unseen panels.
"""
import sys, json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import uilib as U
from uilib import R
from osrs_ui import *  # noqa
import ifgate  # noqa: E402  (research-interfaces, read-only)
import uicheck

OUT = HERE / 'proof1'
OUT.mkdir(exist_ok=True)
V1 = {648: HERE.parent / 'iface-rebuild-648' / 'iface-rebuild-648.json',
      383: HERE.parent / 'iface-rebuild-383' / 'iface-rebuild-383.json',
      303: HERE.parent / 'iface-rebuild-303' / 'iface-rebuild-303.json'}


def pick_font(text, letters_wh, line_height=0, align=1):
    """5.1: the first of p12, p11, b12, q8 whose letters (shadow included) have exactly the sheet's size."""
    for f in ('p12', 'p11', 'b12', 'q8'):
        if tuple(letters_wh) in letters_size(text, f, line_height, align=align):
            return f
    raise ValueError(f'no font gives {letters_wh} for {text!r}')


def build_648():
    # sheet: 380x133 titled steel panel; thin box with header band line at y 27 of the box; light well stripe
    # (11,70,358,23) at transparency 125; headings 'Hunter kills', 'Rogue kills'; T4 'Total: / Best streak:'
    # 68x36 letters, pitch 25, lines centred, 'Total:' light orange.
    f4 = pick_font('Total:<br>Best streak:', (68, 36), 25)
    ui = Interface(30931)
    ui.root = Window('Target World Stats', 380, 133, body=Table(
        ['', 'Hunter kills', 'Rogue kills'], header_line=27, stripes=[(30, 23, 125)],
        cells=[Label('Total:<br>Best streak:', f4, 'orange', line_height=25, emphasis={'Total:': 'light orange'}),
               None, None]))
    return ui, f4


def build_383():
    # sheet: 484x304 titled steel panel; a grey tile button 'Exchange' at (7,7,57,20), letters 46x12.
    f1 = pick_font('Exchange', (46, 12))
    ui = Interface(30932)
    ui.root = Window('Grand Exchange Trade History', 484, 304,
                     extras=[(7, 7, 57, 20, TabBar(['Exchange'], active=None, tab_w=57, tab_h=20, font=f1))])
    return ui, f1


def build_303():
    ui = Interface(30933, pane='hud')
    ui.root = BossHud([('Moss giant', 34, 60)], w=150)
    return ui, 'p11'


def gate(group, comps, tag):
    d = OUT / f'gate-{group}-{tag}'
    d.mkdir(exist_ok=True)
    v, rows, px = ifgate.gate_rebuild(group, comps, detail=True, out=d, quiet=True, board_path=d / 'board.png')
    # gate_rebuild's 'differ' is overwritten by a later count inside it; the share line is the pixel result
    px = dict(px, differ=round(px['share'] * px['area'] / 100))
    (d / 'gate.json').write_text(json.dumps(dict(verdict=v, lines=rows, pixels=px), indent=1))
    return v, rows, px


def main():
    results = {}
    cells = []
    for g, fn in ((648, build_648), (383, build_383), (303, build_303)):
        ui, fnt = fn()
        path = OUT / f'rebuild-{g}-osrs_ui.json'
        ui.save(path)
        comps, meta = U.load(path)
        v_new, rows_new, px_new = gate(g, comps, 'osrs_ui')
        old, _ = U.load(V1[g])
        v_old, rows_old, px_old = gate(g, old, 'v1-blind')
        chk_new = uicheck.check_file(path)
        chk_old = uicheck.check_file(V1[g])
        chk_real = uicheck.check_real(g)
        n = U.tsps_convert(path, OUT / f'rebuild-{g}-tsps-widgets.json')
        results[g] = dict(name=R.if_name(g), font_picked=fnt, components=len(comps), tsps_widgets=n,
                          gate_osrs_ui=dict(verdict=v_new, pixels=px_new,
                                            lines=[r for r in rows_new if r['verdict'] != 'INFO'] + [r for r in rows_new if r['verdict'] == 'INFO']),
                          gate_v1_blind=dict(verdict=v_old, pixels=px_old),
                          uicheck=dict(real=chk_real['summary'], v1_blind=chk_old['summary'], osrs_ui=chk_new['summary']),
                          uicheck_v1_findings=[f for f in chk_old['findings'] if f['level'] in ('FAIL', 'WARN')],
                          uicheck_osrs_ui_findings=[f for f in chk_new['findings'] if f['level'] in ('FAIL', 'WARN')])
        print(g, 'osrs_ui', v_new, px_new, '| v1', v_old, px_old, '| uicheck real/v1/new',
              chk_real['summary'], chk_old['summary'], chk_new['summary'])
        # board cells: real | v1 blind | osrs_ui | diff
        SR = R.real_scene(g)
        ra = SR.images()[0].astype(np.uint8)
        pr = SR.panel_rect()
        SO = R.rebuild_scene(old, SR.kind); oa = SO.images()[0].astype(np.uint8)
        SN = R.rebuild_scene(comps, SR.kind); na = SN.images()[0].astype(np.uint8)
        diff = (ra != na).any(-1)
        dv = (na * 0.35).astype(np.uint8); dv[diff] = [255, 0, 255]
        dold = (ra != oa).any(-1)
        do = (oa * 0.35).astype(np.uint8); do[dold] = [255, 0, 255]
        sc = 1 if g != 303 else 3
        cells += [(f'{g} {R.if_name(g)}: REAL\n(TSPS-exact state, iface.py)', U.crop(ra, pr, 2)),
                  (f'v1 blind rebuild: {v_old}\n{px_old["differ"]} px differ ({px_old["share"]:.2f}%)', U.crop(do, pr, 2)),
                  (f'osrs_ui rebuild: {v_new}\n{px_new["differ"]} px differ ({px_new["share"]:.3f}%)', U.crop(na, pr, 2)),
                  ('osrs_ui vs real\n(magenta = differing pixel)', U.crop(dv, pr, 2))]
        if g == 303:   # small: also 3x
            cells[-4:] = [(lab, np.kron(a, np.ones((3, 3, 1), np.uint8))) for lab, a in cells[-4:]]
    (OUT / 'results.json').write_text(json.dumps(results, indent=1, default=str))
    notes = ['Pixels: ifgate.gate_rebuild (cache 242, TSPS blend, two backgrounds, models/items excluded). Middle-left '
             'column: the v1 blind rebuild drawn with its own differences in magenta.',
             'Seen panels: INTERFACES.md v2 was revised on these three; this proves the builder defaults, not unseen '
             'generalisation (see REPORT.md). 303 shown at 3x. UNTESTED: not judged by the owner.']
    U.board(cells, U.PROOF / 'proof-rebuild-ab.png', 1, 'Proof #1: v1 blind rebuild failures recovered with '
            'osrs_ui.py only', notes=notes, cols=4)
    print('board', U.PROOF / 'proof-rebuild-ab.png')


if __name__ == '__main__':
    main()
