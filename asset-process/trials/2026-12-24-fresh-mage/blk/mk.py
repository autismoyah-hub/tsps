import json, shutil
for name, donors in {'wax': (21018, 26243, 26245), 'moth': (21018, 21021, 26245), 'bloom': (21018, 6916, 6924)}.items():
    import os; os.makedirs(name, exist_ok=True); shutil.copy(name + '.py', name + '/build.py')
    j = {"name": name, "kind": "gear", "build": "build.py", "pieces": {p: {"donor": d, "male": f"{p}-m.bin", "female": f"{p}-f.bin", "inventory": f"{p}-i.bin"} for p, d in zip(('head', 'body', 'legs'), donors)},
         "wear": {"hands": 7462, "feet": 6920}, "style": "magic",
         "peers": {"Ancestral": [21018, 21021, 21024], "Virtus": [26241, 26243, 26245], "Infinity": [6918, 6916, 6924], "Ahrim": [4708, 4712, 4714]}}
    json.dump(j, open(name + '/asset.json', 'w'), indent=1)
