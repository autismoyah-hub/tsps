"""One set of paints for the whole chandlery: smoked oak in five steps, tallow in three, iron, copper, brick."""
from osrskit.colour import hsl as h
OAK, OAK2, OAKL, OAKD, END = h(6,3,33), h(6,3,28), h(6,3,41), h(6,4,20), h(6,2,47)      # posts, rails, worn upper faces, underframe, sawn ends
TALLOW, TALLOW2, MELT = h(7,2,86), h(7,2,72), h(8,3,66)                                    # finished candle, its wick end, the liquid
IRON, WICK, COPPER, COPPERD = h(0,0,20), h(8,1,55), h(4,5,34), h(4,5,22)
BRICK, BRICK2, MORTAR, EMBER = h(3,3,32), h(3,3,26), h(7,1,42), h(4,7,58)
