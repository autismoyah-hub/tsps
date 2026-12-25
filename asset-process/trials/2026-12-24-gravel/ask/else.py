"""Gravel in other real places; other bodies of ours in his -> ask/pic/ge-*.png, gh-*.png"""
import sys; sys.path.insert(0,'ask'); from reals import R; from osrskit import kinds; from pathlib import Path; from PIL import Image
n=sys.argv[1]; a=kinds.fight(list(R[n][:3])+[str(Path('boss').resolve())]); w,h=a[0].size; c=Image.new('RGB',(w,2*h+4)); c.paste(a[0],(0,0)); c.paste(a[1],(0,h+4)); c.save(f'ask/pic/ge-{n}.png'); print(n)
