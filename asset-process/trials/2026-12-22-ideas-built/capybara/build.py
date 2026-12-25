"""Giant capybara: two tiles, one brown. A barrel that is not round: a flat flank, a keel, the hip and the shoulder stand out; four short paws by `leg`."""
import sys; sys.path.insert(0, '.')
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
import rig as RIG
A, B, C = h(5,3,30), h(6,3,38), h(5,3,24); D, D2, K = h(5,2,17), h(5,2,13), h(0,0,4)          # hide, its paler under side, its darker back; feet and nose
s = Skin(); s.glow('body', 0)
LEAN = ((7,3,-6,-3,5,5), (-5,2,7,1,-6,-5), (5,-3,-7,4,6,3), (-7,-4,5,6,-4,-6)); N = [0]
def cut(z, P, lab, k=1.): N[0] += 1; return s.cut([(x, u, z + k * d) for (x, u), d in zip(P, LEAN[N[0] % 4])], lab)          # no cut stands square: a real skin has no hoops
s.part('body')
T = [cut(-66,[(0,134),(17,129),(32,103),(31,70),(13,55),(0,53)],'chest'), cut(-33,[(0,139),(22,133),(42,108),(37,72),(15,53),(0,50)],'chest'), cut(-2,[(0,137),(17,132),(34,111),(38,75),(18,50),(0,48)],'chest'), cut(28,[(0,143),(21,138),(40,113),(43,76),(21,50),(0,48)],'loin'),
     cut(55,[(0,145),(29,139),(46,113),(38,75),(14,53),(0,52)],'pelvis'), cut(93,[(0,133),(25,127),(37,106),(33,78),(13,64),(0,62)],'pelvis'), cut(109,[(0,110),(14,107),(21,95),(17,80),(7,71),(0,71)],'pelvis')]
hide = [A, A, A, A, B]
s.between(T[0], T[1], [C, A, A, A, B], skip=(2,3)); s.between(T[1], T[2], [C, A, A, B, B]); s.between(T[2], T[3], [C, A, A, B, B]); s.between(T[3], T[4], [C, A, A, B, B]); s.between(T[4], T[5], [C, A, A, A, B], skip=(2,3)); s.between(T[5], T[6], [C, A, A, A, B]); s.fan(T[6], (0,92,116), A)
CR, CH, MU, LIP, MO, LID, IN, CN = h(5,3,28), h(5,3,31), h(5,3,22), h(5,3,34), h(3,3,12), h(5,2,13), h(4,3,33), h(5,3,36)          # crown, cheek, muzzle, upper lip, mouth, lids, inside of the ear, chin
s.part('head')
H = [cut(z, P, 'head', .2) for z, P in ((-84,[(0,142),(16,138),(27,122),(29,102),(24,83),(0,79)]), (-100,[(0,146),(15,143),(24,127),(27,105),(22,84),(0,81)]), (-112,[(0,145),(19.5,142),(20,131),(25,106),(19,86),(0,83)]), (-124,[(0,140),(16,137),(16.2,127),(21,107),(17,88),(0,84)]), (-139,[(0,132),(10,129),(14,119),(17,106),(15.5,90),(0,86)]), (-151,[(0,129),(11.5,126),(16,117),(18,105),(15,90),(0,88)]), (-158,[(0,124),(9,122),(12.5,114),(14,103),(11,91),(0,91)]))]
s.between(T[0], H[0], [C, A, A, A, B]); s.between(H[0], H[1], [CR, A, A, CH, MO]); s.between(H[1], H[2], [CR, A, CH, CH, MO]); s.between(H[2], H[3], [CR, A, CH, CH, MO], skip=(1,)); s.between(H[3], H[4], [CR, A, A, LIP, MO]); s.between(H[4], H[5], [MU, A, A, LIP, MO]); s.between(H[5], H[6], [MU, MU, A, LIP, MO]); s.fan(H[6], (0,108,-161), MU)
s.part('jaw'); J = [cut(z, P, 'jaw', .1) for z, P in ((-93,[(0,81),(19,82),(20,75),(11,67),(0,66)]), (-122,[(0,82),(14,83.5),(15,77),(8,71),(0,70)]), (-146,[(0,86),(10,87),(11,82),(6,77),(0,76)]))]; s.fan(J[0][::-1], (0,72,-84), B); s.between(J[0], J[1], [MO, A, CN, B]); s.between(J[1], J[2], [MO, CN, CN, B]); s.fan(J[2], (0,83,-153), CN)
for q, N in ((1,'L'),(-1,'R')):
    s.part('eye','head'); o = s.opening(q, [H[2], H[3]], 1); e = s.pts([(q*18.2,138.6,-112.6),(q*15.6,133.6,-122),(q*16.2,131.8,-122),(q*19.4,133,-113.5)], 'head'); s.bridge(o, e, A); s.quad(*e, K); s.decal([(q*19.6,133.6,-113),(q*16.6,131.6,-122.6),(q*18,129.4,-119),(q*20.4,131,-113)], h(6,3,41), (q,-.1,-.3), lift=.9); s.decal([(q*18.6,140.6,-112),(q*15.4,135.4,-122.6),(q*15.2,134,-122.4),(q*18.6,138.4,-112.4)], LID, (q,.4,-.3), lift=1)
    s.part('ear','ear'+N); s.limb([((q*15,138,-93),6,4.5),((q*20,147,-91),7.5,3.5),((q*21,152,-90),5.5,2)], lambda i, k: IN if k in (0,1) and i < 2 else D, ridge=(q*.5,0,-1), sides=5, stagger=False)
    s.part('nose','head'); s.decal([(q*3.6,120.5,-158.4),(q*7.6,119,-157),(q*5,115.4,-159.6)], K, (q*.35,.25,-1), lift=1)
    s.part('tooth','head'); s.decal([(0,92,-159),(q*4.5,92,-159),(q*4,86,-158),(0,86,-158)], h(8,2,70), (0,0,-1), lift=1)
    for a, cuts, hind in (('F',[T[0],T[1]],False),('H',[T[4],T[5]],True)):
        x, z = RIG.X[a]; s.part('leg',f'{a}{N}0'); s.leg('paw', (q*(x+1),62 if hind else 58,z-(3 if hind else 0)), (q*x,0,z), start=s.opening(q, cuts, 2, 2), hind=hind, thick=1.75, col=A, back=C, foot=h(5,3,23), sole=h(5,2,13), toes=(-14,0,14), labels=(f'{a}{N}0',f'{a}{N}1',f'{a}{N}2'))
print('knit', s.knit(('body',), 1.2))
R = RIG.rig()
if __name__ == '__main__': R.pins(s); m = s.finish(R.numbers()); m.save('model.bin'); print(len(s.F))
