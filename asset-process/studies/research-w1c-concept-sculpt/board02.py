"""board02.py: D0.5 board. Real Jagex priority / inlay craft (83 models) + the two pixel-checked rebuild proofs.
P -I board02.py   (needs data/priority-inlay.json, data/inlay-rebuild.json, work/pr/rb-*-row.npy)"""
import json, math, sys, collections
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pr_common as C
import concept_check as CC

F = CC.font
OUTP = HERE.parents[1] / 'render/research-w1c-concept-sculpt/board-02-priority-inlay-craft.png'
PRIO_RGB = {0: (40, 40, 160), 1: (60, 90, 200), 2: (40, 150, 200), 3: (40, 180, 120), 4: (120, 190, 60), 5: (200, 200, 50),
            6: (230, 150, 40), 7: (230, 90, 40), 8: (210, 40, 60), 9: (180, 40, 160), 10: (240, 240, 240), 11: (255, 120, 220)}


def rgb_to_hsl16(rgb):
    import colorsys
    r, g, b = [c / 255 for c in rgb]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return C.hsl16(int(h * 63) & 63, min(7, int(s * 8)), min(127, int(l * 127)))


def classify(g):
    """per-face construction map: accent clusters by INLAID-FLUSH / INLAID-BEVEL / SHELL, collar faces, body."""
    V = np.array(g['vertices'], float); Fa = np.array(g['faces']); H = np.array([C.PF.hsl(c) for c in g['colors']])
    L, S = H[:, 2], H[:, 1]
    N, area = C.PF.tri_normals(V, Fa)
    bodyL = float(np.median(L))
    acc = (L >= max(bodyL + 25, 62)) | ((S >= 5) & (L >= max(bodyL + 10, 40)))
    adj = C.PF.face_adjacency(Fa)
    nb = collections.defaultdict(set)
    for fl in adj.values():
        for i in fl:
            nb[i].update(j for j in fl if j != i)
    find = C.PF.components(len(V), Fa)
    shell = np.array([find(Fa[i, 0]) for i in range(len(Fa))]); size = collections.Counter(shell)
    cls = np.zeros(len(Fa), int)          # 0 body, 1 flush, 2 bevel, 3 shell, 4 collar(dark border)
    seen = np.zeros(len(Fa), bool)
    for i in np.nonzero(acc)[0]:
        if seen[i]: continue
        st = [i]; cl = []; seen[i] = True
        while st:
            k = st.pop(); cl.append(k)
            for j in nb[k]:
                if acc[j] and not seen[j]: seen[j] = True; st.append(j)
        cset = set(cl); border = {j for k in cl for j in nb[k] if j not in cset}
        if not border:
            cls[cl] = 3; continue
        dih = [math.degrees(math.acos(float(np.clip(N[k] @ N[j], -1, 1)))) for k in cl for j in nb[k] if j not in cset]
        cls[cl] = 1 if np.median(dih) < 8 else 2
        for j in border:
            if L[j] <= bodyL - 12: cls[j] = 4
    return cls


CLS_RGB = {0: (95, 95, 100), 1: (60, 220, 90), 2: (240, 210, 60), 3: (240, 70, 60), 4: (210, 60, 220)}


def false_colour(iid, slot, yaw, mode, aim, focal=1344, cell=(420, 360)):
    g = C.real(iid)
    g2 = {k: list(v) for k, v in g.items()}
    if mode == 'prio':
        g2['colors'] = [rgb_to_hsl16(PRIO_RGB[p]) for p in g['priorities']]
    else:
        cls = classify(g)
        g2['colors'] = [rgb_to_hsl16(CLS_RGB[c]) for c in cls]
    p = C.encode(g2, C.W / f'fc-{iid}-{mode}.bin')
    ims = C.pose([f'item:{iid}', f'model:{p.as_posix()}@{slot}'], yaw, focal, cell, aim)
    return ims


