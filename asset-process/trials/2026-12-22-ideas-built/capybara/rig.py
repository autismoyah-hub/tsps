from osrskit.rig import Rig
X = dict(F=(25,-50), H=(25,74)); BACK = 142
def rig():
    R = Rig('capybara'); J = R.joint; J('pelvis',None,(0,100,66)); J('loin','pelvis',(0,104,26)); J('chest','loin',(0,102,-16)); J('neck','chest',(0,108,-64)); J('head','neck',(0,112,-84)); J('jaw','head',(0,92,-104))
    for q, N in ((1,'L'),(-1,'R')):
        J('ear'+N,'head',(q*16,140,-96))
        for a, up in (('F','chest'),('H','pelvis')): x, z = X[a]; J(f'{a}{N}0',up,(q*(x+3),76 if a == 'F' else 84,z - (0 if a == 'F' else 6))); J(f'{a}{N}1',f'{a}{N}0',(q*x,26,z+(1 if a == 'F' else 9))); J(f'{a}{N}2',f'{a}{N}1',(q*x,9,z+1))
    R.fade('body',[1]); return R
LEGS = [((f'{a}{n}0',f'{a}{n}1',f'{a}{n}2'),(q*X[a][0],0,X[a][1]),None,-1 if a == 'F' else 1) for a in 'FH' for q, n in ((1,'L'),(-1,'R'))]
