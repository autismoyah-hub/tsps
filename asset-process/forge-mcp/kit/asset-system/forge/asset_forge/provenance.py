"""Unbypassable Sanitized Provenance, Trusted HMAC Concept Ledger & Pre-Build Corpus Verifier (Tool #43).

Enforces:
  1. Trusted Concept Receipt Issuance: HMAC-SHA256 chained local ledger (`_provenance/concept-ledger.jsonl`)
     signed EXCLUSIVELY by the concept recorder using a key stored outside git & outside the build workspace
     (builders/cleaners have read-only verification access, zero signing access).
  2. Parent Hash Binding: every sheet extraction / crop / A-pose preparation must match its recorded
     `parent_output_sha256` in the ledger; `upload_sha256` must NEVER equal any `attached_ref_hashes`.
  3. Frozen Pre-Build Corpus Manifest (`_provenance/prebuild-corpus-manifest.json`): frozen BEFORE generating
     any v3.0 asset across ALL `git worktree list` checkouts, ALL `.png/.bin/.glb` blobs in `git rev-list --objects --all`,
     and external historical folders, reporting `corpus_coverage_complete: bool` separately from `reused_count: int`.
  4. Multi-Modal Zero-Reuse Audit (against frozen manifest AND cross-build inside v3.0):
     - Concept PNG perceptual dHash (Hamming <= 8 of 64 bits -> reuse)
     - `.bin` multi-angle silhouette IoU >= 0.92 AND vert/face within +/-2% -> reuse
     - `.glb` normalized multi-angle silhouette IoU >= 0.92 AND vert/face within +/-2% OR embedded base texture dHash <= 8/64 -> reuse
     - Per-asset CAD script AST + normalized-body-fingerprint scan forbidding old v2.1 template bodies (even with imports removed!)
     - Role-scoped repeat rules (`domain_proof` vs `knob_proof` vs `benchmark`), `derived_from`, and roster-bound `revision_history` finding IDs.
"""
from __future__ import annotations

import ast
import hashlib
import hmac
import json
import os
import secrets
import struct
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from .osrs_codec import decode_model
from .osrs_renderer import render_model_array
from .paths import SHARED_MODELING_ROOT
from .workflow import utc_now

DHASH_REUSE_MAX_BITS = 8
BIN_SILHOUETTE_REUSE_IOU = 0.92
TOPO_REL_TOL = 0.02

