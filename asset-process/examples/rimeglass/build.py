"""Rimeglass: body.py and wing.py draw it in the sculpt's space, pose.py says how it stands, clips.py how it moves."""
import sys; sys.path.insert(0,'.')
import numpy as np, frame as X, wing, body, pose
from parts import Drawn, both
from osrskit.rig import Rig
wing.place(); T=X.solve(pose.STANCE); K=pose.K; s=Drawn(); s._up=set()
body.trunk(s); body.bones(s); body.head(s); body.iron(s); both(lambda q,n:wing.wing(s,q,n))
floor=s.carry(T,K); s.shadow(235,200,10)
R=Rig('rimeglass'); PV={n:tuple(np.round(X.apply(T[n],X.J[n][1][None])[0]*K-(0,floor,0),2)) for n in X.J}
for n,(p,_) in X.J.items(): R.joint(n,p,PV[n])
R.pins(s); R.fade('light',[1]); m=s.finish(R.numbers())
m.even(3, hold=[(34, 2, 90), (34, 3, 66), (34, 2, 76), (35, 4, 46), (38, 1, 46)], at=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 255])          # chosen by eye, 22 December: before-after.png
m.d['face_skins']=[1 if p=='light' else 0 for p in s.part_of]; m.save('model.bin'); print({k:v for k,v in m.facts().items() if k in ('tris','verts','open_edges','height','width','length','colours')}); print({k:PV[k] for k in ('head','handL','footL','f1L','g1L')})
import os
if os.path.exists('clips.py'): exec(open('clips.py').read())
