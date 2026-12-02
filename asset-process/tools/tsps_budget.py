#!/usr/bin/env python3
"""tsps_budget.py - check a model (and its sampled animations) against TSPS's transport limits
BEFORE submitting it.

    python tsps_budget.py <model.bin> [more.bin ...]
    python tsps_budget.py boss.bin --frames 38                 # estimate a sampled sequence of 38 frames
    python tsps_budget.py boss.bin --frames 38 22 31 29        # several sequences at once
    python tsps_budget.py boss.bin --sampled idle.json         # exact, from bake_sampled.py output
    python tsps_budget.py --room chunk_*.bin                   # also totals a room's login cost

What it checks (TSPS main at 1e2fdbff, measured in the Raids IV spike, see author-pack/TSPS-BUDGET.md):

  MODEL    TSPS sends every custom model to every player at login in ONE packet:
               deflate(JSON({gamemodeId:"server",datasets:[{key:"customModels",rows:[{id,data:base64}]}]}))
           The cache editor refuses a model when  deflated + 8 > 65,535  (Assets.CacheEditor.cjs:218).
           SAFE <= 60,000   TIGHT 60,001..65,535   REFUSED > 65,535.   File cap 1,048,576 bytes.
  SAMPLED  A sampled animation is i16 x/y/z per vertex per frame (6 bytes), deflated, base64, cut into
           rows of <= 32,000 characters. Caps: <= 48 rows per animation (about 1,152,000 deflated bytes),
           <= 24,000 vertices, <= 240 frames, frame lengths sum <= 400 client ticks (8 s),
           <= 288 rows per registered source. NPC must have exactly ONE model part.
  LOGIN    Everything above is sent to every player at every login in one burst. A default server
           disconnects the login when 4,194,304 bytes are queued (measured: 3.13 MB logs in, 6.05 MB
           does not). The tool prints each asset's share of that 4 MiB.

The packet size is exact when Node.js is on the machine (TSPS deflates with Node's zlib, whose
output differs slightly from Python's). Without Node the Python figure is used and 1% is added.
Exit code: 0 all safe, 1 something tight, 2 something refused.
"""
from __future__ import annotations

import argparse
import base64
import json
import math
import os
import shutil
import subprocess
import sys
import zlib
from pathlib import Path

SAFE_PACKET = 60_000
HARD_PACKET = 65_535
FILE_CAP = 1024 * 1024
ROW_CHARS = 32_000
MAX_ROWS = 48
MAX_SOURCE_ROWS = 288
MAX_VERTS = 24_000
MAX_FRAMES = 240
MAX_TICKS = 400
# The server closes a login whose queued bytes reach OUTBOUND_WS_BUFFER_CRITICAL_BYTES (default 4 MiB).
# Every custom model and every sampled row of the WHOLE server is queued in that one burst.
LOGIN_BURST_DEFAULT = 4 * 1024 * 1024
# Deflated/raw ratio of sampled poses measured on Sanguinor (5,496 verts): 0.60 to 0.71. The worst
# measured value is used for estimates.
SAMPLED_RATIO = 0.71

NODE_SCRIPT = (
    "const fs=require('fs'),z=require('zlib');const [id,...files]=process.argv.slice(1);"
    "console.log(JSON.stringify(files.map(f=>z.deflateSync(Buffer.from(JSON.stringify({gamemodeId:'server',"
    "datasets:[{key:'customModels',rows:[{id:Number(id),data:fs.readFileSync(f).toString('base64')}]}]}))).length+8)))"
)


def find_node() -> str | None:
    found = shutil.which("node")
    if found:
        return found
    for candidate in (r"C:\Program Files\nodejs\node.exe", "/usr/local/bin/node", "/usr/bin/node"):
        if os.path.exists(candidate):
            return candidate
    return None


def packet_python(data: bytes, model_id: int) -> int:
    body = {"gamemodeId": "server", "datasets": [{"key": "customModels", "rows": [{"id": model_id, "data": base64.b64encode(data).decode()}]}]}
    return len(zlib.compress(json.dumps(body, separators=(",", ":")).encode(), 6)) + 8


