"""Client-shaded renders of worn helms on the standard male figure, with the Warhelm Stage 1 hero camera
(yaw 128, focal 1344 = '3x close', aim 182) and the native camera (focal 256, aim 110), plus front (yaw 0) and
rear-3/4 (yaw 1216) close views. Uses research-jagex-craft/equip_board.pose (craft_pose.exe), read-only.
P client_render.py key=path-labelled.bin|key=item:ID ...   -> work/client/<key>-{hero,front,rear,native}.png"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, pathlib, tempfile
TF = pathlib.Path(_AP.fix(r'<ROOT>'))
sys.path[:0] = [str(TF / 'studies/research-jagex-craft')]
sys.dont_write_bytecode = True
import equip_board as E

OUT = pathlib.Path(__file__).resolve().parent / 'work/client'; OUT.mkdir(parents=True, exist_ok=True)
pairs = [a.split('=', 1) for a in sys.argv[1:]]
entries = [s if s.startswith('item:') else f'model:{pathlib.Path(s).as_posix()}@head+hair+jaw' for _, s in pairs]
with tempfile.TemporaryDirectory() as t:
    t = pathlib.Path(t)
    shots = {'hero': (128, 1344, (236, 180), 182), 'front': (0, 1344, (236, 180), 182), 'rear': (1216, 1344, (236, 180), 182),
             'side': (512, 1344, (236, 180), 182), 'native': (128, 256, (112, 132), 110)}
    for name, (yaw, focal, cell, aim) in shots.items():
        ims = E.pose(entries, yaw, focal, cell, aim, t)
        for (k, _), im in zip(pairs, ims):
            im.save(OUT / f'{k}-{name}.png')
print('client renders ->', OUT)
