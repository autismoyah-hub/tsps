from common import *
import canary, pel, war, down
from canary import head, legs, Y as _Y
canary.Y,canary.YD,canary.YL=h(9,6,41),h(8,6,33),h(10,6,48)
def cA2():
    Y,YD=canary.Y,canary.YD; Q,QD=h(5,2,15),h(5,2,10); s=Skin(); s.part('body')
    R=[flat(s,196,70,40,46),flat(s,236,62,96,96),flat(s,320,44,132,128),flat(s,410,6,126,124),flat(s,484,-44,98,98),flat(s,540,-88,74,76)]
    skin(s,R,[YD,Y,Y,Y,Y],a=(0,176,76),b=(0,570,-106)); head(s,(0,612,-140),1.12,12); legs(s,260,70,-10,21,20)
    for q in(1,-1):
        s.part('wing'); P=[(math.radians(a),w,u) for a,w,u in((128,176,560),(98,250,560),(62,268,512),(34,250,470))]
        path=[(q*70,470,20)]+[(q*math.sin(t)*w,u,-math.cos(t)*w+20) for t,w,u in P]
        s.limb([(path[0],78,84),(path[1],54,62),(path[2],40,48),(path[3],32,36),(path[4],14,16)],[Y,Y,Y,YD],sides=[7,7,6,6,5],ridge=(0,1,0))
        A=(26,46,66,88,110,132,154)
        for i,a in enumerate(A):
            t=math.radians(a); d=V3(q*math.sin(t),0,-math.cos(t)); o=V3(0,0,20); u0=[468,490,512,536,552,546,500][i]; r0=[246,258,266,258,240,206,150][i]
            quill(s,[o+d*(r0-8)+V3(0,u0+14,0),o+d*(r0+34)+V3(0,u0*.74,0),o+d*(r0*.3+224)+V3(0,u0*.42,0),o+d*(r0*.3+200)+V3(0,70,0),o+d*(r0*.3+176)+V3(0,2,0)],[20,32,30,24],[12,10,9,8],d,[YD,Q,Q,Q])
    s.part('tail')
    for x in(-1,0,1): quill(s,[(x*30,230,120),(x*50,214,200),(x*62,120,266),(x*66,4,270)],[26,36,30],[10,9,8],(0,.5,1),[YD,Q,Q])
    save(s,'cA2','canary quill cage 2')
