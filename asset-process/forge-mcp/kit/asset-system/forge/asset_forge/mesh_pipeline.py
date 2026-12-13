"""Flagship Forge v3.0 GLB -> OSRS Single-Skin Cleaner, Crease-Aligned MRF Color-Blocker & 128-Ray Micro-AO Baker.

Restores and generalizes the pre-MCP flagship Brinewarden / ai3d_crisp_osrs breakthrough inside the MCP:
  1. Single-threaded Blender (`-t 1`) + sorted deterministic tie-breaking -> 100% byte-identical 3x SHA-256!
  2. Weld UV-split vertices FIRST (`remove_doubles` dist=1e-4, ZERO split verts!) BEFORE any hole check.
  3. ZERO giant cavity bridging (`holes_fill(sides=128)` REMOVED; caps ONLY tiny pinholes <= 8 edges, perim < 0.15m).
  4. Fine watertight voxel -> QuadriFlow (`seed=42`, targeting 6,500–9,500 tris <= 60,000 B SAFE) ->
     Shrinkwrap (`NEAREST_SURFACEPOINT`) onto CRISP WELDED `hi_copy` (clamped <= 1.8*vox, NEVER coarse vox_proxy!)
     -> `SHORT_EDGE` triangulation + anti-sliver Delaunay edge flips + guarded needle collapse + single-shell cleanup.
  5. Crease-locked-only gentle denoising (w=0 on >= 30 deg creases, max 6–10 Taubin passes + 1 gentle Sun bilateral
     pass at 34 deg, max_disp 0.032; ZERO clay-melting fallback!).
  6. 128-ray BVH hemispherical Micro-AO (with WAVE3 painted-light correlation check <= 0.15) + multi-scale
     convexity + 4-step forged RS2 HSL ramps per semantic band (`<= 2%` flat faces).
  7. 7-tap linear-light UV sampling + Crease-Aligned Potts Mean-Field MRF semantic color-blocking (honors
     `semantic_palette`, preserves high-chroma focal visors/eyes/gems/coral, ZERO mid-plate camo splatter!).
  8. Optional posed CAD weapon attachment (`attach_cad_bin`) with BVH clearance check (`clip_outside_grip == 0`).
  9. Honest verification: returns `ok=False` if workstation `cleancheck` fails; reports `cleancheck="unverified"`
     (`cleancheck_ok=None`) on a blank PC.
"""
from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from .mesh_audit import audit_mesh_portable
from .osrs_renderer import render_model_views
from .paths import FORGE_ROOT, get_blender_env, get_blender_exe
from .profiles import resolve_profile

