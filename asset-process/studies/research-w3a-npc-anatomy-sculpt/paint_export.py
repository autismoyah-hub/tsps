"""paint_export.py: the SAME geometric paint rule on every paradigm build (so only the authoring paradigm differs), encode
to the game's model format, audit, and write Blender npz.   UNTESTED.

usage: paint_export.py [T-P ...]      (default: every work/paradigms/*.json)
writes work/paradigms/<T>-<P>.bin / .def (static model, scale 128), work/posed/par-<T>-<P>.npz (for bl_autopsy.py),
data/paradigm-audit.json (npc_form_audit + export facts).  Also real crops: work/posed/crop-<key>.npz and
work/paradigms/crop-<key>.bin/.def (Vorkath head + neck + shoulders; Sol / Vardorvis upper 45 %), lit on posed normals.

Palettes (W1-A dark-anchored, one hue family + bone / metal accents, 0 hue clash):
  A drake : umber body h4-5 s2-3 L 9-30 (dorsal darker, throat lighter), bone horns / claws h7 s2 L 34-58 (lighter to the
            tip), ember eyes h6 s7 L72, mouth seam h1 s5 L14; plates (p4) h4 s1 L 16-30, plate rims h6 s4 L 30-36
  B knight: obsidian steel h0 s0 L 8-34, plates L 14-40, rims antique gold h7 s5 L 40-60, visor slit L4, eye embers h6 s7 L70
Micro-tones: +-2 L from a hash of the face centre (W1-A: real bosses are micro-tonal)."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, glob, math
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
sys.path.insert(0, _AP.fix(r'<ROOT>/tools'))
import w3lib as W, npc_form_audit as A
import importlib.util as _iu
_sp = _iu.spec_from_file_location('tools_author', _AP.fix(r'<ROOT>/tools/author.py'))
_au = _iu.module_from_spec(_sp); _sp.loader.exec_module(_au)
Mesh, hsl = _au.Mesh, _au.hsl                  # tools/author.py (read only; another track's author.py shadows the name)
from scipy.spatial import cKDTree

PD = HERE / 'work/paradigms'; PO = HERE / 'work/posed'
HORN = [(32, 318, -112), (46, 336, -62), (56, 344, -14), (60, 346, 26)]
WINGTIP = (158, 150, 262)


def seg_dist(P, pts):
    d = np.full(len(P), np.inf)
    for a, b in zip(pts, pts[1:]):
        a, b = np.array(a, float), np.array(b, float); ab = b - a
        t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
        d = np.minimum(d, np.linalg.norm(P - (a + t[:, None] * ab), axis=1))
    return d


def micro(c):
    return (np.floor(np.abs(np.sin(c[:, 0] * 12.9898 + c[:, 1] * 78.233 + c[:, 2] * 37.719) * 43758.5453) * 5) % 5 - 2).astype(int)


def paint(target, V, F, N, tag):
    V = np.asarray(V, float); F = np.asarray(F); N = np.asarray(N, float)
    c = V[F].mean(1); up = N[:, 1]; mt = micro(c)
    tag = np.asarray(tag)
    col = np.zeros(len(F), np.int64)
    if target == 'A':
        l = np.clip(np.round(19 - 9 * up + 0.04 * (c[:, 1] - 250) * 0) + mt, 8, 31)
        h = np.where(up < -0.35, 5, 4); s = np.where(up < -0.35, 3, 2)
        col = hsl_arr(h, s, l)
        dh = np.minimum(seg_dist(c, HORN), seg_dist(c * [-1, 1, 1], HORN))
        horn = (tag == 'horn') | (tag == 'claw') | (dh < 9)
        tipd = np.minimum(np.linalg.norm(c - HORN[-1], axis=1), np.linalg.norm(c * [-1, 1, 1] - HORN[-1], axis=1))
        lh = np.clip(58 - tipd * 0.18 + mt, 34, 58).astype(int)
        col = np.where(horn, hsl_arr(7, 2, lh), col)
        claw = np.minimum(np.linalg.norm(c - WINGTIP, axis=1), np.linalg.norm(c * [-1, 1, 1] - WINGTIP, axis=1)) < 22
        col = np.where(claw, hsl_arr(7, 2, np.clip(48 + mt, 34, 58)), col)
        plate = tag == 'plate'; rim = tag == 'rim'
        col = np.where(plate, hsl_arr(4, 1, np.clip(np.round(24 - 6 * up) + mt, 16, 30)), col)
        col = np.where(rim, hsl_arr(6, 4, np.clip(33 + mt, 30, 36)), col)
        mouth = (np.abs(c[:, 1] - 252) < 6) & (c[:, 2] < -120) & (np.abs(N[:, 1]) < 0.7)
        col = np.where(mouth & ~horn, hsl_arr(1, 5, 14), col)
        eye = np.minimum(np.linalg.norm(c - (38, 298, -160), axis=1), np.linalg.norm(c - (-38, 298, -160), axis=1)) < 9
        col = np.where(eye, hsl_arr(6, 7, 72), col)
    else:
        l = np.clip(np.round(20 + 9 * up) + mt, 8, 34)
        col = hsl_arr(0, 0, l)
        plate = tag == 'plate'; rim = tag == 'rim'
        col = np.where(plate, hsl_arr(0, 0, np.clip(np.round(27 + 10 * up) + mt, 14, 40)), col)
        col = np.where(rim, hsl_arr(7, 5, np.clip(np.round(50 + 8 * up) + mt, 40, 60)), col)
        visor = (c[:, 2] < -18) & (np.abs(c[:, 1] - 222) < 6) & (np.abs(c[:, 0]) < 24)
        col = np.where(visor, hsl_arr(0, 0, 4), col)
        eye = np.minimum(np.linalg.norm(c - (11, 222, -34), axis=1), np.linalg.norm(c - (-11, 222, -34), axis=1)) < 6
        col = np.where(eye, hsl_arr(6, 7, 70), col)
        chest = (c[:, 2] < -30) & (np.abs(c[:, 1] - 120) < 9) & (np.abs(c[:, 0]) < 9)
        col = np.where(chest, hsl_arr(5, 7, 62), col)               # chest ember core
    return col.astype(int)


def hsl_arr(h, s, l):
    return (np.asarray(h, np.int64) << 10) | (np.asarray(s, np.int64) << 7) | np.asarray(l, np.int64)


def encode(V, F, N, col, path):
    m = Mesh()
    for f, n, cc in zip(F, N, col):
        idx = [m.vert(*V[i]) for i in f]
        m.out = (lambda _c, n=tuple(n): n)
        m.tri(idx[0], idx[1], idx[2], int(cc))
    Path(path).write_bytes(m.encode(priority=4))
    d = Path(path).with_suffix('.def')
    d.write_text('\n'.join([f'name={Path(path).stem}', 'models=' + Path(path).as_posix(), 'ambient=0', 'contrast=0',
                            'zbuffer=1']) + '\n')
    return d


def npz(key, V, F, rgb, head):
    V = np.asarray(V, float); F = np.asarray(F)
    _, _, _, _, area = A.tri_geom(V, F)
    H = float(np.ptp(V[np.unique(F), 1]))
    Fw = A.weld(V, F); lab = A.shells_of(Fw, Fw.max() + 1)
    pts, fidx = A.sample_points(V, F, area, 30000)
    tree = cKDTree(pts); plab = lab[fidx]; cen = V[F].mean(1)
    dd, j = tree.query(cen, k=64)
    dn = np.where(plab[j] != lab[:, None], dd, np.inf).min(1)
    sp = np.sqrt(area.sum() / len(pts))
    slit = (dn > max(1.5, 0.004 * H) + 0.75 * sp) & (dn <= 0.025 * H + 0.75 * sp)
    np.savez(PO / f'{key}.npz', V=V, F=F, rgb=rgb, shell=lab, slit=slit, head=head, H=H)


def head_of(target, V):
    V = np.asarray(V, float)
    return (V[:, 2] < -96) if target == 'A' else (V[:, 1] > 186)


def run_paradigm(name):
    j = json.loads((PD / f'{name}.json').read_text())
    T = j['target']; V = np.round(np.array(j['V'], float)); F = np.array(j['F']); N = np.array(j['N'])
    col = paint(T, V, F, N, j['tag'])
    defp = encode(V, F, N, col, PD / f'{name}.bin')
    Vb, Fb, drawn, flat = A.load_bin(PD / f'{name}.bin')
    hd = head_of(T, Vb)
    r = A.audit(Vb, Fb, drawn, 'drake' if T == 'A' else 'humanoid', head=hd, flat=flat)
    open_edges = open_count(Fb, Vb)
    r.update(target=T, paradigm=j['paradigm'], build_seconds=j['seconds'], colours=int(len(set(col.tolist()))),
             open_edges=open_edges, tags={t: j['tag'].count(t) for t in set(j['tag'])})
    rgb = np.array([W.hsl_rgb(c) for c in col], float) / 255
    npz('par-' + name, Vb, Fb, rgb, hd[Fb].sum(1) >= 2)
    return r


def open_count(F, V):
    Fw = A.weld(V, F)
    E = np.sort(np.concatenate([Fw[:, [0, 1]], Fw[:, [1, 2]], Fw[:, [2, 0]]]), 1)
    _, cnt = np.unique(E, axis=0, return_counts=True)
    return int((cnt == 1).sum())


def crop(key, sel_fn, label):
    p = W.posed(key); V = p['V']; F = p['F'][p['form']]; C = p['C'][p['form']]
    c = V[F].mean(1); keep = sel_fn(V, F, c)
    F, C = F[keep], C[keep]
    used = np.unique(F); remap = -np.ones(len(V), int); remap[used] = np.arange(len(used))
    Vs = p['Vs'][used]; Fn = remap[F]
    import native_codec
    g = dict(vertices=[list(map(int, v)) for v in Vs], faces=[tuple(map(int, f)) for f in Fn], colors=[int(x) for x in C], priority=4)
    bp = PD / f'crop-{key}.bin'; bp.write_bytes(native_codec.model(g))
    sc = p['scale']
    (PD / f'crop-{key}.def').write_text('\n'.join([f'name=crop-{key}', 'models=' + bp.as_posix(), f'ambient={p["amb"]}',
                                                   f'contrast={p["con"]}', f'scale={sc[0]},{sc[1]}', 'zbuffer=1']) + '\n')
    Vp = V[used]
    h, _ = W.head_mask(key)
    hd = h[used] if h is not None else np.zeros(len(used), bool)
    rgb = np.array([W.hsl_rgb(x) for x in C], float) / 255
    npz('crop-' + key, Vp, Fn, rgb, hd[Fn].sum(1) >= 2)
    r = A.audit(Vp, Fn, None, 'drake' if key == 'vorkath' else 'humanoid', head=hd)
    r.update(label=label, open_edges=open_count(Fn, Vp), colours=int(len(set(C.tolist()))))
    return r


if __name__ == '__main__':
    names = sys.argv[1:] or sorted(Path(f).stem for f in glob.glob(str(PD / '[AB]-p?.json')))
    out = json.loads((HERE / 'data/paradigm-audit.json').read_text()) if (HERE / 'data/paradigm-audit.json').exists() else {}
    for n in names:
        if n.startswith('crop'): continue
        out[n] = run_paradigm(n); print(n, out[n]['tris'], 'shells', out[n]['shells'], 'slit %.3f' % out[n]['slit_share'],
                                        'sliver %.3f' % out[n]['sliver_share'], 'open', out[n]['open_edges'])
    if not sys.argv[1:] or 'crops' in sys.argv[1:]:
        def vork(V, F, c):
            U = V[np.unique(F)]; lo, hi = U.min(0), U.max(0); return c[:, 2] < lo[2] + 0.4 * (hi[2] - lo[2])
        def upper(V, F, c):
            U = V[np.unique(F)]; lo, hi = U.min(0), U.max(0); return c[:, 1] > lo[1] + 0.55 * (hi[1] - lo[1])
        for k, fn, lab in (('vorkath', vork, 'Vorkath head + neck + shoulders (front 40 %)'),
                           ('sol', upper, 'Sol Heredit upper 45 %'), ('vardorvis', upper, 'Vardorvis upper 45 %')):
            out['crop-' + k] = crop(k, fn, lab); print('crop', k, out['crop-' + k]['tris'])
    W.jdump(HERE / 'data/paradigm-audit.json', out)
