"""Where the bakehouse yard is stone: a court with a crooked edge, an apron to the oven, a road out by the south gate and one to the east; grass comes in between them, inside the wall."""
import math
MID = 13
KEEP = {(x, y) for x in range(9, 18) for y in range(19, 27)}          # no worn earth, no tufts under the oven


def paved(x, y):
    a, b = x - MID, y - 11
    court = max(abs(a), abs(b), .71 * (abs(a) + abs(b))) <= 7          # eight even sides: a sharp notch in the grass reads as torn paper
    return court or abs(a) <= 1 and y < 11 or 6 <= y <= 8 and x > 13 or -6 <= a <= 6 and 11 < y < 23 or 4 <= x <= 9 and 12 <= y <= 17
