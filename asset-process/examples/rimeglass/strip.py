import sys
from PIL import Image
a=Image.open('reel.png'); n=int(sys.argv[2]) if len(sys.argv)>2 else 6; c=int(sys.argv[1]); h=a.height/n
b=a.crop((60,int(h*c),a.width,int(h*(c+1)))); f=b.crop((0,0,b.width,b.height//2)); g=b.crop((0,b.height//2,b.width,b.height)); o=Image.new('RGB',(b.width*2,b.height//2)); o.paste(f,(0,0)); o.paste(g,(b.width,0)); o.resize((2000,int(o.height*2000/o.width))).save(f'scratch/s{c}.png')
