from common import *
Y,YD,YL=h(9,6,46),h(8,6,37),h(10,6,56); Q,QD=h(6,2,17),h(6,2,12); BK,BKD=h(6,3,62),h(6,3,50); LEG=h(5,3,26); DK=h(5,3,9); EY=h(32,7,66)
def head(s,at,k=1.,pitch=0.):
    """round head, short cone bill, dark mask, crest"""
    s.part('head'); a=math.radians(pitch); c0=V3(*at); fw=V3(0,-math.sin(a),-math.cos(a)); up=V3(0,math.cos(a),-math.sin(a))
    g=lambda z,y,rx,ry,n=10,p=2.: loop(s,c0+fw*z*k+up*y*k,(rx*k,0,0),up*ry*k,n,p,18)
    R=[g(-70,0,48,52),g(-30,8,86,84),g(20,10,92,84),g(62,0,70,64),g(84,-6,44,42)]
    skin(s,R,[Y,Y,Y,YD],a=tuple(c0-fw*92*k))
    s.part('beak'); B=[R[-1],g(96,-6,40,38)]; skin(s,B,[DK]); s.fan(B[-1],tuple(c0+fw*178*k-up*30*k),lambda i:BK if i<5 or i>9 else BKD)
    s.part('eye')
    for q in(1,-1): eye(s,c0+fw*52*k+up*16*k+V3(q*76*k,0,0),q,(q*.8,0,-.62),27*k,17*k,16,EY,DK)
    s.part('head')
    return c0,fw,up
def legs(s,top,x,foot,r=20,b=0):
    for q in(1,-1):
        s.part('leg'); s.limb([((q*x*.8,top,b+20),r*2.6,r*2.6),((q*x,top*.62,b+30),r*1.4,r*1.5),((q*x,top*.5,b+34),r*.9,r),((q*x*1.05,26,b),r*.75,r*.8),((q*x*1.05,8,b-8),r*1.2,r)],[YD,LEG,LEG,LEG],sides=[6,6,5,5,5])
        for dx,L in((-.45,86),(0,104),(.45,86),(2.9,56)):
            d=V3(math.sin(dx),0,-math.cos(dx)); p=V3(q*x*1.05,10,b-6); quill(s,[p,p+d*L*.6+V3(0,4,0),p+d*L+V3(0,-8,0)],[r*.7,r*.6],[r*.6,r*.5],(0,1,0),[LEG,DK])
def A():
    s=Skin(); s.part('body')
    R=[flat(s,150,60,40,46,p=2),flat(s,200,50,118,112),flat(s,300,34,158,146),flat(s,400,6,150,136),flat(s,480,-34,112,104),flat(s,530,-72,80,78)]
    skin(s,R,[YD,Y,Y,Y,Y],a=(0,128,66),b=(0,560,-90))
    head(s,(0,600,-112),1.12,8); legs(s,230,84,0,20,20)
    # the arms of the wings: a hoop round the body, shoulder to wrist; the flight feathers hang from it to the floor
    rad=lambda t:(math.sin(t),math.cos(t))
    for q in(1,-1):
        s.part('wing'); T=[math.radians(x) for x in(150,122,92,60,30)]   # 0: before him, 180: behind
        path=[V3(q*92,470,40)]+[V3(q*math.sin(t)*w,u,-math.cos(t)*w*.95+10) for t,w,u in((math.radians(118),190,522),(math.radians(88),226,516),(math.radians(56),232,486),(math.radians(30),222,446))]
        s.limb([(tuple(path[0]),70,70),(tuple(path[1]),50,58),(tuple(path[2]),40,46),(tuple(path[3]),32,34),(tuple(path[4]),16,18)],[Y,Y,Y,YD],sides=[7,7,6,6,5],ridge=(0,1,0))
        n=8
        for i in range(n):
            t=math.radians(24+i*(150-24)/(n-1)); dn=1 if i%2 else .94; u0=440+70*math.sin(max(0,min(1,(i+1)/4))*math.pi/2); d=V3(q*math.sin(t),0,-math.cos(t)*.95); o=V3(0,0,10)
            P=[o+d*212+V3(0,u0+18,0),o+d*262+V3(0,u0*.72,0),o+d*276+V3(0,u0*.42,0),o+d*252+V3(0,60,0),o+d*232+V3(0,2+4*(i%3),0)]
            quill(s,P,[17,27,25,20],[11,9,8,7],d,[YD,Q,Q,Q])
    s.part('tail')
    for i,x in enumerate((-1,0,1)): quill(s,[(x*34,190,110),(x*52,170,190),(x*62,100,250),(x*70,6,262)],[24,32,28],[10,9,8],(0,.5,1),[YD,Q,Q])
    save(s,'cA','canary quill cage')
