"""Step 3b: the runner, three ways: sneak (level back, head low), upright, cowled."""
import json, math, os
exec(open('blk.py').read().split("def beast_quad")[0])

def cowl(s, c, k=1.0):
    x, u, b = c
    s.part('cowl')
    rim = [(x, u + 46*k, b - 6), (x + 26*k, u + 34*k, b - 10), (x + 34*k, u + 6*k, b - 6), (x + 30*k, u - 24*k, b), (x + 14*k, u - 40*k, b + 8)]
    back = (x, u + 18*k, b + 44*k)
    R = [s.v(*p) for p in rim]; L = [s.v(-p[0], p[1], p[2]) for p in rim]
    T = s.v(*back)
    for P, f in ((R, 1), (L, -1)):
        for i in range(len(P) - 1):
            s.tri(P[i], P[i+1], T, HIDE) if f > 0 else s.tri(P[i+1], P[i], T, HIDE)

def runner(neck, headc, tail, hand_at, arm, hips=134, ears=True, hood=False, body=None):
    s = Skin()
    tube(s, 'body', body, [HIDE]*4, n=8, ridge=(0, 1, 0))
    tube(s, 'neck', neck, [HIDE]*3, n=6)
    head(s, headc, 1.2)
    if hood: cowl(s, headc, 1.15)
    for q in (1, -1):
        tube(s, 'leg', [((q*24, hips, 34), 15, 27), ((q*38, hips-44, 2), 9, 13), ((q*38, 42, 52), 6, 8), ((q*38, 12, 30), 5, 6)], [HIDE, HIDE, HIDE2], n=5)
        paws(s, (q*38, 0, 32), w=13)
        tube(s, 'arm', [((q*x, u, b), rx, rz) for x, u, b, rx, rz in arm], [HIDE, HIDE, HIDE2], n=4)
        x, u, b = arm[-1][:3]
        paws(s, (q*x, u - 6, b + 6), part='arm', w=9, col=PALE)
    tube(s, 'tail', tail, [HIDE]*4, n=5, ridge=(0, 1, 0))
    hand(s, hand_at, (0, -1), 'crown')
    s.shadow(62, 110, 10)
    return s

V = {
 'blk-e': runner([((0, 140, -48), 18, 22), ((0, 146, -82), 11, 13), ((0, 164, -100), 10, 11)], (0, 170, -110),
    [((0, 130, 62), 14, 14), ((8, 122, 126), 11, 11), ((18, 176, 170), 9, 9), ((28, 252, 142), 8, 8), ((32, 270, 82), 7, 7)], (32, 268, 84),
    [(28, 140, -42, 10, 12), (46, 106, -22, 7, 8), (40, 98, -70, 5, 6), (36, 90, -88, 4, 5)],
    body=[((0, 140, -50), 24, 30), ((0, 140, -20), 32, 36), ((0, 134, 14), 23, 26), ((0, 132, 42), 27, 30), ((0, 132, 66), 14, 16)]),
 'blk-f': runner([((0, 186, -20), 18, 20), ((0, 222, -28), 11, 13), ((0, 240, -48), 10, 11)], (0, 246, -58),
    [((0, 118, 58), 14, 14), ((8, 86, 116), 11, 11), ((20, 130, 172), 9, 9), ((30, 222, 158), 8, 8), ((34, 256, 96), 7, 7)], (34, 254, 98),
    [(34, 180, -18, 11, 13), (54, 132, -4, 7, 9), (42, 130, -50, 5, 6), (36, 132, -70, 4, 5)], hips=120,
    body=[((0, 190, -16), 24, 28), ((0, 168, -4), 34, 36), ((0, 136, 14), 22, 24), ((0, 118, 34), 27, 30), ((0, 116, 60), 14, 16)]),
 'blk-g': runner([((0, 156, -46), 19, 23), ((0, 178, -72), 13, 15), ((0, 190, -86), 11, 12)], (0, 196, -96),
    [((0, 130, 62), 14, 14), ((8, 122, 126), 11, 11), ((18, 176, 170), 9, 9), ((28, 248, 142), 8, 8), ((32, 266, 82), 7, 7)], (32, 264, 84),
    [(32, 150, -40, 11, 13), (56, 112, -24, 7, 9), (46, 82, -66, 6, 7), (40, 66, -82, 4, 5)], hood=True,
    body=[((0, 154, -48), 26, 32), ((0, 148, -20), 34, 38), ((0, 136, 14), 22, 26), ((0, 130, 42), 27, 30), ((0, 130, 66), 14, 16)]),
}
for name, s in V.items():
    os.makedirs(name, exist_ok=True)
    s.finish(quiet=True).save(name + '/model.bin')
    json.dump({"name": name, "kind": "creature", "size": 2, "ambient": 20, "contrast": 25, "models": ["model.bin"], "peers": [14857, 15765, 417], "clips": {}}, open(name + '/asset.json', 'w'))