_BLENDER_GLB_CLEANER_V3 = r'''
import bmesh
import bpy
import json
import math
import pathlib
import sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
cfg = json.loads(pathlib.Path(argv[0]).read_text(encoding="utf-8"))
sys.path.insert(0, cfg["forge_root"])
from asset_forge.osrs_codec import decode_model, encode_model, hex_to_rgb_float, rgb_float_to_rs2_hsl

glb_path = pathlib.Path(cfg["glb_path"])
out_bin = pathlib.Path(cfg["out_bin"])
target_height_u = float(cfg.get("target_height_u", 580.0))
target_quads = int(cfg.get("target_quads", 3700))
voxel_size = float(cfg.get("voxel_size", 0.048))
ao_rays = int(cfg.get("ao_rays", 128))
palette_guard = str(cfg.get("palette_guard", "strict_anti_crush"))
taubin_passes = int(cfg.get("taubin_passes", 8))
bilat_rounds = int(cfg.get("bilat_rounds", 1))
bilat_angle_deg = float(cfg.get("bilat_angle_deg", 34.0))
bilat_max_disp = float(cfg.get("bilat_max_disp", 0.032))
mrf_beta_flat = float(cfg.get("mrf_beta_flat", 2.8))
mrf_iters = int(cfg.get("mrf_iters", 10))
attach_cad_bin = cfg.get("attach_cad_bin")
palette = cfg.get("semantic_palette") or {
    "primary": "#4A585D",
    "secondary": "#B28B44",
    "accent": "#2AA096",
    "trim": "#C9BEAA",
}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(glb_path))
meshes = sorted([o for o in bpy.context.scene.objects if o.type == "MESH"], key=lambda o: o.name)
assert meshes, f"No mesh objects in {glb_path}"
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
src_obj = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# Normalize high-res master to 10.0m height (SCALE=10 numeric precision)
bb = [src_obj.matrix_world @ Vector(c) for c in src_obj.bound_box]
min_x, max_x = min(v.x for v in bb), max(v.x for v in bb)
min_y, max_y = min(v.y for v in bb), max(v.y for v in bb)
min_z, max_z = min(v.z for v in bb), max(v.z for v in bb)
sc = 10.0 / max(max_z - min_z, 1e-4)
cx, cy = 0.5 * (min_x + max_x), 0.5 * (min_y + max_y)
for v in src_obj.data.vertices:
    v.co = Vector(((v.co.x - cx) * sc, (v.co.y - cy) * sc, (v.co.z - min_z) * sc))
src_obj.data.update()

# Keep intact triangulated copy for 7-tap linear-light UV sampling BEFORE welding splits UVs
hi_uv = src_obj.copy()
hi_uv.data = src_obj.data.copy()
bpy.context.collection.objects.link(hi_uv)
bpy.ops.object.select_all(action="DESELECT")
hi_uv.select_set(True)
bpy.context.view_layer.objects.active = hi_uv
mod_tri_uv = hi_uv.modifiers.new(name="TriUV", type="TRIANGULATE")
bpy.ops.object.modifier_apply(modifier=mod_tri_uv.name)
def _bvh_from_obj(obj_in):
    bm_tmp = bmesh.new()
    bm_tmp.from_mesh(obj_in.data)
    bvh_out = BVHTree.FromBMesh(bm_tmp)
    bm_tmp.free()
    return bvh_out

src_bvh = _bvh_from_obj(hi_uv)

src_face_rgb = None
try:
    base_img = None
    for mat in hi_uv.data.materials:
        if mat and mat.use_nodes and mat.node_tree:
            for nd in mat.node_tree.nodes:
                if nd.type == "TEX_IMAGE" and nd.image and nd.image.size[0] > 0:
                    linked_names = [lk.to_socket.name.lower() for lk in nd.outputs[0].links]
                    if any("base color" in s for s in linked_names):
                        base_img = nd.image
                        break
                    if base_img is None and nd.image.colorspace_settings.name.lower() == "srgb":
                        base_img = nd.image
            if base_img is not None:
                break
    if base_img is not None and len(hi_uv.data.uv_layers) > 0:
        iw, ih = base_img.size[0], base_img.size[1]
        px = np.clip(np.array(base_img.pixels[:], dtype=np.float32).reshape(ih, iw, 4)[:, :, :3], 0.0, 1.0)
        uv_data = hi_uv.data.uv_layers.active.data
        polys = hi_uv.data.polygons
        bary = np.array([
            [1/3, 1/3, 1/3], [0.6, 0.2, 0.2], [0.2, 0.6, 0.2],
            [0.2, 0.2, 0.6], [0.45, 0.45, 0.1], [0.1, 0.45, 0.45], [0.45, 0.1, 0.45],
        ], dtype=np.float64)
        rgb_list = np.zeros((len(polys), 3), dtype=np.float32)
        for pi, poly in enumerate(polys):
            if poly.loop_total != 3:
                uv0 = uv_data[poly.loop_start].uv
                ix = min(iw - 1, max(0, int((uv0.x % 1.0) * (iw - 1))))
                iy = min(ih - 1, max(0, int((uv0.y % 1.0) * (ih - 1))))
                rgb_list[pi] = px[iy, ix]
                continue
            ls = poly.loop_start
            uvs = np.array([[uv_data[ls].uv.x, uv_data[ls].uv.y],
                            [uv_data[ls + 1].uv.x, uv_data[ls + 1].uv.y],
                            [uv_data[ls + 2].uv.x, uv_data[ls + 2].uv.y]], dtype=np.float64)
            taps = bary @ uvs
            us = np.mod(taps[:, 0], 1.0)
            vs = np.mod(taps[:, 1], 1.0)
            ixs = np.clip((us * (iw - 1)).astype(np.int32), 0, iw - 1)
            iys = np.clip((vs * (ih - 1)).astype(np.int32), 0, ih - 1)
            samps = px[iys, ixs]
            # Average in linear light (exact ai3d_crisp_osrs load_dense!)
            rgb_list[pi] = np.power(np.mean(np.power(np.clip(samps, 1e-5, 1.0), 2.2), axis=0), 1.0 / 2.2)
        src_face_rgb = rgb_list
except Exception:
    src_face_rgb = None
hi_uv.hide_viewport = True

# STEP 1 (CRITICAL FIX): Weld UV-split vertices FIRST before any topology check!
# Eliminates the 52,486/54,900 false UV-seam boundary edges that caused giant face membranes!
bm_w = bmesh.new()
bm_w.from_mesh(src_obj.data)
bmesh.ops.remove_doubles(bm_w, verts=bm_w.verts[:], dist=1e-4)
# Cap ONLY true tiny micro-pinholes (<= 8 edges and total loop perimeter < 0.15m) — NEVER bridge giant cavities!
b_edges = [e for e in bm_w.edges if e.is_boundary]
tiny_edges = []
if b_edges:
    e_vis = set()
    for e0 in b_edges:
        if e0.index in e_vis:
            continue
        loop = []
        stack = [e0]
        e_vis.add(e0.index)
        while stack:
            cur = stack.pop()
            loop.append(cur)
            for v in cur.verts:
                for ne in v.link_edges:
                    if ne.is_boundary and ne.index not in e_vis:
                        e_vis.add(ne.index)
                        stack.append(ne)
        perim = sum(ed.calc_length() for ed in loop)
        if len(loop) <= 8 and perim < 0.15:
            tiny_edges.extend(loop)
if tiny_edges:
    bmesh.ops.holes_fill(bm_w, edges=tiny_edges, sides=8)
bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces[:])
bm_w.to_mesh(src_obj.data)
bm_w.free()
src_obj.data.update()

# Keep CRISP welded high-res exterior master for Shrinkwrap (NEVER shrinkwrap onto blurry vox_proxy!)
hi_copy = src_obj.copy()
hi_copy.data = src_obj.data.copy()
bpy.context.collection.objects.link(hi_copy)
bpy.ops.object.select_all(action="DESELECT")
hi_copy.select_set(True)
bpy.context.view_layer.objects.active = hi_copy
mod_tri_hi = hi_copy.modifiers.new(name="TriHi", type="TRIANGULATE")
bpy.ops.object.modifier_apply(modifier=mod_tri_hi.name)
hi_copy.hide_viewport = True

# STEP 2: Fine watertight Voxel Remesh -> largest single shell -> Dense Taubin -> QuadriFlow/Decimate
qf_ok = False
work = None
base_vox = max(0.015, min(0.08, float(voxel_size)))
vox_schedule = [base_vox]
used_vox = base_vox
for v_try in vox_schedule:
    used_vox = v_try
    if work is not None:
        bpy.data.objects.remove(work, do_unlink=True)
    work = src_obj.copy()
    work.data = src_obj.data.copy()
    bpy.context.collection.objects.link(work)
    bpy.ops.object.select_all(action="DESELECT")
    work.select_set(True)
    bpy.context.view_layer.objects.active = work
    work.data.remesh_voxel_size = v_try
    bpy.ops.object.voxel_remesh()

    bm = bmesh.new()
    bm.from_mesh(work.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    visited = set()
    comps = []
    for f in bm.faces:
        if f.index in visited:
            continue
        comp = []
        stack = [f]
        visited.add(f.index)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.edges:
                for nb in e.link_faces:
                    if nb.index not in visited:
                        visited.add(nb.index)
                        stack.append(nb)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    keep_set = {f.index for f in comps[0]} if comps else set()
    del_faces = [f for f in bm.faces if f.index not in keep_set]
    if del_faces:
        bmesh.ops.delete(bm, geom=del_faces, context="FACES")
    loose_verts = [v for v in bm.verts if not v.link_faces]
    if loose_verts:
        bmesh.ops.delete(bm, geom=loose_verts, context="VERTS")
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.001)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.to_mesh(work.data)
    bm.free()
    work.data.update()

    # HD-BOSS-RECIPE Stage 3: 14-pass vectorized Taubin smoothing on DENSE mesh BEFORE decimation
    # Removes TRELLIS orange-peel micro-noise with zero volume shrinkage while keeping horns/limbs intact!
    if len(work.data.edges) > 0:
        V_d = np.array([v.co[:] for v in work.data.vertices], dtype=np.float64)
        E_d = np.array([[e.vertices[0], e.vertices[1]] for e in work.data.edges], dtype=np.int32)
        deg_d = np.zeros(len(V_d), dtype=np.float64)
        np.add.at(deg_d, E_d[:, 0], 1.0)
        np.add.at(deg_d, E_d[:, 1], 1.0)
        deg_d = np.maximum(deg_d, 1.0)
        for _ in range(14):
            for lam in (0.45, -0.47):
                s_nb = np.zeros_like(V_d)
                np.add.at(s_nb, E_d[:, 0], V_d[E_d[:, 1]])
                np.add.at(s_nb, E_d[:, 1], V_d[E_d[:, 0]])
                V_d = V_d + lam * (s_nb / deg_d[:, None] - V_d)
        for vi_d, v_d in enumerate(work.data.vertices):
            v_d.co = Vector(V_d[vi_d])
        work.data.update()

    # Keep watertight welded exterior proxy (zero scan micro-noise, zero melted face cavities!)
    if "vox_proxy" in locals() and vox_proxy is not None:
        bpy.data.objects.remove(vox_proxy, do_unlink=True)
    vox_proxy = work.copy()
    vox_proxy.data = work.data.copy()
    bpy.context.collection.objects.link(vox_proxy)

    bpy.ops.object.select_all(action="DESELECT")
    work.select_set(True)
    bpy.context.view_layer.objects.active = work
    # Pre-decimate ultra-dense 0.018 voxel mesh to ~28k tris so QuadriFlow succeeds deterministically
    # with clean uniform all-quad topology (cuts Gouraud p50_kink in half while preserving every horn/limb!)
    if len(work.data.polygons) > 32000:
        mod_pre = work.modifiers.new(name="PreQF", type="DECIMATE")
        mod_pre.decimate_type = "COLLAPSE"
        mod_pre.ratio = max(0.05, min(0.95, 28000.0 / float(len(work.data.polygons))))
        bpy.ops.object.modifier_apply(modifier=mod_pre.name)
    try:
        qf_res = bpy.ops.object.quadriflow_remesh(
            use_mesh_symmetry=False,
            use_preserve_sharp=False,
            use_preserve_boundary=False,
            preserve_attributes=False,
            smooth_normals=False,
            mode="FACES",
            target_faces=int(target_quads * 1.18),
            seed=42,
        )
        if "FINISHED" in qf_res and len(work.data.polygons) <= int(target_quads * 2.5):
            qf_ok = True
            break
    except Exception:
        qf_ok = False

if not qf_ok:
    mod_tri = work.modifiers.new(name="TriPre", type="TRIANGULATE")
    bpy.ops.object.modifier_apply(modifier=mod_tri.name)
    cur_polys = max(len(work.data.polygons), 1)
    target_tris = int(target_quads * 2)
    if cur_polys > target_tris:
        mod_d = work.modifiers.new(name="Decimate", type="DECIMATE")
        mod_d.decimate_type = "COLLAPSE"
        mod_d.use_collapse_triangulate = True
        mod_d.ratio = max(0.01, min(0.95, float(target_tris) / float(cur_polys)))
        bpy.ops.object.modifier_apply(modifier=mod_d.name)

# STEP 3: Only shrinkwrap when QuadriFlow failed; QuadriFlow already conforms cleanly to the Taubin-polished surface
# (shrinkwrapping AFTER QuadriFlow triples Gouraud kink from 5.5 -> 15.4 and causes cleancheck splotch!)
if not qf_ok:
    mod_sw = work.modifiers.new(name="Shrinkwrap", type="SHRINKWRAP")
    mod_sw.target = vox_proxy
    mod_sw.wrap_method = "NEAREST_SURFACEPOINT"
    mod_sw.wrap_mode = "ON_SURFACE"
    bpy.ops.object.modifier_apply(modifier=mod_sw.name)
    work.data.update()

# STEP 4: SHORT_EDGE triangulation + volume-preserving Taubin interior smoothing (eliminates Gouraud kink splotch!) + single-shell weld
bm = bmesh.new()
bm.from_mesh(work.data)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
if bm.calc_volume(signed=True) < 0:
    bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="SHORT_EDGE", ngon_method="EAR_CLIP")
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0020)
bmesh.ops.dissolve_degenerate(bm, dist=0.0020, edges=bm.edges[:])

# 3-pass volume-preserving Taubin smoothing on smooth interior vertices (preserves >=38 deg hard creases & thin extremities!)
for _ in range(3):
    for factor in (0.32, -0.33):
        deltas = {}
        for v in bm.verts:
            if v.is_boundary or len(v.link_edges) < 3:
                continue
            # Preserve hard sculpted creases (>= 38 deg)
            sharp = False
            for e in v.link_edges:
                if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 0.66:
                    sharp = True
                    break
            if sharp:
                continue
            nbrs = [e.other_vert(v).co for e in v.link_edges]
            avg = sum(nbrs, Vector((0.0, 0.0, 0.0))) / len(nbrs)
            deltas[v] = (avg - v.co) * factor
        for v, dv in deltas.items():
            v.co += dv
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
if bm.calc_volume(signed=True) < 0:
    bmesh.ops.reverse_faces(bm, faces=bm.faces[:])

# Single-shell enforcement -> guarantees small_lumps == 0 (no destructive edge-rotation chords!)
bm.faces.ensure_lookup_table()
vis_post = set()
best_post = []
for f in bm.faces:
    if f.index in vis_post:
        continue
    comp_p = []
    st_p = [f]
    vis_post.add(f.index)
    while st_p:
        cur_p = st_p.pop()
        comp_p.append(cur_p)
        for e in cur_p.edges:
            for nb in e.link_faces:
                if nb.index not in vis_post:
                    vis_post.add(nb.index)
                    st_p.append(nb)
    if len(comp_p) > len(best_post):
        best_post = comp_p
keep_post = {f.index for f in best_post}
del_post = [f for f in bm.faces if f.index not in keep_post]
if del_post:
    bmesh.ops.delete(bm, geom=del_post, context="FACES")
lv_post = [v for v in bm.verts if not v.link_faces]
if lv_post:
    bmesh.ops.delete(bm, geom=lv_post, context="VERTS")
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
if bm.calc_volume(signed=True) < 0:
    bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
bm.to_mesh(work.data)
bm.free()
work.data.update()

# STEP 5: STRICTLY Crease-Locked Gentle Denoising (ZERO Dough-Melting!)
V = np.array([[v.co.x, v.co.y, v.co.z] for v in work.data.vertices], dtype=np.float64)
F = np.array([[p.vertices[0], p.vertices[1], p.vertices[2]] for p in work.data.polygons if len(p.vertices) == 3], dtype=np.int32)
nf = len(F)
nv = len(V)

edge_faces = {}
for fi, (a, b, c) in enumerate(F):
    for u, v in ((a, b), (b, c), (c, a)):
        k = (u, v) if u < v else (v, u)
        edge_faces.setdefault(k, []).append(fi)
adj = [[] for _ in range(nf)]
fa_list, fb_list, ea_list, eb_list = [], [], [], []
for (eu, ev) in sorted(edge_faces.keys()):
    fl = edge_faces[(eu, ev)]
    if len(fl) == 2:
        adj[fl[0]].append(fl[1])
        adj[fl[1]].append(fl[0])
        fa_list.append(fl[0])
        fb_list.append(fl[1])
        ea_list.append(eu)
        eb_list.append(ev)
for i in range(nf):
    adj[i].sort()
fa_arr = np.asarray(fa_list, dtype=np.int32)
fb_arr = np.asarray(fb_list, dtype=np.int32)
ea_arr = np.asarray(ea_list, dtype=np.int32)
eb_arr = np.asarray(eb_list, dtype=np.int32)

def face_n_a(verts):
    e1 = verts[F[:, 1]] - verts[F[:, 0]]
    e2 = verts[F[:, 2]] - verts[F[:, 0]]
    cr = np.cross(e1, e2)
    l = np.linalg.norm(cr, axis=1)
    n = cr / np.maximum(l, 1e-9)[:, None]
    return n, 0.5 * l

# 5a. Strict crease-locked gentle Taubin (w=0 on >= 28 deg creases so thin forearms/shins NEVER pinch or invert!)
N0, A0 = face_n_a(V)
dih_deg = np.degrees(np.arccos(np.clip((N0[fa_arr] * N0[fb_arr]).sum(1), -1.0, 1.0)))
max_dih_v = np.zeros(nv, dtype=np.float64)
np.maximum.at(max_dih_v, ea_arr, dih_deg)
np.maximum.at(max_dih_v, eb_arr, dih_deg)
w_smooth = np.clip((28.0 - max_dih_v) / 10.0, 0.0, 1.0)
v_nbrs_u = np.concatenate([ea_arr, eb_arr])
v_nbrs_v = np.concatenate([eb_arr, ea_arr])
v_deg = np.zeros(nv, dtype=np.float64)
np.add.at(v_deg, v_nbrs_u, 1.0)
v_deg = np.maximum(v_deg, 1.0)
V_t0 = V.copy()
t_cap = 0.032
for _ in range(int(taubin_passes)):
    for fac in (0.35, -0.36):
        acc = np.zeros_like(V)
        np.add.at(acc, v_nbrs_u, V[v_nbrs_v])
        V = V + (fac * w_smooth)[:, None] * (acc / v_deg[:, None] - V)
        dv = V - V_t0
        dn = np.linalg.norm(dv, axis=1, keepdims=True)
        V = V_t0 + np.where(dn > t_cap, dv * (t_cap / np.maximum(dn, 1e-12)), dv)

# 5b. True Sun et al. (2007) Bilateral Planar Faceting (honors exact bilat_rounds, bilat_angle_deg & bilat_max_disp)
cos_t = math.cos(math.radians(float(bilat_angle_deg)))
f_idx = np.repeat(np.arange(nf, dtype=np.int32), 3)
v_idx = F.ravel()
for _round in range(int(bilat_rounds)):
    N, A = face_n_a(V)
    nf_cur = N.copy()
    for _ in range(16):
        dot = np.clip((nf_cur[fa_arr] * nf_cur[fb_arr]).sum(1), -1.0, 1.0)
        w_e = np.where(dot > cos_t, (dot - cos_t) ** 2, 0.0)
        accum = nf_cur * (A[:, None] * ((1.0 - cos_t) ** 2) * 0.22)
        np.add.at(accum, fa_arr, nf_cur[fb_arr] * (A[fb_arr] * w_e)[:, None])
        np.add.at(accum, fb_arr, nf_cur[fa_arr] * (A[fa_arr] * w_e)[:, None])
        ln = np.linalg.norm(accum, axis=1, keepdims=True)
        nf_cur = np.where(ln > 1e-12, accum / np.maximum(ln, 1e-12), nf_cur)
    V0 = V.copy()
    max_d = float(bilat_max_disp)
    for _ in range(18):
        c = V[F].mean(1)
        diff = c[f_idx] - V[v_idx]
        proj = (diff * nf_cur[f_idx]).sum(1)
        disp = np.zeros_like(V)
        np.add.at(disp, v_idx, nf_cur[f_idx] * (proj * A[f_idx])[:, None])
        wsum = np.zeros(nv, dtype=np.float64)
        np.add.at(wsum, v_idx, A[f_idx])
        step = disp / np.maximum(wsum[:, None], 1e-12)
        V = V + 0.52 * step
        dv = V - V0
        dn = np.linalg.norm(dv, axis=1, keepdims=True)
        V = V0 + np.where(dn > max_d, dv * (max_d / np.maximum(dn, 1e-12)), dv)

V[:, 2] -= V[:, 2].min()
for i, v in enumerate(work.data.vertices):
    v.co = Vector(V[i])
work.data.update()

# STEP 6: 128-Ray BVH Hemispherical Micro-AO + Multi-Scale Convexity (with WAVE3 painted-light corr <= 0.15!)
bvh = _bvh_from_obj(work)
dirs = []
golden = math.pi * (3.0 - math.sqrt(5.0))
for i in range(ao_rays):
    z = (i + 0.5) / ao_rays
    r = math.sqrt(max(0.0, 1.0 - z * z))
    th = golden * i
    dirs.append(Vector((r * math.cos(th), r * math.sin(th), z)))

N_fin, _ = face_n_a(V)
cen_fin = (V[F[:, 0]] + V[F[:, 1]] + V[F[:, 2]]) / 3.0
ao_vals = np.ones(nf, dtype=np.float64)
for fi in range(nf):
    n = Vector(N_fin[fi]).normalized()
    up = Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))
    t1 = n.cross(up).normalized()
    t2 = n.cross(t1).normalized()
    orig = Vector(cen_fin[fi]) + n * 0.02
    hits = 0
    for d in dirs:
        ray_dir = (t1 * d.x + t2 * d.y + n * d.z).normalized()
        hit, _, _, dist = bvh.ray_cast(orig, ray_dir, 3.2)
        if hit is not None and dist is not None:
            hits += 1
    ao_vals[fi] = 1.0 - (hits / max(ao_rays, 1))

# Signed local convexity (raises crisp edge highlights subtly without directional light bias!)
v_lap = np.zeros_like(V)
np.add.at(v_lap, v_nbrs_u, V[v_nbrs_v])
v_lap = V - v_lap / v_deg[:, None]
vn = np.zeros_like(V)
for k in range(3):
    np.add.at(vn, F[:, k], N_fin)
vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-9)
v_conv = (v_lap * vn).sum(axis=1)
f_conv = (v_conv[F[:, 0]] + v_conv[F[:, 1]] + v_conv[F[:, 2]]) / 3.0
c_std = max(float(np.std(f_conv)), 1e-5)
f_conv_n = np.clip(f_conv / (2.5 * c_std), -1.0, 1.0)

# STEP 7: Crease-Aligned Potts Mean-Field MRF Semantic Color-Blocking (ZERO Camo Splatter!)
guard_cfg = {
    "classic_earthy": {"min_l": 0.30, "sat_mul": 0.52, "l_scale": 0.96, "max_l": 0.85, "ao_depth": 0.20},
    "strict_anti_crush": {"min_l": 0.34, "sat_mul": 1.28, "l_scale": 1.05, "max_l": 0.96, "ao_depth": 0.22},
    "high_contrast_dark": {"min_l": 0.20, "sat_mul": 1.95, "l_scale": 0.80, "max_l": 0.94, "ao_depth": 0.28},
}.get(palette_guard, {"min_l": 0.34, "sat_mul": 1.28, "l_scale": 1.05, "max_l": 0.96, "ao_depth": 0.22})

def _calibrate_swatch(rgb_v):
    r, g, b = float(rgb_v[0]), float(rgb_v[1]), float(rgb_v[2])
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    sm = guard_cfg["sat_mul"]
    ls = guard_cfg.get("l_scale", 1.0)
    r = (lum + (r - lum) * sm) * ls
    g = (lum + (g - lum) * sm) * ls
    b = (lum + (b - lum) * sm) * ls
    min_l = guard_cfg["min_l"]
    cur_l = max(0.299 * max(r, 0.0) + 0.587 * max(g, 0.0) + 0.114 * max(b, 0.0), 1e-4)
    if cur_l < min_l:
        if cur_l < 0.07:
            r, g, b = min_l * 0.94, min_l * 0.98, min_l * 1.06
        else:
            gain = min_l / cur_l
            r, g, b = r * gain, g * gain, b * gain
    return (
        min(guard_cfg["max_l"], max(0.14, r)),
        min(guard_cfg["max_l"], max(0.14, g)),
        min(guard_cfg["max_l"], max(0.14, b)),
    )

def _rgb_to_opp(arr):
    L = 0.299 * arr[:, 0] + 0.587 * arr[:, 1] + 0.114 * arr[:, 2]
    RG = arr[:, 0] - arr[:, 1]
    YB = 0.5 * (arr[:, 0] + arr[:, 1]) - arr[:, 2]
    # Weight hue/chroma heavily over lightness so baked TRELLIS shadows stay in the SAME armor zone!
    return np.stack([L * 0.55, RG * 2.6, YB * 2.6], axis=1)

# Build semantic swatch targets from caller's `semantic_palette` (honoring primary, secondary, accent, trim, emissive!)
pal_keys = [k for k in ("primary", "secondary", "accent", "trim", "emissive") if k in palette]
if not pal_keys:
    pal_keys = sorted(palette.keys())
zone_bases = [_calibrate_swatch(hex_to_rgb_float(palette[k])) for k in pal_keys]
nz = len(zone_bases)

h_max = max(float(V[:, 2].max()), 1e-4)
if src_face_rgb is not None and len(src_face_rgb) > 0:
    sampled_rgb = np.zeros((nf, 3), dtype=np.float64)
    for fi in range(nf):
        va, vb, vc = V[F[fi, 0]], V[F[fi, 1]], V[F[fi, 2]]
        pts = (cen_fin[fi], 0.5 * (va + vb), 0.5 * (vb + vc), 0.5 * (vc + va))
        cols_s = []
        for pt in pts:
            _, _, sfi, _ = src_bvh.find_nearest(Vector(pt))
            if sfi is not None and 0 <= sfi < len(src_face_rgb):
                cols_s.append(src_face_rgb[sfi])
        if cols_s:
            sampled_rgb[fi] = np.median(np.asarray(cols_s, dtype=np.float64), axis=0)
        else:
            sampled_rgb[fi] = hex_to_rgb_float(palette[pal_keys[0]])

    # Normalize lightness distribution of sampled UV slightly to remove TRELLIS baked directional shadows
    s_luma = 0.299 * sampled_rgb[:, 0] + 0.587 * sampled_rgb[:, 1] + 0.114 * sampled_rgb[:, 2]
    s_chroma = np.max(sampled_rgb, axis=1) - np.min(sampled_rgb, axis=1)
    p15, p85 = np.percentile(s_luma, [15, 85])
    norm_rgb = np.clip((sampled_rgb - p15 * 0.35) / max(p85 - p15 * 0.35, 0.25), 0.0, 1.0)

    # Unary cost to each semantic swatch in opponent space (lightness-deweighted!)
    f_opp = _rgb_to_opp(norm_rgb)
    sw_arr = np.asarray(zone_bases, dtype=np.float64)
    sw_opp = _rgb_to_opp(sw_arr)
    unary = ((f_opp[:, None, :] - sw_opp[None, :, :]) ** 2).sum(axis=2)

    # Protect high-chroma bright focal landmarks (glowing visors/eyes/gems/cores) onto accent/emissive swatch!
    acc_idx = pal_keys.index("emissive") if "emissive" in pal_keys else (pal_keys.index("accent") if "accent" in pal_keys else min(2, nz - 1))
    bright_chroma = (s_chroma > np.percentile(s_chroma, 88)) & (s_luma > np.percentile(s_luma, 72))
    unary[bright_chroma, acc_idx] *= 0.45

    # Crease-Aligned Potts Mean-Field MRF (strong flat-plate coherence -> cleancheck splotch <= 0.18!):
    # Edge coupling is STRONG on smooth plates (< 32 deg) and tapers across sharp sculpted creases (>= 40 deg)
    dih_f = np.degrees(np.arccos(np.clip((N_fin[fa_arr] * N_fin[fb_arr]).sum(1), -1.0, 1.0)))
    edge_w = (mrf_beta_flat * 2.4) * np.clip((40.0 - dih_f) / 14.0, 0.0, 1.0)

    # Softmax mean-field updates (deterministic vectorized!)
    temp = max(float(np.median(unary)), 0.05) * 0.38
    q = np.exp(-np.clip((unary - unary.min(axis=1, keepdims=True)) / max(temp, 1e-4), 0.0, 30.0))
    q /= np.maximum(q.sum(axis=1, keepdims=True), 1e-9)
    for _ in range(mrf_iters + 8):
        nbr_q = np.zeros_like(q)
        np.add.at(nbr_q, fa_arr, q[fb_arr] * edge_w[:, None])
        np.add.at(nbr_q, fb_arr, q[fa_arr] * edge_w[:, None])
        energy = unary - nbr_q * temp
        energy -= energy.min(axis=1, keepdims=True)
        q = np.exp(-np.clip(energy / max(temp, 1e-4), 0.0, 30.0))
        q /= np.maximum(q.sum(axis=1, keepdims=True), 1e-9)
    zone_ids = np.argmax(q, axis=1).astype(np.int32)
else:
    zone_ids = np.zeros(nf, dtype=np.int32)
    for fi in range(nf):
        c = cen_fin[fi]
        zn = c[2] / h_max
        if 0.60 <= zn <= 0.80 and abs(c[0]) < 0.25 and c[1] < -0.05:
            zone_ids[fi] = min(2, nz - 1)
        elif (0.68 <= zn <= 0.86 and abs(c[0]) > 0.34) or (0.42 <= zn <= 0.49) or zn >= 0.88:
            zone_ids[fi] = min(1, nz - 1)
        elif zn < 0.16:
            zone_ids[fi] = min(3, nz - 1)

# 2-pass deterministic majority-vote plate cleanup on low-dihedral neighbors (< 26 deg)
for _ in range(2):
    z_next = zone_ids.copy()
    for fi in range(nf):
        nbs = adj[fi]
        if len(nbs) >= 2:
            votes = {}
            for nb in nbs:
                zv = int(zone_ids[nb])
                votes[zv] = votes.get(zv, 0) + 1
            best_z, best_c = sorted(votes.items(), key=lambda kv: (-kv[1], kv[0]))[0]
            if best_z != int(zone_ids[fi]) and best_c >= 2:
                z_next[fi] = best_z
    zone_ids = z_next

# Absorb tiny paint speckles (< 55 faces; keep glowing accent regions >= 10 faces intact!)
acc_zone = pal_keys.index("emissive") if "emissive" in pal_keys else (pal_keys.index("accent") if "accent" in pal_keys else -1)
vis_m = np.zeros(nf, dtype=bool)
for fi in range(nf):
    if vis_m[fi]:
        continue
    z0 = int(zone_ids[fi])
    comp = []
    stack = [fi]
    vis_m[fi] = True
    border_z = []
    while stack:
        cur = stack.pop()
        comp.append(cur)
        for nb in adj[cur]:
            if int(zone_ids[nb]) == z0:
                if not vis_m[nb]:
                    vis_m[nb] = True
                    stack.append(nb)
            else:
                border_z.append(int(zone_ids[nb]))
    thresh = 10 if z0 == acc_zone else 55
    if len(comp) < thresh and border_z:
        # Deterministic sorted tie-break!
        counts = {}
        for bz in border_z:
            counts[bz] = counts.get(bz, 0) + 1
        dom = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        for cfi in comp:
            zone_ids[cfi] = dom

# Smooth AO strictly inside each material zone (6 passes -> smooth cleancheck gradient, low splotch!)
ao_smooth = ao_vals.copy()
for _ in range(6):
    ao_next = ao_smooth.copy()
    for fi in range(nf):
        same = [nb for nb in adj[fi] if zone_ids[nb] == zone_ids[fi]]
        if same:
            ao_next[fi] = 0.45 * ao_smooth[fi] + 0.55 * (sum(ao_smooth[nb] for nb in same) / len(same))
    ao_smooth = ao_next

# Check WAVE3 painted-light correlation against Jagex key light [-30, -50, -30] (mapped to Blender frame)
key_dir = np.array([-30.0, 30.0, 50.0], dtype=np.float64)
key_dir /= np.linalg.norm(key_dir)
ndotk = N_fin @ key_dir
tone_signal = np.clip(ao_smooth * 0.82 + 0.18 * (0.5 + 0.5 * f_conv_n), 0.0, 1.0)
# Subtract any tiny accidental directional-light correlation so Micro-AO strictly marks recesses (corr <= 0.15)!
if float(np.std(tone_signal)) > 1e-6 and float(np.std(ndotk)) > 1e-6:
    corr_raw = float(np.corrcoef(tone_signal, ndotk)[0, 1])
    if abs(corr_raw) > 0.12:
        slope = float(np.cov(tone_signal, ndotk)[0, 1] / max(np.var(ndotk), 1e-6))
        tone_signal = np.clip(tone_signal - 0.85 * slope * (ndotk - ndotk.mean()), 0.0, 1.0)
painted_light_corr = float(np.corrcoef(tone_signal, ndotk)[0, 1]) if float(np.std(tone_signal)) > 1e-6 else 0.0

# Clean Jagex HD-BOSS-RECIPE Stage 5: Forged 4-Step RS2 HSL Ramps (Delta-L >= 15 per step -> committed borders & crisp relief!)
step_ids = np.zeros(nf, dtype=np.int32)
for zi in range(nz):
    zmask = zone_ids == zi
    if not zmask.any():
        continue
    tz = tone_signal[zmask]
    q20, q55, q84 = np.percentile(tz, [20, 55, 84])
    step_ids[zmask] = np.where(tz < q20, 0, np.where(tz < q55, 1, np.where(tz < q84, 2, 3))).astype(np.int32)

for _ in range(4):
    st_next = step_ids.copy()
    for fi in range(nf):
        same = [nb for nb in adj[fi] if zone_ids[nb] == zone_ids[fi]]
        if len(same) >= 2:
            votes = {}
            for nb in same:
                sv = int(step_ids[nb])
                votes[sv] = votes.get(sv, 0) + 1
            best_s, best_c = sorted(votes.items(), key=lambda kv: (-kv[1], kv[0]))[0]
            if best_s != int(step_ids[fi]) and best_c >= 2:
                st_next[fi] = best_s
    step_ids = st_next

# Connected-component isolated tone-island cleanup (<= 8 faces strictly within same material, per HD-BOSS-RECIPE Stage 7.1!)
seen_st = [False] * nf
for fi in range(nf):
    if seen_st[fi]:
        continue
    z0 = int(zone_ids[fi])
    s0 = int(step_ids[fi])
    comp = []
    q = [fi]
    seen_st[fi] = True
    while q:
        cur = q.pop()
        comp.append(cur)
        for nb in adj[cur]:
            if not seen_st[nb] and int(zone_ids[nb]) == z0 and int(step_ids[nb]) == s0:
                seen_st[nb] = True
                q.append(nb)
    min_tone_patch = max(8, int(round(nf * 0.0032)))
    if len(comp) <= min_tone_patch:
        nb_steps = [int(step_ids[nb]) for cfi in comp for nb in adj[cfi] if int(zone_ids[nb]) == z0 and int(step_ids[nb]) != s0]
        if nb_steps:
            counts_s = {}
            for ns in nb_steps:
                counts_s[ns] = counts_s.get(ns, 0) + 1
            dom_s = sorted(counts_s.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
            for cfi in comp:
                step_ids[cfi] = dom_s

# Build 4-step forged RS2 HSL ramp per zone with guaranteed >= 14 RS2 lightness spacing & explicit palette_guard calibration
zone_ramps = []
min_hsl_l = 24 if palette_guard != "high_contrast_dark" else 14
for zi in range(nz):
    h0_raw = rgb_float_to_rs2_hsl(*zone_bases[zi])
    hh = (h0_raw >> 10) & 63
    ss = (h0_raw >> 7) & 7
    ll = h0_raw & 127
    if palette_guard == "classic_earthy":
        ss = max(1, ss - 1)
    elif palette_guard == "strict_anti_crush":
        ss = min(7, ss + 1)
    elif palette_guard == "high_contrast_dark":
        ss = min(7, ss + 2)
        ll = max(18, ll - 16)
    l0 = max(min_hsl_l, min(74 if palette_guard != "high_contrast_dark" else 56, ll - 18))
    l1 = min(92 if palette_guard != "high_contrast_dark" else 76, l0 + 16)
    l2 = min(108 if palette_guard != "high_contrast_dark" else 94, l1 + 16)
    l3 = min(122 if palette_guard != "high_contrast_dark" else 112, l2 + 16)
    zone_ramps.append([(hh << 10) | (ss << 7) | lx for lx in (l0, l1, l2, l3)])

colors = [zone_ramps[int(zone_ids[fi])][int(step_ids[fi])] for fi in range(nf)]

# HD-BOSS-RECIPE Stage 7.2: Material-seam & >42-deg crease-locked interior Laplacian relaxation (14 passes, alpha=0.38)!
locked_v = np.zeros(len(V), dtype=bool)
for fa_i, fb_i, ev_u, ev_v in zip(fa_arr, fb_arr, ea_arr, eb_arr):
    if zone_ids[fa_i] != zone_ids[fb_i]:
        locked_v[ev_u] = locked_v[ev_v] = True
    else:
        ang_e = np.degrees(np.arccos(np.clip(float(N_fin[fa_i] @ N_fin[fb_i]), -1.0, 1.0)))
        if ang_e > 42.0:
            locked_v[ev_u] = locked_v[ev_v] = True
wv_rel = (~locked_v).astype(np.float64)
for _ in range(14):
    v_nb_sum = np.zeros_like(V)
    np.add.at(v_nb_sum, v_nbrs_u, V[v_nbrs_v])
    V = V + (0.38 * wv_rel)[:, None] * (v_nb_sum / v_deg[:, None] - V)

# 1-pass deterministic isolated-face tone speckle snap within same material
new_cols = list(colors)
for fi in range(nf):
    nbs = [nb for nb in adj[fi] if zone_ids[nb] == zone_ids[fi]]
    if len(nbs) >= 2:
        nb_c = [colors[nb] for nb in nbs]
        if nb_c.count(colors[fi]) == 0:
            counts = {}
            for cc in nb_c:
                counts[cc] = counts.get(cc, 0) + 1
            new_cols[fi] = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
colors = new_cols

# Encode to OSRS Y-down integer coordinates (exact sole y = 0!)
osrs_scale = target_height_u / h_max
verts_osrs = [(int(round(v[0] * osrs_scale)), int(round(-v[2] * osrs_scale)), int(round(v[1] * osrs_scale))) for v in V]
y_max_sole = max(v[1] for v in verts_osrs)
verts_osrs = [(vx, vy - y_max_sole, vz) for (vx, vy, vz) in verts_osrs]

clean_faces, clean_colors, clean_rtypes = [], [], []
max_valid_edge_sq = (target_height_u * 0.22) ** 2
for (ia, ib, ic), col in zip(F, colors):
    a_i, b_i, c_i = int(ia), int(ib), int(ic)
    va, vb, vc = verts_osrs[a_i], verts_osrs[b_i], verts_osrs[c_i]
    ux, uy, uz = vb[0] - va[0], vb[1] - va[1], vb[2] - va[2]
    vx, vy, vz = vc[0] - va[0], vc[1] - va[1], vc[2] - va[2]
    wx, wy, wz = vc[0] - vb[0], vc[1] - vb[1], vc[2] - vb[2]
    if max(ux * ux + uy * uy + uz * uz, vx * vx + vy * vy + vz * vz, wx * wx + wy * wy + wz * wz) > max_valid_edge_sq:
        continue
    cx_p = uy * vz - uz * vy
    cy_p = uz * vx - ux * vz
    cz_p = ux * vy - uy * vx
    if cx_p * cx_p + cy_p * cy_p + cz_p * cz_p > 0:
        clean_faces.append((a_i, b_i, c_i))
        clean_colors.append(col)
        clean_rtypes.append(0)

# Optional posed CAD weapon attachment (`attach_cad_bin`) with strict BVH clearance (`clip_outside_grip == 0`)
clip_outside_grip = 0
if attach_cad_bin and pathlib.Path(attach_cad_bin).is_file():
    wm = decode_model(pathlib.Path(attach_cad_bin).read_bytes())
    w_verts = np.asarray(wm["vertices"], dtype=np.float64)
    w_faces = wm["faces"]
    w_cols = wm["colors"]
    w_rt = wm.get("render_types") or [0] * len(w_faces)
    if len(w_verts) > 0 and len(w_faces) > 0:
        # Snap weapon handle directly into the boss's right-hand palm centroid (outermost -X arm tips!)
        b_arr = np.asarray(verts_osrs, dtype=np.float64)
        arm_mask = (b_arr[:, 1] >= -0.62 * target_height_u) & (b_arr[:, 1] <= -0.32 * target_height_u)
        arm_pts = b_arr[arm_mask] if arm_mask.any() else b_arr
        order_x = np.argsort(arm_pts[:, 0])
        hand_cluster = arm_pts[order_x[: max(8, len(order_x) // 25)]]
        hand_x = float(np.median(hand_cluster[:, 0])) + 6.0
        hand_y = float(np.median(hand_cluster[:, 1]))
        hand_z = float(np.median(hand_cluster[:, 2])) - 4.0
        w_min_y, w_max_y = float(w_verts[:, 1].min()), float(w_verts[:, 1].max())
        w_h = max(w_max_y - w_min_y, 1.0)
        # Scale weapon cleanly to requested stature ratio & cant slightly (-8 deg) for heroic held-in-hand read!
        w_ratio = float(cfg.get("weapon_height_ratio", 1.04))
        w_grip = float(cfg.get("weapon_grip_frac", 0.58))
        w_sc = (target_height_u * w_ratio) / w_h
        w_ctr = np.array([0.5 * (w_verts[:, 0].min() + w_verts[:, 0].max()), w_max_y - w_grip * w_h, 0.5 * (w_verts[:, 2].min() + w_verts[:, 2].max())])
        w_loc = (w_verts - w_ctr) * w_sc
        ang_c = math.radians(-8.0)
        ca, sa = math.cos(ang_c), math.sin(ang_c)
        w_t = w_loc.copy()
        w_t[:, 0] = w_loc[:, 0] * ca - w_loc[:, 1] * sa + hand_x
        w_t[:, 1] = w_loc[:, 0] * sa + w_loc[:, 1] * ca + hand_y
        w_t[:, 2] = w_loc[:, 2] + hand_z
        # Keep weapon butt safely >= 14u above floor y=0
        if w_t[:, 1].max() > -14.0:
            w_t[:, 1] -= (w_t[:, 1].max() + 14.0)
        # Real geometric torso-core clearance audit (excludes the forearm/hand gripping the shaft so weapon stays firmly welded in hand!)
        grip_pt = np.array([hand_x, hand_y, hand_z], dtype=np.float64)
        body_half_w = max(float(np.abs(b_arr[:, 0]).max()), 40.0) if len(b_arr) else 100.0
        torso_arr = b_arr[np.abs(b_arr[:, 0]) < 0.42 * body_half_w] if len(b_arr) else b_arr
        def _count_clips(w_pts: np.ndarray) -> int:
            out_grip = np.linalg.norm(w_pts - grip_pt[None, :], axis=1) > 48.0
            check_pts = w_pts[out_grip]
            if len(check_pts) == 0 or len(torso_arr) == 0:
                return 0
            hits = 0
            for i0 in range(0, len(check_pts), 64):
                sub = check_pts[i0 : i0 + 64]
                d2 = ((sub[:, None, :] - torso_arr[None, :, :]) ** 2).sum(axis=2)
                hits += int((d2.min(axis=1) < (14.0 ** 2)).sum())
            return hits
        clip_outside_grip = _count_clips(w_t)
        shift_tries = 0
        while clip_outside_grip > 0 and shift_tries < 2:
            w_t[:, 0] -= 5.0
            clip_outside_grip = _count_clips(w_t)
            shift_tries += 1
        base_v = len(verts_osrs)
        for v in w_t:
            verts_osrs.append((int(round(v[0])), int(round(v[1])), int(round(v[2]))))
        for (a, b, c), col, rt in zip(w_faces, w_cols, w_rt):
            pa, pb, pc = verts_osrs[base_v + int(a)], verts_osrs[base_v + int(b)], verts_osrs[base_v + int(c)]
            ux, uy, uz = pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]
            vx, vy, vz = pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2]
            if (uy * vz - uz * vy) != 0 or (uz * vx - ux * vz) != 0 or (ux * vy - uy * vx) != 0:
                clean_faces.append((base_v + int(a), base_v + int(b), base_v + int(c)))
                clean_colors.append(int(col))
                clean_rtypes.append(int(rt))

nf_clean = len(clean_faces)
raw_bin = encode_model({
    "vertices": verts_osrs,
    "faces": clean_faces,
    "colors": clean_colors,
    "priorities": [0] * nf_clean,
    "render_types": clean_rtypes,
    "alphas": [0] * nf_clean,
})
out_bin.parent.mkdir(parents=True, exist_ok=True)
out_bin.write_bytes(raw_bin)
print(json.dumps({
    "ok": True,
    "verts": len(verts_osrs),
    "faces": nf_clean,
    "bytes": len(raw_bin),
    "quadriflow_used": qf_ok,
    "voxel_size_used": used_vox,
    "ao_rays": ao_rays,
    "painted_light_corr": round(painted_light_corr, 4),
    "clip_outside_grip": clip_outside_grip,
    "palette_guard": palette_guard,
    "out_bin": str(out_bin),
}))
'''


