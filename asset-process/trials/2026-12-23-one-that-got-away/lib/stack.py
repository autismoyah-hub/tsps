import sys
from PIL import Image
out,*F=sys.argv[1:]; I=[Image.open(f).convert('RGB') for f in F]; w=max(i.width for i in I); o=Image.new('RGB',(w,sum(i.height+4 for i in I)),(24,25,29)); y=0
for i in I: o.paste(i,(0,y)); y+=i.height+4
if o.width>1900: o=o.resize((1900,round(o.height*1900/o.width)),Image.LANCZOS)
o.save(out); print(o.size)
