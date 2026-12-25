"""The skeleton of Rimeglass: a tortoise. The root is his shell; neck of three joints and head go out of it before, four legs under it, tail behind."""
from osrskit.rig import Rig          # hips and shoulders lie deep under the shell (they were at its edge, and the legs were asked for 1.5 of their length)
FEET = {'FL': (214, 0, -190), 'FR': (-214, 0, -190), 'HL': (212, 0, 172), 'HR': (-212, 0, 172)}
def rig():
    R = Rig('rimeglass'); J = R.joint
    J('shell', None, (0,260,10)); J('crown', 'shell', (0,300,10))
    J('neck1', 'shell', (0,236,-226)); J('neck2', 'neck1', (0,256,-310)); J('neck3', 'neck2', (0,300,-386)); J('head', 'neck3', (0,334,-440)); J('jaw', 'head', (0,312,-462))
    J('tail1', 'shell', (0,214,262)); J('tail2', 'tail1', (0,160,330))
    for q, n in ((1,'L'), (-1,'R')):
        J('F'+n+'0', 'shell', (q*106,244,-146)); J('F'+n+'1', 'F'+n+'0', (q*212,140,-160)); J('F'+n+'2', 'F'+n+'1', (q*214,44,-186))
        J('H'+n+'0', 'shell', (q*106,240,138)); J('H'+n+'1', 'H'+n+'0', (q*210,138,142)); J('H'+n+'2', 'H'+n+'1', (q*212,44,176))
    return R
LEGS = [(['FL0','FL1','FL2'], FEET['FL'], None, (.8,.3,-.4)), (['FR0','FR1','FR2'], FEET['FR'], None, (-.8,.3,-.4)), (['HL0','HL1','HL2'], FEET['HL'], None, (.8,.3,-.35)), (['HR0','HR1','HR2'], FEET['HR'], None, (-.8,.3,-.35))]
