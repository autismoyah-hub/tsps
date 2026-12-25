import json, os, sys, math
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
from lib import *


def done(s, name, size=4, title='X'):
    m = s.finish(); os.makedirs(f'{here}/{name}', exist_ok=True); m.save(f'{here}/{name}/model.bin')
    json.dump({"name": title, "kind": "creature", "size": size, "ambient": 22, "contrast": 24, "models": ["model.bin"], "peers": [7416, 891, 2075], "clips": {}}, open(f'{here}/{name}/asset.json', 'w'))
    V = m.V; print(name, len(m.F), 'faces', 'height', V[:, 1].min(), V[:, 1].max(), 'wide', V[:, 0].min(), V[:, 0].max())


def eyes(s, y, b, x=15, w=9, col=TEAL):
    for q in (1, -1):
        s.fan(s.pts([(q*(x-w), y, b-1), (q*(x+w), y+5, b+3), (q*(x+w-3), y-6, b+2)][::q]), (q*x, y-1, b-4), col)


# ---- a: a plain giant of wet leaves
s = Skin(); s.part('body')
trunk(s, [(205, 8, 62, 44), (250, 6, 70, 50), (300, 0, 66, 48), (360, -10, 104, 64), (415, -10, 126, 70), (452, -4, 92, 56), (470, -16, 44, 40)], [BLACK, LEAF, LEAF, COPPER, LEAF, LEAFL])
s.part('head'); trunk(s, [(446, -40, 34, 32), (476, -56, 42, 42), (506, -58, 44, 44), (536, -50, 38, 38), (552, -44, 22, 24)], [LEAF, COPPER, COPPER, LEAF]); eyes(s, 508, -103)
crest(s, (0, 548, -44), 1.0)
for q in (1, -1):
    s.part('arm'); s.limb([((q*108, 428, -6), 38, 40), ((q*142, 370, 0), 36, 38, 8), ((q*150, 300, 6), 24, 25), ((q*156, 262, -6), 30, 32), ((q*152, 190, -30), 18, 20), ((q*150, 160, -40), 26, 24), ((q*146, 128, -46), 18, 20)], lambda i, k: (COPPER, LEAF, LEAF, COPPER, LEAF, BLACK)[min(i, 4)], ridge=(q, 0, 0), sides=6)
    s.part('leg'); s.limb([((q*42, 235, 4), 44, 46), ((q*58, 170, -4), 40, 42, 8), ((q*62, 118, -10), 26, 28), ((q*64, 80, 4), 30, 34), ((q*64, 26, 10), 20, 22), ((q*66, 0, 0), 30, 40)], lambda i, k: (LEAF, BLACK, LEAF, BLACK, BLACK)[min(i, 4)], sides=6)
    s.limb([((q*66, 16, 4), 26, 20), ((q*72, 10, -56), 24, 11)], BLACK, ridge=(0, 1, 0), sides=5)
for q in (1, -1):
    leaf(s, (q*30, 462, 10), (q*176, 350, 0), 74, (q*.6, 1, 0), LEAFL, COPL, bend=26)
    leaf(s, (q*20, 266, -44), (q*62, 128, -62), 58, (q*.3, 0, -1), COPPER, COPL, bend=10)
    leaf(s, (q*20, 266, 52), (q*66, 120, 64), 60, (q*.3, 0, 1), LEAFL, COPPER, bend=10)
leaf(s, (0, 440, 60), (0, 250, 92), 90, (0, 0, 1), LEAFL, COPL, bend=16)
mug(s, (-158, 92, -96), 40, 88, handle=(0, 0, 1)); done(s, 'a')

# ---- b: mostly the mug
s = Skin(); s.part('mug'); mug(s, (0, 70, 0), 128, 236, handle=(0, 0, 1), n=12)
s.part('body'); trunk(s, [(262, 0, 104, 98), (300, 0, 78, 70), (350, -6, 72, 56), (400, -10, 104, 62), (438, -6, 88, 54), (458, -14, 40, 38)], [TEA, TEA, TEAL, TEA, TEA])
s.part('head'); trunk(s, [(440, -36, 32, 30), (470, -50, 44, 42), (502, -50, 46, 44), (532, -42, 34, 34), (548, -36, 14, 16)], [TEA, TEAL, TEA, TEA]); eyes(s, 502, -97, col=WHITE)
for q in (1, -1):
    s.part('arm'); s.limb([((q*90, 414, -6), 34, 36), ((q*128, 366, -4), 30, 32), ((q*150, 310, -10), 22, 24), ((q*160, 270, -28), 28, 28), ((q*150, 214, -58), 20, 20), ((q*146, 184, -70), 30, 26), ((q*142, 150, -78), 18, 18)], lambda i, k: (TEA, TEA, TEAL, TEA, TEA, TEAL)[min(i, 4)], ridge=(q, 0, 0), sides=6)
    s.part('leg'); s.limb([((q*52, 84, 0), 34, 36), ((q*60, 40, 0), 24, 26), ((q*60, 0, 0), 32, 40)], REDD, sides=6); s.limb([((q*60, 16, -10), 28, 18), ((q*64, 8, -62), 24, 9)], REDD, ridge=(0, 1, 0), sides=5)
for a, r, u in ((.4, 100, 300), (2.2, 96, 300), (3.6, 104, 302), (5.2, 98, 300)): leaf(s, (r*math.cos(a)*.6, u, r*math.sin(a)*.6), (r*math.cos(a)*1.1, u+6, r*math.sin(a)*1.1), 30, (0, 1, 0), BLACK, LEAF, bend=6)
for q, y in ((1, 392), (-1, 350)): leaf(s, (q*20, y+20, -66), (q*70, y-20, -62), 26, (0, 0, -1), BLACK, LEAF, bend=4)
done(s, 'b')

