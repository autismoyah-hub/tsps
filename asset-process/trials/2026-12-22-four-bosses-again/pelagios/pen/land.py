"""The pen's ground: pen.py wrote it."""
A, B = '7c8450', '8f8860'
floor = lambda x, y: 2 <= x < 20 and 2 <= y < 14 and min(x - 2, 19 - x) + min(y - 2, 13 - y) >= 3
walk = lambda x, y: floor(x, y) or 9 <= x <= 12 and -4 <= y < 3
tile = lambda x, y: dict(rgb=B if (x * 7 + y * 3) % 5 == 0 else A) if -8 <= x < 30 and -8 <= y < 24 else None
