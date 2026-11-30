"""variants.py (Study 2): single-variable surface treatments on ONE frozen boss geometry (Vaelgor v3, owner: Clearly
below at Sitting 2026-11-30-k for DESIGN; construction is one clean skin), written as model files that keep every bone
label, then packed with Vaelgor v3's own stand / walk sequences and frame base into a private cache copy
(research-effects2/fxpack.py, read only) so the client's own NPC path draws each variant exactly as a boss is drawn.

  A  shipped painted model, re-encoded (control: must draw pixel-identical to the shipped file)
  B  selective split-vertex hard creases: vertices split ONLY across edges with dihedral >= 45 deg (horn, plate, spike,
     scale ridges); everything softer stays welded smooth
  C  coherent role paint measured from the 15 real bosses: dark ramp L 5..20 -> 13..24 (no L<=12 crush outside
     crevices), darks one chroma step (s 1 -> 2, same hue), within-material vertical light (+-5 L by up-facing),
     concave crevices (>= 35 deg) -4 L; no side-sun term
  D  NPC header only: ambient 25, contrast 20 (as stored; the Fortis family: Sol Heredit, Javelin Colossus, Manticore)
  E  the brief's 'Kragox-style' flat chitin / armour facets: render type 1 on the non-glow faces of the sharpest
     edges, to 10% of the area; flesh / membrane smooth
  E2 what Kragox actually does: render type 1 on the glow / crystal faces only (s >= 6)
  P  pale neutral accent: horn / spike / claw family on edges >= 60 deg lifted to L 78..90, s 1 (8% of area)
  F  combined Jagex-native recipe: C + P + D header (no split vertices, no flat faces: real bosses use neither)
  F15 F's model with a milder header: ambient 15, contrast 20 (Doom, Leviathan)
  FB F + B's split creases (outside Jagex practice: shown to price the mechanism)
  plus a header sweep on A: (ambient, contrast) in (0,0) (15,20) (25,20) (30,0) (10,60) (40,60).
Every treatment is UNTESTED."""
import json, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import n4lib as N
import native_codec

SRC = Path(N.W.OURS['vaelgor3']['bin'])
VB = N.B / 'w1-proof-vaelgor-v3'
OUT = N.WORK / 'variants'; OUT.mkdir(parents=True, exist_ok=True)
SWEEP = [(0, 0), (15, 20), (25, 20), (30, 0), (10, 60), (40, 60)]


def load():
    return N.OC.decode_model(SRC.read_bytes())


def encode(d, path, verts=None, faces=None, colors=None, rtypes=None, vskins=None):
    g = dict(vertices=verts if verts is not None else d['vertices'], faces=faces if faces is not None else d['faces'],
             colors=[int(c) for c in (colors if colors is not None else d['colors'])])
    for k in ('priorities', 'alpha', 'face_skins'):
        if d.get(k) is not None: g[k] = list(d[k])
    g['vertex_skins'] = list(vskins if vskins is not None else d['vertex_skins'])
    rt = rtypes if rtypes is not None else d['render_types']
    if rt is not None: g['render_types'] = [int(x) for x in rt]
    if d.get('uniform_priority') is not None and 'priorities' not in g: g['priority'] = d['uniform_priority']
    if d.get('face_textures') is not None and any(t != -1 for t in d['face_textures']): g['face_textures'] = d['face_textures']
    Path(path).write_bytes(native_codec.model(g))
    return Path(path)


def geometry(d):
    V = np.array(d['vertices'], np.int64); F = np.array(d['faces'], np.int64)
    a, b, c = V[F[:, 0]].astype(float), V[F[:, 1]].astype(float), V[F[:, 2]].astype(float)
    cr = np.cross(b - a, c - a); nn = cr / np.maximum(np.linalg.norm(cr, axis=1), 1e-9)[:, None]
    f1, f2, ln, shared, _, _ = N.edges_by_position(V, F)
    dih = np.degrees(np.arccos(np.clip((nn[f1] * nn[f2]).sum(1), -1, 1)))
    cen = V[F].mean(1)
    convex = ((cen[f2] - cen[f1]) * nn[f1]).sum(1) < 0
    maxd = np.zeros(len(F)); np.maximum.at(maxd, f1, dih); np.maximum.at(maxd, f2, dih)
    crev = np.zeros(len(F), bool); cc = (dih >= 35) & ~convex; crev[f1[cc]] = True; crev[f2[cc]] = True
    return V, F, nn, f1, f2, dih, maxd, crev