# ---- c: the terraced hill
s = Skin(); s.part('body'); EARTH, EARTHL, GREEN, GREENL = h(5,3,22), h(5,3,30), h(17,5,24), h(17,5,34)
s_rows = [(110, 60, 120, 110), (170, 60, 150, 140), (240, 46, 160, 144), (310, 20, 158, 130), (370, -10, 136, 104), (410, -30, 90, 72)]
trunk(s, s_rows, [EARTH, EARTHL, EARTH, EARTHL, EARTH], n=14)
s.part('head'); trunk(s, [(270, -150, 40, 30), (300, -172, 52, 44), (340, -172, 56, 46), (376, -156, 44, 40), (392, -146, 22, 22)], [EARTH, EARTHL, EARTHL, EARTH]); eyes(s, 338, -219, x=20, w=11)
for q in (1, -1):
    s.part('arm'); s.limb([((q*130, 330, -60), 54, 56), ((q*180, 250, -90), 48, 50), ((q*192, 160, -110), 32, 34), ((q*190, 110, -130), 44, 42), ((q*182, 40, -150), 30, 32), ((q*180, 0, -160), 46, 50)], lambda i, k: (EARTHL, EARTH, EARTH, EARTHL, EARTH)[min(i, 4)], ridge=(q, 0, 0), sides=6)
    s.part('leg'); s.limb([((q*70, 150, 90), 54, 60), ((q*90, 70, 80), 38, 44), ((q*92, 0, 80), 48, 60)], EARTH, sides=6)
s.part('bush')
for u, b, half in ((420, 8, 60), (376, 62, 104), (318, 112, 128), (250, 152, 128), (186, 172, 104)):
    pts = [(-half, u-16, b-22), (-half*.5, u, b), (0, u+4, b+6), (half*.5, u, b), (half, u-16, b-22)]
    s.limb([(p, 30, 28) for p in pts], lambda i, k: GREENL if k == 0 else GREEN, ridge=(0, 1, 0), sides=6, stagger=False)
mug(s, (-196, 0, -230), 44, 96, handle=(-1, 0, 0)); done(s, 'c')

# ---- d: arms so long he must go round
def long(name, wound=False):
  s = Skin(); s.part('body')
  trunk(s, [(236, 26, 46, 38), (276, 24, 50, 40), (322, 14, 44, 36), (378, -6, 74, 48), (430, -18, 96, 56), (466, -20, 74, 48), (484, -34, 34, 32)], [BLACK, LEAF, COPPER, COPPER, LEAF, LEAFL])
  s.part('head'); s.limb([((0, 474, -40), 30, 30), ((0, 498, -72), 25, 26)], LEAF, sides=8); trunk(s, [(470, -98, 30, 24), (496, -104, 37, 38), (526, -102, 38, 40), (556, -90, 30, 32), (570, -82, 14, 16)], [COPPER, COPL, COPPER, LEAF]); eyes(s, 526, -143, x=14, w=8)
  crest(s, (0, 566, -82), .95)
  roll = lambda i, k: (COPPER, COPL, LEAF)[(k + i) % 3]
  for q in (1, -1):
      s.part('arm')
      if wound and q < 0: s.limb([((-84, 440, -14), 30, 32), ((-62, 486, 14), 27, 29), ((0, 502, 34), 20, 20), ((74, 512, 2), 21, 22), ((98, 512, -40), 24, 24), ((92, 512, -100), 17, 17), ((60, 508, -150), 20, 18), ((36, 506, -176), 14, 14)], roll, ridge=(0, 1, 0), sides=6)
      else: s.limb([((q*84, 440, -14), 30, 32), ((q*118, 388, -4), 27, 29), ((q*136, 290, 14), 19, 20), ((q*142, 262, 12), 21, 22), ((q*142, 210, -4), 24, 24), ((q*132, 104, -34), 14, 14), ((q*130, 76, -40), 22, 20), ((q*126, 42, -44), 14, 14)], roll, ridge=(q, 0, 0), sides=6)
      s.part('leg'); s.limb([((q*32, 256, 24), 32, 34), ((q*48, 190, 6), 28, 32), ((q*54, 134, -10), 19, 21), ((q*54, 90, 8), 22, 26), ((q*54, 26, 20), 14, 16), ((q*56, 0, 10), 22, 30)], lambda i, k: (LEAF, LEAF, BLACK, LEAF, BLACK)[min(i, 4)], sides=6)
      s.limb([((q*56, 14, 8), 20, 16), ((q*62, 9, -52), 22, 9)], BLACK, ridge=(0, 1, 0), sides=5)
      leaf(s, (q*20, 470, -4), (q*150, 380, 6), 62, (q*.6, 1, 0), LEAFL, COPL, bend=24)
      leaf(s, (q*16, 290, -20), (q*46, 168, -44), 46, (q*.3, 0, -1), LEAFL, COPL, bend=10); leaf(s, (q*16, 290, 62), (q*52, 150, 82), 50, (q*.3, 0, 1), LEAFL, COPL, bend=10)
  leaf(s, (0, 462, 30), (0, 280, 76), 76, (0, 0, 1), LEAFL, COPL, bend=16)
  mug(s, (-132, 4, -88), 40, 90, handle=(0, 0, 1)) if not wound else mug(s, (0, 470, -196), 40, 90, handle=(1, 0, 0))
  done(s, name)

long('d'); long('d2', True)
