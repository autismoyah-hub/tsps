"""The bellfounder's window: the mould as you stand before it. One band of the clay has cracked; strike that one. Strike sound clay and the bell takes it."""
import art
from osrskit.ui import *
art.make()
ORDER = ('crown', 'waist', 'lip')
ZONES = {'crown': (0, 0, 170, 70), 'waist': (0, 70, 170, 54), 'lip': (0, 124, 170, 46)}


def screen(off=0, soundness=3, say='Strike where the clay has cracked.', bells=17, cracked=False, loose=None):
    """off: how many bands are struck away (0..3); loose: the band that shows its crack."""
    W, H = art.W, art.H
    d = lambda f, name, hidden=False: (0, 0, Drawing(f, W, H, name=name, hidden=hidden))
    loose = loose if loose is not None else (ORDER[off] if off < 3 else None)
    parts = [d('brick.bin', 'brick'), d('bell.bin', 'bell')]
    for i, b in enumerate(ORDER):
        parts += [d(f'coat_{b}.bin', f'coat_{b}', i < off), d(f'crack_{b}.bin', f'crack_{b}', b not in (loose or ()) or i < off)]
    parts += [d(f'shards{k}.bin', f'shards{k}', off != k) for k in (1, 2, 3)]
    parts += [d('flaw.bin', 'flaw', not cracked)]
    for i, b in enumerate(ORDER):
        x, y, w, hh = ZONES[b]
        parts += [(x, y + 8, Zone(w, hh, None, ['Strike', 'Listen to'], name=f'strike_{b}', hidden=i < off))]
    pic = Place(W, H, parts, 'mould')
    side = Col([
        Label('Soundness', 'p12', 'orange'), Meter(soundness, 3, name='sound'),
        Spacer(1, 6),
        Label('True bells', 'p12', 'orange'), Label(f'{bells} / 20', 'b12', 'white', room='20 / 20', name='bells'),
        Spacer(1, 6),
        Label('Reward', 'p12', 'orange'), Slot(ITEM, 1, name='reward'),
        Spacer(1, 8),
        Button('Listen', name='listen'),
    ], 4)
    foot = Label(say, 'p12', 'white', room='The bell rings flat. It goes back in the pot.', name='say')
    return Window('The Bell Mould', 270, 272, Col([Row([pic, side], 14), foot], 4))


from pathlib import Path
ITEM = str(Path(__file__).resolve().parent.parent / 'handbell')
W_ = 'Listen, and wait for the clay to crack.'
# in the order a game goes through them: the export lists the calls from each to the next
save(30980, waiting=screen(loose='', say=W_), whole=screen(), crown_waiting=screen(1, loose='', say=W_), crown=screen(1, say='The crown is free. Now the waist.'),
     waist_waiting=screen(2, loose='', say=W_), waist=screen(2, say='Only the lip is left in the clay.'), true=screen(3, say='A clear note! That is a true bell.', bells=18),
     # the crack does not stop at one band: it runs down, and into the bell (run_FROM_TO: bands off, bands it has reached)
     **{f'run_{k}_{r}': screen(k, loose=ORDER[k:r], say='It is running into the bell. Strike!' if r == 3 else 'Strike as low as it has run, or let it run.') for k in range(3) for r in range(k + 1, 4)},
     struck=screen(0, 2, 'You strike sound clay. The bell feels it.'), cracked=screen(3, 0, 'The bell rings flat. It goes back in the pot.', cracked=True))
