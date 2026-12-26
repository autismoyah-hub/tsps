exec(open('still.py').read().replace("R.write('clips',weighted=True)","pass"))
own=[j for j in BN if (LAB==NUM[j]).any() and j not in SH and j[:2]!='sq']; dist=lambda a,b: float(np.linalg.norm(a-b,axis=1).max())
MS={n:{t:mesh(p) for t,p in c['keys'].items()} for n,c in R.clips.items()}; I0=mesh(idle(0)); vis=np.isin(LAB,[NUM[j] for j in own])
for n,D_ in MS.items():
    T=list(D_); lows=[]
    for t in T:
        for j in own:
            v=D_[t][LAB==NUM[j]][:,1].min()
            if v<-1.2: lows.append((round(float(v),1),j,t))
    st=[(round(dist(D_[a][vis],D_[b][vis])),b) for a,b in zip(T,T[1:])]; print('MEAS',n,'under the floor',sorted(lows)[:7]); print('MEAS',n,'biggest step between keys',sorted(st)[-6:]); 
    over=sorted(((round(float(v),2),k[0],k[1][1]) for k,v in REACH.items() if k[1] and k[1][0]==n and k[0]!='armR' and v>1.01 and (k[0][:4]=='foot' or CLIPS[n][0](k[1][1])['onw'].get(k[0],1)>.5)))[-5:]; print('MEAS',n,'legs asked too far',over,'fist short by',max((round(float(v),1),k[1][1]) for k,v in REACH.items() if k[1] and k[1][0]==n and k[0]=='armR'))
    r=[]
    for t,p in R.clips[n]['keys'].items(): X=np.array([R.world(p,x) for x in LINKS[2:]]); r.append((round(float(np.linalg.norm(np.diff(X,axis=0),axis=1).sum())/SEG,3),t))
    print('MEAS',n,'rope length, share of its own',min(r),max(r))
f=lambda n,i: MS[n][list(MS[n])[i]]
print('MEAS joins: idle0-lull first',dist(I0[vis],f('lull',0)[vis]),'lull last-calm first',dist(f('lull',-1)[vis],f('calm',0)[vis]),'calm last-calm first',round(dist(f('calm',-1)[vis],f('calm',0)[vis]),2),'calm first-lift first',dist(f('calm',0)[vis],f('lift',0)[vis]),'lift last-idle first',dist(f('lift',-1)[vis],I0[vis]))

for n,D_ in MS.items():
    T=list(D_)
    for a,b in zip(T,T[1:]):
        e=[(round(dist(D_[a][LAB==NUM[j]],D_[b][LAB==NUM[j]])),j) for j in own]
        if max(e)[0]>44: print('MEAS big',n,b,sorted(e)[-6:])

for n in MS:                                                                   # what is planted stays where it is
    D_=MS[n]; T=list(D_); bad=[]
    for e in ['foot'+q for q in 'LR']+[q+'2' for q,_ in CLEGS]:
        X=[D_[t][LAB==NUM[e]] for t in T]
        for i in range(1,len(T)):
            a,b=X[i-1],X[i]; k=(a[:,1]<1.8)&(b[:,1]<1.8)
            if k.any(): v=float(np.linalg.norm((a-b)[k][:,[0,2]],axis=1).max()); v>1.2 and bad.append((round(v,1),e,T[i]))
    print('MEAS',n,'slides on the floor',sorted(bad)[-8:])
L_=MS['lift']; print('MEAS lift rope: fist to collar / 290',{t:round(float(np.linalg.norm(R.world(p,'cneck',C0)-R.world(p,'handR',FR_))/SEG),2) for t,p in R.clips['lift']['keys'].items() if t%8==0 and t>50},'his hips up',{t:round(float(R.world(p,'pelvis')[1])) for t,p in R.clips['lift']['keys'].items() if t%8==0 and t>60})
print('MEAS lift hooves over the floor',{t:[round(float(L_[t][LAB==NUM[q+'2']][:,1].min()),1) for q,_ in CLEGS] for t in L_ if 38<=t<=62}); print('MEAS lull hooves',{t:[round(float(MS['lull'][t][LAB==NUM[q+'2']][:,1].min()),1) for q,_ in CLEGS] for t in MS['lull'] if 78<=t<=100 or t>124}); c=MS['calm'][0]; print('MEAS calm: her fore hooves',c[LAB==NUM['cFL2']][:,2].mean().round(),'trunk',R.world(R.clips['calm']['keys'][0],'cow').round(),'nose',c[LAB==NUM['chead']][:,2].max().round(),'his toes',min(c[LAB==NUM['foot'+e]][:,2].min() for e in 'LR').round(),'his seat',c[LAB==NUM['pelvis']][:,2].mean().round(),'seat lowest',c[LAB==NUM['pelvis']][:,1].min().round(1))

print('MEAS lift: the rope off the straight line',{t:round(max(float(np.linalg.norm(np.cross(R.world(p,x)-a,(c-a)/np.linalg.norm(c-a)))) for x in LINKS[2:]),1) for t,p in R.clips['lift']['keys'].items() if t>=70 and t%4==0 for a,c in [(R.world(p,'handR',FR_),R.world(p,'cneck',C0))]})
