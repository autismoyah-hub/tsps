from sections import *
from PIL import ImageFont
import json
def read(n):return json.loads((D/n).read_text())
A=read('contacts.json');cam=read('camera.json');cross=read('crossings.json');clean=read('clean.json')
bg='#12212a';panel='#1c303b';white='#e9f1f0';dim='#b7cbce';amber='#eeb770';mint='#73d5cb';red='#ff7273'
def font(size,bold=False):return ImageFont.truetype('segoeuib.ttf' if bold else 'segoeui.ttf',size)
def txt(x,y,s,size=22,fill=white,bold=False):g.text((x,y),s,font=font(size,bold),fill=fill)
def paste(path,x,y,w,h):
    a=Image.open(path).convert('RGB')
    if a.width>w or a.height>h:a.thumbnail((w,h),Image.Resampling.LANCZOS)
    im.paste(a,(x+(w-a.width)//2,y+(h-a.height)//2))
def section_panel(n,z,x,y,w,h):
    m=np.load(D/(n+'.npz'));s=section(m['v'],m['f'],z)
    if not s:return
    allp=np.concatenate(s);lo=allp.min((0,1));hi=allp.max((0,1));scale=min((w-45)/(hi-lo)[0],(h-58)/max(.05,(hi-lo)[1]));center=(hi+lo)/2
    for p in s:
        for a,b in p:g.line([tuple((a-center)*scale+[x+w/2,y+h/2+9]),tuple((b-center)*scale+[x+w/2,y+h/2+9])],fill=amber,width=2)
    txt(x+6,y+3,f'Horizontal section   z {z:+.3f}',17,dim)
im=Image.new('RGB',(1800,2110),bg);g=ImageDraw.Draw(im)
txt(44,24,'TRELLIS.2   /   Where the sculpts join',41,white,True)
txt(46,82,'Gold marks secondary components. Cyan traces a local welded-edge path. Red marks boundary edges, enlarged for visibility.',22,dim)
notes={
'valkyrion':('Glaive joins grip and shin. Buckler joins forearm. Cape joins upper back.','Lower cape and boots have clearance. No thigh or lower blade–cape path in the tested boxes.',[.029,-.265]),
'ignithrax':('The snout joins across the jaws. Wing roots join the back.','Four distinct paw sections. Upper sail sample contains open edges. The hind paw pair sits slightly higher.',[-.291,.169]),
'charybdon':('Both inner talons have paths into the ribs. Jaw and central ribs also connect.','Inner talons clear the outer forearms distally. Four planted limb sections remain distinct.',[-.130,-.392])}
for row,(name,note) in enumerate(notes.items()):
    y=146+row*553;a=A[name];g.rounded_rectangle((32,y,1768,y+526),radius=13,fill=panel)
    txt(55,y+15,name.title(),33,white,True)
    w=a['welded'];txt(340,y+24,f"{a['raw']['components']:,} imported islands   →   {w['components']} welded     |     {w['nonmanifold']} non-manifold edges     |     {a['self_intersection_nonincident_pairs']} crossing pairs",21,dim)
    atlas=Image.open(D/(name+'-atlas.png')).convert('RGB');ad=ImageDraw.Draw(atlas)
    for test in a['contact_probes'].values():
        path=np.array(test['path'])
        if len(path)>1:
            for i,(h,v) in enumerate([(0,2),(1,2),(0,1)]):
                pts=np.stack([420*i+210+350*path[:,h],210-350*path[:,v]],axis=1);ad.line([tuple(p) for p in pts],fill=mint,width=3)
    mesh=np.load(D/(name+'.npz'));v=mesh['v'];bd=mesh['boundary']
    for p in v[bd].mean(1):
        for i,(a0,b) in enumerate([(0,2),(1,2),(0,1)]):
            x0=420*i+210+350*p[a0];y0=210-350*p[b];ad.ellipse((x0-1,y0-1,x0+1,y0+1),fill=red)
    atlas.thumbnail((1100,350),Image.Resampling.LANCZOS);im.paste(atlas,(80,y+61));section_panel(name,note[2][0],1230,y+68,500,140);section_panel(name,note[2][1],1230,y+218,500,140)
    # Place the notes below the silhouettes, preserving the source axes in the standalone atlases.
    g.rectangle((49,y+415,1740,y+519),fill=panel);txt(56,y+420,note[0],23,white,True);txt(56,y+460,note[1],21,dim)
txt(46,1810,'Thickness is the first opposing-surface hit along an inward normal. Overlapping inner skins can shorten this distance.',22,dim)
txt(46,1851,'Contact bounds, shortest paths, raw and welded counts, thickness distributions and foot heights are recorded in metrics.json.',21,mint)
txt(46,1910,'Rigging readiness',25,white,True)
for i,(name,test,issue) in enumerate([('Valkyrion','Native motion tested','Grip, shoulder and cape intersections persist under load.'),('Ignithrax','Topology only','Jaw needs an internal cut. Repair wing boundaries before a flap trial.'),('Charybdon','Topology only','Talons need independent rib sockets. The skull and jaw need separate articulation surfaces.')]):
    yy=1956+42*i;txt(48,yy,name,20,white,True);txt(310,yy,test,20,mint);txt(660,yy,issue,20,dim)
im.save(R/'board-01-n6-fused-parts-audit.png')
im=Image.new('RGB',(2480,2760),bg);g=ImageDraw.Draw(im)
txt(32,20,'Valkyrion   /   Native articulation trial',42,white,True)
txt(33,79,'Revision 239  ·  Fortis Colosseum  ·  Close views fitted optically to 550 px maximum span  ·  Default-lens frames shown pixel for pixel',24,dim)
poses=[('stand','Rest','rest',0),('windup','Cleave wind-up','cleave',2),('impact','Thrust impact','cleave',4),('death','Death collapse','death',4)]
for i,(n,label,k,j) in enumerate(poses):
    x=21+i*615;txt(x+10,140,label,32,white,True)
    paste(R/('blender-'+n+'.png'),x,197,600,600)
    txt(x+6,811,'Blender   /   solid with edge overlay',20,dim)
    paste(R/(n+'-550.png'),x,866,600,575)
    txt(x+5,1450,f"Client   /   {cam[n+'-550']['span']} px span",21,dim)
    paste(R/(n+'-1x.png'),x,1500,600,334)
    r=cross[k][j];txt(x+5,1845,f"1×   /   {r['pairs']} intersecting face pairs",21,amber)
txt(31,1921,'Fortis controls and cape reverse',33,white,True)
for i,(n,title) in enumerate([('pure','Hand-built Valkyrion'),('sol','Sol Heredit  •  NPC 12821'),('rear','AI Valkyrion  •  rear cape')]):
    x=27+i*820;txt(x+5,1973,title,25,dim,True)
    paste(R/(n+'-550.png'),x,2020,600,575)
    a=Image.open(R/(n+'-1x.png'));box=cam[n+'-1x']['box'];a=a.crop((max(0,box[0]-6),max(0,box[1]-6),min(a.width,box[2]+6),min(a.height,box[3]+6)));im.paste(a,(x+612,2150));txt(x+610,2395,'1× crop',17,dim)
txt(35,2634,'Close-ups use individual camera focal lengths. The 1× row retains the common default focal length of 256.',23,dim)
txt(35,2680,f"Cleancheck {7-len(clean['outside'])}/7. Intersection counts use decoded integer animation frames and exclude face pairs sharing a vertex.",23,amber)
im.save(R/'board-02-n6-valkyrion-ai3d-rigged-poses.png')

