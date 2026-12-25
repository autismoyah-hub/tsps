"""Pelagios, step 2: joints, hand-made thin parts, clips. Quick: shape.py has made low.pkl."""
import math, numpy as np
from osrskit.sculptmesh import Sculpt
from osrskit.sculpt import Skin
from osrskit.rig import Rig, gait, key
from osrskit.colour import hsl as h
S = Sculpt.load('low.pkl').planes(28)          # a few decided planes instead of a scatter of facets

# ---------------------------------------------------------------- joints
R = Rig('pelagios'); J = R.joint
J('hip', None, (0,300,115)); J('loin', 'hip', (0,330,40)); J('chest', 'loin', (0,335,-50)); J('neck', 'chest', (0,325,-185)); J('head', 'neck', (0,330,-240)); J('jaw', 'head', (0,290,-262))
J('tail1', 'hip', (0,250,190)); J('tail2', 'tail1', (-15,165,250)); J('tail3', 'tail2', (-70,102,310))
B = {'hip': [((-70,300,120),(70,300,120),95), ((0,300,170),(0,360,150),80)], 'loin': [((0,330,50),(0,350,30),110)], 'chest': [((-70,340,-90),(70,340,-90),110), ((0,420,-90),(0,440,-20),90)],
     'neck': [((0,320,-195),(0,325,-225),62)], 'head': [((0,345,-262),(0,345,-340),50), ((-60,390,-300),(60,390,-300),28)], 'jaw': [((0,264,-255),(0,258,-330),30)],
     'tail1': [((0,240,200),(-8,190,235),55)], 'tail2': [((-20,155,262),(-55,112,300),36)], 'tail3': [((-75,98,320),(-120,90,385),26)]}
legs = []
for q, n in ((1, 'L'), (-1, 'R')):
    f, b = [f'F{n}{i}' for i in range(3)], [f'H{n}{i}' for i in range(3)]
    J(f[0], 'chest', (q*160,300,-115)); J(f[1], f[0], (q*232,188,-150)); J(f[2], f[1], (q*195,68,-207)); J(b[0], 'hip', (q*100,265,125)); J(b[1], b[0], (q*165,160,85)); J(b[2], b[1], (q*175,62,140))
    J('lure' + n, 'head', (q*62,392,-318))
    B[f[0]] = [((q*175,285,-118),(q*232,205,-145),62)]; B[f[1]] = [((q*230,175,-155),(q*200,85,-200),50)]; B[f[2]] = [((q*195,45,-210),(q*195,10,-212),46)]
    B[b[0]] = [((q*110,245,125),(q*150,180,95),62)]; B[b[1]] = [((q*168,140,95),(q*175,80,132),44)]; B[b[2]] = [((q*180,45,140),(q*200,8,95),44)]
    B['lure' + n] = [((q*72,402,-338),(q*92,372,-369),16)]
    legs += [(f, (q*195,0,-212), None, 1), (b, (q*195,0,105), None, -1)]
S.bind(R, B)
def follow(p): return S.joint[int(np.linalg.norm(S.v - np.array(p, float), axis=1).argmin())]

