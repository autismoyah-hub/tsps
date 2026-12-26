from osrskit.rig import Rig
BACK = 176; X = dict(F=(59,-46), H=(95,58))
def rig():
    R = Rig('bullfrog'); J = R.joint; J('pelvis',None,(0,66,76)); J('loin','pelvis',(0,84,36)); J('chest','loin',(0,108,-8)); J('neck','chest',(0,116,-38)); J('head','neck',(0,118,-54)); J('jaw','head',(0,93,-46)); J('sac','jaw',(0,78,-52)); J('ring','head',(0,106,-145))
    J('tongue','head',(0,84,-80))
    for q, N in ((1,'L'),(-1,'R')):
        J('lid'+N,'head',(q*40,142,-74))
        J(f'F{N}0','chest',(q*54,86,-32)); J(f'F{N}1',f'F{N}0',(q*76,47,-18)); J(f'F{N}2',f'F{N}1',(q*63,12,-40))
        J(f'H{N}0','pelvis',(q*54,60,70)); J(f'H{N}1',f'H{N}0',(q*99,70,2)); J(f'H{N}2',f'H{N}1',(q*91,13,78))
    R.fade('body',[1]); return R
LEGS = [((f'{a}{n}0',f'{a}{n}1',f'{a}{n}2'),(q*X[a][0],0,X[a][1]),None,1 if a == 'F' else -1) for a in 'FH' for q, n in ((1,'L'),(-1,'R'))]
