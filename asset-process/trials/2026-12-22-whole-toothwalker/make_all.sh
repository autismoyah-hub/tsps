#!/bin/bash
# Everything from the sources, in order. bash make_all.sh   (about eight minutes of pictures and exports)
cd "$(dirname "$0")"
[ -f env.sh ] && . ./env.sh
: "${PY:=python}" "${KIT:=$(cd ../../kit && pwd)}" "${OSRSKIT_LIMIT:=1}" "${OPENBLAS_NUM_THREADS:=1}"
export PY KIT OSRSKIT_LIMIT OPENBLAS_NUM_THREADS PYTHONPATH="$KIT" PYTHONDONTWRITEBYTECODE=1
osrs() { "$PY" "$KIT/osrs.py" "$@"; }
set -ex
(cd boss && osrs build . && LOW=1 osrs run build.py && cp model_low.bin low/)
# the second form plays the same clips: its row is written from the first one's, or two clips take one number
"$PY" -c "import json; a=json.load(open('boss/asset.json')); a['name']='Toothwalker below half'; a['models']=['model_low.bin']; a['clips']={k:'../'+v for k,v in a['clips'].items()}; a.pop('build',None); json.dump(a,open('boss/low/asset.json','w'))" </dev/null
for n in spit stake gore vault; do (cd effects/$n && osrs run build.py); done
(cd lair && osrs run build.py)
(cd weapon && osrs build .)
rm -rf export/boss export/boss-low export/spit export/stake export/gore export/vault export/lair export/weapon export/server
osrs export boss export/boss --npc 50200 --model 1005000 --seq 50200
osrs export boss/low export/boss-low --npc 50201 --model 1005001 --seq 50200 --name toothwalker-low
osrs export effects/spit export/spit --model 1005010 --seq 50260
osrs export effects/stake export/stake --model 1005020 --seq 50270
osrs export effects/gore export/gore --model 1005030 --seq 50280
osrs export effects/vault export/vault --model 1005040 --seq 50290
osrs export lair export/lair --object 63400 --model 1012000 --seq 50600 --states
osrs export weapon export/weapon --item 50200 --model 1005050 --seq 50700
"$PY" export/make_fight.py </dev/null
osrs encounter check export </dev/null
node $KIT/tests/fight.cjs export/fight.json </dev/null
(cd export && "$PY" standin.py </dev/null && node fight_walks.cjs fight.json </dev/null > fight_walks.txt)
osrs encounter adopt export scratch/adopted
