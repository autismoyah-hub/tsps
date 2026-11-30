"""board-01-bow-rear-fire-autopsy.png. UNTESTED."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys,json
sys.path.insert(0,_AP.fix(r'<ROOT>\studies\research-r5-weapons-deep'))
from rlib import *
import numpy as np
sys.path[:0]=[_AP.fix(r'<ROOT>\studies\research-weapons-craft'),_AP.fix(r'<ROOT>\tools')]
import wlib as W
CAL=_AP.fix(r'<ROOT>\render\weapon-caldera-bow-final\male-worn.bin')
FIX=str(R5/'models/caldera-r5fix-male-worn.bin')
ent=[f'model:{CAL}@weapon',f'model:{FIX}@weapon','item:20997','item:25865']
names=['Before (Sitting i)','After (roll -38°, string -9 u)','Twisted bow 20997','Bow of faerdhinen 25865']
FR=[0,3,4,5,7]
fx=json.loads((R5/'data/fix-final.json').read_text())

def endon(models,size=230):
    """bind pose looked at down the long axis (z): x right, y up, world. One panel per model."""
    out=[]
    cols=[(235,140,60),(120,220,140),(200,200,200),(150,210,230)]
    for (n,m),c in zip(models,cols):
        A=W.arrays(m); V=A['V']
        im=Image.new('RGB',(size,size),'#24272b'); d=ImageDraw.Draw(im)
        s=size/70; cx,cy=-31,104
        P=lambda p:((p[0]-cx)*s+size/2,size/2-(p[1]-cy)*s)
        for f in A['F']:
            d.polygon([P(V[i]) for i in f],outline=c)
        hand=(-30.8,96.3)
        x,y=P(hand); d.ellipse((x-6,y-6,x+6,y+6),outline='#ff4040',width=2)
        d.line([P((-31,60)),P((-31,150))],fill='#ff404080')
        d.text((6,4),n,font=font(13,True),fill='#faf6ed')
        d.text((6,size-20),'end-on bind, x→ y↑; red = hand 27',font=font(11),fill='#bbb')
        out.append(im)
    return out

rows=[]
for yaw,vn in [(1024,'REAR'),(1280,'REAR 3/4\n(owner clip)'),(1792,'FRONT 3/4')]:
    cells=pose(ent,426,FR,yaw=yaw,cell=(300,330),focal=640)
    # transpose: one row per model, frames as columns
    for k,n in enumerate(names):
        rows.append((f'{vn}\n{n}',[cells[i][k] for i in range(len(FR))]))
one=pose(ent,426,[4],yaw=1280,cell=(130,122),focal=256)[0]
up=[im.resize((im.width*2,im.height*2),Image.NEAREST) for im in one]
rows.append(('REAR 3/4 1× (x2 nearest)\nframe 4, cols = models\nBefore|After|Tbow|Bowfa',up+[Image.new('RGB',(4,4),BG)]))
models=[('Before',W.from_bin(CAL)),('After',W.from_bin(FIX)),('Twisted bow',W.worn(20997)),('Bowfa',W.worn(25865))]
rows.append(('BIND, end-on\n(down long axis)\nBefore|After|Tbow|Bowfa',endon(models)+[Image.new('RGB',(4,4),BG)]))
P=fx['posed']
def rng(k,key): v=[r[key] for r in P[k]]; return f'{min(v):+.2f}..{max(v):+.2f}'
notes=['ROOT CAUSE (UNTESTED until owner judges): Caldera\'s bow plane is rolled 37.8° about its own long axis in bind. Jagex bows keep tips + belly in the hand\'s plane (x = hand x).',
 f'Posed Fire 426 cos(grip bulges AWAY from archer): Before {rng("Caldera before","cos_bulge_archer")} | After {rng("Caldera after","cos_bulge_archer")} | Tbow {rng("Twisted bow 20997","cos_bulge_archer")} | Bowfa {rng("Bowfa 25865","cos_bulge_archer")} | Venator {rng("Venator 27610","cos_bulge_archer")}',
 f'String toward archer: Before {rng("Caldera before","cos_string_archer")} (string sits BESIDE the bow, read as target-side from behind) | After {rng("Caldera after","cos_string_archer")}',
 'Why it was rolled: an in-plane string passes through the bow forearm (roll-only copy: 24/26/46 string-face crossings in walk/run/fire). Fix keeps the string 9 u lateral.',
 f'After crossings: stand/walk/run 0, Fire 426 frames 1-9 0; frame 0 (80 ms) 8 string triangles graze the upper arm. Labels 50/29, faces, colours unchanged; weaponcheck PASS.']
grid('Caldera Ash-Wing Bow  /  Fire 426 rear-view autopsy  (frames 0 3 4 5 7)',[f'frame {f}' for f in FR],rows,OUTR/'board-01-bow-rear-fire-autopsy.png',
     subtitle='Before = Sitting i male-worn.bin.  After = R5 copy (research-r5-weapons-deep/models/caldera-r5fix-male-worn.bin).  Client renderer, rev 239, 2x lens.  UNTESTED',label_w=230,notes=notes)
