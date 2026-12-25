#!/bin/bash
# Everything from the sources, in order. bash make_all.sh [export]   (about three minutes)
cd "$(dirname "$0")"
[ -f env.sh ] && . ./env.sh
: "${PY:=python}" "${KIT:=$(cd ../../kit && pwd)}" "${OSRSKIT_LIMIT:=1}" "${OPENBLAS_NUM_THREADS:=1}"
export PY KIT OSRSKIT_LIMIT OPENBLAS_NUM_THREADS PYTHONPATH="$KIT" PYTHONDONTWRITEBYTECODE=1
osrs() { "$PY" "$KIT/osrs.py" "$@" </dev/null; }
quiet() { grep -vE "^FAULT|^faces by|^grafted|^rig |^ *$" || true; }
(cd boss && osrs build . | quiet; LOW=1 osrs run build.py | quiet; "$PY" -c "
import json; a=json.load(open('asset.json')); a['name']='The Old Crossing below half'; a['models']=['model_low.bin']; a['clips']={k:'../'+v for k,v in a['clips'].items()}; a.pop('build'); a.pop('lineup',None); json.dump(a,open('low/asset.json','w'))" </dev/null)
for n in rock slap shed weight; do (cd effects/$n && osrs run build.py | grep "faces$"); done
(cd lair && osrs run build.py | tail -1); (cd weapon && osrs build . | tail -1)
[ "$1" = export ] || exit 0
for d in boss boss-low nobody rock slap shed weight lair weapon; do rm -rf export/$d; done
osrs export boss export/boss --npc 50200 --model 1005000 --seq 50200 | tail -2
osrs export boss/low export/boss-low --npc 50201 --model 1005001 --seq 50200 --name crossing-low | tail -2
osrs export boss/nobody export/nobody --npc 50202 --model 1005002 --seq 50240 --name crossing-asleep | tail -2
osrs export effects/rock export/rock --model 1005010 --seq 50260 | tail -1; osrs export effects/slap export/slap --model 1005020 --seq 50270 | tail -1
osrs export effects/shed export/shed --model 1005030 --seq 50280 | tail -1; osrs export effects/weight export/weight --model 1005040 --seq 50290 | tail -1
osrs export lair export/lair --object 63400 --model 1012000 --seq 50600 --states | tail -4
osrs export weapon export/weapon --item 50200 --model 1005050 --seq 50700 | tail -2
"$PY" export/make_fight.py </dev/null; osrs encounter check export
