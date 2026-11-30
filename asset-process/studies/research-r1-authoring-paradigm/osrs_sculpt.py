"""osrs_sculpt.py - R1 geometry-craft module for Blender 5.2 (headless).   STATUS: UNTESTED (no owner verdict on
anything built with it).

Three parts:
  1. DIAGNOSE  game_mesh(), topology(), render_views(), render(), edge_tubes(), wire_copy()
               load any model in game units, measure how it is BUILT (shells, open edges, stacked layers and their
               step in units, never-seen triangles, chamfer strips, crease runs, triangle-size range, silhouette
               spend) and render wire-over-clay / matcap / triangle-budget maps with Workbench, headless.
  2. AUTHOR    Kit, ring_loft(), plate_with_holes(), band(), horn(), collar(), section_loft(), prism(), solidify(),
               orient_out(), kit_object(), cut_hidden()
               explicit low-poly parts placed by vertex in game units (Paradigm C). Part A found the real helms are
               ONE skin, so a multi-shell kit is NOT the measured Jagex practice for helms; cut_hidden() removes
               what the parts cover (Sol Heredit keeps 8% hidden, Kaelith v3 40%).
  3. REDUCE    modifier_bake(), osrs_reduce(), weld_snap(), to_export_scale()
               bake a Blender modifier stack (Paradigm B) in world units and bring it to an OSRS budget (planar
               dissolve, folds >= 28 deg protected as seams, collapse decimate), then snap to whole units.
               Paradigm B lost the shootout; these are kept because the reduction is still useful on SMALL parts.

Coordinates: everything here is GAME UNITS with Blender X = game x, Blender Y = game z (front of a worn item is
-Y), Blender Z = game height. (The exporter in tools/blender_export.py wants 1 BU = 128 units: call
to_export_scale() on a copy before exporting.) Cache faces keep their stored winding in this mapping.

Import inside Blender:  sys.path.insert(0, r'<ROOT>/studies/research-r1-authoring-paradigm');
                        import osrs_sculpt as S
"""
import math, colorsys, json
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

# ----------------------------------------------------------------------------------------------- 1. DIAGNOSE

