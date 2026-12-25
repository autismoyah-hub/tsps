"""The skin of the Weirmaw: rows of numbers, head at negative back. Everything is one piece by construction."""
import math
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h

BACK, BACK2, FLANK, FLANK2, UPPER = h(12,2,18), h(12,2,22), h(10,2,28), h(10,2,33), h(11,2,23)          # neighbours 5 steps apart, as on real hides
BELLY, LIP, LIP2 = h(8,2,43), h(7,2,52), h(7,2,45)
MAW, MAW2, RIB = h(0,4,14), h(0,4,8), h(1,3,24)
EYE, EYE2, SLIT, CLAW, FOOT = h(8,5,56), h(5,6,40), h(0,0,5), h(8,1,52), h(11,2,20)

def build(R):
    s = Skin(); s.glow('body', 0)
    C = lambda rows, lab: s.cut(rows, lab)
    # ---- the mouth, inside to outside. ridge, two above, corner, two below, keel
    I0 = C([(0,200,-124),(40,206,-130),(82,176,-138),(98,130,-140),(92,94,-166),(50,62,-188),(0,55,-188)], 'lip')
    L1 = C([(0,214,-138),(48,224,-146),(98,190,-152),(116,128,-148),(108,80,-186),(60,38,-212),(0,30,-208)], 'lip')
    B1 = C([(0,234,-118),(54,242,-122),(108,204,-126),(130,136,-120),(122,72,-150),(68,28,-176),(0,20,-174)], 'lip')
    B2 = C([(0,244,-90),(46,252,-92),(98,214,-94),(114,148,-92),(106,82,-108),(58,42,-126),(0,34,-128)], 'brow')
    # ---- the trunk: a knobbed back, a slack belly
    S1 = C([(0,276,-58),(40,264,-58),(96,226,-58),(116,162,-62),(106,94,-68),(56,46,-72),(0,36,-74)], 'chest')
    S2 = C([(0,296,-14),(38,274,-12),(94,224,-12),(114,160,-14),(104,92,-18),(54,42,-20),(0,34,-20)], 'chest')
    V  = C([(0,268,22),(34,252,22),(76,210,20),(92,154,18),(86,96,14),(46,48,12),(0,40,12)], 'loin')
    W  = C([(0,266,50),(34,244,52),(78,202,50),(96,150,48),(86,96,46),(44,56,44),(0,50,44)], 'loin')
    Q1 = C([(0,240,82),(34,220,82),(78,186,80),(98,142,80),(84,94,78),(42,62,76),(0,56,76)], 'pelvis')
    Q2 = C([(0,216,112),(30,196,112),(64,170,112),(80,136,112),(68,98,112),(36,72,110),(0,66,110)], 'pelvis')
    Z  = C([(0,176,142),(20,164,142),(42,146,144),(50,124,144),(42,100,144),(22,84,142),(0,80,142)], 'pelvis')
    X  = C([(0,142,184),(9,136,184),(17,124,186),(19,112,186),(15,98,186),(8,90,184),(0,88,184)], 'tail')
    s.part('lip'); s.between(I0, L1, [LIP, LIP, LIP, LIP2, LIP, LIP]); s.between(L1, B1, [LIP2, LIP2, LIP2, LIP2, LIP, LIP])
    s.part('body')
    s.between(B1, B2, [BACK, UPPER, UPPER, FLANK, LIP2, BELLY])
    s.between(B2, S1, [BACK, UPPER, FLANK, FLANK2, BELLY, BELLY], skip=(1,))
    s.between(S1, S2, [BACK, UPPER, FLANK, FLANK2, BELLY, BELLY], skip=(2, 3))
    s.between(S2, V, [BACK, UPPER, FLANK, FLANK2, BELLY, BELLY], skip=(2, 3))
    s.between(V, W, [BACK, UPPER, FLANK, FLANK, BELLY, BELLY])
    s.between(W, Q1, [BACK, UPPER, FLANK, FLANK2, BELLY, BELLY], skip=(2, 3))
    s.between(Q1, Q2, [BACK, UPPER, FLANK, FLANK2, BELLY, BELLY], skip=(2, 3))
    s.between(Q2, Z, [BACK, UPPER, FLANK, FLANK2, BELLY, BELLY]); s.between(Z, X, [BACK, UPPER, FLANK, FLANK, BELLY, BELLY])
    s.fan(X, (0,84,248), lambda i: BACK if i in (0, 1, 2, 11) else FLANK)
    # ---- the gorge: gill bars down both sides, dark above and below
    s.part('gorge')
    T0 = C([(0,190,-86),(36,190,-88),(74,164,-92),(88,130,-96),(80,96,-104),(44,70,-112),(0,64,-114)], 'gorge')
    T1 = C([(0,184,-66),(32,182,-68),(64,158,-72),(74,130,-76),(66,102,-82),(38,80,-88),(0,74,-90)], 'gorge')
    T2 = C([(0,180,-46),(30,176,-48),(60,154,-52),(70,128,-54),(62,104,-60),(34,84,-66),(0,80,-68)], 'gorge')
    T3 = C([(0,170,-16),(22,166,-16),(46,148,-18),(54,128,-20),(48,108,-24),(28,92,-28),(0,88,-30)], 'gorge')
    s.between(I0, T0, MAW); s.between(T0, T1, [MAW, RIB, RIB, RIB, RIB, MAW]); s.between(T1, T2, MAW2); s.between(T2, T3, [MAW2, RIB, RIB, RIB, RIB, MAW2]); s.fan(T3, (0,128,20), MAW2)
    # ---- eyes: a swelling of the brow each side, half shut, looking out and forward
    for q in (1, -1):
        s.part('eye', 'brow'); o = s.opening(q, [B2, S1], 1)
        a = s.pts([(q*60,256,-94), (q*94,226,-98), (q*98,232,-66), (q*62,264,-66)]); s.bridge(o, a, BACK2)
        e = s.pts([(q*76,236,-114), (q*72,256,-101), (q*77,259,-93), (q*95,248,-77), (q*99,234,-89), (q*94,231,-106)])          # the round of the eye; a heavy lid hides its upper half
        s.bridge(a, e, UPPER); m1, m2 = s.v(q*84,245,-101), s.v(q*88,246,-95); LID = BACK2
        s.tri(e[0], e[1], m1, LID); s.tri(e[1], e[2], m1, LID); s.tri(e[2], m2, m1, LID); s.tri(e[2], e[3], m2, LID)
        s.tri(e[0], m1, e[5], EYE); s.tri(m1, m2, e[5], SLIT); s.tri(m2, e[4], e[5], EYE); s.tri(m2, e[3], e[4], EYE)
    # ---- legs
    def foot(q, ankle, at, yaw, L, W_, H, lab):
        a0 = math.radians(q * yaw); P = lambda f, x, u: s.v(at[0]*q + (math.sin(a0)*f + math.cos(a0)*x), u, at[1] + (-math.cos(a0)*f + math.sin(a0)*x), label=lab)
        out = [(-.40*L, -.24*W_, 0), (.70*L, -W_, 2), (.46*L, -.46*W_, 1), (L, -.02*W_, 2), (.50*L, .46*W_, 1), (.84*L, W_, 2), (-.40*L, .24*W_, 0)]
        if q < 0: out = [(f, -x, k) for f, x, k in out]
        TIP = ()
        low = [P(f, x, 1) for f, x, _ in out]; mid = [P(f*(.86 if k == 1 else .56), x*(.86 if k == 1 else .56), H*(1. if k == 2 else .8 if k == 1 else .95)) for f, x, k in out]
        s.between(low, mid, lambda k: CLAW if k in (0, 1, 2, 3, 4, 5) and k in TIP else FOOT, both=False); s.bridge(ankle, mid, FOOT); s.fan(low, (at[0]*q, 1, at[1] - 6), FOOT)
    def leg(q, cuts, path, labs, ridge, sides, ft):
        s.part('leg', labs[0]); o = s.opening(q, cuts, 2, 2)
        col = lambda g, k: (BACK2 if k == 0 else FLANK) if g < 2 else (FLANK if k in (0, 1) else FLANK2) if g < 4 else FOOT
        r = s.limb([((q*x, u, b), rx, ry) for x, u, b, rx, ry in path], col, ridge=(q*ridge[0], *ridge[1:]), sides=sides, stagger=False, labels=labs, start=o, end=None, crest=.2, hollow=.1)
        foot(q, r[-1], *ft, labs[-1][:2] + '2')
    for q, n in ((1, 'L'), (-1, 'R')):
        F, H = [f'F{n}{i}' for i in range(3)], [f'H{n}{i}' for i in range(3)]
        leg(q, [S1, S2, V], [(122,168,-30,30,44), (150,150,-30,24,32), (175,108,-15,16,19), (176,82,-42,20,22), (170,36,-62,12,14)], [F[0], F[0], F[0], F[1], F[1]], (.5,.3,1), [7,6,5,5,4], ((170,-66), 20, 66, 48, 20))
        leg(q, [W, Q1, Q2], [(102,146,84,30,46), (134,152,72,28,34), (160,138,42,16,18), (156,98,68,17,20), (142,36,106,11,14)], [H[0], H[0], H[0], H[1], H[1]], (.5,1,0), [7,6,5,5,4], ((144,102), 28, 78, 54, 20))
    for a, d in (((48,224,-146),(0,-5,-6)), ((-48,224,-146),(4,4,0)), ((0,214,-138),(5,-3,4)), ((60,38,-212),(5,-7,-6)), ((-60,38,-212),(3,4,0)), ((0,30,-208),(6,-2,-4)), ((116,128,-148),(6,0,-8)), ((-116,128,-148),(-6,0,-8))):
        s.move(s._at[a], *d)
    from smooth import soften; soften(s, 46, .7, spare=('eye', 'gorge', 'lip'))          # not the lip: softened, it was called lumpy and caught 4 times in 5
    return s

def rig():
    from osrskit.rig import Rig
    R = Rig('weirmaw'); j = R.joint
    j('pelvis', None, (0,140,104)); j('loin', 'pelvis', (0,150,50)); j('chest', 'loin', (0,156,4)); j('gorge', 'chest', (0,130,-60)); j('tail', 'pelvis', (0,124,146))
    j('browU', 'chest', (0,136,-96)); j('browD', 'chest', (0,136,-96)); j('lipU', 'browU', (0,132,-112)); j('lipD', 'browD', (0,132,-112))
    L = []
    for q, n in ((1, 'L'), (-1, 'R')):
        F, H = [f'F{n}{i}' for i in range(3)], [f'H{n}{i}' for i in range(3)]
        j(F[0], 'chest', (q*112,168,-26)); j(F[1], F[0], (q*175,103,-20)); j(F[2], F[1], (q*170,30,-64))
        j(H[0], 'pelvis', (q*96,150,82)); j(H[1], H[0], (q*160,128,49)); j(H[2], H[1], (q*143,30,106))
        L += [(F, (q*170, 0, -74), None, 1), (H, (q*146, 0, 84), None, -1)]
    return R, L
