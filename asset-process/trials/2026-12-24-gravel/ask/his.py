"""him and real ones in his place -> ask/pic: python ask/his.py NAME ACTOR [clip] [tag]"""
import json,sys; from pathlib import Path; from PIL import Image; from osrskit import kinds; from osrskit.asset import game
n,a=sys.argv[1:3]; e=json.load(open('lair/ensemble.json')); a=int(a) if a.isdigit() else str(Path(a).resolve()); size=game().npc(a)['size'] if isinstance(a,int) else json.load(open(Path(a)/'asset.json'))['size']; at=[12+(3-size)//2]*2
clip=sys.argv[3] if len(sys.argv)>3 else (game().npc(a)['animations'][0] if isinstance(a,int) else 'idle'); clip=int(clip) if str(clip).isdigit() else clip
e['when']={}; e['actors']=[dict(use=a,at=at,angle=0,clip=clip)]; e['land']=str(Path('lair/land.py').resolve()); 
for p in e['pieces']:
    if isinstance(p['use'],str): p['state']='taken'; p['use']=str((Path('lair')/p['use']).resolve())
D=Path('ask/w/his-'+n); D.mkdir(parents=True,exist_ok=True); json.dump(e,open(D/'ensemble.json','w')); a=kinds.fight(str(D)); w,h=a[0].size; c=Image.new('RGB',(w,2*h+4)); c.paste(a[0],(0,0)); c.paste(a[1],(0,h+4)); c.save(f'ask/pic/{n}.png'); print(n)
