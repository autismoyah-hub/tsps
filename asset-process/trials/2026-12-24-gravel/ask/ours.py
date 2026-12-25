"""our eight, awake, each in his place, by the kit's two cameras -> ask/pic/our-NAME.png"""
import json,sys,fnmatch,os; from pathlib import Path; from PIL import Image; from osrskit import kinds
S=Path('D:/work/asset-unified/projects/osrs-assets/unified/trials'); W=Path('.').resolve(); G=S.parent
O={'leaven':(S/'2026-12-24-old-leaven','ensemble.json','boss',(11,10),(13,6),'wake'),'fish':(S/'2026-12-23-one-that-got-away','ensemble.json','boss',(13,13),(15,10),'wake'),
'crossing':(S/'2026-12-23-whole-crossing','awake.json','boss',(11,15),(13,9),None),'unshorn':(S/'2026-12-23-unshorn','awake.json','boss',(11,12),(13,6),None),'brock':(S/'2026-12-23-fresh-boss','ensemble.json','boss',(11,11),(13,6),None),
'ferryman':(S/'2026-12-23-quiet-ferryman','ensemble.json',G/'examples/ferryman',(11,11),(13,7),None),'tea':(S/'2026-12-24-tea-giant','ensemble.json','boss',(12,11),(13,5),'wake'),'toothwalker':(S/'2026-12-22-whole-toothwalker','ensemble.json','boss',(12,12),(13,6),None)}
def make(n):
    t,f,boss,at,pl,wake=O[n]; L=t/'lair'; e=json.load(open(L/f,encoding='utf8')); st={}
    for c,p,s in ([r[:3] for r in sorted(e.get('when',{}).get(wake,[]),key=lambda r:r[0])] if wake else []): st[p]=s
    K=[]
    for p in e['pieces']:
        if isinstance(p['use'],str):
            for q,s in st.items():
                if fnmatch.fnmatch(p['use'],q) or fnmatch.fnmatch(Path(p['use']).name,q): p['state']=s if s else p.pop('state',None)
            if p.get('state') is None: p.pop('state',None)
            p['use']=str((L/p['use']).resolve())
        K.append(p)
    e['pieces']=K; b=str((t/boss).resolve()) if isinstance(boss,str) else str(boss)
    if at: e['actors']=[dict(use=b,at=list(at),angle=0,clip='idle')]
    elif e.get('actors'):
        for a in e['actors']: a['use']=str((L/a['use']).resolve()) if isinstance(a['use'],str) else a['use']
    if pl: e['players']=[dict(at=list(pl),angle=1024)]
    e['land']=str(L/e.get('land','land.py')); e['when']={}; e['effects']=[]; D=W/'ask/w'/n; D.mkdir(parents=True,exist_ok=True); json.dump(e,open(D/'ensemble.json','w')); print(n,'actors',[(a['use'][-40:],a['at']) for a in e.get('actors') or []],'players',e.get('players')); return D
if __name__=='__main__':
    for n in sys.argv[1:] or O:
        D=make(n)
        try: a=kinds.fight(str(D))
        except BaseException as x: print(n,'FAILED',repr(x)[:300]); continue
        w,h=a[0].size; c=Image.new('RGB',(w,2*h+4)); c.paste(a[0],(0,0)); c.paste(a[1],(0,h+4)); c.save(f'ask/pic/our-{n}.png'); print(n,'ok',flush=True)
