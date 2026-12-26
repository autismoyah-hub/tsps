from osrskit.gear import *
for i in (4704,):
    for s in 'mf':
        m=worn(i,s); V=up(m.V); print(i,item(i)['name'],s,len(m.F),'x',V[:,0].min(),V[:,0].max(),'up',V[:,1].min(),V[:,1].max(),'back',V[:,2].min(),V[:,2].max(),'labels',set(m.L.tolist()),'pri',m.d['priorities'],m.d['priority'],[k for k in item(i) if k in('offsets','wear_offset','wear_positions','hides')], item(i).get('wear_positions'))
print({k:v for k,v in item(4704).items() if v})
