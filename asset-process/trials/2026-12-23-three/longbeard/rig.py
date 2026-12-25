from osrskit.rig import Rig
BACK = 210; LV = dict(b1=206, b2=164, b3=120, b4=76, b5=34)
def rig():
    R = Rig('longbeard'); J = R.joint; J('pelvis',None,(0,84,0)); J('waist','pelvis',(0,124,0)); J('chest','waist',(0,168,0)); J('head','chest',(0,226,0)); J('nose','head',(0,228,-80))
    for n, up in (('b1','chest'),('b2','chest'),('b3','waist'),('b4','pelvis'),('b5','pelvis')): J(n, up, (0,LV[n],0))
    for q, N in ((1,'L'),(-1,'R')):
        J('brow'+N,'head',(q*12,254,-66)); J('arm'+N,'chest',(q*26,200,-94)); J('fore'+N,'arm'+N,(q*55,169,-97)); J('hand'+N,'fore'+N,(q*73,63,-100))
        J('hip'+N,'pelvis',(q*42,92,6)); J('knee'+N,'hip'+N,(q*44,56,-6)); J('foot'+N,'knee'+N,(q*46,22,4))
    R.fade('body',[1]); return R
LEGS = [((f'hip{N}',f'knee{N}',f'foot{N}'),(q*46,0,0),None,-1) for q, N in ((1,'L'),(-1,'R'))]; ARMS = [('armL','foreL','handL'),('armR','foreR','handR')]
