# strip.sh "clips" n [views]: strips of several clips on one sheet, look/k.png
. ./env.sh; o reel . $1 --views ${3:-side,front34} --n $2 | tail -1 | cut -c1-60
python - $1 <<'P'
import sys
from PIL import Image
P='E:/unified-scratch/night/boss-aa/'
a=[Image.open(P+f'reel-{i}.png') for i in sys.argv[1].split(',')]
w=max(i.width for i in a); o=Image.new('RGB',(w,sum(i.height for i in a))); y=0
for i in a: o.paste(i,(0,y)); y+=i.height
o.save(P+'look/k.png'); print(o.size)
P
