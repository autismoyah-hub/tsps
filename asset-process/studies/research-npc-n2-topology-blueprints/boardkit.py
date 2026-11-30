"""boardkit.py: board helpers for N2 (re-exports research-w3a-npc-anatomy-sculpt/boardlib, read only) + extras.
Tiles are native renders cropped or DOWNSCALED only; nothing is ever upscaled (no pixel doubling)."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'research-w3a-npc-anatomy-sculpt'))
from boardlib import *   # noqa: F401,F403
from boardlib import font, fit, text_block, BG, PANEL, INK, INK2, DIM, GOOD, WARN, BAD, REAL, OURS, VCOL  # noqa: F401
