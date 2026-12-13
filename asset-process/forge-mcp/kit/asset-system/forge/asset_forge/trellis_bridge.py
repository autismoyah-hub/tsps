"""Single-Provider TRELLIS.2-4B ZeroGPU Bridge with Trusted Concept Ledger Upload Gate (Tool #40).

Strict AGENTS.md Rules 6 & 7 enforcement:
  - Single 3D provider ONLY (`microsoft/TRELLIS.2` 1024-res HF PRO ZeroGPU, `$0.00`); zero fallback provider.
  - Before ANY network call, hashes the exact bytes to upload and verifies them against the trusted
    HMAC-chained Concept Ledger (`_provenance/concept-ledger.jsonl`), rejecting fabricated receipts,
    substituted image bytes, and any local cache reference supplied as output.
  - On a blank PC without HF credentials or `gradio_client`, returns `{"ok": None, "status": "needs_trellis_provider"}`.
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from .paths import get_teacher_fable_root, is_strict_isolation
from .provenance import sha256_file, verify_concept_receipt_for_upload
from .workflow import utc_now

SPACE_ID = "microsoft/TRELLIS.2"

_TRELLIS_SUBPROC = r'''
import json, pathlib, shutil, sys, time
from gradio_client import Client, handle_file

cfg = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
src = pathlib.Path(cfg["concept_png"])
out = pathlib.Path(cfg["out_glb"])
token = pathlib.Path(cfg["hf_token_path"]).read_text(encoding="utf-8").strip()

t0 = time.time()
client = Client(cfg["space"], token=token, verbose=False)
client.predict(api_name="/start_session")
pre = client.predict(input=handle_file(str(src)), api_name="/preprocess_image")
pre_path = pre.get("path") if isinstance(pre, dict) else pre
pre_dst = out.with_name(out.stem + "_preprocessed" + pathlib.Path(pre_path).suffix)
out.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(pre_path, pre_dst)

res = client.predict(
    image=handle_file(pre_path),
    seed=int(cfg["seed"]),
    resolution=str(cfg["resolution"]),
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
    texture_size=int(cfg["texture_size"]),
    api_name="/generate_glb",
)
glb = res[0] if isinstance(res, (list, tuple)) else res
if isinstance(glb, dict):
    glb = glb.get("value") or glb.get("path")
shutil.copy2(glb, out)
print("TRELLIS_OK:" + json.dumps({"out_glb": str(out), "preprocessed": str(pre_dst), "seconds": round(time.time() - t0, 1)}))
'''


def _declared_file(value: str) -> Path | None:
    p = Path(value)
    if is_strict_isolation() and not p.is_absolute():
        return None
    return p if p.is_file() else None


def _find_trellis_python() -> Path | None:
    env = os.environ.get("OSRS_TRELLIS_PYTHON") or os.environ.get("OSRS_HF_VENV_PYTHON")
    if env:
        return _declared_file(env)
    if is_strict_isolation():
        return None
    tf = get_teacher_fable_root()
    if tf:
        cand = tf / ".venv-3d" / "Scripts" / "python.exe"
        if cand.is_file():
            return cand
    return None


def _find_hf_token_path() -> Path | None:
    env = os.environ.get("OSRS_HF_TOKEN_FILE")
    if env:
        return _declared_file(env)
    if is_strict_isolation():
        return None
    p = Path.home() / ".cache" / "huggingface" / "token"
    return p if p.is_file() else None


def generate_trellis2_glb(
    concept_png: str | Path,
    out_glb: str | Path,
    *,
    ledger_path: str | Path,
    key_path: str | Path | None = None,
    seed: int = 42,
    resolution: str = "1024",
    decimation_target: int = 100000,
    texture_size: int = 1024,
    allow_paid_hf_gpu: bool = False,
    spend_cap_usd: float = 0.0,
    retry_slate_bg: bool = True,
) -> dict[str, Any]:
    """Upload ONLY an HMAC-verified original concept PNG to `microsoft/TRELLIS.2` and save the raw GLB + receipt.

    Enforces Rule 6 (HMAC concept ledger verification BEFORE network I/O) and Rule 7 (ZeroGPU default
    `$0.00`; paid HF GPU spaces require explicit `allow_paid_hf_gpu=True` and `spend_cap_usd > 0`,
    zero fallback provider).
    """
    if allow_paid_hf_gpu and spend_cap_usd <= 0.0:
        return {
            "ok": False,
            "status": "cost_cap_rejected",
            "error": "allow_paid_hf_gpu=True requires a positive spend_cap_usd dry-run authorization.",
        }
    # 1. HARD RULE 6 GATE: verify exact upload bytes against trusted Concept Ledger BEFORE any provider check or network I/O!
    check = verify_concept_receipt_for_upload(concept_png, ledger_path, key_path=key_path)
    if not check.get("ok"):
        return {
            "ok": False,
            "status": "receipt_rejected",
            "error": check.get("error", "Concept receipt verification failed."),
        }

    py3d = _find_trellis_python()
    tok = _find_hf_token_path()
    if py3d is None or tok is None:
        return {
            "ok": None,
            "status": "needs_trellis_provider",
            "reason": "TRELLIS.2 client python (.venv-3d) or HF PRO token not available in this environment.",
            "receipt_verified": True,
            "upload_sha256": check["upload_sha256"],
        }

    dst = Path(out_glb)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="forge-trellis-") as folder:
        cfg_p = Path(folder) / "job.json"
        sc_p = Path(folder) / "generate.py"
        cfg_p.write_text(json.dumps({
            "space": SPACE_ID,
            "concept_png": str(Path(concept_png).resolve()),
            "out_glb": str(dst.resolve()),
            "hf_token_path": str(tok.resolve()),
            "seed": int(seed),
            "resolution": str(resolution),
            "decimation_target": int(decimation_target),
            "texture_size": int(texture_size),
        }), encoding="utf-8")
        sc_p.write_text(_TRELLIS_SUBPROC, encoding="utf-8")
        t0 = time.time()
        proc = subprocess.run([str(py3d), str(sc_p), str(cfg_p)], capture_output=True, text=True, timeout=420)
    if proc.returncode != 0 or not dst.is_file():
        return {
            "ok": False,
            "status": "trellis_error",
            "error": "TRELLIS.2 generation failed (zero fallback provider per Rule 7).",
            "returncode": proc.returncode,
        }

    glb_sha = sha256_file(dst)
    receipt = {
        "ok": True,
        "status": "generated",
        "space": SPACE_ID,
        "seed": int(seed),
        "resolution": str(resolution),
        "decimation_target": int(decimation_target),
        "texture_size": int(texture_size),
        "uploaded": str(Path(concept_png).resolve()),
        "uploaded_sha256": check["upload_sha256"],
        "ledger_build_id": check.get("build_id"),
        "ledger_invocation_id": check.get("invocation_id"),
        "out_glb": str(dst.resolve()),
        "glb_sha256": glb_sha,
        "glb_bytes": dst.stat().st_size,
        "seconds": round(time.time() - t0, 1),
        "generated_at": utc_now(),
    }
    dst.with_suffix(".trellis-receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    return receipt


_RAW_GLB_4VIEW_BLENDER = r"""
import bpy, math, sys
from mathutils import Vector

