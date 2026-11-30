"""pilot_export.py: paint (W1-A volcanic, dark-anchored, one warm family + bone + ember, 0 hue clash), encode, audit,
render the W3-A pilot.   UNTESTED: nothing here is acceptance.
writes pilot/pilot.bin, pilot/pilot.def, pilot/pilot.json (npcs entry for pack_cache.py), data/pilot-audit.json,
work/posed/pilot.npz, work/shoot/pilot-{hero,side,front,1x}.png"""
import json, sys, math
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import w3lib as W, npc_form_audit as A
import paint_export as PE
P = HERE / 'pilot'

j = json.loads((P / 'pilot.json').read_text()) if (P / 'pilot.json').exists() else None
src = json.loads((P / 'pilot.json').read_text())
V = np.round(np.array(src['V'], float)); F = np.array(src['F']); N = np.array(src['N']); tag = np.array(src['tag'])
c = V[F].mean(1); mt = PE.micro(c)
H = PE.hsl_arr
front = -N[:, 2]                                                          # facing the viewer's side (-z) -> lighter
q = lambda x, st=3: (np.round(np.asarray(x, float) / st) * st)       # value steps of 3 L: a readable ramp, not speckle
mt = np.zeros(len(F), int)        # no micro-tones: 3-L steps give ~6-9 tones per family (W1-A real: ~10)
l = np.clip(q(16 + 7 * front + 3 * N[:, 1]) + mt, 9, 27)
col = H(4, 2, l)
# sand-dust at the base: the body reads as erupting from the arena floor
base = np.clip((70 - c[:, 1]) / 70, 0, 1)
col = np.where(base > 0, H(np.where(base > .45, 5, 4), np.where(base > .45, 3, 2), np.clip(q(l + 14 * base) + mt, 9, 36)), col)
col = np.where(tag == 'plate', H(4, 1, np.clip(q(22 + 6 * N[:, 1] + 3 * front) + mt, 15, 31)), col)
col = np.where(tag == 'rim', H(6, 4, np.clip(q(37 + 3 * N[:, 1], 2) + mt, 33, 41)), col)
col = np.where(tag == 'belly', H(4, 2, np.clip(q(19 + 5 * front) + mt, 12, 27)), col)
# bone: horns lighter toward the tip
root = np.array([[54, 484, 22], [-54, 484, 22]], float)
dr = np.min(np.linalg.norm(c[:, None, :] - root[None], axis=2), 1)
col = np.where(tag == 'horn', H(7, 2, np.clip(q(42 + dr * 0.13, 4) + mt, 40, 62)), col)
col = np.where(tag == 'tooth', H(7, 1, np.clip(68 + mt, 64, 72)), col)
col = np.where(tag == 'claw', H(7, 2, np.clip(q(40 + 0.08 * (60 - np.minimum(c[:, 1], 60)), 4) + mt, 36, 48)), col)
col = np.where(tag == 'mouth', np.where(c[:, 2] > -100, H(5, 7, 56), H(1, 6, np.clip(16 + mt, 13, 19))), col)
col = np.where(tag == 'eye', H(6, 7, 76), col)
col = col.astype(int)

defp = PE.encode(V, F, N, col, P / 'pilot.bin')
Vb, Fb, drawn, flat = A.load_bin(P / 'pilot.bin')
head = (Vb[:, 1] > 380) & (Vb[:, 2] < 40)
r = A.audit(Vb, Fb, drawn, 'drake', head=head, flat=flat)
import osrscache as OC
colb = np.array(OC.decode_model((P / 'pilot.bin').read_bytes())['colors'])   # the colours as encoded (degenerate faces dropped)
hs = colb >> 10 & 63; ls = colb & 127
_, _, _, _, area = A.tri_geom(Vb, Fb)
r.update(colours=int(len(set(colb.tolist()))), dropped_degenerate=int(len(F) - len(Fb)), open_edges=PE.open_count(Fb, Vb), tags={t: int((tag == t).sum()) for t in set(tag.tolist())},
         area_L_le_32=float(area[ls <= 32].sum() / area.sum()), area_L_le_15=float(area[ls <= 15].sum() / area.sum()),
         hue_families=sorted(set(hs.tolist())), build_seconds=src.get('seconds'), blender=src.get('blender'))
W.jdump(HERE / 'data/pilot-audit.json', r)
rgb = np.array([W.hsl_rgb(x) for x in colb], float) / 255
PE.npz('pilot', Vb, Fb, rgb, head[Fb].sum(1) >= 2)
(P / 'pilot.def').write_text((P / 'pilot.def').read_text().replace('ambient=0', 'ambient=0') + 'scale=128,128\n')
manifest = dict(npcs=[dict(key='pilot', name='Ashen Sand-Wyrm (W3-A pilot)', bin='pilot.bin', size=4, scale=[128, 128],
                           ambient=0, contrast=0, stand=-1)])
(P / 'npcs.json').write_text(json.dumps(manifest, indent=1))
O = HERE / 'work/shoot'; O.mkdir(exist_ok=True)
e = ('def:' + (P / 'pilot.def').as_posix(), 'bind')
for t, yaw, pitch in (('hero', 1850, 110), ('side', 1536, 40), ('front', 0, 60), ('back34', 1100, 110)):
    im, z = W.draw_fit('pilot', yaw, pitch, 480, 560, entry_override=e); im.save(O / f'pilot-{t}.png')
im, z = W.draw_fit('pilot', 1850, 110, 120, 220, entry_override=e); im.save(O / 'pilot-1x.png')
print(json.dumps({k: r[k] for k in ('tris', 'shells', 'slit_share', 'sliver_share', 'flat_share', 'colours', 'area_L_le_32',
                                    'area_L_le_15', 'hue_families', 'open_edges', 'head_free_side', 'head_occlusion_q34',
                                    'head_density', 'aspect_LH', 'head_reach', 'fold_crisp')}, indent=0))
