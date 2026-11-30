"""Araxxor 13668 wrapper over tools-titan-sheets/titan.py (read-only use of every shared tool).

usage (Git Bash):  P=<PYTHON>;  $P -I -B araxxor_titan.py ACTION
ACTION = fixtures | body-sheet | effects-sheet | pose | actions | detail | materials | tone | verify | overview

What the wrapper changes, in this process only (no shared file is edited):
  titan.ROOT            -> this folder (teacher-only scratch lands in ./teacher-only/13668/ACTION)
  titan.ATTACKS/DEATH   -> Araxxor's eight attacks and death 11481
  tl.real_mesh(13668)   -> ONE model: 54289 then 54290 concatenated in order (TRACK2-TARGET.md section 3, part 1;
                           pixel-identical to the two-model NPC in research-boss-anatomy/data/araxxor-merge.json)
  FILTER                -> 'body' (labels 4, 5, 255 undrawn) for the body sheet / close-ups,
                           'nodome' (label 255 undrawn) for the pose diagnostic layers (lit cells stay the real NPC)
  tl.camera(13668)      -> framed on the body (not on the 1,244-unit spiral) for pose/actions pictures only
Author-visible output: ./packet-13668/ (pictures + aggregate tables).  Private: ./private-fixtures-13668/, ./teacher-only/.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys
sys.dont_write_bytecode = True
from pathlib import Path
HERE = Path(__file__).resolve().parent
BUILDS = HERE.parent
sys.path.insert(0, str(BUILDS / 'tools-titan-sheets'))
import titan                                                     # noqa: E402  (adds research-tone, research-paint/detail)
from titan import tl, L, cmesh, meshio, dlib, detail, detailgate, sheet_npc, sheet_boss, poseset, gate_npc, decomp  # noqa
import json, random, contextlib, io, collections, shutil         # noqa: E402
import numpy as np                                               # noqa: E402
from PIL import Image, ImageDraw, ImageFont                      # noqa: E402
import ortho                                                     # noqa: E402

NPC = 13668
ATTACKS = [11480, 11476, 11477, 11478, 11479, 11483, 11484, 11487]
DEATH, STAND, WALK = 11481, 11473, 11474
EXTRA = [11493]                     # acid_cannon: drawn in the packet; gate membership decided in REPORT.md
titan.ROOT = HERE
titan.ATTACKS[NPC] = ATTACKS
titan.DEATH[NPC] = DEATH
PACKET = HERE / 'packet-13668'
PRIVATE = HERE / 'private-fixtures-13668'
PROOF = BUILDS.parent / 'render' / 'tools-araxxor-sheets-proof'
EFFECT_LABELS = {4: 'acid pool disc', 5: 'pale silk spiral', 255: 'refraction dome'}
SEQ_NAMES = {11473: 'idle', 11474: 'walk', 11476: 'attack_ranged', 11477: 'attack_acid_leak', 11478: 'attack_acid_spray',
             11479: 'attack_magic', 11480: 'attack_melee', 11481: 'death', 11483: 'attack_slow_melee',
             11484: 'attack_slow_ranged', 11487: 'attack_melee_enraged', 11493: 'acid_cannon'}
LEGS = [(128 + 6 * k, 133 + 6 * k) for k in range(8)]       # eight legs, six labels each (parts map araxxor.txt)
BG = (30, 33, 39)

def font(s): return ImageFont.truetype(_AP.fix('<FONT_DIR>/segoeui.ttf'), s)
def write(p, o):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(o, indent=1, default=lambda x: x.item() if hasattr(x, 'item') else str(x)), encoding='utf-8')

# ------------------------------------------------------------------ adapter part 1: one model
_orig_real_mesh, _orig_camera = tl.real_mesh, tl.camera
FILTER = {'mode': None}
def merged_mesh():
    """54289 then 54290 in order: faces offset, every per-vertex / per-face list concatenated (araxxor_check.merged_mesh)."""
    files, kv = tl.real_files(NPC)
    parts = [meshio.load(f) for f in files]
    assert len(parts) == 2 and len(parts[1]['faces']) == 380, 'expected 54289 + the 380-face dome'
    m = {k: [] for k in parts[0]}; off = 0
    for p in parts:
        for k, v in p.items():
            m[k] += [(a + off, b + off, c + off) for a, b, c in v] if k == 'faces' else list(v)
        off += len(p['vertices'])
    return m, kv
def effect_faces(m, labels):
    lab = m['vertex_skins']
    return np.array([sum(lab[v] in labels for v in f) >= 2 for f in m['faces']])
def hide(m, labels):
    m = tl.clone(m); sel = effect_faces(m, labels)
    m['alpha'] = [255 if s else a for a, s in zip(m['alpha'], sel)]
    return m
def real_mesh(n):
    if n != NPC: return _orig_real_mesh(n)
    m, kv = merged_mesh()
    if FILTER['mode'] == 'body': m = hide(m, set(EFFECT_LABELS))
    elif FILTER['mode'] == 'nodome': m = hide(m, {255})
    return m, kv
tl.real_mesh = real_mesh
def body_camera(cell=(800, 800)):
    """Framed on the body's rest bounds (x 1,004, height 342, z 671 units), with the tl.camera margin factor 1.7."""
    m, _ = merged_mesh(); a = tl.arrays(hide(m, set(EFFECT_LABELS))); V = a['V'][np.unique(a['F'][tl.drawn(a)])]
    lo, hi = V.min(0), V.max(0); D = float((hi - lo).max())
    return dict(zoom=int(512 * D * 1.7 / cell[0]), aim=int((hi[1] - lo[1]) / 2), cell=tuple(cell), pitch=128)
