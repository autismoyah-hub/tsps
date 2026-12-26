"""Run after build.py: the same piece in other colours. recolour.json: {"(hue, saturation, lightness)": [hue, saturation, lightness]}, old to new. See-through faces are left alone. Shape untouched."""
import json, sys
from ast import literal_eval
from osrskit.colour import hsl
from osrskit.model import Model
T = {hsl(*literal_eval(a)): hsl(*b) for a, b in json.load(open('recolour.json')).items()}
for f in ['head-m.bin', 'head-f.bin', 'head-i.bin', 'body-m.bin', 'body-f.bin', 'body-i.bin', 'legs-m.bin', 'legs-f.bin', 'legs-i.bin']:
    m = Model.load(f); al = m.d['alpha'] or [0] * len(m.F); m.d['colors'] = [int(c) if 60 <= a < 250 else T.get(int(c), int(c)) for c, a in zip(m.d['colors'], al)]; m.save(f)
