import pickle,numpy as np
V,F,rgb=pickle.load(open('scratch/raw.pkl','rb')); c=V[F].mean(1)
print('torso: y | front b at x=0,20,40,60 | half width | back b at 0,20,40,60')
for y in (510,500,485,470,455,440,420,400,385,370,355,340,325,310,295,285):
    i=(abs(c[:,1]-y)<5)&(c[:,2]<45); r=[]
    for x in (0,20,40,60):
        k=i&(abs(abs(c[:,0])-x)<5); r.append((c[k,2].min().round(),c[k,2].max().round()) if k.any() else None)
    t=i&(abs(c[:,0])<92); print(y,[a and a[0] for a in r],abs(c[t,0]).max().round(),[a and a[1] for a in r])
print('leg: y | x range | b range (x>0)')
for y in (300,280,260,240,225,205,190,170,150,130,110,90,70,50,35,20,5):
    i=(abs(c[:,1]-y)<5)&(c[:,0]>2)&(c[:,0]<125)&((c[:,2]<60)|(y<90)); print(y,c[i,0].min().round(),c[i,0].max().round(),c[i,2].min().round(),c[i,2].max().round())
def seg(a,b,name,n=5):
    a,b=np.array(a,float),np.array(b,float); d=(b-a)/np.linalg.norm(b-a); u=np.cross(d,[0,0,1.]);u/=np.linalg.norm(u)
    for k in range(n+1):
        o=a+(b-a)*k/n; i=(abs((c-o)@d)<5)&(np.linalg.norm(c-o,axis=1)<48)&(c[:,2]<42); q=c[i]-o; print(name,o.round(),'u',(q@u).min().round(),(q@u).max().round(),'b',q[:,2].min().round(),q[:,2].max().round())
seg((92,468,0),(180,362,-8),'arm',6)
seg((180,362,-8),(212,285,-20),'hand',4)
