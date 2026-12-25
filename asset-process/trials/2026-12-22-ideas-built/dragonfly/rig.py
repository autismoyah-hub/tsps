from osrskit.rig import Rig
H = 128
def rig():
    R = Rig('dragonfly'); J = R.joint; J('body', None, (0,H,-10)); J('head','body',(0,H+4,-46)); J('ab1','body',(0,H+4,22)); J('ab2','ab1',(0,H+6,56)); J('ab3','ab2',(0,H+6,92)); J('ab4','ab3',(0,H+5,124))
    for q, N in ((1,'L'),(-1,'R')):
        J('wf'+N,'body',(q*13,H+20,-16)); J('wh'+N,'body',(q*12,H+19,8))
        for i, z in enumerate((-32,-20,-6)): J(f'l{i}{N}','body',(q*8,H-16,z))
    R.fade('body', [1]); return R
