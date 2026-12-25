from osrskit.rig import Rig
# a flat hide along the ground in five links; the limbs are flaps
Z = [128, 84, 40, -4, -48, -88]; BACK = 120
def rig():
    R = Rig('threadbear'); J = R.joint; J('pelvis',None,(0,9,84)); J('mid','pelvis',(0,9,40)); J('loin','mid',(0,9,-4)); J('chest','loin',(0,9,-48)); J('neck','chest',(0,12,-88)); J('head','neck',(0,22,-112)); J('jaw','head',(0,22,-122)); J('rump','pelvis',(0,9,122))
    for q, N in ((1,'L'),(-1,'R')):
        J('ear'+N,'head',(q*36,58,-124))
        J(f'F{N}0','chest',(q*66,8,-62)); J(f'F{N}1',f'F{N}0',(q*112,8,-84)); J(f'F{N}2',f'F{N}1',(q*146,8,-104))
        J(f'H{N}0','pelvis',(q*64,8,98)); J(f'H{N}1',f'H{N}0',(q*112,8,122)); J(f'H{N}2',f'H{N}1',(q*142,8,146))
    R.fade('body',[1]); return R
