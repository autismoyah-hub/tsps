"""Native-render slide reel encoder for D10 `media_showcase` (Forge v4.0).

`domain_builders.encode_showcase_reel` is model-centric (it spins ONE model through the software renderer), so
every proof suite re-implemented a slide reel with ad-hoc ffmpeg calls - and one of them leaked judge scores
into slide captions. This module is the audited implementation:

  * `lint_reel_text(texts)`       refuses captions that leak verdict vocabulary (tiers, scores, PASS/FAIL, judge).
  * `encode_slide_reel(slides, out_mp4)`  1280x840 @ 25 fps H.264 High / yuv420p from still images that must
                                  already exist (native client renders, live captures, UI sprites); refuses any
                                  slide marked or named as a software / diagnostic render.
  * `extract_contact_sheet(mp4, out_png)`  balanced 2x2 sheet of four frames decoded FROM the encoded MP4 (one
                                  per quarter of the reel, each from a different slide when >= 4 slides exist).
  * `probe_mp4(mp4)`              stream facts parsed from ffmpeg's own stream banner (codec, profile, WxH, fps).

Returns `status: "needs_ffmpeg"` (ok False) when no ffmpeg binary resolves through `paths.get_ffmpeg_exe()`.
"""
from __future__ import annotations

import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from . import paths

LEAK_PATTERNS = (
    r"\b(strong|close|usable|clearly below|reject(ed)?|better)\b\s*(tier|\(|:)", r"\btier\b", r"\b\d(\.\d+)?\s*/\s*5\b", r"\bscore[sd]?\b",
    r"\b(pass|passed|fail|failed|needs_work|needs work)\b", r"\bjudge[ds]?\b", r"\bverdict\b", r"\bnoul\b", r"\bwin[s]?\b|\bloss(es)?\b",
)
SOFTWARE_MARKERS = ("software", "diagnostic", "osrs_renderer", "portable_render")


def lint_reel_text(texts: list[str]) -> dict[str, Any]:
    """Fail if any caption leaks verdict / score vocabulary (a showcase reel must be judged blind)."""
    hits = []
    for t in texts:
        for pat in LEAK_PATTERNS:
            m = re.search(pat, str(t), flags=re.I)
            if m:
                hits.append({"text": str(t), "match": m.group(0)})
    return {"ok": not hits, "leaks": hits}


def _font(sz: int, bold: bool = False):
    cands = (["C:/Windows/Fonts/georgiab.ttf", "C:/Windows/Fonts/segoeuib.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"] if bold
             else ["C:/Windows/Fonts/tahoma.ttf", "C:/Windows/Fonts/segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"])
    for fp in cands:
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, sz)
            except Exception:
                continue
    return ImageFont.load_default()


def render_slide(image_path: str | Path, title: str, subtitle: str, size: tuple[int, int] = (1280, 840)) -> Image.Image:
    w, h = size
    canvas = Image.new("RGB", (w, h), (16, 18, 22))
    dr = ImageDraw.Draw(canvas)
    dr.rectangle([0, 0, w, 74], fill=(28, 24, 19))
    dr.line([(0, 74), (w, 74)], fill=(196, 158, 74), width=2)
    dr.text((28, 12), title, fill=(255, 212, 102), font=_font(24, True))
    dr.text((28, 44), subtitle, fill=(214, 218, 224), font=_font(15))
    im = Image.open(image_path).convert("RGB")
    bw, bh = w - 56, h - 130
    sc = min(bw / im.width, bh / im.height)
    nw, nh = max(1, round(im.width * sc)), max(1, round(im.height * sc))
    ox, oy = (w - nw) // 2, 96 + (bh - nh) // 2
    dr.rectangle([ox - 8, oy - 8, ox + nw + 7, oy + nh + 7], fill=(24, 22, 19), outline=(92, 80, 62), width=2)
    canvas.paste(im.resize((nw, nh), Image.Resampling.LANCZOS), (ox, oy))
    return canvas


def probe_mp4(mp4_path: str | Path) -> dict[str, Any]:
    ff = paths.get_ffmpeg_exe()
    if not ff:
        return {"ok": False, "status": "needs_ffmpeg"}
    r = subprocess.run([str(ff), "-hide_banner", "-i", str(mp4_path)], capture_output=True, text=True)
    m = re.search(r"Video:\s*(\w+)(?:\s*\(([^)]*)\))?.*?,\s*(\w+)(?:\([^)]*\))?,\s*(\d+)x(\d+).*?([\d.]+)\s*fps", r.stderr, flags=re.S)
    d = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", r.stderr)
    if not m:
        return {"ok": False, "status": "no_video_stream", "stderr_tail": r.stderr[-400:]}
    dur = (int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3))) if d else None
    return {"ok": True, "codec": m.group(1), "profile": (m.group(2) or "").strip(), "pix_fmt": m.group(3), "width": int(m.group(4)),
            "height": int(m.group(5)), "fps": float(m.group(6)), "duration_s": dur}


