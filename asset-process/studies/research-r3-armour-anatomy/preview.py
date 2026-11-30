"""preview.py: quick client look (craft_pose via research-jagex-craft/equip_board.pose, read-only import)."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, pathlib, tempfile
sys.path.insert(0, _AP.fix('<ROOT>/studies/research-jagex-craft'))
import equip_board as E
from PIL import Image
H = pathlib.Path(__file__).resolve().parent
PROOF = f"model:{(H/'proof/proof-worn.bin').as_posix()}@head+hair+jaw"
WAR = _AP.fix("model:<ROOT>/render/equip-eclipse-warhelm-final/male-worn.bin@head+hair+jaw")
ents = [WAR, PROOF, "item:26382", "item:22326"]
with tempfile.TemporaryDirectory(dir=H / 'work') as t:
    t = pathlib.Path(t)
    rows = [E.pose(ents, yaw, 3400, (236, 200), 186, t) for yaw in (0, 192, 512, 1216)]
o = Image.new('RGB', (236 * 4, 200 * 4))
for i, r in enumerate(rows):
    for j, im in enumerate(r):
        o.paste(im, (j * 236, i * 200))
o.save(H / 'work/t/preview.png')
