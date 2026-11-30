"""blender_preflight.py: one-call craft diagnostics BEFORE saving / exporting.  Proxies, not the gates.

Inside Blender:
    import sys; sys.path.insert(0, r'<ROOT>\\studies\\tools-blender-craft')
    from blender_preflight import preflight
    rows = preflight(bpy.data.collections['Dropped'].objects, mode='ground')   # or one object; prints a table
Outside Blender, on an exported model (venv):
    P blender_preflight.py MODEL.bin --mode equipment|ground|boss|scenery [--json OUT.json]

Modes: boss | equipment (worn) | ground (a dropped item) | scenery. Each row: value, the band it is read against
(where the band comes from), and OK / LOOK / FAIL. FAIL = a hard fault (inside-out shell, unwelded duplicate
positions, zero-area faces after integer rounding, floating detached shell, base not on the floor where it must be).
LOOK = outside a measured real band: look at the render, it is not a verdict. The real gates still decide what
they decide: tools/gate.py, research-clean/cleancheck.py, research-gap/gapcheck.py. Nothing here is acceptance.

Proxies and their sources:
  firm folds    in-colour edge length folded 30-50 deg / in-colour length; cleancheck line 3, real 24: 0.058-0.199
  concave       in-colour edge length folded <= -30 deg / in-colour length; gapcheck C9, real cut 0.047 (p10 0.033)
  largest shell share of faces in the largest welded piece; cleancheck line 4, real 0.655-1.0
  sunk small    closed shells <= 6% of faces with >= 10% of their vertices inside another shell; cleancheck line 5
  floating      shells that touch nothing (no vertex within 1.5 units, no edge through another shell): detached trim
  axis / up     form_study: area square to the model's axes (10 deg) / facing straight up or down (15 deg);
                real ground pieces 0.01-0.08 / 0.01-0.14 (JAGEX-CRAFT.md 2.2); limits 0.12 / 0.15
  seam break    share of part-boundary edge length where paint changes (needs part tags); real within-material
                change 0.16-0.39 (PAINT-STUDY.md); a seam that never changes paint reads as one lump
  budget        dark L < 20 / accent s >= 5 / mass; real gear dark 0.02-0.44 (PAINT-STUDY.md)
  flat change   paint change inside flat areas (folds < 8 deg); real gear 0.10-0.25, Rework quiver 0.02-0.05
"""
import collections
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import craftgeo as G

MODES = ('boss', 'equipment', 'ground', 'scenery')


def _closed(F):
    und = collections.Counter()
    for f in F:
        for k in range(3):
            a, b = f[k], f[(k + 1) % 3]
            und[(min(a, b), max(a, b))] += 1
    return all(c == 2 for c in und.values()), und


def _inside(points, V, F):
    """ray-parity inside test (+x ray) of points against a closed triangle set (numpy)."""
    T = V[F]
    e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]
    d = np.array([1.0, 0.0137, 0.0071]); d /= np.linalg.norm(d)
    p = np.cross(d, e2); det = (e1 * p).sum(1)
    ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    res = []
    for o in points:
        s = o - T[:, 0]; u = (s * p).sum(1) * inv
        q = np.cross(s, e1); v = (q @ d) * inv; t = (e2 * q).sum(1) * inv
        res.append(int((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6)).sum()) % 2 == 1)
    return np.array(res)


def _edges_cross(V, Fa, Fb):
    """does any edge of triangle set Fa pass through any triangle of Fb (Moller-Trumbore on segments)?"""
    E = np.unique(np.sort(np.concatenate([Fa[:, [0, 1]], Fa[:, [1, 2]], Fa[:, [2, 0]]]), axis=1), axis=0)
    P0, P1 = V[E[:, 0]], V[E[:, 1]]
    T = V[Fb]
    lo, hi = np.minimum(P0, P1).min(0) - 1, np.maximum(P0, P1).max(0) + 1
    keep = ((T.max(1) >= lo) & (T.min(1) <= hi)).all(1)
    T = T[keep]
    if not len(T):
        return False
    e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]
    for a, b in zip(P0, P1):
        d = b - a
        p = np.cross(d, e2); det = (e1 * p).sum(1)
        ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        s = a - T[:, 0]; u = (s * p).sum(1) * inv
        q = np.cross(s, e1); v = (q @ d) * inv; t = (e2 * q).sum(1) * inv
        if (ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t >= -1e-6) & (t <= 1 + 1e-6)).any():
            return True
    return False


