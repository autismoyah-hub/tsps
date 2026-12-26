"""A small maker for skin drawn by hand: named points, faces that look away from a given point, strips between rings, one half mirrored."""
import numpy as np
class Mk:
    def __init__(s): s.P=[]; s.n={}; s.F=[]; s.K=[]; s.L=[]; s.lab=None
    def p(s,name,x,u,z,lab=None):
        s.P.append((float(x),float(u),float(z))); s.L.append(lab or s.lab); i=len(s.P)-1
        if name is not None: s.n[name]=i
        return i
    def pts(s,rows):                                                          # 'a 1 2 3; b 4 5 6'
        for r in rows.replace('\n',';').split(';'):
            w=r.split()
            if w: s.p(w[0],*map(float,w[1:4]))
    def i(s,a): return s.n[a] if isinstance(a,str) else int(a)
    def f(s,abc,k,away):
        t=[s.i(a) for a in (abc.split() if isinstance(abc,str) else abc)]
        for j in range(1,len(t)-1):
            q=(t[0],t[j],t[j+1]); a,b,c=(np.array(s.P[x]) for x in q); n=np.cross(b-a,c-a)
            if n@n<1e-6: continue
            m=(a+b+c)/3; w=np.array(away(m) if callable(away) else away,float)
            if n@(m-w)<0: q=(q[0],q[2],q[1])
            s.F.append(q); s.K.append(k)
    def strip(s,A,C,k,away,close=True):                                      # shortest skin between two rings or two lines of any number of points
        A=[s.i(a) for a in A]; C=[s.i(c) for c in C]
        if close:                                                            # begin at the nearest pair, same way round
            D=lambda a,c: np.linalg.norm(np.array(s.P[a])-s.P[c]); best=None
            for R in (C,C[::-1]):
                for o in range(len(R)):
                    q=R[o:]+R[:o]; d=sum(D(A[int(j*len(A)/12)%len(A)],q[int(j*len(q)/12)%len(q)]) for j in range(12))
                    if best is None or d<best[0]: best=(d,q)
            C=best[1]; A=A+[A[0]]; C=C+[C[0]]
        n,m=len(A)-1,len(C)-1; D=lambda i,j: np.linalg.norm(np.array(s.P[A[i]])-s.P[C[j]]); cost={(0,0):0.}; back={}
        for i in range(n+1):
            for j in range(m+1):
                for a,b in ((i-1,j),(i,j-1)):
                    if (a,b) in cost and cost[a,b]+D(i,j)<cost.get((i,j),9e9): cost[i,j]=cost[a,b]+D(i,j); back[i,j]=(a,b)
        q=(n,m)
        while q!=(0,0):
            a,b=back[q]; s.f((A[a],C[b],A[q[0]] if a!=q[0] else C[q[1]]),k,away); q=(a,b)
    def ring(s,rows,lab=None): return [s.p(None,*r,lab=lab) for r in rows]
    def mirror(s,swap=lambda l: l):
        n=len(s.P); m=[i if abs(p[0])<1e-6 else n+j for j,(i,p) in enumerate(zip(range(n),s.P))]
        s.P+= [(-x,u,z) for x,u,z in s.P]; s.L+=[swap(l) for l in s.L]; s.F+=[(m[a],m[c],m[b]) for a,b,c in s.F]; s.K+=s.K; return m
def loops(F):
    """open edges as rings of points"""
    E={(int(a),int(b)) for t in F for a,b in ((t[0],t[1]),(t[1],t[2]),(t[2],t[0]))}; nx={b:a for a,b in E if (b,a) not in E}; out=[]; seen=set()
    for s in list(nx):
        if s in seen: continue
        l=[s]; seen.add(s)
        while nx.get(l[-1]) is not None and nx[l[-1]] not in seen: l.append(nx[l[-1]]); seen.add(l[-1])
        out.append(l)
    return out
