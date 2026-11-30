"""w2_npcs_pets.py: Part 3 (D7.1-D7.2).

  faces    modern Varlamore / DT2 quest NPCs (chathead model = the head alone, and the body's head zone) against the
           Colosseum Minotaur and Tekton (the owner's references for the Watcher) and our Stone Watcher III / IV
           (III: "eyes, nostrils and horns still read as stuck on: YES").  Topology measures per head:
             shells          connected pieces after welding equal positions (a stuck-on lump is its own shell)
             minor_shells    shells < 5 % of the head's area; their area share
             open_edges      edges used by one face only, per 100 faces (a lump sitting on skin leaves open rims)
             eye_in_main     share of the eye/brow-coloured faces (darkest 8 % of the head's paint, or the most
                             saturated non-skin hue) that belong to the main shell (painted INTO the skin = 1.0)
             feature_relief  mean |height| of those faces above the main shell's local surface (u)
  pets     boss vs pet pairs: models reused or new, triangles, definition scale, tile size, rendered height and
           the "exaggeration" = (pet height / boss height) / (pet tiles / boss tiles).

usage: P w2_npcs_pets.py faces | pets | render
Every rule drawn from this is UNTESTED.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import w2lib as L  # noqa: E402

OUT = L.IMG / 'npcs'; OUT.mkdir(parents=True, exist_ok=True)
NPCS = [  # (key, npc id, label, origin)
    ('ennius', None, 'Ennius Tullus', 'Varlamore 2024'), ('furia', None, 'Furia Tullus', 'Varlamore 2024'),
    ('kasonde', None, 'Kasonde', 'DT2 2023'), ('eyatlalli', None, 'Eyatlalli', 'Perilous Moons 2024'),
    ('metzli', None, 'Metzli, Teokan of Ranul', 'Varlamore 2024'), ('cuali', None, 'Cuali, Teoki of Ralos', 'Varlamore 2024'),
    ('akrisae', None, 'Akrisae', '2024-25'), ('gilman', None, 'Huntmaster Gilman (Novice)', 'Hunter Guild 2024'),
    ('wolf', None, 'Guild Hunter Wolf (Master)', 'Hunter Guild 2024'), ('knight', None, 'Knight of Varlamore', 'Varlamore 2024'),
]
CREATURES = [('minotaur', 12812, 'Colosseum Minotaur (owner reference)'), ('tekton', 7541, 'Tekton (owner reference)')]
OURS = [('watcher3', L.B / 'creature-stone-watcher-3/creature-stone-watcher-3.bin', 'OURS Stone Watcher III (stuck on: YES)'),
        ('watcher4', L.B / 'creature-stone-watcher-4/creature-stone-watcher-4.bin', 'OURS Stone Watcher IV')]
PETS = [  # boss npc, pet npc, label
    (8061, 8025, 'Vorkath / Vorki'), (12821, 12767, 'Sol Heredit / Smol Heredit'), (13668, 13681, 'Araxxor / Nid'),
    (12077, 12005, 'Phantom Muspah / Muphin'), (11762, 11652, "Tumeken's Warden / Tumeken's Guardian"),
    (8374, 8336, "Verzik P3 / Lil' Zik"), (7554, 7519, 'Great Olm / Olmlet'), (11278, 11276, 'Nex / Nexling'),
    (12191, 12155, 'Duke Sucellus / Baron'), (12223, 12154, 'Vardorvis / Butch'), (12214, 12156, "Leviathan / Lil'viathan"),
    (12204, 12153, 'Whisperer / Wisp'), (14009, 14033, 'Hueycoatl / Huberte'), (13685, 14034, 'Amoxliatl / Moxi'),
    (12596, 10476, 'Royal Titans / Bran'), (14707, 14519, 'Doom of Mokhaiotl / Dom'), (14176, 14203, 'Yama / Yami'),
    (15548, 7219, 'Scurrius / Scurry'),
]


def find_npc(name):
    c = [i for i, d in L.npcs().items() if d['name'] == name and d['heads']]
    return min(c) if c else None


def decode(mid):
    return L.OC.decode_model(L.OC.unpack(L.OC.group(7, mid)))


def merged(models):
    ms = [decode(m) if isinstance(m, int) else L.OC.decode_model(Path(m).read_bytes()) for m in models]
    return L.R.combined(ms), ms


def arrays(M):
    V = np.array(M['V'], float); V[:, 1] *= -1          # height up
    F = np.array(M['F'])
    col = np.array(M['colors']); alpha = np.array(M['alpha']); rt = np.array(M['rt'])
    keep = (rt & 3) != 2
    return V, F[keep], col[keep], alpha[keep]


def weld(V, F):
    key = {}
    idx = np.array([key.setdefault(tuple(np.round(v, 2)), len(key)) for v in V])
    return idx[F]


def shells(Fw):
    n = Fw.max() + 1
    par = np.arange(n)

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for a, b, c in Fw:
        ra, rb, rc = find(a), find(b), find(c)
        par[rb] = ra; par[find(rc)] = ra
    return np.array([find(f[0]) for f in Fw])


def area(V, F):
    return 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)


def feature_patches(V, F, col, feat):
    """per connected feature patch (faces sharing a welded vertex): protrusion over the plane of the ring of
    non-feature faces around it (signed, + = outward from the head centroid), divided by the patch diameter
    ('bump ratio'), and the paint L step between patch and ring (HSL L units)."""
    Fw = weld(V, F)
    nverts = Fw.max() + 1
    Pw = np.zeros((nverts, 3)); Pw[Fw.ravel()] = V[F.ravel()]
    vf = [[] for _ in range(nverts)]
    for i, f in enumerate(Fw):
        for v in f:
            vf[v].append(i)
    seen = np.zeros(len(F), bool); out = []
    cen = V[F].reshape(-1, 3).mean(0)
    _, _, Lc = L.hsl_split(col)
    for s0 in np.where(feat)[0]:
        if seen[s0]:
            continue
        stack, patch = [s0], []
        seen[s0] = True
        while stack:
            i = stack.pop(); patch.append(i)
            for v in Fw[i]:
                for j in vf[v]:
                    if feat[j] and not seen[j]:
                        seen[j] = True; stack.append(j)
        pv = np.unique(Fw[patch].ravel())
        ring = sorted({j for v in pv for j in vf[v] if not feat[j]})
        if len(ring) < 3:
            continue
        rv = np.unique(Fw[ring].ravel())
        R = Pw[rv]; c = R.mean(0)
        u, sv, vt = np.linalg.svd(R - c); n = vt[2]
        if np.dot(c - cen, n) < 0:
            n = -n
        d = (Pw[pv] - c) @ n
        diam = max(np.ptp(Pw[pv], 0).max(), 1e-6)
        out.append(dict(faces=len(patch), diam=float(diam), protrusion=float(d.max()), mean_offset=float(d.mean()),
                        bump_ratio=float(d.max() / diam),
                        dL=float(abs(np.median(Lc[patch]) - np.median(Lc[ring])))))
    return out


def head_topology(V, F, col, sel=None):
    """topology / feature measures on the faces `sel` (default all)."""
    if sel is not None:
        F, col = F[sel], col[sel]
    Fw = weld(V, F)
    A = area(V, F); tot = A.sum()
    sh = shells(Fw)
    ids, inv = np.unique(sh, return_inverse=True)
    sa = np.bincount(inv, weights=A)
    main = np.argmax(sa)
    minor = sa < 0.05 * tot
    edges = {}
    for f in Fw:
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            e = (min(a, b), max(a, b)); edges[e] = edges.get(e, 0) + 1
    open_e = sum(1 for v in edges.values() if v == 1)
    h, s, l = L.hsl_split(col)
    # feature faces: darkest 8 % of paint by area, plus faces of a saturated hue that differs from the main skin hue
    order = np.argsort(l); cum = np.cumsum(A[order]) / tot
    dark = np.zeros(len(F), bool); dark[order[cum <= 0.08]] = True
    skin_h = np.bincount(h, weights=A, minlength=64).argmax()
    hd = np.minimum((h - skin_h) % 64, (skin_h - h) % 64)
    feat = dark | ((s >= 4) & (hd >= 6) & (A < np.percentile(A, 60)))
    in_main = float(A[feat & (inv == main)].sum() / max(A[feat].sum(), 1e-9)) if feat.any() else None
    # relief of feature faces over the main shell: distance from feature centroid to nearest main-shell vertex plane
    C = V[F].mean(1)
    mainC = C[inv == main]
    rel = []
    if feat.any() and (inv == main).sum() > 3:
        for c in C[feat & (inv != main)][:400]:
            rel.append(float(np.min(np.linalg.norm(mainC - c, axis=1))))
    pp = [p for p in feature_patches(V, F, col, feat) if p['faces'] >= 2]
    big = sorted(pp, key=lambda p: -p['faces'])[:8]
    patch_summary = dict(n=len(pp), bump_ratio_median=float(np.median([p['bump_ratio'] for p in big])) if big else None,
                         bump_ratio_max=float(max(p['bump_ratio'] for p in big)) if big else None,
                         protrusion_median=float(np.median([p['protrusion'] for p in big])) if big else None,
                         dL_median=float(np.median([p['dL'] for p in big])) if big else None,
                         largest=big[:4])
    return dict(patches=patch_summary, faces=int(len(F)), shells=int(len(ids)), minor_shells=int(minor.sum()),
                minor_area_share=float(sa[minor].sum() / tot), main_area_share=float(sa[main] / tot),
                open_edges_per100=float(100 * open_e / max(len(F), 1)), colours=int(len(np.unique(col))),
                feature_area_share=float(A[feat].sum() / tot), eye_in_main=in_main,
                off_shell_feature_gap_median=float(np.median(rel)) if rel else 0.0,
                off_shell_feature_faces=int((feat & (inv != main)).sum()))


def faces():
    out = {}
    subjects = []
    for k, nid, lab, origin in NPCS:
        i = nid or find_npc(lab)
        if i is None:
            print('missing', lab); continue
        d = L.npcs()[i]
        subjects.append((k, i, lab, origin, d))
    for k, i, lab, origin, d in subjects:
        Mh, _ = merged(d['heads'])
        V, F, col, al = arrays(Mh)
        th = head_topology(V, F, col)
        Mb, _ = merged(d['models'])
        Vb, Fb, cb, _ = arrays(Mb)
        top = Vb[:, 1].max(); H = top - Vb[:, 1].min()
        cz = Vb[Fb].mean(1)[:, 1]
        sel = cz >= top - 0.16 * H
        tb = head_topology(Vb, Fb, cb, sel)
        out[k] = dict(label=lab, npc=i, origin=origin, models=d['models'], heads=d['heads'], chathead=th,
                      body_head_zone=tb, body_faces=int(len(Fb)))
        print(k, 'patches chat', {x: th['patches'][x] for x in ('n', 'bump_ratio_median', 'protrusion_median', 'dL_median')},
              'body', {x: tb['patches'][x] for x in ('n', 'bump_ratio_median', 'protrusion_median', 'dL_median')})
        print(f"{k:10s} {i:6d} chathead f{th['faces']:4d} shells {th['shells']:2d} minor {th['minor_shells']:2d} "
              f"({th['minor_area_share']:.3f}) open/100 {th['open_edges_per100']:.1f} eye_in_main {th['eye_in_main']} | "
              f"body head f{tb['faces']} shells {tb['shells']} open {tb['open_edges_per100']:.1f} eye_in_main {tb['eye_in_main']}",
              flush=True)
    for k, i, lab in CREATURES:
        d = L.npcs()[i]
        Mb, _ = merged(d['models'])
        Vb, Fb, cb, _ = arrays(Mb)
        top = Vb[:, 1].max(); H = top - Vb[:, 1].min()
        out[k] = dict(label=lab, npc=i, body_head_zone=head_topology(Vb, Fb, cb, Vb[Fb].mean(1)[:, 1] >= top - 0.25 * H),
                      body_faces=int(len(Fb)))
        print(k, {x: out[k]['body_head_zone']['patches'][x] for x in ('n', 'bump_ratio_median', 'bump_ratio_max', 'protrusion_median', 'dL_median')}, flush=True)
    for k, p, lab in OURS:
        Mb, _ = merged([p])
        Vb, Fb, cb, _ = arrays(Mb)
        top = Vb[:, 1].max(); H = top - Vb[:, 1].min()
        out[k] = dict(label=lab, file=str(p), body_head_zone=head_topology(Vb, Fb, cb, Vb[Fb].mean(1)[:, 1] >= top - 0.25 * H),
                      body_faces=int(len(Fb)))
        print(k, {x: out[k]['body_head_zone']['patches'][x] for x in ('n', 'bump_ratio_median', 'bump_ratio_max', 'protrusion_median', 'dL_median')}, flush=True)
    L.jdump(L.DATA / 'npc-faces.json', out)


def pets():
    out = []
    for b, p, lab in PETS:
        db, dp = L.npcs()[b], L.npcs()[p]
        Mb, _ = merged(db['models']); Mp, _ = merged(dp['models'])
        if b == 7554:       # the Great Olm NPC is a 12-triangle placeholder; the head the player sees is loc 29881
            so = L.W1.load('olm'); Mb = L.R.combined(so['parts']); db = dict(db, models=so['model_ids'], scale=list(so['scale']))
        Vb = np.array(Mb['V'], float); Vp = np.array(Mp['V'], float)
        hb = np.ptp(Vb[:, 1]) * db['scale'][1] / 128; hp = np.ptp(Vp[:, 1]) * dp['scale'][1] / 128
        wb = np.ptp(Vb[:, [0, 2]], 0).max() * db['scale'][0] / 128; wp = np.ptp(Vp[:, [0, 2]], 0).max() * dp['scale'][0] / 128
        shared = sorted(set(db['models']) & set(dp['models']))
        r = dict(label=lab, boss=b, pet=p, boss_models=db['models'], pet_models=dp['models'], shared_models=shared,
                 reuse='same models' if set(dp['models']) == set(db['models']) else (
                     'subset of boss models' if set(dp['models']) < set(db['models']) else (
                         'partly shared' if shared else 'own model')),
                 boss_tris=int(len(Mb['F'])), pet_tris=int(len(Mp['F'])),
                 boss_scale=db['scale'], pet_scale=dp['scale'], boss_size=db['size'], pet_size=dp['size'],
                 boss_h=float(hb), pet_h=float(hp), boss_w=float(wb), pet_w=float(wp),
                 boss_recolor=len(db['recolor'] or []), pet_recolor=len(dp['recolor'] or []),
                 pet_stand=dp['anims'][0], boss_stand=db['anims'][0], pet_head=dp['heads'], boss_head=db['heads'],
                 pet_h_px_1x=float(hp * 0.26), pet_w_px_1x=float(wp * 0.26))
        r['tri_ratio'] = r['pet_tris'] / max(r['boss_tris'], 1)
        r['height_ratio'] = hp / max(hb, 1e-6)
        r['tile_ratio'] = dp['size'] / db['size']
        r['exaggeration'] = r['height_ratio'] / r['tile_ratio']
        r['pet_h_per_tile'] = hp / dp['size']; r['boss_h_per_tile'] = hb / db['size']
        out.append(r)
        print(f"{lab:38s} {r['reuse']:22s} tris {r['boss_tris']:5d}->{r['pet_tris']:5d} ({r['tri_ratio']:.2f}) scale "
              f"{db['scale'][0]}->{dp['scale'][0]} size {db['size']}->{dp['size']} h {hb:.0f}->{hp:.0f} exag {r['exaggeration']:.2f} "
              f"pet 1x {r['pet_h_px_1x']:.0f}px", flush=True)
    L.jdump(L.DATA / 'pets.json', out)


ZOOM_1X = 2150


def head_crop(im, frac=0.34):
    b = L.bbox(im); h = int((b[3] - b[1]) * frac)
    top = im.crop((b[0], b[1], b[2], b[1] + h))
    bb = L.bbox(top)
    return top.crop((max(0, bb[0] - 6), 0, min(top.width, bb[2] + 6), h))


def render():
    F = L.jload(L.DATA / 'npc-faces.json')
    # modern NPC heads: chathead model front, body front at close camera, body 1x
    for k, r in F.items():
        if 'heads' in r:
            hd = L.write_def(L.WORK / 'defs' / f'head-{k}.def', [f'cache:{m}' for m in r['heads']], name=k)
            L.npc_draw([hd], rows=('bind',), yaw=0, pitch=0, zoom=200, cell=(220, 220))[0][0].save(OUT / f'{k}_chat.png')
            sa = L.npcs()[r['npc']]['anims'][0]
            row = f"seq:{sa}:0" if sa > 0 else 'bind'
            full = L.npc_draw([f"npc:{r['npc']}"], rows=(row,), yaw=0, pitch=40, zoom=260, cell=(400, 900), aim='own')[0][0]
            b = L.bbox(full); hh = int((b[3] - b[1]) * 0.2)
            cxm = (b[0] + b[2]) // 2
            full.crop((cxm - hh, b[1] - 4, cxm + hh, b[1] + hh * 2 - 4)).save(OUT / f'{k}_headzone.png')
            L.npc_draw([f"npc:{r['npc']}"], rows=(row,), yaw=1792, pitch=150,
                       zoom=ZOOM_1X // 2, cell=(110, 160), aim=None)[0][0].save(OUT / f'{k}_body2x.png')
    # creature heads (owner's references for the Watcher) and our Watchers, close 3/4 view of the head
    import json as _j
    for k, ent, row, z in (('minotaur', 'npc:12812', f"seq:{L.npcs()[12812]['anims'][0]}:0", 330),
                           ('tekton', 'npc:7541', f"seq:{L.npcs()[7541]['anims'][0]}:0", 330)):
        head_crop(L.npc_draw([ent], rows=(row,), yaw=1792, pitch=100, zoom=600, cell=(700, 800), aim='own')[0][0]).save(OUT / f'{k}_close.png')
    for k, fol in (('watcher3', 'creature-stone-watcher-3'), ('watcher4', 'creature-stone-watcher-4')):
        js = _j.loads((L.B / fol / f'{fol}.json').read_text())
        d = L.write_def(L.WORK / 'defs' / f'{k}.def', [L.B / fol / js['models'][0]], ambient=js['ambient'],
                        contrast=js['contrast'], name=k, extra=['zbuffer=1'])
        head_crop(L.npc_draw([d], rows=(f"seq:{js['stand']}:0",), yaw=1792, pitch=100, zoom=600, cell=(700, 800), aim='own')[0][0]).save(OUT / f'{k}_close.png')
    print('npcs ok', flush=True)
    if 'npcs_only' in sys.argv:
        return
    P = L.jload(L.DATA / 'pets.json')
    for r in P:
        for who in ('boss', 'pet'):
            n = r[who]
            row = f"seq:{L.npcs()[n]['anims'][0]}:0" if L.npcs()[n]['anims'][0] > 0 else 'bind'
            im = L.npc_draw([f'npc:{n}'], rows=(row,), yaw=1792, pitch=150, zoom=ZOOM_1X, cell=(260, 260), aim=None)[0][0]
            im.save(OUT / f"pet_{r['pet']}_{who}_1x.png")
        n = r['pet']; row = f"seq:{L.npcs()[n]['anims'][0]}:0" if L.npcs()[n]['anims'][0] > 0 else 'bind'
        L.npc_draw([f'npc:{n}'], rows=(row,), yaw=1792, pitch=150, zoom=ZOOM_1X // 4, cell=(200, 200), aim=None)[0][0].save(
            OUT / f"pet_{r['pet']}_pet_4x.png")
    print('pets ok')


if __name__ == '__main__':
    globals()[sys.argv[1]]()