def check_arrays(V, F, colors=None, textures=None, parts=None, mode='equipment', duplicates=0):
    """V game units y-up, F outward triangles (welded), colors 16-bit HSL per triangle, parts per triangle."""
    if mode not in MODES:
        raise ValueError(mode)
    V = np.asarray(V, float); F = np.asarray(F, int)
    rows = []

    def row(name, value, band, status):
        rows.append(dict(check=name, value=value, band=band, status=status))
    n, c, area = G.face_frame(V, F)
    Vi = np.round(V)
    tri_i = Vi[F]
    zero = int((np.linalg.norm(np.cross(tri_i[:, 1] - tri_i[:, 0], tri_i[:, 2] - tri_i[:, 0]), axis=1) == 0).sum())
    welded = len(np.unique(Vi[np.unique(F)], axis=0))
    row('triangles', len(F), {'boss': '1500-6000 typical', 'equipment': '150-900 typical', 'ground': '150-900 typical',
                              'scenery': 'per gate band'}[mode], 'OK')
    row('vertices after integer weld', welded, 'informational', 'OK')
    row('shared-position vertices (unwelded)', duplicates, '0', 'OK' if duplicates == 0 else 'FAIL')
    row('zero-area triangles after integer rounding', zero, '0', 'OK' if zero == 0 else 'FAIL')
    closed, und = _closed(F)
    directed = collections.Counter()
    for f in F:
        for k in range(3):
            directed[(f[k], f[(k + 1) % 3])] += 1
    flipped = sum(1 for e, k in directed.items() if k > 1)
    row('same-direction shared edges (winding flips)', flipped, '0', 'OK' if flipped == 0 else 'FAIL')
    row('outward score', round(G.outward_score(V, F), 3), '> 0 (normals out)', 'OK' if G.outward_score(V, F) > 0 else 'FAIL')
    # shells
    lab = G.shells(F, len(V))
    cnt = collections.Counter(lab.tolist())
    big = cnt.most_common(1)[0][0]
    row('largest shell share of faces', round(cnt[big] / len(F), 3), 'real 0.655-1.0 (cleancheck 4)',
        'OK' if cnt[big] / len(F) >= 0.655 else 'LOOK')
    sunk = floating = 0
    vsh = {}
    for s in cnt:
        vsh[s] = np.unique(F[lab == s])
    allpos = {s: V[v] for s, v in vsh.items()}
    for s, k in cnt.items():
        if s == big:
            continue
        others = np.concatenate([allpos[o] for o in cnt if o != s])
        dmin = min(np.min(np.linalg.norm(others - p, axis=1)) for p in allpos[s][:64])
        Fo = F[lab != s]
        touching = dmin <= 1.5 or _edges_cross(V, F[lab == s], Fo) or _edges_cross(V, Fo, F[lab == s])
        if not touching:
            floating += 1
        if k <= 0.06 * len(F):
            cl, _ = _closed(F[lab == s])
            if cl and _inside(allpos[s], V, Fo).mean() >= 0.10:
                sunk += 1
    row('shells', len(cnt), 'informational', 'OK')
    row('floating detached shells', floating, '0', 'OK' if floating == 0 else 'FAIL')
    row('small closed shells sunk into another', sunk, 'real 0-10 pieces; small lumps read stuck-on (cleancheck 5-7)',
        'OK' if sunk == 0 else 'LOOK')
    # folds
    fa, fb, ln, dih = G.edges(V, F)
    col = np.asarray(colors) if colors is not None else np.zeros(len(F), int)
    same = col[fa] == col[fb]
    L = max(ln[same].sum(), 1e-9)
    firm = float(ln[same & (np.abs(dih) >= 30) & (np.abs(dih) < 50)].sum() / L)
    conc = float(ln[same & (dih <= -30)].sum() / L)
    row('firm folds 30-50 deg (in colour)', round(firm, 3), 'real 0.058-0.199 (cleancheck 3)',
        'OK' if 0.058 <= firm <= 0.199 else 'LOOK')
    row('concave folds <= -30 deg (in colour)', round(conc, 3), 'real cut >= 0.047 (gapcheck C9, creatures)',
        ('OK' if conc >= 0.047 else 'LOOK') if mode == 'boss' else 'INFO')
    # form
    sys.path.insert(0, str(HERE))
    import osrs_mesh as om
    fn = om.form_numbers(V, F)
    if mode in ('equipment', 'ground'):
        row('axis_share (square to own axes)', round(fn['axis_share'], 3), '<= 0.12 (real ground 0.01-0.08)',
            'OK' if fn['axis_share'] <= 0.12 else 'LOOK')
        row('up_share (facing straight up/down)', round(fn['up_share'], 3), '<= 0.15 (real 0.01-0.14)',
            'OK' if fn['up_share'] <= 0.15 else 'LOOK')
    if mode == 'ground':
        row('principal-axis tilt (deg)', round(fn['tilt_deg'], 1), '<= 4 (real ground items lie level)',
            'OK' if fn['tilt_deg'] <= 4 else 'LOOK')
    lo = V[np.unique(F)].min(0); hi = V[np.unique(F)].max(0)
    row('extent x / y / z (game units)', [round(float(x)) for x in hi - lo], 'informational', 'OK')
    if mode in ('ground', 'boss', 'scenery'):
        row('base height (lowest y)', round(float(lo[1]), 2), '0 (on the floor)', 'OK' if round(lo[1]) == 0 else 'FAIL')
    # paint
    if colors is not None:
        h, s_, l = G.hsl_split(col)
        A = area.sum()
        tex = np.asarray(textures) if textures is not None else np.full(len(F), -1)
        bud = dict(dark=float(area[l < 20].sum() / A), accent=float(area[(l >= 20) & (s_ >= 5)].sum() / A),
                   mass=float(area[(l >= 20) & (s_ < 5)].sum() / A))
        row('budget dark / mass / accent', {k: round(v, 3) for k, v in bud.items()},
            'real gear dark 0.02-0.44, accent 0-0.39 (PAINT-STUDY.md)', 'OK' if bud['dark'] <= 0.44 else 'LOOK')
        fam = collections.defaultdict(set)
        for hh, ss, ll in zip(h, s_, l):
            fam[(int(hh), int(ss))].add(int(ll))
        single = all(len(v) == 1 for v in fam.values())
        row('lightness steps inside a hue', max(len(v) for v in fam.values()), '>= 4 (real main ramps 4-22 tones)',
            'LOOK' if single or max(len(v) for v in fam.values()) < 4 else 'OK')
        chg = (col[fa] != col[fb]) | (tex[fa] != tex[fb])
        flat = np.abs(dih) < 8
        fl = float(ln[flat & chg].sum() / max(ln[flat].sum(), 1e-9))
        row('paint change inside flat areas', round(fl, 3), 'real gear 0.10-0.25 (Rework quiver 0.02-0.05)',
            'OK' if 0.08 <= fl <= 0.30 else 'LOOK')
        row('textured share of area', round(float(area[tex >= 0].sum() / A), 3),
            'real top gear 0.00; worn cape slot 5% of items (texture discards HSL)', 'INFO')
        if parts is not None:
            P = np.asarray(parts, object)
            seam = P[fa] != P[fb]
            if seam.any():
                sb = float(ln[seam & chg].sum() / ln[seam].sum())
                row('seam break: paint change on part boundaries', round(sb, 3), '>= 0.5 (seams should read)',
                    'OK' if sb >= 0.5 else 'LOOK')
    return rows


