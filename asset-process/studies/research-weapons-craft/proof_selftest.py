"""proof_selftest.py: the self-test weapon (weapon_recipes.py selftest) held through stand 809, slash 390 and walk 819
beside the real Osmumten's fang 26219, drawn by craft_pose (close zoom, high-res 3x, front 3/4).
  P proof_selftest.py  -> render/research-weapons-craft-proof/selftest-1h-held.png
It proves the bind-pose rule and labels make an exported .bin follow the hand; it is NOT a design to judge."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import wlib as W  # noqa: E402
from boards import render, row_crop, font  # noqa: E402


def main():
    sc = HERE / 'scratch'; sc.mkdir(exist_ok=True)
    b = (W.DATA / 'bins' / 'selftest-1h.bin').resolve()
    items = []
    for seq, frames in ((809, [0]), (390, [2, 4, 6]), (819, [2])):
        for e in (f'model:{b}@weapon', 'item:26219'):
            for f, im in zip(frames, render(e, seq, frames, 192, 448 * 3, (900, 900), 130, sc)):
                items.append((seq, f, e, im))
    crops = row_crop([x[3] for x in items], 6)
    H = max(c.height for c in crops); Wd = sum(c.width + 10 for c in crops)
    page = Image.new('RGB', (Wd + 20, H + 60), (24, 25, 28)); d = ImageDraw.Draw(page); x = 10
    for (seq, f, e, _), c in zip(items, crops):
        page.paste(c, (x, 50))
        d.text((x, 8), f"{'SELF-TEST .bin' if 'model' in e else 'Fang 26219'}\nseq {seq} f{f}", font=font(13), fill=(230, 230, 230))
        x += c.width + 10
    out = W.PROOF / 'selftest-1h-held.png'
    page.save(out)
    print(out, page.size)


if __name__ == '__main__':
    main()
