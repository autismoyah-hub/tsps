"""The skeleton of Pelagios. The legs keep the names and nearly the places of the old one; neck, head, jaw and tail are gone: the shell is head, jaw and back at once."""
from osrskit.rig import Rig
def rig():
    R = Rig('pelagios'); J = R.joint
    J('hip', None, (0,300,125)); J('chest', 'hip', (0,330,20)); J('upper', 'chest', (0,372,214))
    for q, n in ((1,'L'), (-1,'R')):
        J('stalk'+n, 'chest', (q*118,330,-120)); J('lamp'+n, 'stalk'+n, (q*127,414,-158))
        J(f'F{n}0', 'chest', (q*176,286,-70)); J(f'F{n}1', f'F{n}0', (q*248,176,-95)); J(f'F{n}2', f'F{n}1', (q*236,48,-174))
        J(f'H{n}0', 'hip', (q*112,284,136)); J(f'H{n}1', f'H{n}0', (q*183,158,92)); J(f'H{n}2', f'H{n}1', (q*178,54,160))
    return R
LEGS = [([f'F{n}{i}' for i in range(3)], (q*236,0,-190), None, 1) for q, n in ((1,'L'), (-1,'R'))] + [([f'H{n}{i}' for i in range(3)], (q*180,0,126), None, -1) for q, n in ((1,'L'), (-1,'R'))]
