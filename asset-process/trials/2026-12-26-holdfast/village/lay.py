"""lay.py: writes ensemble.json. SW tile 0,0; rot 0 faces south, 1 west, 2 north, 3 east"""
import json, sys
B = json.load(open('D:/work/_area/things/holdfast/best.json')); P = []
def own(n, x, y, r=0): P.append(dict(use=B[n], at=[x, y], rot=r))
def g(i, x, y, r=0, s=10): P.append(dict(use=i, at=[x, y], rot=r, shape=s))
# three houses, backs to the wind; the third is cut by the edge
own('house', 7, 11, 3); own('house', 8, 3, 3); own('house', 12, 20, 0)
# the boat and what belongs to the fish: one crowd in the lee
own('shed', 17, 4, 1); own('rack', 20, 11, 3); own('rack', 20, 5, 3); own('rack', 18, 13, 3); own('table', 19, 2, 0)
own('mill', 0, 13, 3); own('lamp', 13, 11, 3); own('lamp', 13, 3, 3); own('lamp', 16, 11, 3); own('chair', 12, 15, 3); own('chair', 18, 1, 2)
# the windbreak: old dry stone, broken twice
for y in (0, 1, 2, 3, 6, 7, 8, 9, 10, 13): g(979, 5, y, 0, 0)
g(5567, 5, 4, 0, 0); g(5568, 5, 5, 0, 0)
for x, y in ((4, 11), (3, 12)): g(979, x, y, 1, 9)
for x in (-3, -2, -1, 0, 1, 2): g(979, x, 12, 1, 0)
for x in (5, 6, 7, 8): g(979, x, 18, 1, 0)
for y in (14, 15, 16, 17): g(979, 4, y, 2, 0)
for y in (0, 1): g(979, 17, y - 1, 2, 0)
# rock and what lies about
for i, x, y, r in ((21639, 1, 3, 0), (21641, 2, 5, 1), (21642, 0, 6, 2), (21640, 3, 19, 0), (21639, 1, 20, 1), (21642, 22, 17, 0), (21641, 21, 19, 2), (21640, 22, 1, 1)): g(i, x, y, r)
for i, x, y, r in ((21643, 2, 2, 0), (21644, 3, 6, 1), (21645, 1, 8, 2), (21646, 2, 17, 0), (21647, 20, 16, 1), (21648, 21, 14, 0), (21643, 10, 9, 2), (21645, 16, 2, 3), (21646, 6, 9, 1), (21644, 18, 19, 0), (21648, 4, 21, 1), (21643, 22, 7, 1)): g(i, x, y, r, 22)
for i, x, y, r in ((27523, 19, 8, 0), (27523, 19, 7, 1), (362, 19, 4, 0), (362, 19, 5, 1), (27523, 20, 10, 2), (362, 13, 7, 0), (27521, 12, 10, 1), (14174, 21, 9, 0)): g(i, x, y, r)
T = (560, 561, 559)
for k, (x, y) in enumerate(((0, 1), (2, 9), (1, 18), (6, 1), (7, 1), (6, 16), (10, 18), (11, 9), (18, 17), (17, 16), (19, 20), (13, 0), (10, 1), (3, 15), (16, 20), (6, 20), (8, 20), (9, 19))): g(T[k % 3], x, y, k % 4, 22)
json.dump(dict(name='Holdfast, the lee side', kind='village', room=[26, 22], land='land.py', pieces=P, actors=[dict(use=B['islander'], at=[18, 11], angle=1300)], players=[], look_at=[14, 10]), open('D:/work/_area/things/holdfast/ensemble.json', 'w'), indent=0)
