"""Wrackhaven Salvage: the window where a drowned town buys what is brought up from the sea bed. Its one thing: the town stands in the window,
cut through, under water; what is handed in pushes the water down, and the next house comes up dry."""
import sys; sys.path.insert(0, '.')
from osrskit.ui import *
from town import town

GROUP = 30900
# name, item, pays
GOODS = [('Wreck timber', 32847, 45), ('Red coral', 31484, 120), ('Seaweed', 21504, 8), ('Oyster pearls', 413, 400), ('Sealed bottle', 31992, 900)]
NEED = {'Smithy': [30, 12, 15, 6, 3], 'Chapel': [40, 8, 30, 10, 2]}
HOUSE = ['Smithy', 'Chapel']                              # the third and fourth houses; two stand at the start
CW, CH, MH = 90, 92, 92


def card(i, need, have, tick):
    name, item, pay = GOODS[i]; done = need == 0; k = min(have, need); on = i in tick
    frame = Swap(f'frame{i}', {'up': Box('dark bevel', w=CW, h=CH), 'on': Box('light bevel', w=CW, h=CH)}, 'on' if on else 'up')
    mark = Swap(f'tick{i}', {'no': Icon(1215), 'yes': Icon(1217), 'done': Icon(1210), 'none': Spacer(17, 17)}, 'done' if done else 'yes' if on else 'no' if have else 'none')
    lines = [(50, Swap(f'want{i}', {'n': Label(f'Needs {need}', 'p11', 'parchment', room='Needs 40', name=f'need{i}'), 'done': Label('Filled', 'p11', 'green')}, 'done' if done else 'n')),
             (63, Swap(f'have{i}', {'some': Label(f'You have {have}', 'p11', 'white', room='You have 99', name=f'carried{i}'), 'none': Label('You have 0', 'p11', 'grey'), 'give': Label(f'Give {k}', 'p11', 'green', room='Give 40', name=f'giving{i}')}, 'give' if on else 'some' if have else 'none')),
             (76, Swap(f'pay{i}', {'each': Label('' if done else f'{pay} gp each', 'p11', 'light_orange', room='900 gp each', name=f'price{i}'), 'sum': Label(f'{k * pay:,} gp', 'p11', 'yellow', room='9,999 gp', name=f'value{i}')}, 'sum' if on else 'each'))]
    parts = [(0, 0, frame), (0, 4, CW, 13, Swap(f'good{i}', {'yes': Label(name, 'p11', 'orange', name=f'title{i}'), 'no': Label(name, 'p11', 'grey', name=f'titleoff{i}')}, 'yes' if have or done else 'no')), ((CW - 36) // 2, 17, Slot(item, 1, f'slot{i}')), (69, 22, 17, 17, mark)]
    parts += [(3, y, CW - 6, 13, p) for y, p in lines]
    return Zone(CW, CH, Place(CW, CH, parts), ('Choose', 'Give-1', 'Give-5', 'Give-X'), f'card{i}')


def button(name, text, w, state, font='p12'):
    """One button in four looks: not to be had, at rest, pointed at, pressed."""
    def face(look, fam, colour, dy=0): return Box(fam, Place(w, 28, [(0, dy, w, 28, Label(text, font, colour, name=f'{name}.{look}.text'))]), (0, 0, 0, 0), w, 28)
    return Zone(w, 28, Swap(f'{name}.look', {'off': face('off', 'dark bevel', 'grey'), 'up': face('up', 'dark bevel', 'orange'), 'over': face('over', 'light bevel', 'white'), 'down': face('down', 'medium bevel', 'white', 1)}, 'off' if state == 'gone' else state), ('Select',), name, hidden=state == 'gone')


def paid(on, coins=0, goods=0, line=''):
    """What stands where the goods were, after a hand-in."""
    parts = [(0, 0, Box('light bevel', w=468, h=MH)), (0, 5, 468, 18, Label('The town thanks you', 'b12', 'orange')),
             (86, 31, Box('dark bevel', w=54, h=46)), (95, 38, Slot(1004 if on else None, 1, 'coinslot')),
             (154, 29, 200, 18, Label(f'{coins:,} coins', 'b12', 'yellow', 'left', room='99,999 coins', name='coins')),
             (154, 47, 280, 16, Label(f'for {goods} goods from the sea bed.', 'p12', 'white', 'left', room='for 99 goods from the sea bed.', name='paidfor')),
             (154, 63, 280, 16, Label(line, 'p12', 'sky', 'left', room='The water falls. 66 of 66 are in.', name='paidline'))]
    return Place(468, MH, parts)


def risen(on):
    """The house that has just come up: what it gives, and what the town wants next."""
    parts = [(0, 0, Box('light bevel', w=468, h=MH)), (0, 6, 468, 18, Label('The Smithy stands dry!', 'b12', 'yellow', name='risen.title', room='The Counting house stands dry!')),
             (14, 28, 260, 16, Label('Its forge is lit again. You may', 'p12', 'white', 'left', name='risen.line1')),
             (14, 44, 260, 16, Label('smelt and smith here on the quay.', 'p12', 'white', 'left', name='risen.line2')),
             (14, 67, 260, 16, Label('Next, the town raises the Chapel.', 'p12', 'sky', 'left', name='risen.next')),
             (282, 25, Box('dark bevel', w=172, h=60)), (282, 31, 172, 13, Label('The smith now sells', 'p11', 'orange', name='risen.sells')),
             (292, 48, Slot(2347 if on else None, 1, 'gift0')), (330, 48, Slot(2349 if on else None, 1, 'gift1')), (368, 48, Slot(2351 if on else None, 1, 'gift2')), (406, 48, Slot(2353 if on else None, 1, 'gift3'))]
    return Place(468, MH, parts)


def window(dry=2, given=18, need=(22, 10, 9, 5, 2), have=(12, 3, 27, 0, 1), tick=(), hand=None, every=None, mid='goods', msg=None, coins=0, goods=0, line='', total=None, was=None):
    house = HOUSE[dry - 2]; total = total or sum(NEED[house]); gain = sum(min(h, n) for i, (h, n) in enumerate(zip(have, need)) if i in tick); pay = sum(min(have[i], need[i]) * GOODS[i][2] for i in tick)
    can = any(min(h, n) for h, n in zip(have, need))
    hand = hand or ('up' if gain else 'off'); every = 'gone' if mid != 'goods' else every or ('up' if can else 'off')
    if msg is None: msg = f'{gain} goods for {pay:,} coins.' if gain else f'{total - given} more goods raise the {house}.' if can else 'They need nothing you carry.' if any(have) else 'Nothing to give. Try the wrecks.'
    full = can and all(i in tick for i, (h, n) in enumerate(zip(have, need)) if min(h, n))
    cards = Row([card(i, need[i], have[i], tick) if mid == 'goods' else card(i, need[i], 0, ()) for i in range(5)], 4)
    if mid != 'goods': cards = Row([blank(card(i, need[i], 0, ()), i) for i in range(5)], 4)
    middle = Swap('mid', {'goods': cards, 'paid': paid(mid == 'paid', coins, goods, line), 'risen': risen(mid == 'risen')}, mid)
    foot = Row([Label(msg, 'p12', 'white', room='88 goods for 88,888 coins.', name='msg', grow=1), button('all', 'Clear all' if full else 'Tick all', 70, every), button('hand', 'Hand in' if mid == 'goods' else 'Carry on', 104, hand, 'b12')], 4)
    top = town(dry, given / total, f'{total - given} to go' if total > given else 'dry!', (given + gain) / total if gain else None, None if was is None else was / total, cheer=mid == 'risen')
    return Window('Wrackhaven Salvage', 488, 320, Col([top, middle, foot], 4), pad=(10, 40, 10, 10))


class blank(Node):
    """A card that is behind another panel: its slot is left unfilled."""
    def __init__(self, c, i): self.c = c; self.c.inner.parts = [(*q[:-1], Slot(None, 1, f'slot{i}') if isinstance(q[-1], Slot) else q[-1]) for q in c.inner.parts]
    def size(self): return self.c.size()
    def put(self, k, up, x, y, w, h): self.c.put(k, up, x, y, w, h)


FULL = dict(given=43, need=(10, 7, 0, 5, 1))           # seaweed is filled, one bottle still wanted
REST = dict(given=43, need=(10, 7, 0, 5, 1), have=(14, 9, 18, 6, 1), tick=(0, 1, 3, 4))
save(GROUP,
     open=window(),
     empty=window(have=(0, 0, 0, 0, 0)),
     one=window(tick=(0,)),
     ticked=window(tick=(0, 1)),
     hover=window(tick=(0, 1), hand='over'),
     press=window(tick=(0, 1), hand='down'),
     fall=window(given=25, was=18, need=(10, 7, 9, 5, 2), have=(0, 0, 27, 0, 1), mid='paid', coins=900, goods=15, line='The water falls: 33 of 66 are in.', hand='up', msg='Coins are in your pack.'),
     paid=window(given=33, was=18, need=(10, 7, 9, 5, 2), have=(0, 0, 27, 0, 1), mid='paid', coins=900, goods=15, line='The water falls: 33 of 66 are in.', hand='up', msg='Coins are in your pack.'),
     after=window(given=33, need=(10, 7, 9, 5, 2), have=(0, 0, 27, 0, 1)),
     all=window(given=33, need=(10, 7, 9, 5, 2), have=(0, 0, 27, 0, 1), tick=(2, 4)),
     filled=window(**FULL, have=(0, 0, 18, 0, 0)),
     last=window(**REST),
     lastpress=window(**REST, hand='down'),
     drain=window(given=55, was=43, need=(10, 7, 0, 5, 1), have=(0, 0, 0, 0, 0), mid='paid', coins=4190, goods=23, line='The water falls: 66 of 66 are in.', hand='up', msg='Coins are in your pack.'),
     drained=window(given=66, was=43, need=(0, 0, 0, 0, 0), have=(0, 0, 0, 0, 0), mid='paid', coins=4190, goods=23, line='The water falls: 66 of 66 are in.', hand='up', msg='Coins are in your pack.'),
     risen=window(dry=3, given=0, need=NEED['Chapel'], have=(0, 0, 0, 0, 0), mid='risen', hand='up', msg='The water drops to the Chapel.'),
     chapel=window(dry=3, given=0, need=NEED['Chapel'], have=(6, 0, 4, 1, 0)))
