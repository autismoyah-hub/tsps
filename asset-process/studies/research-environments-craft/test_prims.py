"""test_prims.py: export-fault test of every builder in osrs_arch.py and osrs_organic.py (pure Python, no Blender).
    P test_prims.py          -> prints one line per builder; exit 1 if any static builder has a fault
Faults (envprims.validate, on whole-unit-rounded positions = the exporter's weld): collapsed triangles, open edges,
winding flips, inside-out shells, unwelded duplicates, base not at 0."""
import collections, json, sys, pathlib
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import envprims as EP
import osrs_arch as A
try:
    import osrs_organic as O
except ImportError:
    O = None


def cases():
    yield 'arch.stepped_masonry_plinth', A.stepped_masonry_plinth(), True
    yield 'arch.stepped_masonry_plinth(cap)', A.stepped_masonry_plinth(cap=(14, 6), blocks=4), True
    yield 'arch._panel_box', A._panel_box(96, 96, 40), True
    yield 'arch.pillar_shaft', A.pillar_shaft(260, 29, 2), True
    yield 'arch.pointed_arch_pillar', A.pointed_arch_pillar(), True
    yield 'arch.pointed_arch_pillar(arch)', A.pointed_arch_pillar(arch=dict(span=256)), True
    yield 'arch.pointed_arch', A.pointed_arch(160, 0.9, 40, 60, 0), True
    yield 'arch.animated_fire_core', A.animated_fire_core()[0], False
    yield 'arch.floating_crystal_cluster', A.floating_crystal_cluster()[0], False
    yield 'arch.crystal_spire', A.crystal_spire((0, 0, 0), 60, 10), False
    if O:
        yield 'organic.faceted_rock_cluster', O.faceted_rock_cluster(), True
        yield 'organic.faceted_rock_cluster(shard)', O.faceted_rock_cluster(style='shard', seed=4), True
        yield 'organic.crystal_outcrop', O.crystal_outcrop(), False
        yield 'organic.gnarled_trunk', O.gnarled_trunk(), True
        yield 'organic.faceted_canopy_cluster', O.faceted_canopy_cluster(), False
        yield 'organic.canopy_tier', O.canopy_tier((0, 200, 0), 90, 40), False


def main():
    bad = 0
    rows = []
    for name, s, grounded in cases():
        v = EP.validate(s)
        V = np.array(s.v)
        ext = (V.max(0) - V.min(0)).round(0).tolist()
        fault = not v['ok'] or v['non_manifold'] or (grounded and v['base'] != 0)
        bad += bool(fault)
        rows.append(dict(name=name, **v, extent=ext, tags=dict(collections.Counter(s.tag))))
        print(f"{'FAULT' if fault else 'ok   '} {name:38s} tris {v['triangles']:5d} shells {v['shells']:2d} collapsed {v['collapsed']} "
              f"open {v['open_edges']} nonman {v['non_manifold']} flips {v['winding_flips']} inside-out {v['inside_out_shells']} "
              f"dup {v['unwelded_duplicates']} base {v['base']:.0f} ext {ext}")
    (HERE / 'data').mkdir(exist_ok=True)
    (HERE / 'data/test_prims.json').write_text(json.dumps(rows, indent=1))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
