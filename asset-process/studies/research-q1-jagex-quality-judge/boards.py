"""boards.py: the two forensic boards (UNTESTED). Not blind: every tile is named with its owner verdict.
  board-01-jagex-vs-ours-crispness-autopsy.png   the verdict ladder, Real -> Strong -> Close -> Usable -> Clearly below ->
      Rework; each subject's native 550 px hero + native 600 px close-up pasted 1:1, the owner's words where they exist, the
      panel's paint / geometry numbers and the author's visual reading.
  board-02-metric-correlation-and-sawtooth.png   mesh-level seam overlays (seams red where they turn > 60 deg, speckle
      islands magenta), crumpled-foil maps (orange), and the Spearman rho of every metric against the owner tier.
The overlay pictures are research-clean's own z-buffer view lit as the client lights it (not arena frames)."""
import sys, json, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent))
import q1lib as Q
import jagex_crispness as J
import cleanlib as cl

N = Q.R / 'native'
BG = (24, 24, 26); INK = (236, 236, 236); INK2 = (160, 166, 172); GRID = (60, 62, 66)
BLUE = (0x33, 0x8c, 0xed); ORANGE = (0xe7, 0x66, 0x24)
rows = json.loads((Q.DATA / 'panel-metrics.json').read_text())
an = json.loads((Q.DATA / 'analysis.json').read_text())
corr = json.loads((Q.DATA / 'correlations.json').read_text())['correlations']

LADDER = [('Real Jagex', ['vorkath', 'yama', 'tekton', 'sol']), ('Strong', ['kragox', 'branda_rb', 'wg3']),
          ('Close', ['kaelith2', 'wg4']), ('Usable', ['ign_ai', 'cha_ai', 'vaelgor2', 'kaelith3']),
          ('Clearly below', ['valk_n7', 'valk_n9', 'vaelgor3', 'kaelith5']), ('Rework', ['watcher1'])]
# the author's visual reading of the native close-ups (not the owner's words, not a measurement)
READ = {
    'vorkath': 'one hue family (ice cyan) + bone; spikes in rhythm; facets visible but tonally consistent',
    'yama': 'three colour masses (crimson, near-black, bone); one small hot accent at the face',
    'tekton': 'big charcoal planes; orange only inside designed shapes (visor slit, chest bars, hammer)',
    'sol': 'warm gold, colour changes follow the forms (belt, cape, shield); anatomy readable',
    'kragox': 'charcoal body; ember only at claws, eyes, stinger',
    'branda_rb': 'owner could not tell it from the real Branda (blind, 30-e)',
    'wg3': 'pale steel plates; gold trim as continuous bands; one emblem as focal point',
    'kaelith2': 'strong navy/gold silhouette; gold on edges; torso darks merge',
    'wg4': 'darker steel, gold accents as dots; blocky but clean colour borders',
    'ign_ai': 'strong silhouette and face; body near-monotone black, sparse ember',
    'cha_ai': 'big sculpt; yellow lava paint in jagged blotches on the chest',
    'vaelgor2': 'clean blue + orange stripes; blocky low-poly jaw; off-hue accent',
    'kaelith3': 'grey, low value contrast; many small planes read as busy',
    'valk_n7': 'best proportions; navy + gold camouflage over everything - no accent hierarchy, jagged borders',
    'valk_n9': 'clean straight trim, but slab/primitive forms; flat',
    'vaelgor3': 'murky brown, low contrast; ember in irregular patches; lumpy form',
    'kaelith5': 'dark busy noise of small planes; weapon reads, torso does not',
    'watcher1': 'one pale hue, lumpy forms, stuck-on features ("playdough")',
}
OWNER = {
    'valk_n7': '"best geometry ... but the paint is unusable"', 'cha_ai': '"paint is not a crisp clean implementation"',
    'ign_ai': '"significant improvement on both fronts"', 'watcher1': '"Poor details, weirdly shaped, lack of depth"',
    'kaelith5': '"clear defects ... design and appearance look terrible"', 'vaelgor3': '"an ugly npc with a bad design"',
    'kragox': '"leaps and bounds better ... can\'t confidently say jagex quality" (shared note)', 'vaelgor2': '"stronger texturing and detail ... sharper more crisp"',
    'kaelith3': '"[quoted words withheld]"', 'valk_n9': 'lost the m5 A/B to N7 (not graded)',
}


