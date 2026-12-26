"""The Grasping Sun drawn by hand. Author space (x, up, back), the face looks to minus back. Everything stands about the middle of the wheel (0,0,0);
stance.py lifts it and bends the arms afterwards. Parts carry the names of their joints."""
import math
import numpy as np
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
S,C,TAU=math.sin,math.cos,math.tau
class Fine(Skin):
    """Keeps fractions while drawing (the arms are turned into their stance afterwards); points weld at 1/8 of a unit."""
    def v(self,x,up,back,label=None,new=False):
        p=(round(x*8)/8,round(up*8)/8,round(back*8)/8)
        if p in self._at and not new: return self._at[p]
        self.P.append(p); self.L.append(label if label is not None else self._label); self._at.setdefault(p,len(self.P)-1); return len(self.P)-1
    def decal(self,pts,col,look=(0,0,-1),label=None):
        """A loose flat mark that looks toward `look`, whatever order its corners are given in (a lone sheet is otherwise wound by chance and may not be drawn)."""
        i=[self.v(*p,label=label,new=True) for p in pts]; P=np.array(pts,float); n=sum(np.cross(P[k]-P[0],P[k+1]-P[0]) for k in range(1,len(P)-1)); n0=len(self.F)
        if n@np.array(look,float)<0: i=i[::-1]
        for k in range(1,len(i)-1): self.tri(i[0],i[k],i[k+1],col[k-1] if isinstance(col,(list,tuple)) else col)
        self._up=getattr(self,'_up',set())|set(range(n0,len(self.F)))
# --- paint. three families and one light
STONE,STONE_L,STONE_D,DEEP=h(12,1,25),h(11,1,33),h(12,1,17),h(10,1,8)
MOSS,MOSS_L=h(12,2,16),h(13,2,21)
GOLD,GOLD_L,GOLD_D,GOLD_X=h(7,4,37),h(7,5,45),h(6,4,26),h(5,4,15)
SKIN,SKIN_L,SKIN_D=h(2,4,15),h(2,4,19),h(1,4,10)
WHITE,WHITE_D,NAIL=h(7,1,66),h(7,1,48),h(3,4,12)
JADE,JADE_D=h(29,4,33),h(29,4,23)
MOON,MOON_L,MOON_D=h(38,1,66),h(38,1,71),h(38,1,52)
ROOT,ROOT_L=h(6,3,17),h(7,3,24)
BLACK,FLINT,FLINT_L=h(6,3,4),h(40,1,12),h(38,1,44)
FIRE,FIRE_L=h(7,7,62),h(9,7,84)
RS,RE,RW,RK=158,288,408,452                                  # radii: shoulder, elbow, wrist, knuckles
TH=[22.5+45*k for k in range(8)]
def polar(r,deg,z): t=math.radians(deg); return (r*S(t),r*C(t),z)

def wheel(s):
    s.part('ring'); n=16
    P=[(120,-50),(131,-66),(137,-60),(161,-58),(168,-64),(180,-44),(180,34),(166,52),(148,54),(142,46),(118,46)]
    R=[[s.v(*polar(r,360*(k-.5)/n,z)) for k in range(n)] for r,z in P]      # a flat of the wheel under each point and each arm
    for i,(a,b) in enumerate(zip(R,R[1:])):
        for k in range(n):
            col=[STONE_D,STONE_L,SKIN_D,STONE_L,STONE_L,STONE,STONE_D,STONE_L,STONE_D,SKIN][i]
            if i==2 and k%2==0: col=JADE                            # turquoise under each point, red between: the pattern repeats every 45 degrees
            s.quad(a[k],a[(k+1)%n],b[(k+1)%n],b[k],col,k%2)
    for k in range(8):                                        # sun's own points between the arms
        t=45*k; a=[s.v(*p) for p in (polar(172,t-11,-6),polar(170,t,-44),polar(172,t+11,-6),polar(170,t,30))]
        tip=polar(246,t,-22); [s.tri(a[i],a[(i+1)%4],s.v(*tip),c) for i,c in enumerate((GOLD,GOLD_L,GOLD_D,GOLD_D))]
    for k in range(8):
        t=45*k; s.glow(f'sun{k}',250); a=[polar(171,t-13,-8),polar(169,t,-49),polar(171,t+13,-8)]; tip=polar(255,t,-24)
        s.decal([a[0],a[1],tip],FIRE,polar(.4,t-90,-1)); s.decal([a[1],a[2],tip],FIRE_L,polar(.4,t+90,-1))
        for d0,d1 in((-11.25,11.25),(11.25,33.75)): s.decal([polar(138,t+d0,-62),polar(138,t+d1,-62),polar(160,t+d1,-61),polar(160,t+d0,-61)],FIRE)
        s.glow()
    for t in TH:                                              # stone sockets the arms come out of
        d=np.array(polar(1,t,0)); c=lambda r:tuple(d*r)
        L=[s.ring(c(r),w,w*.92,6,axis=tuple(d),turn=0) for r,w in((168,48),(190,52),(197,45),(184,37))]
        s.tube(L,[STONE,STONE_L,DEEP],close=None)

