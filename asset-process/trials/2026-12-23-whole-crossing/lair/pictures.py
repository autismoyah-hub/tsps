"""osrs run pictures.py : films/tells.png (each attack early, half way, last moment before the blow), lair/asleep-x2.png, lair/awake-x2.png (the play camera, twice as large)"""
from film import *
f = [A + 25, B_ + 25, C_ + 25, D_ + 25, A + 60, B_ + 70, C_ + 90, D_ + 120, A + 108, B_ + 124, C_ + 154, D_ + 214]; q = sorted(f); F = dict(zip(q, whole(True, q))); stage.grid([[F[t] for t in f[i:i + 4]] for i in (0, 4, 8)], TOP / 'films' / 'tells.png', gap=3)
W = wake([200, UP + 300]); [im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(D / n) for im, n in zip(W, ('asleep-x2.png', 'awake-x2.png'))]; print('done')
