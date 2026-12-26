"""The Cowherd's clips. Every key begins from stance(): feet where they stand, both fists on the rope's line, the rope hung between his fist and her collar, her shadow under her."""
from body import *; from osrskit.rig import between, carriage, ease
from types import SimpleNamespace
m,R,M=body(); soft(m,R); m.save('model.bin'); print(m.facts())
S_=lambda t,per,ph=0: math.sin(math.tau*(t/per)+ph)
FOOT={'L':np.array((44,0,14.)),'R':np.array((-42,0,-48.))}; J0={j:np.array(d['pivot'],float) for j,d in R.J.items()}
UP=np.array((0,1.,0)); L0=np.linalg.norm(C0-FR_)                                                   # the rope's length from fist to collar
def turn(a,b):
    a,b=(np.array(v,float)/np.linalg.norm(v) for v in (a,b)); v=np.cross(a,b); c=a@b; K=np.array(((0,-v[2],v[1]),(v[2],0,-v[0]),(-v[1],v[0],0))); return np.eye(3)+K+K@K/(1+c)
def dirn(el,yaw=0): e,y=math.radians(el),math.radians(yaw); return np.array((math.sin(y)*math.cos(e),math.sin(e),-math.cos(y)*math.cos(e)))
EL0=math.degrees(math.asin(D[1]))
def feet(p,L=(0,0,0),R_=(0,0,0),tipL=0,tipR=0,bend=1.):
    """each foot by how far it is from where it stands"""
    for s,o,tip in (('L',L,tipL),('R',R_,tipR)):
        q=1 if s=='L' else -1; at=FOOT[s]+np.array(o,float); a=rot(tip,0,0)@(J0['foot'+s]-FOOT[s])+at; w=(rot(tip,0,0)@np.array((0,0,1.)))
        R.reach(p,('thigh'+s,'shin'+s,'foot'+s),a,(q*.12,.15,-1)); R.put(p,'foot'+s,a,(tip,0,0)); p['foot'+s+'.move']=(0,0,0)
def cloth(p,k=1.):
    """the skirt gives way to the knees"""
    a,b=(p['thigh'+s][0] for s in 'LR'); f=lambda x: .8*max(0,x); w=p.get('skirt',(0,0,0)); p['skirtL']=(w[0]*.8+f(a),w[1]*.5,3+.22*f(a)); p['skirtR']=(w[0]*.8+f(b),w[1]*.5,-3-.22*f(b)); p['skirt']=(w[0]+.3*max(0,a,b),w[1],w[2])
POLE={}
for s_ in 'LR':
    a_,e_,h_=(J0[j+s_] for j in ('arm','fore','hand')); z_=h_-a_; v_=(e_-a_)-z_*((e_-a_)@z_)/(z_@z_); POLE[s_]=v_/np.linalg.norm(v_)
def hands(p,H,d,sag=0):
    """both fists on the line that leaves the fore fist H along d"""
    d=np.array(d,float)/np.linalg.norm(d); T=turn(D,d); C={'R':np.array(H,float),'L':np.array(H,float)-GAP*d}
    for s,c0 in (('R',FR_),('L',FL_)):
        w=C[s]+T@(J0['hand'+s]-c0); q=1 if s=='L' else -1; R.reach(p,('arm'+s,'fore'+s,'hand'+s),w,POLE[s]); R.put(p,'hand'+s,R.world(p,'hand'+s),T); p['hand'+s+'.move']=(0,0,0)
    return R.world(p,'handR',FR_),R.world(p,'handL',FL_)
def rope(p,sag,wave,t,floor=5):
    a,b=R.world(p,'handR',FR_),R.world(p,'handL',FL_); c=R.world(p,'cneck',C0); d=(a-b)/np.linalg.norm(a-b); P=np.vstack((tail_of(b,d),b,line(a,c,sag,wave,t))); P[:,1]=np.maximum(P[:,1],floor); Q=[J0[n] for n in LINKS]
    for i,n in enumerate(LINKS):
        tan=lambda X: X[min(i+1,NR-1)]-X[max(i-1,0)]; p[n]=(0,0,0); R.put(p,n,P[i],turn(tan(Q),tan(P)))
def shade(p,size=1.,dark=0.):
    """her shadow: under her, `size` of its rest, a second small dark one laid over it as she comes down"""
    c=R.world(p,'cow',cw((0,70,-40))); 
    for k,s in (('soft',size),('dark',dark)):
        for n,v in (('L',(1,0,0)),('R',(-1,0,0)),('F',(0,0,-1)),('B',(0,0,1))): r=SHR[0] if n in 'LR' else SHR[1]; o=2*(s-1)*r*np.array(v,float); p[k+n+'.move']=(c[0]-SHC[0]+o[0],0,c[2]-SHC[2]+o[2])
CLEGS=[('cFL',1),('cFR',1),('cHL',-1),('cHR',-1)]
def beat(t,n,ph=0,every=8): return .75*S_(t,n/round(n/every),ph)+.25*S_(t,n/round(n/(every*.72)),ph*1.3+1)   # the wind's quick beat, whole times in the loop n
def tuck(p,t,n,k=1.,trail=0):
    """legs drawn up and trailing in the wind, trembling a very little; trail: blown further back"""
    for (l,_),ph in zip(CLEGS,(0,2.6,1.3,4.0)): g_=trail*(1 if l[1]=='H' else .25); p[l]=(g_*.5,0,0); p[l+'1']=(g_*.3+.6*k*beat(t,n,ph),0,0); p[l+'2']=(g_*.8+1.8*k*beat(t,n,ph-1),0,0)
