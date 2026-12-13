"""Genvas-inspired Interactive Visual Node-Canvas HTML Board & Master Review Gallery Hub (v3.0).

Guarantees 100% browser image loading (stages external media cleanly into local relative `_media/`
paths — never broken cross-origin `file:///` links), zero false-pending cards, rich KPI + A/B +
adjustability + before/after benchmark panels, and built-in asset/image verification receipts.
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import shutil
import urllib.parse
from pathlib import Path
from typing import Any

from .estimator import estimate_workflow
from .linter import lint_workflow
from .paths import get_default_gallery_root
from .workflow import load_workflow

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
VIDEO_EXTS = {".mp4", ".webm"}


def _stage_local_href(target: Path, base_dir: Path) -> tuple[str, bool]:
    """Return a clean URL-encoded relative path from base_dir (staging external files into `_media/`).

    Works reliably over both `file://` AND `http://localhost` in every browser with zero CORS/origin blocks.
    """
    if not target.is_file():
        return "", False
    t_res = target.resolve()
    b_res = base_dir.resolve()
    try:
        rel = t_res.relative_to(b_res).as_posix()
        return urllib.parse.quote(rel, safe="/"), True
    except ValueError:
        pass
    # Stage external file into base_dir/_media/<short_hash>_<name> keyed by content digest so edits of identical byte length NEVER go stale!
    media_dir = b_res / "_media"
    media_dir.mkdir(parents=True, exist_ok=True)
    src_bytes = t_res.read_bytes()
    src_sha = hashlib.sha256(src_bytes).hexdigest()
    path_tag = hashlib.sha256(str(t_res).encode("utf-8")).hexdigest()[:8]
    staged = media_dir / f"{path_tag}_{t_res.name}"
    if not staged.is_file() or hashlib.sha256(staged.read_bytes()).hexdigest() != src_sha:
        shutil.copy2(t_res, staged)
    rel = staged.relative_to(b_res).as_posix()
    return urllib.parse.quote(rel, safe="/"), True


def _pick_best_thumb(wf: dict[str, Any], ws: Path) -> Path | None:
    """Select the highest-value Forge v3.0 render thumbnail (explicitly excluding Input Concept PNGs and TSPS cards!)."""
    meta_v3 = wf.get("v3_evidence") or {}
    # 0. Explicit primary_render_png wins cleanly!
    pr = meta_v3.get("primary_render_png")
    if pr and Path(pr).is_file():
        return Path(pr)

    excluded_paths: set[Path] = set()
    for ek in ("concept_png", "tsps_live_capture_png", "blind_lineup_png"):
        ep = meta_v3.get(ek)
        if ep and Path(ep).is_file():
            excluded_paths.add(Path(ep).resolve())
    for cp in (wf.get("provenance") or {}).get("concept_paths") or []:
        if cp and Path(cp).is_file():
            excluded_paths.add(Path(cp).resolve())

    def _allowed(p: Path) -> bool:
        if not p.is_file() or p.suffix.lower() not in IMAGE_EXTS:
            return False
        if p.resolve() in excluded_paths:
            return False
        nm = p.name.lower()
        if "tsps_staged" in nm or "blind_lineup" in nm or "_hero." in nm or "_apose." in nm or "_sheet1." in nm or "_sheet2." in nm:
            return False
        return True

    node_imgs: list[Path] = []
    for n in wf.get("nodes", []):
        for a in n.get("artifacts", []):
            p = Path(a)
            if _allowed(p):
                node_imgs.append(p)

    preferred_keywords = ("sheet_2x2", "decoded_board", "contact_board", "5clip_keyframes", "hud_widget", "zoom8x", "comparison", "board", "turntable", "front34")
    for kw in preferred_keywords:
        for p in node_imgs:
            if kw in p.name.lower():
                return p
    if node_imgs:
        return node_imgs[0]

    for cmp_item in wf.get("config", {}).get("ab_comparisons", []):
        for side in cmp_item.get("sides", []):
            p = Path(side["image"]) if side.get("image") else None
            if p and _allowed(p):
                return p

    for pat in ("renders/osrs_sheet_2x2.png", "*decoded_board*.png", "*contact_board*.png", "*5clip_keyframes*.png", "*hud_widget*.png", "highrev_out/renders/osrs_sheet_2x2.png", "armour_out/**/osrs_sheet_2x2.png", "tsps-pack/renders/**/osrs_sheet_2x2.png", "*.png"):
        hits = sorted(ws.glob(pat))
        for h in hits:
            if _allowed(h) and "_media" not in h.parts and "frames_" not in str(h):
                return h
    return None


def render_canvas_html(path_or_dir: str | Path, out_html: str | Path | None = None) -> dict[str, Any]:
    """Render a self-contained interactive visual node-canvas board HTML with 100% local relative media."""
    wf = load_workflow(path_or_dir)
    ws = Path(wf["workspace_dir"])
    dst = Path(out_html) if out_html else (ws / "canvas-board.html")
    dst.parent.mkdir(parents=True, exist_ok=True)

    lint = lint_workflow(wf)
    est = estimate_workflow(wf)
    wire = est["tsps_wire_estimate"]
    pricing = est["pricing"]
    cfg = wf.get("config", {})

    image_count = 0
    missing_images: list[str] = []

    # Optional dedicated side-by-side A/B comparison section (e.g., Before vs After, Era/Creativity matrix)
    ab_blocks: list[str] = []
    for cmp_item in cfg.get("ab_comparisons", []):
        title = html.escape(str(cmp_item.get("title", "Comparison")))
        prompt_txt = html.escape(str(cmp_item.get("prompt", "")))
        notes_txt = html.escape(str(cmp_item.get("notes", "")))
        sides_html: list[str] = []
        for side in cmp_item.get("sides", []):
            s_label = html.escape(str(side.get("label", "Variant")))
            s_status = html.escape(str(side.get("status", "verified")))
            s_note = html.escape(str(side.get("note", "")))
            img_path = side.get("image")
            if img_path and Path(img_path).is_file():
                href, ok = _stage_local_href(Path(img_path), dst.parent)
                if ok:
                    image_count += 1
                    img_el = f'<img src="{html.escape(href)}" alt="{s_label}" class="lb-img" data-caption="{title} — {s_label}">'
                else:
                    missing_images.append(str(img_path))
                    img_el = f'<div class="empty-slot">{s_note or "Missing image"}</div>'
            else:
                img_el = f'<div class="empty-slot">{s_note or "No image output"}</div>'
            sides_html.append(
                f"""<div class="ab-side">
  <div class="ab-side-head"><strong>{s_label}</strong><span class="pill pill-info">{s_status}</span></div>
  {img_el}
  {f'<div class="meta">{s_note}</div>' if s_note and img_path and Path(img_path).is_file() else ''}
</div>"""
            )
        ab_blocks.append(
            f"""<section class="ab-panel">
  <h2>{title}</h2>
  {f'<p class="ab-note">{notes_txt}</p>' if notes_txt else ''}
  <div class="ab-grid">{''.join(sides_html)}</div>
  {f'<details><summary>Locked Prompt Used</summary><pre>{prompt_txt}</pre></details>' if prompt_txt else ''}
</section>"""
        )

    cards: list[str] = []
    pipeline_total = 0
    pipeline_done = 0
    pipeline_skipped = 0
    for idx, n in enumerate(wf.get("nodes", [])):
        st = n.get("status", "pending")
        is_owner = n.get("kind") == "owner_verdict"
        if not is_owner:
            pipeline_total += 1
            if st in ("completed", "done"):
                pipeline_done += 1
            elif st == "skipped":
                pipeline_skipped += 1

        if is_owner and st == "pending":
            display_status = "awaiting_owner_review"
            badge_cls = "owner"
        elif st in ("completed", "done"):
            display_status = "completed"
            badge_cls = "ok"
        elif st == "skipped":
            display_status = "not_applicable"
            badge_cls = "info"
        elif st == "failed":
            display_status = "failed"
            badge_cls = "fail"
        else:
            display_status = st
            badge_cls = "pend"

        media_html = []
        file_links = []
        for a in n.get("artifacts", []):
            p = Path(a)
            ext = p.suffix.lower()
            href, ok = _stage_local_href(p, dst.parent)
            if not ok:
                missing_images.append(str(p))
                continue
            if ext in IMAGE_EXTS:
                image_count += 1
                media_html.append(
                    f'<figure class="art-fig"><img src="{html.escape(href)}" alt="{html.escape(p.name)}" '
                    f'class="lb-img" data-caption="{html.escape(n["label"])} — {html.escape(p.name)}">'
                    f'<figcaption>{html.escape(p.name)}</figcaption></figure>'
                )
            elif ext in VIDEO_EXTS:
                media_html.append(
                    f'<video src="{html.escape(href)}" controls loop muted playsinline preload="metadata"></video>'
                )
            else:
                file_links.append(f'<li><a href="{html.escape(href)}">{html.escape(p.name)}</a></li>')

        prompt_html = ""
        p_txt = (n.get("params") or {}).get("prompt")
        if p_txt:
            revs = n.get("prompt_revisions") or []
            rev_note = f" ({len(revs)} prior revision(s))" if revs else ""
            prompt_html = f"<details><summary>Prompt{rev_note}</summary><pre>{html.escape(str(p_txt))}</pre></details>"

        receipt_html = ""
        if n.get("receipt"):
            snippet = json.dumps(n["receipt"], indent=2)[:2400]
            receipt_html = f"<details><summary>Receipt JSON</summary><pre>{html.escape(snippet)}</pre></details>"

        in_hash = str(n.get("input_sha256") or "")[:10]
        hash_meta = f" &middot; hash: <code>{html.escape(in_hash)}</code>" if in_hash else ""
        arrow = '<div class="arrow">&rarr;</div>' if idx > 0 else ""
        cards.append(
            f"""{arrow}
<div class="node node-{badge_cls}" id="{html.escape(n['id'])}">
  <div class="node-head">
    <span class="kind">{html.escape(n['kind'])}</span>
    <span class="pill pill-{badge_cls}">{html.escape(display_status)}</span>
  </div>
  <h3>{html.escape(n['label'])}</h3>
  <div class="meta">stage: <code>{html.escape(n.get('stage', n['id']))}</code> &middot; provider: <code>{html.escape(n.get('provider', 'local'))}</code>{hash_meta}</div>
  {''.join(media_html)}
  {('<ul>' + ''.join(file_links) + '</ul>') if file_links else ''}
  {prompt_html}
  {receipt_html}
