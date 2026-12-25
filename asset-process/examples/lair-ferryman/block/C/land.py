import math
MID=13.5
def hull(y): return 7.6*max(0,1-abs((y+1)/13.5)**2.6)
def ground(a,b): return 128 if abs(a)<hull(b)-.3 and -12<b<11 or abs(a)<1.7 and -24<b<-9 else 0 if math.hypot(a,b)<18.5 else 704
def tile(x,y): a,b=x-MID,y-MID; return dict(high=ground(a,b), rgb='0a0c0c' if math.hypot(a,b)>17 else '101616')
