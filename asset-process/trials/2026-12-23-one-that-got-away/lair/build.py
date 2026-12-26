"""The inn. python osrs.py run build.py   writes pieces/ and ensemble.json"""
import shutil, runpy, os, json
from parts import *
os.chdir(HERE); shutil.rmtree('pieces', ignore_errors=True); L = Lair(ROOM, ground, light=(15, 25)); FLAT = dict(ambient=20, contrast=25); WOOD = dict(ambient=10, contrast=25)
from osrskit.sculpt import Skin
def done(self, R): R.pins(self); return self.finish(R.numbers(), quiet=True)
Skin.done = getattr(Skin, 'done', done)
# ---------------------------------------------------------------- the four walls: panels that go over one after another
PAN = [('N','N1',range(7,11),'towt'),('N','N2',range(11,15),'fFtb'),('N','N3',range(15,20),'bbtwt'),('N','N4',range(20,24),'fFwt'),
       ('E','E1',range(8,13),'twtot'),('E','E2',range(13,18),'twttw'),('E','E3',range(18,23),'totwt'),
       ('W','W1',range(8,13),'ttwtt'),('W','W2',range(13,18),'btttb'),('W','W3',range(18,23),'ttwtt'),
       ('S','S1',range(7,12),'twtot'),('S','S2',range(12,17),'tfFwt'),('S','S3',range(17,20),'bdb'),('S','S4',range(20,24),'twot')]
WALLS = {}
for k, (side, name, tiles, what) in enumerate(PAN):
    p = L.flow(); p.part('wall', 'w').glow('sunk'); wall(p, side, tiles, what); x, z = {'W': (-W*T, 0), 'E': (W*T, 0), 'N': (0, D*T), 'S': (0, -D*T)}[side]
    if side in 'NS':
        if tiles[0] == X0: post(p, -W*T+6, z)
        if tiles[-1] == X1: post(p, W*T-6, z)
    m = (tiles[0]+tiles[-1])/2-15; piv = (x, UP, m*T) if side in 'EW' else (m*T, UP, z); n = len(tiles); box = (X0-1, tiles[0], 1, n) if side == 'W' else (X1+1, tiles[0], 1, n) if side == 'E' else (tiles[0], Y1+1, n, 1) if side == 'N' else (tiles[0], Y0-1, n, 1)
    R = wallrig(name, side, piv, k, name in ('N1','E2','S2','W1'), dict(N=0, E=25, W=25, S=55)[side]); L.put(p, 'wall'+name, 'Wall', box=box, rig=R, idle='stand', states={'falling': 'falling', 'adrift': 'adrift', **({'away': 'away'} if 'away' in R.clips else {})}, random_start=False, ambient=15, contrast=25); WALLS[name] = side
p = L.piece(); sill(p); 
for q, f_, bx in (('N', lambda c: c[2] > D*T, (15,24,1,1)), ('S', lambda c: c[2] < -D*T, (14,6,1,1)), ('E', lambda c: c[0] > W*T and abs(c[2]) < D*T, (25,15,1,1)), ('W', lambda c: c[0] < -W*T and abs(c[2]) < D*T, (5,15,1,1))):
    P_ = np.array(p.P, float); fs = [i for sh in p.shells() if f_(P_[[v for i in sh for v in p.F[i]]].mean(0)) for i in sh]; L.put(p.only(fs), 'sill'+q, 'The edge of the floor', box=bx, solid=False, **WOOD)