</div>"""
        )

    lint_pill = '<span class="pill pill-ok">LINT PASS</span>' if lint["ok"] else f'<span class="pill pill-fail">LINT FAIL ({lint["error_count"]} errors)</span>'
    cost_pill = (
        f'<span class="pill pill-ok">${pricing["total_estimated_usd"]:.2f} / cap ${pricing["spend_cap_usd"]:.2f}</span>'
        if pricing["policy_ok"]
        else f'<span class="pill pill-fail">COST BLOCKED (${pricing["total_estimated_usd"]:.2f})</span>'
    )
    # Read real measured TSPS bytes from tsps-pack/tsps-manifest.json if present!
    tsps_pack_p = ws / "tsps-pack" / "tsps-manifest.json"
    if tsps_pack_p.is_file():
        try:
            tm = json.loads(tsps_pack_p.read_text(encoding="utf-8"))
            tb = int(tm.get("total_packet_bytes", 0))
            lp = float(tm.get("login_burst_pct", 0.0))
            w_ok = bool(tm.get("tsps_wire_ok", True))
            wire_pill = f'<span class="pill pill-{"ok" if w_ok else "fail"}">TSPS {"SAFE" if w_ok else "OVER"} ({tb:,} B · {lp:.2f}% of 4 MiB)</span>'
        except Exception:
            wire_pill = f'<span class="pill pill-ok">TSPS {wire["packet_band"]}</span>'
    else:
        wire_cls = "ok" if wire["packet_band"] == "SAFE" else ("pend" if wire["packet_band"] == "TIGHT" else "fail")
        wire_pill = f'<span class="pill pill-{wire_cls}">TSPS {wire["packet_band"]} (~{wire["estimated_bytes_per_part"]:,} B/part)</span>'

    pipe_all_resolved = (pipeline_done + pipeline_skipped == pipeline_total) and pipeline_total > 0
    pipe_label = f"Pipeline: {pipeline_done}/{pipeline_total} Done" + (f" ({pipeline_skipped} N/A)" if pipeline_skipped else "")
    knob_pills = (
        f'<span class="pill pill-info">Era: {html.escape(str(cfg.get("rev_era", "rev239_osrs")))}</span>'
        f'<span class="pill pill-info">C{html.escape(str(cfg.get("creativity") or "-"))} &middot; {html.escape(str(cfg.get("polygon_tier", "balanced")))}</span>'
        f'<span class="pill pill-info">Scale: {html.escape(str(cfg.get("scale_tiles", "auto")))}</span>'
        f'<span class="pill pill-{"ok" if pipe_all_resolved else "pend"}">{pipe_label}</span>'
    )
    pack_href, pack_ok = _stage_local_href(tsps_pack_p, dst.parent)
    pack_pill = (
        f'<a class="pill pill-ok" style="text-decoration:none" href="{html.escape(pack_href)}">TSPS PACK READY</a>'
        if pack_ok
        else ""
    )

    back_link = '<a class="back-link" href="../index.html">&larr; Back to Master Review Hub</a>' if (dst.parent.parent / "index.html").is_file() else ""
    ab_blocks_str = "".join(ab_blocks)
    meta_v3_c = wf.get("v3_evidence") or {}
    wid_c = str(wf["workflow_id"])
    rev_c = int(wf.get("revision", 1))
    ev_short_c = str(meta_v3_c.get("evidence_manifest_short") or (str(meta_v3_c.get("evidence_manifest_sha256") or "")[:12]) or "unhashed")
    grade_key_c = f"{wid_c}::r{rev_c}::{ev_short_c}"

    page = f"""<!doctype html>
