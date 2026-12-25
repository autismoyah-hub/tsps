import sys,io,contextlib
src=open('build.py').read(); exec(src)
for nm,f,ts in (('death',death,(20,50,72,88,100,166)),('slam',hit,(5,20,40)),('warn',warn,(60,120)),('attack',rake,(26,36,50)),('idle',idle,(0,)),('walk',walk,(0,18,36))):
    for t in ts:
        p=f(t); l={j:round(R.low(p,BODY,[j])) for j in R.J}; print(nm,t,{k:v for k,v in l.items() if v<-3 and v>-9e8}, 'top',max(int(((np.array([q for q,b in zip(s.P,s.L) if b==j],float)@R.frame(p,j)[0].T+R.frame(p,j)[1])[:,1]).max()) for j in ('w1L','head','w1R','g1L','g1R','chest','pelvis')))