def pC2():
    T,TD,CL,LAMP,LAMPD,MO=pel.T,pel.TD,pel.CL,pel.LAMP,pel.LAMPD,pel.MO; SH,SHD,SHL=h(6,2,40),h(5,2,28),h(7,2,50); M,ML=h(31,5,28),h(30,5,42)
    s=Skin(); F=5; per=4; n=F*per+4      # five deep folds round the front, plain behind
    def rim(k):      # angle from the front middle, and whether fold (1) or valley (0)
        m=F*per+1; 
        if k<m: a=-125+250*k/(m-1); return math.radians(a),[1,.5,0,.5][k%per]
        a=125+110*(k-m+1)/(n-m+1); return math.radians(a),.6
    def valve(sg,part,c,rx,rz,H,ang):
        s.part(part); R=[]; hinge=V3(0,0,rz*.9); a=math.radians(ang)
        for j,(r,u) in enumerate(((1.,.02),(.98,.26),(.82,.62),(.5,.9))):
            q=[]
            for k in range(n):
                t,f=rim(k); fr=max(0,math.cos(t/2))**.7; w=r*(1+(f-.5)*.26*fr*(1 if j<3 else .6)); y=H*u+(f-.5)*H*.16*fr*(j>0)
                lip=sg*(-(f-.5))*78*fr if j==0 else 0      # teeth of the lip: upper folds hang down, lower valleys rise
                p=V3(math.sin(t)*rx*w,sg*y+(lip if sg>0 else lip),-math.cos(t)*rz*w); v=p-hinge; q.append(s.v(*(c+hinge+V3(v[0],v[1]*math.cos(a)-v[2]*math.sin(a),v[2]*math.cos(a)+v[1]*math.sin(a)))))
            R.append(q)
        fold=lambda k:rim(k)[1]+rim((k+1)%n)[1]
        for i,(x,y) in enumerate(zip(R,R[1:])): s.between(x,y,(lambda k:SHL if i==0 and fold(k)>1 else SH if fold(k)>1 else SHD),both=False)
        P=np.array([s.P[i] for i in R[-1]],float); nrm=V3(0,math.cos(a),math.sin(a))*sg; s.fan(R[-1],tuple(P.mean(0)+nrm*H*.12),SH)
        s.part('mantle'); L=np.array([s.P[i] for i in R[0]],float); C0=L.mean(0); i1=[s.v(*(C0+(x-C0)*.84-nrm*6)) for x in L]; flat_=[C0+((x-C0)-nrm*((x-C0)@nrm))*.62+nrm*46 for x in L]; i2=[s.v(*x) for x in flat_]
        s.between(R[0],i1,ML,both=False); s.between(i1,i2,M,both=False); s.fan(i2,tuple(C0+nrm*76),MO); return C0,nrm
    c=V3(0,372,10); C1,n1=valve(1,'upper',c+V3(0,10,0),272,280,200,33); C2,n2=valve(-1,'lower',c-V3(0,8,0),262,274,150,-7)
    s.part('eye')
    for q in(1,-1):
        b=C2+V3(q*104,-10,-70); s.limb([(tuple(b),40,40),(tuple(b+V3(q*6,80,-20)),30,30)],[M],sides=6,ridge=(0,0,-1)); e=b+V3(q*8,104,-30); R=[flat(s,e[1]-26,e[2],24,24,6),flat(s,e[1],e[2],36,36,6),flat(s,e[1]+26,e[2],24,24,6)]
        for r in R: s.move(r,x=e[0])
        skin(s,R,[LAMP,LAMP],a=(e[0],e[1]-38,e[2]),b=(e[0],e[1]+38,e[2])); s.decal([tuple(e+V3(*p)) for p in((-7,20,-38),(7,20,-38),(7,-20,-38),(-7,-20,-38))],pel.DK,(0,.2,-1),lift=3)
    pel.arms(s,x=190,b=-90,top=300,k=.86,out=64); pel.hinds(s,x=140,b=150,top=290)
    save(s,'pC2','pelagios clam 2')
