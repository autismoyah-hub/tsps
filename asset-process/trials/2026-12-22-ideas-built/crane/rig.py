from osrskit.rig import Rig
HIP = 96; X = 11
def rig():
    R = Rig('crane'); J = R.joint; J('body',None,(0,112,4)); J('n1','body',(0,122,-26)); J('n2','n1',(0,146,-44)); J('n3','n2',(0,172,-38)); J('head','n3',(0,192,-44)); J('bill','head',(0,188,-56)); J('tail','body',(0,116,40))
    for q, N in ((1,'L'),(-1,'R')):
        J('w'+N,'body',(q*15,126,-14)); J('t'+N,'w'+N,(q*19,116,26)); J(f'{N}0','body',(q*X,100,6)); J(f'{N}1',f'{N}0',(q*X,49,12)); J(f'{N}2',f'{N}1',(q*X,8,2))
    R.fade('body',[1]); return R
LEGS = [((f'{n}0',f'{n}1',f'{n}2'),(q*X,0,0),None,1) for q, n in ((1,'L'),(-1,'R'))]
