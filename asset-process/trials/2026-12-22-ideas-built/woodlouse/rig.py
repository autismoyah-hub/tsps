from osrskit.rig import Rig
SEG = ['s1','s2','s3','s4','s5']
FOOT = [(-43,58,-20),(-21,65,-10),(3,67,2),(24,64,12),(43,54,22)]      # back, how far out, how far the foot trails
ZC = {'head':-53,'s1':-32,'s2':-9,'s4':15,'s5':35,'t1':54,'t2':67}
def rig():
    R = Rig('woodlouse'); J = R.joint; J('s3', None, (0,22,3))
    for a, b in (('s2','s3'),('s1','s2'),('head','s1'),('s4','s3'),('s5','s4'),('t1','s5'),('t2','t1')): J(a, b, (0,20,ZC[a]))
    for q, N in ((1,'L'),(-1,'R')):
        J('an'+N,'head',(q*10,18,-70)); J('am'+N,'an'+N,(q*25,39,-92))
        for i, n in enumerate(SEG): J(f'l{i}{N}', n, (q*(FOOT[i][1]-34),13,FOOT[i][0]))
    R.fade('body', [1]); return R
