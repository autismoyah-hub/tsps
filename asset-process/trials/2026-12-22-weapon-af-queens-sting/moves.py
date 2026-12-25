"""Held like no other one-hander: the fist by the shoulder, the sac up beside the head, the sting hanging forward like a raised tail. Walk and run carry it so.
Attack: it is cocked back and driven down, once, and left in for a beat. Special, "sting": up over the head, a lunge, driven in, screwed home, torn out; what
stays in the target is queensting/barb."""
import math
import numpy as np
from osrskit.player import ARM, Player
from osrskit.rig import key, more

R = Player('weapon-m.bin', ref=26219, name='queensting'); STAND = 809
feet = R.soles(R.pose(STAND)); REST = {s: np.array(p) for s, (p, _) in feet.items()}
unit = lambda v: np.array(v, float) / np.linalg.norm(v)
ELBOW = (-1, -.6, .5)

def hold(p, at, tip, twist=0.):
    """The right fist at `at`, the needle pointing along `tip`, its curve hooking down; twist: degrees turned about its own length."""
    d = unit(tip); e = unit(np.array((0., -1, 0)) - d * -d[1]); a = math.radians(twist); e = e * math.cos(a) + np.cross(d, e) * math.sin(a)
    return R.grip(p, tuple(at), tuple(-d), tuple(e), pole=ELBOW)

AT, TIP = np.array((-44., 140, -28)), (.04, -.70, -.71)
BODY = {'torso': (-2, -9, 0), 'head': (0, 8, 0)}
still = R.pose(STAND, 0)
def stand(p, bob=0., dab=0.):
    p = dict(p); more(p, BODY); R.stand(p, feet); hold(p, AT + (0, bob, -5 * dab), unit(TIP) + (0, -.45 * dab, 0)); return p
K = R.keys(STAND)
# it breathes, and twice it twitches: a quick small jab of the point, as an insect's tail does
C = sum(h for _, h, _ in K); DAB = {len(K) - 4: 1., len(K) - 2: .8}
R.clip('stand', C, {t: stand(p, 2 * math.sin(math.tau * t / C), DAB.get(i, 0.)) for i, (t, h, p) in enumerate(K)}, loop=True, hold=[h for _, h, _ in K], ease='hold')

# ---- walk and run: the real legs and left arm, the fist riding with the shoulder
def carry(seq, name, off, tip, sway, lean):
    K = R.keys(seq); C = sum(h for _, h, _ in K); S0 = R.world(stand(still), 'shoulderR')
    def f(t, p):
        u = math.tau * t / C; more(p, lean); S = R.world(p, 'shoulderR'); at = S + (AT - S0) + off + (0, sway * math.cos(2 * u), sway * math.sin(u)); hold(p, at, unit(tip) + (.07 * math.sin(u), .08 * math.cos(2 * u), 0)); return p          # the point sways with the stride, as a tail does
    R.clip(name, C, {t: f(t, p) for t, h, p in K}, loop=True, hold=[h for _, h, _ in K], ease='hold')
carry(819, 'walk', (0, 0, 2), TIP, 2.0, {'torso': (-3, -5, 0), 'head': (2, 4, 0)})
carry(824, 'run', (-13, -12, -8), (.1, -.5, -.86), 3.0, {'torso': (-6, -6, 0), 'head': (4, 5, 0)})

# ---- attack and special from moments: (cycle, fist, tip, torso, hips, head, left fist, right step forward)
L0 = R.fist(stand(still), 'L'); S0 = stand(still)
def moment(at=AT, tip=TIP, torso=None, hips=(0, 0, 0), head=None, left=None, step=0., twist=0., hop=0.):
    return dict(at=tuple(at), tip=tuple(unit(tip)), torso=tuple(torso or S0['torso']), hips=hips, head=tuple(head or S0['head']), left=tuple(L0 if left is None else left), step=step, twist=twist, hop=hop)

def play(name, moments, holds, cape):
    ts = [sum(holds[:i]) for i in range(len(holds))]; M = sorted(moments.items()); far = [0., 0.]
    def f(t):
        v = {k: np.atleast_1d(np.array(key(t, *[(c, tuple(np.atleast_1d(m[k]))) for c, m in M]), float)) for k in M[0][1]}; p = dict(still)
        p['root.move'] = tuple(np.array(still['root.move']) + v['hips']); p['torso'] = tuple(v['torso']); p['head'] = tuple(v['head'])
        step, hop = float(v['step'][0]), float(v['hop'][0])
        far[0] = max(far[0], R.stand(p, {'R': (tuple(REST['R'] + (0, hop, -step)), feet['R'][1]), 'L': (tuple(REST['L']), feet['L'][1])}, tip={'L': min(35., step * .9)}))
        R.reach(p, ARM['L'], v['left'], (1, -.6, .4), (0, 0, 0))
        far[1] = max(far[1], hold(p, v['at'], v['tip'], float(v['twist'][0]))[0]); R.drape(p, float(key(t, *cape))); return p
    R.clip(name, sum(holds), {t: f(t) for t in ts}, hold=holds, ease='hold', priority=6); print(name, 'reach legs', round(float(far[0]), 2), 'arm', round(float(far[1]), 2))

rest = moment()
cock = moment((-44, 184, 8), (.1, .02, -1), (13, -34, 0), (0, -1, 9), (-6, 26, 0), (24, 136, -50))
hit = moment((-32, 142, -80), (.16, -.68, -.72), (-18, 34, 0), (0, -10, -12), (17, -12, 0), (38, 108, 26), 34)
play('attack', {0: rest, 10: cock, 16: cock, 20: hit, 28: moment((-30, 128, -80), (.16, -.8, -.58), (-23, 37, 0), (0, -13, -13), (18, -13, 0), (38, 107, 27), 34), 42: rest},
     [3, 3, 4, 4, 2, 2, 2, 4, 4, 3, 3, 4, 4], ((0, 0.), (18, 0.), (22, 9.), (30, 0.), (42, 0.)))

crouch = moment((-42, 154, -2), (.05, -.45, -.9), (-12, -22, 0), (0, -20, 4), (6, 18, 0), (30, 120, -36), hop=0)
high = moment((-34, 193, 4), (.05, -.08, -1), (15, -28, 0), (0, 2, 8), (-10, 24, 0), (20, 150, -52), 4, hop=6)
drive = moment((-32, 134, -86), (.15, -.66, -.73), (-16, 36, 0), (0, -18, -16), (22, -10, 0), (44, 112, 28), 42)
screw = moment((-30, 122, -84), (.15, -.66, -.73), (-20, 46, -6), (0, -21, -16), (24, -16, 4), (46, 122, 30), 42, twist=115)
tear = moment((-48, 158, -2), (0, -.35, -.94), (10, -30, 4), (0, -6, 2), (-4, 22, 0), (26, 124, -40), 14, twist=0, hop=4)
play('special', {0: rest, 8: crouch, 18: high, 28: moment((-34, 198, 9), (.05, .08, -1), (18, -34, 0), (0, 3, 11), (-12, 28, 0), (20, 152, -52), 4, hop=7), 30: moment((-34, 198, 9), (.05, .08, -1), (18, -34, 0), (0, 3, 11), (-12, 28, 0), (20, 152, -52), 4, hop=7), 32: drive, 38: drive, 46: screw, 52: screw, 58: tear, 72: rest},
     [4, 4, 4, 4, 4, 6, 2, 2, 2, 4, 4, 4, 4, 4, 2, 2, 4, 4, 4, 4], ((0, 0.), (18, 6.), (30, 0.), (32, 18.), (40, 4.), (58, 10.), (72, 0.)))
R.write('clips')
