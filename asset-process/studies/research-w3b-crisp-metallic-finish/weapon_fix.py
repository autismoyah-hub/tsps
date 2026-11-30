"""weapon_fix.py: Forensic Question 3 fix candidate for the Eclipse Claymore hilt-to-blade defect (UNTESTED).

Read-only sources (w2-proof-eclipse-arsenal/item-pack). Writes work/weapon/<name>-fixed.bin:
  shells unioned with Blender's Exact boolean (no shell passes through another, so the depth-sorted priority-10
  painter has nothing to tear), coordinates rounded to whole units, bone labels from the nearest original vertex,
  colours and priorities carried per face. Also writes <name>-defect.bin: the shipped model with every face that
  intersects another shell painted magenta (a diagnostic, not an asset).
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import subprocess
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from w3blib import *
import defects as DF
from scipy.spatial import cKDTree

OUT = WORK / 'weapon'
OUT.mkdir(exist_ok=True)
BLENDER = _AP.fix(r'<BLENDER>')
MAGENTA = int(R2.hsl_pack(52, 7, 64))


def aegis_paint(col):
    """Aegis treatment paint (UNTESTED): one coherent iron field instead of the four-step baked ramp, a lightable
    recess, gold lifted to a bright rim, the amber core made saturated energy (and translucent, below)."""
    out = []
    for c in col:
        h, s_, l = (int(x) for x in R2.hsl_split(c))
        if h in (7, 8) and s_ >= 5:
            out.append(int(R2.hsl_pack(7, 7, 74)))          # amber core -> bright saturated energy
        elif h in (7, 8):
            out.append(int(R2.hsl_pack(7, 4, 58)))          # gold -> polished rim value
        elif l <= 10:
            out.append(int(R2.hsl_pack(40, 0, 6)))           # crevice
        elif l >= 28:
            out.append(int(R2.hsl_pack(40, 1, 50)))          # raised bevels -> steel glint
        else:
            out.append(int(R2.hsl_pack(40, 0, 26)))          # one plate field
    return out


CORE_ALPHA = 110      # Elidinis' ward (f) uses 100 and 130 on its energy faces


def fix(name, paint=None):
    src = ARS / f'{name}.bin'
    m = bin_part(src)
    V = np.array(m['vertices'], np.int64); F = np.array(m['faces'], np.int64)
    pr = m['priorities'] or [m.get('priority') or 0] * len(F)
    sh = DF.shells(F, len(V))
    i, o = WORK / f'union-{name}-in.json', WORK / f'union-{name}-out.json'
    i.write_text(json.dumps(dict(V=V.tolist(), F=F.tolist(), color=list(m['colors']), prio=list(pr), shell=sh.tolist())))
    r = subprocess.run([BLENDER, '-b', '--factory-startup', '-P', str(HERE / 'bl_union.py'), '--', str(i), str(o)],
                       capture_output=True, text=True)
    line = [x for x in r.stdout.splitlines() if x.startswith('UNION')]
    if r.returncode or not line:
        raise RuntimeError(r.stdout[-3000:] + r.stderr[-3000:])
    d = json.loads(o.read_text())
    Vf = np.array(d['V']); Vn = np.rint(Vf).astype(np.int64)
    # weld rounded duplicates, drop faces rounding made degenerate
    uniq, inv = np.unique(Vn, axis=0, return_inverse=True)
    Fn = inv.reshape(-1)[np.array(d['F'])]
    _, ar = face_normals(uniq, Fn)
    ok = (ar > 0) & (Fn[:, 0] != Fn[:, 1]) & (Fn[:, 1] != Fn[:, 2]) & (Fn[:, 0] != Fn[:, 2])
    Fn = Fn[ok]; col = np.array(d['color'])[ok]; prn = np.array(d['prio'])[ok]
    skins = None
    if m.get('vertex_skins'):
        skins = np.array(m['vertex_skins'])[cKDTree(V).query(uniq)[1]].tolist()
    mm = dict(m); mm['V'] = uniq; mm['F'] = Fn; mm['render_types'] = None; mm['alpha'] = m.get('alpha') if False else None
    mm['depth_bias'] = None; mm['face_skins'] = None
    if paint:
        col = np.array(paint(col.tolist()))
        core = [(int(c) >> 10) in (7, 8) and ((int(c) >> 7) & 7) == 7 for c in col]
        mm['alpha'] = [CORE_ALPHA if k else 0 for k in core]
    IL.save_bin(OUT / f'{name}-fixed.bin', mm, vertex_skins=skins, face_skins=None, priorities=prn.tolist(),
                colors=col.tolist())
    # diagnostic copy: intersecting faces in magenta
    hit = set(DF.autopsy(m, name)['hit_faces'])
    write_patched(src.read_bytes(), [MAGENTA if j in hit else c for j, c in enumerate(m['colors'])],
                  OUT / f'{name}-defect.bin')
    return dict(blender=line[0], faces_before=len(F), faces_after=int(len(Fn)), dropped_degenerate=int((~ok).sum()))


def main():
    rec = {}
    for name in ('ground-claymore', 'male-claymore', 'ground-aegis', 'male-aegis'):
        info = fix(name, aegis_paint if 'aegis' in name else None)
        after = DF.autopsy(bin_part(OUT / f'{name}-fixed.bin'), name + ' fixed')
        before = DF.autopsy(bin_part(ARS / f'{name}.bin'), name)
        info.update(intersections_before=before['intersecting_tri_pairs'], intersections_after=after['intersecting_tri_pairs'],
                    any_intersections_before=before['self_intersections_all'], any_intersections_after=after['self_intersections_all'],
                    shells_before=before['shells'], shells_after=after['shells'])
        rec[name] = info
        print(name, info, flush=True)
    # Aegis: diagnostic copy only (its 45 pairs are the iron prong bar through the boss; see REPORT)
    m = bin_part(ARS / 'ground-aegis.bin')
    hit = set(DF.autopsy(m, 'aegis')['hit_faces'])
    write_patched((ARS / 'ground-aegis.bin').read_bytes(), [MAGENTA if j in hit else c for j, c in enumerate(m['colors'])],
                  OUT / 'ground-aegis-defect.bin')
    jdump(rec, DATA / 'weapon-fix.json')


if __name__ == '__main__':
    main()
