import sys
from PIL import Image, ImageDraw
d, clip, out = sys.argv[1:4]
ims = [(v, Image.open(f'{d}/{clip}-{v}.png').convert('RGB')) for v in ('front', 'front34', 'side', 'rear34', 'rear', 'sideb')]
w = max(i.width for _, i in ims); W = Image.new('RGB', (w, sum(i.height + 14 for _, i in ims)), (24, 26, 30)); y = 0
for v, i in ims:
    ImageDraw.Draw(W).text((4, y + 2), v, fill=(255, 255, 160)); W.paste(i, (0, y + 14)); y += i.height + 14
W.save(out); print(W.size)
