#!/bin/bash
# Everything from the sources, in order. bash make_all.sh [export]   (about three minutes)
cd "$(dirname "$0")"
[ -f ../env.sh ] && . ../env.sh
: "${PY:=python}" "${KIT:=$(cd ../../kit && pwd)}" "${OSRSKIT_LIMIT:=1}" "${OPENBLAS_NUM_THREADS:=1}"
export PY KIT OSRSKIT_LIMIT OPENBLAS_NUM_THREADS PYTHONPATH="$KIT" PYTHONDONTWRITEBYTECODE=1
osrs() { "$PY" "$KIT/osrs.py" "$@" </dev/null; }
quiet() { grep -E "rror|faces$|further|NOT|pieces" || true; }
(cd boss && osrs build . | quiet; LOW=1 osrs run build.py | quiet)
for n in clod butt lie bristle rush shear; do (cd effects/$n && osrs run build.py | grep -E "rror|[a-z0-9]+ [0-9]+ faces$" | tr '\n' ';'); done; echo
(cd lair && osrs run build.py | tail -1)
[ -d drop ] && (cd drop && osrs build . | tail -1); [ -d pet ] && (cd pet && osrs build . | tail -1)
[ "$1" = export ] || exit 0
for d in boss boss-low nobody clod butt lie bristle rush shear lair drop pet; do rm -rf export/$d; done
osrs export boss export/boss --npc 50200 --model 1005000 --seq 50200 --name unshorn | tail -1
osrs export boss/low export/boss-low --npc 50201 --model 1005001 --seq 50200 --name unshorn-low | tail -1
osrs export boss/nobody export/nobody --npc 50202 --model 1005002 --seq 50240 --name unshorn-asleep | tail -1
m=1005010; q=50260; for n in clod butt lie bristle rush shear; do osrs export effects/$n export/$n --model $m --seq $q | tail -1; m=$((m+10)); q=$((q+10)); done
osrs export lair export/lair --object 63400 --model 1012000 --seq 50600 --states | tail -3
[ -d drop ] && osrs export drop export/drop --item 50200 --model 1005090 --seq 50700 | tail -1; [ -d pet ] && osrs export pet export/pet --npc 50210 --item 50210 --model 1005100 --seq 50720 | tail -1
"$PY" export/make_fight.py </dev/null; osrs encounter check export
