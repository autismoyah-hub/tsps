#!/bin/bash
# The fight as two films: done right, and done wrong. After export.sh.
cd "$(dirname "$0")"; : "${PY:=python}"; : "${KIT:?set KIT to the kit folder}"; export PYTHONPATH="$KIT/kit"
"$PY" "$KIT/kit/osrs.py" encounter film export right --out right.mp4 </dev/null
"$PY" "$KIT/kit/osrs.py" encounter film export wrong --out wrong.mp4 </dev/null