def face(s):
    """The day face: rows from crown to chin, five columns from the middle to the rim, mirrored."""
    s.part('hub'); Z=-54
    rim=lambda x: math.sqrt(max(0,124**2-x*x))
    rows=[[(0,124,Z),(30,120.3,Z),(56,110.6,Z),(72,101,Z),(83,92,Z)],
     [(0,94,-98),(24,93,-97),(46,93,-90),(66,92,-78),(83,92,Z)],
     [(0,64,-114),(28,68,-112),(60,71,-103),(86,71,-84),(105,66,Z)],
     [(0,38,-126),(18,32,-140),(58,50,-134),(94,55,-104),(114,48,Z)],
     [(0,24,-132),(16,18,-122),(52,36,-104),(88,38,-90),(119,34,Z)],
     [(0,2,-150),(19,0,-122),(52,6,-106),(90,12,-98),(124,8,Z)],
     [(0,-18,-166),(33,-19,-136),(62,-10,-127),(95,-14,-96),(123,-14,Z)],
     [(0,-27,-140),(27,-30,-128),(64,-44,-118),(92,-42,-88),(119,-34,Z)],
     [(0,-40,-140),(30,-42,-135),(64,-64,-112),(88,-66,-82),(108,-60,Z)],
     [(0,-90,-128),(28,-92,-123),(56,-84,-102),(72,-92,-76),(86,-89,Z)],
     [(0,-109,-116),(25,-108,-110),(43,-104,-94),(56,-106,-74),(66,-105,Z)],
     [(0,-124,Z),(20,-122.4,Z),(36,-118.7,Z),(50,-113.5,Z),(66,-105,Z)]]
    lab=lambda i,j:'jaw' if i in(9,10) and j<4 else 'hub'
    paint=[]
    for q in(1,-1):
        G=[[s.v(q*x,u,z,label=lab(i,j)) for j,(x,u,z) in enumerate(r)] for i,r in enumerate(rows)]
        col={0:(MOSS_L,MOSS,MOSS_L,MOSS),1:(JADE,JADE,JADE,JADE_D),2:(GOLD_L,GOLD_L,GOLD,GOLD_D),3:(GOLD_L,GOLD_X,GOLD_X,GOLD_D),4:(GOLD_L,0,0,GOLD_D),5:(GOLD_L,GOLD,GOLD_L,GOLD),6:(GOLD_X,GOLD_D,GOLD,GOLD_D),7:(GOLD,GOLD_L,GOLD_D,GOLD_D),8:(0,0,GOLD_D,GOLD_D),9:(GOLD_L,GOLD_L,GOLD_D,GOLD_D),10:(GOLD_D,)*4}
        turn={2:(0,1,1,0),5:(0,0,1,0),6:(1,0,1,0),7:(0,1,1,0)}
        for i in range(11):
            for j in range(4):
                if (i==4 and j in(1,2)) or (i==8 and j in(0,1)): continue
                s.quad(G[i][j],G[i][j+1],G[i+1][j+1],G[i+1][j],col[i][j],turn.get(i,(0,0,0,0))[j] if q>0 else turn.get(i,(0,0,0,0))[j])
        # eye: a slanted hollow, black, with the light set deep in it
        lo=[G[4][1],G[4][2],G[4][3],G[5][3],G[5][2],G[5][1]]; P=np.array([s.P[i] for i in lo]); c=P.mean(0)
        inn=[s.v(*(c+(p-c)*(.72,.66,.4)+(0,0,10))) for p in P]; s.bridge(lo,inn,BLACK)
        s.cap(inn,BLACK)
        s.glow('eye',0); e=[s.v(*(c+np.array(o)*(q,1,1)),new=True) for o in((-27,-7,2),(-8,7,1),(20,9,4),(27,2,6),(4,-9,3))]
        s.tri(e[0],e[1],e[4],FIRE); s.tri(e[1],e[2],e[4],FIRE_L); s.tri(e[2],e[3],e[4],FIRE); s.glow()
        # ear spool, over the band
        s.part('hub'); o=[s.ring((q*132,-4,z),r,r*1.05,8,'back',turn=22.5) for r,z in((22,-50),(30,-66),(24,-80),(13,-72))]; s.tube(o,[GOLD_D,GOLD_L,JADE],close=None); s.cap(o[3],GOLD_X)
        # corner fang of stone and the row of teeth
        G8,G9=G[8],G[9]
        a=[G8[0],G8[1],G8[2]]; b=[s.v(q*x,u,z) for x,u,z in((0,-40,-96),(28,-44,-94),(56,-64,-82))]; [s.quad(a[k],a[k+1],b[k+1],b[k],BLACK) for k in(0,1)]
        g=[G9[0],G9[1],G9[2]]; e=[s.v(q*x,u,z,label='jaw') for x,u,z in((0,-88,-90),(26,-88,-88),(50,-82,-78))]; [s.quad(g[k],g[k+1],e[k+1],e[k],BLACK) for k in(0,1)]
        [s.quad(b[k],b[k+1],e[k+1],e[k],BLACK) for k in(0,1)]; s.tri(G8[2],b[2],e[2],BLACK); s.tri(G8[2],e[2],G9[2],BLACK)
        T_=lambda pts,l,c:s.fan([s.v(q*x,u,z,label=l,new=True) for x,u,z in pts[:-1]],s.v(q*pts[-1][0],*pts[-1][1:],label=l,new=True),c)
        for x0,x1,u0,u1,z0,z1,dn in((1,15,-38,-39,-137,-134,16),(17,31,-39,-42,-134,-129,15),(33,53,-43,-57,-128,-114,30)):      # carved upper teeth: two blocks and a fang
            if dn<20:
                s.decal([(q*x,u,z) for x,u,z in((x0,u0,z0),(x1,u1,z1),(x1-1,u1-dn,z1+3),(x0+1,u0-dn,z0+3))],WHITE)
            else: T_([(x0,u0,z0),(x1,u1,z1),((x0+x1)/2,u0-6,z0+12),((x0+x1)/2-3,u0-dn-4,z0+6)],'hub',[WHITE,WHITE_D,WHITE_D])
        T_([(30,-90,-119),(48,-87,-107),(38,-89,-100),(38,-64,-114)],'jaw',[WHITE,WHITE_D,WHITE_D])
        # war paint under the eye: two red bars
        paint+=[[(q*(x+a*w),u) for u,w in((4,7),(-8,7.5),(-15,6.5),(-26,4.5),(-38,0)) for a in(-1,1)] for x in(51,75)]
    for q in(1,-1):
        for x0,x1,z0,z1,zt in((24,42,-113,-108.5,-103),(46,64,-108,-102,-97),(68,84,-99.5,-87,-86)): s.decal([(q*x,u,z) for x,u,z in((x0,69.5,z0),(x1,71.5,z1),((x0+x1)/2-1,89,zt))],GOLD_L)
    F=[np.array([s.P[i] for i in f]) for f,p in zip(s.F,s.part_of) if p=='hub']
    def on(x,u,up=5.5):                                       # the front of the face at (x,u), a little proud
        z=0
        for T in F:
            a,b,c=T[:,:2]; M=np.array([b-a,c-a]).T; d=np.linalg.det(M)
            if abs(d)<1e-6: continue
            w=np.linalg.solve(M,np.array((x,u))-a)
            if w[0]>=-1e-6 and w[1]>=-1e-6 and w.sum()<=1+1e-6: z=min(z,T[0,2]+w[0]*(T[1,2]-T[0,2])+w[1]*(T[2,2]-T[0,2]))
        return (x,u,z-up)
    for b in paint:                                           # war paint: two red bars under each eye
        for k in range(0,8,2):
            c=[b[k],b[k+1],b[k+3],b[k+2]] if k<6 else [b[k],b[k+1],b[k+2]]; s.decal([on(*p) for p in c],h(1,5,26))
    # the crack: over the crown, through the band, into the eye on his left
    for a,_ in(([(28,118),(36,116),(45,103),(39,104)],0),([(39,104),(45,103),(39,88),(34,90)],0),([(34,90),(39,88),(50,74),(45,73)],0),([(45,73),(50,74),(44,62),(41,63)],0),([(41,63),(44,62),(52,51)],0)): s.decal([on(*p,3) for p in a],BLACK)
    for x,u,z,dx,du,dz in((36,112,-66,-10,40,-16),(39,108,-74,10,52,-22),(43,103,-80,34,34,-26),(35,110,-60,-26,24,4)): s.blade((x,u-6,z+4),(x+dx,u+du,z+dz),6,(0,.3,-1),h(15,3,19),h(14,3,27),thick=2,bend=5)      # something grows out of the crack
    # the jewel in the band: his third light
    s.part('hub'); j=[s.v(*p) for p in((0,102,-104),(17,79,-114),(0,58,-120),(-17,79,-114))]; s.fan(j,(0,80,-124),[GOLD_X,GOLD_X,GOLD_X,GOLD_X])
    s.glow('eye',0); j=[s.v(*p,new=True) for p in((0,93,-115),(10,79,-121),(0,66,-125),(-10,79,-121))]; s.tri(j[0],j[1],j[3],FIRE_L); s.tri(j[1],j[2],j[3],FIRE); s.glow()
    # the tongue is a flint knife
    s.part('tongue'); T=[[(-15,-84,-104),(0,-80,-118),(15,-84,-104),(0,-88,-98)],[(-22,-116,-138),(0,-112,-150),(22,-116,-138),(0,-118,-132)],[(-17,-150,-148),(0,-146,-159),(17,-150,-148),(0,-152,-142)]]
    T=[s.pts(r) for r in T]
    for a,b in zip(T,T[1:]):
        for k in range(4): s.quad(a[k],a[(k+1)%4],b[(k+1)%4],b[k],(FLINT,FLINT_L,FLINT,FLINT)[k])
    s.cap(T[0],FLINT); s.fan(T[-1],(0,-192,-146),[FLINT,FLINT_L,FLINT,FLINT][::1])

