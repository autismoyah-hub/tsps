"""crisp_finish_audit.py: diagnostic for the "matte / soft / inconsistent texturing" fault (research W3-B).

Measures a model (or a worn outfit) the way the revision-239 client draws it and places every number inside the
band of real Jagex plate sets (Torva, Oathplate, Justiciar, Inquisitor, Masori (f), Bandos, Crystal; data/census.json).
All bands are DESCRIPTIVE. Nothing here is a pass mark: a rule built from these numbers is UNTESTED until the owner
judges an asset made with it.

  python -I crisp_finish_audit.py --bin male-helm.bin@head+hair+jaw --bin male-platebody.bin@body+arms ... \
      [--item 26382 ...] [--ground] [--no-render] [--label NAME] [--json out.json]

--bin PATH@SLOTS  one of our worn models and the body kits it hides (lab slot spec)
--item ID         a real item (worn model, recolours, wear offset)
--ground          measure as a single-part ground / NPC model (no Model::combine weld; split normals survive)
--no-render       geometry and paint only (no client captures)
--intersections   also count triangle pairs from different shells that pass through each other at the same
                  priority (the painter-tearing defect found on the Eclipse Claymore hilt; real weapons measured: 0)

Four headline groups (the brief's four questions):
  1 crease   split-crease coverage on >= 35 deg edges as the client shades them (worn: equal coordinates are WELDED,
             so same-position split vertices count for nothing), flat-face share, bevel-strip share
  2 range    lit luma p05..p99 and p95 - p10 inside the subject, lit vs shadow saturation and hue shift
  3 noise    plate-interior paint noise: per-plate L s.d., coplanar small same-hue steps, isolated speckle faces,
             painted-light correlation (paint that copies the sun's Lambert term), main-field coherence, dark-dead area
  4 bevel    glint lines (thin bright lines) and seam lines in the lit and clay captures, convex / concave sharp edges
"""
import argparse
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from w3blib import *

PLATE_REFS = ['torva', 'oathplate', 'justiciar', 'inquisitor', 'masori', 'bandos', 'crystal']
HEAD = [  # group, key, source, direction to read ('+' more is crisper / '-' less is crisper / '' neutral)
    ('1 crease', 'sharp_hard_coverage', 'geometry', ''),
    ('1 crease', 'split_dups_raw', 'geometry', ''),
    ('1 crease', 'flat_face_share', 'geometry', ''),
    ('1 crease', 'bevel_strip_area_share', 'geometry', '+'),
    ('1 crease', 'bevel_strips_per_1000_faces', 'geometry', '+'),
    ('2 range', 'p05', 'lit', ''), ('2 range', 'p50', 'lit', ''), ('2 range', 'p95', 'lit', ''),
    ('2 range', 'dyn_p95_p10', 'lit', '+'),
    ('2 range', 'sat_lit', 'lit', ''), ('2 range', 'sat_shadow', 'lit', ''), ('2 range', 'hue_shift', 'lit', ''),
    ('3 noise', 'plate_L_sd', 'geometry', ''),
    ('3 noise', 'coplanar_small_step_len_share', 'geometry', '-'),
    ('3 noise', 'speckle_area_share', 'geometry', '-'),
    ('3 noise', 'paint_light_corr', 'geometry', '-'),
    ('3 noise', 'field_coherence', 'geometry', '+'),
    ('3 noise', 'dark_dead_share', 'geometry', '-'),
    ('4 bevel', 'glint_line_share', 'lit', '+'),
    ('4 bevel', 'seam_line_share', 'lit', ''),
    ('4 bevel', 'glint_line_share', 'clay', '+'),
    ('4 bevel', 'edge_share_16', 'lit', '+'),
    ('4 bevel', 'convex_sharp_len_share', 'geometry', ''),
    ('4 bevel', 'concave_sharp_len_share', 'geometry', '+'),
]


def bands():
    p = DATA / 'census.json'
    if not p.exists():
        return {}
    d = json.loads(p.read_text())['subjects']
    out = {}
    for _, key, src, _ in HEAD:
        vals = [d[k][src][key] for k in PLATE_REFS if k in d and src in d[k]]
        if vals:
            out[(src, key)] = (min(vals), float(np.median(vals)), max(vals))
    return out


def audit(bins=(), items=(), ground=False, render=True, label='subject'):
    parts = [bin_part(p) for p, _ in bins] + [q for i in items for q in item_parts(i)]
    rec = dict(label=label, weld=not ground, geometry=geometry_metrics(parts, weld=not ground))
    if render and not ground:
        ents = {mode: '+'.join([bin_entry(p, s, mode) for p, s in bins] + [real_entry(i, mode) for i in items])
                for mode in ('lit', 'clay', 'albedo')}
        for mode, e in ents.items():
            im = lab([e], light=light_mode(mode))[0]
            rec[mode] = image_metrics(im)
    return rec


def report(rec, bd=None):
    bd = bands() if bd is None else bd
    lines = [f"crisp_finish_audit: {rec['label']}  ({'worn, welded' if rec['weld'] else 'single part, not welded'})",
             'status: UNTESTED (descriptive bands from real plate sets; owner verdict is the only acceptance)', '']
    lines.append(f"{'group':9} {'source':8} {'measure':32} {'value':>9}   {'real plate sets min / median / max':>36}  note")
    flags = []
    for grp, key, src, way in HEAD:
        if src not in rec:
            continue
        v = rec[src][key]
        b = bd.get((src, key))
        note = ''
        if b:
            lo, med, hi = b
            if v < lo:
                note = 'BELOW all real sets'
            elif v > hi:
                note = 'ABOVE all real sets'
            if way == '+' and v < lo or way == '-' and v > hi:
                flags.append(f'{src}.{key}')
        bs = f'{b[0]:9.3f} {b[1]:9.3f} {b[2]:9.3f}' if b else ''
        lines.append(f'{grp:9} {src:8} {key:32} {v:9.3f}   {bs:>36}  {note}')
    if rec['weld'] and rec['geometry']['split_dups_raw']:
        lines.append('')
        lines.append(f"note: {rec['geometry']['split_dups_raw']} same-position split vertices are WELDED by Model::combine "
                     'when worn; they cannot make a hard edge on a player.')
    lines.append('')
    lines.append('measures on the matte side of EVERY real plate set: ' + (', '.join(flags) or 'none'))
    rec['flags_matte_side'] = flags
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--bin', action='append', default=[])
    ap.add_argument('--item', action='append', type=int, default=[])
    ap.add_argument('--ground', action='store_true')
    ap.add_argument('--no-render', action='store_true')
    ap.add_argument('--intersections', action='store_true')
    ap.add_argument('--label', default='subject')
    ap.add_argument('--json')
    a = ap.parse_args()
    bins = [(b.split('@')[0], b.split('@')[1] if '@' in b else 'weapon') for b in a.bin]
    rec = audit(bins, a.item, a.ground, not a.no_render, a.label)
    print(report(rec))
    if a.intersections:
        import defects as DF
        for p, _ in bins:
            r = DF.autopsy(bin_part(p), str(p))
            rec.setdefault('intersections', {})[str(p)] = dict(shells=r['shells'], pairs=r['intersecting_tri_pairs'],
                                                             same_priority=r['same_priority_intersections'])
            print(f"intersections  {Path(p).name}: shells {r['shells']}, intersecting pairs {r['intersecting_tri_pairs']} "
                  f"(same priority {r['same_priority_intersections']})" + ('  <- painter tearing risk' if r['same_priority_intersections'] else ''))
    if a.json:
        jdump(rec, a.json)


if __name__ == '__main__':
    main()
