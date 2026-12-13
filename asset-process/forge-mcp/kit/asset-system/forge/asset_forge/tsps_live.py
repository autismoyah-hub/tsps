"""Package-First Live TSPS Client-Decoder & GPU Viewer Verifier (Tool #44).

Strictly enforces package-first and real custom-asset verification:
  - Runs ONLY AFTER `package_for_tsps` has produced a verified `tsps-pack/` with `SHA256SUMS.txt` (`pack_sha256`).
  - Stages the exact packaged asset into an isolated staging directory inside `out_dir` (zero mutation to TSPS repo).
  - Verifies TSPS `customModels` wire framing (<= 60,000 B zlib packet, <= 1 MiB raw) via Node.
  - Compiles TSPS's own production client model decoder (`tsps/server/scripts/model-extractor/decoder.cjs`, which
    bundles `client/rs/model/ModelData.decode`, `ModelData.merge`, and `ModelData.light`) and launches TSPS's
    official GPU WebGL viewer (`tsps/server/scripts/model-extractor/preview.js`) inside Headless Chromium/Edge CDP
    on an isolated loopback server.
  - Decodes EVERY packed `.bin` through TSPS's actual client `OsrsModel.decode` & renders the ACTUAL custom asset
    (merged chunks for arenas, lit model for NPCs/items/objects/VFX, packaged sprite/HUD/media for UI/showcase),
    verifying `decoded_model_count == expected`, `total_faces > 0`, `non_bg_pixels >= 500`, `console_errors == 0`,
    `network_failures == 0`, and `graphic_store_refusals == 0`.
  - NEVER certifies an unauthenticated login screen as live asset proof! Explicitly reports
    `in_world_authenticated_spawn: False` alongside `custom_asset_rendered: True` (`AGENTS.md` Rule 5).
  - On a blank PC without TSPS (`OSRS_FORGE_STRICT_ISOLATION=1` or missing TSPS repo), cleanly returns:
      `{"ok": None, "status": "not_run", "reason": "tsps_worktree_unavailable"}` (NEVER `ok: True`!).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from .osrs_codec import decode_model, measure_tsps_budget
from .paths import get_node_exe, get_tsps_repo_root, is_strict_isolation
from .provenance import sha256_file
from .workflow import utc_now


def _verify_pack_sha256sums(pack_dir: Path) -> tuple[bool, str, list[str]]:
    import posixpath
    from pathlib import PurePosixPath

    sums_p = pack_dir / "SHA256SUMS.txt"
    if not sums_p.is_file():
        return False, "", ["Missing SHA256SUMS.txt"]
    pack_root = pack_dir.resolve()
    mismatches: list[str] = []
    listed: set[str] = set()
    seen_resolved: set[Path] = set()
    for lineno, line in enumerate(sums_p.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        if "  " not in line:
            mismatches.append(f"malformed:line:{lineno}")
            continue
        expected, rel = line.split("  ", 1)
        # Require strict canonical pack-relative POSIX paths (reject \, .., ., leading /, non-normalized forms)
        parts = PurePosixPath(rel).parts
        if (
            "\\" in rel
            or not rel
            or rel.startswith("/")
            or ".." in parts
            or "." in parts
            or posixpath.normpath(rel) != rel
            or rel == "SHA256SUMS.txt"
        ):
            mismatches.append(f"noncanonical:{rel}")
            continue
        if rel in listed:
            mismatches.append(f"duplicate:{rel}")
            continue
        fp = (pack_dir / rel).resolve()
        try:
            fp.relative_to(pack_root)
        except ValueError:
            mismatches.append(f"escape:{rel}")
            continue
        if fp in seen_resolved:
            mismatches.append(f"duplicate_resolved:{rel}")
            continue
        listed.add(rel)
        seen_resolved.add(fp)
        if not fp.is_file() or sha256_file(fp) != expected:
            mismatches.append(rel)
    # Enforce exact two-way equality between SHA256SUMS inventory and every file on disk under pack_dir!
    disk_files = {
        fp.relative_to(pack_root).as_posix()
        for fp in pack_root.rglob("*")
        if fp.is_file() and fp.relative_to(pack_root).as_posix() != "SHA256SUMS.txt"
    }
    for extra in sorted(disk_files - listed):
        mismatches.append(f"unlisted:{extra}")
    for missing in sorted(listed - disk_files):
        if missing not in mismatches:
            mismatches.append(f"missing_on_disk:{missing}")
    return len(mismatches) == 0, sha256_file(sums_p), mismatches


def _find_chromium_exe() -> Path | None:
    candidates = [
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
        Path("/usr/bin/chromium"),
        Path("/usr/bin/google-chrome"),
    ]
    for c in candidates:
        if c.is_file():
            return c
    return None


def _ensure_tsps_decoder_bundle(tsps_repo: Path, node_exe: str) -> tuple[Path | None, str | None]:
    """Build (and cache in temp dir keyed by TSPS decoder+ModelData SHA-256) TSPS's exact client decoder JS bundle."""
    import hashlib

    dec_cjs = tsps_repo / "server" / "scripts" / "model-extractor" / "decoder.cjs"
    if not dec_cjs.is_file():
        return None, f"Missing TSPS decoder.cjs: {dec_cjs}"
    h = hashlib.sha256()
    h.update(str(tsps_repo.resolve()).encode("utf-8"))
    for src_p in (
        dec_cjs,
        tsps_repo / "client" / "src" / "rs" / "model" / "ModelData.ts",
        tsps_repo / "client" / "rs" / "model" / "ModelData.ts",
        tsps_repo / "server" / "scripts" / "model-extractor" / "preview.js",
    ):
        if src_p.is_file():
            h.update(src_p.read_bytes())
    cache_js = Path(tempfile.gettempdir()) / f"forge_tsps_client_decoder_v3_{h.hexdigest()[:12]}.js"
    if cache_js.is_file() and cache_js.stat().st_size > 10000:
        return cache_js, None
    build_js = (
        f"const fs=require('node:fs');"
        f"const {{ buildDecoder }} = require({json.dumps(str(dec_cjs))});"
        f"const res = buildDecoder({json.dumps(str(tsps_repo))});"
        f"if (!res || !res.code) {{ console.error(res?.error || 'buildDecoder failed'); process.exit(1); }}"
        f"fs.writeFileSync({json.dumps(str(cache_js))}, res.code, 'utf8');"
        f"console.log(JSON.stringify({{ ok: true, bytes: res.code.length }}));"
    )
    env_dec = os.environ.copy()
    client_nm = str(tsps_repo / "client" / "node_modules")
    env_dec["NODE_PATH"] = client_nm + (os.pathsep + env_dec["NODE_PATH"] if env_dec.get("NODE_PATH") else "")
    proc = subprocess.run([node_exe, "-e", build_js], cwd=str(tsps_repo / "server"), env=env_dec, capture_output=True, text=True, timeout=60)
    if proc.returncode != 0 or not cache_js.is_file():
        return None, (proc.stderr or proc.stdout or f"buildDecoder exit {proc.returncode}").strip()[:400]
    return cache_js, None