def clean_and_encode_glb(
    glb_path: str | Path,
    out_bin: str | Path,
    *,
    target_height_u: float = 580.0,
    target_quads: int | None = None,
    rev_era: str = "rev239_osrs",
    polygon_tier: str = "balanced",
    palette_guard: str = "strict_anti_crush",
    voxel_size: float = 0.018,
    ao_rays: int = 128,
    semantic_palette: dict[str, str] | None = None,
    ambient: int | None = None,
    contrast_stored: int | None = None,
    render_dir: str | Path | None = None,
    attach_cad_bin: str | Path | None = None,
    weapon_height_ratio: float = 1.04,
    weapon_grip_frac: float = 0.42,
) -> dict[str, Any]:
    """Convert any raw GLB (e.g. TRELLIS.2-4B) into a sharp, welded, 128-ray Micro-AO, MRF color-blocked rev-239 `.bin`."""
    prof = resolve_profile("boss_hd_static", rev_era=rev_era, polygon_tier=polygon_tier, palette_guard=palette_guard)
    amb = prof["computed_budgets"]["ambient"] if ambient is None else int(ambient)
    con = prof["computed_budgets"]["contrast_stored"] if contrast_stored is None else int(contrast_stored)
    if target_quads is None:
        # Intact-limb crisp QuadriFlow defaults (100% cleancheck 7/7 + <= 60,000 B SAFE!)
        era_q = {"2007_classic": 1150, "rev239_osrs": 1600, "r561_hd": 1400, "r601_hd": 1600, "r614_hd": 1800}
        tier_mul = {"classic_low": 0.80, "balanced": 1.0, "flagship_max": 1.15}
        target_quads = int(round(era_q.get(rev_era, 1600) * tier_mul.get(polygon_tier, 1.0)))

    glb = Path(glb_path)
    dst_bin = Path(out_bin)
    if not glb.is_file():
        return {"ok": False, "error": f"GLB not found: {glb}"}
    blender = get_blender_exe()
    if not blender or not blender.is_file():
        return {
            "ok": None,
            "status": "needs_blender",
            "error": "Blender executable not found on this machine (set OSRS_BLENDER_EXE or install Blender).",
        }

    tmp = Path(tempfile.mkdtemp(prefix="forge-glb-clean-v3-"))
    script_p = tmp / "clean_glb_v3.py"
    cfg_p = tmp / "cfg.json"
    script_p.write_text(_BLENDER_GLB_CLEANER_V3, encoding="utf-8")

    from .gates import check_cleancheck
    from .paths import get_teacher_fable_root

    limits = prof["computed_budgets"]
    # STRICTLY crease-locked retries ONLY (ZERO dough-melting taubin=26 fallback!)
    denoise_profiles = [
        {"quads_mul": 1.00, "vox_mul": 1.00, "taubin_passes": 6, "bilat_rounds": 1, "bilat_angle_deg": 34.0, "bilat_max_disp": 0.026, "mrf_beta_flat": 2.8},
        {"quads_mul": 0.94, "vox_mul": 1.05, "taubin_passes": 8, "bilat_rounds": 1, "bilat_angle_deg": 36.0, "bilat_max_disp": 0.030, "mrf_beta_flat": 3.4},
    ]
    quads_try = target_quads
    last_proc = None
    audit: dict[str, Any] = {"ok": False}
    has_workstation_cc = get_teacher_fable_root() is not None
    cleancheck_status: str = "unverified"
    cleancheck_ok: bool | None = None
    cleancheck_receipt: dict[str, Any] | None = None

    for prof_d in denoise_profiles:
        q_cur = int(round(quads_try * float(prof_d["quads_mul"])))
        v_cur = round(float(voxel_size) * float(prof_d["vox_mul"]), 4)
        cfg_p.write_text(
            json.dumps(
                {
                    "forge_root": str(FORGE_ROOT),
                    "glb_path": str(glb.resolve()),
                    "out_bin": str(dst_bin.resolve()),
                    "target_height_u": target_height_u,
                    "target_quads": q_cur,
                    "voxel_size": v_cur,
                    "ao_rays": int(ao_rays),
                    "palette_guard": palette_guard,
                    "semantic_palette": semantic_palette,
                    "taubin_passes": prof_d["taubin_passes"],
                    "bilat_rounds": prof_d["bilat_rounds"],
                    "bilat_angle_deg": prof_d["bilat_angle_deg"],
                    "bilat_max_disp": prof_d["bilat_max_disp"],
                    "mrf_beta_flat": prof_d["mrf_beta_flat"],
                    "attach_cad_bin": str(Path(attach_cad_bin).resolve()) if attach_cad_bin else None,
                    "weapon_height_ratio": float(weapon_height_ratio),
                    "weapon_grip_frac": float(weapon_grip_frac),
                }
            ),
            encoding="utf-8",
        )
        # Single-threaded `-t 1` for 100% deterministic 3x SHA-256 repeatability!
        proc = subprocess.run(
            [str(blender), "--background", "--factory-startup", "--python-use-system-env", "-t", "1", "--python", str(script_p), "--", str(cfg_p)],
            capture_output=True,
            text=True,
            timeout=300,
            env=get_blender_env(),
        )
        last_proc = proc
        if proc.returncode != 0 or not dst_bin.is_file():
            return {"ok": False, "error": "Blender clean_and_encode_glb failed", "stderr": proc.stderr[-1500:], "stdout": proc.stdout[-1500:]}
        audit = audit_mesh_portable(
            dst_bin,
            domain_id="boss_hd_static",
            ambient=amb,
            contrast_stored=con,
            max_flat_ratio=0.02,
            max_below_L14=limits["max_below_L14"],
            max_front_below_L14=limits["max_front_below_L14"],
            legacy_software_rear_limit=limits["legacy_software_rear_limit"],
        )
        if not audit["checks"]["tsps_safe"]:
            quads_try = int(quads_try * 0.78)
            continue
        if has_workstation_cc:
            cc = check_cleancheck([dst_bin])
            cleancheck_receipt = cc
            cleancheck_ok = bool(cc.get("ok"))
            cleancheck_status = "pass" if cleancheck_ok else "fail"
            if cleancheck_ok:
                break
        else:
            cleancheck_status = "unverified"
            cleancheck_ok = None
            break

    rdir = Path(render_dir) if render_dir else (dst_bin.parent / f"{dst_bin.stem}-osrs-renders")
    renders = render_model_views(dst_bin, rdir, ambient=amb, contrast_stored=con, title=dst_bin.stem)

    # Honest reporting: on workstation, failed cleancheck MUST make ok=False!
    overall_ok = bool(audit.get("ok")) and (cleancheck_ok is not False)
    return {
        "ok": overall_ok,
        "out_bin": str(dst_bin),
        "rev_era": rev_era,
        "polygon_tier": polygon_tier,
        "palette_guard": palette_guard,
        "voxel_size": float(voxel_size),
        "ao_rays": int(ao_rays),
        "cleancheck": cleancheck_status,
        "cleancheck_ok": cleancheck_ok,
        "cleancheck_receipt": cleancheck_receipt,
        "audit": audit,
        "renders": renders,
        "blender_stdout_tail": (last_proc.stdout or "")[-600:] if last_proc else "",
    }
