"""him as he stands in the lair -> ask/pic/NAME.png"""
import sys,json; from pathlib import Path; from PIL import Image; from osrskit import kinds, believed
f=believed.scene('lair@wake'); a=kinds.fight(f); w,h=a[0].size; c=Image.new('RGB',(w,2*h+4)); c.paste(a[0],(0,0)); c.paste(a[1],(0,h+4)); c.save(f'ask/pic/{sys.argv[1]}.png')