p = L.piece(); pier(p, 3*T, -D*T-26, 7); R = Rig('pier'); R.joint('w', None, (3*T, UP, -D*T-26))
def drift(t): q = {}; R.put(q, 'w', (3*T, UP-key(t,(20,0),(60,16),(180,28)), -D*T-26-key(t,(10,0),(180,240))), (key(t,(20,0),(70,5),(180,2)), key(t,(20,0),(180,16)), 0)); return q
R.clip('leaving', 180, {t: drift(t) for t in range(0,180,3)}, hold=[3]*60, ease='hold', loop_frames=1); R.clip('stand', 60, {0: {}}, hold=[60]); L.put(p, 'pier', 'The pier', box=(17, 1, 2, 5), rig=R, idle='stand', states={'leaving': 'leaving'}, random_start=False, **WOOD)
# ---------------------------------------------------------------- hearth
p = L.piece(); hearth(p); plaque(p, 0, (Y1-14.5)*T-84, UP+206); L.put(p, 'hearth', 'Hearth', box=(14, 22, 3, 1), ambient=15, contrast=30)
p, R = L.flow(), Rig('fire'); flames(p, R, 0, (Y1-14.5)*T-88, UP+18)
R.clip('burn', 60, {t: {k: v for i in range(5) for k, v in ((f'f{i}.scale', (1+.12*math.sin(math.tau*t/30+i*2), .8+.3*math.sin(math.tau*t*(1+i%2)/60+i*1.3)+.1*math.sin(math.tau*t/15+i), 1)), (f'f{i}', (0, 0, 7*math.sin(math.tau*t/30+i))))} for t in range(0, 60, 3)}, loop=True, hold=3, ease='hold'); L.put(p, 'fire', 'Fire', box=(15, 21, 1, 1), rig=R, idle='burn', ambient=110, contrast=0, solid=False)
# ---------------------------------------------------------------- the table he tells it over; what lies on it is the boss himself, in the size of the story
from osrskit.lair import Big
G = runpy.run_path(str(HERE.parent/'boss'/'build.py'), init_globals={'SKIN': Big, 'BIG': False}); s, F = G['s'], G['R']; import clips
for n in ('b1','b2','b3','b4'): s.glow(n, 0)
for i, f in enumerate(s.F): s._glowed[i] = 1 + min(G['PART'].get(s.L[v], 0) for v in f)
s.glow(); s.glow('table', 0); TH = 88; TAB = .5
for j, q in (('top',(0,TH,0)),('legA',(-150,TH-8,0)),('legB',(150,TH-8,0)),('mugs',(0,TH,0))): F.joint(j, None, q)
s.part('top','top')
for k in range(4): s.board((0, TH-10, -54+36*k), (384-(k % 3)*8, 10, 33), (OAKL, OAK, OAKL, OAK)[k], chamfer=2)
s.board((-140, TH-20, 0), (16, 10, 132), OAK2); s.board((140, TH-20, 0), (16, 10, 132), OAK2)
for q, l in ((-1,'legA'),(1,'legB')): s.part('leg', l); s.beam((q*150,0,-50),(q*140,TH-12,20),15,15,OAK2,chamfer=2); s.beam((q*150,0,50),(q*140,TH-12,-20),15,15,OAK2,chamfer=2); s.beam((q*146,30,-34),(q*146,30,34),10,10,OAK2)
s.part('mugs','mugs')
for x, z in ((-120,-44),(96,46),(138,30)): s.turned((x,TH,z), [(0,11),(16,10),(24,11)], [h(6,3,40), h(6,3,46)], n=6)
F.fade('table', [6]); clips.animate(F, s, write=False); KEEP = dict(F.clips); F.clips.clear(); fl = clips.animate.flop
TURN = rot(0, 90, 0) if True else None          # its head to the east, as he will stand when he gets up
def fish(t, size, up, thr=1., x=0.):
    q = fl(t, thr); q['base.scale'] = (size,)*3; F.put(q, 'base', (x, up, 0), TURN); return q
