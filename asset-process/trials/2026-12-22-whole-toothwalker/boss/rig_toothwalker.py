"""Joints of the Toothwalker: two hind legs of three joints, two great teeth on the head, the jaw, the throat."""
from osrskit.rig import Rig


def rig():
    R = Rig('toothwalker')
    J = R.joint
    J('pelvis', None, (0, 265, 140)); J('loin', 'pelvis', (0, 290, 85)); J('chest', 'loin', (0, 320, 25)); J('mid', 'loin', (0, 320, 25)); J('wither', 'chest', (0, 365, -90))
    J('neck', 'chest', (0, 365, -90)); J('head', 'neck', (0, 362, -130)); J('nape', 'neck', (0, 362, -130))
    J('jaw', 'head', (0, 284, -132)); J('sac', 'head', (0, 262, -112)); J('tail', 'pelvis', (0, 232, 232))
    J('tuskL', 'head', (52, 296, -228)); J('tuskR', 'head', (-52, 296, -228))
    for q, n in ((1, 'L'), (-1, 'R')):
        J(f'H{n}x', 'pelvis', (q * 122, 246, 122))
        J(f'H{n}0', 'pelvis', (q * 122, 246, 122)); J(f'H{n}1', f'H{n}0', (q * 164, 134, 80)); J(f'H{n}2', f'H{n}1', (q * 157, 48, 142))
    pivots = {}
    for k in ('jaw',): pivots[k] = (0, 284, -132)
    R.pivot_of = lambda k: pivots[k]
    return R
