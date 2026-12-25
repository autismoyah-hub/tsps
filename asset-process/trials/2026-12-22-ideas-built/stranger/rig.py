from osrskit.rig import Rig
HIP = 196; FOOT = 23
def rig():
    R = Rig('stranger'); J = R.joint; J('body', None, (0,0,0)); J('pelvis','body',(0,HIP,0)); J('chest','pelvis',(0,212,0)); J('neck','chest',(0,256,-2)); J('head','neck',(0,266,-8))
    for q, N in ((1,'L'),(-1,'R')):
        J('st'+N,'body',(q*13,HIP,0)); J('ear'+N,'head',(q*16,284,-8))
        J('arm'+N,'chest',(q*20,249,-1)); J('fore'+N,'arm'+N,(q*42,222,1)); J('hand'+N,'fore'+N,(q*53,194,-8))
        J('cf'+N,'pelvis',(q*10,196,-10)); J('cb'+N,'pelvis',(q*10,196,8))
    R.fade('skin', [1]); return R
