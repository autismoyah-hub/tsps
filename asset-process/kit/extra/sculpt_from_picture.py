"""One concept picture to one raw sculpt (.glb), by the public TRELLIS.2 space on Hugging Face.

    python kit/extra/sculpt_from_picture.py concept.jpg raw.glb --send [--seed 42]

THE PICTURE LEAVES THIS MACHINE. Run it only when the owner has agreed to that and to the quota it uses. It has cost nothing so far: it runs on
the free daily GPU minutes of the account that is logged in (about 1 minute a sculpt). When they are used up it fails; it never buys more.
Needs `gradio_client` and a login (`hf auth login`); it reads the stored token and prints nothing of it."""
import argparse, shutil, time
from pathlib import Path

SETTINGS = dict(resolution='1024', ss_guidance_strength=7.5, ss_guidance_rescale=.7, ss_sampling_steps=12, ss_rescale_t=5., shape_slat_guidance_strength=7.5, shape_slat_guidance_rescale=.5, shape_slat_sampling_steps=12,
                shape_slat_rescale_t=3., tex_slat_guidance_strength=1., tex_slat_guidance_rescale=0., tex_slat_sampling_steps=12, tex_slat_rescale_t=3., decimation_target=100000, texture_size=1024)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('picture', type=Path); p.add_argument('out', type=Path); p.add_argument('--seed', type=int, default=42)
    p.add_argument('--send', action='store_true', help='yes, send the picture out'); a = p.parse_args()
    if not a.send: raise SystemExit('nothing sent. The picture would go to huggingface.co (space microsoft/TRELLIS.2). Ask the owner, then add --send.')
    from gradio_client import Client, handle_file
    f = Path.home() / '.cache' / 'huggingface' / 'token'; token = f.read_text(encoding='utf8').strip() if f.exists() else None; t = time.time()
    c = Client('microsoft/TRELLIS.2', token=token) if token else Client('microsoft/TRELLIS.2'); c.predict(api_name='/start_session')
    path = lambda x: (x.get('path') or x.get('value')) if isinstance(x, dict) else x
    pre = path(c.predict(input=handle_file(str(a.picture)), api_name='/preprocess_image')); r = c.predict(image=handle_file(pre), seed=a.seed, api_name='/generate_glb', **SETTINGS)
    a.out.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(path(r[0] if isinstance(r, (list, tuple)) else r), a.out); print(f'{a.out}: {a.out.stat().st_size / 1e6:.1f} MB in {time.time() - t:.0f} s')


if __name__ == '__main__': main()
