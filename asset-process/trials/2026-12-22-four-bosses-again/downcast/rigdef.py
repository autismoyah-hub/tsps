"""The skeleton of the Downcast: his root is the chest, he stands on his arms, and what hangs from it goes up: belly, hips, legs."""
from osrskit.rig import Rig
def rig():
    R = Rig('downcast'); J = R.joint
    J('chest', None, (0,250,-20)); J('belly', 'chest', (0,330,0)); J('hips', 'belly', (0,424,38))
    J('neck', 'chest', (0,206,-60)); J('head', 'neck', (0,182,-88)); J('jaw', 'head', (0,176,-104)); J('hair', 'head', (0,60,-113))
    for q, n in ((1,'L'), (-1,'R')):
        J('sh'+n, 'chest', (q*140,246,-28)); J('arm'+n, 'chest', (q*140,246,-28)); J('fore'+n, 'arm'+n, (q*212,140,-34)); J('hand'+n, 'fore'+n, (q*222,40,-92))
        J('thigh'+n, 'hips', (q*58,474,56)); J('shin'+n, 'thigh'+n, (q*154,622,16)); J('foot'+n, 'shin'+n, (q*164,748,58))
    return R
ARMS = [(['armL','foreL','handL'], (222,0,-104), None, (.75,.1,.65)), (['armR','foreR','handR'], (-222,0,-104), None, (-.75,.1,.65))]
