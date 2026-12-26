"""osrskit/pull.py: one closed skin after every operation; pull_cases.py holds the cases (each operation, torn skins that must be seen, sixty bodies thrown together)."""
import contextlib, io, runpy, sys, unittest
from pathlib import Path
KIT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(KIT))


class Pull(unittest.TestCase):
    def test_the_skin_stays_closed_and_one(self):
        with contextlib.redirect_stdout(io.StringIO()): runpy.run_path(str(KIT / 'tests/pull_cases.py'))


if __name__ == '__main__': unittest.main()
