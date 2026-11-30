"""proof2_eclipse.py: Proof #2, two ORIGINAL interfaces for the Eclipse Sanctum encounter, built with osrs_ui.py only,
checked with uicheck.py (and the existing ifgate.py original checks), drawn by the exact renderer beside real Jagex
interfaces, converted for TSPS. UNTESTED: not judged by the owner.

(a) Eclipse Sanctum boss HUD: Kaelith + Vaelgor HP bars (303's block, stacked), a Solar Charge meter (413's meter
    grammar, with an icon badge), a phase/timer footer. Beside: HPBAR_HUD 303 (live 242 state, TSPS-exact),
    INFERNO_HP_HUD 596 and NIGHTMARE_TOTEMS 413 (static cache 239 state; 413's fade-in transparency forced to 0 so it
    can be seen).
(b) Eclipse Sanctum reward chest: a 260x220 titled steel window (CoX's size), a 5x2 item grid at the inventory pitch,
    a total-value line, and the chest icon buttons where CoX/ToA/ToB put them. Beside: RAIDS_REWARDS 539,
    TOA_CHESTS 771, TOB_CHESTS 23 (TSPS-exact; iface.py does not draw models, and their item layers are empty in the
    captured state). Loot icons are drawn by the client's own icon function; the items are real-game STAND-INS (no
    Eclipse Sanctum items exist yet).
"""
import sys, json, copy
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import uilib as U
from uilib import R, C, iface
from osrs_ui import *  # noqa
import uicheck
import ifgate  # noqa: E402

OUT = HERE / 'proof2'
OUT.mkdir(exist_ok=True)
SUN_BADGE = 43     # a cache spell icon (a bright orb); a choice, not a measured HUD convention
LOOT = [(1004, 184250), (565, 420), (560, 600), (3999, 1200), (537, 35), (2364, 12), (1516, 250), (1392, 20),
        (1631, 1), (11286, 1)]   # icon ids (1004 = the coins stack picture, 3999 = the scales stack picture); stand-ins
STACK = {1004, 565, 560, 3999, 537, 2364, 1516, 1392}


def hud(state):
    ui = Interface(30940, pane='hud')
    if state == 'idle':
        ui.root = BossHud([('Kaelith', 900, 900), ('Vaelgor', 900, 900)], meters=[('Solar Charge', 0, 10, SUN_BADGE)],
                          footer=('Phase I', '0:00'), w=180)
    elif state == 'mid':
        ui.root = BossHud([('Kaelith', 612, 900), ('Vaelgor', 388, 900)], meters=[('Solar Charge', 7, 10, SUN_BADGE)],
                          footer=('Phase II', '0:42'), w=180)
    else:  # low: one boss down
        ui.root = BossHud([('Kaelith', 96, 900), ('Vaelgor', 0, 900)], meters=[('Solar Charge', 10, 10, SUN_BADGE)],
                          footer=('Eclipse', '1:57'), w=180)
    return ui


def chest(with_items=True):
    ui = Interface(30941)
    ui.root = Window('Eclipse Sanctum', 260, 220, body=VStack([
        ItemGrid(5, 2, items=LOOT if with_items else [], stackable=STACK),
        Label('Total Value: 2,148,350 coins', 'p12', 'white'),
        Spacer(flex=1),
        HStack([IconButton('bin'), Spacer(flex=1), IconButton('coins'), IconButton('sack')], gap=4, layer=False),
    ], gap=4, cross='stretch'))
    return ui


def bbox(rgb, bg=(0x29, 0x25, 0x1f)):
    ys, xs = np.nonzero((rgb != np.array(bg)).any(-1))
    return [int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)]


def up(a, k):
    return np.kron(a, np.ones((k, k, 1), np.uint8))


def static_hud(group, force_visible=False):
    cache = C.Cache(C.CACHE_239)
    widgets = C.load_interface(cache, group)
    if force_visible:
        widgets = copy.deepcopy(widgets)
        for w in widgets:
            if w['kind'] in (3, 5) and w['transparency'] == 255:
                w['transparency'] = 0
    ras, _ = iface.render(cache, widgets, (765, 503), 0xff29251f)
    a = ras.rgb().astype(np.uint8)
    return U.crop(a, bbox(a), 2)