def board1():
    TW = 600; CAP = 92; GAP = 16; LBL = 230
    width = LBL + 4 * (2 * TW + GAP) + 3 * 24 + 20
    height = 90 + sum(TW + CAP + 30 for _ in LADDER) + 20
    im = Image.new('RGB', (width, height), BG); d = ImageDraw.Draw(im)
    d.text((20, 18), 'Q1 board 01: the owner-verdict ladder, native 550 px hero + native 600 px close-up (no resampling)', fill=INK, font=Q.font(34, True))
    d.text((20, 58), 'P = PAINT_DEFICIT, G = GEO_DEFICIT (z against the 6 real bosses; 0 = Jagex-typical, higher = worse); off-hue / speckle: paint disqualifier metrics (real max 0.056 / 0.025)',
           fill=INK2, font=Q.font(20))
    y = 100
    for tier, keys in LADDER:
        d.text((20, y + 10), tier, fill=INK, font=Q.font(30, True))
        d.text((20, y + 50), f'tier {Q.TIER["Real" if tier == "Real Jagex" else tier]:+d}', fill=INK2, font=Q.font(20))
        x = LBL
        for k in keys:
            im.paste(Image.open(N / f'{k}-hero550.png').convert('RGB'), (x, y))
            im.paste(Image.open(N / f'{k}-head600.png').convert('RGB'), (x + TW + GAP, y))
            r = rows[k]; fl = an['disqualifier_flags'].get(k, [])
            col = (255, 120, 120) if fl else INK
            d.text((x, y + TW + 6), f"{Q.SUBJ[k]['label']}  [{Q.SUBJ[k]['verdict']}]", fill=INK, font=Q.font(22, True))
            d.text((x, y + TW + 34), f"P {r['PAINT_DEFICIT']:+.2f}  G {r['GEO_DEFICIT']:+.2f}  off-hue {r['offhue_share']:.3f}  speckle {r['speckle_share']:.3f}  "
                   f"cleancheck {'n/a' if r['cleancheck_pass'] != r['cleancheck_pass'] else int(r['cleancheck_pass'])}/7" + ('  FLAGGED: ' + ','.join(fl) if fl else ''),
                   fill=col, font=Q.font(18))
            d.text((x, y + TW + 58), ('owner ' + OWNER[k] + ' | ' if k in OWNER else '') + 'read: ' + READ[k], fill=INK2, font=Q.font(17))
            x += 2 * TW + GAP + 24
        y += TW + CAP + 30
    out = Q.R / 'board-01-jagex-vs-ours-crispness-autopsy.png'; im.save(out, optimize=True); print(out, im.size)


def overlays(k, size=400):
    res, x = J.analyse(Q.mesh_def(k), render=False, gates=False, keep=True)
    c, g = x['c'], x['g']
    yaw, pitch = -40.0, 22.0
    lit, ids = cl.view(c, yaw=yaw, pitch=pitch, size=size, bg=BG)
    X, Y, Z, W, H = cl.frame(c, yaw, pitch, None, size, None, np.nonzero(c['drawn'])[0], 8)
    rep = np.zeros(g['P'].shape[0], int); rep[g['inv']] = np.arange(len(g['inv']))
    seam_img = Image.fromarray((lit * 0.55).astype(np.uint8)); ds = ImageDraw.Draw(seam_img)
    # visibility: an edge is drawn if a face on either side is visible in the id buffer
    vis = np.zeros(len(c['F']), bool); vis[np.unique(ids[ids >= 0])] = True
    sharp_v = set()
    for path, t in x['chains']:
        for i, a in enumerate(t):
            if a > 60: sharp_v.add(path[i + 1])
    sev = g['ev'][x['seam']]; sea, seb = g['ea'][x['seam']], g['eb'][x['seam']]
    for (a, b), fa, fb in zip(sev, sea, seb):
        if not (vis[g['keep'][fa]] or vis[g['keep'][fb]]): continue
        ia, ib = rep[a], rep[b]
        colr = (255, 70, 60) if (int(a) in sharp_v or int(b) in sharp_v) else (90, 210, 255)
        ds.line([(X[ia], Y[ia]), (X[ib], Y[ib])], fill=colr, width=1)
    sp = np.asarray(seam_img).copy()
    spk = np.zeros(len(c['F']), bool); spk[g['keep'][x['speckle']]] = True
    m = (ids >= 0) & spk[np.maximum(ids, 0)]; sp[m] = (255, 60, 230)
    crum = np.zeros(len(c['F']), bool); crum[g['keep'][x['crumple']]] = True
    cm = (lit * 0.45).astype(np.uint8); mm = (ids >= 0) & crum[np.maximum(ids, 0)]
    cm[mm] = (0.4 * lit[mm] + 0.6 * np.array([255, 150, 40])).astype(np.uint8)
    return [Image.fromarray(lit), Image.fromarray(sp), Image.fromarray(cm)]