glb_path, out_png = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb_path)
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
if not objs:
    raise RuntimeError('No mesh objects in GLB')

mn = Vector((1e9, 1e9, 1e9))
mx = Vector((-1e9, -1e9, -1e9))
for o in objs:
    for corner in o.bound_box:
        w = o.matrix_world @ Vector(corner)
        for i in range(3):
            mn[i] = min(mn[i], w[i])
            mx[i] = max(mx[i], w[i])
center = 0.5 * (mn + mx)
span = max((mx - mn).length, 1e-4)

scn = bpy.context.scene
scn.render.engine = 'BLENDER_WORKBENCH'
scn.display.shading.light = 'STUDIO'
scn.display.shading.color_type = 'TEXTURE'
scn.world = bpy.data.worlds.new('W')
scn.world.color = (0.18, 0.20, 0.23)
scn.render.resolution_x = 512
scn.render.resolution_y = 512
scn.render.image_settings.file_format = 'PNG'

cam_data = bpy.data.cameras.new('Cam')
cam_data.lens = 55.0
cam = bpy.data.objects.new('Cam', cam_data)
scn.collection.objects.link(cam)
scn.camera = cam

views = [
    ('front', 0.0, 12.0),
    ('front34', 38.0, 14.0),
    ('side', 90.0, 12.0),
    ('rear', 180.0, 14.0),
]
dist = span * 1.45
out_paths = []
for vname, yaw_deg, pitch_deg in views:
    yr = math.radians(yaw_deg)
    pr = math.radians(pitch_deg)
    offset = Vector((math.sin(yr) * math.cos(pr), -math.cos(yr) * math.cos(pr), math.sin(pr))) * dist
    cam.location = center + offset
    direction = center - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    p = out_png.replace('.png', f'_{vname}.png')
    scn.render.filepath = p
    bpy.ops.render.render(write_still=True)
    out_paths.append(p)
