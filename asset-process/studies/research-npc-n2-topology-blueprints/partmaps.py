"""partmaps.py KEY..: orthographic part maps (every part its own colour + its id) in 4 views, plus the client's own lit
3/4 stand render, and the part table -> work/partmaps/KEY.png, KEY.txt.  Used to write regions_n2.json by looking."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
from PIL import Image, ImageDraw
import n2lib as N
from boardkit import font
OUT = N.WORK / 'partmaps'; OUT.mkdir(exist_ok=True)
for key in sys.argv[1:] or list(N.SUBJECTS):
    p = N.posed(key); pid = N.parts(key); ff = N.form_faces(key)
    F = p['F'][ff]; V = p['V']
    fp = pid[F[:, 0]]
    col = N.part_colours(pid)
    rgb = np.array([col[int(q)] for q in fp])
    labs = {int(q): (fp == q) for q in sorted(set(fp.tolist()))}
    cell = 760 if len(labs) > 120 else 620
    tiles = []
    for v in ('side', 'front', 'top', 'q34'):
        im, _ = N.ortho_map(V, F, rgb, v, cell, labels=labs)
        ImageDraw.Draw(im).text((8, 6), f'{key} {v}', fill=(255, 255, 255), font=font(16, True))
        tiles.append(im)
    lit, _ = N.W.draw_fit(None, 1700, 128, target=cell - 80, out=cell,
                          entry_override=N.entry(key)[:2], cache=N.entry(key)[2]) if True else None
    can = Image.new('RGB', (cell * 3, cell * 2), (20, 20, 24))
    for i, t in enumerate(tiles): can.paste(t, ((i % 2) * cell, (i // 2) * cell))
    can.paste(lit, (cell * 2, 0))
    can.save(OUT / f'{key}.png')
    rows = N.part_table(key)
    with open(OUT / f'{key}.txt', 'w') as fh:
        fh.write('part nv nf f hn xn axn f_lo f_hi h_lo h_hi\n')
        for r in rows:
            fh.write(f"{r['part']:4d} {r['nv']:4d} {r['nf']:4d} {r['f']:.2f} {r['hn']:.2f} {r['xn']:+.2f} {r['axn']:.2f} {r['f_lo']:.2f} {r['f_hi']:.2f} {r['h_lo']:.2f} {r['h_hi']:.2f}\n")
    print(key, len(labs), 'parts', flush=True)
