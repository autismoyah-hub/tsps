"""The lair for a server WITH the forms the fight swaps in (the CLI's `export` calls mapout.main without states).  python osrs.py run export_states.py DEST"""
import sys
from pathlib import Path
from osrskit import mapout
mapout.main(str(Path(__file__).resolve().parent), sys.argv[1], dict(object=63400, model=1010000, seq=50400), states=True)
