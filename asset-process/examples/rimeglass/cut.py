"""python cut.py reel.png row0 row1 out: a slice of a tall picture"""
import sys
from PIL import Image
a=Image.open(sys.argv[1]); print(a.size); y0,y1=float(sys.argv[2]),float(sys.argv[3]); b=a.crop((0,int(a.height*y0),a.width,int(a.height*y1))); k=min(1,2000/b.width); b.resize((int(b.width*k),int(b.height*k))).save(sys.argv[4])