def use_body_camera():
    tl.camera = lambda n, cell=(380, 380): body_camera(cell) if n == NPC else _orig_camera(n, cell)

def setup(action):
    w = titan.setup(NPC, action)
    L.KNOWN_SEQS[NPC] = dict(attack=ATTACKS[0], death=DEATH)
    return w
def real_def_one():
    m, kv = merged_mesh()
    return dict(tl.real_def(NPC), zbuffer=kv['zbuffer'] == '1')

# ------------------------------------------------------------------ private fixtures (Teacher only)
def fixtures():
    setup('fixtures'); PRIVATE.mkdir(exist_ok=True)
    m, kv = merged_mesh(); d = real_def_one()
    common = collections.Counter(m['vertex_skins']).most_common(1)[0][0]
    def jitter_tone(v, n, q, hue):
        rng = random.Random(239); move = {}
        nv = []
        for p in v['vertices']:
            if p not in move: move[p] = tuple(c + rng.randint(-n, n) for c in p)
            nv.append(move[p])
        v['vertices'] = nv
        def fn(c):
            if c == 65535: return c
            c = (c & ~127) | max(2, min(126, int(round((c & 127) / q)) * q))
            return ((((c >> 10) + hue) & 63) << 10) | (c & 1023)
        v['colors'] = [fn(c) for c in v['colors']]
        return v
    cases = {
        'ceiling': (lambda v: v, 'the real one-model mesh through our encoder'),
        'jitter2-tones16': (lambda v: jitter_tone(v, 2, 16, 0), 'vertices +/-2, lightness rounded to 16'),
        'jitter5-tones32-hue3': (lambda v: jitter_tone(v, 5, 32, 3), 'vertices +/-5, lightness rounded to 32, hue +3'),
        'leg-unlabelled': (lambda v: dict(v, vertex_skins=[common if 170 <= l <= 175 else l for l in v['vertex_skins']]),
                           f'one front leg (labels 170-175, -x side) frozen to the most common label {common}'),
    }
    notes = {}
    for name, (fn, note) in cases.items():
        v = fn(tl.clone(m))
        meshio.save(v, PRIVATE / f'{name}.bin')
        j = {k: x for k, x in d.items() if k != 'models'}; j['models'] = [f'{name}.bin']; j['name'] = f"{d['name']} ({name})"
        (PRIVATE / f'{name}.json').write_text(json.dumps(j, indent=1))
        back, _ = tl.ours_mesh(PRIVATE / f'{name}.json'); assert back == v, name
        notes[name] = note; print(name, 'written and read back', flush=True)
    write(PRIVATE / 'fixtures.json', dict(cases=notes, faces=len(m['faces']), vertices=len(m['vertices']), common_label=common,
                                          order='54289 (3,350 faces) then 54290 dome (380 faces) last'))

# ------------------------------------------------------------------ packet: body sheet
def strip_label_extents(path):
    dat = json.loads(path.read_text())
    for lab in dat.get('labels', {}).values():
        lab.pop('min', None); lab.pop('max', None)
        if lab['vertices'] <= 1: lab.pop('centroid', None)
    if 'bounds_model_units' in dat:
        dat['bounds_model_units']['note'] = 'x left-right, y DOWN (height = -y), z along the body; head toward -z (the "front" views look at the face)'
    write(path, dat)