def game_mesh(name, V, F, flat=None, rgb=None, coll=None):
    """V: (x, y_up, z) game units; F: cache triangles in stored winding. Faces smooth unless flat[i] (render type 1),
    exactly as the client shades them (vertex normals averaged over faces sharing a vertex INDEX)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, z, y) for x, y, z in V], [], [tuple(f) for f in F])
    me.validate(clean_customdata=False)
    sm = [not (flat and flat[i]) for i in range(len(me.polygons))]
    me.polygons.foreach_set('use_smooth', sm)
    if rgb is not None:
        a = me.color_attributes.new('paint', 'FLOAT_COLOR', 'CORNER')
        cols = []
        for p in me.polygons:
            c = rgb[p.index] if p.index < len(rgb) else (0.5, 0.5, 0.5)
            cols += [(*c, 1.0)] * p.loop_total
        a.data.foreach_set('color', [v for c in cols for v in c])
    me.update()
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def arrays(ob, world=True):
    me = ob.data
    V = np.array([v.co[:] for v in me.vertices], float)
    if world:
        M = np.array(ob.matrix_world)
        V = V @ M[:3, :3].T + M[:3, 3]
    F = np.array([p.vertices[:] for p in me.polygons], int)
    return V, F


def _uf(n):
    p = list(range(n))
    def find(x):
        while p[x] != x:
            p[x] = p[p[x]]; x = p[x]
        return x
    def union(a, b):
        a, b = find(a), find(b)
        if a != b: p[max(a, b)] = min(a, b)
    return find, union


def _edges(F):
    E = {}
    for fi, f in enumerate(F):
        for k in range(3):
            a, b = int(f[k]), int(f[(k + 1) % 3])
            E.setdefault((min(a, b), max(a, b)), []).append(fi)
    return E


def topology(V, F, flat=None, step_cap=12.0):
    """Construction measurements on a triangle mesh (game units). Returns a dict + per-face class arrays.
    Every number is a description of HOW the mesh is built, not a quality score."""
    V = np.asarray(V, float); F = np.asarray(F, int)
    nF = len(F)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    # cache winding is outward with y DOWN; in this y-up frame the outward normal is (c - a) x (b - a)
    cr = np.cross(c - a, b - a); ar = np.linalg.norm(cr, axis=1) / 2
    N = cr / np.maximum(2 * ar, 1e-9)[:, None]
    cen = (a + b + c) / 3
    good = ar > 1e-6
    # shells by stored index sharing, and by welded position
    find, union = _uf(len(V))
    for f in F: union(f[0], f[1]); union(f[0], f[2])
    shell_of_face = np.array([find(f[0]) for f in F])
    keys, inv = np.unique(np.round(V, 3), axis=0, return_inverse=True)
    dup_positions = int(len(V) - len(keys))
    findw, unionw = _uf(len(keys))
    for f in F: unionw(inv[f[0]], inv[f[1]]); unionw(inv[f[0]], inv[f[2]])
    wshell = np.array([findw(inv[f[0]]) for f in F])
    sh_ids, sh_idx, sh_counts = np.unique(shell_of_face, return_inverse=True, return_counts=True)
    E = _edges(F)
    boundary = sum(1 for v in E.values() if len(v) == 1)
    nonman = sum(1 for v in E.values() if len(v) > 2)
    open_shells = len({shell_of_face[v[0]] for v in E.values() if len(v) == 1})
    # dihedral per manifold edge, signed (+ convex fold, - concave)
    fold = np.zeros(nF)                  # max |fold| per face
    convex_fold_edges = {}
    edge_angle = {}
    for (i, j), fs in E.items():
        if len(fs) != 2: continue
        f, g = fs
        cosang = float(np.clip(N[f] @ N[g], -1, 1))
        ang = math.degrees(math.acos(cosang))
        s = 1.0 if (cen[g] - cen[f]) @ N[f] < 1e-9 else -1.0
        edge_angle[(i, j)] = s * ang
        fold[f] = max(fold[f], ang); fold[g] = max(fold[g], ang)
    # planar regions (dihedral < 4 deg, same shell)
    findp, unionp = _uf(nF)
    for (i, j), fs in E.items():
        if len(fs) == 2 and abs(edge_angle[(i, j)]) < 4: unionp(fs[0], fs[1])
    reg = np.array([findp(f) for f in range(nF)])
    r_ids, r_inv, r_cnt = np.unique(reg, return_inverse=True, return_counts=True)
    r_area = np.bincount(r_inv, ar)
    broad = r_cnt[r_inv] >= 4
    # chamfer strips: a planar region bounded by >= 2 near-parallel CONVEX folds of 15..75 deg, narrow across them
    strip_face = np.zeros(nF, bool); strip_widths = []
    reg_edges = {}
    for (i, j), fs in E.items():
        if len(fs) != 2: continue
        ang = edge_angle[(i, j)]
        if 15 <= ang <= 75:
            for f in fs:
                reg_edges.setdefault(r_inv[f], []).append((i, j))
    for r, es in reg_edges.items():
        if len(es) < 2 or r_cnt[r] > 6: continue
        dirs = [(V[j] - V[i]) / max(np.linalg.norm(V[j] - V[i]), 1e-9) for i, j in es]
        best = None
        for p in range(len(es)):
            for q in range(p + 1, len(es)):
                if abs(dirs[p] @ dirs[q]) > 0.85 and len(set(es[p]) & set(es[q])) == 0:
                    i0, j0 = es[p]; m = (V[es[q][0]] + V[es[q][1]]) / 2
                    d = m - V[i0]; w = np.linalg.norm(d - (d @ dirs[p]) * dirs[p])
                    L = max(np.linalg.norm(V[j0] - V[i0]), np.linalg.norm(V[es[q][1]] - V[es[q][0]]))
                    if w < 0.5 * L and (best is None or w < best): best = w
        if best is not None:
            strip_face[r_inv == r] = True; strip_widths.append(best)
    # stacked plates: cast inward from every face; classify the first hit
    bvh = BVHTree.FromPolygons([tuple(p) for p in V], [tuple(map(int, f)) for f in F], all_triangles=True)
    step = np.full(nF, np.nan); thick = np.full(nF, np.nan); layer_other_shell = np.zeros(nF, bool)
    for f in range(nF):
        if not good[f]: continue
        n = Vector(N[f]); o = Vector(cen[f]) - n * 0.02
        loc, nor, idx, dist = bvh.ray_cast(o, -n, step_cap)
        if idx is None: continue
        d = float(N[idx] @ N[f])
        if d > 0.5:                       # an outward-facing surface under this one: a stacked layer
            step[f] = dist; layer_other_shell[f] = shell_of_face[idx] != shell_of_face[f]
        elif d < -0.5 and shell_of_face[idx] == shell_of_face[f]:
            thick[f] = dist               # back of its own solid; look for a layer under the solid
            loc2, nor2, idx2, dist2 = bvh.ray_cast(loc - n * 0.02, -n, step_cap)
            if idx2 is not None and float(N[idx2] @ N[f]) > 0.5:
                step[f] = dist + dist2; layer_other_shell[f] = shell_of_face[idx2] != shell_of_face[f]
    stacked = ~np.isnan(step)
    # loft rings: per shell, cluster vertices in slices across the shell's principal axis
    ring_verts = 0; checked = 0
    for s in sh_ids:
        vids = np.unique(F[shell_of_face == s].ravel())
        if len(vids) < 24: continue
        P = V[vids]; Pc = P - P.mean(0)
        w, U = np.linalg.eigh(Pc.T @ Pc); ax = U[:, -1]
        t = Pc @ ax; order = np.argsort(t); ts = t[order]
        groups = np.split(order, np.nonzero(np.diff(ts) > 0.35)[0] + 1)
        checked += len(vids)
        e1 = U[:, 0]; e2 = U[:, 1]
        for g in groups:
            if len(g) < 6: continue
            ang = np.sort(np.arctan2(Pc[g] @ e2, Pc[g] @ e1))
            gaps = np.diff(np.concatenate([ang, [ang[0] + 2 * np.pi]]))
            if gaps.max() < math.radians(110): ring_verts += len(g)
    # triangle allocation classes
    cls = np.where(fold >= 25, 2, np.where(broad, 0, 1))   # 0 broad plane, 1 gentle, 2 fold
    cls = np.where(strip_face, 3, cls)                      # 3 chamfer strip
    tot = ar[good].sum()
    def share(mask):
        return dict(tris=round(float(mask.sum() / nF), 3), area=round(float(ar[mask].sum() / tot), 3))
    el = np.linalg.norm(V[np.array(list(E.keys()))[:, 0]] - V[np.array(list(E.keys()))[:, 1]], axis=1)
    big = sh_counts >= 4
    out = dict(
        V=len(V), F=nF, flat_share=round(float(np.mean(flat)) if flat is not None and len(flat) else 0.0, 3),
        dup_positions=dup_positions, shells=int(len(sh_ids)), shells_ge4=int(big.sum()), welded_shells=int(len(set(wshell))),
        largest_shell_share=round(float(sh_counts.max() / nF), 3), open_shells=open_shells,
        boundary_edges=boundary, nonmanifold_edges=nonman,
        stacked_share=round(float(ar[stacked].sum() / tot), 3),
        stacked_other_shell_share=round(float(ar[stacked & layer_other_shell].sum() / tot), 3),
        step_median=round(float(np.nanmedian(step)), 2) if stacked.any() else None,
        step_p25_p75=[round(float(x), 2) for x in np.nanpercentile(step, [25, 75])] if stacked.any() else None,
        thickness_median=round(float(np.nanmedian(thick)), 2) if (~np.isnan(thick)).any() else None,
        solid_share=round(float(ar[~np.isnan(thick)].sum() / tot), 3),
        planar_regions=int(len(r_ids)), broad_planes_area=round(float(ar[broad].sum() / tot), 3),
        tris_per_region=round(nF / len(r_ids), 2),
        chamfer_strips=len(strip_widths), chamfer_width_median=round(float(np.median(strip_widths)), 2) if strip_widths else None,
        loft_ring_share=round(ring_verts / checked, 3) if checked else 0.0,
        alloc_broad=share(cls == 0), alloc_gentle=share(cls == 1), alloc_fold=share(cls == 2), alloc_strip=share(cls == 3),
        edge_len_cv=round(float(el.std() / el.mean()), 3), tri_area_cv=round(float(ar.std() / ar.mean()), 3),
        size=[round(float(x), 1) for x in V.max(0) - V.min(0)],
    )
    ang = np.array(list(edge_angle.values())); ekeys = list(edge_angle.keys())
    elen = np.array([np.linalg.norm(V[i] - V[j]) for i, j in ekeys]) if ekeys else np.zeros(0)
    A = np.abs(ang)
    def eshare(m): return round(float(elen[m].sum() / max(elen.sum(), 1e-9)), 3)
    out.update(edge_flat=eshare(A < 8), edge_soft=eshare((A >= 8) & (A < 25)), edge_firm=eshare((A >= 25) & (A < 50)),
               edge_hard=eshare(A >= 50), edge_concave=eshare(ang <= -25),
               crease_density=round(float(elen[A >= 25].sum() / math.sqrt(tot)), 2))
    med = np.median(ar[good]) if good.any() else 1.0
    density = np.clip(np.log2(med / np.maximum(ar, 1e-6)), -3, 3)       # + small (budget spent), - big
    out['area_ratio_p90_p10'] = round(float(np.percentile(ar[good], 90) / max(np.percentile(ar[good], 10), 1e-9)), 1)
    hard = [k for k, a_ in edge_angle.items() if abs(a_) >= 40]
    # crease flow: chain creases (|fold| >= 30) through vertices, continuing along the straightest partner
    height = float(np.ptp(V[:, 1])) or 1.0
    cre = [k for k, a_ in edge_angle.items() if abs(a_) >= 30]
    at = {}
    for e in cre:
        for v in e: at.setdefault(v, []).append(e)
    def other(e, v): return e[1] if e[0] == v else e[0]
    def straight(e, v):          # best continuation of edge e through vertex v (turn < 40 deg), or None
        d0 = V[v] - V[other(e, v)]; d0 = d0 / max(np.linalg.norm(d0), 1e-9); best, bc = None, math.cos(math.radians(40))
        for g in at.get(v, []):
            if g == e: continue
            d1 = V[other(g, v)] - V[v]; d1 = d1 / max(np.linalg.norm(d1), 1e-9)
            if d0 @ d1 > bc: best, bc = g, d0 @ d1
        return best
    seen = set(); chains = []
    for e in cre:
        if e in seen: continue
        seen.add(e); L = np.linalg.norm(V[e[0]] - V[e[1]]); n = 1
        for v in e:
            cur, vv = e, v
            while True:
                g = straight(cur, vv)
                if g is None or g in seen: break
                seen.add(g); L += np.linalg.norm(V[g[0]] - V[g[1]]); n += 1
                vv = other(g, vv); cur = g
        chains.append((L, n))
    CL = np.array([c[0] for c in chains]) if chains else np.zeros(1)
    out.update(crease_chains=len(chains), crease_chain_median_rel=round(float(np.median(CL) / height), 3),
               crease_long_share=round(float(CL[CL >= 0.35 * height].sum() / max(CL.sum(), 1e-9)), 3),
               crease_segments_per_chain=round(float(np.mean([c[1] for c in chains])) if chains else 0, 2))
    # silhouette spend: share of triangles touching a contour edge, over 8 yaws at 15 deg elevation
    sil = np.zeros(nF)
    for yaw in range(8):
        az = yaw * math.pi / 4; dvec = np.array([math.sin(az) * math.cos(0.26), math.sin(0.26), -math.cos(az) * math.cos(0.26)])
        facing = N @ dvec > 0
        for (i, j), fs in E.items():
            if len(fs) == 1 or (len(fs) == 2 and facing[fs[0]] != facing[fs[1]]):
                for f in fs: sil[f] += 1
    out['silhouette_tri_share'] = round(float(np.mean(sil > 0)), 3)
    out['silhouette_tri_per_view'] = round(float(np.mean(np.minimum(sil, 8)) / 8), 3)
    out['tri_area_median'] = round(float(np.median(ar[good])), 2)
    # budget never seen: triangles no outside camera (16 yaws x pitch -20..70 deg) can see (front side, unoccluded)
    dirs = [np.array([math.sin(a) * math.cos(p), math.sin(p), -math.cos(a) * math.cos(p)])
            for a in np.linspace(0, math.tau, 16, endpoint=False) for p in np.radians([-20, 0, 20, 45, 70])]
    far = float(np.ptp(V, axis=0).max()) * 3
    seen_any = np.zeros(nF, bool)
    for f in range(nF):
        if not good[f]: seen_any[f] = True; continue
        for dv in dirs:
            if N[f] @ dv <= 0.05: continue
            o = Vector(cen[f] + dv * 0.05)
            hit = bvh.ray_cast(o, Vector(dv), far)
            if hit[2] is None: seen_any[f] = True; break
    out['hidden_tri_share'] = round(float(1 - seen_any.mean()), 3)
    out['hidden_area_share'] = round(float(ar[~seen_any].sum() / tot), 3)
    per_face = dict(hidden=~seen_any, cls=cls, shell=sh_idx, stacked=stacked, step=step, density=density, hard_edges=hard)
    return out, per_face


# ---- rendering (Workbench, transparent film; composed into boards outside Blender with PIL)

def _material(name, rgb):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1.0)
    return m


SHELL_HUES = [0.58, 0.08, 0.33, 0.83, 0.15, 0.5, 0.0, 0.7, 0.25, 0.92, 0.42, 0.75]
ALLOC_RGB = {0: (0.28, 0.45, 0.85), 1: (0.62, 0.62, 0.62), 2: (0.85, 0.25, 0.2), 3: (0.2, 0.8, 0.35)}


def colour_faces(ob, keys, palette):
    """Assign one Workbench material per key (face list order = polygon order)."""
    me = ob.data; me.materials.clear(); slot = {}
    for k in sorted(set(int(x) for x in keys)):
        slot[k] = len(me.materials); me.materials.append(_material(f'{ob.name}_{k}', palette(k)))
    me.polygons.foreach_set('material_index', [slot[int(k)] for k in keys])
    me.update()


def shell_palette(k):
    if k < 0: return (0.6, 0.6, 0.6)
    return colorsys.hsv_to_rgb(SHELL_HUES[k % len(SHELL_HUES)], 0.38, 0.86)


def wire_copy(ob, thickness):
    w = ob.copy(); w.data = ob.data.copy(); w.name = ob.name + '_wire'
    bpy.context.scene.collection.objects.link(w)
    w.data.materials.clear(); w.data.materials.append(_material('wire_black', (0.02, 0.02, 0.03)))
    md = w.modifiers.new('wf', 'WIREFRAME'); md.thickness = thickness; md.use_even_offset = True
    md.use_relative_offset = False; md.offset = 0.0; md.use_replace = True
    return w


def _camera(scene, objs, az_deg, el_deg, res, pad=1.08, focus=None):
    pts = []
    for o in objs:
        V, _ = arrays(o); pts.append(V)
    P = np.concatenate(pts)
    if focus is not None:                       # (centre, half) in Blender coords: frame only that box
        c, h = np.asarray(focus[0], float), float(focus[1])
        P = c + h * (np.array(list(np.ndindex(2, 2, 2)), float) * 2 - 1)
    az, el = math.radians(az_deg), math.radians(el_deg)
    # view direction: camera sits at front (-Y) rotated by az about Z, raised by el
    d = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)])
    up = np.array([0, 0, 1.0]); right = np.cross(up, d); right /= np.linalg.norm(right); upv = np.cross(d, right)
    u, v = P @ right, P @ upv
    cu, cv = (u.max() + u.min()) / 2, (v.max() + v.min()) / 2
    span = max(u.max() - u.min(), v.max() - v.min()) * pad
    cen = cu * right + cv * upv + (P @ d).mean() * d
    cam = scene.camera or bpy.data.objects.new('diagcam', bpy.data.cameras.new('diagcam'))
    if cam.name not in scene.collection.objects: scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = span; cam.data.clip_end = 1e5; cam.data.clip_start = 0.1
    loc = cen + d * (np.ptp(P @ d) + 1000)
    cam.location = Vector(loc)
    cam.rotation_euler = Vector(-d).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = scene.render.resolution_y = res
    return span


def render(path, objs, az=35, el=18, res=420, light='STUDIO', span=None, focus=None):
    """Workbench render of objs (others hidden). light 'STUDIO' (clay, material colours) or 'MATCAP'."""
    sc = bpy.context.scene
    for o in sc.objects:
        if o.type == 'MESH': o.hide_render = o not in objs
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = light
    if light == 'MATCAP':
        sh.studio_light = 'clay_studio.exr'; sh.color_type = 'SINGLE'; sh.single_color = (0.8, 0.8, 0.8)
    else:
        sh.studio_light = 'Default'; sh.color_type = 'MATERIAL'
    sh.show_cavity = False; sh.show_object_outline = False; sh.show_specular_highlight = light != 'MATCAP'
    sc.display.render_aa = '8'
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    s = _camera(sc, [o for o in objs if not o.name.endswith('_wire')], az, el, res, focus=focus)
    if span: sc.camera.data.ortho_scale = span
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    return s


def edge_tubes(name, V, edges, r, rgb=(0.9, 0.15, 0.1)):
    """Triangular-prism tubes along chosen edges (game units, game (x,y,z) -> Blender (x,z,y)) to draw creases."""
    VV, FF = [], []
    for i, j in edges:
        a = np.array([V[i][0], V[i][2], V[i][1]], float); b = np.array([V[j][0], V[j][2], V[j][1]], float)
        d = b - a; L = np.linalg.norm(d)
        if L < 1e-6: continue
        d /= L; t = np.cross(d, [0, 0, 1.0])
        if np.linalg.norm(t) < 0.1: t = np.cross(d, [1.0, 0, 0])
        t /= np.linalg.norm(t); u = np.cross(d, t)
        o = len(VV)
        for k in range(3):
            q = math.tau * k / 3; off = r * (math.cos(q) * t + math.sin(q) * u)
            VV += [tuple(a + off), tuple(b + off)]
        for k in range(3):
            k2 = (k + 1) % 3
            FF.append((o + 2 * k, o + 2 * k2, o + 2 * k2 + 1, o + 2 * k + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(VV, [], FF); me.update()
    ob = bpy.data.objects.new(name + '_wire', me); bpy.context.scene.collection.objects.link(ob)
    me.materials.append(_material('crease_red', rgb))
    return ob


DENSITY_STOPS = [(-3, (0.15, 0.25, 0.75)), (0, (0.75, 0.75, 0.72)), (3, (0.85, 0.1, 0.05))]


def density_palette(k):
    x = k / 4.0
    for (x0, c0), (x1, c1) in zip(DENSITY_STOPS, DENSITY_STOPS[1:]):
        if x <= x1:
            t = (x - x0) / (x1 - x0); return tuple(c0[i] + t * (c1[i] - c0[i]) for i in range(3))
    return DENSITY_STOPS[-1][1]


def render_views(stem, ob, per_face, az=35, el=18, res=420, wire=None, game_V=None, focus=None):
    """The three autopsy panels for one model: <stem>-wire.png (wire over clay, faces tinted by shell),
    <stem>-matcap.png, <stem>-alloc.png (triangle-size budget map: red = triangles 2-8x smaller than the model's
    median (budget spent here), grey = median, blue = 2-8x larger). Hard creases (>= 40 deg) drawn red on -wire."""
    V, _ = arrays(ob)
    size = float(np.ptp(V, axis=0).max()) if focus is None else 2 * focus[1]
    wire = wire or max(size * 0.0022, 0.06)
    shells = per_face['shell']
    # tint only the 11 largest shells, the rest grey
    order = np.argsort(-np.bincount(shells))[:11]
    key = np.array([int(np.nonzero(order == s)[0][0]) if s in order else -1 for s in shells])
    colour_faces(ob, key, shell_palette)
    w = wire_copy(ob, wire)
    extra = [edge_tubes(ob.name + '_crease', game_V, per_face['hard_edges'], wire * 1.4)] if game_V is not None else []
    span = render(f'{stem}-wire.png', [ob, w] + extra, az, el, res, focus=focus)
    render(f'{stem}-matcap.png', [ob], az, el, res, light='MATCAP', span=span, focus=focus)
    colour_faces(ob, np.round(per_face['density'] * 4).astype(int), density_palette)
    render(f'{stem}-alloc.png', [ob, w], az, el, res, span=span, focus=focus)
    for o in [w] + extra: bpy.data.objects.remove(o)
    return span


# ------------------------------------------------------------------------------------------------- 2. AUTHOR
# A Kit is a list of low-poly SHELLS, each (verts, faces, per-face tags). Nothing is fused. NOTE (Part A): the real
# helms measured are ONE skin (Torva 49446: 1 shell) - a kit of separate stacked shells is Paradigm C's hypothesis,
# not a measured Jagex practice. Sol Heredit (11 shells) does stack armour over a body, and cuts what is covered.

class Kit:
    def __init__(self):
        self.shells = []      # (V ndarray (n,3) game x,y_up,z ; F list of tuples ; tags list, one per face)

    def add(self, V, F, tag, mirror=False):
        """tag: one tag for the shell or a list (one per face). mirror=True also adds the x-mirrored copy."""
        V = np.asarray(V, float); F = [tuple(f) for f in F]
        tags = list(tag) if isinstance(tag, (list, tuple)) else [tag] * len(F)
        self.shells.append((V, F, tags))
        if mirror:
            self.shells.append((V * np.array([-1, 1, 1]), [tuple(reversed(f)) for f in F], tags))
        return self

    def arrays(self):
        Vs, Fs, tags, sid = [], [], [], []
        o = 0
        for k, (V, F, T) in enumerate(self.shells):
            Vs.append(V)
            for f, t in zip(F, T):
                Fs.append(tuple(i + o for i in f)); tags.append(t); sid.append(k)
            o += len(V)
        return np.concatenate(Vs), Fs, tags, sid

    def tris(self):
        V, F, tags, sid = self.arrays()
        out_F, out_t, out_s = [], [], []
        for f, t, s in zip(F, tags, sid):
            for k in range(1, len(f) - 1):
                out_F.append((f[0], f[k], f[k + 1])); out_t.append(t); out_s.append(s)
        return V, out_F, out_t, out_s


def orient_out(V, F, centre=None):
    """Flip every face if most of the area faces the centre (outward = plain cross product, y up)."""
    V = np.asarray(V, float); c = V.mean(0) if centre is None else np.asarray(centre, float)
    score = 0.0
    for f in F:
        for k in range(1, len(f) - 1):
            a, b, cc = V[f[0]], V[f[k]], V[f[k + 1]]
            score += np.cross(b - a, cc - a) @ ((a + b + cc) / 3 - c)
    return [tuple(f) for f in F] if score >= 0 else [tuple(reversed(f)) for f in F]


def ring_loft(rings, apex=None, close_bottom=False):
    """Skin through horizontal rings (each (m,3), same m, same order) bottom to top, optional apex point fan.
    Open bottom by default: real helms are open where nobody looks (Torva 4 open edges, Oathplate 146)."""
    R = [np.asarray(r, float) for r in rings]; m = len(R[0])
    V = list(np.concatenate(R)); F = []
    for r in range(len(R) - 1):
        for i in range(m):
            j = (i + 1) % m
            F.append((r * m + i, r * m + j, (r + 1) * m + j, (r + 1) * m + i))
    if apex is not None:
        V.append(np.asarray(apex, float)); t = len(V) - 1; top = (len(R) - 1) * m
        for i in range(m):
            F.append((top + i, top + (i + 1) % m, t))
    if close_bottom:
        F.append(tuple(range(m - 1, -1, -1)))
    V = np.array(V)
    return V, orient_out(V, F)


def plate_with_holes(outer, holes, zf, thickness, tags=('frame', 'rim', 'frame', 'void')):
    """A curved plate in the x-y plane (front = -z) with holes cut through (a visor frame round a T opening).
    outer / holes: lists of (x, y); zf(x, y) -> z of the front surface. Returns V, F, per-face tags:
    tags = (front surface, hole walls = the lip stepping back into the opening, outer rim wall, back surface)."""
    from mathutils.geometry import tessellate_polygon
    loops = [list(outer)] + [list(h) for h in holes]
    pts = [p for L in loops for p in L]
    tris = tessellate_polygon([[Vector((x, y, 0)) for x, y in L] for L in loops])
    n = len(pts)
    front = [(x, y, zf(x, y)) for x, y in pts]
    back = [(x, y, zf(x, y) + thickness) for x, y in pts]
    V = np.array(front + back, float); F = []; T = []
    for a, b, c in tris:
        f = (a, b, c)
        if np.cross(V[b] - V[a], V[c] - V[a])[2] > 0: f = (a, c, b)        # front faces look to -z
        F.append(f); T.append(tags[0])
        F.append(tuple(reversed([i + n for i in f]))); T.append(tags[3])
    o = 0
    for k, L in enumerate(loops):
        m = len(L); cen = np.mean(V[o:o + m], 0)
        for i in range(m):
            a, b = o + i, o + (i + 1) % m
            q = (a, b, b + n, a + n)
            mid = (V[a] + V[b]) / 2
            nrm = np.cross(V[b] - V[a], V[b + n] - V[a])
            outward = (mid - cen)[:2] @ nrm[:2] > 0
            if outward != (k == 0): q = tuple(reversed(q))   # rim faces away from the plate, hole walls face in
            F.append(q); T.append(tags[2] if k == 0 else tags[1])
        o += m
    return V, F, T


def _frames(path):
    P = np.asarray(path, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    ref = np.array([0, 1.0, 0]) if abs(T[0] @ [0, 1, 0]) < 0.9 else np.array([1.0, 0, 0])
    N = [np.cross(T[0], ref)]; N[0] /= np.linalg.norm(N[0])
    for i in range(1, len(P)):
        n = N[-1] - (N[-1] @ T[i]) * T[i]; N.append(n / np.linalg.norm(n))
    B = [np.cross(t, n) for t, n in zip(T, N)]
    return P, T, np.array(N), np.array(B)


def _orient_along(V, F, P):
    Fo = []
    for f in F:
        a, b, c = V[f[0]], V[f[1]], V[f[2]]
        cen = np.mean([V[i] for i in f], 0)
        k = np.argmin(np.linalg.norm(P - cen, axis=1))
        out = cen - P[k]
        if np.linalg.norm(out) < 0.25:                 # an end cap sits on the axis: face away from the middle
            out = cen - V.mean(0)
        Fo.append(tuple(f) if np.cross(b - a, c - a) @ out >= 0 else tuple(reversed(f)))
    return Fo


def horn(path, radii, sides=4, roll_deg=45.0, tip=True, flatten=1.0):
    """A swept horn/spike along path with few-sided sections (4 = rhombus: four crisp planar facets that each
    catch one tone) tapering to a tip point (path[-1]). Root end capped (it sits inside a flange or the skull)."""
    P, T, N, B = _frames(path)
    secs = []
    for p, n, b, r in zip(P[:len(radii)], N, B, radii):
        secs.append([p + r * math.cos(math.radians(roll_deg) + math.tau * k / sides) * n
                     + r * flatten * math.sin(math.radians(roll_deg) + math.tau * k / sides) * b for k in range(sides)])
    V = [v for s_ in secs for v in s_]; F = []; m = sides
    for r in range(len(secs) - 1):
        for i in range(m):
            j = (i + 1) % m
            F.append((r * m + i, r * m + j, (r + 1) * m + j, (r + 1) * m + i))
    F.append(tuple(range(m - 1, -1, -1)))
    if tip:
        V.append(P[-1]); t = len(V) - 1; top = (len(secs) - 1) * m
        for i in range(m): F.append((top + i, top + (i + 1) % m, t))
    V = np.array(V)
    return V, _orient_along(V, F, P)


def collar(centre, axis, radius, length, sides=6, chamfer=0.6):
    """A bevelled flange ring (closed prism, chamfered outer end) round a horn root or a socket."""
    ax = np.asarray(axis, float); ax /= np.linalg.norm(ax)
    ref = np.array([0, 1.0, 0]) if abs(ax[1]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(ax, ref); u /= np.linalg.norm(u); w = np.cross(ax, u)
    c = np.asarray(centre, float)
    def ring(off, r):
        return [c + off * ax + r * (math.cos(math.tau * k / sides) * u + math.sin(math.tau * k / sides) * w) for k in range(sides)]
    rings = [ring(-length / 2, radius), ring(length / 2 - chamfer, radius), ring(length / 2, radius - chamfer)]
    V = np.array([p for r in rings for p in r]); F = []
    for r in range(2):
        for i in range(sides):
            j = (i + 1) % sides
            F.append((r * sides + i, r * sides + j, (r + 1) * sides + j, (r + 1) * sides + i))
    F.append(tuple(range(sides - 1, -1, -1))); F.append(tuple(2 * sides + i for i in range(sides)))
    return V, orient_out(V, F, c)


def band(stations, profile):
    """A trim band (brow ridge, neck lip) swept through stations [(point, outward_normal)] with a 2D profile
    [(out, up)] - e.g. a stepped overhang with a chamfered top. Closed at both ends."""
    secs, axis = [], []
    for p, n in stations:
        p = np.asarray(p, float); n = np.asarray(n, float); n = n / np.linalg.norm(n)
        secs.append([p + o * n + np.array([0, u, 0]) for o, u in profile])
        axis.append(p + n * np.mean([o for o, _ in profile]) + np.array([0, np.mean([u for _, u in profile]), 0]))
    V, F = section_loft(secs)
    return V, _orient_along(V, F, np.array(axis))


def prism(outline, depth_front, depth_back, bevel=0.0):
    """Closed solid from a planar outline (list of (x, y) in a plane), extruded along z from depth_front to
    depth_back. bevel > 0 adds a narrow chamfer band on the FRONT rim (a second, inset copy of the outline
    pushed forward by bevel) - the narrow strip that catches a separate tone on real gear."""
    P = np.asarray(outline, float); n = len(P)
    c = P.mean(0)
    rings = []
    if bevel > 0:
        inset = c + (P - c) * (1 - bevel / max(np.linalg.norm(P - c, axis=1).mean(), 1e-6))
        rings.append(np.c_[inset, np.full(n, depth_front)])
        rings.append(np.c_[P, np.full(n, depth_front + bevel)])
    else:
        rings.append(np.c_[P, np.full(n, depth_front)])
    rings.append(np.c_[P, np.full(n, depth_back)])
    V = np.concatenate(rings)
    F = []
    for r in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            F.append((r * n + i, r * n + j, (r + 1) * n + j, (r + 1) * n + i))
    F.append(tuple(range(n - 1, -1, -1)))                        # front cap
    last = (len(rings) - 1) * n
    F.append(tuple(last + i for i in range(n)))                   # back cap
    return V, F


def section_loft(sections, cap0=True, cap1=True):
    """Closed loft through cross-sections (each an (m,3) array with the same m, ordered the same way).
    Use FEW sections (3-6) with deliberate shapes - planar facets come from few, well-placed sections, not rings."""
    S = [np.asarray(s, float) for s in sections]; m = len(S[0])
    V = np.concatenate(S); F = []
    for r in range(len(S) - 1):
        for i in range(m):
            j = (i + 1) % m
            F.append((r * m + i, r * m + j, (r + 1) * m + j, (r + 1) * m + i))
    if cap0: F.append(tuple(range(m - 1, -1, -1)))
    if cap1: F.append(tuple((len(S) - 1) * m + i for i in range(m)))
    return V, F


def shell_offset(V, F, d):
    """Offset a closed or open surface along averaged vertex normals by d units (positive = outward)."""
    V = np.asarray(V, float); n = np.zeros_like(V)
    for f in F:
        for k in range(1, len(f) - 1):
            a, b, c = V[f[0]], V[f[k]], V[f[k + 1]]
            cr = np.cross(b - a, c - a)
            for i in (f[0], f[k], f[k + 1]): n[i] += cr
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    return V + d * n


def solidify(V, F, t):
    """Turn an open patch (outward winding) into a closed plate of thickness t (inward), with rim walls."""
    V = np.asarray(V, float); n = len(V)
    inner = shell_offset(V, F, -t)
    VV = np.concatenate([V, inner]); FF = [tuple(f) for f in F] + [tuple(reversed([i + n for i in f])) for f in F]
    E = {}
    for f in F:
        for k in range(len(f)):
            a, b = f[k], f[(k + 1) % len(f)]
            E[(a, b)] = E.get((a, b), 0) + 1
    for (a, b) in E:
        if (b, a) not in E:                                  # boundary edge
            FF.append((b, a, a + n, b + n))
    return VV, FF


# ------------------------------------------------------------------------------------------------- 3. REDUCE

def kit_object(kit, name, coll=None, material_for=None):
    """Kit -> one Blender object (shells stay separate: no weld across shells). Kit faces are authored OUTWARD in
    (x, y_up, z) by the plain cross product (blender_kit convention); game_mesh() takes cache winding, so each face
    is reversed. material_for(tag) -> bpy material: one slot per tag (the tag survives export as the slot)."""
    V, F, tags, sid = kit.tris()
    ob = game_mesh(name, V, [tuple(reversed(f)) for f in F], coll=coll)
    ob['shell_ids'] = json.dumps(sid)
    if material_for:
        keys = sorted(set(tags)); idx = {t: i for i, t in enumerate(keys)}
        for t in keys: ob.data.materials.append(material_for(t))
        ob.data.polygons.foreach_set('material_index', [idx[t] for t in tags])
        ob.data.update()
    return ob


def cut_hidden(ob, keep_tags=(), pitches=(-20, 0, 20, 45, 70), yaws=16):
    """Delete faces that NO outside camera can see (yaws x pitches, unoccluded by the model itself): the covered
    skull under a stacked plate. Sol Heredit keeps 8% hidden; Kaelith v3 kept 40% - the cut Sol made and we did not.
    Faces whose material is in keep_tags are never cut. Returns the number removed."""
    me = ob.data
    V = np.array([v.co[:] for v in me.vertices]); F = [p.vertices[:] for p in me.polygons]
    bvh = BVHTree.FromPolygons([tuple(v) for v in V], F)
    far = float(np.ptp(V, axis=0).max()) * 3
    dirs = [Vector((math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p), math.sin(p)))
            for a in np.linspace(0, math.tau, yaws, endpoint=False) for p in np.radians(pitches)]
    kill = []
    for poly in me.polygons:
        if keep_tags and ob.material_slots[poly.material_index].material.name[4:] in keep_tags: continue
        n = poly.normal; c = poly.center; seen = False
        for d in dirs:
            if n.dot(d) <= 0.05: continue
            if bvh.ray_cast(c + d * 0.05, d, far)[2] is None:
                seen = True; break
        if not seen: kill.append(poly.index)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(me); bm.free()
    return len(kill)


def modifier_bake(ob, mirror_x=False):
    """Apply the whole modifier stack (evaluated mesh) into a new plain mesh object IN WORLD COORDINATES
    (object transform baked into the vertices: a scaled object left un-applied wrecks any later integer snap).
    mirror_x=True adds the x-mirrored copy (normals kept outward). paradigm_b b1 used this after its Mirror
    modifiers (mirror_object at the origin, on parts that also carried rotation + SimpleDeform/Bevel) came out
    asymmetric; the isolated capability probe (rotation only) was symmetric, so the cause is NOT diagnosed."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    me.transform(ob.matrix_world)
    if mirror_x:
        bm = bmesh.new(); bm.from_mesh(me)
        dup = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])
        dv = [g for g in dup['geom'] if isinstance(g, bmesh.types.BMVert)]
        for v in dv: v.co.x = -v.co.x
        bmesh.ops.reverse_faces(bm, faces=[g for g in dup['geom'] if isinstance(g, bmesh.types.BMFace)])
        bm.to_mesh(me); bm.free()
    out = bpy.data.objects.new(ob.name + '_baked', me)
    bpy.context.scene.collection.objects.link(out)
    return out


