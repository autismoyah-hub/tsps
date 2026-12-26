"""where is up in the bowl when it is carried (2040 standing, 2041 walking)?"""
import numpy as np
from osrskit.gear import *
from osrskit import stage
from osrskit.overlay import Overlay
m=worn(4704); V=up(m.V); 
s=stage.Scene(None,'arena')
a=s.player('4704',off=(0,0),angle=256,stand=2040,walk=2041)
for v in ('front34','side','rear34','play'): s.shoot(v,v,[0],1,4,near=4,up=110)
r=s.run(); stage.grid([[r[v][0] for v in ('front34','side','rear34','play')]],'D:/work/_area/holdfast/things/bowl2040.png')
for i in np.argsort(V[:,1]): print(V[i].round().tolist(),end=' ')
