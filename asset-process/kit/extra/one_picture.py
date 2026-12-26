"""ONE picture, in perspective: the camera it was seen with, places read from it, and your body laid over it.

    python one.py fit PICTURE marks.json cam.json      marks: {"high": 330, "pairs": {"fist": [[x,y],[x,y]], ...}, "ground": [[x,y],..], "top": [x,y]}
         pairs: the same place on the creature's OWN LEFT first, then on its own right (pixels of the picture). Four pairs and more, at different heights and depths;
         a pair whose two pixels both stand on the floor: name it with a leading "0". "top": the highest point, on or near the middle. Prints each place as (x, up, back) and how far it misses in pixels.
    python one.py at cam.json px,py x=40 | up=120 | back=-30       a pixel and one known number give the other two
    python one.py over PICTURE cam.json model.bin out.png           the body's edges over the picture, outline in red; prints the share the two outlines have in common (plain ground needed)
    python one.py turn PICTURE cam.json model.bin cam2.json        the camera set anew by your finished outline (half a minute); then `over` with it

Frame: x the creature's own left, up, back (its face to minus back), feet on 0. Trust it across the line of sight, not along it: a pair 2 pixels wrong moves in depth by 5 to 15 units."""
import sys,os,json; import numpy as np; from scipy.optimize import least_squares
def cam(p):
    """yaw, pitch, distance, focal length in pixels, and the place (across, up) the middle of the picture looks at"""
    y,t,D,f,ox,oy,W,H=p; c,s,ct,st=np.cos(y),np.sin(y),np.cos(t),np.sin(t)
    R=np.array([[c,0,s],[-s*st,ct,c*st],[-s*ct,-st,c*ct]])        # rows: right, up, away
    def pr(X): q=np.atleast_2d(X)@R.T-[ox,oy,-D]; return np.c_[W/2+f*q[:,0]/q[:,2],H/2-f*q[:,1]/q[:,2]]
    def ray(u): return R.T@np.array([ox,oy,-D]),R.T@np.array([(u[0]-W/2)/f,(H/2-u[1])/f,1.])
    return pr,ray
def fit(m,W,H):
    N=list(m['pairs']); A=np.array([m['pairs'][n] for n in N],float); G=np.array([n[0]=='0' for n in N]); g=np.array(m.get('ground',[]),float).reshape(-1,2); top=np.array(m['top'],float); h=m['high']; best=None
    def parts(v):
        p=(v[0],v[1],v[2]*h,v[3]*W,v[4]*h,v[5]*h,W,H); P=v[6:6+3*len(N)].reshape(-1,3)*h; return p,P,v[6+3*len(N):-1].reshape(-1,2)*h,v[-1]*h
    def res(v):
        p,P,Q,tb=parts(v); pr,_=cam(p); r=[pr(P)-A[:,0],pr(P*[-1,1,1])-A[:,1],pr([[0,h,tb]])-top,np.c_[P[:,1]*G,0*G]*W/h]      # floor pairs weigh as pixels
        if len(g): r.append(pr(np.c_[Q[:,0],0*Q[:,0],Q[:,1]])-g)
        return np.r_[np.concatenate(r).ravel(),(P[:,2].mean()+tb)*1e-2*W/h,np.log(v[2]/3)*30]                                   # the middle in depth is free: held softly; the distance too, when the picture does not tell
    for y0 in (-.9,-.5,.5,.9):
        for t0 in (.15,.45):
            v=np.r_[y0,t0,4,2.5,0,.5,np.tile([.2,.4,0],len(N)),np.zeros(2*len(g)),0]; b=np.full(len(v),3.); lo,hi=-b,b.copy(); lo[1],hi[1]=-.3,1.2; lo[2],hi[2]=1.3,30; lo[3],hi[3]=.5,30; lo[6:6+3*len(N):3]=0
            s=least_squares(res,v,bounds=(lo,hi),x_scale='jac',max_nfev=300,loss='soft_l1',f_scale=2.)
            if best is None or s.cost<best.cost: best=s
    p,P,Q,tb=parts(best.x); pr,_=cam(p); miss=np.c_[np.linalg.norm(pr(P)-A[:,0],axis=1),np.linalg.norm(pr(P*[-1,1,1])-A[:,1],axis=1)]; return p,dict(zip(N,P)),miss,tb,Q
