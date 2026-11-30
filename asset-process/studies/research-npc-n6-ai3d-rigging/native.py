from pathlib import Path
import sys,json,colorsys,itertools,math
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
D=Path(__file__).parent.resolve()
sys.path[:0]=[str(D.parent/x) for x in ('research-bosses','research-skeleton','research-clean','research-jagex-craft')]
import bonecodec as codec,skelc,skelanim
def save(n,obj):(D/n).write_text(json.dumps(obj,indent=1))
parts=json.loads((D/'parts.json').read_text())
stations={};parents={}
def joint(n,parent,p):stations[n]=np.array(p);parents[n]=parent
joint('root',None,(.065,.07,-.50));joint('pelvis','root',(.065,.07,-.10));joint('spine','pelvis',(.065,.07,-.015));joint('chest','spine',(.065,.075,.115));joint('neck','chest',(.065,.07,.245));joint('head','neck',(.065,.065,.286))
for side,s in [('L',-1),('R',1)]:
    for n,parent,p in [('shoulder','chest',(.068+s*.081,.078,.207)),('upper','shoulder',(.068+s*.145,.075,.194)),('fore','upper',(.066+s*.18,.077,.093)),('hand','fore',((-.197 if s<0 else .277),(.0 if s<0 else .055),.027)),('thigh','pelvis',(.068+s*.074,.075,-.115)),('shin','thigh',(.068+s*.102,.072,-.255)),('foot','shin',(.068+s*.133,.09,-.424))]:
        joint(side+n,parent if parent in ('chest','pelvis') else side+parent,p)
joint('glaive','Lhand',(-.202,-.014,.024));joint('buckler','Rfore',(.304,.061,.051))
joint('mantle','chest',(.067,.157,.202));joint('cape','mantle',(.067,.178,.096));joint('hem','cape',(.067,.183,-.14))
def skin(n,p):
    x,y,z=p
    if n=='body' and z<-.115:n='leftleg' if x<.068 else 'rightleg'
    if n=='body':return 'head' if z>.283 else 'neck' if z>.249 and abs(x-.065)<.07 else ('Lshoulder' if x<0 else 'Rshoulder') if z>.16 and abs(x-.065)>.102 else 'chest' if z>.093 else 'spine' if z>-.016 else 'pelvis'
    if n=='cape':return 'mantle' if z>.096 else 'cape' if z>-.14 else 'hem'
    if n in ('buckler','glaive'):return n
    side='L' if n.startswith('left') else 'R'
    if n.endswith('leg'):return side+('thigh' if z>-.255 else 'shin' if z>-.424 else 'foot')
    return side+('hand' if z<.044 else 'fore' if z<.104 else 'upper')
tex=np.load(D/'texture.npz');tree=cKDTree(tex['p']);rgb=tex['rgb'];pts=[];faces=[];labels=[];partnames=[];facepart=[];colors=[]
def paint(n,centers):
    _,ix=tree.query(centers,k=7);samples=np.median(rgb[ix],axis=1)
    for (x,y,z),(r,g,b) in zip(centers,samples):
        h,l,s=colorsys.rgb_to_hls(r,g,b);gold=r>1.24*b and r>1.08*g
        if n=='cape':
            edge=abs(x-.068)>(.115-.22*z) or z<-.306
            H,S,L=(6,6,57) if edge else (63,5,24)
        elif z>.30 and abs(x-.068)<.042 and y<.015 and gold:H,S,L=7,7,92
        elif gold:H,S,L=6,5,53
        elif s>.24 and h>.88:H,S,L=63,5,28
        elif l>.57:H,S,L=36,1,76
        else:H,S,L=39,2,25
        yield (H<<10)|(S<<7)|L
for n,part in parts.items():
    p=np.array(part['v']);f=np.array(part['f']);faces.extend((f+len(pts)).tolist());pts.extend(p);labels.extend(skin(n,v) for v in p);partnames.extend([n]*len(p));facepart.extend([n]*len(f));colors.extend(paint(n,p[f].mean(1)))
pts=np.array(pts);faces=np.array(faces);offset=np.array([.067,.07,pts[:,2].min()]);scale=298/np.ptp(pts[:,2])
floats=(pts-offset)*scale
near=np.array(sorted(itertools.product(range(-2,3),repeat=3),key=lambda v:sum(x*x for x in v)))
coords=np.rint(floats).astype(int);occupied=set()
for i,p in enumerate(coords):
    for c in sorted(p+near,key=lambda a:sum((a-floats[i])**2)):
        if c[2]>=0 and tuple(c) not in occupied:
            coords[i]=c;occupied.add(tuple(c));break
