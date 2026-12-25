import sys; sys.path.insert(0, 'E:/unified-scratch/night/ideas/plain/lib')
from own import Over
def rig():
    R = Over('donkey'); J = R.joint
    J('pelvis', None, (0,132,62), own=[83,85,57]); J('loin','pelvis',(0,124,22), own=[50]); J('chest','loin',(0,122,-6), own=[36,37]); J('neck','chest',(0,148,-66), own=[33]); J('head','neck',(0,186,-93), own=[30,25])
    J('earL','head',(8,208,-96), own=[23]); J('earR','head',(-8,208,-96), own=[28]); J('tail1','pelvis',(0,148,98), own=[81,78]); J('tail2','tail1',(0,130,113), own=[76]); J('tail3','tail2',(0,104,118), own=[74,73])
    for q, n, a, f, h, t, c, k in ((1,'L',[8,6,5],[3],[1],[64,63],[61],[59]), (-1,'R',[17,15,14],[12],[10],[71,70],[68],[66])):
        J('FU'+n,'chest',(q*18,116,-56), own=a); J('FL'+n,'FU'+n,(q*15.5,50,-58), own=f); J('FF'+n,'FL'+n,(q*15,17,-60), own=h)
        J('HU'+n,'pelvis',(q*22,120,66), own=t); J('HL'+n,'HU'+n,(q*18,55,90), own=c); J('HF'+n,'HL'+n,(q*19.5,17,84), own=k)
    return R
LEGS = [(['FUL','FLL','FFL'],(15,0,-63),None,-1), (['FUR','FLR','FFR'],(-15,0,-63),None,-1), (['HUL','HLL','HFL'],(19.5,0,81),None,1), (['HUR','HLR','HFR'],(-19.5,0,81),None,1)]
BACK = 154
