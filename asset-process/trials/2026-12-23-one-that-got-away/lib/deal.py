import json,random,shutil,sys,re; from pathlib import Path
J=Path('E:/unified-scratch/night/whole7/judge'); KF=J/'keys.json'; K=json.loads(KF.read_text()) if KF.exists() else {}
def put(png,model,kind,piece,way,n):
    k=json.loads(Path(str(png)[:-4]+'.key.json').read_text()); tag=f'{Path(png).name}|{model}|{kind}'
    for c,q in K.items():
        if q['tag']==tag: return c
    c=''.join(random.Random("whole7"+tag).choices('bcdfghjkmnpqrstvwxz',k=6)); assert c not in K; shutil.copy(png,J/f'ask/{c}.png'); K[c]=dict(tag=tag,model=model,kind=kind,piece=piece,way=way,seed=n,cast=k['places'],place=k['ours']); KF.write_text(json.dumps(K,indent=0)); return c
if __name__=='__main__':          # deal.py kind piece,.. way,.. seeds
    kind,P,W,N=sys.argv[1:5]; out=[]
    for n in N.split(','):
        for p in P.split(','):
            for w in W.split(','):
                for m in('opus','fable'): out.append((put(J/kind/f'{p}-{w}-{n}.png',m,kind,p,w,n),m))
    print(' '.join(f'{c}:{m[0]}' for c,m in out))
