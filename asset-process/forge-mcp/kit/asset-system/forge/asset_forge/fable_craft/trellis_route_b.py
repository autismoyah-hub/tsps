"""Portable Fable Route B TRELLIS.2 Pipeline (`asset_forge.fable_craft.trellis_route_b`) — Forge v7.0-frozen.

100% portable, cache-path-agnostic implementation of Fable's proven Goal v6 Strong Route B
pipeline (`boss-01` Drowned Admiral, `weapon-02` Raven's Beak, `weapon-03` Shattered Halo):
  1. `discover_trellis_runtime()`: Auto-discovers a `gradio_client`-capable Python runtime and
     `HF_TOKEN` without ever printing, logging, or serializing the token value.
  2. `generate_trellis2_glb(concept_png, out_glb, seed=42, decimation_target=200000)`:
     Invokes `microsoft/TRELLIS.2` (`/start_session` -> `/preprocess_image` -> `/generate_glb`
     at 1024 resolution) via subprocess on the discovered `gradio_client` Python, with a strict
     Rule 6 upload guard refusing any path containing `study/`, `peer/`, `real_`, or `cache/`.
  3. `glb_to_raw_npz(glb_path, out_npz, target_length=300.0, butt_z=None)`:
     Runs headless Blender (`--python-use-system-env`) to load the `.glb`, sample baked vertex
     or PBR Base Color texture RGB per face, normalize scale/orientation, and save `V, F, C_rgb`.
  4. `reduce_and_paint_osrs_crisp(V, F, C_rgb, target_tris=2800, n_materials=4, tone_steps=4, importance_mask=None)`:
     Pure NumPy/SciPy Kairos-style Lab clustering + MRF smoothing + island cleanup + grounded
     OSRS HSL tonal quantization (blocking neon pastels) + seam-preserving QEM reduction +
     integer lattice snap + zero degenerate faces -> `(V, F, C_packed)`.
  5. `render_six_view_overlay(raw_npz, ours_npz, out_png)`:
     PIL/NumPy software rasterizer rendering Fable's `target | ours | overlay` 6-camera visual
     comparison sheet (`front`, `back`, `left`, `right`, `top`, `q34`) with per-view IoU.
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from PIL import Image, ImageDraw
from scipy.optimize import linear_sum_assignment
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from .. import crisp_mesh_ops as OPS
from .. import crisp_osrs_pipeline as COP
from .. import crisp_qem as QEM
from .. import osrs_codec, paths
from .mesh_kit import pack, unpack

TRELLIS_SPACE_ID = "microsoft/TRELLIS.2"

# Rule 6 forbidden upload path segments / filename prefixes (never upload real game/cache renders!)
_RULE6_FORBIDDEN_DIRS = frozenset({"study", "peer", "peers", "cache", "osrs-cache-239", "rev239"})
_RULE6_FORBIDDEN_SUBSTRINGS = ("study/", "peer/", "real_", "cache/")

SIX_VIEWS: tuple[str, ...] = ("front", "back", "left", "right", "top", "q34")


# ------------------------------------------------------------------ 1. Runtime Discovery (Zero Token Leakage)
def _python_has_gradio_client(py_exe: Path) -> bool:
    """Fast check whether a Python executable has `gradio_client` installed without leaking secrets."""
    if not py_exe.is_file():
        return False
    try:
        if py_exe.resolve() == Path(sys.executable).resolve():
            return importlib.util.find_spec("gradio_client") is not None
    except Exception:
        pass
    # Fast filesystem check for site-packages/gradio_client in typical venv layouts
    venv_root = py_exe.parent.parent
    for cand in (
        venv_root / "Lib" / "site-packages" / "gradio_client",
        *venv_root.glob("lib/python*/site-packages/gradio_client"),
    ):
        if cand.is_dir():
            return True
    # Fallback: quick import probe (only when executable exists and wasn't matched by venv layout)
    try:
        p = subprocess.run(
            [str(py_exe), "-B", "-c", "import importlib.util, sys; sys.exit(0 if importlib.util.find_spec('gradio_client') else 1)"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return p.returncode == 0
    except Exception:
        return False


def _resolve_hf_token_source() -> tuple[bool, str | None, Path | None]:
    """Return `(has_token, source_kind, token_file_path)` WITHOUT ever returning or logging the token value."""
    if os.environ.get("HF_TOKEN", "").strip():
        return True, "env:HF_TOKEN", None
    env_file = os.environ.get("OSRS_HF_TOKEN_FILE", "").strip()
    if env_file:
        p = Path(env_file)
        if p.is_file():
            try:
                if p.read_text(encoding="utf-8", errors="ignore").strip():
                    return True, "env:OSRS_HF_TOKEN_FILE", p
            except Exception:
                pass
    if paths.is_strict_isolation():
        return False, None, None
    default_tok = Path.home() / ".cache" / "huggingface" / "token"
    if default_tok.is_file():
        try:
            if default_tok.read_text(encoding="utf-8", errors="ignore").strip():
                return True, "file:~/.cache/huggingface/token", default_tok
        except Exception:
            pass
    return False, None, None


def discover_trellis_runtime() -> dict[str, Any]:
    """Auto-discover a `gradio_client`-capable Python runtime and HF token availability.

    NEVER prints, logs, or returns any token secret. Strictly honors `OSRS_FORGE_STRICT_ISOLATION=1`.
    """
    strict = paths.is_strict_isolation()
    candidates: list[Path] = []

    for env_key in ("OSRS_TRELLIS_PYTHON", "OSRS_HF_VENV_PYTHON"):
        val = os.environ.get(env_key, "").strip()
        if val:
            candidates.append(Path(val))

    # Current interpreter if gradio_client is installed in it
    candidates.append(Path(sys.executable))

    if not strict:
        hf_py = paths.get_hf_venv_python()
        if hf_py is not None:
            candidates.append(hf_py)
        for cand in (
            paths.FORGE_ROOT / ".venv-trellis" / "Scripts" / "python.exe",
            paths.FORGE_ROOT / ".venv-3d" / "Scripts" / "python.exe",
            paths.FORGE_ROOT / ".venv-trellis" / "bin" / "python",
            paths.FORGE_ROOT / ".venv-3d" / "bin" / "python",
            Path.home() / ".venv-trellis" / "Scripts" / "python.exe",
            Path.home() / ".venv-trellis" / "bin" / "python",
        ):
            candidates.append(cand)

    seen: set[str] = set()
    chosen_py: Path | None = None
    for cand in candidates:
        key = str(cand).lower()
        if key in seen:
            continue
        seen.add(key)
        if _python_has_gradio_client(cand):
            chosen_py = cand
            break

    has_tok, tok_source, _ = _resolve_hf_token_source()
    return {
        "ok": bool(chosen_py is not None and has_tok),
        "python_exe": str(chosen_py) if chosen_py is not None else None,
        "has_hf_token": bool(has_tok),
        "token_source": tok_source,
        "space": TRELLIS_SPACE_ID,
        "strict_isolation": bool(strict),
    }


# ------------------------------------------------------------------ 2. Rule 6 Guard + TRELLIS.2 Generation
def _check_rule6_upload_path(concept_png: str | Path) -> dict[str, Any]:
    """Hard Rule 6 guard: refuse uploading any game-cache, peer, study, or real_* image path."""
    raw = str(concept_png)
    norm = raw.replace("\\", "/").lower()
    p = Path(raw)
    parts_low = [part.lower() for part in p.parts]
    fname_low = p.name.lower()

    reasons: list[str] = []
    for sub in _RULE6_FORBIDDEN_SUBSTRINGS:
        if sub in norm:
            reasons.append(f"path contains forbidden segment '{sub}'")
    for part in parts_low[:-1]:
        if part in _RULE6_FORBIDDEN_DIRS:
            reasons.append(f"directory '{part}' is private/game-cache material")
    if fname_low.startswith("real_") or fname_low.startswith("peer_") or fname_low.startswith("stock_"):
        reasons.append(f"filename '{p.name}' indicates real game/peer asset")

    if reasons:
        return {
            "ok": False,
            "status": "rule6_upload_refused",
            "path": raw,
            "error": "AGENTS.md Rule 6 refusal: private/game-cache/peer/study renders must NEVER be uploaded to TRELLIS.2 ("
            + "; ".join(dict.fromkeys(reasons))
            + "). Upload ONLY original concept art.",
        }
    return {"ok": True, "path": raw}


_TRELLIS_ROUTE_B_SUBPROC = r'''
import json, os, pathlib, shutil, sys, time
from gradio_client import Client, handle_file

cfg = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
src = pathlib.Path(cfg["concept_png"])
out = pathlib.Path(cfg["out_glb"])

tok = os.environ.get("HF_TOKEN", "").strip()
if not tok and cfg.get("token_file"):
    tok = pathlib.Path(cfg["token_file"]).read_text(encoding="utf-8").strip()
if not tok:
    raise RuntimeError("HF_TOKEN not available inside subprocess")

def _path_of(x):
    return (x.get("path") or x.get("value") or x.get("name")) if isinstance(x, dict) else x

t0 = time.time()
client = Client(cfg["space"], token=tok, verbose=False)
client.predict(api_name="/start_session")
pre = _path_of(client.predict(input=handle_file(str(src)), api_name="/preprocess_image"))
out.parent.mkdir(parents=True, exist_ok=True)
pre_dst = out.with_name(out.stem + "_preprocessed" + pathlib.Path(pre).suffix)
shutil.copy2(pre, pre_dst)

settings = dict(
    seed=int(cfg["seed"]),
    resolution="1024",
    ss_guidance_strength=7.5,
    ss_guidance_rescale=0.7,
    ss_sampling_steps=12,
    ss_rescale_t=5.0,
    shape_slat_guidance_strength=7.5,
    shape_slat_guidance_rescale=0.5,
    shape_slat_sampling_steps=12,
    shape_slat_rescale_t=3.0,
    tex_slat_guidance_strength=1.0,
    tex_slat_guidance_rescale=0.0,
    tex_slat_sampling_steps=12,
    tex_slat_rescale_t=3.0,
    decimation_target=int(cfg["decimation_target"]),
    texture_size=1024,
)
res = client.predict(image=handle_file(pre), api_name="/generate_glb", **settings)
if isinstance(res, (list, tuple)):
    res = res[0]
glb_src = _path_of(res)
shutil.copy2(glb_src, out)

meta = dict(
    space=cfg["space"],
    input=src.name,
    settings=settings,
    bytes=out.stat().st_size,
    preprocessed=pre_dst.name,
    seconds_wall=round(time.time() - t0, 1),
    started=time.strftime("%Y-%m-%dT%H:%M:%S"),
)
out.with_suffix(".json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
print("TRELLIS_ROUTE_B_OK:" + json.dumps({"out_glb": str(out), "preprocessed": str(pre_dst), "bytes": meta["bytes"], "seconds_wall": meta["seconds_wall"]}))
'''


def generate_trellis2_glb(
    concept_png: str | Path,
    out_glb: str | Path,
    seed: int = 42,
    decimation_target: int = 200000,
    *,
    timeout_s: int = 420,
) -> dict[str, Any]:
    """Generate a raw 1024-res TRELLIS.2 `.glb` from an original concept PNG via discovered `gradio_client` Python.

    Enforces Rule 6 BEFORE any runtime lookup or network call: rejects paths containing `study/`,
    `peer/`, `real_`, or `cache/`. Never prints or logs `HF_TOKEN`.
    """
    guard = _check_rule6_upload_path(concept_png)
    if not guard["ok"]:
        return guard

    src = Path(concept_png)
    if not src.is_file():
        return {"ok": False, "status": "missing_concept_png", "error": f"Concept image not found: {src}"}

    rt = discover_trellis_runtime()
    if not rt["ok"]:
        return {
            "ok": None,
            "status": "needs_trellis_runtime",
            "space": TRELLIS_SPACE_ID,
            "runtime": rt,
            "reason": "gradio_client Python runtime or HF_TOKEN not available in this environment.",
        }

    _, _, tok_file = _resolve_hf_token_source()
    dst = Path(out_glb)
    dst.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="forge_trellis_rb_") as tmp:
        tmp_p = Path(tmp)
        cfg_p = tmp_p / "cfg.json"
        sc_p = tmp_p / "run_trellis.py"
        cfg_p.write_text(
            json.dumps(
                {
                    "space": TRELLIS_SPACE_ID,
                    "concept_png": str(src.resolve()),
                    "out_glb": str(dst.resolve()),
                    "token_file": str(tok_file.resolve()) if tok_file is not None else None,
                    "seed": int(seed),
                    "decimation_target": int(decimation_target),
                }
            ),
            encoding="utf-8",
        )
        sc_p.write_text(_TRELLIS_ROUTE_B_SUBPROC, encoding="utf-8")
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        t0 = time.time()
        proc = subprocess.run(
            [str(rt["python_exe"]), "-B", str(sc_p), str(cfg_p)],
            capture_output=True,
            text=True,
            timeout=int(timeout_s),
            env=env,
        )

    if proc.returncode != 0 or not dst.is_file():
        return {
            "ok": False,
            "status": "trellis_error",
            "space": TRELLIS_SPACE_ID,
            "error": "TRELLIS.2 Space call failed (zero fallback provider per Rule 7).",
            "stderr": (proc.stderr or "")[-1200:],
            "stdout": (proc.stdout or "")[-600:],
        }

    pre_matches = sorted(dst.parent.glob(f"{dst.stem}_preprocessed.*"))
    return {
        "ok": True,
        "status": "generated",
        "space": TRELLIS_SPACE_ID,
        "seed": int(seed),
        "decimation_target": int(decimation_target),
        "out_glb": str(dst.resolve()),
        "preprocessed": str(pre_matches[0].resolve()) if pre_matches else None,
        "bytes": int(dst.stat().st_size),
        "seconds_wall": round(time.time() - t0, 1),
    }


# ------------------------------------------------------------------ 3. Headless Blender GLB -> Raw NPZ
_GLB_TO_RAW_NPZ_BLENDER = r"""
import bpy, sys, math
import numpy as np

args = sys.argv[sys.argv.index('--') + 1:]
glb_path, out_npz, target_len_s, butt_z_s = args[0], args[1], args[2], args[3]
target_len = float(target_len_s)
butt_z = None if butt_z_s == "NONE" else float(butt_z_s)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb_path)
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
if not objs:
    raise RuntimeError("No MESH objects found in GLB")

def _get_base_color_source(mat):
    default_rgb = np.array([0.55, 0.52, 0.48], dtype=np.float64)
    if mat is None or not mat.use_nodes or mat.node_tree is None:
        return None, default_rgb
    bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is None:
        return None, default_rgb
    inp = bsdf.inputs.get('Base Color')
    if inp is None:
        return None, default_rgb
    if inp.is_linked:
        src_node = inp.links[0].from_node
        if src_node.type == 'TEX_IMAGE' and src_node.image is not None:
            im = src_node.image
            w, h = int(im.size[0]), int(im.size[1])
            if w > 0 and h > 0:
                px = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, :3]
                return px, default_rgb
    dv = inp.default_value
    return None, np.array([float(dv[0]), float(dv[1]), float(dv[2])], dtype=np.float64)

def _sample_tex(px, uvs):
    h, w = px.shape[:2]
    u = np.mod(uvs[:, 0], 1.0) * (w - 1)
    v = np.mod(uvs[:, 1], 1.0) * (h - 1)
    x0 = np.floor(u).astype(np.int64)
    y0 = np.floor(v).astype(np.int64)
    x1 = np.minimum(x0 + 1, w - 1)
    y1 = np.minimum(y0 + 1, h - 1)
    dx = (u - x0)[:, None]
    dy = (v - y0)[:, None]
    c00 = px[y0, x0]
    c10 = px[y0, x1]
    c01 = px[y1, x0]
    c11 = px[y1, x1]
    return (c00 * (1.0 - dx) + c10 * dx) * (1.0 - dy) + (c01 * (1.0 - dx) + c11 * dx) * dy

