#!/bin/bash
# Everything from the sources, in order. bash make_all.sh [export]   (about three minutes)
cd "$(dirname "$0")"
[ -f ../env.sh ] && . ../env.sh
: "${PY:=python}" "${KIT:=$(cd ../../kit && pwd)}" "${OSRSKIT_LIMIT:=1}" "${OPENBLAS_NUM_THREADS:=1}"
export PY KIT OSRSKIT_LIMIT OPENBLAS_NUM_THREADS PYTHONPATH="$KIT" PYTHONDONTWRITEBYTECODE=1
osrs() { "$PY" "$KIT/osrs.py" "$@" </dev/null; }
quiet() { grep -E "rror|faces$|NOT" | grep -v FAULT || true; }
(cd boss && osrs run build.py | quiet)
for e in bottle melt blown breath; do (cd effects/$e && osrs run build.py | quiet); done          # gather and slam are the old glass and the old square: no fight plays them now
(cd lair && osrs run build.py | tail -1)
[ "$1" = export ] || exit 0
for d in boss boss-low bottle melt blown breath gather slam lair; do rm -rf export/$d; done
osrs export boss export/boss --npc 50200 --model 1005000 --seq 50200 --name the-gaffer | tail -1
osrs export boss/low export/boss-low --npc 50201 --model 1005001 --seq 50200 --name the-gaffer-worn | tail -1
osrs export effects/bottle export/bottle --model 1009000 --seq 50500 --spot 50250 | tail -1; osrs export effects/melt export/melt --model 1009020 --seq 50520 --spot 50240 | tail -1
osrs export effects/blown export/blown --model 1009040 --seq 50540 --spot 50230 | tail -1; osrs export effects/breath export/breath --model 1006200 --seq 50340 --spot 50220 | tail -1
osrs export lair export/lair --object 63400 --model 1010000 --seq 50400 --states | tail -1
"$PY" export/make_fight.py </dev/null; osrs encounter check export
