"""selftest_osrs_ui.py: osrs_ui refuses what uicheck would FAIL. Prints one line per case."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys
sys.path.insert(0, _AP.fix(r'<ROOT>/studies/research-interfaces-craft'))
from osrs_ui import *  # noqa

CASES = [
    ('off-palette colour (the brief\'s "parchment" c8aa64)', lambda: Label('Claim', 'p12', 0xc8aa64)),
    ('non-standard font', lambda: Label('Claim', 'p14')),
    ('label wider than its button', lambda: _build(Window('T', 200, 120, body=Fixed(
        Button('Bank all of the loot now', w=60), 60, 25)))),
    ('stack overflow (children taller than the window body)', lambda: _build(Window('T', 200, 120, body=VStack(
        [Button('A'), Button('B'), Button('C'), Button('D')], gap=6)))),
    ('items beyond the grid', lambda: ItemGrid(2, 1, items=[995, 560, 565])),
    ('slot pitch below 36x32 (overlapping slots)', lambda: ItemGrid(3, 2, pitch=(30, 32))),
    ('title colliding with the close button', lambda: Window('A very long title for a narrow window', 160, 100)),
    ('window larger than the modal', lambda: Window('T', 600, 300)),
    ('overlapping absolute items', lambda: _build(Window('T', 300, 200, body=Place(
        [(0, 0, 100, 30, Button('A', w=100)), (50, 10, 100, 30, Button('B', w=100))])))),
    ('valid chest-like window (should build)', lambda: _build(Window('Eclipse Sanctum', 260, 220, body=VStack(
        [ItemGrid(5, 2, items=[995]), Spacer(flex=1), HStack([IconButton('bin'), Spacer(flex=1),
                                                             IconButton('coins'), IconButton('sack')], layer=False)])))),
]


def _build(root=None):
    ui = Interface()
    ui.root = root
    return ui.build()


for name, fn in CASES:
    try:
        r = fn()
        print(f'BUILT   | {name}' + (f' ({len(r)} components)' if isinstance(r, list) else ''))
    except Exception as e:
        print(f'REFUSED | {name}: {type(e).__name__}: {e}')
