from osrskit.mass import Mass
from osrskit.colour import hsl as h
p = Mass(1); p.part('hat'); p.body((0, 1, 0), [(0, 23), (3, 24), (4, 13), (13, 11), (17, 5)], 10, [h(7, 4, 40), h(7, 4, 40), h(8, 4, 52), h(8, 4, 52)], .6); m = p.finish(); m.save('model.bin'); print(len(m.F))