all_V = []
all_F = []
all_C = []
v_off = 0

deps = bpy.context.evaluated_depsgraph_get()
for obj in objs:
    ev = obj.evaluated_get(deps)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    if len(me.vertices) == 0 or len(me.loop_triangles) == 0:
        ev.to_mesh_clear()
        continue
    mw = obj.matrix_world
    verts = np.array([list(mw @ v.co) for v in me.vertices], dtype=np.float64)
    lt = me.loop_triangles
    n_tri = len(lt)
    tris = np.empty((n_tri, 3), dtype=np.int64)
    cols = np.empty((n_tri, 3), dtype=np.float64)

    uv_layer = me.uv_layers.active.data if me.uv_layers.active is not None else None
    vcol_attr = me.color_attributes.active_color if hasattr(me, "color_attributes") and me.color_attributes.active_color else None

    mat_cache = {}
    for mi, mat in enumerate(me.materials):
        mat_cache[mi] = _get_base_color_source(mat)
    if not mat_cache:
        mat_cache[0] = (None, np.array([0.55, 0.52, 0.48], dtype=np.float64))

    for i, t in enumerate(lt):
        tris[i] = (t.vertices[0] + v_off, t.vertices[1] + v_off, t.vertices[2] + v_off)

    # Sample colour per material bucket for speed
    mat_idx = np.array([t.material_index for t in lt], dtype=np.int64)
    if uv_layer is not None:
        uv_all = np.empty((n_tri, 3, 2), dtype=np.float64)
        for i, t in enumerate(lt):
            for k in range(3):
                uv = uv_layer[t.loops[k]].uv
                uv_all[i, k, 0] = uv[0]
                uv_all[i, k, 1] = uv[1]
        for mi in np.unique(mat_idx):
            sel = mat_idx == mi
            px, def_rgb = mat_cache.get(int(mi), (None, np.array([0.55, 0.52, 0.48])))
            if px is not None:
                u0, u1, u2 = uv_all[sel, 0], uv_all[sel, 1], uv_all[sel, 2]
                uc = (u0 + u1 + u2) / 3.0
                # 4-tap barycentric average (centroid + 3 mid-centroid taps)
                taps = (
                    _sample_tex(px, uc)
                    + _sample_tex(px, 0.5 * (uc + u0))
                    + _sample_tex(px, 0.5 * (uc + u1))
                    + _sample_tex(px, 0.5 * (uc + u2))
                ) * 0.25
                cols[sel] = np.clip(taps, 0.0, 1.0)
            else:
                cols[sel] = def_rgb
    elif vcol_attr is not None:
        data = vcol_attr.data
        dom = vcol_attr.domain
        for i, t in enumerate(lt):
            if dom == 'CORNER':
                c = np.mean([data[t.loops[k]].color[:3] for k in range(3)], axis=0)
            else:
                c = np.mean([data[t.vertices[k]].color[:3] for k in range(3)], axis=0)
            cols[i] = np.clip(c, 0.0, 1.0)
    else:
        for mi in np.unique(mat_idx):
            sel = mat_idx == mi
            _, def_rgb = mat_cache.get(int(mi), (None, np.array([0.55, 0.52, 0.48])))
            cols[sel] = def_rgb

    all_V.append(verts)
    all_F.append(tris)
    all_C.append(cols)
    v_off += len(verts)
    ev.to_mesh_clear()

V = np.vstack(all_V)
F = np.vstack(all_F)
C_rgb = np.vstack(all_C).astype(np.float32)

span_z = float(np.ptp(V[:, 2]))
if span_z < 1e-6:
    span_z = max(float(np.ptp(V[:, 0])), float(np.ptp(V[:, 1])), 1e-6)
s = target_len / span_z
low_mask = V[:, 2] <= (V[:, 2].min() + 0.4 * max(float(np.ptp(V[:, 2])), 1e-6))
ref_pts = V[low_mask] if low_mask.any() else V
cx = float(np.median(ref_pts[:, 0]))
cy = float(np.median(ref_pts[:, 1]))
z0 = 0.0 if butt_z is None else float(butt_z)
Vm = np.column_stack([(V[:, 0] - cx) * s, (V[:, 1] - cy) * s, (V[:, 2] - V[:, 2].min()) * s + z0])
if abs(float(Vm[:, 0].min())) > float(Vm[:, 0].max()):
    Vm[:, 0] *= -1.0
    Vm[:, 1] *= -1.0

np.savez(out_npz, V=Vm, F=F, C_rgb=C_rgb, C=C_rgb, scale=np.float64(s))
print("GLB_TO_NPZ_OK", len(Vm), len(F), round(s, 4))
"""


def glb_to_raw_npz(
    glb_path: str | Path,
    out_npz: str | Path,
    target_length: float = 300.0,
    butt_z: float | None = None,
    *,
    timeout_s: int = 180,
) -> dict[str, Any]:
    """Load a TRELLIS.2 `.glb` via headless Blender, sample per-face RGB, normalize scale, and save `V, F, C_rgb`."""
    glb = Path(glb_path)
    if not glb.is_file():
        return {"ok": False, "status": "missing_glb", "error": f"GLB not found: {glb}"}

    bl = paths.get_blender_exe()
    if bl is None:
        return {"ok": None, "status": "needs_blender", "reason": "Blender executable not found."}

    dst = Path(out_npz)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="forge_glb2npz_") as tmp:
        sc = Path(tmp) / "glb_to_npz.py"
        sc.write_text(_GLB_TO_RAW_NPZ_BLENDER, encoding="utf-8")
        bz_arg = "NONE" if butt_z is None else str(float(butt_z))
        proc = subprocess.run(
            [
                str(bl),
                "-b",
                "--factory-startup",
                "--python-use-system-env",
                "--python-exit-code",
                "1",
                "-P",
                str(sc),
                "--",
                str(glb.resolve()),
                str(dst.resolve()),
                str(float(target_length)),
                bz_arg,
            ],
            capture_output=True,
            text=True,
            timeout=int(timeout_s),
            env=paths.get_blender_env(),
        )

    if proc.returncode != 0 or not dst.is_file():
        return {
            "ok": False,
            "status": "blender_error",
            "stderr": (proc.stderr or "")[-1200:],
            "stdout": (proc.stdout or "")[-600:],
        }

    with np.load(dst) as z:
        V = z["V"]
        F = z["F"]
        scale = float(z["scale"]) if "scale" in z else 1.0
        bmin = [round(float(x), 2) for x in V.min(axis=0)]
        bmax = [round(float(x), 2) for x in V.max(axis=0)]
        nv, nf = int(len(V)), int(len(F))
    return {
        "ok": True,
        "status": "converted",
        "out_npz": str(dst.resolve()),
        "verts": nv,
        "tris": nf,
        "scale": round(scale, 4),
        "bbox_min": bmin,
        "bbox_max": bmax,
    }


# ------------------------------------------------------------------ 4. Portable Kairos-Style Reduction & Painting
def _rgb01_to_rs2_hsl(rgb: Sequence[float]) -> tuple[int, int, int]:
    """Convert sRGB `[0..1]^3` to RS2 `(h 0..63, s 0..7, l 0..127)`."""
    r = float(np.clip(rgb[0], 0.0, 1.0))
    g = float(np.clip(rgb[1], 0.0, 1.0))
    b = float(np.clip(rgb[2], 0.0, 1.0))
    mx = max(r, g, b)
    mn = min(r, g, b)
    l = 0.5 * (mx + mn)
    d = mx - mn
    if d < 1e-8:
        h = 0.0
        s = 0.0
    else:
        s = d / (2.0 - mx - mn) if l > 0.5 else d / max(mx + mn, 1e-8)
        if mx == r:
            h = ((g - b) / d + (6.0 if g < b else 0.0)) / 6.0
        elif mx == g:
            h = ((b - r) / d + 2.0) / 6.0
        else:
            h = ((r - g) / d + 4.0) / 6.0
    hi = int(round((h % 1.0) * 64.0)) % 64
    si = int(np.clip(round(s * 7.0), 0, 7))
    li = int(np.clip(round(l * 127.0), 4, 124))
    return hi, si, li


def _ground_material_hsl(
    h: int,
    s: int,
    l: int,
    *,
    is_accent: bool = False,
    is_restrained_highlight: bool = False,
    lab_chroma: float | None = None,
    warm_bias: float | None = None,
) -> tuple[int, int, int]:
    """Ground raw AI RGB/HSL into crisp OSRS tones (Forge v7.4-frozen).

    Prevents:
      1. Low-chroma dark/neutral/brown drift into washed-out lavender/purple (`H=38..52`):
         snaps cleanly to cool charcoal-iron `(40, 1, 10..20)` or warm dark timber/charcoal
         `(4, 2..3, 10..22)` preserving the concept's actual warm-vs-cool bias.
      2. Deep crimson/rust drift into flat pastel magenta-pink (`H=51..63`):
         keeps warm reds/rusts grounded in `(0..4, 5..7, 22..44)`.
      3. Neon pastel & chalky pale-grey primary body blowout (`L > 56..62`).
    """
    h_i = int(h) % 64
    s_i = int(np.clip(s, 0, 7))
    l_i = int(np.clip(l, 8, 108))

    if is_accent:
        return h_i, s_i, int(np.clip(l_i, 22, 68))

    is_low_chroma = (s_i <= 2) or (lab_chroma is not None and float(lab_chroma) < 18.0)

    # 1. Restrained pale bone/ivory/metal highlight (<20% of faces) retains highlight readability
    if is_restrained_highlight:
        if 38 <= h_i <= 52 and is_low_chroma:
            # Never turn pale ivory/bone into lavender; warm ivory (8, 2) vs cool steel (40, 1)
            is_warm = (warm_bias >= -0.015) if warm_bias is not None else False
            h_i = 8 if is_warm else 40
            s_i = 2 if is_warm else 1
        elif (18 <= h_i <= 48) or (51 <= h_i <= 58):
            s_i = min(s_i, 2)
        return h_i, s_i, int(np.clip(l_i, 16, 56))

    # 2. Low-chroma neutral/brown/grey primary clusters: NEVER drift into lavender/purple (H=38..52) or chalky putty-grey!
    if is_low_chroma and ((38 <= h_i <= 52) or (l_i <= 45) or (lab_chroma is not None and float(lab_chroma) < 18.0)):
        is_warm = (
            (float(warm_bias) >= -0.015)
            if warm_bias is not None
            else ((h_i <= 14) or (h_i >= 56))
        )
        if is_warm:
            # Warm dark timber / fur / charcoal: H=4, S=2..3, L=8..22
            h_i = 4
            s_i = 3 if (s_i >= 2 and (lab_chroma is None or float(lab_chroma) >= 10.0)) else 2
            l_i = int(np.clip(l_i, 8, 22))
        else:
            # Cool charcoal-iron / obsidian: H=40, S=1, L=8..20
            h_i = 40
            s_i = 1
            l_i = int(np.clip(l_i, 8, 20))
        return h_i, s_i, l_i

    # 3. Deep crimson / rust / magenta-pink wraparound guard: NEVER drift crimson into pastel pink/magenta!
    is_red_or_magenta = (h_i <= 5) or (h_i >= 51)
    if is_red_or_magenta:
        is_crimson_warm = (h_i <= 5) or (h_i >= 57) or (warm_bias is not None and float(warm_bias) >= -0.02)
        if is_crimson_warm:
            h_i = int(np.clip(h_i, 0, 4)) if h_i <= 5 else (1 if h_i >= 58 else 0)
            s_i = int(np.clip(max(5, s_i), 5, 7))
            l_i = int(np.clip(l_i, 20, 38))
            return h_i, s_i, l_i
        # Genuine cool plum/purple (51..56 with strong blue bias): keep grounded dark, never pastel pink
        l_i = int(np.clip(min(l_i, 32), 14, 32))
        s_i = int(np.clip(s_i, 2, 4))
        return h_i, s_i, l_i

    # 4. General cartoon pastel/neon guard for remaining body materials (mint-green 18..34, blue/periwinkle 35..48)
    if 18 <= h_i <= 48:
        if l_i > 44:
            l_i = min(40, max(16, int(round(l_i * 0.58))))
        if s_i >= 4:
            s_i = min(s_i, 3)
        return h_i, s_i, int(np.clip(l_i, 12, 40))

    # 5. Grounded warm/earth primary organic body
    return h_i, s_i, int(np.clip(l_i, 12, 44))


def _enforce_max_unique_osrs_colors(C_packed: np.ndarray, max_colors: int = 28) -> np.ndarray:
    """Ensure final reduced organic mesh uses at most `max_colors` unique OSRS colours (boss-01 used 23)."""
    if len(C_packed) == 0:
        return C_packed
    uniq, counts = np.unique(C_packed, return_counts=True)
    if len(uniq) <= int(max_colors):
        return C_packed
    order = np.argsort(-counts)
    kept = uniq[order[: int(max_colors)]]
    kh = ((kept >> 10) & 63).astype(np.float64)
    ks = ((kept >> 7) & 7).astype(np.float64)
    kl = (kept & 127).astype(np.float64)

    remap: dict[int, int] = {int(c): int(c) for c in kept}
    for c in uniq[order[int(max_colors):]]:
        ci = int(c)
        ch = float((ci >> 10) & 63)
        cs = float((ci >> 7) & 7)
        cl = float(ci & 127)
        dh = np.minimum(np.abs(kh - ch), 64.0 - np.abs(kh - ch))
        dist = (dh * 2.5) ** 2 + ((ks - cs) * 6.0) ** 2 + (kl - cl) ** 2
        remap[ci] = int(kept[int(np.argmin(dist))])
    return np.array([remap[int(c)] for c in C_packed], dtype=np.int64)


def _normalize_material_ramps(
    material_ramps: dict[str, Sequence[Sequence[int]]],
    max_total_colors: int = 24,
) -> list[dict[str, Any]]:
    """Normalize explicit Fable 4-value-group `material_ramps` (`<= 24` total OSRS colours)."""
    entries: list[dict[str, Any]] = []
    for raw_name, raw_steps in material_ramps.items():
        if not raw_steps:
            continue
        steps_clean: list[tuple[int, int, int]] = []
        for tup in raw_steps:
            h_i = int(tup[0]) & 63
            s_i = int(np.clip(int(tup[1]), 0, 7))
            l_i = int(np.clip(int(tup[2]), 2, 125))
            steps_clean.append((h_i, s_i, l_i))
        # Deduplicate while sorting dark -> light
        steps_clean = sorted(dict.fromkeys(steps_clean), key=lambda x: (x[2], x[1], x[0]))
        if len(steps_clean) > 8:
            idx = np.rint(np.linspace(0, len(steps_clean) - 1, 8)).astype(int)
            steps_clean = [steps_clean[i] for i in idx]
        name_l = str(raw_name).strip().lower()
        med_l = float(np.median([x[2] for x in steps_clean]))
        med_s = float(np.median([x[1] for x in steps_clean]))
        if any(tok in name_l for tok in ("pale", "bone", "ivory", "cream", "claw", "teeth", "glint")) or med_l >= 68.0:
            role = "pale"
        elif any(tok in name_l for tok in ("iron", "anchor", "steel", "obsidian", "metal")) or (med_l <= 18.0 and med_s <= 2.0):
            role = "iron"
        elif any(tok in name_l for tok in ("mid", "focal", "crimson", "robe", "shell", "accent")) or med_s >= 4.0:
            role = "mid"
        else:
            role = "dark"
        rgbs = np.array([osrs_codec.rs2_hsl_to_rgb(pack(h, s, l)) for h, s, l in steps_clean], dtype=np.float64) / 255.0
        labs = COP.srgb_to_lab(rgbs)
        entries.append({
            "name": str(raw_name),
            "role": role,
            "steps": steps_clean,
            "med_L": med_l,
            "med_S": med_s,
            "lab_center": np.median(labs, axis=0),
        })

    # Cap total unique colours across explicit ramps to <= max_total_colors (default 24)
    while sum(len(e["steps"]) for e in entries) > int(max_total_colors):
        longest = max(entries, key=lambda e: len(e["steps"]))
        if len(longest["steps"]) <= 2:
            break
        k_new = len(longest["steps"]) - 1
        idx = np.rint(np.linspace(0, len(longest["steps"]) - 1, k_new)).astype(int)
        longest["steps"] = [longest["steps"][i] for i in idx]
    return entries


def _deterministic_kmeans(X: np.ndarray, k: int, *, iters: int = 20, seed: int = 42) -> tuple[np.ndarray, np.ndarray]:
    """Deterministic K-Means++ in pure NumPy."""
    n = len(X)
    k = max(1, min(int(k), n))
    if k == 1:
        return np.zeros(n, dtype=np.int64), X.mean(axis=0, keepdims=True)

    rng = np.random.default_rng(seed)
    # Seed first centroid deterministically at median-closest point
    med = np.median(X, axis=0)
    first = int(np.argmin(np.sum((X - med) ** 2, axis=1)))
    centers = [X[first].copy()]
    d2 = np.sum((X - centers[0]) ** 2, axis=1)
    for _ in range(1, k):
        tot = float(d2.sum())
        if tot <= 1e-12:
            idx = int(rng.integers(0, n))
        else:
            # Deterministic farthest-point / deterministic quantile selection for reproducibility
            idx = int(np.argmax(d2))
        centers.append(X[idx].copy())
        d2 = np.minimum(d2, np.sum((X - centers[-1]) ** 2, axis=1))
    C = np.vstack(centers)

    labels = np.zeros(n, dtype=np.int64)
    for _ in range(iters):
        dist = np.sum((X[:, None, :] - C[None, :, :]) ** 2, axis=2)
        new_labels = np.argmin(dist, axis=1).astype(np.int64)
        if np.array_equal(new_labels, labels):
            break
        labels = new_labels
        for ci in range(k):
            sel = labels == ci
            if sel.any():
                C[ci] = X[sel].mean(axis=0)
    return labels, C


def _portable_local_occlusion_and_convexity(V: np.ndarray, F: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Pure-NumPy/SciPy local occlusion proxy (0..1) and signed convexity per face (zero Blender required!)."""
    nV = len(V)
    if nV < 4 or len(F) == 0:
        z = np.zeros(len(F), dtype=np.float64)
        return z, z
    VN = COP.vertex_normals(V, F)
    tree = cKDTree(V)
    k_nb = min(16, nV)
    dists, idxs = tree.query(V, k=k_nb)
    if k_nb == 1:
        z = np.zeros(len(F), dtype=np.float64)
        return z, z
    # Vector from vertex i to neighbors j != i
    diff = V[idxs[:, 1:]] - V[:, None, :]
    d_nb = np.maximum(dists[:, 1:], 1e-9)
    proj = np.sum(diff * VN[:, None, :], axis=2)  # >0 means neighbors lie ABOVE tangent plane -> concave / occluded!
    ao_v = np.mean(proj > (0.06 * d_nb), axis=1)
    # Signed convexity: negative of mean normalized projection (positive on ridges/protrusions)
    conv_v = -np.mean(proj / d_nb, axis=1)
    ao_f = ao_v[F].mean(axis=1)
    conv_f = conv_v[F].mean(axis=1)
    return ao_f, conv_f