def none(): q = {f'b{i}.fade': 1 for i in range(5)}; q['base.scale'] = (.03,)*3; return q
F.clip('bare', 60, {0: none()}, hold=[60])
hop = lambda t, per, hi: hi*max(0, math.sin(math.tau*t/per))**1.5
def puff(t, a, b): return a+(b-a)*key(t,(0,0),(7,1.18),(14,.94),(20,1))
def small(t): return fish(t, puff(t,.08,.2), TH+hop(t,30,16)*(1 if t % 90 < 45 else .3), 1.)
def full(t): return fish(t, puff(t,.2,TAB), TH+hop(t,30,10)*(1 if t % 90 < 45 else .2), .8)
def loopy(name, f, a, L_): F.clip(name, a+L_, {t: f(t) for t in range(0, a+L_, 3)}, hold=[3]*((a+L_)//3), ease='hold', loop_frames=L_//3)
loopy('arm', small, 30, 90); loopy('full', full, 30, 90)
def over(t):
    d = min(1, max(0, (t-14)/14))**2; b = key(t,(28,0),(33,10),(40,0)) if t > 28 else 0; up = (TH-10)*(1-d)+10+b; q = fish(t, TAB*(1+.06*key(t,(0,0),(6,1),(14,0))), up if t < 40 else key(t,(40,10),(58,0)), 1.); F.put(q, 'top', (0, max(9,(TH)*(1-d)+9*d+b*.6), 0), (0, 3*d, 2*d))
    for j, s_ in (('legA',-1),('legB',1)): F.put(q, j, (s_*(150+60*d), max(12,(TH-8)*(1-d)+12*d), 0), (0, 0, -s_*80*d))
    q['mugs.scale'] = (max(.03,1-d),)*3; q['mugs.move'] = (0, 60*d, 0); return q
F.clip('over', 60, {t: over(t) for t in range(0,60,2)}, hold=[2]*30, ease='hold', loop_frames=1, sound=[(26, 3969, 15, 7)]); L.ground = lambda x, y: UP
s.P = [(x, y+UP, z) for x, y, z in s.P]
for j in F.J.values(): q = j['pivot']; j['pivot'] = (q[0], q[1]+UP, q[2])
def lift(q): return q
L.put(s, 'table', 'Table', box=(14, 15, 3, 1), rig=F, idle='bare', states={'arm': 'arm', 'full': 'full', 'over': 'over', 'gone': 'gone'} if 'gone' in F.clips else {'arm': 'arm', 'full': 'full', 'over': 'over'}, random_start=False, ambient=20, contrast=22)
from osrskit.model import Model
EMPTY = Model.new([(0,0,0),(2,0,0),(0,0,2)], [[0,1,2]], [0], [0,0,0], alpha=[255])
def blank(name, key_, first=False):
    """a state in which nothing is there; first: that is how it begins, and what was put is the state"""
    import json; f = Path('pieces')/name; EMPTY.save(str(f/'none.bin')); d = json.loads((f/'asset.json').read_text())
    if first: d['states'] = {key_: {'models': d['models']}}; d['models'] = ['none.bin']
    else: d.setdefault('states', {})[key_] = {'models': ['none.bin'], 'clips': {}, 'solid': False}
    (f/'asset.json').write_text(json.dumps(d))
blank('table', 'gone')
q = L.piece(); tops = [i for i, n in enumerate(s.part_of) if n in ('top','leg','mugs')]; m = s.only(tops); f_ = Path('pieces/table'); m.finish(quiet=True).save(str(f_/'bare.bin')); import json; d_ = json.loads((f_/'asset.json').read_text())          # before he begins there is a table and nothing on it
for k_ in ('arm','full','over'): d_['states'][k_]['models'] = ['model.bin']
d_['models'] = ['bare.bin']; d_['clips'] = {}; (f_/'asset.json').write_text(json.dumps(d_))
p = L.piece(); rnd = random.Random(3)          # what is left of the table under him
for k in range(4): p.part('top'); p.board((rnd.uniform(-14,14)+(-70 if k % 2 else 66), UP+3+k, -84+56*k), (118, 6, 28), (OAKL,OAK,OAKL,OAK)[k], chamfer=2, turn=rnd.uniform(-16,16)); None
L.put(p, 'wreck', 'What was a table', box=(14, 15, 1, 1), shape=22, solid=False, **WOOD); blank('wreck', 'wreck', True)
# the hole he goes through
p = L.piece(); burst(p, 292., 1.04, True)
L.put(p, 'hole', 'The hole it went through', box=(15, 15, 1, 1), shape=22, solid=False, **FLAT); blank('hole', 'hole', True)
p = L.piece(); burst(p, 258., 1.06); L.put(p, 'burst', 'Broken floor', box=(16, 15, 1, 1), shape=22, solid=False, ambient=15, contrast=20); blank('burst', 'burst', True)
p = L.piece(); upright(p, 258., 1.06, 22); heaved(p, 258., 1.06); L.put(p, 'stand', 'Broken boards', box=(15, 14, 1, 1), shape=22, solid=False, ambient=18, contrast=35); blank('stand', 'stand', True)
p, R = L.flow(), Rig('churn'); churn(p, R, 225., 9); L.put(p, 'churn', 'Water', box=(15, 16, 1, 1), shape=22, rig=R, idle='work', solid=False, ambient=45, contrast=10); blank('churn', 'churn', True)
p = L.piece(); upright(p, 296., 1.04, 24, 9, .85); heaved(p, 292., 1.04, 5, 1.15); L.put(p, 'stand2', 'Broken boards', box=(15, 13, 1, 1), shape=22, solid=False, ambient=18, contrast=35); blank('stand2', 'stand2', True)
for side, bx in (('N',(15,22,1,1)),('S',(15,8,1,1)),('E',(23,15,1,1)),('W',(7,15,1,1))): p = L.piece(); stumps(p, side); L.put(p, 'torn'+side, 'Where the wall stood', box=bx, shape=22, solid=False, **WOOD); blank('torn'+side, 'torn', True)
# ---------------------------------------------------------------- the sea: seas that get up and break, and what stands in it, the game's own
L.ground = lambda x, y: 8*round(swell(x+C, y+C)/8)
AT_ = [(2,14,0),(4,24,2),(27,20,1),(28,11,0),(11,27,1),(20,3,2),(9,2,0),(22,28,0),(-3,20,1),(33,16,2),(16,-4,1),(-4,8,2),(31,26,0),(3,31,1),(29,1,1),(17,32,2)]; SW_ = math.degrees(math.atan2(KX, KY))
for v in range(3):
    p, R = L.flow(), Rig(f'crest{v}'); crest(p, R, seed=v, long=(5.4,4.4,6.4)[v], period=(180,150,210)[v]); a = math.radians(SW_+(-14,8,20)[v]); c_, s_ = math.cos(a), math.sin(a); p.P = [(x*c_+z*s_, y, z*c_-x*s_) for x, y, z in p.P]
    mv = R.clips['run']['keys']
    for t_, q in mv.items(): x, y, z = q['c.move']; q['c.move'] = (x*c_+z*s_, y, z*c_-x*s_)
    L.ground = lambda x, y: 0; L.put(p, f'crest{v}', 'The sea', box=(15, 15, 1, 1), rig=R, idle='run', solid=False, ambient=30, contrast=20); L.rows.pop(); L.used.discard((15,15))
SEA_ROWS = [dict(use=f'pieces/crest{v}', at=[x, y], rot=0) for x, y, v in AT_] + [dict(use=i, at=[x, y], rot=r) for i, x, y, r in ((22338,2,18,0),(22339,4,17,1),(22338,27,24,2),(22339,29,23,0),(22338,26,3,1),(22339,8,29,3),(22338,13,30,1),(22339,3,5,0),(33195,29,14,1),(60461,12,3,0),(60454,26,17,0),(60452,3,11,1),(60454,20,26,2),(30843,6,3,1))]
# ---------------------------------------------------------------- the floor has been mended for sixty years: boards of other wood let in, a dark place before the fire and where people stand at the bar, nails
L.ground = lambda x, y: UP; rw = random.Random(21); GONE = 350
for ci in range(4):
    for cj in range(4):
        p = L.piece(); p.part('mend'); x0, z0 = -W*T+ci*W*T/2, -D*T+cj*D*T/2
        for k in range(rw.choice((3,4,5))):
            x, z = x0+rw.uniform(40, W*T/2-40), 32*round((z0+rw.uniform(30, D*T/2-30))/32); L_ = rw.uniform(70,170)
            if math.hypot(x, z) < GONE+L_/2 or abs(x)+L_/2 > (W-2)*T-14 or abs(z) > (D-2)*T-26: continue
            c = h(5,4,rw.choice((16,16,17,24,26))); p.pane([(x-L_/2,UP+.8,z-15),(x+L_/2,UP+.8,z-15),(x+L_/2,UP+.8,z+15),(x-L_/2,UP+.8,z+15)], c)
            for q in (-1,1): p.pane([(x+q*(L_/2-9)-3,UP+1.4,z-3),(x+q*(L_/2-9)+3,UP+1.4,z-3),(x+q*(L_/2-9)+3,UP+1.4,z+3),(x+q*(L_/2-9)-3,UP+1.4,z+3)], h(5,2,6))
        if len(p.F): L.put(p, f'mend{ci}{cj}', 'Mended boards', box=(9+4*ci, 9+4*cj, 1, 1), shape=22, solid=False, ambient=15, contrast=10)
# the frame between the two kinds of boards, and the heads of the joists
for q, (x0, z0, x1, z1) in enumerate(((-W+2,D-2,W-2,D-2),(-W+2,-D+2,W-2,-D+2),(-W+2,-D+2,-W+2,D-2),(W-2,-D+2,W-2,D-2))):
    p = L.piece(); p.part('frame'); n = 5
    for k in range(n):
        a_, b_ = k/n, (k+1)/n; xa, za, xb, zb = (x0+(x1-x0)*a_)*T, (z0+(z1-z0)*a_)*T, (x0+(x1-x0)*b_)*T, (z0+(z1-z0)*b_)*T; dx, dz = (0, 9) if q < 2 else (9, 0); ex, ez = (4, 0) if q < 2 else (0, 4)
        p.pane([(xa-dx+ex,UP+1,za-dz+ez),(xb-dx-ex,UP+1,zb-dz-ez),(xb+dx-ex,UP+1,zb+dz-ez),(xa+dx+ex,UP+1,za+dz+ez)], h(5,4,(12,14,11,13,12)[k]))
        for s_ in (-1,1): cx, cz = (xa+xb)/2+s_*(xb-xa)*.42, (za+zb)/2+s_*(zb-za)*.42; p.pane([(cx-3,UP+1.6,cz-3),(cx+3,UP+1.6,cz-3),(cx+3,UP+1.6,cz+3),(cx-3,UP+1.6,cz+3)], h(5,1,26))
    L.put(p, f'frame{q}', 'The floor', box=((15,20,1,1),(15,10,1,1),(9,16,1,1),(21,16,1,1))[q], shape=22, solid=False, ambient=15, contrast=10)
# ---------------------------------------------------------------- the game's own furniture along the walls
F_ = [(1012,7,20,0),(1011,7,19,0),(1011,7,18,0),(1010,7,17,0),(885,9,20,0),(885,9,19,0),(885,9,18,0),(885,9,17,0),
      (362,7,22,0),(364,8,22,1),(9521,7,15,0),(362,7,14,2),(362,7,10,1),(365,7,8,0),(365,8,8,1),
      (1102,10,19,0),(1102,10,17,1),
      (602,22,20,0),(1102,22,21,2),(1102,21,20,1),(602,22,10,0),(1102,22,9,0),(1102,23,10,3),(1102,21,10,1),
      (354,23,15,0),(354,23,16,1),(355,23,14,2),(9520,12,8,0),(9520,13,8,1),(9522,20,8,0),(9521,18,22,0),(362,19,22,2),(365,12,22,0),(365,13,22,3),(364,23,22,0),(355,22,8,1),(354,23,8,0),(365,23,12,2),(1102,15,8,0)]
import collections
WHEN = {'arm': [[0,'pieces/table','arm']], 'full': [[0,'pieces/table','full']], 'wake': [[0,'pieces/table','over'],[60,'pieces/table','gone'],[60,'pieces/wreck','wreck'],[90,'pieces/burst','burst'],[90,'pieces/stand','stand'],[90,'pieces/churn','churn']],
        # everything that falls in ONE change (a live client needs two seconds to build it, and a change that comes meanwhile throws the build away); the order of the walls is in their clips; what they turn into comes when they lie
        'half': [[0,'pieces/burst',None],[0,'pieces/stand',None],[0,'pieces/stand2','stand2'],[0,'pieces/hole','hole']]+[[0, f'pieces/wall{n}', 'falling'] for n in WALLS]+[[330, f'pieces/wall{n}', 'adrift'] for n in WALLS]+[[0,'pieces/pier','leaving']]+[[330, f'pieces/torn{q}', 'torn'] for q in 'NESW'],
        'death': [[120,'pieces/wreck',None],[120,'pieces/churn',None]]}
L.save('The Last Cast', when=WHEN, more=[dict(use=i, at=[x, y], rot=r) for i, x, y, r in F_]+SEA_ROWS, floor_tiles=8, look_at=[15.5,15.5], actors=[], players=[{'at':[18,9],'angle':1024}])

# two pictures of it: the fight inside the four walls, and what is left after half his health
E_ = json.load(open('ensemble.json')); DAB = {'use': '../dabb', 'at': [19, 19], 'angle': 200, 'clip': 'idle'}
for nm, boss, sea in (('fight1.json', '../boss', False), ('fight2.json', '../boss/low', True)):
    Q = json.loads(json.dumps(E_)); L_ = []
    for q in Q['pieces']:
        u = q['use']
        if u == 'pieces/table': q['state'] = 'gone'
        if u == 'pieces/wreck': q['state'] = 'wreck'
        if u in (('pieces/hole','pieces/stand2','pieces/churn') if sea else ('pieces/burst','pieces/stand','pieces/churn')): q['state'] = u[7:]
        if sea and str(u).startswith('pieces/torn'): q['state'] = 'torn'
        if sea and isinstance(u, str) and (u.startswith('pieces/wall') or u == 'pieces/pier'):
            if u[11:] not in ('N1','E2','S2','W1'): continue
            q['state'] = 'away'
        L_.append(q)
    Q['pieces'] = L_; Q['actors'] = [{'use': boss, 'at': [13, 13], 'angle': 0, 'clip': 'idle'}, DAB]; Q['players'] = [{'at': [15, 11], 'angle': 1024}]; Q['when'] = {}; json.dump(Q, open(nm, 'w'), indent=0)