def packets(files: list[Path], model_id: int) -> tuple[list[int], bool]:
    """Packet bytes per file, and whether they are exact (Node) or a padded Python estimate."""
    node = find_node()
    if node:
        try:
            out = subprocess.run([node, "-e", NODE_SCRIPT, str(model_id), *map(str, files)], capture_output=True, text=True, check=True)
            return json.loads(out.stdout), True
        except (subprocess.CalledProcessError, ValueError, OSError):
            pass
    return [math.ceil(packet_python(f.read_bytes(), model_id) * 1.01) for f in files], False


def model_counts(data: bytes) -> dict:
    """Vertex and triangle counts and the format, from the model's trailer."""
    if len(data) < 18:
        return {"format": "too short", "ok": False}
    marker = data[-2:]
    if marker == b"\xff\xfd":
        tail, name = 26, "v3 (ff fd)"
    elif marker in (b"\xff\xfe", b"\xff\xff"):
        tail, name = 23, "v2 (ff fe)" if marker == b"\xff\xfe" else "v1 (ff ff)"
    else:
        tail, name = 18, "legacy (no marker)"
    start = len(data) - tail
    verts = int.from_bytes(data[start:start + 2], "big")
    faces = int.from_bytes(data[start + 2:start + 4], "big")
    return {"format": name, "vertices": verts, "triangles": faces, "ok": 0 < verts <= 65535 and 0 < faces <= 65535}


def sampled_estimate(verts: int, frames: int, ratio: float = SAMPLED_RATIO) -> dict:
    raw = verts * frames * 6
    deflated = math.ceil(raw * ratio)
    chars = math.ceil(deflated / 3) * 4
    return {"frames": frames, "rawBytes": raw, "deflatedBytes": deflated, "rows": math.ceil(chars / ROW_CHARS), "exact": False}


def sampled_exact(path: Path) -> dict:
    doc = json.loads(path.read_text())
    rows = doc["rows"]
    first = rows[0]
    chars = sum(len(r["data"]) for r in rows)
    return {"frames": len(first["frameLengths"]), "ticks": sum(first["frameLengths"]), "vertexCount": first["vertexCount"],
            "rawBytes": first["vertexCount"] * len(first["frameLengths"]) * 6, "deflatedBytes": chars * 3 // 4,
            "rows": len(rows), "exact": True, "file": path.name,
            "rowTooLong": max(len(r["data"]) for r in rows) > ROW_CHARS}


