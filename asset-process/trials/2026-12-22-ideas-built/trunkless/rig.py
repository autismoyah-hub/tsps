from osrskit.rig import Rig
X = 112; ANK = 104
def rig():
    R = Rig('trunkless'); J = R.joint; J('mid', None, (0,0,0))
    for q, N in ((1,'L'),(-1,'R')):
        J('foot'+N,'mid',(q*X,0,20)); J('toes'+N,'foot'+N,(q*X,8,-128)); J('shin'+N,'foot'+N,(q*X,ANK,14))
    J('topR','shinR',(-X+30,318,60)); R.fade('stone',[1]); return R
