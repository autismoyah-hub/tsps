"""Shared render helpers for R5 boards (client renderer craft_pose.exe, read-only use). UNTESTED tooling."""
import sys,os,subprocess,tempfile,ast,re
from pathlib import Path
from PIL import Image,ImageDraw,ImageChops
R5=Path(__file__).resolve().parent
B=R5.parent
OUTR=B.parent/'render/research-r5-weapons-deep'
sys.path[:0]=[str(B/'research-items'),str(B/'research-jagex-craft')]
import equip_board as E
BG='#191b1e'
font=E.font

def pose(entries,seq,frames,yaw=1792,cell=(360,380),focal=768,zoom=984,aim=115,pitch=128,crop=True):
    """rows[frame][entry] PIL cells, rendered by the client's own code."""
    w,h=cell
    with tempfile.TemporaryDirectory(dir=R5/'work') as tmp:
        args=[E.POSE,E.CACHE,Path(tmp)/'p.bmp','draw=actor',f'zoom={zoom}',f'pitch={pitch}',f'aim={aim}',f'yaw={yaw}',
              f'cell={w}x{h}']+([f'seq={seq}','frames='+','.join(map(str,frames))] if seq else ['frames=bind'])
        p=subprocess.run(args+list(entries),capture_output=True,text=True,env={**os.environ,'CRAFT_FOCAL':str(focal)})
        assert p.returncode==0,p.stderr
        assert not any(s in p.stdout+p.stderr for s in ['NOT APPLIED','WARNING']),p.stdout
        with Image.open(Path(tmp)/'p.bmp') as bmp: sheet=bmp.convert('RGB')
    nf=len(frames) if seq else 1
    cells=[sheet.crop((k*w,i*h,(k+1)*w,(i+1)*h)) for i in range(nf) for k in range(len(entries))]
    if crop:
        boxes=[ImageChops.difference(im,Image.new('RGB',im.size,im.getpixel((0,0)))).getbbox() for im in cells]
        boxes=[b for b in boxes if b]
        box=(max(0,min(b[0] for b in boxes)-3),max(0,min(b[1] for b in boxes)-3),min(w,max(b[2] for b in boxes)+3),min(h,max(b[3] for b in boxes)+3))
        cells=[im.crop(box) for im in cells]
    return [cells[i:i+len(entries)] for i in range(0,len(cells),len(entries))]

def info(seq):
    out=subprocess.check_output([E.POSE,E.CACHE,'info',str(seq)],text=True)
    return ast.literal_eval(re.search(r'lengths=(\[[^\]]+\])',out)[1])

def grid(title,colnames,rows,dest,subtitle=None,label_w=170,notes=None):
    """rows: [(label, [cells])]. notes: list of strings printed under the grid."""
    stride=max(150,max(im.width for _,c in rows for im in c)+12)
    H=sum(max(im.height for im in c)+14 for _,c in rows)
    nh=0 if not notes else 22*len(notes)+20
    top=86 if subtitle else 64
    page=Image.new('RGB',(label_w+stride*len(colnames)+10,top+26+H+nh),BG)
    d=ImageDraw.Draw(page)
    d.text((12,8),title,font=font(24,True),fill='#faf6ed')
    if subtitle: d.text((12,40),subtitle,font=font(15),fill='#c9c3b6')
    for k,n in enumerate(colnames): d.multiline_text((label_w+k*stride+4,top),n,font=font(15,True),fill='#ebcc96')
    y=top+26+(18 if any('\n' in n for n in colnames) else 0)
    page2=page
    for lab,cells in rows:
        h=max(im.height for im in cells)
        d.multiline_text((12,y+max(0,h//2-18)),lab,font=font(14),fill='#ddd8cc')
        for k,im in enumerate(cells):
            page.paste(im,(label_w+stride*k+(stride-im.width)//2,y+(h-im.height)//2))
        y+=h+14
    if notes:
        for i,n in enumerate(notes): d.text((12,y+6+22*i),n,font=font(15),fill='#e8e2d4')
    page.save(dest)
    return page