def moon(s):
    """The night face, asleep, on the back of the hub."""
    s.part('hub'); Z=46
    a,b=[[s.v(*polar(120,360*(k+.5)/14,z),new=True) for k in range(14)] for z in(-56,48)]; s.between(a,b,STONE_D,both=False)      # the side of the hub: seen through the gap when he falls and the face is pushed back
    rows=[[(0,122,Z),(34,117,Z),(60,106,Z),(84,88,Z)],[(0,88,70),(30,86,69),(58,82,62),(84,88,Z)],[(0,44,82),(18,34,84),(62,44,76),(113,46,Z)],
          [(0,20,86),(16,14,76),(64,16,66),(122,8,Z)],[(0,-18,100),(18,-14,84),(62,-12,76),(121,-18,Z)],[(0,-34,82),(26,-40,80),(62,-44,68),(112,-50,Z)],
          [(0,-58,78),(24,-62,75),(52,-64,62),(98,-74,Z)],[(0,-88,68),(24,-86,64),(46,-82,56),(80,-92,Z)],[(0,-122,Z),(26,-119,Z),(52,-111,Z),(80,-92,Z)]]
    for q in(1,-1):
        G=[[s.v(q*x,u,z) for x,u,z in r] for r in rows]
        col=[(MOSS_L,MOSS,MOSS),(MOON_L,MOON,MOON_D),(MOON_L,MOON_D,MOON_D),(MOON_L,MOON,MOON),(MOON_D,MOON_L,MOON),(MOON,MOON,MOON_D),(MOON,MOON,MOON_D),(MOON_D,)*3]
        for i in range(8):
            for j in range(3): s.quad(G[i][j],G[i][j+1],G[i+1][j+1],G[i+1][j],col[i][j],(i+j)%2)
        for a in(((18,17,83),(40,4,83),(38,-9,85)),((40,4,83),(66,4,79),(66,-11,81),(38,-9,85)),((66,4,79),(93,21,67),(66,-11,81))): s.decal([(q*x,u,z) for x,u,z in a],DEEP,(0,0,1))      # shut lid: a dark hanging bow
        for a in(((18,17,83),(24,24,82),(44,17,80),(40,4,83)),((40,4,83),(44,17,80),(68,16,71),(66,4,79)),((66,4,79),(68,16,71),(97,28,60),(93,21,67))): s.decal([(q*x,u,z+1.5) for x,u,z in a],JADE,(0,0,1))
        s.decal([(q*x,u,z) for x,u,z in((0,-47,83),(30,-47,81),(46,-52,75),(30,-57,79),(0,-55,82))],DEEP,(0,0,1))