def B():
    s=Skin()
    BONE,BD=h(6,1,30),h(6,1,21); 
    s.part('body')      # spine mantle, runs back; under it the ribs
    R=[upr(s,-150,480,60,56),upr(s,-90,505,112,50,p=2.4),upr(s,10,520,132,44,p=2.4),upr(s,120,490,112,42,p=2.4),upr(s,200,430,66,46),upr(s,240,400,34,28)]
    skin(s,R,[Y,Y,Y,Y,YD],b=(0,388,262),a=(0,470,-170))
    s.part('neck'); N=[upr(s,-130,470,72,70,lean=-20),loop(s,(0,520,-190),(56,0,0),(0,40,-40),10),loop(s,(0,575,-215),(52,0,0),(0,24,-48),10)]; skin(s,N,[Y,Y]); head(s,(0,630,-262),1.05,10)
    s.part('keel'); K=[upr(s,-172,330,30,60),upr(s,-120,236,40,30),upr(s,0,206,42,24),upr(s,110,236,36,26),upr(s,190,330,30,50)]; skin(s,K,BD,a=(0,390,-176),b=(0,390,205))
    s.part('rib')
    for q in(1,-1):
        for i,(b,w) in enumerate(((-120,.86),(-62,1.),(0,1.06),(62,1.),(120,.84))):
            P=[(q*84*w,500,b),(q*168*w,440,b-4),(q*188*w,350,b-8),(q*140*w,262,b-6),(q*20,216,b)]
            quill(s,P,[17,17,16,15],[13,12,11,10],lambda p,q=q:(p[0],p[1]-350,0),[BONE,BONE,BONE,BONE])
    s.part('ember'); E=[flat(s,300,0,40,40,6),flat(s,346,0,56,56,6),flat(s,392,0,30,30,6)]; skin(s,E,[h(4,7,50),h(7,7,60)],a=(0,276,0),b=(0,440,0))
    legs(s,300,110,0,24,60)
    for q in(1,-1):
        s.part('wing'); s.limb([((q*96,500,-60),46,60),((q*180,500,10),30,44),((q*206,440,90),16,26)],[Y,Y],sides=6)
        for i,(l,w) in enumerate(((1.,26),(.86,26),(.7,24))): p=V3(q*(196-i*8),480-i*4,20+i*32); quill(s,[p,p+V3(q*30,-90*l,60*l),p+V3(q*10,-250*l,150*l)],[w*.8,w],[10,8],(q,.3,0),[YD,Q])
    s.part('tail')
    for x in(-1,0,1): quill(s,[(x*16,400,220),(x*40,400,330),(x*70,350,440)],[24,34],[10,8],(0,1,.2),[YD,Q])
    save(s,'cB','canary ribs')
def C():
    s=Skin(); s.part('body')
    RD,RL,RDK=h(3,5,38),h(4,5,46),h(2,5,28)
    # the swollen throat: a great ball low before him; the bird is what is behind and above it
    G=[loop(s,V3(0,330,-60)+V3(0,.18,-1)*z,(r,0,0),V3(0,1,.18)*r*1.02,12) for z,r in((-60,170),(20,214),(110,214),(180,150),(214,70))]
    skin(s,G,[RDK,RD,RL,RL],b=tuple(V3(0,330,-60)+V3(0,.18,-1)*230))
    s.part('back'); Bk=[G[0],upr(s,60,330,150,150,12),upr(s,140,320,104,108,12),upr(s,210,320,48,50,12)]; skin(s,Bk,[YD,Y,Y],b=(0,320,240))
    s.part('neck'); N=[flat(s,470,-60,110,100,10),flat(s,530,-66,74,72,10),flat(s,580,-66,60,60,10)]; skin(s,N,[Y,Y]); head(s,(0,640,-86),.95,-14)
    legs(s,250,120,0,24,40)
    for q in(1,-1):
        s.part('wing'); s.limb([((q*120,430,60),60,80),((q*200,420,110),34,60),((q*232,370,190),18,30)],[Y,Y],sides=6)
        for i,(l,w) in enumerate(((1.,30),(.86,30),(.7,28))): p=V3(q*(216-i*12),410-i*4,120+i*30); quill(s,[p,p+V3(q*40,-70*l,90*l),p+V3(q*20,-230*l,190*l)],[w*.8,w],[10,8],(q,.3,0),[YD,Q])
    s.part('tail')
    for x in(-1,0,1): quill(s,[(x*16,330,200),(x*44,390,310),(x*76,420,420)],[24,36],[10,8],(0,1,-.4),[YD,Q])
    save(s,'cC','canary throat')
if __name__=="__main__": A();B();C()
