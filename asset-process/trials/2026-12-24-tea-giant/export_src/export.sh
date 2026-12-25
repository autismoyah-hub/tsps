#!/bin/bash
# everything into export/ again: bash export_src/export.sh [names..]; then fight.json and its check
cd "$(dirname "$0")/.."; [ -f env.sh ] && . ./env.sh; W="$PWD"; W="$(cygpath -m "$W" 2>/dev/null || echo "$W")"; LIST="$*"
want() { [ -n "$LIST" ] && [[ " $LIST " != *" $1 "* ]] && return 1; [ -d "export/$1" ] && { mkdir -p old; mv "export/$1" "old/$1-$(date +%H%M%S)"; }; return 0; }
want boss && osrs export $W/boss $W/export/boss --name tannin --npc 50200 --seq 50200 --model 1005000 2>&1 | tail -1
want boss-low && osrs export $W/boss/low $W/export/boss-low --name tannin-milk --npc 50201 --seq 50300 --model 1005100 2>&1 | tail -1
want cold && osrs export $W/boss/cold $W/export/cold --name tannin-cold --npc 50202 --seq 50350 --model 1005200 2>&1 | tail -1
i=0; for e in fling dregs drink milk fling-milk dregs-milk drink-milk; do t=""; [[ $e == drink* ]] && t="--turned warning,impact"; want $e && osrs export $W/effects/$e $W/export/$e --name tannin-$e --spot $((50200+i*12)) --seq $((50400+i*10)) --model $((1006000+i*12)) $t 2>&1 | tail -1; i=$((i+1)); done
want lair && osrs export $W/lair $W/export/lair --states --object 63400 --model 1008000 --seq 50500 2>&1 | tail -2
want drop && osrs export $W/drop $W/export/drop --item 50200 --model 1010000 2>&1 | tail -1
want pet && osrs export $W/pet $W/export/pet --npc 50203 --item 50210 --seq 50600 --model 1011000 2>&1 | tail -1
"$PY" export_src/make_fight.py </dev/null; osrs encounter check $W/export
