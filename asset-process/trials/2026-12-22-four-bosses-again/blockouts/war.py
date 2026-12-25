from common import *
IR,ID,IL=h(6,1,24),h(6,1,15),h(6,1,34); BZ,BZD,BZL=h(6,4,34),h(5,4,24),h(7,4,43); CLO,CLD=h(6,2,56),h(6,2,44); DK=h(4,4,6); FI,FIL=h(4,7,48),h(7,7,64); RB,RBD=h(1,5,24),h(1,5,16); PA,PAD=h(7,2,60),h(7,2,48)
def A():
    s=Skin()
    # a padlock: the body is the block, the arms, clasped over it, are the shackle; an eye looks out of the keyhole
    s.part('body'); P=[(150,110,86,2.4),(176,176,120,3.4),(250,206,134,4.2),(380,210,136,4.6),(470,196,128,4.4),(520,170,108,3.4)]
    R=[flat(s,u,0,x,z,16,p,11.25) for u,x,z,p in P]; skin(s,R,[BZD,BZ,BZ,BZ,BZD],a=(0,140,0),b=(0,532,0))
    f=(0,0,-1); z=-137
    s.part('key'); hole=lambda k,l,c:(s.decal([(math.sin(t)*54*k,372+math.cos(t)*54*k,z) for t in [math.radians(a) for a in range(-144,145,36)]],c,f,lift=l), s.decal([(-26*k,340,z),(26*k,340,z),(52*k,372-128*(.4+.6*k),z),(-52*k,372-128*(.4+.6*k),z)],c,f,lift=l))
    hole(1.34,2,BZD); hole(1.,4,DK); 
    s.part('eye'); s.decal([(-46,372,z),(-14,394,z),(20,394,z),(46,372,z),(18,350,z),(-16,350,z)],FIL,f,lift=6); s.decal([(-9,392,z),(9,392,z),(7,352,z),(-7,352,z)],DK,f,lift=8)
    for q in(1,-1):
        s.part('arm'); s.limb([((q*140,490,0),60,60),((q*166,560,0),62,62,8),((q*206,650,6),42,44),((q*216,694,4),46,48),((q*170,780,-6),52,54),((q*96,842,-14),34,36),((q*66,852,-16),32,34)],[IR,IR,IR,ID,IR,IR,ID],sides=7,ridge=(q,.2,0))
        for i,dz in enumerate((-44,-16,12,36)): quill(s,[(q*70,872-abs(dz)*.2,dz-14),(q*10,896-abs(dz)*.3,dz-18),(-q*46,872-abs(dz)*.3,dz-16),(-q*66,838,dz-14)],[14,15,14],[13,13,11],(0,1,0),[IR,IR,IL])
        s.part('leg'); s.limb([((q*92,190,4),80,84),((q*110,120,-16),62,66),((q*112,86,-14),46,48),((q*112,30,4),52,54),((q*112,6,-6),66,76)],[CLO,CLO,CLD,CLO],sides=[8,7,7,7,7],ridge=(0,0,-1))
        for dx in(-1,0,1): p=V3(q*112+dx*34,14,-64); quill(s,[p,p+V3(dx*4,2,-26),p+V3(dx*6,-12,-46)],[18,15],[14,11],(0,1,.3),[CLD,ID])
    save(s,'wA','warden padlock')
def B():
    s=Skin()
    # robed and bent; two huge hands closed before him: their fingers are the bars, the prisoner burns inside
    s.part('robe'); R=[flat(s,0,40,190,170,14,2.3),flat(s,120,44,160,146,14,2.3),flat(s,300,44,150,128,14,2.4),flat(s,470,24,196,124,14,2.6),flat(s,570,-12,168,104,14,2.4),flat(s,620,-44,90,70,14)]
    skin(s,R,[RBD,RB,RB,RB,RB],a=(0,0,40),b=(0,640,-56))
    s.part('hood'); H=[upr(s,-10,600,78,70,10),upr(s,-90,640,92,92,10,2.3),upr(s,-160,630,76,86,10,2.3),upr(s,-186,626,60,70,10,2.3)]; skin(s,H,[RB,RB,RBD],a=(0,600,20)); I=[H[-1],upr(s,-140,624,44,52,10)]; skin(s,I,[DK]); s.fan(I[-1],(0,620,-120),DK)
    s.part('eye'); 
    for q in(1,-1): s.decal([(q*34,650,-176),(q*8,636,-184),(q*10,622,-184),(q*32,634,-178)],FIL,(0,-.1,-1),lift=3)
    c=V3(0,350,-250)
    s.part('fire'); E=[flat(s,c[1]-70,c[2],30,30,6),flat(s,c[1]-30,c[2],66,66,6),flat(s,c[1]+20,c[2],50,50,6,turn=20),flat(s,c[1]+70,c[2],20,20,6)]; skin(s,E,[FI,FI,FIL],a=(0,c[1]-90,c[2]),b=(14,c[1]+116,c[2]))
    for q in(1,-1):
        s.part('sleeve'); a=s.limb([((q*150,500,0),84,90),((q*236,400,-60),70,78),((q*250,350,-130),60,70),((q*214,350,-190),74,84)],[RB,RB,RBD],sides=8,ridge=(q,0,0))
        s.part('hand'); s.limb([((q*220,350,-180),40,46),((q*176,350,-226),52,66),((q*150,350,-250),44,84)],[PAD,PA],sides=7,ridge=(q,0,0))
        for i,(u,dz) in enumerate(((66,-6),(24,-14),(-20,-14),(-62,-6))):
            o=lambda x,y,z:(q*x,c[1]+y,c[2]+z); quill(s,[o(140,u*.8,dz-10),o(132,u*1.4,dz-60),o(92,u*1.75,dz-112),o(30,u*1.75,dz-128),o(-26,u*1.55,dz-116)],[19,17,15,12],[17,15,13,10],lambda p:(p[0],0,p[2]-c[2]),[PA,PA,PA,PAD])
        quill(s,[o(150,60,20),o(120,120,10),o(60,150,-10),o(-10,146,-20)],[22,20,16],[18,16,13],(0,1,0),[PA,PA,PAD])
        quill(s,[o(150,-70,20),o(110,-124,10),o(40,-140,-20)],[22,20],[18,16],(0,-1,0),[PA,PAD])
        s.part('foot'); quill(s,[(q*80,30,-60),(q*88,26,-150),(q*90,0,-196)],[40,42],[30,24],(0,1,0),[ID,ID])
    s.part('robe'); s.hem([R[0][i] for i in range(14)],(0,-1,0),[8],RBD,RBD,loop=True) if 0 else None
    save(s,'wB','warden finger cell')
if __name__=="__main__": A();B()
