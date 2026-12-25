"""Joints of the Unshorn: a trunk of four pieces on four long legs, a neck, a long face with its jaw, two ears; and the wool on joints of its own, so that it can stand on end, swing after him and come off. +x is called L."""
from osrskit.rig import Rig


def rig():
    R = Rig('unshorn'); J = R.joint
    J('pelvis', None, (0, 350, 175)); J('loin', 'pelvis', (0, 372, 85)); J('mid', 'loin', (0, 372, -10)); J('chest', 'mid', (0, 366, -100))
    J('neck', 'chest', (0, 400, -225)); J('head', 'neck', (0, 470, -376)); J('jaw', 'head', (0, 366, -438)); J('tail', 'pelvis', (0, 400, 290))
    for q, n in ((1, 'L'), (-1, 'R')):
        J(f'ear{n}', 'head', (q * 84, 470, -410))
        J(f'F{n}x', 'chest', (q * 108, 320, -160)); J(f'F{n}0', 'chest', (q * 108, 320, -160)); J(f'F{n}1', f'F{n}0', (q * 122, 172, -140)); J(f'F{n}2', f'F{n}1', (q * 122, 44, -160))
        J(f'H{n}x', 'pelvis', (q * 104, 330, 170)); J(f'H{n}0', 'pelvis', (q * 104, 330, 170)); J(f'H{n}1', f'H{n}0', (q * 128, 172, 222)); J(f'H{n}2', f'H{n}1', (q * 128, 42, 200))
    for n, par, z in (('wC', 'chest', -170), ('wM', 'mid', -40), ('wL', 'loin', 70), ('wP', 'pelvis', 200)): J(n, par, (0, 380, z))
    for n, z in (('C', -170), ('M', -40), ('L', 70), ('P', 200)): J('s' + n, 'w' + n, (0, 290, z))          # the tips of the tufts: drawn out of the wool when it stands on end
    J('clod', None, (150, 30, -240))
    return R


LEGS = [(['FL0', 'FL1', 'FL2'], (122, 0, -172), None, (.1, .1, 1)), (['FR0', 'FR1', 'FR2'], (-122, 0, -172), None, (-.1, .1, 1)),
        (['HL0', 'HL1', 'HL2'], (128, 0, 192), None, (.1, .1, 1)), (['HR0', 'HR1', 'HR2'], (-128, 0, 192), None, (-.1, .1, 1))]
BACK = 430
