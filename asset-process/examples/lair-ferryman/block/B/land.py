import math
MID=13.5
def ground(a,b): return 128 if abs(a)<9.6 and abs(b)<9.6 or abs(a)<1.7 and -24<b<0 else 0 if max(abs(a),abs(b))<17.5 else 704
def tile(x,y): a,b=x-MID,y-MID; return dict(high=ground(a,b), rgb='0b0c10' if max(abs(a),abs(b))>16 else '14171a')
