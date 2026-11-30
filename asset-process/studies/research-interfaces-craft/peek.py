import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys
sys.path.insert(0, _AP.fix(r'<ROOT>/studies/research-interfaces'))
import ifref as R
for g in map(int, sys.argv[1:]):
    S = R.real_scene(g)
    print('=====', g, R.if_name(g), 'panel', S.panel_rect())
    for i in S.drawable():
        w, p = S.byid[i], S.lay[i]
        k = w['kind']
        d = {3: lambda: f"rect {w['colors'][0]:06x} filled={w['filled']} tr={w['transparency']}",
             4: lambda: f"text f{w['font']} {w['colors'][0]:06x} sh={w['text_shadow']} al={w['text_alignment']} lh={w['line_height']} {w['text'][:40]!r}",
             5: lambda: f"spr {w['sprites'][0]} tile={w['sprite_tiling']} tr={w['transparency']} fl={w['flip_h']}{w['flip_v']} item={w.get('item',-1)}",
             6: lambda: f"model {w['models'][0]}", 9: lambda: f"line {w['colors'][0]:06x} w{w['line_width']}"}.get(k, lambda: f'kind{k}')()
        print(f"  {i&0xffff:4d} par={(p['parent'] or 0)&0xffff:4d} abs={p['abs']} size={p['size']} {d}")
