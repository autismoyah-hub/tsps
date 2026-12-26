"""install.py DIR: puts a built world (server/ + merge/ + the plugin) into the throwaway server. Files are overwritten, none is taken away."""
import json, shutil, sys
from pathlib import Path
W = Path('E:/unified-scratch/area/holdfast/w'); S = W / 'tsps/server'; H = Path('D:/work/_area/holdfast/world')
D = json.loads((W / 'base-defs.json').read_text()); D.setdefault('assets', []); I = json.loads((W / 'base-items.json').read_text())
for d in map(Path, sys.argv[1:]):
    shutil.copytree(d / 'server', S, dirs_exist_ok=True); m = d / 'merge'; D['assets'] += json.loads((m / 'custom-definitions.json').read_text(encoding='utf8'))['assets']; I += json.loads((m / 'custom-items.json').read_text(encoding='utf8')) if (m / 'custom-items.json').exists() else []
shutil.copy(H / 'Holdfast.plugin.js', S / 'plugins/world/Holdfast.plugin.js'); (S / 'data/definitions/custom-definitions.json').write_text(json.dumps(D)); (S / 'data/definitions/custom-items.json').write_text(json.dumps(I)); print(len(D['assets']), 'assets', len(I), 'items')
