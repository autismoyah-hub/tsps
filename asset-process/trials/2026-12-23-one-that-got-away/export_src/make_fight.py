"""Writes export/fight.json (the form at the top of kit/osrskit/encounter.py). Places are the tiles of the maker's own room (lair/ensemble.json); `encounter adopt` moves them. Ids are read from the exports."""
import json, math, sys, pathlib
from collections import deque
top = pathlib.Path(__file__).resolve().parent.parent; here = top/'export'; sys.path.insert(0, str(top/'lair'))
from world import *
from osrskit import encounter
rows = lambda f: json.loads((here/f/'tsps/merge/custom-definitions.json').read_text(encoding='utf8'))['assets']
def clips(folder, mark): L = {a['name']: a['id'] for a in rows(folder) if a['kind'] == 'animation'}; D = json.loads((here/folder/'made_from.json').read_text(encoding='utf8'))['clips']; return {n: {'seq': c['seq'], 'cycles': c['cycles']} for n, c in D.items()}
C = clips('boss', 'gotaway'); K = clips('dabb', 'dabb'); G = {}; names = {}
for f in ('snap','spit','spit-low','fall','fall-low','sea','splash'):
    q = {a['name'].rsplit('_', 1)[-1]: a['id'] for a in rows(f) if a['kind'] == 'graphic'}; t = {}
    for k, i in q.items():
        if k[-1].isdigit(): t.setdefault(k[:-1], []).append((k, i))
        else: G[f'{f}_{k}'] = dict(id=i)
    for k, L in t.items(): L = [i for _, i in sorted(L)]; G[f'{f}_{k}'] = dict(id=L[0], turned=L)
low = {n.replace('-low',''): n for n in G if '-low' in n}; row = lambda t, do, **k: {'tick': t, 'do': do, **k}; say = lambda t, text, clip=None: row(t, 'say', who='dabb', **({'text': text} if text else {}), **({'clip': clip} if clip else {}))
DABB = [19, 19]; SAFE = 4.36; lane = lambda w, n, m=0: [[-w-.5,-(n+.5)],[w+.5,-(n+.5)],[w+.5,-(m+.5)],[-w-.5,-(m+.5)]]          # his bill, and before his breast the fins
room = json.loads((here/'lair/room.json').read_text(encoding='utf8')); when = {m: [list(r[:7])+[bool(r[7])] for r in L] for m, L in room['when'].items()}
tiles = [[x, y] for x in range(X0, X1+1) for y in range(Y0, Y1+1) if [x, y] != DABB]
def fall(n, text): return {"style": "melee", "max": 55, "pray": None, "ticks": 10, "who": "one", "eighths": True, **({"above": .5} if n == 5 else {"below": .5}), "right": "It falls on nobody.", "tell": "It stands on its tail!", "timeline": [row(0,'mark',**{'as':'L','ahead':0}), row(0,'anim',clip='fall_warn'), row(0,'graphic',graphic='fall_water',at='boss'), say(0,text,'jump'), row(6,'anim',clip='fall'), row(6,'graphic',graphic='fall_crash',at='boss',delay=10), row(6,'damage',where={"outline": lane(1, n, 4 if n == 7 else 3), "of": "boss"}), row(6,'damage',where={"outline": lane(2,4 if n == 7 else 3), "of": "boss"})]}
fight = {"name": "The One That Got Away", "where": "The Last Cast, the inn at the end of the pier", "idea": "The one that got away is exactly as big as he says it was.",
 "boss": {"size": 5, "hitpoints": 620, "level": 298, "forms": [{"from": 1, "npc": 50200}, {"from": .5, "npc": 50201, "graphics": low}], "clips": C, "death": "death", "block": "block"},
 "place": {"spawn": list(SPAWN), "arrive": [18, 9], "leave": [18, 9], "stands": [list(SPAWN)], "floor": tiles, "sky": "1c2a38", "lift": 0},
 "others": {"dabb": {"npc": 50203, "name": "Old Dabb", "at": DABB, "face": [16, 16], "clips": K}},
 "asleep": {"npc": 50202, "ticks": 8, "face": [23, 15], "talk": {"with": "dabb", "lines": [
    {"by": "dabb", "text": "Did I ever tell you about the one that got away?", "mood": 588},
    {"by": "dabb", "text": "As long as my arm, it was.", "mood": 589, "clip": "small", "scene": "arm"},
    {"by": "you", "text": "Is that all?", "mood": 589},
    {"by": "dabb", "text": "As long as this table, then.", "mood": 595, "clip": "mid", "scene": "full"},
    {"by": "you", "text": "I've caught bigger.", "mood": 605},
    {"by": "dabb", "text": "Have you now. It filled the room.", "mood": 614, "clip": "wide"}]},
    "timeline": [row(0,'scene',scene='wake'), row(0,'anim',clip='wake'), say(5,'That\'s the one!','point')]},
 "half": {"from": .5, "clip": "half", "ticks": 8, "tell": "\"No,\" says Old Dabb. \"No, it was bigger than that.\"", "timeline": [row(0,'scene',scene='half'), say(0,'No. No, it was bigger than that.','wide'), say(3,'It never fitted in here.')]},
 "bar": {"group": 30990, "fill": ["hp.fill", 122], "text": "hp.text", "count": [f"board.fish{k}" for k in range(7)], "dead": "board.gone"},
 "graphics": G, "order": ["snap","spit","spitb","fall","fallb","sea"], "rest": 2, "late": {"from": .5, "rest": 1},
 "attacks": {
  "snap": {"style": "melee", "max": 38, "pray": "melee", "answered": 0, "ticks": 7, "who": "one", "reach": 2, "tell": "It draws back and is dead still.", "right": "Its jaws shut on your prayer.", "timeline": [row(0,'anim',clip='snap_warn'), say(0,'It had a mouth on it like a cellar door!','mid'), row(4,'anim',clip='snap'), row(4,'graphic',graphic='snap_impact',at='target',delay=7), row(4,'damage',where={"beside": 2})]},
  "spit": {"style": "ranged", "max": 32, "above": .5, "pray": "missiles", "answered": 0, "ticks": 7, "who": "turn", "tell": "Something is coming up its throat.", "right": "It bounces off your prayer.", "timeline": [row(0,'anim',clip='spit_warn'), say(0,'And the things it had swallowed!','point'), row(4,'anim',clip='spit'), row(4,'projectile',graphic='spit_projectile',up=249,to_up=100,ahead=347,delay=7,flight=24,slope=6), row(5,'graphic',graphic='spit_impact',at='target'), row(5,'damage',where='target')]},
  "spitb": {"style": "ranged", "max": 32, "below": .5, "pray": "missiles", "answered": 0, "ticks": 7, "who": "turn", "tell": "Something is coming up its throat.", "right": "It bounces off your prayer.", "timeline": [row(0,'anim',clip='spit_warn'), say(0,'It had swallowed half the harbour!','point'), row(4,'anim',clip='spit'), row(4,'projectile',graphic='spit_projectile',up=350,to_up=100,ahead=488,delay=7,flight=24,slope=6), row(5,'graphic',graphic='spit_impact',at='target'), row(5,'damage',where='target')]},
  "fall": fall(5, 'Then it jumped.'), "fallb": fall(7, 'Then it jumped again.'),
  "sea": {"style": "typeless", "below": .5, "max": 50, "pray": None, "ticks": 9, "who": "each", "right": "The sea stops at your heels.", "tell": "It beats the boards. The sea is coming up between them!", "timeline": [row(0,'anim',clip='swell_warn'), row(0,'graphic',graphic='sea_seep',at={"boss":[2,2]}), say(0,'There was a sea running that night. Hold on to something!','hold'), row(6,'anim',clip='swell'), row(6,'graphic',graphic='sea_wave',at={"boss":[2,2]}), row(6,'damage',where={"beyond": SAFE})]}},
 # the game's own sounds, by number: its shark (snap, death), the sea snake mother coming up (it grows, it stands up), a torrent of Tempoross, a falling pillar; nobody has listened to them here. The snap's sign is silence
 "sounds": {"wake": [[84,2496,15,7],[138,2496,15,7],[176,791,15,7]], "half": [[36,2496,15,7],[76,2496,15,7],[100,791,15,7]], "snap": [[5,10884,15,7],[9,10882,15,7]], "spit_warn": [[30,10883,15,5],[58,10883,15,5],[86,10883,15,5]], "spit": [[6,4953,15,7]], "fall_warn": [[36,2496,15,7]], "fall": [[6,3969,15,7]],
   "swell_warn": [[30,4953,15,5],[66,4953,15,5],[102,4953,15,7],[138,4953,15,7]], "swell": [[6,4953,15,9]], "death": [[2,10875,15,7],[84,791,15,7],[118,4953,15,7]]},
 "death": {"ticks": 8, "tell": "The line broke. It got away.", "timeline": [row(0,'scene',scene='death'), row(3,'graphic',graphic='splash_impact',at={"boss":[2,2]},delay=38), say(6,'And then the line broke.','gone')]}, "respawn": 60, "when": when}
