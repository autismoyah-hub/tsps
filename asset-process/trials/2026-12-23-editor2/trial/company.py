import sys
from osrskit import lineup as L
from osrskit.asset import Asset
for f in sys.argv[1:]:
    a=Asset(f); a.d.pop('lineup',None); a.d.pop('lineup_from',None); print('==',a.name,a.d['size']); p,b,x=L.nearest(a,1,3); print(x['size'],x['feet'])
