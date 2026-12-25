from osrskit.scenery import game
g=game(); nm=g.names('obj'); D=g.objs()
keys=('viking_','troll_','death_','burthorpe','mountain','weiss','fur','hide','pelt','bearskin','rug')
out=[]
for i,n in nm.items():
    n=str(n).lower()
    if any(k in n for k in keys) and not any(s in n for s in ('wall','roof','door','stall','ship','boat','tree','rock','cave','water','dock','fence','sign','ladder','stair','poh','furnace')):
        out.append(f"{i} {D.get(i,{}).get('name','?')} {n}")
print(len(out)); print('; '.join(out)[:9000])
