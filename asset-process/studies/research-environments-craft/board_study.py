"""board_study.py: board-01 — the 20 real study models drawn by the client's own loc path, with their measures.

    P board_study.py            -> render/research-environments-craft-proof/board-01-arch-and-organic-study.png

Every cell is research-effects2's harness (asset_arena.exe: Scene::replace_location + WorldMesh, the client's own map
loader, light and rasteriser) at the Fortis Colosseum floor (1824, 3106), front three-quarter (yaw 22 deg), the game's
ordinary downward look (1250 back, 750 up), a player one tile and a half to the side for scale. Animated objects are
drawn mid-loop (cycle 4 + half the sequence) after the stage is pinned (frame 0). The lens is sized per model so the whole model fits; the player
is drawn by the same lens, so it stays the yardstick. Cache-derived: stays on this machine.
"""
import json, math, pathlib, sys, tempfile

from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
TF = HERE.parents[1]
sys.path.insert(0, str(TF / 'studies/research-effects2'))
import fx, objlib

fx.PLACE = (1824, 3106)
OUT = TF / 'render/research-environments-craft-proof'
CELL = (330, 360)


def font(n, bold=False):
    try:
        return ImageFont.truetype('segoeuib.ttf' if bold else 'segoeui.ttf', n)
    except OSError:
        return ImageFont.load_default()


def capture(effect, size, ext, yaw_deg=22, cell=CELL, cycle=4, player=True, tile=None):
    """effect: loc:ID or locf:PATH. size: footprint tiles. ext: model extent (x, y, z) game units."""
    x, y = tile or fx.PLACE
    lx, ly = x - (size[0] - 1) // 2, y - (size[1] - 1) // 2
    cx, cy = lx + size[0] / 2, ly + size[1] / 2
    big = max(ext[1] * 1.05, max(ext[0], ext[2]) * 0.95, 200)
    focal = int(max(380, min(1150, 0.78 * cell[1] * 1458 / (big + 60))))
    th = math.radians(yaw_deg)
    off = max(size) / 2 + 1.0
    px, py = math.floor(cx + off * math.cos(th)), math.floor(cy + off * math.sin(th))
    up = int(min(ext[1] * 0.45, 260))
    lines = [f'size {cell[0]} {cell[1]}', f'focal {focal}',
             f'camera {cx + 0.35 * math.cos(th)} {cy + 0.35 * math.sin(th)} {round(yaw_deg / 360 * 16384)} 1250 750 {up}', 'pin']
    if player:
        lines.append(f'player {px} {py} 0 512 {fx.PLAYER_ITEMS}')
    lines += fx.effect_lines(effect, 'loc', tile=tile)
    with tempfile.TemporaryDirectory() as tmp:
        prefix = pathlib.Path(tmp).as_posix() + '/cell'
        fx.run(lines + [f'render {cycle} {prefix}'])
        return fx.frames(prefix, [cycle])[0], focal


def annotate(r):
    p, li, f = r['paint'], r['light'], r['folds_all']
    mo = r.get('motion') or {}
    a = [f"{r['size'][0]}x{r['size'][1]}  {r['faces']} tris ({r['tris_per_tile']:.0f}/tile)  h/tile {r['height_ratio']:.2f}",
         f"fill {r['footprint_fill']:.2f}  flat {r['flat_share']:.2f}  planar {f['planar']:.2f}  concave {f['concave']:.2f}",
         f"broad planes {r['broad_plane_share']:.2f}  amb {r['ambient']} con {r['contrast']}  tex {p['textured_share']:.0%}",
         f"painted L {p.get('L_p10'):.0f}/{p.get('L_p50'):.0f}/{p.get('L_p90'):.0f}  lit {li['lit_L_p10']:.0f}/{li['lit_L_p50']:.0f}/{li['lit_L_p90']:.0f}  light r2 {li['r2_light']:.2f}"]
    if mo.get('kind') == 'classic':
        a.append(f"anim {r['anim']}: {mo['frames']}f/{mo['cycles']}c  moving faces {mo['moving_face_share']:.2f}  "
                 f"alpha {r['translucent_area_share']:.2f}  rs {int(bool(r['randomstart']))}")
    elif r['translucent_area_share'] > 0.02:
        a.append(f"translucent area {r['translucent_area_share']:.2f}  alpha {r['alpha_values'][:4]}")
    return a


def main():
    rows = json.loads((HERE / 'data/study.json').read_text())
    cols = 5
    head = 92
    capt = 112
    W = cols * (CELL[0] + 12) + 12
    cats = [('arch', 'A · Monumental architecture'), ('animated', 'B · Animated set-pieces & translucent hazards'),
            ('organic', 'C · Organic scenery (trees, roots, rocks, crystals)')]
    layout = []
    y = head
    for cat, title in cats:
        rs = [r for r in rows if r['category'] == cat]
        nrow = (len(rs) + cols - 1) // cols
        layout.append((title, rs, y))
        y += 34 + nrow * (CELL[1] + capt + 10)
    page = Image.new('RGB', (W, y + 10), (24, 25, 28))
    d = ImageDraw.Draw(page)
    d.text((14, 10), 'Research track #3 · board 01 · 20 real revision-239 scenery models (2019-2025) drawn by the client, measured',
           font=font(26, True), fill='white')
    d.text((14, 46), 'asset_arena loc path on the Fortis Colosseum floor (1824,3106) · front 3/4 yaw 22° · 1250 back / 750 up · lens '
           'sized per model (focal printed), player at the same lens for scale · numbers from env_study.py (data/study.json)',
           font=font(15), fill=(200, 205, 210))
    d.text((14, 66), 'lit L = painted L x client brightness (64+ambient, 768+5·contrast, light -50,-10,-50); light r2 = share of lit-value '
           'variance explained by the engine light. No model here uses a texture.', font=font(15), fill=(200, 205, 210))
    meta = {}
    for title, rs, y0 in layout:
        d.text((14, y0), title, font=font(21, True), fill=(255, 214, 120))
        for k, r in enumerate(rs):
            cx = 12 + (k % cols) * (CELL[0] + 12)
            cy = y0 + 34 + (k // cols) * (CELL[1] + capt + 10)
            mo = r.get('motion') or {}
            # animated pieces mid-loop (at cycle 4 Yama's portal is still faded out: an empty cell)
            cyc = 4 + mo['cycles'] // 2 if mo.get('kind') == 'classic' else 4
            im, focal = capture(f"loc:{r['id']}", r['size'], r['extent'], cycle=cyc)
            page.paste(im, (cx, cy))
            meta[r['id']] = focal
            d.rectangle([cx, cy, cx + CELL[0] - 1, cy + CELL[1] - 1], outline=(70, 72, 78))
            d.text((cx + 6, cy + 4), f"{r['id']} {r['symbol'][:34]}", font=font(14, True), fill='white')
            d.text((cx + 6, cy + CELL[1] - 20), f"focal {focal}", font=font(12), fill=(180, 180, 180))
            ty = cy + CELL[1] + 4
            d.text((cx, ty), r['why'][:52], font=font(13), fill=(230, 220, 190))
            for i, line in enumerate(annotate(r)):
                d.text((cx, ty + 18 + i * 18), line, font=font(12), fill=(205, 210, 215))
            print(r['id'], 'focal', focal, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / 'board-01-arch-and-organic-study.png'
    page.save(out)
    (HERE / 'data/board-01.json').write_text(json.dumps(dict(file=str(out), size=page.size, focal=meta), indent=1))
    print('BOARD', out, page.size)


if __name__ == '__main__':
    main()
