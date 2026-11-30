"""grey_gate.py: the Stage 2 sheet of STAGED-WORKFLOW.md (unpainted grey-mesh gate) for a creature or boss.

  grey_gate.py OUT.png OURS.json REAL_NPC [REAL_NPC ..] [--label TEXT]

OURS.json is an NPC definition JSON (as quality.py / inscene_boss.py take it) whose model is the author's GREY export
(every face one mid-grey HSL, no texture), so the form is judged by light alone. Rows: ours, then each real reference.
Columns: HIGH-RES 3x at front three-quarter (yaw 192), side (512) and rear three-quarter (1216), stand frame 0 where
the cache has the sequence; then the BLACK SILHOUETTE of each view at FAITHFUL 1x, magnified 2x (nearest). Each subject
is framed by its own height (one camera rule for all: the creature fills about 75% of the cell), so SHAPE compares, not
size: size is Stage 2's in-scene check (inscene_boss.py). The real references are drawn in their own colours (the
client paints them; a grey copy of a real model is not made here): compare their form by the silhouettes and the
light on ours. Run with -I.
"""
import argparse, json, sys
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0] / "tools-render-quality"))
import quality as Q
L = Q.L
YAWS = [("front 3/4", 192), ("side", 512), ("rear 3/4", 1216)]


def font(n, bold=False):
    return ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", n)


def subject(spec, scratch):
    if isinstance(spec, int):
        seqs = {k: v for k, v in L.sequences(spec).items() if k == "stand"}
        lo, hi, _, _ = L.size_after_scale(spec)
        entry = L.entry_real(spec, seqs); name = f"REAL {L.npc_def(spec)['name']} ({spec})"
    else:
        j = json.loads(Path(spec).read_text())
        seqs = {"stand": j["stand"]} if j.get("stand") and L.seq_frames(j["stand"])[0] > 0 else {}
        lo, hi, _, _ = L.size_after_scale(spec)
        entry = L.entry_ours(spec, seqs, scratch); name = None
    H = float(hi[1] - lo[1]); W = float(max(hi[0] - lo[0], hi[2] - lo[2]))
    return entry, ("stand:0" if seqs else "bind"), max(H, 0.8 * W), int(-lo[1] / 2), name


def views(entry, row, extent, aim, scratch):
    hi_res, sil = [], []
    for _, yaw in YAWS:
        Q.YAW = yaw
        dist = int(Q.FOCAL * 3 * extent / 540)
        a = Q.draw([entry], [row], scratch, focal=Q.FOCAL * 3, distance=dist, aim=aim, size=(720, 720))
        b = Q.draw([entry], [row], scratch, focal=Q.FOCAL, distance=dist, aim=aim, size=(240, 240))
        m = ~(np.asarray(b) == np.array(Q.BG, np.uint8)).all(2)
        s = Image.fromarray(np.where(m, 0, 235).astype(np.uint8)).convert("RGB")
        hi_res.append(a); sil.append(s.resize((480, 480), Image.Resampling.NEAREST))
    Q.YAW = 192
    return hi_res, sil


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path); ap.add_argument("ours", type=Path); ap.add_argument("reals", type=int, nargs="+")
    ap.add_argument("--label", default="OURS grey mesh")
    a = ap.parse_args()
    rows = []
    with TemporaryDirectory(dir=HERE) as tmp:
        for spec in [a.ours.resolve(), *a.reals]:
            entry, row, ext, aim, name = subject(spec, Path(tmp))
            rows.append((name or a.label, *views(entry, row, ext, aim, Path(tmp))))
    cw, sw = 720, 480
    W = 20 + 3 * (cw + 10) + 3 * (sw + 10) + 10
    page = Image.new("RGB", (W, 120 + len(rows) * (cw + 40)), (24, 25, 28)); d = ImageDraw.Draw(page)
    d.text((20, 12), "Stage 2 grey-mesh gate: form by light alone, and the black shape at game size", font=font(28, True), fill="white")
    d.text((20, 52), "Left: HIGH-RES 3× (focal 768), front 3/4 · side · rear 3/4. Right: black silhouette at FAITHFUL 1× (focal 256, same "
                     "camera), magnified 2× nearest. Each subject framed by its own height: compare SHAPE here, SIZE in inscene_boss.py.",
           font=font(15), fill=(200, 205, 210))
    y = 90
    for name, hs, ss in rows:
        d.text((20, y), name, font=font(18, True), fill=(255, 214, 120) if not name.startswith("REAL") else (235, 235, 235))
        x = 20
        for im in hs:
            page.paste(im, (x, y + 28)); x += cw + 10
        for im in ss:
            page.paste(im, (x, y + 28 + (cw - sw) // 2)); x += sw + 10
        y += cw + 40
    page.save(a.out)
    print(a.out, page.size)


if __name__ == "__main__":
    main()