def _nzp(a: np.ndarray, lo: float = 5.0, hi: float = 95.0) -> np.ndarray:
    if len(a) == 0:
        return a
    p0, p1 = np.percentile(a, [lo, hi])
    return np.clip((a - p0) / max(float(p1 - p0), 1e-9), 0.0, 1.0)


def drop_floating_crumbs(
    V: np.ndarray | Sequence[Sequence[float]],
    F: np.ndarray | Sequence[Sequence[int]],
    C_rgb: np.ndarray | Sequence[Sequence[float]] | Sequence[int] | None = None,
    min_component_faces: int = 60,
) -> tuple[np.ndarray, np.ndarray, np.ndarray | None, dict[str, Any]]:
    """Remove ONLY tiny disconnected floating dust crumbs (`< min_component_faces`) from a TRELLIS.2 sculpt (Forge v8.4.0-frozen).

    Preserves 100% of the intact main sculpted creature (body, head, limbs, wings, armour, claws)
    so Route B bosses keep their fierce proportions and `>= 0.78` six-view IoU instead of chopping
    off sculpted limbs! Always retains at least the largest connected component even if every
    component is smaller than `min_component_faces`.

    Returns `(V_clean, F_clean, C_clean_or_None, stats)`.
    """
    V_a = np.asarray(V, dtype=np.float64).reshape(-1, 3)
    F_a = np.asarray(F, dtype=np.int64).reshape(-1, 3)
    C_a = None if C_rgb is None else np.asarray(C_rgb).copy()
    nF0 = len(F_a)
    if len(V_a) == 0 or nF0 == 0:
        empty_c = None if C_a is None else C_a.copy()
        return V_a.copy(), F_a.copy(), empty_c, {
            "ok": True,
            "faces_before": 0,
            "faces_after": 0,
            "dropped_faces": 0,
            "dropped_components": 0,
            "kept_components": 0,
            "min_component_faces": int(min_component_faces),
            "largest_component_share": 0.0,
        }
    if C_a is not None and len(C_a) != nF0:
        raise ValueError(f"C_rgb length ({len(C_a)}) must match F length ({nF0}).")

    def _comp_labels(n_v: int, faces: np.ndarray) -> np.ndarray:
        if len(faces) == 0:
            return np.zeros((0,), dtype=np.int64)
        e_ = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]], axis=0)
        g = coo_matrix((np.ones(len(e_), dtype=np.float64), (e_[:, 0], e_[:, 1])), shape=(n_v, n_v))
        _, vlab = connected_components(g, directed=False)
        return vlab[faces[:, 0]]

    lab = _comp_labels(len(V_a), F_a)
    uniq, cnts = np.unique(lab, return_counts=True)
    largest_cid = int(uniq[int(np.argmax(cnts))])
    thr = max(1, int(min_component_faces))

    keep = np.ones(nF0, dtype=bool)
    dropped_components = 0
    for cid, cnt in zip(uniq, cnts):
        if int(cnt) < thr and int(cid) != largest_cid:
            keep[lab == int(cid)] = False
            dropped_components += 1

    F_out = F_a[keep]
    C_out = None if C_a is None else C_a[keep]
    if len(F_out) > 0:
        used = np.unique(F_out)
        rm = -np.ones(len(V_a), dtype=np.int64)
        rm[used] = np.arange(len(used), dtype=np.int64)
        V_out = V_a[used]
        F_out = rm[F_out]
        lab_out = _comp_labels(len(V_out), F_out)
        _, out_cnts = np.unique(lab_out, return_counts=True)
        kept_components = int(len(out_cnts))
        largest_share = float(out_cnts.max()) / max(len(F_out), 1)
    else:
        V_out = np.zeros((0, 3), dtype=np.float64)
        F_out = np.zeros((0, 3), dtype=np.int64)
        kept_components = 0
        largest_share = 0.0

    return V_out, F_out, C_out, {
        "ok": True,
        "faces_before": int(nF0),
        "faces_after": int(len(F_out)),
        "dropped_faces": int(nF0 - len(F_out)),
        "dropped_components": int(dropped_components),
        "kept_components": kept_components,
        "min_component_faces": int(min_component_faces),
        "largest_component_share": round(largest_share, 4),
    }


def strip_trellis_limbs_and_crumbs(
    V: np.ndarray | Sequence[Sequence[float]],
    F: np.ndarray | Sequence[Sequence[int]],
    C_rgb: np.ndarray | Sequence[Sequence[float]],
    keep_box: Sequence[Sequence[float]] | dict[str, Any] | None = None,
    min_component_faces: int = 60,
    *,
    trim_faces_outside_box: bool = True,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any]]:
    """Strip raw decimated AI limbs, claws, and floating crumbs from a TRELLIS.2 mesh (modeled on `boss-01/scripts/assemble3.py:45-51`).

    Isolates the sculpted organic head/torso core so crisp hand-authored plated limbs (`build_plated_articulated_limb`)
    and multi-part hard-surface CAD weapons/armour can be attached cleanly!
      1. Drops any disconnected mesh component with fewer than `min_component_faces` faces (crumbs/floaters).
      2. If `keep_box` is provided (`((xmin, ymin, zmin), (xmax, ymax, zmax))`, or `{"min": ..., "max": ...}`,
         or `{"x": (lo, hi), "y": (lo, hi), "z": (lo, hi)}`):
         - Drops any connected component whose majority (`> 50%`) of face centroids lie outside `keep_box`.
         - When `trim_faces_outside_box=True` (default), also trims protruding limb faces whose centroids fall
           outside `keep_box`, then drops any tiny residual fragments (`< min_component_faces`), always retaining
           at least the largest surviving component if trimming would otherwise drop everything.
      3. Compacts vertices and returns `(V_clean, F_clean, C_clean, stats)`.
    """
    V_a = np.asarray(V, dtype=np.float64).reshape(-1, 3)
    F_a = np.asarray(F, dtype=np.int64).reshape(-1, 3)
    C_a = np.asarray(C_rgb).copy()
    nF0 = len(F_a)
    if len(V_a) == 0 or nF0 == 0:
        return V_a.copy(), F_a.copy(), C_a.copy(), {
            "ok": True,
            "faces_before": 0,
            "faces_after": 0,
            "dropped_components": 0,
            "dropped_faces": 0,
            "kept_components": 0,
        }
    if len(C_a) != nF0:
        raise ValueError(f"C_rgb length ({len(C_a)}) must match F length ({nF0}).")

    def _parse_keep_box(kb: Any) -> tuple[np.ndarray, np.ndarray] | None:
        if kb is None:
            return None
        if isinstance(kb, dict):
            if "min" in kb and "max" in kb:
                lo = np.asarray(kb["min"], dtype=np.float64).reshape(3)
                hi = np.asarray(kb["max"], dtype=np.float64).reshape(3)
                return np.minimum(lo, hi), np.maximum(lo, hi)
            lo = np.array([
                float(kb["x"][0]) if "x" in kb else -float("inf"),
                float(kb["y"][0]) if "y" in kb else -float("inf"),
                float(kb["z"][0]) if "z" in kb else -float("inf"),
            ], dtype=np.float64)
            hi = np.array([
                float(kb["x"][1]) if "x" in kb else float("inf"),
                float(kb["y"][1]) if "y" in kb else float("inf"),
                float(kb["z"][1]) if "z" in kb else float("inf"),
            ], dtype=np.float64)
            return np.minimum(lo, hi), np.maximum(lo, hi)
        arr = np.asarray(kb, dtype=np.float64).reshape(2, 3)
        return np.minimum(arr[0], arr[1]), np.maximum(arr[0], arr[1])

    def _comp_labels(n_v: int, faces: np.ndarray) -> np.ndarray:
        if len(faces) == 0:
            return np.zeros((0,), dtype=np.int64)
        e_ = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]], axis=0)
        g = coo_matrix((np.ones(len(e_), dtype=np.float64), (e_[:, 0], e_[:, 1])), shape=(n_v, n_v))
        _, vlab = connected_components(g, directed=False)
        return vlab[faces[:, 0]]

    box = _parse_keep_box(keep_box)
    cen = V_a[F_a].mean(axis=1)
    if box is not None:
        bmin, bmax = box
        inside_box = (
            (cen[:, 0] >= bmin[0]) & (cen[:, 0] <= bmax[0])
            & (cen[:, 1] >= bmin[1]) & (cen[:, 1] <= bmax[1])
            & (cen[:, 2] >= bmin[2]) & (cen[:, 2] <= bmax[2])
        )
    else:
        inside_box = np.ones(nF0, dtype=bool)

    lab = _comp_labels(len(V_a), F_a)
    keep = np.ones(nF0, dtype=bool)
    dropped_components = 0
    for cid in np.unique(lab):
        mk = lab == cid
        cnt = int(mk.sum())
        outside_frac = float((~inside_box[mk]).mean()) if box is not None else 0.0
        if cnt < int(min_component_faces) or (box is not None and outside_frac > 0.5):
            keep[mk] = False
            dropped_components += 1

    if box is not None and trim_faces_outside_box:
        keep &= inside_box

    # Post-trim crumb cleanup (never empties the mesh if any face survived above)
    if keep.any() and int(min_component_faces) > 1:
        F_sub = F_a[keep]
        sub_idx = np.flatnonzero(keep)
        lab2 = _comp_labels(len(V_a), F_sub)
        uniq2, cnt2 = np.unique(lab2, return_counts=True)
        largest_cid = int(uniq2[int(np.argmax(cnt2))])
        for cid, cnt in zip(uniq2, cnt2):
            if int(cnt) < int(min_component_faces) and int(cid) != largest_cid:
                keep[sub_idx[lab2 == cid]] = False
                dropped_components += 1

    F_out = F_a[keep]
    C_out = C_a[keep]
    if len(F_out) > 0:
        used = np.unique(F_out)
        rm = -np.ones(len(V_a), dtype=np.int64)
        rm[used] = np.arange(len(used), dtype=np.int64)
        V_out = V_a[used]
        F_out = rm[F_out]
        kept_components = int(len(np.unique(_comp_labels(len(V_out), F_out))))
    else:
        V_out = np.zeros((0, 3), dtype=np.float64)
        F_out = np.zeros((0, 3), dtype=np.int64)
        kept_components = 0

    return V_out, F_out, C_out, {
        "ok": True,
        "faces_before": int(nF0),
        "faces_after": int(len(F_out)),
        "dropped_faces": int(nF0 - len(F_out)),
        "dropped_components": int(dropped_components),
        "kept_components": kept_components,
        "min_component_faces": int(min_component_faces),
    }


def _smooth_material_teeth(
    F: np.ndarray | Sequence[Sequence[int]],
    mat: np.ndarray | Sequence[int],
    max_passes: int = 3,
) -> np.ndarray:
    """Flip isolated single-triangle sawtooth protrusions along material seams (Forge v8.1.0-frozen).

    For up to `max_passes`, any triangle whose 2 or more edge-adjacent neighbors share a SINGLE
    opposing material label `m_opp != mat[i]` is reassigned to `m_opp`, eliminating jagged sawtooth
    tri-colour patch bleeding across reduced organic heads, jaws, and shells!
    """
    F_a = np.asarray(F, dtype=np.int64).reshape(-1, 3)
    mat_o = np.asarray(mat, dtype=np.int64).ravel().copy()
    nF = len(F_a)
    if nF < 4 or len(mat_o) != nF or int(max_passes) <= 0:
        return mat_o

    fa, fb, _, _ = OPS.face_adjacency(F_a)
    if len(fa) == 0:
        return mat_o

    nbrs: list[list[int]] = [[] for _ in range(nF)]
    for a_i, b_i in zip(fa.tolist(), fb.tolist()):
        nbrs[a_i].append(b_i)
        nbrs[b_i].append(a_i)

    for _ in range(int(max_passes)):
        flips = 0
        # Resolve 3-of-3 completely surrounded faces before 2-of-3 seam teeth with in-place re-check
        # so adjacent seam triangles never ping-pong/swap labels in a simultaneous Jacobi step!
        for min_support in (3, 2):
            for fi, nlist in enumerate(nbrs):
                if len(nlist) < min_support:
                    continue
                m0 = int(mat_o[fi])
                counts: dict[int, int] = {}
                for nb in nlist:
                    mn = int(mat_o[nb])
                    if mn != m0:
                        counts[mn] = counts.get(mn, 0) + 1
                if not counts:
                    continue
                best_m, best_c = max(counts.items(), key=lambda kv: kv[1])
                if best_c >= min_support:
                    mat_o[fi] = best_m
                    flips += 1
        if flips == 0:
            break
    return mat_o