def mask(a): a=a.astype(float); k=np.r_[a[:12].reshape(-1,3),a[-12:].reshape(-1,3)]; return np.linalg.norm(a-np.median(k,0),axis=2)>26
def turn(pic,c,body):
    """the camera that lays this body best over the picture, from the one given on: the outline decides"""
    from scipy.optimize import minimize
    c=np.array(c[:8],float); k=np.array([.05,.05,60,60*c[3]/c[2],8,8]); f=lambda v:-over(pic,np.r_[c[:6]+v*k,c[6:]],body,None); b=minimize(f,np.zeros(6),method='Nelder-Mead',options=dict(maxfev=160,initial_simplex=np.r_[np.zeros((1,6)),np.eye(6)*1.5])); return np.r_[c[:6]+b.x*k,c[6:]],-b.fun
def over(pic,c,body,out):
    from PIL import Image,ImageDraw; sys.path.insert(0,os.environ['KIT']); from osrskit.model import Model
    m=Model.load(body); V=m.V*[1,-1,1]; V[:,1]-=V[np.unique(m.F)][:,1].min(); im=Image.open(pic).convert('RGB'); q=cam(c)[0](V-[0,0,c[8] if len(c)>8 else 0]); s=Image.new('L',im.size); d=ImageDraw.Draw(s); [d.polygon([tuple(q[i]) for i in f],fill=255) for f in m.F]; A,B=np.array(s)>0,mask(np.array(im))
    import scipy.ndimage as nd; l,n=nd.label(B); B=l==1+np.argmax(nd.sum(B,l,range(1,n+1))); o=np.array(im); o[A&~nd.binary_erosion(A,iterations=3)]=(230,20,20); im=Image.fromarray(o); d=ImageDraw.Draw(im)
    [d.line([tuple(q[f[i]]),tuple(q[f[(i+1)%3]])],fill=(20,60,230)) for f in m.F for i in range(3) if (lambda u,v:u[0]*v[1]-u[1]*v[0])(q[f[1]]-q[f[0]],q[f[2]]-q[f[0]])>0]; im.save(out) if out else None; return (A&B).sum()/(A|B).sum()
if __name__=='__main__':
    a=sys.argv[1:]
    if not a: sys.exit(__doc__)
    if a[0]=='fit':
        from PIL import Image
        W,H=Image.open(a[1]).size; m=json.load(open(a[2])); p,P,miss,tb,Q=fit(m,W,H); json.dump([float(x) for x in p],open(a[3],'w')); print(f'seen from {np.degrees(p[0]):.0f} degrees round (+: its left side shows), {np.degrees(p[1]):.0f} above, {p[2]:.0f} units off, {2*np.degrees(np.arctan(W/2/p[3])):.0f} degrees wide; misses {miss.mean():.1f} pixels, worst {miss.max():.1f}')
        for (n,x),k in zip(P.items(),miss): print(f'  {n:14} x {x[0]:6.0f}  up {x[1]:6.0f}  back {x[2]:6.0f}   misses {k[0]:.1f} {k[1]:.1f}'+('   <- not a mirror pair, or marked wrongly' if k.max()>max(4,3*np.median(miss)) else ''))
        for q in Q: print(f'  on the floor   x {q[0]:6.0f}  up      0  back {q[1]:6.0f}')
        print(f'  top back {tb:.0f}')
    elif a[0]=='at':
        O,d=cam(json.load(open(a[1])))[1](tuple(map(float,a[2].split(',')))); k,v=a[3].split('='); i=('x','up','back').index(k); X=O+d*(float(v)-O[i])/d[i]; print('x %.0f  up %.0f  back %.0f'%tuple(X))
    elif a[0]=='turn': c,v=turn(a[1],json.load(open(a[2])),a[3]); json.dump([float(x) for x in c],open(a[4],'w')); print(f'seen from {np.degrees(c[0]):.0f} round, {np.degrees(c[1]):.0f} above, {c[2]:.0f} off: outlines share {v:.2f}')
    elif a[0]=='over': print('outlines share %.2f'%over(a[1],json.load(open(a[2])),a[3],a[4]))
