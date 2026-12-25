#!/bin/bash
# Makes the server's files again: bash export.sh. Needs PY (the kit's python), KIT (the kit's folder) and the game's files set up.
# Then writes fight.json (make_fight.py) and checks it. Films: bash films.sh
cd "$(dirname "$0")"; : "${PY:=python}"; : "${KIT:?set KIT to the kit folder}"; export PYTHONPATH="$KIT/kit"
osrs() { "$PY" "$KIT/kit/osrs.py" "$@" </dev/null; }
mkdir -p export
osrs export ../boss export/boss --npc 50200 --seq 50200 --model 1005000 | tail -1
osrs export ../boss/low export/boss-low --name snig-broken --npc 50201 --seq 50300 --model 1005100 | tail -1
osrs export ../boss/tending export/tending --name snig-tending --npc 50202 --seq 50380 --model 1005200 | tail -1
i=0; for e in sinker trapfall netfall; do osrs export ../$e export/$e --spot $((50200+i*20)) --seq $((50400+i*20)) --model $((1006000+i*20)) | tail -1; i=$((i+1)); done
osrs export ../lair export/lair --states --object 63400 --model 1008000 --seq 50500 | tail -2
osrs export ../weapon export/drop --item 50200 --model 1010000 | tail -1
osrs export ../pet export/pet --npc 50203 --item 50210 --seq 50600 --model 1011000 | tail -1
"$PY" make_fight.py && osrs encounter check export
