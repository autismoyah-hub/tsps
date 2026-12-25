#!/bin/bash
# Longbeard and his fight from the sources. bash make_all.sh [export]   (one minute). The open pen and the numbering of the fight are the four bosses'
cd "$(dirname "$0")"
[ -f ../../env.sh ] && . ../../env.sh
: "${PY:=python}" "${KIT:=$(cd ../../../kit && pwd)}" "${OSRSKIT_LIMIT:=1}" "${OPENBLAS_NUM_THREADS:=1}"
export PY KIT OSRSKIT_LIMIT OPENBLAS_NUM_THREADS PYTHONPATH="$KIT" PYTHONDONTWRITEBYTECODE=1
osrs() { "$PY" "$KIT/osrs.py" "$@" </dev/null; }
F=../../2026-12-22-four-bosses-again
osrs build . | grep -E "rror|faces$" | grep -v FAULT; "$PY" $F/pen/pen.py . mine
[ "$1" = export ] || exit 0
rm -rf export; mkdir export
osrs export . export/boss --npc 50200 --model 1005000 --seq 50200 --name longbeard | tail -1
osrs export pen export/pen --object 63400 --model 1012000 --seq 50600 | tail -1
"$PY" $F/make_fight.py . </dev/null; osrs encounter check export