def body_sheet():
    setup('body-sheet'); sh = PACKET; sh.mkdir(exist_ok=True)
    FILTER['mode'] = 'body'
    orig_load = cmesh.load
    def load(entry, refresh=False):
        m = orig_load(entry, refresh)
        if entry == f'npc:{NPC}':
            m = dict(m); eff = np.isin(m['L'][m['F']], list(EFFECT_LABELS)).sum(1) >= 2
            m['A'] = np.where(eff, 255, m['A'])
        return m
    cmesh.load = load
    try:
        sheet_npc.build(NPC, sh)                                   # label maps, label table, palette, archive portrait
    finally:
        cmesh.load = orig_load
    import supplement                                              # tools-titan-sheets/supplement.py (read-only)
    m, _ = tl.real_mesh(NPC); a = tl.arrays(m)
    if (a['T'][tl.drawn(a)] & 1).any(): sheet_boss.corner_lit = supplement.lighting   # light_npc's flat-face rule, as titan 'flat'
    sheet_boss.build(NPC, sh, old=sh / f'sheet-{NPC}.json')
    for p in (sh / f'sheet-{NPC}.json', sh / 'sheet.json'): strip_label_extents(p)
    # alpha location maps, as supplement.closeups does for the titans
    for name, _ in ortho.VIEWS:
        t = np.array(Image.open(sh / f'views/{name}-tpaint.png'))[..., 3]
        opa = np.array(Image.open(sh / f'views/{name}-paint.png'))[..., 3] > 0
        pic = np.zeros((*t.shape, 3), np.uint8); pic[:] = [30, 32, 38]; pic[opa] = [79, 80, 83]
        vis = t > 0; raw = 255 - t
        pic[vis] = np.stack([raw, np.full_like(t, 190), 255 - raw], axis=-1)[vis]
        Image.fromarray(pic).save(sh / f'views/{name}-alpha.png')
    # material / palette / label inventory of the body (aggregates only)
    dr = tl.drawn(a); area = face_area(a)
    pal = collections.Counter();
    for c, ar in zip(a['C'][dr], area[dr]): pal[int(c)] += ar
    tot = sum(pal.values())
    palette = [dict(colour=c, hsl=list(tl.hsl(c)), rgb=[int(x) for x in tl.TABLE[c]], surface_share=round(v / tot, 4),
                    faces=int(((a['C'] == c) & dr).sum()), alpha_bytes=dict(collections.Counter(a['A'][(a['C'] == c) & dr].tolist())))
               for c, v in pal.most_common()]
    write(sh / 'palette.json', dict(note='drawn body faces (effects excluded); share = surface area share', colours=palette))
    full, _ = merged_mesh(); af = tl.arrays(full)
    write(sh / 'materials.json', dict(
        note='whole one-model mesh, aggregate counts only (no positions)',
        faces_total=len(af['F']), faces_body=int((~effect_faces(full, set(EFFECT_LABELS))).sum()), faces_effects=int(effect_faces(full, set(EFFECT_LABELS)).sum()),
        textured_faces=0, flat_faces=int((af['T'] & 1).sum()), depth_offset_faces=int((af['D'] != 0).sum()),
        alpha_bytes=dict(sorted(collections.Counter(af['A'].tolist()).items())),
        priorities=dict(sorted(collections.Counter(full['priorities']).items())),
        face_label_groups=len(set(af['FS'].tolist())),
        alpha_by_face_label={str(g): dict(collections.Counter(af['A'][af['FS'] == g].tolist())) for g in np.unique(af['FS'])},
        vertex_labels_used=sorted(set(af['L'].tolist())),
        delivery='ONE model file: the body first, then the dome as the last faces (face label 255, vertex label 255, alpha 254)'))
    FILTER['mode'] = None
def face_area(a):
    V, F = a['V'], a['F']; return np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2

# ------------------------------------------------------------------ packet: effects sheet + bristle cards
def render_sel(a, sel, c, px, lo, hi, opacity=True, bgcol=BG, cull=True):
    fr = ortho.frame(lo, hi, c, px)
    ids, _, _ = ortho.raster(a['V'], a['F'], c, fr, px, np.flatnonzero(sel), cull=cull)
    pic = np.zeros((*ids.shape, 3), float); pic[:] = bgcol; ok = ids >= 0
    col = tl.TABLE[a['C'][np.clip(ids, 0, None)]].astype(float)
    if opacity:
        al = a['A'][np.clip(ids, 0, None)]; op = np.where(al == 254, 0.55, (255 - al) / 255.0)[..., None]
        pic = np.where(ok[..., None], pic * (1 - op) + col * op, pic)
    else: pic = np.where(ok[..., None], col, pic)
    return Image.fromarray(pic.astype(np.uint8)), ids, fr
def alpha_colour(v):
    return {0: (90, 90, 96), 10: (240, 220, 80), 25: (120, 200, 255), 50: (80, 140, 255), 75: (60, 70, 230), 100: (120, 255, 120),
            150: (60, 200, 90), 200: (30, 130, 60), 254: (255, 120, 200)}.get(int(v), (255, 255, 255))
def shells(F, sel):
    """connected components (shared vertex index) of the selected faces -> list of face index arrays"""
    idx = np.flatnonzero(sel); parent = {}
    def find(x):
        while parent.setdefault(x, x) != x: parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for i in idx:
        a0, b0, c0 = F[i]; ra = find(a0)
        for v in (b0, c0): parent[find(v)] = ra
    groups = collections.defaultdict(list)
    for i in idx: groups[find(F[i][0])].append(i)
    return list(groups.values())
