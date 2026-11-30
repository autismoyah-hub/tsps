"""Per-boss semantic roles: Lab colour rules on the TRELLIS base colour, and the N4 Jagex HSL swatch of each role.
Swatches are taken from the owner-reviewed pure-Blender paint of the same boss (Ignithrax v3-N, Valkyrion G,
Charybdon v2), so the AI geometry is compared at the same palette.  UNTESTED.
swatch = (h, s, L_lo, L_hi): albedo lightness inside the role is mapped into [L_lo, L_hi] (3 levels), then top-light +-5."""
ROLES = {
 'valkyrion': dict(
   roles=['plate', 'steel', 'gold', 'bronze', 'cloth', 'glow', 'socket'],
   rules=[('glow',   dict(L=(58, 101), C=(38, 999), H=(40, 110))),
          ('gold',   dict(L=(30, 101), C=(14, 999), H=(35, 120))),
          ('bronze', dict(L=(14, 30),  C=(9, 999),  H=(35, 120))),
          ('cloth',  dict(C=(12, 999), H=(345, 35))),
          ('steel',  dict(L=(38, 101), C=(0, 12))),
          ('socket', dict(L=(0, 7))),
          ('plate',  dict())],
   swatch=dict(plate=(0, 0, 15, 24), steel=(0, 0, 44, 56), gold=(7, 5, 47, 59), bronze=(6, 4, 26, 34),
               cloth=(0, 6, 25, 36), glow=(7, 7, 80, 88), socket=(0, 5, 13, 15)),
   hot='glow', pale=('steel',), landmark=dict(head=('z>', 0.80), roles=('glow', 'gold'))),
 'ignithrax': dict(
   roles=['body', 'membrane', 'pale', 'glow', 'mouth'],
   rules=[('glow',     dict(L=(28, 101), C=(45, 999))),
          ('mouth',    dict(L=(10, 28), C=(40, 999))),
          ('pale',     dict(L=(30, 101), C=(0, 16))),
          ('membrane', dict(L=(5, 40), C=(7, 999), H=(345, 75))),
          ('body',     dict())],
   swatch=dict(body=(5, 0, 13, 20), membrane=(2, 3, 20, 27), pale=(5, 1, 64, 78), glow=(3, 7, 65, 72), mouth=(1, 2, 13, 15)),
   hot='glow', pale=('pale',), landmark=dict(head=('y<', 0.22), roles=('glow', 'mouth'))),
 'charybdon': dict(
   roles=['body', 'trim', 'pale', 'glow', 'ember'],
   rules=[('glow',  dict(L=(45, 101), C=(40, 999), H=(20, 100))),
          ('ember', dict(L=(15, 45), C=(35, 999), H=(10, 90))),
          ('trim',  dict(L=(16, 101), C=(9, 999), H=(35, 130))),
          ('pale',  dict(L=(45, 101), C=(0, 12))),
          ('body',  dict())],
   swatch=dict(body=(0, 0, 14, 24), trim=(5, 3, 30, 40), pale=(6, 1, 78, 86), glow=(5, 7, 70, 76), ember=(4, 7, 64, 70)),
   hot='glow', pale=('pale',), landmark=dict(head=('z>', 0.72), roles=('glow', 'ember', 'pale'))),
}