def wA2():
    # as wA with longer legs, a wider block, a bigger hole
    from war import IR,ID,IL,BZ,BZD,BZL,CLO,CLD,DK,FI,FIL
    s=Skin(); s.part('body'); D=70; P=[(150,120,86,2.4),(172,190,122,3.4),(236,226,140,4.4),(352,232,142,4.8),(430,216,134,4.4),(478,186,110,3.4)]
    R=[flat(s,u+D,0,x,z,16,p,11.25) for u,x,z,p in P]; skin(s,R,[BZD,BZ,BZ,BZ,BZD],a=(0,140+D,0),b=(0,490+D,0)); f=(0,0,-1); z=-143; U=348+D
    s.part('key')
    for k,l,c in((1.3,2,BZD),(1.,4,DK)): s.decal([(math.sin(t)*70*k,U+math.cos(t)*70*k,z) for t in [math.radians(a) for a in range(-144,145,36)]],c,f,lift=l); s.decal([(-34*k,U-40,z),(34*k,U-40,z),(64*k,U-150*(.4+.6*k),z),(-64*k,U-150*(.4+.6*k),z)],c,f,lift=l)
    s.part('eye'); s.decal([(-60,U,z),(-20,U+28,z),(24,U+28,z),(60,U,z),(24,U-28,z),(-20,U-28,z)],FIL,f,lift=6); s.decal([(-11,U+26,z),(11,U+26,z),(9,U-26,z),(-9,U-26,z)],DK,f,lift=8)
    for q in(1,-1):
        s.part('arm'); s.limb([((q*150,450+D,0),68,68),((q*184,520+D,0),70,70,8),((q*228,590+D,6),46,48),((q*234,628+D,4),52,54),((q*180,706+D,-6),62,64),((q*100,762+D,-14),40,42),((q*66,772+D,-16),40,42)],[IR,IR,IR,ID,IR,IR,ID],sides=7,ridge=(q,.2,0))
        for i,dz in enumerate((-50,-18,14,44)): quill(s,[(q*70,796+D-abs(dz)*.2,dz-14),(q*10,822+D-abs(dz)*.3,dz-18),(-q*46,796+D-abs(dz)*.3,dz-16),(-q*66,760+D,dz-14)],[16,17,15],[15,15,13],(0,1,0),[IR,IR,IL])
        s.part('leg'); s.limb([((q*96,190+D,4),86,90),((q*124,150,-20),70,76),((q*128,104,-20),48,52),((q*128,34,4),56,60),((q*128,6,-8),72,84)],[CLO,CLO,CLD,CLO],sides=[8,7,7,7,7],ridge=(0,0,-1))
        for dx in(-1,0,1): p=V3(q*128+dx*38,14,-72); quill(s,[p,p+V3(dx*4,4,-30),p+V3(dx*6,-12,-56)],[21,18],[17,14],(0,1,.3),[CLD,ID])
    save(s,'wA2','warden padlock 2')
def wB2():
    from war import RB,RBD,FI,FIL,PA,PAD,DK,ID
    SN,SND=h(6,3,44),h(6,3,34); s=Skin()
    s.part('robe'); R=[flat(s,0,60,180,160,14,2.3,tilt=0),flat(s,130,62,150,136,14,2.3),flat(s,300,56,146,122,14,2.4),flat(s,440,26,200,130,14,2.6),flat(s,540,-26,190,120,14,2.5,tilt=14),flat(s,606,-70,96,76,14,tilt=20)]
    skin(s,R,[RBD,RB,RB,RB,RB],a=(0,0,60),b=(0,630,-86)); s.paint('robe',lambda c,n,o:SN if c[2]<-20 and abs(c[0])<110 and c[1]<420 else None)
    s.part('hood'); H=[upr(s,-30,580,84,74,10),upr(s,-120,622,100,96,10,2.3),upr(s,-200,604,82,92,10,2.3),upr(s,-226,598,64,74,10,2.3)]; skin(s,H,[RB,RB,RBD],a=(0,580,0)); I=[H[-1],upr(s,-176,596,46,54,10)]; skin(s,I,[DK]); s.fan(I[-1],(0,592,-160),DK); s.part('eye')
    for q in(1,-1): s.decal([(q*40,622,-214),(q*8,604,-226),(q*10,588,-226),(q*38,602,-218)],FIL,(0,-.1,-1),lift=3)
    c=V3(0,330,-300); s.part('fire'); E=[flat(s,c[1]-80,c[2],36,36,6),flat(s,c[1]-34,c[2],78,78,6),flat(s,c[1]+26,c[2],56,56,6,turn=20),flat(s,c[1]+86,c[2],22,22,6)]; skin(s,E,[FI,FI,FIL],a=(0,c[1]-104,c[2]),b=(16,c[1]+136,c[2]))
    for q in(1,-1):
        s.part('sleeve'); s.limb([((q*150,470,-10),88,94),((q*250,380,-70),74,84),((q*262,340,-160),66,74),((q*232,336,-226),88,100)],[RB,RB,RBD],sides=8,ridge=(q,0,0)); s.part('hand'); s.limb([((q*236,334,-214),46,52),((q*198,332,-262),60,84),((q*172,332,-290),46,104)],[PAD,PA],sides=7,ridge=(q,0,0)); o=lambda x,y,z:(q*x,c[1]+y,c[2]+z)
        sh=0 if q>0 else 26
        for i,u in enumerate((78,24,-30)): quill(s,[o(160,(u*.9),0),o(162,u*1.25+sh*.4,-70),o(112,u*1.4+sh,-140),o(36,u*1.4+sh,-164),o(-40,u*1.25+sh,-146)],[27,25,22,17],[23,21,18,14],lambda p:(p[0],0,p[2]-c[2]),[PA,PA,PA,PAD])
        quill(s,[o(166,80,30),o(140,150,24),o(70,184,0),o(-6,176,-16)],[28,25,20],[23,20,16],(0,1,0),[PA,PA,PAD])
        s.part('foot'); quill(s,[(q*84,30,-40),(q*92,26,-120),(q*94,0,-170)],[42,44],[30,24],(0,1,0),[ID,ID])
    save(s,'wB2','warden finger cell 2')
