from common import *
T,TD,TL=h(35,4,24),h(35,4,16),h(34,3,34); RED,RD,RL=h(0,5,32),h(0,5,22),h(2,5,44); CL=h(8,2,60); DK=h(35,4,7); LAMP,LAMPD=h(8,7,70),h(6,7,54); MO=h(0,5,12); TOO=h(8,2,72)
def arms(s,x=196,b=-150,top=430,col=(T,T,TD),k=1.,out=30):
    for q in(1,-1):
        s.part('arm'); s.limb([((q*(x-60),top-20,b+60),96*k,110*k),((q*(x+6),top-90,b+40),84*k,96*k),((q*(x+out),top-210,b+44),46*k,52*k),((q*(x+out+4),top-250,b+30),50*k,54*k),((q*(x+out),130,b-10),66*k,66*k),((q*(x+out-6),50,b-46),44*k,44*k),((q*(x+out-6),14,b-66),58*k,50*k)],[col[0],col[0],col[1],col[1],col[1],col[2],col[2]],sides=[7,7,6,6,6,6,6],ridge=(q,0,0))
        for dx in(-1,0,1): p=V3(q*(x+out-6)+dx*34*k,30,b-90); quill(s,[p,p+V3(dx*8,4,-34),p+V3(dx*12,-26,-78)],[17*k,14*k],[15*k,12*k],(0,1,.3),[col[2],CL])
def hinds(s,x=130,b=150,top=300,col=(T,TD)):
    for q in(1,-1):
        s.part('leg'); s.limb([((q*(x-50),top,b),70,96),((q*x,top-70,b-10),66,84),((q*(x+10),150,b-50),36,40),((q*(x+8),70,b+30),28,30),((q*(x+8),14,b),40,44)],[col[0],col[0],col[0],col[1],col[1]],sides=[7,7,6,5,5],ridge=(0,0,-1))
        for dx in(-1,0,1): p=V3(q*(x+8)+dx*24,16,b-34); quill(s,[p,p+V3(dx*6,2,-24),p+V3(dx*10,-14,-54)],[13,11],[11,9],(0,1,.3),[col[1],CL])
def trunk(s,cols,tail=True,skip_front=False):
    s.part('body'); R=[upr(s,-190,400,96,86),upr(s,-120,430,170,126),upr(s,-30,430,184,146),upr(s,70,380,140,120),upr(s,150,340,132,112),upr(s,220,300,84,74)]+([upr(s,320,210,42,38),upr(s,420,110,26,24)] if tail else [])
    skin(s,R,cols,b=(0,40,560) if tail else (0,290,260),a=(0,390,-220)); return R
def coral(s,root,d,L,w,k,col,deep=2,side=(1,0,0)):
    """a flat branching prong: stem, then two or three fingers"""
    root,d,side=(np.array(x,float) for x in(root,d,side)); d/=np.linalg.norm(d); e=root+d*L*.55
    f=np.cross(d,side); f/=np.linalg.norm(f)          # the plane of the fan: d and f
    quill(s,[root-d*20,root+d*L*.3,e,e+d*L*.45],[w*1.3,w,w*.95],[w*.7,w*.6,w*.5],side,[RD,RED,RL])
    for g,l in k:
        a=math.radians(g); v=d*math.cos(a)+f*math.sin(a); quill(s,[e-d*L*.12,e+v*l*L*.5,e+(v*.8+d*.35)*l*L],[w*.7,w*.62],[w*.5,w*.42],side,[RED,RL])
def A():
    s=Skin(); trunk(s,[T,T,T,T,T,TD,TD])
    # his own backbone grows into a tree of coral: one row of great prongs, from the brow to the tail
    s.part('coral')
    for b,u,L,w,k,lean in((-150,500,150,30,((48,.62),(-50,.5)),-.35),(-70,535,280,40,((46,.66),(-46,.6)),-.12),(30,545,340,44,((44,.62),(-44,.66)),.12),(120,470,270,38,((50,.6),(-40,.62)),.4),(200,390,180,30,((50,.5),(-40,.55)),.75),(290,260,110,22,((46,.5),),1.1)): coral(s,(0,u,b),(0,1,lean),L,w,k,0)
    arms(s); hinds(s)
    s.part('head'); N=[upr(s,-190,400,96,86),upr(s,-250,370,92,78),upr(s,-310,350,90,66),upr(s,-370,320,66,44),upr(s,-410,306,44,30)]; skin(s,N,[T,T,T,TD],b=(0,300,-424))
    s.part('jaw'); J=[upr(s,-260,290,70,34),upr(s,-340,262,60,26),upr(s,-404,256,40,18)]; skin(s,J,[TD,TD],a=(0,290,-240),b=(0,258,-416))
    s.part('teeth'); s.teeth([(56,276,-330),(40,276,-392),(0,276,-408),(-40,276,-392),(-56,276,-330)],(0,1,-.2),[22,34,18,18,34,22],TOO); s.part('eye')
    for q in(1,-1): eye(s,(q*72,372,-326),q,(q*.8,.35,-.6),32,20,18,LAMP,DK,1.5)
    save(s,'pA','pelagios coral spine')