def split45(d, thr=45.0):
    """duplicate a vertex once per smooth fan: corners (face, vertex) joined only across shared edges < thr deg."""
    V, F, nn, f1, f2, dih, maxd, crev = geometry(d)
    nf = len(F)
    parent = np.arange(nf * 3)

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    corner = {}
    for fi in range(nf):
        for k in range(3):
            corner[(fi, int(F[fi, k]))] = fi * 3 + k
    for a_, b_, dd in zip(f1, f2, dih):
        if dd >= thr:
            continue
        for v in set(F[a_].tolist()) & set(F[b_].tolist()):
            ra, rb = find(corner[(a_, v)]), find(corner[(b_, v)])
            if ra != rb: parent[max(ra, rb)] = min(ra, rb)
    verts = [list(v) for v in d['vertices']]; skins = list(d['vertex_skins'])
    first = {}; newid = {}
    faces = []
    for fi in range(nf):
        row = []
        for k in range(3):
            v = int(F[fi, k]); r = find(fi * 3 + k)
            if r not in newid:
                if v not in first:
                    first[v] = r; newid[r] = v
                else:
                    newid[r] = len(verts); verts.append(list(d['vertices'][v])); skins.append(skins[v])
            row.append(newid[r])
        faces.append(tuple(row))
    return verts, faces, skins, len(verts) - len(d['vertices'])


def role_paint(d):
    """C: value / saturation only, from the 15-boss census (dark-dead L<=12 median 4.7% of area, ours 38%; dark-face
    saturation median ~2.5-3, ours 1.0; within-material up-facing correlation median ~+0.2, ours ~0; side-sun ~0)."""
    V, F, nn, f1, f2, dih, maxd, crev = geometry(d)
    h, s, l = (x.astype(np.int64) for x in N.hsl(d['colors']))
    glow = s >= 6
    up = -nn[:, 1]
    l2 = l.copy(); s2 = s.copy()
    body = ~glow
    dk = body & (l <= 20)
    l2[dk] = 13 + np.rint((l[dk] - 5) * 11 / 15).astype(np.int64)      # ramp 5..20 -> 13..24, order kept
    l2[body] = l2[body] + np.rint(5 * up[body]).astype(np.int64)        # within-material vertical light, +-5
    l2[body & crev] -= 4                                                # concave >= 35 deg crevices hold shadow
    l2[body & ~crev] = np.maximum(l2[body & ~crev], 13)
    l2[body] = np.clip(l2[body], 9, 120)
    s2[body & (l2 <= 24) & (s <= 1)] = 2                                # same hue, one step more chroma in the darks
    return N.pack(h, s2, l2), dict(dark_lifted=int(dk.sum()), crevice_faces=int((body & crev).sum()))


def pale_accent(d, colors=None):
    """P: the light neutral accent every real boss but Branda / Tekton carries (bone, teeth, horn, metal: L >= 70,
    s <= 1; median 5.5% of area): Vaelgor's horn / spike / claw family (hue 6, s <= 1) on edges >= 60 deg,
    L 34..54 -> 78..90."""
    V, F, nn, f1, f2, dih, maxd, crev = geometry(d)
    h, s, l = (x.astype(np.int64) for x in N.hsl(d['colors'] if colors is None else colors))
    h0, s0, l0 = (x.astype(np.int64) for x in N.hsl(d['colors']))
    sel = (h0 == 6) & (s0 <= 1) & (maxd >= 60)
    l = l.copy(); l[sel] = np.clip(78 + np.rint((l0[sel] - 34) * 0.6).astype(np.int64), 78, 90)
    s = s.copy(); s[sel] = 1
    a_, b_, c_ = V[F[:, 0]].astype(float), V[F[:, 1]].astype(float), V[F[:, 2]].astype(float)
    area = 0.5 * np.linalg.norm(np.cross(b_ - a_, c_ - a_), axis=1)
    return N.pack(h, s, l), dict(faces=int(sel.sum()), area_share=float(area[sel].sum() / area.sum()))


def flat_facets(d, target=0.10, glow=False):
    """render type 1. glow=False: the brief's 'Kragox-style chitin/armour facets' = the non-glow faces on the sharpest
    edges, taken in order of incident dihedral until they cover `target` of the area (flesh stays smooth).
    glow=True: what Kragox ACTUALLY does (raw-checks.json: 207 of its 236 opaque flat faces are glow paint, s 6-7):
    flat on the glow / crystal faces only."""
    V, F, nn, f1, f2, dih, maxd, crev = geometry(d)
    h, s, l = N.hsl(d['colors'])
    a_, b_, c_ = V[F[:, 0]].astype(float), V[F[:, 1]].astype(float), V[F[:, 2]].astype(float)
    area = 0.5 * np.linalg.norm(np.cross(b_ - a_, c_ - a_), axis=1)
    rt = np.array(d['render_types'] or [0] * len(F), np.int64)
    if glow:
        sel = s >= 6
    else:
        order = np.argsort(-maxd); order = order[s[order] < 6]
        cum = np.cumsum(area[order]) / area.sum()
        sel = np.zeros(len(F), bool); sel[order[:int(np.searchsorted(cum, target)) + 1]] = True
    rt[sel] = 1
    return rt, dict(faces=int(sel.sum()), area_share=float(area[sel].sum() / area.sum()),
                    min_dihedral=float(maxd[sel].min()))


