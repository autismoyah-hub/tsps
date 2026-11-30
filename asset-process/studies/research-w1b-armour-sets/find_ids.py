"""find_ids.py KEYWORD [KEYWORD..]: list real items whose name contains any keyword (read-only, via armlib's item list)."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys
sys.path[:0] = [_AP.fix('<ROOT>/studies/research-armour-craft')]
import armlib as A

keys = [k.lower() for k in sys.argv[1:]]
for i, d in sorted(A.IL.items().items()):
    n = (d.get('name') or '').lower()
    if any(k in n for k in keys) and d.get('wear_models') and d.get('wear_models')[0][0] != -1:
        print(i, d['name'], 'wear', d.get('wear_positions'), 'model', d.get('model'))