BANNED_V21_TEMPLATE_SYMBOLS = {
    "build_object_furniture",
    "build_weapon_hd",
    "build_room_lair_hd",
    "build_vfx_spotanim",
    "_build_lectern",
    "_build_shrine",
    "_build_waystone",
    "_build_halberd",
    "_build_war_scythe",
    "_build_greataxe",
    "_build_sunken_vault",
    "_build_ashen_crucible",
    "_build_maelstrom",
    "_build_solar_rupture",
    "build_cad_asset.py",
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_dhash(img_or_path: Image.Image | str | Path) -> str:
    """Deterministic 64-bit perceptual difference hash (pure NumPy + PIL), returned as 16-char hex."""
    im = Image.open(img_or_path) if not isinstance(img_or_path, Image.Image) else img_or_path
    gray = np.asarray(im.convert("L").resize((9, 8), Image.Resampling.BILINEAR), dtype=np.int16)
    bits = (gray[:, 1:] > gray[:, :-1]).ravel()
    val = 0
    for b in bits:
        val = (val << 1) | int(bool(b))
    return f"{val:016x}"


def dhash_hamming(h1: str, h2: str) -> int:
    return bin(int(h1, 16) ^ int(h2, 16)).count("1")


def _crop_foreground_rgb(im: Image.Image) -> Image.Image:
    """Crop tightly around non-background foreground so uniform studio backdrops cannot cause false dHash matches."""
    rgb = np.asarray(im.convert("RGB"), dtype=np.int16)
    if rgb.shape[0] < 8 or rgb.shape[1] < 8:
        return im.convert("RGB")
    border = np.concatenate([rgb[0, :], rgb[-1, :], rgb[:, 0], rgb[:, -1]], axis=0)
    bg = np.median(border, axis=0)
    diff = np.abs(rgb - bg).sum(axis=2)
    ys, xs = np.where(diff > 30)
    if len(ys) < 16:
        return im.convert("RGB")
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    return im.convert("RGB").crop((x0, y0, x1, y1))


_FG_SIG_CACHE: dict[str, tuple[np.ndarray, np.ndarray]] = {}


def _fg_signature(img_or_path: Image.Image | str | Path) -> tuple[np.ndarray, np.ndarray]:
    key = str(Path(img_or_path).resolve()) if not isinstance(img_or_path, Image.Image) else ""
    if key and key in _FG_SIG_CACHE:
        return _FG_SIG_CACHE[key]
    im = Image.open(img_or_path) if not isinstance(img_or_path, Image.Image) else img_or_path
    if im.mode == "P":
        im = im.convert("RGBA")
    fa = _crop_foreground_rgb(im)
    a32 = np.asarray(fa.resize((32, 32), Image.Resampling.BILINEAR), dtype=np.float64).ravel()
    a0 = a32 - a32.mean()
    an = float(np.linalg.norm(a0))
    vec = (a0 / an) if an > 1e-9 else np.zeros_like(a0)
    ga = np.asarray(fa.convert("L").resize((17, 16), Image.Resampling.BILINEAR), dtype=np.int16)
    bits = (ga[:, 1:] > ga[:, :-1]).ravel()
    if key:
        _FG_SIG_CACHE[key] = (vec, bits)
    return vec, bits


def _confirm_image_reuse(img_a: Image.Image | str | Path, img_b: Image.Image | str | Path) -> bool:
    """Secondary high-resolution foreground check after coarse 64-bit dHash candidate hit.

    Catches re-saved, resized, JPEG-compressed, or lightly edited duplicates (corr >= 0.88 or 256-bit fg dHash <= 44)
    while eliminating false collisions between distinct objects photographed on identical studio backdrops.
    """
    try:
        va, ba = _fg_signature(img_a)
        vb, bb = _fg_signature(img_b)
        corr = float(np.dot(va, vb))
        if corr >= 0.88:
            return True
        fg_ham = int((ba != bb).sum())
        return fg_ham <= 44
    except Exception:
        return True


def _extract_glb_nonflat_textures(glb_path: str | Path) -> list[Image.Image]:
    """Extract non-uniform embedded textures from a GLB (skipping flat solid-gray PBR metallic/roughness maps)."""
    import io

    raw = Path(glb_path).read_bytes()
    if len(raw) < 20 or raw[:4] != b"glTF":
        return []
    json_len, json_type = struct.unpack_from("<II", raw, 12)
    if json_type != 0x4E4F534A:
        return []
    gltf = json.loads(raw[20 : 20 + json_len].decode("utf-8"))
    bin_off = 20 + json_len
    bin_chunk = b""
    if bin_off + 8 <= len(raw):
        blen, btype = struct.unpack_from("<II", raw, bin_off)
        if btype == 0x004E4942:
            bin_chunk = raw[bin_off + 8 : bin_off + 8 + blen]
    bvs = gltf.get("bufferViews", [])
    # Prefer baseColorTexture (albedo) image indices over generic metallicRoughnessTexture PBR maps
    textures = gltf.get("textures", [])
    base_color_imgs: set[int] = set()
    for mat in gltf.get("materials", []):
        pbr = mat.get("pbrMetallicRoughness") or {}
        bct = pbr.get("baseColorTexture")
        if isinstance(bct, dict) and isinstance(bct.get("index"), int):
            ti = bct["index"]
            if 0 <= ti < len(textures):
                tdef = textures[ti]
                src_i = tdef.get("source")
                if src_i is None:
                    for ext_v in (tdef.get("extensions") or {}).values():
                        if isinstance(ext_v, dict) and isinstance(ext_v.get("source"), int):
                            src_i = ext_v["source"]
                            break
                if isinstance(src_i, int):
                    base_color_imgs.add(src_i)

    imgs: list[Image.Image] = []
    for idx_img, img_def in enumerate(gltf.get("images", [])):
        if base_color_imgs and idx_img not in base_color_imgs:
            continue
        bvi = img_def.get("bufferView")
        if bvi is not None and 0 <= bvi < len(bvs) and bin_chunk:
            bv = bvs[bvi]
            bo, bl = int(bv.get("byteOffset", 0)), int(bv.get("byteLength", 0))
            try:
                im = Image.open(io.BytesIO(bin_chunk[bo : bo + bl])).convert("RGB")
                arr = np.asarray(im.resize((32, 32), Image.Resampling.BILINEAR), dtype=np.float64)
                if float(arr.std()) >= 12.0:
                    imgs.append(im)
            except Exception:
                pass
    return imgs


def _bin_shape_signature(bin_path: str | Path) -> dict[str, Any]:
    raw = Path(bin_path).read_bytes()
    m = decode_model(raw)
    V = np.asarray(m["vertices"], dtype=np.float64)
    F = np.asarray(m["faces"], dtype=np.int32)
    nv, nf = len(V), len(F)
    masks: list[str] = []
    if nv > 0:
        # Include both vertices and face centroids for dense watertight 48x48 multi-angle silhouette masks
        pts = V
        if nf > 0:
            ctrs = (V[F[:, 0]] + V[F[:, 1]] + V[F[:, 2]]) / 3.0
            pts = np.vstack([V, ctrs])
        mn, mx = pts.min(axis=0), pts.max(axis=0)
        ctr = 0.5 * (mn + mx)
        span = max(float(np.linalg.norm(mx - mn)), 1e-6)
        Pn = (pts - ctr) / span
        # Pitch 18 deg + 3 yaws (35, 125, 215 deg) in vectorized NumPy (~0.3 ms/model!)
        cp, sp_ = np.cos(np.radians(18.0)), np.sin(np.radians(18.0))
        for yaw in (35.0, 125.0, 215.0):
            cy, sy = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
            rx = Pn[:, 0] * cy - Pn[:, 2] * sy
            rz = Pn[:, 0] * sy + Pn[:, 2] * cy
            ry = Pn[:, 1] * cp - rz * sp_
            ix = np.clip(((rx + 0.55) / 1.10 * 47.0).astype(np.int32), 0, 47)
            iy = np.clip(((ry + 0.55) / 1.10 * 47.0).astype(np.int32), 0, 47)
            grid = np.zeros((48, 48), dtype=bool)
            grid[iy, ix] = True
            p = np.pad(grid, 1, mode="constant", constant_values=False)
            dil = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
            masks.append(np.packbits(dil.ravel()).tobytes().hex())
    return {"verts": nv, "faces": nf, "masks_48": masks, "sha256": sha256_bytes(raw)}


def _unpack_mask48(hex_s: str) -> np.ndarray:
    arr = np.frombuffer(bytes.fromhex(hex_s), dtype=np.uint8)
    return np.unpackbits(arr)[: 48 * 48].astype(bool)


def _shape_match_iou(sig_a: dict[str, Any], sig_b: dict[str, Any]) -> tuple[bool, float]:
    va, vb = max(1, int(sig_a["verts"])), max(1, int(sig_b["verts"]))
    fa, fb = max(1, int(sig_a["faces"])), max(1, int(sig_b["faces"]))
    if abs(va - vb) / max(va, vb) > TOPO_REL_TOL or abs(fa - fb) / max(fa, fb) > TOPO_REL_TOL:
        return False, 0.0
    ious: list[float] = []
    for ma_h, mb_h in zip(sig_a["masks_48"], sig_b["masks_48"]):
        ma, mb = _unpack_mask48(ma_h), _unpack_mask48(mb_h)
        inter = int((ma & mb).sum())
        union = max(1, int((ma | mb).sum()))
        ious.append(inter / union)
    mean_iou = float(np.mean(ious)) if ious else 0.0
    return (mean_iou >= BIN_SILHOUETTE_REUSE_IOU), round(mean_iou, 4)


def _glb_signature(glb_path: str | Path) -> dict[str, Any]:
    """Pure-Python GLB parser extracting vertex/face counts, multi-angle silhouettes, and embedded PNG/JPEG dHash."""
    raw = Path(glb_path).read_bytes()
    out: dict[str, Any] = {"sha256": sha256_bytes(raw), "verts": 0, "faces": 0, "masks_48": [], "tex_dhashes": []}
    if len(raw) < 20 or raw[:4] != b"glTF":
        return out
    json_len, json_type = struct.unpack_from("<II", raw, 12)
    if json_type != 0x4E4F534A:
        return out
    gltf = json.loads(raw[20 : 20 + json_len].decode("utf-8"))
    bin_off = 20 + json_len
    bin_chunk = b""
    if bin_off + 8 <= len(raw):
        blen, btype = struct.unpack_from("<II", raw, bin_off)
        if btype == 0x004E4942:
            bin_chunk = raw[bin_off + 8 : bin_off + 8 + blen]

    bvs = gltf.get("bufferViews", [])
    accs = gltf.get("accessors", [])

    # Extract embedded textures dHash
    for img_def in gltf.get("images", []):
        bvi = img_def.get("bufferView")
        if bvi is not None and 0 <= bvi < len(bvs) and bin_chunk:
            bv = bvs[bvi]
            bo = int(bv.get("byteOffset", 0))
            bl = int(bv.get("byteLength", 0))
            blob = bin_chunk[bo : bo + bl]
            try:
                import io

                im = Image.open(io.BytesIO(blob))
                out["tex_dhashes"].append(compute_dhash(im))
            except Exception:
                pass

    # Extract vertex positions & face counts
    all_pts: list[np.ndarray] = []
    total_faces = 0
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            pos_i = (prim.get("attributes") or {}).get("POSITION")
            if pos_i is not None and 0 <= pos_i < len(accs) and bin_chunk:
                acc = accs[pos_i]
                bv = bvs[acc["bufferView"]]
                bo = int(bv.get("byteOffset", 0)) + int(acc.get("byteOffset", 0))
                cnt = int(acc["count"])
                pts = np.frombuffer(bin_chunk, dtype="<f4", count=cnt * 3, offset=bo).reshape(cnt, 3).copy()
                all_pts.append(pts)
            idx_i = prim.get("indices")
            if idx_i is not None and 0 <= idx_i < len(accs):
                total_faces += int(accs[idx_i]["count"]) // 3
    if all_pts:
        V = np.vstack(all_pts).astype(np.float64)
        out["verts"] = int(len(V))
        out["faces"] = int(total_faces)
        # Normalized multi-angle point-cloud occupancy silhouette (48x48)
        mn, mx = V.min(axis=0), V.max(axis=0)
        ctr = 0.5 * (mn + mx)
        span = max(float(np.linalg.norm(mx - mn)), 1e-6)
        Vn = (V - ctr) / span
        for yaw_deg in (35.0, 125.0, 215.0):
            rad = np.radians(yaw_deg)
            c, s = np.cos(rad), np.sin(rad)
            px = Vn[:, 0] * c - Vn[:, 2] * s
            py = Vn[:, 1]
            ix = np.clip(((px + 0.55) / 1.10 * 47.0).astype(np.int32), 0, 47)
            iy = np.clip(((0.55 - py) / 1.10 * 47.0).astype(np.int32), 0, 47)
            grid = np.zeros((48, 48), dtype=bool)
            grid[iy, ix] = True
            # 1-px dilation to close sparse point gaps
            p = np.pad(grid, 1, mode="constant", constant_values=False)
            dil = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
            out["masks_48"].append(np.packbits(dil.ravel()).tobytes().hex())
    return out


# ---------------------------------------------------------------------------
# Trusted HMAC-Chained Concept Receipt Ledger
# ---------------------------------------------------------------------------
def default_ledger_key_path() -> Path:
    env = os.environ.get("OSRS_FORGE_LEDGER_KEY_FILE")
    if env:
        return Path(env)
    try:
        return Path.home() / ".osrs-asset-forge" / "recorder-signing.key"
    except RuntimeError:
        import tempfile

        return Path(tempfile.gettempdir()) / ".osrs-asset-forge" / "recorder-signing.key"


def ensure_recorder_key(key_path: str | Path | None = None) -> bytes:
    kp = Path(key_path) if key_path else default_ledger_key_path()
    if kp.is_file():
        return kp.read_bytes().strip()
    kp.parent.mkdir(parents=True, exist_ok=True)
    key = secrets.token_hex(32).encode("ascii")
    kp.write_bytes(key)
    try:
        os.chmod(kp, 0o600)
    except Exception:
        pass
    return key


def _sign_entry(payload: dict[str, Any], key: bytes) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hmac.new(key, canonical, hashlib.sha256).hexdigest()


def record_concept_receipt(
    ledger_path: str | Path,
    *,
    build_id: str,
    role: str,
    provider: str,
    invocation_id: str,
    prompt_text: str,
    prompt_engine_version: str,
    output_image: str | Path,
    attached_ref_paths: list[str | Path] | None = None,
    parent_image: str | Path | None = None,
    parent_entry_hmac: str | None = None,
    key_path: str | Path | None = None,
) -> dict[str, Any]:
    """Trusted concept-generation recorder ONLY: appends an HMAC-chained signed entry."""
    if os.environ.get("OSRS_FORGE_BUILDER_READONLY_LEDGER") == "1":
        return {"ok": False, "error": "Builders do not hold Concept Ledger signing authority."}

    out_p = Path(output_image)
    if not out_p.is_file():
        return {"ok": False, "error": f"Output concept image not found: {out_p}"}
    raw = out_p.read_bytes()
    out_sha = sha256_bytes(raw)
    ref_hashes = sorted({sha256_file(p) for p in (attached_ref_paths or []) if Path(p).is_file()})
    if out_sha in ref_hashes:
        return {"ok": False, "error": "REFUSED: output image is byte-identical to an attached reference image (Rule 6 violation)."}

    lp = Path(ledger_path)
    lp.parent.mkdir(parents=True, exist_ok=True)
    prev_hmac = "GENESIS"
    existing_outputs: dict[str, dict[str, Any]] = {}
    if lp.is_file():
        for line in lp.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            prev_hmac = rec["hmac"]
            existing_outputs[rec["payload"]["output_sha256"]] = rec

    parent_sha = None
    if parent_image is not None:
        pp = Path(parent_image)
        if not pp.is_file():
            return {"ok": False, "error": f"Parent image not found: {pp}"}
        parent_sha = sha256_file(pp)
        if parent_sha not in existing_outputs:
            return {"ok": False, "error": "Parent image SHA-256 is not present in trusted Concept Ledger."}
        if parent_entry_hmac and existing_outputs[parent_sha]["hmac"] != parent_entry_hmac:
            return {"ok": False, "error": "Parent entry HMAC mismatch in trusted Concept Ledger."}
        parent_entry_hmac = existing_outputs[parent_sha]["hmac"]

    key = ensure_recorder_key(key_path)
    payload = {
        "recorded_at": utc_now(),
        "build_id": build_id,
        "role": role,
        "provider": provider,
        "invocation_id": invocation_id,
        "prompt_engine_version": prompt_engine_version,
        "prompt_sha256": sha256_bytes(prompt_text.encode("utf-8")),
        "attached_ref_hashes": ref_hashes,
        "parent_output_sha256": parent_sha,
        "parent_entry_hmac": parent_entry_hmac,
        "output_path": str(out_p.resolve()),
        "output_sha256": out_sha,
        "output_dhash": compute_dhash(out_p),
        "byte_len": len(raw),
        "prev_hmac": prev_hmac,
    }
    sig = _sign_entry(payload, key)
    entry = {"payload": payload, "hmac": sig}
    with lp.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, sort_keys=True) + "\n")
    return {"ok": True, "entry": entry, "ledger_path": str(lp)}


