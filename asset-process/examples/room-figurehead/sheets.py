"""Each piece beside its real peers, four sheets, from the look-play.png of every piece. run: python sheets.py"""
from PIL import Image, ImageDraw

GROUPS = [['cradle', 'trestle', 'paints', 'carvebench'], ['wall', 'bollard'],
          ['wallbeasts/dragon', 'wallbeasts/ram', 'wallbeasts/seahorse', 'wallbeasts/swan'], ['shavings', 'chalk']]
W = 1800
for k, names in enumerate(GROUPS, 1):
    ims = [Image.open(f'{n}/look-play.png').convert('RGB') for n in names]
    ims = [i.resize((W, round(i.height * W / i.width))) if i.width > W else i for i in ims]
    c = Image.new('RGB', (W, sum(i.height + 26 for i in ims)), (24, 25, 29)); d = ImageDraw.Draw(c); y = 0
    for n, i in zip(names, ims):
        d.text((8, y + 6), n + ': ours over the real peers, play size, light floor and dark', fill=(255, 220, 120))
        c.paste(i, (0, y + 22)); y += i.height + 26
    c.save(f'pieces-beside-peers-{k}.png'); print(k, c.size)
