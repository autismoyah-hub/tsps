"""pack.py: pack the Q1 calibration cache (q1lib.pack). UNTESTED."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import q1lib as Q
print(Q.pack())
