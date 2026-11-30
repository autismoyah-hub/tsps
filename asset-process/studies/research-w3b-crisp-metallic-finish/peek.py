"""peek.py: quick contact sheet of the variants beside Torva (work/peek-*.png), for inspection only."""
import sys; sys.path.insert(0, '.')
from w3blib import *
V = WORK / 'variants'
vs = sys.argv[1:] or ['A', 'B2', 'C', 'D']
ents = ['+'.join(bin_entry(V / v / f'male-{k}.bin', s) for k, s in OBS_SPEC.items()) for v in vs]
ents.append('item:26382+item:26384+item:26386+item:22981+item:13239')
pims = lab(ents, focal=4800, aim=182, size=(650, 820))
W = Image.new('RGB', (len(pims) * 520, 560))
for i, im in enumerate(pims): W.paste(im.crop((65, 260, 585, 820)), (i * 520, 0))
W.save(WORK / 'peek-portrait.png')
ims = lab(ents)
W = Image.new('RGB', (len(ims) * 300, 440))
for i, im in enumerate(ims): W.paste(im.crop((175, 20, 475, 460)), (i * 300, 0))
W.save(WORK / 'peek-full.png')