def tight(ims, pad=8):
    m = np.zeros(ims[0].shape[:2], bool)
    for a in ims:
        m |= (a != a[0, 0]).any(2)
    ys, xs = np.nonzero(m)
    return [Image.fromarray(a[max(0, ys.min() - pad):ys.max() + pad, max(0, xs.min() - pad):xs.max() + pad]) for a in ims]


def bar(d, x, y, w, h, parts, colours, labels=None):
    tot = sum(parts) or 1; cx = x
    for k, (p, c) in enumerate(zip(parts, colours)):
        ww = int(round(w * p / tot))
        d.rectangle([cx, y, cx + ww, y + h], fill=c)
        if labels and ww > 40:
            d.text((cx + 4, y + 2), labels[k], font=F(13, True), fill=(10, 10, 10))
        cx += ww


def main():
    P = json.loads((HERE / 'data/priority-inlay.json').read_text())
    RB = json.loads((HERE / 'data/inlay-rebuild.json').read_text())
    W = 2400; page = Image.new('RGB', (W, 3600), (22, 23, 26)); d = ImageDraw.Draw(page)
    d.text((20, 12), 'W1-C board 02 - how real Jagex meshes make crisp inlays (83 real models, cache bytes) + two pixel-checked rebuilds', font=F(30, True), fill=(245, 240, 228))
    d.text((20, 56), 'Accent = a face cluster far brighter / more saturated than the body (emblems, eyes, gems, glow cores, trim). All rules derived here are UNTESTED until owner verdicts.', font=F(18), fill=(200, 196, 186))
    y = 100
    # ---- census
    fams = ['shield', 'helm', 'body', 'back', 'weapon', 'boss']
    S = P['summary']
    d.text((20, y), 'A. HOW ACCENTS ARE BUILT (share of accent clusters, by family)', font=F(22, True), fill=(235, 205, 140)); y += 34
    cons = ['INLAID-FLUSH', 'INLAID-BEVEL', 'SHELL-DECAL', 'SHELL-PROUD']
    ccol = [(60, 220, 90), (240, 210, 60), (240, 140, 60), (240, 70, 60)]
    for f in fams + ['ALL']:
        c = S[f]['constructions']; parts = [c.get(k, 0) for k in cons]; n = sum(parts)
        nmod = sum(1 for m in P['models'] if m['family'] == f) if f != 'ALL' else len(P['models'])
        d.text((20, y), f'{f} ({nmod} models, {n} clusters)', font=F(16), fill=(225, 222, 212))
        bar(d, 330, y, 1100, 22, parts, ccol, [f'{k.split("-")[1].lower()} {100 * p / max(n, 1):.0f}%' for k, p in zip(cons, parts)])
        rel = S[f]['prio_relation']; eq = sum(v for k, v in rel.items() if k.endswith('|equal')); tot = sum(rel.values())
        cl = S[f]
        d.text((1450, y), f'priority = border: {100 * eq / max(tot, 1):.0f}%   dark border collar: {100 * (cl["collar_vs_body_mean"] or 0):.0f}% vs {100 * (cl["collar_baseline_mean"] or 0):.0f}% baseline', font=F(15), fill=(205, 200, 190))
        y += 30
    d.text((20, y + 4), 'Legend: green INLAID-FLUSH (coplanar split of the one skin, < 8 deg) | yellow INLAID-BEVEL (welded fold 8-60 deg) | orange SHELL-DECAL (separate part <= 1.5 u off) | red SHELL-PROUD (separate part > 1.5 u).',
           font=F(15), fill=(190, 186, 176)); y += 26
    d.text((20, y + 4), 'Relief of welded accents: median 0.2-0.7 u (p90 1.1-4.5 u) on gear; bosses 1.4 u (p90 8.3). Decal stand-off median 1.0 u. Per-face depth offsets on 35 of 83 models (gear: 0-13 faces; Akkha 256, Tekton 99, Tumeken\'s shadow 38).',
           font=F(15), fill=(190, 186, 176)); y += 40
    # ---- priority usage table
    d.text((20, y), 'B. WHAT PRIORITY IS FOR (per-face priority on 47 of 83 models; priorities order whole PARTS, almost never an emblem against its plate)', font=F(22, True), fill=(235, 205, 140)); y += 34
    pairs = [q for m in P['models'] for q in m['decal_pairs']]
    n = len(pairs); eq = sum(q['prio'][0] == q['prio'][1] for q in pairs); hi = sum(q['prio'][0] > q['prio'][1] for q in pairs)
    bi = sum(bool(q['bias'][0] or q['bias'][1]) for q in pairs)
    DECAL_LINE = (f"decal pairs (a small part's face within 1 u of, parallel to, another part's face): {sum(m['decal_pair_count'] for m in P['models'])} on "
                  f"{sum(1 for m in P['models'] if m['decal_pair_count'])} models; of {n} sampled: {100 * eq / n:.0f}% EQUAL priority (depth sort decides), "
                  f"{100 * bi / n:.0f}% carry a depth offset, {100 * hi / n:.0f}% a higher priority.")
    lines = ['helms: interior / underside / dark slit at 5 (drawn first), outer shell at 6, face frame at 7 (Torva 5:22 6:192 - its black slit is priority 5).',
             'bodies: torso skin 3 (+ neck/bottom 2), outer plates and arms 10 (Torva 3:248 10:380; Oathplate 3:214 10:492).',
             'capes: the two coincident sides of one sheet - inside 0/1 (normal away from the viewer), outside 5/6 (Infernal 0:217 5:216; Max 1 / 4 / 5).',
             'weapons and shields: one global priority 10 (Twisted bow, Fang, Scythe, Avernic, Dragonfire...): every inlay on them is geometry + paint only.',
             'bosses: mostly one global priority (4 typical; Kree\'arra 0, Cerberus 8) - an NPC is drawn with a depth buffer; priority hardly matters inside it.',
             DECAL_LINE]
    for ln in lines:
        d.text((30, y), '- ' + ln, font=F(16), fill=(225, 222, 212)); y += 25
    y += 14
    # ---- false colour renders
    d.text((20, y), 'C. CLIENT RENDERS: real item | its priority map | its construction map (green flush inlay, yellow bevel inlay, red shell, MAGENTA dark collar faces)', font=F(22, True), fill=(235, 205, 140)); y += 34
    legend_x = 20
    for p, c in PRIO_RGB.items():
        d.rectangle([legend_x, y, legend_x + 26, y + 18], fill=c); d.text((legend_x + 30, y), f'p{p}', font=F(14), fill=(220, 220, 220)); legend_x += 80
    y += 28
    items = [(26382, 'head+hair+jaw', 192, 178, 'Torva full helm'), (26384, 'body+arms', 192, 145, 'Torva platebody'),
             (28951, 'cape', 1216, 140, "Dizana's quiver"), (22114, 'cape', 1024, 130, 'Mythical cape (rear)')]
    cw = (W - 40) // 4
    for k, (iid, slot, yaw, aim, name) in enumerate(items):
        a = false_colour(iid, slot, yaw, 'prio', aim); b = false_colour(iid, slot, yaw, 'cons', aim)
        t = tight([a[0], a[1], b[1]])
        x = 20 + k * cw
        d.text((x, y), name + f'  ({iid})', font=F(16, True), fill=(230, 226, 214))
        sc = min((cw - 20) / sum(i.width for i in t), 260 / max(i.height for i in t))
        xx = x
        for im in t:
            im2 = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.Resampling.NEAREST)
            page.paste(im2, (xx, y + 24)); xx += im2.width + 4
    y += 300
    # ---- rebuild proofs
    d.text((20, y), 'D. REBUILD PROOFS: the same feature re-authored with each technique our kit has used, drawn by the client, compared pixel by pixel with the real item', font=F(22, True), fill=(235, 205, 140)); y += 30
    d.text((20, y), 'cells: the 3x close view cropped to the feature; below each, the pixels differing from the REAL item (white). Numbers: differing px in 3 close views + 1x + walk 819 frames 0-5.', font=F(16), fill=(200, 196, 186)); y += 30
    names = ['REAL (cache)', 'inlay (our encoder)', 'blank (no feature)', 'decal 1 u', 'decal 1 u, prio+1', 'coplanar dup, prio+1', 'proud 2 u boss', 'inlay, no collar']
    for feat, title in (('torva', 'TORVA PLATEBODY chest gem: 16 faces, priority 3, flush split (relief 1.1 u), its border at body tone'),
                        ('dizana', "DIZANA'S QUIVER sun emblem: 26 faces, priority 10, flush split (relief 0.3 u), a darker red ray ring around a gold core")):
        r = np.load(C.W / f'rb-{feat}-row.npy')
        kinds = RB[feat]['kinds']
        m = np.zeros(r[0].shape[:2], bool)
        for k in range(1, len(r)):
            m |= (r[0] != r[k]).any(2)
        ys, xs = np.nonzero(m)
        win = (max(0, ys.min() - 30), ys.max() + 30, max(0, xs.min() - 40), xs.max() + 40)
        d.text((20, y), title, font=F(18, True), fill=(230, 226, 214)); y += 28
        cw = (W - 40) // len(r)
        sc = min((cw - 8) / (win[3] - win[2]), 230 / (win[1] - win[0]))
        for k in range(len(r)):
            crop = Image.fromarray(r[k][win[0]:win[1], win[2]:win[3]])
            diff = ((r[0] != r[k]).any(2)[win[0]:win[1], win[2]:win[3]] * 255).astype(np.uint8)
            dimg = Image.fromarray(diff).convert('RGB')
            sz = (int(crop.width * sc), int(crop.height * sc))
            x = 20 + k * cw
            d.text((x, y), names[k], font=F(14, True), fill=(230, 226, 214))
            page.paste(crop.resize(sz, Image.Resampling.NEAREST), (x, y + 20))
            page.paste(dimg.resize(sz, Image.Resampling.NEAREST), (x, y + 24 + sz[1]))
            if k:
                v = RB[feat]['variants'][kinds[k - 1]]
                tot = sum(v[s] for s in v if not s.startswith('walk'))
                d.text((x, y + 30 + 2 * sz[1]), f'{tot} px still / {v["walk 0-5 (sum)"]} px walk', font=F(14), fill=(255, 200, 120) if tot else (120, 255, 140))
        y += 70 + int(2 * (win[1] - win[0]) * sc)
    concl = ['The inlay rebuilt through OUR encoder reproduces the real item at 0 px in every view and walk frame: the craft is geometry + paint, nothing hidden.',
             'A decal 1 u off the skin (the smallest offset integer units allow - 0.5 u collapses onto the skin) differs from the real inlay almost as much as no feature at all: its own normals shade it differently and it shifts.',
             'Raising the decal priority by 1 changed nothing on the body (Torva, 3x front 3/4: 131 vs 129 px) and nothing on the quiver; a coplanar duplicate with priority +1 halves the error but still differs (Dizana 741 px walk).',
             "A proud 2 u boss is the worst (Torva 4,176 / Dizana 5,229 px walk): a raised emblem is a different object, not a crisper inlay.",
             "Dizana's sun relies on its border ring: repainting the darker red rays to the body colour costs 1,501 px walk, as much as removing the whole sun. Torva's gem border is body-toned (364 px).",
             'RULE (UNTESTED): author emblems, eyes, gems and trim as a coplanar split of the one skin, same priority as the plate, flush (|relief| <= 1 u), with a 1-face darker ring where the design has one; never a floating decal or a priority trick.']
    d.text((20, y), 'What this proves (on these two features; owner has not judged):', font=F(20, True), fill=(240, 200, 120)); y += 30
    for c in concl:
        d.text((30, y), '- ' + c, font=F(16), fill=(225, 222, 212)); y += 25
    page = page.crop((0, 0, W, y + 20))
    page.save(OUTP); print(OUTP, page.size)


if __name__ == '__main__':
    main()
