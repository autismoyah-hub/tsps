"""The memory sheets once more, with the finished animals as they are (own paint, own light), all made equally big."""
import sys; from play import *; from view import full
def cells(cast, scale={}):
    o = Overlay(); ids = []
    for c in cast:
        m, V, am, co = full(c); m = m.copy(); m.d['vertices'] = np.round(V * 330 / np.linalg.norm(np.ptp(np.asarray(V, float), 0) * [.8, 1, .8])).astype(int).tolist(); m.d.update(); ids.append(o.npc(dict(name='x', size=3, scale=[128, 128], ambient=am, contrast=co, animations=[-1] * 15, models=[None]), {0: m.encode()}))
    s = stage.Scene(o.build(), 'arena'); H = [s.npc(i, 3) for i in ids]; s.shoot('b', 'play', [0], 3, 1, only=[])
    for i, h in enumerate(H): s.shoot(i, 'play', [0], 3, 1, only=[h])
    r = s.run(); out = []; blank = r['b'][0]
    for i in range(len(H)):
        im = r[i][0]; b = stage.subject_box(im, blank); x, y = (b[0] + b[2]) // 2 - 70, (b[1] + b[3]) // 2 - 62; x, y = max(0, min(372, x)), max(0, min(210, y)); out.append(im.crop((x, y, x + 140, y + 124)).resize((280, 248), 0))
    return out
import play; play.cells = cells; play.memory(['weirmaw', 'kelpie', 'stooper'], 21, 5)
