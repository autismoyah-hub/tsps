"""head camera aims for the AI meshes (UNTESTED): the pure-Blender head camera, re-aimed at each mesh's own head.
dx/dy scale the PB aim offset by (head forward distance / PB head forward distance) along the same bearing (N5's rule
for ign-M4); up scales by head-centroid height ratio.  -> data/head_aim.json"""
import sys, json, numpy as np
from pathlib import Path
H = Path(__file__).resolve().parent; TF = H.parents[1]
sys.path.insert(0, str(TF / 'tools')); import osrscache as OC
def heads(binp, depth_window):
    d = OC.decode_model(Path(binp).read_bytes()); V = np.array(d['vertices'], float)
    x, up, dep = V[:, 0], -V[:, 1], V[:, 2]
    return x, up, dep
def ign_head(binp):
    x, up, dep = heads(binp, 0)
    m = dep < dep.min() + 0.13 * np.ptp(dep)
    m &= up > np.percentile(up[m], 30)
    return float(-dep[m].mean()), float(up[m].mean())
def cha_head(binp):
    x, up, dep = heads(binp, 0)
    m = (up > up.max() - 0.3 * np.ptp(up)) & (np.abs(x) < 80) & (dep < np.median(dep))
    return float(-dep[m].mean()), float(up[m].mean())
B = TF / 'builds'
out = {}
pf, pu = ign_head(B / 'w3-boss-ignithrax-stage3-v3/v3N.bin')
for key, p in (('ign-v1', B / 'research-npc-n5-ai3d-to-osrs/out/ignithrax-M4.bin'), ('ign-v2', H / 'out/ignithrax-v2.bin')):
    f, u = ign_head(p); k = f / pf
    out[key] = [1730, 95, round(260 * u / pu), round(.96 * k, 3), round(-.75 * k, 3), 2850]
    print(key, 'head fwd %.0f up %.0f (PB %.0f %.0f)' % (f, u, pf, pu))
pf, pu = cha_head(B / 'w3-boss-charybdon-stage3-v2/v2.bin')
for key, p in (('cha-v1', B / 'research-npc-n5-ai3d-to-osrs/out/charybdon-M4.bin'), ('cha-v2', H / 'out/charybdon-v2.bin')):
    f, u = cha_head(p); k = f / pf
    out[key] = [80, 85, round(276 * u / pu), round(-.24 * k, 3), round(-.45 * k, 3), 3450]
    print(key, 'head fwd %.0f up %.0f (PB %.0f %.0f)' % (f, u, pf, pu))
out['ign-v1'] = [1730, 95, 260, round(.96 * 420 / 193, 3), round(-.75 * 420 / 193, 3), 2850]   # N5's own framing, unchanged
(H / 'data').mkdir(exist_ok=True); (H / 'data/head_aim.json').write_text(json.dumps(out, indent=1)); print(out)
