import sys,json,pathlib; sys.path.insert(0,'boss'); import body
F={'d':dict(body.FAT),'e':dict(body.FAT,tall=30,belly=1.12,wide=.9,neck=2)}
if len(sys.argv)>1: F={'e':dict(body.FAT)}
for n,p in F.items():
    d=pathlib.Path('forms')/n; d.mkdir(parents=True,exist_ok=True); s=body.build(p,bare=False,awake=n=='e'); s.finish().save(str(d/'model.bin')); print(n,len(s.F))
    json.dump(dict(name='form '+n,kind='creature',size=3,scale=128,ambient=0,contrast=0,build='../make.py',models=['model.bin'],peers=[4130,4120,642],clips={}),open(d/'asset.json','w'))