HF={}
for n,_ in CLEGS:
    w=FL if n[1]=='F' else HL; q=1 if n[2]=='L' else -1; HF[n]=(cw((q*w[3][0],w[3][1],w[3][2])),np.array((-0.,HAX[n[1]][1],-HAX[n[1]][2])))
def squash(p,y):
    """her trunk y times as high about its middle, a little wider for it; neck, tail and legs go with the place they grow from"""
    x=1+(1-y)*.53; m=cw((0,70,-45)); S=np.array((x-1,y-1,0))
    for n,(a,b) in SQ.items(): p[n+'.move']=tuple(S*np.array((a,b,0)))
    for n in ['cneck','ctail']+[n for n,_ in CLEGS]: p[n+'.move']=tuple(S*(J0[n]-m))
def stand(p,out=0,dz=0):
    """her four hooves on the floor under her, wherever her body is"""
    for n,_ in CLEGS:
        h,ax=HF[n]; T=turn(ax,(0,-1,0)); C=J0[n+'2']; root=R.world(p,n); q=np.sign(J0[n][0]); fore=n[1]=='F'; foot=np.array((J0[n][0]+q*(6+out)+p['cow.move'][0],2.5,root[2]+dz+(8+out if fore else -14-out)))
        k=foot+T@(C-h); k[1]=1-min((T@(np.array(M.P[i])-C))[1] for i,l in enumerate(M.L) if l==n+'2'); R.reach(p,(n,n+'1',n+'2'),k,(0,0,-1) if not fore else (0,.0,-1.)); R.put(p,n+'2',R.world(p,n+'2'),T); p[n+'2.move']=(0,0,0)
def cow_at(p,H,el,yaw=0,L=L0,pitch=0,turn_=0,roll=0,collar=None):
    """the collar on the end of a rope of length L that leaves H upward by el and sideways by yaw; she swings about her collar"""
    c=np.array(H)+dirn(el,yaw)*L if collar is None else np.array(collar,float); p['cow']=(pitch,turn_,roll); p['cow.move']=(0,0,0); p['cow.move']=tuple(c-R.world(p,'cneck',C0)); return c
def chew(t,per=26,on=1.): 
    a=max(0,S_(t,per)); return (on*9*a,on*3.5*S_(t,per,1.2)*a,0)                         # her jaw: down and round
def flutter(p,t,n,k=1.):
    """what the wind blows straight at her or away behind her: stiff, a small quick beat that runs out to the tips and never stops; n: the loop"""
    for i,(j,a) in enumerate((('beard',.9),('beard2',2.),('beard3',4.5))): p[j]=(p.get(j,(0,0,0))[0]+a*k*beat(t,n,-1.1*i),.5*a*k*beat(t,n,-1.1*i+.9),0)
    p['hair']=(3.*k*beat(t,n,.7),2.5*k*beat(t,n,1.9),0); w=p.get('skirt',(0,0,0)); p['skirt']=(w[0]+2.6*k*beat(t,n,.4),w[1]+1.2*k*beat(t,n,1.5),0)
    for i,(j,a) in enumerate((('ctail',.3),('ctail2',1.1),('ctail3',3.6))): p[j]=(a*k*beat(t,n,-1.2*i+.5),.7*a*k*beat(t,n,-1.2*i+1.8),0)
def stance(p=None,lean=0,sink=0,back=0,side=0,H=(0,0,0),el=0,yaw=0,L=0,sag=15,wave=2.5,t=0,ft=None,cow=None,size=1.,dark=0.,legs=None,floor=5,collar=None):
    """The one pose all begins from. lean: degrees further back, shared by hip, waist and chest; sink, back: his hips; H: his fore fist from where it rests; el, yaw, L: the rope's direction and length
    from rest; cow: her own (pitch, yaw, roll) about the collar; legs: a function that lays her legs."""
    p=dict(p or {}); add=lambda j,v: p.__setitem__(j,tuple(a+b for a,b in zip(p.get(j,(0,0,0)),v)))
    add('pelvis',(lean*.45,0,0)); add('waist',(lean*.3,0,0)); add('chest',(lean*.25,0,0)); add('neck',(-lean*.25,0,0)); add('head',(-lean*.35,0,0)); add('pelvis.move',(side,-sink,back))
    feet(p,**(ft or {})); cloth(p); h=FR_+np.array(H,float); d=dirn(EL0+el,yaw) if collar is None else (np.array(collar,float)-h)/np.linalg.norm(np.array(collar,float)-h); d=d-UP*(4*sag/L0)*.8; hands(p,h,d); h=R.world(p,'handR',FR_)
    cow_at(p,h,EL0+el,yaw,L0+L,*(cow or (0,0,0)),collar=collar); (legs or (lambda q: None))(p); c_=p['cow']; p['ctail']=(p['ctail'][0]-.95*c_[0],p['ctail'][1]-.95*c_[1],0); rope(p,sag,wave,t,floor); shade(p,size,dark); return p
if __name__=='__main__':
    exec(compile(open('clips.py').read(),'clips.py','exec'))
    for n,c in R.clips.items():
        for l in ('thighL','thighR','armL','armR'):
            W=[]
            for t,p in c['keys'].items():
                a=[R.world(p,j) for j in R.J if 0]; ch={'t':('thigh','shin','foot'),'a':('arm','fore','hand')}[l[0]]; q=[R.world(p,j+l[-1]) for j in ch]; r=[J0[j+l[-1]] for j in ch]; W.append((round(float(np.linalg.norm(q[2]-q[0])/(np.linalg.norm(r[1]-r[0])+np.linalg.norm(r[2]-r[1]))),2),t))
            print(n,l,'reach most',max(W),end='; ')
    print()
