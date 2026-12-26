"""Orm's stone, put down."""
import numpy as np
from osrskit.mass import Mass
from osrskit.colour import hsl as h
p = Mass(5); p.part('stone'); p.body((0, 0, 0), [(0, 44), (4, 49), (13, 48), (18, 43)], 12, h(4, 0, 40), .8); m = p.finish(); m.save('model.bin'); print(len(m.F))
