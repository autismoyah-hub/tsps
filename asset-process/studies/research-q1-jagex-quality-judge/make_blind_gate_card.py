"""Build unlabelled blind-gate comparison cards for a fresh zero-context visual judge.

Takes one or more candidate render folders (each containing native rev-239 Fortis renders:
front34.png, helm600.png or head600.png, rear34.png, gameplay1x.png), shuffles them into
unlabelled cards (`cand-01.png`, ...), places a configurable Real Jagex + Owner-Calibrated
anchor strip along the bottom, and writes `SEALED_KEY.json` for post-scoring unsealing.

Usage:
    python -I make_blind_gate_card.py --out DIR --anchors ANCHORS.json \
        --candidate NAME=TILE_DIR [--candidate NAME2=TILE_DIR2 ...] [--seed 20261130]

ANCHORS.json format:
    [
      {"label": "Real: Vorkath", "path": "/path/to/vorkath-hero550.png"},
      {"label": "Owner Strong: ...", "path": "/path/to/strong-hero550.png"},
      {"label": "Owner Usable: ...", "path": "/path/to/usable-hero550.png"}
    ]
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from PIL import Image, ImageDraw


def _fit(im: Image.Image, w: int, h: int) -> Image.Image:
    if im.width <= w and im.height <= h:
        return im
    ratio = min(w / im.width, h / im.height)
    return im.resize((int(im.width * ratio), int(im.height * ratio)), Image.Resampling.LANCZOS)


def _load_views(tile_dir: Path) -> list[Image.Image]:
    front = tile_dir / "front34.png"
    close = tile_dir / "helm600.png"
    if not close.is_file():
        close = tile_dir / "head600.png"
    rear = tile_dir / "rear34.png"
    g1x = tile_dir / "gameplay1x.png"
    views = []
    for p in (front, close, rear, g1x):
        if not p.is_file():
            raise FileNotFoundError(f"Missing required native render tile: {p}")
        views.append(Image.open(p).convert("RGB"))
    return views


def build_cards(
    candidates: list[tuple[str, Path]],
    anchors: list[tuple[str, Path]],
    out_dir: Path,
    *,
    prefix: str = "cand",
    seed: int = 20261130,
) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    order = list(candidates)
    random.Random(seed).shuffle(order)
    sealed_key: dict[str, str] = {}

    pad = 16
    anch_sz = 260
    anch_h = anch_sz + 36

    for idx, (name, tile_dir) in enumerate(order, 1):
        cid = f"{prefix}-{idx:02d}"
        sealed_key[cid] = name
        views = _load_views(tile_dir)
        top_h = max(im.height for im in views)
        top_w = sum(im.width for im in views) + pad * (len(views) + 1)
        W = max(top_w, len(anchors) * (anch_sz + 10) + pad * 2)
        H = 44 + top_h + 44 + anch_h + pad * 2

        canvas = Image.new("RGB", (W, H), (24, 24, 26))
        draw = ImageDraw.Draw(canvas)
        draw.text(
            (pad, 12),
            f"CANDIDATE {cid.upper()}  —  Native classic-client Fortis: Front 550px | Close-up 600px | Rear 550px | Gameplay 1x (no upscaling)",
            fill=(235, 235, 235),
        )
        x = pad
        for im in views:
            canvas.paste(im, (x, 44))
            x += im.width + pad

        y_anc = 44 + top_h + 14
        draw.text((pad, y_anc), "CALIBRATION ANCHORS (Real Jagex + Owner-Graded Reference Tiers):", fill=(210, 195, 145))
        y_anc += 26
        x = pad
        for label, apath in anchors:
            if not apath.is_file():
                raise FileNotFoundError(f"Missing anchor image: {apath}")
            im = _fit(Image.open(apath).convert("RGB"), anch_sz, anch_sz)
            canvas.paste(im, (x, y_anc))
            draw.text((x, y_anc + anch_sz + 4), label, fill=(220, 220, 220))
            x += anch_sz + 10

        canvas.save(out_dir / f"{cid}.png")

    key_path = out_dir / "SEALED_KEY.json"
    key_path.write_text(json.dumps(sealed_key, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(order)} unlabelled blind cards and {key_path}")
    return key_path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build unlabelled blind-gate comparison cards with calibration anchors.")
    ap.add_argument("--out", required=True, help="Output directory for cards and SEALED_KEY.json")
    ap.add_argument("--anchors", required=True, help="JSON list of {label, path} anchor images")
    ap.add_argument("--candidate", action="append", required=True, help="NAME=TILE_DIR (repeat per candidate)")
    ap.add_argument("--prefix", default="cand", help="Card filename prefix (default: cand)")
    ap.add_argument("--seed", type=int, default=20261130)
    args = ap.parse_args(argv)

    raw_anchors = json.loads(Path(args.anchors).read_text(encoding="utf-8"))
    anchors = [(a["label"], Path(a["path"])) for a in raw_anchors]
    candidates = []
    for spec in args.candidate:
        if "=" not in spec:
            raise SystemExit(f"Invalid --candidate {spec!r}; expected NAME=TILE_DIR")
        name, tdir = spec.split("=", 1)
        candidates.append((name, Path(tdir)))

    build_cards(candidates, anchors, Path(args.out), prefix=args.prefix, seed=args.seed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
