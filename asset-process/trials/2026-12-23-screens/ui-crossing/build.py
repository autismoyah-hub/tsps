"""The Old Crossing's reward: the arch he was. Seven stones, loot behind six; the seventh is the keystone, and it does not move, except the one time.

Pull a stone (or all): it is gone and what lay behind it can be taken. The keystone can be tried only when the others are out, since they hang on it. When it comes, the Keystone is yours, and the arch comes down."""
import arch
from osrskit.ui import *
arch.make()
LOOT = [(1004, 184200), (440, 210), (1777, 160), (None, 1), (2360, 96), (560, 340), (1514, 120)]          # coins, iron ore, bow string, (keystone), mithril bar.., death runes, magic logs: common things of a road and a river


def screen(out=(), took=(), key='stays', say='', value='', down=False):
    """out: stones that are pulled; took: places that are empty; key: stays | tried | out."""
    over = []; X0, Y0 = arch.W // 2, arch.H // 2
    for i in range(7):
        x, y = arch.middle(i); x, y = round(X0 + x), round(Y0 + y); gone = i in out or i == 3 and key == 'out'
        over += [(0, 0, Drawing(f'stone{i}.bin', arch.W, arch.H, name=f'stone{i}', hidden=gone or down)), (x - 18, y - 16, Slot(*(LOOT[i] if i != 3 else (ITEM, 1)) if gone and i not in took and not down else (None,), name=f'loot{i}')),
                 (x - 24, y - 24, Zone(48, 48, None, ['Pull', 'Look at'], name=f'pull{i}', hidden=gone or down))]
    pic = Place(arch.W, arch.H, [(0, 0, Drawing('wall.bin', arch.W, arch.H, name='wall', hidden=down)), (0, 0, Drawing('fallen.bin', arch.W, arch.H, name='fallen', hidden=not down))] + over, 'arch')
    foot = Row([IconButton('bin', 'Leave the rest', 'bin'), Col([Label(say, 'p12', 'orange', room='The keystone does not budge.', name='say'), Label(value, 'p12', 'white', room='Worth: 88,888,888 coins', name='worth')], 2, grow=1), IconButton('coins', 'Bank all', 'bank'), IconButton('sack', 'Take all', 'take')], 6)
    return Window('The Old Crossing', 368, 292, Col([Box('two-tone', pic, (2, 2, 2, 2), well=False), foot], 6))


ITEM = 'D:/work/asset-unified/projects/osrs-assets/unified/trials/2026-12-23-whole-crossing/weapon'
SIX = (0, 1, 2, 4, 5, 6)
save(30970, shut=screen(say='Six stones are loose.'), two=screen((0, 5), say='Four stones are loose.', value='Worth: 245,400 coins'), six=screen(SIX, say='Only the keystone holds.', value='Worth: 418,900 coins'),
     stays=screen(SIX, say='The keystone does not budge.', value='Worth: 418,900 coins'), empty=screen(SIX, SIX, say='The keystone does not budge.', value='You have it all.'), out=screen(SIX, SIX, 'out', 'The keystone comes out!', 'The Keystone is yours.'), down=screen(SIX, SIX, 'out', 'Nothing holds it now.', '', True))