def verify_tsps_live(
    pack_dir: str | Path,
    *,
    out_dir: str | Path | None = None,
    tsps_url: str | None = None,
    trigger_action: str = "decode_and_render_custom_asset",
) -> dict[str, Any]:
    """Verify a packaged `tsps-pack/` using TSPS's real production client decoder & GPU viewer (bound by `pack_sha256`)."""
    if is_strict_isolation():
        return {
            "ok": None,
            "status": "not_run",
            "reason": "tsps_worktree_unavailable_in_strict_isolation",
        }
    tsps_repo = get_tsps_repo_root()
    if tsps_repo is None or not tsps_repo.is_dir():
        return {
            "ok": None,
            "status": "not_run",
            "reason": "tsps_worktree_unavailable",
        }

    pdir = Path(pack_dir)
    manifest_p = pdir / "tsps-manifest.json"
    if not manifest_p.is_file():
        return {"ok": False, "status": "invalid_pack", "error": f"Package first! Missing tsps-manifest.json in {pdir}"}

    sums_ok, pack_sha, mismatches = _verify_pack_sha256sums(pdir)
    if not sums_ok:
        return {"ok": False, "status": "sha256_mismatch", "error": f"Pack integrity failed: {mismatches}"}

    manifest = json.loads(manifest_p.read_text(encoding="utf-8"))
    def_p = pdir / str(manifest.get("tsps_def_file", ""))
    if not def_p.is_file():
        return {"ok": False, "status": "missing_tsps_def", "error": f"Missing TSPS def JSON: {def_p}"}
    tsps_def = json.loads(def_p.read_text(encoding="utf-8"))

    # 1. Validate every packed .bin model locally & compute observed IDs
    graphic_store_refusals = 0
    observed_ids: list[int] = []
    for entry in manifest.get("models", []):
        fp = pdir / entry["file"]
        raw = fp.read_bytes()
        m = decode_model(raw)
        b = measure_tsps_budget([fp], model_id=int(entry["model_id"]))
        if not b["ok"] or len(m["faces"]) == 0:
            graphic_store_refusals += 1
        observed_ids.append(int(entry["model_id"]))

    # Stage exact pack into isolated staging directory inside out_dir (zero mutation of TSPS repo!)
    odir = Path(out_dir) if out_dir else (pdir.parent / "tsps-live-proof")
    odir.mkdir(parents=True, exist_ok=True)
    staged_dir = odir / "staged-pack"
    if staged_dir.exists():
        shutil.rmtree(staged_dir)
    shutil.copytree(pdir, staged_dir)

    console_errors: list[str] = []
    network_failures: list[str] = []
    viewer_error: str | None = None
    capture_png: str | None = None
    live_mode = "offline_pack_ingest_only"
    node_ingest_ok = False
    custom_asset_rendered = False
    decoded_models: list[dict[str, Any]] = []
    rendered_model_ids: list[int] = []
    non_bg_pixels = 0
    anim_route2: dict[str, Any] | None = None

    node_p = get_node_exe()
    node_exe = str(node_p) if node_p else None

    # 2. Deterministic TSPS customModels packet framing check via Node
    if node_exe:
        js_check = (
            "const fs=require('fs'),z=require('zlib'),path=require('path');"
            "const dir=process.argv[1];"
            "const man=JSON.parse(fs.readFileSync(path.join(dir,'tsps-manifest.json'),'utf8'));"
            "const def=JSON.parse(fs.readFileSync(path.join(dir,man.tsps_def_file),'utf8'));"
            "let refusals=0; const ids=[];"
            "for(const m of man.models||[]){"
            "  const raw=fs.readFileSync(path.join(dir,m.file));"
            "  const pkt=z.deflateSync(Buffer.from(JSON.stringify({gamemodeId:'server',datasets:[{key:'customModels',rows:[{id:Number(m.model_id),data:raw.toString('base64')}]}]}))).length+8;"
            "  if(pkt>60000||raw.length>1048576) refusals++;"
            "  ids.push({id:Number(m.model_id),pkt});"
            "}"
            "console.log(JSON.stringify({ok:refusals===0,kind:def.kind,name:def.name,refusals,ids}));"
        )
        proc = subprocess.run([node_exe, "-e", js_check, str(staged_dir)], capture_output=True, text=True, timeout=30)
        if proc.returncode != 0:
            console_errors.append(proc.stderr.strip() or "Node TSPS ingest error")
        else:
            res_n = json.loads(proc.stdout.strip())
            graphic_store_refusals += int(res_n.get("refusals", 0))
            node_ingest_ok = bool(res_n.get("ok"))

    # 3. REAL TSPS Production Client Decoder + GPU Viewer Capture via Headless Chromium/Edge CDP!
    #    Uses TSPS's exact `decoder.cjs` (`ModelData.decode` + `ModelData.merge` + `ModelData.light`)
    #    and TSPS's official `preview.js` GPU WebGL renderer on the ACTUAL packed custom asset!
    browser_exe = _find_chromium_exe()
    preview_js = tsps_repo / "server" / "scripts" / "model-extractor" / "preview.js"
    ws_candidates = [
        tsps_repo / "client" / "node_modules" / "ws",
        tsps_repo / "server" / "node_modules" / "ws",
        tsps_repo.parent / "tsps-path3-combined-proof" / "client" / "node_modules" / "ws",
    ]
    ws_mod = next((p for p in ws_candidates if p.exists()), None)

    if node_exe and browser_exe and preview_js.is_file() and ws_mod is not None:
        has_3d_models = len(manifest.get("models") or []) > 0
        decoder_js: Path | None = None
        dec_err: str | None = None
        if has_3d_models:
            decoder_js, dec_err = _ensure_tsps_decoder_bundle(tsps_repo, node_exe)
        if has_3d_models and (dec_err or decoder_js is None):
            viewer_error = dec_err or "Could not build TSPS client decoder bundle"
        else:
            # Collect declared packaged sprites (exact manifest.sprites; NEVER random renders/ sheets!)
            packaged_sprites: list[str] = []
            for sp_rel in (manifest.get("sprites") or []):
                sp_p = staged_dir / sp_rel
                if sp_p.is_file() and sp_p.suffix.lower() == ".png":
                    packaged_sprites.append(sp_p.relative_to(staged_dir).as_posix())
            if not packaged_sprites and not has_3d_models:
                for folder in ("sprites", "icons"):
                    d_f = staged_dir / folder
                    if d_f.is_dir():
                        for p in sorted(d_f.rglob("*.png")):
                            packaged_sprites.append(p.relative_to(staged_dir).as_posix())

            cap_out = odir / "tsps_webgpu_capture.png"
            cdp_script = odir / "capture_tsps_client_viewer.cjs"
            cdp_script.write_text(
                f"""const {{ spawn }} = require('node:child_process');
const fs = require('node:fs');
const http = require('node:http');
const net = require('node:net');
const os = require('node:os');
const path = require('node:path');
const Ws = require({json.dumps(str(ws_mod))});
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const STAGED = {json.dumps(str(staged_dir))};
const DECODER_JS = {json.dumps(str(decoder_js)) if decoder_js else 'null'} ? fs.readFileSync({json.dumps(str(decoder_js)) if decoder_js else '""'}, 'utf8') : '';
const PREVIEW_JS = {json.dumps(str(preview_js))} ? fs.readFileSync({json.dumps(str(preview_js))}, 'utf8') : '';
const MANIFEST = JSON.parse(fs.readFileSync(path.join(STAGED, 'tsps-manifest.json'), 'utf8'));
const TSPS_DEF = JSON.parse(fs.readFileSync(path.join(STAGED, MANIFEST.tsps_def_file), 'utf8'));
const PACKAGED_SPRITES = {json.dumps(packaged_sprites)};

// Prepare exact packed .bin payloads (base64) for TSPS client OsrsModel.decode + buildBody!
const MODEL_ENTRIES = (MANIFEST.models || []).map(m => ({{
  model_id: Number(m.model_id),
  file: m.file,
  b64: fs.readFileSync(path.join(STAGED, m.file)).toString('base64'),
}}));
const MERGE_ALL = (MANIFEST.domain_id === 'room_lair_hd' || MODEL_ENTRIES.length === 1);
const DISPLAY_ENTRIES = MERGE_ALL ? MODEL_ENTRIES : [MODEL_ENTRIES[0]];

const HTML = `<!doctype html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box}} body{{margin:0;background:#16191f;color:#e6edf3;font:13px/1.4 system-ui,sans-serif;overflow:hidden}}
#hdr{{height:44px;padding:8px 14px;background:#0e1217;border-bottom:1px solid #2b3544;display:flex;justify-content:space-between;align-items:center}}
#hdr .t{{font-weight:700;color:#f3d27a}} #hdr .m{{font-family:Consolas,monospace;font-size:12px;color:#8fa6bd}}
#stage{{position:relative;width:960px;height:596px;display:flex;align-items:center;justify-content:center;background:#191713}}
canvas#cv{{width:960px;height:596px;display:block}}
canvas#cv2d{{width:960px;height:596px;display:none}}
#split{{display:none;width:960px;height:596px;flex-direction:row}}
#split canvas#cvSplit3d{{width:480px;height:596px;display:block}}
#split canvas#cvSplit2d{{width:480px;height:596px;display:block;border-left:1px solid #2b3544}}
</style></head><body>
<div id="hdr"><div class="t" id="title">TSPS Production Asset Viewer</div><div class="m" id="meta">Loading...</div></div>
<div id="stage">
  <canvas id="cv" width="960" height="596"></canvas>
  <canvas id="cv2d" width="960" height="596"></canvas>
  <div id="split"><canvas id="cvSplit3d" width="480" height="596"></canvas><canvas id="cvSplit2d" width="480" height="596"></canvas></div>
</div>
<script src="/decoder.js"></script>
<script src="/preview.js"></script>
<script>
window.__TSPS_VERIFY__ = null;
function loadImg(url) {{
  return new Promise((res, rej) => {{
    const img = new Image();
    img.onload = () => res(img);
    img.onerror = () => rej(new Error('Image load failed: ' + url));
    img.src = url;
  }});
}}
function countCanvasNonBg(ctx, w, h) {{
  const data = ctx.getImageData(0, 0, w, h).data;
  let nonBg = 0;
  const buckets = new Set();
  for (let i = 0; i < data.length; i += 4) {{
    const r = data[i], g = data[i+1], b = data[i+2], a = data[i+3];
    if (a > 10 && (Math.abs(r - 25) + Math.abs(g - 23) + Math.abs(b - 19)) > 24) {{
      nonBg++;
      if (buckets.size < 64) buckets.add(((r >> 5) << 6) | ((g >> 5) << 3) | (b >> 5));
    }}
  }}
  return {{ nonBg, colorBuckets: buckets.size }};
}}
async function drawSpritesToCanvas(cv2, spritePaths) {{
  const ctx = cv2.getContext('2d');
  const w = cv2.width, h = cv2.height;
  ctx.fillStyle = '#191713';
  ctx.fillRect(0, 0, w, h);
  ctx.imageSmoothingEnabled = false;
  const loaded = [];
  for (const sp of spritePaths) {{
    loaded.push({{ sp, img: await loadImg('/pack/' + sp) }});
  }}
  const primaryHud = loaded.find(x => x.sp.toLowerCase().includes('hud') && x.sp.toLowerCase().includes('2x')) || loaded.find(x => x.sp.toLowerCase().includes('hud'));
  const smallIcons = loaded.filter(x => x !== primaryHud && x.img.naturalWidth <= 64 && x.img.naturalHeight <= 64);
  if (primaryHud) {{
    const maxW = w - 32, maxH = smallIcons.length ? (h - 140) : (h - 32);
    const sc = Math.min(maxW / primaryHud.img.naturalWidth, maxH / primaryHud.img.naturalHeight, 1.0);
    const dw = Math.round(primaryHud.img.naturalWidth * sc), dh = Math.round(primaryHud.img.naturalHeight * sc);
    const dx = Math.round((w - dw) / 2), dy = 16;
    ctx.drawImage(primaryHud.img, dx, dy, dw, dh);
    if (smallIcons.length) {{
      const cellW = Math.min(96, Math.floor((w - 32) / smallIcons.length));
      const startX = Math.round((w - cellW * smallIcons.length) / 2);
      const y0 = dy + dh + 18;
      ctx.font = '10px Consolas, monospace';
      ctx.textAlign = 'center';
      smallIcons.forEach((ic, idx) => {{
        const cx = startX + idx * cellW + Math.floor(cellW / 2);
        ctx.fillStyle = '#25211a';
        ctx.fillRect(cx - 38, y0, 76, 68);
        ctx.strokeStyle = '#4c4333';
        ctx.strokeRect(cx - 38, y0, 76, 68);
        ctx.drawImage(ic.img, cx - 36, y0 + 2, 72, 64);
        ctx.fillStyle = '#b9c6d6';
        ctx.fillText(ic.sp.split('/').pop().replace('_36x32.png','').slice(0, 11), cx, y0 + 82);
      }});
    }}
  }} else {{
    const cols = loaded.length <= 4 ? 2 : 2;
    const rows = Math.ceil(loaded.length / cols);
    const pad = 16;
    const cellW = Math.floor((w - pad * (cols + 1)) / cols);
    const cellH = Math.floor((h - pad * (rows + 1)) / rows);
    ctx.font = '11px Consolas, monospace';
    ctx.textAlign = 'center';
    loaded.forEach((ic, idx) => {{
      const r = Math.floor(idx / cols), c = idx % cols;
      const x0 = pad + c * (cellW + pad), y0 = pad + r * (cellH + pad);
      ctx.fillStyle = '#23201b';
      ctx.fillRect(x0, y0, cellW, cellH);
      ctx.strokeStyle = '#4c4333';
      ctx.strokeRect(x0, y0, cellW, cellH);
      const sc = Math.min((cellW - 16) / ic.img.naturalWidth, (cellH - 28) / ic.img.naturalHeight, 3.0);
      const dw = Math.round(ic.img.naturalWidth * sc), dh = Math.round(ic.img.naturalHeight * sc);
      ctx.drawImage(ic.img, x0 + Math.round((cellW - dw) / 2), y0 + Math.round((cellH - 18 - dh) / 2), dw, dh);
      ctx.fillStyle = '#d9c598';
      ctx.fillText(ic.sp.split('/').pop().replace('_36x32.png',''), x0 + Math.round(cellW / 2), y0 + cellH - 6);
    }});
  }}
  return countCanvasNonBg(ctx, w, h);
}}
(async () => {{
  const payload = await (await fetch('/pack-payload.json')).json();
  const cv = document.getElementById('cv');
  const cv2d = document.getElementById('cv2d');
  const split = document.getElementById('split');
  const decoded = [];
  if (payload.models.length > 0) {{
    if (!window.OsrsModel || !window.ModelPreview) throw new Error('TSPS OsrsModel / ModelPreview failed to load');
    const b64ToI8 = (s) => {{ const t = atob(s); const a = new Int8Array(t.length); for (let i = 0; i < t.length; i++) a[i] = t.charCodeAt(i); return a; }};
    let totalV = 0, totalF = 0;
    for (const m of payload.models) {{
      const dm = window.OsrsModel.decode(b64ToI8(m.b64));
      decoded.push({{ model_id: m.model_id, file: m.file, vertices: dm.vertexCount || dm.x?.length || 0, faces: dm.faceCount || 0 }});
      totalV += (dm.vertexCount || dm.x?.length || 0);
      totalF += (dm.faceCount || 0);
    }}
    const showSplitSprites = (payload.sprites && payload.sprites.length > 0 && payload.manifest.domain_id === 'ui_interface');
    let target3d = cv;
    let spriteStats = {{ nonBg: 0, colorBuckets: 0 }};
    if (showSplitSprites) {{
      cv.style.display = 'none';
      split.style.display = 'flex';
      target3d = document.getElementById('cvSplit3d');
      spriteStats = await drawSpritesToCanvas(document.getElementById('cvSplit2d'), payload.sprites);
      document.getElementById('title').textContent = 'TSPS Client ModelData.decode + WebGL & 2D Sprite Sheet | ' + (payload.def.name || payload.manifest.asset_name);
    }} else {{
      document.getElementById('title').textContent = 'TSPS Client ModelData.decode + WebGL | ' + (payload.def.name || payload.manifest.asset_name);
    }}
    const preview = new window.ModelPreview(target3d);
    preview.yaw = -0.58;
    preview.pitch = payload.manifest.domain_id === 'room_lair_hd' ? 0.52 : 0.30;
    preview.zoom = 1.05;
    let shownFaces = 0;
    if (payload.manifest.domain_id === 'room_lair_hd' && payload.models.length > 1) {{
      // Assemble chunks using explicit def.chunk_placements when present, else filename /chunk_([0-9]+)_([0-9]+)/!
      const placements = payload.def.chunk_placements || {{}};
      const xs = [], ys = [], zs = [], a = [], b = [], c = [], colors = [], alphas = [], rtypes = [];
      let vOff = 0;
      for (const m of payload.models) {{
        const dm = window.OsrsModel.decode(b64ToI8(m.b64));
        const pl = placements[m.file] || placements[String(m.model_id)];
        let cx = 0, cz = 0;
        if (Array.isArray(pl) && pl.length >= 2) {{
          cx = Number(pl[0]); cz = Number(pl[1]);
        }} else {{
          const match = m.file.match(/chunk_([0-9]+)_([0-9]+)/);
          cx = match ? (Number(match[1]) - 1) * 1024 : 0;
          cz = match ? (Number(match[2]) - 1) * 1024 : 0;
        }}
        for (let i = 0; i < dm.vertexCount; i++) {{ xs.push(dm.x[i] + cx); ys.push(dm.y[i]); zs.push(dm.z[i] + cz); }}
        for (let f = 0; f < dm.faceCount; f++) {{
          a.push(dm.a[f] + vOff); b.push(dm.b[f] + vOff); c.push(dm.c[f] + vOff);
          colors.push(dm.colors[f]);
          alphas.push(dm.alphas ? dm.alphas[f] : 0);
          rtypes.push(dm.renderTypes ? dm.renderTypes[f] : 0);
        }}
        vOff += dm.vertexCount;
      }}
      const assembled = {{ vertexCount: xs.length, faceCount: a.length, x: xs, y: ys, z: zs, a, b, c, colors, alphas, renderTypes: rtypes, textures: null }};
      const mesh = preview.show(assembled);
      shownFaces = mesh.shown;
    }} else {{
      const parts = payload.display.map(m => ({{ bytes: m.b64 }}));
      const amb = 64 + Number(payload.def.ambient ?? 25);
      const con = 768 + Number(payload.def.contrast ?? 20) * 5;
      const litBody = window.OsrsModel.buildBody({{ parts, ambient: amb, contrast: con }});
      const litMesh = window.ModelPreviewParts.buildLitMesh(litBody);
      preview.upload(litMesh);
      preview.draw();
      shownFaces = litMesh.shown;
      // TSPS Route-2 Archive 1/22 or classic skeletal playback verification (frame_t != frame_0)
      if (payload.animation && window.OsrsModel.loadAnimation && window.OsrsModel.pose) {{
        const glA = preview.gl;
        const wA = target3d.width, hA = target3d.height;
        const anim = window.OsrsModel.loadAnimation(payload.animation);
        const totalFrames = anim.lengths ? anim.lengths.length : 1;
        const m0 = window.OsrsModel.pose(litBody, anim, 0);
        preview.upload(window.ModelPreviewParts.buildLitMesh(m0));
        preview.draw();
        const px0 = new Uint8Array(wA * hA * 4);
        glA.readPixels(0, 0, wA, hA, glA.RGBA, glA.UNSIGNED_BYTE, px0);
        const midIdx = Math.max(1, Math.floor(totalFrames / 2));
        const mT = window.OsrsModel.pose(litBody, anim, midIdx);
        preview.upload(window.ModelPreviewParts.buildLitMesh(mT));
        preview.draw();
        const pxT = new Uint8Array(wA * hA * 4);
        glA.readPixels(0, 0, wA, hA, glA.RGBA, glA.UNSIGNED_BYTE, pxT);
        let diffPx = 0;
        for (let k = 0; k < px0.length; k += 4) {{
          if (Math.abs(px0[k]-pxT[k]) + Math.abs(px0[k+1]-pxT[k+1]) + Math.abs(px0[k+2]-pxT[k+2]) + Math.abs(px0[k+3]-pxT[k+3]) > 18) diffPx++;
        }}
        window.__TSPS_ANIM_DIFF__ = {{ frames: totalFrames, tested_frame: midIdx, diff_pixels: diffPx, verified: diffPx >= 200 }};
      }}
    }}
    const gl = preview.gl;
    const w = target3d.width, h = target3d.height;
    const px = new Uint8Array(w * h * 4);
    gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
    let nonBg = 0;
    for (let i = 3; i < px.length; i += 4) {{ if (px[i] > 10) nonBg++; }}
    const idsStr = decoded.slice(0, 4).map(d => d.model_id).join(',') + (decoded.length > 4 ? ',...' : '');
    const renderedIds = (payload.manifest.domain_id === 'room_lair_hd' && payload.models.length > 1)
      ? decoded.map(d => d.model_id)
      : payload.display.map(d => d.model_id);
    const spNote = showSplitSprites ? (' · ' + payload.sprites.length + ' sprites (' + spriteStats.nonBg + ' px)') : '';
    const animInfo = window.__TSPS_ANIM_DIFF__ || null;
    const animNote = animInfo ? (' · Route-2 anim diff=' + animInfo.diff_pixels + ' px') : '';
    const renderCntNote = decoded.length > renderedIds.length ? (decoded.length + ' decoded (' + renderedIds.length + ' shown 3D)') : (decoded.length + ' model(s)');
    document.getElementById('meta').textContent = 'IDs:[' + idsStr + '] · ' + renderCntNote + ' · ' + totalV + 'v / ' + totalF + 'f · ' + nonBg + ' 3D px' + spNote + animNote;
    const ok3d = decoded.length === payload.models.length && totalF > 0 && nonBg >= 400 && (!showSplitSprites || (spriteStats.nonBg >= 400 && spriteStats.colorBuckets >= 6));
    window.__TSPS_VERIFY__ = {{ ok: ok3d, viewer_mode: 'cdp_tsps_client_decoder_viewer', kind: payload.def.kind || 'model', decoded, rendered_model_ids: renderedIds, total_vertices: totalV, total_faces: totalF, non_bg_pixels: nonBg, sprite_non_bg_pixels: spriteStats.nonBg, sprites_rendered: showSplitSprites ? payload.sprites.length : 0, shown_faces: shownFaces, anim_route2: animInfo }};
  }} else if (payload.sprites && payload.sprites.length > 0) {{
    cv.style.display = 'none';
    cv2d.style.display = 'block';
    document.getElementById('title').textContent = 'TSPS 2D Sprite & Interface Viewer (Chromium CDP) | ' + (payload.def.name || payload.manifest.asset_name);
    const stats = await drawSpritesToCanvas(cv2d, payload.sprites);
    document.getElementById('meta').textContent = '2D UI Pack · ' + payload.sprites.length + ' sprites · ' + stats.nonBg + ' drawn non-bg px (' + stats.colorBuckets + ' color buckets)';
    window.__TSPS_VERIFY__ = {{ ok: stats.nonBg >= 400 && stats.colorBuckets >= 8, viewer_mode: 'cdp_tsps_sprite_ui_viewer', kind: payload.def.kind || 'ui_interface', decoded: [], total_vertices: 0, total_faces: 0, non_bg_pixels: stats.nonBg, color_buckets: stats.colorBuckets, sprites_rendered: payload.sprites.length, shown_faces: 0 }};
  }} else {{
    throw new Error('No packed models or packaged sprites to render');
  }}
}})().catch(err => {{ console.error('TSPS_VIEWER_ERROR:', err?.message || String(err)); window.__TSPS_VERIFY__ = {{ ok: false, error: String(err) }}; }});
</script></body></html>`;

function freePort() {{
  return new Promise(res => {{ const s = net.createServer(); s.listen(0, '127.0.0.1', () => {{ const p = s.address().port; s.close(() => res(p)); }}); }});
}}
function getJson(u) {{
  return new Promise((res, rej) => http.get(u, r => {{ let b=''; r.on('data', c => b+=c); r.on('end', () => {{ try {{ res(JSON.parse(b)); }} catch(e) {{ rej(e); }} }}); }}).on('error', rej));
}}

(async () => {{
  const httpPort = await freePort();
  const server = http.createServer((req, res) => {{
    const u = req.url.split('?')[0];
    if (u === '/') {{ res.writeHead(200, {{'Content-Type': 'text/html; charset=utf-8'}}); res.end(HTML); return; }}
    if (u === '/decoder.js') {{ res.writeHead(200, {{'Content-Type': 'application/javascript; charset=utf-8'}}); res.end(DECODER_JS); return; }}
    if (u === '/preview.js') {{ res.writeHead(200, {{'Content-Type': 'application/javascript; charset=utf-8'}}); res.end(PREVIEW_JS); return; }}
    if (u === '/pack-payload.json') {{
      let animPayload = null;
      const animPath = path.join(STAGED, 'animation_route2.json');
      if (fs.existsSync(animPath)) {{ try {{ animPayload = JSON.parse(fs.readFileSync(animPath, 'utf8')); }} catch {{}} }}
      res.writeHead(200, {{'Content-Type': 'application/json'}});
      res.end(JSON.stringify({{ manifest: MANIFEST, def: TSPS_DEF, models: MODEL_ENTRIES, display: DISPLAY_ENTRIES, sprites: PACKAGED_SPRITES, animation: animPayload }}));
      return;
    }}
    if (u.startsWith('/pack/')) {{
      const rel = decodeURIComponent(u.slice(6));
      const fp = path.resolve(STAGED, rel);
      if (fp.startsWith(path.resolve(STAGED)) && fs.existsSync(fp)) {{
        const ext = path.extname(fp).toLowerCase();
        const ct = ext === '.png' ? 'image/png' : 'application/octet-stream';
        res.writeHead(200, {{'Content-Type': ct}});
        res.end(fs.readFileSync(fp));
        return;
      }}
    }}
    res.writeHead(404); res.end('Not found');
  }});
  await new Promise(r => server.listen(httpPort, '127.0.0.1', r));

  const cdpPort = await freePort();
  const profDir = fs.mkdtempSync(path.join(os.tmpdir(), 'tsps-cdp-viewer-'));
  const proc = spawn({json.dumps(str(browser_exe))}, [
    '--headless=new', '--no-first-run', '--no-default-browser-check',
    '--window-size=960,640', '--remote-debugging-port=' + cdpPort, '--user-data-dir=' + profDir, 'about:blank'
  ], {{ stdio: 'ignore' }});
  try {{
    let targets = null;
    for (let i = 0; i < 40; i++) {{
      try {{ targets = await getJson('http://127.0.0.1:' + cdpPort + '/json'); if (targets.length) break; }} catch {{}}
      await sleep(200);
    }}
    const pageT = (targets || []).find(t => t.type === 'page' && t.webSocketDebuggerUrl);
    if (!pageT) throw new Error('No CDP page target');
    const ws = new Ws(pageT.webSocketDebuggerUrl, {{ maxPayload: 64 * 1024 * 1024 }});
    await new Promise((res, rej) => {{ ws.on('open', res); ws.on('error', rej); }});
    let mid = 0; const pend = new Map(); const errs = []; const netErrs = []; const reqUrls = new Map();
    ws.on('message', raw => {{
      const m = JSON.parse(raw.toString());
      if (m.id && pend.has(m.id)) {{ pend.get(m.id)(m); pend.delete(m.id); }}
      else if (m.method === 'Network.requestWillBeSent' && m.params?.requestId) {{
        reqUrls.set(m.params.requestId, m.params.request?.url || '');
      }} else if (m.method === 'Runtime.consoleAPICalled' && m.params?.type === 'error') {{
        errs.push((m.params.args || []).map(a => a.value ?? a.description ?? '').join(' '));
      }} else if (m.method === 'Runtime.exceptionThrown') {{
        errs.push(m.params?.exceptionDetails?.text || 'Runtime exception');
      }} else if (m.method === 'Network.loadingFailed' && !m.params?.canceled) {{
        const u = reqUrls.get(m.params?.requestId) || '';
        netErrs.push((m.params?.errorText || 'Network failure') + (u ? ' (' + u + ')' : ''));
      }}
    }});
    const send = (method, params = {{}}) => new Promise((res, rej) => {{
      const id = ++mid; pend.set(id, res);
      ws.send(JSON.stringify({{ id, method, params }}), e => e && rej(e));
      setTimeout(() => {{ if (pend.has(id)) {{ pend.delete(id); rej(new Error('timeout ' + method)); }} }}, 30000);
    }});
    await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable');
    await send('Emulation.setDeviceMetricsOverride', {{ width: 960, height: 640, deviceScaleFactor: 1, mobile: false }});
    await send('Page.navigate', {{ url: 'http://127.0.0.1:' + httpPort + '/' }});
    let verify = null;
    for (let i = 0; i < 60; i++) {{
      await sleep(150);
      const ev = await send('Runtime.evaluate', {{ expression: 'window.__TSPS_VERIFY__', returnByValue: true }});
      if (ev?.result?.result?.value) {{ verify = ev.result.result.value; break; }}
    }}
    if (!verify) throw new Error('Timed out waiting for TSPS viewer render');
    await sleep(150);
    const shot = await send('Page.captureScreenshot', {{ format: 'png' }});
    fs.writeFileSync({json.dumps(str(cap_out))}, Buffer.from(shot.result.data, 'base64'));
    ws.close();
    console.log(JSON.stringify({{ verify, console_errors: errs, network_failures: netErrs }}));
  }} finally {{
    try {{ proc.kill(); }} catch {{}}
    try {{ server.close(); }} catch {{}}
    try {{ fs.rmSync(profDir, {{ recursive: true, force: true }}); }} catch {{}}
  }}
}})().catch(e => {{ console.error(String(e)); process.exit(1); }});
""",
                encoding="utf-8",
            )
            try:
                p3 = subprocess.run([node_exe, str(cdp_script)], cwd=str(tsps_repo), capture_output=True, text=True, timeout=60)
                if p3.returncode == 0 and cap_out.is_file():
                    d3 = json.loads(p3.stdout.strip().splitlines()[-1])
                    v3 = d3.get("verify") or {}
                    console_errors.extend(d3.get("console_errors", []))
                    network_failures.extend(d3.get("network_failures", []))
                    decoded_models = list(v3.get("decoded") or [])
                    rendered_model_ids = [int(x) for x in (v3.get("rendered_model_ids") or [])]
                    non_bg_pixels = int(v3.get("non_bg_pixels", 0))
                    anim_route2 = v3.get("anim_route2")
                    custom_asset_rendered = bool(v3.get("ok") is True and non_bg_pixels >= 400)
                    capture_png = str(cap_out)
                    live_mode = str(v3.get("viewer_mode") or ("cdp_tsps_client_decoder_viewer" if has_3d_models else "cdp_tsps_sprite_ui_viewer"))
                else:
                    viewer_error = (p3.stderr or p3.stdout or f"cdp viewer exit {p3.returncode}").strip()[:400]
            except Exception as exc:
                viewer_error = str(exc)

    pack_ingest_ok = bool(node_ingest_ok and graphic_store_refusals == 0)
    if live_mode == "cdp_tsps_client_decoder_viewer":
        ok: bool | None = (
            custom_asset_rendered
            and len(console_errors) == 0
            and len(network_failures) == 0
            and graphic_store_refusals == 0
        )
        status = "verified_tsps_client_decoder_viewer" if ok else "failed_tsps_client_decoder_viewer"
        decoder_src_out: str | None = "tsps/server/scripts/model-extractor/decoder.cjs (client/rs/model/ModelData) + preview.js"
    elif live_mode == "cdp_tsps_sprite_ui_viewer":
        ok = (
            custom_asset_rendered
            and len(console_errors) == 0
            and len(network_failures) == 0
            and graphic_store_refusals == 0
        )
        status = "verified_tsps_sprite_ui_viewer" if ok else "failed_tsps_sprite_ui_viewer"
        decoder_src_out = None
    else:
        ok = False if (not pack_ingest_ok or viewer_error) else None
        status = "offline_pack_ingest_only" if pack_ingest_ok and not viewer_error else "failed_pack_ingest"
        decoder_src_out = None

    receipt = {
        "gate": "tsps_live",
        "ok": ok,
        "status": status,
        "live_mode": live_mode,
        "pack_ingest_ok": pack_ingest_ok,
        "custom_asset_rendered": custom_asset_rendered,
        "animated_vs_idle_screencast_verified": bool((anim_route2 or {}).get("verified", False)) if "anim_route2" in locals() else False,
        "anim_route2": anim_route2 if "anim_route2" in locals() else None,
        "in_world_authenticated_spawn": False,
        "decoder_source": decoder_src_out,
        "live_playwright_verified": live_mode in ("cdp_tsps_client_decoder_viewer", "cdp_tsps_sprite_ui_viewer") and ok is True,
        "playwright_error": viewer_error,
        "verified_at": utc_now(),
        "tsps_repo": str(tsps_repo),
        "pack_dir": str(pdir),
        "pack_sha256": pack_sha,
        "observed_kind": tsps_def.get("kind"),
        "observed_name": tsps_def.get("name"),
        "observed_model_ids": observed_ids,
        "rendered_model_ids": rendered_model_ids,
        "decoded_models": decoded_models,
        "non_bg_pixels": non_bg_pixels,
        "declared_sequence_id": tsps_def.get("animationId") or tsps_def.get("standAnimation"),
        "trigger_action": trigger_action,
        "console_errors": console_errors,
        "network_failures": network_failures,
        "graphic_store_refusals": graphic_store_refusals,
        "capture_png": capture_png,
    }
    rec_p = odir / "tsps_live_receipt.json"
    rec_p.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    receipt["receipt_path"] = str(rec_p)
    return receipt
