"""Place concept sheets beside one continuous local gameplay recording."""
from __future__ import annotations

import hashlib
import re
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from . import paths, reel_beats
from .showcase_reel import (
    SOFTWARE_MARKERS, _font, extract_contact_sheet, lint_reel_text, probe_mp4,
)


def _hash(file):
    with file.open("rb") as stream:
        hasher = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def _frame_stats(log):
    sample = re.findall(r"\bn:\s*\d+\s+pts:\s*-?\d+\s+pts_time:([\d.eE+-]+).*?\bchecksum:([0-9A-Fa-f]+)", log)
    if len(sample) < 2:
        raise ValueError("Could not read frame timestamps")
    times = [float(t) for t, _ in sample]
    gaps = [b - a for a, b in zip(times, times[1:])]
    if min(gaps) < 0:
        raise ValueError("Non-monotonic source")
    return dict(frames=len(sample), span_s=round(times[-1] - times[0], 4),
                max_gap_s=round(max(gaps), 4), distinct_checksums=len({h for _, h in sample}),
                gaps_over_50ms=sum(round(gap, 6) > .05 for gap in gaps),
                gaps_over_100ms=[round(times[i] - times[0], 4) for i, gap in enumerate(gaps)
                                 if round(gap, 6) > .10])


def _inspect(ff, path, *, timing=False, expected=None):
    filters = "setpts=PTS-STARTPTS,showinfo@raw,fps=25,showinfo@converted" if timing else "showinfo"
    if expected is not None:
        filters = "showinfo@final"
    cmd = [str(ff), "-nostdin", "-hide_banner", "-xerror", "-protocol_whitelist", "file,pipe",
           "-i", str(path), "-map", "0:v:0", "-vf", filters, "-f", "null", "-"]
    run = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=240)
    if run.returncode:
        raise ValueError("Cannot decode recording: " + run.stderr[-350:])
    if timing:
        times, mapping = reel_beats.trace(run.stderr)
        log = "\n".join(line for line in run.stderr.splitlines() if "[showinfo@raw " in line)
        return _frame_stats(log), times, mapping
    if expected is not None:
        reel_beats.check_decoded(run.stderr, expected)
    return _frame_stats(run.stderr)


def _motion_probe(ff, path, intro_s):
    """Screen the uncomposited post-intro source for repeated or near-duplicate cards."""
    filters = f"setpts=PTS-STARTPTS,trim=start={intro_s:.6f},fps=25,mpdecimate,showinfo"
    cmd = [str(ff), "-nostdin", "-hide_banner", "-xerror", "-protocol_whitelist", "file,pipe",
           "-i", str(path), "-map", "0:v:0", "-vf", filters, "-f", "null", "-"]
    run = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=240)
    if run.returncode:
        raise ValueError("Cannot measure source activity: " + run.stderr[-350:])
    pts = [float(s) for s in re.findall(r"\bpts_time:([\d.eE+-]+)", run.stderr)]
    # A burst of at least six distinct pictures in half a second excludes
    # the stepped slide reel. This says nothing about artistic quality or origin.
    burst = any(b - a <= .5 for a, b in zip(pts, pts[5:]))
    if not burst:
        raise ValueError("No continuous action found after the opening. Check source for slides or holds.")
    return dict(probe_fps=25, retained_pictures=len(pts), first_s=pts[0], last_s=pts[-1])


