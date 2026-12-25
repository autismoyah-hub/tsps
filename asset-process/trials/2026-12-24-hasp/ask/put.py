"""a body in a place, two cameras -> ask/pic/OUT.png: python ask/put.py OUT X,Y,Z NPC|FOLDER"""
import sys; from osrskit import kinds; from pathlib import Path; from PIL import Image
o,a,n=sys.argv[1:4]; a=[int(q) for q in a.split(',')]; r=kinds.fight(a+[int(n) if n.isdigit() else str(Path(n).resolve())]); w,h=r[0].size; c=Image.new('RGB',(w,2*h+4)); c.paste(r[0],(0,0)); c.paste(r[1],(0,h+4)); Path('ask/pic').mkdir(exist_ok=True); c.save(f'ask/pic/{o}.png'); print(o)