def native(p):return np.array(p)[...,[0,2,1]]*[1,-1,1]
pos=native(coords);station={n:native(np.rint((p-offset)*scale).astype(int)).tolist() for n,p in stations.items()}
joints=[dict(name=n,parent=parents[n],pivot=[],own=[i] if n in labels else [],channels=['turn','move'] if n=='root' else ['turn']) for i,n in enumerate(stations)]
desc=dict(name='Valkyrion N6',order='child-first',base_id=2903,joints=joints);save('skeleton.json',desc);skelc.write(desc,D/'skeleton')
model=dict(vertices=pos.tolist(),faces=faces.tolist(),colors=colors,vertex_skins=[list(stations).index(n) for n in labels],priority=0)
raw=codec.encode_model(model,hints=False);back=codec.decode_model(raw)
for k in model:assert np.array_equal(model[k],back[k]),k
(D/'valkyrion.bin').write_bytes(raw)
save('rig-data.json',dict(v=coords.tolist(),faces=faces.tolist(),labels=labels,parts=facepart,colors=colors,stations=station))
def key(role,lift,hit,fall):
    vals={n+'.pivot':p for n,p in station.items()}
    def turn(n,x=0,y=0,z=0):vals[n+'.turn']=np.rint([x,y,z]).astype(int).tolist()
    if role=='stand':
        turn('chest',lift);turn('Lfore',-lift);turn('cape',lift)
    else:
        turn('spine',-5*lift+7*hit+6*fall,3*lift-4*hit)
        turn('chest',-4*lift+6*hit,5*lift-8*hit)
        turn('Lupper',-89*lift-47*hit,0,6*lift+8*hit+14*fall)
        turn('Lfore',-17*lift+5*hit-8*fall);turn('Lhand',14*lift-12*hit);turn('glaive',65*lift+96*hit)
        turn('Rupper',-14*lift-7*hit-9*fall,0,-7*lift-14*fall)
        turn('Rfore',-7*lift-13*hit);turn('head',4*lift-3*hit)
        turn('mantle',16*lift+3*hit+7*fall,-6*lift+8*hit)
        turn('cape',6*lift+5*hit+7*fall);turn('hem',3*lift+5*hit+4*fall)
        turn('Lthigh',-9*fall);turn('Rthigh',7*fall);turn('Lshin',18*fall);turn('Rshin',13*fall)
        turn('root',-58*fall,0,9*fall)
    # Compute floor after the composed pose, matching Stage 4 transform ordering.
    world={};posed=np.zeros_like(pos,dtype=float)
    for n,p in station.items():
        x,y,z=np.array(vals.get(n+'.turn',[0]*3))*2*math.pi/256
        rot=Rotation.from_euler('y',y).as_matrix()@Rotation.from_euler('x',x).as_matrix()@Rotation.from_euler('z',-z).as_matrix()
        mat=np.eye(4);mat[:3,:3]=rot;mat[:3,3]=p-rot@p;world[n]=world[parents[n]]@mat if parents[n] else mat
        ids=np.where(np.array(labels)==n)[0];posed[ids]=pos[ids]@world[n][:3,:3].T+world[n][:3,3]
    vals['root.move']=[0,-round(posed[:,1].max()),0]
    return vals
seq={'stand':[(0,0,0),(1,0,0),(0,0,0),(-1,0,0)],'cleave':[(0,0,0),(.4,0,0),(1,0,0),(.4,.5,0),(0,1,0),(0,.5,0),(0,0,0)],'death':[(0,0,0),(0,0,.2),(0,0,.55),(0,0,.82),(0,0,1)]}
for i,(role,states) in enumerate(seq.items()):
    times=np.arange(len(states))*6;keys=[dict(t=int(t),pose=key(role,*s)) for t,s in zip(times,states)]
    if role=='stand':keys.append(dict(t=len(states)*6,pose=keys[0]['pose']))
    spec=dict(name=role,id=29320+i,frame_group=29320+i,rig='skeleton/rig.json',lengths=[6]*len(states),keys=keys,loop=role=='stand')
    save(role+'.anim.json',spec);skelanim.write(D/(role+'.anim.json'),D/('seq_'+role))
    # Correct the integer client's cumulative rotation rounding at ground contact.
    sys.path.insert(0,str(D.parent/'research-animation'))
    import animlib as anim
    base=anim.decode_base((D/'skeleton/base_2903.dat').read_bytes())
    seqdir=D/('seq_'+role);seqdef=anim.decode_sequence((seqdir/'seq.dat').read_bytes())
    for keyframe,ref in zip(keys,seqdef['frames']):
        frame=anim.decode_frame((seqdir/f'frame_{ref>>16}_{ref&65535}.dat').read_bytes(),base)
        decoded=anim.apply_frame(pos.tolist(),model['vertex_skins'],frame,base)
        keyframe['pose']['root.move'][1]-=max(p[1] for p in decoded)
    save(role+'.anim.json',spec);skelanim.write(D/(role+'.anim.json'),seqdir)
save('submission.json',dict(name='Valkyrion N6',size=3,models=['valkyrion.bin'],ambient=25,contrast=20,zbuffer=True,stand=29320,bases={'2903':'skeleton/base_2903.dat'},sequences={str(29320+i):'seq_'+r for i,r in enumerate(seq)}))