def _panel(title, concepts, destination, second_title=None, side="left"):
    if not 1 <= len(concepts) <= 2:
        raise ValueError("Supply one or two original concept sheets")
    if second_title is not None and (len(concepts) != 2 or not second_title.strip()):
        raise ValueError("A second title requires two concepts and a nonempty label")
    if not title.strip() or not lint_reel_text([title, second_title or ""])["ok"]:
        raise ValueError("Supply a neutral title")
    panel = Image.new("RGB", (548, 840), "#181b23")
    draw = ImageDraw.Draw(panel)
    draw.rectangle((543, 0, 547, 839) if side == "left" else (0, 0, 4, 839), fill="#c99562")
    draw.text((21, 23), "C O N C E P T    /    I N   P L A Y", font=_font(15), fill="#efbc83")
    title_font = next((_font(n, True) for n in range(41, 18, -1)
                       if draw.textlength(title, font=_font(n, True)) <= 498), None)
    if title_font is None:
        raise ValueError("Use a shorter title")
    draw.text((19, 48), title, font=title_font, fill="#fcf2e2")
    with Image.open(concepts[0]) as first:
        h1 = round(504 * first.height / first.width)
    if len(concepts) == 2:
        h1 = max(208, min(438, h1))
        gap = 54 if second_title else 20
        slots = [(104, h1), (104 + h1 + gap, 716 - h1 - gap)]
        if second_title:
            font = _font(28, True)
            if draw.textlength(second_title, font=font) > 498:
                raise ValueError("Use a shorter second title")
            draw.text((20, 115 + h1), second_title, font=font, fill="#fcf2e2")
    else:
        slots = [(104, 716)]
    for source, (top, height) in zip(concepts, slots):
        with Image.open(source) as im:
            scaled = ImageOps.contain(im.convert("RGBA"), (504, height), Image.Resampling.LANCZOS)
            panel.paste(scaled, (20 + (504 - scaled.width) // 2, top + (height - scaled.height) // 2),
                        scaled.getchannel("A"))
    panel.save(destination)


def encode_gameplay_reel(video, out_mp4, *, title, concepts, intro_s=4.8, sample_s=None,
                         second_title=None, beats=None, panel_side="auto"):
    """Preserve time and aspect ratio. The live source runs under the opening panel."""
    ff = paths.get_ffmpeg_exe()
    if not ff:
        return {"ok": False, "status": "needs_ffmpeg"}
    src, dst = Path(video).resolve(strict=True), Path(out_mp4).absolute()
    sheets = [Path(c).resolve(strict=True) for c in concepts]
    if src.suffix.lower() not in (".mp4", ".webm", ".mov", ".mkv") or any(
            term in src.name.lower() for term in SOFTWARE_MARKERS):
        raise ValueError("Provide a local gameplay recording")
    reel_beats.validate(beats, panel_side)
    detail = dst.with_name(dst.stem + "-beats.png")
    if beats and detail.exists():
        raise ValueError("Choose a fresh beat board")
    board = dst.with_name(dst.stem + "-decoded.png")
    if dst.suffix.lower() != ".mp4" or dst.exists() or board.exists():
        raise ValueError("Choose a fresh MP4 output and decoded board")
    dst.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dst.parent, prefix="reel-") as td:
        folder = Path(td)
        panel, movie, grid = folder / "panel.png", folder / "movie.mp4", folder / "grid.png"
        proof = None
        if beats:
            frames, times, mapping = _inspect(ff, src, timing=True)
            proof = reel_beats.plan(beats, panel_side, intro_s, times, mapping)
            panel_side = proof["panel_side"]
        else:
            frames = _inspect(ff, src)
            if panel_side == "auto":
                panel_side = "left"
        _panel(title, sheets, panel, second_title, panel_side)
        if frames["distinct_checksums"] < 2 or not 1 <= intro_s <= frames["span_s"] - 1:
            raise ValueError("Need movement and at least one second after the opening")
        marks = sample_s if sample_s is not None else [
            intro_s / 2, *(intro_s + f * (frames["span_s"] - intro_s) for f in (.2, .5, .8))]
        if len(marks) not in (4, 8) or not all(0 <= t < frames["span_s"] - .08 for t in marks):
            raise ValueError("Choose four or eight timestamps inside the recording")
        motion = _motion_probe(ff, src, intro_s)
        # Only the concept column moves. No optical flow, time scaling or repeated playback.
        x = reel_beats.overlay(panel_side, intro_s)
        graph = (
            f"[0:v:0]setpts=PTS-STARTPTS,fps=25,{reel_beats.SCALE}[game];"
            f"[game][1:v]overlay=x='{x}':y=0:eof_action=repeat,format=yuv420p[out]"
        )
        cmd = [str(ff), "-nostdin", "-hide_banner", "-v", "error", "-xerror",
               "-protocol_whitelist", "file,pipe", "-i", str(src), "-i", str(panel),
               "-filter_complex", graph, "-map", "[out]", "-an", "-map_metadata", "-1",
               "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p",
               "-crf", "16", "-movflags", "+faststart", "-threads", "4", str(movie)]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.returncode:
            raise ValueError("Encoding failed: " + result.stderr[-400:])
        info, decoded = probe_mp4(movie), _inspect(ff, movie, expected=len(mapping) if proof else None)
        if (not info["ok"] or (info["codec"], info["profile"], info["pix_fmt"],
                               info["width"], info["height"], info["fps"]) !=
                ("h264", "High", "yuv420p", 1280, 840, 25)
                or abs(decoded["span_s"] - frames["span_s"]) > .12):
            raise ValueError(f"Stream or duration mismatch: {info}, {frames}, {decoded}")
        receipt = extract_contact_sheet(movie, grid, marks)
        if not receipt["ok"]:
            raise ValueError(f"Decoded contact sheet failed: {receipt}")
        if proof:
            inspection = folder / "beats.png"
            reel_beats.board(ff, src, movie, folder, proof, inspection)
            proof.update(board=str(detail), board_sha256=_hash(inspection))
            inspection.rename(detail)
        movie.rename(dst)
        grid.rename(board)
    return dict(ok=True, source=frames, decoded=decoded, stream=info, motion_probe=motion,
                video_sha256=_hash(src), concept_sha256=[_hash(c) for c in sheets],
                mp4_path=str(dst), mp4_sha256=_hash(dst), decoded_board=str(board),
                board_sha256=_hash(board), timestamps_s=marks, panel_ends_s=intro_s,
                panel_side=panel_side, beat_review=proof,
                source_provenance_verified=False, audio_included=False)