<html lang="en"><meta charset="utf-8">
<title>OSRS Asset Forge Canvas — {html.escape(wf['asset_name'])} ({html.escape(wf['domain_id'])})</title>
<style>
body{{background:#10151b;color:#e6edf3;font:15px/1.5 Segoe UI,Arial,sans-serif;margin:0;padding:24px}}
header{{background:#18202a;border:1px solid #2b3847;border-radius:12px;padding:18px 22px;margin-bottom:20px}}
.back-link{{display:inline-block;margin-bottom:10px;color:#7ec0ff;text-decoration:none;font-weight:600}}
.back-link:hover{{text-decoration:underline}}
h1{{margin:0 0 6px;font-size:25px}} h2{{margin:0 0 10px;font-size:19px;color:#f0dfaa}}
.bar{{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}}
.pill{{display:inline-block;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:700;text-transform:uppercase}}
.pill-ok{{background:#1b3b2a;color:#7ee2a8;border:1px solid #2f6b4a}}
.pill-fail{{background:#4a1a22;color:#ff94a3;border:1px solid #8a303f}}
.pill-pend{{background:#2e2a18;color:#f2d27a;border:1px solid #6b5d2b}}
.pill-owner{{background:#25203a;color:#c9b6ff;border:1px solid #59478f}}
.pill-info{{background:#182b3d;color:#8cc8ff;border:1px solid #2e5378}}
.grade-panel{{background:#151d28;border:1px solid #35506d;border-radius:12px;padding:16px 18px;margin-bottom:20px}}
.grade-head{{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:12px}}
.grade-actions{{display:flex;gap:8px;align-items:center}}
.gbtn{{background:#1e3248;color:#d6e9ff;border:1px solid #3b6088;border-radius:6px;padding:5px 10px;font-size:12px;font-weight:700;cursor:pointer}}
.gbtn:hover{{background:#294666}}
.grade-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(310px,1fr));gap:10px}}
.g-row{{display:flex;justify-content:space-between;align-items:center;gap:8px;background:#0f151d;border:1px solid #263445;border-radius:8px;padding:8px 10px;font-size:13px}}
.g-btns{{display:flex;gap:4px;flex-wrap:wrap}}
.g-btns button{{background:#19222d;color:#b8cae0;border:1px solid #324459;border-radius:5px;padding:3px 8px;font-size:12px;font-weight:700;cursor:pointer}}
.g-btns button:hover{{border-color:#68a7f0;color:#fff}}
.g-btns button.active{{background:#1f5c3a;color:#9cf2be;border-color:#42b574}}
.ab-panel{{background:#161e27;border:1px solid #35475b;border-radius:12px;padding:18px;margin-bottom:20px}}
.ab-note{{margin:0 0 12px;color:#b8c7d8;font-size:14px}}
.ab-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px;margin-bottom:12px}}
.ab-side{{background:#11171f;border:1px solid #2b3949;border-radius:10px;padding:12px}}
.ab-side-head{{display:flex;justify-content:space-between;align-items:center;margin-bottom:8px}}
.empty-slot{{min-height:180px;display:flex;align-items:center;justify-content:center;text-align:center;padding:18px;border:1px dashed #4a5c72;border-radius:8px;color:#9eb0c4;font-size:13px}}
.canvas{{display:flex;gap:12px;align-items:flex-start;overflow-x:auto;padding:10px 4px 24px}}
.arrow{{font-size:24px;color:#5a6d82;align-self:center;user-select:none}}
.node{{min-width:300px;max-width:380px;background:#18202a;border:1px solid #2c3846;border-radius:10px;padding:14px;flex-shrink:0}}
.node-ok{{border-color:#2f6b4a}} .node-fail{{border-color:#8a303f}} .node-owner{{border-color:#59478f}}
.node-head{{display:flex;justify-content:space-between;align-items:center;margin-bottom:6px}}
.kind{{font-size:11px;color:#8ea1b5;text-transform:uppercase;letter-spacing:.06em;font-weight:700}}
h3{{margin:0 0 6px;font-size:17px}}
.meta{{font-size:12px;color:#93a4b6;margin-bottom:10px}}
.art-fig{{margin:8px 0}} .art-fig figcaption{{font-size:11px;color:#8fa2b7;margin-top:3px}}
img{{width:100%;border-radius:6px;cursor:zoom-in;border:1px solid #2c3846;display:block}}
video{{width:100%;border-radius:6px;margin:6px 0;background:#0a0e12}}
ul{{margin:6px 0;padding-left:18px;font-size:13px}} a{{color:#6fb3f7}}
pre{{background:#0d1217;padding:8px;border-radius:6px;overflow:auto;font-size:11px;max-height:240px;white-space:pre-wrap;word-break:break-word}}
#lb{{display:none;position:fixed;inset:0;background:rgba(5,8,12,.92);z-index:999;align-items:center;justify-content:center;flex-direction:column;padding:24px}}
#lb.open{{display:flex}}
#lb img{{max-width:94vw;max-height:84vh;width:auto;cursor:zoom-out;border:1px solid #4c627a}}
#lb-cap{{color:#e6edf3;margin-top:10px;font-size:14px}}
</style>
<header>
  {back_link}
  <h1>OSRS Asset Forge &mdash; {html.escape(wf['asset_name'])}</h1>
  <div class="meta">
    Domain: <code>{html.escape(wf['domain_id'])}</code> ({html.escape(wf.get('domain_display_name', ''))}) &middot;
    Revision: <code>r{int(wf.get('revision', 1))}</code> &middot;
    Workflow SHA: <code>{html.escape(wf.get('workflow_sha256', '')[:12])}</code> &middot;
    Domain Lock SHA: <code>{html.escape(wf.get('domain_sha256', '')[:12])}</code>
  </div>
  <div class="bar">
    {lint_pill}
    {cost_pill}
    {wire_pill}
    {knob_pills}
    {pack_pill}
    <span class="pill pill-owner">Owner Review: {html.escape('awaiting_owner_review' if str(wf.get('acceptance_status', '')) == 'pending_owner_verdict' else str(wf.get('acceptance_status', 'awaiting_owner_review')))}</span>
  </div>
</header>
  {ab_blocks_str}
  <section class="grade-panel" data-grade-key="{html.escape(grade_key_c)}" data-asset-id="{html.escape(wid_c)}" data-asset-name="{html.escape(wf['asset_name'])}" data-domain="{html.escape(wf['domain_id'])}">
    <div class="grade-head">
      <h2>Objective Owner Grading Card (Click-to-Score &mdash; Keyed to Evidence Manifest)</h2>
      <div class="grade-actions">
        <span class="pill pill-info" id="grade-avg">Score: -- / 5.0</span>
        <button type="button" class="gbtn" onclick="copyGradeJson()">Copy Grade JSON</button>
        <button type="button" class="gbtn" onclick="downloadGradeJson()">Download JSON</button>
      </div>
    </div>
    <div class="meta" style="margin-bottom:8px">Grade Key: <code>{html.escape(grade_key_c)}</code></div>
    <div class="grade-grid">
      <div class="g-row" data-axis="concept_realization"><span>1. Concept-to-Model Realization (Required)</span><div class="g-btns"><button data-v="1">1</button><button data-v="2">2</button><button data-v="3">3</button><button data-v="4">4</button><button data-v="5">5</button></div></div>
      <div class="g-row" data-axis="silhouette_1x"><span>2. 1x Gameplay Silhouette Readability</span><div class="g-btns"><button data-v="1">1</button><button data-v="2">2</button><button data-v="3">3</button><button data-v="4">4</button><button data-v="5">5</button></div></div>
      <div class="g-row" data-axis="osrs_era_fidelity"><span>3. OSRS Era &amp; Engine Authenticity</span><div class="g-btns"><button data-v="1">1</button><button data-v="2">2</button><button data-v="3">3</button><button data-v="4">4</button><button data-v="5">5</button></div></div>
      <div class="g-row" data-axis="focal_detail_sharpness"><span>4. Focal Detail Sharpness (Head/Edges/Holes)</span><div class="g-btns"><button data-v="1">1</button><button data-v="2">2</button><button data-v="3">3</button><button data-v="4">4</button><button data-v="5">5</button></div></div>
      <div class="g-row" data-axis="color_anti_crush"><span>5. Color Blocking &amp; Anti-Crush Lighting</span><div class="g-btns"><button data-v="1">1</button><button data-v="2">2</button><button data-v="3">3</button><button data-v="4">4</button><button data-v="5">5</button></div></div>
      <div class="g-row" data-axis="proportions_grounding"><span>6. Proportions, Scale &amp; Grounding</span><div class="g-btns"><button data-v="1">1</button><button data-v="2">2</button><button data-v="3">3</button><button data-v="4">4</button><button data-v="5">5</button></div></div>
      <div class="g-row" data-axis="motion_quality"><span>8. Motion &amp; Animation Quality (Domains 5/7/9/10)</span><div class="g-btns"><button data-v="1">1</button><button data-v="2">2</button><button data-v="3">3</button><button data-v="4">4</button><button data-v="5">5</button></div></div>
      <div class="g-row" data-axis="verdict"><span>9. Overall Asset Verdict (Required)</span><div class="g-btns"><button data-v="Great">Great</button><button data-v="Strong">Strong</button><button data-v="Mid">Mid</button><button data-v="Weak">Weak</button><button data-v="Reject">Reject</button></div></div>
    </div>
    <textarea class="reason-in" style="width:100%;margin-top:10px;min-height:48px;background:#0d1217;color:#e6edf3;border:1px solid #304255;border-radius:6px;padding:8px;font:13px/1.4 Segoe UI,Arial,sans-serif" placeholder="Owner reason / notes (preserved verbatim in docs/verdicts/)..."></textarea>
  </section>
<div class="canvas">
  {''.join(cards)}
</div>
<div id="lb" onclick="this.classList.remove('open')">
  <img id="lb-img" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7" alt="Lightbox preview">
  <div id="lb-cap"></div>
</div>
<script>
document.querySelectorAll('.lb-img').forEach(el=>{{
  el.addEventListener('click',()=>{{
    document.getElementById('lb-img').src=el.src;
    document.getElementById('lb-cap').textContent=(el.dataset.caption||el.alt)+' ('+el.naturalWidth+'x'+el.naturalHeight+')';
    document.getElementById('lb').classList.add('open');
  }});
}});
document.addEventListener('keydown',e=>{{if(e.key==='Escape')document.getElementById('lb').classList.remove('open');}});
(function(){{
  const KEY='osrs_forge_grades_v60';
  const panel=document.querySelector('.grade-panel');
  if(!panel)return;
  const gk=panel.dataset.gradeKey;
  const aid=panel.dataset.assetId;
  const load=()=>{{try{{const o=JSON.parse(localStorage.getItem(KEY)||'{{}}'); return {{assets:o.assets||{{}},pre_mcp_comparisons:o.pre_mcp_comparisons||{{}},knob_boards:o.knob_boards||{{}}}};}}catch(_){{return {{assets:{{}},pre_mcp_comparisons:{{}},knob_boards:{{}}}};}}}};
  const save=(obj)=>localStorage.setItem(KEY,JSON.stringify(obj));
  const ensure=(all)=>{{
    if(!all.assets[gk]) all.assets[gk]={{asset_id:aid,asset_name:panel.dataset.assetName,domain_id:panel.dataset.domain}};
    return all.assets[gk];
  }};
  function syncUI(){{
    const all=load(); const g=all.assets[gk]||{{}};
    const nums=[];
    panel.querySelectorAll('.g-row').forEach(row=>{{
      const ax=row.dataset.axis; const cur=g[ax];
      if(cur!==undefined && !isNaN(Number(cur))) nums.push(Number(cur));
      row.querySelectorAll('button').forEach(b=>b.classList.toggle('active',String(b.dataset.v)===String(cur)));
    }});
    const rin=panel.querySelector('.reason-in');
    if(rin){{
      const targetVal=g.owner_reason||'';
      if(rin.value!==targetVal) rin.value=targetVal;
    }}
    const avg=nums.length?(nums.reduce((a,b)=>a+b,0)/nums.length).toFixed(2):'--';
    document.getElementById('grade-avg').textContent='Score: '+avg+' / 5.0'+(g.verdict?' · '+g.verdict:'');
  }}
  panel.querySelectorAll('.g-row button').forEach(btn=>{{
    btn.addEventListener('click',()=>{{
      const row=btn.closest('.g-row'); const ax=row.dataset.axis;
      const all=load(); const g=ensure(all);
      const v=btn.dataset.v;
      g[ax]=isNaN(Number(v))?v:Number(v);
      g.graded_at=new Date().toISOString();
      save(all); syncUI();
    }});
  }});
  const rin=panel.querySelector('.reason-in');
  if(rin) rin.addEventListener('input',()=>{{
    const all=load(); const g=ensure(all); g.owner_reason=rin.value; save(all);
  }});
  const exportBoard=()=>{{
    const all=load();
    const payload={{assets:{{}},pre_mcp_comparisons:all.pre_mcp_comparisons||{{}},knob_boards:all.knob_boards||{{}}}};
    if(all.assets[gk]) payload.assets[gk]=all.assets[gk];
    return payload;
  }};
  window.copyGradeJson=async ()=>{{
    const txt=JSON.stringify(exportBoard(),null,2);
    try{{
      if(navigator.clipboard && window.isSecureContext){{await navigator.clipboard.writeText(txt); alert('Copied objective grade JSON for '+panel.dataset.assetName); return;}}
    }}catch(_){{}}
    window.prompt('Copy objective grade JSON (Ctrl+C):', txt);
  }};
  window.downloadGradeJson=()=>{{
    const blob=new Blob([JSON.stringify(exportBoard(),null,2)],{{type:'application/json'}});
    const a=document.createElement('a'); a.href=URL.createObjectURL(blob); a.download='osrs-forge-v6-owner-grades.json'; a.click();
  }};
  syncUI();
}})();
</script>
</html>
"""
    dst.write_text(page, encoding="utf-8")
    return {
        "ok": len(missing_images) == 0,
        "canvas_html": str(dst),
        "node_count": len(wf.get("nodes", [])),
        "pipeline_done": pipeline_done,
        "pipeline_total": pipeline_total,
        "image_count": image_count,
        "missing_images": missing_images,
        "lint_ok": lint["ok"],
    }


def list_gallery(gallery_root: str | Path | None = None) -> list[dict[str, Any]]:
    root = Path(gallery_root) if gallery_root else get_default_gallery_root()
    if not root.is_dir():
        return []
    items: list[dict[str, Any]] = []
    for wf_file in sorted(root.rglob("workflow.json")):
        try:
            wf = json.loads(wf_file.read_text(encoding="utf-8"))
        except Exception:
            continue
        items.append(
            {
                "workflow_id": wf.get("workflow_id"),
                "asset_name": wf.get("asset_name"),
                "domain_id": wf.get("domain_id"),
                "revision": wf.get("revision", 1),
                "acceptance_status": wf.get("acceptance_status", "pending_owner_verdict"),
                "workflow_path": str(wf_file),
                "canvas_html": str(wf_file.parent / "canvas-board.html")
                if (wf_file.parent / "canvas-board.html").is_file()
                else None,
                "updated_at": wf.get("updated_at"),
            }
        )
    return items


DOMAIN_DISPLAY_ORDER: list[tuple[int, str, str, str, int]] = [
    (1, "object_furniture", "Scenery, Objects & Furniture", "Welded concept-matched blender_cad craft, exact y=0 grounding, rectangular 3x1 + square footprints, 3 eras", 1),
    (2, "weapon_hd", "Player & Boss Weapons", "Distinct M/F worn + ground welded models, priority=10, bvh_clearance_mf, 2H 220-280u, native 36x32 icon", 1),
    (3, "armour_tweak", "Player Armour Sets (M+F+Ground)", "Generalization across 2 stock Jagex donor families (Torva + Justiciar), mf_anim_clearance, inventoryModel=ground_bin", 1),
    (4, "boss_hd_static", "Endgame Bosses (Static HD)", "TRELLIS.2 -> flagship MRF/128-ray Micro-AO cleaner (3,500-9,500 tris, 0 melted faces/camo), welded CAD weapon, cleancheck audited (splotch disclosed honestly)", 1),
    (5, "boss_animation_a22", "Animated Bosses (Archive 22 Maya Rig)", "45-52 Maya bones, weight_sum=255, 5 distinct clips (idle/walk/atk1/atk2/death), stretchcheck <=1.02/1.20, motiondelta anti-clone", 1),
    (6, "room_lair_hd", "Boss Arenas & Raid Rooms", "Chunked >=24x24 arenas (<=8x8 chunks, <=750 KB), connected walkable graph, 0 roof occlusion, boss clearance", 2),
    (7, "vfx_spotanim", "Spells, Projectiles & SpotAnims", "Single volumetric model + real TSPS classic animation sequence (0 textures, alpha 70-210, dark+light floor contrast)", 2),
    (8, "ui_interface", "Inventory Icons (36x32) & Native UI HUD", "8 native 3D-rendered 36x32 icons (0 halo, diag>=0.82, non-circular realization) + deterministic HUD widget (WCAG >=4.5)", 2),
    (9, "highrev_port", "Higher-Rev HD (r561 / r601 / r614)", "3 never-ported stock r561/r601/r614 donors, classic vertex-label transfer onto fresh TRELLIS body, anim transcode <=0.75deg/0.5u", 2),
    (10, "media_showcase", "Turntable & Animation Showcase Reels", "1280x840 @ 25fps H.264 High reels splicing Concept + 360 turntable + real A22 animation + verified live TSPS capture", 2),
]

MOTION_DOMAINS = {"boss_animation_a22", "vfx_spotanim", "media_showcase"}


def _sanitize_owner_badge(raw: str) -> str:
    """Strip ALL agent-issued owner grade words (Rule 1: only owner assigns Great/Strong/Mid/Weak/Reject)."""
    import re
    s = str(raw or "").strip()
    if not s:
        return ""
    s = re.sub(r"\b(Great|Strong|Acceptable|Mid|Weak|Reject|Close|Usable|Rework)\b", "[redacted-agent-tier]", s, flags=re.I)
    return s


def render_gallery_index(
    gallery_root: str | Path | None = None,
    out_html: str | Path | None = None,
    *,
    title: str = "OSRS Asset Forge v6.0-frozen — Objective Owner Grading Hub",
    subtitle: str = "Fail-closed cards: approved concept, native render, real peer (or NO REAL PEER stamp), and embedded video for moving domains. Zero agent acceptance tiers.",
    enforce_visual_judge: bool = True,
    allow_owner_direct_calibration: bool = False,
    enforce_card_completeness: bool = False,
) -> dict[str, Any]:
    """Render the Forge v4.0 10-Domain Blind-First Objective Grading Hub with fail-closed Visual Judge filtering."""
    from .visual_judge import verify_visual_judge_receipt

    root = Path(gallery_root) if gallery_root else get_default_gallery_root()
    dst = Path(out_html) if out_html else (root / "index.html")
    dst.parent.mkdir(parents=True, exist_ok=True)
    items = list_gallery(root)

    bench_p = root / "benchmark-report.json"
    br: dict[str, Any] = {}
    if bench_p.is_file():
        try:
            br = json.loads(bench_p.read_text(encoding="utf-8"))
        except Exception:
            br = {}

    total_thumbs = 0
    missing_thumbs = 0
    all_gates_ok = 0
    all_packs_ok = 0
    live_tsps_ok = 0
    blocked_assets: list[dict[str, Any]] = []
    domain_cards: dict[str, list[str]] = {d[1]: [] for d in DOMAIN_DISPLAY_ORDER}
    domain_stats: dict[str, dict[str, Any]] = {
        d[1]: {"count": 0, "gates_ok": 0, "tsps_ok": 0, "real_scores": []} for d in DOMAIN_DISPLAY_ORDER
    }

    domain_proof_items: list[dict[str, Any]] = []
    for it in items:
        wf = load_workflow(it["workflow_path"])
        role = str((wf.get("config") or {}).get("board_role", "domain_proof"))
        if role != "domain_proof":
            continue
        ws = Path(it["workflow_path"]).parent
        dom_id = str(wf.get("domain_id", "object_furniture"))
        vj_badge = ""
        if enforce_visual_judge:
            pack_models_dir = ws / "tsps-pack" / "models"
            bin_paths = sorted(p for p in pack_models_dir.glob("*.bin") if p.is_file()) if pack_models_dir.is_dir() else []
            if not bin_paths:
                bin_paths = sorted(p for p in ws.glob("*.bin") if p.is_file())
            vj_res = verify_visual_judge_receipt(
                ws,
                domain_id=dom_id,
                model_bins=bin_paths,
                allow_owner_direct_calibration=allow_owner_direct_calibration,
            )
            if vj_res.get("blocked"):
                blocked_assets.append(
                    {
                        "workflow_id": wf.get("workflow_id"),
                        "asset_name": wf.get("asset_name"),
                        "domain_id": dom_id,
                        "reason": vj_res.get("reason"),
                    }
                )
                continue
            vj_badge = str(vj_res.get("badge") or "")
        meta_v3 = wf.get("v3_evidence") or {}
        blind_p = Path(meta_v3["blind_lineup_png"]) if meta_v3.get("blind_lineup_png") else None
        blind_href, blind_ok = _stage_local_href(blind_p, dst.parent) if (blind_p and blind_p.is_file()) else ("", False)
        concept_p = Path(meta_v3["concept_png"]) if meta_v3.get("concept_png") else None
        concept_href, concept_ok = _stage_local_href(concept_p, dst.parent) if (concept_p and concept_p.is_file()) else ("", False)
        peer_p = Path(meta_v3["real_peer_png"]) if meta_v3.get("real_peer_png") else None
        peer_href, peer_ok = _stage_local_href(peer_p, dst.parent) if (peer_p and peer_p.is_file()) else ("", False)
        overlay_p = Path(meta_v3["concept_overlay_png"]) if meta_v3.get("concept_overlay_png") else None
        overlay_href, overlay_ok = _stage_local_href(overlay_p, dst.parent) if (overlay_p and overlay_p.is_file()) else ("", False)
        front_helm_p = Path(meta_v3["front_helm_png"]) if meta_v3.get("front_helm_png") else None
        front_helm_href, front_helm_ok = _stage_local_href(front_helm_p, dst.parent) if (front_helm_p and front_helm_p.is_file()) else ("", False)
        worn_mf_p = Path(meta_v3["worn_mf_sheet_png"]) if meta_v3.get("worn_mf_sheet_png") else None
        worn_mf_href, worn_mf_ok = _stage_local_href(worn_mf_p, dst.parent) if (worn_mf_p and worn_mf_p.is_file()) else ("", False)
        live_cap_p = Path(meta_v3["tsps_live_capture_png"]) if meta_v3.get("tsps_live_capture_png") else None
        live_href, live_cap_ok = _stage_local_href(live_cap_p, dst.parent) if (live_cap_p and live_cap_p.is_file()) else ("", False)
        video_raw = meta_v3.get("showcase_mp4") or meta_v3.get("anim_mp4") or meta_v3.get("anim_webm")
        video_p = Path(video_raw) if video_raw else None
        video_href, video_ok = _stage_local_href(video_p, dst.parent) if (video_p and video_p.is_file()) else ("", False)
        prim_raw = meta_v3.get("primary_render_png") or it.get("thumbnail_path")
        prim_p = Path(prim_raw) if prim_raw else None
        primary_ok = bool(prim_p and prim_p.is_file() and (not concept_p or prim_p.resolve() != concept_p.resolve()))

        # Fail-closed Card Completeness Gate (Forge v5.0 Phase 1 + MSI Run #3 hardening)
        real_applicable = meta_v3.get("realization_applicable", True)
        if enforce_card_completeness:
            card_missing: list[str] = []
            if dom_id != "media_showcase" and not concept_ok:
                card_missing.append("missing_concept_png")
            if dom_id != "media_showcase" and not (primary_ok or blind_ok or worn_mf_ok or video_ok):
                card_missing.append("missing_primary_render_png")
            if dom_id in MOTION_DOMAINS and not video_ok:
                card_missing.append("missing_playable_video_mp4")
            if dom_id == "armour_tweak" and not front_helm_ok:
                card_missing.append("missing_front_helm_closeup")
            if card_missing:
                blocked_assets.append(
                    {
                        "workflow_id": wf.get("workflow_id"),
                        "asset_name": wf.get("asset_name"),
                        "domain_id": dom_id,
                        "reason": "incomplete_card:" + ",".join(card_missing),
                    }
                )
                continue

        domain_proof_items.append(it)
        lint = lint_workflow(wf)
        est = estimate_workflow(wf)
        canvas_p = Path(it["canvas_html"]) if it["canvas_html"] else (ws / "canvas-board.html")
        render_canvas_html(it["workflow_path"], out_html=canvas_p)
        href, _ = _stage_local_href(canvas_p, dst.parent)
        if dom_id not in domain_cards:
            domain_cards[dom_id] = []
            domain_stats[dom_id] = {"count": 0, "gates_ok": 0, "tsps_ok": 0, "real_scores": []}
        domain_stats[dom_id]["count"] += 1

        thumb_p = _pick_best_thumb(wf, ws)
        thumb_href, thumb_ok = _stage_local_href(thumb_p, dst.parent) if thumb_p else ("", False)
        if thumb_ok:
            total_thumbs += 1
        else:
            missing_thumbs += 1
        for flag in (blind_ok, concept_ok, peer_ok, overlay_ok, front_helm_ok, worn_mf_ok, live_cap_ok):
            if flag:
                total_thumbs += 1

        # Realization score (excluding inapplicable 8B HUD)
        real_pct = meta_v3.get("realization_score_pct")
        if real_applicable and isinstance(real_pct, (int, float)):
            domain_stats[dom_id]["real_scores"].append(float(real_pct))

        pipe_nodes = [n for n in wf.get("nodes", []) if n.get("kind") != "owner_verdict"]
        done_n = sum(1 for n in pipe_nodes if n.get("status") in ("completed", "done"))
        skip_n = sum(1 for n in pipe_nodes if n.get("status") == "skipped")
        tot_n = len(pipe_nodes)
        gate_nodes = [n for n in wf.get("nodes", []) if n.get("kind") == "gate" and n.get("receipt")]
        gate_ok = all((g.get("receipt") or {}).get("all_gates_pass") is True for g in gate_nodes) if gate_nodes else False
        gate_doc_dev = (
            bool(gate_nodes)
            and not gate_ok
            and all((g.get("receipt") or {}).get("all_non_deviated_gates_pass") is True for g in gate_nodes)
            and any((g.get("receipt") or {}).get("contract_deviations") for g in gate_nodes)
        )
        if gate_ok is True:
            all_gates_ok += 1
            domain_stats[dom_id]["gates_ok"] += 1

        tsps_live_ok = meta_v3.get("tsps_live_ok") is True
        tsps_live_mode = str(meta_v3.get("tsps_live_mode") or "")
        if tsps_live_ok and not ("ffprobe" in tsps_live_mode or dom_id == "media_showcase"):
            live_tsps_ok += 1
            domain_stats[dom_id]["tsps_ok"] += 1

        # Never label assets "PASS" as acceptance (Rule 1)!
        if gate_ok:
            gate_pill = '<span class="pill pill-ok">GATES MET &mdash; AWAITING OWNER GRADE</span>'
        elif gate_doc_dev:
            gate_pill = '<span class="pill pill-pend">DOCUMENTED CONTRACT DEVIATION &mdash; AWAITING OWNER GRADE</span>'
        else:
            gate_pill = '<span class="pill pill-fail">GATES INCOMPLETE</span>'

        if tsps_live_ok and tsps_live_mode == "cdp_tsps_sprite_ui_viewer":
            tsps_live_pill = '<span class="pill pill-info">TSPS 2D SPRITE/UI VIEWER VERIFIED</span>'
        elif tsps_live_ok and ("ffprobe" in tsps_live_mode or dom_id == "media_showcase"):
            tsps_live_pill = '<span class="pill pill-info">FFPROBE H.264 VERIFIED</span>'
        elif tsps_live_ok:
            tsps_live_pill = '<span class="pill pill-ok">TSPS MODELDATA+WEBGL VERIFIED</span>'
        elif meta_v3.get("tsps_live_ok") is None:
            tsps_live_pill = '<span class="pill pill-pend">OFFLINE PACK INGEST ONLY &mdash; LIVE TSPS NOT RUN</span>'
        else:
            tsps_live_pill = '<span class="pill pill-fail">TSPS LIVE FAIL</span>'
        untested_pill = '<span class="pill pill-pend">PILOT / METHOD UNTESTED BY OWNER</span>' if meta_v3.get("method_untested_by_owner") else ""
        real_pill = (
            f'<span class="pill pill-info">Realization: {float(real_pct):.1f}%</span>'
            if (real_applicable and isinstance(real_pct, (int, float)))
            else ('<span class="pill pill-info">Realization: N/A (HUD)</span>' if not real_applicable else "")
        )

        pack_p = ws / "tsps-pack" / "tsps-manifest.json"
        pack_bytes_txt = ""
        pack_ok_flag = False
        if pack_p.is_file():
            try:
                pm = json.loads(pack_p.read_text(encoding="utf-8"))
                tb = int(pm.get("total_packet_bytes", 0))
                pack_bytes_txt = f" &middot; TSPS: {tb:,} B" if tb > 0 else ""
                if pm.get("all_audits_ok") is True and pm.get("tsps_wire_ok") is True:
                    all_packs_ok += 1
                    pack_ok_flag = True
            except Exception:
                pass

        cfg = wf.get("config", {})
        era_pill = f'<span class="pill pill-info">{html.escape(str(cfg.get("rev_era", "rev239_osrs")))} &middot; C{html.escape(str(cfg.get("creativity") or "-"))}</span>'

        wid = str(wf["workflow_id"])
        rev_n = int(wf.get("revision", 1))
        ev_short = str(meta_v3.get("evidence_manifest_short") or "unhashed")
        grade_key = f"{wid}::r{rev_n}::{ev_short}"
        wid_esc = html.escape(wid)
        gk_esc = html.escape(grade_key)
        name_esc = html.escape(str(wf["asset_name"]))
        dom_esc = html.escape(dom_id)

        worse_note = html.escape(str(meta_v3.get("worse_than_ref_note") or meta_v3.get("worse_than_reference") or "Not yet compared manually by owner; automated checks only."))
        unchecked_note = html.escape(str(meta_v3.get("not_checked_note") or meta_v3.get("not_checked") or "Owner in-game visual judgment pending."))

        # Blind-first stage: opens in Pure Classic-Camera Blind Lineup Mode when blind lineup exists; Reveal unlocks diagnostic Concept+Render+Peer+Video!
        diag_imgs_html = []
        if concept_ok:
            diag_imgs_html.append(f'<div class="d-tile"><div class="d-lbl">Approved Input Concept</div><img src="{html.escape(concept_href)}" class="lb-img" data-caption="{name_esc} — Input Concept" alt="{name_esc} concept"></div>')
        if thumb_ok:
            diag_imgs_html.append(f'<div class="d-tile"><div class="d-lbl">Forge Native Render</div><img src="{html.escape(thumb_href)}" class="lb-img" data-caption="{name_esc} — Forge Native Render" alt="{name_esc} render"></div>')
        if peer_ok:
            diag_imgs_html.append(f'<div class="d-tile"><div class="d-lbl">Real Same-Function Jagex Peer</div><img src="{html.escape(peer_href)}" class="lb-img" data-caption="{name_esc} — Real Jagex Peer" alt="{name_esc} peer"></div>')
        if overlay_ok:
            diag_imgs_html.append(f'<div class="d-tile"><div class="d-lbl">Matched-Camera Concept Overlay</div><img src="{html.escape(overlay_href)}" class="lb-img" data-caption="{name_esc} — Concept Overlay" alt="{name_esc} overlay"></div>')
        if worn_mf_ok:
            diag_imgs_html.append(f'<div class="d-tile"><div class="d-lbl">Full M+F Worn Sheet</div><img src="{html.escape(worn_mf_href)}" class="lb-img" data-caption="{name_esc} — Full M+F Worn" alt="{name_esc} worn"></div>')
        if front_helm_ok:
            diag_imgs_html.append(f'<div class="d-tile"><div class="d-lbl">Front-of-Helmet Close-Up</div><img src="{html.escape(front_helm_href)}" class="lb-img" data-caption="{name_esc} — Front of Helmet" alt="{name_esc} front helm"></div>')
        if live_cap_ok:
            diag_imgs_html.append(f'<div class="d-tile"><div class="d-lbl">TSPS Live Capture</div><img src="{html.escape(live_href)}" class="lb-img" data-caption="{name_esc} — TSPS Live Verification" alt="{name_esc} TSPS live"></div>')
        if video_ok:
            diag_imgs_html.append(f'<div class="d-tile"><div class="d-lbl">Playable Animation / Showcase Video</div><video src="{html.escape(video_href)}" controls loop muted playsinline preload="metadata" style="width:100%;height:150px;object-fit:contain;background:#090d12;border-radius:4px"></video></div>')

        if blind_ok:
            slot_count = 4
            try:
                bk_p = Path(str(meta_v3.get("blind_lineup_png") or "")).with_suffix(".blind-key.json")
                if bk_p.is_file():
                    bk_d = json.loads(bk_p.read_text(encoding="utf-8"))
                    n_slots = bk_d.get("slot_count") or len(bk_d.get("slots") or {}) or 4
                    slot_count = max(2, min(6, int(n_slots)))
            except Exception:
                pass
            slot_btns = "".join(f'<button type="button" data-pick="{s}">Slot {s}</button>' for s in "ABCDEF"[:slot_count])
            media_block = f"""<div class="blind-stage">
  <div class="blind-panel">
    <div class="blind-hdr"><strong>1. Blind Classic-Camera Lineup</strong><span>Pick candidate slot before reveal</span></div>
    <div class="thumb"><img src="{html.escape(blind_href)}" class="lb-img" data-caption="{name_esc} — Blind Classic-Camera Lineup" alt="{name_esc} blind lineup"></div>
    <div class="blind-picks" data-axis="blind_pick">{slot_btns}<button type="button" data-pick="Cant_Tell">Can't tell</button><button type="button" class="reveal-btn" data-reveal="1">Reveal &amp; Inspect</button></div>
  </div>
  <div class="diag-panel hidden">
    <div class="diag-grid">{''.join(diag_imgs_html)}</div>
    <div style="margin-top:6px"><a class="open-board" href="{html.escape(href)}">Open Full Canvas Board &amp; Receipts &rarr;</a></div>
  </div>
</div>"""
        else:
            media_block = f"""<div class="diag-panel">
  <div class="diag-grid">{''.join(diag_imgs_html) if diag_imgs_html else '<div class="no-img">No preview image</div>'}</div>
  <div style="margin-top:6px"><a class="open-board" href="{html.escape(href)}">Open Full Canvas Board &amp; Receipts &rarr;</a></div>
</div>"""

        ax1_label = "1. Layout &amp; Spec Fidelity (1-5)" if not real_applicable else "1. Concept-to-Model Realization (1-5)"
        ax1_tip = "1=unrelated/broken · 3=recognizable with drift · 5=unmistakable faithful realization"
        motion_row = (
            '<div class="cg-row" data-axis="motion_quality" title="1=static/torn/cloned · 3=clear motion · 5=distinct anticipation/hit-stop/zero stretch"><span>8. Motion &amp; Animation Quality (1-5)</span><div class="g-btns"><button data-v="1">1</button><button data-v="2">2</button><button data-v="3">3</button><button data-v="4">4</button><button data-v="5">5</button></div></div>'
            if dom_id in MOTION_DOMAINS
            else ""
        )
        prop_row = (
            '<div class="cg-row" data-axis="proportions_grounding" title="1=floating/clipping/roof occlusion · 3=grounded · 5=exact y=0 &amp; scale"><span>6. Proportions, Scale &amp; Grounding (1-5)</span><div class="g-btns"><button data-v="1">1</button><button data-v="2">2</button><button data-v="3">3</button><button data-v="4">4</button><button data-v="5">5</button></div></div>'
            if dom_id not in ("ui_interface", "media_showcase")
            else ""
        )
        auto_tsps = "GATES MET" if (gate_ok and pack_ok_flag) else ("DEVIATION DOCUMENTED" if (gate_doc_dev and pack_ok_flag) else "INCOMPLETE")

        no_peer_pill = (
            '<span class="pill pill-pend">NO REAL PEER (STANDALONE MODE)</span>'
            if (not blind_ok and not peer_ok and dom_id != "media_showcase")
            else ""
        )
        safe_vj = _sanitize_owner_badge(vj_badge) if vj_badge else ""
        vj_pill = (no_peer_pill + " " if no_peer_pill else "") + (
            f'<span class="pill pill-info">Check: {html.escape(safe_vj)}</span>' if safe_vj else (
                f'<span class="pill pill-fail">Check: {html.escape(str(meta_v3.get("visual_judge_status")))}</span>'
                if meta_v3.get("visual_judge_status") in ("rejected", "blocked")
                else ""
            )
        )
        domain_cards[dom_id].append(
            f"""<div class="card" data-grade-key="{gk_esc}" data-asset-id="{wid_esc}" data-asset-name="{name_esc}" data-domain="{dom_esc}">
  <div class="card-body">
    <div class="domain">{dom_esc} &middot; r{rev_n} &middot; manifest <code>{html.escape(ev_short)}</code></div>
    <h3>{name_esc}</h3>
    <div class="meta">Pipeline: {done_n}/{tot_n} done{f' ({skip_n} N/A)' if skip_n else ''}{pack_bytes_txt} &middot; ${est['pricing']['total_estimated_usd']:.2f}</div>
    <div class="pills">{gate_pill}{tsps_live_pill}{vj_pill}{real_pill}{era_pill}{untested_pill}</div>
  </div>
  {media_block}
  <div class="honest-box">
    <div><strong>Worse than reference:</strong> {worse_note}</div>
    <div><strong>Not checked:</strong> {unchecked_note}</div>
  </div>
  <div class="card-grade">
    <div class="cg-row req" data-axis="concept_realization" title="{ax1_tip}"><span><strong>{ax1_label} *</strong></span><div class="g-btns"><button data-v="1">1</button><button data-v="2">2</button><button data-v="3">3</button><button data-v="4">4</button><button data-v="5">5</button></div></div>
    <div class="cg-row req" data-axis="verdict" title="Required final owner verdict"><span><strong>9. Overall Asset Verdict *</strong></span><div class="g-btns"><button data-v="Great">Great</button><button data-v="Strong">Strong</button><button data-v="Mid">Mid</button><button data-v="Weak">Weak</button><button data-v="Reject">Reject</button></div></div>
    <div class="cg-row"><span title="Auto-populated from verified ok===true gate receipts">7. TSPS Technical Readiness (Auto)</span><span class="pill pill-{'ok' if auto_tsps == 'GATES MET' else 'fail'}">{auto_tsps}</span></div>
    <div class="reason-row"><input type="text" class="reason-in" placeholder="Required one-line owner reason (preserved verbatim in docs/verdicts/)..."></div>
    <details class="opt-axes"><summary>Optional Detailed Diagnostic Axes (2-6{', 8' if motion_row else ''})</summary>
      <div class="cg-row" data-axis="silhouette_1x" title="1=blobby/unreadable at 1x · 3=readable · 5=iconic OSRS read"><span>2. 1x Gameplay Silhouette Readability (1-5)</span><div class="g-btns"><button data-v="1">1</button><button data-v="2">2</button><button data-v="3">3</button><button data-v="4">4</button><button data-v="5">5</button></div></div>
      <div class="cg-row" data-axis="osrs_era_fidelity" title="1=PBR/AI slop · 3=era-plausible · 5=authentic untextured Gouraud OSRS"><span>3. OSRS Era &amp; Engine Authenticity (1-5)</span><div class="g-btns"><button data-v="1">1</button><button data-v="2">2</button><button data-v="3">3</button><button data-v="4">4</button><button data-v="5">5</button></div></div>
      <div class="cg-row" data-axis="focal_detail_sharpness" title="1=melted head/torn holes · 3=intact · 5=crisp landmarks &amp; bevel strips"><span>4. Focal Detail Sharpness (1-5)</span><div class="g-btns"><button data-v="1">1</button><button data-v="2">2</button><button data-v="3">3</button><button data-v="4">4</button><button data-v="5">5</button></div></div>
      <div class="cg-row" data-axis="color_anti_crush" title="1=black crush/UV camo · 3=clean · 5=crisp multi-band OSRS palette"><span>5. Color Blocking &amp; Anti-Crush Lighting (1-5)</span><div class="g-btns"><button data-v="1">1</button><button data-v="2">2</button><button data-v="3">3</button><button data-v="4">4</button><button data-v="5">5</button></div></div>
      {prop_row}
      {motion_row}
    </details>
  </div>
</div>"""
        )

    # 10-Domain Coverage Matrix Rows + 10 Dedicated Domain Sections (with Pre-MCP Flagship vs v3.0 panel!)
    pre_mcp_map = br.get("pre_mcp_baselines") or {}
    matrix_rows: list[str] = []
    domain_sections_html: list[str] = []
    for num, dom_id, plain_name, testing_desc, part_num in DOMAIN_DISPLAY_ORDER:
        st = domain_stats[dom_id]
        r_mean = f"{sum(st['real_scores'])/len(st['real_scores']):.1f}%" if st["real_scores"] else "N/A"
        matrix_rows.append(
            f"<tr><td><strong>#{num}</strong></td>"
            f"<td><a href='#domain-{num}' style='color:#8cc8ff;font-weight:700'>{html.escape(plain_name)}</a><div style='font-size:11px;color:#8aa2bc'>{html.escape(dom_id)}</div></td>"
            f"<td>{html.escape(testing_desc)}</td>"
            f"<td>{st['count']}</td>"
            f"<td>{r_mean}</td>"
            f"<td>{st['gates_ok']}/{st['count']}</td>"
            f"<td>{st['tsps_ok']}/{st['count']}</td>"
            f"<td id='dom-grade-{dom_id}'>0/{st['count']} graded</td></tr>"
        )

        # Per-domain Pre-MCP Flagship vs Forge v4.0 owner comparison panel
        pm_info = pre_mcp_map.get(dom_id) or {}
        pm_img_html = ""
        if pm_info.get("baseline_image") and Path(pm_info["baseline_image"]).is_file():
            bh, bok = _stage_local_href(Path(pm_info["baseline_image"]), dst.parent)
            if bok:
                total_thumbs += 1
                pm_img_html = f'<img src="{html.escape(bh)}" class="lb-img pm-img" data-caption="Prior Benchmark Baseline: {html.escape(str(pm_info.get("label", "")))}" alt="Prior benchmark baseline">'
        pm_cand_html = ""
        cand_key = "v4_image" if pm_info.get("v4_image") else "v3_image"
        if pm_info.get(cand_key) and Path(pm_info[cand_key]).is_file():
            vh, vok = _stage_local_href(Path(pm_info[cand_key]), dst.parent)
            if vok:
                total_thumbs += 1
                pm_cand_html = f'<img src="{html.escape(vh)}" class="lb-img pm-img" data-caption="Forge v4.0 Candidate ({dom_id})" alt="Forge v4.0 candidate">'
        verdict_verbatim = html.escape(str(pm_info.get("recorded_verdict_verbatim") or "No recorded verdict"))
        pm_label = html.escape(str(pm_info.get("label") or f"Prior {plain_name} Baseline"))
        pre_mcp_panel = f"""<div class="pre-mcp-box" data-pre-mcp-domain="{dom_id}">
  <div class="pm-head"><strong>Prior Flagship vs Forge v4.0 Owner Comparison ({plain_name})</strong>
    <div class="g-btns pm-btns"><button type="button" data-cmp="v4_Better">v4 Better</button><button type="button" data-cmp="Equal">Equal</button><button type="button" data-cmp="Worse">Worse</button></div>
  </div>
  <div class="pm-meta"><strong>Baseline:</strong> {pm_label} &middot; <strong>Recorded Verdict (Verbatim):</strong> <code>{verdict_verbatim}</code></div>
  {f'<div class="pm-imgs">{pm_img_html}{pm_cand_html}</div>' if (pm_img_html or pm_cand_html) else ''}
</div>"""

        domain_sections_html.append(
            f"""<section class="panel domain-sec" id="domain-{num}" data-part="{part_num}">
  <div class="dom-hdr">
    <div><span class="pill pill-info">Domain {num} of 10 &middot; Part {'A' if part_num == 1 else 'B'}</span><h2>{html.escape(plain_name)} (<code>{html.escape(dom_id)}</code>)</h2></div>
  </div>
  <p style="margin-bottom:12px"><strong>What Is Being Tested:</strong> {html.escape(testing_desc)}</p>
  {pre_mcp_panel}
  <div class="grid">{''.join(domain_cards[dom_id]) if domain_cards[dom_id] else '<p>No builds recorded in this domain yet.</p>'}</div>
</section>"""
        )

    # Executive Benchmark, Review Gate, & 5 Knob Proof Boards (with Knob Responsiveness 1-5 controls strictly here!)
    extra_sections: list[str] = []
    if br:
        rev = br.get("review_gate") or br.get("intermediate_review")
        if isinstance(rev, dict):
            rev_rows = []
            for g in rev.get("reviewers", []):
                st_v = str(g.get("status", "PENDING"))
                st_cls = "ok" if "APPROVED" in st_v.upper() else ("fail" if "CHANGES" in st_v.upper() or "FAIL" in st_v.upper() else "pend")
                rev_rows.append(
                    f"<tr><td><strong>{html.escape(str(g.get('order', '')))}</strong></td>"
                    f"<td>{html.escape(str(g.get('reviewer', '')))}</td>"
                    f"<td><span class='pill pill-{st_cls}'>{html.escape(st_v)}</span></td>"
                    f"<td>{html.escape(str(g.get('notes', '')))}</td></tr>"
                )
            extra_sections.append(
                f"""<section class="panel">
  <h2>{html.escape(str(rev.get('banner_title', 'Double Adversarial Review Gate (Neon xhigh + Fable medium)')))}</h2>
  <p style="margin-bottom:10px">{html.escape(str(rev.get('summary', '')))}</p>
  <table class="bench-tbl"><thead><tr><th>Order</th><th>Reviewer</th><th>Status</th><th>Findings</th></tr></thead><tbody>{''.join(rev_rows)}</tbody></table>
</section>"""
            )

        rows_html = []
        for row in br.get("metrics_table", []):
            rows_html.append(
                f"<tr><td><strong>{html.escape(str(row['metric']))}</strong></td>"
                f"<td>{html.escape(str(row['before']))}</td>"
                f"<td class='after-val'>{html.escape(str(row['after']))}</td>"
                f"<td>{html.escape(str(row['proof']))}</td></tr>"
            )
        knob_figs = []
        bench_figs = []
        for bitem in br.get("comparison_boards", []):
            bp = Path(bitem["path"])
            bh, bok = _stage_local_href(bp, dst.parent)
            if not bok:
                continue
            total_thumbs += 1
            btitle = html.escape(str(bitem["title"]))
            if bitem.get("is_knob_board"):
                kid = html.escape(str(bitem.get("knob_id") or bitem["title"]))
                knob_figs.append(
                    f"""<figure class="bench-fig knob-card" data-knob-id="{kid}">
  <img src="{html.escape(bh)}" alt="{btitle}" class="lb-img" data-caption="{btitle}">
  <figcaption>{btitle}</figcaption>
  <div class="cg-row" style="margin-top:8px"><span><strong>Knob Responsiveness (1-5):</strong></span>
    <div class="g-btns knob-btns"><button type="button" data-kv="1">1</button><button type="button" data-kv="2">2</button><button type="button" data-kv="3">3</button><button type="button" data-kv="4">4</button><button type="button" data-kv="5">5</button></div>
  </div>
</figure>"""
                )
            else:
                bench_figs.append(
                    f'<figure class="bench-fig"><img src="{html.escape(bh)}" alt="{btitle}" class="lb-img" data-caption="{btitle}"><figcaption>{btitle}</figcaption></figure>'
                )

        n_dom = len(domain_proof_items)
        shown_domains = len({it.get("domain_id") for it in domain_proof_items if it.get("domain_id")})
        prov_summary = br.get("sanitized_provenance") or {}
        reused_val = prov_summary["reused_count"] if isinstance(prov_summary, dict) and "reused_count" in prov_summary else "not recorded"
        det_val = br["determinism_pass_rate"] if "determinism_pass_rate" in br else "not recorded"
        zc_val = br["zero_context_pass"] if "zero_context_pass" in br else "not recorded"
        extra_sections.append(
            f"""<section class="panel" data-part="1">
  <h2>Quantitative Benchmark (Forge v3.0 vs Forge v4.0), Dependability &amp; Sanitized Provenance Proof</h2>
  <div class="kpi-row">
    <div class="kpi"><div class="kpi-v">{shown_domains}/10</div><div class="kpi-l">Domains Ready on Hub</div></div>
    <div class="kpi"><div class="kpi-v">{n_dom}</div><div class="kpi-l">Ready Domain Builds</div></div>
    <div class="kpi"><div class="kpi-v">{len(blocked_assets)}</div><div class="kpi-l">Fail-Closed Blocked</div></div>
    <div class="kpi"><div class="kpi-v">{all_gates_ok}/{n_dom}</div><div class="kpi-l">Locked Gates Met</div></div>
    <div class="kpi"><div class="kpi-v">{live_tsps_ok}/{n_dom}</div><div class="kpi-l">TSPS Live Verified</div></div>
    <div class="kpi"><div class="kpi-v">{html.escape(str(reused_val))}</div><div class="kpi-l">Reused Prior Assets</div></div>
    <div class="kpi"><div class="kpi-v">{html.escape(str(det_val))}</div><div class="kpi-l">Unit Tests / Repeatability</div></div>
    <div class="kpi"><div class="kpi-v">{html.escape(str(zc_val))}</div><div class="kpi-l">Isolated Blank PC</div></div>
  </div>
  <table class="bench-tbl"><thead><tr><th>Metric</th><th>Before (Forge v3.0)</th><th>After (Forge v4.0 MCP)</th><th>Proof / Evidence</th></tr></thead><tbody>{''.join(rows_html)}</tbody></table>
  {('<div class="bench-grid">' + ''.join(bench_figs) + '</div>') if bench_figs else ''}
</section>"""
        )
        if blocked_assets:
            blk_rows = "".join(
                f"<tr><td><code>{html.escape(str(b.get('workflow_id')))}</code></td><td>{html.escape(str(b.get('asset_name')))}</td><td><code>{html.escape(str(b.get('domain_id')))}</code></td><td><span class='pill pill-fail'>{html.escape(str(b.get('reason')))}</span></td></tr>"
                for b in blocked_assets
            )
            esc_path = dst.parent / "owner_escalation_checkpoint.html"
            esc_note = (
                'Stopping-rule escalations are available side-by-side with benchmarks in '
                '<a href="owner_escalation_checkpoint.html" style="color:#7ec0ff">owner_escalation_checkpoint.html</a> '
                'for direct owner review.'
                if esc_path.is_file()
                else 'Stopping-rule escalations await direct owner decision before any further iteration or override.'
            )
            extra_sections.append(
                f"""<section class="panel" id="blocked-assets">
  <h2>Fail-Closed Pre-Hub Visual Gate — Blocked / Escalated Assets ({len(blocked_assets)})</h2>
  <p style="margin-bottom:10px">These builds were strictly blocked from entering the ready-to-show gallery by <code>visual_judge.py:verify_visual_judge_receipt()</code>. {esc_note}</p>
  <table class="bench-tbl"><thead><tr><th>Workflow ID</th><th>Asset</th><th>Domain</th><th>Fail-Closed Block Reason</th></tr></thead><tbody>{blk_rows}</tbody></table>
</section>"""
            )
        disclosures_raw = br.get("honest_disclosure")
        disc_items: list[str] = []
        if isinstance(disclosures_raw, list):
            disc_items = [str(x).strip() for x in disclosures_raw if str(x).strip()]
        elif isinstance(disclosures_raw, str) and disclosures_raw.strip():
            disc_items = [disclosures_raw.strip()]
        if disc_items:
            disc_lis = "".join(f"<li style='margin-bottom:6px'>{html.escape(item)}</li>" for item in disc_items)
            acc_line = (
                f"<p style='margin-bottom:10px'><strong>Acceptance Rule:</strong> {html.escape(str(br['acceptance']))}</p>"
                if br.get("acceptance")
                else ""
            )
            extra_sections.append(
                f"""<section class="panel" id="honest-disclosures" data-part="1">
  <h2>Honest Disclosures, Ledger Audit &amp; Provenance Notes (AGENTS.md Rule 5)</h2>
  {acc_line}
  <ul style="margin:0;padding-left:20px;color:#d0dde8;font-size:13px;line-height:1.5">{disc_lis}</ul>
</section>"""
            )
        if knob_figs:
            extra_sections.append(
                f"""<section class="panel" id="knob-boards" data-part="1">
  <h2>All-5-Knob Adjustability Proof Boards (Rate Knob Responsiveness 1–5 Here)</h2>
  <p style="margin-bottom:12px">Evaluates <code>rev_era</code> (CAD + High-Rev), <code>creativity</code> (incl. locked boss C9&rarr;C10), <code>polygon_tier</code>, <code>scale_tiles</code> (shared floor + 128u grid), and <code>palette_guard</code>.</p>
  <div class="bench-grid">{''.join(knob_figs)}</div>
</section>"""
            )

    n_dom_total = len(domain_proof_items)
    blocked_notice_html = ""
    if blocked_assets:
        b_rows = "".join(
            f"<li><strong>{html.escape(str(b.get('asset_name') or b.get('workflow_id') or 'asset'))}</strong> "
            f"(<code>{html.escape(str(b.get('domain_id') or '?'))}</code>): "
            f"<code>{html.escape(str(b.get('reason') or 'blocked'))}</code></li>"
            for b in blocked_assets
        )
        blocked_notice_html = (
            f'<section class="domain-sec" style="border-color:#8a303f;background:#1e1318">'
            f'<h2 style="color:#ff94a3">Blocked / Unpublished Assets ({len(blocked_assets)})</h2>'
            f'<p class="muted" style="margin:0 0 10px">Excluded fail-closed from the review hub until required evidence is complete:</p>'
            f'<ul style="margin:0;padding-left:20px;line-height:1.6">{b_rows}</ul>'
            f'</section>'
        )

    page = f"""<!doctype html>
<html lang="en"><meta charset="utf-8">
<title>{html.escape(title)}</title>
<style>
body{{background:#0e1319;color:#e6edf3;font:15px/1.5 Segoe UI,Arial,sans-serif;margin:0;padding:24px}}
header{{background:#161e28;border:1px solid #2b3847;border-radius:12px;padding:20px 24px;margin-bottom:20px}}
h1{{margin:0 0 6px;font-size:26px}} h2{{margin:0 0 12px;font-size:20px;color:#f0dfaa}} p{{margin:0;color:#a8b8c9}}
.panel{{background:#151d27;border:1px solid #2b3847;border-radius:12px;padding:18px 22px;margin-bottom:22px}}
.kpi-row{{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:10px;margin-bottom:16px}}
.kpi{{background:#0f151d;border:1px solid #273545;border-radius:10px;padding:10px 12px;text-align:center}}
.kpi-v{{font-size:22px;font-weight:800;color:#7ee2a8}} .kpi-l{{font-size:11px;color:#93a6ba;margin-top:2px}}
.bench-tbl{{width:100%;border-collapse:collapse;font-size:13px;margin-bottom:14px}}
.bench-tbl th,.bench-tbl td{{border:1px solid #263342;padding:7px 9px;text-align:left;vertical-align:top}}
.bench-tbl th{{background:#101720;color:#a8bfd6}} .after-val{{color:#7ee2a8;font-weight:700}}
.bench-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(380px,1fr));gap:14px}}
.bench-fig{{margin:0;background:#0e141b;border:1px solid #283647;border-radius:10px;padding:10px}}
.bench-fig img{{width:100%;border-radius:6px;cursor:zoom-in;display:block}}
.bench-fig figcaption{{font-size:12px;color:#b2c4d6;margin-top:6px;font-weight:600}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(420px,1fr));gap:18px}}
.card{{display:flex;flex-direction:column;background:#161e28;border:1px solid #2b3847;border-radius:12px;overflow:hidden}}
.card-body{{padding:12px 16px}}
.domain{{font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:#8aa2bc;font-weight:700}}
h3{{margin:4px 0 6px;font-size:18px}} .meta{{font-size:12px;color:#98a9bc;margin-bottom:8px}}
.pills{{display:flex;gap:6px;flex-wrap:wrap}}
.pill{{display:inline-block;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:700;text-transform:uppercase}}
.pill-ok{{background:#1b3b2a;color:#7ee2a8;border:1px solid #2f6b4a}}
.pill-fail{{background:#4a1a22;color:#ff94a3;border:1px solid #8a303f}}
.pill-pend{{background:#2e2a18;color:#f2d27a;border:1px solid #6b5d2b}}
.pill-info{{background:#182b3d;color:#8cc8ff;border:1px solid #2e5378}}
.blind-stage,.diag-panel{{padding:10px 14px;background:#0c1015;border-top:1px solid #243140}}
.blind-hdr{{display:flex;justify-content:space-between;font-size:12px;color:#f0dfaa;margin-bottom:6px}}
.thumb{{height:220px;display:flex;align-items:center;justify-content:center;overflow:hidden}}
.thumb img{{max-width:100%;max-height:100%;object-fit:contain;cursor:zoom-in}}
.blind-picks{{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}}
.blind-picks button{{background:#19222d;color:#d6e6f7;border:1px solid #354c66;border-radius:5px;padding:4px 9px;font-size:12px;font-weight:700;cursor:pointer}}
.blind-picks button.active{{background:#1f5c3a;color:#9cf2be;border-color:#42b574}}
.blind-picks .reveal-btn{{background:#2d3d52;color:#f0dfaa;margin-left:auto}}
.hidden{{display:none}}
.diag-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px}}
.d-tile{{background:#121820;border:1px solid #263445;border-radius:6px;padding:6px;text-align:center}}
.d-tile img{{width:100%;height:150px;object-fit:contain;cursor:zoom-in}}
.d-lbl{{font-size:11px;color:#9db4ca;margin-bottom:4px;font-weight:700}}
.open-board{{color:#7ec0ff;font-size:12px;font-weight:700;text-decoration:none}}
.honest-box{{padding:8px 14px;background:#13171e;border-top:1px solid #243140;font-size:12px;color:#c2ccd8}}
.card-grade{{border-top:1px solid #243140;background:#10161f;padding:10px 14px;display:flex;flex-direction:column;gap:6px}}
.cg-row{{display:flex;justify-content:space-between;align-items:center;font-size:12px;color:#b2c4d6;gap:6px}}
.cg-row.req{{color:#f5e6bf}}
.g-btns{{display:flex;gap:4px;flex-wrap:wrap}}
.g-btns button{{background:#19222d;color:#b8cae0;border:1px solid #324459;border-radius:5px;padding:3px 8px;font-size:11px;font-weight:700;cursor:pointer}}
.g-btns button:hover{{border-color:#68a7f0;color:#fff}}
.g-btns button.active{{background:#1f5c3a;color:#9cf2be;border-color:#42b574}}
.reason-in{{width:100%;box-sizing:border-box;background:#0c1118;color:#e6edf3;border:1px solid #324459;border-radius:5px;padding:5px 8px;font-size:12px}}
.opt-axes summary{{cursor:pointer;font-size:12px;color:#8cc8ff;font-weight:600;margin-top:4px}}
.pre-mcp-box{{background:#111822;border:1px solid #2f4359;border-radius:8px;padding:10px 14px;margin-bottom:14px}}
.pm-head{{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:6px}}
.pm-meta{{font-size:12px;color:#b8cae0;margin-bottom:8px}}
.pm-imgs{{display:flex;gap:10px;flex-wrap:wrap}}
.pm-img{{max-height:170px;border:1px solid #324459;border-radius:6px;cursor:zoom-in}}
.hub-grade-bar,.sitting-tabs{{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-top:12px;padding-top:12px;border-top:1px solid #263445}}
.gbtn{{background:#1e3248;color:#d6e9ff;border:1px solid #3b6088;border-radius:6px;padding:6px 11px;font-size:12px;font-weight:700;cursor:pointer}}
.gbtn:hover,.gbtn.active{{background:#2e5a85;color:#fff}}
.key-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:10px;font-size:12px}}
.key-item{{background:#0f151d;border:1px solid #273545;border-radius:8px;padding:8px 10px}}
#lb{{display:none;position:fixed;inset:0;background:rgba(5,8,12,.92);z-index:999;align-items:center;justify-content:center;flex-direction:column;padding:24px}}
#lb.open{{display:flex}}
#lb img{{max-width:94vw;max-height:84vh;width:auto;cursor:zoom-out;border:1px solid #4c627a}}
#lb-cap{{color:#e6edf3;margin-top:10px;font-size:14px}}
</style>
<header>
  <h1>{html.escape(title)}</h1>
  <p>{html.escape(subtitle)} &middot; <strong>Owner judgment of native renders beside real references is the sole acceptance.</strong></p>
  <div class="hub-grade-bar">
    <div><span class="pill pill-info" id="hub-grade-summary">Owner Grading: 0 / {n_dom_total} graded</span></div>
    <div style="display:flex;gap:8px;flex-wrap:wrap">
      <button type="button" class="gbtn active" onclick="setSitting('all',this)">All 10 Domains</button>
      <button type="button" class="gbtn" onclick="setSitting('1',this)">Sitting Part A (~8 min: D1-D5 + Knobs)</button>
      <button type="button" class="gbtn" onclick="setSitting('2',this)">Sitting Part B (~8 min: D6-D10)</button>
      <button type="button" class="gbtn" onclick="copyAllGrades()">Copy Owner Grades JSON</button>
      <button type="button" class="gbtn" onclick="downloadAllGrades()">Download Owner Grades JSON</button>
      <button type="button" class="gbtn" onclick="clearAllGrades()">Reset Grades</button>
    </div>
  </div>
</header>

<section class="panel">
  <h2>Objective Human Grading Key (Always Visible &mdash; RUBRIC.md v4.0)</h2>
  <p style="margin-bottom:10px">Quick-grade every asset in ~20s: pick <strong>Blind Slot</strong> (or <em>Can't tell</em>) &rarr; click <strong>Reveal &amp; Inspect</strong> &rarr; score <strong>Axis 1</strong>, <strong>Verdict</strong>, and a <strong>One-Line Reason</strong>. Optional diagnostic axes expand if you want to pinpoint exact failure areas. Any <code>Weak</code>, <code>Reject</code>, or <code>Worse</code> verdict automatically unlocks a linked revision.</p>
  <div class="key-grid">
    <div class="key-item"><strong>1. Concept-to-Model Realization (1-5) *</strong><br>1=unrelated/melted/wrong shape &middot; 3=recognizable with drift &middot; 5=unmistakable faithful silhouette, landmarks &amp; colors. <em>(On 8B HUD: Layout &amp; Spec Fidelity 1-5.)</em></div>
    <div class="key-item"><strong>9. Overall Asset Verdict * + One-Line Reason *</strong><br><code>Great</code> / <code>Strong</code> / <code>Mid</code> / <code>Weak</code> / <code>Reject</code> + your verbatim reason (imported directly to <code>docs/verdicts/</code>).</div>
    <div class="key-item"><strong>7. TSPS Technical Readiness (Auto-Filled)</strong><br>Read-only badge populated strictly from verified <code>ok===true</code> wire/roundtrip/locked-contract &amp; live-TSPS receipts.</div>
    <div class="key-item"><strong>Optional Axes 2-6 &amp; 8 (Motion)</strong><br>2: 1x Silhouette &middot; 3: OSRS Era &middot; 4: Focal Sharpness &middot; 5: Color/Anti-Crush &middot; 6: Scale/Grounding &middot; 8: Motion (D5/D7/D10 only).</div>
  </div>
</section>

<section class="panel">
  <h2>10-Domain Coverage Matrix (All 10 Domains &mdash; Click Any Domain to Jump)</h2>
  <table class="bench-tbl">
    <thead><tr><th>#</th><th>Domain</th><th>What Is Being Tested</th><th>Builds</th><th>Avg Realization</th><th>Locked Gates</th><th>TSPS Live</th><th>Owner Progress</th></tr></thead>
    <tbody>{''.join(matrix_rows)}</tbody>
  </table>
</section>

{''.join(extra_sections)}
{''.join(domain_sections_html)}
{blocked_notice_html}

<div id="lb" onclick="this.classList.remove('open')">
  <img id="lb-img" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7" alt="Lightbox preview">
  <div id="lb-cap"></div>
</div>
<script>
document.querySelectorAll('.lb-img').forEach(el=>{{
  el.addEventListener('click',()=>{{
    document.getElementById('lb-img').src=el.src;
    document.getElementById('lb-cap').textContent=(el.dataset.caption||el.alt)+' ('+el.naturalWidth+'x'+el.naturalHeight+')';
    document.getElementById('lb').classList.add('open');
  }});
}});
document.addEventListener('keydown',e=>{{if(e.key==='Escape')document.getElementById('lb').classList.remove('open');}});
window.setSitting=(part,btn)=>{{
  document.querySelectorAll('.hub-grade-bar .gbtn').forEach(b=>{{if(b.onclick&&String(b.onclick).includes('setSitting'))b.classList.remove('active');}});
  if(btn) btn.classList.add('active');
  document.querySelectorAll('[data-part]').forEach(sec=>{{
    sec.style.display=(part==='all'||sec.dataset.part===part)?'':'none';
  }});
}};
(function(){{
  const KEY='osrs_forge_grades_v60';
  const load=()=>{{try{{const d=JSON.parse(localStorage.getItem(KEY)||'{{}}'); return {{assets:d.assets||{{}},pre_mcp_comparisons:d.pre_mcp_comparisons||{{}},knob_boards:d.knob_boards||{{}}}};}}catch(_){{return {{assets:{{}},pre_mcp_comparisons:{{}},knob_boards:{{}}}};}}}};
  const save=(obj)=>localStorage.setItem(KEY,JSON.stringify(obj));
  const cards=[...document.querySelectorAll('.card[data-grade-key]')];
  function syncAll(){{
    const st=load(); let graded=0; const domDone={{}}; const domTot={{}};
    cards.forEach(card=>{{
      const gk=card.dataset.gradeKey; const dom=card.dataset.domain;
      domTot[dom]=(domTot[dom]||0)+1; domDone[dom]=domDone[dom]||0;
      const g=st.assets[gk];
      if(g && g.verdict){{ graded++; domDone[dom]++; }}
      card.querySelectorAll('.cg-row[data-axis]').forEach(row=>{{
        const ax=row.dataset.axis; const cur=g?g[ax]:undefined;
        row.querySelectorAll('button').forEach(b=>b.classList.toggle('active',String(b.dataset.v)===String(cur)));
      }});
      const bp=card.querySelector('.blind-picks');
      const dp=card.querySelector('.diag-panel');
      if(bp){{
        const curp=g?g.blind_pick:undefined;
        const locked=Boolean(curp);
        bp.querySelectorAll('button[data-pick]').forEach(b=>{{
          b.classList.toggle('active',String(b.dataset.pick)===String(curp));
          b.disabled=locked;
        }});
        if(dp) dp.classList.toggle('hidden',!(curp || (g&&g.revealed)));
      }}
      const rin=card.querySelector('.reason-in');
      if(rin){{
        const targetVal=(g && g.owner_reason)?g.owner_reason:'';
        if(rin.value!==targetVal) rin.value=targetVal;
      }}
    }});
    Object.keys(domTot).forEach(d=>{{
      const td=document.getElementById('dom-grade-'+d);
      if(td) td.textContent=(domDone[d]||0)+'/'+domTot[d]+' graded';
    }});
    document.querySelectorAll('.pre-mcp-box').forEach(box=>{{
      const dom=box.dataset.preMcpDomain; const cur=(st.pre_mcp_comparisons[dom]||{{}}).choice;
      box.querySelectorAll('button[data-cmp]').forEach(b=>b.classList.toggle('active',b.dataset.cmp===cur));
    }});
    document.querySelectorAll('.knob-card').forEach(kc=>{{
      const kid=kc.dataset.knobId; const cur=st.knob_boards[kid];
      kc.querySelectorAll('button[data-kv]').forEach(b=>b.classList.toggle('active',String(b.dataset.kv)===String(cur)));
    }});
    const sum=document.getElementById('hub-grade-summary');
    if(sum) sum.textContent='Owner Grading: '+graded+' / '+cards.length+' graded (keyed to full evidence manifest)';
  }}
  cards.forEach(card=>{{
    const ensure=(st)=>{{
      const gk=card.dataset.gradeKey;
      if(!st.assets[gk]) st.assets[gk]={{asset_id:card.dataset.assetId,asset_name:card.dataset.assetName,domain_id:card.dataset.domain}};
      return st.assets[gk];
    }};
    card.querySelectorAll('.cg-row[data-axis] button').forEach(btn=>{{
      btn.addEventListener('click',()=>{{
        const st=load(); const g=ensure(st); const ax=btn.closest('.cg-row').dataset.axis;
        const v=btn.dataset.v; g[ax]=isNaN(Number(v))?v:Number(v); g.graded_at=new Date().toISOString();
        save(st); syncAll();
      }});
    }});
    card.querySelectorAll('.blind-picks button[data-pick]').forEach(btn=>{{
      btn.addEventListener('click',()=>{{
        const st=load(); const g=ensure(st);
        if(g.blind_pick) return;
        g.blind_pick=btn.dataset.pick; g.revealed=true;
        save(st); syncAll();
      }});
    }});
    card.querySelectorAll('.blind-picks button[data-reveal]').forEach(btn=>{{
      btn.addEventListener('click',()=>{{
        const st=load(); const g=ensure(st);
        if(!g.blind_pick){{ alert('Please select a Blind Slot (A/B/C/D or Can\\'t tell) before revealing diagnostic renders.'); return; }}
        g.revealed=true; save(st); syncAll();
      }});
    }});
    const rin=card.querySelector('.reason-in');
    if(rin) rin.addEventListener('input',()=>{{
      const st=load(); const g=ensure(st); g.owner_reason=rin.value; save(st);
    }});
  }});
  document.querySelectorAll('.pre-mcp-box button[data-cmp]').forEach(btn=>{{
    btn.addEventListener('click',()=>{{
      const st=load(); const dom=btn.closest('.pre-mcp-box').dataset.preMcpDomain;
      st.pre_mcp_comparisons[dom]={{choice:btn.dataset.cmp,graded_at:new Date().toISOString()}};
      save(st); syncAll();
    }});
  }});
  document.querySelectorAll('.knob-card button[data-kv]').forEach(btn=>{{
    btn.addEventListener('click',()=>{{
      const st=load(); const kid=btn.closest('.knob-card').dataset.knobId;
      st.knob_boards[kid]=Number(btn.dataset.kv); save(st); syncAll();
    }});
  }});
  const exportCurrent=()=>{{
    const st=load();
    const activeKeys=new Set(cards.map(c=>c.dataset.gradeKey));
    const assets={{}};
    activeKeys.forEach(k=>{{ if(st.assets[k]) assets[k]=st.assets[k]; }});
    return {{assets,pre_mcp_comparisons:st.pre_mcp_comparisons||{{}},knob_boards:st.knob_boards||{{}}}};
  }};
  window.copyAllGrades=async ()=>{{
    const txt=JSON.stringify(exportCurrent(),null,2);
    try{{if(navigator.clipboard && window.isSecureContext){{await navigator.clipboard.writeText(txt); alert('Copied Owner Grades JSON to clipboard.'); return;}}}}catch(_){{}}
    window.prompt('Copy Owner Grades JSON (Ctrl+C):', txt);
  }};
  window.downloadAllGrades=()=>{{
    const blob=new Blob([JSON.stringify(exportCurrent(),null,2)],{{type:'application/json'}});
    const a=document.createElement('a'); a.href=URL.createObjectURL(blob); a.download='osrs-forge-v6-owner-grades.json'; a.click();
  }};
  window.clearAllGrades=()=>{{if(confirm('Clear all saved v6.0 grades?')){{localStorage.removeItem(KEY);syncAll();}}}};
  syncAll();
}})();
</script>
</html>
"""
    dst.write_text(page, encoding="utf-8")
    return {
        "ok": missing_thumbs == 0 and (len(blocked_assets) == 0 if enforce_visual_judge else True),
        "index_html": str(dst),
        "count": n_dom_total,
        "blocked_assets": blocked_assets,
        "total_workflows_scanned": len(items),
        "loaded_thumbnails": total_thumbs,
        "missing_thumbnails": missing_thumbs,
        "all_gates_ok": all_gates_ok,
        "all_packs_ok": all_packs_ok,
        "live_tsps_ok": live_tsps_ok,
    }
