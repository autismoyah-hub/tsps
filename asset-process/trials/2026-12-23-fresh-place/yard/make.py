"""The founder's yard: a fenced yard with a stone corner for the furnace, the mould in the middle of it."""
import json
P = []
def put(use, x, y, rot=0, shape=None, **k):
    d = {"use": use, "at": [x, y], "rot": rot}
    if shape is not None: d["shape"] = shape
    d.update(k); P.append(d)
W, D = 9, 8
WALL, FENCE = 1902, 980
# a stone wall on the two far sides (north and west), a yard fence on the two near ones with the way in on the south
put(WALL, 0, D - 1, 0, 2)
for x in range(1, W - 1): put(WALL, x, D - 1, 1, 0)
put(WALL, W - 1, D - 1, 1, 2)
for y in range(0, D - 1): put(WALL, 0, y, 0, 0)
for y in range(1, D - 1): put(FENCE, W - 1, y, 2, 0)
for x in range(1, W - 1):
    if x not in (4, 5): put(FENCE, x, 0, 3, 0)
put(FENCE, W - 1, 0, 2, 2)
# ours: the mould in the middle, the bells against the back wall, the loam against the fence
put("../mould", 4, 3)
put("../beam", 4, 7)
put("../trough", 8, 2, 1)
# the game's own, all of it against a wall or the fence
put(24009, 0, 5)                       # furnace in the north-west corner
put(2097, 2, 6)                        # anvil by it
put(17322, 3, 7)                       # logs for the furnace
put(610, 6, 7)                         # his bench
put(362, 8, 7); put(362, 8, 6); put(7512, 8, 5)
put(354, 0, 0); put(355, 0, 1); put(362, 1, 0)
put(7512, 0, 3); put(354, 0, 4); put(1102, 1, 4)
put(2098, 5, 7, 1, 4); put(2098, 0, 2, 0, 4)          # tools hung on the walls
# outside: the wood he burns came from here
for x, y, i in ((-3, 8, 1276), (12, 9, 1276), (3, 11, 1276), (-5, 2, 1295), (13, 2, 1276), (-2, -3, 1124), (10, -2, 1124), (8, 11, 1124), (13, 11, 1276), (-6, 11, 1276),
                (15, -3, 1276), (-4, 6, 1342), (-3, 3, 1342), (11, 5, 1342), (0, -4, 1124), (12, -5, 1276), (-7, -5, 1276), (6, 10, 1276)):
    put(i, x, y)
for x, y, i in ((-1, 1, 1187), (10, 1, 1187), (10, 3, 1187), (2, -1, 1187), (7, -2, 1187), (-1, 9, 1168), (11, 8, 1187)):
    put(i, x, y)
json.dump({"name": "The bellfounder's yard", "kind": "workshop", "room": [W, D],
           "land": "land.py",
           "pieces": P,
           "actors": [{"use": "../founder", "at": [3, 3], "angle": 1536}],
           "players": [],
           "look_at": [4.5, 3.5],
           "when": {"strike": [[20, "../mould", "crown"], [110, "../mould", "waist"], [200, "../mould", "bare"]]}}, open("ensemble.json", "w"), indent=1)
