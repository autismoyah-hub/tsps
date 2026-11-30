import json,sys,hashlib
from pathlib import Path
from PIL import ImageChops
D=Path(__file__).parent.resolve();R=D.parents[1]/'render'/D.name
sys.path[:0]=[str(D.parent/n) for n in ('research-boss-motion-v2','research-jagex-craft')]
import inscene_compare as C
I=C.I;C.ARENA_CACHE=D/'arena-frames';I.CACHES=D/'cache'/hashlib.sha256(b''.join(p.read_bytes() for p in sorted(D.glob('seq_*/*.dat')))).hexdigest()[:12]
I.Q.L.cmesh.DATA=D/'decode';I.Q.L.cmesh.DATA.mkdir(exist_ok=True)
cache=I.pack_submission(D/'submission.json')['cache'];pure=D.parent/'w3-boss-valkyrion-stage3-v2'
jobs=[('stand',cache,16420,3,'seq=29320@0',1),('windup',cache,16420,3,'seq=29321@0',13),('impact',cache,16420,3,'seq=29321@0',25),('death',cache,16420,3,'seq=29322@0',25),('pure',Path((pure/'cache.txt').read_text()),16940,3,'',1),('sol',I.SOURCE,12821,3,'',1),('rear',cache,16420,3,'seq=29320@0',1)]
stats={}
jobs=[(n,Path((pure/'cache.txt').read_text()) if n=='sol' else src,i,s,q,t) for n,src,i,s,q,t in jobs]
for name,src,npc,size,seq,t in jobs:
    stage=I.stage('colosseum',size);bx,by=stage['boss'];cx,cy=stage['centre']
    for hi in [False,True]:
        focal=1900 if hi else 256
        scratch=D/'captures'/name;angle=1120 if name=='rear' else 130
        for attempt in range(4):
            lines=['plane 0',*I.camera_lines((cx,cy),0,140,1050,350 if name=='sol' else 145,1,focal),'pin']
            lines[1]='size 1250 1050' if hi else 'size 512 334'
            im=C.run_arena(src,lines+[f'npc {npc} {bx} {by} {angle} {seq}'.strip()],[t],scratch,'actor')[t]
            blank=C.run_arena(src,lines,[t],scratch,'plate')[t]
            box=ImageChops.difference(im,blank).getbbox()
            if not box:raise ValueError((name,t))
            span=max(box[2]-box[0],box[3]-box[1])
            if not hi or abs(span-550)<=2:break
            focal=round(focal*550/span)
        assert min(box[:2])>0 and box[2]<im.width and box[3]<im.height,(name,hi,box,im.size)
        if hi:
            x,y,b,h=box;im=im.crop((x-10,y-10,b+10,h+10))
        key=name+('-550' if hi else '-1x');im.save(R/(key+'.png'));stats[key]=dict(box=box,focal=focal,cycle=t,angle=angle,span=span)
        (D/'camera.json').write_text(json.dumps(stats,indent=2))

