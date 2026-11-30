"""census.py: Forensic Question 1 measurements (Hypotheses A-D) for every subject -> data/census.json.

Geometry/paint: the worn mesh as the client lights it (welded by Model::combine), head+body+legs of each set.
Images: three client passes at the Sitting-l camera (focal 2000, distance 984, aim 100, yaw 192, pitch 128, 650x480):
  lit    = as judged (player light 64/850, sun (-30,-50,-30))
  clay   = every face recoloured to HSL(0,0,70): shading from geometry + normals only
  albedo = ambient 128, contrast 400000: painted colour only, no light
"""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from w3blib import *

SUBJ = [('obsidian', 'Obsidian Eclipse Plate (ours)')] + [(k, v[0]) for k, v in REAL_SETS.items()]


def parts_of(key):
    if key == 'obsidian':
        return [bin_part(p) for p, _ in obs_pieces()]
    return [p for i in REAL_SETS[key][1] for p in item_parts(i)]


PAIRED = {  # the gloves and boots the reshoot (and endgame players) wear with each set; same pair across sets
    'torva': [22981, 13239], 'oathplate': [22981, 31088], 'justiciar': [22981, 13239], 'inquisitor': [22981, 13239],
    'masori': [26235, 13237], 'virtus': [19544, 13235], 'bandos': [22981, 13239], 'crystal': [26235, 13237],
    'ancestral': [19544, 13235]}


def entry(key, mode):
    """the full five-slot outfit the owner saw (helm, body, legs + hands, feet)."""
    if key == 'obsidian':
        return '+'.join(bin_entry(p, s, mode) for p, s in obs_pieces(slots=list(OBS_SPEC)))
    return '+'.join(real_entry(i, mode) for i in REAL_SETS[key][1] + PAIRED[key])


def items_header(key):
    if key == 'obsidian':
        return dict(note='worn models carry no ambient/contrast; ground defs in item-pack')
    return {str(i): dict(ambient=IL.items()[i].get('ambient'), contrast=IL.items()[i].get('contrast'))
            for i in REAL_SETS[key][1]}


def main():
    out = dict(camera=dict(focal=2000, dist=984, aim=100, yaw=192, pitch=128, size=[650, 480], seq=808),
               subjects={}, weapons={})
    imgs = {mode: lab([entry(k, mode) for k, _ in SUBJ], light=light_mode(mode)) for mode in ('lit', 'clay', 'albedo')}
    for j, (k, label) in enumerate(SUBJ):
        rec = dict(label=label, geometry=geometry_metrics(parts_of(k)), header=items_header(k))
        for mode in imgs:
            rec[mode] = image_metrics(imgs[mode][j])
        out['subjects'][k] = rec
        print(k, 'lit dyn', round(rec['lit']['dyn_p95_p10'], 1), 'clay dyn', round(rec['clay']['dyn_p95_p10'], 1),
              'edge16', round(rec['lit']['edge_share_16'], 3), flush=True)
    # weapons, shields and the pet/boss: worn (welded) and ground/NPC (single part, splits survive)
    W = {k: (lbl, item_parts(i), [OC.decode_model(raw_bytes(IL.items()[i]['model']))]) for k, (lbl, i) in REAL_WEAPONS.items()}
    W['claymore'] = ('Eclipse Claymore (ours)', [bin_part(ARS / 'male-claymore.bin')], [bin_part(ARS / 'ground-claymore.bin')])
    W['aegis'] = ('Eclipse Aegis (ours)', [bin_part(ARS / 'male-aegis.bin')], [bin_part(ARS / 'ground-aegis.bin')])
    W['kragox'] = ('Kragox [Strong] (ours, NPC)', None, [bin_part(KRAGOX)])
    for k, (lbl, worn, ground) in W.items():
        rec = dict(label=lbl, ground_or_npc=geometry_metrics(ground, weld=False))
        if worn:
            rec['worn'] = geometry_metrics(worn, weld=True)
        if k in REAL_WEAPONS:
            d = IL.items()[REAL_WEAPONS[k][1]]
            rec['header'] = dict(ambient=d.get('ambient'), contrast=d.get('contrast'))
        out['weapons'][k] = rec
        print(k, 'dups', rec['ground_or_npc']['split_dups_raw'], 'flat', round(rec['ground_or_npc']['flat_face_share'], 3),
              'hardcov', round(rec['ground_or_npc']['sharp_hard_coverage'], 3), flush=True)
    jdump(out, DATA / 'census.json')
    for mode in imgs:
        for j, (k, _) in enumerate(SUBJ):
            imgs[mode][j].save(WORK / f'census-{k}-{mode}.png')


if __name__ == '__main__':
    main()
