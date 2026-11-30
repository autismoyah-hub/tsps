"""proof_board.py (venv half): render the two proof pieces in the client beside real cache counterparts.

    P proof_board.py      -> render/research-environments-craft-proof/env-primitives-proof.png (+ data/proof-board.json)

Every cell is research-effects2's loc harness (asset_arena.exe: the client's map loader, loc light and rasteriser) on the
Fortis Colosseum floor, our pieces as loose files (locf: out/monolith.loc, out/tree.loc: shape 10, size 2x2, the
definition's ambient/contrast), real ones by id. One LENS PER ROW (sized to the tallest model of the row), so the
sizes in a row compare directly; a player stands beside each for scale. Bottom: one in-game strip at the harness's
game focal (450: a player ~62 px tall) with all pieces side by side, native and magnified 2x nearest.
"""
import json, math, pathlib, sys, tempfile

from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
TF = HERE.parents[1]
sys.path[:0] = [str(HERE), str(TF / 'studies/research-effects2')]
import fx
import board_study as B

OUT = TF / 'render/research-environments-craft-proof'
STUDY = {r['id']: r for r in json.loads((HERE / 'data/study.json').read_text())}


def ours(name):
    g = (HERE / f'out/gate-{name}.txt').read_text()
    ext = [float(l.split('|')[1]) for l in g.splitlines() if l.startswith('size ')]
    return dict(effect='locf:' + (HERE / f'out/{name}.loc').as_posix(), size=[2, 2], ext=ext,
                label=f'OURS · {name}', sub='osrs_arch / osrs_organic + osrs_paint (UNTESTED)')


def real(i):
    r = STUDY[i]
    return dict(effect=f'loc:{i}', size=r['size'], ext=r['extent'], label=f"{i} {r['symbol'][:30]}", sub=r['why'][:48])


ROWS = [
    ('Obsidian Crystal Monolith (2x2) beside real architecture and crystal pieces',
     [ours('monolith'), real(45582), real(51404), real(36370)]),
    ('Varlamore Gnarled Basalt Tree (2x2) beside real trees and rock',
     [ours('tree'), real(36672), real(52449), real(48569)]),
]


def lineup(items, focal=450, size=(960, 300), yaw_deg=22):
    """All items in one scene, two tiles apart along x, the game's camera, a player at the end."""
    x0, y0 = fx.PLACE
    lines = [f'size {size[0]} {size[1]}', f'focal {focal}']
    n = len(items)
    cx = x0 + (n - 1) * 3 / 2 + 1
    lines.append(f'camera {cx} {y0 + 1} {round(yaw_deg / 360 * 16384)} 1450 870 150')
    lines.append('pin')
    for k, it in enumerate(items):
        lines += fx.effect_lines(it['effect'], 'loc', tile=(x0 + 3 * k, y0))
    lines.append(f'player {x0 + 3 * n - 1} {y0 + 1} 0 512 {fx.PLAYER_ITEMS}')
    with tempfile.TemporaryDirectory() as tmp:
        prefix = pathlib.Path(tmp).as_posix() + '/strip'
        fx.run(lines + [f'render 4 {prefix}'])
        return fx.frames(prefix, [4])[0]


def main():
    cell = B.CELL
    gap = 12
    W = 4 * (cell[0] + gap) + gap
    rows_img = []
    meta = dict(rows=[])
    for title, items in ROWS:
        ext = [max(it['ext'][0] for it in items), max(it['ext'][1] for it in items), max(it['ext'][2] for it in items)]
        views = []
        for yaw in (22, 202):
            cells = []
            for it in items:
                im, focal = B.capture(it['effect'], it['size'], ext, yaw_deg=yaw)
                cells.append(im)
            views.append((yaw, cells, focal))
        rows_img.append((title, items, views))
        meta['rows'].append(dict(title=title, focal=views[0][2], items=[it['effect'] for it in items]))
    # the strip stands on clear Colosseum floor at (1812, 3110) (the board cells' tile has an arena column and the east
    # wall in the way of a five-piece row); the crystal support 36370 is left out: it is a wall-attached piece
    strip_items = [ROWS[0][1][1], ROWS[0][1][0], ROWS[1][1][1], ROWS[1][1][0], ROWS[1][1][3]]
    keep = fx.PLACE
    fx.PLACE = (1812, 3110)
    strip = lineup(strip_items)
    fx.PLACE = keep
    H = 100 + sum(34 + 2 * (cell[1] + 26) + 40 for _ in ROWS) + 60 + strip.height * 3 + 80
    page = Image.new('RGB', (max(W, strip.width * 2 + 40), H), (24, 25, 28))
    d = ImageDraw.Draw(page)
    d.text((14, 10), 'Research track #3 · env-primitives-proof · two 2x2 proof pieces built only from osrs_arch / osrs_organic + osrs_paint',
           font=B.font(24, True), fill='white')
    d.text((14, 44), 'UNTESTED: for the owner to judge. Client loc path (asset_arena) on the Fortis Colosseum floor; one lens per row '
           '(sizes compare across a row); player beside each for scale; front 3/4 (yaw 22°) and rear 3/4 (yaw 202°).',
           font=B.font(15), fill=(200, 205, 210))
    d.text((14, 64), 'Checks on the exported bytes: gate.py original-object PASS (bands from the real 2x2 models), blender_preflight 0 FAIL, '
           'envcheck 0 FAIL (monolith 3 LOOK, tree 0 LOOK), fresh-process .blend reopen re-export byte-identical.',
           font=B.font(15), fill=(200, 205, 210))
    y = 96
    for title, items, views in rows_img:
        d.text((14, y), title + f'   ·   focal {views[0][2]}', font=B.font(20, True), fill=(255, 214, 120)); y += 32
        for k, it in enumerate(items):
            x = gap + k * (cell[0] + gap)
            d.text((x, y), it['label'], font=B.font(14, True), fill='white' if k else (140, 230, 160))
        y += 22
        for yaw, cells, _ in views:
            for k, im in enumerate(cells):
                x = gap + k * (cell[0] + gap)
                page.paste(im, (x, y))
                d.rectangle([x, y, x + cell[0] - 1, y + cell[1] - 1], outline=(140, 230, 160) if k == 0 else (70, 72, 78))
                d.text((x + 6, y + cell[1] - 20), f'yaw {yaw}°', font=B.font(12), fill=(190, 190, 190))
            y += cell[1] + 6
        for k, it in enumerate(items):
            x = gap + k * (cell[0] + gap)
            d.text((x, y), it['sub'], font=B.font(12), fill=(205, 210, 215))
        y += 34
    d.text((14, y), 'In-game size (focal 450, the harness game lens): 45582 Wardens pillar · OURS monolith · 36672 Prifddinas tree · '
           'OURS tree · 48569 Stranglewood rock · player (clear floor at tile 1812,3110)', font=B.font(16, True), fill=(255, 214, 120))
    y += 26
    page.paste(strip, (14, y)); y += strip.height + 8
    d.text((14, y), 'the same strip magnified 2x nearest (the pixels the game makes)', font=B.font(14), fill=(200, 205, 210)); y += 20
    big = strip.resize((strip.width * 2, strip.height * 2), Image.Resampling.NEAREST)
    page.paste(big, (14, y)); y += big.height + 10
    page = page.crop((0, 0, page.width, y))
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / 'env-primitives-proof.png'
    page.save(out)
    meta.update(file=str(out), size=page.size)
    (HERE / 'data/proof-board.json').write_text(json.dumps(meta, indent=1))
    print('BOARD', out, page.size)


if __name__ == '__main__':
    main()