def main():
    res = {}
    # ---------------- (a) HUD
    hud_cells = []
    rgb303, S303 = U.real_rgb(303)
    hud_cells.append(('REAL 303 HPBAR_HUD\nlive 242 state, TSPS-exact', up(U.crop(rgb303, S303.panel_rect(), 2), 3)))
    hud_cells.append(('REAL 596 INFERNO_HP_HUD\nstatic cache 239 (placeholder value)', up(static_hud(596), 3)))
    hud_cells.append(('REAL 413 NIGHTMARE_TOTEMS\nstatic 239, fade-in forced visible', up(static_hud(413, True), 3)))
    for st in ('idle', 'mid', 'low'):
        ui = hud(st)
        p = OUT / f'eclipse-hud-{st}.json'
        ui.save(p)
        rgb, S = U.render(ui.kit.comps, 'hud')
        chk = uicheck.check_file(p)
        comps, meta = U.load(p)
        gv, grows = ifgate.gate_original(comps, True, quiet=True)
        n = U.tsps_convert(p, OUT / f'eclipse-hud-{st}-tsps-widgets.json')
        res[f'hud-{st}'] = dict(uicheck=chk['summary'], uicheck_findings=chk['findings'], ifgate_original=gv,
                                ifgate_lines=grows, components=len(comps), tsps_widgets=n, drawn=S.panel_rect())
        print('hud', st, chk['summary'], 'ifgate original', gv, S.panel_rect())
        hud_cells.append((f'OURS Eclipse HUD ({st})\nuicheck {chk["summary"].split(",")[0]}',
                          up(U.crop(rgb, S.panel_rect(), 2), 3)))
    # ---------------- (b) chest
    chest_cells, cells1x = [], []
    for g in (539, 771, 23):
        rgb, S = U.real_rgb(g)
        chest_cells.append((f'REAL {g} {R.if_name(g)}\n(models/items not drawn by iface.py)',
                            up(U.crop(rgb, S.panel_rect(), 2), 2)))
        if g == 539:
            cells1x.append((f'REAL {g} in the 512x334 modal (1x)', rgb))
    for with_items in (False, True):
        ui = chest(with_items)
        tag = 'loot' if with_items else 'empty'
        p = OUT / f'eclipse-chest-{tag}.json'
        ui.save(p)
        rgb, S = U.render(ui.kit.comps, 'modal', ui.items)
        chk = uicheck.check_file(p)
        comps, meta = U.load(p)
        gv, grows = ifgate.gate_original(comps, False, quiet=True, grids=meta.get('grids'))
        n = U.tsps_convert(p, OUT / f'eclipse-chest-{tag}-tsps-widgets.json')
        res[f'chest-{tag}'] = dict(uicheck=chk['summary'], uicheck_findings=chk['findings'], ifgate_original=gv,
                                   ifgate_lines=grows, components=len(comps), tsps_widgets=n, drawn=S.panel_rect())
        print('chest', tag, chk['summary'], 'ifgate original', gv, S.panel_rect())
        lab = 'OURS Eclipse Sanctum chest' + (' + loot\n(icons: client icon function; stand-in items)' if with_items
                                               else ' (empty)\nas the real ones are drawn')
        chest_cells.append((f'{lab}\nuicheck {chk["summary"].split(",")[0]}' if not with_items else lab,
                            up(U.crop(rgb, S.panel_rect(), 2), 2)))
        if with_items:
            cells1x.append(('OURS in the 512x334 modal (1x)', rgb))
            Image = __import__('PIL.Image', fromlist=['Image'])
            Image.fromarray(rgb).save(OUT / 'eclipse-chest-loot-pane.png')
    (OUT / 'results.json').write_text(json.dumps(res, indent=1, default=str))
    notes = ['Drawn by research-interfaces/iface.py (cache 242, TSPS blend). HUDs at 3x, chests at 2x (nearest). '
             'Real chests show no chest model and no items: iface.py does not draw models, items are server-filled.',
             'Our loot icons come from research_items.exe icons (the client\'s item_icon.rs), stack numbers as '
             'item_icon.rs draws them. Stand-in items. UNTESTED: none of this has been judged by the owner.']
    U.board(hud_cells, OUT / '_hud.png', 1, cols=6)
    U.board(chest_cells, OUT / '_chest.png', 1, cols=5)
    from PIL import Image
    a = Image.open(OUT / '_hud.png'); b = Image.open(OUT / '_chest.png')
    W = max(a.width, b.width)
    title_board = Image.new('RGB', (W, a.height + b.height), (24, 22, 20))
    title_board.paste(a, (0, 0)); title_board.paste(b, (0, a.height))
    tmp = OUT / '_both.png'
    title_board.save(tmp)
    U.board([('', np.asarray(title_board))], U.PROOF / 'proof-eclipse-sanctum-ui.png', 1,
            'Proof #2: Eclipse Sanctum boss HUD and reward chest (osrs_ui.py) beside real Jagex interfaces',
            notes=notes)
    U.board(cells1x, U.PROOF / 'proof-eclipse-sanctum-ui-1x.png', 1, 'Proof #2 at play size: real CoX chest pane '
            'and ours, 1x', notes=['1x, nearest: the size the owner sees in the fixed-mode client.'])
    for f in ('_hud.png', '_chest.png', '_both.png'):
        (OUT / f).unlink()
    print('boards written')


if __name__ == '__main__':
    main()