def roots(s):
    """Three roots torn out with the stone. They trail behind."""
    for n,p,w in (('rA',[(44,116,34),(84,66,72),(95,-30,90),(78,-128,108),(104,-218,166),(150,-244,258),(164,-257,338)],(13,19,14,20,13,11,3)),
                  ('rB',[(-88,-20,40),(-86,-88,76),(-54,-186,118),(-74,-240,196),(-48,-255,278)],(14,20,13,14,3)),
                  ('rC',[(-6,-108,40),(8,-150,80),(20,-224,128),(30,-256,200)],(13,16,10,3))):
        s.part(n+'0'); k=len(p); s.limb([(q,a,a*.9) for q,a in zip(p,w)],lambda i,j:ROOT_L if j in(0,5) else ROOT,exact=False, ridge=(0,1,.6),sides=5,crest=.4,labels=[n+'0']*(k-2)+[n+'1']*2)
    for n,p,w in(('rA0',[(94,-20,88),(118,-78,112),(112,-138,146)],7),('rA0',[(88,58,76),(58,88,78),(22,84,80)],7),('rA1',[(108,-222,176),(84,-246,226),(92,-258,276)],8),('rB0',[(-84,-84,78),(-106,-140,104),(-100,-190,140)],7),('rB1',[(-70,-236,186),(-110,-252,232),(-128,-259,280)],7)):
        s.part(n); s.bar(p,w,[ROOT_L,ROOT],n=4,w2=2)
