#!/bin/bash
# The four with their fights, from the sources. bash make_all.sh [export]   (about four minutes)
cd "$(dirname "$0")"
[ -f ../env.sh ] && . ../env.sh
: "${PY:=python}" "${KIT:=$(cd ../../kit && pwd)}" "${OSRSKIT_LIMIT:=1}" "${OPENBLAS_NUM_THREADS:=1}"
export PY KIT OSRSKIT_LIMIT OPENBLAS_NUM_THREADS PYTHONPATH="$KIT" PYTHONDONTWRITEBYTECODE=1
osrs() { "$PY" "$KIT/osrs.py" "$@" </dev/null; }
quiet() { grep -E "rror|faces$" | grep -v FAULT || true; }
for b in canary:mine downcast:mine warden:sand pelagios:shore; do g=${b#*:}; b=${b%:*}
  (cd $b && osrs build . | quiet); [ -d $b/effects ] && (cd $b/effects && osrs run build.py | quiet); "$PY" pen/pen.py $b $g
  [ "$1" = export ] || continue
  rm -rf $b/export; mkdir $b/export
  osrs export $b $b/export/boss --npc 50200 --model 1005000 --seq 50200 --name $b | tail -1
  turn=; [ $b = warden ] && turn="--turned mark,cell"
  [ -d $b/effects ] && osrs export $b/effects $b/export/effects --model 1005010 --seq 50260 --spot 50260 --name $b-effects $turn | tail -1
  osrs export $b/pen $b/export/pen --object 63400 --model 1012000 --seq 50600 | tail -1
  "$PY" make_fight.py $b </dev/null; osrs encounter check $b/export
done
