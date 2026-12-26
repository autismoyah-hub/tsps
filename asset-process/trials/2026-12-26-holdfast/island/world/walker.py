"""A visitor who has understood: plans each stretch from where they stand and what the beat is, and clicks. from walker import *;  light(n): lamp n of LAMPS (2..7), 8: the ninth"""
from sim import *
from h import *
import sim; sim.SLOW = 2
BT = PLAN['wind']['beat']; ALL = [l['at'] for l in PLAN['lamps']]; LOG = []
def here(): q = S(); return tuple(q['at']), q['beat'], q
def click_tile(q, up=0):
    p = px(*T(*q), up)
    if p and 8 < p[0] < 1000 and 8 < p[1] < 615: run({'tap': [*p]}); return True
    to(*T(*q), r=1.5, s=6); return False
def reach(goal, cap=70, minds=True):
    """walks beside `goal`, from lee to lee"""
    t = time.time()
    while time.time() - t < cap:
        p, f, q = here()
        if near(p, goal): return True
        if q['busy']: time.sleep(.2); continue
        best, out, D = leg({(p, (f + 1) % BT): 0}, tuple(goal), BT, minds)
        if best is None: best, out, D = leg({(p, (f + 1) % BT): 0}, tuple(goal), BT, False)
        e = min(out, key=out.get); path = [e]
        while D[path[-1]][1]: path.append(D[path[-1]][1])
        path = path[::-1]; k = 1
        last = max(i for i, q_ in enumerate(path) if q_[0] == p)          # the plan may step out and back only to pass the time: that is waiting
        while last == 0 and k < len(path) and path[k][0] not in [q_[0] for q_ in path[:k]]: k += 1
        for i in range(1, k):          # the game walks its own way to where one clicks: if it blows on the way, one clicks first where the plan stands at that moment
            if path[i][1] == BT - sim.SLOW and i < k - 1: k = i + 1; break
        if k == 1:          # wait here
            n = last + 1
            time.sleep(max(.1, (n - 2) * .6)); continue
        aim = path[k - 1][0]; click_tile(aim); u = time.time()
        while time.time() - u < k * .6 + 1.8:
            a, b, q = here()
            if a == aim or q['busy']: break
            time.sleep(.1)
    return False
def light(n, wait=4):
    g = ALL[n]; ok_ = reach(g); q = S(); LOG.append((n, ok_, q['light'], round(time.time())))
    for up in (45, 30, 62):
        if S()['lamps'][n] and n != 8 or not S()['light']: break
        use(*g, up, .4); u = time.time()
        while time.time() - u < wait / 2 and not S()['lamps'][n]: time.sleep(.15)
        if S()['lamps'][n]: break
    return S()['lamps'][n]
def alight():
    """has one still a light? if not, back to the nearest lamp that burns"""
    q = S()
    if q['light']: return True
    burning = [i for i, l in enumerate(q['lamps']) if l and i != 8]; p = tuple(q['at']); i = min(burning, key=lambda i: max(abs(ALL[i][0] - p[0]), abs(ALL[i][1] - p[1]))); reach(ALL[i], minds=False); use(*ALL[i], 45, 1.5); return S()['light']
def round_(first=2, last=8):
    t = time.time()
    for n in range(first, last + 1):
        for k in range(6):
            if not alight(): continue
            if light(n): print('lamp', n + 1, 'burns after', round(time.time() - t), 's, try', k + 1, S()['at'], flush=True); break
            print('  lamp', n + 1, 'not yet: light', S()['light'], S()['at'], S()['said'], flush=True)
    return time.time() - t