PIV_ROOT={'rA0':(60,90,44),'rA1':(100,-215,165),'rB0':(-84,-50,50),'rB1':(-62,-220,150),'rC0':(0,-114,46),'rC1':(18,-215,122)}

def arm(s,k):
    """Arm k, drawn straight out along its radius; the elbow lies a little back, the palm looks forward."""
    t=TH[k]; d=np.array(polar(1,t,0)); q=np.array((C(math.radians(t)),-S(math.radians(t)),0)); b=np.array((0,0,1.)); at=lambda r,z=0,x=0:tuple(d*r+b*z+q*x)
    s.part(f'arm{k}')
    lab=[f'arm{k}']*4+[f'fore{k}']*4
    tone=lambda i,j:(SKIN_D if j in(0,5) else SKIN_L if j in(2,3) else SKIN) if i in(0,1,4,5) else (SKIN if j in(0,1,4,5) else SKIN_L)
    s.limb([(at(150),36,36),(at(206,2),40,45),(at(258,5),27,30),(at(278,10),29,33),(at(298,12),29,30),(at(334,4),32,37),(at(376,0),21,24),(at(398,0),18,19)],tone,exact=False, ridge=(0,0,1),sides=6,crest=.22,hollow=.12,labels=lab)
    s.part(f'fore{k}'); L=[s.ring(at(r),w,w,6,axis=tuple(d),turn=0) for r,w in((380,25),(386,33),(409,35),(414,26))]; s.cap(L[0],GOLD_D); s.tube(L,[GOLD_D,GOLD,GOLD_L],close='cap')
    # hand: chalk white
    s.part(f'hand{k}'); H=lambda r,x,z:s.v(*at(r,z,x))
    r0=[H(404,x,z) for x,z in((-16,8),(0,12),(16,8),(15,-8),(0,-10),(-15,-8))]
    r1=[H(430,x,z) for x,z in((-30,8),(0,15),(29,9),(28,-7),(0,-6),(-28,-8))]
    r2=[H(456,x,z) for x,z in((-38,4),(0,13),(37,4),(34,-9),(0,-7),(-35,-10))]
    s.tube([r0,r1,r2],[WHITE_D,WHITE],close=None); s.cap(r2,WHITE_D)
    def finger(r,x,dx,l,w,name,z=0,drop=14):
        s.part(name); a=[H(r+u,x+v,z+e) for u,v,e in((-5,-w,-3),(-5,0,w*.9),(-5,w,-3),(-5,0,-w*.8))]; m=[H(r+l*.5,x+dx*.55+v,z+4+e) for v,e in((-w*1.05,0),(0,w),(w*1.05,0),(0,-w))]
        for i in range(4): s.quad(a[i],a[(i+1)%4],m[(i+1)%4],m[i],WHITE if i<2 else WHITE_D)
        e=[H(r+l*.8,x+dx*.85+v,z+3-drop*.45+u) for v,u in((-w*.72,0),(0,w*.72),(w*.72,0),(0,-w*.7))]                       # the end joint, then a dark nail
        for i in range(4): s.quad(m[i],m[(i+1)%4],e[(i+1)%4],e[i],WHITE if i<2 else WHITE_D)
        s.fan(e,at(r+l*1.08,z-drop,x+dx),NAIL)
    for x,dx,l,w in((-30,-20,52,10.5),(-10,-6,68,11.5),(11,8,64,11),(30,22,48,10)): finger(456,x,dx,l,w,f'claw{k}')
    finger(426,(-1)**(k>3)*-26,(-1)**(k>3)*-34,48,12,f'hand{k}',z=-2,drop=12)
def everything():
    s=Fine(); wheel(s); face(s); moon(s); roots(s); [arm(s,k) for k in range(8)]; return s