def build():
    d = load()
    info = {}
    p = {}
    p['A'] = encode(d, OUT / 'A.bin')
    verts, faces, skins, added = split45(d)
    p['B'] = encode(d, OUT / 'B.bin', verts=verts, faces=faces, vskins=skins); info['B_added_vertices'] = added
    cC, info['C'] = role_paint(d); p['C'] = encode(d, OUT / 'C.bin', colors=cC)
    rt, info['E'] = flat_facets(d); p['E'] = encode(d, OUT / 'E.bin', rtypes=rt)
    rt2, info['E2'] = flat_facets(d, glow=True); p['E2'] = encode(d, OUT / 'E2.bin', rtypes=rt2)
    cP, info['P'] = pale_accent(d); p['P'] = encode(d, OUT / 'P.bin', colors=cP)
    cF, _ = pale_accent(d, cC); p['F'] = encode(d, OUT / 'F.bin', colors=cF)
    p['FB'] = encode(d, OUT / 'FB.bin', verts=verts, faces=faces, vskins=skins, colors=cF)
    return p, info


VARIANTS = {'A': (0, 0), 'B': (0, 0), 'C': (0, 0), 'D': (25, 20), 'E': (0, 0), 'E2': (0, 0), 'P': (0, 0), 'F': (25, 20), 'F15': (15, 20), 'FB': (25, 20)}


def pack(p):
    sub = json.loads((VB / 'submission-final.json').read_text())
    man = dict(models={}, npcs={}, sequences={}, bases={})
    ids = {}
    mid, nid = 64300, 17300
    for v in ('A', 'B', 'C', 'E', 'E2', 'P', 'F', 'FB'):
        man['models'][str(mid)] = str(p[v]); ids['model_' + v] = mid; mid += 1
    for sid, rel in sub['sequences'].items():
        if int(sid) in (sub['stand'], sub['walk']):
            man['sequences'][sid] = str(VB / rel)
    for bid, rel in sub['bases'].items():
        man['bases'][bid] = str(VB / rel)
    rows = [(v, {'D': 'A', 'F15': 'F'}.get(v, v), a, c) for v, (a, c) in VARIANTS.items()] + [(f'sweep_{a}_{c}', 'A', a, c) for a, c in SWEEP]
    for key, mv, a, c in rows:
        man['npcs'][str(nid)] = dict(name=f'Vaelgor v3 N4 {key}', models=[ids['model_' + mv]], size=sub['size'],
                                     scale=list(sub['scale']), ambient=a, contrast=c, zbuffer=True, recolor=[],
                                     stand=sub['stand'], walk=sub['walk'])
        ids[key] = dict(npc=nid, model=ids['model_' + mv], ambient=a, contrast=c); nid += 1
    mf = N.WORK / 'cache-n4.manifest.json'; mf.write_text(json.dumps(man, indent=1))
    out = N.WORK / 'cache-n4'
    if out.exists():
        import shutil; shutil.rmtree(out)
    r = subprocess.run([N.PY, '-I', '-B', str(N.B / 'research-effects2/fxpack.py'), N.CACHE, str(out), str(mf)],
                       capture_output=True, text=True)
    (N.WORK / 'cache-n4.pack.log').write_text(r.stdout + r.stderr)
    if r.returncode: raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    ids['cache'] = str(out); ids['stand'] = sub['stand']
    N.jdump(N.DATA / 'variant-ids.json', ids)
    return ids


def defs(p):
    """text definitions (asset_npc def:) so the audit reads each variant's assembled client mesh."""
    out = {}
    for key, (a, c) in VARIANTS.items():
        f = N.WORK / 'defs' / f'vaelgor-{key}.def'
        f.write_text('\n'.join([f'name=vaelgor-{key}', 'models=' + Path(p[{'D': 'A', 'F15': 'F'}.get(key, key)]).as_posix(), f'ambient={a}', f'contrast={c}',
                                'scale=128,128', 'size=5', 'zbuffer=1']) + '\n')
        out[key] = f
    return out


if __name__ == '__main__':
    p, info = build()
    ids = pack(p)
    N.jdump(N.DATA / 'variants-build.json', dict(info=info, files={k: str(v) for k, v in p.items()}, ids=ids))
    print(json.dumps(info), json.dumps(ids)[:400])