def osrs_reduce(ob, target_tris, planar_deg=4.0, keep_deg=28.0):
    """Bring a dense (sculpted / subdivided / bevelled) mesh to an OSRS budget while keeping its folds:
    1) planar dissolve below planar_deg (broad planes become single n-gons, like the real broad faces),
    2) mark edges above keep_deg as seams that the collapse decimator must not cross (delimit SEAM),
    3) collapse-decimate to target, 4) triangulate (beauty)."""
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(planar_deg), verts=bm.verts[:], edges=bm.edges[:],
                             delimit={'NORMAL'})
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(keep_deg):
            e.seam = True
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    bm.to_mesh(me); bm.free()
    cur = len(me.polygons)
    if cur > target_tris:
        md = ob.modifiers.new('dec', 'DECIMATE'); md.decimate_type = 'COLLAPSE'
        md.ratio = target_tris / cur; md.use_collapse_triangulate = True
        md.delimit = {'SEAM'}
        with bpy.context.temp_override(object=ob, active_object=ob):
            bpy.ops.object.modifier_apply(modifier='dec')
    return len(ob.data.polygons)


def weld_snap(ob, dist=0.5):
    """Snap to whole game units, merge coincident vertices, drop degenerate faces, make normals consistent."""
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    for v in bm.verts:
        v.co = Vector([round(c) for c in v.co])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=dist)
    bmesh.ops.dissolve_degenerate(bm, dist=0.01, edges=bm.edges[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free()
    return len(me.polygons)


def to_export_scale(ob):
    """Copy in tools/blender_export.py units (1 BU = 128 game units, Blender Z up)."""
    c = ob.copy(); c.data = ob.data.copy()
    c.data.transform(Matrix.Scale(1 / 128, 4)); c.matrix_world = Matrix.Identity(4)
    return c
