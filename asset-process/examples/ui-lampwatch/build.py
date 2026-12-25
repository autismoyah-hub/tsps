"""The Lamp Watch: the boss bar of Pelagios, which wears his reef.

The fight it is for: Pelagios calls with his two lamps, five flashes, west or east or both; then he strikes five times in that
order. Five plates of reef cover the record of the call. Break one off him and one more line of the record lies open; what is still
covered you must have watched for yourself. For a line
that lies open the lamp fills up until its strike falls; under a plate the lamps stay dark. A line that has fallen goes out.
Between calls the record folds away and only lamps, name and health stay over the fight."""
from osrskit.ui import *

HP, W, ROW = 600, 164, 13
REEF = [(3, 5), (0, 2), (5, 0), (1, 4), (4, 1)]                       # how far each plate stops short of the left and the right edge: a reef is not a list
WORD = {(1, 0): 'West', (0, 1): 'East', (1, 1): 'Both'}


def record(call, plates, seen, now, folded):
    """The five lines under the lamps, each with a light under each lamp; the plates that still lie on the last ones; the band on the line now due."""
    w = W - 8; under, over = [], []
    for i, (a, b) in enumerate(call):
        y = i * ROW + 2; open_ = i < 5 - plates; lit = open_ and max(now, 0) <= i < seen
        l, r = REEF[i]; under.append((l, y - 2, Swap(f'plate{i}', {'on': Box('light bevel', w=w - l - r, h=18)}, None if open_ else 'on')))
        over += [(11, y, Pips([a and lit], name=f'west{i}')), (w - 23, y, Pips([b and lit], name=f'east{i}')),
                 (w // 2 - 31, y - 1, 62, 14, Label(WORD[a, b] if lit else '?' if i == now else '', 'p11', 'off_white', room='West', name=f'word{i}'))]
    return Place(w, 5 * ROW + 5, under + [(6, max(now, 0) * ROW + 2, Rect(w - 12, 11, 'white', name='due', hidden=now < 0, see=200))] + over, 'record', folded)


def hud(hp, west=0, east=0, call=None, plates=0, seen=0, now=-1):
    """call None: folded. plates: how many still lie on the record. seen: flashes so far. now: the line about to fall."""
    top = Row([Orb(west, 'west'), Col([Title('Pelagios'), Bar(hp, HP)], 1, grow=1), Orb(east, 'east')], 2); r = record(call or CALL, plates, seen, now, not call); H = 44 + r.h
    box = Swap('box', {'open': Box('hud', w=W - 2, h=H - 2), 'shut': Place(W - 2, H - 2, [(0, 0, Box('hud', w=W - 2, h=42))])}, 'open' if call else 'shut')
    return Hud(None, Place(W, H, [(1, 1, box), (4, 4, W - 8, 36, top), (4, 41, r)]), pad=(0, 0, 0, 0), box=False)


CALL, LAST = [(1, 0), (0, 1), (0, 1), (1, 1), (1, 0)], [(0, 1), (1, 1), (1, 0), (1, 0), (0, 1)]


def fight(call, plates, hps):
    """One whole call and its answer: five flashes of two ticks, bright and then low, so that two on one side are told apart; then five lines falling."""
    out = {}
    for i, b in enumerate(call):
        for k, v in (('', 1), ('b', .2)): out[f'call{i + 1}{k}'] = hud(hps[0], *(v * x for x in b), call, plates, i + 1)
    for i, b in enumerate(call):
        for k, v in (('', .5), ('b', 1)): out[f'answer{i + 1}{k}'] = hud(hps[i], *(v * x if i < 5 - plates else 0 for x in b), call, plates, 5, i)
    return out


save(30960, idle=hud(600), early=hud(588, 0, 1, CALL, 5, 2), wait=hud(431), **fight(CALL, 2, (431, 431, 412, 398, 398)), rest=hud(371), low=hud(61, 1, 1, LAST, 0, 5, 1))
