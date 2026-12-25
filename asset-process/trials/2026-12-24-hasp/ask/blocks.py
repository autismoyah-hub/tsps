import sys,json; from pathlib import Path; sys.path.insert(0,'boss'); import body
B={'s1':lambda: body.build(1),'s2':lambda: body.build(2),'s3':lambda: body.build(3),'hasp':body.hasp,'d1':lambda: body.door(1),'d2':lambda: body.door(2),'d3':lambda: body.door(3)}
for n in sys.argv[1:] or B:
    d=Path('forms')/n; d.mkdir(parents=True,exist_ok=True); s=B[n](); s.finish(quiet=True).save(str(d/'model.bin')); print(n,len(s.F)); json.dump(dict(name=n,kind='creature',size=3,scale=128,ambient=0,contrast=0,build='x',models=['model.bin'],peers=[1362,4694,5775],clips={},spot='arena'),open(d/'asset.json','w'))
