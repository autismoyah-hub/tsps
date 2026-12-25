import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'common'))
import quoit
here = Path(__file__).resolve().parent
quoit.save('young', here)
