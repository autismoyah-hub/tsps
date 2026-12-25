import json
P = {'blk-s1': (3, 60), 'blk-s2': (2, 50), 'blk-s3': (4, 40), 'fin-s11': (4, 40), 'fin-s12': (4, 55), 'fin-s13': (3, 55), 'fin-s14': (4, 55), 'fin-s15': (4, 50),
     'ctl-s11': (4, 50), 'ctl-s12': (2, 55), 'ctl-s13': (3, 65), 'ctl-s14': (4, 55), 'ctl-s15': (4, 55)}
for f, (p, s) in P.items():
    k = json.load(open(f'{f}.key.json')); n = lambda t: t.split('] ')[-1]
    print(f"| {f} | {n(k['places'][k['ours'] - 1])} at {k['ours']} | {p}: {n(k['places'][p - 1])} | {s} | {'CAUGHT' if p == k['ours'] else 'no'} | {', '.join(n(x) for i, x in enumerate(k['places']) if i + 1 != k['ours'])} |")
