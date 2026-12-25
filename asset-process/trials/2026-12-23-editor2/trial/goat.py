import contextlib,io,numpy as np
from osrskit import skeleton,check
from osrskit.asset import game,read_clip
g=game()
for npc in (4117,2790,12986,2837):
    d=g.npc(npc); m=g.body(npc); V=(m.V*[1,-1,1])[np.unique(m.F[m.solid()])]; print(npc,d['name'],d['size'],V.min(0),V.max(0),d['animations'][0],d['animations'][3])
    ns={}; src=open('tree/examples/first-blockout/build.py').read().split('m = s.finish()')[0]
    with contextlib.redirect_stdout(io.StringIO()): exec(src,ns)
    s=ns['s']; P=np.array(s.P,float); lo,hi=P.min(0),P.max(0); a,b=V.min(0),V.max(0); s.P=[tuple(np.round((p-[0,lo[1],lo[2]])/[max(hi[0],1),hi[1]-lo[1],hi[2]-lo[2]]*[max(-a[0],b[0]),b[1]-a[1],b[2]-a[2]]+[0,a[1],a[2]]).astype(int)) for p in P]
    out=skeleton.wear(s,npc); f=s.finish(quiet=True); 
    for q in (0,3): r=check.motion(f,read_clip(d['animations'][q]),d['scale']); w=check.motion(m,read_clip(d['animations'][q]),d['scale']); print('  ours',r['over_2x'],r['widest'],r['folded_over'],' real',w['over_2x'],w['widest'],w['folded_over'])
