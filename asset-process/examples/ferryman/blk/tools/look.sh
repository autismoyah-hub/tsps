# look.sh NAME "clip:key clip:key": build, the stand from every side beside a peer, the head, and keys of clips, all on look/NAME.png
. ./env.sh; o build . 2>&1 | grep "low\|rror\|has no area\|3 faces"; P=""
o board . --peers ${PEER:-none} --out look/_0.png >/dev/null; P="look/_0.png"
for c in $2; do o board . --clip ${c%%:*} --key ${c##*:} --peers none --out look/_${c/:/}.png >/dev/null; P="$P look/_${c/:/}.png"; done
python - look/$1.png $P <<'P'
import sys
from PIL import Image
a=[Image.open(f) for f in sys.argv[2:]]; w=max(i.width for i in a); o=Image.new('RGB',(w,sum(i.height for i in a))); y=0
for i in a: o.paste(i,(0,y)); y+=i.height
o.save(sys.argv[1]); print(o.size)
P
rm look/_*; date