print('RAW_4VIEW_OK:' + '|'.join(out_paths))
"""

RAW_GLB_FAIL_CRITERIA = (
    "double_walled_shell_voids",
    "fused_limbs_or_weapon_blobs",
    "missing_or_melted_face_or_crown",
    "floating_debris_over_3pct_volume",
    "broken_silhouette_vs_concept",
)


def inspect_raw_glb_4view(glb_path: str | Path, out_sheet_png: str | Path) -> dict[str, Any]:
    """Render a 4-view (Front / 3/4 / Side / Rear) inspection sheet of a raw TRELLIS.2 GLB before OSRS conversion."""
    from . import paths as _paths

    glb = Path(glb_path)
    if not glb.is_file():
        return {"ok": False, "status": "missing_glb", "glb_path": str(glb)}
    bl = _paths.get_blender_exe()
    if not bl:
        return {"ok": None, "status": "needs_blender", "fail_criteria": list(RAW_GLB_FAIL_CRITERIA)}
    out_p = Path(out_sheet_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    sc = out_p.with_suffix(".raw4v.py")
    sc.write_text(_RAW_GLB_4VIEW_BLENDER, encoding="utf-8")
    try:
        proc = subprocess.run(
            [str(bl), "-b", "--factory-startup", "--python-use-system-env", "--python-exit-code", "1", "-P", str(sc), "--", str(glb.resolve()), str(out_p.resolve())],
            capture_output=True,
            text=True,
            timeout=180,
            env=_paths.get_blender_env(),
        )
    finally:
        sc.unlink(missing_ok=True)
    if proc.returncode != 0:
        return {"ok": False, "status": "blender_4view_error", "stderr": proc.stderr[-1200:]}
    from PIL import Image, ImageDraw

    panels = [out_p.with_name(out_p.stem + f"_{v}.png") for v in ("front", "front34", "side", "rear")]
    sheet = Image.new("RGB", (512 * 4 + 30, 550), (24, 26, 30))
    draw = ImageDraw.Draw(sheet)
    for i, (lbl, pp) in enumerate(zip(("Front", "Front 3/4", "Side", "Rear"), panels)):
        if pp.is_file():
            with Image.open(pp) as im:
                sheet.paste(im.convert("RGB").resize((512, 512)), (6 + i * 518, 30))
            draw.text((12 + i * 518, 8), f"Raw GLB — {lbl}", fill=(235, 226, 205))
            pp.unlink(missing_ok=True)
    sheet.save(out_p)
    return {
        "ok": True,
        "status": "ready_for_visual_audit",
        "sheet_png": str(out_p),
        "sheet_sha256": sha256_file(out_p),
        "fail_criteria": list(RAW_GLB_FAIL_CRITERIA),
    }
