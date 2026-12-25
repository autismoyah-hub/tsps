"""The kit. Importing it from a script of yours works too; it never leaves bytecode behind, so that a frozen copy stays as it was."""
import sys
sys.dont_write_bytecode = True


def _clean():
    """Python has already written THIS file's bytecode when it reaches the line above: take that one away again (and the folder, if it is empty now)."""
    from pathlib import Path
    d = Path(__file__).resolve().parent / '__pycache__'
    try: [f.unlink() for f in d.glob('__init__.*.pyc')]; d.rmdir()
    except OSError: pass


_clean()
