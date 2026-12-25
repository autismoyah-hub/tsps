"""Old Dabb: the game's own old man out of the player's kit, standing on the inn's own stool. fig/: he himself on the ground, for his movements; model.bin: he and the stool, one body."""
import json, numpy as np; from osrskit.asset import game; from osrskit.model import Model
UP = 60; g = game(); a = json.load(open('fig/asset.json')); M = Model.combine([g.model(i) for i in a['models']]).recolour(a['recolor']); M.d['vertices'] = [[x, y-UP, z] for x, y, z in M.d['vertices']]
o = g.obj(1102); S = g.model(o['models'][0]).recolour(o.get('recolor') or []); c = S.V.mean(0); top = -S.V[:,1].min(); S.d['vertices'] = [[int(round((x-c[0])*1.05)), int(round(y*UP/top)), int(round((z-c[2])*1.05))] for x, y, z in S.d['vertices']]; S.d['vertex_skins'] = [250]*len(S.d['vertices'])
for k in ('render_types','alpha','face_skins','priorities'): M.d[k] = M.d.get(k); S.d[k] = S.d.get(k)
Model.combine([M, S]).save('model.bin')
