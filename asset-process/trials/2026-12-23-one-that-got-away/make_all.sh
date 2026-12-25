#!/bin/bash
# Everything from the sources, in order. bash make_all.sh [export] [names..]   : export only those folders again (all without names)
cd "$(dirname "$0")"; [ -f env.sh ] && . ./env.sh
: "${PY:=python}" "${KIT:=$PWD/U/kit}"; export PYTHONPATH="$KIT" PYTHONDONTWRITEBYTECODE=1 OSRSKIT_LIMIT=1 OPENBLAS_NUM_THREADS=1
osrs() { "$PY" "$KIT/osrs.py" "$@" </dev/null; }; quiet() { grep -E "rror|faces$|further|NOT|pieces" || true; }
if [ "$1" != export ]; then
(cd boss && $PY build.py | quiet; cd low && $PY build.py | quiet); (cd dabb && osrs build . | quiet)
for n in snap spit spit-low fall fall-low sea splash; do (cd effects/$n && $PY build.py | grep -E "rror|^[a-z0-9]+ [0-9]+ faces$" | tr '\n' ';'); done; echo; (cd lair && osrs run build.py | tail -1); exit 0; fi
shift; want() { [ -z "$ALL" ] && [[ " $LIST " != *" $1 "* ]] && return 1; [ -d "export/$1" ] && { mkdir -p old; mv "export/$1" "old/$1-$(date +%H%M%S)"; }; return 0; }; LIST="$*"; [ -z "$LIST" ] && ALL=1; mkdir -p export
want boss && osrs export boss export/boss --npc 50200 --model 1005000 --seq 50200 --name gotaway | tail -1
want boss-low && osrs export boss/low export/boss-low --npc 50201 --model 1005001 --seq 50200 --name gotaway-low | tail -1
want nobody && osrs export boss/nobody export/nobody --npc 50202 --model 1005002 --seq 50240 --name gotaway-asleep | tail -1
want dabb && osrs export dabb export/dabb --npc 50203 --model 1005003 --seq 50220 --name dabb | tail -1
m=1005010; q=50260; for n in snap spit spit-low fall fall-low sea splash; do want $n && osrs export effects/$n export/$n --model $m --seq $q | tail -1; m=$((m+10)); q=$((q+10)); done
want lair && osrs export lair export/lair --object 63400 --model 1012000 --seq 50600 --states | tail -3
[ -d drop ] && want drop && osrs export drop export/drop --item 50200 --model 1005090 --seq 50700 | tail -1; [ -d pet ] && want pet && osrs export pet export/pet --npc 50210 --item 50210 --model 1005100 --seq 50720 | tail -1
"$PY" export_src/make_fight.py; osrs encounter check export