def encode_slide_reel(
    slides: list[dict[str, Any]],
    out_mp4: str | Path,
    *,
    fps: int = 25,
    size: tuple[int, int] = (1280, 840),
) -> dict[str, Any]:
    """`slides`: [{"image": path, "title": str, "subtitle": str, "seconds": float, "source": "native_fortis" | ...}]."""
    lint = lint_reel_text([str(s.get("title", "")) for s in slides] + [str(s.get("subtitle", "")) for s in slides])
    if not lint["ok"]:
        return {"ok": False, "status": "caption_leaks_verdict_vocabulary", "leaks": lint["leaks"]}
    missing = [str(s.get("image")) for s in slides if not Path(str(s.get("image"))).is_file()]
    if missing or not slides:
        return {"ok": False, "status": "missing_slide_images", "missing": missing}
    soft = [str(s["image"]) for s in slides
            if any(k in str(s.get("source", "")).lower() for k in SOFTWARE_MARKERS) or any(k in Path(str(s["image"])).name.lower() for k in SOFTWARE_MARKERS)]
    if soft:
        return {"ok": False, "status": "refused_software_or_diagnostic_frames", "frames": soft}
    ff = paths.get_ffmpeg_exe()
    if not ff:
        return {"ok": False, "status": "needs_ffmpeg"}
    out = Path(out_mp4)
    out.parent.mkdir(parents=True, exist_ok=True)
    starts, t = [], 0.0
    with tempfile.TemporaryDirectory(prefix="forge_reel_") as td:
        tdir = Path(td)
        fi = 0
        for s in slides:
            frame = render_slide(s["image"], str(s.get("title", "")), str(s.get("subtitle", "")), size)
            n = max(1, int(round(float(s.get("seconds", 2.0)) * fps)))
            starts.append(t)
            t += n / fps
            for _ in range(n):
                frame.save(tdir / f"f_{fi:05d}.png")
                fi += 1
        r = subprocess.run([str(ff), "-y", "-framerate", str(fps), "-i", str(tdir / "f_%05d.png"), "-c:v", "libx264", "-profile:v", "high",
                            "-pix_fmt", "yuv420p", "-crf", "17", "-movflags", "+faststart", str(out)], capture_output=True, text=True)
        if r.returncode != 0 or not out.is_file():
            return {"ok": False, "status": "ffmpeg_failed", "stderr_tail": r.stderr[-600:]}
    pr = probe_mp4(out)
    ok = bool(pr.get("ok") and pr.get("codec") == "h264" and pr.get("width") == size[0] and pr.get("height") == size[1] and abs(float(pr.get("fps", 0)) - fps) < 0.01)
    return {"ok": ok, "status": "encoded" if ok else "probe_mismatch", "mp4_path": str(out), "bytes": out.stat().st_size, "slides": len(slides),
            "slide_start_s": [round(x, 3) for x in starts], "duration_s": round(t, 3), "frames": fi, "probe": pr, "caption_lint": lint}


def extract_contact_sheet(mp4_path: str | Path, out_png: str | Path, timestamps: list[float], *, cell: tuple[int, int] = (640, 420)) -> dict[str, Any]:
    """Two-column sheet decoded from the MP4 itself, with four or eight frames."""
    ff = paths.get_ffmpeg_exe()
    if not ff:
        return {"ok": False, "status": "needs_ffmpeg"}
    if len(timestamps) not in (4, 8):
        return {"ok": False, "status": "need_exactly_4_timestamps",
                "error": "Choose four or eight timestamps."}
    cw, ch = cell
    sheet = Image.new("RGB", (cw * 2, ch * (len(timestamps) // 2)), (14, 16, 20))
    with tempfile.TemporaryDirectory(prefix="forge_sheet_") as td:
        for i, ts in enumerate(timestamps):
            fp = Path(td) / f"f{i}.png"
            r = subprocess.run([str(ff), "-y", "-ss", f"{ts:.3f}", "-i", str(mp4_path), "-frames:v", "1", str(fp)], capture_output=True, text=True)
            if r.returncode != 0 or not fp.is_file():
                return {"ok": False, "status": "frame_extract_failed", "timestamp": ts}
            with Image.open(fp) as im:
                im = im.convert("RGB")
                sc = min(cw / im.width, ch / im.height)
                rs = im.resize((max(1, round(im.width * sc)), max(1, round(im.height * sc))), Image.Resampling.LANCZOS)
            sheet.paste(rs, ((i % 2) * cw + (cw - rs.width) // 2, (i // 2) * ch + (ch - rs.height) // 2))
    Path(out_png).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png)
    return {"ok": True, "contact_sheet": str(out_png), "size": list(sheet.size), "timestamps_s": [round(float(x), 3) for x in timestamps]}
