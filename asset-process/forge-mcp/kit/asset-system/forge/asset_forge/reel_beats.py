"""Optional timing and framing proof for a continuous gameplay reel."""
from __future__ import annotations

import math
import re
import subprocess
from bisect import bisect_right
from fractions import Fraction

from PIL import Image, ImageDraw, ImageOps

from .showcase_reel import _font, lint_reel_text

from .authoring_schema import BEAT_PROPERTIES

SCALE = ("scale=1280:840:force_original_aspect_ratio=decrease:force_divisible_by=2:"
         "out_range=tv,pad=1280:840:(ow-iw)/2:(oh-ih)/2:color=0x181b23,setsar=1")


def validate(beats, side):
    if side not in ("auto", "left", "right"):
        raise ValueError("panel_side must be auto, left or right")
    if beats is None:
        return
    if not isinstance(beats, list) or not 1 <= len(beats) <= 16:
        raise ValueError("Supply 1 to 16 beats per inspection")
    names = set()
    for b in beats:
        if not isinstance(b, dict) or set(b) != {"name", "start_s", "end_s", "box"}:
            raise ValueError("Each beat needs name, start_s, end_s, box")
        name, a, z, box = (b[k] for k in ("name", "start_s", "end_s", "box"))
        if (not isinstance(name, str) or not name.strip() or len(name) > 48 or
                not name.isprintable() or name in names or not lint_reel_text([name])["ok"]):
            raise ValueError("Give each beat a distinct neutral printable name (1-48 characters)")
        names.add(name)
        if not all(type(v) in (int, float) and math.isfinite(v) for v in (a, z)) or not 0 <= a < z:
            raise ValueError(f"{name}: require 0 <= start_s < end_s")
        if (not isinstance(box, list) or len(box) != 4 or not all(type(x) is int for x in box)
                or not 0 <= box[0] < box[2] <= 1280 or not 0 <= box[1] < box[3] <= 840):
            raise ValueError(f"{name}: box must be [left,top,right,bottom] inside 1280x840")


def _trace(log, tag):
    prefix = rf"\[showinfo@{tag} [^\]]+\] "
    base = re.search(prefix + r"config in time_base:\s*(\d+/\d+)", log)
    rows = re.findall(prefix + r"n:\s*(\d+)\s+pts:\s*(-?\d+).*?\bchecksum:([0-9A-Fa-f]+)", log)
    if not base or not rows or any(i != int(row[0]) for i, row in enumerate(rows)):
        raise ValueError("Need FFmpeg with named showinfo filters and frame checksums for beat proof")
    unit = Fraction(base[1])
    return [(int(pts) * unit, key) for _, pts, key in rows]


def trace(log):
    """Validate the inferred source index at every 25 Hz tick before scaling."""
    raw, converted = _trace(log, "raw"), _trace(log, "converted")
    ticks = [int(t * 25 + Fraction(1, 2)) for t, _ in raw]
    if raw[0][0] != 0 or any(a[0] > b[0] for a, b in zip(raw, raw[1:])):
        raise ValueError("Need a monotonic capture timeline starting at zero")
    mapping = [bisect_right(ticks, n) - 1 for n in range(len(converted))]
    for n, (t, key) in enumerate(converted):
        if t * 25 != n or raw[mapping[n]][1] != key:
            raise ValueError(f"Cannot confirm rate conversion at frame {n}. Check source timestamps.")
    return [float(t) for t, _ in raw], mapping


def check_decoded(log, count):
    rows = _trace(log, "final")
    if len(rows) != count or any(t * 25 != n for n, (t, _) in enumerate(rows)):
        raise ValueError("Decoded timeline differs from rate-conversion trace")


def _width(n, intro, side):
    # Overlay truncates the offset to an integer then aligns to the even chroma grid.
    distance = 548 * min(1, max(0, (n / 25 - intro + .48) / .48))
    offset = -distance if side == "left" else 732 + distance
    x = int(offset) & ~1
    return x + 548 if side == "left" else 1280 - x


def overlay(side, intro):
    shift = f"w*clip((t-{intro:.4f}+0.48)/0.48,0,1)"
    return "-" + shift if side == "left" else "1280-w+" + shift


