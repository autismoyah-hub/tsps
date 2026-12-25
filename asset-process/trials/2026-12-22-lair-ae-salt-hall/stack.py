import sys
from PIL import Image, ImageDraw
out, files = sys.argv[1], sys.argv[2:]
I = [Image.open(f).convert('RGB') for f in files]
W = Image.new('RGB', (max(i.width for i in I), sum(i.height + 8 for i in I)), (255, 0, 255)); y = 0
for f, i in zip(files, I): W.paste(i, (0, y)); ImageDraw.Draw(W).text((6, y + 4), f.split('/')[-1], fill=(255, 255, 0)); y += i.height + 8
W.save(out); print(out)