def _cleanup_small_material_islands(
    V: np.ndarray | Sequence[Sequence[float]],
    F: np.ndarray | Sequence[Sequence[int]],
    mat: np.ndarray | Sequence[int],
    min_faces: int = 14,
    min_area_share: float = 0.005,
    max_passes: int = 4,
) -> np.ndarray:
    """Merge tiny camouflage material-label islands into their longest-boundary neighbor (Forge v8.5.0-frozen).

    Computes edge-adjacent connected components of faces sharing the same material label `mat`.
    Always preserves the single largest component of each active material (never erases an entire
    material family). Any other component with `len(faces) < min_faces` OR
    `area_share < min_area_share` is reassigned to the adjacent neighbor material sharing the
    longest total boundary edge.
    """
    V_a = np.asarray(V, dtype=np.float64).reshape(-1, 3)
    F_a = np.asarray(F, dtype=np.int64).reshape(-1, 3)
    mat_o = np.asarray(mat, dtype=np.int64).ravel().copy()
    nF = len(F_a)
    if nF < 4 or len(V_a) == 0 or len(mat_o) != nF or int(max_passes) <= 0:
        return mat_o
    if len(np.unique(mat_o)) <= 1:
        return mat_o

    fa, fb, ea, eb = OPS.face_adjacency(F_a)
    if len(fa) == 0:
        return mat_o
    elen = np.linalg.norm(V_a[eb] - V_a[ea], axis=1)
    _, _, area_f = OPS.face_geom(V_a, F_a)
    tot_area = max(float(area_f.sum()), 1e-12)
    eff_min_faces = max(1, int(min_faces))
    eff_min_share = max(0.0, float(min_area_share))

    for _ in range(int(max_passes)):
        same = mat_o[fa] == mat_o[fb]
        if same.any():
            g = coo_matrix((np.ones(int(same.sum()), dtype=np.float64), (fa[same], fb[same])), shape=(nF, nF))
        else:
            g = coo_matrix((nF, nF), dtype=np.float64)
        nc, comp = connected_components(g, directed=False)
        if nc <= 1:
            break

        c_faces = np.bincount(comp, minlength=nc)
        c_area = np.bincount(comp, weights=area_f, minlength=nc)

        comp_faces_list: list[list[int]] = [[] for _ in range(nc)]
        for fi, cid in enumerate(comp.tolist()):
            comp_faces_list[cid].append(fi)

        mat_to_cids: dict[int, list[int]] = {}
        for cid in range(nc):
            fs = comp_faces_list[cid]
            if not fs:
                continue
            m0 = int(mat_o[fs[0]])
            mat_to_cids.setdefault(m0, []).append(cid)

        # Always preserve the single largest component of each active material
        protected_cids: set[int] = set()
        for m0, cids in mat_to_cids.items():
            best_cid = max(cids, key=lambda c: (float(c_area[c]), int(c_faces[c]), -c))
            protected_cids.add(best_cid)

        diff_mask = ~same
        if not diff_mask.any():
            break
        bfa = fa[diff_mask]
        bfb = fb[diff_mask]
        belen = elen[diff_mask]
        comp_b_edges: dict[int, list[tuple[int, float]]] = {}
        for a_i, b_i, el_i in zip(bfa.tolist(), bfb.tolist(), belen.tolist()):
            ca = int(comp[a_i])
            cb = int(comp[b_i])
            if ca == cb:
                continue
            comp_b_edges.setdefault(ca, []).append((b_i, el_i))
            comp_b_edges.setdefault(cb, []).append((a_i, el_i))

        small_cids = [
            cid
            for cid in range(nc)
            if cid not in protected_cids
            and (int(c_faces[cid]) < eff_min_faces or (float(c_area[cid]) / tot_area) < eff_min_share)
        ]
        if not small_cids:
            break
        small_cids.sort(key=lambda c: (int(c_faces[c]), float(c_area[c])))

        changed = False
        for cid in small_cids:
            fs = comp_faces_list[cid]
            if not fs:
                continue
            m0 = int(mat_o[fs[0]])
            b_list = comp_b_edges.get(cid)
            if not b_list:
                continue
            edge_by_mat: dict[int, float] = {}
            for nb_f, el_i in b_list:
                mn = int(mat_o[nb_f])
                if mn != m0:
                    edge_by_mat[mn] = edge_by_mat.get(mn, 0.0) + el_i
            if not edge_by_mat:
                continue
            best_m = max(edge_by_mat.items(), key=lambda kv: kv[1])[0]
            if best_m != m0:
                mat_o[fs] = best_m
                changed = True
        if not changed:
            break

    return mat_o


def _cleanup_tone_islands(F: np.ndarray, mat: np.ndarray, tone: np.ndarray, max_faces: int = 6) -> np.ndarray:
    """Eliminate noisy single-face or tiny tonal speckles inside each material region."""
    tone = tone.copy()
    fa, fb, _, _ = OPS.face_adjacency(F)
    if len(fa) == 0:
        return tone
    nF = len(F)
    for _ in range(3):
        same = (mat[fa] == mat[fb]) & (tone[fa] == tone[fb])
        g = coo_matrix((np.ones(int(same.sum())), (fa[same], fb[same])), shape=(nF, nF))
        nc, comp = connected_components(g, directed=False)
        sz = np.bincount(comp, minlength=nc)
        small = sz[comp] <= max_faces
        if not small.any():
            break
        changed = False
        for cid in np.unique(comp[small]):
            fs = np.flatnonzero(comp == cid)
            m0 = mat[fs[0]]
            inc = (mat[fa] == m0) & (mat[fb] == m0) & ((comp[fa] == cid) ^ (comp[fb] == cid))
            if not inc.any():
                continue
            nb = np.where(comp[fa[inc]] == cid, fb[inc], fa[inc])
            best_t = int(np.bincount(tone[nb], weights=sz[comp[nb]]).argmax())
            if best_t != int(tone[fs[0]]):
                tone[fs] = best_t
                changed = True
        if not changed:
            break
    return tone


