"""Convert one or more zero-fusion 2D concept images to 3D .glb masters via TRELLIS.2-4B.

Calls the public Hugging Face ZeroGPU Space `JeffreyXiang/TRELLIS.2` through `gradio_client`.
Only upload original 2D concept art (flat neutral studio grey backdrop, zero cast shadows,
rigging-ready A-pose / separate weapons / open dragon jaw / clear inner limbs).
NEVER upload game-cache renders, game meshes, or cache-derived images.

Usage:
    python run_trellis2.py --image concept.png --out master.glb [--seed 1] [--decimation 100000]
    python run_trellis2.py --image concept.png --out master.glb --token-file /path/to/hf_token

Auth: reads HF_TOKEN from environment (or --token-file). A Hugging Face PRO account
gives ZeroGPU quota; set HF_TOKEN="" only for unauthenticated free-tier attempts.
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
import time
from pathlib import Path


def resolve_token(token_file: str | None) -> str | None:
    if token_file:
        return Path(token_file).read_text(encoding="utf-8").strip() or None
    return os.environ.get("HF_TOKEN", "").strip() or None


def run_one(
    image_path: Path,
    out_glb: Path,
    *,
    space: str = "JeffreyXiang/TRELLIS.2",
    token: str | None = None,
    seed: int = 1,
    resolution: str = "1024",
    decimation_target: int = 100000,
    texture_size: int = 1024,
) -> Path:
    try:
        from gradio_client import Client, handle_file
    except ImportError as exc:
        raise SystemExit(
            "Missing gradio_client. Install with: pip install gradio_client huggingface_hub"
        ) from exc

    if not image_path.is_file():
        raise FileNotFoundError(f"Concept image not found: {image_path}")

    out_glb.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    client = Client(space, token=token)

    # Start session -> preprocess -> image_to_3d -> extract_glb (TRELLIS.2 Space API)
    client.predict(api_name="/start_session")
    preprocessed = client.predict(
        input=handle_file(str(image_path)),
        api_name="/preprocess_image",
    )
    client.predict(
        image=handle_file(preprocessed),
        seed=seed,
        resolution=resolution,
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
        api_name="/image_to_3d",
    )
    glb_res = client.predict(
        decimation_target=decimation_target,
        texture_size=texture_size,
        api_name="/extract_glb",
    )
    glb_path = glb_res[0] if isinstance(glb_res, (list, tuple)) else glb_res
    if isinstance(glb_path, dict):
        glb_path = glb_path.get("path") or glb_path.get("value")
    if not glb_path or not Path(glb_path).is_file():
        raise RuntimeError(f"TRELLIS.2 did not return a valid GLB file: {glb_res!r}")

    shutil.copy2(glb_path, out_glb)
    dt = time.time() - t0
    print(f"Saved {out_glb} ({out_glb.stat().st_size:,} bytes) in {dt:.1f}s")
    return out_glb


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Convert a 2D concept image to a TRELLIS.2-4B .glb master.")
    ap.add_argument("--image", required=True, help="Path to zero-fusion 2D concept image (.png/.jpg)")
    ap.add_argument("--out", required=True, help="Output .glb path")
    ap.add_argument("--space", default="JeffreyXiang/TRELLIS.2", help="Hugging Face Space id")
    ap.add_argument("--token-file", default=None, help="Optional file containing HF token (else HF_TOKEN env)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--resolution", default="1024", choices=["512", "1024", "1536"])
    ap.add_argument("--decimation", type=int, default=100000, help="Raw GLB face target (~95k recommended)")
    ap.add_argument("--texture-size", type=int, default=1024, choices=[512, 1024, 2048])
    args = ap.parse_args(argv)

    run_one(
        Path(args.image),
        Path(args.out),
        space=args.space,
        token=resolve_token(args.token_file),
        seed=args.seed,
        resolution=args.resolution,
        decimation_target=args.decimation,
        texture_size=args.texture_size,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