# ---------------------------------------------------------------- thin parts by hand, at the roots and tips the sculpt had
s = Skin(); IV, IV2, CR, CR2, DK = h(8,2,78), h(8,2,58), h(0,6,28), h(63,6,18), h(35,3,4); GL, GL2, GL3 = h(7,7,74), h(6,7,62), h(4,7,46)
s.part('teeth', 'head'); up = [(-40,316,-286), (-29,314,-311), (-13,313,-329), (0,314,-334), (13,313,-329), (29,314,-311), (40,316,-286)]
s.teeth(up, [(x*.004, -1, -.12) for x, _, _ in up], [11,15,13,24,15,12,12,15,24,13,15,11], IV, .3, IV2)
s.part('teeth', 'jaw'); lo = [(-41,276,-292), (-30,269,-312), (-14,264,-329), (0,262,-335), (14,264,-329), (30,269,-312), (41,276,-292)]
s.teeth(lo, [(x*.004, 1, -.12) for x, _, _ in lo], [11,18,27,13,10,10,13,27,18,11], IV, .32, IV2)
for q, n in ((1, 'L'), (-1, 'R')):
    s.part('spike', 'jaw')
    for p, d, l in (((74,262,-236),(1,-.12,.25),32), ((74,286,-240),(1,.12,.1),20), ((66,248,-256),(.75,-.7,0),25), ((52,250,-287),(.45,-.9,-.1),20)): s.teeth([(q*(p[0]-2), p[1], p[2]-3), (q*(p[0]+2), p[1], p[2]+3)], (q*d[0], d[1], d[2]), [l], IV, .34, IV2, spread=9)
    # eye: a slanted almond standing just proud of its dark socket, bright above, deep below
    s.part('eye', 'head'); o = lambda x, u, b: s.v(q*(x+2), u, b-3)
    i, t, e, b_ = o(23,327,-321), o(35,343,-312), o(52,345,-297), o(39,329,-307); s.tri(i, t, b_, GL); s.tri(t, e, b_, GL2)
    # lure: a drop of light
    s.part('lure', 'lure' + n); c = (q*92, 0, -369); r = [s.ring((c[0], u, c[2]), w, w, 5) for u, w in ((348,6), (331,12), (318,10))]; s.tube(r, [GL3, GL], close=None); s.fan(r[0], (c[0], 358, c[2]), h(33,3,14)); s.fan(r[2], (c[0], 308, c[2]), GL2)
    # coral: one stem, unequal branches
    for root, stem, tips in (((148,378,-88),(163,428,-92),[(178,488,-70),(133,470,-122),(184,452,-150),(158,446,-22),(198,424,-52)]), ((236,172,-172),(262,206,-172),[(288,282,-142),(296,238,-226),(300,214,-112),(270,160,-222)])):
        m = lambda p: (q*p[0], p[1], p[2]); s.part('coral', follow(m(root))); s.bar([m(root), m(stem)], 13, CR2, 5, 11)
        for k, t in enumerate(tips):
            a = np.array(stem, float); z = np.array(t, float); mid = a*.5 + z*.5 + np.array([5, 7 if t[1] > stem[1] else -4, 0]); s.bar([m(a - (0,6,0)), m(mid), m(z)], 8.5, [CR2, CR], 4, 5.5)
    # claws, dark horn: three on each hand, two on each foot
    low = S.v[:, 1] < 26; CL, CL2 = h(8,2,26), h(8,2,14)
    for jn, dirs in (('F'+n+'2', ((-.5,-.35,-1),(.05,-.35,-1),(.6,-.35,-.9))), ('H'+n+'2', ((-.3,-.25,-1),(.45,-.25,-1)))):
        P = S.v[(np.array(S.joint) == jn) & low]; s.part('claw', jn)
        for d in dirs:
            d = np.array((q*d[0], d[1], d[2])); g = P[(P @ d).argmax()]; s.teeth([(g[0]-6, max(10, g[1]), g[2]+4), (g[0]+6, max(10, g[1]), g[2]+4)], d, [26], CL, .42, CL2, sink=10, spread=9)
    # barnacles
    for p, f, r_, h_ in (((205,350,-120),(1,.2,-.6),23,17), ((190,322,-150),(.6,-.1,-1),17,13), ((214,318,-105),(1,0,-.2),15,11), ((160,400,-140),(.4,.7,-.7),16,12), ((222,128,-225),(.2,.2,-1),17,13), ((240,152,-205),(.6,.2,-.8),14,11), ((205,150,-218),(-.1,.3,-1),12,9)):
        c, w = S.at((q*p[0], p[1], p[2]), (q*f[0], f[1], f[2])); s.part('cup', follow(c)); s.cup(c, w, r_, h_, [h(8,2,56), h(7,2,44)], h(34,3,5), rim=h(8,2,70))
s.shadow(270, 330, -20)
# ---------------------------------------------------------------- paint: dark sockets, ribs of the fin
D = S.names.index('hide'); Fn = S.names.index('fin')
for i in S.pick(lambda c, N, m: m == 'hide' and abs(abs(c[0]) - 37) < 24 and 318 < c[1] < 352 and c[2] < -285): S.tone[i] = 0
for i in S.pick(lambda c, N, m: m == 'fin'):
    c = S.v[S.f[i]].mean(0); w = (c[2] - .55 * (c[1] - 440)) / 46 % 1; S.tone[i] = 0 if w < .34 else 2 if w > .72 else 1          # ribs lean back
m = S.finish(R, s)
m.even(3, hold=[(34, 3, 5)])          # chosen by eye, 22 December: before-after.png
R.soften(m, 3); m.save('model.bin'); print({k: v for k, v in m.facts().items() if k in ('tris','verts','open_edges','height','width','length','colours')}, s.counts())
exec(open('clips.py').read())