def B():
    s=Skin(); trunk(s,[T,T,T,T,T,TD,TD]); arms(s); hinds(s)
    # the head is a sea flower: a stalk that opens into nine thick petals round a throat with two lamps in it
    s.part('head'); a=math.radians(12); c=V3(0,410,-300); fw=V3(0,-math.sin(a),-math.cos(a)); up=V3(0,math.cos(a),-math.sin(a)); n=9
    g=lambda z,r,turn=0,ry=1: loop(s,c+fw*z,(r,0,0),up*r*ry,n,2,90+turn)
    N=[g(-150,104),g(-60,96),g(10,104),g(40,122)]; skin(s,N,[T,T,TD]); I=[N[-1],g(44,96),g(0,70),g(-40,40)]; skin(s,I,[RL,RD,MO],b=tuple(c-fw*70))
    s.part('petal')
    for k in range(n):
        t=math.tau*k/n+math.pi/2+math.tau/n/2; d=V3(math.cos(t),0,0)+up*math.sin(t); L=1.12 if k in(0,n-1,1,n-2) else 1.; p=c+fw*30+d*104
        P=[p-d*4-fw*14,p+d*70*L+fw*46,p+d*150*L+fw*62,p+d*220*L+fw*30]; quill(s,P,[40,46,34],[16,15,12],-fw,[RED,RED,RL])
        o=-fw*13; quill(s,[q+o for q in P[:3]]+[P[3]-fw*4-d*10],[42,48,35],[10,10,8],-fw,[T,T,TD])
    s.part('teeth'); 
    for k in range(n):
        t=math.tau*k/n+math.pi/2; d=V3(math.cos(t),0,0)+up*math.sin(t); p=c+fw*38+d*92; quill(s,[p,p-d*20+fw*8,p-d*52+fw*4],[11,9],[8,7],fw,[TOO,TOO])
    s.part('eye')
    for q in(1,-1): s.cube(tuple(c+fw*2+V3(q*36,0,0)+up*20),(20,20,14),(LAMP,LAMP,LAMPD),45)
    save(s,'pB','pelagios flower head')
def C():
    s=Skin(); SH,SHD,SHL=h(6,2,42),h(5,2,31),h(7,2,52); M,ML=h(31,6,38),h(30,6,54)
    # he is the clam: two fluted valves are his back and his jaw, their wavy lip is his mouth; arms and legs come out from under
    n=22; fl=lambda t:.5+.5*math.cos(t*10)       # five folds over the half circle to the front
    def valve(sg,part,c,rx,rz,H,open_):
        s.part(part); R=[]; a=math.radians(open_)
        for j,(r,u) in enumerate(((1.,0),(.93,.34),(.74,.66),(.44,.9))):
            q=[]
            for k in range(n):
                t=math.tau*k/n; x,z=math.sin(t),-math.cos(t); front=max(0,-z*.5+.5); f=(fl(t)*2-1)*(.10 if j<3 else .05)*(front**.6); w=r*(1+f); y=u*H*(1+.5*f)-(sg*0+1)*(1-j/3)*0
                lip=(fl(t)*2-1)*26*front if j==0 else 0
                p=V3(x*rx*w,sg*(y)+lip,z*rz*w); hinge=V3(0,0,rz*.92); v=p-hinge; v=V3(v[0],v[1]*math.cos(a*sg)-v[2]*math.sin(a*sg)*1,v[2]*math.cos(a*sg)+v[1]*math.sin(a*sg)*1); q.append(s.v(*(c+hinge+v)))
            R.append(q)
        col=lambda i:(lambda k:SHL if i==0 and fl(math.tau*(k+.5)/n)>.5 else SH if fl(math.tau*(k+.5)/n)>.5 else SHD)
        for i,(x,y) in enumerate(zip(R,R[1:])): s.between(x,y,col(i),both=False)
        P=np.array([s.P[i] for i in R[-1]]).mean(0); s.fan(R[-1],tuple(P+V3(0,sg*H*.12,0)),SH)
        # the mantle: a bright lip inside
        s.part('mantle'); C0=np.array([s.P[i] for i in R[0]],float).mean(0); inn=[s.v(*(C0+(np.array(s.P[i])-C0)*.86+V3(0,-sg*16,0))) for i in R[0]]; inn2=[s.v(*(C0+(np.array(s.P[i])-C0)*.6+V3(0,sg*40,0))) for i in R[0]]
        s.between(R[0],inn,ML,both=False); s.between(inn,inn2,M,both=False); s.fan(inn2,tuple(C0+V3(0,sg*60,0)),MO)
    c=V3(0,370,-10); valve(1,'upper',c+V3(0,34,0),270,280,250,16); valve(-1,'lower',c-V3(0,24,0),240,262,120,2)
    s.part('eye')
    for q in(1,-1): p=c+V3(q*96,44,-190); s.cube(tuple(p),(30,30,24),(LAMP,LAMP,LAMPD),q*20)
    arms(s,x=214,b=-90,top=330,k=.86); hinds(s,x=150,b=150,top=300)
    s.part('tail')
    save(s,'pC','pelagios clam')
if __name__=="__main__": A();B();C()
