import os
H, SA = (int(x) for x in os.environ.get('ROBE', '44,3').split(','))
ROBE = ladder(H, SA, (17, 24, 32, 41, 51))       # night blue
WAX = ladder(8, 2, (56, 70, 83, 95, 106))       # tallow
WICK = hsl(6, 2, 12)
FLAME = (hsl(5, 7, 60), hsl(8, 7, 78), hsl(10, 6, 104))
BRASS = ladder(7, 4, (28, 40, 54, 68))


