"""One set of paints for the hole in the sea: wet umber sand, sea in five steps, foam, and what drowned in it."""
from osrskit.colour import hsl as h
BED = '6a5d52'                                                                      # the ground itself (underlay)
SAND, SANDL, SANDD, SANDDD = h(4,1,43), h(5,1,49), h(3,1,33), h(3,1,30)              # ridges: crest, lit side, shaded side
SEA = [h(35,4,16), h(35,4,23), h(34,4,31), h(33,4,40), h(32,4,50)]                   # foot of the wall to under the crest
FOAM, FOAM2, FOAM3 = h(32,1,94), h(32,2,76), h(33,2,60)
STONE, STONEL, STONED, STONEDD = h(7,1,40), h(7,1,48), h(8,1,31), h(9,1,22)        # causeway, plinth, rocks
LIME, LIMEL, LIMED, OXIDE, OXIDED = h(8,2,68), h(8,2,78), h(8,2,54), h(1,4,33), h(1,4,25)      # lighthouse: old whitewash, rust red
WEED, WEEDL, WEEDD = h(14,3,24), h(13,3,33), h(16,3,16)
IRON, IRONL, IROND = h(4,2,22), h(4,3,30), h(5,1,14)
LAMP, LAMPL, LAMPD = h(8,6,82), h(9,5,104), h(6,6,58)
OAK, OAKL, OAKD, OAKDD = h(5,3,26), h(6,3,36), h(5,3,18), h(5,2,12)
FLAT, WET, POOL, POOLL = h(4,1,39), h(3,1,35), h(34,2,20), h(34,2,27)
RIP = (h(3,1,35), h(4,1,41))
RUST, RUSTL, RUSTD = h(3,3,25), h(4,3,33), h(3,3,17)
CORAL, CORALL, SHELL, SHELLD = h(0,5,27), h(1,5,35), h(7,3,70), h(7,3,54)