def verdict_of(packet: int) -> str:
    return "SAFE" if packet <= SAFE_PACKET else "TIGHT" if packet <= HARD_PACKET else "REFUSED"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("models", nargs="+", type=Path)
    ap.add_argument("--id", type=int, default=1003000, help="model id the asset will get (changes the packet by a few bytes)")
    ap.add_argument("--frames", type=int, nargs="+", default=[], help="frame count of each planned sampled sequence (estimate)")
    ap.add_argument("--sampled", type=Path, nargs="+", default=[], help="bake_sampled.py output files (exact)")
    ap.add_argument("--room", action="store_true", help="also total the files as one room's login cost")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    missing = [str(f) for f in a.models if not f.is_file()]
    if missing:
        print("not a file: " + ", ".join(missing), file=sys.stderr)
        return 2
    sizes, exact = packets(a.models, a.id)
    worst = 0
    report = []
    for file, packet in zip(a.models, sizes):
        data = file.read_bytes()
        info = model_counts(data)
        row = {"file": str(file), "rawBytes": len(data), **info, "packetBytes": packet, "packetExact": exact,
               "packetOfCap": round(packet / HARD_PACKET, 3), "verdict": verdict_of(packet), "problems": []}
        if len(data) > FILE_CAP:
            row["verdict"] = "REFUSED"; row["problems"].append(f"file is {len(data):,} bytes; the cap is {FILE_CAP:,}")
        if not info.get("ok"):
            row["verdict"] = "REFUSED"; row["problems"].append("not a cache model TSPS can read (bad trailer or zero counts)")
        if row["verdict"] == "REFUSED" and packet > HARD_PACKET:
            row["problems"].append(f"packet {packet:,} > {HARD_PACKET:,}: TSPS refuses it; cut triangles or split the model")
        elif row["verdict"] == "TIGHT":
            row["problems"].append(f"packet {packet:,} is over the {SAFE_PACKET:,} safe line (hard cap {HARD_PACKET:,})")
        seqs = []
        verts = info.get("vertices", 0)
        if a.frames or a.sampled:
            for n in a.frames:
                seqs.append(sampled_estimate(verts, n))
            for path in a.sampled:
                seqs.append(sampled_exact(path))
            for s in seqs:
                bad = []
                if s["rows"] > MAX_ROWS: bad.append(f"{s['rows']} rows > {MAX_ROWS}")
                if s["frames"] > MAX_FRAMES: bad.append(f"{s['frames']} frames > {MAX_FRAMES}")
                if s.get("ticks", 0) > MAX_TICKS: bad.append(f"{s['ticks']} ticks > {MAX_TICKS}")
                if s.get("vertexCount", verts) > MAX_VERTS: bad.append(f"{s.get('vertexCount', verts)} vertices > {MAX_VERTS}")
                if s.get("vertexCount", verts) != verts: bad.append(f"baked for {s['vertexCount']} vertices, model has {verts}: it will not play")
                if s.get("rowTooLong"): bad.append("a row is longer than 32,000 characters")
                s["verdict"] = "REFUSED" if bad else ("TIGHT" if s["rows"] > 40 else "SAFE")
                s["problems"] = bad
                if bad: row["verdict"] = "REFUSED"; row["problems"].append("sampled: " + "; ".join(bad))
            total_rows = sum(s["rows"] for s in seqs)
            row["sampled"] = seqs
            row["sampledTotals"] = {"rows": total_rows, "deflatedBytes": sum(s["deflatedBytes"] for s in seqs),
                                    "sourcesNeeded": math.ceil(total_rows / MAX_SOURCE_ROWS),
                                    "maxFramesAtThisVertexCount": int(MAX_ROWS * ROW_CHARS * 3 / 4 / SAMPLED_RATIO / 6 / max(verts, 1))}
            if verts > MAX_VERTS:
                row["verdict"] = "REFUSED"; row["problems"].append(f"{verts} vertices > {MAX_VERTS}: no sampled animation can target it")
        worst = max(worst, {"SAFE": 0, "TIGHT": 1, "REFUSED": 2}[row["verdict"]])
        report.append(row)

    if a.json:
        print(json.dumps(report, indent=1))
        return worst
    for row in report:
        print(f"{row['verdict']:8s} {Path(row['file']).name}")
        print(f"         {row.get('format')}  {row.get('vertices', '?'):,} verts  {row.get('triangles', '?'):,} tris  raw {row['rawBytes']:,} B")
        print(f"         TSPS packet {row['packetBytes']:,} B{'' if row['packetExact'] else ' (Python estimate +1%; install Node for the exact figure)'}"
              f" = {row['packetOfCap'] * 100:.1f}% of the {HARD_PACKET:,} cap (safe line {SAFE_PACKET:,})")
        for s in row.get("sampled", []):
            tag = s.get("file", f"{s['frames']} frames")
            print(f"         sampled {tag}: raw {s['rawBytes']:,} B, deflated {'' if s['exact'] else '~'}{s['deflatedBytes']:,} B, "
                  f"{s['rows']}/{MAX_ROWS} rows  {s['verdict']}")
        if "sampledTotals" in row:
            t = row["sampledTotals"]
            print(f"         sampled total: {t['rows']} rows, {t['deflatedBytes']:,} B sent at every login "
                  f"= {t['deflatedBytes'] * 4 / 3 / LOGIN_BURST_DEFAULT * 100:.0f}% of the default 4 MiB login burst; "
                  f"longest sequence at this vertex count is about {t['maxFramesAtThisVertexCount']} frames")
        for problem in row["problems"]:
            print(f"         ! {problem}")
    if a.room:
        total = sum(r["packetBytes"] for r in report)
        tris = sum(r.get("triangles", 0) for r in report)
        print(f"ROOM     {len(report)} models (= {len(report)} login packets and {len(report)} loc ids), {tris:,} tris, {total:,} packet bytes at every login "
              f"= {total / LOGIN_BURST_DEFAULT * 100:.0f}% of the default 4 MiB login burst")
    return worst


if __name__ == "__main__":
    sys.exit(main())
