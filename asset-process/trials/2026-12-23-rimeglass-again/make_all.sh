#!/bin/bash
# Everything from the sources, in order. bash make_all.sh [export]   (about three minutes)
cd "$(dirname "$0")"
[ -f ../env.sh ] && . ../env.sh
: "${PY:=python}" "${KIT:=$(cd ../../kit && pwd)}" "${OSRSKIT_LIMIT:=1}" "${OPENBLAS_NUM_THREADS:=1}"
export PY KIT OSRSKIT_LIMIT OPENBLAS_NUM_THREADS PYTHONPATH="$KIT" PYTHONDONTWRITEBYTECODE=1
osrs() { "$PY" "$KIT/osrs.py" "$@" </dev/null; }
quiet() { grep -E "rror|faces$|NOT" || true; }
for b in rt rl; do (cd $b && osrs build . | quiet); for e in ice light; do (cd $b/effects/$e && osrs run build.py | quiet); done; done
[ "$1" = export ] || exit 0
for d in boss boss-low ice ice-low light light-low lair pet drop; do rm -rf export/$d; done
osrs export rt export/boss --npc 50200 --model 1005000 --seq 50200 --name rimeglass | tail -1
osrs export rl export/boss-low --npc 50201 --model 1005100 --seq 50220 --name rimeglass-low | tail -1
osrs export rt/effects/ice export/ice --model 1005200 --seq 50240 --spot 50240 | tail -1; osrs export rt/effects/light export/light --model 1005300 --seq 50250 --spot 50250 | tail -1
osrs export rl/effects/ice export/ice-low --model 1005400 --seq 50260 --spot 50260 --name rimeglass-ice-low | tail -1; osrs export rl/effects/light export/light-low --model 1005500 --seq 50270 --spot 50270 --name rimeglass-light-low | tail -1
osrs export lair export/lair --states | tail -1
osrs export pet export/pet --npc 50205 --item 50300 --model 1005600 --seq 50280 | tail -1; osrs export drop export/drop --item 50301 --model 1005700 | tail -1
"$PY" export/make_fight.py </dev/null; osrs encounter check export
