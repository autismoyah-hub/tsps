"""R1 extract: decode every subject (real cache models + our judged binaries) to one JSON each, y-up game units.
Run: P extract.py      (P = <PYTHON> -I -B)
Writes data/<key>.json (PRIVATE: cache-derived, stays on this machine). Vertex order and duplicated positions are
kept exactly as stored (preserve_layout) because split vertices are part of what is being measured."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, pathlib
TF = pathlib.Path(_AP.fix(r'<ROOT>'))
sys.path.insert(0, str(TF / 'tools'))
import osrscache as o, compare

B = TF / 'builds'
HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / 'data'; OUT.mkdir(exist_ok=True)

# key: (label, kind, source, verdict)
SUBJECTS = {
    'torva':     ('Torva full helm 26382 (worn m 49446)', 'model', [49446], 'REAL'),
    'oathplate': ('Oathplate helm 30750 (worn m 56300)', 'model', [56300], 'REAL'),
    'justiciar': ('Justiciar faceguard 22326 (worn m 35349)', 'model', [35349], 'REAL'),
    'dizana':    ("Dizana's quiver 28951 (worn m 50822)", 'model', [50822], 'REAL'),
    'tbow':      ('Twisted bow 20997 (worn m 32674)', 'model', [32674], 'REAL'),
    'vorkath':   ('Vorkath 8061 (m 35023)', 'model', [35023], 'REAL'),
    'sol':       ('Sol Heredit 12821 (3 body models; 8-vertex translucent box 52585 left out)', 'model', [52580, 52582, 52578], 'REAL'),
    'pillar':    ('Wardens pillar obj 45582', 'object', 45582, 'REAL'),
    'warhelm':   ('Eclipse Warhelm (i: Rework)', 'bin', B / 'equip-eclipse-warhelm/stage3-male-worn.bin', 'Rework'),
    'quiver4':   ('Meridian Quiver v4 (i: Usable)', 'bin', B / 'hd-original-meridian-quiver-v4/male-worn-labelled.bin', 'Usable'),
    'vaelgor':   ('Vaelgor (i: Clearly below)', 'bin', B / 'boss-vaelgor/vaelgor-final.bin', 'Clearly below'),
    'kaelith':   ('Kaelith v3 (i: Usable)', 'bin', B / 'boss-eclipse-archon-v3/work/fig/export/part-0.bin', 'Usable'),
    'kragox':    ('Kragox (h: Strong)', 'bin', B / 'boss-kragox/kragox-final.bin', 'Strong'),
    'caldera':   ('Caldera Ash-Wing Bow (i: great)', 'bin', B / 'weapon-caldera-bow/stage3-worn.bin', 'great'),
    'obelisk':   ('Rift Obelisk (i: Strong)', 'bin', B / 'scenery-eclipse-obelisk/obelisk-final.bin', 'Strong'),
}


def load(kind, src):
    if kind == 'model':
        parts = [o.decode_model(o.unpack(o.group(7, i)), preserve_layout=True) for i in src]
        return o.merge(parts) if len(parts) > 1 else parts[0]
    if kind == 'object':
        sys.dont_write_bytecode = True
        sys.path[:0] = [str(B / 'research-environments-craft'), str(B / 'research-effects2'), str(B / 'tools-blender-craft')]
        import objlib, env_study                       # read-only use of the obelisk build's loader
        m, _, _ = env_study.merged(objlib.obj(src))
        m.setdefault('priorities', [0] * len(m['faces']))
        return m
    return o.decode_model(pathlib.Path(src).read_bytes(), preserve_layout=True)


def main(keys=None):
    for k, (label, kind, src, verdict) in SUBJECTS.items():
        if keys and k not in keys:
            continue
        m = load(kind, src)
        V = [(x, -y, z) for x, y, z in m['vertices']]          # y up
        rgb = [tuple(round(c, 4) for c in o.hsl_to_rgb(c)) for c in m['colors']]
        d = dict(key=k, label=label, verdict=verdict, real=verdict == 'REAL', V=V, F=[list(f) for f in m['faces']],
                 rgb=rgb, hsl=[o.hsl_split(c) for c in m['colors']], flat=[int(r == 1) for r in m['render_types']],
                 prio=list(m['priorities']), alpha=list(m['alpha']), tex=list(m['face_textures']))
        (OUT / f'{k}.json').write_text(json.dumps(d))
        print(f'{k:10s} V {len(V):5d} F {len(d["F"]):5d}  flat {sum(d["flat"]):4d}  {label}')


if __name__ == '__main__':
    main(sys.argv[1:])
