"""The ground: ground.yard's stone and grass."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from osrskit import ground
from yard import paved
tile, _ = ground.yard(paved, 'grey', 'dark')