def _merge_shadow_clusters(
    Lab: np.ndarray,
    init_lab: np.ndarray,
    centers: np.ndarray,
    min_chroma_sep: float = 16.0,
    min_cluster_share: float = 0.04,
) -> tuple[np.ndarray, np.ndarray]:
    """Merge tiny shadow-artifact clusters and redundant low-chroma lighting splits before MRF (Forge v8.6.0-frozen).

    Prevents running `n_materials=4` on a 2-to-3-material concept from splitting lighting shadows
    into stray dark-blue or muddy-brown checkerboard clusters on crests, shins, or backs:
      1. Merges any pair of low-chroma clusters (`chroma < 18.0` for both) differing mainly in
         lighting brightness (`hypot(da, db) < min_chroma_sep`), while preserving genuine
         dark-body vs bright-pale-bone/ivory contrast (`min_L < 42` vs `max_L >= 62`).
      2. Merges any tiny `< min_cluster_share` shadow-artifact cluster (unless it is a vivid
         bright accent with `chroma >= 36.0` and `L* >= 55.0`) into its nearest surviving
         material cluster in Lab space.
    Returns compacted `(labels, centers)` with contiguous IDs `0..k_new-1`.
    """
    Lab_a = np.asarray(Lab, dtype=np.float64).reshape(-1, 3)
    labels = np.asarray(init_lab, dtype=np.int64).ravel().copy()
    C_in = np.asarray(centers, dtype=np.float64).reshape(-1, 3)
    nF = len(Lab_a)
    if nF == 0 or len(labels) != nF or len(C_in) <= 1:
        return labels, C_in.copy()

    active_ids = sorted(int(c) for c in np.unique(labels) if 0 <= int(c) < len(C_in))
    if len(active_ids) <= 1:
        if len(active_ids) == 1:
            return np.zeros(nF, dtype=np.int64), C_in[active_ids].copy()
        return labels, C_in.copy()

    remap0 = {old: new for new, old in enumerate(active_ids)}
    labels = np.array([remap0[int(x)] for x in labels], dtype=np.int64)
    cur_centers = np.vstack([Lab_a[labels == i].mean(axis=0) for i in range(len(active_ids))])

    def _compact(lab_cur: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        u = np.unique(lab_cur)
        rm = {int(old): idx for idx, old in enumerate(u.tolist())}
        new_lab = np.array([rm[int(x)] for x in lab_cur], dtype=np.int64)
        new_c = np.vstack([Lab_a[new_lab == i].mean(axis=0) for i in range(len(u))])
        return new_lab, new_c

    # Pass 1: Iteratively merge closest pair of redundant low-chroma lighting-split clusters
    while len(cur_centers) > 1:
        k = len(cur_centers)
        counts = np.bincount(labels, minlength=k)
        chromas = np.hypot(cur_centers[:, 1], cur_centers[:, 2])
        best_pair: tuple[float, int, int] | None = None
        for i in range(k):
            if chromas[i] >= 18.0:
                continue
            for j in range(i + 1, k):
                if chromas[j] >= 18.0:
                    continue
                # Preserve genuine dark obsidian/iron body vs bright pale bone/ivory highlight
                lo_L = min(float(cur_centers[i, 0]), float(cur_centers[j, 0]))
                hi_L = max(float(cur_centers[i, 0]), float(cur_centers[j, 0]))
                if lo_L < 42.0 and hi_L >= 62.0:
                    continue
                c_sep = float(math.hypot(cur_centers[i, 1] - cur_centers[j, 1], cur_centers[i, 2] - cur_centers[j, 2]))
                if c_sep < float(min_chroma_sep):
                    if best_pair is None or c_sep < best_pair[0]:
                        best_pair = (c_sep, i, j)
        if best_pair is None:
            break
        _, i_m, j_m = best_pair
        keep_id, drop_id = (i_m, j_m) if counts[i_m] >= counts[j_m] else (j_m, i_m)
        labels[labels == drop_id] = keep_id
        labels, cur_centers = _compact(labels)

    # Pass 2: Merge any tiny `< min_cluster_share` shadow-artifact cluster into its nearest surviving cluster
    while len(cur_centers) > 1:
        k = len(cur_centers)
        counts = np.bincount(labels, minlength=k)
        shares = counts.astype(np.float64) / max(float(nF), 1.0)
        chromas = np.hypot(cur_centers[:, 1], cur_centers[:, 2])
        tiny_cands = [
            i
            for i in range(k)
            if shares[i] < float(min_cluster_share)
            and not (chromas[i] >= 36.0 and float(cur_centers[i, 0]) >= 55.0)
        ]
        if not tiny_cands:
            break
        drop_id = min(tiny_cands, key=lambda idx: (int(counts[idx]), idx))
        real_others = [j for j in range(k) if j != drop_id and shares[j] >= float(min_cluster_share)]
        targets = real_others if real_others else [j for j in range(k) if j != drop_id]
        dists = [float(np.linalg.norm(cur_centers[drop_id] - cur_centers[j])) for j in targets]
        keep_id = targets[int(np.argmin(dists))]
        labels[labels == drop_id] = keep_id
        labels, cur_centers = _compact(labels)

    return labels, cur_centers


def _default_focal_importance(V: np.ndarray) -> np.ndarray:
    """Automatic Fable-style focal/head + silhouette-extremity importance weights (Forge v8.6.0-frozen).

    Protects:
      - `+4.0` upper-front head/face zone (`nz > 0.62, ny < 0.48, |nx| < 0.55`),
      - `+2.5` silhouette extremities so QEM NEVER collapses sharp wingtips, toes/talons, horns,
        crests, weapon tips, or tail tips:
          1. outer lateral wingtips / reach tips (`|nx| > 0.72`),
          2. lower grounded feet / talons (`nz < 0.16`),
          3. top crown / horn / crest tips (`nz > 0.84`),
          4. forward / rear extremity tips (`ny < 0.14` or `ny > 0.88`),
      - `-0.5` interior flat back zone (`ny > 0.58, nz < 0.80`, masked off extremities).

    Assumes boss/asset authoring coordinates where Z is up and -Y is front (+Y is back).
    """
    V_a = np.asarray(V, dtype=np.float64).reshape(-1, 3)
    nV = len(V_a)
    if nV == 0:
        return np.ones((0,), dtype=np.float64)
    vmin = V_a.min(axis=0)
    vmax = V_a.max(axis=0)
    span = np.maximum(vmax - vmin, 1e-6)
    nx = (V_a[:, 0] - 0.5 * (vmin[0] + vmax[0])) / (0.5 * span[0])   # -1..1
    ny = (V_a[:, 1] - vmin[1]) / span[1]                            # 0=front(-Y), 1=back(+Y)
    nz = (V_a[:, 2] - vmin[2]) / span[2]                            # 0=sole, 1=crown

    def _sig(t: np.ndarray, k: float = 0.08) -> np.ndarray:
        return 1.0 / (1.0 + np.exp(-np.clip(t / k, -30.0, 30.0)))

    # Upper-front head/face zone (nz > 0.62, ny < 0.48, |nx| < 0.55)
    head_front = _sig(nz - 0.62) * _sig(0.48 - ny) * _sig(0.55 - np.abs(nx))
    # Silhouette-extremity zones (+2.5): wingtips, feet/talons, crown/horn tips, front/rear tips
    wing_tips = _sig(np.abs(nx) - 0.72, k=0.05)
    feet_talons = _sig(0.16 - nz, k=0.05)
    crown_horns = _sig(nz - 0.84, k=0.05)
    front_rear_tips = np.maximum(_sig(0.14 - ny, k=0.05), _sig(ny - 0.88, k=0.05))
    extremity = np.maximum.reduce([wing_tips, feet_talons, crown_horns, front_rear_tips])
    # Interior flat back zone (ny > 0.58, nz < 0.80, excluding protected extremities)
    flat_back = _sig(ny - 0.58) * _sig(0.80 - nz) * (1.0 - extremity)
    w = 1.0 + 4.0 * head_front + 2.5 * extremity - 0.5 * flat_back
    return np.maximum(0.25, w)


def taubin_fair_outside_focal(
    V: np.ndarray | Sequence[Sequence[float]],
    F: np.ndarray | Sequence[Sequence[int]],
    focal_mask: np.ndarray | Sequence[bool] | None = None,
    iters: int = 70,
    lam: float = 0.45,
    mu: float = -0.47,
) -> np.ndarray:
    """Fast vectorized sparse Taubin fairing preserving vertices inside `focal_mask` (`METHOD-BOSSES.md` Sec 5.2).

    Runs `iters` alternating shrink (`lam > 0`) and inflate (`mu < 0`) uniform umbrella-Laplacian passes
    strictly on non-focal vertices (`~focal_mask`), smoothing noisy high-frequency facets so QEM produces
    clean, large, decisive OSRS planes while keeping focal features (face, eyes, crown) crisp!
    """
    from scipy.sparse import coo_matrix

    V_arr = np.asarray(V, dtype=np.float64).reshape(-1, 3).copy()
    F_arr = np.asarray(F, dtype=np.int64).reshape(-1, 3)
    nV = len(V_arr)
    if nV < 4 or len(F_arr) == 0 or int(iters) <= 0:
        return V_arr

    # Resolve vertex-level focal freeze mask
    freeze = np.zeros(nV, dtype=bool)
    if focal_mask is not None:
        fm = np.asarray(focal_mask, dtype=bool).ravel()
        if len(fm) == nV:
            freeze = fm.copy()
        elif len(fm) == len(F_arr):
            if fm.any():
                freeze[np.unique(F_arr[fm])] = True

    # Build symmetric sparse adjacency matrix once (O(|F|))
    e0 = np.concatenate([F_arr[:, 0], F_arr[:, 1], F_arr[:, 2], F_arr[:, 1], F_arr[:, 2], F_arr[:, 0]])
    e1 = np.concatenate([F_arr[:, 1], F_arr[:, 2], F_arr[:, 0], F_arr[:, 0], F_arr[:, 1], F_arr[:, 2]])
    A = coo_matrix((np.ones(len(e0), dtype=np.float64), (e0, e1)), shape=(nV, nV)).tocsr()
    A.data[:] = 1.0
    A.setdiag(0.0)
    A.eliminate_zeros()
    deg = np.asarray(A.sum(axis=1)).ravel()
    valid = (deg > 0) & (~freeze)
    if not valid.any():
        return V_arr

    inv_deg = np.zeros(nV, dtype=np.float64)
    inv_deg[valid] = 1.0 / deg[valid]
    lam_f = float(lam)
    mu_f = float(mu)
    for _ in range(int(iters)):
        avg = (A @ V_arr) * inv_deg[:, None]
        V_arr[valid] = V_arr[valid] + lam_f * (avg[valid] - V_arr[valid])
        avg2 = (A @ V_arr) * inv_deg[:, None]
        V_arr[valid] = V_arr[valid] + mu_f * (avg2[valid] - V_arr[valid])
    return V_arr


def tidy_snap_safe(
    V: np.ndarray | Sequence[Sequence[float]],
    F: np.ndarray | Sequence[Sequence[int]],
    labels: np.ndarray | Sequence[Any] | None = None,
    min_edge: float = 3.0,
    *,
    min_h: float = 1.2,
    tidy_rounds: int = 6,
    snap_rounds: int = 40,
) -> tuple[np.ndarray, np.ndarray, Any, dict[str, int]]:
    """Whole-unit integer grid cleanup & safe snap (exact portable port of `boss-02/scripts/tidy.py`).

    1. Link-safe edge collapse for edges `< min_edge` and needle faces with altitude `< min_h`.
    2. Pinch-edge collapse (edges with `> 2` incident faces).
    3. Integer grid snap (`np.rint`) with iterative 1-unit nudges preventing zero-area collinear
       faces and doubled vertices.
    4. Drop back-to-back flaps (duplicate face vertex sets) and compact unused vertices cleanly.

    Accepts `labels=None`, a single 1D per-face array, or a list/tuple of 1D per-face arrays,
    returning `(Vr, F_clean, labels_clean, log)`.
    """
    V_a = np.asarray(V, dtype=np.float64).reshape(-1, 3).copy()
    F_a = np.asarray(F, dtype=np.int64).reshape(-1, 3).copy()
    single_label_mode = False
    if labels is None:
        L_list: list[np.ndarray] = []
    elif isinstance(labels, np.ndarray) and labels.ndim == 1:
        single_label_mode = True
        L_list = [labels.copy()]
    elif isinstance(labels, (list, tuple)) and len(labels) > 0 and isinstance(labels[0], (np.ndarray, list, tuple)):
        L_list = [np.asarray(x).copy() for x in labels]
    else:
        single_label_mode = True
        L_list = [np.asarray(labels).copy()]

    if len(V_a) == 0 or len(F_a) == 0:
        out_l = None if labels is None else (L_list[0] if single_label_mode else L_list)
        return V_a, F_a, out_l, {"collapses": 0, "pinches": 0, "nudged_faces": 0, "nudged_dups": 0, "flaps": 0}

    # Step 1: Link-safe short-edge / needle collapse (`tidy()`)
    F_py = [list(map(int, f)) for f in F_a]
    alive = [True] * len(F_py)
    nb: dict[int, set[int]] = {}

    def _rebuild() -> None:
        nb.clear()
        for i, f in enumerate(F_py):
            if not alive[i]:
                continue
            for v in f:
                nb.setdefault(v, set()).add(i)

    def _vnb(v: int) -> set[int]:
        s: set[int] = set()
        for i in nb.get(v, ()):
            s.update(F_py[i])
        s.discard(v)
        return s

    def _collapse(a: int, b: int) -> bool:
        fa, fb = nb.get(a, set()), nb.get(b, set())
        shared = fa & fb
        if len(shared) != 2:
            return False
        if len(_vnb(a) & _vnb(b)) != 2:
            return False
        have = {frozenset(F_py[i]) for i in fa - shared}
        for i in fb - shared:
            k = frozenset(a if v == b else v for v in F_py[i])
            if len(k) < 3 or k in have:
                return False
            have.add(k)
        ecount: dict[int, int] = {}
        for k in have:
            if a in k:
                for v in k - {a}:
                    ecount[v] = ecount.get(v, 0) + 1
        if any(c != 2 for c in ecount.values()):
            return False
        V_a[a] = 0.5 * (V_a[a] + V_a[b])
        for i in shared:
            alive[i] = False
        for i in fb - shared:
            F_py[i] = [a if v == b else v for v in F_py[i]]
            nb[a].add(i)
        nb[a] -= shared
        for i in shared:
            for v in F_py[i]:
                if v in nb:
                    nb[v].discard(i)
        nb.pop(b, None)
        return True

    n_tot = 0
    if float(min_edge) > 0.0 or float(min_h) > 0.0:
        for _ in range(int(tidy_rounds)):
            _rebuild()
            n_col = 0
            cand: list[tuple[float, int, int]] = []
            for i, f in enumerate(F_py):
                if not alive[i]:
                    continue
                p0, p1, p2 = V_a[f[0]], V_a[f[1]], V_a[f[2]]
                e = [float(np.linalg.norm(p0 - p1)), float(np.linalg.norm(p1 - p2)), float(np.linalg.norm(p2 - p0))]
                k_min = int(np.argmin(e))
                area2 = float(np.linalg.norm(np.cross(p1 - p0, p2 - p0)))
                h_alt = area2 / max(max(e), 1e-9)
                if e[k_min] < float(min_edge) or h_alt < float(min_h):
                    cand.append((e[k_min], f[k_min], f[(k_min + 1) % 3]))
            cand.sort()
            for _, a, b in cand:
                if a in nb and b in nb and a != b and _collapse(a, b):
                    n_col += 1
            n_tot += n_col
            if n_col == 0:
                break

    keep_i = [i for i in range(len(F_py)) if alive[i]]
    F_cur = np.array([F_py[i] for i in keep_i], dtype=np.int64).reshape(-1, 3)
    L_list = [arr[keep_i] for arr in L_list]
    if len(F_cur) > 0:
        used = np.unique(F_cur)
        rm = -np.ones(len(V_a), dtype=np.int64)
        rm[used] = np.arange(len(used), dtype=np.int64)
        V_a = V_a[used]
        F_cur = rm[F_cur]

    # Step 2: Collapse pinched edges (>2 incident faces)
    npin = 0
    for _ in range(8):
        if len(F_cur) == 0:
            break
        e_all = np.sort(np.concatenate([F_cur[:, [0, 1]], F_cur[:, [1, 2]], F_cur[:, [2, 0]]]), axis=1)
        ue, cnt = np.unique(e_all, axis=0, return_counts=True)
        bad_e = ue[cnt > 2]
        if len(bad_e) == 0:
            break
        for a, b in bad_e:
            F_cur = np.where(F_cur == b, a, F_cur)
            npin += 1
        keep_f = (F_cur[:, 0] != F_cur[:, 1]) & (F_cur[:, 1] != F_cur[:, 2]) & (F_cur[:, 0] != F_cur[:, 2])
        F_cur = F_cur[keep_f]
        L_list = [arr[keep_f] for arr in L_list]
        if len(F_cur) > 0:
            key = np.sort(F_cur, axis=1)
            _, inv, c2 = np.unique(key, axis=0, return_inverse=True, return_counts=True)
            keep_u = c2[inv.reshape(-1)] == 1
            F_cur = F_cur[keep_u]
            L_list = [arr[keep_u] for arr in L_list]

    # Step 3: Integer snap + 1-unit nudges to avoid collinear faces and duplicate vertices
    V0 = V_a.copy()
    Vr = np.rint(V_a)
    log = {"collapses": int(n_tot), "pinches": int(npin), "nudged_faces": 0, "nudged_dups": 0, "flaps": 0}
    for _ in range(int(snap_rounds)):
        if len(F_cur) == 0:
            break
        changed = False
        tri = Vr[F_cur]
        nr = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        bad = np.flatnonzero(np.linalg.norm(nr, axis=1) < 1e-9)
        for i in bad:
            f = F_cur[i]
            p = Vr[f]
            e = [float(np.linalg.norm(p[1] - p[2])), float(np.linalg.norm(p[2] - p[0])), float(np.linalg.norm(p[0] - p[1]))]
            k = int(np.argmax(e))
            q = V0[f]
            n = np.cross(q[1] - q[0], q[2] - q[0])
            if float(np.linalg.norm(n)) < 1e-9:
                n = np.array([0.0, 0.0, 1.0])
            ax = int(np.argmax(np.abs(n)))
            Vr[f[k], ax] += 1.0 if n[ax] >= 0.0 else -1.0
            changed = True
            log["nudged_faces"] += 1
        _, inv, cnt = np.unique(Vr, axis=0, return_inverse=True, return_counts=True)
        inv = inv.reshape(-1)
        for g in np.flatnonzero(cnt > 1):
            ids = np.flatnonzero(inv == g)
            for j in ids[1:]:
                dlt = V0[j] - V0[ids[0]]
                ax = int(np.argmax(np.abs(dlt)))
                Vr[j, ax] += 1.0 if dlt[ax] >= 0.0 else -1.0
                changed = True
                log["nudged_dups"] += 1
        if not changed:
            break

    # Step 4: Drop back-to-back flaps & any remaining zero-area faces, then compact vertices cleanly
    if len(F_cur) > 0:
        key = np.sort(F_cur, axis=1)
        _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
        keep_fl = cnt[inv.reshape(-1)] == 1
        log["flaps"] = int((~keep_fl).sum())
        F_cur = F_cur[keep_fl]
        L_list = [arr[keep_fl] for arr in L_list]

    if len(F_cur) > 0:
        tri_f = Vr[F_cur]
        ar_f = np.linalg.norm(np.cross(tri_f[:, 1] - tri_f[:, 0], tri_f[:, 2] - tri_f[:, 0]), axis=1)
        valid_f = (F_cur[:, 0] != F_cur[:, 1]) & (F_cur[:, 1] != F_cur[:, 2]) & (F_cur[:, 0] != F_cur[:, 2]) & (ar_f > 1e-9)
        F_cur = F_cur[valid_f]
        L_list = [arr[valid_f] for arr in L_list]

    if len(F_cur) > 0:
        used_f = np.unique(F_cur)
        rm_f = -np.ones(len(Vr), dtype=np.int64)
        rm_f[used_f] = np.arange(len(used_f), dtype=np.int64)
        Vr = Vr[used_f]
        F_cur = rm_f[F_cur]

    out_labels = None if labels is None else (L_list[0] if single_label_mode else L_list)
    return Vr, F_cur, out_labels, log


def reduce_and_paint_osrs_crisp(
    V: np.ndarray | Sequence[Sequence[float]],
    F: np.ndarray | Sequence[Sequence[int]],
    C_rgb: np.ndarray | Sequence[Sequence[float]],
    target_tris: int = 3000,
    n_materials: int = 4,
    tone_steps: int = 4,
    importance_mask: np.ndarray | Sequence[float] | None = None,
    *,
    material_ramps: dict[str, Sequence[Sequence[int]]] | None = None,
    max_unique_colors: int = 28,
    max_pale_share: float = 0.175,
    snap_integer_lattice: bool = True,
    rear_lift: int = 1,
    use_blender_ao: bool = True,
    auto_focal_importance: bool = True,
    seam_mode: str = "material",
    taubin_iters: int = 18,
    focal_mask: np.ndarray | Sequence[bool] | None = None,
    drop_crumbs: bool = True,
    mrf_lam: float | None = None,
    min_material_island_share: float = 0.007,
    min_reduced_material_faces: int = 22,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Fable intact full-sculpt Kairos Route B organic-to-OSRS reduction & painting (v8.6.0-frozen).

    Key Forge v8.6.0-frozen dark-obsidian, extremity-protected, zero-shadow-cluster intact-sculpt pipeline (`seam_mode='material'`, default):
      0. On dense meshes (`nF >= 400`), optionally cleans tiny `< 32`-face floating dust crumbs
         (`drop_crumbs=True`) while keeping 100% of the intact sculpted creature (body, head,
         limbs, wings, armour, claws) so the resulting boss stays `>= 95%` single welded skin!
      1. Automatic focal + silhouette-extremity importance (`_default_focal_importance`: `+4.0` head/face
         AND `+2.5` wingtips, talons/feet, crown/horn tips, front/rear tips) + gentle crisp-ridge-preserving
         `taubin_fair_outside_focal(..., iters=18)` by default so QEM NEVER collapses sharp wingtips, toes,
         claws, horns, or tail tips!
      2. Shadow-cluster merging (`_merge_shadow_clusters` before MRF when `material_ramps is None` or on
         dense meshes `nF >= 1000`) + dense MRF (`mrf_lam=3.5, iters=28` on `nF >= 4000`) & proportional
         `0.7%` surface-area island cleanup (`min_material_island_share=0.007`) so lighting shadows NEVER
         split into stray dark-blue or muddy-brown checkerboard clusters!
      3. Grounded true dark-obsidian auto-ramps (`L = [8, 13, 18, 24]`) and deep crimson/rust auto-ramps
         (`L = [12, 20, 28, 38]`) preventing chalky putty-grey wash-out under OSRS front-lit Gouraud shading.
      4. Decimates with **MATERIAL LABELS ONLY (`mat`)** — NEVER fragmenting faceted concepts into
         thousands of `< 1.5 u` tone-island seams! (Pass `seam_mode='material_and_tone'` for legacy behavior.)
      5. AFTER QEM + post-QEM relax/flip/needle-collapse, runs `_smooth_material_teeth(max_passes=5)`,
         tightened `_cleanup_small_material_islands` (`min_reduced_material_faces=22`, `min_area_share=0.007`
         on `len(F_out) >= 1200`, scaled `min(min_reduced_material_faces, max(2, len(F_out) // 130))` for
         smaller meshes), `_smooth_material_teeth(max_passes=3)`, and gentle post-QEM boundary fairing
         (`fair_boundaries(iters=6, step=0.35, project=True)` on `len(F_out) >= 200`) BEFORE nearest-dense
         AO/convexity transfer (`cKDTree`), per-material tone painting, and integer lattice snap!
    """
    V_arr = np.asarray(V, dtype=np.float64).reshape(-1, 3).copy()
    F_arr = np.asarray(F, dtype=np.int64).reshape(-1, 3).copy()
    C_arr = np.asarray(C_rgb, dtype=np.float64).reshape(-1, 3).copy()
    if len(F_arr) == 0 or len(V_arr) == 0:
        return np.zeros((0, 3), dtype=np.float64), np.zeros((0, 3), dtype=np.int64), np.zeros((0,), dtype=np.int64)
    if len(C_arr) != len(F_arr):
        raise ValueError(f"C_rgb length ({len(C_arr)}) must match F length ({len(F_arr)}).")
    if float(C_arr.max()) > 1.5:
        C_arr = C_arr / 255.0
    C_arr = np.clip(C_arr, 0.0, 1.0)
    if seam_mode not in ("material", "material_and_tone"):
        raise ValueError(f"Invalid seam_mode {seam_mode!r}; expected 'material' or 'material_and_tone'.")

    # Optional dense-mesh floating-crumb cleanup (< 32 faces) before fairing & QEM
    if drop_crumbs and len(F_arr) >= 400:
        nV_pre = len(V_arr)
        nF_pre = len(F_arr)
        e_cr = np.concatenate([F_arr[:, [0, 1]], F_arr[:, [1, 2]], F_arr[:, [2, 0]]], axis=0)
        g_cr = coo_matrix((np.ones(len(e_cr), dtype=np.float64), (e_cr[:, 0], e_cr[:, 1])), shape=(nV_pre, nV_pre))
        _, vlab_cr = connected_components(g_cr, directed=False)
        flab_cr = vlab_cr[F_arr[:, 0]]
        u_cr, c_cr = np.unique(flab_cr, return_counts=True)
        largest_cr = int(u_cr[int(np.argmax(c_cr))])
        keep_cr = np.ones(nF_pre, dtype=bool)
        for cid_c, cnt_c in zip(u_cr, c_cr):
            if int(cnt_c) < 32 and int(cid_c) != largest_cr:
                keep_cr[flab_cr == int(cid_c)] = False
        if not keep_cr.all() and keep_cr.any():
            F_sub_cr = F_arr[keep_cr]
            C_arr = C_arr[keep_cr]
            used_cr = np.unique(F_sub_cr)
            rm_cr = -np.ones(nV_pre, dtype=np.int64)
            rm_cr[used_cr] = np.arange(len(used_cr), dtype=np.int64)
            V_arr = V_arr[used_cr]
            F_arr = rm_cr[F_sub_cr]
            if importance_mask is not None:
                imp_pre = np.asarray(importance_mask, dtype=np.float64).ravel()
                if len(imp_pre) == nV_pre:
                    importance_mask = imp_pre[used_cr]
                elif len(imp_pre) == nF_pre:
                    importance_mask = imp_pre[keep_cr]
            if focal_mask is not None:
                fm_pre = np.asarray(focal_mask, dtype=bool).ravel()
                if len(fm_pre) == nV_pre:
                    focal_mask = fm_pre[used_cr]
                elif len(fm_pre) == nF_pre:
                    focal_mask = fm_pre[keep_cr]

    nF = len(F_arr)
    ramp_entries = _normalize_material_ramps(material_ramps, max_total_colors=min(24, int(max_unique_colors))) if material_ramps else None
    req_mats = len(ramp_entries) if ramp_entries else int(n_materials)
    n_mats = max(1, min(req_mats, max(1, nF // 8)))
    n_tones = max(2, min(6, int(tone_steps)))
    span = max(float(np.linalg.norm(V_arr.max(axis=0) - V_arr.min(axis=0))), 1e-6)

    # 0. Importance weights + gentle pre-QEM Taubin fairing outside focal mask (default 18 iters in v8.4.0-frozen)
    vw: np.ndarray | None = None
    if importance_mask is not None:
        imp = np.asarray(importance_mask, dtype=np.float64).ravel()
        if len(imp) == len(V_arr):
            vw = np.maximum(0.25, imp)
        elif len(imp) == nF:
            vw = np.ones(len(V_arr), dtype=np.float64)
            for k in range(3):
                np.maximum.at(vw, F_arr[:, k], np.maximum(0.25, imp))
    elif auto_focal_importance:
        vw = _default_focal_importance(V_arr)

    eff_taubin = 18 if taubin_iters is None else max(0, int(taubin_iters))

    eff_focal_mask: np.ndarray | None = None
    if focal_mask is not None:
        eff_focal_mask = np.asarray(focal_mask, dtype=bool).ravel()
    elif vw is not None and len(vw) == len(V_arr):
        eff_focal_mask = vw > 2.0

    V_dense = (
        taubin_fair_outside_focal(V_arr, F_arr, focal_mask=eff_focal_mask, iters=eff_taubin)
        if (eff_taubin > 0 and nF >= 400)
        else V_arr.copy()
    )

    # 1. Per-face geometry, Lab colour, ray-cast AO (or portable proxy) & multi-radius convexity
    dense_fcen, N_f, area_f = OPS.face_geom(V_dense, F_arr)
    Lab = COP.srgb_to_lab(C_arr)
    ao_portable, conv_portable = _portable_local_occlusion_and_convexity(V_dense, F_arr)

    ao_f = ao_portable
    if (
        use_blender_ao
        and nF >= 400
        and not paths.is_strict_isolation()
        and paths.get_blender_exe() is not None
    ):
        try:
            ao_v = COP.blender_bake("ao", V_dense, F_arr, maxd=0.055 * span, nray=128)["AO"]
            ao_f = ao_v[F_arr].mean(axis=1)
        except Exception:
            ao_f = ao_portable

    # Multi-radius convexity matching crab_4_paint_reduce.py (0.0065*span and 0.0195*span)
    if nF >= 200:
        k1_v = COP.convexity(V_dense, F_arr, radius=max(0.0065 * span, 1e-5))
        k2_v = COP.convexity(V_dense, F_arr, radius=max(0.0195 * span, 1e-5))
        k1_f = k1_v[F_arr].mean(axis=1)
        k2_f = k2_v[F_arr].mean(axis=1)
        if float(np.ptp(k1_f)) < 1e-6 and float(np.ptp(k2_f)) < 1e-6:
            conv_f = conv_portable
        elif float(np.ptp(k1_f)) < 1e-6:
            conv_f = 0.65 * k2_f + 0.35 * conv_portable
        else:
            conv_f = 0.65 * k1_f + 0.35 * k2_f
    else:
        conv_f = conv_portable

    # 2. Material clustering -> shadow-cluster merge -> Potts MRF smoothing -> island cleanup (zero speckles!)
    init_lab, centers = _deterministic_kmeans(Lab, n_mats, iters=20, seed=42)
    if (ramp_entries is None or nF >= 1000) and len(centers) > 1:
        init_lab, centers = _merge_shadow_clusters(
            Lab,
            init_lab,
            centers,
            min_chroma_sep=16.0,
            min_cluster_share=0.04,
        )
        n_mats = len(centers)
    dist_lab = np.linalg.norm(Lab[:, None, :] - centers[None, :, :], axis=2)
    scale_d = max(float(np.median(dist_lab.min(axis=1))), 6.0)
    unary = np.clip(dist_lab / scale_d, 0.0, 8.0)

    if n_mats > 1 and nF >= 12:
        eff_mrf_lam = float(mrf_lam) if mrf_lam is not None else (3.5 if nF >= 4000 else 1.5)
        eff_mrf_iters = 28 if nF >= 4000 else 20
        mat = COP.mrf_segment(
            V_dense,
            F_arr,
            unary,
            lam=eff_mrf_lam,
            crease_deg=30.0,
            crease_w=0.35,
            iters=eff_mrf_iters,
            init=init_lab,
        )
        if nF >= 1000:
            min_island_a = float(area_f.sum()) * max(0.0, float(min_material_island_share))
        else:
            mean_a = float(area_f.sum()) / max(nF, 1)
            min_island_a = mean_a * max(2.0, nF * 0.004)
        mat = COP.island_cleanup(V_dense, F_arr, mat, n_mats, min_area=min_island_a)
    else:
        mat = init_lab.astype(np.int64)

    # 2b. Match explicit Fable `material_ramps` -> clusters by Lab + role, restricting `pale` to < 18%
    cluster_to_ramp: dict[int, dict[str, Any]] = {}
    if ramp_entries:
        active_clusters = [mi for mi in range(n_mats) if (mat == mi).any()]
        if active_clusters:
            n_c = len(active_clusters)
            n_r = len(ramp_entries)
            cost = np.zeros((n_c, n_r), dtype=np.float64)
            c_labs = {}
            for ci, mi in enumerate(active_clusters):
                sel = mat == mi
                clab = np.median(Lab[sel], axis=0)
                c_labs[mi] = clab
                c_chroma = float(math.hypot(float(clab[1]), float(clab[2])))
                c_share = float(sel.mean())
                for ri, rent in enumerate(ramp_entries):
                    d_lab = float(np.linalg.norm(clab - rent["lab_center"]))
                    role_pen = 0.0
                    if rent["role"] == "pale":
                        if clab[0] < 50.0:
                            role_pen += 35.0
                        if c_share > 0.35:
                            role_pen += 25.0
                    elif rent["role"] == "iron":
                        if clab[0] > 45.0:
                            role_pen += 20.0
                        if c_chroma > 28.0:
                            role_pen += 18.0
                    elif rent["role"] == "mid":
                        if c_chroma < 14.0 and rent["med_S"] >= 4.0:
                            role_pen += 20.0
                    cost[ci, ri] = d_lab + role_pen
            row_ind, col_ind = linear_sum_assignment(cost)
            for ci, ri in zip(row_ind, col_ind):
                cluster_to_ramp[active_clusters[int(ci)]] = ramp_entries[int(ri)]

            non_pale_clusters = [mi for mi in active_clusters if cluster_to_ramp.get(mi, {}).get("role") != "pale"]
            for mi in active_clusters:
                rent = cluster_to_ramp.get(mi)
                if rent and rent["role"] == "pale" and non_pale_clusters:
                    pale_idx = np.flatnonzero(mat == mi)
                    max_pale_n = max(1, int(math.floor(float(max_pale_share) * nF)))
                    if len(pale_idx) > max_pale_n:
                        order_bright = pale_idx[np.argsort(-Lab[pale_idx, 0])]
                        spill = order_bright[max_pale_n:]
                        np_centers = np.vstack([c_labs[k] for k in non_pale_clusters])
                        d_spill = np.linalg.norm(Lab[spill, None, :] - np_centers[None, :, :], axis=2)
                        best_np = np.argmin(d_spill, axis=1)
                        for si, b_idx in zip(spill, best_np):
                            mat[int(si)] = non_pale_clusters[int(b_idx)]

    # 3. Build per-material OSRS HSL palette lookup (from dense colours so colour identity is rock-solid)
    LDIR = np.array([-0.35, -0.45, 0.82], dtype=np.float64)
    LDIR /= float(np.linalg.norm(LDIR))

    STRIDE = 16
    mat_counts = np.bincount(mat, minlength=n_mats)
    mat_n_tones: dict[int, int] = {}
    label_to_hsl: dict[int, int] = {}

    for mi in range(n_mats):
        sel = mat == mi
        if not sel.any():
            continue
        if mi in cluster_to_ramp:
            steps = cluster_to_ramp[mi]["steps"]
            mat_n_tones[mi] = len(steps)
            for ti, (rh, rs, rl) in enumerate(steps):
                label_to_hsl[mi * STRIDE + ti] = pack(rh, rs, rl)
            continue

        mat_share = float(mat_counts[mi]) / max(nF, 1)
        is_accent = mat_share < 0.08
        med_rgb = np.median(C_arr[sel], axis=0)
        med_lab = np.median(Lab[sel], axis=0)
        lab_chroma = float(math.hypot(float(med_lab[1]), float(med_lab[2])))
        warm_bias = float(med_rgb[0] - med_rgb[2])
        h0, s0, l0 = _rgb01_to_rs2_hsl(med_rgb)
        is_restrained_highlight = (not is_accent) and (mat_share < 0.20) and (l0 > 46)
        h_g, s_g, l_g = _ground_material_hsl(
            h0,
            s0,
            l0,
            is_accent=is_accent,
            is_restrained_highlight=is_restrained_highlight,
            lab_chroma=lab_chroma,
            warm_bias=warm_bias,
        )
        mat_n_tones[mi] = n_tones
        is_obsidian_dark = (
            (not is_accent)
            and (not is_restrained_highlight)
            and (
                ((s_g <= 2) and (l0 <= 45))
                or ((lab_chroma < 16.0) and (l0 <= 45))
                or ((s_g <= 3) and (l_g <= 22) and (h_g in (4, 40)))
            )
        )
        is_crimson_rust = (not is_accent) and (not is_restrained_highlight) and (0 <= h_g <= 4) and (s_g >= 4)
        step_l = 8 if n_tones <= 4 else 7
        target_span = max(24, (n_tones - 1) * step_l) if not is_accent else max(18, (n_tones - 1) * 6)
        span_half = 0.5 * target_span
        if is_accent:
            l_lo = max(18, int(round(l_g - span_half)))
            l_hi = min(68, max(l_lo + target_span, int(round(l_g + span_half))))
            l_steps = np.rint(np.linspace(l_lo, l_hi, n_tones)).astype(np.int64)
        elif is_restrained_highlight:
            l_lo = int(np.clip(round(l_g - span_half), 14, 22))
            l_hi = min(60, max(l_lo + 22, int(round(l_g + span_half))))
            l_steps = np.rint(np.linspace(l_lo, l_hi, n_tones)).astype(np.int64)
        elif is_obsidian_dark:
            # Forge v8.6.0-frozen: anchor dark obsidian/charcoal/iron strictly in L = [8, 13, 18, 24]
            if n_tones == 4:
                l_steps = np.array([8, 13, 18, 24], dtype=np.int64)
            else:
                l_steps = np.rint(np.linspace(8, 24, n_tones)).astype(np.int64)
        elif is_crimson_rust:
            # Forge v8.6.0-frozen: deep Yama-grade crimson creases L = [12, 20, 28, 38]
            if n_tones == 4:
                l_steps = np.array([12, 20, 28, 38], dtype=np.int64)
            else:
                l_steps = np.rint(np.linspace(12, 38, n_tones)).astype(np.int64)
        else:
            l_lo = int(np.clip(round(l_g - span_half), 10, 14))
            l_hi = min(56, max(l_lo + target_span, int(round(l_g + span_half))))
            l_steps = np.rint(np.linspace(l_lo, l_hi, n_tones)).astype(np.int64)
        for ti in range(n_tones):
            label_to_hsl[mi * STRIDE + ti] = pack(h_g, s_g, int(l_steps[ti]))

    def _assign_and_smooth_tones(
        V_m: np.ndarray,
        F_m: np.ndarray,
        mat_m: np.ndarray,
        ao_m: np.ndarray,
        conv_m: np.ndarray,
        N_m: np.ndarray,
    ) -> np.ndarray:
        nf_m = len(F_m)
        tone_m = np.zeros(nf_m, dtype=np.int64)
        for mi in range(n_mats):
            sel = mat_m == mi
            if not sel.any():
                continue
            k_t = max(1, int(mat_n_tones.get(mi, n_tones)))
            dark_driver = (
                0.60 * (0.55 * _nzp(ao_m[sel]) - 0.25 * _nzp(conv_m[sel]) + 0.25 * _nzp(-N_m[sel, 2]))
                + 0.55 * _nzp(-(N_m[sel] @ LDIR))
            )
            score = 1.0 - _nzp(dark_driver, lo=2.0, hi=98.0)
            if rear_lift > 0:
                rear_sel = (N_m[sel, 1] > 0.25) & (N_m[sel, 2] > -0.45)
                score = np.where(rear_sel, np.clip(score + 0.14 * float(rear_lift), 0.0, 1.0), score)
            if k_t == 1:
                t_idx = np.zeros(int(sel.sum()), dtype=np.int64)
            elif int(sel.sum()) >= k_t * 2:
                qs = np.linspace(0.0, 100.0, k_t + 1)[1:-1]
                bins = np.percentile(score, qs)
                t_idx = np.digitize(score, bins).astype(np.int64)
            else:
                t_idx = np.clip((score * k_t).astype(np.int64), 0, k_t - 1)
            tone_m[sel] = t_idx

        # 4-pass edge-length majority-vote tone smoothing inside each material + tone-island cleanup
        if nf_m >= 24:
            fa, fb, eva, evb = OPS.face_adjacency(F_m)
            if len(fa) > 0:
                elen = np.linalg.norm(V_m[evb] - V_m[eva], axis=1)
                mean_e = max(float(elen.mean()), 1e-9)
                for _ in range(4):
                    for mi in range(n_mats):
                        sel = mat_m == mi
                        if not sel.any():
                            continue
                        k_m = max(1, int(mat_n_tones.get(mi, n_tones)))
                        if k_m <= 1:
                            continue
                        votes = np.zeros((nf_m, k_m), dtype=np.float64)
                        votes[np.arange(nf_m), np.clip(tone_m, 0, k_m - 1)] += 0.28 * mean_e
                        me_ = (mat_m[fa] == mi) & (mat_m[fb] == mi)
                        if me_.any():
                            np.add.at(votes, (fa[me_], np.clip(tone_m[fb[me_]], 0, k_m - 1)), elen[me_])
                            np.add.at(votes, (fb[me_], np.clip(tone_m[fa[me_]], 0, k_m - 1)), elen[me_])
                        tone_m[sel] = votes[sel].argmax(axis=1)
            tone_m = _cleanup_tone_islands(F_m, mat_m, tone_m, max_faces=max(2, min(18, nf_m // 60)))
        return tone_m

    # 4. Seam-locked QEM:
    #    - seam_mode='material' (Fable Sec 5.2 default): QEM locks MATERIAL SEAMS ONLY (`mat`), then paints
    #      crisp tones ON THE REDUCED MESH via nearest-dense AO/convexity transfer (`cKDTree`)!
    #    - seam_mode='material_and_tone' (legacy): locks `mat * STRIDE + tone` before QEM.
    if seam_mode == "material_and_tone":
        dense_tone = _assign_and_smooth_tones(V_dense, F_arr, mat, ao_f, conv_f, N_f)
        qem_labels = (mat * STRIDE + dense_tone).astype(np.int64)
    else:
        qem_labels = mat.astype(np.int64)

    if nF >= 200:
        fair_iters = 12 if seam_mode == "material" else 8
        V_work, _ = COP.fair_boundaries(V_dense, F_arr, qem_labels, iters=fair_iters, step=0.45, project=True)
    else:
        V_work = V_dense.copy()

    tgt = max(4, int(target_tris))
    if len(F_arr) > tgt:
        V_out, F_out, L_qem, _ = QEM.decimate(
            V_work,
            F_arr,
            qem_labels,
            tgt,
            seam_share=0.42,
            vw=vw,
            qmin=0.08,
            qpen=0.7,
        )
    else:
        V_out, F_out, L_qem = V_work.copy(), F_arr.copy(), qem_labels.copy()

    # 5. Post-QEM crisp-sculpt polish (crab_4_paint_reduce.py:118-127):
    if nF >= 200 and len(F_out) >= 48:
        V_out = COP.relax_interior(V_out, F_out, L_qem, V_dense, F_arr, iters=6, step=0.35)
        F_out, _ = OPS.flip_quality_edges(V_out, F_out, L_qem, max_dih=15.0, passes=35)
        if importance_mask is not None and vw is not None and len(V_out) > 0:
            _, nn_idx = cKDTree(V_dense).query(V_out)
            prot = vw[nn_idx] > 3.0
        elif auto_focal_importance and len(V_out) > 0:
            prot = _default_focal_importance(V_out) > 3.0
        else:
            prot = None
        for _ in range(3):
            if len(F_out) < 48:
                break
            F_cand, L_cand, n_col = OPS.collapse_needles(
                V_out, F_out, L_qem, ratio=0.45, max_ndev=14.0, protect=prot
            )
            if len(F_cand) >= 24:
                F_out, L_qem = F_cand, L_cand
            F_out, _ = OPS.flip_quality_edges(V_out, F_out, L_qem, max_dih=15.0, passes=25)
            if n_col == 0:
                break
        used_pre = np.unique(F_out)
        rm_pre = -np.ones(len(V_out), dtype=np.int64)
        rm_pre[used_pre] = np.arange(len(used_pre), dtype=np.int64)
        V_out = V_out[used_pre]
        F_out = rm_pre[F_out]

    # 5b. Assign / finalize tones ON THE REDUCED MESH (material-only QEM) or cleanup legacy tones
    if seam_mode == "material":
        mat_o = _smooth_material_teeth(F_out, L_qem.astype(np.int64), max_passes=5)
        if int(min_reduced_material_faces) > 1 and len(F_out) >= 24:
            if len(F_out) >= 1200:
                eff_min_red = int(min_reduced_material_faces)
                eff_min_area_share = 0.007
            else:
                eff_min_red = min(int(min_reduced_material_faces), max(2, len(F_out) // 130))
                eff_min_area_share = 0.004
            mat_o = _cleanup_small_material_islands(
                V_out,
                F_out,
                mat_o,
                min_faces=eff_min_red,
                min_area_share=eff_min_area_share,
                max_passes=4,
            )
            mat_o = _smooth_material_teeth(F_out, mat_o, max_passes=3)
        if len(F_out) >= 200:
            V_out, _ = COP.fair_boundaries(V_out, F_out, mat_o, iters=6, step=0.35, project=True)
        red_fcen, N_out, _ = OPS.face_geom(V_out, F_out)
        if len(F_out) > 0 and len(dense_fcen) > 0:
            _, nn_f = cKDTree(dense_fcen).query(red_fcen)
            ao_red = ao_f[nn_f]
            conv_red = conv_f[nn_f]
        else:
            ao_red = np.zeros(len(F_out), dtype=np.float64)
            conv_red = np.zeros(len(F_out), dtype=np.float64)
        tone_o = _assign_and_smooth_tones(V_out, F_out, mat_o, ao_red, conv_red, N_out)
        if len(F_out) >= 24:
            tone_o = _cleanup_tone_islands(F_out, mat_o, tone_o, max_faces=min(8, max(2, len(F_out) // 40)))
        L_out = (mat_o * STRIDE + tone_o).astype(np.int64)
    else:
        L_out = L_qem.astype(np.int64)
        if len(F_out) >= 24:
            mat_o = (L_out // STRIDE).astype(np.int64)
            tone_o = (L_out % STRIDE).astype(np.int64)
            tone_o = _cleanup_tone_islands(F_out, mat_o, tone_o, max_faces=min(8, max(2, len(F_out) // 40)))
            L_out = (mat_o * STRIDE + tone_o).astype(np.int64)

    # 6. Integer lattice snap + strict 0 degenerate faces + compact vertices + <=28 unique OSRS colours
    if snap_integer_lattice and len(V_out) > 0:
        span_o = float(np.linalg.norm(V_out.max(axis=0) - V_out.min(axis=0)))
        if span_o >= 20.0:
            V_out = np.rint(V_out)

    tri = V_out[F_out]
    areas = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    valid_v = (F_out[:, 0] != F_out[:, 1]) & (F_out[:, 1] != F_out[:, 2]) & (F_out[:, 2] != F_out[:, 0])
    keep = valid_v & (areas > 1e-6)
    F_out = F_out[keep]
    L_out = L_out[keep]

    if len(F_out) > 0:
        used = np.unique(F_out)
        rm = -np.ones(len(V_out), dtype=np.int64)
        rm[used] = np.arange(len(used), dtype=np.int64)
        V_out = V_out[used]
        F_out = rm[F_out]

    # Enforce post-QEM pale (< 18%) cap when explicit material_ramps are used
    if ramp_entries and len(L_out) > 0:
        pale_mats = [mi for mi, rent in cluster_to_ramp.items() if rent.get("role") == "pale"]
        non_pale_mats = [mi for mi, rent in cluster_to_ramp.items() if rent.get("role") != "pale"]
        if pale_mats and non_pale_mats:
            mat_final = (L_out // STRIDE).astype(np.int64)
            tone_final = (L_out % STRIDE).astype(np.int64)
            pale_mask_f = np.isin(mat_final, pale_mats)
            max_pale_final = max(1, int(math.floor(float(max_pale_share) * len(L_out))))
            if int(pale_mask_f.sum()) > max_pale_final:
                fb_mi = max(non_pale_mats, key=lambda m_i: cluster_to_ramp[m_i]["med_L"])
                fb_top_tone = max(0, len(cluster_to_ramp[fb_mi]["steps"]) - 1)
                pale_idx_f = np.flatnonzero(pale_mask_f)
                fc_z = V_out[F_out[pale_idx_f]].mean(axis=1)[:, 2] if len(V_out) > 0 else np.zeros(len(pale_idx_f))
                rank_key = tone_final[pale_idx_f].astype(np.float64) * 1000.0 + _nzp(fc_z)
                order_keep = pale_idx_f[np.argsort(-rank_key)]
                spill_f = order_keep[max_pale_final:]
                L_out[spill_f] = fb_mi * STRIDE + fb_top_tone

    fallback_hsl = pack(4, 2, 16)
    C_packed = np.array([label_to_hsl.get(int(lv), fallback_hsl) for lv in L_out], dtype=np.int64)
    color_cap = min(24, int(max_unique_colors)) if ramp_entries else int(max_unique_colors)
    C_packed = _enforce_max_unique_osrs_colors(C_packed, max_colors=color_cap)
    return V_out, F_out, C_packed


# ------------------------------------------------------------------ 5. Six-View `target | ours | overlay` Sheet (PIL/NumPy Only)
def _view_basis(view: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    if view == "front":
        r, u, c = (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, -1.0, 0.0)
    elif view == "back":
        r, u, c = (-1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0)
    elif view == "left":
        r, u, c = (0.0, -1.0, 0.0), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0)
    elif view == "right":
        r, u, c = (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0)
    elif view == "top":
        r, u, c = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
    else:
        a = math.radians(40.0)
        e = math.radians(22.0)
        cv = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)], dtype=np.float64)
        rv = np.array([math.cos(a), math.sin(a), 0.0], dtype=np.float64)
        uv = np.cross(cv, rv)
        uv /= max(float(np.linalg.norm(uv)), 1e-12)
        return rv, uv, cv
    return np.array(r, dtype=np.float64), np.array(u, dtype=np.float64), np.array(c, dtype=np.float64)


def _load_mesh_npz_colors(src: str | Path | dict[str, Any] | tuple[Any, ...]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    if isinstance(src, (str, Path)):
        with np.load(src, allow_pickle=True) as z:
            V = np.asarray(z["V"], dtype=np.float64).reshape(-1, 3)
            F = np.asarray(z["F"], dtype=np.int64).reshape(-1, 3)
            if "C_rgb" in z:
                C = np.asarray(z["C_rgb"], dtype=np.float64)
            elif "C_packed" in z:
                C = np.asarray(z["C_packed"], dtype=np.int64)
            elif "C" in z:
                C = np.asarray(z["C"])
            else:
                C = np.full((len(F), 3), 0.55, dtype=np.float64)
    elif isinstance(src, dict):
        V = np.asarray(src["V"], dtype=np.float64).reshape(-1, 3)
        F = np.asarray(src["F"], dtype=np.int64).reshape(-1, 3)
        C = np.asarray(src.get("C_rgb", src.get("C_packed", src.get("C", np.full((len(F), 3), 0.55)))))
    else:
        V = np.asarray(src[0], dtype=np.float64).reshape(-1, 3)
        F = np.asarray(src[1], dtype=np.int64).reshape(-1, 3)
        C = np.asarray(src[2])

    if C.ndim == 1 or (C.ndim == 2 and C.shape[1] == 1):
        c_flat = C.reshape(-1).astype(np.int64)
        rgb = np.array([osrs_codec.rs2_hsl_to_rgb(int(val)) for val in c_flat], dtype=np.float64) / 255.0
    else:
        rgb = C.astype(np.float64).reshape(-1, 3)
        if len(rgb) and float(rgb.max()) > 1.5:
            rgb = rgb / 255.0
        rgb = np.clip(rgb, 0.0, 1.0)
    return V, F, rgb


def _rasterize_ortho_pil(
    V: np.ndarray,
    F: np.ndarray,
    RGB: np.ndarray,
    view: str,
    *,
    w: int,
    h: int,
    scale: float,
    cx: float,
    cy: float,
    bg: tuple[int, int, int] = (72, 76, 84),
) -> tuple[np.ndarray, np.ndarray]:
    r, u, c = _view_basis(view)
    px = (V @ r - cx) * scale + w * 0.5
    py = h * 0.5 - (V @ u - cy) * scale
    depth = V @ c

    tri = V[F]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ln = np.linalg.norm(n, axis=1)
    n = n / np.maximum(ln, 1e-12)[:, None]

    facing = n @ c
    keep = facing > 0.0
    if not keep.any():
        keep = np.ones(len(F), dtype=bool)

    ldir = np.array([-0.45, -0.60, 0.66], dtype=np.float64)
    ldir /= float(np.linalg.norm(ldir))
    sh = 0.62 + 0.38 * np.clip(np.abs(n @ ldir) if not (facing > 0.0).any() else (n @ ldir), -0.3, 1.0)
    col_u8 = np.clip(np.rint(RGB * sh[:, None] * 255.0), 0, 255).astype(np.uint8)

    order = np.argsort(depth[F].mean(axis=1))
    im = Image.new("RGB", (w, h), bg)
    mk = Image.new("L", (w, h), 0)
    di = ImageDraw.Draw(im)
    dm = ImageDraw.Draw(mk)

    for fi in order:
        if not keep[fi]:
            continue
        i0, i1, i2 = int(F[fi, 0]), int(F[fi, 1]), int(F[fi, 2])
        pts = [(float(px[i0]), float(py[i0])), (float(px[i1]), float(py[i1])), (float(px[i2]), float(py[i2]))]
        cc = (int(col_u8[fi, 0]), int(col_u8[fi, 1]), int(col_u8[fi, 2]))
        di.polygon(pts, fill=cc)
        dm.polygon(pts, fill=255)

    return np.asarray(im, dtype=np.uint8), (np.asarray(mk, dtype=np.uint8) > 0)


def render_six_view_overlay(
    raw_npz: str | Path | dict[str, Any] | tuple[Any, ...],
    ours_npz: str | Path | dict[str, Any] | tuple[Any, ...],
    out_png: str | Path,
    *,
    tile_w: int = 240,
    tile_h: int = 280,
) -> dict[str, Any]:
    """Render Fable's `target | ours | overlay` 6-camera comparison sheet using pure PIL/NumPy."""
    V_raw, F_raw, RGB_raw = _load_mesh_npz_colors(raw_npz)
    V_our, F_our, RGB_our = _load_mesh_npz_colors(ours_npz)
    if len(V_raw) == 0 or len(F_raw) == 0 or len(V_our) == 0 or len(F_our) == 0:
        return {"ok": False, "error": "raw_npz and ours_npz must both contain non-empty V and F arrays."}

    V_both = np.vstack([V_raw, V_our])
    rows_imgs: list[list[np.ndarray]] = [[], [], []]
    ious: dict[str, float] = {}

    for v in SIX_VIEWS:
        r, u, _ = _view_basis(v)
        proj_x = V_both @ r
        proj_y = V_both @ u
        cx = 0.5 * (float(proj_x.min()) + float(proj_x.max()))
        cy = 0.5 * (float(proj_y.min()) + float(proj_y.max()))
        span_x = max(float(proj_x.max() - proj_x.min()), 1e-4)
        span_y = max(float(proj_y.max() - proj_y.min()), 1e-4)
        sc = 0.84 * min(tile_w / span_x, tile_h / span_y)

        ta, ma = _rasterize_ortho_pil(V_raw, F_raw, RGB_raw, v, w=tile_w, h=tile_h, scale=sc, cx=cx, cy=cy)
        tb, mb = _rasterize_ortho_pil(V_our, F_our, RGB_our, v, w=tile_w, h=tile_h, scale=sc, cx=cx, cy=cy)

        ov = np.full((tile_h, tile_w, 3), (38, 40, 46), dtype=np.uint8)
        ov[ma & mb] = (150, 150, 150)    # overlap (grey)
        ov[ma & ~mb] = (230, 60, 60)     # target only (red)
        ov[~ma & mb] = (60, 220, 90)     # ours only (green)

        union_px = int((ma | mb).sum())
        v_iou = float((ma & mb).sum()) / max(union_px, 1)
        ious[v] = round(v_iou, 4)

        ov_im = Image.fromarray(ov)
        od = ImageDraw.Draw(ov_im)
        od.text((6, 6), f"{v} IoU {v_iou:.3f}", fill=(255, 255, 255))

        ta_im = Image.fromarray(ta)
        ImageDraw.Draw(ta_im).text((6, 6), f"target:{v}", fill=(240, 240, 240))
        tb_im = Image.fromarray(tb)
        ImageDraw.Draw(tb_im).text((6, 6), f"ours:{v}", fill=(240, 240, 240))

        rows_imgs[0].append(np.asarray(ta_im, dtype=np.uint8))
        rows_imgs[1].append(np.asarray(tb_im, dtype=np.uint8))
        rows_imgs[2].append(np.asarray(ov_im, dtype=np.uint8))

    sheet = np.vstack([np.hstack(row) for row in rows_imgs])
    dst = Path(out_png)
    dst.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(sheet).save(dst)
    return {
        "ok": True,
        "out_png": str(dst.resolve()),
        "views": list(SIX_VIEWS),
        "iou": ious,
        "mean_iou": round(float(np.mean(list(ious.values()))), 4),
        "size": [int(sheet.shape[1]), int(sheet.shape[0])],
    }


# ------------------------------------------------------------------ 6. Boss-Scale Underlay Slice Landmarks (Forge v9.0.0-frozen)
def extract_raw_slice_landmarks(
    raw_npz_or_V: str | Path | dict[str, Any] | np.ndarray | Sequence[Sequence[float]],
    F: np.ndarray | Sequence[Sequence[int]] | None = None,
    n_slices: int = 16,
    *,
    C_rgb: np.ndarray | Sequence[Sequence[float]] | None = None,
    player_height_u: float = 190.0,
    n_swatches: int = 4,
) -> dict[str, Any]:
    """Slice a raw TRELLIS.2 underlay mesh (`work/raw-master.npz` or `(V, F)`) into `n_slices` horizontal height bands (Forge v9.0.0-frozen).

    Boss-scale portable port of Fable's `weapon-02/scripts/landmarks.py`: gives the agent exact numerical
    coordinates (per-slice `z_lo`, `z_hi`, `z_mid`, `x_min`, `x_max`, `width_x`, `y_min`, `y_max`,
    `depth_y`, `center_x`, `center_y`, `left_reach`, `right_reach`), overall extents (`span_x`,
    `span_y`, `span_z`, `height_ph`), and (when `C_rgb` is present) top 4 dominant concept RGB /
    RS2-HSL swatches so a 100% authored clean planar OSRS boss can be traced directly against
    `work/raw-master.npz` without ever shipping raw QEM-decimated TRELLIS triangles!
    """
    src_path: str | None = None
    V_raw: np.ndarray
    F_raw: np.ndarray | None = None
    C_raw: np.ndarray | None = None

    if isinstance(raw_npz_or_V, (str, Path)):
        p = Path(raw_npz_or_V)
        if not p.is_file():
            return {"ok": False, "error": f"Raw underlay NPZ not found: {p}"}
        src_path = str(p.resolve())
        with np.load(p, allow_pickle=True) as z:
            if "V" not in z:
                return {"ok": False, "error": f"Raw underlay NPZ missing 'V' array: {p}"}
            V_raw = np.asarray(z["V"], dtype=np.float64).reshape(-1, 3)
            if "F" in z:
                F_raw = np.asarray(z["F"], dtype=np.int64).reshape(-1, 3)
            elif F is not None:
                F_raw = np.asarray(F, dtype=np.int64).reshape(-1, 3)
            if C_rgb is not None:
                C_raw = np.asarray(C_rgb, dtype=np.float64)
            elif "C_rgb" in z:
                C_raw = np.asarray(z["C_rgb"], dtype=np.float64)
            elif "C" in z:
                c_cand = np.asarray(z["C"])
                if c_cand.ndim == 2 and c_cand.shape[1] == 3:
                    C_raw = c_cand.astype(np.float64)
    elif isinstance(raw_npz_or_V, dict):
        V_raw = np.asarray(raw_npz_or_V.get("V", raw_npz_or_V.get("vertices", [])), dtype=np.float64).reshape(-1, 3)
        f_cand = raw_npz_or_V.get("F", raw_npz_or_V.get("faces", F))
        F_raw = None if f_cand is None else np.asarray(f_cand, dtype=np.int64).reshape(-1, 3)
        c_cand = C_rgb if C_rgb is not None else raw_npz_or_V.get("C_rgb", raw_npz_or_V.get("C"))
        if c_cand is not None:
            c_arr = np.asarray(c_cand)
            if c_arr.ndim == 2 and c_arr.shape[1] == 3:
                C_raw = c_arr.astype(np.float64)
    elif (
        isinstance(raw_npz_or_V, tuple)
        and F is None
        and len(raw_npz_or_V) in (2, 3)
        and isinstance(raw_npz_or_V[0], (np.ndarray, list, tuple))
        and np.asarray(raw_npz_or_V[0]).ndim == 2
        and np.asarray(raw_npz_or_V[0]).shape[1] == 3
    ):
        V_raw = np.asarray(raw_npz_or_V[0], dtype=np.float64).reshape(-1, 3)
        F_raw = None if raw_npz_or_V[1] is None else np.asarray(raw_npz_or_V[1], dtype=np.int64).reshape(-1, 3)
        if C_rgb is not None:
            C_raw = np.asarray(C_rgb, dtype=np.float64)
        elif len(raw_npz_or_V) == 3 and raw_npz_or_V[2] is not None:
            c_arr = np.asarray(raw_npz_or_V[2])
            if c_arr.ndim == 2 and c_arr.shape[1] == 3:
                C_raw = c_arr.astype(np.float64)
    else:
        V_raw = np.asarray(raw_npz_or_V, dtype=np.float64).reshape(-1, 3)
        F_raw = None if F is None else np.asarray(F, dtype=np.int64).reshape(-1, 3)
        if C_rgb is not None:
            c_arr = np.asarray(C_rgb)
            if c_arr.ndim == 2 and c_arr.shape[1] == 3:
                C_raw = c_arr.astype(np.float64)

    if len(V_raw) == 0:
        return {"ok": False, "error": "Empty vertex array in extract_raw_slice_landmarks."}

    if F_raw is not None and len(F_raw) > 0:
        used_idx = np.unique(F_raw)
        V_used = V_raw[used_idx]
    else:
        V_used = V_raw

    vmin = V_used.min(axis=0)
    vmax = V_used.max(axis=0)
    x_min_all, y_min_all, z_min_all = float(vmin[0]), float(vmin[1]), float(vmin[2])
    x_max_all, y_max_all, z_max_all = float(vmax[0]), float(vmax[1]), float(vmax[2])
    span_x = float(x_max_all - x_min_all)
    span_y = float(y_max_all - y_min_all)
    span_z = float(z_max_all - z_min_all)
    ph_u = max(float(player_height_u), 1e-6)
    height_ph = round(span_z / ph_u, 3)

    # Centerline reference X for left (-X) vs right (+X) reach measurements
    ref_cx = 0.0 if (x_min_all <= 0.0 <= x_max_all) else float(np.median(V_used[:, 0]))

    # Precompute unique mesh edges for exact z-plane cross-section sampling on coarse/spanning faces
    edge_p0: np.ndarray | None = None
    edge_p1: np.ndarray | None = None
    if F_raw is not None and len(F_raw) > 0:
        e_all = np.concatenate([F_raw[:, [0, 1]], F_raw[:, [1, 2]], F_raw[:, [2, 0]]], axis=0)
        e_sorted = np.sort(e_all, axis=1)
        e_uniq = np.unique(e_sorted, axis=0)
        edge_p0 = V_raw[e_uniq[:, 0]]
        edge_p1 = V_raw[e_uniq[:, 1]]

    k_slices = max(1, int(n_slices))
    z_edges = np.linspace(z_min_all, z_max_all, k_slices + 1)
    slices: list[dict[str, Any]] = []

    for si in range(k_slices):
        z_lo = float(z_edges[si])
        z_hi = float(z_edges[si + 1])
        z_mid = 0.5 * (z_lo + z_hi)
        z_frac = (z_mid - z_min_all) / max(span_z, 1e-6)

        if si == k_slices - 1:
            in_band = (V_used[:, 2] >= z_lo) & (V_used[:, 2] <= z_hi + 1e-9)
        else:
            in_band = (V_used[:, 2] >= z_lo) & (V_used[:, 2] < z_hi)
        pts_list: list[np.ndarray] = []
        v_cnt = int(in_band.sum())
        if v_cnt > 0:
            pts_list.append(V_used[in_band])

        # Also intersect edges crossing z_mid so sparse or long vertical faces report exact slice widths
        if edge_p0 is not None and edge_p1 is not None:
            z0 = edge_p0[:, 2]
            z1 = edge_p1[:, 2]
            cross = ((z0 <= z_mid) & (z1 >= z_mid)) | ((z1 <= z_mid) & (z0 >= z_mid))
            dz = z1 - z0
            valid_c = cross & (np.abs(dz) > 1e-9)
            if valid_c.any():
                t = np.clip((z_mid - z0[valid_c]) / dz[valid_c], 0.0, 1.0)
                inter = edge_p0[valid_c] + t[:, None] * (edge_p1[valid_c] - edge_p0[valid_c])
                pts_list.append(inter)

        if pts_list:
            pts = np.vstack(pts_list)
            sx_min = float(pts[:, 0].min())
            sx_max = float(pts[:, 0].max())
            sy_min = float(pts[:, 1].min())
            sy_max = float(pts[:, 1].max())
            width_x = float(sx_max - sx_min)
            depth_y = float(sy_max - sy_min)
            cx = 0.5 * (sx_min + sx_max)
            cy = 0.5 * (sy_min + sy_max)
            left_reach = max(0.0, ref_cx - sx_min)
            right_reach = max(0.0, sx_max - ref_cx)
            slices.append({
                "index": si,
                "z_lo": round(z_lo, 2),
                "z_hi": round(z_hi, 2),
                "z_mid": round(z_mid, 2),
                "z_frac": round(float(z_frac), 4),
                "vertex_count": v_cnt,
                "sample_count": int(len(pts)),
                "empty": False,
                "x_min": round(sx_min, 2),
                "x_max": round(sx_max, 2),
                "width_x": round(width_x, 2),
                "y_min": round(sy_min, 2),
                "y_max": round(sy_max, 2),
                "depth_y": round(depth_y, 2),
                "center_x": round(cx, 2),
                "center_y": round(cy, 2),
                "left_reach": round(left_reach, 2),
                "right_reach": round(right_reach, 2),
            })
        else:
            slices.append({
                "index": si,
                "z_lo": round(z_lo, 2),
                "z_hi": round(z_hi, 2),
                "z_mid": round(z_mid, 2),
                "z_frac": round(float(z_frac), 4),
                "vertex_count": 0,
                "sample_count": 0,
                "empty": True,
                "x_min": None,
                "x_max": None,
                "width_x": 0.0,
                "y_min": None,
                "y_max": None,
                "depth_y": 0.0,
                "center_x": None,
                "center_y": None,
                "left_reach": 0.0,
                "right_reach": 0.0,
            })

    # Extract top dominant concept RGB / RS2-HSL swatches when C_rgb is present
    swatches: list[dict[str, Any]] = []
    if C_raw is not None and len(C_raw) > 0:
        C_arr = np.asarray(C_raw, dtype=np.float64).reshape(-1, 3)
        if float(C_arr.max()) > 1.5:
            C_arr = C_arr / 255.0
        C_arr = np.clip(C_arr, 0.0, 1.0)

        if F_raw is not None and len(F_raw) == len(C_arr):
            tri_c = V_raw[F_raw]
            weights = 0.5 * np.linalg.norm(
                np.cross(tri_c[:, 1] - tri_c[:, 0], tri_c[:, 2] - tri_c[:, 0]), axis=1
            )
            weights = np.maximum(weights, 1e-6)
        else:
            weights = np.ones(len(C_arr), dtype=np.float64)
        tot_w = max(float(weights.sum()), 1e-9)

        # Subsample deterministically if huge (> 24k faces) so landmark extraction stays instant
        if len(C_arr) > 24000:
            step = max(1, len(C_arr) // 24000)
            C_sub = C_arr[::step]
            w_sub = weights[::step]
        else:
            C_sub = C_arr
            w_sub = weights
        tot_w_sub = max(float(w_sub.sum()), 1e-9)

        Lab_c = COP.srgb_to_lab(C_sub)
        uniq_q = np.unique(np.rint(C_sub * 255.0).astype(np.int64), axis=0)
        k_sw = max(1, min(int(n_swatches), len(uniq_q), len(C_sub)))
        lab_ids, _ = _deterministic_kmeans(Lab_c, k_sw, iters=20, seed=42)

        raw_swatches: list[tuple[float, dict[str, Any]]] = []
        for ci in range(k_sw):
            sel = lab_ids == ci
            if not sel.any():
                continue
            sh = float(w_sub[sel].sum()) / tot_w_sub
            med_rgb = np.median(C_sub[sel], axis=0)
            med_lab = np.median(Lab_c[sel], axis=0)
            chroma = float(math.hypot(float(med_lab[1]), float(med_lab[2])))
            warm_bias = float(med_rgb[0] - med_rgb[2])
            h0, s0, l0 = _rgb01_to_rs2_hsl(med_rgb)
            hg, sg, lg = _ground_material_hsl(
                h0,
                s0,
                l0,
                is_accent=(sh < 0.08),
                is_restrained_highlight=(0.08 <= sh < 0.20 and l0 > 46),
                lab_chroma=chroma,
                warm_bias=warm_bias,
            )
            rgb255 = [int(np.clip(round(float(x) * 255.0), 0, 255)) for x in med_rgb]
            raw_swatches.append((
                sh,
                {
                    "share": round(sh, 4),
                    "rgb": [round(float(x), 4) for x in med_rgb],
                    "rgb255": rgb255,
                    "hex": f"#{rgb255[0]:02x}{rgb255[1]:02x}{rgb255[2]:02x}",
                    "rs2_hsl": [int(h0), int(s0), int(l0)],
                    "packed_hsl": int(pack(h0, s0, l0)),
                    "grounded_rs2_hsl": [int(hg), int(sg), int(lg)],
                    "grounded_packed_hsl": int(pack(hg, sg, lg)),
                },
            ))
        raw_swatches.sort(key=lambda item: -item[0])
        for rank_i, (_, sw_d) in enumerate(raw_swatches[: int(n_swatches)], start=1):
            sw_d["rank"] = rank_i
            swatches.append(sw_d)

    non_empty_slices = [s for s in slices if not s["empty"]]
    widest_slice = max(non_empty_slices, key=lambda s: float(s["width_x"])) if non_empty_slices else None
    deepest_slice = max(non_empty_slices, key=lambda s: float(s["depth_y"])) if non_empty_slices else None

    return {
        "ok": True,
        "source": src_path,
        "verts": int(len(V_raw)),
        "tris": int(len(F_raw)) if F_raw is not None else 0,
        "n_slices": k_slices,
        "ref_center_x": round(ref_cx, 2),
        "bbox_min": [round(x_min_all, 2), round(y_min_all, 2), round(z_min_all, 2)],
        "bbox_max": [round(x_max_all, 2), round(y_max_all, 2), round(z_max_all, 2)],
        "span_x": round(span_x, 2),
        "span_y": round(span_y, 2),
        "span_z": round(span_z, 2),
        "height_ph": height_ph,
        "extents": {
            "x_min": round(x_min_all, 2),
            "x_max": round(x_max_all, 2),
            "y_min": round(y_min_all, 2),
            "y_max": round(y_max_all, 2),
            "z_min": round(z_min_all, 2),
            "z_max": round(z_max_all, 2),
            "span_x": round(span_x, 2),
            "span_y": round(span_y, 2),
            "span_z": round(span_z, 2),
            "height_ph": height_ph,
        },
        "widest_slice_z": widest_slice["z_mid"] if widest_slice else None,
        "deepest_slice_z": deepest_slice["z_mid"] if deepest_slice else None,
        "slices": slices,
        "swatches": swatches,
    }


__all__ = [
    "TRELLIS_SPACE_ID",
    "SIX_VIEWS",
    "discover_trellis_runtime",
    "generate_trellis2_glb",
    "glb_to_raw_npz",
    "extract_raw_slice_landmarks",
    "drop_floating_crumbs",
    "strip_trellis_limbs_and_crumbs",
    "_smooth_material_teeth",
    "_cleanup_small_material_islands",
    "_merge_shadow_clusters",
    "_default_focal_importance",
    "taubin_fair_outside_focal",
    "tidy_snap_safe",
    "reduce_and_paint_osrs_crisp",
    "render_six_view_overlay",
]