(here/'fight.json').write_text(json.dumps(fight), encoding='utf8'); no = encounter.shut(here, fight); fight['place']['floor'] = [q for q in tiles if tuple(q) not in no]; free = {tuple(q) for q in fight['place']['floor']}; go, Q0 = {(18,9)}, deque([(18,9)])          # a corner nobody can get into is no floor
while Q0:
    q = Q0.popleft()
    for a in (-1,0,1):
        for b in (-1,0,1):
            r = (q[0]+a, q[1]+b)
            if r in free and r not in go: go.add(r); Q0.append(r)
print('shut in:', sorted(free-go)); free = go; fight['place']['floor'] = [list(q) for q in sorted(free)]
body = {(SPAWN[0]+a, SPAWN[1]+b) for a in range(5) for b in range(5)}; far = lambda q: math.hypot(q[0]-15, q[1]-15)
def steps(good, inn=False):
    F = free if inn else free-body; d = {q: 0 for q in F if good(q)}; Q = deque(d)
    while Q:
        q = Q.popleft()
        for a in (-1,0,1):
            for b in (-1,0,1):
                r = (q[0]+a, q[1]+b)
                if r in F and r not in d: d[r] = d[q]+1; Q.append(r)
    return max(d.get(q, 99) for q in F-body), [q for q in F-body if q not in d]
print(len(free), 'tiles of floor;', len(no), 'shut; in to him from anywhere in at most', steps(lambda q: far(q) <= SAFE)); lan = {n: max(steps(lambda q, r=r, n=n: not any(abs(r(q[0]-15,q[1]-15)[0]) <= w and 1 <= -r(q[0]-15,q[1]-15)[1] <= m for w, m in ((1,n),(2,4 if n == 7 else 3))), False)[0] for r in (lambda x,y:(x,y), lambda x,y:(y,-x), lambda x,y:(-x,-y), lambda x,y:(-y,x))) for n in (5,7)}; print('out of his length in at most', lan)
(here/'fight.json').write_text(json.dumps(fight, indent=1), encoding='utf8'); print('fight.json written')
