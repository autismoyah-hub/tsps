import numpy as np
from scipy.cluster.vq import kmeans2
from ai3d_crisp_osrs import *
for name,k in [('apose-body',8),('glaive',5),('buckler',5)]:
    d=np.load(HERE/f'work/{name}-dense.npz');C=d['C'];c,n,a=face_geom(d['V'],d['F'])
    lab=srgb_lab(C);L,A,Bb=lab.T;ch=np.hypot(A,Bb);h=np.degrees(np.arctan2(Bb,A))%360
    np.random.seed(1);cent,cl=kmeans2(lab,k,minit='++',seed=1)
    print(name)
    for j in np.argsort(cent[:,0]):
        m=cl==j;print('  L %5.1f C %5.1f H %5.0f  area %.3f  rgb %s  z %.2f..%.2f'%(cent[j,0],np.hypot(*cent[j,1:]),np.degrees(np.arctan2(cent[j,2],cent[j,1]))%360,a[m].sum()/a.sum(),(np.median(C[m],0)*255).astype(int),np.percentile(c[m,2],5),np.percentile(c[m,2],95)))
