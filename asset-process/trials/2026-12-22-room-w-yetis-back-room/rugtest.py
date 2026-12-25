import json
d=json.load(open('ensemble.json'))
P=[p for p in d['pieces'] if p['use'] not in (917,918,4365,937,938,939)]
# rotations as a real room lays this rug: SW 3, NW 0, NE 1, SE 2; sides west 3, north 0, east 1, south 2
for u,x,y,r in ((937,2,2,3),(938,3,2,2),(937,4,2,2),(937,2,3,0),(938,3,3,0),(937,4,3,1)): P.append(dict(use=u,at=[x,y],rot=r))
d['pieces']=P
json.dump(d,open('ensemble.json','w'),indent=1)