def effects_sheet():
    setup('effects-sheet'); out = PACKET / 'effects'; out.mkdir(parents=True, exist_ok=True)
    m, _ = merged_mesh(); a = tl.arrays(m)
    body = ~effect_faces(m, set(EFFECT_LABELS))
    info = dict(note='The three built-in effect parts of the ONE model. Pictures are orthographic (same view table as views/); '
                     'pixel = (dot(p, right) - origin) * px. Dome paint is shown at 55% because alpha 254 is a special '
                     'scanline (refraction) operation, not a blend.', parts={})
    pages = []
    for lab, label_name in EFFECT_LABELS.items():
        sel = effect_faces(m, {lab}); used = np.unique(a['F'][sel]); lo, hi = a['V'][used].min(0), a['V'][used].max(0)
        px = float(np.clip(520 / (hi - lo).max(), 0.3, 6.0)); views = []
        tiles = []
        for vname in ('front', 'left', 'top', 'up-front-left'):
            c = dict(ortho.VIEWS)[vname]
            im, ids, fr = render_sel(a, sel, c, px, lo, hi, cull=False)
            alp = np.zeros((*ids.shape, 3), np.uint8); alp[:] = BG; ok = ids >= 0
            lut = np.array([alpha_colour(v) for v in range(256)], np.uint8); alp[ok] = lut[a['A'][ids[ok]]]
            im.save(out / f'label{lab}-{vname}-paint.png'); Image.fromarray(alp).save(out / f'label{lab}-{vname}-alpha.png')
            r, dn, t = ortho.basis(c)
            views.append(dict(name=vname, right=[float(x) for x in r], down=[float(x) for x in dn], origin=[fr[0], fr[1]], size=[fr[2], fr[3]]))
            tiles.append((vname, im, Image.fromarray(alp)))
        cols = collections.Counter(a['C'][sel].tolist())
        info['parts'][str(lab)] = dict(
            name=label_name, faces=int(sel.sum()), vertices=int(len(used)), size_units=[int(round(x / 5) * 5) for x in (hi - lo)],
            alpha_bytes=dict(sorted(collections.Counter(a['A'][sel].tolist()).items())),
            face_labels=dict(sorted(collections.Counter(a['FS'][sel].tolist()).items())),
            priorities=dict(sorted(collections.Counter(np.array(m['priorities'])[sel].tolist()).items())),
            colours=[dict(colour=c, hsl=list(tl.hsl(c)), faces=n) for c, n in cols.most_common()],
            shells=len(shells(a['F'], sel)), pixels_per_unit=px, views=views)
        # page: paint row and alpha row
        cw = 300; page = Image.new('RGB', (cw * 4, 2 * cw + 120), (18, 22, 28)); pen = ImageDraw.Draw(page)
        for k, (vn, im, al) in enumerate(tiles):
            for r_, src in enumerate((im, al)):
                t2 = src.copy(); t2.thumbnail((cw - 10, cw - 10)); page.paste(t2, (k * cw + (cw - t2.width) // 2, 70 + r_ * cw + (cw - t2.height) // 2))
            pen.text((k * cw + 6, 48), vn, font=font(14), fill='white')
        p = info['parts'][str(lab)]
        pen.text((8, 6), f"label {lab} · {label_name} · {p['faces']} faces · alpha bytes {p['alpha_bytes']} · size {p['size_units']} units",
                 font=font(16), fill='white')
        pen.text((8, 26), 'top row: paint at its opacity    bottom row: alpha byte  ' +
                 '  '.join(f'{v}' for v in p['alpha_bytes']), font=font(13), fill=(200, 200, 200))
        x0 = 640
        for v in p['alpha_bytes']:
            pen.rectangle((x0, 28, x0 + 12, 40), fill=alpha_colour(v)); pen.text((x0 + 15, 25), str(v), font=font(12), fill='white'); x0 += 50
        page.save(out / f'label{lab}-sheet.png'); pages.append(page)
    # placement: effects over the body silhouette, front and left, one common frame
    lo, hi = a['V'].min(0), a['V'].max(0); place = []
    for vname in ('front', 'left'):
        c = dict(ortho.VIEWS)[vname]; px = 0.45
        imb, idb, fr = render_sel(a, body & (a['A'] == 0), c, px, lo, hi, opacity=False)
        bodyimg = np.array(imb).astype(float); okb = idb >= 0; bodyimg[okb] = [95, 95, 100]
        for lab in EFFECT_LABELS:
            sel = effect_faces(m, {lab}); _, ide, _ = render_sel(a, sel, c, px, lo, hi, cull=False)
            ok = ide >= 0; colr = np.array({4: (110, 230, 110), 5: (235, 235, 225), 255: (255, 120, 200)}[lab], float)
            bodyimg[ok] = bodyimg[ok] * 0.45 + colr * 0.55
        place.append((vname, Image.fromarray(bodyimg.astype(np.uint8))))
        Image.fromarray(bodyimg.astype(np.uint8)).save(out / f'placement-{vname}.png')
    # bristle cards (alpha 10)
    cards = (a['A'] == 10)
    sh = shells(a['F'], cards); per_leg = []
    for k, (l0, l1) in enumerate(LEGS):
        on = [s for s in sh if l0 <= collections.Counter(a['L'][a['F'][s]].ravel().tolist()).most_common(1)[0][0] <= l1]
        seg = collections.Counter(int(collections.Counter(a['L'][a['F'][s]].ravel().tolist()).most_common(1)[0][0]) for s in on)
        side = '+x' if a['V'][a['L'] == l0].mean(0)[0] > 0 else '-x'
        per_leg.append(dict(leg=f'pair {4 - k // 2} (1 = front, at -z), {side}', labels=f'{l0}-{l1}', card_shells=len(on),
                            card_faces=int(sum(len(s) for s in on)), shells_by_label=dict(sorted(seg.items())),
                            faces_per_shell=dict(collections.Counter(len(s) for s in on))))
    elsewhere = [s for s in sh if not any(l0 <= collections.Counter(a['L'][a['F'][s]].ravel().tolist()).most_common(1)[0][0] <= l1 for l0, l1 in LEGS)]
    info['bristle_cards'] = dict(alpha_byte=10, faces=int(cards.sum()), shells=len(sh), faces_per_shell=dict(collections.Counter(len(s) for s in sh)),
                                 colours=[dict(colour=c, hsl=list(tl.hsl(c)), faces=n) for c, n in collections.Counter(a['C'][cards].tolist()).most_common()],
                                 on_legs=per_leg, shells_not_on_a_leg=len(elsewhere),
                                 note='each card is its own shell (no vertex shared with the leg); cards sit on the outer leg segments, labelled with the leg segment they follow')
    write(out / 'effects.json', info)
    # summary board
    W = 1200; board = Image.new('RGB', (W, sum(p.height for p in pages) + 360), (18, 22, 28)); y = 0
    for p in pages: board.paste(p, (0, y)); y += p.height
    for k, (vn, im) in enumerate(place):
        t2 = im.copy(); t2.thumbnail((580, 330)); board.paste(t2, (k * 600 + 10, y + 26))
        ImageDraw.Draw(board).text((k * 600 + 10, y + 4), f'placement over the body, {vn}: green pool, white spiral, pink dome', font=font(14), fill='white')
    board.save(PACKET / 'effects-sheet.png')
    print(json.dumps({k: (v['faces'], v['alpha_bytes'], v['shells']) for k, v in info['parts'].items()}), info['bristle_cards']['faces'], info['bristle_cards']['shells'])

# ------------------------------------------------------------------ packet: pose set and action contact sheets
def pose():
    setup('pose'); FILTER['mode'] = 'nodome'; use_body_camera()
    poseset.build(NPC, PACKET)
    j = json.loads((PACKET / 'pose.json').read_text())
    j['note'] += ('. Araxxor: camera framed on the BODY (not the spiral). lit = the real game image (dome, spiral, pool included); '
                  'paint / tpaint / light describe the mesh with the alpha-254 dome left out (its special op has no paint layer).')
    write(PACKET / 'pose.json', j)
def pick(n, k=4):
    """k frames strictly between the gate's six sample frames where possible"""
    gate = {int(round(i * (n - 1) / 5)) for i in range(min(6, n))}; out = []
    for i in range(k):
        f = int(round((i + 0.5) * (n - 1) / k))
        while f in gate and f < n - 1: f += 1
        if f not in out: out.append(f)
    return out
def actions():
    setup('actions'); use_body_camera(); out = PACKET / 'actions'; out.mkdir(parents=True, exist_ok=True)
    seqs = [STAND, WALK] + ATTACKS + EXTRA + [DEATH]
    seqd = {f'q{s}': s for s in seqs}; ent = L.entry_real(NPC, seqd)
    cell = 420; cam = tl.camera(NPC, (cell, cell)); yaws = (320, 1344)
    meta = dict(camera=cam, yaws=yaws, note='real NPC drawn by the client harness; frames chosen between the gate sample frames; yaws off the gate yaws (192, 1216)', sequences={})
    border = []
    for s in seqs:
        n = L.seq_frames(s)[0]; frames = pick(n, 5); rows = [f'q{s}:{f}' for f in frames]
        meta['sequences'][s] = dict(name=SEQ_NAMES[s], frames=n, shown=frames)
        sheet = Image.new('RGB', (cell * len(rows), 2 * (cell + 24) + 30), (18, 22, 28)); pen = ImageDraw.Draw(sheet)
        pen.text((8, 4), f'{s}  {SEQ_NAMES[s]}  ({n} frames)', font=font(18), fill='white')
        for yi, y in enumerate(yaws):
            cs, msg = tl.draw([ent], rows, cam, y)
            assert 'NOT APPLIED' not in msg and 'NO `' not in msg, msg
            for i, (row, c) in enumerate(zip(rows, cs)):
                img = c[0]; body = tl.mask(img)
                if any(v.any() for v in (body[0], body[-1], body[:, 0], body[:, -1])): border.append(f'{row}-y{y}')
                Image.fromarray(img).save(out / f"{row.replace(':', '-')}-y{y}.png")
                sheet.paste(Image.fromarray(img), (i * cell, 30 + yi * (cell + 24) + 24))
                pen.text((i * cell + 6, 30 + yi * (cell + 24) + 4), f'frame {row.split(":")[1]}  yaw {y}', font=font(13), fill=(210, 210, 210))
        sheet.save(PACKET / f'poses-{s}.png'); print(s, frames, flush=True)
    meta['cells_touching_border'] = border
    write(PACKET / 'actions.json', meta)
    distinct(seqs)
def distinct(seqs):
    """Are the attacks distinct motions? Lit pictures at 8 matched fractions of each sequence, yaw 704, 260 px cells:
    the share of figure pixels (union) that differ between two sequences, mean over the fractions."""
    cam = tl.camera(NPC, (260, 260)); fr = [i / 7 for i in range(8)]; pics = {}
    seqd = {f'q{s}': s for s in seqs}; ent = L.entry_real(NPC, seqd)
    for s in seqs:
        n = L.seq_frames(s)[0]; rows = [f'q{s}:{int(round(f * (n - 1)))}' for f in fr]
        cs, _ = tl.draw([ent], rows, cam, 704); pics[s] = [c[0] for c in cs]
    def d(x, y):
        v = []
        for A, B in zip(pics[x], pics[y]):
            u = tl.mask(A) | tl.mask(B); v.append(float(((A != B).any(2) & u).sum() / max(u.sum(), 1)))
        return round(float(np.mean(v)), 3)
    mat = {str(x): {str(y): d(x, y) for y in seqs} for x in seqs}
    write(HERE / 'teacher-only' / str(NPC) / 'actions' / 'distinct.json', mat)
    write(PACKET / 'sequence-distinctness.json', dict(note='mean share of figure pixels differing between two sequences at 8 matched fractions of their length (yaw 704); 0 = identical motion', matrix=mat))
    print('distinctness (min off-diagonal per sequence):', {x: min((v, y) for y, v in row.items() if y != x) for x, row in mat.items()})

# ------------------------------------------------------------------ packet: detail close-ups
def bbox_of_labels(a, labs):
    sel = np.isin(a['L'], list(labs)); V = a['V'][sel]; return V.min(0), V.max(0)
def closeup(a, cl, lit, vname, lo, hi, px, pad_units=12):
    c = dict(ortho.VIEWS)[vname]; lo = lo - pad_units; hi = hi + pad_units
    fr = ortho.frame(lo, hi, c, px); p = sheet_boss.pictures(a, cl, lit, c, fr, px)
    def over(k, t):
        base = np.zeros(p[k].shape[:2] + (3,), float); base[:] = BG; al = p[k][..., 3:] / 255.0; base = base * (1 - al) + p[k][..., :3] * al
        al = p[t][..., 3:] / 255.0; return (base * (1 - al) + p[t][..., :3] * al).astype(np.uint8)
    return [over('paint', 'tpaint'), over('lit', 'tlit'), p['ink']], fr
def strip_png(panels, path, title):
    h = max(x.shape[0] for x in panels); w = sum(x.shape[1] for x in panels) + 10 * (len(panels) - 1)
    im = Image.new('RGB', (w, h + 30), (18, 22, 28)); x = 0
    for pn in panels: im.paste(Image.fromarray(pn), (x, 30)); x += pn.shape[1] + 10
    ImageDraw.Draw(im).text((6, 4), title, font=font(16), fill='white'); im.save(path); return im
def detail_closeups():
    setup('detail-closeups'); FILTER['mode'] = 'body'; out = PACKET / 'closeups'; out.mkdir(parents=True, exist_ok=True)
    m, _ = tl.real_mesh(NPC); a = tl.arrays(m); d = tl.real_def(NPC)
    import supplement
    if (a['T'][tl.drawn(a)] & 1).any(): sheet_boss.corner_lit = supplement.lighting
    cl, lit = sheet_boss.corner_lit(a, d['ambient'], d['contrast'])
    cz = {int(l): a['V'][a['L'] == l][:, 2].mean() for l in np.unique(a['L'])}
    head = {l for l in list(range(61, 128)) + list(range(176, 187)) if l in cz and cz[l] < -40}   # head toward -z
    dors = set(range(16, 67)); leg = set(range(164, 170))   # abdomen + cephalothorax; front +x leg
    jobs = [('head-face', 'front', head, 8.0, 'Head from the face (-z): eyes, fangs, chelicerae'),
            ('head-top', 'top', head, 8.0, 'Head from above'),
            ('head-side', 'right', head, 8.0, 'Head from the +x side'),
            ('head-up-quarter', 'up-front-right', head, 7.0, 'Head from above-front quarter'),
            ('carapace-top', 'top', dors | head, 4.0, 'Dorsal carapace and abdomen markings from above'),
            ('abdomen-rear', 'back', dors, 5.0, 'Abdomen from behind (+z)'),
            ('carapace-side', 'right', dors | head, 4.0, 'Body from the +x side'),
            ('leg-top', 'top', leg, 5.0, 'Front +x leg (labels 164-169) from above, with its alpha-10 bristle cards'),
            ('leg-front', 'front', leg, 5.0, 'Front +x leg from the face side (-z)'),
            ('leg-side', 'right', leg, 5.0, 'Front +x leg from the +x side')]
    meta = []
    for name, vname, labs, px, title in jobs:
        lo, hi = bbox_of_labels(a, labs); panels, fr = closeup(a, cl, lit, vname, lo, hi, px)
        # bristle highlight panel for the leg close-ups
        if name.startswith('leg'):
            c = dict(ortho.VIEWS)[vname]; (ido, _, zo), (idt, _) = sheet_boss.layers(a, c, fr, px)
            hl = np.zeros((*ido.shape, 3), np.uint8); hl[:] = BG; hl[ido >= 0] = [85, 85, 92]
            card = (idt >= 0) & (a['A'][np.clip(idt, 0, None)] == 10); hl[card] = [240, 220, 80]
            panels = panels + [hl]; title += '   [paint+translucent | lit | ink | yellow = alpha-10 card in front]'
        else: title += '   [paint+translucent | lit | ink]'
        strip_png(panels, out / f'{name}.png', title)
        r, dn, t = ortho.basis(dict(ortho.VIEWS)[vname])
        meta.append(dict(file=f'{name}.png', view=vname, pixels_per_unit=px, origin=[fr[0], fr[1]], size=[fr[2], fr[3]], right=[float(x) for x in r], down=[float(x) for x in dn]))
        print(name, fr[2], fr[3], flush=True)
    write(out / 'closeups.json', dict(note='registered like views/: pixel = (dot(p, right) - origin) * pixels_per_unit; effects undrawn', closeups=meta))
    FILTER['mode'] = None

# ------------------------------------------------------------------ packet: alpha bands (material_boards.py style)
def materials():
    setup('materials'); FILTER['mode'] = 'body'
    m, _ = tl.real_mesh(NPC); FILTER['mode'] = None
    full, _ = merged_mesh(); a = tl.arrays(full); lo, hi = tl.arrays(m)['V'][np.unique(tl.arrays(m)['F'][tl.drawn(tl.arrays(m))])].min(0), None
    body = tl.arrays(m); used = np.unique(body['F'][tl.drawn(body)]); lo, hi = body['V'][used].min(0), body['V'][used].max(0)
    vals = np.unique(a['A']); page = Image.new('RGB', (300 * 3, 230 * len(vals) + 10), (31, 34, 40)); pen = ImageDraw.Draw(page)
    for k, v in enumerate(vals):
        sel = a['A'] == v; eff = effect_faces(full, set(EFFECT_LABELS))
        box_lo, box_hi = (lo, hi) if not (sel & eff).any() else (a['V'][np.unique(a['F'][sel])].min(0), a['V'][np.unique(a['F'][sel])].max(0))
        for j, vn in enumerate(('front', 'left', 'top')):
            c = dict(ortho.VIEWS)[vn]; px = 280 / max(box_hi - box_lo)
            fr = ortho.frame(box_lo, box_hi, c, px)
            ids, _, _ = ortho.raster(a['V'], a['F'], c, fr, px, np.flatnonzero(sel), cull=False)
            pic = np.full((*ids.shape, 3), [31, 34, 40], np.uint8); pic[ids >= 0] = tl.TABLE[a['C'][ids[ids >= 0]]]
            im = Image.fromarray(pic); im.thumbnail((290, 190)); page.paste(im, (300 * j + (290 - im.width) // 2, 230 * k + 34))
        pen.text((8, 230 * k + 8), f'alpha byte {v} · {int(sel.sum())} faces · front | left | top (paint at full visibility)' +
                 ('' if not (sel & eff).any() else ' · effect part, framed on itself'), font=font(15), fill='white')
    page.save(PACKET / 'alpha-bands.png'); print('alpha bands', list(vals))

# ------------------------------------------------------------------ Teacher: tone/material diagnostics through the wrapper
def tone():
    w = setup('tone'); res = {}
    for att in ATTACKS:
        L.KNOWN_SEQS[NPC]['attack'] = att
        try:
            with (w / f'tone-{att}.txt').open('w') as fp, contextlib.redirect_stdout(fp):
                o = decomp.run(f'ceiling-{att}', NPC, PRIVATE / 'ceiling.json', pictures=False)
            wt = decomp.agg(o['cells'], lambda c: c['all'])
            res[att] = dict(paint_alone=wt['paint_alone'], light_alone=wt['light_alone'], ran=True)
        except BaseException as e: res[att] = dict(ran=False, error=f'{type(e).__name__}: {e}')
        print(att, res[att], flush=True)
    write(w / 'tone.json', res)

# ------------------------------------------------------------------ verification of the packet
def verify():
    bad = []; sh = PACKET
    files = [p for p in sh.rglob('*') if p.is_file()]
    for p in files:
        if p.suffix not in {'.md', '.png', '.json'}: bad.append(f'forbidden file type {p}')
    for p in files:
        if p.suffix == '.png':
            with Image.open(p) as im: im.verify()
    def scan(o, path):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ('vertices', 'faces', 'positions', 'min', 'max', 'V', 'F') and isinstance(v, list) and len(v) > 8: bad.append(f'{path}.{k}: list of {len(v)}')
                scan(v, f'{path}.{k}')
        elif isinstance(o, list):
            trip = [x for x in o if isinstance(x, list) and len(x) == 3 and all(isinstance(y, (int, float)) for y in x)]
            if len(trip) > 40: bad.append(f'{path}: {len(trip)} numeric triples (raw geometry?)')
            for i, x in enumerate(o): scan(x, f'{path}[{i}]')
    for p in files:
        if p.suffix == '.json': scan(json.loads(p.read_text(encoding='utf-8')), p.name)
    meta = json.loads((sh / 'sheet.json').read_text())
    assert len(meta['views']) == 18, 'views'
    for v in meta['views']:
        for k in ['paint', 'lit', 'ink', 'light', 'tpaint', 'tlit', 'alpha']:
            assert Image.open(sh / f"views/{v['name']}-{k}.png").size == tuple(v['size']), (v['name'], k)
    for lab in meta['labels'].values(): assert 'min' not in lab and 'max' not in lab
    poses = json.loads((sh / 'pose.json').read_text()); npose = 0
    for yaw, pitch, rows in poses['cameras']:
        for row in rows:
            for k in ('paint', 'tpaint', 'lit', 'light'):
                assert (sh / f"pose/{row.replace(':', '')}-y{yaw}-p{pitch}-{k}.png").exists(); npose += 1
    seqs = [STAND, WALK] + ATTACKS + EXTRA + [DEATH]
    for s in seqs: assert (sh / f'poses-{s}.png').exists(), s
    for need in ('effects-sheet.png', 'effects/effects.json', 'alpha-bands.png', 'palette.json', 'materials.json', 'SHEET.md', 'AUTHOR-CHECKS.md',
                 'closeups/head-face.png', 'closeups/leg-top.png', 'closeups/carapace-top.png', 'board-paint.png', 'board-lit.png', 'board-ink.png'):
        if not (sh / need).exists(): bad.append(f'missing {need}')
    # the private fixtures must not be in the packet, and no file in the packet may equal one of them byte for byte
    priv = {p.read_bytes() for p in PRIVATE.glob('*.bin')}
    for p in files:
        if p.stat().st_size > 1000 and p.read_bytes() in priv: bad.append(f'private bytes in {p}')
    res = dict(files=len(files), pngs=sum(p.suffix == '.png' for p in files), pose_layers=npose, problems=bad)
    write(HERE / 'teacher-only' / str(NPC) / 'verify.json', res); print(json.dumps(res, indent=1))
    if bad: sys.exit(1)

# ------------------------------------------------------------------ proof overview
def overview():
    PROOF.mkdir(parents=True, exist_ok=True); W = 2400; tiles = []
    def add(path, box, title):
        im = Image.open(path).convert('RGB'); im.thumbnail(box); tiles.append((im, title))
    add(PACKET / 'board-lit.png', (1180, 600), '18-view body sheet (lit, effects off)')
    add(PACKET / 'board-paint.png', (1180, 600), '18-view body sheet (paint)')
    add(PACKET / 'effects-sheet.png', (780, 1200), 'effects sheet: spiral, pool, dome + placement')
    add(PACKET / 'closeups/head-face.png', (1580, 420), 'head close-up (face side)')
    add(PACKET / 'closeups/leg-top.png', (1580, 420), 'leg close-up with alpha-10 bristle cards')
    add(PACKET / 'closeups/carapace-top.png', (1580, 520), 'dorsal carapace / abdomen')
    for s in (11480, 11478, 11487, 11481):
        add(PACKET / f'poses-{s}.png', (1180, 300), f'poses {s} {SEQ_NAMES[s]}')
    # layout: two columns of the left 1600 px, effects sheet on the right
    pen_h = 26; x, y, colw = 0, 0, 1600; rows = []
    left = [t for t in tiles if 'effects sheet' not in t[1]]; right = [t for t in tiles if 'effects sheet' in t[1]]
    placed = []; cx, cy, rowh = 0, 0, 0
    for im, title in left:
        if cx + im.width > colw: cx, cy, rowh = 0, cy + rowh + pen_h + 10, 0
        placed.append((im, title, cx, cy)); cx += im.width + 10; rowh = max(rowh, im.height)
    H = max(cy + rowh + pen_h + 10, right[0][0].height + pen_h + 10) + 50
    board = Image.new('RGB', (W, H), (14, 16, 20)); pen = ImageDraw.Draw(board)
    pen.text((10, 8), 'Araxxor 13668 · blind author packet (packet-13668/) · proof overview', font=font(22), fill='white')
    for im, title, px_, py_ in placed:
        board.paste(im, (px_ + 10, py_ + 50 + pen_h)); pen.text((px_ + 12, py_ + 50 + 2), title, font=font(16), fill=(220, 220, 220))
    im, title = right[0]; board.paste(im, (colw + 20, 50 + pen_h)); pen.text((colw + 22, 52), title, font=font(16), fill=(220, 220, 220))
    board.save(PROOF / 'packet-overview.png'); print(PROOF / 'packet-overview.png', board.size)

if __name__ == '__main__':
    acts = {'fixtures': fixtures, 'body-sheet': body_sheet, 'effects-sheet': effects_sheet, 'pose': pose, 'actions': actions,
            'detail': detail_closeups, 'materials': materials, 'tone': tone, 'verify': verify, 'overview': overview}
    acts[sys.argv[1]]()
