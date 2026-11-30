import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys
sys.path[:0]=[_AP.fix('<ROOT>/studies/research-armour-craft')]
import armlib as A
its=A.IL.items()
for i,d in its.items():
    n=(d.get('name') or '').lower()
    if any(k in n for k in ('masori assembler','dizana','ava\'s assembler','infernal cape','oathplate')):
        print(i,d['name'],d.get('model'),d.get('wear_offset'))
