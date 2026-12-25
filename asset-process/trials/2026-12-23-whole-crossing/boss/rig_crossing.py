"""Joints of the Old Crossing: a long flat trunk of four pieces, two arms he stands on like piers, two bent legs, a head carried low, a jaw, two ears. +x is called L."""
from osrskit.rig import Rig


def rig():
    R = Rig('crossing'); J = R.joint
    J('pelvis', None, (0, 300, 205)); J('loin', 'pelvis', (0, 325, 110)); J('mid', 'loin', (0, 325, 5)); J('chest', 'mid', (0, 320, -105))
    J('neck', 'chest', (0, 300, -285)); J('head', 'neck', (0, 306, -335)); J('jaw', 'head', (0, 252, -356))
    for q, n in ((1, 'L'), (-1, 'R')):
        J(f'ear{n}', 'head', (q * 92, 340, -356))
        J(f'F{n}x', 'chest', (q * 150, 305, -205)); J(f'F{n}0', 'chest', (q * 150, 305, -205)); J(f'F{n}1', f'F{n}0', (q * 230, 180, -150)); J(f'F{n}2', f'F{n}1', (q * 206, 44, -236))
        J(f'H{n}x', 'pelvis', (q * 126, 290, 205)); J(f'H{n}0', 'pelvis', (q * 126, 290, 205)); J(f'H{n}1', f'H{n}0', (q * 192, 166, 106)); J(f'H{n}2', f'H{n}1', (q * 173, 46, 220))
    for n, par, z in (('A', 'chest', -190), ('B', 'mid', -20), ('C', 'loin', 85), ('D', 'pelvis', 215)): J(f'r{n}', par, (0, 358, z))          # loose slabs of the road
    J('rock', None, (-208, 40, -262))
    return R


LEGS = [(['FL0', 'FL1', 'FL2'], (206, 0, -256), None, (.55, .25, .8)), (['FR0', 'FR1', 'FR2'], (-206, 0, -256), None, (-.55, .25, .8)),
        (['HL0', 'HL1', 'HL2'], (174, 0, 190), None, (.45, .2, -.9)), (['HR0', 'HR1', 'HR2'], (-174, 0, 190), None, (-.45, .2, -.9))]
BACK = 372
