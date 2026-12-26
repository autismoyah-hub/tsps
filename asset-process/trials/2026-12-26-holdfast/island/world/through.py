"""through.py [NAME]: the whole of Holdfast by mouse and keys only, from the landing to the last thing, filmed. Prints what the game says and what one has."""
import threading
from walker import *
from h import GAL
NAME = sys.argv[1] if len(sys.argv) > 1 else 'through'; T0 = time.time(); PARTS = []
def part(n, ms):
    def go():
        for i in range(ms // 45000):
            film(f'{NAME}-{n}{i:02}', 45000)
    def film(d, ms):
        PARTS.append(d)
        try: urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:47891/' if GAL else 'http://127.0.0.1:47921/', data=json.dumps([{'film': {'name': d, 'ms': ms}}]).encode()), timeout=ms / 1000 + 60).read()
        except Exception as e: print(d, e)
    threading.Thread(target=go, daemon=True).start()
def note(*a): print(f'{time.time() - T0:5.0f}s', *a, '|', S()['at'], 'light' if S()['light'] else '-', S()['said'], flush=True)
LG = open(f'{NAME}.trace', 'w')
def tr():
    last = None
    while True:
        try: q = S()
        except Exception: continue
        if q['tick'] != last: last = q['tick']; print(q['tick'], q['beat'], tuple(q['at']), 'L' if q['light'] else '-', 'open' if q['open'] else 'lee', 'B' if q['busy'] else '', q['still'], q['clicks'][-1:], file=LG, flush=True)
        time.sleep(.1)
threading.Thread(target=tr, daemon=True).start()
cmd('holdfast blank'); print(LG.name) if 0 else None; cmd('holdfast dark'); time.sleep(1); run('holdfast'); time.sleep(2); turn(1848, 250); part('all', 900000); time.sleep(1); note('landing', S()['done'])
walk((55, 38), r=1.6); talk('Tove'); say('Space', '1', 'Space', 'Space', '1', 'Space', 'Space'); note('Tove')
walk((50, 34), r=1.5); turn(1748, 250); talk('Ragna'); shot('p-ragna'); say('Space', 'Space', '1', 'Space', 'Space', 'Space', 'Space', '1', 'Space', 'Space', 'Space'); time.sleep(1); note('Ragna'); shot('p-light')
turn(1748, 270); print(round(round_(2, 7)), 's for six lamps'); round_(2, 7) if not all(S()['lamps'][:8]) else 0; note('six burn', S()['lamps'])
u = FOLK['Ulla']; reach((9, 40)) ; talk('Ulla'); shot('p-ulla'); say('Space', 'Space', '1', 'Space', 'Space'); note('Ulla')
for k in range(9):
    if not alight(): continue
    light(8); time.sleep(.8); note('ninth')
    if S()['still']: break
for i in range(3): time.sleep(5); shot(f'p-still{i}')
turn(256, 260); walk((16, 41)); shot('p-cow'); talk('Cowherd', 60, 1); shot('p-cow2'); note('cow')
walk((39, 33), (48, 32), r=1.5); note('village'); shot('p-village'); walk((49, 29), r=1.6); talk('Orm'); shot('p-orm-still'); say('Space', 'Space', 'Space')
walk((55, 38), r=1.5); talk('Tove'); shot('p-tove-still'); say('Space', 'Space'); print('door', px(*T(54, 39), 60)); use(54, 40, 60, 3); shot('p-door'); note('door')
walk((50, 35), r=1.5); turn(1900, 230); shot('p-quiet1')
while S()['still']: time.sleep(.5)
time.sleep(1.5); shot('p-again'); note('again', S()['lamps']); time.sleep(9); note('lamps', S()['lamps'])
walk((50, 34), r=1.5); talk('Ragna'); shot('p-hood'); say(*['Space'] * 4); note('hood')
walk((50, 30)); turn(0, 250); talk('Orm'); shot('p-foothold'); say(*['Space'] * 5); note('foothold'); talk('Orm'); shot('p-after'); say('Space', 'Space', 'Space')
walk((55, 38), r=1.6); talk('Tove'); shot('p-tove'); say('Space', 'Space', 'Space'); note('end', S()['done']); shot('p-end')
walk((54, 35), r=1.6); turn(0, 250); use(59, 30, 20, 9); print("after the boat", me()); shot('p-boat'); note('boat')