def plan(beats, side, intro, times, mapping):
    """Audit half-open windows, including gaps that start before a cue."""
    rows = []
    intro = float(f"{intro:.4f}")
    if not mapping or not math.isfinite(intro):
        raise ValueError("Need a finite opening and a nonempty recording")
    costs = {"left": [], "right": []}
    for beat in beats:
        a, z = beat["start_s"], beat["end_s"]
        if a > times[-1] or z > max(times[-1], len(mapping) / 25):
            raise ValueError(f"{beat['name']}: window exceeds capture, check clock origin or record longer")
        mid = (a + z) / 2
        raw = [i for i, t in enumerate(times) if a <= t < z]
        out = [n for n in range(len(mapping)) if a <= n / 25 < z]
        kept = [n for n, i in enumerate(mapping) if a <= times[i] < z]
        matched = [n for n in out if a <= times[mapping[n]] < z]
        gaps = [(t, u) for t, u in zip(times, times[1:]) if t < z and u > a and round(u-t, 6) > .1]
        advice = []
        if not raw:
            advice.append("No source picture starts here. Check the recording clock and recapture the cue.")
        elif not kept:
            advice.append("25 fps discarded this entire cue. Record another continuous take with a longer visible pose.")
        elif not matched:
            advice.append(f"Cue shifted outside this window. Inspect output frame {kept[0]} and verify timing.")
        elif len(matched) == 1:
            advice.append(f"Only frame {matched[0]} aligns inside the window. Inspect its neighbours at speed.")
        if not out:
            advice.append("No output tick in this window. Inspect adjacent ticks against the original.")
        if gaps:
            advice.append(f"Capture gap crosses this beat at {gaps[0][0]:.4f}s. Warm up the client and retake.")
        source = min(raw or range(len(times)), key=lambda i: abs(times[i] - mid))
        center = min(matched or kept or out or range(len(mapping)), key=lambda n: abs(n / 25 - mid))
        samples = [min(center - 1, out[0]) if out else center - 1, center,
                   max(center + 1, out[-1]) if out else center + 1]
        samples = [max(0, min(len(mapping)-1, n)) for n in samples]
        # Protect both scheduled ticks and any shifted pictures of this beat.
        first = min(out + kept or [center])
        widths = {edge: _width(first, intro, edge) for edge in costs}
        x, _, r, _ = beat["box"]
        overlaps = {"left": max(0, min(r, widths["left"]) - x),
                    "right": max(0, r - max(x, 1280 - widths["right"]))}
        for edge in costs:
            costs[edge].append(overlaps[edge] / (r - x))
        rows.append(dict(**beat, capture_frames=len(raw), output_ticks=len(out),
                         retained_capture_frames=len({mapping[n] for n in kept}),
                         full_panel_ticks=sum(n/25 <= intro - .48 for n in matched),
                         matched_ticks=len(matched), gaps_over_100ms=gaps,
                         first_protected_frame=first, overlap_px=overlaps,
                         source_index=source, source_s=times[source], decoded_indices=samples,
                         decoded_s=[n/25 for n in samples], mapped_source_s=[times[mapping[n]] for n in samples],
                         advice=advice))
    best = min(costs, key=lambda k: (max(costs[k]), sum(costs[k])))
    selected = best if side == "auto" else side
    for row in rows:
        overlap = row["overlap_px"][selected]
        if overlap:
            other = "left" if selected == "right" else "right"
            n = row["first_protected_frame"]
            fix = (f"Try panel_side={other} and recheck other beats." if not row["overlap_px"][other]
                   else f"Reframe {overlap}px away from the {selected} edge or stage the action after {intro}s.")
            row["advice"].append(f"Panel covers {overlap}px of this box at {n/25:.2f}s. {fix}")
    notes = []
    if not any(r["full_panel_ticks"] and not r["overlap_px"][selected] for r in rows):
        notes.append("Mark an unobscured opening beat with the full concept present before the slide.")
    return dict(panel_side=selected, suggested_side=best, beats=rows, advice=notes)


def _extract(ff, path, folder, tag, indices):
    ordered = sorted(set(indices))
    select = "+".join(f"eq(n,{n})" for n in ordered)
    filters = f"select='{select}'" + ("," + SCALE if tag == "src" else "")
    cmd = [str(ff), "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file,pipe",
           "-i", str(path), "-map", "0:v:0", "-vf", filters, "-fps_mode", "passthrough",
           "-frames:v", str(len(ordered)), "-threads", "1", f"{tag}%04d.png"]
    run = subprocess.run(cmd, cwd=folder, capture_output=True, text=True, errors="replace", timeout=240)
    files = sorted(folder.glob(tag + "*.png"))
    if run.returncode or len(files) != len(ordered):
        raise ValueError(f"Cannot extract {tag} proof frames: {run.stderr[-350:]}")
    return dict(zip(ordered, files))


def board(ff, src, movie, folder, proof, output):
    """One aligned uncomposited crop and three decoded crops per marked region."""
    rows = proof["beats"]
    raw = _extract(ff, src, folder, "src", [r["source_index"] for r in rows])
    final = _extract(ff, movie, folder, "dst", [n for r in rows for n in r["decoded_indices"]])
    sheet = Image.new("RGB", (1560, 320 * len(rows)), "#151921")
    draw = ImageDraw.Draw(sheet)
    title, label = _font(18, True), _font(15)
    for i, row in enumerate(rows):
        y = i * 320
        a, z = row["start_s"], row["end_s"]
        draw.text((10, y + 6), f"{row['name']}    {a:g} - {z:g} s", font=title, fill="#ffe6c4")
        paths = [raw[row["source_index"]], *(final[n] for n in row["decoded_indices"])]
        for j, (path, t) in enumerate(zip(paths, [row["source_s"], *row["decoded_s"]])):
            x = 390 * j
            tag = "Source" if not j else f"MP4  #{row['decoded_indices'][j-1]}"
            note = "" if a <= t < z else "  (context)"
            if j:
                note += f"   src {row['mapped_source_s'][j-1]:.4f}"
            draw.text((x+10, y+35), f"{tag}    {t:.4f} s{note}", font=label,
                      fill="#ffbf7d" if not j else "#cae9f0")
            with Image.open(path) as frame:
                crop = frame.crop(tuple(row["box"]))
                if crop.width > 384 or crop.height > 248:
                    crop = ImageOps.contain(crop, (384, 248), Image.Resampling.LANCZOS)
                sheet.paste(crop, (x+(390-crop.width)//2, y+60+(248-crop.height)//2))
    sheet.save(output)
