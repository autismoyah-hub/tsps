import sys; sys.path.insert(0,'..')
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from world_blockout import outline, inside, UP
import math
MID=13.5; O=[(x*.96,y*.96) for x,y in outline(2)]
def ground(a,b): return UP if inside(a,b,O) or (abs(a)<1.7 and -22<b<-7) else 0 if math.hypot(a,b)<18.5 else 704
def tile(x,y):
    a,b=x-MID,y-MID; return dict(high=ground(a,b), rgb='0a0c0a' if math.hypot(a,b)>17 else '141812')
