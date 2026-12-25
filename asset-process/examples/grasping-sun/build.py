"""The Grasping Sun. shape.py draws it, stance.py stands it up, clips.py moves it."""
import sys, os; sys.path.insert(0,'.')
import numpy as np, stance as X
s,R,A=X.build(); s.shadow(250,200,20); s.L=['shade' if l==255 else l for l in s.L]; R.pins(s)       # the shadow has a joint of its own: he leaps
C0=np.mean([s.P[i] for f,q in zip(s.F,s.part_of) if q=='ring' for i in f],0); out=lambda c:np.array(c)-C0
for k in range(8): s.grain((f'arm{k}',f'fore{k}'),along=out,share=.4,step=4,run=4,seed=k)
s.grain('ring',along=lambda c:np.cross(np.array(c)-C0,(0,0,1)),share=.35,step=4,run=3,seed=20)
R.fade('eye',[s.glows['eye']]); [R.fade(f'sun{k}',[s.glows[f'sun{k}']]) for k in range(8)]
m=s.finish(R.numbers()); m.save('model.bin'); f=m.facts(); print({k:f[k] for k in('tris','verts','height','width','length','lowest','colours')})
if os.path.exists('clips.py'): exec(open('clips.py').read())