def dA2():
    from down import S,SD,SL,TR,TD,DK,EY,MO,TOO,NAIL,arm
    s=Skin(); s.part('body'); L=[(236,-86,76,66,-10),(290,-70,184,112,0),(370,-30,214,132,8),(460,14,158,118,14),(530,50,130,108,16),(600,70,142,112,8),(640,74,120,96,0)]
    R=[flat(s,u,b,x,z,12,2.3,15,tilt=-t) for u,b,x,z,t in L]; skin(s,R,[SD,S,S,S,TR,TR],a=(0,210,-90),b=(0,660,74))
    for q in(1,-1): arm(s,q,186,330,-40,(270,-120),1.12)
    for q in(1,-1):
        s.part('leg'); s.limb([((q*70,630,74),76,88),((q*130,730,60),80,90),((q*200,820,20),54,58),((q*214,850,14),56,58),((q*220,930,50),58,62),((q*222,1010,80),36,38)],[TR,TR,TR,TD,TR],sides=[8,8,7,7,7,6],ridge=(0,0,-1))
        s.part('foot'); s.limb([((q*222,1000,78),36,40),((q*222,1050,84),44,52),((q*222,1072,20),60,30),((q*222,1070,-50),64,22)],[S,S,SL],sides=6,ridge=(0,1,0))
        for i,dx in enumerate((-1.5,-.5,.5,1.5)): p=V3(q*222+dx*31,1070,-46); quill(s,[p,p+V3(dx*4,2,-30),p+V3(dx*6,-6,-58+6*abs(dx))],[17,15],[15,12],(0,1,0),[SL,NAIL])
    s.part('head'); H=[flat(s,262,-120,70,70,12),flat(s,236,-170,104,94,12,2.3,15),flat(s,180,-192,114,108,12,2.3,15),flat(s,120,-188,118,108,12,2.3,15),flat(s,62,-172,100,92,12,2.2,15),flat(s,30,-160,58,54,12)]; skin(s,H,[S,S,S,S,SD],b=(0,18,-156))
    s.part('nose'); quill(s,[(0,118,-284),(0,146,-328),(0,186,-320),(0,200,-284)],[24,34,30],[18,22,18],(0,0,-1),[S,SL,SD]); s.part('mouth'); s.decal([(-72,214,-276),(72,214,-276),(88,236,-262),(-88,236,-262)],MO,(0,.2,-1),lift=4); s.teeth([(78,236,-262),(0,242,-272),(-78,236,-262)],(0,-1,-.1),[20,36,16,16,36,20],TOO); s.part('eye')
    for q in(1,-1): eye(s,(q*62,128,-288),-q,(q*.45,-.05,-.9),32,20,16,EY,DK,1.6)
    s.P=[tuple(round(c*.74) for c in p) for p in s.P]; s._at={}; save(s,'dA2','downcast upside down 2')
if __name__=='__main__': cA2();pC2();wA2();wB2();dA2()