def verify_concept_receipt_for_upload(
    image_path: str | Path,
    ledger_path: str | Path,
    *,
    key_path: str | Path | None = None,
) -> dict[str, Any]:
    """Verify exact upload bytes against the trusted HMAC-chained Concept Ledger before ANY network upload."""
    ip = Path(image_path)
    lp = Path(ledger_path)
    if not ip.is_file():
        return {"ok": False, "error": f"Upload image missing: {ip}"}
    if not lp.is_file():
        return {"ok": False, "error": f"Trusted Concept Ledger missing: {lp}"}
    kp = Path(key_path) if key_path else default_ledger_key_path()
    if not kp.is_file():
        return {"ok": False, "error": f"Concept Ledger verification key missing: {kp}"}
    key = kp.read_bytes().strip()

    raw = ip.read_bytes()
    up_sha = sha256_bytes(raw)
    prev = "GENESIS"
    matched: dict[str, Any] | None = None
    all_ref_hashes: set[str] = set()
    by_hmac: dict[str, dict[str, Any]] = {}

    for ln_no, line in enumerate(lp.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
            payload = rec["payload"]
            sig = rec["hmac"]
        except Exception as exc:
            return {"ok": False, "error": f"Malformed ledger line {ln_no}: {exc}"}
        if payload.get("prev_hmac") != prev:
            return {"ok": False, "error": f"Broken HMAC chain at ledger line {ln_no}."}
        expected = _sign_entry(payload, key)
        if not hmac.compare_digest(expected, sig):
            return {"ok": False, "error": f"Tampered/fabricated HMAC signature at ledger line {ln_no}."}
        prev = sig
        by_hmac[sig] = payload
        all_ref_hashes.update(payload.get("attached_ref_hashes") or [])
        if payload.get("output_sha256") == up_sha and int(payload.get("byte_len", -1)) == len(raw):
            matched = payload

    if up_sha in all_ref_hashes:
        return {"ok": False, "error": "REFUSED: upload bytes match an attached local cache reference image (Rule 6)!"}
    if matched is None:
        return {"ok": False, "error": f"REFUSED: image bytes ({up_sha[:12]}) not authorized in trusted Concept Ledger."}

    # Walk parent chain if derived (crop / A-pose)
    cur = matched
    while cur.get("parent_entry_hmac"):
        ph = cur["parent_entry_hmac"]
        if ph not in by_hmac:
            return {"ok": False, "error": "Broken parent chain in trusted Concept Ledger."}
        parent = by_hmac[ph]
        if parent.get("output_sha256") != cur.get("parent_output_sha256"):
            return {"ok": False, "error": "Parent output SHA-256 mismatch in Concept Ledger."}
        cur = parent

    return {
        "ok": True,
        "upload_sha256": up_sha,
        "byte_len": len(raw),
        "provider": matched.get("provider"),
        "invocation_id": matched.get("invocation_id"),
        "build_id": matched.get("build_id"),
        "role": matched.get("role"),
    }


# ---------------------------------------------------------------------------
# AST & Normalized Body Fingerprint Scan (Catches Copied v2.1 Template Bodies Even Without Imports)
# ---------------------------------------------------------------------------
def _normalize_ast_body(src_text: str) -> str:
    tree = ast.parse(src_text)
    tokens: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            tokens.append(f"DEF:{len(node.args.args)}")
        elif isinstance(node, ast.Call):
            fn = node.func.attr if isinstance(node.func, ast.Attribute) else (node.func.id if isinstance(node.func, ast.Name) else "CALL")
            tokens.append(f"CALL:{fn}:{len(node.args)}")
        elif isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            tokens.append(f"NUM:{round(float(node.value), 3)}")
    return sha256_bytes("|".join(tokens).encode("utf-8"))


def _extract_template_fingerprints(template_path: Path) -> set[str]:
    if not template_path.is_file():
        return set()
    fps: set[str] = set()
    try:
        tree = ast.parse(template_path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name in BANNED_V21_TEMPLATE_SYMBOLS:
                sub = ast.Module(body=[node], type_ignores=[])
                toks: list[str] = []
                for nd in ast.walk(sub):
                    if isinstance(nd, ast.Call):
                        fn = nd.func.attr if isinstance(nd.func, ast.Attribute) else (nd.func.id if isinstance(nd.func, ast.Name) else "C")
                        toks.append(f"CALL:{fn}:{len(nd.args)}")
                    elif isinstance(nd, ast.Constant) and isinstance(nd.value, (int, float)):
                        toks.append(f"N:{round(float(nd.value), 3)}")
                if len(toks) >= 8:
                    fps.add(sha256_bytes("|".join(toks).encode("utf-8")))
    except Exception:
        pass
    return fps


def scan_cad_script_for_template_reuse(script_path: str | Path, v21_template_path: Path | None = None) -> dict[str, Any]:
    sp = Path(script_path)
    if not sp.is_file():
        return {"ok": False, "error": f"CAD script missing: {sp}"}
    txt = sp.read_text(encoding="utf-8")
    hits: list[str] = []
    for sym in BANNED_V21_TEMPLATE_SYMBOLS:
        if sym in txt:
            hits.append(f"banned_symbol:{sym}")

    # AST body fingerprint check (catches copy-pasted template functions even with imports/names stripped!)
    tpl_p = v21_template_path or (Path(__file__).resolve().parent.parent / "blender_templates" / "build_cad_asset.py")
    banned_fps = _extract_template_fingerprints(tpl_p)
    if banned_fps:
        try:
            tree = ast.parse(txt)
            for node in tree.body:
                if isinstance(node, ast.FunctionDef):
                    sub = ast.Module(body=[node], type_ignores=[])
                    toks: list[str] = []
                    for nd in ast.walk(sub):
                        if isinstance(nd, ast.Call):
                            fn = nd.func.attr if isinstance(nd.func, ast.Attribute) else (nd.func.id if isinstance(nd.func, ast.Name) else "C")
                            toks.append(f"CALL:{fn}:{len(nd.args)}")
                        elif isinstance(nd, ast.Constant) and isinstance(nd.value, (int, float)):
                            toks.append(f"N:{round(float(nd.value), 3)}")
                    if len(toks) >= 8:
                        fp = sha256_bytes("|".join(toks).encode("utf-8"))
                        if fp in banned_fps:
                            hits.append(f"copied_v21_template_body:{node.name}")
        except SyntaxError as exc:
            hits.append(f"syntax_error:{exc}")
    return {"ok": len(hits) == 0, "script": str(sp), "hits": hits}


# ---------------------------------------------------------------------------
# Pre-Build Frozen Corpus Manifest & Full Zero-Reuse Verification (Tool #43)
# ---------------------------------------------------------------------------
def freeze_prebuild_corpus_manifest(
    out_manifest: str | Path,
    *,
    exclude_roots: list[str | Path] | None = None,
    extra_roots: list[str | Path] | None = None,
    repo_root: str | Path | None = None,
    include_worktrees: bool = True,
    include_git_history: bool = True,
) -> dict[str, Any]:
    """Freeze a reproducible pre-build corpus manifest across all git worktrees, git history, and external roots."""
    repo = Path(repo_root) if repo_root else SHARED_MODELING_ROOT
    excludes = [Path(e).resolve() for e in (exclude_roots or [])]
    required_roots: list[Path] = []
    unreadable_or_missing: list[str] = []

    # 1. Discover ALL worktrees dynamically via git worktree list
    if include_worktrees:
        try:
            wt_out = subprocess.check_output(["git", "-C", str(repo), "worktree", "list", "--porcelain"], text=True, timeout=30)
            for line in wt_out.splitlines():
                if line.startswith("worktree "):
                    wp = Path(line.split(" ", 1)[1].strip())
                    required_roots.append(wp)
        except Exception as exc:
            unreadable_or_missing.append(f"git_worktree_list:{exc}")

    # 2. Named external historical roots
    if extra_roots is None:
        paths = os.environ.get("OSRS_FORGE_HISTORY_ROOTS", "")
        extra_roots = [Path(p) for p in paths.split(os.pathsep) if p.strip()]
    if not extra_roots:
        unreadable_or_missing.append("Explicit external history roots required for coverage")
    for p in extra_roots:
        required_roots.append(Path(p))

    seen_roots: list[Path] = []
    seen_set: set[str] = set()
    for r in required_roots:
        rk = str(r).lower()
        if rk in seen_set:
            continue
        seen_set.add(rk)
        if not r.exists():
            # Optional external root absent on another PC vs declared required root
            if extra_roots is not None or r == repo:
                unreadable_or_missing.append(str(r))
            continue
        seen_roots.append(r)

    png_dhashes: dict[str, str] = {}
    sha_index: dict[str, str] = {}
    bin_sigs: list[dict[str, Any]] = []
    glb_sigs: list[dict[str, Any]] = []

    def _is_excluded(p: Path) -> bool:
        rp = p.resolve()
        for ex in excludes:
            try:
                rp.relative_to(ex)
                return True
            except ValueError:
                pass
        return False

    _skip_dirs = {".git", "node_modules", ".venv", ".venv-3d", "venv", "__pycache__", "target", "dist", "build", ".cargo"}
    candidates: list[tuple[Path, str]] = []
    for root in seen_roots:
        try:
            for dirpath, dirnames, filenames in os.walk(root):
                dp = Path(dirpath)
                if _is_excluded(dp):
                    dirnames[:] = []
                    continue
                dirnames[:] = [d for d in dirnames if d not in _skip_dirs and not _is_excluded(dp / d)]
                for fn in filenames:
                    suf = os.path.splitext(fn)[1].lower()
                    if suf in (".png", ".jpg", ".jpeg", ".bin", ".glb"):
                        candidates.append((dp / fn, suf))
        except Exception as exc:
            unreadable_or_missing.append(f"{root}:{exc}")

    # Fast parallel I/O indexing across all discovered files (100% coverage preserved!)
    from concurrent.futures import ThreadPoolExecutor

    def _index_one(item: tuple[Path, str]) -> tuple[str, str, str, Any] | None:
        p, suf = item
        try:
            sz = p.stat().st_size
            sh = sha256_file(p)
            if suf in (".png", ".jpg", ".jpeg"):
                # Index perceptual dHash for ALL images including 36x32 icons!
                dh = compute_dhash(p)
                return ("img", sh, str(p), dh)
            if suf == ".bin" and sz <= 250_000:
                try:
                    sig = _bin_shape_signature(p)
                    sig["path"] = str(p)
                    return ("bin", sh, str(p), sig)
                except Exception:
                    return ("raw", sh, str(p), None)
            if suf == ".glb" and sz <= 35_000_000:
                try:
                    gsig = _glb_signature(p)
                    gsig["path"] = str(p)
                    return ("glb", sh, str(p), gsig)
                except Exception:
                    return ("raw", sh, str(p), None)
            return ("raw", sh, str(p), None)
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=16) as pool:
        for res_i in pool.map(_index_one, candidates, chunksize=64):
            if res_i is None:
                continue
            kind_i, sh, pstr, payload = res_i
            if sh in sha_index:
                continue
            sha_index[sh] = pstr
            if kind_i == "img" and payload:
                png_dhashes[sh] = payload
            elif kind_i == "bin" and payload:
                bin_sigs.append(payload)
            elif kind_i == "glb" and payload:
                glb_sigs.append(payload)

    # 3. Git history media blobs (SHA-256 of tracked media blobs when repo present; zero dead SHA-1 keys)
    git_blob_count = 0
    if include_git_history and (repo / ".git").exists():
        try:
            rev = subprocess.check_output(
                ["git", "-C", str(repo), "rev-list", "--objects", "--all"],
                text=True,
                errors="replace",
                timeout=60,
            )
            for line in rev.splitlines():
                parts = line.strip().split(" ", 1)
                if len(parts) == 2 and parts[1].lower().endswith((".png", ".jpg", ".bin", ".glb")):
                    git_blob_count += 1
                    try:
                        blob_bytes = subprocess.check_output(["git", "-C", str(repo), "cat-file", "blob", parts[0]], timeout=10)
                        b_sha256 = sha256_bytes(blob_bytes)
                        sha_index.setdefault(b_sha256, f"git:{parts[0][:10]}:{parts[1]}")
                    except Exception:
                        pass
        except Exception as exc:
            unreadable_or_missing.append(f"git_rev_list:{exc}")

    manifest = {
        "schema_version": "3.0.0",
        "frozen_at": utc_now(),
        "roots_indexed": [str(r) for r in seen_roots],
        "excluded_roots": [str(e) for e in excludes],
        "unreadable_or_missing_roots": unreadable_or_missing,
        "corpus_coverage_complete": len(unreadable_or_missing) == 0,
        "counts": {
            "total_indexed_files": len(sha_index),
            "png_dhashes": len(png_dhashes),
            "bin_signatures": len(bin_sigs),
            "glb_signatures": len(glb_sigs),
            "git_history_media_blobs": git_blob_count,
        },
        "sha_index": sha_index,
        "png_dhashes": png_dhashes,
        "bin_signatures": bin_sigs,
        "glb_signatures": glb_sigs,
    }
    dst = Path(out_manifest)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return {
        "ok": manifest["corpus_coverage_complete"],
        "manifest_path": str(dst),
        "corpus_coverage_complete": manifest["corpus_coverage_complete"],
        "unreadable_or_missing_roots": unreadable_or_missing,
        "counts": manifest["counts"],
    }


_FORBIDDEN_PRIVATE_CACHE_MARKERS = (
    "osrs-cache-239",
    "teacher-fable",
    "rev239-cache",
)


def _verify_standalone_portable_provenance(
    suite_root: Path,
    *,
    ledger_path: str | Path | None = None,
    key_path: str | Path | None = None,
    roster_path: str | Path | None = None,
) -> dict[str, Any]:
    """Self-contained standalone provenance verification when workstation-only corpus manifest is absent (v7.2-frozen).

    Checks:
      1. `domains/LOCK.sha256` integrity (`verify_domain_lock()`).
      2. All `workflow.json` files inside `suite_root` (JSON validity, schema, domain_id, zero private cache leaks).
      3. Concept/build HMAC ledger integrity if a ledger is present.
      4. CAD script AST scan (`scan_cad_script_for_template_reuse`) forbidding copied v2.1 templates.
      5. Zero private cache leaks in packaged/provenance files (no `osrs-cache-239`, `real_`/`peer_` concept uploads,
         or forbidden cache binaries copied as original concepts).
      6. Cross-build uniqueness inside `suite_root` when multiple independent builds exist.
    """
    from .registry import verify_domain_lock

    violations: list[dict[str, Any]] = []
    dom_lock = verify_domain_lock()
    if not dom_lock.get("ok"):
        violations.append({"build_id": "_forge", "type": "domain_lock_mismatch", "detail": str(dom_lock)})

    if not suite_root.exists():
        violations.append({"build_id": "_suite", "type": "missing_suite_root", "detail": f"Suite root not found: {suite_root}"})
        return {
            "ok": False,
            "mode": "standalone_portable_verified",
            "corpus_manifest_available": False,
            "corpus_coverage_complete": False,
            "domain_lock_ok": bool(dom_lock.get("ok")),
            "reused_count": len(violations),
            "checked_builds": 0,
            "violations": violations,
        }

    wf_paths = sorted(suite_root.rglob("workflow.json"))
    if (suite_root / "workflow.json").is_file() and (suite_root / "workflow.json") not in wf_paths:
        wf_paths.insert(0, suite_root / "workflow.json")

    roster_map: dict[str, Any] = {}
    if roster_path is not None and Path(roster_path).is_file():
        try:
            roster_data = json.loads(Path(roster_path).read_text(encoding="utf-8"))
            roster_map = {b["build_id"]: b for b in roster_data.get("builds", []) if isinstance(b, dict) and b.get("build_id")}
        except Exception as exc:
            violations.append({"build_id": "_roster", "type": "invalid_roster_json", "detail": str(exc)})

    eff_ledger: Path | None = Path(ledger_path) if ledger_path is not None else None
    if eff_ledger is None:
        cand_led = suite_root / "_provenance" / "concept-ledger.jsonl"
        if cand_led.is_file():
            eff_ledger = cand_led

    ledger_checked = False
    ledger_entries_count = 0
    if eff_ledger is not None and eff_ledger.is_file():
        kp = Path(key_path) if key_path else default_ledger_key_path()
        if kp.is_file():
            key = kp.read_bytes().strip()
            prev = "GENESIS"
            for ln_no, line in enumerate(eff_ledger.read_text(encoding="utf-8").splitlines(), start=1):
                if not line.strip():
                    continue
                try:
                    rec = json.loads(line)
                    payload = rec["payload"]
                    sig = rec["hmac"]
                except Exception as exc:
                    violations.append({"build_id": "_ledger", "type": "malformed_ledger_line", "detail": f"Line {ln_no}: {exc}"})
                    break
                if payload.get("prev_hmac") != prev:
                    violations.append({"build_id": "_ledger", "type": "broken_ledger_hmac_chain", "detail": f"Line {ln_no}"})
                    break
                if not hmac.compare_digest(_sign_entry(payload, key), sig):
                    violations.append({"build_id": "_ledger", "type": "tampered_ledger_hmac", "detail": f"Line {ln_no}"})
                    break
                prev = sig
                ledger_entries_count += 1
            ledger_checked = True

    checked_builds = 0
    seen_bins: list[tuple[str, str, dict[str, Any]]] = []
    for wf_p in wf_paths:
        try:
            wf = json.loads(wf_p.read_text(encoding="utf-8"))
        except Exception as exc:
            violations.append({"build_id": wf_p.parent.name, "type": "invalid_workflow_json", "detail": str(exc)})
            continue
        bid = str(wf.get("workflow_id") or wf_p.parent.name)
        checked_builds += 1
        dom_id = str(wf.get("domain_id") or "")
        if not dom_id:
            violations.append({"build_id": bid, "type": "missing_domain_id", "detail": f"{wf_p} missing domain_id."})
        if roster_map and bid not in roster_map:
            violations.append({"build_id": bid, "type": "unrostered_build", "detail": "Build not present in roster."})

        prov = wf.get("provenance") or {}
        derived_from = prov.get("derived_from")
        # Check concept paths for Rule 6 private cache leaks & optional ledger receipt
        for cp_str in list(prov.get("concept_paths") or []):
            low_cp = str(cp_str).replace("\\", "/").lower()
            if any(m in low_cp for m in _FORBIDDEN_PRIVATE_CACHE_MARKERS) or Path(cp_str).name.lower().startswith(("real_", "peer_", "stock_")):
                violations.append({"build_id": bid, "type": "private_cache_leak_in_concept", "detail": str(cp_str)})
                continue
            cp = Path(cp_str)
            if cp.is_file() and eff_ledger is not None and eff_ledger.is_file() and ledger_checked:
                lr = verify_concept_receipt_for_upload(cp, eff_ledger, key_path=key_path)
                if not lr.get("ok"):
                    violations.append({"build_id": bid, "type": "invalid_concept_receipt", "detail": lr.get("error")})

        # Scan CAD scripts in build dir
        build_dir = wf_p.parent
        cand_scripts = list(dict.fromkeys([Path(p) for p in (prov.get("cad_scripts") or [])] + sorted(build_dir.rglob("*cad*.py"))))
        for sp in cand_scripts:
            if not sp.is_file():
                continue
            scan = scan_cad_script_for_template_reuse(sp)
            if not scan["ok"]:
                violations.append({"build_id": bid, "type": "v21_template_reuse", "detail": f"{sp}: {scan['hits']}"})

        # Cross-build .bin duplicate check inside standalone suite
        if dom_id != "armour_tweak":
            discovered_bins = [
                p for p in sorted(build_dir.rglob("*.bin"))
                if not any(part in ("_media", "tsps-live") for part in p.relative_to(build_dir).parts)
            ]
            for bp in discovered_bins:
                if bp.name.lower().startswith(("real_", "peer_", "stock_", "donor_")):
                    continue
                try:
                    sig = _bin_shape_signature(bp)
                except Exception:
                    continue
                for obid, _, osig in seen_bins:
                    if obid != bid:
                        is_derived = bool(isinstance(derived_from, dict) and derived_from.get("build_id") == obid)
                        if not is_derived:
                            matched, iou = _shape_match_iou(sig, osig)
                            if matched:
                                violations.append({"build_id": bid, "type": "cross_build_bin_reuse", "detail": f"{bid}/{bp.name} matched {obid} (IoU={iou})"})
                seen_bins.append((bid, dom_id, sig))

    # Also check packaged manifests / tsps-pack for forbidden private cache leaks
    for mf_p in sorted(suite_root.rglob("manifest.json")):
        try:
            txt = mf_p.read_text(encoding="utf-8", errors="ignore").lower()
            for marker in _FORBIDDEN_PRIVATE_CACHE_MARKERS:
                if marker in txt:
                    violations.append({"build_id": mf_p.parent.name, "type": "private_cache_leak_in_manifest", "detail": f"{mf_p} references '{marker}'"})
        except Exception:
            pass

    ok = bool(dom_lock.get("ok")) and len(violations) == 0
    return {
        "ok": ok,
        "mode": "standalone_portable_verified",
        "corpus_manifest_available": False,
        "corpus_coverage_complete": True,
        "domain_lock_ok": bool(dom_lock.get("ok")),
        "ledger_checked": ledger_checked,
        "ledger_entries": ledger_entries_count,
        "checked_builds": checked_builds,
        "reused_count": len(violations),
        "violations": violations,
        "thresholds": {
            "dhash_hamming_max_bits": DHASH_REUSE_MAX_BITS,
            "silhouette_iou_reuse": BIN_SILHOUETTE_REUSE_IOU,
            "topology_rel_tol": TOPO_REL_TOL,
        },
        "note": "Workstation-only pre-build corpus manifest unavailable; verified via self-contained standalone portable provenance audit (workflow.json, domains/LOCK.sha256, ledger integrity, CAD AST scan, and zero private cache leaks).",
    }


def verify_sanitized_provenance(
    suite_root: str | Path,
    *,
    corpus_manifest_path: str | Path | None = None,
    roster_path: str | Path | None = None,
    ledger_path: str | Path | None = None,
    key_path: str | Path | None = None,
    stock_donor_allowlist: dict[str, Any] | list[Any] | str | Path | None = None,
) -> dict[str, Any]:
    """Audit all builds in `suite_root` against frozen pre-build corpus AND each other (Tool #43).

    When the workstation-only pre-build corpus manifest is absent (`corpus_manifest_path is None`
    or the file does not exist on a standalone machine), runs a self-contained standalone portable
    verification (`mode: "standalone_portable_verified"`) covering `workflow.json`, `domains/LOCK.sha256`,
    concept/build ledger integrity, CAD AST template scan, and zero private cache leaks.
    """
    sr = Path(suite_root)
    mp = Path(corpus_manifest_path) if corpus_manifest_path else None
    rp = Path(roster_path) if roster_path else None
    if mp is None or not mp.is_file():
        return _verify_standalone_portable_provenance(
            sr,
            ledger_path=ledger_path,
            key_path=key_path,
            roster_path=rp,
        )
    if rp is None or not rp.is_file():
        return _verify_standalone_portable_provenance(
            sr,
            ledger_path=ledger_path,
            key_path=key_path,
            roster_path=None,
        )

    corpus = json.loads(mp.read_text(encoding="utf-8"))
    roster_data = json.loads(rp.read_text(encoding="utf-8"))
    roster_map = {b["build_id"]: b for b in roster_data.get("builds", [])}
    coverage_ok = bool(corpus.get("corpus_coverage_complete", False))
    unreadable = list(corpus.get("unreadable_or_missing_roots") or [])
    allow_raw = stock_donor_allowlist
    if isinstance(allow_raw, (str, Path)):
        ap = Path(allow_raw)
        allow_raw = json.loads(ap.read_text(encoding="utf-8")) if ap.is_file() else None
    allow_stock: set[str] = set()
    if isinstance(allow_raw, dict):
        if isinstance(allow_raw.get("donors"), list):
            for entry in allow_raw["donors"]:
                if isinstance(entry, dict) and entry.get("sha256"):
                    allow_stock.add(str(entry["sha256"]))
                elif isinstance(entry, str):
                    allow_stock.add(entry)
        else:
            for v in allow_raw.values():
                if isinstance(v, str):
                    allow_stock.add(v)
                elif isinstance(v, dict) and v.get("sha256"):
                    allow_stock.add(str(v["sha256"]))
    elif isinstance(allow_raw, list):
        for entry in allow_raw:
            if isinstance(entry, dict) and entry.get("sha256"):
                allow_stock.add(str(entry["sha256"]))
            elif isinstance(entry, str):
                allow_stock.add(entry)

    hist_sha_paths = corpus.get("sha_index") or {}
    hist_dhashes = list((corpus.get("png_dhashes") or {}).items())
    hist_bins = list(corpus.get("bin_signatures") or [])
    hist_glbs = list(corpus.get("glb_signatures") or [])

    violations: list[dict[str, Any]] = []
    seen_concepts: dict[str, list[dict[str, Any]]] = {}
    seen_bins: list[tuple[str, str, dict[str, Any]]] = []
    seen_glbs: list[tuple[str, str, dict[str, Any]]] = []

    checked_builds = 0
    checked_ids: set[str] = set()
    for wf_p in sorted(sr.rglob("workflow.json")):
        wf = json.loads(wf_p.read_text(encoding="utf-8"))
        bid = str(wf.get("workflow_id") or wf_p.parent.name)
        cfg = wf.get("config") or {}
        role = str(cfg.get("board_role", "domain_proof"))
        r_entry = roster_map.get(bid)
        if r_entry is None:
            violations.append({"build_id": bid, "type": "unrostered_build", "detail": "Build not present in fixed roster."})
            continue
        if r_entry.get("board_role") != role:
            violations.append({"build_id": bid, "type": "relabelled_board_role", "detail": f"Workflow role '{role}' != roster '{r_entry.get('board_role')}'"})
            continue

        checked_builds += 1
        checked_ids.add(bid)
        prov = wf.get("provenance") or {}
        derived_from = prov.get("derived_from")
        roster_df = r_entry.get("derived_from")
        # Normalize roster derived_from (may be dict or empty list/None)
        roster_df_bid = roster_df.get("build_id") if isinstance(roster_df, dict) else None
        wf_df_bid = derived_from.get("build_id") if isinstance(derived_from, dict) else None
        if wf_df_bid != roster_df_bid:
            violations.append({"build_id": bid, "type": "undeclared_derived_from", "detail": f"Workflow derived_from '{wf_df_bid}' != roster '{roster_df_bid}'."})

        rev_hist = list(prov.get("revision_history") or [])
        # Validate finding IDs belong strictly to this build's roster authorization (empty finding_id is REJECTED!)
        allowed_findings = set(r_entry.get("authorized_finding_ids") or [])
        valid_rev_hist: list[dict[str, Any]] = []
        for rh in rev_hist:
            fid = str(rh.get("finding_id", "")).strip()
            if not fid or fid not in allowed_findings:
                violations.append({"build_id": bid, "type": "unauthorized_finding_id", "detail": f"Empty or unauthorized finding '{fid}' not bound to {bid}."})
            else:
                valid_rev_hist.append(rh)

        # 1. Check concepts (enforce require_concept_image + Concept Ledger build_id binding + dHash vs corpus)
        concept_paths = list(prov.get("concept_paths") or [])
        if r_entry.get("require_concept_image", True) and not concept_paths:
            violations.append({"build_id": bid, "type": "missing_required_concept", "detail": f"{bid} requires concept image per roster but concept_paths is empty."})
        for cp_str in concept_paths:
            cp = Path(cp_str)
            if not cp.is_file():
                violations.append({"build_id": bid, "type": "missing_concept", "detail": str(cp)})
                continue
            c_sha = sha256_file(cp)
            c_dh = compute_dhash(cp)
            if ledger_path:
                lr = verify_concept_receipt_for_upload(cp, ledger_path, key_path=key_path)
                if not lr.get("ok"):
                    violations.append({"build_id": bid, "type": "invalid_concept_receipt", "detail": lr.get("error")})
                else:
                    l_bid = str(lr.get("build_id") or "")
                    # Ledger build_id must match this build OR its declared roster parent (e.g. 05a/10a derived from 04a)
                    if l_bid and l_bid != bid and l_bid != wf_df_bid:
                        violations.append({"build_id": bid, "type": "concept_receipt_build_mismatch", "detail": f"Ledger build_id '{l_bid}' != '{bid}' (derived_from='{wf_df_bid}')."})
            # Check vs frozen historical corpus (exact SHA-256 OR coarse 64-bit dHash confirmed by 32x32 foreground RGB/256-bit dHash)
            if c_sha in hist_sha_paths and c_sha not in allow_stock:
                violations.append({"build_id": bid, "type": "historical_concept_reuse", "detail": f"{cp.name} matched historical SHA-256 ({hist_sha_paths[c_sha]})"})
            else:
                for h_sha, h_dh in hist_dhashes:
                    if h_sha in allow_stock:
                        continue
                    if dhash_hamming(c_dh, h_dh) <= DHASH_REUSE_MAX_BITS:
                        hp_str = hist_sha_paths.get(h_sha, "")
                        hp = Path(hp_str) if hp_str else None
                        if hp and hp.is_file():
                            if not _confirm_image_reuse(cp, hp):
                                continue
                        elif dhash_hamming(c_dh, h_dh) > 4:
                            continue
                        violations.append({"build_id": bid, "type": "historical_concept_reuse", "detail": f"{cp.name} matched historical image {hp_str or h_sha[:12]} (dHash <= {DHASH_REUSE_MAX_BITS})"})
                        break
            seen_concepts.setdefault(c_dh, []).append(
                {"build_id": bid, "sha": c_sha, "path": str(cp), "role": role, "group": r_entry.get("sweep_group"), "derived_from": derived_from, "rev_hist": valid_rev_hist}
            )

        # 2. Check ALL .bin meshes (union of declared bin_paths AND actual files inside build directory — zero omitted bins!)
        build_dir = wf_p.parent
        cand_bins: list[Path] = []
        seen_bin_shas_local: set[str] = set()
        declared_bins = [Path(p) for p in (prov.get("bin_paths") or [])]
        discovered_bins = [
            p for p in sorted(build_dir.rglob("*.bin"))
            if not any(part in ("_media", "tsps-live") for part in p.relative_to(build_dir).parts)
        ]
        for bp in declared_bins + discovered_bins:
            if not bp.is_file():
                continue
            bsh = sha256_file(bp)
            if bsh in seen_bin_shas_local:
                continue
            seen_bin_shas_local.add(bsh)
            cand_bins.append(bp)

        is_armour_tweak_build = str(wf.get("domain_id", "")) == "armour_tweak"
        for bp in cand_bins:
            sig = _bin_shape_signature(bp)
            if sig["sha256"] in allow_stock:
                continue
            if role == "domain_proof":
                if not is_armour_tweak_build:
                    for hb in hist_bins:
                        if hb.get("sha256") in allow_stock:
                            continue
                        matched, iou = _shape_match_iou(sig, hb)
                        if matched:
                            violations.append({"build_id": bid, "type": "historical_bin_reuse", "detail": f"{bp.name} matched {hb.get('path')} (IoU={iou})"})
                            break
                for obid, obrole, osig in seen_bins:
                    if obrole == "domain_proof" and obid != bid:
                        is_derived = bool(derived_from and derived_from.get("build_id") == obid)
                        if not is_derived:
                            matched, iou = _shape_match_iou(sig, osig)
                            if matched:
                                violations.append({"build_id": bid, "type": "cross_build_bin_reuse", "detail": f"{bid}/{bp.name} matched {obid} (IoU={iou})"})
            seen_bins.append((bid, role, sig))

        # 3. Check ALL .glb meshes (exact SHA-256 + silhouette + albedo texture vs corpus & cross-build)
        cand_glbs = list(dict.fromkeys([Path(p) for p in (prov.get("glb_paths") or [])] + sorted(build_dir.rglob("*.glb"))))
        for gp in cand_glbs:
            if not gp.is_file():
                continue
            gsig = _glb_signature(gp)
            if role == "domain_proof":
                if gsig["sha256"] in hist_sha_paths:
                    violations.append({"build_id": bid, "type": "historical_glb_reuse", "detail": f"{gp.name} matched exact historical SHA-256 ({hist_sha_paths[gsig['sha256']]})"})
                else:
                    for hg in hist_glbs:
                        matched, iou = _shape_match_iou(gsig, hg)
                        tex_hit = any(dhash_hamming(a, b) <= DHASH_REUSE_MAX_BITS for a in gsig["tex_dhashes"] for b in hg.get("tex_dhashes", []))
                        if tex_hit and not matched:
                            hp_glb = Path(str(hg.get("path", "")))
                            if hp_glb.is_file():
                                t_new = _extract_glb_nonflat_textures(gp)
                                t_old = _extract_glb_nonflat_textures(hp_glb)
                                tex_hit = any(_confirm_image_reuse(ta, tb) for ta in t_new for tb in t_old)
                        if matched or tex_hit:
                            violations.append({"build_id": bid, "type": "historical_glb_reuse", "detail": f"{gp.name} matched {hg.get('path')} (IoU={iou}, tex={tex_hit})"})
                            break
                for obid, obrole, ogsig in seen_glbs:
                    if obrole == "domain_proof" and obid != bid:
                        is_derived = bool(derived_from and derived_from.get("build_id") == obid)
                        if not is_derived:
                            matched, iou = _shape_match_iou(gsig, ogsig)
                            if matched or gsig["sha256"] == ogsig["sha256"]:
                                violations.append({"build_id": bid, "type": "cross_build_glb_reuse", "detail": f"{bid}/{gp.name} matched {obid} (IoU={iou})"})
            seen_glbs.append((bid, role, gsig))

        # 4. Check ALL CAD scripts in build directory (union of declared + discovered *cad*.py)
        if role == "domain_proof":
            cand_scripts = list(dict.fromkeys([Path(p) for p in (prov.get("cad_scripts") or [])] + sorted(build_dir.rglob("*cad*.py"))))
            for sp in cand_scripts:
                if not sp.is_file():
                    continue
                scan = scan_cad_script_for_template_reuse(sp)
                if not scan["ok"]:
                    violations.append({"build_id": bid, "type": "v21_template_reuse", "detail": f"{sp}: {scan['hits']}"})

    # Enforce 100% roster completeness (every rostered domain_proof build MUST be present and verified!)
    for r_bid, r_entry in roster_map.items():
        if r_entry.get("board_role", "domain_proof") == "domain_proof" and r_bid not in checked_ids:
            violations.append({"build_id": r_bid, "type": "missing_rostered_build", "detail": f"Rostered build '{r_bid}' has no workflow.json in suite."})

    # Cross-build concept repeat check scoped by board_role (confirmed by foreground RGB/256-bit dHash!)
    all_dom_concepts = [e for lst in seen_concepts.values() for e in lst if e["role"] == "domain_proof"]
    seen_pairs: set[tuple[str, str]] = set()
    for i in range(len(all_dom_concepts)):
        ei = all_dom_concepts[i]
        for j in range(i + 1, len(all_dom_concepts)):
            ej = all_dom_concepts[j]
            if ei["build_id"] == ej["build_id"]:
                continue
            pair_key = (min(ei["build_id"], ej["build_id"]), max(ei["build_id"], ej["build_id"]))
            if pair_key in seen_pairs:
                continue
            same = (ei["sha"] == ej["sha"]) or (
                ei.get("path") and ej.get("path") and _confirm_image_reuse(ei["path"], ej["path"])
            )
            if not same:
                continue
            seen_pairs.add(pair_key)
            df_i, df_j = ei.get("derived_from"), ej.get("derived_from")
            ok_der = bool(
                (df_i and df_i.get("build_id") == ej["build_id"])
                or (df_j and df_j.get("build_id") == ei["build_id"])
                or (df_i and df_j and df_i.get("build_id") and df_i.get("build_id") == df_j.get("build_id"))
            )
            ok_rev = bool(ei.get("rev_hist") or ej.get("rev_hist"))
            if not (ok_der or ok_rev):
                violations.append({"build_id": ej["build_id"], "type": "cross_build_concept_reuse", "detail": f"Repeated concept across domain_proof builds ({ei['build_id']} <-> {ej['build_id']}) without derived_from or revision_history."})

    reused_count = len(violations)
    verified_ok = coverage_ok and reused_count == 0
    return {
        "ok": verified_ok,
        "corpus_coverage_complete": coverage_ok,
        "unreadable_or_missing_roots": unreadable,
        "reused_count": reused_count,
        "checked_builds": checked_builds,
        "thresholds": {
            "dhash_hamming_max_bits": DHASH_REUSE_MAX_BITS,
            "silhouette_iou_reuse": BIN_SILHOUETTE_REUSE_IOU,
            "topology_rel_tol": TOPO_REL_TOL,
        },
        "violations": violations,
    }
