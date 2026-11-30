"""probe.py: load every subject, print sizes (sanity)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import sys, r4lib as R
for k in sys.argv[1:]:
    m = R.M.load(k); print(k, m['name'], len(m['V']), len(m['F']), m['scale'], 'weighted' if m['weighted'] else 'classic', R.rest_half(k), flush=True)