def print_rows(rows, title=''):
    if title:
        print('PREFLIGHT', title)
    for r in rows:
        v = r['value']
        print(f"  {r['status']:5s} {r['check']:46s} {str(v):28s} {r['band']}")
    bad = [r for r in rows if r['status'] == 'FAIL']
    look = [r for r in rows if r['status'] == 'LOOK']
    print(f"  => {len(bad)} FAIL, {len(look)} LOOK" + ('' if bad else '  (no hard fault; still only ready to SHOW)'))


def preflight(objs, mode='equipment', tag=None, title=None, quiet=False):
    """Inside Blender. objs: an object or iterable of mesh objects (evaluated with modifiers). tag(ob, poly) -> part
    (default: osrs_mesh part attribute when present, else the object's name)."""
    import bpy
    import osrs_paint as op
    from mathutils import Vector
    if hasattr(objs, 'type'):
        objs = [objs]
    objs = [o for o in objs if o.type == 'MESH']
    V, F, src = op.mesh_arrays(objs)
    # unwelded duplicates inside one object (export would weld them silently: seams that should be one skin)
    dup = 0
    for ob in objs:
        keys = collections.Counter(tuple(round(c * 128, 2) for c in (ob.matrix_world @ v.co)) for v in ob.data.vertices)
        dup += sum(k - 1 for k in keys.values() if k > 1)
    # weld at whole game units exactly as blender_export / author.Mesh.vert does (a triangle that collapses here is
    # silently dropped by the exporter: preflight reports it instead)
    key = np.round(V)
    uniq, inv = np.unique(key, axis=0, return_inverse=True)
    Fw = inv.ravel()[F]
    colors, textures, parts = [], [], []
    for ob, pi in src:
        poly = ob.data.polygons[pi]
        name = ob.data.materials[poly.material_index].name if ob.data.materials else 'hsl_0_0_62'
        m = op.MAT.fullmatch(name)
        colors.append(G.pack(int(m[1]), int(m[2]), int(m[3])) if m else 0)
        textures.append(int(m[7]) if m and m[7] else -1)
        if tag:
            parts.append(tag(ob, pi))
        elif 'part' in ob.data.attributes and 'part_tags' in ob:
            parts.append(ob.name + ':' + ob['part_tags'][ob.data.attributes['part'].data[pi].value])
        else:
            parts.append(ob.name)
    rows = check_arrays(uniq, Fw, colors, textures, parts, mode, duplicates=dup)
    if not quiet:
        print_rows(rows, title or ', '.join(o.name for o in objs[:3]) + (' ...' if len(objs) > 3 else ''))
    return rows


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('model'); ap.add_argument('--mode', default='equipment', choices=MODES)
    ap.add_argument('--json')
    a = ap.parse_args()
    sys.path.insert(0, str(HERE.parents[1] / 'tools'))
    import osrscache as OC
    m = G.from_cache(OC.decode_model(Path(a.model).read_bytes()), keep_translucent=True)
    k = m['keep']
    rows = check_arrays(m['V'], m['F'][k], m['colors'][k], m['textures'][k], None, a.mode)
    print_rows(rows, a.model + f'  (mode {a.mode})')
    if a.json:
        Path(a.json).write_text(json.dumps(rows, indent=1, default=str), encoding='utf-8')
    sys.exit(1 if any(r['status'] == 'FAIL' for r in rows) else 0)


if __name__ == '__main__':
    main()