def chart(width=1300):
    """horizontal bars of Spearman rho (our 14 bosses) per metric; blue = new Q1 metric, orange = existing gate / composite"""
    gates = {'cleancheck_pass', 'splotch', 'sliver_share', 'faces', 'gate_faces', 'cc_firm_share', 'cc_hard_over_firm'}
    comp = {'PAINT_DEFICIT', 'GEO_DEFICIT'}
    items = [(m, v['OURS14']['rho'], v['ALL20']['rho']) for m, v in corr.items() if m != 'gate_faces' and v['OURS14']['rho'] == v['OURS14']['rho']]
    items.sort(key=lambda t: -abs(t[1]))
    rowh = 30; top = 150; H = top + rowh * len(items) + 140
    im = Image.new('RGB', (width, H), BG); d = ImageDraw.Draw(im)
    d.text((20, 16), 'Spearman rho vs owner tier, our 14 bosses (bar) and all 20 (tick)', fill=INK, font=Q.font(28, True))
    d.text((20, 54), 'A-035 bar: |rho| >= 0.80. No metric reaches 0.51. Dashed: +/-0.80; dotted: +/-0.53 (p = 0.05 at n = 14).', fill=INK2, font=Q.font(19))
    d.rectangle([20, 92, 38, 110], fill=BLUE); d.text((46, 90), 'new Q1 metric', fill=INK2, font=Q.font(19))
    d.rectangle([220, 92, 238, 110], fill=ORANGE); d.text((246, 90), 'existing gate / pre-registered composite', fill=INK2, font=Q.font(19))
    d.line([(640, 101), (660, 101)], fill=INK, width=2); d.text((668, 90), 'rho on all 20 (6 real + 14 ours)', fill=INK2, font=Q.font(19))
    L = 330; R = width - 40; cx = (L + R) / 2; sx = (R - L) / 2
    for v, style in ((0.8, 'dash'), (-0.8, 'dash'), (0.53, 'dot'), (-0.53, 'dot'), (0, 'solid')):
        x = cx + v * sx
        for yy in range(top - 10, top + rowh * len(items), 6 if style != 'solid' else 1):
            if style == 'dot' and (yy // 6) % 2: continue
            d.line([(x, yy), (x, yy + (3 if style != 'solid' else 1))], fill=GRID if style != 'solid' else INK2)
    for i, (m, r14, r20) in enumerate(items):
        y = top + i * rowh
        colr = ORANGE if (m in gates or m in comp) else BLUE
        d.text((20, y + 4), m, fill=INK, font=Q.font(17))
        x1 = cx + r14 * sx
        d.rounded_rectangle([min(cx, x1), y + 6, max(cx, x1), y + rowh - 6], radius=4, fill=colr)
        if r20 == r20:
            xt = cx + r20 * sx; d.line([(xt, y + 3), (xt, y + rowh - 3)], fill=INK, width=2)
        d.text((x1 + (6 if r14 >= 0 else -54), y + 4), f'{r14:+.2f}', fill=INK2, font=Q.font(15))
    for v in (-1, -0.5, 0, 0.5, 1):
        d.text((cx + v * sx - 14, top + rowh * len(items) + 6), f'{v:+.1f}', fill=INK2, font=Q.font(16))
    lo = json.loads((Q.DATA / 'correlations.json').read_text())['loo']
    d.text((20, top + rowh * len(items) + 40), f"Leave-one-out (our 14, best-3 metrics re-picked per fold): rho {lo['ours14_top3']:+.2f}; best-1: {lo['ours14_top1']:+.2f}.",
           fill=INK, font=Q.font(19, True))
    d.text((20, top + rowh * len(items) + 70), 'Selection does not survive hold-out: the top of this list is noise at n = 14.', fill=INK2, font=Q.font(19))
    return im


def board2():
    keys = ['tekton', 'yama', 'kragox', 'wg3', 'cha_ai', 'valk_n7', 'valk_n9', 'kaelith5']
    T = 400; lab = 36
    ch = chart()
    left_w = 3 * T + 40; H = max(110 + len(keys) * (T + lab), ch.size[1] + 110)
    im = Image.new('RGB', (left_w + ch.size[0] + 30, H), BG); d = ImageDraw.Draw(im)
    d.text((20, 16), 'Q1 board 02: seams, speckles, crumpled foil (mesh level) and what correlates with the owner (nothing strongly)', fill=INK, font=Q.font(32, True))
    d.text((20, 58), 'columns: client-lit view | colour seams (dE > 12): red = turns > 60 deg, cyan = smooth; magenta = single-face colour islands | orange = crumpled-foil faces',
           fill=INK2, font=Q.font(18))
    y = 100
    for k in keys:
        r = rows[k]
        d.text((20, y + 6), f"{Q.SUBJ[k]['label']} [{Q.SUBJ[k]['verdict']}]   zigzag {r['seam_zigzag']:.2f}  speckle {r['speckle_share']:.3f}  "
               f"crumple {r['crumple_share']:.2f}  off-hue {r['offhue_share']:.3f}", fill=INK, font=Q.font(18, True))
        for i, t in enumerate(overlays(k, T)):
            t = t.crop((0, 0, min(T, t.size[0]), min(T, t.size[1])))
            im.paste(t, (20 + i * (T + 10), y + lab))
        y += T + lab
    im.paste(ch, (left_w + 10, 100))
    out = Q.R / 'board-02-metric-correlation-and-sawtooth.png'; im.save(out, optimize=True); print(out, im.size)


if __name__ == '__main__':
    which = sys.argv[1:] or ['1', '2']
    if '1' in which: board1()
    if '2' in which: board2()
