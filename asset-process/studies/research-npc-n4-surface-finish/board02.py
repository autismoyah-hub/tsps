"""board02.py: board-02-npc-surface-ablation.png (Study 2).  Reads data/ablation.json; renders through ablate.py.
UNTESTED."""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image
import n4lib as N
import ablate as AB
from n4board import Board, INK, DIM, OURS_C

D = json.loads((N.DATA / 'ablation.json').read_text())
V = D['variants']; R = D['refs']
DESC = {
    'A': 'shipped Vaelgor v3 (control, 0 px differ)',
    'B': 'split vertices on edges >= 45° (+2,078 v)',
    'C': 'role paint (no crush, dark s2, top light)',
    'D': 'header only: ambient 25 / contrast 20',
    'E': "brief's flat chitin: sharpest 10% flat",
    'E2': "Kragox's real use: flat glow faces (4.9%)",
    'P': 'pale accent: horns / spikes / claws L 78-90',
    'F': 'C + P + header 25/20',
    'F15': 'C + P + header 15/20',
    'FB': 'F + B split creases (non-Jagex)',
}
LAB = {'vorkath': 'REAL Vorkath', 'yama': 'REAL Yama', 'kragox': 'Kragox [Strong]'}


b = Board(2800)
b.h1('N4 · Board 02 — One boss, one variable at a time: what actually un-mattes an NPC surface (Vaelgor v3 geometry frozen)')
b.text('UNTESTED: nothing here has been judged by the owner. Every picture is the game\'s own NPC path at stand frame 0: each variant '
       'is a model file with every bone label kept, packed with Vaelgor v3\'s own stand sequence into a private cache copy. '
       '3/4 hero at 480 px native (largest side), head close-ups rendered natively at the size shown, played ~1x from W3-A\'s '
       'per-boss zoom. Vaelgor v3 was judged Clearly below for DESIGN (squat, head walled in by wings); no surface treatment '
       'fixes that, and this board does not claim to.', 22, color=DIM)

b.h2('A. 3/4 hero, 480 px native — the ten treatments beside real Vorkath, real Yama and Kragox [Strong]')
items = []
for v in AB.VKEYS:
    a = V[v]; im = a['image_hero']
    items.append((AB.shot(v, AB.HERO), [f'{v}: {DESC[v]}', f"Δpx {a['changed_px_vs_A']:,} · dead {a['dark_dead12_share']:.0%} · "
                                        f"pale {a.get('pale_area_share', 0):.0%} · p99 {im['p99']:.0f} · ≥160 {im['bright160_share']:.1%}"],
                  (120, 190, 250) if v in ('F', 'F15') else INK))
for r in AB.REFS:
    im = R[r]['image_hero']
    items.append((AB.shot(r, AB.HERO), [LAB[r], f"p99 {im['p99']:.0f} · ≥160 {im['bright160_share']:.1%} · ≤20 {im['crush20_share']:.0%}"],
                  OURS_C['Strong'] if r == 'kragox' else (200, 200, 200)))
b.grid(items, 5, (540, 540), label_h=58)

b.h2('B. Head close-ups, native (the focal zone the owner reads first)')
items = [(AB.headshot('vaelgor3', 520, v), [f'{v}: {DESC[v]}'], INK) for v in AB.VKEYS]
items += [(AB.headshot(r, 520), [LAB[r]], (200, 200, 200)) for r in AB.REFS]
b.grid(items, 5, (520, 520), label_h=34)

b.h2('C. Profile (yaw 1536, pitch 64), 480 px native')
items = [(AB.shot(v, AB.SIDE), [f'{v}: {DESC[v]}'], INK) for v in ('A', 'C', 'P', 'F', 'FB')]
b.grid(items, 5, (540, 540), label_h=34)

b.h2('D. Played size (~1x, W3-A per-boss 1x zoom, native pixels) — what survives in the arena')
items = [(AB.onex(v), [v], INK) for v in AB.VKEYS] + [(AB.onex(r), [LAB[r]], (200, 200, 200)) for r in AB.REFS]
b.grid(items, 10, (260, 220), label_h=30)

b.h2('E. Header sweep on the shipped model A (ambient, contrast as stored), 300 px native')
items = []
for k, s_ in D['sweep'].items():
    im = s_['image']
    items.append((AB.shot(k, AB.HERO, 300, 340), [f"ambient {s_['ambient']} · contrast {s_['contrast']}",
                                                   f"p50 {im['p50']:.0f} · p99 {im['p99']:.0f} · rng {im['dyn_p95_p10']:.0f}"], INK))
b.grid(items, 6, (340, 340), label_h=56)
b.text('Ambient lifts every value (p50 54 -> 65 at 30); stored contrast shrinks the light swing (range 103 -> 98 at 10/60). '
       'Neither adds edges: edge and glint shares move by less than 0.03 across the sweep.', 21, color=DIM)

b.h2('F. Measures (mesh: the assembled client mesh of each variant; picture: the 480 px 3/4 hero and the head close-up)')
hdr = ['', 'split v', 'hard edge', 'flat', 'dead ≤12', 'dark S', 'top-light r', 'pale', 'p10', 'p50', 'p99', '≥160', '≤20',
       'glint', 'edge16', 'shadow sat', 'head p99', 'head ≥160']
