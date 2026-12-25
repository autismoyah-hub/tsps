from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
BARK, BARK2, BARK3 = h(5,2,32), h(5,2,23), h(6,1,42)
RUST, OCH, CREAM, PLUM = h(3,5,36), h(6,5,50), h(7,2,72), h(58,2,28)
AMB, AMB2, DARK = h(6,7,62), h(8,7,80), h(3,3,10)

def loopstrip(s, A, B, col):
    n = len(A)
    for k in range(n):
        j = (k + 1) % n
        s.quad(A[k], A[j], B[j], B[k], col(k) if callable(col) else col)
