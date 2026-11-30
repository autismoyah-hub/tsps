"""w2_boards.py: the four W2-B boards -> render/research-w2b-weapons-humanoids-npcs/board-0N-*.png

usage: P w2_boards.py 1 2 3 4
All pictures are the game's own renderer (asset_npc / asset_pose); 1x panels are native pixels (shown x2 with
nearest-neighbour where marked).  Every reading on these boards is UNTESTED until the owner judges an asset built
from it.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import w2lib as L  # noqa: E402

IMG = L.IMG
BGC = (24, 22, 20)
FG = (235, 230, 220)
DIM = (170, 165, 155)
GOLD = (240, 190, 90)
RED = (240, 110, 100)
GREEN = (140, 210, 140)


def crop(im, pad=6):
    b = L.bbox(im)
    return im if b is None else L.crop_to(im, b, pad)


def fit(im, h=None, w=None, up=Image.NEAREST):
    if h and im.height != h:
        k = h / im.height
        im = im.resize((max(1, int(im.width * k)), h), up if k > 1 else Image.LANCZOS)
    if w and im.width > w:
        k = w / im.width
        im = im.resize((w, max(1, int(im.height * k))), Image.LANCZOS)
    return im


def panel(im, w, h, bg=L.BG):
    out = Image.new('RGB', (w, h), bg)
    im = fit(im, h=min(h, im.height) if im.height > h else None)
    im = fit(im, w=w)
    out.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return out


class Board:
    def __init__(self, w, title, sub):
        self.w = w; self.parts = []; self.y = 0
        self.title, self.sub = title, sub

    def add(self, im):
        self.parts.append(im)

    def text_block(self, lines, size=15, h=None, color=FG, w=None):
        h = h or (len(lines) * (size + 6) + 12)
        im = Image.new('RGB', (w or self.w, h), BGC); d = ImageDraw.Draw(im)
        y = 6
        for ln in lines:
            col = color
            if isinstance(ln, tuple):
                ln, col = ln
            L.text(d, (14, y), ln, size, col); y += size + 6
        return im

    def save(self, path):
        head = self.text_block([(self.title, GOLD)], size=26, h=44)
        sub = self.text_block([(s, DIM) for s in self.sub], size=14)
        parts = [head, sub] + self.parts
        H = sum(p.height for p in parts) + 6 * len(parts)
        out = Image.new('RGB', (self.w, H), BGC); y = 0
        for p in parts:
            out.paste(p, (0, y)); y += p.height + 6
        out.save(path)
        print('saved', path, out.size)


def row_of(tiles, w, gap=6, bg=BGC):
    H = max(t.height for t in tiles)
    out = Image.new('RGB', (w, H), bg); x = 6
    for t in tiles:
        out.paste(t, (x, 0)); x += t.width + gap
    return out


def caption(im, lines, size=12, color=FG, lh=None):
    lh = lh or size + 4
    out = Image.new('RGB', (im.width, im.height + lh * len(lines) + 6), BGC)
    out.paste(im, (0, 0)); d = ImageDraw.Draw(out)
    for i, ln in enumerate(lines):
        col = color
        if isinstance(ln, tuple):
            ln, col = ln
        L.text(d, (4, im.height + 3 + i * lh), ln, size, col)
    return out


# ------------------------------------------------------------------------------------------------ board 1
def board1():
    import w2_bosses as BB
    D = L.jload(L.DATA / 'bosses.json'); WU = L.jload(L.DATA / 'windup.json'); ann = L.jload(BB.ANN)
    keys = [s[0] for s in BB.SUBJECTS]
    TW, W = 236, 236 * 11 + 80
    bd = Board(W, 'W2-B board 01 - humanoid boss craft: 8 real humanoid bosses vs Kaelith v2 / v3 / v4',
               ['Game renderer, stand cycle 0. Rows: 3/4 at 3x | face & crown crop (front, x2, hand-annotated skull/eye/chin lines) | played 1x (native, then x3 nearest) | back (cape/mantle) | weapon mask (magenta = weapon faces) | early windup.',
                'Kaelith v2 = classic NPC 16420, v3 = 16450, v4 = 16460, each from the private cache it was judged in. Every reading is UNTESTED; owner verdicts: v2 better than v4, v3 Usable, v4 model "[quoted words withheld]" (motion "Yes").'])
    lab = lambda k: D[k]['label'].replace('OURS ', 'OURS ')
    # row A: 3/4 at 3x
    tiles = []
    for k in keys:
        im = panel(crop(Image.open(BB.OUT / f'{k}_q34.png')), TW - 6, 330)
        col = GOLD if k.startswith('kaelith') else FG
        tiles.append(caption(im, [(lab(k)[:30], col)], 12))
    bd.add(bd.text_block([('A. 3/4 at 3x (each fitted to its own cell)', GOLD)], 15, 26)); bd.add(row_of(tiles, W))
    # row B: face crops with lines
    tiles = []
    for k in keys:
        a = ann[k]; pim = Image.open(BB.OUT / f'{k}_front.png'); b = L.bbox(pim); H = b[3] - b[1]
        rowf = lambda f: int(round(b[3] - H * f / 100))
        x0, x1 = int(a['face_x'][0] * 420), int(a['face_x'][1] * 420)
        fw = max(x1 - x0, 8); cx = (x0 + x1) // 2
        y0 = rowf(a['crown_top']) - 4; y1 = rowf(a['chin']) + (rowf(a['chin']) - rowf(a['skull']))
        c = pim.crop((max(0, cx - 3 * fw), max(0, y0), min(420, cx + 3 * fw), min(480, y1))).copy()
        d = ImageDraw.Draw(c); ox, oy = max(0, cx - 3 * fw), max(0, y0)
        for f, colr in ((a['skull'], (90, 200, 255)), (a['eye'], (255, 230, 90)), (a['chin'], (255, 120, 120))):
            yy = rowf(f) - oy; d.line([(0, yy), (6, yy)], fill=colr); d.line([(c.width - 6, yy), (c.width, yy)], fill=colr)
        d.rectangle([x0 - ox, rowf(a['skull']) - oy, x1 - ox, rowf(a['chin']) - oy], outline=(255, 255, 255))
        c = panel(fit(c, h=min(300, c.height * 2)), TW - 6, 300)
        r = D[k]
        tiles.append(caption(c, [f"head/body {r['head_over_body']:.2f}  crown/head {r['crown_over_head']:.1f}",
                                 f"crown px / face px {r['crown_px_over_face_px']:.1f}",
                                 (f"face - frame L* {r['face_minus_frame_L']:+.0f}", GREEN if r['face_minus_frame_L'] >= 5 or r['face_minus_frame_L'] <= -5 else RED),
                                 f"eye contrast {r['eye_contrast_p95']:.0f}  face@1x {r['face_h_px_1x_q34']:.0f}px"], 12))
    bd.add(bd.text_block([('B. Face & crown (front, x2). Lines: blue skull top, yellow eye line, red chin; white box = face. Green = face separated from its frame by >= 5 L*.', GOLD)], 15, 26))
    bd.add(row_of(tiles, W))
    # row C: 1x
    tiles = []
    for k in keys:
        im = Image.open(BB.OUT / f'{k}_q34_1x.png'); c = crop(im, 3)
        both = Image.new('RGB', (TW - 6, 210), L.BG)
        both.paste(c, (4, 210 - c.height - 4))
        big = fit(c, h=min(200, c.height * 3)); both.paste(fit(big, w=TW - 16 - c.width), (c.width + 10, 210 - min(big.height, 206) - 2))
        tiles.append(caption(both, [f"stand {D[k]['stand_h_px_1x_q34']} px tall at 1x"], 12))
    bd.add(bd.text_block([('C. Played size: native 1x (left, true pixels, shared camera 0.26 px/unit) and the same pixels x3 nearest (right)', GOLD)], 15, 26))
    bd.add(row_of(tiles, W))
    # row D: back
    tiles = []
    for k in keys:
        im = panel(crop(Image.open(BB.OUT / f'{k}_back.png')), TW - 6, 300)
        bp = D[k]['back_panel']; fp = D[k]['front_panel']
        tiles.append(caption(im, [f"back: hue fam {bp['hue_fam'][0]}  stripes {bp['period'] or 0:.2f}",
                                  f"back L* p10-90 {bp['L_p10_p90'][0]:.0f}-{bp['L_p10_p90'][1]:.0f} dark {bp['dark_share_L20']:.2f}",
                                  f"front panel stripes {fp['period'] or 0:.2f} anis {fp['anis'] or 0:.1f}"], 12))
    bd.add(bd.text_block([('D. Back view (cape / mantle / back plate). "stripes" = strongest regular column rhythm (autocorrelation 0-1); "anis" = horizontal / vertical gradient energy', GOLD)], 15, 26))
    bd.add(row_of(tiles, W))
    # row E: weapon masks
    tiles = []
    for k in keys:
        p = BB.OUT / f'{k}_q34_wmask.png'
        if not p.exists():
            im = Image.new('RGB', (TW - 6, 260), L.BG); cap = ['no held weapon']
        else:
            lit = Image.open(BB.OUT / f'{k}_q34.png'); wm = np.asarray(Image.open(p)).astype(int)
            m = (wm[..., 0] > 200) & (wm[..., 1] < 80) & (wm[..., 2] > 150)
            a = np.asarray(lit).copy(); edge = m & ~np.roll(m, 1, 0) | m & ~np.roll(m, 1, 1)
            a[edge] = (255, 0, 255)
            im = panel(crop(Image.fromarray(a.astype(np.uint8))), TW - 6, 260)
            w = D[k]['weapon_q34']
            cap = [(f"weapon-ring dL* {w['dL']:+.0f}  dE {w['dE']:.0f}", GREEN if w['dE'] >= 20 else RED),
                   f"weapon L* p10-90 {w['weapon_L_p10_p90'][0]:.0f}-{w['weapon_L_p10_p90'][1]:.0f}",
                   f"on background {w['against_background']:.2f}  share {w['share_of_figure']:.2f}"]
            if k == 'eldric':
                cap[0] = ('low confidence: translucent ice', DIM)
        tiles.append(caption(im, cap, 12))
    bd.add(bd.text_block([('E. Weapon vs body at the 3/4 view: magenta outline = the weapon faces (part or bone group); dL*/dE = weapon median vs the body pixels within 10 px. Green dE >= 20.', GOLD)], 15, 26))
    bd.add(row_of(tiles, W))
    # row F: windup strips
    bd.add(bd.text_block([('F. Early windup, cycles 0 2 4 6 8 10 12 14 of each attack (3/4 view, 2x played size). Right: first cycle at which every pair of the boss\'s attacks differs by 1-IoU >= 0.25.', GOLD)], 15, 26))
    for k, names in (('sol', ['melee', 'grapple', 'shieldslam']), ('akkha', ['melee', 'ranged', 'magic']),
                     ('vardorvis', ['melee', 'dash']), ('kaelith4', ['cleave', 'nova'])):
        for n in names:
            s = Image.open(IMG / 'windup' / f'{k}_{n}.png')
            cells = [crop(s.crop((i * 300, 0, (i + 1) * 300, 300)), 2) for i in range(8)]
            cells = [panel(c, 150, 150) for c in cells]
            strip = row_of(cells, 8 * 156 + 12)
            wd = WU[k]['attacks'][n]
            info = bd.text_block([(f"{WU[k]['label'][:26]} - {n} (seq {wd['seq']} {wd['name'][:34]})", GOLD if k.startswith('kaelith') else FG),
                                  f"1-IoU vs stand by cycle 0..14: {' '.join(f'{x:.2f}' for x in wd['vs_stand'][:15:2])}",
                                  f"height vs stand: {' '.join(f'{x:.2f}' for x in wd['h_rel'][:15:2])}",
                                  f"all attack pairs distinct from cycle: {WU[k]['first_cycle_all_pairs_distinct']}"], 13, 150, w=W - strip.width - 12)
            rowim = Image.new('RGB', (W, 156), BGC); rowim.paste(strip, (0, 0)); rowim.paste(info, (strip.width + 6, 0))
            bd.add(rowim)
    # summary table
    lines = [('Summary (data/bosses.json, data/windup.json). Paint from surface_audit on the packed mesh.', GOLD),
             'key          faces col  tpf  micro  clash deep<=15 dark16-32 | head/body crown/head face-frame eye | weapon dE | pairs distinct@c']
    for k in keys:
        r = D[k]; p = r['paint']; w = r.get('weapon_q34')
        lines.append((f"{k:12s} {p['faces']:5d} {p['n_col']:3d} {p['tones_per_fam']:4.1f}  {p['boundary_micro_share']:.2f}   {p['clash_mass']:.2f}   "
                      f"{p['val_deep<=15']:.2f}     {p['val_dark16-32']:.2f}     |  {r['head_over_body']:.2f}      {r['crown_over_head']:.1f}      "
                      f"{r['face_minus_frame_L']:+5.0f}    {r['eye_contrast_p95']:3.0f} |  {('%4.0f' % w['dE']) if w else '   -'}     | "
                      f"{WU[k]['first_cycle_all_pairs_distinct']}", GOLD if k.startswith('kaelith') else FG))
    bd.add(bd.text_block(lines, 14))
    bd.save(L.RENDER / 'board-01-humanoid-boss-craft.png')


# ------------------------------------------------------------------------------------------------ board 2
def board2():
    WJ = L.jload(L.DATA / 'weapons.json')
    W = 7 * 266 + 20
    bd = Board(W, 'W2-B board 02 - endgame 2H melee, shields / off-hands, powered staves / wands, crossbows / thrown (30 real items)',
               ['Player figure wearing the real item, the weapon\'s own stand sequence cycle 0, 3/4 view (yaw 1792, pitch 150). Facts from the worn male model (revision 239): faces, vertex labels, face priorities, colours / tones-per-family, translucent share.',
                'fwd = share of the item\'s depth in front of the gripping hand at the attack\'s mid frame (camera independent; a rear-fire fault shows as fwd < 0.3 on a crossbow / bow at release). Every reading UNTESTED.'])
    groups = ['2h', '1h', 'shield', 'bulwark', 'staff', 'ranged']
    tiles = []
    for r in sorted(WJ, key=lambda r: groups.index(r['group'])):
        s = Image.open(IMG / 'weapons' / f"{r['id']}_stand8.png")
        im = panel(crop(s.crop((7 * 220, 0, 8 * 220, 300))), 260, 250)
        p = r['paint']; mid = r['motion'].get('attack', {}).get('rows', [])
        fwd = mid[len(mid) // 2]['forward_share'] if mid else None
        lab = ','.join(str(x) for x in r['labels']['vertex']); pr = ','.join(str(x) for x in r['priorities'])
        tiles.append(caption(im, [(f"{r['short'][:26]}", GOLD), f"{r['group']}  faces {r['worn']['faces']}  L {r['worn']['length']:.0f}u",
                                  f"labels {lab[:18]}  prio {pr}", f"col {p['n_col']}  tpf {p['tones_per_fam']:.1f}  micro {p['micro'] or 0:.2f}",
                                  f"alpha {r['alpha_share']:.2f}  atk {r['attack']}  fwd {('%.2f' % fwd) if fwd is not None else '-'}"], 12))
    for i in range(0, len(tiles), 7):
        bd.add(row_of(tiles[i:i + 7], W))
    # 8-yaw fire / cast / block frames
    bd.add(bd.text_block([('8-yaw check at the attack / block mid frame (yaw 0 front ... 1792): ranged items must point away from the body at every yaw; shields stay outboard of the left arm', GOLD)], 15, 26))
    for iid in (26374, 21012, 27655, 12926, 20997, 27275, 22323, 27251, 12817, 22322):
        p = IMG / 'weapons' / f'{iid}_attack8.png'
        if not p.exists():
            continue
        s = Image.open(p); cells = [panel(crop(s.crop((i * 220, 0, (i + 1) * 220, 300)), 3), 200, 200) for i in range(8)]
        r = next(x for x in WJ if x['id'] == iid)
        info = bd.text_block([(r['short'], GOLD), f"seq {r['attack']}", r['attack_name'][:26]], 13, 200, w=W - 8 * 206 - 12)
        rowim = Image.new('RGB', (W, 200), BGC); rowim.paste(row_of(cells, 8 * 206 + 6), (0, 0)); rowim.paste(info, (8 * 206 + 6, 0))
        bd.add(rowim)
    bd.add(bd.text_block([('2H attack keyframes (6 evenly spaced frames, 3/4 view)', GOLD)], 15, 26))
    for iid in (22325, 28338, 29796, 21003, 11802, 27021, 21015):
        p = IMG / 'weapons' / f'{iid}_attack.png'
        if not p.exists():
            continue
        s = Image.open(p); n = s.width // 220
        cells = [panel(crop(s.crop((i * 220, 0, (i + 1) * 220, 300)), 3), 220, 210) for i in range(n)]
        r = next(x for x in WJ if x['id'] == iid)
        rows = r['motion']['attack']['rows']
        info = bd.text_block([(r['short'], GOLD), f"seq {r['attack']} {r['attack_name'][:22]}", f"{r['motion']['attack']['total_cycles']} cycles",
                              'fwd ' + ' '.join(f"{x['forward_share']:.2f}" for x in rows),
                              'top over head ' + ' '.join(f"{x['top_over_head']:+.0f}" for x in rows)], 13, 210, w=W - n * 226 - 12)
        rowim = Image.new('RGB', (W, 210), BGC); rowim.paste(row_of(cells, n * 226 + 6), (0, 0)); rowim.paste(info, (n * 226 + 6, 0))
        bd.add(rowim)
    bd.save(L.RENDER / 'board-02-weapons-shields-staves-xbows.png')


# ------------------------------------------------------------------------------------------------ board 3
def board3():
    F = L.jload(L.DATA / 'npc-faces.json'); P = L.jload(L.DATA / 'pets.json')
    W = 2200
    bd = Board(W, 'W2-B board 03 - modern humanoid NPC faces and boss pets at 1x',
               ['Top: modern quest NPCs (chathead model front | body head close | body 3/4 at 2x played). Topology of the chathead: shells after welding; eye_in_main = share of eye/brow paint inside the main skin shell; bump = feature protrusion / feature diameter.',
                'Middle: the owner\'s creature references (Minotaur, Tekton) and our Stone Watcher III ("[quoted words withheld]") / IV, head close. Bottom: 18 boss / pet pairs at the SAME 1x camera (0.26 px/unit) and the pet at 4x. UNTESTED.'])
    tiles = []
    for k, r in F.items():
        if 'heads' not in r:
            continue
        a = panel(crop(Image.open(IMG / 'npcs' / f'{k}_chat.png')), 140, 150)
        b = panel(crop(Image.open(IMG / 'npcs' / f'{k}_headzone.png')), 140, 150)
        c = panel(crop(Image.open(IMG / 'npcs' / f'{k}_body2x.png')), 70, 150)
        t = Image.new('RGB', (360, 150), BGC); t.paste(a, (0, 0)); t.paste(b, (145, 0)); t.paste(c, (290, 0))
        th = r['chathead']
        tiles.append(caption(t, [(f"{r['label'][:30]} ({r['origin']})", GOLD),
                                 f"chathead {th['faces']} f, shells {th['shells']} (minor area {th['minor_area_share']:.3f}), open/100 {th['open_edges_per100']:.0f}",
                                 f"eye_in_main {th['eye_in_main'] if th['eye_in_main'] is None else round(th['eye_in_main'], 2)}  bump med {th['patches']['bump_ratio_median'] or 0:.2f}  dL {th['patches']['dL_median'] or 0:.0f}"], 12))
    for i in range(0, len(tiles), 6):
        bd.add(row_of(tiles[i:i + 6], W))
    tiles = []
    for k in ('minotaur', 'tekton', 'watcher3', 'watcher4'):
        im = panel(Image.open(IMG / 'npcs' / f'{k}_close.png'), 300, 260)
        z = F[k]['body_head_zone']
        tiles.append(caption(im, [(F[k]['label'][:40], GOLD if k.startswith('watcher') else FG),
                                  f"head zone {z['faces']} f, shells {z['shells']}, eye_in_main {z['eye_in_main']:.2f}",
                                  f"feature patches {z['patches']['n']}, bump med {z['patches']['bump_ratio_median']:.2f} max {z['patches']['bump_ratio_max']:.2f}",
                                  f"feature-ring paint dL {z['patches']['dL_median']:.0f}, colours {z['colours']}"], 12))
    bd.add(bd.text_block([('Creature heads (close 3/4). Measured: our Watcher eyes / nostrils are welded INTO the skin (1 main shell, eye_in_main 1.0) and protrude LESS than the real ones - the "stuck-on" read is not a topology fault (see NPCS-PETS doc).', GOLD)], 15, 26))
    bd.add(row_of(tiles, W))
    bd.add(bd.text_block([('Boss / pet pairs. Left: boss and pet at the same 1x camera (native pixels). Right: pet at 4x. reuse = how the pet mesh relates to the boss mesh; exag = (pet height / boss height) / (pet tiles / boss tiles).', GOLD)], 15, 26))
    tiles = []
    for r in P:
        bi = crop(Image.open(IMG / 'npcs' / f"pet_{r['pet']}_boss_1x.png"), 2)
        pi = crop(Image.open(IMG / 'npcs' / f"pet_{r['pet']}_pet_1x.png"), 2)
        p4 = crop(Image.open(IMG / 'npcs' / f"pet_{r['pet']}_pet_4x.png"), 2)
        t = Image.new('RGB', (360, 170), L.BG)
        bi = fit(bi, h=min(bi.height, 165)); t.paste(bi, (2, 168 - bi.height))
        t.paste(pi, (bi.width + 6, 168 - pi.height))
        p4 = fit(p4, h=min(p4.height, 165)); p4 = fit(p4, w=360 - bi.width - pi.width - 14)
        t.paste(p4, (360 - p4.width - 2, 168 - p4.height))
        tiles.append(caption(t, [(r['label'][:42], GOLD), f"{r['reuse']}  tris {r['boss_tris']}->{r['pet_tris']} ({r['tri_ratio']:.2f})",
                                 f"scale {r['boss_scale'][0]}->{r['pet_scale'][0]}  tiles {r['boss_size']}->{r['pet_size']}  exag {r['exaggeration']:.2f}  pet {r['pet_h_px_1x']:.0f}px"], 12))
    for i in range(0, len(tiles), 6):
        bd.add(row_of(tiles[i:i + 6], W))
    bd.save(L.RENDER / 'board-03-modern-npcs-and-boss-pets.png')


# ------------------------------------------------------------------------------------------------ board 4
def sparkline(vals, w, h, color=GOLD, mark=None):
    im = Image.new('RGB', (w, h), (34, 31, 28)); d = ImageDraw.Draw(im)
    if not vals:
        return im
    m = max(max(vals), 1e-6)
    pts = [(int(i * (w - 4) / max(len(vals) - 1, 1)) + 2, h - 3 - int((v / m) * (h - 8))) for i, v in enumerate(vals)]
    d.line(pts, fill=color, width=2)
    if mark is not None:
        x = pts[mark][0]; d.line([(x, 0), (x, h)], fill=RED)
    return im


def board4():
    S = L.jload(L.DATA / 'specs.json'); C = L.jload(L.DATA / 'chatheads.json')
    W = 8 * 170 + 640
    bd = Board(W, 'W2-B board 04 - player special attacks and talking dialogue chatheads',
               ['Specials: the player sequence at 8 evenly spaced cycles (3/4, close), the paired spotanim\'s own model + sequence at 6 frames, and the weapon-label speed per frame (units / cycle; red = peak).',
                'Chatheads: talking sequence CHATNEU1 588 frames 0 1 3 5 7 9 and CHATANG1 614 frames 0 2 (front). Label table from chathead skeleton 82. UNTESTED.'])
    for k, r in S.items():
        s = Image.open(IMG / 'specs' / f'{k}_strip.png')
        cells = [panel(crop(s.crop((i * 200, 0, (i + 1) * 200, 260)), 3), 164, 190) for i in range(8)]
        strip = row_of(cells, 8 * 170 + 6)
        sp = [x.get(f"v{r['tracked_weapon_label']}", 0) for x in r['speeds']]
        pk = int(np.argmax(sp)) if sp else None
        right = Image.new('RGB', (W - strip.width, 190), BGC); d = ImageDraw.Draw(right)
        L.text(d, (6, 2), r['label'][:48], 14, GOLD)
        L.text(d, (6, 22), f"seq {r['seq']} {r['seq_name'][:30]}: {r['frames']} frames, {r['total_cycles']} cycles", 12, FG)
        L.text(d, (6, 38), f"peak weapon speed {r['peak']['weapon_speed']:.0f} u/c at cycle {r['peak']['cycle']} ({(r['peak_share_of_total'] or 0) * 100:.0f}% in)", 12, FG)
        L.text(d, (6, 54), f"holds <1 u/c: {len(r['hold_cycles'])}   last frame vs stand: " + ' '.join(f"{a}:{b:.0f}" for a, b in r['return_distance_to_stand'].items()), 12, FG)
        sps = ', '.join(f"{c['id']} (model {c['model']}, seq {c['sequence']}, {c['sequence_cycles']}c)" for c in r['casters'])
        L.text(d, (6, 70), ('spot ' + sps)[:80] if sps else (r['note'][:84] or 'no caster spotanim'), 12, DIM)
        right.paste(sparkline(sp, 300, 50, mark=pk), (6, 90))
        for j, c in enumerate(r['casters'][:1] + ([r['target']] if r['target'] else [])):
            p = IMG / 'specs' / f"spot{c['id']}_strip.png"
            if p.exists():
                ss = Image.open(p); n = ss.width // 200
                sc = [panel(crop(ss.crop((i * 200, 0, (i + 1) * 200, 200)), 2), 46, 46) for i in range(n)]
                right.paste(row_of(sc, n * 50 + 6, bg=BGC), (316 + j * 0, 90 + j * 48))
        rowim = Image.new('RGB', (W, 190), BGC); rowim.paste(strip, (0, 0)); rowim.paste(right, (strip.width, 0))
        bd.add(rowim)
    bd.add(bd.text_block([('Talking chatheads', GOLD)], 16, 28))
    for k, r in C['subjects'].items():
        s = Image.open(IMG / 'specs' / f'chat_{k}.png')
        cells = [panel(crop(s.crop((i * 200, 0, (i + 1) * 200, 200)), 2), 160, 160) for i in range(8)]
        strip = row_of(cells, 8 * 166 + 6)
        lab = ' '.join(f"{a}:{b}" for a, b in sorted(r['vertex_labels'].items(), key=lambda t: int(t[0])))
        info = bd.text_block([(r['label'], GOLD), f"{r['faces']} faces; {len(r['vertex_labels'])} vertex labels",
                              lab[:70], lab[70:140], f"talk 588 changed px by band (brow/eyes/jaw): {r['talk_588_changed_px_max_by_band']}",
                              (f"chathead width / body head width {r['chathead_over_body_head_width']:.1f}" if 'chathead_over_body_head_width' in r else 'item head model')],
                             12, 160, w=W - strip.width - 8)
        rowim = Image.new('RGB', (W, 160), BGC); rowim.paste(strip, (0, 0)); rowim.paste(info, (strip.width + 4, 0))
        bd.add(rowim)
    seqs = C['sequences']
    lines = [('Talking sequences (cache): id name frames cycles loop-from', GOLD)]
    for i in range(0, len(seqs), 4):
        lines.append('   '.join(f"{s['id']} {s['name'][:10]:10s} {s['frames']:2d}f {s['total']:3d}c lp{s['loop']:3d}" for s in seqs[i:i + 4]))
    bd.add(bd.text_block(lines, 13))
    bd.save(L.RENDER / 'board-04-player-specs-and-talking-heads.png')


if __name__ == '__main__':
    for a in sys.argv[1:]:
        globals()[f'board{a}']()