rows = []
for v in AB.VKEYS:
    a = V[v]; im = a['image_hero']; cl = a['image_close']
    rows.append([v, a['split_verts'], f"{a['hard_edge_len_share']:.2f}", f"{a['flat_area_share']:.2f}", f"{a['dark_dead12_share']:.2f}",
                 f"{a['S_dark']:.1f}", f"{a['wm_corr_up']:+.2f}", f"{a.get('pale_area_share', 0):.2f}", f"{im['p10']:.0f}", f"{im['p50']:.0f}",
                 f"{im['p99']:.0f}", f"{im['bright160_share']:.3f}", f"{im['crush20_share']:.3f}", f"{im['glint_line_share']:.3f}",
                 f"{im['edge_share_16']:.3f}", f"{im['sat_shadow']:.2f}", f"{cl['p99']:.0f}", f"{cl['bright160_share']:.3f}"])
for r in AB.REFS:
    im = R[r]['image_hero']
    rows.append([LAB[r][:15], '', '', '', '', '', '', '', f"{im['p10']:.0f}", f"{im['p50']:.0f}", f"{im['p99']:.0f}",
                 f"{im['bright160_share']:.3f}", f"{im['crush20_share']:.3f}", f"{im['glint_line_share']:.3f}", f"{im['edge_share_16']:.3f}",
                 f"{im['sat_shadow']:.2f}", '', ''])
b.table(hdr, rows, [170, 100, 120, 80, 120, 100, 140, 80, 70, 70, 70, 90, 90, 90, 100, 140, 120, 120], size=19)
b.text('Glint and seam lines: 7 px top-hat over 12 luma (W3-B definition, not calibrated to verdicts). Hard edge = share of '
       'edge length the client shades discontinuously (split or flat). The real band for every mesh measure is on board 01.', 19, color=DIM)

a, c, p, f, fb = V['A'], V['C'], V['P'], V['F'], V['FB']
b.h2('G. What the ablation says (UNTESTED)')
T = [
    f"1. B (split creases) does reach the screen on a single-model NPC: {V['B']['changed_px_vs_A']:,} px change, faceted creases on the cheek and wing "
    f"spars, p99 {a['image_hero']['p99']:.0f} -> {V['B']['image_hero']['p99']:.0f}. But no real boss uses it (board 01), it adds 2,078 vertices "
    "(+104%), and the split must survive every animation frame and any future multi-model build (Model::combine welds it away). Not "
    "recommended as the crispness tool.",
    f"2. E (flat chitin facets on the sharpest 10%) and E2 (Kragox's real use, flat glow) change {V['E']['changed_px_vs_A']:,} and "
    f"{V['E2']['changed_px_vs_A']:,} px and are close to invisible at 480 px: flat faces get only 2/3 of the light swing, so dark flat "
    "plates stay dark. Flat shading is a crystal effect, not a matte cure.",
    f"3. C (role paint) removes the dead black: L<=12 area {a['dark_dead12_share']:.0%} -> {c['dark_dead12_share']:.0%}, picture luma<=20 "
    f"{a['image_hero']['crush20_share']:.0%} -> {c['image_hero']['crush20_share']:.0%}, shadow saturation {a['image_hero']['sat_shadow']:.2f} -> "
    f"{c['image_hero']['sat_shadow']:.2f} (Yama {R['yama']['image_hero']['sat_shadow']:.2f}, Vorkath {R['vorkath']['image_hero']['sat_shadow']:.2f}). "
    "Alone it reads warmer and less dead but no brighter at the top.",
    f"4. P (pale accent) is the single largest crispness lever: horn, spike and claw tips now catch light. p99 {a['image_hero']['p99']:.0f} -> "
    f"{p['image_hero']['p99']:.0f}, pixels >=160 {a['image_hero']['bright160_share']:.1%} -> {p['image_hero']['bright160_share']:.1%}, glint "
    f"lines {a['image_hero']['glint_line_share']:.3f} -> {p['image_hero']['glint_line_share']:.3f} (Vorkath {R['vorkath']['image_hero']['glint_line_share']:.3f}), "
    f"from {V['P']['changed_px_vs_A']:,} changed px and no new faces.",
    f"5. D (header 25/20) brightens everything ({a['image_hero']['p50']:.0f} -> {V['D']['image_hero']['p50']:.0f} p50) without new structure. "
    f"On top of C + P it overshoots: F has {f['image_hero']['bright160_share']:.1%} of pixels >=160 against Vorkath's "
    f"{R['vorkath']['image_hero']['bright160_share']:.1%}. F15 (15/20) has {V['F15']['image_hero']['bright160_share']:.1%}.",
    "6. Recommended to test with the owner: F15 (C + P + header 15/20). It uses only mechanisms real bosses use (paint and the NPC "
    "header) and lands inside the real picture band, with no dead black. FB is the sharpest-looking column, shown to price "
    "splits, not recommended. None of these fixes Vaelgor's silhouette, the W3-A design fault.",
]
for t in T:
    b.text(t, 22); b.y += 4
w, h = b.save(N.RENDER / 'board-02-npc-surface-ablation.png')
print('board-02', w, h)
