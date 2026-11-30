"""table.py: print the census as a fixed-width table (data/census.json)."""
import json, sys
d = json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'data/census.json'))
H = ['Lp10', 'Lp50', 'Lp95', 'Ldyn', 'Le16', 'Lsat', 'Cdyn', 'Ce8', 'Ce16', 'Cgrad', 'Ae8', 'Ae16', 'Adyn', 'bend', 'dih',
     'sh35', 'cols', 'coplL', 'spk', 'pSD', 'pbSD']
print('%-11s' % '', ' '.join('%6s' % h for h in H))
for k, r in d['subjects'].items():
    g, L, C, A = r['geometry'], r['lit'], r['clay'], r['albedo']
    v = [L['p10'], L['p50'], L['p95'], L['dyn_p95_p10'], L['edge_share_16'], L['sat_lit'], C['dyn_p95_p10'], C['edge_share_8'],
         C['edge_share_16'], C['grad_mean'], A['edge_share_8'], A['edge_share_16'], A['dyn_p95_p10'], g['normal_bend_mean'],
         g['dihedral_median'], g['sharp35_len_share'], g['colours'], g['coplanar_mean_dL'], g['speckle_area_share'],
         g['plate_L_sd'], g['plate_bright_sd']]
    print('%-11s' % k, ' '.join('%6.2f' % x for x in v))
