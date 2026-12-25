from osrskit.rig import Rig


def rig():
    R = Rig('heartwood')
    R.joint('core', None, (0, 170, 10))
    for q in (1, -1):
        R.joint(f'hip{q}', 'core', (q*60, 170, 4))
        R.joint(f'trunk{q}', f'hip{q}', (q*10, 172, 8))
        R.joint(f'top{q}', f'trunk{q}', (q*66, 360, -20))
        R.joint(f'clav{q}', f'top{q}', (q*160, 432, -30))
        R.joint(f'sho{q}', f'top{q}', (q*160, 432, -30))
        R.joint(f'fore{q}', f'sho{q}', (q*264, 340, 6))
        R.joint(f'hand{q}', f'fore{q}', (q*286, 190, -52))
        R.joint(f'thigh{q}', f'hip{q}', (q*76, 170, 4))
        R.joint(f'shin{q}', f'thigh{q}', (q*137, 98, -34))
        R.joint(f'foot{q}', f'shin{q}', (q*130, 46, 6))
        R.joint(f'root{q}', f'trunk{q}', (q*62, 190, 70))
    R.joint('heart', 'core', (0, 326, -66))
    R.joint('strand', 'core', (0, 326, -66))
    return R
